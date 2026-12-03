// S01 "The World Tree": sketch of the main title.
//   node tools/music/s01_title.mjs   ->  audio/renders/sketches/s01_title_sketch5.wav
// Original composition. Every instrument is synthesised here; nothing is sampled from anywhere.
// The sound driver, BRR encoder and preview renderer in snes/ come from the owner's Anaroch SNES project,
// as does the method of building looped instruments from partials.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { assembleSpc, brrEncode, renderSpc, wav } from './snes/spc700.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.join(here, '..', '..', 'audio', 'renders', 'sketches');
fs.mkdirSync(outDir, { recursive: true });
const TAU = Math.PI * 2;
let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

// ---------------------------------------------------------------- instruments
const norm = (f, peak) => {
  const m = Math.max(...f.map(Math.abs)) || 1;
  return f.map((v) => Math.round((v / m) * peak));
};
// A seamless loop of n samples from partials [whole cycles in the loop, level].
const pad = (n, partials, peak) => {
  const ph = partials.map(() => rnd() * TAU);
  return norm(Array.from({ length: n }, (_, i) =>
    partials.reduce((s, [c, a], k) => s + a * Math.sin((TAU * c * i) / n + ph[k]), 0)), peak);
};
// Detuned players: each harmonic h of `base` cycles, with neighbours one cycle apart.
const ensemble = (n, base, levels, detune, peak) => {
  const p = [];
  levels.forEach((a, h) => detune.forEach(([d, g]) => p.push([base * (h + 1) + d, a * g])));
  return pad(n, p, peak);
};
// A played note: an attack with no vibrato, then a loop holding exactly one vibrato cycle, so it breathes while
// it sustains. `spc` samples per cycle; head and loop must be whole numbers of cycles (and of 16 samples).
//   levels[h]  harmonic h+1      players [pitch offset in cycles per loop, level]      depth  vibrato in radians
//   bloom      how much later the upper harmonics arrive                              breath noise on the attack
const played = ({ spc, head, loop, levels, players = [[0, 1]], depth = 0, bloom = 0, breath = 0, attack = 400, peak }) => {
  let lp = 0;
  const phases = players.map((_, k) => levels.map(() => (k ? rnd() * TAU : 0)));
  return norm(Array.from({ length: head + loop }, (_, i) => {
    const turn = (TAU * (i - head)) / loop;
    let v = 0;
    players.forEach(([offset, gain], k) => {
      const base = (TAU * i) / spc + offset * turn + (i > head ? depth * (Math.sin(turn + k * 2.1) - Math.sin(k * 2.1)) * (k ? 0.7 : 1) : 0);
      levels.forEach((a, h) => {
        const arrive = Math.min(1, i / Math.min(attack * (1 + bloom * h), head - 128));  // all in before the loop
        v += gain * a * arrive * Math.sin(base * (h + 1) + phases[k][h]);
      });
    });
    lp += (rnd() * 2 - 1 - lp) * 0.35;
    // the breath is over before the loop starts, or it would repeat as a tick
    return v + breath * lp * Math.exp(-i / 500) * Math.min(1, i / 60) * Math.max(0, 1 - i / (head - 128));
  }), peak);
};

