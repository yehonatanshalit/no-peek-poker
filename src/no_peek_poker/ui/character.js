"use strict";
// The character at the table. Moods come from public events or from a gesture its player chose. It never knows cards.
const INK = "#14213D";
const MOUTH = {
  smile: `<path d="M162 288q48 40 96 0" fill="none"/>`,
  smirk: `<path d="M168 298c30 22 72 16 92-14" fill="none"/>`,
  flat: `<path d="M172 298h76" fill="none"/>`,
  frown: `<path d="M164 312q46-38 92 0" fill="none"/>`,
  wavy: `<path d="M158 300q13-18 26 0t26 0 26 0 26 0" fill="none"/>`,
  small: `<path d="M194 300q16 10 32 0" fill="none"/>`,
  o: `<ellipse cx="210" cy="304" rx="20" ry="25" fill="${INK}"/>`,
  yawn: `<ellipse cx="210" cy="312" rx="40" ry="46" fill="${INK}"/><path d="M182 338c8-20 48-20 56 0-8 24-48 24-56 0z" fill="#FF7A6B" stroke="none"/>`,
  laugh: `<path d="M148 278q62 16 124 0c2 54-28 78-62 78s-64-24-62-78z" fill="${INK}"/><path d="M170 334c12-22 68-22 80 0-18 24-62 24-80 0z" fill="#FF7A6B" stroke="none"/>`,
  grin: `<path d="M146 280q64 22 128 0c-4 46-34 62-64 62s-60-16-64-62z" fill="#fff"/><path d="M178 288v46M210 292v50M242 288v46" stroke-width="6"/>`,
  grit: `<rect x="160" y="282" width="100" height="36" rx="16" fill="#fff"/><path d="M185 282v36M210 282v36M235 282v36M160 300h100" stroke-width="6"/>`,
  tongue: `<path d="M192 300c0 60 52 60 50-4z" fill="#FF7A6B"/><path d="M162 288q48 34 96 0" fill="none"/>`,
};
const EYES = {
  happy: `<path d="M118 222q40-54 80 0M222 222q40-54 80 0" fill="none" stroke-width="13"/>`,
  shut: `<path d="M118 214q40 34 80 0M222 214q40 34 80 0" fill="none" stroke-width="12"/>`,
  squeeze: `<path d="M124 188l66 26-66 26M296 188l-66 26 66 26" fill="none" stroke-width="13"/>`,
  hearts: `<path id="h" d="M158 258c-44-30-56-50-46-70 10-18 36-16 46 4 10-20 36-22 46-4 10 20-2 40-46 70z" fill="#FF5438"/><path d="M262 258c-44-30-56-50-46-70 10-18 36-16 46 4 10-20 36-22 46-4 10 20-2 40-46 70z" fill="#FF5438"/>`,
  money: `<circle cx="158" cy="212" r="48" fill="#FFC933"/><circle cx="262" cy="212" r="48" fill="#FFC933"/><path d="M174 194c-8-12-34-10-34 5 0 16 36 9 36 26 0 15-30 17-38 3M157 180v64M278 194c-8-12-34-10-34 5 0 16 36 9 36 26 0 15-30 17-38 3M261 180v64" fill="none" stroke-width="8"/>`,
  swirl: `<circle cx="158" cy="212" r="50" fill="#fff"/><circle cx="262" cy="212" r="50" fill="#fff"/><g class="spin"><path d="M158 212c0-10 16-10 16 2 0 18-32 18-32-4 0-28 48-28 48 6" fill="none" stroke-width="8"/></g><g class="spin"><path d="M262 212c0-10 16-10 16 2 0 18-32 18-32-4 0-28 48-28 48 6" fill="none" stroke-width="8"/></g>`,
};
const PROP = {
  shades: `<g class="drop"><path d="M92 176h236l-6 44c-6 40-92 44-104-4-4-14-12-14-16 0-12 48-98 44-104 4z" fill="${INK}"/><path d="M116 192l26 0-18 36c-6-8-8-20-8-36zM232 192l26 0-18 36c-6-8-8-20-8-36z" fill="#fff" opacity=".85" stroke="none"/></g>`,
  tears: `<g fill="#7FD8FF" stroke-width="7"><path class="tear" d="M126 246c-14 24-18 34-8 44s26 2 24-14c-1-10-8-18-16-30z"/><path class="tear t2" d="M294 246c14 24 18 34 8 44s-26 2-24-14c1-10 8-18 16-30z"/></g>`,
  sweat: `<g fill="#7FD8FF" stroke-width="7"><path class="tear" d="M330 158c-16 26-18 38-8 46s26 0 24-16c-1-10-8-18-16-30z"/><path class="tear t2" d="M88 172c-14 22-16 32-7 39s23 0 21-14c-1-8-7-15-14-25z"/></g>`,
  steam: `<g class="puff" fill="#fff" stroke-width="7"><path d="M44 130c-26-4-36-34-12-46 4-24 40-22 42 2 20 6 16 38-6 42zM376 130c26-4 36-34 12-46-4-24-40-22-42 2-20 6-16 38 6 42z"/></g>`,
  zzz: `<g class="zzz" fill="none" stroke-width="11"><path d="M330 92h36l-36 40h36"/><path d="M378 34h26l-26 28h26" stroke-width="8"/></g>`,
  bang: `<g class="pop" fill="#FF5438" stroke-width="8"><path d="M352 30h32l-7 66h-18z"/><circle cx="368" cy="122" r="13"/></g>`,
  ask: `<g class="pop"><path d="M344 54c4-32 56-28 50 6-3 18-24 18-24 40" fill="none" stroke-width="30"/><path d="M344 54c4-32 56-28 50 6-3 18-24 18-24 40" fill="none" stroke="#FFC933" stroke-width="13"/><circle cx="370" cy="132" r="13" fill="#FFC933" stroke-width="8"/></g>`,
  boom: `<g class="pop" stroke-width="9"><path d="M210-22l24 34 40-22 2 44 44 0-24 34H124l-24-34h44l2-44 40 22z" fill="#FF5438"/><path d="M210 14l14 20 26-8-6 28h-68l-6-28 26 8z" fill="#FFC933" stroke="none"/></g>`,
  love: `<g class="rise" fill="#FF5438" stroke-width="7"><path d="M352 96c-28-18-34-32-28-44 7-11 22-10 28 3 6-13 21-14 28-3 6 12 0 26-28 44z"/><path d="M58 128c-22-14-27-25-22-35 5-8 17-8 22 2 5-10 17-10 22-2 5 10 0 21-22 35z"/></g>`,
  vein: `<g class="pop" fill="none" stroke="#FF5438" stroke-width="10"><path d="M352 60q4 24-20 26M368 60q-4 24 20 26M352 122q4-24-20-26M368 122q-4-24 20-26"/></g>`,
  chip: `<g class="flip"><circle cx="352" cy="190" r="32" fill="#FF5438"/><circle cx="352" cy="190" r="17" fill="#fff" stroke-width="6"/></g>`,
};
// eye shape or {lid, low, pupil:[x,y,size], size}, brow [angle, y], mouth, prop, hands, move
const LOOK = {
  idle: { lid: .1, mouth: "smile" },
  watch: { lid: .16, pupil: [0, 12, 1], mouth: "small" },
  ponder: { lid: .22, pupil: [-14, 14, .95], brow: [-6, 0], mouth: "flat" },
  bet: { lid: .3, pupil: [0, 4, 1], brow: [14, 6], mouth: "smirk" },
  allin: { lid: .34, pupil: [0, 2, .9], brow: [20, 10], mouth: "grin", hands: "slam", move: "slam" },
  alarm: { size: 1.12, pupil: [0, 0, .6], brow: [-10, -22], mouth: "o", prop: "bang", move: "jump" },
  win: { eyes: "happy", mouth: "laugh", hands: "up", move: "bounce" },
  lose: { lid: .4, pupil: [0, 16, 1], brow: [-20, 4], mouth: "frown", prop: "sweat", move: "droop" },
  laugh: { eyes: "squeeze", mouth: "laugh", hands: "belly", move: "giggle" },
  smug: { lid: .5, pupil: [10, 4, 1], brow: [10, -2], mouth: "smirk", hands: "out", move: "sway" },
  wink: { wink: true, pupil: [6, 0, 1.05], brow: [-4, -10], mouth: "tongue", hands: "point", move: "tilt" },
  cool: { lid: .3, mouth: "smirk", prop: "shades", hands: "out", move: "sway" },
  evil_grin: { lid: .44, low: .2, pupil: [0, 2, .75], brow: [24, 12], mouth: "grin", hands: "beg", move: "giggle" },
  poker_face: { lid: .34, low: .3, pupil: [0, 0, .85], mouth: "flat" },
  think: { lid: .15, pupil: [16, -20, 1], brow: [-8, -12], mouth: "small", prop: "ask", hands: "chin", move: "tilt" },
  suspicious: { lid: .48, low: .34, pupil: [-20, 2, .9], brow: [12, 6], mouth: "wavy", move: "lean" },
  shocked: { size: 1.18, pupil: [0, 0, .5], brow: [-12, -28], mouth: "yawn", prop: "bang", hands: "cheeks", move: "jump" },
  mind_blown: { eyes: "swirl", brow: [-12, -26], mouth: "o", prop: "boom", hands: "up", move: "shake" },
  sweat: { pupil: [14, 6, .7], brow: [-22, -8], mouth: "wavy", prop: "sweat", move: "tremble" },
  nervous: { size: 1.06, pupil: [0, 8, .6], brow: [-24, -10], mouth: "grit", prop: "sweat", hands: "beg", move: "tremble" },
  cry: { eyes: "shut", brow: [-24, 0], mouth: "frown", prop: "tears", move: "sob" },
  angry: { lid: .38, pupil: [0, 4, .7], brow: [28, 16], mouth: "grit", prop: "steam", hands: "slam", move: "shake" },
  facepalm: { eyes: "shut", mouth: "frown", hands: "palm", move: "droop" },
  shrug: { lid: .3, pupil: [0, -10, 1], brow: [-14, -16], mouth: "small", hands: "shrug", move: "shrug" },
  clap: { eyes: "happy", mouth: "smile", hands: "clap", move: "bounce" },
  wave: { lid: .06, mouth: "laugh", hands: "wave", move: "tilt" },
  yawn: { eyes: "shut", brow: [-10, -14], mouth: "yawn", hands: "yawn", move: "stretch" },
  sleep: { eyes: "shut", mouth: "small", prop: "zzz", move: "snore" },
  love: { eyes: "hearts", mouth: "smile", prop: "love", hands: "cheeks", move: "sway" },
  money_eyes: { eyes: "money", brow: [-6, -20], mouth: "laugh", hands: "beg", move: "bounce" },
  chip_trick: { lid: .4, pupil: [20, -4, 1], brow: [8, -4], mouth: "smirk", prop: "chip", hands: "chip" },
  dance: { eyes: "happy", mouth: "laugh", hands: "dance", move: "dance" },
  beg: { size: 1.14, pupil: [0, -6, 1.25], brow: [-24, -16], mouth: "small", hands: "beg", move: "tremble" },
  cover_eyes: { eyes: "shut", mouth: "small", hands: "cover" },
  respect: { eyes: "shut", mouth: "smile", hands: "hat", move: "bow" },
  tongue: { eyes: "squeeze", mouth: "tongue", hands: "ears", move: "giggle" },
};
const EMOTES = [
  ["laugh", "Laugh"], ["smug", "Smug"], ["wink", "Wink"], ["cool", "Cool"], ["evil_grin", "Evil grin"], ["poker_face", "Poker face"],
  ["think", "Think"], ["suspicious", "Suspicious"], ["shocked", "Shocked"], ["mind_blown", "Mind blown"], ["sweat", "Sweat"],
  ["nervous", "Nervous"], ["cry", "Cry"], ["angry", "Angry"], ["facepalm", "Facepalm"], ["shrug", "Shrug"], ["clap", "Clap"],
  ["wave", "Wave"], ["yawn", "Yawn"], ["sleep", "Sleep"], ["love", "Love"], ["money_eyes", "Money eyes"], ["chip_trick", "Chip trick"],
  ["dance", "Dance"], ["beg", "Beg"], ["cover_eyes", "Not looking"], ["respect", "Respect"], ["tongue", "Tongue"],
];
// where each hand goes: [x, y, turn, size] for the left one; the right one mirrors it unless given
const HANDS = {
  rest: [[92, 418, -8, 1]], cover: [[156, 226, 8, 1.02]], cheeks: [[84, 322, 16, .9]], belly: [[132, 368, 40, .9]],
  up: [[34, 150, -22, 1]], out: [[34, 372, -36, .95]], shrug: [[20, 286, -48, 1]], beg: [[182, 392, 14, .9]],
  clap: [[164, 366, 24, .95]], slam: [[70, 392, -4, 1.12]], ears: [[36, 170, -26, .95]], dance: [[30, 236, -20, 1]],
  chin: [[92, 418, -8, 1], [236, 356, -30, .85]], point: [[92, 418, -8, 1], [366, 300, 26, 1]], palm: [[92, 418, -8, 1], [218, 214, 6, 1.24]],
  wave: [[92, 418, -8, 1], [384, 176, 18, 1.05]], yawn: [[92, 418, -8, 1], [254, 330, -24, 1]], chip: [[92, 418, -8, 1], [352, 262, 0, .9]],
  hat: [[92, 418, -8, 1], [352, 118, -28, .95]],
};
const HAND = [[-52, -58, 62], [-24, -74, 78], [4, -76, 80], [32, -62, 66]].map(([x, y, h]) => `<rect x="${x - 3}" y="${y}" width="30" height="${h}" rx="15"/>`).join("") +
  `<path d="M-58 -8H62v22c0 40-26 56-60 56s-60-16-60-56z"/><path d="M-52 -4H56v16H-52z" stroke="none"/>`;

