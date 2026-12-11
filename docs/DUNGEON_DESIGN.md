# Dungeon design

Notes for building dungeons, written from studying how classic castle levels in this genre are put together
(walkthrough text and a full map of one castle were used as reference). Nothing is copied: layouts, tiles and
monsters here are all original.

## What the reference teaches

- **Long corridors, stacked.** A castle is a few screens-tall levels, each many screens long, joined by ladders and
  drop gaps, with an irregular outline (solid blocks fill the unused corners).
- **Thick walls with doorways.** Corridors are cut into weaving passages by walls that hang from the ceiling or
  rise from the floor, so you rarely see a straight run.
- **Shelves and gap chains.** A second route runs along a shelf above the floor; chains of platforms cross gaps.
- **One-way drops.** A gap in the floor is a shortcut down; coming back up needs the ladder elsewhere.
- **Rooms inside the castle.** Houses, shops and a temple stand inside, entered by doors; secrets sit behind walls.
- **Pressure points.** Enemy placement is deliberate: a tough one at a ladder top, flyers over gap chains,
  something that keeps spawning minions in one room, a boss at the far end behind a door.
- **Optional rewards.** A detour with a chest, or a monster that drops healing, tempts the player off the path.

## The sample dungeons

`tools/content/make_dungeons.py` writes five layouts (one per biome, 3 x 3 screens: Root Barrow, Sunken
Galleries, Windwatch Keep, Frost Hall, Gilded Vault) and `tools/content/build_layout.py` builds them into
`content/world/dungeons/`. Three levels run east, west, east; ladders sit at the far ends and gaps give drops.
Each has hanging walls, raised blocks (two tiles at most, so one jump), shelves, torches, enemies of the biome, a
boss at the end of the top level and a chest behind it.

They are starting points to hand-edit, and their entrance door is a placeholder that leads to the town until a
region exists to hold them. They are not reachable from the world yet.

## To do

Locked doors and keys, switches, spawner rooms, hazards (poison, spikes), rooms-inside-dungeons (shops, temple),
a boss door, hand-drawn tiles that look unlike the outdoors, and walking each dungeon in the live game.
