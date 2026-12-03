# SNES Audio Budget

These are standard S-DSP facts and planning budgets. Nothing has been measured on a driver or on hardware.

## Hardware limits

- 8 voices, each playing one BRR sample at a time. A chord costs one voice per note.
- 64 KB audio RAM shared by driver code, song data, sound effects, sample directory, samples and echo buffer.
- BRR: 9 bytes for every 16 samples (about 0.56 byte per sample). Loop points on 16-sample boundaries.
- Output 32 kHz with Gaussian interpolation, which softens the top end.
- Per voice: ADSR or GAIN envelope, left and right volume, pitch.
- One shared echo unit with an 8-tap filter. Buffer cost is 2 KB per 16 ms of delay, up to 240 ms (30 KB).
- One noise generator (one rate for all voices using it) and voice-to-voice pitch modulation.
- The SPC700 runs the driver; the main CPU can only talk to it through four ports. Samples cannot be streamed
  freely, so a song's set is loaded before it plays.

## ARAM plan

| Part | Budget |
|---|---|
| Driver and variables | 6 KB |
| Sound effects (data and samples) | 9 KB |
| Song data | 5 KB |
| Echo (64 ms default) | 8 KB |
| Music samples | 34 KB |
| Margin | 2 KB |

The real driver and effect sizes must replace these estimates once TAD (or another driver) is built.
A song may trade echo for samples: 32 ms frees 4 KB; 128 ms costs 8 KB more.

## Voice plan

| Voices | Role | When a sound effect plays |
|---|---|---|
| 1 | lead melody | never taken |
| 2 | bass | never taken |
| 3-4 | harmony | never taken |
| 5 | counter-melody | never taken |
| 6 | percussion (drums share it) | never taken |
| 7-8 | ornaments, doubles, echo notes | may be muted |

TAD uses two sound-effect channels that mute song channels while they play. So a song must still work with
voices 7 and 8 silent.

## Per-track budget sheet

```
Voices used per section:      Samples (IDs and KB):        Total sample KB (max 34):
Echo delay and cost:          Song data KB:                Parts safe to lose to effects:
```

## Techniques

Share core samples across songs; use short single-cycle loops for basses and pads; arpeggiate instead of
holding chords; fake extra echo with quiet repeated notes; lower the sample rate of dark instruments first.
