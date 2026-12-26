"""Plays Shannon's letter game with GPT-2. The model sees what a player sees: small letters and spaces, nothing else.

GPT-2 predicts pieces of words, not letters. For every letter this adds up the chances of all pieces that would
continue the text with it, over every way of cutting the unfinished word into pieces (ways with less than a
ten-thousandth of the total are left out; how_sure.py leaves none out). Its guess is the letter with the largest
sum. A comma or a full stop after a word counts as a space, because that is what a player sees.

usage: python gpt2_letters.py MODEL_FOLDER passages.txt out.json      (one passage per line; needs only numpy)
"""
import heapq
import json
import math
import os
import sys
import time

import numpy as np

folder, source, out = sys.argv[1:4]
cfg = json.load(open(os.path.join(folder, "config.json")))
LAYERS, HEADS = cfg["n_layer"], cfg["n_head"]


def weights(path):
    with open(path, "rb") as f:
        n = int.from_bytes(f.read(8), "little")
        head = json.loads(f.read(n))
    raw = np.memmap(path, np.uint8, "r", 8 + n)
    return {k.removeprefix("transformer."): np.frombuffer(raw[v["data_offsets"][0]:v["data_offsets"][1]], np.dtype({"F32": "<f4", "F16": "<f2"}[v["dtype"]])).reshape(v["shape"]).astype(np.float32, copy=False)
            for k, v in head.items() if k != "__metadata__" and v["dtype"] in ("F32", "F16")}


W = weights(os.path.join(folder, "model.safetensors"))


def norm(x, name):
    m = x - x.mean(-1, keepdims=True)
    return m / np.sqrt((m * m).mean(-1, keepdims=True) + 1e-5) * W[name + ".weight"] + W[name + ".bias"]


def line(x, name):
    return x @ W[name + ".weight"] + W[name + ".bias"]


def run(tokens, past):
    """Feeds tokens after `past`; returns log-probabilities of the next token and the new memory."""
    at, T = (past[0][0].shape[1] if past else 0), len(tokens)
    x = W["wte.weight"][tokens] + W["wpe.weight"][at:at + T]
    memory = []
    for i in range(LAYERS):
        q, k, v = (p.reshape(T, HEADS, -1).transpose(1, 0, 2) for p in np.split(line(norm(x, f"h.{i}.ln_1"), f"h.{i}.attn.c_attn"), 3, -1))
        if past:
            k, v = np.concatenate([past[i][0], k], 1), np.concatenate([past[i][1], v], 1)
        memory.append((k, v))
        a = q @ k.transpose(0, 2, 1) / math.sqrt(q.shape[-1])
        if T > 1:
            a += np.triu(np.full((T, at + T), -1e10, np.float32), at + 1)
        a = np.exp(a - a.max(-1, keepdims=True))
        a /= a.sum(-1, keepdims=True)
        x = x + line((a @ v).transpose(1, 0, 2).reshape(T, -1), f"h.{i}.attn.c_proj")
        h = line(norm(x, f"h.{i}.ln_2"), f"h.{i}.mlp.c_fc")
        x = x + line(0.5 * h * (1 + np.tanh(math.sqrt(2 / math.pi) * (h + 0.044715 * h ** 3))), f"h.{i}.mlp.c_proj")
    z = (norm(x[-1:], "ln_f") @ W["wte.weight"].T)[0].astype(np.float64)
    z -= z.max()
    return z - math.log(np.exp(z).sum()), memory


# ---------- the tokenizer ----------
vocab = json.load(open(os.path.join(folder, "vocab.json"), encoding="utf-8"))
ranks = {tuple(l.split()): i for i, l in enumerate(open(os.path.join(folder, "merges.txt"), encoding="utf-8").read().split("\n")[1:]) if l}


def pieces(word):
    p = list(word.replace(" ", "Ġ"))
    while len(p) > 1:
        best = min(range(len(p) - 1), key=lambda i: ranks.get((p[i], p[i + 1]), 1e9))
        if (p[best], p[best + 1]) not in ranks:
            break
        p[best:best + 2] = [p[best] + p[best + 1]]
    return [vocab[q] for q in p]


