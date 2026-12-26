// You see the text so far and guess what comes next. That is all a language model does.
const HOME = "https://channelminusone.github.io/betty/", FIRST_DAY = Date.UTC(2027, 0, 3), $ = id => document.getElementById(id);
const make = (tag, name, ...inside) => { const e = document.createElement(tag); if (name) e.className = name; e.append(...inside); return e; };
const saved = (() => { try { return JSON.parse(localStorage.betty) || {}; } catch { return {}; } })(), keep = () => { try { localStorage.betty = JSON.stringify(saved); } catch { } };
const today = () => { const d = new Date(); return Math.max(0, Math.round((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - FIRST_DAY) / 864e5)); };
let game, said, word;

// Shannon's own notation: a dash for a right guess, the letter itself for a wrong one.
const reduced = (words, guesses) => Array.from(guesses, (g, i) => g === words[i] ? "-" : words[i]).join("");
// For a post: a dash for a right guess, a dot for a wrong one, and nothing that gives the passage away.
const strip = (words, guesses) => Array.from(guesses, (g, i) => g !== words[i] ? "·" : g === " " ? " " : "–").join("").trimEnd();
const right = marks => marks.split("-").length - 1, plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

const [betty, gpt] = PASSAGES[0].rivals.map(r => right(r[2]));
// Shannon counted the space after the last word, so Betty's passage has it. A daily one ends with its last letter.
function daily(n) { const p = DAILY[n % DAILY.length], words = p.words.trimEnd(), theirs = p.gpt2.slice(0, words.length); return { ...p, words, id: "day" + (n + 1), no: n + 1, rivals: [["GPT-2", "GPT-2, 2019", reduced(words, theirs), theirs]] }; }
function start(g) {
  game = g; said = (saved[g.id] || "").slice(0, g.words.length); word = null; $("text").replaceChildren(); $("end").hidden = true; $("keys").hidden = false; $("say").textContent = "";
  mode(said.length > 0); $("who").textContent = g.rivals[0][0];
  $("intro").replaceChildren(...g.no ? [make("h1", "", `No. ${g.no}`), make("p", "", `Today's passage is ${g.words.length} letters from a detective story. Guess it one letter at a time.`)] : [
    make("h1", "", "Avenge Betty"),
    make("p", "", `In 1950 Claude Shannon took a detective story off the shelf and had his wife Betty guess it, one letter at a time. She got ${betty} of 129. GPT-2 gets ${gpt}.`),
    make("p", "", "Language models are still trained on this game. Same passage, your turn. What's the first letter?")]);
  for (let i = 0; i < said.length; i++) put(i);
  cursor(); count(); if (said.length === g.words.length) finish(); else { scrollTo(0, 0); if (said) document.querySelector(".cur").scrollIntoView({ block: "nearest" }); }
}
const mode = (going, over) => { document.body.classList.toggle("going", going || !!over); document.body.classList.toggle("playing", going); $("stop").hidden = !going || said.length < 10; };
function put(i, fresh) { // one letter and, under it, who knew it
  const l = game.words[i], hit = said[i] === l, theirs = game.rivals[0][2][i], mark = m => m === "-" ? "–" : m === " " ? "␣" : m; if (!word) $("text").append(word = make("span", "w"));
  word.append(make("span", "c" + (hit ? "" : " miss") + (fresh ? " new" : ""), make("b", "", l === " " ? hit ? "\u00a0" : "␣" : l), make("small", "", mark(hit ? "-" : l)), make("small", "", mark(theirs)))); if (l === " ") word = null;
}
function cursor() {
  document.querySelector(".cur")?.remove(); for (const e of document.querySelectorAll(".w:empty")) e.remove(); if (said.length >= game.words.length) return;
  const c = make("span", "c cur", make("b")); if (word) word.append(c); else $("text").append(make("span", "w", c));
}
function count() {
  $("mine").textContent = right(reduced(game.words, said)); $("theirs").textContent = right(game.rivals[0][2].slice(0, said.length));
  $("left").textContent = `${Math.min(said.length + 1, game.words.length)} of ${game.words.length}`;
}
function guess(l) {
  const i = said.length; if (i >= game.words.length || !$("end").hidden) return;
  const cur = document.querySelector(".cur"), w = cur.parentNode; cur.remove(); if (!w.children.length) w.remove();
  said += l; saved[game.id] = said; keep(); mode(true); put(i, true); cursor(); count(); $("stop").classList.toggle("look", said.length === 30);
  const real = game.words[i], hit = real === l, [them, , marks, theirs] = game.rivals[0], knew = marks[i] === "-", name = c => c === " " ? "a space" : c;
  $("say").replaceChildren(...hit ? [knew ? "" : theirs ? `Yes. ${them} said ${name(theirs[i])}.` : `Yes. ${them} missed this one.`]
    : ["No, it was ", make("b", "", name(real)), knew ? `. ${them} knew.` : theirs ? `. ${them} said ${name(theirs[i])}.` : `. ${them} missed it too.`]);
  if (said.length === game.words.length - 1 && game.words.endsWith(" ")) $("say").append(" One left: Shannon counted the space after the last word.");
  flash(l, hit ? "yes" : "no"); if (!hit) flash(real, "yes");
  if (said.length === game.words.length) setTimeout(finish, 600); else document.querySelector(".cur").scrollIntoView({ block: "nearest" });
}
function flash(l, how) { const k = document.querySelector(`#keys [data-k="${l}"]`); k.classList.add(how); setTimeout(() => k.classList.remove(how), 320); }

