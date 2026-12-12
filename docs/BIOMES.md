# Biomes

Five looks for the regions of the world. `roots` is the original art. The four others are **drawn from scratch
with the same methods** (scenery_kit.py holds them): at most 15 colours a picture, one light source, gradients only
as dithered bands, organic shapes lit from one side, far layers paler than near ones, dim additive mist and shafts.

- **Lower trunk**: inside the hollow trunk. A far wall of grain with a glowing knothole, ranks of root columns in
  mist, a stilt village with lit windows, roots hanging from above, bracket fungi, reeds. Ground: rotten heartwood
  under dripping slime. Caves: an old timber mine with lanterns. Dungeon: drowned timber halls.
- **Branches**: dusk. A low sun, clouds lit from below, far boughs, a sea of clouds below, a giant limb with turning
  leaves, wind-bent grass. Ground: bark plates with lichen and fallen leaves. Caves: the ribs of a hollow branch with
  amber sap. Dungeon: wind-cut sandstone with banners.
- **High boughs**: aurora over icy mountains, snowy pine ranks, old frosted trees. Ground: frozen earth with ice
  veins under drifts and icicles. Caves: clear ice columns and icicle curtains. Dungeon: halls of ice blocks.
- **Crown**: a ringed moon over a far city of spires, a ruined colonnade with banners, gold and creepers. Ground:
  masonry with a gold-trimmed marble edge. Caves: a buried crypt of arches, urns and chains. Dungeon: marble halls
  with a gold frieze.

| Biome | Region | Palette | Weather (outdoors / caves) |
|---|---|---|---|
| `roots` | Roots | night blue, moss green | fireflies, leaves / spores |
| `lower_trunk` | Lower trunk | teal, wet wood | motes, rain / rain, spores |
| `branches` | Branches | dusk orange and plum | gusts, leaves / dust, gusts |
| `high_boughs` | High boughs | frost blue, snow | snow, gusts / snow, spores |
| `crown` | Crown | violet and gold | motes, gusts / motes, dust |

## Use

Add `biome = lower_trunk` to a layout header (default `roots`) and build it with `tools/content/build_layout.py`.
The biome picks the tileset, background layers, weather, ambient light and the colour of torches, crystals,
fungus and glowing mushrooms. `tools/content/biomes.py` is the one table (weather, lights, background layers).

| Art | Tool |
|---|---|
| outdoor tiles `tiles_forest_<biome>.png` | `tools/art/build_biome_tiles.py` |
| skies and backdrops `<biome>_*.png` | `tools/art/build_biome_scenery.py` |
| cave tiles and backdrops `*_caves_<biome>.png`, `cave_back_<biome>.png`, `cave_mid_<biome>.png` | `tools/art/build_biome_caves.py` |
| dungeon halls `<biome>_hall.png`, `<biome>_hall_mid.png` | `tools/art/build_dungeon_halls.py` |

Preview layouts for every biome are in `content/world/layouts/previews/`.

## New weather

`snow`, `rain`, `gusts` and `motes` join `fireflies`, `leaves`, `spores` and `dust` (see CONTENT_FORMAT.md).

## Monsters

Drawn by `tools/art/build_biome_enemies.py`, which also writes their tuning (`content/world/enemies/`). Eight body
plans, some worn by more than one biome in its own colours and trim, and a mini-boss per biome:

| Biome | Ground | Air | Mini-boss |
|---|---|---|---|
| `lower_trunk` | bog slug (walker), bog toad (hopper), bogman (club) | marsh eye (shooter) | bog wyrm: bite, slime spit, thrash quake, calls slugs |
| `branches` | bark knight (spear), seed spitter (shooter), gale wolf (charger) | ember kite (swooper) | talon roc: peck, swooping leap, feather volley |
| `high_boughs` | frost slug (walker), rime wolf (charger) | frost owl (swooper), ice eye (shooter) | rime troll: ice club, quake, leap |
| `crown` | vault sentinel (halberd), vault mimic (hopper) | gilded gargoyle (swooper), watcher eye (shooter) | gilded wyvern: bite, fire breath, charge, calls gargoyles |

They grow harder region by region through HP, defence and moves, within the bestiary band (60 HP and attack 8 at
most for anything that is not the final boss). The sample dungeons use them.

## Trying it: the Wayhall

Root Town has a new door, the Wayhall, between the church and the herbalist. It opens a long hall of doors:

- the five sample dungeons (Barrow, Galleries, Keep, Frost Hall, Vault),
- the outdoor room and the cave room of each of the four upper biomes,
- the Arena: every monster of the game, one section per biome with its mini-boss at the end.

Every door has a door back to the hall, and each dungeon's exit now leads back to its door in the hall. Both rooms are plain
text layouts written by `tools/content/make_hub.py` (`realm_hub.txt`, `arena.txt`); edit them freely and rebuild with
`build_layout.py`. The Wayhall is a **test hub**: the director wants no fast travel in the full game (regions are reached only by
finishing the one below), so it is kept for development and not decided for the release. Before release its Root Town
door is removed or put behind a developer switch. See STORY.md.

## Not done

Dungeon-only tiles (dungeons still use each biome's outdoor tiles) and biome music. The monsters have not been
fought in a live game yet, so their numbers are a first guess.
