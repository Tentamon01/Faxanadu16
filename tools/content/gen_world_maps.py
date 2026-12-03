"""Placeholder maps for the first playable section (docs/WORLD_PLAN.md). Standard library only.

    python tools/content/gen_world_maps.py   ->  content/world/maps/*.json

Overwrites the maps. Retire this once maps are edited by hand or in an editor.
"""
import json
import pathlib

OUT = pathlib.Path(__file__).resolve().parents[2] / "content" / "world" / "maps"
TILE, FLOOR = 16, 12                    # the floor surface is row 12
GRASS, EARTH, LADDER, LEDGE = 1, 2, 9, 11
ASSETS = "../../test/assets/"
OUTDOOR = [{"image": ASSETS + name, "parallax_num": n, "parallax_den": d, "repeat_x": True, "y": y}
           for name, n, d, y in (("sky.png", 0, 1, 0), ("mountains.png", 1, 8, 40), ("forest.png", 1, 5, 88),
                                 ("hills.png", 1, 3, 24))]


class Map:
    def __init__(self, name, width, height=16, outdoor=False):
        self.name, self.w, self.h = name, width, height
        self.tiles = [0] * (width * height)
        self.collision = [0] * (width * height)
        self.backgrounds = OUTDOOR if outdoor else []
        self.doors = []
        self.fill(0, FLOOR, width, 1, GRASS if outdoor else EARTH)
        self.fill(0, FLOOR + 1, width, height - FLOOR - 1, EARTH)
        self.fill(0, 0, 1, FLOOR, EARTH)                  # side walls, so nobody walks off the map
        self.fill(width - 1, 0, 1, FLOOR, EARTH)

    def fill(self, x, y, w, h, tile, collision=1):
        for cy in range(y, y + h):
            for cx in range(x, x + w):
                self.tiles[cy * self.w + cx] = tile
                self.collision[cy * self.w + cx] = collision

    def door(self, name, column, label, target, target_door, floor=FLOOR, facade=None):
        """A 2 x 3 tile doorway standing on `floor`."""
        self.doors.append({"name": name, "x": column * TILE, "y": (floor - 3) * TILE, "width": 2 * TILE,
                           "height": 3 * TILE, "label": label, "target": target + ".json", "target_door": target_door,
                           **({"facade": "../assets/" + facade + ".png"} if facade else {})})

    def save(self, file, spawn_column=3):
        doc = {"schema": "faxanadu.map", "version": 1, "name": self.name, "tileset": "../../test/tilesets/field.json",
               "width": self.w, "height": self.h, "tiles": self.tiles, "collision": self.collision,
               "backgrounds": self.backgrounds, "spawn": {"x": spawn_column * TILE, "y": (FLOOR - 2) * TILE},
               "doors": self.doors}
        (OUT / (file + ".json")).write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")


# file, sign over the door in town, name of the interior
BUILDINGS = [
    ("general_store", "GENERAL STORE", "GENERAL STORE"),
    ("weapon_smith", "WEAPONS", "WEAPON SMITH"),
    ("armorer", "ARMOR", "ARMORER"),
    ("magic_shop", "MAGIC", "MAGIC SHOP"),
    ("inn", "INN", "INN"),
    ("tavern", "TAVERN", "TAVERN"),
    ("elder_house", "ELDER", "ELDERS HOUSE"),
    ("church", "CHURCH", "CHURCH"),
    ("healer", "HERBALIST", "HERBALISTS COTTAGE"),
]

OUT.mkdir(parents=True, exist_ok=True)
# The town is only 14 tiles tall, so the view shows the roofs; its backgrounds sit lower to match.
town = Map("ROOT TOWN", 138, height=14, outdoor=True)
town.backgrounds = [dict(layer, y=layer["y"] + (32 if layer["y"] else 0)) for layer in OUTDOOR[:3]]
for i, (file, sign, title) in enumerate(BUILDINGS):
    column = 8 + i * 14
    town.door(file, column, sign, file, "exit", facade=file)
    room = Map(title, 24)
    room.door("exit", 3, "OUT", "town", file)
    room.save(file, spawn_column=6)
town.door("forest_gate", 133, "FOREST", "forest", "town_gate")
town.save("town")

forest = Map("FOREST PATH", 128, outdoor=True)
forest.door("town_gate", 3, "TOWN", "town", "forest_gate")
for x in (24, 50, 78):
    forest.fill(x, 9, 6, 1, LEDGE, collision=2)
forest.fill(64, 10, 3, 2, EARTH)
forest.door("cave_mouth", 122, "CAVES", "root_caves", "entrance")
forest.save("forest", spawn_column=7)

# The caves climb: three floors joined by ladders.
caves = Map("ROOT CAVES", 48, height=32)
floor = 28
caves.collision = [0] * (48 * 32)
caves.tiles = [0] * (48 * 32)
caves.fill(0, 0, 1, 32, EARTH)
caves.fill(47, 0, 1, 32, EARTH)
caves.fill(0, floor, 48, 32 - floor, EARTH)
for y, ladder_x in ((20, 38), (12, 8)):
    caves.fill(1, y, 46, 1, EARTH)
    caves.fill(ladder_x, y, 1, 1, LADDER, collision=3)      # hole in the floor, filled by the ladder
    caves.fill(ladder_x, y + 1, 1, 7, LADDER, collision=3)
caves.door("entrance", 3, "FOREST", "forest", "cave_mouth", floor=floor)
caves.save("root_caves", spawn_column=7)
doc = json.loads((OUT / "root_caves.json").read_text(encoding="utf-8"))
doc["spawn"] = {"x": 7 * TILE, "y": (floor - 2) * TILE}
(OUT / "root_caves.json").write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
print(len(list(OUT.glob("*.json"))), "maps")
