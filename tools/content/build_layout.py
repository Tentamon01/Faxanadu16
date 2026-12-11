"""Builds a map from a text layout (docs/LAYOUT_FORMAT.md).

    python tools/content/build_layout.py content/world/layouts/mossy_hollow.txt

Reads the layout, dresses it for its theme (rock, roots, torches, light) and writes content/world/maps/<file>.json.
Only the caves theme exists so far. It never touches any other map.
"""
import json
import pathlib
import shlex
import sys

import gen_world_maps as g

TILE = g.TILE
ROOT = pathlib.Path(__file__).resolve().parents[2]
SCREEN_W, SCREEN_H = 24, 14
CELLS = {"#": (g.EARTH, 1), ".": (0, 0), "H": (g.LADDER, 3)}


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


def check_grid(grid):
    if not grid:
        raise LayoutError("the layout has no [grid]")
    width = len(grid[0])
    for y, row in enumerate(grid):
        if len(row) != width:
            raise LayoutError(f"grid row {y} is {len(row)} wide, the first is {width}")
        for x, ch in enumerate(row):
            if ch not in CELLS:
                raise LayoutError(f"grid row {y}, column {x}: unknown character '{ch}' (use # . H)")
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


def build(path):
    head, grid, objects = parse(path)
    for key in ("name", "file", "theme", "spawn"):
        if key not in head:
            raise LayoutError(f"{path}: the header needs '{key} = ...'")
    if head["theme"] != "caves":
        raise LayoutError(f"theme '{head['theme']}' is not available (only: caves)")
    width, height = check_grid(grid)
    m = g.Map(head["name"], width, height=height)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            tile, collision = CELLS[ch]
            m.tiles[y * width + x] = tile
            m.collision[y * width + x] = collision
    floors, ladders = derive(grid, width, height)
    # a ladder's top cell is a hole in the floor row: the floor it rises to is that row
    ladders = [(x, y) for x, y in ladders if y in floors]
    g.dress_caves(m, floors, ladders)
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
    m.save(head["file"])
    out = g.OUT / (head["file"] + ".json")
    doc = json.loads(out.read_text(encoding="utf-8"))
    doc["spawn"] = {"x": spawn_col * TILE, "y": (spawn_row - 2) * TILE}
    out.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    return out, doc


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        out, doc = build(sys.argv[1])
    except LayoutError as err:
        sys.exit(f"error: {err}")
    print(f"wrote {out.relative_to(ROOT)}: {doc['width']} x {doc['height']} tiles, "
          f"{len(doc['enemies'])} enemies, {len(doc['doors'])} doors")


if __name__ == "__main__":
    main()
