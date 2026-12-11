"""The five biomes of the world (docs/BIOMES.md): one table the art and layout tools both read.

`roots` is the original art. Each of the others has art of its own, drawn by tools/art/build_biome_tiles.py,
build_biome_scenery.py, build_biome_caves.py and build_dungeon_halls.py. This table holds what the layout tool
needs: weather, ambient light, the colours of lights, and the background layers (LAYERS).
"""

BIOMES = {
    "roots": {
        "weather_dungeon": ["dust"],
        "title": "Roots",
        "weather_forest": ["fireflies", "leaves"],
        "weather_caves": ["spores"],
        "ambient_caves": [138, 138, 184],
        "torch": (255, 168, 92), "crystal": (112, 200, 255), "fungus": (186, 132, 255), "glow": (92, 196, 204),
    },
    "lower_trunk": {
        "weather_dungeon": ["rain", "spores"],
        "title": "Lower trunk: flooded galleries inside the great trunk",
        "weather_forest": ["motes", "rain"],
        "weather_caves": ["rain", "spores"],
        "ambient_caves": [120, 150, 160],
        "torch": (255, 190, 100), "crystal": (110, 230, 210), "fungus": (120, 220, 170), "glow": (110, 230, 200),
    },
    "branches": {
        "weather_dungeon": ["dust", "gusts"],
        "title": "Branches: wind, cliffs and bridges under a dusk sky",
        "weather_forest": ["gusts", "leaves"],
        "weather_caves": ["dust", "gusts"],
        "ambient_caves": [190, 150, 140],
        "torch": (255, 150, 80), "crystal": (255, 190, 130), "fungus": (255, 170, 140), "glow": (255, 190, 120),
    },
    "high_boughs": {
        "weather_dungeon": ["snow"],
        "title": "High boughs: snow, frost and a haunted wood",
        "weather_forest": ["snow", "gusts"],
        "weather_caves": ["snow", "spores"],
        "ambient_caves": [150, 170, 220],
        "torch": (255, 200, 140), "crystal": (170, 220, 255), "fungus": (190, 200, 255), "glow": (170, 230, 255),
    },
    "crown": {
        "weather_dungeon": ["motes", "dust"],
        "title": "Crown: the ancient settlement and the last stronghold, gold and violet",
        "weather_forest": ["motes", "gusts"],
        "weather_caves": ["motes", "dust"],
        "ambient_caves": [170, 140, 190],
        "torch": (255, 214, 120), "crystal": (240, 170, 255), "fungus": (255, 190, 220), "glow": (255, 224, 140),
    },
}


# Background layers of the outdoor maps of the four upper biomes: (picture, parallax num, den, y, options).
# Roots keeps the forest layers in build_layout.py.
LAYERS = {
    "lower_trunk": [("lower_trunk_sky", 0, 1, 0, {}), ("lower_trunk_far", 1, 10, 20, {}),
                    ("lower_trunk_village", 1, 4, 34, {}),
                    ("lower_trunk_mist", 1, 3, 100, {"drift": 3, "add": True}),
                    ("lower_trunk_beams", 1, 4, 0, {"add": True}), ("lower_trunk_near", 1, 2, -2, {}),
                    ("lower_trunk_mist", 3, 4, 112, {"drift": -5, "add": True}),
                    ("lower_trunk_front", 5, 4, 162, {"front": True})],
    "branches": [("branches_sky", 0, 1, 0, {}), ("branches_clouds", 1, 24, 14, {"drift": -4}),
                 ("branches_far", 1, 12, 30, {}), ("branches_cloudsea", 1, 8, 150, {}),
                 ("branches_mist", 1, 3, 100, {"drift": 4, "add": True}),
                 ("branches_beams", 1, 4, 0, {"add": True}), ("branches_near", 1, 2, -2, {}),
                 ("branches_mist", 3, 4, 112, {"drift": -5, "add": True}),
                 ("branches_front", 5, 4, 162, {"front": True})],
    "high_boughs": [("high_boughs_sky", 0, 1, 0, {}), ("high_boughs_mountains_far", 1, 12, 18, {}),
                    ("high_boughs_mountains_near", 1, 8, 32, {}), ("high_boughs_far", 1, 5, 70, {}),
                    ("high_boughs_mist", 1, 3, 100, {"drift": 3, "add": True}),
                    ("high_boughs_beams", 1, 16, 0, {"add": True}), ("high_boughs_near", 1, 2, -2, {}),
                    ("high_boughs_mist", 3, 4, 112, {"drift": -5, "add": True}),
                    ("high_boughs_front", 5, 4, 162, {"front": True})],
    "crown": [("crown_sky", 0, 1, 0, {}), ("crown_clouds", 1, 24, 22, {"drift": -4}),
              ("crown_far", 1, 12, 40, {}), ("crown_mist", 1, 3, 100, {"drift": 3, "add": True}),
              ("crown_beams", 1, 4, 0, {"add": True}), ("crown_near", 1, 2, -2, {}),
              ("crown_mist", 3, 4, 112, {"drift": -5, "add": True}),
              ("crown_front", 5, 4, 162, {"front": True})],
}
