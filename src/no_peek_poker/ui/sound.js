"use strict";
// Every sound is made here, there are no audio files.
const Sound = (() => {
  let ctx, out, noise, on = localStorage.getItem("npp-sound") !== "off";
  function ready() {
    if (!on) return false;
    if (!ctx) {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio || !navigator.userActivation?.hasBeenActive && navigator.userActivation) return false;
      ctx = new Audio(); out = ctx.createGain(); out.gain.value = .5;
      const squash = ctx.createDynamicsCompressor(); out.connect(squash).connect(ctx.destination);
      noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
      const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    if (ctx.state === "suspended") ctx.resume();
    return true;
  }
  function tone(f, at, len, { type = "sine", vol = .3, to = f } = {}) {
    const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + len);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + .006); g.gain.exponentialRampToValueAtTime(.0001, t + len);
    o.connect(g).connect(out); o.start(t); o.stop(t + len + .02);
  }
  function hiss(at, len, { f = 3000, q = 1, vol = .4, to = f } = {}) {
    const t = ctx.currentTime + at, s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noise; b.type = "bandpass"; b.Q.value = q; b.frequency.setValueAtTime(f, t); b.frequency.exponentialRampToValueAtTime(to, t + len);
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.0001, t + len);
    s.connect(b).connect(g).connect(out); s.start(t, Math.random() * .5, len + .02);
  }
  const clink = (at, vol = .13) => { const f = 2100 + Math.random() * 900; tone(f, at, .07, { type: "triangle", vol }); tone(f * 1.52, at, .045, { vol: vol * .7 }); hiss(at, .025, { f: 5200, vol: vol * .8 }); };
  const kit = {
    card: () => { hiss(0, .07, { f: 1800, to: 5200, vol: .32 }); hiss(.06, .03, { f: 900, vol: .3 }); },
    flip: () => { hiss(0, .05, { f: 2600, to: 6000, vol: .3 }); tone(240, .03, .05, { type: "triangle", vol: .14 }); },
    chips: n => { for (let i = 0; i < Math.min(9, 2 + (n || 2)); i++) clink(i * .042 + Math.random() * .014); },
    check: () => { for (const at of [0, .11]) { tone(150, at, .07, { vol: .5, to: 80 }); hiss(at, .03, { f: 700, vol: .3 }); } },
    fold: () => hiss(0, .2, { f: 2200, to: 500, vol: .3 }),
    turn: () => { tone(660, 0, .12, { type: "triangle", vol: .16 }); tone(880, .09, .16, { type: "triangle", vol: .16 }); },
    allin: () => { tone(70, 0, .6, { vol: .8, to: 34 }); hiss(0, .3, { f: 420, to: 120, vol: .7, q: .6 }); for (const f of [196, 247, 294]) tone(f, .02, .7, { type: "sawtooth", vol: .1, to: f * 1.01 }); },
    heart: () => { tone(62, 0, .16, { vol: .8, to: 42 }); tone(54, .2, .2, { vol: .6, to: 38 }); },
    peel: len => hiss(0, len, { f: 500, to: 2600, vol: .09, q: 3 }),
    win: () => [523, 659, 784, 1047].forEach((f, i) => { tone(f, i * .09, .34, { type: "triangle", vol: .24 }); tone(f * 2, i * .09, .2, { vol: .07 }); }),
    lose: () => [392, 349, 311, 262].forEach((f, i) => tone(f, i * .14, .34, { type: "triangle", vol: .2, to: f * .97 })),
    match: () => { [523, 523, 659, 784, 1047, 1319].forEach((f, i) => { tone(f, i * .12, .5, { type: "triangle", vol: .26 }); tone(f / 2, i * .12, .5, { type: "sawtooth", vol: .05 }); }); for (let i = 0; i < 14; i++) clink(.5 + i * .07, .1); },
    pop: () => tone(420, 0, .09, { type: "triangle", vol: .2, to: 900 }),
    talk: text => { const n = Math.min(12, 3 + text.length / 7 | 0); for (let i = 0; i < n; i++) { const f = 250 + (text.charCodeAt(i * 5 % text.length) % 9) * 22; tone(f, i * .07, .06, { type: "square", vol: .045, to: f * 1.12 }); } },
    laugh: () => { for (let i = 0; i < 5; i++) tone(430 - i * 26, i * .11, .08, { type: "square", vol: .06, to: 330 - i * 20 }); },
    sad: () => tone(420, 0, .6, { type: "square", vol: .05, to: 190 }),
    gasp: () => tone(300, 0, .22, { type: "square", vol: .06, to: 820 }),
    grr: () => { for (let i = 0; i < 6; i++) tone(120, i * .05, .05, { type: "sawtooth", vol: .1, to: 90 }); },
  };
  const voice = { laugh: "laugh", evil_grin: "laugh", tongue: "laugh", dance: "win", cry: "sad", facepalm: "sad", yawn: "sad", shocked: "gasp", mind_blown: "gasp", nervous: "gasp", sweat: "gasp", angry: "grr", chip_trick: "chips", clap: "check" };
  return {
    play(name, arg) { if (ready()) kit[name]?.(arg); },
    emote(name) { this.play(voice[name] || "pop"); },
    get on() { return on; },
    toggle() { on = !on; localStorage.setItem("npp-sound", on ? "on" : "off"); if (on) this.play("chips"); },
  };
})();
