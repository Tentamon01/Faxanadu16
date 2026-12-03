# S01 Main title: "The World Tree" (sketch 3)

Status: melody and arrangement **sketch**, awaiting the director's ears. Not approved.

Build: `python tools/music/prepare_samples.py`, then `node tools/music/s01_title.mjs` writes `audio/renders/sketches/s01_title_sketch3.wav` (not committed).
Recordings and licence: [SAMPLE_SOURCES.md](../SAMPLE_SOURCES.md).

| Item | Value |
|---|---|
| Purpose | title screen |
| Atmosphere | solemn, hopeful against decline |
| Tempo, meter | 80 BPM, 4/4 |
| Key and mode | D Dorian: minor and melancholy, with a raised sixth (B) that lets the harmony lift to G major |
| Form | intro 4 bars, A 8, B 8, A' 8; loops from bar 5. About 84 s once, 72 s per loop |
| Melody | motif M1: up a fifth, sinking, trying to rise; horn |
| Counter-melody | oboe above the horn's long notes in A' |
| Bass | one root per bar, sustained |
| Percussion | timpani: section strokes, two rolls, a pulse in A' |

Chords (one per bar):

- Intro: Dm, Dm, Dm, Am7
- A: Dm, Am7, C, G, Dm, C, Am, Dm
- B: Bbmaj7, C, Dm, Dm7, Bb, C, Gm, A
- A': Dm, Am7, C, G, Bb, C, Dm, A (the A major leads back to Dm at the loop)

## SNES budget

| Item | Used |
|---|---|
| Voices | 8 of 8: bass, strings, third part, harp, horn/oboe, timpani, bell/counter-melody, lead double |
| Samples | 8 instruments, 33,858 bytes (budget 34 KB = 34,816 bytes) |
| Song data | about 5 KB |
| Echo | 128 ms, 16 KB (default plan is 64 ms) |

The lead double, the harp and the counter-melody are the parts to give up to sound effects.
No sound-effect space is reserved in this sketch, so the budget must be rechecked with effects added.

## Not verified

- Nobody has listened to it. Only level was checked: no clipped samples.
- Played by the preview renderer from the Anaroch project (an approximation); not run on an emulator or hardware.
- The melody has not been checked by ear for resemblance to existing tunes.
- Loops cut from recordings with vibrato may wobble or click audibly; only the sample step at the join was measured.
- The horn recording is high (699 Hz) and the oboe higher (1175 Hz); played far below that, tone and vibrato speed change.
- No PC version yet.

## Changes in sketch 3

Seven instruments now come from CC0 recordings; the choir is still synthesised. Same notes as sketches 1 and 2.
Not yet listened to by the author of the code.
