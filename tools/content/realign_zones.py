"""One-time: makes the three outdoor zones whole screens (a screen is 24 x 14 tiles, 384 x 224 pixels).

    python tools/content/realign_zones.py

  town        138 x 14 -> 144 x 14   six ground columns are added before the healer's door
  forest      128 x 16 -> 144 x 14   sixteen ground columns are added before the cave mouth; two spare rows go
  root_caves   48 x 32 ->  48 x 42   three levels, one screen tall each (each floor at the foot of its screen)

Everything that sits in a zone (doors, people, enemies, props, lights, emitters, the spawn) moves with the part of
the zone it belongs to. The maps in content/world/maps are edited in place; run it once on the old sizes.
"""
import copy
import json
import pathlib

MAPS = pathlib.Path(__file__).resolve().parent.parent.parent / "content" / "world" / "maps"
TILE = 16


def load(name):
    text = (MAPS / (name + ".json")).read_text(encoding="utf-8")
    doc = json.loads(text)
    assert json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n" == text, name + ": format differs"
    return doc


def save(name, doc):
    (MAPS / (name + ".json")).write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n",
                                         encoding="utf-8")


def remap(doc, new_width, new_height, source_row, source_col, shift_x, shift_y):
    """Builds the new grids: new row r is old row source_row(r); new column c is old column source_col(c)."""
    w, h = doc["width"], doc["height"]
    for key in ("tiles", "collision"):
        old = doc[key]
        doc[key] = [old[source_row(r) * w + source_col(c)] for r in range(new_height) for c in range(new_width)]
    doc["width"], doc["height"] = new_width, new_height
    # People, enemies and the rest follow their part of the zone.
    for key, fx, fy in (("doors", "x", "y"), ("enemies", "x", "y"), ("lights", "x", "y"), ("emitters", "x", "y"),
                        ("props", "x", "floor"), ("npcs", "x", "floor")):
        for item in doc.get(key, []):
            item[fx] = item[fx] + shift_x(item[fx])
            item[fy] = item[fy] + shift_y(item[fy])
    doc["spawn"]["x"] += shift_x(doc["spawn"]["x"])
    doc["spawn"]["y"] += shift_y(doc["spawn"]["y"])


def widen(name, at_column, copy_from, count, extra_enemies=()):
    """Adds `count` ground columns at `at_column`, copied from the columns starting at `copy_from`."""
    doc = load(name)
    w = doc["width"]
    cut = at_column * TILE

    def source_col(c):
        if c < at_column:
            return c
        if c < at_column + count:
            return copy_from + (c - at_column)
        return c - count

    keep_height = doc["height"]
    remap(doc, w + count, keep_height, lambda r: r, source_col,
          lambda x: count * TILE if x >= cut else 0, lambda y: 0)
    return doc


def town():
    doc = widen("town", 110, 104, 6)
    save("town", doc)


def forest():
    doc = widen("forest", 116, 100, 16)
    # Two spare rows of deep fill go.
    w = doc["width"]
    for key in ("tiles", "collision"):
        doc[key] = doc[key][: w * 14]
    doc["height"] = 14
    doc["enemies"] += [
        {**copy.deepcopy(doc["enemies"][0]), "x": 2020},                                    # another grunt
        {**copy.deepcopy(doc["enemies"][1]), "x": 2110},                                    # and a bat
    ]
    save("forest", doc)


def caves():
    doc = load("root_caves")
    # old row of each new row: level one as it was, the shafts below it stretched to a screen each
    rows = list(range(0, 13))                                    # 0-12: air and the first floor
    rows += [13, 14, 15] + [16] * 7 + [17, 18, 19]               # 13-25: the second level's air
    rows += [20]                                                 # 26: its floor
    rows += [21, 22, 23] + [24] * 7 + [25, 26, 27]               # 27-39: the third level's air
    rows += [28, 31]                                             # 40: floor, 41: the bottom edge
    assert len(rows) == 42

    def shift_y(y):
        return 0 if y <= 192 else (96 if y <= 320 else 192)

    remap(doc, 48, 42, lambda r: rows[r], lambda c: c, lambda x: 0, shift_y)
    save("root_caves", doc)


if __name__ == "__main__":
    town()
    forest()
    caves()
    print("town 144 x 14, forest 144 x 14, root_caves 48 x 42")
