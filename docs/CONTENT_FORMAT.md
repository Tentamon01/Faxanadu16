# Content Format (version 1)

Status: implemented for Milestone 2 (tilesets, sprite sheets with animations, maps with backgrounds).
Loader: `engine/resources/content_loader.cpp`. Test content: `content/test/`.

## Rules for every file

- UTF-8 JSON. Top level is an object.
- `"schema"` names the file type (`faxanadu.tileset`, `faxanadu.spritesheet`, `faxanadu.map`).
- `"version"` must be `1`. Unknown versions are rejected with a message.
- File paths inside a file are relative to that file's folder. Absolute paths also work.
- Images are PNG. Opaque colours in one image must not exceed 15 (palette index 0 is transparent).
  Pixels with alpha below 128 are transparent.
- Validation runs on the whole file before anything is used. Errors name the file and the field path:

  ```
  content/test/maps/test_field.json: tiles[12]: tile 300 is not in the tileset (has 32)
  ```

## Tileset: `faxanadu.tileset`

```json
{
  "schema": "faxanadu.tileset",
  "version": 1,
  "image": "../assets/tiles.png",
  "tile_size": 16,
  "animations": [
    { "tile": 5, "frames": [5, 6, 7], "ticks_per_frame": 10 }
  ]
}
```

- Tiles are numbered left to right, top to bottom. **Tile 0 is empty** and is never drawn.
- `animations` is optional. Each animated tile cycles through `frames` at `ticks_per_frame` logic
  updates per frame (60 updates = 1 second at the default rate).

## Sprite sheet: `faxanadu.spritesheet`

```json
{
  "schema": "faxanadu.spritesheet",
  "version": 1,
  "image": "../assets/hero.png",
  "cell": [24, 24],
  "animations": {
    "idle": { "loop": true, "frames": [ { "cell": 0, "ticks": 30 }, { "cell": 1, "ticks": 30 } ] },
    "walk": { "loop": true, "frames": [ { "cell": 2, "ticks": 6 }, { "cell": 3, "ticks": 6 } ] }
  }
}
```

- Cells are numbered left to right, top to bottom. The image size must be a whole number of cells.
- `loop` defaults to `true`. A non-looping clip stops on its last frame.
- Every frame needs `cell` (0 up to the cell count minus one) and `ticks` (1 to 600).
- Animations are data. Game code asks for them by name (`"idle"`, `"walk"`) and never hardcodes frame numbers.
- `light` is optional: a light the sprite carries, `{ "x": 43, "y": 30, "radius": 62, "color": [96, 232, 176],
  "glow": 70, "flicker": 8 }`, with `x` and `y` measured from a cell's top-left for a sprite facing right. The
  fields mean what they do for a map's lights. The world scene draws it for enemies.

## Map: `faxanadu.map`

Screens: the view is 384 x 224 pixels, 24 x 14 tiles, one screen. A world zone is a whole number of screens, so
`width` is a multiple of 24 and `height` a multiple of 14 (a test checks every map). The view moves one screen at a
time as the hero crosses an edge. Enemies start on the screen their spawn point lies in, kept at least 120 pixels
in from its sides, and stay on it.

```json
{
  "schema": "faxanadu.map",
  "version": 1,
  "tileset": "../tilesets/field.json",
  "width": 96,
  "height": 16,
  "tiles": [0, 0, 1, "..."],
  "collision": [0, 0, 1, "..."],
  "backgrounds": [
    { "image": "../assets/sky.png", "parallax_num": 0, "parallax_den": 1, "repeat_x": true, "y": 0 }
  ],
  "spawn": { "x": 32, "y": 160 }
}
```

- `tiles` and `collision` each hold exactly `width * height` entries, row by row (cell (x, y) is at index `y * width + x`).
- Tile ids must exist in the tileset.
- Collision values:

  | Value | Name | Meaning |
  |---|---|---|
  | 0 | none | free space |
  | 1 | solid | blocks movement |
  | 2 | one_way_up | solid only when landing from above, and not while dropping through (player controller, Milestone 3) |
  | 3 | ladder | climbable: Up while touching it starts a climb (player controller, Milestone 3) |
  | 4 | hazard | hurts on contact (the test scene resets the hero to the spawn point) |

