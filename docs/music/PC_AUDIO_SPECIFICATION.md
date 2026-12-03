# PC Audio Specification (proposed)

## Principle

Same notes, tempo, form and loop bar as the SNES version. The PC adds quality, not a different piece.

## Allowed enhancements

- Higher-quality samples of the same instruments, with velocity layers and round-robins.
- Doubled or divided strings, fuller choir, extra percussion detail.
- Quiet ambient layers per location (wind, water, fire).
- A moderate reverb with a short pre-delay, in the spirit of the SNES echo.

Limit: if the PC mix is muted down to the SNES parts, it must still sound complete.

## Delivery format (proposed; the engine cannot play audio yet)

- 48 kHz stereo, 16-bit.
- Ogg Vorbis, or WAV if decoding is not yet implemented.
- Loop start and loop end stored as sample positions in a data file beside each track.
- Intro and loop in one file; playback jumps from loop end to loop start.
- Loudness: about -16 LUFS integrated, peaks no higher than -1 dBTP; interiors may sit about 2 LU quieter.
- Reverb tail at the loop end is folded into the loop start so the seam is inaudible.

## Open engine work

Audio device output, mixer, decoder, looping, crossfades between scenes, volume settings, sound effects.
