"""Placeholder maps for the first playable section (docs/WORLD_PLAN.md). Standard library only.

    python tools/content/gen_world_maps.py   ->  content/world/maps/*.json

Overwrites the maps. Retire this once maps are edited by hand or in an editor.
"""
import json
import pathlib
import random

OUT = pathlib.Path(__file__).resolve().parents[2] / "content" / "world" / "maps"
TILE, FLOOR = 16, 12                    # the floor surface is row 12
GRASS, EARTH, LADDER, LEDGE = 1, 2, 9, 11
ASSETS = "../../test/assets/"
OUTDOOR = [{"image": folder + name, "parallax_num": n, "parallax_den": d, "repeat_x": True, "y": y}
           for folder, name, n, d, y in ((ASSETS, "sky.png", 0, 1, 0),
                                         ("../assets/", "mountains_far.png", 1, 12, 18),
                                         ("../assets/", "mountains_near.png", 1, 8, 32),
                                         (ASSETS, "forest.png", 1, 5, 88), (ASSETS, "hills.png", 1, 3, 24))]


class Map:
    def __init__(self, name, width, height=16, outdoor=False):
        self.name, self.w, self.h = name, width, height
        self.tiles = [0] * (width * height)
        self.collision = [0] * (width * height)
        self.backgrounds = OUTDOOR if outdoor else []
        self.doors = []
        self.npcs = []
        self.enemies = []
        self.tileset = "../../test/tilesets/field.json"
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

    def person(self, who, column):
        service = {"storekeeper": {"service": "shop:general"}, "smith": {"service": "shop:weapons"},
                   "armorer": {"service": "shop:armor"}, "mage": {"service": "shop:magic"},
                   "herbalist": {"service": "heal", "fee": 30}}.get(who, {})
        title, lines, again = PEOPLE[who]
        self.npcs.append({"name": who, "title": title, "sprite": "../assets/npc_" + who + ".png",
                          "x": column * TILE, "floor": FLOOR * TILE, "dialogue": lines, "again": again, **service})

    def enemy(self, kind, x, floor=FLOOR, lift=0):
        """x in pixels; ground enemies start just above `floor` and drop onto it, fliers sit `lift` higher."""
        self.enemies.append({"enemy": "../../test/enemies/" + kind + ".json", "x": x,
                             "y": floor * TILE - (48 if kind == "boss" else 40) - lift})

    def save(self, file, spawn_column=3):
        doc = {"schema": "faxanadu.map", "version": 1, "name": self.name, "tileset": self.tileset,
               "width": self.w, "height": self.h, "tiles": self.tiles, "collision": self.collision,
               "backgrounds": self.backgrounds, "spawn": {"x": spawn_column * TILE, "y": (FLOOR - 2) * TILE},
               "doors": self.doors, "npcs": self.npcs, "enemies": self.enemies}
        (OUT / (file + ".json")).write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")


def dress_forest(m):
    """Give the forest its own tiles (tools/art/build_forest_tiles.py). What is solid stays as built."""
    rng = random.Random(5)
    built = list(m.tiles)

    def was(x, y):
        return built[y * m.w + x]

    for y in range(m.h):
        for x in range(m.w):
            if was(x, y) == 0:
                continue
            if y >= FLOOR:                                    # turf and soil: a strip sixteen tiles long
                tile = 32 + (y - FLOOR) * 16 + x % 16
            elif x in (0, m.w - 1):                           # a great trunk closes each end
                side = 0 if x == 0 else 1
                tile = 28 + side if y == FLOOR - 1 else 24 + side * 2 + y % 2
            elif was(x, y) == LEDGE:                          # a mossy log with two broken ends
                tile = 10 if was(x - 1, y) != LEDGE else 15 if was(x + 1, y) != LEDGE else 11 + x % 4
            else:                                             # the raised bank
                column = 0 if was(x - 1, y) == 0 else 2 if was(x + 1, y) == 0 else 1
                tile = (16 if was(x, y - 1) == 0 else 19) + column
            m.tiles[y * m.w + x] = tile
    # Plants and stones stand on the ground. They are scenery only.
    for x in range(1, m.w - 1):
        ground = next(y for y in range(m.h) if m.collision[y * m.w + x] == 1)
        rounded = ground < FLOOR and m.tiles[ground * m.w + x] in (16, 18)   # nothing hangs off a bank's corner
        if rng.random() < 0.42 and not rounded:
            m.fill(x, ground - 1, 1, 1, rng.choice((1, 1, 1, 2, 2, 3, 4, 5, 8, 9)), collision=0)
    m.tileset = "../tilesets/forest.json"


