"use strict";
/* Poker school and the list of hands. The server owns the lessons; this file only shows them on the same table. */
const RANKING = [
  ["Royal flush", "Ah Kh Qh Jh Th", 5, "Ten to ace in one suit"], ["Straight flush", "9c 8c 7c 6c 5c", 5, "Five in a row in one suit"],
  ["Four of a kind", "Qs Qh Qd Qc 7s", 4, "All four of one rank"], ["Full house", "Ts Th Td 4c 4s", 5, "Three of a kind and a pair"],
  ["Flush", "Ad Jd 8d 6d 2d", 5, "Five of one suit"], ["Straight", "8s 7h 6d 5c 4s", 5, "Five in a row, any suits"],
  ["Three of a kind", "7s 7h 7d Kc 2s", 3, "Three of one rank"], ["Two pair", "Jh Jc 5s 5d Ah", 4, "Two different pairs"],
  ["Pair", "9s 9h Kd 6c 3s", 2, "Two of one rank"], ["High card", "As Qh 9d 5c 3s", 1, "None of the above"],
];
const kind = name => { const n = RANKING.length - 1; return !name ? -1 : /royal/.test(name) ? 0 : /straight flush/.test(name) ? 1 : /^four/.test(name) ? 2 : /full house/.test(name) ? 3 : /flush/.test(name) ? 4 : /straight/.test(name) ? 5 : /^three/.test(name) ? 6 : /^two pair/.test(name) ? 7 : /pair/.test(name) ? 8 : n; };
let L = null;

function learn() {
  const t = shown; if (!t) return;
  const mine = kind(t.lesson ? t.lesson.made?.human?.name : $("helper").checked && !t.hand_over ? t.your_hand?.name : "");
  $("ranks").replaceChildren(...RANKING.map(([name, cards, n, what], i) => {
    const li = el("li", i === mine ? "now" : ""), m = mini(cards.split(" ")), words = el("div");
    [...m.children].forEach((c, j) => c.classList.toggle("off", j >= n)); words.append(el("b", "", name), el("small", "", i === mine ? "You have this now" : what));
    li.append(words, m); return li;
  }));
  const list = t.lesson || t.lessons;
  $("school").replaceChildren(...list.titles.map((title, i) => { const b = el("button", list.finished.includes(i + 1) ? "ok" : ""); b.type = "button"; b.append(el("i", "", String(i + 1)), title); b.dir = "auto"; b.onclick = () => { $("learn").close(); post("teach", { lesson: i + 1 }); }; return b; }));
  $("learn").open || $("learn").showModal();
}

