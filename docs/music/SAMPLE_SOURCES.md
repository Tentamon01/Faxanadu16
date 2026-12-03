# Sample Sources

No track currently uses these: title sketch 3 did, and sketch 2 was preferred.

## VSCO 2 Community Edition

- Source: https://github.com/sgossner/VSCO-2-CE
- Licence: CC0 1.0 Universal (the repository's LICENSE file, read before use)
- Downloaded: 2026-12-03
- Local copy (not committed): `audio/samples/master/vsco2ce/`

| File | Folder in the source repository | Instrument | Measured pitch |
|---|---|---|---|
| VlnEns_susVib_D3_v1.wav | Strings/Violin Section/susVib | strings | 293 Hz |
| BKCtbss_SusVib_C#2_v1_rr1.wav | Strings/Solo Contrabass/SusVib | bass | 139 Hz |
| MOHorn_sus_F4_v1_1.wav | Brass/F Horn/sus | horn | 699 Hz |
| Oboe_Vib_D5_v1_Main.wav | Woodwinds/Oboe/Vib | oboe | 1175 Hz |
| KSHarp_D4_mf.wav | Strings/Harp | harp | 292 Hz |
| glock_medium_G5.wav | Percussion/Glock | bell | 1580 Hz |
| Timpani3_Hit_v3_rr1_Sum.wav | Percussion/Timpani | timpani | tuned as 71 Hz (strongest partials 143 and 212 Hz) |

Also downloaded, not used yet: `MOHorn_sus_C3_v2_1.wav`, `Oboe_Vib_D4_v1_Main.wav`, `KSHarp_E5_mf.wav`.

Pitches are measured from the audio; the note names in the file names do not all use the same octave numbering.

## Preparation

`python tools/music/prepare_samples.py` (standard library only) writes `audio/samples/snes/s01.json` (not committed):
mix to mono, cut leading silence, resample to 8–16 kHz, keep an attack plus a loop of whole cycles, even out the
loop's level, crossfade the join, normalise. The timpani is a one-shot with a fade-out.

The choir is not from a recording; `tools/music/s01_title.mjs` synthesises it.
