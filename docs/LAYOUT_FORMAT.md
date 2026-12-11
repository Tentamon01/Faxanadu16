# Text map layouts

A map can be written as a small text file and built into the map JSON by a tool. There is no map editor.

    python tools/content/build_layout.py content/world/layouts/mossy_hollow.txt

The tool dresses the map for its theme (rock, roots, mushrooms, crystals, light) and writes
`content/world/maps/<file>.json`. It only ever writes that one map. (`tools/content/gen_world_maps.py` still
rebuilds the town, forest, root caves and houses from scratch; do not run it over hand-edited maps.)

## The file

```
# a comment
name = Mossy Hollow          # shown in the game
file = mossy_hollow          # the map file it writes
theme = caves                # "caves", "forest" or "dungeon"
biome = crown                # optional: roots (default), lower_trunk, branches, high_boughs, crown
spawn = 44 12                # column and floor row where the hero appears

[grid]
one line per row, one character per 16-pixel tile

[objects]
one object per line
```

## The grid

- `#` solid rock or earth, `.` air, `H` ladder (a vine in the forest; its top cell sits in the floor row, as a hole
  in it), and, in the forest theme only, `=` a log you can jump up through and stand on.
- The grid is whole screens: a multiple of 24 columns and 14 rows. The first and last column must be `#`.
- A floor is a row of solid cells with air above. The caves theme finds floors and ladders on its own.
- The forest theme treats the unbroken solid rows at the bottom as the road (turf and soil); every other solid cell
  is a mossy bank. It scatters plants and glowing mushrooms, and adds the night sky, mountains and mist.
- The dungeon theme is the forest tiles walled in: hall backdrops, dim light, dust or motes. It is for
  interiors; torches (`torch`) light it. See DUNGEON_DESIGN.md.
- A map with a layout is only ever written from it: `gen_world_maps.py` skips those maps.
- Rows 0 to 5 above the highest floor are dressed as rock overhead, out of reach, like the root caves.

## Objects

Columns and rows are tile numbers; a *floor row* is the row of the solid cells the thing stands above.

| Line | Meaning |
|---|---|
| `door NAME COL FLOORROW TARGETMAP TARGETDOOR LABEL [FACADE]` | A doorway (2 x 3 tiles). The other map needs a door back; a test checks it. |
| `torch COL FLOORROW` | A standing torch with its light and sparks. |
| `drip COL ROCKROW FLOORROW` | Water dripping from the rock above to the floor below. |
| `enemy KIND COL FLOORROW [LIFT]` | An enemy file from `content/world/enemies/` (without `.json`); `LIFT` raises fliers, in pixels. |
| `chest ID COL FLOORROW [item ITEMID] [gold N]` | A chest on solid ground. Opens once with Up; the world remembers. |
| `secret ID COL ROW W H` | A wall of rock (`#` in the grid) that looks like the rest until the sword breaks it. The tool adds a faint warm glow beside it as the clue. Carve the hidden room behind it in the grid. |
| `npc SPRITE COL FLOORROW SERVICE "TITLE" "LINE" ...` | A person. `SERVICE` is `none`, `heal` or `shop:general`, `shop:weapons`, `shop:armor`, `shop:magic`. The last line is what they say when talked to again. |

Mistakes (a ragged grid, a wrong size, an unknown character or object) stop the build with the line number.
