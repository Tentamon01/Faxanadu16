"""Builds a map from a text layout (docs/LAYOUT_FORMAT.md).

    python tools/content/build_layout.py content/world/layouts/mossy_hollow.txt

Reads the layout, dresses it for its theme (rock, roots, torches, light) and writes content/world/maps/<file>.json.
Only the caves theme exists so far. It never touches any other map.
"""
import json
import pathlib
import random
import shlex
import sys

import gen_world_maps as g
from biomes import BIOMES, LAYERS

g.FROM_LAYOUT = True
TILE = g.TILE
ROOT = pathlib.Path(__file__).resolve().parents[2]
SCREEN_W, SCREEN_H = 24, 14
CELLS = {"#": (g.EARTH, 1), ".": (0, 0), "H": (g.LADDER, 3), "=": (g.LEDGE, 2)}
THEMES = {"caves": "#.H", "forest": "#.H=", "dungeon": "#.H="}


class LayoutError(Exception):
    pass


def parse(path):
    head, grid, objects, section = {}, [], [], "head"
    for number, raw in enumerate(pathlib.Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.rstrip()
        if line.strip() in ("[grid]", "[objects]"):
            section = line.strip()[1:-1]
            continue
        if section == "grid":
            if line:
                grid.append(line)
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if section == "head":
            key, _, value = line.partition("=")
            if not _:
                raise LayoutError(f"{path}:{number}: expected key = value")
            head[key.strip()] = value.strip()
        else:
            objects.append((number, shlex.split(line, comments=True)))
    return head, grid, objects


def check_grid(grid, theme="caves"):
    if not grid:
        raise LayoutError("the layout has no [grid]")
    width = len(grid[0])
    for y, row in enumerate(grid):
        if len(row) != width:
            raise LayoutError(f"grid row {y} is {len(row)} wide, the first is {width}")
        for x, ch in enumerate(row):
            if ch not in THEMES[theme]:
                raise LayoutError(f"grid row {y}, column {x}: unknown character '{ch}' (this theme uses {' '.join(THEMES[theme])})")
    if width % SCREEN_W or len(grid) % SCREEN_H:
        raise LayoutError(f"the grid is {width} x {len(grid)}; it must be whole screens ({SCREEN_W} x {SCREEN_H})")
    for y, row in enumerate(grid):
        if row[0] != "#" or row[-1] != "#":
            raise LayoutError(f"grid row {y}: the side walls (first and last column) must be #")
    return width, len(grid)


def derive(grid, width, height):
    """The floor rows (bottom up) and the ladders as (column, floor row it rises to)."""
    floors = []
    for y in range(height - 1, 0, -1):
        run = best = 0
        for x in range(width):
            if grid[y][x] in "#H" and grid[y - 1][x] in ".H":
                run += 1
                best = max(best, run)
            else:
                run = 0
        if best >= 6 and grid[y][1] == "#" or best >= 6 and grid[y][2] == "#":
            floors.append(y)
    ladders = []
    for x in range(width):
        for y in range(height):
            if grid[y][x] == "H" and (y == 0 or grid[y - 1][x] != "H"):
                ladders.append((x, y))
    if not floors:
        raise LayoutError("no floor found (a floor is a row of solid cells with air above)")
    return floors, ladders


FOREST_BACKGROUNDS = [("forest_far", 1, 5, 70, {}), ("forest_mist", 1, 3, 100, {"drift": 3, "add": True}),
                      ("forest_beams", 1, 4, 0, {"add": True}), ("forest_near", 1, 2, -2, {}),
                      ("forest_mist", 3, 4, 112, {"drift": -5, "add": True}),
                      ("forest_front", 5, 4, 162, {"front": True})]


def dress_forest(m, grid, width, height, biome="roots", indoor=False):
    """Turf, banks, logs, vines, plants and glowing mushrooms. What is solid stays as written."""
    rng = random.Random(5)
    ground = height
    while ground > 0 and all(c == "#" for c in grid[ground - 1]):
        ground -= 1                                  # the first row of the unbroken road ground
    solid = lambda x, y: 0 <= x < width and 0 <= y < height and grid[y][x] == "#"
    for y in range(height):
        for x in range(width):
            ch = grid[y][x]
            if ch == "H":
                tile = 22
            elif ch == "=":
                tile = 10 if grid[y][x - 1] != "=" else 15 if grid[y][x + 1] != "=" else 11 + x % 4
            elif ch == "#":
                above_air = not solid(x, y - 1)
                if y >= ground:
                    tile = 32 + min(y - ground, 3) * 16 + x % 16
                elif x in (0, width - 1):
                    side = 0 if x == 0 else 1
                    tile = 28 + side if y == ground - 1 else 24 + side * 2 + y % 2
                else:
                    column = 0 if not solid(x - 1, y) else 2 if not solid(x + 1, y) else 1
                    tile = (16 if above_air else 19) + column
            else:
                continue
            m.tiles[y * width + x] = tile
    clear = set()
    for door in m.doors:
        clear.update(range(door["x"] // TILE - 1, door["x"] // TILE + 3))
    for chest in m.chests:
        clear.update(range(chest["x"] // TILE - 1, chest["x"] // TILE + 2))
    for x in range(1, width - 1):
        for y in range(1, height):
            if not (solid(x, y) and grid[y - 1][x] == "." and x not in clear):
                continue
            if rng.random() < 0.42 and m.tiles[y * width + x] not in (16, 18):
                plant = rng.choice((1, 1, 1, 2, 2, 3, 4, 5, 8, 9))
                m.tiles[(y - 1) * width + x] = plant
                if plant == 5:                       # glowing mushrooms light their patch
                    m.light(x * TILE + 8, y * TILE - 6, 38, BIOMES[biome]["glow"], flicker=10, glow=44)
    if indoor:                                     # a dungeon: the same tiles, walled in, dim, with hall backdrops
        m.backgrounds = [{"image": f"../assets/{biome}_{name}.png", "parallax_num": 1, "parallax_den": den,
                          "parallax_y_num": 1, "parallax_y_den": den, "repeat_x": True, "repeat_y": True, "y": 0}
                         for name, den in (("hall", 6), ("hall_mid", 3))]
        m.ambient = BIOMES[biome]["ambient_caves"]
        m.weather = BIOMES[biome]["weather_dungeon"]
    elif biome in LAYERS:
        m.backgrounds = [g.layer(n, a, b, yy, **extra) for n, a, b, yy, extra in LAYERS[biome]]
    else:
        m.backgrounds = g.outdoors() + [g.layer(n, a, b, yy, **extra) for n, a, b, yy, extra in FOREST_BACKGROUNDS]
    if not indoor:
        m.weather = BIOMES[biome]["weather_forest"]
    m.tileset = "../tilesets/forest.json" if biome == "roots" else f"../tilesets/forest_{biome}.json"


def retheme(layers, biome):
    """The same background layers, drawn from the biome's recoloured pictures."""
    if biome == "roots":
        return layers
    out = []
    for layer in layers:
        layer = dict(layer)
        layer["image"] = layer["image"][:-4] + "_" + biome + ".png"
        out.append(layer)
    return out


def build(path):
    head, grid, objects = parse(path)
    for key in ("name", "file", "theme", "spawn"):
        if key not in head:
            raise LayoutError(f"{path}: the header needs '{key} = ...'")
    theme = head["theme"]
    biome = head.get("biome", "roots")
    if biome not in BIOMES:
        raise LayoutError(f"biome '{biome}' is not defined (use: {', '.join(BIOMES)})")
    look = BIOMES[biome]
    g.TORCH_LIGHT, g.CRYSTAL_LIGHT, g.FUNGUS_LIGHT = look["torch"], look["crystal"], look["fungus"]
    if theme not in THEMES:
        raise LayoutError(f"theme '{theme}' is not available (use: {', '.join(THEMES)})")
    width, height = check_grid(grid, theme)
    m = g.Map(head["name"], width, height=height, outdoor=(theme == "forest"))
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            tile, collision = CELLS[ch]
            m.tiles[y * width + x] = tile
            m.collision[y * width + x] = collision
    if theme == "caves":
        floors, ladders = derive(grid, width, height)
        # a ladder's top cell is a hole in the floor row: the floor it rises to is that row
        ladders = [(x, y) for x, y in ladders if y in floors]
        g.dress_caves(m, floors, ladders)
        m.backgrounds = retheme(m.backgrounds, biome)
        m.ambient = look["ambient_caves"]
        m.weather = look["weather_caves"]
        if biome != "roots":
            m.tileset = f"../tilesets/caves_{biome}.json"
    spawn_col, spawn_row = (int(v) for v in head["spawn"].split())
    for number, words in objects:
        what, args = words[0], words[1:]
        try:
            if what == "door":
                name, col, row, target, target_door, label = args[:6]
                facade = args[6] if len(args) > 6 else "cave_exit"
                m.door(name, int(col), label, target, target_door, floor=int(row), facade=facade)
                g.dress_way(m, facade, int(col), floor=int(row))
            elif what == "torch":
                g.torch(m, int(args[0]) * TILE, int(args[1]))
            elif what == "drip":
                col, under, below = (int(a) for a in args[:3])
                m.emitters.append({"kind": "drip", "x": col * TILE, "y": (under + 1) * TILE,
                                   "length": (below - under - 1) * TILE})
            elif what == "enemy":
                kind, col, row = args[0], int(args[1]), int(args[2])
                lift = int(args[3]) if len(args) > 3 else 0
                m.enemy(kind, col * TILE, floor=row, lift=lift)
            elif what == "chest":
                cid, col, row = args[0], int(args[1]), int(args[2])
                if grid[row][col] != "#" or grid[row - 1][col] != ".":
                    raise LayoutError("a chest must stand on solid ground with air above it")
                chest = {"id": cid, "x": col * TILE + 8, "floor": row * TILE}
                rest = args[3:]
                for key, value in zip(rest[::2], rest[1::2]):
                    if key == "item":
                        chest["item"] = value
                    elif key == "gold":
                        chest["gold"] = int(value)
                    else:
                        raise LayoutError(f"chest: unknown setting '{key}' (use item or gold)")
                m.chests.append(chest)
            elif what == "secret":
                sid, col, row, w, h = args[0], *(int(a) for a in args[1:5])
                for cy in range(row, row + h):
                    for cx in range(col, col + w):
                        if grid[cy][cx] != "#":
                            raise LayoutError("a secret wall must cover solid rock (#) only")
                m.secret_walls.append({"id": sid, "x": col, "y": row, "w": w, "h": h})
                # the fair clue: a faint warm glow leaking through the cracks
                m.light(col * TILE + w * TILE // 2, row * TILE + h * TILE // 2, 40, (255, 190, 110), flicker=10, glow=70)
            elif what == "npc":
                sprite, col, row, service, title = args[:5]
                npc = {"name": sprite, "title": title, "sprite": "../assets/npc_" + sprite + ".png",
                       "x": int(col) * TILE, "floor": int(row) * TILE, "dialogue": args[5:], "again": [args[-1]]}
                if service != "none":
                    npc["service"] = service
                m.npcs.append(npc)
            else:
                raise LayoutError(f"unknown object '{what}'")
        except (ValueError, IndexError) as err:
            raise LayoutError(f"{path}:{number}: bad '{what}' line ({err})")
    if theme in ("forest", "dungeon"):
        dress_forest(m, grid, width, height, biome, indoor=(theme == "dungeon"))
    m.save(head["file"])
    out = g.OUT / (head["file"] + ".json")
    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["spawn"] = {"x": spawn_col * TILE, "y": (spawn_row - 2) * TILE}
    out.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    return out, doc


def main():
    args = sys.argv[1:]
    if len(args) == 3 and args[1] == "--out":      # e.g. content/world/previews, beside the assets
        g.OUT = pathlib.Path(args[2]).resolve()
        g.OUT.mkdir(parents=True, exist_ok=True)
        args = args[:1]
    if len(args) != 1:
        sys.exit(__doc__)
    try:
        out, doc = build(args[0])
    except LayoutError as err:
        sys.exit(f"error: {err}")
    print(f"wrote {out.relative_to(ROOT)}: {doc['width']} x {doc['height']} tiles, "
          f"{len(doc['enemies'])} enemies, {len(doc['doors'])} doors")


if __name__ == "__main__":
    main()
