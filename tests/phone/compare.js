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
console.log(positions);
