"use strict";
const $ = id => document.getElementById(id), root = document.body, SEATS = ["human", "ai"];
const other = s => s === "human" ? "ai" : "human", side = s => s === "human" ? 0 : 1;
const store = { get: k => localStorage.getItem("npp-" + k) === "1", set: (k, v) => localStorage.setItem("npp-" + k, v ? "1" : "0") };
const calm = matchMedia("(prefers-reduced-motion:reduce)");
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

/* ---- cards ---- */
const NAME = { s: "spades", h: "hearts", d: "diamonds", c: "clubs" }, RANK = { T: "10", J: "jack", Q: "queen", K: "king", A: "ace" };
const PIP = {
  s: "M12 1C9 6 2 9.5 2 15a5 5 0 0 0 8.6 3.4C10.4 20.5 9.5 22 8 23h8c-1.5-1-2.4-2.5-2.6-4.6A5 5 0 0 0 22 15C22 9.5 15 6 12 1z",
  h: "M12 22C5 16.5 1.5 12.5 1.5 8A5.5 5.5 0 0 1 12 5.5 5.5 5.5 0 0 1 22.5 8c0 4.5-3.5 8.500-10.5 14z",
  d: "M12 1l8.5 11L12 23 3.500 12z",
  c: "M12 1.5a5 5 0 0 0-4.300 7.500A5 5 0 1 0 10.700 17c-.2 2.500-1.200 4.500-2.700 6h8c-1.500-1.500-2.500-3.500-2.700-6A5 5 0 1 0 16.300 9 5 5 0 0 0 12 1.500z",
};
const pip = s => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${PIP[s]}"/></svg>`;
const rank = c => c[0] === "T" ? "10" : c[0];
function face(card, code) {
  const f = card.querySelector(".f");
  card.dataset.code = code || "";
  f.className = "f" + (code ? " su-" + code[1] : "");
  f.innerHTML = code ? `<b>${rank(code)}</b>${pip(code[1])}` : "";
  card.setAttribute("aria-label", code ? `${RANK[code[0]] || code[0]} of ${NAME[code[1]]}` : "face-down card");
}
function makeCard(code, down) {
  const c = el("div", "cd" + (down ? " down" : ""));
  c.setAttribute("role", "img");
  c.innerHTML = `<div class="in"><div class="f"></div><div class="k"></div></div>`;
  face(c, code);
  return c;
}
const mini = cards => { const m = el("span", "mini"); for (const c of cards || []) { const i = el("i", "su-" + c[1]); i.innerHTML = rank(c) + pip(c[1]); i.title = `${RANK[c[0]] || c[0]} of ${NAME[c[1]]}`; m.append(i); } return m; };

/* ---- chips ---- */
const KINDS = [[1000, "#14213D", "#FFC933"], [500, "#7A3FF2", "#fff"], [100, "#FF5438", "#fff"], [25, "#17B890", "#fff"], [10, "#5B6CFF", "#fff"], [1, "#fff", "#5B6CFF"]];
function column(color, dash, n) {
  let s = "";
  for (let i = 0; i < n; i++) {
    const y = 46 - i * 6;
    s += `<path d="M3 ${y}v6a17 7 0 0 0 34 0v-6z" fill="${color}"/><path d="M12 ${y + 7}v5M20 ${y + 8.5}v5M28 ${y + 7}v5" stroke="${dash}" stroke-width="4"/><ellipse cx="20" cy="${y}" rx="17" ry="7" fill="${color}"/>`;
  }
  return `<svg viewBox="0 0 40 60" aria-hidden="true"><g stroke="#14213D" stroke-width="2.600">${s}<ellipse cx="20" cy="${46 - (n - 1) * 6}" rx="9" ry="3.400" fill="${dash}" stroke-width="1.600"/></g></svg>`;
}
function pile(amount) {
  let html = "", shown = 0;
  for (const [value, color, dash] of KINDS) {
    const n = Math.min(6, Math.floor(amount / value));
    amount -= Math.floor(amount / value) * value;
    if (n && shown < 4) { html += column(color, dash, n); shown++; }
  }
  return html;
}