- `backgrounds` is optional and drawn in order, first = furthest back.
  - `parallax_num / parallax_den` sets the horizontal scroll rate relative to the camera (0/1 fixed, 1/3 slow, 1/1 moves with the world). Both are integers; `parallax_den` is at least 1.
  - `repeat_x` wraps the image horizontally.
  - `y` is the screen row of the image's top edge.
  - Optional `parallax_y_num / parallax_y_den` scroll the layer up as the camera goes down (default 0: fixed), and
    `repeat_y` wraps it vertically.
  - Optional `drift` slides the layer on its own, in pixels per 64 ticks (negative = rightwards).
  - Optional `"front": true` draws the layer in front of the characters.
  - Optional `"blend": "add"` adds the layer's colours to what is behind it (mist, light shafts); the default
    `"normal"` covers it.
- `spawn` is optional and in pixels. It defaults to (0, 0).
- `safe` is optional (default `false`): a place where nobody fights, such as the town and its houses. The hero's
  weapon is put away there and Attack does nothing.

Scenery (all optional; it changes only how a map looks):

```json
"props": [ { "image": "../assets/fire.png", "x": 120, "floor": 192, "frames": 4, "ticks": 8, "front": false } ],
"ambient": [70, 80, 120],
"lights": [ { "x": 120, "y": 170, "radius": 60, "color": [255, 180, 90], "flicker": 30, "glow": 60 } ],
"weather": ["fireflies", "leaves"],
"emitters": [ { "kind": "drip", "x": 300, "y": 208, "length": 96 } ]
```

- A prop is drawn centred on `x`, standing on `floor`; `frames` pictures side by side animate every `ticks`.
- `ambient` is the map's own light, `[255, 255, 255]` (the default) leaving it unchanged. Lights only show where
  it is darker. A light has a centre, `radius` and `color`; `flicker` (0-100) makes it waver, and `glow` (0-255)
  also adds a halo. In a dark map (red + green + blue below 600) the hero carries a faint light.
- `weather`: `fireflies`, `leaves`, `spores`, `dust`, `snow`, `rain`, `gusts`, `motes`.
- `emitters`: `smoke`, `embers`, or `drip` (a water drop falling `length` pixels).

Maps may also have `name` (text shown to the player) and `doors`:

```json
"doors": [ { "name": "inn", "label": "Inn", "x": 640, "y": 144, "width": 32, "height": 48,
             "target": "inn.json", "target_door": "exit" } ]
```

`name` is unique in the map. `target` is a map path relative to this file and `target_door` a door in it. The
rectangle is in pixels, inside the map, with its bottom edge on the floor: arriving players stand there. Pressing
Up while standing in a doorway goes through. A door may have `facade`, a PNG of the building around it, drawn
centred on the door with its bottom on the floor. The maps of the first section are in `content/world/maps/`
(written by `tools/content/gen_world_maps.py`).

Maps may have `npcs`:

```json
"npcs": [ { "name": "elder", "title": "Elder", "sprite": "../assets/npc_elder.png", "x": 256, "floor": 192,
            "dialogue": ["First page.", "Second page."], "again": ["Said on later visits."] } ]
```

`x` is the middle of the figure and `floor` the row its feet stand on, in pixels. `sprite` holds 32x48 frames side
by side; the head of the first frame is the portrait. Each page is 1 to 150 characters and must wrap into three
lines of the dialogue box, 280 pixels wide (a test checks this). The font has A-Z, a-z, 0-9 and
`. , : ; ! ? ' " - + = / ( ) % < >`; anything else shows as a space. `again` is optional.

Optional `service` opens when the talk ends: `"shop:<name>"` (a stock listed under `shops` in the RPG file,
`content/world/rpg.json`), `"heal"` with a `fee` in gold, or `"rank"` (the priest grants the rank earned).

Maps may have `enemies`: `[ { "enemy": "../enemies/grunt.json", "x": 400, "y": 152 } ]`, with the path
relative to the map and x, y the sprite's top-left in pixels.