// Three desks of bowed strings: a saw-like spectrum with a body resonance, slightly apart in pitch.
const strings = () => played({
  spc: 128, head: 2048, loop: 8192, attack: 900, bloom: 0.12, breath: 0.25, depth: 0.5, peak: 17000,
  levels: Array.from({ length: 16 }, (_, h) => (1 / Math.pow(h + 1, 1.15)) * (h === 2 || h === 3 ? 1.5 : 1) * (h > 9 ? 0.6 : 1)),
  players: [[0, 1], [-1, 0.6], [1, 0.6]],
});
const choir = () => {
  const p = [];
  for (let h = 1; h <= 14; h++) {
    const f = 250 * h;
    const a = Math.exp(-(((f - 720) / 220) ** 2)) + 0.65 * Math.exp(-(((f - 1150) / 260) ** 2))
      + 0.22 * Math.exp(-(((f - 2750) / 420) ** 2)) + 0.35 / (h * h);
    for (const d of [-2, -1, 0, 1]) p.push([64 * h + d, a * (d === 0 ? 1 : d === -2 ? 0.3 : 0.55)]);
  }
  return pad(8192, p, 15000);
};
// A bowed double bass: only the attack and a short steady loop, to save memory.
const bass = () => played({
  spc: 128, head: 1024, loop: 512, attack: 300, bloom: 0.2, breath: 0.4, peak: 20000,
  levels: [1, 0.6, 0.34, 0.22, 0.13, 0.08, 0.05, 0.03],
});
// French horn: dark, the upper partials swelling in after the lip catches.
const horn = () => played({
  spc: 64, head: 2048, loop: 6400, attack: 350, bloom: 0.75, breath: 0.12, depth: 0.28, peak: 18000,
  levels: [1, 0.85, 0.55, 0.36, 0.2, 0.12, 0.07, 0.04, 0.025],
});
// Oboe: reedy, with a strong third harmonic and a clear vibrato.
const oboe = () => played({
  spc: 64, head: 2048, loop: 6400, attack: 260, bloom: 0.2, breath: 0.15, depth: 0.55, peak: 15000,
  levels: [0.38, 0.62, 1, 0.72, 0.3, 0.34, 0.24, 0.12, 0.09, 0.05, 0.03],
});
// A struck or plucked tone: a decaying head, then a quiet loop at the fundamental.
const struck = (head, partials, tail, peak) => {
  const loop = 256;
  const f = Array.from({ length: head + loop }, (_, i) => {
    const t = Math.min(i, head);
    const x = (TAU * i) / 64;
    const full = partials.reduce((s, [ratio, level, decay]) => s + level * Math.sin(x * ratio) * Math.exp((-t * decay) / head), 0);
    const settle = Math.max(0, Math.min(1, (i - (head - 512)) / 512));
    return full * (1 - settle) + tail * Math.sin(x) * settle;
  });
  return norm(f, peak);
};
// Harp: a plucked-string model (a noise burst circulating through a softening filter), settling to a quiet loop.
const harp = () => {
  const period = 64;
  const head = 5120;
  const line = [];
  let lp = 0;
  for (let i = 0; i < period; i++) {
    lp += (rnd() * 2 - 1 - lp) * 0.45;
    const x = i / period;
    line.push(0.7 * lp + (x < 0.2 ? x / 0.2 : (1 - x) / 0.8) - 0.5);
  }
  const mean = line.reduce((a, v) => a + v, 0) / period;
  for (let i = 0; i < period; i++) line[i] -= mean;
  const f = [];
  for (let i = 0; i < head + 256; i++) {
    const at = i % period;
    f.push(line[at]);
    line[at] = 0.996 * (0.5 * line[at] + 0.5 * line[(at + 1) % period]);
  }
  // the loop: the last whole period, repeated and joined smoothly to the head
  for (let i = head - 512; i < head + 256; i++) {
    const k = Math.min(1, (i - (head - 512)) / 512);
    f[i] = f[i] * (1 - k) + f[head - 576 + ((i - (head - 576)) % period)] * k;
  }
  return norm(f, 21000);
};
const bell = () => struck(3072, [[1, 1, 1.2], [2.76, 0.55, 4], [5.4, 0.3, 7], [8.93, 0.18, 10]], 0.3, 19000);
// Timpani: a low membrane tone with a short breath of noise on the stroke.
const timpani = () => {
  let ph = 0, lp = 0;
  return norm(Array.from({ length: 6400 }, (_, i) => {
    const t = i / 6400;
    ph += (TAU * (73.4 + 14 * Math.exp(-t * 30))) / 32000;
    lp += (rnd() * 2 - 1 - lp) * 0.07;
    const body = Math.sin(ph) + 0.45 * Math.sin(ph * 1.5) * Math.exp(-t * 4) + 0.25 * Math.sin(ph * 1.98) * Math.exp(-t * 7);
    return (body + lp * 2 * Math.exp(-t * 25)) * Math.exp(-t * 4) * Math.min(1, i / 40) * (1 - Math.max(0, t - 0.9) * 10);
  }), 23000);
};

// name, wave, loop start (-1 none), samples per cycle at pitch $1000
const INSTR = [
  ['strings', strings(), 2048, 128], ['choir', choir(), 0, 128], ['bass', bass(), 1024, 128], ['horn', horn(), 2048, 64],
  ['oboe', oboe(), 2048, 64], ['harp', harp(), 5120, 64], ['bell', bell(), 3072, 64], ['timpani', timpani(), -1, 128],
];
const I = Object.fromEntries(INSTR.map(([n], i) => [n, i]));

