// T01 main town: warm, singable, with a shadow.
//   node tools/music/t01_town.mjs   ->  audio/renders/sketches/t01_town_sketch2.wav
// Original composition. D Dorian, 96 BPM. Signature: a lilting F-A-D climb.
import { I, createSong } from './engine.mjs';

const { note, line, env, render } = createSong(96);

// chord -> [bass root, bass fifth, strings low, strings high]
const C = {
  Dm: ['D2', 'A2', 'F3', 'A3'], G: ['G1', 'D2', 'D3', 'B3'], F: ['F2', 'C2', 'A3', 'C4'], C: ['C2', 'G1', 'E3', 'G3'],
  E7: ['E2', 'B1', 'G#3', 'D4'], A7: ['A1', 'E2', 'G3', 'C#4'], D7: ['D2', 'A1', 'F#3', 'C4'],
};
const FORM = [
  'Dm G Dm G',                  // intro
  'Dm G Dm G F C E7 A7',        // A
  'Dm G Dm G F C A7 Dm',        // A'
  'F C D7 G C G E7 A7',         // B: secondary dominants
  'Dm G Dm G F C Dm A7',        // A'' leads back into A
].join(' ').split(' ');
const BARS = FORM.length;
if (BARS !== 36) throw new Error('form');

FORM.forEach((name, bar) => {
  const [root, fifth, low, high] = C[name];
  const b = bar * 4;
  note(0, b, 1.75, root, I.bass, 36, env(12, 3, 6, 6), 0);
  note(0, b + 2, 1.5, fifth, I.bass, 28, env(12, 3, 6, 6), 0);
  note(1, b, 4, low, I.strings, bar < 4 ? 11 : 15, env(7, 2, 7, 0), -0.45, 0xb2);
  note(2, b, 4, high, I.strings, bar < 4 ? 9 : 13, env(7, 2, 7, 0), 0.45, 0xb2);
  // harp: a rolling figure in eighths
  const up = (n, octaves) => n.slice(0, -1) + (+n.slice(-1) + octaves);
  const shape = [up(root, 2), up(low, 1), up(high, 1), up(low, 1), up(fifth, 2), up(low, 1), up(high, 1), up(low, 1)];
  shape.forEach((n, i) => note(4, b + i * 0.5, 0.5, n, I.harp, i ? 17 : 22, env(15, 5, 5, 19), i % 2 ? 0.35 : -0.25, null));
});

const R = null;
// The tune: a lilting three-note climb (F A D) that sings out, then comes down by step.
const HOOK = [['F4', 0.5], ['A4', 0.5], ['D5', 1.5], ['C5', 0.5], ['A4', 1],
  ['B4', 1.5], ['G4', 0.5], ['D4', 1], ['G4', 0.5], ['A4', 0.5],
  ['F4', 0.5], ['A4', 0.5], ['D5', 1.5], ['E5', 0.5], ['F5', 1],
  ['D5', 2], ['B4', 1], ['G4', 0.5], ['B4', 0.5]];
const A_END = [['C5', 1.5], ['A4', 0.5], ['C5', 0.5], ['F5', 0.5], ['E5', 1], ['E5', 1.5], ['C5', 0.5], ['G4', 2],
  ['G#4', 0.5], ['B4', 0.5], ['D5', 1.5], ['C5', 0.5], ['B4', 1], ['A4', 3], [R, 1]];
const A2_END = [['C5', 1.5], ['A4', 0.5], ['F5', 2], ['E5', 1], ['D5', 0.5], ['C5', 0.5], ['G4', 1], ['E5', 1],
  ['C#5', 1.5], ['B4', 0.5], ['A4', 1], ['C#5', 1], ['D5', 3], [R, 1]];
const oboe = (bar, notes) => line(5, bar, notes, I.oboe, 34, env(10, 3, 6, 3), 0.1);
oboe(4, [...HOOK, ...A_END]);
oboe(12, [...HOOK, ...A2_END]);
// B: the horn takes over, lower and smoother.
line(5, 20, [['A4', 1.5], ['G4', 0.5], ['F4', 1], ['A4', 1], ['G4', 3], ['E4', 0.5], ['G4', 0.5],
  ['F#4', 1.5], ['E4', 0.5], ['D4', 1], ['A4', 1], ['B4', 3], [R, 1],
  ['E4', 1], ['G4', 1], ['C5', 1.5], ['B4', 0.5], ['B4', 1.5], ['A4', 0.5], ['G4', 2],
  ['G#4', 1], ['B4', 1], ['D5', 1.5], ['C5', 0.5], ['C#5', 4]], I.horn, 44, env(10, 3, 6, 4), -0.1);
oboe(28, [...HOOK, ['C5', 1.5], ['A4', 0.5], ['F5', 2], ['E5', 1], ['D5', 0.5], ['C5', 0.5], ['G4', 1], ['E5', 1],
  ['F5', 1.5], ['E5', 0.5], ['D5', 1], ['A4', 1], ['A4', 1], ['C#5', 1], ['E5', 1], ['C#5', 1]]);

// Counter-melody on the eighth voice: long notes under the tune (horn), over it (oboe in B).
const ANSWER = ['F3', 'G3', 'A3', 'B3', 'A3', 'G3', 'E3', 'F3'];
ANSWER.forEach((n, i) => note(7, (12 + i) * 4, 3.5, n, I.horn, 20, env(8, 3, 6, 2), 0.5, 0xb2));
['F5', 'E5', 'F#5', 'D5', 'E5', 'D5', 'D5', 'E5'].forEach((n, i) =>
  note(7, (20 + i) * 4 + 2, 2, n, I.oboe, 13, env(8, 3, 6, 2), 0.5, 0xb2));
['F3', 'G3', 'A3', 'B3', 'A3', 'G3', 'F3', 'E3'].forEach((n, i) => note(7, (28 + i) * 4, 3.5, n, I.horn, 20, env(8, 3, 6, 2), 0.5, 0xb2));

// Bell: a market-square chime in the intro and at each return.
for (const [beat, n] of [[1, 'D5'], [2, 'B5'], [9, 'D5'], [10, 'B5'], [48, 'A5'], [112, 'D5'], [113, 'B5']]) {
  note(6, beat, 2, n, I.bell, 24, env(15, 6, 5, 17), beat % 2 ? 0.4 : -0.4, 0xb4);
}

render({ bars: BARS, loopBar: 4, file: 't01_town_sketch2.wav', sections: [0, 4, 12, 20, 28] });
