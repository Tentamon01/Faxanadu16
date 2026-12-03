# S01 Main title: "The World Tree" (sketch 6)

Status: sketch 6 **approved by the director** as the title theme (2026-12-03). SNES-style preview only; no PC version.

Build: `node tools/music/s01_title.mjs` writes `audio/renders/sketches/s01_title_sketch6.wav` (not committed).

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
| Voices | 8 of 8: bass, strings, third part, harp, horn/oboe, timpani, bell/counter-melody , lead double |
| Samples | 8 instruments, about 29 KB (budget 34 KB) |
| Song data | about 5 KB |
| Echo | 128 ms, 16 KB (default plan is 64 ms) |

The lead double, the harp and the counter-melody are the parts to give up to sound effects.
No sound-effect space is reserved in this sketch, so the budget must be rechecked with effects added.

## Not verified

- Nobody has listened to it. Only level was checked: no clipped samples.
- Played by the preview renderer from the Anaroch project (an approximation); not run on an emulator or hardware.
- The melody has not been checked by ear for resemblance to existing tunes.
- No PC version yet.

## Changes in sketch 2

Instruments rebuilt in code: attacks and one-cycle vibrato loops for strings, horn and oboe, a bowed bass,
a plucked-string model for the harp, and a slightly detuned double of the lead on the eighth voice.
Same notes as sketch 1. Not yet listened to by the author of the code.

## Director's feedback

Sketch 3 replaced seven instruments with CC0 recordings (commit f2baeb9). The director preferred sketch 2, so the
synthesised instruments are current. The recordings and `prepare_samples.py` are kept but not used.

## Changes in sketch 4

The director asked for a better melody. Sketch 2 instruments, chords and form are unchanged.

- The theme's first two bars (M1) now return unchanged in A and A'.
- A is a question ending open and an answer ending on D.
- B is a two-bar call, repeated higher.
- A' climbs to the horn's one high point (E5) in its sixth bar; the oboe counter-melody is rewritten to fit.

Not yet heard, and not checked by ear for resemblance to existing tunes.

## Changes in sketch 5

The director heard a ticking loop in a long held instrument at the start. Likely cause: the double bass's attack noise
reached into its short loop and repeated with it. Attack noise and harmonic swells now end before every loop point.
Not yet confirmed by ear.

## Changes in sketch 6

The tick was still there in sketch 5. Measured cause: the BRR encoder forced the block at each loop point to filter 0,
which made that block far noisier than the rest. It is now encoded to suit both ways of reaching it.
RMS error of that block, before and after (typical block in brackets): strings 271 to 17 (16), bass 1197 to 164 (25),
horn 1127 to 111 (30). The choir, harp and bell loop blocks are unchanged. The director confirmed the tick is gone.