/* ---- motion ---- */
let skip = false, wake = new Set();
const pace = () => calm.matches || skip ? 0 : $("quick").checked ? .4 : 1;
const sleep = ms => new Promise(done => { const w = ms * pace(); if (w < 5) return done(); const go = () => { clearTimeout(t); wake.delete(go); done(); }, t = setTimeout(go, w); wake.add(go); });
const hurry = () => { skip = true; for (const go of [...wake]) go(); };
function move(node, frames, ms, easing = "cubic-bezier(.25,.9,.35,1)", delay = 0) {
  const p = pace(); if (!p || document.hidden) return Promise.resolve();
  const end = node.animate(frames, { duration: ms * p, delay: delay * p, easing, fill: "backwards" }).finished.catch(() => {});
  // A browser that stops drawing never ends an animation, and the buttons wait for it. So the clock can end it too.
  return Promise.race([end, new Promise(r => setTimeout(r, (ms + delay) * p + 500))]);
}
const mid = n => { const r = n.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
function fly(from, to, amount) {
  if (!pace() || document.hidden) return Promise.resolve();
  const [ax, ay] = Array.isArray(from) ? from : mid(from), [bx, by] = mid(to), n = Math.min(7, 2 + Math.floor(Math.log10(Math.max(1, amount)) * 1.7));
  const kind = KINDS.find(k => amount >= k[0]) || KINDS[5], all = [];
  for (let i = 0; i < n; i++) {
    const c = el("div", "fly"); c.innerHTML = column(kind[1], kind[2], 1); $("stage").append(c);
    const w = c.offsetWidth / 2, h = c.offsetHeight / 2, j = () => (Math.random() - .5) * w * 1.6, sx = j(), sy = j();
    all.push(move(c, [{ transform: `translate(${ax - w + sx}px,${ay - h + sy}px)` }, { transform: `translate(${(ax + bx) / 2 - w + sx}px,${Math.min(ay, by) - h * 1.5 + sy}px) rotate(${sx * 3}deg)`, offset: .5 }, { transform: `translate(${bx - w}px,${by - h}px)` }], 330, "ease-in-out", i * 24).then(() => c.remove()));
  }
  return Promise.all(all);
}
const jolt = () => { if (calm.matches) return; root.classList.remove("hit"); void root.offsetWidth; root.classList.add("hit"); };
let rains = 0;
function rain() {
  if (calm.matches) return; const id = ++rains;
  const c = $("rain"), g = c.getContext("2d"), k = devicePixelRatio || 1, w = c.width = c.offsetWidth * k, h = c.height = c.offsetHeight * k, r = Math.min(w, h) * .026;
  const bits = Array.from({ length: 80 }, () => ({ x: Math.random() * w, y: -Math.random() * h * 1.3, v: h * (.45 + Math.random() * .4), a: Math.random() * 6, s: 3 + Math.random() * 5, c: KINDS[Math.random() * 6 | 0] }));
  let last = 0, start = 0;
  requestAnimationFrame(function draw(t) {
    start ||= t; const dt = Math.min(.05, (t - (last || t)) / 1000); last = t; g.clearRect(0, 0, w, h); let left = false;
    for (const b of bits) { b.y += b.v * dt; b.a += b.s * dt; if (b.y > h + r * 2) continue; left = true; g.save(); g.translate(b.x, b.y); g.scale(1, Math.max(.16, Math.abs(Math.cos(b.a)))); g.lineWidth = r * .22; g.strokeStyle = "#14213D"; g.fillStyle = b.c[1]; g.beginPath(); g.arc(0, 0, r, 0, 7); g.fill(); g.stroke(); g.fillStyle = b.c[2]; g.beginPath(); g.arc(0, 0, r * .5, 0, 7); g.fill(); g.restore(); }
    if (left && t - start < 7000 && id === rains) requestAnimationFrame(draw); else g.clearRect(0, 0, w, h);
  });
}

/* ---- the table ---- */
const guy = makeCharacter($("guy")), me = makeCharacter($("me"), { skin: "#FF9A3D", shade: "#E97A1C", hat: "cap" });
makeCharacter($("emoteb"), { skin: "#FF9A3D", shade: "#E97A1C", hat: "cap" }).still("laugh");
let T = null, shown = null, waitingFor = null, running = false, last = "", busy = false, since = 0, sizedFor = "", bet = 0, posts = 0, autoTimer = 0, saidAt = 0, note = "";
let V = { stacks: { human: 0, ai: 0 }, bets: { human: 0, ai: 0 }, pot: 0 };
const fmt = n => $("inbb").checked && T?.blinds ? (Math.round(n / T.blinds[1] * 10) / 10).toLocaleString("en") + " BB" : Math.round(n).toLocaleString("en");
const slots = Array.from({ length: 5 }, () => { const s = el("div", "slot"); $("board").append(s); return s; });

function money() {
  for (const s of SEATS) {
    const i = side(s), b = $("b" + i), n = V.bets[s];
    $("s" + i).textContent = fmt(V.stacks[s]);
    if (b.dataset.n !== n + "/" + fmt(n)) { b.dataset.n = n + "/" + fmt(n); b.innerHTML = n ? `<span class="pile">${pile(n)}</span><b>${fmt(n)}</b>` : ""; }
  }
  const p = $("pot"), all = V.pot + V.bets.human + V.bets.ai;
  p.style.visibility = all ? "" : "hidden"; p.lastElementChild.textContent = "Pot " + fmt(all);
  if (p.dataset.n !== String(V.pot)) { p.dataset.n = V.pot; p.firstElementChild.innerHTML = pile(V.pot); }
}
const lastMove = (s, text) => $("l" + side(s)).textContent = text;
function hands(id, cards) {
  const box = $(id); box.classList.remove("gone", "open");
  if (box.children.length !== 2) box.replaceChildren(makeCard("", true), makeCard("", true));
  [...box.children].forEach((c, i) => { const code = cards ? cards[i] : ""; if (c.dataset.code !== code) face(c, code); c.classList.toggle("down", !code); c.classList.remove("lit", "dim", "made"); });
}
function board(cards) { slots.forEach((s, i) => { const code = cards[i], c = s.firstChild; if (!code) s.replaceChildren(); else if (!c || c.dataset.code !== code) s.replaceChildren(makeCard(code)); else c.classList.remove("down", "lit", "dim", "made"); }); }
function status(main, small, big) { const s = $("status"); s.className = big ? "big" : ""; s.replaceChildren(document.createTextNode(main)); if (small) s.append(el("small", "", small)); }
function slam(text, small) { const s = $("slam"); s.innerHTML = ""; if (!text) return; s.append(text, el("small", "", small || "")); move(s, [{ transform: "rotate(-7deg) scale(3.4)", opacity: 0 }, { transform: "rotate(-7deg) scale(.92)", opacity: 1, offset: .7 }, { transform: "rotate(-7deg) scale(1)" }], 300, "ease-in"); }

function verdict(t) {
  const r = t.result, you = r.winner === "human";
  const main = r.winner === "tie" ? `Split pot, ${fmt(r.pot)}` : `${you ? "You win" : "Your AI wins"} ${fmt(r.pot)}`;
  let small = "";
  if (r.how === "fold") small = you ? (t.opponent_cards ? "It folded, and chose to show you these cards." : "It folded.") : t.opponent_cards ? "You folded. It chose to show you these cards." : "You folded.";
  else if (r.winner === "tie") small = `You both have ${r.hands.human}.`;
  else { const w = r.hands[r.winner], l = r.hands[other(r.winner)]; small = r.why ? r.why : r.kicker ? `You both have ${w}. The ${r.kicker} kicker decided it.` : w === l ? `You both have ${w}, ${you ? "yours is" : "its is"} higher.` : `${cap(w)} beats ${l}.`; }
  if (r.how === "fold" && t.you_showed) small += " You showed your cards.";
  return [main, small, true];
}
const cap = s => s[0].toUpperCase() + s.slice(1);
function idleStatus(t) {
  if (t.hand_over) return verdict(t);
  if (t.to_act === "ai") return t.ai_away ? ["Your AI has stopped playing", "Write “your turn” to it in the chat."] : [`Your AI is thinking  ${clock()}`];
  const call = t.your_moves?.call;
  return [`Your turn  ${clock()}`, call ? `${fmt(call)} to call. You need to win ${Math.round(100 * call / (contest(t) + call))}% of the time.` : ""];
}
/** The pot I can actually win: chips I could never match are not in it. */
const contest = t => t.pot - Math.max(0, t.bets.ai - t.bets.human - (t.your_moves?.call || 0));
const clock = () => Math.max(0, Math.floor((performance.now() - since) / 1000)) + "s";

function controls(t) {
  const m = t.your_moves, r = m && m.raise_to;
  root.classList.toggle("done", t.hand_over); $("acts").hidden = t.hand_over; $("next").hidden = !t.hand_over || t.match_over;
  $("sizes").hidden = !r; root.classList.toggle("sizing", !!r);
  $("fold").disabled = !(m && m.fold); $("call").disabled = !m; $("raise").disabled = !r;
  $("call").textContent = m && m.call ? "Call " + fmt(m.call) : "Check";
  $("show").hidden = t.result?.how === "showdown"; $("show").disabled = t.you_showed; $("show").textContent = t.you_showed ? "Cards shown" : "Show my cards";
  if (r) {
    const key = t.match + ":" + t.hand + ":" + t.log.length;
    if (key !== sizedFor) { sizedFor = key; presets(t); size(r.min); }
  }
  label();
  for (const s of SEATS) $("t" + side(s)).classList.toggle("on", t.to_act === s);
}
/** What a raise must reach by the rules, also when you do not have it: the last bet, plus at least as much again. */
function smallestRaise(t) {
  let top = t.blinds[1], by = top;
  for (const e of t.log) if (!e.player) { top = 0; by = t.blinds[1]; } else if (e.action === "raise") { by = Math.max(by, e.street_total - top); top = e.street_total; }
  return top + by;
}
function presets(t) {
  const r = t.your_moves.raise_to, bb = t.blinds[1], top = Math.max(t.bets.human, t.bets.ai), call = t.your_moves.call || 0, part = f => top + f * (t.pot + call);
  const list = t.street === "preflop" && top <= bb ? [["2.5 BB", 2.5 * bb], ["3 BB", 3 * bb], ["4 BB", 4 * bb], ["Pot", part(1)]] : [["⅓", part(1 / 3)], ["½", part(.5)], ["¾", part(.75)], ["Pot", part(1)]];
  // Every button is a different legal size. With few chips only all in is left, and then there is nothing to choose.
  const fits = list.map(([name, v]) => [name, Math.round(v)]).filter(([, v]) => v >= r.min && v < r.max), only = r.min >= r.max;
  if (fits.length < list.length && !fits.some(([, v]) => v === r.min)) fits.unshift(["Min", r.min]);
  fits.push(["All in", r.max]);
  $("presets").replaceChildren(...fits.map(([name, v]) => { const b = el("button", "", name); b.type = "button"; b.dataset.v = v; b.onclick = () => size(v); return b; }));
  $("presets").hidden = $("slide").hidden = $("size").hidden = only; $("only").hidden = !only;
  if (only) $("only").textContent = `The smallest raise is to ${fmt(smallestRaise(t))}. You have ${fmt(r.max)}, so you can only raise all in.`;
  $("slide").min = r.min; $("slide").max = r.max;
}
function size(v) {
  const r = T?.your_moves?.raise_to; if (!r) return;
  bet = v = Math.max(r.min, Math.min(r.max, Math.round(v) || r.min)); $("slide").value = v; $("size").value = $("inbb").checked ? fmt(v) : v;
  let hit = false; for (const b of $("presets").children) { const same = !hit && +b.dataset.v === v; b.classList.toggle("sel", same); hit ||= same; }
  label();
}
function label() {
  const m = T?.your_moves, r = m?.raise_to, v = bet;
  $("raise").textContent = !r ? "Raise" : v >= r.max ? "All in " + fmt(r.max) : (m.call || T.bets.human || T.bets.ai ? "Raise to " : "Bet ") + fmt(v);
}

function say(text, ms) { const b = $("bubble"); if (!text) { b.hidden = true; return; } b.hidden = true; b.className = text.length > 60 ? "long" : ""; b.textContent = text; void b.offsetWidth; b.hidden = false; saidAt = performance.now() + (ms || Math.max(6000, text.length * 95)); Sound.play("talk", text); }
let mineTimer = 0;
function talk(t, from) {
  const fresh = from === undefined ? [] : t.talk.slice(Math.max(0, t.talk.length - (t.talk_count - from)));
  for (const x of fresh) {
    if (x.from === "ai") { if (x.text) say(x.text); if (x.emote) { guy.play(x.emote, 3600); Sound.emote(x.emote); } }
    else { if (x.text) { const b = $("mybubble"); b.hidden = true; b.textContent = x.text; void b.offsetWidth; b.hidden = false; clearTimeout(mineTimer); mineTimer = setTimeout(() => b.hidden = true, 4500); } if (x.emote) { me.play(x.emote, 3000); Sound.emote(x.emote); } }
  }
}
function mood(t) { guy.mood(t.hand_over ? "idle" : t.to_act === "ai" ? (t.ai_away ? "sleep" : "ponder") : "watch"); }

/** Put everything where the table says it is. Animations only decorate the way here. */
function paint(t) {
  V = { stacks: { ...t.stacks }, bets: { ...t.bets }, pot: t.result ? t.result.pot : t.pot - t.bets.human - t.bets.ai };
  money(); hands("mine", t.your_cards); hands("his", t.opponent_cards); board(t.board);
  for (const s of SEATS) $("d" + side(s)).hidden = t.button !== s;
  $("info").innerHTML = ""; $("info").append(el("span", "more", `Hand ${t.hand}. `), `Blinds ${t.blinds.join("/")}`, el("div", "more", `Blinds double in ${t.blinds_double_in} ${t.blinds_double_in === 1 ? "hand" : "hands"}`));
  if (t.result) light(t);
  holding(t);
  $("odds").hidden = true; status(...idleStatus(t)); controls(t); mood(t);
}
function light(t) {
  const r = t.result; if (r.how !== "showdown") return;
  const best = new Set(r.winner === "tie" ? [...t.best.human, ...t.best.ai] : t.best[r.winner]);
  for (const c of document.querySelectorAll("#board .cd,#mine .cd,#his .cd")) { const on = best.has(c.dataset.code); c.classList.toggle("lit", on); c.classList.toggle("dim", !on); }
}

/** What you hold right now, for anyone who is still learning the hands. Only on your own screen. */
function holding(t) {
  const h = t.your_hand, on = h && !t.hand_over && $("helper").checked;
  $("made").hidden = !on; if (!on) return;
  $("made").textContent = cap(h.name);
  const made = new Set(h.cards), pair = h.cards.length > 1;
  for (const c of document.querySelectorAll("#board .cd,#mine .cd")) c.classList.toggle("made", pair && made.has(c.dataset.code));
}

/* ---- playing out what happened ---- */
async function newHand(t) {
  clearTimeout(autoTimer); slam(); status(""); $("made").hidden = true; $("next").hidden = true; $("acts").hidden = false; root.classList.remove("done"); $("final").hidden = true; $("odds").hidden = true;
  if (shown && shown.match === t.match && $("mine").children.length) { $("mine").classList.add("gone"); $("his").classList.add("gone"); await sleep(120); }
  board([]);
  const small = Math.min(t.blinds[0], V.stacks[t.button]), o = other(t.button), big = Math.min(t.blinds[1], V.stacks[o]);
  V.pot = 0; V.bets[t.button] = small; V.bets[o] = big; V.stacks[t.button] -= small; V.stacks[o] -= big;
  for (const s of SEATS) { $("d" + side(s)).hidden = t.button !== s; lastMove(s, (t.button === s ? "Small blind " : "Big blind ") + fmt(V.bets[s])); }
  money(); $("mine").replaceChildren(makeCard("", true), makeCard("", true)); $("his").replaceChildren(makeCard("", true), makeCard("", true)); $("mine").className = $("his").className = "cards";
  // It covers its eyes while your cards are on their way.
  guy.play("cover_eyes", 1500 * Math.max(.5, pace()));
  if (pace() && !document.hidden) {
    const [x, y] = mid($("felt")), from = [x, innerHeight * .4];
    const deal = (c, i) => { const [cx, cy] = mid(c); return move(c, [{ transform: `translate(${from[0] - cx + innerWidth * .32}px,${from[1] - cy}px) rotate(70deg) scale(.7)`, opacity: 0 }, { opacity: 1, offset: .2 }, { transform: "none" }], 260, undefined, i * 85); };
    const order = [$("mine").children[0], $("his").children[0], $("mine").children[1], $("his").children[1]];
    order.forEach((c, i) => setTimeout(() => Sound.play("card"), i * 85 * pace()));
    await Promise.all(order.map(deal));
  }
  [...$("mine").children].forEach((c, i) => { face(c, t.your_cards[i]); c.classList.remove("down"); }); Sound.play("flip");
}
async function act(e, t) {
  const s = e.player, i = side(s), before = V.bets[s], added = e.action === "call" || e.action === "raise" ? e.street_total - before : 0, first = Math.max(V.bets.human, V.bets.ai) === 0;
  const word = { fold: "Folds", check: "Checks", call: "Calls " + fmt(added), raise: (first ? "Bets " : "Raises to ") + fmt(e.street_total) }[e.action];
  lastMove(s, `${word}, ${e.seconds}s`); slam();
  if (e.action === "check") { Sound.play("check"); await move($("t" + i), [{ transform: "none" }, { transform: "translateY(.3rem)" }, { transform: "none" }], 140); }
  else if (e.action === "fold") { Sound.play("fold"); if (!(s === "ai" && t.opponent_cards)) $(s === "ai" ? "his" : "mine").classList.add("gone"); await sleep(180); }
  else {
    V.stacks[s] -= added; const all = V.stacks[s] === 0;
    Sound.play("chips", added / t.blinds[1]);
    await fly($("s" + i), $("b" + i), added); V.bets[s] = e.street_total; money();
    if (all) { slam("ALL IN", fmt(e.street_total)); Sound.play("allin"); jolt(); (s === "ai" ? guy : me).play("allin", 2400); (s === "ai" ? me : guy).play("alarm", 1900); await sleep(420); }
    else if (e.action === "raise" && s === "ai") guy.play("bet", 1300);
  }
}
async function collect() {
  const extra = V.bets.human - V.bets.ai;
  if (extra) { const rich = extra > 0 ? "human" : "ai"; V.stacks[rich] += Math.abs(extra); V.bets[rich] -= Math.abs(extra); }
  const sum = V.bets.human + V.bets.ai; if (!sum) { money(); return; }
  const go = SEATS.filter(s => V.bets[s]).map(s => fly($("b" + side(s)), $("pot"), V.bets[s]));
  V.pot += sum; V.bets = { human: 0, ai: 0 }; for (const i of [0, 1]) { $("b" + i).innerHTML = ""; $("b" + i).dataset.n = ""; }
  await Promise.all(go); Sound.play("chips", 2); money();
}
function chances(o) { $("odds").hidden = false; $("odds").firstElementChild.style.width = (o.human % 100 ? Math.max(16, Math.min(84, o.human)) : o.human) + "%"; /* room for both numbers */ $("odds").querySelector(".o0").textContent = `You ${o.human}%`; $("odds").querySelector(".o1").textContent = `${o.ai}% AI`; }
async function street(cards, from, race) {
  for (let i = from; i < cards.length; i++) {
    const c = makeCard(cards[i], true), river = race && i === 4; slots[i].replaceChildren(c); Sound.play("card");
    await move(c, [{ transform: "translate(26vw,-18vh) rotate(50deg)", opacity: 0 }, { transform: "none", opacity: 1 }], race ? 230 : 150);
    if (river) {
      // The last card: lift it, peel it slowly, then turn it over.
      c.style.zIndex = 9; slots[i].style.zIndex = 9; Sound.play("heart"); guy.play("nervous", 1700); me.play("nervous", 1700); Sound.play("peel", 1.1);
      const lift = c.animate([{ transform: "none" }, { transform: "translateY(-1rem) scale(1.5)" }], { duration: 260 * pace(), fill: "forwards", easing: "ease-out" });
      setTimeout(() => skip || Sound.play("heart"), 620 * pace());
      await Promise.race([move(c.querySelector(".in"), [{ transform: "rotateY(180deg)" }, { transform: "rotateY(140deg)", offset: .35 }, { transform: "rotateY(150deg)", offset: .5 }, { transform: "rotateY(97deg)" }], 1150, "ease-in-out"), new Promise(r => wake.add(r))]);
      c.classList.remove("down"); Sound.play("flip"); jolt(); await sleep(330); lift.cancel(); slots[i].style.zIndex = "";
    } else { c.classList.remove("down"); Sound.play("flip"); await sleep(race ? 170 : 60); }
  }
}
async function finish(t) {
  const r = t.result; await collect(); slam();
  if (r.how === "showdown" && $("his").firstElementChild?.classList.contains("down")) { hands("his", t.opponent_cards); $("his").classList.add("open"); Sound.play("flip"); await sleep(320); }
  $("odds").hidden = true; light(t); status(...verdict(t));
  if (r.winner !== "tie") {
    const won = r.winner === "human", big = r.how === "showdown" || r.pot >= 12 * t.blinds[1];
    Sound.play(won ? "win" : "lose"); if (big) { me.play(won ? "win" : "lose", 2600); guy.play(won ? "lose" : "win", 2600); }
    await fly($("pot"), $("s" + side(r.winner)), r.pot); Sound.play("chips", r.pot / t.blinds[1]);
  }
  V.stacks = { ...t.stacks }; money();
}
async function step(p, t) {
  root.classList.remove("waiting"); skip = false;
  const fresh = !p || p.match !== t.match || p.hand !== t.hand, ended = t.result && (fresh || !p.result);
  if (!p) { paint(t); $("final").hidden = true; if (t.match_over) over(t, 0); return; }
  const lastPlayer = t.log.findLastIndex(e => e.player), race = !!t.odds.length;
  for (const b of ["fold", "call", "raise"]) $(b).disabled = true;
  if (!ended) { talk(t, p.match === t.match ? p.talk_count : 0); mood(t); }
  if (fresh) { if (p.match !== t.match) { const all = (t.stacks.human + t.stacks.ai + t.pot - (t.result ? t.pot : 0)) / 2; V = { stacks: { human: all, ai: all }, bets: { human: 0, ai: 0 }, pot: 0 }; $("review").open && $("review").close(); } else V.stacks = { ...p.stacks }; await newHand(t); }
  else if (!p.result) $("status").className = "";
  const start = fresh ? 0 : p.log.length;
  if (ended) { $("acts").hidden = $("sizes").hidden = $("made").hidden = true; }
  let stage = 0;
  for (let i = start; i < t.log.length; i++) {
    const e = t.log[i];
    if (e.player) { await act(e, t); continue; }
    await collect();
    const from = slots.findIndex(s => !s.firstChild);
    if (race && i > lastPlayer) {
      if (!stage) { status(""); slam(); hands("his", t.opponent_cards); $("his").classList.add("open"); Sound.play("flip"); chances(t.odds[0]); await sleep(850); }
      await street(e.board, from, true); stage++;
      if (t.odds[stage]) { chances(t.odds[stage]); await sleep(t.odds[stage].cards === 4 ? 650 : 800); }
    } else await street(e.board, from, false);
  }
  if (ended) { await finish(t); talk(t, p.match === t.match ? p.talk_count : 0); }
  else if (t.result && !p.opponent_cards && t.opponent_cards) { Sound.play("flip"); talk(t, p.talk_count); }
  skip = false; paint(t);
  if (t.opponent_cards) $("his").classList.add("open");
  if (ended && t.match_over) over(t, 1300);
  else if (ended && $("autodeal").checked) autoTimer = setTimeout(() => T?.hand === t.hand && T.hand_over && post("deal"), 4200);
  if (!t.hand_over && t.to_act === "human" && (fresh || p.to_act !== "human" || t.log.length !== p.log.length)) { Sound.play("turn"); since = performance.now(); fetch("/api/ready", { method: "POST", headers: { "X-No-Peek": "1" }, body: "{}" }).catch(() => {}); }
}
async function over(t, ms) {
  await sleep(ms); if (T?.match !== t.match) return;
  const won = t.stacks.human > 0, { human, ai } = t.series;
  $("ftitle").textContent = won ? "You took every chip" : "Your AI took every chip";
  const [what, how] = verdict(t);
  $("ftext").textContent = `${what}. ${how} ${t.hand} ${t.hand === 1 ? "hand" : "hands"}, matches ${human} : ${ai}.` + (t.books_open || t.no_books ? "" : " If you open all cards, you see every hand it had, and it sees yours.");
  $("open").textContent = t.books_open ? "Back to the coaching" : "Open all cards and coach me";
  $("final").hidden = false; status("");
  if (ms) { if (won) { rain(); Sound.play("match"); } me.play(won ? "dance" : "cry", 6000); guy.play(won ? "respect" : "dance", 6000); }
}

/* ---- talking to the server ---- */
function show(t) {
  if (t.waiting) return;
  if (!t.lesson) since = performance.now() - t.turn_seconds * 1000;
  const key = JSON.stringify({ ...t, turn_seconds: 0 }); if (key === last) return;
  last = key; T = t.lesson ? null : t; waitingFor = t;
  if (t.coach || t.books_open) coachNotes(t);
  if (!running) run();
}
async function run() {
  running = true;
  try { while (waitingFor) { const t = waitingFor; waitingFor = null; try { if (t.lesson) await lessonStep(shown, t); else { if (shown?.lesson) { leaveLesson(); shown = null; } await step(shown, t); } } catch (err) { console.error(err); skip = false; t.lesson || paint(t); } shown = t; } } finally { running = false; }
}
async function post(path, body) {
  if (busy) return; busy = true; posts++;
  try { const r = await fetch("/api/" + path, { method: "POST", headers: { "X-No-Peek": "1" }, body: JSON.stringify(body || {}) }), j = await r.json(); if (j.error) flash(j.error); else show(j); return !j.error; }
  catch { flash("The table is closed. Ask your AI to open it again."); } finally { busy = false; }
}
function flash(text) { note = text; status(text); setTimeout(() => note = "", 3500); }
let lost = "";
async function poll() {
  const before = posts; // an answer that left before a click is older than the click
  try { const r = await fetch("/api/table"); if (r.ok) { lost = ""; const t = await r.json(); if (!busy && before === posts) show(t); } else lost = "This seat was lost. Ask your AI to open the table again."; }
  catch { lost = "The table is closed. Ask your AI to open it again."; }
  setTimeout(poll, 400);
}
setInterval(() => {
  if (saidAt && performance.now() > saidAt) { saidAt = 0; $("bubble").hidden = true; }
  if (lost) return status(lost);
  if (!T || running || note || !$("final").hidden) return;
  if (!T.hand_over) status(...idleStatus(T));
  
}, 250);

/* ---- notebook and review ---- */
async function notebook() {
  const t = T; if (!t || t.waiting) return;
  const line = e => e.street ? el("li", "st", cap(e.street)) : el("li", "", `${e.player === "human" ? "You" : "AI"} ${{ fold: "fold", check: "check", call: "call, " + fmt(e.street_total) + " in this round", raise: "raise to " + fmt(e.street_total) }[e.action]} (${e.seconds}s)`);
  $("log").replaceChildren(...(t.log.length ? t.log.map(line) : [el("li", "", "Nobody has acted yet.")]));
  $("reads").replaceChildren(...["fold", "check", "call", "raise"].map(a => { const tr = el("tr"); tr.append(el("td", "", cap(a)), ...SEATS.map(s => { const x = t.scouting[s][a]; return el("td", "", x ? `${x.avg_seconds}s (${x.times}×)` : "not yet"); })); return tr; }));
  $("notebook").open || $("notebook").showModal();
  const n = await (await fetch("/api/notebook")).json();
  saidBefore(n.talk);
  $("seen").replaceChildren(...(n.seen.length ? n.seen.slice().reverse().map(h => { const d = el("div", "seenrow"); d.append(el("b", "", "Hand " + h.hand)); for (const s of SEATS) if (h.cards[s]) d.append(s === "human" ? "You" : "AI", mini(h.cards[s])); if (h.shown_by_choice) d.append(el("span", "small", "shown by choice")); return d; }) : [el("p", "small", "None yet. Cards appear here after a showdown, or when someone chooses to show.")]));
}
/* Only the phone page sends talk here. In the full game the AI's own chat keeps it. */
function saidBefore(matches) {
  const some = (matches || []).filter(m => m.talk.length); $("talked").hidden = !some.length; if (!some.length) return;
  const row = l => `${l.from === "human" ? "You" : "AI"}: ${l.text || "(" + l.emote + ")"}`, name = (m, i) => m === matches.at(-1) ? "This match" : `Match ${i + 1}`;
  $("said").replaceChildren(...some.map((m, i) => { const d = el("details"); d.open = i === some.length - 1; d.append(el("summary", "", name(m, i)), ...m.talk.map(l => { const p = el("p", "", row(l)); p.dir = "auto"; return p; })); return d; }));
  $("copytalk").onclick = async () => { let ok = true; try { await navigator.clipboard.writeText(some.map((m, i) => [name(m, i), ...m.talk.map(row)].join("\n")).join("\n\n")); } catch { ok = false; } $("copytalk").textContent = ok ? "Copied" : "Could not copy. Select the text instead."; };
}
let books = null;
const FLAG = { human: { too_expensive: "Low chance for the price", folded_best: "You folded the better hand", cheap_fold: "Worth a second look" }, ai: { too_expensive: "It called with a low chance", folded_best: "You pushed it off the better hand" } };
function coachNotes(t) {
  const box = $("coach"), key = JSON.stringify(t.coach) + t.match; if (box.dataset.key === key) return; box.dataset.key = key;
  if (!t.coach) { const w = el("div", "wait"), f = el("div", "face"); w.append(f, el("p", "", "Your AI is going through every hand. Its notes will appear here. If nothing comes, write “coach me” to it in the chat.")); box.replaceChildren(el("h3", "", "Coaching"), w); makeCharacter(f).still("think"); return; }
  const c = t.coach, out = [el("h3", "", "Coaching")], n = (title, text) => { const d = el("div", "note"), b = el("b", "", title), p = el("p", "", text); b.dir = p.dir = "auto"; d.append(b, p); return d; };
  for (const p of c.points) { const d = n(p.title, p.advice); if (p.hand) { const b = el("button", "", "See hand " + p.hand); b.onclick = () => jump(p.hand); d.append(b); } out.push(d); }
  out.push(n("What you did well", c.did_well)); const p = el("div", "practice"); p.dir = "auto"; p.append(el("b", "", "Try next match: "), c.practice); out.push(p); box.replaceChildren(...out);
}
function jump(hand) { const d = document.getElementById("hand" + hand); if (d) { d.open = true; d.scrollIntoView({ behavior: calm.matches ? "auto" : "smooth", block: "start" }); } }
async function review() {
  $("review").open || $("review").showModal();
  const r = await fetch("/api/books"); if (!r.ok) return; books = await r.json();
  const l = books.all_in_luck, box = $("hands"), out = [el("h3", "", "Every hand")];
  if (books.hands.some(h => h.odds.length)) out.push(el("p", "", l ? `All-in luck: ${l > 0 ? "+" : "−"}${fmt(Math.abs(l))}. Once all the chips were in, you ${l > 0 ? "won" : "lost"} that much ${l > 0 ? "more" : "beyond"} than your chances were worth.`.replace("beyond than", "more than") : "All-in luck: even."));
  for (const h of books.hands) {
    const d = el("details"), s = el("summary"), net = h.net.human; d.id = "hand" + h.hand;
    const flags = h.decisions.filter(x => x.flag && FLAG[x.player][x.flag]), best = flags.find(x => x.player === "human") || flags[0];
    s.append(el("b", "", h.hand), mini(h.cards.human), mini(h.cards.ai), el("span", "flag", best ? FLAG[best.player][best.flag] : ""), el("span", "net " + (net > 0 ? "up" : net < 0 ? "dn" : ""), net ? (net > 0 ? "+" : "−") + fmt(Math.abs(net)) : "0"));
    const ol = el("ol"); let seen = 0;
    for (const x of h.decisions) {
      if (x.board.length > seen) { const b = el("li", "bd"); b.append(cap(x.street) + " ", mini(x.board)); ol.append(b); seen = x.board.length; }
      const who = x.player === "human" ? "You" : "It", li = el("li", "", `${who} ${{ fold: "folded to " + fmt(x.to_call) + " more", check: "checked", call: "called " + fmt(x.to_call), raise: "raised to " + fmt(x.street_total) }[x.action]} after ${x.seconds}s, pot ${fmt(x.pot)}.`);
      li.append(el("small", "", (x.price !== undefined ? `Price: ${x.price}%. ` : "") + `Chance against any hand ${x.chance_vs_random}%, against the real cards ${x.chance_vs_actual}%.` + (x.flag && FLAG[x.player][x.flag] ? " " + FLAG[x.player][x.flag] + "." : ""))); ol.append(li);
    }
    if (h.board.length > seen) { const b = el("li", "bd"); b.append("Final board ", mini(h.board)); ol.append(b); }
    ol.append(el("li", "", h.result.winner === "tie" ? "Split pot." : `${h.result.winner === "human" ? "You" : "It"} won ${fmt(h.result.pot)}${h.result.hands ? " with " + h.result.hands[h.result.winner] : ""}.`)); d.append(s, ol); out.push(d);
  }
  out.push(el("p", "small", "“Any hand” means two random cards, not what your AI really plays. “Real cards” is hindsight: nobody could know it at the time.")); box.replaceChildren(...out);
}

/* ---- buttons and keys ---- */
const press = { fold: () => !running && T?.your_moves?.fold && post("act", { action: "fold" }), call: () => !running && T?.your_moves && post("act", { action: T.your_moves.call ? "call" : "check" }), raise: () => { if (!running && T?.your_moves?.raise_to) post("act", { action: "raise", amount: bet }); }, deal: () => T?.hand_over && !T.match_over && !running && post("deal"), show: () => T?.hand_over && !T.you_showed && post("show") };
for (const k of Object.keys(press)) $(k).onclick = press[k];
$("slide").oninput = e => size(+e.target.value); const typed = () => size(+$("size").value.replace(/[^\d.]/g, "") * ($("inbb").checked ? T.blinds[1] : 1)); $("size").onchange = typed;
$("size").onkeydown = e => { if (e.key === "Enter") { typed(); e.target.blur(); } };
$("talk").onsubmit = e => { e.preventDefault(); const v = $("msg").value.trim(); if (v) { post("say", { text: v }).then(ok => ok && ($("msg").value = "")); } $("msg").blur(); };
$("again").onclick = () => post("rematch"); $("open").onclick = async () => { if (T.books_open || await post("books")) { coachNotes(T); review(); $("open").textContent = "Back to the coaching"; } };
$("bookb").onclick = notebook; for (const d of ["notebook", "review", "learn"]) { $(d).querySelector(".close").onclick = () => $(d).close(); $(d).onclick = e => e.target === $(d) && $(d).close(); }
const soundIcon = () => { $("soundb").innerHTML = `<svg viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9z"/>${Sound.on ? '<path d="M16.500 9a4 4 0 0 1 0 6M19 6.500a8 8 0 0 1 0 11"/>' : '<path d="M17 9.500l5 5M22 9.500l-5 5"/>'}</svg>`; $("soundb").setAttribute("aria-label", Sound.on ? "Sound is on" : "Sound is off"); };
$("soundb").onclick = () => { Sound.toggle(); soundIcon(); }; soundIcon();
$("helper").checked = localStorage.getItem("npp-helper") !== "0"; $("helper").onchange = e => { store.set("helper", e.target.checked); if (shown && !running) paint(shown); };
for (const id of ["autodeal", "inbb", "quick"]) { $(id).checked = store.get(id); $(id).onchange = e => { store.set(id, e.target.checked); if (id === "inbb" && shown && !running) { $("b0").dataset.n = $("b1").dataset.n = ""; paint(shown); sizedFor = ""; controls(shown); } }; }
let gestured = 0;
function emotes(open) {
  const box = $("emotes"); open ??= box.hidden;
  if (open && !box.children.length) for (const [id, name] of EMOTES) { const b = el("button"), f = el("div", "face"); b.type = "button"; b.append(f, name); makeCharacter(f, { skin: "#FF9A3D", shade: "#E97A1C", hat: "cap" }).still(id); b.onclick = () => { emotes(false); if (performance.now() - gestured < 900) return; gestured = performance.now(); post("say", { emote: id }); }; box.append(b); }
  box.hidden = !open; $("emoteb").setAttribute("aria-expanded", open);
}
$("emoteb").onclick = () => emotes();
addEventListener("pointerdown", e => { if (!$("emotes").hidden && !e.target.closest("#emotes,#emoteb")) emotes(false); if (running && T?.odds?.length && !e.target.closest("button,input,dialog")) hurry(); });
addEventListener("keydown", e => {
  if (e.key === "Escape") { emotes(false); return; }
  if (e.repeat && !/^Arrow/.test(e.key) || e.ctrlKey || e.metaKey || e.altKey || document.querySelector("dialog[open]") || e.target.matches("input[type=text]")) return;
  if (lessonKey(e)) return;
  const k = e.code.startsWith("Key") ? e.code[3].toLowerCase() : e.key, bb = T?.blinds?.[1] || 1, go = { f: press.fold, c: press.call, r: press.raise, s: press.show, m: () => $("soundb").click(), t: () => $("msg").focus(), e: () => emotes(), n: notebook, "?": learn, ArrowUp: () => size(bet + bb), ArrowDown: () => size(bet - bb) }[k];
  if (go) { e.preventDefault(); go(); }
  else if (/^[1-5]$/.test(k)) $("presets").children[k - 1]?.click();
  else if (k === " " && !e.target.matches("button,a,summary")) { e.preventDefault(); if (running && T?.odds?.length) hurry(); else if (!$("next").hidden) press.deal(); }
});
guy.mood("wave"); addEventListener("load", poll);
