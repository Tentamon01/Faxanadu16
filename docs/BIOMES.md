# Biomes

Five looks for the regions of the world. `roots` is the original art; the others are recoloured from it, so every
biome already has tiles, backgrounds, weather and light colours before any region is built.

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
fungus and glowing mushrooms. `tools/content/biomes.py` is the one table; edit it, then run
`python tools/art/build_biomes.py` to rewrite the `*_<biome>.png` pictures and `tilesets/*_<biome>.json`.

Preview layouts for every biome are in `content/world/layouts/previews/`.

## New weather

`snow`, `rain`, `gusts` and `motes` join `fireflies`, `leaves`, `spores` and `dust` (see CONTENT_FORMAT.md).

## Not done

Biome-specific tile art (ice, wet stone, bridges, ruins), enemies per biome, and biome music are still to come;
for now a biome is a recolour of the Roots art.