# who -> title, first conversation, what they say afterwards
PEOPLE = {
    "storekeeper": ("STOREKEEPER", [
        "Welcome in! Mind the crates.",
        "The carts come half as often since the well turned foul, but I still have potions."],
        ["Have a look."]),
    "smith": ("WEAPON SMITH", [
        "That blade of yours has seen better days.",
        "I've steel on the rack, if you have the coin."],
        ["See anything you like?"]),
    "armorer": ("ARMORER", [
        "Leather or plate, a good fit keeps you alive.",
        "Don't go into the roots without something between you and them."],
        ["Let's see what fits."]),
    "mage": ("MAGE", [
        "You can feel it too, can't you? The tree is tired.",
        "Words of power are not given away. But they are sold."],
        ["Choose with care."]),
    "innkeeper": ("INNKEEPER", [
        "A bed and a bowl of something hot, that's what you need.",
        "The rooms are being aired. Sit by the fire a while."],
        ["Rooms are nearly ready, dear."]),
    "barkeep": ("BARKEEP", [
        "Ale's fine. It's the water I won't serve.",
        "Folk say something stirs under the root caves. Folk say a lot after the third mug."],
        ["Watch yourself out there, friend."]),
    "elder": ("ELDER", [
        "So you've come. Our well has turned foul, and the sickness rises from below.",
        "Take the forest path to the root caves. Find what fouls the water.",
        "A guardian waits there. It keeps the key to the trunk, and we will need it."],
        ["The root caves lie past the forest. Go carefully."]),
    "priest": ("PRIEST", [
        "Peace under the boughs, traveller.",
        "Soon I will write your journey in the great book, so that it is never lost."],
        ["The book is not yet open. May the tree keep you."]),
    "herbalist": ("HERBALIST", [
        "Sit, sit. You look like you've been walking since the tree was a sapling.",
        "I can mend you properly, for a small fee."],
        ["Let me look at you."]),
    "woman": ("TOWNSWOMAN", [
        "I walk to the spring now. Half the morning, for two buckets."],
        ["The elder lives past the tavern, if you're looking."]),
    "man": ("TOWNSMAN", [
        "The forest gate is at the far end of the street. I wouldn't go through it, myself."],
        ["Still set on the forest? Rather you than me."]),
    "child": ("YOUNG LAD", [
        "Is that a real sword? When I'm bigger I'll climb all the way to the crown!"],
        ["Did you find any monsters yet?"]),
}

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
town.backgrounds = [dict(layer, y=layer["y"] + (32 if layer["y"] else 0)) for layer in OUTDOOR[:4]]
for i, (file, sign, title) in enumerate(BUILDINGS):
    column = 8 + i * 14
    town.door(file, column, sign, file, "exit", facade=file)
    # A furnished backdrop fills the room; 14 tiles tall, so it sits 8 pixels above the view.
    room = Map(title, 24, height=14)
    room.backgrounds = [{"image": "../assets/room_" + file + ".png", "parallax_num": 1, "parallax_den": 1,
                         "repeat_x": False, "y": -8}]
    room.door("exit", 3, "OUT", "town", file, facade="room_exit")
    room.tiles = [0] * len(room.tiles)      # walls and floor are in the picture; collision stays
    keeper = {"general_store": "storekeeper", "weapon_smith": "smith", "armorer": "armorer", "magic_shop": "mage",
              "inn": "innkeeper", "tavern": "barkeep", "elder_house": "elder", "church": "priest",
              "healer": "herbalist"}[file]
    room.person(keeper, 16)
    room.save(file, spawn_column=6)
# Out in the street, between houses.
for who, column in (("woman", 15), ("child", 71), ("man", 127)):
    town.person(who, column)
town.door("forest_gate", 133, "FOREST", "forest", "town_gate", facade="gate_to_forest")
town.save("town")

forest = Map("FOREST PATH", 128, outdoor=True)
# Its own woods stand in front of the mountains.
forest.backgrounds = OUTDOOR[:3] + [{"image": "../assets/" + name, "parallax_num": 1, "parallax_den": d,
                                     "repeat_x": True, "y": y}
                                    for name, d, y in (("forest_far.png", 5, 70), ("forest_near.png", 2, -2))]
forest.door("town_gate", 3, "TOWN", "town", "forest_gate", facade="gate_to_town")
for x in (24, 50, 78):
    forest.fill(x, 9, 6, 1, LEDGE, collision=2)
forest.fill(64, 10, 3, 2, EARTH)
forest.door("cave_mouth", 122, "CAVES", "root_caves", "entrance", facade="cave_mouth")
for kind, x, lift in (("grunt", 400, 0), ("bat", 680, 30), ("grunt", 900, 0), ("brute", 1200, 0),
                      ("bat", 1420, 30), ("grunt", 1680, 0)):
    forest.enemy(kind, x, lift=lift)
dress_forest(forest)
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
caves.door("entrance", 3, "FOREST", "forest", "cave_mouth", floor=floor, facade="cave_exit")
for kind, x, level, lift in (("grunt", 360, floor, 0), ("bat", 520, floor, 30), ("brute", 330, 20, 0),
                             ("bat", 180, 20, 30), ("grunt", 520, 20, 0), ("boss", 620, 12, 0)):
    caves.enemy(kind, x, floor=level, lift=lift)
caves.save("root_caves", spawn_column=7)
doc = json.loads((OUT / "root_caves.json").read_text(encoding="utf-8"))
doc["spawn"] = {"x": 7 * TILE, "y": (floor - 2) * TILE}
(OUT / "root_caves.json").write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
print(len(list(OUT.glob("*.json"))), "maps")
