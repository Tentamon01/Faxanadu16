# Changelog

## The Wayhall and the Arena

- A new door in Root Town opens the Wayhall, a hall of doors to every new place: the five dungeons, the outdoor and cave rooms of the four upper biomes, and the Arena.
- The Arena holds every monster, one section per biome with its mini-boss at the end.
- Dungeon exits now lead back to the hall (they were placeholders to the town).
- Checked live: the town door shows its prompt, the Root Barrow door goes in and comes back, and Arena monsters attack. The other doors are covered by the door tests, not walked by hand.

## Faxanadu in the browser

- The game now builds for the web with Emscripten (`cmake --preset web`) into one HTML page, so it can be played in a browser and sit beside other games on a launcher page.
- The saved game and key bindings are kept in the browser's storage.
- Checked in a browser: the town renders, the hero walks and jumps, and a file written to the saves folder survives a reload. Not yet checked: a long play session, speed on slower machines, other browsers.

## Monsters of the upper biomes

- 16 new enemies and 4 mini-bosses for the lower trunk, branches, high boughs and crown, all original designs on
  eight body plans: slugs, a toad, floating eyes, armed guards (club, spear, halberd), birds and a gargoyle, a seed
  spitter, wolves and a mimic; the bog wyrm, talon roc, rime troll and gilded wyvern. See `docs/BIOMES.md`.
- The four sample dungeons now use them.

## Biome art, second pass

- The four upper biomes are repainted to the standard of the Roots art (15 colours a picture, one light, dithered
  bands, lit organic shapes, hazy far layers, additive mist and shafts). `tools/art/scenery_kit.py` holds the
  methods.
- Outdoors: new skies and every backdrop layer (a knothole-lit trunk hollow with a stilt village; a dusk sky with a
  sea of clouds and a giant limb; aurora over icy mountains and snowy pines; a ringed moon over a city of spires and
  a ruined colonnade). New ground tiles in the Roots tile method: lit clods, things growing through, a ragged
  living top (slime, lichen, snow with icicles, gold-trimmed marble).
- Caves are no longer recolours: each biome has its own rock, floor cover, hanging things and two backdrops (a
  timber mine, the ribs of a hollow branch, ice columns, a crypt of arches) from `tools/art/build_biome_caves.py`.
- Dungeon halls in all five biomes: lit blocks, arched niches with statues, urns and barred windows, shaded pillars
  with banners, chains and lanterns, icicles or roots.
- The recolour tool `build_biomes.py` is gone.

## Dungeons (first pass)

- A dungeon theme for the layout tool, in all five biomes, with hall backdrops (brick walls, arched niches, pillars).
- Five sample dungeons with stepped footprints (levels 1 to 4 screens long, solid rock around), joined by ladders,
  with shelves, hanging walls, steps, floor gaps and lofts, planned from studying classic castle levels
  (`docs/DUNGEON_DESIGN.md`): Root Barrow, Sunken Galleries, Windwatch Keep, Frost Hall, Gilded Vault. Not
  reachable from the world yet.
- Not done: dungeon-only tile art, keys and locked doors, switches, hazards; the caves of the new biomes are
  still recolours.

## Biomes

- Five biomes (roots, lower trunk, branches, high boughs, crown). The four new ones have **hand-drawn outdoor art**:
  their own ground, plants, ledges, ladders, walls, sky and backdrop layers. Their caves are recolours so far. Each
  has its own weather and light colours; `biome = NAME` in a layout header picks one. See `docs/BIOMES.md`.
- New weather: snow, rain, gusts and motes.
- `tools/art/build_biomes.py` makes the recoloured art; `tools/content/biomes.py` is the table.

## Rootwood

- The forest is now the **Rootwood**: 8 x 3 screens (192 x 42 tiles) built from `content/world/layouts/rootwood.txt`
  with the new forest theme of the layout tool (a vine-ladder tile was added to the forest tiles).
- Three levels of screens: the road below (Root Town gate in the west, the root caves in the east), grassy
  plateaus in the middle, treetop ridges above. Vines climb between them and logs bridge the gaps.
- 27 enemies from the whole Roots set, spread so every screen has a purpose; a chest on a lookout ridge, one at the
  crown, and a secret room inside a mound on the road (a glow in the earth; strike it).
- `gen_world_maps.py` now skips any map that has a layout, so it can no longer overwrite the Rootwood.
- Not done yet: the optional dungeons off the road, a hidden shop, rest spots and lore stones; the climbing
  routes have not been walked in the live game.

