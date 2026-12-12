"""Writes the Wayhall (the test hub) and the Arena as layouts, then you build them with build_layout.py:

    python tools/content/make_hub.py
    python tools/content/build_layout.py content/world/layouts/realm_hub.txt
    python tools/content/build_layout.py content/world/layouts/arena.txt

The Wayhall is one long hall of doors: the five dungeons, the outdoor and cave rooms of the four upper
biomes, and the Arena. Root Town has a door to it. Every dungeon and biome room has a door back to the hall.
The Arena is a flat hall with every monster of the game, one section per biome, a mini-boss at the end of each.
Both are plain text once written: edit them freely. The Wayhall is a developer test hub, not part of the full game (no fast travel; see docs/STORY.md).
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "world" / "layouts"
SW, SH = 24, 14
FLOOR = 12


def hall(width):
    rows = ["#" * width, "#" * width] + ["#" + "." * (width - 2) + "#" for _ in range(10)]
    return rows + ["#" * width, "#" * width]


# door name in the hall, label, target map (relative to content/world/maps), target door
BIOMES = [("lower_trunk", "Trunk", "Galleries"), ("branches", "Branches", "Keep"),
          ("high_boughs", "Boughs", "Frost Hall"), ("crown", "Crown", "Vault")]


def write_hub():
    doors = [("exit", 3, "Town", "town", "wayhall"),
             ("d_roots", 12, "Barrow", "../dungeons/dungeon_roots", "entrance")]
    col = 20
    for key, outdoors, dungeon in BIOMES:
        doors += [(f"o_{key}", col, outdoors, f"../previews/{key}_forest", "exit"),
                  (f"c_{key}", col + 8, outdoors[:6] + " Caves", f"../previews/{key}_caves", "exit"),
                  (f"d_{key}", col + 16, dungeon, f"../dungeons/dungeon_{key}", "entrance")]
        col += 24
    doors.append(("arena", col, "Arena", "arena", "exit"))
    width = -(-(col + 12) // SW) * SW
    rows = [list(r) for r in hall(width)]
    objects = []
    for name, c, label, target, target_door in doors:
        objects.append(f"door {name} {c} {FLOOR} {target} {target_door} \"{label}\" cave_exit")
    for c in range(14, width - 4, 12):
        objects.append(f"torch {c} {FLOOR}")
    objects.append('npc man 8 12 none "Wayhall Keeper" '
                   '"This is the Wayhall: a hall of doors, for trying the lands that are still being built." '
                   '"Each door leads to a land or a dungeon. Every one has a door back here. The Rootwood is through the town gate." '
                   '"The Arena at the far end holds every monster, one section for each land."')
    text = "# The Wayhall: the test hub (tools/content/make_hub.py).\nname = Wayhall\nfile = realm_hub\ntheme = dungeon\nbiome = roots\n"
    text += f"spawn = 6 {FLOOR}\n\n[grid]\n" + "\n".join("".join(r) for r in rows) + "\n\n[objects]\n" + "\n".join(objects) + "\n"
    (OUT / "realm_hub.txt").write_text(text, encoding="utf-8")
    return width, len(doors)


# (ground, air, mini-boss) per section
SECTIONS = [
    (["grunt", "rootling", "moss_beetle", "tusk_boar", "brute", "cave_spider"], ["bat", "lantern_wisp", "glow_moth"], "thorn_stag"),
    (["bog_slug", "bog_toad", "bogman", "bog_slug"], ["marsh_eye"], "bog_wyrm"),
    (["bark_knight", "seed_spitter", "gale_wolf", "bark_knight"], ["ember_kite"], "talon_roc"),
    (["frost_slug", "rime_wolf", "frost_slug"], ["frost_owl", "ice_eye"], "rime_troll"),
    (["vault_sentinel", "vault_mimic", "vault_sentinel"], ["gilded_gargoyle", "watcher_eye"], "gilded_wyvern"),
]


def write_arena():
    width = 11 * SW
    rows = hall(width)
    objects = [f"door exit 3 {FLOOR} realm_hub arena Hall cave_exit"]
    for i, (ground, air, boss) in enumerate(SECTIONS):
        start = 24 + 48 * i
        objects.append(f"torch {start + 1} {FLOOR}")
        objects.append(f"torch {start + 24} {FLOOR}")
        for n, kind in enumerate(ground):
            objects.append(f"enemy {kind} {start + 8 + n * 5} {FLOOR}")
        for n, kind in enumerate(air):
            objects.append(f"enemy {kind} {start + 14 + n * 9} {FLOOR} 40")
        objects.append(f"enemy {boss} {start + 42} {FLOOR}")
    text = "# The Arena: every monster, one section per biome (tools/content/make_hub.py).\nname = Arena\nfile = arena\ntheme = dungeon\nbiome = roots\n"
    text += f"spawn = 6 {FLOOR}\n\n[grid]\n" + "\n".join(rows) + "\n\n[objects]\n" + "\n".join(objects) + "\n"
    (OUT / "arena.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    print("hub:", write_hub())
    write_arena()
