"""Is the number solid? A second program, with the transformers library instead of our own arithmetic.

For every letter it adds up every way of cutting the unfinished word into pieces and leaves none out.
Then it changes what we decided ourselves: capitals, punctuation, how the text starts.

usage: python how_sure.py openai-community/gpt2 out.json                 Betty's passage
       python how_sure.py openai-community/gpt2 out.json daily.txt       other passages, small letters only
"""
import copy
import json
import sys

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

PLAIN = "the room was not very light a small oblong reading lamp on the desk shed glow on polished wood but less on the shabby red carpet"
PRINTED = "The room was not very light. A small oblong reading lamp on the desk shed glow on polished wood but less on the shabby red carpet."
CHOICES = {"small letters": (PLAIN, [50256]), "starts on a new line": (PLAIN, [198]), "capitals": (PLAIN.upper(), [50256]), "as printed": (PRINTED, [50256])}
ABC = " abcdefghijklmnopqrstuvwxyz"

name, out = sys.argv[1:3]
tok = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).eval()
PIECE = {t.replace("Ġ", " ").replace("Ċ", "\n"): i for t, i in tok.get_vocab().items() if i != 50256}
NO_APOSTROPHE = {p + e: PIECE[p + e] for p in ("'", "âĢĻ") for e in ("s", "t", "re", "ve", "m", "ll", "d") if p + e in PIECE}  # it's reads as its


def going_on(rest, _seen={}):
    """All pieces that go on after `rest`, and the letter each of them brings next. The end of a word is a space."""
    if rest not in _seen:
        found = [(i, p[len(rest)].lower()) for p, i in PIECE.items() if p.startswith(rest) and len(p) > len(rest) and i not in NO_APOSTROPHE.values()]
        found += [(i, p.lstrip("'âĢĻ")[len(rest)]) for p, i in NO_APOSTROPHE.items() if p.lstrip("'âĢĻ").startswith(rest) and len(p.lstrip("'âĢĻ")) > len(rest)]
        _seen[rest] = torch.tensor([i for i, _ in found]), torch.tensor([ABC.find(c) if c in ABC else 0 for _, c in found])
    return _seen[rest]


def ways(word):
    """Every way of writing `word` with GPT-2's pieces."""
    if not word:
        return [()]
    return [(word[:n],) + w for n in range(1, len(word) + 1) if word[:n] in PIECE for w in ways(word[n:])]


@torch.no_grad()
def after(ids, paths):
    """Log-probability of each path and of every piece after it. All paths have the same number of pieces."""
    full = model(torch.tensor([ids]), use_cache=True)
    first = full.logits[0, -1].double().log_softmax(-1)
    if not paths[0]:
        return [(0.0, first)]
    result = []
    for a in range(0, len(paths), 48):
        some = torch.tensor([[PIECE[p] for p in path] for path in paths[a:a + 48]])
        past = copy.deepcopy(full.past_key_values)
        past.batch_repeat_interleave(len(some))
        z = model(some, past_key_values=past).logits.double().log_softmax(-1)
        for row, ps in zip(z, some):
            cost = first[ps[0]] + sum(row[k, ps[k + 1]] for k in range(len(ps) - 1))
            result.append((float(cost), row[-1]))
    return result


def play(text, start):
    words, said, close = text.split(" "), "", []
    for n, shown in enumerate(words):
        word = shown.rstrip(".,")
        context = start + (tok.encode(" ".join(words[:n])) if n else [])
        unfinished = [" " + word] if n else [word, " " + word]                      # the very first word comes with or without a space
        sums = [torch.zeros(27, dtype=torch.float64) for _ in range(len(word) + 1)]
        for w in unfinished:
            lead = len(w) - len(word)
            paths = [p for end in range(len(w) + 1) for p in ways(w[:end])]
            for size in sorted({len(p) for p in paths}):
                same = [p for p in paths if len(p) == size]
                for path, (cost, z) in zip(same, after(context, same)):
                    covered = sum(map(len, path))
                    for typed in range(max(covered, lead), len(w) + 1):             # letters told so far
                        ids, letter = going_on(w[covered:typed])
                        if len(ids):
                            sums[typed - lead].index_add_(0, letter, (z[ids] + cost).exp())
        for k, real in enumerate(word.lower() + " "):
            p = sums[k].clone()
            if k == 0:
                p[0] = 0                                                            # a word has to start with a letter
            p /= p.sum()
            best = p.topk(2)
            said += ABC[best.indices[0]]
            close.append((round(float(best.values[0] - best.values[1]), 4), len(said) - 1, ABC[best.indices[0]], ABC[best.indices[1]], real))
    return said.upper(), sorted(close)


if len(sys.argv) > 3:
    result = []
    for line in open(sys.argv[3]).read().split("\n"):
        if line.strip():
            text = line.strip().upper() + " "
            said, _ = play(line.strip().lower(), [50256])
            result.append(dict(text=text, said=said, right=sum(a == b for a, b in zip(said, text))))
            print(f"{result[-1]['right']} of {len(text)}\n  {text}\n  {said}", flush=True)
            json.dump(result, open(out, "w"), indent=0)
    sys.exit()

result, real = {}, PLAIN.upper() + " "
for choice, (text, start) in CHOICES.items():
    said, close = play(text, start)
    marks = "".join("-" if a == b else b for a, b in zip(said, real))
    result[choice] = dict(right=marks.count("-"), said=said, marks=marks, closest=close[:8])
    print(f"{name}, {choice}: {marks.count('-')} of {len(real)}\n  {real}\n  {marks}\n  {said}\n  closest calls (gap, place, first choice, second choice, the letter): {close[:8]}", flush=True)
    json.dump(result, open(out, "w"), indent=1)
