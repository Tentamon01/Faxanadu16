"""The five biomes of the world (docs/BIOMES.md): one table the art and layout tools both read.

`roots` is the original art; the others are recoloured from it by tools/art/build_biomes.py. Colours are
RGB ramps from dark to light for the four kinds of colour in the art: life (leaves, moss), earth (wood, soil),
stone and air (sky, water, distance).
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
        "ramps": {
            "life": [(8, 36, 38), (24, 84, 80), (64, 150, 126), (130, 210, 170)],
            "earth": [(30, 18, 16), (86, 54, 34), (150, 100, 56), (214, 160, 90)],
            "stone": [(20, 34, 42), (60, 88, 98), (120, 150, 150), (190, 214, 206)],
            "air": [(6, 22, 34), (18, 62, 78), (50, 120, 132), (120, 190, 184)],
        },
    },
    "branches": {
        "weather_dungeon": ["dust", "gusts"],
        "title": "Branches: wind, cliffs and bridges under a dusk sky",
        "weather_forest": ["gusts", "leaves"],
        "weather_caves": ["dust", "gusts"],
        "ambient_caves": [190, 150, 140],
        "torch": (255, 150, 80), "crystal": (255, 190, 130), "fungus": (255, 170, 140), "glow": (255, 190, 120),
        "ramps": {
            "life": [(36, 36, 16), (96, 96, 36), (160, 150, 70), (216, 200, 120)],
            "earth": [(50, 28, 24), (130, 70, 46), (214, 128, 76), (250, 196, 120)],
            "stone": [(50, 40, 48), (120, 100, 104), (190, 164, 150), (238, 214, 190)],
            "air": [(30, 20, 56), (110, 46, 84), (214, 104, 92), (255, 190, 130)],
        },
    },
    "high_boughs": {
        "weather_dungeon": ["snow"],
        "title": "High boughs: snow, frost and a haunted wood",
        "weather_forest": ["snow", "gusts"],
        "weather_caves": ["snow", "spores"],
        "ambient_caves": [150, 170, 220],
        "torch": (255, 200, 140), "crystal": (170, 220, 255), "fungus": (190, 200, 255), "glow": (170, 230, 255),
        "ramps": {
            "life": [(16, 44, 56), (56, 108, 114), (140, 190, 196), (214, 238, 240)],
            "earth": [(40, 44, 66), (96, 108, 140), (170, 184, 212), (230, 238, 250)],
            "stone": [(44, 58, 96), (110, 140, 184), (186, 210, 236), (240, 248, 255)],
            "air": [(8, 14, 38), (32, 60, 112), (96, 150, 206), (180, 220, 245)],
        },
    },
    "crown": {
        "weather_dungeon": ["motes", "dust"],
        "title": "Crown: the ancient settlement and the last stronghold, gold and violet",
        "weather_forest": ["motes", "gusts"],
        "weather_caves": ["motes", "dust"],
        "ambient_caves": [170, 140, 190],
        "torch": (255, 214, 120), "crystal": (240, 170, 255), "fungus": (255, 190, 220), "glow": (255, 224, 140),
        "ramps": {
            "life": [(22, 36, 40), (80, 110, 70), (170, 170, 80), (236, 212, 120)],
            "earth": [(46, 30, 48), (120, 86, 70), (210, 160, 80), (255, 226, 150)],
            "stone": [(30, 22, 56), (90, 70, 130), (170, 150, 204), (230, 216, 244)],
            "air": [(10, 4, 34), (56, 22, 92), (140, 66, 140), (236, 150, 170)],
        },
    },
}


# Background layers of the outdoor maps of the four upper biomes: (picture, parallax num, den, y, options).
# Roots keeps the forest layers in build_layout.py.
LAYERS = {
    "lower_trunk": [("lower_trunk_sky", 0, 1, 0, {}), ("lower_trunk_far", 1, 10, 0, {}),
                    ("lower_trunk_mist", 1, 3, 112, {"drift": 3, "add": True}),
                    ("lower_trunk_beams", 1, 6, 0, {"add": True}), ("lower_trunk_near", 1, 4, 0, {}),
                    ("lower_trunk_mist", 3, 4, 124, {"drift": -5, "add": True}),
                    ("lower_trunk_front", 5, 4, 162, {"front": True})],
    "branches": [("branches_sky", 0, 1, 0, {}), ("branches_clouds", 1, 24, 12, {"drift": -5}),
                 ("branches_far", 1, 12, 40, {}), ("branches_mist", 1, 3, 100, {"drift": 4, "add": True}),
                 ("branches_beams", 1, 6, 0, {"add": True}), ("branches_near", 1, 4, 0, {}),
                 ("branches_front", 5, 4, 162, {"front": True})],
    "high_boughs": [("high_boughs_sky", 0, 1, 0, {}), ("high_boughs_far", 1, 12, 60, {}),
                    ("high_boughs_beams", 1, 16, 0, {"add": True}),
                    ("high_boughs_mist", 1, 3, 100, {"drift": 3, "add": True}), ("high_boughs_near", 1, 4, 52, {}),
                    ("high_boughs_mist", 3, 4, 124, {"drift": -5, "add": True}),
                    ("high_boughs_front", 5, 4, 162, {"front": True})],
    "crown": [("crown_sky", 0, 1, 0, {}), ("crown_far", 1, 14, 54, {}),
              ("crown_mist", 1, 3, 108, {"drift": 3, "add": True}), ("crown_beams", 1, 8, 0, {"add": True}),
              ("crown_near", 1, 4, 0, {}), ("crown_mist", 3, 4, 124, {"drift": -5, "add": True}),
              ("crown_front", 5, 4, 162, {"front": True})],
}
