# Production Workflow

## Tools

| Tool | Use it for | Do not rely on it for |
|---|---|---|
| **Furnace** | Primary composing tool. Writing each song as 8 tracker channels with the SNES chip selected, so limits apply from the first note | Producing the file the SNES game will play (see below) |
| **Renoise** (commercial) | Building and trimming samples; PC arrangements with extra layers and effects; final PC render | MIDI export (it has none built in) or anything SNES |
| **Terrific Audio Driver** (TAD) | Recommended SNES delivery: a homebrew driver that plays songs written in MML, with its own editor and sound-effect support | Importing Furnace or Renoise files |
| **SNES Tracker** | Optional experiment only | Its current release state could not be confirmed |

**Tested on the installed copy** (Furnace 0.6.8.3, `G:\GitHub\Furnace Tracker`) with a bundled SNES demo:

- Command-line rendering to WAV works (`furnace -loops 0 -output out.wav song.fur`).
- Text export works (`-txtout`), useful for transcribing a song.
- ROM export (`-romout`) fails with "no matching ROM export target is available", shown in a dialog box.
  So this copy does not produce a SNES-playable file from the command line. Each SNES song must be
  **re-entered by hand** in the SNES driver's format. TAD is a recommendation from its published
  description; we have not tried it.

Sources: [Furnace SNES notes](https://tildearrow.org/furnace/doc/latest/7-systems/snes.html),
[Furnace releases](https://github.com/tildearrow/furnace/releases),
[Terrific Audio Driver](https://github.com/undisbeliever/terrific-audio-driver),
[SNES audio drivers](https://snes.nesdev.org/wiki/Audio_drivers),
[SNES Tracker](https://github.com/bazz1tv/snestracker).

## How Furnace and Renoise work together

They do not share song files. They share **samples** and a **written score**.

1. Make each instrument once: record or synthesise it (only sources we may legally use), trim and loop it in
   Renoise or a sample editor, with loop points on multiples of 16 samples.
2. Keep a high-quality master (44.1/48 kHz WAV) and a SNES copy (mono, reduced rate).
3. Load the SNES copy into Furnace and compose there.
4. For the PC version, recreate the arrangement in Renoise with the master samples, following the Furnace
   score. Same notes, tempo and loop bar; add layers, round-robins and reverb.
5. For SNES, transcribe to TAD MML with the same SNES samples.

## Steps for every track

Identity, brief, instruments, melody, harmony, bass, counter-melody, percussion, full structure,
loop check, PC version, SNES evaluation, SNES budget, documentation. Approval gates: after the brief,
after the melody (a piano-only sketch), and after the arrangement.

## Folders

```
audio/
  samples/master/     high-quality sources, with a licence note for each
  samples/snes/       reduced and looped copies
  songs/furnace/      NN_name.fur
  songs/renoise/      NN_name.xrns
  songs/snes/         NN_name.mml
  renders/pc/         final PC files
```

## What the game still needs

The engine has no audio at all yet. Playing music needs a mixer, a streamed or sampled playback format with
loop points, and a way to choose a track per scene. That is engine work, separate from composing.