Maps may have `chests`: `[ { "id": "cache", "x": 456, "floor": 416, "item": "red_potion", "gold": 150 } ]`. `x` is the
middle of the chest and `floor` the pixel row it stands on. It needs an `item` (an id from the rpg file), some `gold`,
or both. Up opens it once; the world remembers (flag `chest:<map>:<id>`). A full pack keeps it shut.

Maps may have `secret_walls`: `[ { "id": "cache", "x": 24, "y": 23, "w": 1, "h": 3 } ]` in cells. Every cell must be
solid. The sword breaks it (flag `wall:<map>:<id>`) and the cells become air for good. A test requires a light within
48 pixels of every secret wall, so each has a clue.

Flags are saved with the game (`flags` in the save file).

## Player tuning: `faxanadu.player_tuning`

Movement values for the player controller. Lives in `content/test/player/tuning.json`. Every field is required
and must be an integer within the range the loader enforces.

```json
{
  "schema": "faxanadu.player_tuning",
  "version": 1,
  "box": { "offset_x": 6, "offset_y": 4, "width": 12, "height": 20 },
  "run_speed": 32, "ground_accel": 8, "air_accel": 4, "ground_friction": 8,
  "gravity": 10, "max_fall_speed": 200,
  "jump_speed": 112, "jump_cut_speed": 40,
  "coyote_ticks": 6, "jump_buffer_ticks": 6,
  "climb_speed": 24, "drop_through_ticks": 10, "landing_ticks": 6, "hang_ticks": 12, "turn_grace_ticks": 6
}
```

- `box` is the collision box in whole pixels, relative to the sprite's top-left corner.
- Speeds and accelerations are in 1/16 pixel units per logic tick (60 ticks per second). `run_speed` 32 is 2 px per tick.
- Times are logic ticks. `jump_cut_speed` must not exceed `jump_speed`.
- `hang_ticks` (optional, default 0): a jump hangs still at its peak for this long before the fall.
- `turn_grace_ticks` (optional, default 0): turning round, or letting go of the way for no longer than this, keeps a run; a longer gap sends it back to a walk.
- `walk_speed` (optional): the speed before momentum builds; half of `run_speed` if absent. How long the walk lasts is the rank's `run_delay`.
- Ranges: `box` values 0..256 (width and height at least 1); speeds 0..4096 (see the loader for each field); ticks 0..600 (`drop_through_ticks` at least 1).
- A jump with `jump_speed` 112 and `gravity` 10 rises about 39 px.

## Enemy: `faxanadu.enemy`

One enemy type. Example: `content/test/enemies/grunt.json`; the game's own are in `content/world/enemies/`. Speeds are 1/16 px per tick, times are logic ticks, ranges are pixels.