## Chests, secret walls and world memory

- Maps can hold **chests** (gold, an item, or both; Up opens one, once) and **secret walls** (rock the sword
  breaks, leaving a passage). The world remembers both as named flags, and the church save now stores them.
- A test requires every secret wall to have a glow beside it as a clue, every chest to stand on ground, and every
  chest item to exist.
- The Mossy Hollow gains a plain chest at the top and a secret room on the lower level (a glow in the rock; strike
  it) with a chest holding a potion and 150 gold.
- Still to do: switches, hidden doors, a world map screen.

## Text map layouts and the Mossy Hollow

- Maps can be written as text layouts (`content/world/layouts/*.txt`, format in docs/LAYOUT_FORMAT.md) and built
  with `tools/content/build_layout.py`. The caves theme is ready: it works out floors and ladders itself and dresses
  the rock, mushrooms, crystals, torches and light. `gen_world_maps.py` can now be imported without rewriting maps.
- The first layout is the **Mossy Hollow**: an optional cave off the middle level of the root caves (a new door at
  its right end), with six enemies and a hermit who runs a magic shop at the bottom.
- Still missing from the world plan: flags, chests, switches, hidden doors and breakable walls (so the hollow has a
  shop but no secret yet), a world map screen, and saving the world state.

## Root caves enemies

- Six new enemies drawn in code (`tools/art/build_roots_enemies.py`): Moss Beetle (walker), Spore Pod (shooter that
  lobs spores and backs away), Bramble Hopper (hopper), Tusk Boar (charger), Glow Moth (a swooper, the bat
  recoloured) and the Moss Golem, a mini-boss (armoured; slam, a quake along the floor, and a leap).
- They are placed through the three levels of the root caves, with the golem on the middle level and the
  Guardian still at the top.
- A second batch (`tools/art/build_roots_enemies2.py`): Rootling (a fast little biter), Cave Spider (hopper),
  Lantern Wisp (a floating shooter that aims), Shale Tortoise (slow, hard shell), and two more mini-bosses: the
  Bramble Queen (armoured; lash, a fan of thorns, calls beetles) and the Thorn Stag (gore, charge, leap).
- The root caves now hold 10 kinds of ordinary enemy, 3 mini-bosses (stag on the bottom level, golem in the
  middle, queen at the top) and the Guardian.
- Still to come for the Roots set: a death animation for all, and tuning by feel.

## Bestiary viewer and rules

- `faxanadu --scene bestiary` shows every enemy file against a flat floor with a stand-in for the hero. Left and
  right walk the stand-in, Z and C change enemy, X strikes in front of it, V puts the enemy back, Up shows the
  boxes. Summoned minions and shots work there too.
- A test checks every enemy file in `content/world/enemies/`: it loads, has art with its clips, a name of its own,
  numbers in the band for ordinary enemies and bosses, and a visible windup for every attack.

## Boss moves

- Enemies can have a `moves` list: strike, charge, leap, fire (a fan of shots), wave (a shockwave on the floor) and
  summon (calls minions). Each move has a windup, an active time and a rest, a distance band and a phase.
- `armoured` enemies lose health but are never staggered.
- The Guardian is rebuilt on it: slam, charge and leap from the start; in phase two also a fan of bolts, a quake
  that runs along the floor both ways, and a call for two grunts (at most two at once).
- Eight tests cover the moves, armour and the loader.

## Enemy behaviours

- Enemy files take a `behaviour`: `walker` (as before), `charger`, `hopper`, `swooper` or `shooter`, with their own
  settings. All use the same states, so the existing sprite clips work for them.
- Enemies can fire shots that fly (straight, aimed or lobbed), hurt the hero and stop at walls. They are drawn
  as a small pulsing orb. The four existing enemies are marked `walker` and behave as before.
- Seven tests cover the behaviours, the loader and a shot hurting the hero through the battle code.
- Not yet: the boss move system, new enemy art and the bestiary viewer (see docs/BESTIARY.md).

- Chairs and the church pews are about half the hero's height now (a seat 12 pixels up) instead of as tall as he is.

## Zones in whole screens

- The view is now 384 x 224, exactly one screen of 24 x 14 tiles (it was 216 tall, which cut a strip off
  every screen and made the last screen of a tall zone overlap the one above it, hiding the hero).
- Every zone is a whole number of screens, and a test now enforces it: the town is 6 screens wide, the forest
  6 (with a new stretch of path, a grunt and a bat before the cave mouth) and the root caves 2 wide and 3 tall,
  one level per screen, each floor at the foot of its screen.
