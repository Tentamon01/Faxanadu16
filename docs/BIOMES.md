# Biomes

Five looks for the regions of the world. `roots` is the original art. In the four others **the outdoor art is drawn
from scratch**: its own ground material, plants, ledges, ladders, walls, sky and every backdrop layer.

- **Lower trunk**: wet planks and bark, reeds, glowing algae, rope ladders; inside the great trunk, with bark ribs,
  hanging ropes and lanterns, teal light shafts.
- **Branches**: layered cliff rock under dry grass, wind flags, rope bridges; a dusk sky with a low sun, floating
  islets, a vast limb with leaves.
- **High boughs**: packed ice under snow, frozen shrubs, pines, icy branches; aurora over peaks, a snowy pine forest.
- **Crown**: cut marble with gold trim, urns, braziers, crystals, chain ladders; a ringed moon, a far city of
  spires, a colossal colonnade.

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
fungus and glowing mushrooms. `tools/content/biomes.py` is the one table (colours, weather, background layers). The outdoor art comes from
`tools/art/build_biome_tiles.py` and `tools/art/build_biome_scenery.py`. The caves of the four biomes are still
recoloured Roots caves (`tools/art/build_biomes.py`).

Preview layouts for every biome are in `content/world/layouts/previews/`.

## New weather

`snow`, `rain`, `gusts` and `motes` join `fireflies`, `leaves`, `spores` and `dust` (see CONTENT_FORMAT.md).

## Not done

Hand-drawn cave art for the four biomes (they are recolours for now), enemies per biome, and biome music.