- `name` (required, text), `box` and `hitbox` (`offset_x`, `offset_y`, `width`, `height`). `box` is the collision box relative to the sprite's top-left. `hitbox` is the attack box relative to the collision box's top-left and mirrors when the enemy faces left.
- Required integers: `max_hp` (1..999), `defence` (0..99), `attack_power`, `contact_damage`, `patrol_speed`, `chase_speed`, `gravity` (0 = flying), `max_fall_speed`, `aggro_range`, `attack_range`, `windup_ticks`, `attack_ticks` (at least 1), `recover_ticks`, `hurt_ticks` (at least 1), `invuln_ticks`, `knockback_x`, `knockback_y`.
- `body_width`, `body_height` (optional, 0..256): what blows and the hero touch, standing on the middle of the bottom of `box`; 0 means the box itself.
- `sprite` (optional): path, relative to the enemy file, of a sprite sheet with `move` and `attack` clips. Sprites face right; each cell is centred on the collision box with the bottom edges aligned. In the world, optional `windup` and `hurt` clips play during those states (without `windup`, the attack pose flickers as the warning); `windup`, `attack` and `hurt` start when the state does.
- `experience` and `gold` (optional, 0..99999): awarded when the player defeats the enemy.
- `bread_chance_pct` (optional, 0..100): the chance that a loaf of bread is left beside the coins (`gold`). The loaf restores 10 to 15 percent of the hero's hit points when touched. `drop` (an item id) and `drop_chance_pct` are used only by the combat test scene.
- `boss` (true or false, default false). A boss may set `phase2_hp` (phase 2 starts at or below this many hit points; 0 means none), `phase2_speed_pct` (default 100) and `phase2_attack_bonus` (default 0). `phase2_hp` on a non-boss is an error.
- `behaviour` (optional, default `walker`): how it moves and strikes. Every kind uses the same states (patrol, chase, windup as the warning, attack, recover), so the same sprite clips work for all of them.
  - `walker`: patrols, chases, strikes in melee (a flyer when `gravity` is 0).
  - `charger`: chases until `attack_range` away, winds up, then rushes in a straight line at `charge_speed` (default 64) for up to `attack_ticks`, ending early against a wall.
  - `hopper`: rests `hop_ticks` (default 50), then jumps toward the hero at `hop_speed` (default 112), with the sideways speed of `chase_speed`. It has no melee attack: it hurts by touch (`contact_damage`).
  - `swooper`: always flies. It hovers at the height it started at and, when the hero is within `attack_range` sideways and below it, winds up and dives at where the hero was at `swoop_speed` (default 56) for up to `attack_ticks`, then climbs back.
  - `shooter`: backs away if the hero is nearer than `keep_distance`; within `attack_range` it winds up and fires one shot, then recovers. Shot settings: `shot_speed` (40), `shot_ticks` (life, 120), `shot_aim` (aimed at the hero, else straight ahead), `shot_lift` and `shot_gravity` (a lob), `shot_size` (pixels, 6). The shot's damage is `attack_power`; it leaves from the middle of `hitbox`.
- `moves` (optional list): the enemy fights with these instead of its behaviour. It picks, in rotation, a move that fits the phase and the distance to the hero, shows the windup (the same `windup` clip), does it, then rests. Each move has `name`, `kind`, and optional `phase` (0 any, 1 before phase two, 2 only in phase two), `windup`, `active`, `recover` (ticks), `min_range` and `max_range` (sideways distance to the hero in pixels), `speed`, `lift`, `damage_bonus` (added to `attack_power`) and `count`. Kinds:
  - `strike`: swings the hitbox where it stands.
  - `charge`: rushes forward at `speed`, swinging, until a wall or `active` runs out.
  - `leap`: jumps toward the hero (`lift` up, `speed` across), swinging, and ends when it lands.
  - `fire`: fires `count` shots in a fan, using the enemy's `shot_*` settings.
  - `wave`: sends a shockwave along the floor at `speed`, both ways when `count` is 2 or more.
  - `summon`: calls `count` of the enemy's `minion` (a path to another enemy file, which cannot have moves or minions itself), but never beyond `max_minions` alive (default 3).
- `armoured` (optional, default false): hits take health away but never stagger or push the enemy.

## Encounter: `faxanadu.encounter`

A map and the enemies placed on it. Example: `content/test/encounters/combat_test.json`.

```json
{
  "schema": "faxanadu.encounter", "version": 1,
  "map": "../maps/test_field.json",
  "spawns": [ { "enemy": "../enemies/grunt.json", "x": 200, "y": 150 } ]
}
```

- `map` and each `enemy` are paths relative to the encounter file. Each enemy file is loaded and validated when the encounter loads.
- Each spawn gives the enemy's sprite top-left in pixels. Ground enemies fall onto the floor after spawning.

## RPG data: `faxanadu.rpg`

Example: `content/test/rpg/rpg.json`.

- `items`: each has `id`, `name`, `category` (`weapon`, `armor`, `shield`, `magic` or `consumable`) and `price`; optional `attack`, `defence`, `power`, `mana_cost`, `heal`, `restore`, `max_stack`, `icon` (cell of the interface
  icons; 8, a bag, if absent) and, for magic, `shot` (row of the spell pictures).
- `ranks`: `name`, `experience`, `max_hp`, `max_mana`, and optional `gold` (carried at the start and after a death) and `run_delay` (ticks of walking before the run, default 72). The first needs 0 experience; each later one more.
- `shop`: item ids for sale. `sell_percent`: share of the price paid when selling.
- `start`: `equipment` (item ids) and `items` (item ids).

## Save: `faxanadu.save`