function makeCharacter(host, { skin = "#5B6CFF", shade = "#3E4BD6", hat = "visor" } = {}) {
  const hats = {
    visor: `<g class="hat"><path d="M70 150C80 40 340 40 350 150c-40-22-240-22-280 0z" fill="${INK}"/><path d="M36 180C86 116 334 116 384 180c-50-18-298-18-348 0z" fill="#17B890"/></g>`,
    cap: `<g class="hat"><path d="M66 150C72 36 348 36 354 150c-40-22-248-22-288 0z" fill="#fff"/><path d="M182 60h56v74h-56z" fill="#FF5438"/><path d="M40 168C90 118 330 118 380 168c-50-14-290-14-340 0z" fill="#FF5438"/></g>`,
  };
  host.innerHTML = `<svg viewBox="-30 -30 480 460" class="who-svg" aria-hidden="true"><g class="mover"><g stroke="${INK}" stroke-width="10" stroke-linejoin="round" stroke-linecap="round">
<path d="M52 460C40 300 45 70 210 70s170 230 158 390z" fill="${skin}"/><path d="M322 130c28 70 34 190 30 326h16C380 300 372 200 322 130z" fill="${shade}" stroke="none"/>
<g class="eyes"><g class="eye el"><ellipse cx="158" cy="212" rx="50" ry="56" fill="#fff"/><g class="pupil"><circle cx="158" cy="216" r="23" fill="${INK}" stroke="none"/><circle cx="166" cy="207" r="8" fill="#fff" stroke="none"/></g></g>
<g class="eye er"><ellipse cx="262" cy="212" rx="50" ry="56" fill="#fff"/><g class="pupil"><circle cx="262" cy="216" r="23" fill="${INK}" stroke="none"/><circle cx="270" cy="207" r="8" fill="#fff" stroke="none"/></g></g>
<g class="lids" fill="${skin}"></g></g><g class="alt"></g><g class="brows" fill="none" stroke-width="13"><path class="bl" d="M116 142h70"/><path class="br" d="M234 142h70"/></g><g class="mouth"></g>${hats[hat]}
<g class="props"></g><g class="hand hl" fill="${skin}">${HAND}</g><g class="hand hr" fill="${skin}">${HAND}</g></g></g></svg>`;
  const $ = s => host.querySelector(s), svg = $("svg");
  let base = "idle", timer = 0, shown = "";
  const id = "c" + Math.random().toString(36).slice(2, 8);
  function lids(top, low, wink) {
    // each lid is the eye itself, clipped to the part that is closed
    const eye = (cx, t, b) => {
      const y = 156 + 112 * t, y2 = 268 - 112 * b;
      return `<clipPath id="${id}${cx}"><path d="M${cx - 70} 140h140v${y - 140}h-140zM${cx - 70} ${y2}h140v60h-140z"/></clipPath><ellipse cx="${cx}" cy="212" rx="50" ry="56" clip-path="url(#${id}${cx})"/>` +
        (t > .02 ? `<path d="M${cx - 50 * Math.sqrt(Math.max(0, 1 - ((y - 212) / 56) ** 2))} ${y}H${cx + 50 * Math.sqrt(Math.max(0, 1 - ((y - 212) / 56) ** 2))}" />` : "") +
        (b > .02 ? `<path d="M${cx - 50 * Math.sqrt(Math.max(0, 1 - ((y2 - 212) / 56) ** 2))} ${y2}H${cx + 50 * Math.sqrt(Math.max(0, 1 - ((y2 - 212) / 56) ** 2))}" />` : "");
    };
    return eye(158, wink ? 0 : top, wink ? 0 : low) + eye(262, wink ? .55 : top, wink ? .4 : low);
  }
  function draw(name) {
    if (name === shown) return;
    shown = name;
    const l = LOOK[name] || LOOK.idle, [px, py, ps] = l.pupil || [0, 0, 1], big = l.size || 1, [turn, up] = l.brow || [0, 0];
    $(".alt").innerHTML = l.eyes ? EYES[l.eyes] : "";
    $(".eyes").style.display = l.eyes ? "none" : "";
    $(".lids").innerHTML = lids(l.lid || 0, l.low || 0, l.wink);
    host.querySelectorAll(".eye").forEach(e => e.style.transform = `scale(${big})`);
    host.querySelectorAll(".pupil").forEach(e => e.style.transform = `translate(${px}px,${py}px) scale(${ps})`);
    $(".brows").style.opacity = l.brow ? 1 : 0;
    $(".bl").style.transform = `translateY(${up + 8}px) rotate(${turn}deg)`;
    $(".br").style.transform = `translateY(${up + 8}px) rotate(${-turn}deg)`;
    $(".mouth").innerHTML = MOUTH[l.mouth || "smile"];
    $(".props").innerHTML = l.prop ? PROP[l.prop] : "";
    const [left, right] = HANDS[l.hands || "rest"], [x, y, r, s] = left, R = right || [420 - x, y, -r, s];
    $(".hl").style.transform = `translate(${x}px,${y}px) rotate(${r}deg) scale(${s})`;
    $(".hr").style.transform = `translate(${R[0]}px,${R[1]}px) rotate(${R[2]}deg) scale(${-R[3]},${R[3]})`;
    svg.setAttribute("class", `who-svg mv-${l.move || "none"} hd-${l.hands || "rest"} lk-${name}`);
  }
  draw("idle");
  return {
    /** The resting mood, until something else happens. */
    mood(name) { base = name; if (!timer) draw(name); },
    /** A gesture for a while, then back to the mood. */
    play(name, ms = 3200) { if (!LOOK[name]) return; clearTimeout(timer); shown = ""; draw(name); timer = setTimeout(() => { timer = 0; draw(base); }, ms); },
    still(name) { clearTimeout(timer); timer = 0; base = name; draw(name); },
    host,
  };
}
