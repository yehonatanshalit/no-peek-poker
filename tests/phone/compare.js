// Reads games played by the Python engine and replays them in phone/src/engine.js. Any difference is an error.
const E = require("../../phone/src/engine.js"), assert = require("assert");
let positions = 0;
for (const game of JSON.parse(require("fs").readFileSync(0, "utf8"))) {
  const m = new E.Match(game.stack, game.small);
  m.button = game.button;
  for (const s of game.steps) {
    if (s.deck) m.deal(s.deck);
    else {
      let error = null;
      try { m.act(s.seat, s.action, s.amount); } catch (e) { if (!(e instanceof E.Illegal)) throw e; error = e.message; }
      assert.strictEqual(error, s.error);
    }
    assert.deepStrictEqual([m.view(0), m.view(1)], s.views);
    const cards = m.holes.map(h => [...h, ...m.board]);
    if (s.made) assert.deepStrictEqual(cards.map(E.madeHand), s.made);
    if (s.winning) { const w = +(m.result.winner === "ai"); assert.deepStrictEqual(E.winningCards(cards[w], cards[1 - w]), s.winning); }
    positions++;
  }
}
// Claude's side of the page: the human's cards are never in it unless they are face up, also after the page was reloaded.
const fake = a => a[Math.floor(Math.random() * a.length)];
for (let n = 0; n < 40; n++) {
  let t = new E.Table(["laugh"]);
  t.start();
  for (let i = 0; i < 120 && !t.match.matchOver; i++) {
    const m = t.match;
    if (i % 7 === 3) { const again = new E.Table(["laugh"]); again.load(t.save()); assert.deepStrictEqual(again.match.view(0), m.view(0)); assert.deepStrictEqual(again.seen(), t.seen()); t = again; continue; }
    if (i % 5 === 1) t.say(E.HUMAN, "hello", "laugh");
    const news = t.aiNews();
    if (news && !m.shown.has(E.HUMAN)) {
      const text = JSON.stringify(news.table);
      for (const card of m.holes[E.HUMAN]) assert(!text.includes(`"${card}"`), "a human card reached Claude");
    }
    if (m.handOver) { t.deal(); continue; }
    const moves = m.legal(), kind = fake(Object.keys(moves));
    t.act(m.toAct, kind === "raise_to" ? "raise" : kind, moves.raise_to?.min);
  }
}
// The AI gets the price the human's screen shows, always may answer the human, and otherwise does not talk on every move.
{
  const t = new E.Table(["laugh"]); t.start(); t.match.button = 1; t.match.handOver = true; t.match.hand = 0; t.match.stacks = [1000, 1000]; t.match.deal();
  const first = t.aiNews(); assert.strictEqual(first.table.price, "10 to call: right if you win more than 25% of the time"); assert(first.may_talk);
  t.say(E.AI, "hi"); assert(!t.aiNews().may_talk); t.say(E.HUMAN, "hello"); assert(t.aiNews().may_talk);
  t.act(E.AI, "call"); t.act(E.HUMAN, "check"); t.act(E.HUMAN, "check"); assert(!t.aiNews().may_talk);
  t.act(E.AI, "check"); t.act(E.HUMAN, "check"); assert(t.aiNews().may_talk);
}
// Every message from the human gets words, also a cheer. A gesture alone does not ask for them.
{
  const t = new E.Table(["laugh"]); t.start(); t.say(E.HUMAN, "wow!");
  let n = t.aiNews(); assert.deepStrictEqual([n.not_answered_yet, n.must_answer], [["wow!"], true]);
  t.say(E.AI, "", "laugh"); t.say(E.HUMAN, "hello");
  n = t.aiNews(); assert.deepStrictEqual([n.not_answered_yet, n.must_answer], [["wow!", "hello"], true]);
  t.say(E.AI, "Good! Yours?"); t.say(E.HUMAN, "fine");
  n = t.aiNews(); assert.deepStrictEqual([n.not_answered_yet, n.must_answer], [["fine"], true]);
  t.say(E.AI, "ok"); t.say(E.HUMAN, "", "laugh"); assert(!t.aiNews().must_answer);
}
// Table talk outlives a match and a reload, and what is kept never holds cards that stayed hidden.
{
  let t = new E.Table(["laugh"]); t.start(); t.say(E.HUMAN, "first match"); t.say(E.AI, "hi");
  const first = t.id; t.act(t.match.toAct, "fold");
  for (const h of t.record().hands) assert(!h.cards, "hidden cards were kept");
  while (!t.match.matchOver) { if (t.match.handOver) t.deal(); const l = t.match.legal(); t.act(t.match.toAct, l.raise_to ? "all_in" : l.call ? "call" : "check"); }
  t.rematch(); t.say(E.HUMAN, "second match");
  const again = new E.Table(["laugh"]); again.load(t.save());
  assert.notStrictEqual(again.id, first); assert.strictEqual(again.id, t.id);
  assert.deepStrictEqual(again.notebook().talk.map(m => m.talk.map(l => l.text)), [["first match", "hi"], ["second match"]]);
  const news = again.aiNews();
  assert(JSON.stringify(news.past_matches).includes("first match")); assert(["human", "ai"].includes(news.past_matches[0].winner));
  assert.deepStrictEqual(again.record().your_own_cards.at(-1).cards, again.match.holes[E.AI]);
  assert(!("books" in again.record()) && !JSON.stringify(again.record().hands).includes(JSON.stringify(again.match.holes[E.HUMAN])), "hidden cards were kept");
  const old = JSON.parse(t.save()); for (const k of ["mine", "played", "past", "id", "trouble", "winner"]) delete old[k]; // a match saved by an older page
  const late = new E.Table(["laugh"]); late.load(JSON.stringify(old)); assert.deepStrictEqual(late.record().your_own_cards, [{ hand: 1, cards: late.match.holes[E.AI] }]); late.start();
  assert.strictEqual(late.past[0].talk[0].text, "second match");
}
console.log(positions);
