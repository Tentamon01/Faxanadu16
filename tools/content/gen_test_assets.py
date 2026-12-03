"""Generates the Milestone 2 test content: art, a tileset, a sprite sheet and a map.

Original procedural art written for this project. No third-party artwork is used.
Run from the repository root:  python tools/content/gen_test_assets.py
Requires Pillow (development-time only; the game does not depend on it).

Outputs (all under content/test/):
  assets/tiles.png, assets/hero.png, assets/sky.png, assets/hills.png
  tilesets/field.json, spritesheets/hero.json, maps/test_field.json
"""

import json
import math
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "content", "test")

T = (0, 0, 0, 0)  # transparent
OUTLINE = (20, 20, 30, 255)
GRASS1 = (60, 140, 60, 255)
GRASS2 = (90, 170, 70, 255)
DIRT = (120, 80, 40, 255)
DIRT_DARK = (90, 56, 28, 255)
STONE = (120, 120, 130, 255)
STONE_LIGHT = (160, 160, 170, 255)
STONE_DARK = (80, 80, 90, 255)
WATER1 = (40, 90, 190, 255)
WATER2 = (70, 130, 220, 255)
WATER_HI = (150, 200, 255, 255)
FLOWER = (220, 60, 80, 255)
WOOD = (150, 100, 50, 255)
LEAF = (40, 110, 60, 255)


