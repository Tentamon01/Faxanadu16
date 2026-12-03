// S01 "The World Tree": the main title.
//   node tools/music/s01_title.mjs   ->  audio/renders/sketches/s01_title_sketch6.wav
// Original composition.
import { I, createSong } from './engine.mjs';

const { note, line, env, render } = createSong(80);
const BARS = 28;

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

render({ bars: BARS, loopBar: 4, file: 's01_title_sketch6.wav', sections: [0, 4, 12, 20, 28] });
