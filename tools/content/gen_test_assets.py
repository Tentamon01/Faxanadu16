"""Generates the test content data: tileset, hero sheet file, player tuning and map.

Original procedural art written for this project. No third-party artwork is used.
Run from the repository root:  python tools/content/gen_test_assets.py

Outputs (all under content/test/):
  player/tuning.json (all images come from tools/art/aseprite)
  tilesets/field.json, spritesheets/hero.json, maps/test_field.json
"""

import json
import os


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "content", "test")

def write_json(relative_path, data):
    path = os.path.join(OUT, relative_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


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
            {"image": "../assets/mountains.png", "parallax_num": 1, "parallax_den": 8,
             "repeat_x": True, "y": 40},
            {"image": "../assets/forest.png", "parallax_num": 1, "parallax_den": 5,
             "repeat_x": True, "y": 88},
            {"image": "../assets/hills.png", "parallax_num": 1, "parallax_den": 3,
             "repeat_x": True, "y": 24},
        ],
        "spawn": {"x": 32, "y": 160},
    })


def build_hero_sheet():
    write_json("spritesheets/hero.json", {
        "schema": "faxanadu.spritesheet",
        "version": 1,
        "image": "../assets/hero.png",
        "cell": [32, 32],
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
            "attack": {"loop": False, "frames": [{"cell": 11, "ticks": 16}]},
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
    build_hero_sheet()
    build_player_tuning()
    build_field()
    print("generated test content in", os.path.relpath(OUT, ROOT))
