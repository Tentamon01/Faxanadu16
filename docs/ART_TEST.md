# Art quality test (candidate art, not yet in the game)

A side-by-side test for the 16-bit quality brief. Production art in `content/test/` is unchanged.

![Current art (left) and test art (right)](screenshots/showcase_compare.png)

Every animation frame, magnified (hero rows: idle, walk, attack, damage; then the same for the enemy):

![Animation frames](screenshots/showcase_animation_frames.png)

## Run it

`faxanadu.exe --scene showcase` (or `--scene showcase-old`), from the build folder.

| Key | Action |
|---|---|
| Tab | Switch between test art and current art |
| Left / Right | Walk |
| X | Hero attack |
| C | Hero damage |
| Z | Enemy attack |
| V | Enemy damage |
| Escape | Quit |

## What is in the test

| Item | File in `content/showcase/` | Current art | Test art |
|---|---|---|---|
| Hero | `hero.png` + `.json` | 32x32; attack is one pose, no damage clip | 48x48; idle 4, walk 8, attack 6, damage 3 |
| Enemy | `enemy.png` + `.json` | 24x24; 3 frames | 48x48; idle 4, walk 6, attack 5, damage 2 |
| Building | `building.png` | 144x144 shop | 208x176 tavern: shingles, dormer, jettied timber floor, quoins, arched door |
| Ground | `ground.png` | 2 tiles used | 4 surface variants and a 32x32 repeating rubble block |
| Background | `sky`, `clouds`, `peaks`, `ridge`, `woods`, `front` | 4 layers | 6 layers, with drifting clouds, a castle and a foreground |
| Animated object | `brazier.png` + `.json` | 4-frame campfire | 8-frame brazier |

Sources are in `tools/art/aseprite/showcase_source/` (one `.aseprite` per image) and are written by
`tools/art/aseprite/build_showcase.lua`. **Running the script overwrites them**, so hand edits must be
saved under a new name or the script retired for that asset first. The sources hold one flattened
layer and no animation tags.

Every image has at most 15 opaque colours, checked by `tests/unit/showcase_tests.cpp`. The full-screen
composition uses more colours and layers than a SNES could show at once; this is PC art.

## Limits, honestly

- This is art drawn by a script. It is a clear step up in detail and structure, but it is not at the
  level of Trials of Mana or Chrono Trigger. Those were hand-placed pixel by pixel, frame by frame.
- Character motion is jointed-puppet motion: parts rotate, but cloth, hair and face barely change.
  The head is one drawing (plus one for damage).
- Animations were checked as still frames, not watched in motion.
- Buildings and background layers are single compositions. More buildings need more drawing, and the
  ground and layers repeat visibly over long distances.
- The best next gain would come from an artist repainting these in Aseprite, using them as layout and
  size guides.

## Before replacing production art

- The new hero lacks the jump, fall, land and climb clips the game needs.
- The hero's sword is part of the frames; the game currently draws a separate thrust sword.
- Cells grow from 32x32 to 48x48, so draw offsets must change. Collision boxes can stay.
- Attack reach and timing must be matched to the new swing.

## Pixelorama or Aseprite

**Recommendation: stay with Aseprite.** Changing editor would not by itself improve the art.

- Our pipeline depends on running Lua scripts in Aseprite batch mode, and Aseprite is already installed.
- Pixelorama is free and open source, with tilemap layers and extensions. Its
  [itch.io page](https://orama-interactive.itch.io/pixelorama) lists command-line export, but I found no
  official documentation for it (see [the discussion](https://github.com/Orama-Interactive/Pixelorama/discussions/579)),
  and nothing showing a batch scripting equivalent to ours. I did not install or try it.
- It is a reasonable free choice for a collaborator who paints by hand, as long as they deliver PNG
  sheets with the same cell sizes and colour limit.

## Hero proportion study (awaiting approval)

![Before and corrected](screenshots/hero_proportions_compare.png)

`content/showcase/hero_proportions.png` is one standing frame, hand-placed: about 5 heads tall (was about 3), 43 pixels
instead of 38, with a smaller head set on a neck, wider shoulders, a waist, elbows and knees. The animations and the game
still use the old proportions. Once approved: redo idle, walk, run, attack, jump and damage, then check
alignment against the unchanged collision box.

The tavern was also corrected after review: its roof is one front-facing surface (a hard shading edge
had made it look like two walls) and its windows and door are symmetrical.

## Equipment looks (standing pose only)

The hero must look different for each equipped weapon and armor. The standing pose is split into 48x48 layers in
`content/showcase/layers/`, all with the same origin, drawn back to front:

1. `cloak`
2. `arm_back_<armor>`
3. `body_<armor>`
4. `head`
5. `weapon_<weapon>`
6. `arm_front_<armor>` (drawn over the grip, so the weapon looks held)

Test options: armors `plate` and `leather`, weapons `short_sword` and `long_sword`.

![All combinations](screenshots/hero_equipment_combos.png)

![Layers](screenshots/hero_layers.png)

- A new weapon needs one layer; a new armor needs a body and both arms.
- The back arm is built like the sword arm (shoulder, sleeve, forearm, cuff, hand).
- Each layer keeps to 15 colours plus transparency.
- `hero_proportions.png` is the plate and short sword combination, flattened.
- Not built: compositing in the engine, and animation frames for the layers. Weapons of different lengths may need
  their own attack timing and reach.