for (const row of ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM", " "]) $("keys").append(make("div", "", ...Array.from(row, l => {
  const k = make("button", l === " " ? "space" : "", l === " " ? "space" : l); k.type = "button"; k.dataset.k = l; k.tabIndex = -1;
  k.addEventListener("pointerdown", e => { e.preventDefault(); guess(l); }); k.addEventListener("click", e => { if (e.detail === 0) guess(l); }); return k;
})));
$("stop").onclick = () => finish();
addEventListener("keydown", e => { if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || $("keys").hidden) return; const l = e.key.toUpperCase(); if (/^[A-Z ]$/.test(l)) { e.preventDefault(); guess(l); } });

function verdict(me, them, n, part, short) {
  if (part) return `You got ${me} of ${n}. ` + (me === them ? `So did ${short}.` : `${short} had ${them} by then.`);
  if (game.no) return `You got ${me}. ` + (me > them ? "You beat GPT-2." : me === them ? "So did GPT-2." : `GPT-2 got ${them}.`);
  return `You got ${me}. ` + (me > gpt ? "Betty is avenged." : me === gpt ? "So did GPT-2. One more and Betty is avenged." : me === betty ? "So did Betty. GPT-2 got one more." : `Betty got ${betty}, GPT-2 got ${gpt}.`);
}
function finish() {
  const n = said.length, part = n < game.words.length, no = game.no, words = game.words.slice(0, n), rivals = game.rivals.map(([a, b, marks, theirs]) => [a, b, marks.slice(0, n), theirs && theirs.slice(0, n)]), mine = reduced(words, said), first = i => words[i] !== " " && (i === 0 || words[i - 1] === " "), of = (marks, test) => Array.from(marks).filter((m, i) => m === "-" && test(i)).length;
  const [short, , theirs] = rivals[0], me = right(mine), them = right(theirs), firsts = Array.from(words).filter((l, i) => first(i)).length, only = of(mine, i => theirs[i] !== "-");
  $("keys").hidden = true; $("say").textContent = ""; mode(false, true);
  const table = make("div", "table", ...[["You", mine, "me"], ...rivals.map(r => [r[1], r[2], ""])].sort((a, b) => right(b[1]) - right(a[1])).map(([name, marks, cls]) => { const bar = make("i"); bar.style.width = 100 * right(marks) / n + "%"; return make("p", cls, make("span", "", name), make("b", "", String(right(marks))), bar); }));
  const post = make("a", "", "Post it"); post.target = "_blank"; post.rel = "noopener";
  const few = guesses => guesses.slice(0, 27).trim(), shown = no ? strip(words, said) : `I said ${few(said)}\nGPT-2 said ${few(rivals[1][3])}`;
  post.href = "https://x.com/intent/post?text=" + encodeURIComponent((`I guessed ${me} of ${part ? "the first " : ""}${n} letters` + (no ? ` in no. ${no}. GPT-2 got ${them}.` : `${!part && me > gpt ? " and avenged Betty Shannon. She" : ". Betty Shannon"} got ${them} in 1950, GPT-2 got ${right(rivals[1][2])}.`)) + `\n\n${shown}\n`) + "&url=" + encodeURIComponent(HOME);
  const go = (name, what, cls = "second") => { const b = make("button", cls, name); b.type = "button"; b.onclick = what; return b; }, t = today(), done = id => (saved[id] || "").length > 0, box = make("div", "buttons", post);
  if (part) box.append(go("Keep going", () => start(game)));
  if (no !== t + 1 && !done("day" + (t + 1))) box.append(go("Today's passage", () => start(daily(t)))); if (no) box.append(go("Betty's passage", () => start(PASSAGES[0])));
  let all = 0, mineAll = 0; for (let d = 0; d <= t; d++) { const g = daily(d), s = (saved[g.id] || "").slice(0, g.words.length); if (s.length === g.words.length) { all += s.length; mineAll += right(reduced(g.words, s)); } }
  const quote = (name, guesses) => make("p", "said", make("i", "", name + " said "), ...Array.from(guesses, (g, i) => g === words[i] ? g : make("b", "", g === " " ? "␣" : g)));
  $("end").replaceChildren(make("h2", "", verdict(me, them, n, part, short)), table, quote("You", said), ...rivals.filter(r => r[3]).map(r => quote(r[0], r[3])), box,
    ...no ? part ? [] : [make("p", "quote", game.text), make("p", "", `${game.from}. Next passage tomorrow.` + (all > n ? ` So far you know ${Math.round(100 * mineAll / all)}% of the letters. Betty's 89 was 69%.` : ""))]
      : [make("p", "", `You knew ${plural(only, "letter", "letters")} that ${short} missed. The first letter of a word is the hard one: you got ${of(mine, first)} of ${firsts}, ${short} got ${of(theirs, first)}.`),
        make("p", "", "You just did what a language model does. In training it sees the text so far, guesses what comes next and is told the answer, trillions of times.")], about());
  $("end").hidden = false; $("end").scrollIntoView({ behavior: "smooth", block: "start" });
}
function about() {
  const link = (text, url) => { const a = make("a", "", text); a.href = url; return a; };
  return make("div", "about", make("p", "", "Betty Shannon was a mathematician at Bell Labs. She also did much of the wiring for Theseus, the mechanical mouse that learned its way through a maze. Betty's passage is from Raymond Chandler's Pickup on Noon Street. ",
    "Her guesses are on page 54 of ", link("Shannon's paper", "https://archive.org/details/bstj30-1-50"), "."),
    make("p", "", "GPT-2 is the largest one, with 1.5 billion parameters. It saw what you saw: letters and spaces. ", link("How we asked it", "https://github.com/ChannelMinusOne/betty"), "."));
}
{ const t = today(), s = saved.betty || ""; start(s.length === PASSAGES[0].words.length ? daily(t) : PASSAGES[0]); }
