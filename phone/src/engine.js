/* The same rules as cards.py, game.py and the match part of table.py, for a page with no server.
   tests/test_phone.py replays random hands through both and demands equal answers. */
const Engine = (() => {
const RANKS = "23456789TJQKA", DECK = [...RANKS].flatMap(r => [..."shdc"].map(s => r + s));
const HUMAN = 0, AI = 1, SEATS = ["human", "ai"], STREETS = ["preflop", "flop", "turn", "river"], BOARD = [0, 3, 4, 5];
const WORDS = ["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "jack", "queen", "king", "ace"];
const FACE = { T: "10", J: "jack", Q: "queen", K: "king", A: "ace" }, MADE = { 0: 1, 1: 2, 2: 4, 3: 3, 7: 4 };
const rk = c => RANKS.indexOf(c[0]), many = v => WORDS[v] + (WORDS[v] === "six" ? "es" : "s");
const cmp = (a, b) => { for (let i = 0; i < Math.min(a.length, b.length); i++) if (a[i] !== b[i]) return a[i] - b[i]; return a.length - b.length; };
const same = (a, b) => cmp(a, b) === 0, clone = x => JSON.parse(JSON.stringify(x));
function* combos(list, k, from = 0, got = []) { if (got.length === k) { yield got; return; } for (let i = from; i <= list.length - (k - got.length); i++) yield* combos(list, k, i + 1, [...got, list[i]]); }

function rankFive(cards) {
  const values = cards.map(rk).sort((a, b) => b - a), count = new Map;
  for (const v of values) count.set(v, (count.get(v) || 0) + 1);
  const groups = [...count.keys()].sort((a, b) => count.get(b) - count.get(a) || b - a), shape = [...count.values()].sort((a, b) => b - a);
  const flush = new Set(cards.map(c => c[1])).size === 1;
  let straight = null;
  if (count.size === 5) { if (values[0] - values[4] === 4) straight = values[0]; else if (values.join() === "12,3,2,1,0") straight = 3; }
  if (flush && straight !== null) return [8, straight];
  if (shape[0] === 4) return [7, ...groups];
  if (shape[0] === 3 && shape[1] === 2) return [6, ...groups];
  if (flush) return [5, ...values];
  if (straight !== null) return [4, straight];
  if (shape[0] === 3) return [3, ...groups];
  if (shape[0] === 2 && shape[1] === 2) return [2, ...groups];
  if (shape[0] === 2) return [1, ...groups];
  return [0, ...values];
}
function bestFive(cards) { let best = null, top = null; for (const five of combos(cards, 5)) { const r = rankFive(five); if (!top || cmp(r, top) > 0) { top = r; best = five; } } return best; }
const bestHand = cards => rankFive(bestFive(cards));
function describe(r) {
  const one = r.slice(1).map(v => WORDS[v]), all = r.slice(1).map(many), a = ["ace", "eight"].includes(one[0]) ? "an" : "a", two = all[Math.min(1, all.length - 1)];
  return [`${one[0]} high`, `a pair of ${all[0]}`, `two pair, ${all[0]} and ${two}`, `three ${all[0]}`, `${a} ${one[0]}-high straight`, `${a} ${one[0]}-high flush`,
    `a full house, ${all[0]} full of ${two}`, `four ${all[0]}`, r[1] === 12 ? "a royal flush" : `${a} ${one[0]}-high straight flush`][r[0]];
}
function madeHand(cards) {
  if (cards.length < 5) {
    const [high, low] = [...cards].sort((a, b) => rk(b) - rk(a)), rank = [high[0] === low[0] ? 1 : 0, rk(high)];
    return { name: describe(rank), cards: rank[0] ? [high, low] : [high] };
  }
  const five = bestFive(cards), rank = rankFive(five);
  if (!(rank[0] in MADE)) return { name: describe(rank), cards: five };
  const values = rank[0] === 2 ? rank.slice(1, 3) : rank.slice(1, 2);
  return { name: describe(rank), cards: five.filter(c => values.includes(rk(c))).slice(0, MADE[rank[0]]) };
}
function kicker(w, l) {
  const made = { 0: 1, 1: 1, 2: 2, 3: 1, 7: 1 }[w[0]];
  if (made === undefined || w[0] !== l[0] || !same(w.slice(1, 1 + made), l.slice(1, 1 + made))) return null;
  for (let i = 1 + made; i < w.length; i++) if (w[i] !== l[i]) return FACE[RANKS[w[i]]] || RANKS[w[i]];
  return null;
}
function winningCards(winner, loser) {
  const lit = madeHand(winner).cards, k = kicker(bestHand(winner), bestHand(loser));
  if (k) lit.push(...bestFive(winner).filter(c => (FACE[c[0]] || c[0]) === k && !lit.includes(c)).slice(0, 1));
  return lit;
}
function why(w, l) {
  if (w[0] !== l[0]) return null;
  if (w[0] === 6) return w[1] !== l[1] ? `Three ${many(w[1])} beat three ${many(l[1])}. The pair counts only when the threes are equal.`
    : `The threes are equal, so the pair decides: ${many(w[2])} over ${many(l[2])}.`;
  if (w[0] === 2 && w[1] !== l[1]) return `The higher pair is compared first: ${many(w[1])} over ${many(l[1])}.`;
  if (w[0] === 2 && w[2] !== l[2]) return `The higher pairs are equal, so the second pair decides: ${many(w[2])} over ${many(l[2])}.`;
  if (w[0] === 5) { const i = w.findIndex((v, n) => n && v !== l[n]); return `Two flushes: the highest card that differs decides, ${WORDS[w[i]]} over ${WORDS[l[i]]}.`; }
  return null;
}
/* A fair shuffle from the browser's cryptographic randomness. */
function below(n) { const top = 2 ** 32 - 2 ** 32 % n, box = new Uint32Array(1); do crypto.getRandomValues(box); while (box[0] >= top); return box[0] % n; }
function shuffled() { const d = [...DECK]; for (let i = d.length - 1; i > 0; i--) { const j = below(i + 1); [d[i], d[j]] = [d[j], d[i]]; } return d; }

class Illegal extends Error {}
const no = text => { throw new Illegal(text); };

class Match {
  constructor(stack = 1000, small = 10, perLevel = 10) {
    if (small < 1 || stack < small * 4) no("The starting stack must be at least 4 small blinds.");
    Object.assign(this, { stacks: [stack, stack], firstBlind: small, perLevel, button: below(2), hand: 0, handsWon: [0, 0], handOver: true, result: null, log: [], board: [],
      holes: [[], []], bets: [0, 0], pot: 0, street: 0, toAct: null, big: small * 2, minRaise: small * 2, shown: new Set, deck: [], acted: new Set });
  }
  get matchOver() { return this.handOver && Math.min(...this.stacks) === 0; }
  deal(deck = shuffled()) {
    if (!this.handOver) no("The current hand is not finished.");
    if (this.matchOver) no("The match is over. Start a new one.");
    if (this.hand) this.button = 1 - this.button;
    this.hand++;
    const small = this.firstBlind * 2 ** Math.floor((this.hand - 1) / this.perLevel);
    this.big = this.minRaise = small * 2; this.deck = deck;
    this.holes = [[deck[0], deck[2]], [deck[1], deck[3]]];
    Object.assign(this, { board: [], bets: [0, 0], pot: 0, street: 0, acted: new Set, log: [], handOver: false, shown: new Set, result: null });
    const b = this.button, o = 1 - b;
    this.pay(b, small); this.pay(o, this.big); this.toAct = b;
    if (this.stacks[b] === 0 || (this.stacks[o] === 0 && this.bets[b] >= this.bets[o])) this.closeStreet();
  }
  pay(seat, amount) { amount = Math.min(amount, this.stacks[seat]); this.stacks[seat] -= amount; this.bets[seat] += amount; }
  legal() {
    if (this.handOver || this.toAct === null) return {};
    const me = this.toAct, other = 1 - me, top = Math.max(...this.bets), owed = top - this.bets[me], all = this.bets[me] + this.stacks[me];
    const moves = owed ? { fold: true, call: Math.min(owed, this.stacks[me]) } : { check: true };
    if (this.stacks[other] > 0 && all > top) moves.raise_to = { min: Math.min(top + this.minRaise, all), max: all };
    return moves;
  }
  act(seat, action, amount = 0) {
    if (this.handOver) no("The hand is over.");
    if (seat !== this.toAct) no("It is not your turn.");
    const moves = this.legal(), other = 1 - seat;
    if (action === "all_in") {
      if (moves.raise_to) { action = "raise"; amount = moves.raise_to.max; }
      else if ("call" in moves) action = "call";
      else no("There is nothing to put in: your opponent is already all-in.");
    }
    if (action === "fold") {
      if (!moves.fold) no("Nothing to fold to. Check instead.");
      this.write(seat, "fold", 0);
      const extra = this.bets[other] - this.bets[seat];
      this.stacks[other] += extra; this.bets[other] -= extra; this.pot += this.bets[0] + this.bets[1]; this.bets = [0, 0];
      return this.finish(other, "fold");
    }
    if (action === "check") { if (!moves.check) no(`You cannot check, there are ${moves.call} chips to call.`); }
    else if (action === "call") { if (!("call" in moves)) no("There is nothing to call. Check instead."); this.pay(seat, moves.call); }
    else if (action === "raise") {
      const lim = moves.raise_to;
      if (!lim) no("You cannot raise here.");
      if (!(amount >= lim.min && amount <= lim.max)) no(`Raise to a total between ${lim.min} and ${lim.max}.`);
      this.minRaise = Math.max(this.minRaise, amount - Math.max(...this.bets));
      this.pay(seat, amount - this.bets[seat]); this.acted = new Set;
    } else no("Unknown action. Use fold, check, call, raise or all_in.");
    this.write(seat, action, this.bets[seat]); this.acted.add(seat);
    const nobody = [0, 1].some(s => this.stacks[s] === 0 && this.bets[s] <= this.bets[1 - s]);
    if (this.acted.size === 2 || nobody) this.closeStreet(); else this.toAct = other;
  }
  closeStreet() {
    const extra = this.bets[0] - this.bets[1];
    if (extra) { const rich = extra > 0 ? HUMAN : AI; this.stacks[rich] += Math.abs(extra); this.bets[rich] -= Math.abs(extra); }
    this.pot += this.bets[0] + this.bets[1]; this.bets = [0, 0]; this.acted = new Set; this.minRaise = this.big;
    const allIn = Math.min(...this.stacks) === 0;
    while (this.street < 3) {
      this.street++; this.board = this.deck.slice(4, 4 + BOARD[this.street]);
      this.log.push({ street: STREETS[this.street], board: [...this.board] });
      if (!allIn) { this.toAct = 1 - this.button; return; }
    }
    const ranks = this.holes.map(h => bestHand([...h, ...this.board])), c = cmp(ranks[0], ranks[1]), winner = c === 0 ? null : c > 0 ? HUMAN : AI;
    this.shown = new Set([HUMAN, AI]);
    this.finish(winner, "showdown", ranks.map(describe));
    if (winner !== null) {
      const k = kicker(ranks[winner], ranks[1 - winner]), reason = k ? null : why(ranks[winner], ranks[1 - winner]);
      if (k) this.result.kicker = k; else if (reason) this.result.why = reason;
    }
  }
  show(seat) {
    if (!this.handOver || !this.hand) no("You can only show your cards after the hand is over.");
    if (this.shown.has(seat)) no("Your cards are already face up.");
    this.shown.add(seat);
  }
  finish(winner, how, names) {
    if (winner === null) { const half = Math.floor(this.pot / 2); this.stacks[0] += half; this.stacks[1] += half; this.stacks[1 - this.button] += this.pot % 2; }
    else { this.stacks[winner] += this.pot; this.handsWon[winner]++; }
    this.result = { winner: winner === null ? "tie" : SEATS[winner], how, pot: this.pot };
    if (names) this.result.hands = { human: names[0], ai: names[1] };
    this.pot = 0; this.toAct = null; this.handOver = true;
  }
  write(seat, action, total) { this.log.push({ player: SEATS[seat], action, street_total: total }); }
  view(seat) {
    const two = a => ({ human: a[0], ai: a[1] }), other = 1 - seat;
    const seen = { hand: this.hand, blinds: [this.big / 2, this.big], street: STREETS[this.street], button: SEATS[this.button], your_cards: [...this.holes[seat]], board: [...this.board],
      pot: this.pot + this.bets[0] + this.bets[1], bets: two(this.bets), stacks: two(this.stacks), hands_won: two(this.handsWon), to_act: this.toAct === null ? null : SEATS[this.toAct],
      log: clone(this.log), hand_over: this.handOver, match_over: this.matchOver, result: clone(this.result) };
    if (this.toAct === seat) seen.your_moves = this.legal();
    if (this.handOver) seen.you_showed = this.shown.has(seat);
    if (this.shown.has(other)) seen.opponent_cards = [...this.holes[other]];
    return seen;
  }
}

/* My share of the pot if all cards come, against known cards. */
function equity(mine, board, theirs) {
  const known = new Set([...mine, ...board, ...theirs]), deck = DECK.filter(c => !known.has(c)), missing = 5 - board.length;
  let score = 0, n = 0;
  const one = draw => { const c = cmp(bestHand([...mine, ...board, ...draw]), bestHand([...theirs, ...board, ...draw])); score += c > 0 ? 1 : c === 0 ? .5 : 0; n++; };
  if (missing <= 2) for (const draw of combos(deck, missing)) one(draw);
  else for (let i = 0; i < 1200; i++) { const d = [...deck]; for (let j = 0; j < missing; j++) { const k = j + below(d.length - j); [d[j], d[k]] = [d[k], d[j]]; } one(d.slice(0, missing)); }
  return score / n;
}
function allInOdds(holes, board, log) {
  let size = 0, start = 0;
  for (const e of log) if ("street" in e) size = e.board.length; else start = size;
  return (board.length === 5 ? [0, 3, 4].filter(n => start <= n) : []).map(n => { const s = Math.round(equity(holes[0], board.slice(0, n), holes[1]) * 100); return { cards: n, human: s, ai: 100 - s }; });
}

const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10);

const ABOUT = "This is a poker match between the human (seat human) and Claude (seat ai). If you are Claude and the human talks to you about it, you were that player: speak as I, about what really happened here. "
  + "your_own_cards are the cards you held. Cards that were not shown are your secret: tell them only if the human asks after the hand is over, and never during a hand that is still running (the last one, if it has no result). "
  + "You never saw the human's cards unless they are in hands[].cards. Your reasons were not written down, so say so if you only guess why you made a move. "
  + "Talk like a friend after a poker game, in the human's language, not about this record or its fields. If a hand's cards are missing here, just say you do not remember them.";
class Table {
  constructor(emotes) { this.emotes = emotes; this.match = null; this.talk = []; this.history = []; this.books = []; this.series = { human: 0, ai: 0 }; this.number = 0; this.odds = []; this.best = {}; this.read = 0; this.began = 0; this.past = []; this.trouble = []; this.quiet = 2; this.mine = []; this.played = 0; this.id = newId(); }
  now() { return performance.now() / 1000; }
  start(stack = 1000, small = 10) { this.archive(); this.settings = [stack, small]; this.match = new Match(stack, small); Object.assign(this, { talk: [], history: [], books: [], read: 0, sawShow: false, sawHand: 0 }); this.number++; this.deal(); }
  /* Table talk outlives the match. */
  archive() {
    if (this.talk.length) this.past = [...this.past, { hands: this.history.length, winner: this.winner, talk: this.talk }].slice(-50);
    this.id = newId(); this.trouble = []; this.mine = []; this.winner = null;
  }
  rematch() { if (!this.match?.matchOver) no("The match is not over yet."); this.start(...this.settings); this.again = true; }
  deal(deck) {
    const m = this.match, before = { human: m.stacks[0], ai: m.stacks[1] };
    m.deal(deck); this.sawShow = false; this.odds = []; this.best = {};
    this.mine.push({ hand: m.hand, cards: [...m.holes[1]] }); this.played = Date.now();
    this.books.push({ hand: m.hand, before, cards: [...m.holes[0]] }); this.began = this.now(); this.remember();
  }
  act(seat, action, amount) {
    const m = this.match, n = m.log.length; m.act(seat, action, amount); this.played = Date.now(); if (seat === AI) this.quiet++;
    const now = this.now(); m.log[n].seconds = Math.round((now - this.began) * 10) / 10; this.began = now; this.remember();
  }
  ready() { const m = this.match, turn = [this.number, m.hand, m.log.length].join(), now = this.now(); if (m.toAct === HUMAN && this.readyFor !== turn && now - this.began < 4) this.began = now; this.readyFor = turn; }
  show(seat) { const m = this.match; m.show(seat); const h = this.history.at(-1); (h.cards ||= {})[SEATS[seat]] = [...m.holes[seat]]; (h.shown_by_choice ||= []).push(SEATS[seat]); }
  remember() {
    const m = this.match; if (!m.handOver || !m.result) return;
    const h = { hand: m.hand, ...m.result, board: [...m.board], log: m.log };
    if (m.shown.size) h.cards = { human: [...m.holes[0]], ai: [...m.holes[1]] };
    this.history.push(h);
    const b = this.books.at(-1); b.how = m.result.how; b.net = m.stacks[0] - b.before.human;
    if (m.result.how === "showdown") {
      const all = m.holes.map(x => [...x, ...m.board]); this.odds = allInOdds(m.holes, m.board, m.log);
      this.best = { human: madeHand(all[0]).cards, ai: madeHand(all[1]).cards };
      if (m.result.winner !== "tie") { const w = SEATS.indexOf(m.result.winner); this.best[m.result.winner] = winningCards(all[w], all[1 - w]); }
    }
    if (m.matchOver) { this.winner = SEATS[m.stacks.indexOf(Math.max(...m.stacks))]; this.series[this.winner]++; }
  }
  scouting() {
    const moves = this.history.flatMap(h => h.log); if (!this.match.handOver) moves.push(...this.match.log);
    return Object.fromEntries(SEATS.map(seat => [seat, Object.fromEntries(["fold", "check", "call", "raise"].map(a => [a, moves.filter(e => e.player === seat && e.action === a).map(e => e.seconds)]).filter(([, t]) => t.length)
      .map(([a, t]) => [a, { times: t.length, avg_seconds: Math.round(t.reduce((x, y) => x + y, 0) / t.length * 10) / 10 }]))]));
  }
  seen(last = 12) { return clone(this.history.filter(h => h.cards).slice(-last)); }
  say(seat, text, emote) { text = String(text || "").split(/\s+/).join(" ").trim().slice(0, 280); if (seat === AI && text) this.quiet = 0; emote = this.emotes.includes(emote) ? emote : ""; if (text || emote) this.played = Date.now(), this.talk.push({ from: SEATS[seat], text, ...(emote && { emote }), ...(this.match && { hand: this.match.hand }) }); }
  holding(seat) { const m = this.match; return m.handOver ? null : madeHand([...m.holes[seat], ...m.board]); }
  humanView() {
    const m = this.match; if (!m) return { waiting: true };
    return { ...m.view(HUMAN), your_hand: this.holding(HUMAN), talk: this.talk.slice(-30), talk_count: this.talk.length, scouting: this.scouting(), match: this.number,
      turn_seconds: Math.round((this.now() - this.began) * 10) / 10, blinds_double_in: m.perLevel - (m.hand - 1) % m.perLevel, ai_away: false, series: { ...this.series },
      odds: this.odds, best: this.best, books_open: false, no_books: true, coach: null, lessons: { titles: [], finished: [] } };
  }
  /* What the AI player remembers, for the human's own Claude to read in a chat: talk, moves, cards that were face up and the AI's own cards.
     The human's cards are here only if the AI saw them. */
  record() {
    const m = this.match, hands = this.history.map(h => h);
    if (m && !m.handOver) hands.push({ hand: m.hand, board: m.board, log: m.log });
    return clone({ about: ABOUT, played_at: new Date(this.played).toISOString(), blinds: m && [m.big / 2, m.big], stacks: m && { human: m.stacks[0], ai: m.stacks[1] }, match_over: !!m?.matchOver,
      talk: this.talk, hands, your_own_cards: this.mine, series: this.series, winner: this.winner ?? null, trouble: this.trouble });
  }
  notebook() { return { talk: [...this.past, { hands: this.history.length, talk: this.talk }], seen: this.seen(), hands: this.books.filter(b => b.how).map(b => ({ hand: b.hand, net: b.net, how: b.how, cards: b.cards })) }; }
  /* Phones drop a page that waits in the background, so the match can be kept and picked up again. */
  save() { const { match: m, emotes, ...rest } = this; return JSON.stringify({ ...rest, match: m && { ...m, shown: [...m.shown], acted: [...m.acted] } }); }
  load(text) {
    const { match, ...rest } = JSON.parse(text);
    this.match = Object.assign(Object.create(Match.prototype), match, { shown: new Set(match.shown), acted: new Set(match.acted) });
    Object.assign(this, rest, { began: this.now(), readyFor: null });
    if (this.match && !this.mine.some(x => x.hand === this.match.hand)) this.mine.push({ hand: this.match.hand, cards: [...this.match.holes[1]] }); // saved by an older page
    const h = this.history.at(-1); if (h && h.hand === this.match.hand && this.match.handOver) h.log = this.match.log;
  }
  /* What Claude is told when it has something to answer, or null. Never the human's cards, unless they are face up. */
  aiNews() {
    const m = this.match; if (!m) return null;
    const news = this.talk.slice(this.read).filter(t => t.from === "human"), showed = m.handOver && m.shown.has(HUMAN) && !this.sawShow;
    if (m.toAct !== AI && !news.length && !showed) return null;
    this.read = this.talk.length; if (showed) this.sawShow = true;
    const t = { ...m.view(AI), matches_won: { ...this.series } }, mine = this.holding(AI); if (mine) t.your_hand = mine.name;
    if (showed && m.result.how === "fold") t.news = "The human chose to show you their cards. Ask yourself why.";
    if (this.again) { this.again = false; t.news = "The human asked for a rematch. This is a new match."; }
    if (news.length) { t.table_talk_from_human = news.map(x => x.text).filter(Boolean); t.human_emotes = news.map(x => x.emote).filter(Boolean); }
    const call = t.your_moves?.call; // the human's screen shows the same number
    if (call) { const pot = t.pot - Math.max(0, t.bets.human - t.bets.ai - call); t.price = `${call} to call: right if you win more than ${Math.round(100 * call / (pot + call))}% of the time`; }
    const owed = []; // what the human wrote since the AI last used words
    for (let i = this.talk.length - 1; i >= 0 && !(this.talk[i].from === "ai" && this.talk[i].text); i--) if (this.talk[i].from === "human" && this.talk[i].text) owed.unshift(this.talk[i].text);
    return { table: t, ...(owed.length && { not_answered_yet: owed.slice(-8), must_answer: news.some(x => /[?؟？]/.test(x.text)) || (news.some(x => x.text) && owed.length > 1) }), may_talk: !!(news.length || showed || this.quiet >= 2), scouting: this.scouting(), hands_with_cards_shown: this.seen(6), earlier_talk: this.talk.slice(-30),
      past_matches: this.past.slice(-3).map(p => ({ hands: p.hands, winner: p.winner || "not finished", last_talk: p.talk.slice(-12) })) };
  }
}
return { Match, Table, Illegal, HUMAN, AI, madeHand, winningCards, allInOdds };
})();
if (typeof module !== "undefined") module.exports = Engine;