- The room pictures and the town's backdrops were set 8 pixels off to suit the old view; they now line up again
  (the fire in its fireplace, doors flush on the floor).
- `tools/content/realign_zones.py` did the resizing. The night sky was redrawn at 224 pixels.

## Keeping the run, hanging at the top

- A quick turn keeps the run: reversing, or letting go for under 0.1 second and pressing again, keeps the
  hero at run speed. Longer than that and the walk starts over.
- A jump hangs still at its peak for 0.2 second before the fall. The earlier lowered gravity is undone: the jump
  goes back to its original rise and fall, with the hang adding the time.
- Tuning: `hang_ticks`, `turn_grace_ticks` in the player tuning file.

## Planted strikes, floatier jumps

- The hero cannot walk while swinging or casting on the ground (in the air the jump still carries on).
- Enemies stay on the screen they belong to: a patroller turns back at its edge, a flyer is held inside it.
- Jumps hang about 30 percent longer at the same height (gravity 10 to 6, takeoff speed 112 to 87).

## Smooth screen changes, safer arrivals

- The view glides to the next screen (about 0.6 seconds, eased) instead of jumping. Everything holds still
  while it glides.
- Enemies never start within 120 pixels of a screen's side, so the hero does not arrive next to one.

- `faxanadu.exe` now opens the world by default. The earlier test scenes need `--scene combat` and so on.

## The last five townsfolk

- The storekeeper, innkeeper, barkeep, elder and the town woman have new faces and bodies from the reference
  sheet, so the whole town now shares one style. `import_reference.py strip` reads such a sheet.

## Screen by screen, and a smaller kind of loot

- The view no longer scrolls. It stays on one screen until the hero walks off its edge, then flips to the next
  at once, as in the first Zelda and Faxanadu. Going up or down works the same way in tall places.
- Each screen's enemies appear when it is entered, so going back one screen brings them back. A defeated boss
  stays away. Coins and bread on the old screen, and shots in flight, are gone.
- A defeated enemy goes up in a small fireball, not a dissolving body.
- Enemies never leave items now. They leave coins: their gold lies where they fell and is taken by touch.
  Some (the grunt, the brute) may also leave a loaf of bread, which restores 10 to 15 percent of the hero's
  hit points the moment it is touched. Both are gone after ten seconds, blinking at the end.
- Enemy files take `bread_chance_pct`. `drop` and `drop_chance_pct` remain for the combat test scene only.

## The church saves the game

- Speaking with the priest writes the hero's progress into the book: rank, experience, gold, hit points, mana,
  what is worn and what is carried. The message now begins "Your journey is written."
- Starting the game continues from the book, in the church that wrote it. `--new` starts afresh; the next
  visit to a priest writes over the old book.
- After a fall, the hero wakes in the church that last wrote the book (in town, if none yet).
- The book is `config/save.json` beside the program, written to a temporary file first so that a crash cannot
  leave half a book. It survives changes to the game's data: unknown items are dropped and a rank past the end
  is clamped.
- `faxanadu_shots <map> --save <file> ...` tries it without a window.

## New faces and bodies for seven townsfolk

- The weapon smith, herbalist, mage, priest, armorer, the young man in the hat and the youth now have a new face
  portrait and a matching body. Both come from reference pictures made with an image generator, turned into
  real pixel art by `tools/art/import_reference.py`: a pixel grid, one palette of 14 to 19 colours each, a
  clean dark outline, no stray pixels.
- The portraits have their own dark backdrop. The bodies keep the eight pictures of breathing, a step and a pause.
- `build_people.py` and `build_portraits.py` skip these seven, so rerunning them leaves the new art alone.

## Ranks, momentum, committed jumps, casting

- A rank is taken by talking to the priest in the church, once there is enough experience. It shortens the
  walk before the run and sets the gold the hero starts with after a death. Attack and defence come only from
  equipment, and the game's ranks no longer raise HP or MP.
- The hero walks about 1.2 seconds before gaining speed at the first rank; turning or stopping starts again.
- A jump keeps its direction until landing, as does walking off a ledge.
- Casting has its own animation. The spell leaves the hand partway through, and a hit breaks the cast.
- Hitboxes follow the pictures. F1 draws them.

## Hero editor (F3 in the world)

