"""Writes the five sample dungeon layouts (content/world/layouts/dungeons/*.txt), one per biome.

    python tools/content/make_dungeons.py
    python tools/content/build_layout.py content/world/layouts/dungeons/dungeon_crown.txt --out content/world/dungeons

A dungeon is a stack of levels, each one screen tall and one to four screens long, laid out as a stepped footprint
(solid rock fills what is not a level; see docs/DUNGEON_DESIGN.md). A level has a two-row floor (row 12 of its
screen is the surface) and open air above it. Ladders cut through a floor to join the level below; the far end of
the top level holds the boss and a chest. Each screen of a level gets one of several thin-walled set pieces:

    shelf      a one-tile shelf at floor-4 beside a two-high block, so it is a hop and a hop
    hanger     a one-tile wall hanging from the ceiling to weave under
    steps      stairs up and down, one then two high
    drop       a gap in the floor to the level below, with blocks either side
    loft       a long shelf up a short ladder
    columns    thin pillars hanging from the ceiling (scenery with weight)

Nothing here needs more than one jump (two tiles up, three across). The layouts are plain text: edit them freely,
this script only starts them.
"""
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parents[2]
SW, SH = 24, 14                      # a screen in tiles

# levels from the bottom up: (first screen, last screen) of each, in a footprint four screens wide
DUNGEONS = {
    "roots": dict(name="Root Barrow", seed=11, levels=[(0, 3), (1, 3), (2, 3)], boss="thorn_stag",
                  ground=["rootling", "moss_beetle", "tusk_boar", "grunt"], air=["bat", "lantern_wisp"],
                  loot=("red_potion", 120)),
    "lower_trunk": dict(name="Sunken Galleries", seed=12, levels=[(0, 2), (0, 3), (1, 2)], boss="bog_wyrm",
                        ground=["bog_slug", "bog_toad", "bogman", "bog_slug"], air=["marsh_eye"],
                        loot=("blue_potion", 180)),
    "branches": dict(name="Windwatch Keep", seed=13, levels=[(0, 3), (3, 3), (1, 3), (0, 2)], boss="talon_roc",
                     ground=["bark_knight", "seed_spitter", "gale_wolf", "bark_knight"], air=["ember_kite"],
                     loot=("red_potion", 220)),
    "high_boughs": dict(name="Frost Hall", seed=14, levels=[(0, 1), (0, 3), (2, 3), (1, 3)], boss="rime_troll",
                        ground=["frost_slug", "rime_wolf", "frost_slug"], air=["frost_owl", "ice_eye"],
                        loot=("blue_potion", 260)),
    "crown": dict(name="Gilded Vault", seed=15, levels=[(0, 3), (0, 2), (1, 3), (1, 2)], boss="gilded_wyvern",
                  ground=["vault_sentinel", "vault_mimic", "vault_sentinel"], air=["gilded_gargoyle", "watcher_eye"],
                  loot=("red_potion", 400)),
}


