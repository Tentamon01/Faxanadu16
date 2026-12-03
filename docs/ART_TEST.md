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
| Hero | `hero.png` + `.json` | 32x32; attack is one pose, no damage clip | 64x48; idle 4, walk 8, attack 6, damage 3, run 8, jump 3 |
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
- Cells grow from 32x32 to 64x48 (hero) and 48x48 (enemy), so draw offsets must change. Collision boxes can stay.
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

## Hero animations (awaiting approval)

![Preview](screenshots/hero_animations.gif)

![All frames](screenshots/hero_animation_frames.png)

The hero is about 5 heads tall, in 64x48 cells: idle 4, walk 8, attack 6, hurt 3, run 8, jump 3, land 1 and
climb 2 frames. The preview's top row is idle, walk, run; the bottom row attack, hurt, jump. Approved cloak: it hangs
from both shoulders and sweeps back with movement.

**Skeleton.** All arms and legs use bones of fixed length, so joints cannot stretch or separate: upper arm 7.5 px,
forearm 7, thigh and shin 9. At rest the elbow sits near the waist. Walk follows contact, down, passing, up; run adds a
flight phase and pumping arms; jump is rise, apex, fall; the attack winds up, steps in and follows through.
Poses are built from general animation and figure-drawing guidance, not traced from references:
[body proportions](https://www.proko.com/course-lesson/human-proportions-average-figure/notes),
[walk cycle](https://en.wikipedia.org/wiki/Walk_cycle),
[run cycle](https://www.animationmentor.com/blog/animating-dynamic-run-cycles/),
[melee attacks](https://www.slynyrd.com/blog/2018/9/8/pixelblog-9-melee-attacks).

**In the game** (combat and platformer scenes) since approval:

![In game](screenshots/hero_in_game.png)

- `content/test/player/hero_look.json` maps equipped items to layers; the sheet is rebuilt when equipment changes.
  No armor shows the plate look; `leather_armor` shows the jerkin. The platformer scene shows the default look.
- The collision box is unchanged (12x20). The art stands about 45 px tall, so the head rises well above the box
  and can overlap low ceilings and enemies.
- Melee reach changed to match the blade: 24 px for the short sword, 30 px for the long sword (was 14), covering
  8 to 20 px above the feet. This affects balance.
- Climbing is drawn from the side, not from behind. The scroll scene still uses the old hero.

The tavern was also corrected after review: its roof is one front-facing surface (a hard shading edge
had made it look like two walls) and its windows and door are symmetrical.

## Equipment looks (all animations)

The hero must look different for each equipped weapon and armor. The hero is split into layer sheets with 64x48 cells in
`content/showcase/layers/`, all with the same origin, drawn back to front:

1. `cloak`
2. `arm_back_<armor>`
3. `body_<armor>`
4. `collar`
5. `head`
6. `weapon_<weapon>`
7. `arm_front_<armor>` (drawn over the grip, so the weapon looks held)

Test options: armors `plate` and `leather`, weapons `short_sword` and `long_sword`.

![All combinations](screenshots/hero_equipment_combos.png)

- A new weapon needs one layer; a new armor needs a body and both arms.
- The back arm is built like the sword arm (shoulder, sleeve, forearm, cuff, hand).
- Each layer keeps to 15 colours plus transparency.
- `hero_proportions.png` is the plate and short sword combination, flattened.
- Weapons of different lengths may need
  their own attack timing and reach.