async function lessonStep(p, t) {
  const old = p?.lesson; L = t.lesson; skip = false; clearTimeout(autoTimer);
  const here = L.number + ":" + L.step, moved = !old || old.number + ":" + old.step !== here || old.waiting_for_words !== L.waiting_for_words;
  root.classList.remove("waiting", "done", "sizing"); root.classList.add("lesson");
  for (const id of ["acts", "next", "sizes", "final", "made"]) $(id).hidden = true;
  $("review").open && $("review").close();
  slam(); status(""); $("info").replaceChildren(); $("lesson").hidden = false; $("lend").hidden = !L.over; $("picks").hidden = L.over;
  words(); talk(t, p ? p.talk_count : 0);
  if (L.waiting_for_words) { hands("mine"); $("mine").replaceChildren(); $("his").replaceChildren(); board([]); V = { stacks: {}, bets: { human: 0, ai: 0 }, pot: 0 }; money(); $("odds").hidden = true; guy.mood("ponder"); return; }
  if (moved) { rains++; await scene(old); }
  marks();
  if (L.over && !old?.over) { rain(); Sound.play("match"); guy.play("clap", 3000); me.play("dance", 3500); track(); }
  else if (L.solved && L.tried.length && !old?.solved) { Sound.play("win"); guy.play("clap", 1600); }
  else if (L.tried.length && L.tried.length !== old?.tried.length && !L.solved) { Sound.play("fold"); guy.play("think", 1800); }
}
/** Lay out the practice hand. Cards that were already there stay where they are. */
async function scene(old) {
  const same = old && old.number === L.number && !old.waiting_for_words, was = same ? old.board : [], { human, ai } = L.cards;
  for (const s of SEATS) { $("d" + side(s)).hidden = true; $("t" + side(s)).classList.remove("on"); }
  V = { stacks: { human: 0, ai: 0 }, bets: { ...L.bets }, pot: L.pot }; money();
  const put = (id, cards) => { if (cards.length || (id === "his" && human.length)) hands(id, cards.length ? cards : null); else $(id).replaceChildren(); };
  put("mine", human); put("his", ai); $("his").classList.toggle("open", !!ai.length); $("his").classList.toggle("gone", L.ai_cards_are === "Folded");
  if (!same || String(old.cards.human) !== String(human)) Sound.play("card");
  $("odds").hidden = !L.odds; if (L.odds) chances({ human: L.odds[0], ai: L.odds[1] });
  if (was.length && was.length < L.board.length && was.every((c, i) => L.board[i] === c)) { board(was); await street(L.board, was.length, false); }
  else if (L.board.length && !was.length) { board([]); await street(L.board, 0, false); }
  else board(L.board);
  guy.mood("watch"); if (!old && L.step === 0) guy.play("wave", 2200);
}
/** Names and highlights. The server sends them only when they give nothing away. */
function marks() {
  for (const s of SEATS) lastMove(s, L.made?.[s] ? cap(L.made[s].name) : s === "ai" ? L.ai_cards_are : "");
  const best = L.best && new Set(L.best), made = new Set(L.made?.human?.cards.length > 1 ? L.made.human.cards : []);
  for (const c of document.querySelectorAll("#board .cd,#mine .cd,#his .cd")) {
    const on = !!best && best.has(c.dataset.code); c.classList.toggle("lit", on); c.classList.toggle("dim", !!best && !on);
    c.classList.toggle("made", !best && !c.closest("#his") && made.has(c.dataset.code));
  }
}
function words() {
  const c = L.common, wait = L.waiting_for_words;
  $("lwhere").textContent = `${L.number}/${L.of}`; $("ltitle").textContent = wait ? "" : L.title;
  $("lesson").style.setProperty("--done", (L.step + (L.solved ? 1 : 0)) / L.steps);
  $("lplay").textContent = L.match_waits ? c.resume : c.play; $("lplay").onclick = () => post("lesson", { do: "play" });
  $("ltext").textContent = wait ? "Your AI is putting this lesson into your language. It takes a few seconds." : L.text;
  $("lwhy").hidden = wait || !L.why; $("lwhy").textContent = L.why || ""; $("lwhy").className = L.solved ? "yes" : "no";
  $("lesson").classList.toggle("answered", !!L.why && !wait); $("lesson").classList.toggle("solved", !!L.why && L.solved);
  const button = (text, go, cls = "") => { const b = el("button", cls, text); b.type = "button"; b.dir = "auto"; b.onclick = go; return b; };
  if (wait) $("picks").replaceChildren(button("Start in English", () => post("lesson", { do: "english" })));
  else if (L.solved) $("picks").replaceChildren(button(c.next, () => post("lesson", { do: "next", at: L.step }), "hot"));
  else $("picks").replaceChildren(...L.picks.map((name, i) => { const b = button(name, () => post("lesson", { do: "answer", at: L.step, pick: i })); b.disabled = L.tried.includes(i); return b; }));
}
function track() {
  const c = L.common, all = L.finished.length === L.of, next = L.titles.findIndex((_, i) => i >= L.number && !L.finished.includes(i + 1)) + 1 || L.titles.findIndex((_, i) => !L.finished.includes(i + 1)) + 1;
  $("ledone").textContent = all ? c.all_done : c.done;
  $("ltrack").replaceChildren(...L.titles.map((title, i) => { const li = el("li", L.finished.includes(i + 1) ? "ok" : i + 1 === next ? "next" : "", title); return li; })); $("ltrack").dir = "auto";
  $("lagain").hidden = all; $("lagain").textContent = c.again; $("lagain").onclick = () => post("teach", { lesson: next });
  $("lreal").textContent = L.match_waits ? c.resume : c.play; $("lreal").className = all ? "hot" : ""; $("lreal").onclick = () => post("lesson", { do: "play" });
}
function leaveLesson() {
  L = null; rains++; root.classList.remove("lesson"); for (const id of ["lesson", "picks", "lend", "odds"]) $(id).hidden = true;
  for (const s of SEATS) { lastMove(s, ""); $("b" + side(s)).dataset.n = ""; } $("his").className = $("mine").className = "cards";
}
function lessonKey(e) {
  if (!L) return false;
  const n = +e.key, list = [...(L.over ? $("lend") : $("picks")).querySelectorAll("button:not([hidden])")];
  if (n >= 1 && n <= list.length && !L.solved) list[n - 1].click();
  else if ((e.key === " " || e.key === "Enter") && !e.target.matches("button,a,summary") && (L.solved || L.over)) list[list.length - 1].click();
  else return false;
  e.preventDefault(); return true;
}
$("learnb").onclick = learn;