def write_json(relative_path, data):
    path = os.path.join(OUT, relative_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def save_png(relative_path, image):
    path = os.path.join(OUT, relative_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.save(path, "PNG")


def make_tile(pattern_fn):
    """Builds one 16x16 tile from a function (x, y) -> RGBA."""
    tile = Image.new("RGBA", (16, 16), T)
    for y in range(16):
        for x in range(16):
            tile.putpixel((x, y), pattern_fn(x, y))
    return tile


def tile_grass(x, y):
    if y < 3:
        return GRASS2 if (x + y) % 5 in (0, 1) else GRASS1
    return DIRT if (x * 7 + y * 3) % 11 else DIRT_DARK


def tile_dirt(x, y):
    return DIRT_DARK if (x * 5 + y * 7) % 13 == 0 else DIRT


def tile_brick(x, y):
    row = y // 4
    offset = 0 if row % 2 == 0 else 4
    if y % 4 == 0 or (x + offset) % 8 == 0:
        return STONE_DARK
    return STONE_LIGHT if (x + y) % 9 == 0 else STONE


def tile_brick_dark(x, y):
    base = tile_brick(x, y)
    return STONE_DARK if base == STONE_LIGHT else base


def water_frame(phase):
    def fn(x, y):
        wave = (y + (x + phase * 4) // 4) % 4
        if wave == 0:
            return WATER_HI
        return WATER2 if wave in (1, 2) else WATER1
    return fn


def tile_flower(x, y):
    if 5 <= x <= 10 and 2 <= y <= 7 and (x - 7.5) ** 2 + (y - 4.5) ** 2 < 6:
        return FLOWER
    if 7 <= x <= 8 and y >= 7:
        return LEAF
    return GRASS1 if y < 3 else T


def tile_grass_platform(x, y):
    if y < 4:
        return GRASS2 if (x + y) % 4 == 0 else GRASS1
    if y < 6:
        return DIRT
    return T


def tile_wood(x, y):
    return WOOD if (y // 4) % 2 == 0 or x % 8 else OUTLINE


def tile_rock(x, y):
    dx, dy = x - 8, y - 9
    if dx * dx + dy * dy * 1.5 < 40:
        return STONE_LIGHT if dx + dy < 0 else STONE
    return T


def build_tiles():
    sheet = Image.new("RGBA", (128, 64), T)
    tiles = [
        None,                       # 0: empty
        make_tile(tile_grass),      # 1: grass with dirt
        make_tile(tile_dirt),       # 2: dirt
        make_tile(tile_brick),      # 3: stone brick
        make_tile(tile_brick_dark), # 4: stone brick, darker
        make_tile(water_frame(0)),  # 5: water frame 0
        make_tile(water_frame(1)),  # 6: water frame 1
        make_tile(water_frame(2)),  # 7: water frame 2
        make_tile(tile_flower),     # 8: flower
        make_tile(tile_wood),       # 9: wood
        make_tile(tile_rock),       # 10: rock
        make_tile(tile_grass_platform),  # 11: grass platform
    ]
    for index, tile in enumerate(tiles):
        if tile is None:
            continue
        col, row = index % 8, index // 8
        sheet.paste(tile, (col * 16, row * 16))
    save_png("assets/tiles.png", sheet)


HERO_POSES = [
    # (bob, left leg offset, right leg offset, arm top row, leg length, sword row)
    (0, 0, 0, 10, 4, 6),      # 0 idle
    (1, 0, 0, 10, 4, 6),      # 1 idle, breathing
    (0, -2, 2, 10, 4, 6),     # 2 walk
    (0, 0, 0, 10, 4, 6),      # 3 walk
    (0, 2, -2, 10, 4, 6),     # 4 walk
    (0, 0, 0, 10, 4, 6),      # 5 walk
    (0, -2, 2, 4, 2, 2),      # 6 jump: arms up, legs tucked
    (0, 2, -2, 10, 5, 6),     # 7 fall: legs apart
    (2, 0, 0, 12, 2, 8),      # 8 land: crouched
    (0, 0, 2, 4, 4, 2),       # 9 climb: arm up, one leg raised
    (0, 2, 0, 8, 4, 4),       # 10 climb: other arm up
]


def build_hero():
    cell = 24
    frames = len(HERO_POSES)
    sheet = Image.new("RGBA", (cell * frames, cell), T)
    skin = (240, 190, 150, 255)
    hair = (110, 60, 30, 255)
    tunic = (60, 110, 200, 255)
    tunic_dark = (40, 70, 140, 255)
    boots = (60, 40, 30, 255)
    sword = (200, 200, 220, 255)
    for index, (bob, left, right, arm_top, leg_len, sword_row) in enumerate(HERO_POSES):
        frame = Image.new("RGBA", (cell, cell), T)
        ox = index * cell
        pixels = {}

        def put(x, y, color):
            pixels[(x, y)] = color

        for y in range(4, 10):  # head
            for x in range(8, 16):
                if (x - 11.5) ** 2 + (y - 7) ** 2 <= 12:
                    put(x, y + bob, skin)
        for x in range(8, 16):  # hair cap
            put(x, 3 + bob, hair)
        for y in range(10, 16):  # tunic
            for x in range(7, 17):
                put(x, y + bob, tunic_dark if x in (7, 16) else tunic)
        leg_top = 16 + bob
        for y in range(leg_top, leg_top + leg_len):  # legs
            put(9 + left, y, tunic_dark)
            put(14 + right, y, tunic_dark)
        boot_top = leg_top + leg_len
        for y in range(boot_top, boot_top + 3):  # boots
            for x in (8 + left, 9 + left, 14 + right, 15 + right):
                put(x, y, boots)
        for y in range(arm_top, 18):  # sword arm
            put(17, y + bob if arm_top > 8 else y, skin)
        for y in range(sword_row, sword_row + 8):  # blade
            put(19, y, sword)
        for (x, y), color in pixels.items():
            if 0 <= x < cell and 0 <= y < cell:
                frame.putpixel((x, y), color)
        sheet.paste(frame, (ox, 0))
    save_png("assets/hero.png", sheet)


def build_sky():
    width, height = 256, 216  # covers the whole 384x216 view height at the top
    bands = [
        (38, 26, 64), (60, 34, 84), (92, 44, 100), (128, 56, 110),
        (168, 74, 112), (206, 100, 116), (236, 140, 120), (250, 186, 140),
    ]
    image = Image.new("RGBA", (width, height), T)
    band_height = height // len(bands)
    for index, color in enumerate(bands):
        for y in range(index * band_height, (index + 1) * band_height):
            for x in range(width):
                image.putpixel((x, y), color + (255,))
    save_png("assets/sky.png", image)


def build_hills():
    width, height = 256, 96
    image = Image.new("RGBA", (width, height), T)
    far = (50, 30, 80, 255)
    near = (30, 20, 56, 255)
    for x in range(width):
        ridge = 40 + 14 * math.sin(x * 2 * math.pi / 128) + 6 * math.sin(x * 2 * math.pi / 47)
        for y in range(height):
            if y >= ridge:
                image.putpixel((x, y), far if y < ridge + 18 else near)
    save_png("assets/hills.png", image)


def build_field():
    width, height = 96, 16
    tiles = [0] * (width * height)
    collision = [0] * (width * height)

    def set_tile(x, y, tile, col=0):
        tiles[y * width + x] = tile
        collision[y * width + x] = col

    # Solid ground with a pit (water in the bottom two rows, hazard) and a gap of air.
    for x in range(width):
        if 40 <= x < 48:
            set_tile(x, 12, 0)
            set_tile(x, 13, 0)
            set_tile(x, 14, 5, 4)
            set_tile(x, 15, 5, 4)
            continue
        set_tile(x, 12, 1, 1)
        for y in range(13, height):
            set_tile(x, y, 2, 1)

    # Decoration on the surface.
    for x in (4, 13, 27, 52, 70, 81):
        set_tile(x, 11, 8)
    for x in (30, 31, 33):
        set_tile(x, 11, 10)
    for x in (88, 89):
        set_tile(x, 11, 9)

    # Stone wall with a gap at the bottom.
    for y in range(7, 12):
        for x in (60, 61):
            set_tile(x, y, 3, 1)
    set_tile(60, 11, 4, 1)

    # One-way platform floating above the ground (reachable by a jump from the ground).
    for x in range(20, 26):
        set_tile(x, 10, 11, 2)

    # Solid rock block for tests of wall collision near the end.
    for y in range(9, 12):
        set_tile(78, y, 10, 1)

    # Ladder: a column of climbable cells above the ground (visual: wood tile).
    for y in range(4, 12):
        set_tile(84, y, 9, 3)

    write_json("tilesets/field.json", {
        "schema": "faxanadu.tileset",
        "version": 1,
        "image": "../assets/tiles.png",
        "tile_size": 16,
        "animations": [
            {"tile": 5, "frames": [5, 6, 7], "ticks_per_frame": 10}
        ],
    })

    write_json("maps/test_field.json", {
        "schema": "faxanadu.map",
        "version": 1,
        "tileset": "../tilesets/field.json",
        "width": width,
        "height": height,
        "tiles": tiles,
        "collision": collision,
        "backgrounds": [
            {"image": "../assets/sky.png", "parallax_num": 0, "parallax_den": 1,
             "repeat_x": True, "y": 0},
            {"image": "../assets/hills.png", "parallax_num": 1, "parallax_den": 3,
             "repeat_x": True, "y": 120},
        ],
        "spawn": {"x": 32, "y": 160},
    })


def build_hero_sheet():
    write_json("spritesheets/hero.json", {
        "schema": "faxanadu.spritesheet",
        "version": 1,
        "image": "../assets/hero.png",
        "cell": [24, 24],
        "animations": {
            "idle": {"loop": True, "frames": [
                {"cell": 0, "ticks": 30}, {"cell": 1, "ticks": 30}]},
            "walk": {"loop": True, "frames": [
                {"cell": 2, "ticks": 6}, {"cell": 3, "ticks": 6},
                {"cell": 4, "ticks": 6}, {"cell": 5, "ticks": 6}]},
            "jump": {"loop": False, "frames": [{"cell": 6, "ticks": 4}]},
            "fall": {"loop": False, "frames": [{"cell": 7, "ticks": 4}]},
            "land": {"loop": False, "frames": [{"cell": 8, "ticks": 4}]},
            "climb": {"loop": True, "frames": [
                {"cell": 9, "ticks": 10}, {"cell": 10, "ticks": 10}]},
        },
    })


def build_player_tuning():
    # Units: 1/16 pixel for distances and speeds; ticks are logic updates (60 per second).
    write_json("player/tuning.json", {
        "schema": "faxanadu.player_tuning",
        "version": 1,
        "box": {"offset_x": 6, "offset_y": 4, "width": 12, "height": 20},
        "run_speed": 32,
        "ground_accel": 8,
        "air_accel": 4,
        "ground_friction": 8,
        "gravity": 10,
        "max_fall_speed": 200,
        "jump_speed": 112,
        "jump_cut_speed": 40,
        "coyote_ticks": 6,
        "jump_buffer_ticks": 6,
        "climb_speed": 24,
        "drop_through_ticks": 10,
        "landing_ticks": 6,
    })


if __name__ == "__main__":
    build_tiles()
    build_hero()
    build_sky()
    build_hills()
    build_hero_sheet()
    build_player_tuning()
    build_field()
    print("generated test content in", os.path.relpath(OUT, ROOT))