LETTERS = " abcdefghijklmnopqrstuvwxyz"
goes_on = {}  # prefix -> (token ids, index of the letter each of them continues with)
for token, i in vocab.items():
    s = token.replace("Ġ", " ").replace("Ċ", "\n")
    if i == 50256:
        continue
    for apostrophe in ("'", "âģ", "âĢĻ"):  # it's -> its
        if s.startswith(apostrophe) and s[len(apostrophe):] in ("s", "t", "re", "ve", "m", "ll", "d"):
            s = s[len(apostrophe):]
    for n in range(len(s)):
        c = s[n].lower()                                    # the letters told so far are small, the next one may be a capital
        if not (n == 0 or s[:n].lstrip(" ").isalpha() or s[:n] == " "):
            break
        if c in LETTERS[1:]:
            goes_on.setdefault(s[:n], []).append((i, LETTERS.index(c)))
        elif n != 1 or s[0] != " ":  # the word is over
            goes_on.setdefault(s[:n], []).append((i, 0))
goes_on = {k: (np.array([a for a, _ in v]), np.array([b for _, b in v])) for k, v in goes_on.items()}


def play(text):
    """The guess and the probability of the right letter, for every letter of the text."""
    text = text.strip().lower() + " "
    guesses, chances = [], []
    typed, known = "", {(): run([50256], None)}             # the unfinished word; what follows each way of cutting it
    leads = ("", " ")                                       # the very first word may come with or without a space before it
    for real in text:
        p, total = np.zeros(27), 0.0
        paths = [(0.0, 0, (), lead) for lead in leads]      # (minus log-probability, letters covered, pieces so far, space), likeliest first
        while paths:
            cost, at, path, lead = heapq.heappop(paths)
            if math.exp(-cost) < total / 10000:
                break
            if path not in known:
                known[path] = run([path[-1]], known[path[:-1]][1])
            z, word = known[path][0], lead + typed
            rest = word[at:]
            if rest in goes_on:
                ids, to = goes_on[rest]
                p += np.bincount(to, np.exp(z[ids] - cost), 27)
            total = p.sum()
            for end in range(at + 1, len(word) + 1):
                t = vocab.get(word[at:end].replace(" ", "Ġ"))
                if t is not None and word[at:end] != " ":
                    heapq.heappush(paths, (cost - z[t], end, path + (t,), lead))
        if not typed:                                       # a word has to start with a letter
            p[0] = 0
        p /= p.sum()
        guesses.append(LETTERS[int(p.argmax())])
        chances.append(max(float(p[LETTERS.index(real)]), 1e-6))
        if real == " ":
            cut = tuple(pieces(leads[0] + typed))
            for n in range(1, len(cut) + 1):
                if cut[:n] not in known:
                    known[cut[:n]] = run([cut[n - 1]], known[cut[:n - 1]][1])
            typed, leads, known = "", (" ",), {(): known[cut]}
        else:
            typed += real
    return "".join(guesses), chances


if __name__ == "__main__":
    result = json.load(open(out)) if os.path.exists(out) else []        # carries on where it stopped
    for passage in [l for l in open(source, encoding="utf-8").read().split("\n") if l.strip()][len(result):]:
        t = time.time()
        said, chances = play(passage)
        text = passage.strip().upper() + " "
        marks = "".join("-" if a.upper() == b else b for a, b in zip(said, text))
        result.append(dict(text=text, said=said.upper(), marks=marks, right=marks.count("-"), bits=round(-sum(map(math.log2, chances)) / len(chances), 4)))
        print(f"{marks.count('-')} of {len(text)}, {result[-1]['bits']:.2f} bits a letter, {time.time() - t:.0f} s\n  {text}\n  {marks}", flush=True)
        json.dump(result, open(out, "w"), indent=0)
