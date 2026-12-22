// Synthesised sounds: 16-bit mono WAV, written sample by sample.
const RATE = 22050;
const wav = s => {
  const b = Buffer.alloc(44 + s.length * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + s.length * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22);
  b.writeUInt32LE(RATE, 24); b.writeUInt32LE(RATE * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(s.length * 2, 40);
  s.forEach((v, i) => b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, v)) * 32000), 44 + i * 2));
  return b;
};
const TAU = Math.PI * 2;
const osc = { sine: p => Math.sin(TAU * p), saw: p => 2 * (p % 1) - 1, square: p => (p % 1 < .5 ? 1 : -1), tri: p => 4 * Math.abs((p % 1) - .5) - 1 };
let seed = 7;
const noise = () => { seed = (seed * 48271) % 2147483647; return seed / 1073741823.5 - 1; };
const hz = n => 440 * 2 ** ((n - 69) / 12);

/** Renders `len` seconds of fn(t, i). */
const render = (len, fn) => Float64Array.from({ length: Math.floor(len * RATE) }, (_, i) => fn(i / RATE, i));
/** One voice with a gliding pitch, decay and one-pole low pass. */
function voice(len, { from, to = from, type = 'sine', decay = 6, attack = .004, noiseMix = 0, cut = 1, gain = .6 }) {
  let phase = 0, low = 0;
  return render(len, t => {
    phase += from * (to / from) ** (t / len) / RATE;
    const v = osc[type](phase) * (1 - noiseMix) + noise() * noiseMix;
    low += (v - low) * cut;
    return low * Math.min(1, t / attack) * Math.exp(-decay * t) * Math.min(1, (len - t) / .01) * gain;
  });
}
const mix = (...parts) => {
  const out = new Float64Array(Math.max(...parts.map(([s, at = 0]) => s.length + Math.floor(at * RATE))));
  for (const [s, at = 0, g = 1] of parts) { const o = Math.floor(at * RATE); for (let i = 0; i < s.length; i++) out[o + i] += s[i] * g; }
  return out;
};
const bell = (n, len = .4, gain = .4) => mix([voice(len, { from: hz(n), type: 'tri', decay: 8, gain })], [voice(len, { from: hz(n + 12), decay: 12, gain: gain * .5 })]);

function music() {
  const beat = 60 / 112, bars = 8, len = bars * 4 * beat, out = new Float64Array(Math.floor(len * RATE));
  const add = (s, at, g) => { const o = Math.floor(at * RATE); for (let i = 0; i < s.length; i++) out[(o + i) % out.length] += s[i] * g; };
  const chords = [[50, 53, 57, 60], [46, 50, 53, 57], [41, 45, 48, 52], [48, 52, 55, 59]];
  const arp = [0, 2, 1, 3, 2, 1, 3, 2];
  for (let bar = 0; bar < bars; bar++) {
    const c = chords[Math.floor(bar / 2) % 4], at = bar * 4 * beat;
    if (bar % 2 === 0) for (const n of c) for (const d of [-.07, .07]) add(voice(8 * beat + .3, { from: hz(n + d), type: 'saw', decay: .12, attack: .7, cut: .06, gain: .5 }), at, .22);
    for (let s = 0; s < 16; s++) {
      const t = at + s * beat / 4;
      if (s % 2 === 0) add(voice(beat * .48, { from: hz(c[0] - 12), type: 'saw', decay: 7, cut: .12, gain: .9 }), t, .42);
      add(voice(.26, { from: hz(c[arp[s % 8]] + 12 + (bar >= 4 && s > 7 ? 12 : 0)), type: 'square', decay: 13, cut: .3, gain: .5 }), t, .16);
      if (s % 4 === 2) add(voice(.05, { from: 6000, noiseMix: 1, decay: 60, gain: .5 }), t, .28);
      if (s % 4 === 0) add(voice(.24, { from: 150, to: 42, decay: 11, gain: 1 }), t, .62);
      if (s % 8 === 4) add(mix([voice(.2, { from: 200, to: 150, noiseMix: .85, decay: 18, cut: .6, gain: .9 })]), t, .3);
    }
    if (bar >= 4) [[0, 3], [1.5, 2], [2.5, 1], [3, 2]].forEach(([b, i]) => add(bell(c[i] + 24, .7, .4), at + b * beat, .2));
  }
  let peak = 0;
  for (const v of out) peak = Math.max(peak, Math.abs(v));
  return out.map(v => Math.tanh(v / peak * 1.4) * .62);
}

export function sounds() {
  const s = {};
  [62, 65, 67, 69, 72, 74].forEach((n, i) => { s[`pick${i + 1}`] = mix([bell(n + 12, .28)], [bell(n + 19, .3), .06]); });
  s.deliver = mix(...[62, 65, 69, 74, 77].map((n, i) => [bell(n + 12, .7, .42), i * .07]));
  s.sector = mix(...[50, 57, 62, 65, 69].map((n, i) => [voice(1.5, { from: hz(n), type: 'saw', decay: 2.2, attack: .05, cut: .14, gain: .5 }), i * .05]), ...[74, 77, 81].map((n, i) => [bell(n, .9), .3 + i * .12]));
  s.boost = mix([voice(.5, { from: 240, to: 900, noiseMix: .8, decay: 5, attack: .03, cut: .32, gain: .9 })], [voice(.4, { from: 110, to: 420, type: 'saw', decay: 6, cut: .2, gain: .5 })]);
  s.smash = mix([voice(.45, { from: 120, to: 40, noiseMix: .75, decay: 9, cut: .35, gain: 1 })], [voice(.3, { from: 90, to: 38, decay: 9, gain: .8 })]);
  s.hit = mix([voice(.6, { from: 300, to: 50, type: 'saw', noiseMix: .5, decay: 6, cut: .4, gain: 1 })], [voice(.2, { from: 700, to: 200, type: 'square', decay: 14, cut: .4, gain: .4 })]);
  s.near = voice(.22, { from: 900, to: 2100, noiseMix: .25, decay: 13, cut: .5, gain: .4 });
  s.shot = voice(.3, { from: 1300, to: 180, type: 'square', decay: 11, cut: .4, gain: .32 });
  s.cell = mix([voice(.25, { from: 420, to: 1250, type: 'tri', decay: 6, gain: .45 })]);
  s.fix = mix([bell(69, .4)], [bell(76, .5), .1], [bell(81, .6), .2]);
  s.start = mix([bell(62, .4)], [bell(69, .5), .09], [voice(.7, { from: 90, to: 500, noiseMix: .6, decay: 4, attack: .05, cut: .2, gain: .8 }), .1]);
  s.empty = voice(.12, { from: 170, type: 'square', decay: 20, cut: .3, gain: .35 });
  s.boom = mix([voice(1.5, { from: 95, to: 26, noiseMix: .7, decay: 3, cut: .22, gain: 1.3 })], [voice(1.1, { from: 70, to: 24, decay: 3.5, gain: .9 })]);
  s.music = music();
  return Object.entries(s).map(([name, data]) => ({ name, wav: wav(Array.from(data)), rate: RATE, sampleCount: data.length }));
}
