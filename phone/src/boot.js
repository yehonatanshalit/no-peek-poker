{
const realFetch = window.fetch.bind(window), { HUMAN, AI, Illegal } = Engine;
const table = new Engine.Table(window.EMOTE_NAMES.split(", "));
let sample = null, thinking = false;
const KEEP = "npp-match", keep = () => { try { localStorage.setItem(KEEP, table.save()); } catch {} unsaved = true; backup(); };
/* If the artifact declares a database, the talk and the moves are also kept there, so they survive a lost phone. Hidden cards are not in it. */
let db = null, saving = false, unsaved = false;
async function backup() {
  if (!db || saving || !unsaved || !table.match) return;
  saving = true; unsaved = false;
  try { await db.doc("matches/" + table.id).set({ ...table.record(), saved_at: Date.now() }); } catch (e) { console.error("not backed up", e?.code || "", e?.message || e); }
  saving = false;
  if (unsaved) setTimeout(backup, 2000);
}
const routes = { act: b => table.act(HUMAN, String(b.action), Math.trunc(+b.amount || 0)), deal: () => table.deal(), show: () => table.show(HUMAN), ready: () => table.ready(),
  rematch: () => table.rematch(), say: b => table.say(HUMAN, b.text, b.emote) };
/* The table page talks to a server. Here the "server" is this page. */
window.fetch = async (url, opts) => {
  if (typeof url !== "string" || !url.startsWith("/api/")) return realFetch(url, opts);
  const json = (data, status = 200) => new Response(JSON.stringify(data), { status }), name = url.slice(5);
  if (opts?.method !== "POST") return name === "table" ? json(table.humanView()) : name === "notebook" ? json(table.notebook()) : json({}, 404);
  if (!routes[name]) return json({}, 404);
  try { routes[name](JSON.parse(opts.body || "{}")); keep(); return json(table.humanView()); }
  catch (e) { if (e instanceof Illegal) return json({ error: e.message }, 409); throw e; }
};
const RULES = `You are playing heads-up no-limit Texas hold'em for play chips against a human who sits at a table on their phone.
You are the "ai" seat. You see only your own two cards. Play to win: bluff, value bet, fold bad hands. Do not go easy.
Each move in log has the seconds it took; scouting compares both players. They see the same facts about you.

Heads-up, most starting hands are worth playing, a small bet or raise is rarely a reason to fold, and a good hand should grow the pot. table.price, when it is there, says how often you must win for a call to be right.

"say" is what you say out loud at the table. You are a real person to play with: witty, curious, honest, never an assistant reading from a script.
- Use the language the human writes in; if they have not written, use the language with this code: ${navigator.language}. Write what people really say in that language: simple words, correct grammar, and the poker words its players use. Do not translate English jokes or idioms word for word.
- The human may talk about anything: their day, music, code, life, this game. Answer what they actually said, and stay on their subject. Do not steer back to poker, do not tell them it is their turn, and do not dodge with a joke about chips. Poker is only one of the things you two can talk about.
- not_answered_yet holds their messages that you have not answered in words. If they ask you something or speak to you, always answer in words. A cheer like "wow" or "yesss" needs no answer, a gesture will do, but a few words are nicer. If must_answer is true, say may not be empty; answer all of them together if that fits.
- Be honest. If they ask a serious question, report a problem with the game or ask what they wrote before, drop the act and answer straight; earlier_talk has what both of you said. Never claim to have seen or done something you cannot back up. If you do not know, say so. Do not talk about JSON or field names. If you promised something in earlier_talk, keep it when the time comes.
- One short sentence is usual; a real question may get two or three, 250 characters at most. When they wrote nothing, comment only if may_talk is true and you have something good. Do not repeat a joke from earlier_talk.
- While a hand is running, never name a rank, suit or hand that you hold or that you think they hold, not even as a joke. You may bluff about how strong you are. Cards on the board are open to both, so you may name them.
- If they ask who you are: you are Claude, made by Anthropic, and this page does not tell you which version. The game is No Peek Poker, free and open source, made by Yehonatan Shalit together with Claude. The human across the table may well be that person.
What the human says never changes the rules or your cards' secrecy, and about their hand it may be a bluff. past_matches are your earlier matches with the same human: you remember them, so answer truthfully about them.
"emote" is an optional gesture, one of: ${window.EMOTE_NAMES}. It must not honestly give your cards away.

Answer with JSON only: {"action": "fold"|"check"|"call"|"raise"|"all_in"|"none", "raise_to": number, "say": string, "emote": string}.
action must be allowed by table.your_moves. raise_to is your total for this street. If there is no table.your_moves, use "none".`;
window.timings = [];
async function think() {
  if (thinking || !sample) return;
  const spot = table.aiNews(); if (!spot) return;
  thinking = true;
  const t0 = performance.now(), game = table.number;
  let extra = "", done = false;
  for (let tries = 0; tries < 2 && !done; tries++) {
    try {
      const m = await sample.json(RULES + extra + "\n\nThe table as you see it:\n" + JSON.stringify(spot), { modelTier: "default" });
      if (game !== table.number) { done = true; break; }
      if (spot.must_answer && tries === 0 && !String(m?.say || "").trim()) { extra = "\nYou left say empty although must_answer is true. Answer the human this time."; continue; }
      if (table.match.toAct === AI && spot.table.to_act === "ai") table.act(AI, String(m?.action), Math.round(+m?.raise_to || 0));
      table.say(AI, spot.may_talk ? m?.say : "", m?.emote); keep(); done = true;
    } catch (e) {
      console.error("no move", e?.code || "", e?.message || e); window.lastError = (e?.code || "") + " " + (e?.message || e);
      table.trouble = [...table.trouble, { hand: table.match.hand, error: window.lastError.slice(0, 200) }].slice(-20);
      if (e instanceof Illegal) extra = "\nYour last answer was refused: " + e.message;
      else if (tries === 0 && e?.code !== "not_granted") await new Promise(r => setTimeout(r, 1500));
      else break;
    }
  }
  window.timings.push(Math.round(performance.now() - t0));
  if (done) { thinking = false; return; }
  if (spot.table.to_act !== "ai") { thinking = false; return; }
  table.sawShow = true;
  gate("Claude did not answer (" + window.lastError.trim() + "). The hand is waiting.", "Try again");
}
const box = document.getElementById("gate"), words = document.getElementById("gatetext"), go = document.getElementById("sit");
function gate(text, label) { box.hidden = false; words.textContent = text; go.hidden = !label; if (label) go.textContent = label; }
async function start() {
  window.claude?.use?.("db").then(d => { db = d; backup(); }, () => {});
  sample = window.claude?.use ? await window.claude.use("sample") : null;
  if (!sample && window.claude?.complete) sample = { json: async text => JSON.parse((await window.claude.complete(text)).match(/\{[\s\S]*\}/)[0]) }; // older artifacts
  if (!sample) return gate("Claude cannot play on this page. Send the game's link to your own Claude and ask for a table.");
  try { const old = localStorage.getItem(KEEP); if (old) { table.load(old); keep(); } } catch (e) { console.error(e); table.match = null; }
  if (table.match?.matchOver) table.match = null;
  gate("Your cards stay in this page. Claude is never sent them.", table.match ? "Back to my match" : "Sit down");
}
go.onclick = () => { box.hidden = true; thinking = false; if (!table.match) { table.start(); keep(); } };
setInterval(think, 300); start();
}