// ---------------------------------------------------------------- the song
const BPM = 80;
const TICKS_PER_BEAT = (200 * 60) / BPM;   // the driver's timer runs at 200 ticks a second
const BARS = 28;
const LOOP_BAR = 4;
const SEMI = { C: 0, 'C#': 1, D: 2, Eb: 3, E: 4, F: 5, 'F#': 6, G: 7, 'G#': 8, A: 9, Bb: 10, B: 11 };
const hz = (name) => {
  const m = /^([A-G][#b]?)(\d)$/.exec(name);
  return 440 * Math.pow(2, (SEMI[m[1]] + (+m[2] + 1) * 12 - 69) / 12);
};
const events = [];                          // [tick, order, bytes]
const at = (beat, order, bytes) => events.push([Math.round(beat * TICKS_PER_BEAT), order, bytes]);
const env = (a, d, sl, sr) => [0x80 | (d << 4) | a, (sl << 5) | sr];

function note(voice, beat, beats, name, instr, vol, e, pan = 0, release = 0xb0, cents = 0) {
  const p = instr === I.timpani
    ? Math.round((4096 * hz(name)) / hz('D2'))
    : Math.round((hz(name) * Math.pow(2, cents / 1200) * INSTR[instr][3] * 4096) / 32000);
  if (p > 0x3fff) throw new Error('too high: ' + name);
  const l = Math.round(vol * Math.min(1, 1 - pan));
  const r = Math.round(vol * Math.min(1, 1 + pan));
  at(beat, 2, [1, voice, p & 255, p >> 8, instr, l, r, ...e]);
  if (release !== null) at(beat + beats - 0.06, 1, [2, voice, release]);
}
// A melody written as [note, beats] pairs, starting at a bar; the lengths must fill whole bars.
function line(voice, bar, notes, instr, vol, e, pan) {
  let beat = bar * 4;
  for (const [name, beats] of notes) {
    if (name) {
      note(voice, beat, beats, name, instr, vol, e, pan);
      if (voice === 5) note(3, beat + 0.06, beats - 0.06, name, instr, Math.round(vol * 0.42), e, pan > 0 ? -0.6 : 0.6, 0xb0, 7);
    }
    beat += beats;
  }
  if (beat % 4 !== 0) throw new Error(`line at bar ${bar} does not end on a bar`);
}

// bar -> [bass, strings, choir]
const CHORDS = [
  // intro
  ['D2', 'A2', 'D3'], ['D2', 'A2', 'D3'], ['D2', 'A2', 'F3'], ['A1', 'E3', 'G3'],
  // A: the theme (Dorian: the major IV)
  ['D2', 'A2', 'F3'], ['A1', 'G3', 'C4'], ['C2', 'G3', 'E3'], ['G1', 'D3', 'B3'],
  ['D2', 'A2', 'F3'], ['C2', 'G3', 'E3'], ['A1', 'E3', 'C4'], ['D2', 'A2', 'F3'],
  // B: borrowed B flat, then the dominant
  ['Bb1', 'F3', 'A3'], ['C2', 'G3', 'E3'], ['D2', 'A2', 'F3'], ['D2', 'A2', 'C4'],
  ['Bb1', 'F3', 'D3'], ['C2', 'G3', 'E3'], ['G1', 'D3', 'Bb3'], ['A1', 'E3', 'C#3'],
  // A': the theme with the counter-melody
  ['D2', 'A2', 'F3'], ['A1', 'G3', 'C4'], ['C2', 'G3', 'E3'], ['G1', 'D3', 'B3'],
  ['Bb1', 'F3', 'D3'], ['C2', 'G3', 'E3'], ['D2', 'A2', 'F3'], ['A1', 'E3', 'C#3'],
];
if (CHORDS.length !== BARS) throw new Error('chord count');
CHORDS.forEach(([low, str, voice3], bar) => {
  const b = bar * 4;
  note(0, b, 4, low, I.bass, 36, env(9, 3, 7, 0), 0);
  note(1, b, 4, str, I.strings, 20, env(6, 2, 7, 0), -0.4, 0xb2);
  note(2, b, 4, voice3, bar < 12 || bar >= 20 ? I.strings : I.choir, bar < 4 ? 12 : 18, env(5, 2, 7, 0), 0.4, 0xb2);
});

// Intro: the bell hints at the theme.
for (const [b, n, pan] of [[1, 'D5', -0.4], [3, 'A5', 0.35], [8, 'G5', 0.2], [10, 'E5', -0.3], [13, 'F5', 0]]) {
  note(7, b, 2, n, I.bell, 34, env(15, 6, 5, 17), pan, 0xb4);
}

// M1, "The World Tree": up a fifth, sinking, trying to rise again. A asks (ending open on the G chord) and answers
// (reaching D5, then settling home). The first two bars return unchanged each time so the theme can be remembered.
const OPENING = [['D4', 2], ['A4', 1.5], ['G4', 0.5], ['E4', 2], ['F4', 2],
  ['E4', 2], ['C5', 1.5], ['B4', 0.5]];                 // the same rise and fall, from higher up
line(5, 4, [...OPENING, ['G4', 3], ['A4', 1]], I.horn, 46, env(10, 3, 6, 4), 0.05);
line(5, 8, [['D4', 2], ['A4', 1], ['D5', 1], ['C5', 1.5], ['G4', 0.5], ['E4', 2],
  ['E4', 1.5], ['F4', 0.5], ['G4', 1], ['E4', 1], ['D4', 4]], I.horn, 46, env(10, 3, 6, 4), 0.05);

// B: the oboe states a two-bar call, then repeats it higher.
line(5, 12, [['F5', 2], ['D5', 1], ['C5', 1], ['E5', 3], ['C5', 1], ['D5', 2], ['A4', 2], ['A4', 3], ['C5', 1],
  ['F5', 2], ['D5', 1], ['F5', 1], ['G5', 3], ['E5', 1], ['G5', 2], ['D5', 2], ['E5', 2], ['C#5', 2]],
  I.oboe, 32, env(10, 3, 6, 3), 0.15);

// A': the theme returns and this time keeps climbing, to its one high point (E5); the oboe moves while the horn holds.
line(5, 20, [...OPENING, ['G4', 2], ['B4', 2], ['D5', 3], ['C5', 1], ['E5', 3], ['D5', 1],
  ['D5', 2], ['A4', 2], ['A4', 2], ['C#5', 2]], I.horn, 50, env(10, 3, 6, 4), -0.1);
line(7, 20, [[null, 2], ['F5', 2], ['E5', 3], ['C5', 1], ['G5', 2], ['E5', 2], ['D5', 4],
  ['F5', 2], ['A5', 2], ['G5', 4], ['F5', 4], ['E5', 4]], I.oboe, 20, env(9, 3, 6, 3), 0.5);

// Harp arpeggios in B and A'.
for (let bar = 12; bar < BARS; bar++) {
  const [low, str, voice3] = CHORDS[bar];
  const up = (n, octaves) => n.slice(0, -1) + (+n.slice(-1) + octaves);
  const shape = [up(low, 2), up(str, 1), up(voice3, 1), up(low, 3), up(voice3, 1), up(str, 1), up(low, 2), up(str, 1)];
  shape.forEach((n, i) => note(4, bar * 4 + i * 0.5, 0.5, n, I.harp, 22, env(15, 5, 5, 19), i % 2 ? 0.3 : -0.3, null));
}

// Timpani: marks the sections and drives A'.
const roll = (from, to) => { for (let b = from; b < to; b += 0.25) note(6, b, 0.25, 'A1', I.timpani, 14 + Math.round((b - from) * 10), env(15, 7, 7, 0), 0, null); };
roll(14, 16);
roll(78, 80);
for (const bar of [4, 8, 12, 16]) note(6, bar * 4, 1, 'D2', I.timpani, 46, env(15, 7, 7, 0), 0, null);
for (let bar = 20; bar < BARS; bar++) {
  note(6, bar * 4, 1, 'D2', I.timpani, 48, env(15, 7, 7, 0), 0, null);
  note(6, bar * 4 + 2.5, 0.5, 'A1', I.timpani, 24, env(15, 7, 7, 0), 0, null);
}

// ---------------------------------------------------------------- compile the event stream
events.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
const stream = [];
let now = 0;
let loopOffset = -1;
const wait = (to) => {
  let d = to - now;
  while (d > 0) {
    const w = Math.min(255, d);
    stream.push(0, w);
    d -= w;
  }
  now = to;
};
const end = BARS * 4 * TICKS_PER_BEAT;
const loopTick = LOOP_BAR * 4 * TICKS_PER_BEAT;
for (const [t, , bytes] of events) {
  if (t >= end) continue;
  if (loopOffset < 0 && t >= loopTick) {
    wait(loopTick);
    loopOffset = stream.length;
  }
  wait(t);
  stream.push(...bytes);
}
wait(end);
for (let v = 0; v < 8; v++) stream.push(2, v, 0xb2);   // release everything before jumping back
stream.push(5);

// ---------------------------------------------------------------- sound memory
const DIR = 0x02;
const ECHO_START = 0xc000;
const EDL = 8;                              // 128 ms, 16 KB
const dsptab = [
  [0x6c, 0x60], [0x4c, 0], [0x5c, 0xff], [0x5c, 0], [0x5d, DIR], [0x0c, 0x7f], [0x1c, 0x7f], [0x2c, 0x2c], [0x3c, 0x2c],
  [0x0d, 0x3c], [0x6d, ECHO_START >> 8], [0x7d, EDL], [0x4d, 0b10111110], [0x3d, 0], [0x2d, 0],
  ...[0x0c, 0x21, 0x2b, 0x2b, 0x13, 0xfe, 0xf3, 0xf9].map((v, i) => [i * 16 + 15, v]),
];
const CODE = 0x0300;
const driver = fs.readFileSync(path.join(here, 'snes', 'spc_driver.s'), 'utf8');
const build = (songAt, loopAt, dspAt, fxAt) => assembleSpc(
  `NOISECLK = $0e\nHOLDSTART = 1\nsong = ${songAt}\nsongloop = ${loopAt}\ndsptab = ${dspAt}\nsfxtab = ${fxAt}\n` + driver, CODE);
const probe = build(0x2000, 0x2000, 0x1000, 0x1000);
const bitsAt = CODE + probe.code.length;
const dspAt = bitsAt + 8;
const fxAt = dspAt + dsptab.length * 2 + 1;
const songAt = fxAt;                        // this sketch has no sound effects
const { code } = build(songAt, songAt + loopOffset, dspAt, fxAt);
if (code.length !== probe.code.length) throw new Error('driver size changed between passes');

const image = new Uint8Array(0x10000);
image.set(code, CODE);
image.set([1, 2, 4, 8, 16, 32, 64, 128], bitsAt);
image.set(dsptab.flat().concat(0xff), dspAt);
image.set(stream, songAt);
let free = (songAt + stream.length + 0xff) & ~0xff;
const samplesAt = free;
INSTR.forEach(([, wave, loop], i) => {
  const brr = brrEncode(wave, loop);
  const start = free;
  free += brr.length;
  const lp = loop >= 0 ? start + (loop / 16) * 9 : start;
  image.set(brr, start);
  image.set([start & 255, start >> 8, lp & 255, lp >> 8], DIR * 256 + i * 4);
});
if (free > ECHO_START) throw new Error('sound memory full');

const seconds = ((BARS + 8) * 4 * 60) / BPM;          // once through, then 8 bars past the loop
const result = renderSpc(image.slice(0x0200, free), 0x0200, CODE, seconds);
let peak = 0;
let clipped = 0;
for (const v of result.samples) {
  peak = Math.max(peak, Math.abs(v));
  if (Math.abs(v) >= 32760) clipped++;
}
fs.writeFileSync(path.join(outDir, 's01_title_sketch5.wav'), wav(result.samples));
const sectionLoudness = [0, 4, 12, 20, 28].map((bar) => {
  const from = bar * 3 * 64000;
  const part = result.samples.slice(from, from + 4 * 3 * 64000);
  return Math.round(Math.sqrt(part.reduce((s, v) => s + v * v, 0) / part.length));
});
for (const [name, wave, loop] of INSTR) {
  console.log(`  ${name.padEnd(8)} ${(wave.length / 16) * 9} B${loop >= 0 ? `, loop join error ${loop > 0 ? Math.abs(wave[wave.length - 1] - wave[loop - 1]) : 0}` : ''}`);
}
// A loop is seamless when what leads into its end matches what leads into its start.
for (const [name, wave, loop] of INSTR) {
  if (loop < 64) continue;
  let worst = 0;
  for (let k = 1; k <= 64; k++) worst = Math.max(worst, Math.abs(wave[wave.length - k] - wave[loop - k]));
  console.log(`  ${name.padEnd(8)} worst mismatch before the loop point ${worst}`);
}
console.log(`song data ${stream.length} B, samples ${free - samplesAt} B, echo ${EDL * 2} KB`);
console.log(`${seconds} s rendered, peak ${peak}, clipped ${clipped}, loop at bar ${LOOP_BAR + 1}`);
console.log(`loudness (intro, A, B, A', after loop): ${sectionLoudness.join(' ')}; times looped ${result.ports[1]}`);
