"""Placeholder maps for the first playable section (docs/WORLD_PLAN.md). Standard library only.

    python tools/content/gen_world_maps.py   ->  content/world/maps/*.json

Overwrites the maps. Retire this once maps are edited by hand or in an editor.
"""
import json
import pathlib
import random

FROM_LAYOUT = False      # set by build_layout.py: maps with a text layout are only written from it
OUT = pathlib.Path(__file__).resolve().parents[2] / "content" / "world" / "maps"
TILE, FLOOR = 16, 12                    # the floor surface is row 12
GRASS, EARTH, LADDER, LEDGE = 1, 2, 9, 11


def layer(name, num, den, y, repeat=True, drift=0, front=False, add=False):
    """One background picture from content/world/assets scrolling at num / den of the camera."""
    made = {"image": "../assets/" + name + ".png", "parallax_num": num, "parallax_den": den, "repeat_x": repeat, "y": y}
    if drift:
        made["drift"] = drift
    if front:
        made["front"] = True
    if add:
        made["blend"] = "add"
    return made


def outdoors(lower=0):
    """The night over everything: moon and stars, the world tree far off, clouds and two mountain ranges."""
    return [layer("sky_night", 0, 1, 0), layer("world_tree", 1, 32, 0, repeat=False),
            layer("clouds", 1, 24, 22, drift=-4), layer("mountains_far", 1, 12, 18 + lower),
            layer("mountains_near", 1, 8, 32 + lower)]


class Map:
    def __init__(self, name, width, height=16, outdoor=False):
        self.name, self.w, self.h = name, width, height
        self.tiles = [0] * (width * height)
        self.collision = [0] * (width * height)
        self.backgrounds = outdoors() if outdoor else []
        self.doors = []
        self.npcs = []
        self.enemies = []
        self.tileset = "../../test/tilesets/field.json"
        self.safe = False                                 # a town or a house: weapons stay sheathed
        # Scenery: it changes only how a map looks (docs/CONTENT_FORMAT.md).
        self.props, self.lights, self.weather, self.emitters = [], [], [], []
        self.chests, self.secret_walls = [], []
        self.ambient = None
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

    def prop(self, image, x, floor, frames=1, ticks=8, front=False):
        """A picture standing on `floor`, centred on x (pixels)."""
        self.props.append({"image": "../assets/" + image + ".png", "x": x, "floor": floor, "frames": frames,
                           "ticks": ticks, "front": front})

    def light(self, x, y, radius, color, flicker=0, glow=0):
        self.lights.append({"x": x, "y": y, "radius": radius, "color": list(color), "flicker": flicker, "glow": glow})

    def enemy(self, kind, x, floor=FLOOR, lift=0):
        """x in pixels; ground enemies start just above `floor` and drop onto it, fliers sit `lift` higher."""
        self.enemies.append({"enemy": "../enemies/" + kind + ".json", "x": x,
                             "y": floor * TILE - (48 if kind == "boss" else 40) - lift})

    def save(self, file, spawn_column=3):
        layout = OUT.parent / "layouts" / (file + ".txt")
        if layout.exists() and not FROM_LAYOUT:
            print(f"skipped {file}: it is built from {layout.name}; use tools/content/build_layout.py")
            return
        doc = {"schema": "faxanadu.map", "version": 1, "name": self.name, "tileset": self.tileset,
               "width": self.w, "height": self.h, "tiles": self.tiles, "collision": self.collision,
               "backgrounds": self.backgrounds, "spawn": {"x": spawn_column * TILE, "y": (FLOOR - 2) * TILE},
               "doors": self.doors, "npcs": self.npcs, "enemies": self.enemies}
        for key in ("safe", "props", "ambient", "lights", "weather", "emitters", "chests", "secret_walls"):
            if getattr(self, key):
                doc[key] = getattr(self, key)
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
            plant = rng.choice((1, 1, 1, 2, 2, 3, 4, 5, 8, 9))
            m.fill(x, ground - 1, 1, 1, plant, collision=0)
            if plant == 5:                                       # glowing mushrooms light their patch
                m.light(x * TILE + 8, ground * TILE - 6, 38, (92, 196, 204), flicker=10, glow=44)
    m.tileset = "../tilesets/forest.json"