Written to `config/save.json` when the hero speaks with a priest (an NPC with `"service": "rank"`). Fields:
`map` (the church to wake in), `rank` (index), `experience`, `gold`, `hp`, `mana`, `equipment` (item ids) and
`items` (`id` and `count`). Unknown ids are dropped and a rank past the end is clamped when it is read.

## Interface pictures

`content/world/ui` (painted by `tools/art/build_ui.py`) holds the pictures the interface is drawn with. Pixels
with alpha below 128 are left out.

- `frame.png`, 24x24: a window border in nine 8x8 slices; the middle slice is ignored.
- `icons.png`: 16x16 cells in one row. Cells 0-7 and 17-19 are used by the program (heart, drop, coin, star,
  attack, defence, pointer, up key, bag at 8; down, left and right arrows at 17-19); items name their cells.
- `mini.png`, 33x11: heart, mana drop and coin, 11x11 each.
- `spells.png`: a row of four 16x12 frames per spell, flying to the right. The light a spell sheds takes its
  colour from the bright pixels of its row.

## Test content generator

Character and background art (`hero.png`, `grunt.png`, `brute.png`, `bat.png`, `boss.png`, `sky.png`, `hills.png`)
comes from `tools/art/aseprite/build_test_art.lua`. Run it from the project folder with your Aseprite path:

```powershell
& "<path to>\Aseprite.exe" -b --script-param "out=$PWD\content\test\assets" --script tools\art\aseprite\build_test_art.lua
```

The script also draws `tiles.png` and `sword.png`. `tools/content/gen_test_assets.py` writes the tileset, map, hero sheet and tuning JSON only.
It needs Pillow and is a development tool only. The game does not depend on it.

```powershell
python tools/content/gen_test_assets.py
```

## Not yet in version 1

- String IDs and `content/ids.json` (the planned append-only registry; not needed until more than one content type refers to another by ID).
- Entities, NPCs, dialogue, items, quests, events. These come with their milestones.
- Palette swaps and per-area palette sets.

## faxanadu.hero_look

`sheet` (a spritesheet giving cell size and animations), `layer_folder`, `layers` (file names back to front, with
`{armor}`, `{weapon}` and `{shield}` replaced), `anchor` (cell pixel placed at the bottom centre of the collision
box), `default_armor`, `armor` (item id to art name), `default_weapon`, `weapons` (item id to `art` and melee
`reach` in pixels) and, optionally, `shields` (item id to art name; a `{shield}` layer is left out without one).

Four more layer lists are optional, for a hero who does not look the same in every view:

| Key | Used when | Without it |
|---|---|---|
| `layers_facing_left` | the hero faces left | `layers` is mirrored |
| `layers_sheathed` | the weapon is put away: in `safe` maps and on ladders | the drawn weapon is shown |
| `layers_sheathed_facing_left` | both at once | `layers_sheathed` is mirrored |
| `layers_from_behind` | the hero is on a ladder, which is part of the background | the side view, put away |

Left-facing layers are drawn facing right and mirrored like the others. The view from behind is never mirrored,
and only its `climb` cells need art; a swing on a ladder is drawn side-on. The `climb` animation holds its frame
while the hero hangs still. All layers together must use at most 15 colours. The test scenes use
`content/test/player/hero_look.json`, the game `content/world/player/hero_look.json` (written by
`tools/art/build_hero.py`):

- The hero holds the sword in the left hand, so the sword layers are behind the body in `layers` and in front of
  it in `layers_facing_left`.
- Put away, a short sword hangs at the hip and a long sword rides on the back, its hilt above the shoulder.
- On a ladder (`layers/back/`) the cloak is drawn short enough to show the legs. The other views leave the
  climbing cells empty.
- A shield has no layer: slung on the back, it is not shown.
- A new straight sword takes a line in the script's `WEAPONS` (long or short, worn at the hip or on the back) and
  one in the `weapons` table it writes. The script then draws it in the hand (`layers/`, `layers/left/`), put
  away (`behind_` and `front_` pictures in `layers/sheathed/` and `layers/sheathed/left/`) and from behind
  (`layers/back/`). A weapon of another shape (sabre, axe, spear, bow) needs drawing code of its own.
