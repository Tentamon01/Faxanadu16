"""Recolours the roots art into the other biomes, so every region of the world has its own look.

    python tools/art/build_biomes.py

For each biome in tools/content/biomes.py (roots is the original) this writes <name>_<biome>.png beside the
original tiles and backgrounds, and tilesets/<forest|caves>_<biome>.json. Every colour of a picture goes to
one new colour, picked from the biome's ramp for that kind of colour (life, earth, stone, air) by how bright
the old colour was, so shading, outlines and glints survive and a sheet never gains colours.

Needs Pillow. The output is the same on every run. All art is original.
"""
import colorsys
import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "content"))
from biomes import BIOMES  # noqa: E402

ASSETS = Path(__file__).resolve().parents[2] / "content" / "world" / "assets"
TILESETS = ASSETS.parent / "tilesets"
PICTURES = ["tiles_forest", "tiles_caves", "sky_night", "mountains_far", "mountains_near", "clouds", "world_tree",
            "forest_far", "forest_near", "forest_front", "forest_mist", "forest_beams", "cave_back", "cave_mid"]


def kind_of(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h *= 360
    if v < 0.09:
        return "ink"
    if v > 0.93 and s < 0.3:
        return "glint"                      # moon, stars, glints: they stay white
    if s < 0.16:
        return "stone"
    if 70 <= h < 165:
        return "life"
    if h < 70 or h >= 335:
        return "earth"
    return "air"


def along(ramp, t):
    t = max(0.0, min(1.0, t)) * (len(ramp) - 1)
    i = min(int(t), len(ramp) - 2)
    f = t - i
    return tuple(round(ramp[i][k] + (ramp[i + 1][k] - ramp[i][k]) * f) for k in range(3))


def recolour(image, ramps):
    out = image.copy()
    px = out.load()
    cache = {}
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            key = (r, g, b)
            if key not in cache:
                kind = kind_of(r, g, b)
                if kind in ("ink", "glint"):
                    cache[key] = key
                else:
                    brightness = (0.299 * r + 0.587 * g + 0.114 * b) / 255
                    cache[key] = along(ramps[kind], (brightness - 0.05) / 0.7)
            px[x, y] = (*cache[key], a)
    return out


def main():
    for name, biome in BIOMES.items():
        if name == "roots":
            continue
        for picture in PICTURES:
            image = Image.open(ASSETS / (picture + ".png")).convert("RGBA")
            recolour(image, biome["ramps"]).save(ASSETS / f"{picture}_{name}.png")
        for family in ("forest", "caves"):
            data = json.loads((TILESETS / (family + ".json")).read_text(encoding="utf-8"))
            data["image"] = f"../assets/tiles_{family}_{name}.png"
            (TILESETS / f"{family}_{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(name, "written")


if __name__ == "__main__":
    main()
