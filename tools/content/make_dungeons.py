"""Writes the five sample dungeon layouts (content/world/layouts/dungeons/*.txt), one per biome.

    python tools/content/make_dungeons.py
    python tools/content/build_layout.py content/world/layouts/dungeons/dungeon_crown.txt --out content/world/dungeons

Each dungeon is 3 x 3 screens: three long corridors stacked as levels, wound together the way the old castles are
(see docs/DUNGEON_DESIGN.md): climb a ladder at one end, walk the length of the level past hanging walls, raised
blocks and shelves, find the next ladder at the far end, and drop through gaps to shortcut back down. The top
level ends at the boss and a chest. The layouts are plain text: edit them freely, this script only starts them.
"""
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parents[2]
W, H = 72, 42
SURFACES = (40, 26, 12)          # floor rows of the bottom, middle and top level

DUNGEONS = {
    "roots": dict(name="Root Barrow", seed=1, boss="thorn_stag", ground=["rootling", "moss_beetle", "tusk_boar", "grunt"],
                  air=["bat", "lantern_wisp"], loot=("red_potion", 120)),
    "lower_trunk": dict(name="Sunken Galleries", seed=2, boss="moss_golem",
                        ground=["moss_beetle", "bramble_hopper", "rootling", "spore_pod"], air=["glow_moth", "bat"],
                        loot=("blue_potion", 180)),
    "branches": dict(name="Windwatch Keep", seed=3, boss="boss", ground=["tusk_boar", "grunt", "brute", "bramble_hopper"],
                     air=["bat", "lantern_wisp"], loot=("red_potion", 220)),
    "high_boughs": dict(name="Frost Hall", seed=4, boss="shale_tortoise",
                        ground=["moss_beetle", "tusk_boar", "brute", "grunt"], air=["bat", "glow_moth"],
                        loot=("blue_potion", 260)),
    "crown": dict(name="Gilded Vault", seed=5, boss="bramble_queen", ground=["brute", "grunt", "tusk_boar", "spore_pod"],
                  air=["lantern_wisp", "bat"], loot=("red_potion", 400)),
}


def make(biome, spec):
    rng = random.Random(spec["seed"])
    g = [["."] * W for _ in range(H)]

    def fill(x0, x1, y0, y1, ch="#"):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                g[y][x] = ch

    fill(0, W - 1, 0, 1)                         # ceiling
    fill(0, 0, 0, H - 1)
    fill(W - 1, W - 1, 0, H - 1)
    for s in SURFACES:
        fill(0, W - 1, s, s + 1)                 # a floor slab under each level
    # ladders: bottom -> middle at the east end, middle -> top at the west end; drop gaps in the other places
    ladder_ab, ladder_bc = W - 7, 6
    gap_b, gap_c = 40, 30
    for col, top in ((ladder_ab, SURFACES[1]), (ladder_bc, SURFACES[2])):
        for y in range(top, top + 14):
            g[y][col] = "H"
    below = SURFACES[1] - SURFACES[2]
    fill(gap_b, gap_b + 3, SURFACES[1], SURFACES[1] + 1, ".")
    fill(gap_c, gap_c + 3, SURFACES[2], SURFACES[2] + 1, ".")
    keep_clear = {ladder_ab, ladder_bc} | set(range(gap_b - 2, gap_b + 6)) | set(range(gap_c - 2, gap_c + 6))
    spots = {}
    for level, s in enumerate(SURFACES):
        free = []
        x = 9
        while x < W - 10:
            kind = rng.choice(("riser", "hanger", "shelf", "plain", "riser"))
            width = rng.randint(3, 6)
            span = range(x - 1, x + width + 1)
            if kind != "plain" and not (set(span) & keep_clear) and not (level == 2 and x > 52):
                if kind == "riser":                   # a raised block to jump onto: two high at most
                    fill(x, x + width - 1, s - 2, s - 1)
                    if rng.random() < 0.5:            # with a shelf above it, a short hop away
                        fill(x + width + 1, x + width + 6, s - 4, s - 4, "=")
                elif kind == "hanger":                # a wall hanging from the ceiling, low enough to weave under
                    top = s - 12
                    fill(x, x + 1, top, top + 5)
                else:                                 # a shelf along the wall, reached from a riser beside it
                    fill(x, x + 1, s - 2, s - 1)
                    fill(x + 3, x + 3 + width + 2, s - 4, s - 4, "=")
                x += width + rng.randint(5, 9)
            else:
                free.append(x)
                x += rng.randint(4, 7)
        spots[level] = free
    objects = ["door entrance 3 40 town forest_gate Out cave_exit"]
    for level, s in enumerate(SURFACES):
        for col in (5, 24, 48, 66):
            if g[s][col] == "#" and g[s - 1][col] == "." and col not in keep_clear:
                objects.append(f"torch {col} {s}")
    for level, s in enumerate(SURFACES):
        for screen in range(3):
            lo = screen * 24 + 9
            picks = [c for c in range(lo, lo + 6) if g[s][c] == "#" and g[s - 1][c] == "." and g[s - 2][c] == "."]
            rng.shuffle(picks)
            if level == 2 and screen == 2:
                continue                              # the boss room has just the boss
            for col in picks[: 1 if level == 0 and screen == 0 else 2]:
                if rng.random() < 0.3:
                    objects.append(f"enemy {rng.choice(spec['air'])} {col} {s} 40")
                else:
                    objects.append(f"enemy {rng.choice(spec['ground'])} {col} {s}")
    objects.append(f"enemy {spec['boss']} 60 {SURFACES[2]}")
    objects.append(f"chest vault 68 {SURFACES[2]} item {spec['loot'][0]} gold {spec['loot'][1]}")
    # one hidden stash: a secret wall in the bottom level's rock
    fill(30, 33, 41, 41)
    text = "\n".join("".join(r) for r in g)
    head = (f"# {spec['name']}: a sample dungeon of the {biome.replace('_', ' ')} biome (see docs/DUNGEON_DESIGN.md).\n"
            f"name = {spec['name']}\nfile = dungeon_{biome}\ntheme = dungeon\nbiome = {biome}\nspawn = 6 40\n\n[grid]\n")
    return head + text + "\n\n[objects]\n" + "\n".join(objects) + "\n"


if __name__ == "__main__":
    folder = ROOT / "content" / "world" / "layouts" / "dungeons"
    folder.mkdir(parents=True, exist_ok=True)
    for biome, spec in DUNGEONS.items():
        (folder / f"dungeon_{biome}.txt").write_text(make(biome, spec), encoding="utf-8", newline="\n")
        print("wrote", f"dungeon_{biome}.txt")