TORCH_LIGHT, CRYSTAL_LIGHT, FUNGUS_LIGHT = (255, 168, 92), (112, 200, 255), (186, 132, 255)
CAVE_BACKGROUNDS = [{"image": "../assets/" + name + ".png", "parallax_num": 1, "parallax_den": d,
                     "parallax_y_num": 1, "parallax_y_den": d, "repeat_x": True, "repeat_y": True, "y": 0}
                    for name, d in (("cave_back", 6), ("cave_mid", 3))]


def torch(m, x, floor_row):
    """A standing torch with its light and rising sparks. x in pixels."""
    floor = floor_row * TILE
    m.prop("torch", x, floor, frames=4, ticks=6)
    m.light(x, floor - 30, 92, TORCH_LIGHT, flicker=28, glow=56)
    m.emitters.append({"kind": "embers", "x": x, "y": floor - 34})


def dress_caves(m, floors, ladders):
    """Rock, roots and light for the caves (tools/art/build_caves.py). What is solid stays as built.

    `floors` lists the floor rows from the bottom up, `ladders` the (column, floor row it rises to).
    """
    rng = random.Random(11)
    bottom = floors[0]

    def solid(x, y):
        return m.collision[y * m.w + x] == 1

    def set_tile(x, y, tile):
        m.tiles[y * m.w + x] = tile

    for y in range(m.h):
        for x in range(m.w):
            if m.collision[y * m.w + x] == 3:
                tile = 1
            elif not solid(x, y):
                continue
            elif y == bottom or (y in floors and x in (0, m.w - 1)):
                tile = 24 + x % 8                               # floor on solid rock
            elif y > bottom:
                tile = 40 + (y - bottom - 1) % 4 * 8 + x % 8
            elif x == 0:
                tile = 20 + y % 2
            elif x == m.w - 1:
                tile = 22 + y % 2
            else:
                tile = 32 + x % 8                               # a floor with air under it
            set_tile(x, y, tile)
    # Rock hangs over the top floor, far enough up to be out of reach.
    top = floors[-1]
    for x in range(m.w):
        for y in range(top - 6):
            set_tile(x, y, 40 + y % 4 * 8 + x % 8)
        set_tile(x, top - 6, 72 + x % 8)
    holes = {x for x, _ in ladders}
    # Stalactites, roots and webs under the rock overhead; they are scenery only.
    for under in [top - 6] + floors[1:]:
        for x in range(1, m.w - 1):
            if x not in holes and rng.random() < 0.36:
                set_tile(x, under + 1, rng.choice((14, 14, 15, 15, 16, 16, 17, 17)))
        set_tile(1, under + 1, 18)
        set_tile(m.w - 2, under + 1, 19)
    for column, up in ladders:                                   # posts above each hole
        set_tile(column, up - 1, 2)
    # Stones, bones, crystals and mushrooms along the floors.
    door_columns = {door["x"] // TILE + i for door in m.doors for i in range(-1, 3)}
    glowing = {}
    for floor in floors:
        last = -9
        for x in range(2, m.w - 2):
            beside_ladder = any(abs(x - column) <= 1 for column, up in ladders if floor in (up, up + 8))
            if beside_ladder or (floor == bottom and x in door_columns):
                continue
            if x - last >= 7 and rng.random() < 0.3:             # something that glows, spaced out
                kind = rng.choice((5, 5, 11))
                set_tile(x, floor - 1, kind)
                glowing[(x, floor)] = kind
                last = x
            elif rng.random() < 0.34:
                set_tile(x, floor - 1, rng.choice((3, 3, 4, 4, 8, 8, 9, 10)))
    for (x, floor), kind in sorted(glowing.items()):
        color, radius = (CRYSTAL_LIGHT, 54) if kind == 5 else (FUNGUS_LIGHT, 44)
        m.light(x * TILE + 8, floor * TILE - 8, radius, color, flicker=6, glow=44)
    m.backgrounds = CAVE_BACKGROUNDS
    m.ambient = [138, 138, 184]
    m.weather = ["spores"]
    m.tileset = "../tilesets/caves.json"


LAMP_LIGHT, FOUL_LIGHT = (255, 184, 104), (96, 220, 130)
# Where each house front smokes and glows, written by tools/art/build_houses.py.
HOUSE_POINTS = json.loads((pathlib.Path(__file__).parent / "house_points.json").read_text(encoding="utf-8"))


def dress_house(town, file, column):
    """Chimney smoke, sparks and the light from windows and lanterns of the house standing at `column`."""
    points = HOUSE_POINTS[file]
    left, top = (column + 1) * TILE - points["width"] // 2, FLOOR * TILE - points["height"]
    for kind in ("smoke", "embers"):
        town.emitters += [{"kind": kind, "x": left + x, "y": top + y} for x, y in points[kind]]
    for x, y, radius, red, green, blue, glow in points["glows"]:
        town.light(left + x, top + y, radius, (red, green, blue), flicker=6, glow=glow)


# Each room's lamps, fires and windows, written by tools/art/build_interiors.py.
ROOM_POINTS = json.loads((pathlib.Path(__file__).parent / "room_points.json").read_text(encoding="utf-8"))
ROOM_AMBIENT = [150, 140, 170]                      # dim, so that every lamp and fire counts


def dress_room(room, file):
    """Burning hearths, sparks, steam, drifting dust and the light that fills the room."""
    points = ROOM_POINTS[file]
    for image, x, floor, frames, ticks in points["props"]:
        room.prop(image, x, floor, frames=frames, ticks=ticks)
    for x, y, radius, red, green, blue, flicker, glow in points["lights"]:
        room.light(x, y, radius, (red, green, blue), flicker=flicker, glow=glow)
    for kind in ("smoke", "embers"):
        room.emitters += [{"kind": kind, "x": x, "y": y} for x, y in points[kind]]
    room.ambient = list(ROOM_AMBIENT)
    room.weather = ["dust"]


# Where the gates and cave openings glow, written by tools/art/build_gates.py.
GATE_POINTS = json.loads((pathlib.Path(__file__).parent / "gate_points.json").read_text(encoding="utf-8"))


def dress_way(m, file, column, floor=FLOOR):
    """The lights of the gate or opening `file` at the doorway in `column`."""
    middle = column * TILE + TILE
    for x, y, radius, red, green, blue, flicker, glow in GATE_POINTS[file]:
        m.light(middle + x, floor * TILE + y, radius, (red, green, blue), flicker=flicker, glow=glow)
    if file == "cave_mouth":                                   # something watches from inside
        m.prop("eyes", middle + 5, floor * TILE - 31, frames=8, ticks=22)


def dress_town(m):
    """Paving, the village behind and the things in the street (tools/art/build_town.py).

    What is solid stays as built.
    """
    for y in range(m.h):
        for x in range(m.w):
            if m.collision[y * m.w + x] != 1:
                continue
            if y == FLOOR:
                tile = 16 + x % 16
            elif y > FLOOR:
                tile = 32 + x % 16
            else:                                               # a low wall closes each end of the street
                tile = 0 if y < 5 else 1 if y == 5 else 2 + (x > 0)
            m.tiles[y * m.w + x] = tile
    m.tileset = "../tilesets/town.json"
    # The town is 14 tiles tall, so the view shows the roofs; its mountains sit lower to match.
    m.backgrounds = outdoors(32) + [layer("town_far", 1, 5, 80), layer("town_near", 1, 2, 112)]
    floor = FLOOR * TILE
    m.prop("tower", 28, floor)
    m.light(29, floor - 101, 34, LAMP_LIGHT, flicker=8, glow=40)
    m.light(29, floor - 53, 34, LAMP_LIGHT, flicker=8, glow=40)
    # Everything stands in the gaps between the houses.
    for name, x in (("flowers", 250), ("barrels", 478), ("crates", 898), ("bush", 1150), ("bench", 1606),
                    ("board", 1814), ("cart", 2038), ("signpost", 2078)):
        m.prop(name, x, floor)
    for x in (266, 500, 925, 1382, 1842):
        m.prop("lamp", x, floor, frames=4, ticks=7)
        m.light(x, floor - 49, 104, LAMP_LIGHT, flicker=10, glow=96)
        m.light(x, floor - 2, 52, LAMP_LIGHT, flicker=10, glow=44)      # pooled on the paving
    m.prop("well", 710, floor, frames=4, ticks=14)             # the water that turned foul
    m.light(710, floor - 18, 72, FOUL_LIGHT, flicker=30, glow=72)
    m.weather = ["fireflies"]


# who -> title, first conversation, what they say afterwards
PEOPLE = {
    "storekeeper": ("Storekeeper", [
        "Welcome in! Mind the crates.",
        "The carts come half as often since the well turned foul, but I still have potions."],
        ["Have a look."]),
    "smith": ("Weapon Smith", [
        "That blade of yours has seen better days.",
        "I've steel on the rack, if you have the coin."],
        ["See anything you like?"]),
    "armorer": ("Armorer", [
        "Leather or plate, a good fit keeps you alive.",
        "Don't go into the roots without something between you and them."],
        ["Let's see what fits."]),
    "mage": ("Mage", [
        "You can feel it too, can't you? The tree is tired.",
        "Words of power are not given away. But they are sold."],
        ["Choose with care."]),
    "innkeeper": ("Innkeeper", [
        "A bed and a bowl of something hot, that's what you need.",
        "The rooms are being aired. Sit by the fire a while."],
        ["Rooms are nearly ready, dear."]),
    "barkeep": ("Barkeep", [
        "Ale's fine. It's the water I won't serve.",
        "Folk say something stirs under the root caves. Folk say a lot after the third mug."],
        ["Watch yourself out there, friend."]),
    "elder": ("Elder", [
        "So you've come. Our well has turned foul, and the sickness rises from below.",
        "Take the forest path to the root caves. Find what fouls the water.",
        "A guardian waits there. It keeps the key to the trunk, and we will need it."],
        ["The root caves lie past the forest. Go carefully."]),
    "priest": ("Priest", [
        "Peace under the boughs, traveller.",
        "Soon I will write your journey in the great book, so that it is never lost."],
        ["The book is not yet open. May the tree keep you."]),
    "herbalist": ("Herbalist", [
        "Sit, sit. You look like you've been walking since the tree was a sapling.",
        "I can mend you properly, for a small fee."],
        ["Let me look at you."]),
    "woman": ("Townswoman", [
        "I walk to the spring now. Half the morning, for two buckets."],
        ["The elder lives past the tavern, if you're looking."]),
    "man": ("Townsman", [
        "The forest gate is at the far end of the street. I wouldn't go through it, myself."],
        ["Still set on the forest? Rather you than me."]),
    "child": ("Young Lad", [
        "Is that a real sword? When I'm bigger I'll climb all the way to the crown!"],
        ["Did you find any monsters yet?"]),
}

# file, sign over the door in town, name of the interior
BUILDINGS = [
    ("general_store", "General Store", "General Store"),
    ("weapon_smith", "Weapons", "Weapon Smith"),
    ("armorer", "Armor", "Armorer"),
    ("magic_shop", "Magic", "Magic Shop"),
    ("inn", "Inn", "Inn"),
    ("tavern", "Tavern", "Tavern"),
    ("elder_house", "Elder", "Elder's House"),
    ("church", "Church", "Church"),
    ("healer", "Herbalist", "Herbalist's Cottage"),
]


def generate():
    """Rewrites town, forest, root caves and the interiors. Hand edits to those maps are lost."""
    OUT.mkdir(parents=True, exist_ok=True)
    town = Map("Root Town", 138, height=14, outdoor=True)
    town.safe = True
    for i, (file, sign, title) in enumerate(BUILDINGS):
        column = 8 + i * 14
        town.door(file, column, sign, file, "exit", facade=file)
        dress_house(town, file, column)
        # A furnished backdrop fills the room; 14 tiles tall, so it sits 8 pixels above the view.
        room = Map(title, 24, height=14)
        room.safe = True
        room.backgrounds = [{"image": "../assets/room_" + file + ".png", "parallax_num": 1, "parallax_den": 1,
                             "repeat_x": False, "y": -8}]
        room.door("exit", 3, "Out", "town", file, facade="room_exit")
        room.tiles = [0] * len(room.tiles)      # walls and floor are in the picture; collision stays
        keeper = {"general_store": "storekeeper", "weapon_smith": "smith", "armorer": "armorer", "magic_shop": "mage",
                  "inn": "innkeeper", "tavern": "barkeep", "elder_house": "elder", "church": "priest",
                  "healer": "herbalist"}[file]
        room.person(keeper, 16)
        dress_room(room, file)
        room.save(file, spawn_column=6)
    # Out in the street, between houses.
    for who, column in (("woman", 15), ("child", 71), ("man", 127)):
        town.person(who, column)
    town.door("forest_gate", 133, "Forest", "forest", "town_gate", facade="gate_to_forest")
    town.door("wayhall", 113, "Wayhall", "realm_hub", "exit", facade="cave_exit")   # the test hub (tools/content/make_hub.py)
    dress_town(town)
    dress_way(town, "gate_to_forest", 133)
    dress_way(town, "cave_exit", 113)
    town.save("town")

    forest = Map("Forest Path", 128, outdoor=True)
    # Its own woods stand in front of the mountains.
    # Moonlight falls between the trunks, mist lies over the path and ferns pass in front of it.
    forest.backgrounds = outdoors() + [layer("forest_far", 1, 5, 70), layer("forest_mist", 1, 3, 100, drift=3, add=True),
                                       layer("forest_beams", 1, 4, 0, add=True), layer("forest_near", 1, 2, -2),
                                       layer("forest_mist", 3, 4, 112, drift=-5, add=True),
                                       layer("forest_front", 5, 4, 162, front=True)]
    forest.weather = ["fireflies", "leaves"]
    forest.door("town_gate", 3, "Town", "town", "forest_gate", facade="gate_to_town")
    for x in (24, 50, 78):
        forest.fill(x, 9, 6, 1, LEDGE, collision=2)
    forest.fill(64, 10, 3, 2, EARTH)
    forest.door("cave_mouth", 122, "Caves", "root_caves", "entrance", facade="cave_mouth")
    for kind, x, lift in (("grunt", 400, 0), ("bat", 680, 30), ("grunt", 900, 0), ("brute", 1200, 0),
                          ("bat", 1420, 30), ("grunt", 1680, 0)):
        forest.enemy(kind, x, lift=lift)
    dress_forest(forest)
    dress_way(forest, "gate_to_town", 3)
    dress_way(forest, "cave_mouth", 122)
    forest.save("forest", spawn_column=7)

    # The caves climb: three floors joined by ladders.
    caves = Map("Root Caves", 48, height=32)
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
    caves.door("entrance", 3, "Forest", "forest", "cave_mouth", floor=floor, facade="cave_exit")
    dress_caves(caves, [floor, 20, 12], [(38, 20), (8, 12)])
    dress_way(caves, "cave_exit", 3, floor=floor)
    # Torches mark the way up and frame the guardian's hall.
    for x, level in ((140, floor), (584, floor), (632, floor), (168, 20), (584, 20), (168, 12), (520, 12), (736, 12)):
        torch(caves, x, level)
    # Water drips from the rock overhead: (x, row of the rock, floor row below).
    for x, under, below in ((232, 20, 28), (456, 20, 28), (296, 12, 20), (488, 12, 20), (232, 6, 12), (680, 6, 12)):
        caves.emitters.append({"kind": "drip", "x": x, "y": (under + 1) * TILE, "length": (below - under - 1) * TILE})
    for kind, x, level, lift in (("grunt", 360, floor, 0), ("bat", 520, floor, 30), ("brute", 330, 20, 0),
                                 ("bat", 180, 20, 30), ("grunt", 520, 20, 0), ("boss", 620, 12, 0)):
        caves.enemy(kind, x, floor=level, lift=lift)
    caves.save("root_caves", spawn_column=7)
    doc = json.loads((OUT / "root_caves.json").read_text(encoding="utf-8"))
    doc["spawn"] = {"x": 7 * TILE, "y": (floor - 2) * TILE}
    (OUT / "root_caves.json").write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
    print(len(list(OUT.glob("*.json"))), "maps")



if __name__ == "__main__":
    generate()