- Mouse-driven. Hero: name, starting level, gold, equipment and items. Levels: up to 99, each with a title,
  experience, HP, MP, attack and defence. Curves: draw any of these on a graph, or shape it Even, Early or
  Late. Movement: speeds, jump, gravity and climbing. Undo and Save.
- Saved to the project's `content/world` and to the copy beside the program. The world's movement values now
  live in `content/world/player/tuning.json`.
- The items screen shows the hero's name and level.

## Fixed: caught beside a ladder

- Walking up to a ladder with Up held no longer leaves the hero grabbing and letting go without end. The
  hero takes hold once their middle is over the ladder.

## Keys can be changed; plain HP and MP bars

- F2 in the world (also from the items screen) opens a controls screen. Up, Down, Left, Right, Jump, Attack,
  Magic, Use potion and Items menu each take two keys. A key already in use changes places with the old one,
  and no action can be left without a key. Choices are saved in `config/keys.txt` beside the program.
- Menu hints name the keys that are bound.
- The numbers beside the HP and MP bars are gone. The items and healer screens still show them.

## On a ladder, the hero's back

- Ladders are part of the background, so the climbing hero faces them and is seen from behind: four frames, a
  hand going up with the opposite foot, with what is worn still showing (the long sword across the back, the short
  one at the hip, the leather's shoulder guards). It is a view of its own (`layers_from_behind`), never
  mirrored. The side-on climbing frames are gone.
- The climb holds its frame while the hero hangs still. A swing on a ladder still turns the hero side-on.
- The cave ladders are now as wide as a tile, so that the hands reach the rails (`tools/art/build_caves.py`).
- The free arm no longer folds up behind the body, where only a stray fist showed. Taking a hit, the hand now
  goes to the chest; the same fault is fixed in the swing, jump, fall and landing.
- 200 tests in Debug and Release, headless screenshots on both cave ladders. Not yet judged in a live window.

## Weapons put away, and straight blades

- The town and its houses are `safe` maps: the weapon is sheathed there and Attack does nothing (magic still
  works). It is also put away while climbing a ladder.
- Each weapon has its own put-away look: the short sword hangs at the hip, the long sword rides on the back with
  its hilt above the shoulder (`tools/art/build_hero.py`, `layers_sheathed` in `docs/CONTENT_FORMAT.md`).
- Drawn, the sword is carried in front, ready, instead of trailing behind while running.
- Blades and scabbards keep to slopes that step evenly in pixels, so a straight sword looks straight in every pose.
- Facing left, the sword arm's shoulder sits just under the head.
- A shield is no longer drawn on the hero: slung on the back it is not shown. It still adds its defence.
- 199 tests in Debug and Release, every map renders, headless screenshots of town, forest and caves. Not yet judged
  in a live window.

## The hero's run, redone

- Ten frames set by where the feet go, so a planted foot stays put on the ground at running speed.
- A shorter tunic and boots show the thighs and knees, in every pose.
- The torso leans into each push-off, the shoulders turn against the hips, both arms swing opposite the legs
  and the cloak lifts and flutters with the bounce (`tools/art/build_hero.py`).
- Running, the sword arm is carried behind with the blade trailing and the free arm reaches ahead.
- The hero holds the sword in the left hand whichever way they face: facing right the sword arm is behind the
  body, facing left in front of it. Facing left has art of its own (`layers_facing_left`) instead of a mirror
  image. 196 tests in Debug and Release.
- Verified: 194 tests in Debug and Release, every map runs, headless screenshots mid-run. Not yet judged in a
  live window.

## Milestone 6 art: the full redraw

- Maps can have lighting (darkness with warm and cold lights), weather particles, animated scenery props,
  drips and sparks, and layers that scroll up and down (`docs/CONTENT_FORMAT.md`).
- `faxanadu_shots`: plays a script of key presses on the world scene and saves screenshots, without a window.
- Root caves painted: rock floors with moss, ledges with dripping undersides, ladders, stalactites, glowing
  crystals and mushrooms, torches, a far cavern and the great roots of the world tree
  (`tools/art/build_caves.py`, `content/world/tilesets/caves.json`). Collision unchanged.
- New night sky over town and forest: stars, a moon, drifting clouds and the great world tree far off
  (`tools/art/build_sky.py`). The mountains are unchanged.
- Town: cobbled paving, rooftops and garden walls behind the street, lamp posts that light it, the foul well,
  barrels, crates, a cart, a bench, a notice board, a signpost and a watch tower
  (`tools/art/build_town.py`, `content/world/tilesets/town.json`). Collision unchanged.
- The nine house fronts repainted with shingles, stonework, timber, glowing windows, hanging picture signs and a
  shape of their own each; chimneys smoke, and windows, lanterns and the forge cast light
  (`tools/art/build_houses.py`, which replaces the earlier Aseprite script).
- The twelve townsfolk repainted part by part with faces, clothes and a small habit each
  (`tools/art/build_people.py`, which replaces `build_townsfolk.lua`).
- The game's own enemies: a thorn goblin, a cave bat, a mossy troll and a towering root guardian whose heart
  lights the cave, each with walking, warning, striking and hurt poses (`tools/art/build_enemies.py`,
  `content/world/enemies/`, `content/world/spritesheets/`). Their statistics are unchanged. Sprites can carry a
  light, and flying enemies are drawn in front of the hero.
- A new hero for the world, in layers (`tools/art/build_hero.py`, `content/world/player/`): a travelling tunic
  at the start, leather armour when worn, a wooden shield on the back when equipped, a sword flash on the swing,
  and the long sword visibly longer. The test scenes keep the earlier hero.
- The nine rooms repainted: beamed ceilings, timber-framed plaster, stone and plank floors, furniture of their
  own, sun, tree and moon in the church glass. Lanterns, candles and moonlit windows light them, hearths burn
  with sparks, the herbalist's pot steams and a candle marks each way out
  (`tools/art/build_interiors.py`, which replaces `build_interiors.lua`).
- Forest path: moonlight between the trunks, drifting mist, ferns passing in front of the traveller, fireflies,
  falling leaves and glowing mushrooms that light their patch. Map layers can now add their light to what is
  behind them (`"blend": "add"`).
- The two town gates rebuilt with shingled roofs and lit lanterns; the cave openings gripped by roots of the
  world tree, with a sick green glow and watching eyes going down and moonlight coming up
  (`tools/art/build_gates.py`).
- A new interface (`tools/art/build_ui.py`, `content/world/ui/`): a mixed-case proportional font, carved window
  frames and item icons; hit points, mana and gold in small panels; the place name on arrival; talk at the top
  of the screen with the speaker's portrait; an "up" bubble over the hero by doors and people.
- Item, shop and healer screens redrawn: a portrait of the hero in what they wear, equipment slots, item
  descriptions, keeper portraits, prices (red when too dear) and key hints; the world dims behind them.
- Dropped items show their icon and glint; spells are animated sprites with light of their own colour; hurt
  enemies show a framed health bar.
- Names, signs and menu text are in normal case. Item data may name an `icon` and a spell picture (`shot`).
- Fighting shows itself: struck enemies flash white and the hero red, hits throw sparks, defeated enemies
  dissolve with their gold rising from them, items name themselves when taken, spells trail and burst, and a new
  rank is announced. The guardian has a health bar of its own and glows red with embers in its second phase.
  The rules and numbers of combat are unchanged.
- Last touch-ups: cross shapes that had slipped into the art are gone (the church keeper's stole, the armorer's
  shields, the chapel's glass and emblem, robe trim), in line with the rule of no real-world religious symbols. The
  distant cave crystals and the grass along the bottom of the forest no longer read like letters.
- Verified: 194 tests, 0 failed (Debug and Release); headless screenshots `docs/screenshots/redraw_*.png`.

## Milestone 6 art: the outdoors

- Snowy mountains repainted as two irregular, shaded ranges (`tools/art/build_mountains.py`).
- Timber gates between town and forest, rocky openings into and out of the caves (`build_gates.py`).
- Forest path: pine ranks, old trees and undergrowth (`build_forest.py`), and its own ground, log ledges, raised
  bank, end trunks and plants (`build_forest_tiles.py`, `content/world/tilesets/forest.json`). Collision unchanged.

## Milestone 6, step 1: maps and doors

- `--scene world`: walk the town, nine building interiors, the forest path and the root caves (placeholder maps).
- The nine town doors have house fronts with picture signs.
- Twelve townsfolk with dialogue: one in each building and three in the street (first painted by `build_townsfolk.lua`, since replaced).
  What they have already said is remembered until the game closes.
- The nine building interiors are furnished and painted with the same stone, timber and colours as the house fronts,
  lit by their lamps and fires (first painted by `build_interiors.lua`, since replaced).
- Maps can have a name and doors; Up in a doorway fades to the linked map.
- Four shops with their own stock and a herbalist who heals for 30 gold; Enter opens items and equipment.
- Enemies in the forest path and root caves, with the guardian at the top of the caves. Enemies return when a map
  is re-entered; the guardian does not. A defeated hero wakes in town.
- No saving yet.

## Unreleased - Art quality test

- Candidate art in `content/showcase/` (hero, enemy, building, ground, 6-layer background, brazier) with `.aseprite` sources, and a `--scene showcase` comparison scene. Production art is unchanged.
- Comparison, limits and the Pixelorama evaluation: [docs/ART_TEST.md](docs/ART_TEST.md).
- Verified: 155 tests, 0 failed; headless screenshots of both art sets. The scene was not driven with the keyboard.

## Unreleased - Blue night ambience

The director supplied a mood reference (another artist's work). It was used for atmosphere only; all art is original.

- Deep blue sky with curling cloud banks, snow peaks, a new pine forest layer with ground mist, an old twisted tree.
- Thatched and tiled houses with gaps between them, large blue-grey stonework, an animated campfire with a flickering warm glow.
- Verified: 153 tests, 0 failed. Headless screenshot `docs/screenshots/ambience_combat_384x216.png`.

## Unreleased - Darker town at a believable scale

Feedback: push the art further and darker; the houses were far too small for their doors.

- Buildings are drawn to the hero's scale: stone ground floor, timber upper floor and a steep roof, filling most of the screen.
- The shop is now a whole building (`content/test/assets/shop.png`) with lit windows, a lantern and a coin-pouch trade sign (no lettering), drawn around the shop door.
- Darker night sky with a pale moon and clouds, darker mountains, stone and moss, bare trees in the street, and a red cape for the hero.
- Verified: 153 tests, 0 failed. Headless screenshot `docs/screenshots/dark_combat_384x216.png`.

## Unreleased - 16-bit art pass

Feedback: the game looked too blocky, closer to 8-bit than 16-bit.

- Sprites are lit volumes in colour ramps and larger: hero 32x32, grunt 24x24, brute 36x32, bat 28x20, boss 48x40. Collision boxes are unchanged.
- Dusk gradient sky with a moon, a new mountain layer, a shaded town with lit windows, rounded cobbles with a grass top.
- New `gfx/ui`: a 5x7 font with drop shadow, shaded bars and framed windows for the HUD and menus. The HUD item slot shows the first potion.
- Verified: 153 tests, 0 failed. Headless screenshots `docs/screenshots/snes_{combat,shop,status}_384x216.png`; the thrust pose was checked as a forced still frame.

## Unreleased - Milestone 5: RPG systems

### Added
- `rpg/rpg`: items with categories and stacking, an 8-slot inventory, weapon, armor, shield and magic slots, derived stats, ranks from experience, consumables, gold, and shop buy and sell.
- `faxanadu.rpg` data (`content/test/rpg/rpg.json`). Enemy files take optional `drop` and `drop_chance_pct`.
- Combat room: a shop door (Up), a status screen (Enter), item pickups, and the Item key uses the first potion.

### Changed
- In the combat room Enter no longer quits (Escape does). Damage, magic and hit points now come from the character's stats.

### Verified
- `faxanadu_tests`: 153 tests, 0 failed (Debug, x64).
- Headless screenshots `docs/screenshots/milestone5_{room,shop,status}_384x216.png`. The menus were forced open for the capture; they were not driven with the keyboard.

## Unreleased - Classic action-RPG presentation

The director's reference screenshots set the style and combat feel. All art and text is original; nothing is copied or extracted.

- Combat room status bar: M (magic), P (hit points), E (experience), G (gold), plus an item timer and item slot that stay empty until items exist.
- Enemy files take optional `experience` and `gold`, awarded when the player defeats the enemy.
- Melee is now a forward sword thrust: a long, thin reach at hand height, with a new hero pose (cell 11) and a sword sprite.
- Mossy stone floor, brick, ladder and ledge tiles, a speckled night sky and a town skyline, all drawn by the Aseprite script. The Python generator now writes data only.
- Verified: 140 tests, 0 failed. Headless screenshot `docs/screenshots/style_combat_384x216.png`.

## Unreleased – Aseprite art pipeline

### Added
- `tools/art/aseprite/build_test_art.lua`: builds the hero, four enemy sheets, the sky and the hills with Aseprite in batch mode. All art is original.
- Enemy files take an optional `sprite` (a sprite sheet with `move` and `attack` clips). The combat room draws it, flickers the attack pose during windup, blinks the enemy while invulnerable and shows a health bar once it is hurt.

### Changed
- New hero art (same 11 cells and animation numbers), dithered sky with stars, and a seamless hills layer with pine trees, placed higher (`y` 80) so it is not hidden by the ground.
- The Python generator no longer draws the hero, sky or hills. It still builds tiles, the map and the JSON files for them.

### Verified
- `faxanadu_tests`: 140 tests, 0 failed (Debug, x64).
- Every exported image has at most 13 opaque colours (engine limit 15).
- Headless render: `docs/screenshots/aseprite_combat_384x216.png`.

## Unreleased – Milestone 4: Combat

### Added
- Combat core (`combat/combat`): health with clamped damage, the damage formula (attack minus defence, minimum 1), a tick timer, hitboxes, a melee swing with an active window, and flying projectiles that stop at walls.
- Enemy state machine (`gameplay/enemy`): patrol with wall and ledge turns, aggro-range chase, windup, attack with an active hitbox, recover, hurt with knockback and invulnerability frames, and death (at zero hit points or when falling out of the map). Gravity 0 gives a flying enemy.
- Boss prototype: an enemy with `"boss": true` that enters phase 2 at a set hit point total (faster and harder hitting).
- Data files: `faxanadu.enemy` (`content/test/enemies/grunt.json`, `brute.json`, `bat.json`, `boss.json`) and `faxanadu.encounter` (`content/test/encounters/combat_test.json`, which places four enemies on the test map). Loaders validate every field and name the file on error.
- Combat test room (new default `--scene combat`): melee with X or J, magic with C or K (5 mana, one point back every 2 seconds), 6 hit points, invulnerability after a hit, respawn at the spawn point on hazards or falls, and an overlay with hit points, mana, enemy count and boss health.
- `PlayerController::apply_knockback` for hits on the player.
- 53 new unit tests (139 in total): damage, timers, hitboxes, melee window, projectiles, enemy patrol and ledge turns, chase, attack, knockback, invulnerability, death, boss phase 2, flying enemies, and loader errors.

### Verified
- `faxanadu_tests`: 139 tests, 0 failed (Debug, x64, run from the Debug folder).
- Headless run with `--debug`: the combat room renders with four enemies and the boss at full health (`docs/screenshots/milestone4_combat_384x216.png`).
- Keyboard combat was not driven live. See `KNOWN_ISSUES.md`.

## Milestone 3: Player controller

### Added
- Tile collision mover: moves a box in 1-pixel steps, X then Y, so a box cannot pass through a wall. Solid cells block all sides; one-way cells block only a falling box whose bottom was above the cell's top edge; drop-through disables one-way cells (`physics/tile_move`).
- `Tilemap::cells_overlapping` for the cell range under a box.
- Player controller: run with acceleration and friction, gravity with a fall-speed cap, jump with variable height (releasing early cuts the rise), coyote time, jump buffer, drop-through (Down + Jump on a one-way platform), ladder enter (Up on a ladder, or Down in the air), climbing, and jump-off from a ladder. Reports state (idle, run, jump, fall, land, climb), landing events and hazard contact (`gameplay/player_controller`).
- Player tuning is data: `content/test/player/tuning.json` (`faxanadu.player_tuning`), loaded and range-checked by `load_player_tuning`. Format in `docs/CONTENT_FORMAT.md`.
- Platformer test scene (new default `--scene platformer`): the hero on the test map, animations mapped from controller state, a camera with a dead zone, respawn on hazards or when leaving the map, and a debug overlay showing state, position, velocity and collision cells.
- Test map changes: a one-way platform, a ladder column, and a hero sheet with 11 cells (idle, walk, jump, fall, land, climb).
- 42 new unit tests (112 in total): movement, one-way and drop-through, jump height, variable jump, coyote time, jump buffer, gravity cap, ladder entry and exit, hazard contact, and tuning-file errors.

### Changed
- `FAX_REQUIRE` added to the test framework (stops a test after a failed setup check).
- Hero sprite sheet grew from 6 to 11 cells; the Milestone 2 scroll scene is still available with `--scene scroll`.

### Verified
- `faxanadu_tests`: 112 tests, 0 failed (Debug, x64, run from the Debug folder).
- Headless run with `--debug`: the platformer scene loads, renders the hero standing on the spawn ground, and shows the overlay (`docs/screenshots/milestone3_platformer_384x216.png`).
- Keyboard input was not driven live in this milestone. Movement behaviour is covered by unit tests only (see `KNOWN_ISSUES.md`).

## Unreleased – Milestone 2: Graphics engine

### Added
- Indexed-colour art: palette extraction from PNG (up to 15 opaque colours plus transparency), palettes of 16 entries (`gfx/palette`).
- Sprite sheets with grid cells and draw with transparency and horizontal flip (`gfx/spritesheet`).
- Tilesets with numbered tiles, empty tile 0, and data-driven tile animation driven by the logic tick (`gfx/tileset`).
- Tilemaps with a collision layer (none, solid, one-way up, ladder, hazard), point and box collision queries, and visible-only drawing (`world/tilemap`).
- Background layers with horizontal parallax and wrap (`world/background`).
- Camera with a dead zone, world clamping, and snap-to (`gfx/camera`).
- Data-driven animation clips and a clip player with looping and non-looping modes (`anim/animation`).
- JSON content loader for tilesets, sprite sheets and maps. Every file is validated before use; errors name the file and field (`resources/content_loader`). Format documented in `docs/CONTENT_FORMAT.md`.
- Built-in 3x5 debug font and an overlay: FPS, hero and camera position, tick count, hazard count, solid-cell and hero-box outlines (`debug/debug_text`). F1 toggles it; `--debug` starts with it on.
- Scroll test scene (default) loading `content/test/`: a 96x16-tile map with two parallax layers, animated water in a pit, a one-way platform, a wall, and a hero with idle and walk animations.
- Scene API now passes `FrameInfo` (FPS, logic tick count) to `render()`.
- `--scene` command-line option (scroll, pattern, box).
- Test content generator `tools/content/gen_test_assets.py` (Pillow, development only). Art is original and procedural.
- 70 unit tests (up from 37), including content validation errors, camera dead zone and clamp, animation timing, palette limits, tile animation, and parallax wrap.

### Verified
- `faxanadu_tests`: 70 tests, 0 failed (Debug, x64, run from the Debug folder).
- Headless run with `--debug`: the scroll scene renders the sky, hills, ground, one-way platform, hero and overlay (screenshot in `docs/screenshots/milestone2_scroll_debug_384x216.png`).
- Live window: the Right arrow moved the hero about 180 pixels in 1.5 s, with the walk cycle visible; the overlay coordinates changed to match.

### Fixed during the milestone
- Sky art was 128 px tall, leaving a black band under it at the default view height. Regenerated at 216 px.
- Test map spawn point put the hero inside the ground. Moved to y=160.
- `any_cell_with` used truncating division for boxes that start or end in negative space. Now uses floor division.

## Milestone 1: Core engine

### Added
- CMake project (`CMakeLists.txt`, `CMakePresets.json`) for Visual Studio 2026 x64.
- Engine core: logging (`core/log`), engine configuration with validation (`core/config`), fixed 60 Hz timing (`core/timing`), scene stack with queued commands (`core/scene`, `core/scene_stack`), application loop (`core/application`).
- Fixed-point coordinate type in 1/16 pixel units (`math/fixed.h`), integer rectangles (`math/rect.h`), deterministic xorshift RNG (`math/rng.h`).
- RGBA image buffer and drawing helpers (`gfx/image`, `gfx/draw`), integer-scale viewport calculation (`gfx/integer_scale`).
- Logical input actions with per-update press detection (`input/input_state.h`).
- Platform interface (`platform/interfaces/platform.h`) and PC implementation with SDL3 (`platform/pc/sdl_platform`): window, keyboard, nearest-neighbour presentation, F11 fullscreen.
- PNG load and save (`resources/image_io`) and a handle-based image cache with stale-handle detection (`resources/image_cache`).
- Game executable (`game/src/main.cpp`) with two test scenes: a rendering pattern scene and a movement box scene.
- Unit test executable (`tests/unit`): 37 tests covering fixed-point math, rectangles, RNG, timing, input edges, config parsing, scene stack, integer scaling, drawing, PNG round trip, and image cache.
- Vendored third-party code under `third_party/` with version and licence notes: SDL3 3.4.22, nlohmann/json 3.11.3, stb.
- Project documents: `README.md`, `BUILD_INSTRUCTIONS.md`, `KNOWN_ISSUES.md`, `CHANGELOG.md`.

### Verified
- `faxanadu_tests`: 37 tests, 0 failed (Debug, x64).
- `faxanadu.exe --frames 120 --screenshot ...`: 384x216 PNG written; pixel checks confirmed the colour bars and the one-pixel white frame at the expected coordinates.
- Window check: the pattern is displayed at 3x (1152x648) in a 1280x720 window with centred black bars, and the moving marker is visible.