def make(biome, spec):
    rng = random.Random(spec["seed"])
    levels = spec["levels"]
    count = len(levels)
    W, H = 4 * SW, count * SH
    g = [["#"] * W for _ in range(H)]

    def fill(x0, x1, y0, y1, ch="#"):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if 0 <= x < W and 0 <= y < H:
                    g[y][x] = ch

    def top_of(k):                      # screen row of level k, counting from the top of the map
        return count - 1 - k

    def surface(k):
        return top_of(k) * SH + 12

    clear = {k: set() for k in range(count)}
    for k, (a, b) in enumerate(levels):
        base = top_of(k) * SH
        fill(a * SW + 1, (b + 1) * SW - 2, base + 2, base + 11, ".")     # the open air of the level
    # ladders from each level up to the next, in the overlap of their ranges
    ladders = {}
    for k in range(count - 1):
        lo = max(levels[k][0], levels[k + 1][0])
        hi = min(levels[k][1], levels[k + 1][1])
        screen = lo if k % 2 == 0 else hi
        col = screen * SW + (3 if k % 2 == 0 else SW - 4)
        if screen == levels[k + 1][0] and col < levels[k + 1][0] * SW + 3:
            col = levels[k + 1][0] * SW + 3
        ladders[k] = col
        top = surface(k + 1)
        fill(col, col, top, surface(k) - 1, "H")
        for j in (k, k + 1):
            clear[j].update(range(col - 2, col + 3))
    boxes = []
    objects = []
    door_col = levels[0][0] * SW + 3
    objects.append(f"door entrance {door_col} {surface(0)} ../maps/realm_hub d_{biome} Out cave_exit")
    for k, (a, b) in enumerate(levels):
        s = surface(k)
        for screen in range(a, b + 1):
            if k == count - 1 and screen == b:
                continue                  # the boss room stays open
            for half in (2, 12):          # two set pieces per screen, ten tiles wide each
                h0 = screen * SW + half
                piece = rng.choice(("shelf", "hanger", "steps", "drop", "loft", "columns", "shelf", "steps", "hanger"))
                if piece == "drop" and (k == 0 or not (levels[k - 1][0] <= screen <= levels[k - 1][1])):
                    piece = "steps"
                if any(c in clear[k] for c in range(h0 - 1, h0 + 11)):
                    continue
                if piece == "shelf":
                    fill(h0 + 1, h0 + 2, s - 2, s - 1)
                    fill(h0 + 4, h0 + 9, s - 4, s - 4)
                elif piece == "hanger":
                    fill(h0 + 5, h0 + 5, s - 10, s - 6)
                elif piece == "steps":
                    fill(h0 + 1, h0 + 3, s - 1, s - 1)
                    fill(h0 + 4, h0 + 6, s - 2, s - 1)
                    fill(h0 + 7, h0 + 9, s - 1, s - 1)
                elif piece == "drop":
                    fill(h0 + 3, h0 + 6, s, s + 1, ".")
                    fill(h0 + 1, h0 + 2, s - 1, s - 1)
                    fill(h0 + 7, h0 + 8, s - 1, s - 1)
                    clear[k].update(range(h0 + 1, h0 + 9))
                elif piece == "loft":
                    fill(h0, h0 + 9, s - 5, s - 5)
                    fill(h0 + 1, h0 + 1, s - 5, s - 1, "H")
                    boxes.append((k, h0 + 9, s - 5))
                elif piece == "columns":
                    for c in (h0 + 2, h0 + 5, h0 + 8):
                        fill(c, c, s - 10, s - 7)
    # objects: torches, enemies, loot
    for k, (a, b) in enumerate(levels):
        s = surface(k)
        for screen in range(a, b + 1):
            x0 = screen * SW
            torch_col = x0 + 20 if screen % 2 else x0 + 3
            if g[s][torch_col] == "#" and g[s - 1][torch_col] == "." and torch_col not in clear[k]:
                objects.append(f"torch {torch_col} {s}")
            if k == count - 1 and screen == b:
                continue
            picks = [c for c in range(x0 + 8, x0 + 16) if g[s][c] == "#" and g[s - 1][c] == "." and g[s - 2][c] == "."]
            rng.shuffle(picks)
            for col in picks[:2]:
                if rng.random() < 0.3:
                    objects.append(f"enemy {rng.choice(spec['air'])} {col} {s} 40")
                else:
                    objects.append(f"enemy {rng.choice(spec['ground'])} {col} {s}")
    last = levels[-1]
    s = surface(count - 1)
    near_ladder = ladders.get(count - 2, -99)
    chest_col = last[1] * SW + (16 if abs(last[1] * SW + 20 - near_ladder) < 4 else 20)
    boss_col = last[1] * SW + (11 if chest_col % SW == 16 else 13)
    objects.append(f"enemy {spec['boss']} {boss_col} {s}")
    objects.append(f"chest vault {chest_col} {s} item {spec['loot'][0]} gold {spec['loot'][1]}")
    for k, col, row in boxes[:1]:        # one optional chest at the end of a loft
        if g[row][col] == "#" and g[row - 1][col] == ".":
            objects.append(f"chest loft{k} {col} {row} gold {60 + 30 * k}")
    text = "\n".join("".join(r) for r in g)
    head = (f"# {spec['name']}: a sample dungeon of the {biome.replace('_', ' ')} biome (see docs/DUNGEON_DESIGN.md).\n"
            f"name = {spec['name']}\nfile = dungeon_{biome}\ntheme = dungeon\nbiome = {biome}\n"
            f"spawn = {door_col + 3} {surface(0)}\n\n[grid]\n")
    return head + text + "\n\n[objects]\n" + "\n".join(objects) + "\n"


if __name__ == "__main__":
    folder = ROOT / "content" / "world" / "layouts" / "dungeons"
    folder.mkdir(parents=True, exist_ok=True)
    for biome, spec in DUNGEONS.items():
        (folder / f"dungeon_{biome}.txt").write_text(make(biome, spec), encoding="utf-8", newline="\n")
        print("wrote", f"dungeon_{biome}.txt")
