"""The enemies of the forest and the root caves.

    python tools/art/build_enemies.py

For grunt, bat, brute and boss writes content/world/assets/enemy_<name>.png (one row of cells, at
most 15 colours) and content/world/spritesheets/<name>.json with the clips move, windup, attack and
hurt. All sprites face right and stand on the bottom of their cell. All art is original.
"""
import json
import math

from figure import Figure
from pixels import ROOT, Canvas

INK = (14, 10, 22)


# ---- Thorn goblin (32 x 32) ----------------------------------------------------------------

GRUNT = {"o": INK, "a": (30, 66, 50), "b": (62, 118, 62), "c": (128, 176, 80), "d": (52, 30, 34),
         "e": (96, 60, 44), "f": (146, 100, 60), "l": (92, 96, 120), "m": (214, 222, 236), "y": (255, 214, 64),
         "p": (176, 54, 62)}
G_SKIN, G_HIDE = ("a", "b", "c"), ("d", "e", "f")


def grunt(pose):
    f = Figure(32, 32)
    bob, lean, step = pose.get("bob", 0), pose.get("lean", 0), pose.get("step", 0)
    hip_x, hip_y = 14 + lean * 0.4, 23 + bob
    # Back leg and arm.
    f.paint(f.limb(hip_x - 2, hip_y, 11 - step * 3, 29, 2.0, 1.5), ("a", "a", "b"))
    f.paint(f.poly([(8 - step * 3, 28), (13 - step * 3, 28), (14 - step * 3, 31), (8 - step * 3, 31)]),
            ("a", "a", "b"))
    back_hand = pose.get("back", (8, 22))
    f.paint(f.limb(12 + lean, 18 + bob, back_hand[0] + lean * 0.5, back_hand[1] + bob, 1.8, 1.4), ("a", "a", "b"))
    # Front leg.
    f.paint(f.limb(hip_x + 3, hip_y, 18 + step * 3, 29, 2.2, 1.7), G_SKIN)
    f.paint(f.poly([(16 + step * 3, 28), (22 + step * 3, 28), (23 + step * 3, 31), (16 + step * 3, 31)]), G_SKIN)
    # Body and rag.
    f.paint(f.ellipse(15 + lean * 0.7, 20 + bob, 5.6, 5.4), G_SKIN, depth=2)
    f.paint(f.poly([(10 + lean * 0.4, 21 + bob), (20 + lean * 0.4, 21 + bob), (21, 27 + bob), (17, 25 + bob),
                    (15, 28 + bob), (12, 25 + bob), (9, 27 + bob)]), G_HIDE)
    f.line((10 + lean, 17 + bob), (20 + lean * 0.5, 22 + bob), "d")
    def head():
        # Head: a heavy brow, long ears, a tuft of leaves.
        hx, hy = 18 + lean + pose.get("head", 0), 12 + bob + pose.get("duck", 0)
        f.paint(f.poly([(hx - 4, hy - 2), (hx - 13, hy - 7), (hx - 10, hy - 1), (hx - 5, hy + 3)]), G_SKIN)
        f.line((hx - 10, hy - 5), (hx - 6, hy), "a")
        f.paint(f.ellipse(hx, hy, 6.4, 5.6), G_SKIN)
        f.paint(f.poly([(hx + 3, hy - 1), (hx + 9, hy + 2), (hx + 4, hy + 3)]), G_SKIN)      # nose
        for lx, ly in ((hx - 3, hy - 6), (hx, hy - 8), (hx + 3, hy - 6)):
            f.paint(f.ellipse(lx, ly, 2.2, 1.8), ("a", "b", "c"))
        f.line((hx - 3, hy - 4), (hx - 4, hy - 8), "e")
        f.line((hx + 1, hy - 4), (hx + 2, hy - 9), "e")
        f.line((hx - 1, hy - 2), (hx + 5, hy - 2), "a")
        if pose.get("hurt"):
            f.line((hx, hy - 1), (hx + 2, hy), "o")
            f.line((hx + 4, hy - 1), (hx + 3, hy), "o")
        else:
            for ex in (hx, hx + 4):
                f.set(ex, hy - 1, "y")
                f.set(ex + 1, hy - 1, "o" if ex == hx else "y")
        if pose.get("roar"):
            f.fill(f.poly([(hx - 1, hy + 2), (hx + 5, hy + 2), (hx + 3, hy + 6), (hx, hy + 5)]), "p")
            f.set(hx, hy + 2, "m")
            f.set(hx + 3, hy + 2, "m")
            f.set(hx + 1, hy + 5, "m")
        else:
            f.line((hx, hy + 3), (hx + 5, hy + 3), "a")
            f.set(hx + 1, hy + 2, "m")
            f.set(hx + 4, hy + 2, "m")
    def blade_arm():
        # Front arm and a jagged thorn blade.
        hand = pose.get("hand", (22, 21))
        hand = hand[0] + lean, hand[1] + bob
        angle = pose.get("blade", -0.7)
        dx, dy = math.cos(angle), math.sin(angle)
        tip = hand[0] + dx * 10, hand[1] + dy * 10
        px, py = -dy, dx
        f.paint(f.poly([(hand[0] + px * 1.8, hand[1] + py * 1.8), (tip[0], tip[1]),
                        (hand[0] + dx * 4 - px * 2.6, hand[1] + dy * 4 - py * 2.6),
                        (hand[0] - px * 1.2, hand[1] - py * 1.2)]), ("l", "l", "m"))
        f.line((hand[0] + dx * 2, hand[1] + dy * 2), (hand[0] + dx * 8, hand[1] + dy * 8), "m")
        f.paint(f.limb(17 + lean, 18 + bob, hand[0], hand[1], 2.1, 1.6), G_SKIN)
        f.paint(f.ellipse(hand[0], hand[1], 2.0, 2.0), G_SKIN)
        f.set(hand[0] - dx * 2, hand[1] - dy * 2, "e")

    for part in ((blade_arm, head) if pose.get("behind") else (head, blade_arm)):
        part()
    f.outline()
    return f


GRUNT_POSES = {
    "move": [dict(step=1, bob=0, hand=(22, 21), back=(9, 23)), dict(step=0, bob=-1, hand=(23, 20), back=(10, 22)),
             dict(step=-1, bob=0, hand=(21, 22), back=(7, 21)), dict(step=0, bob=-1, hand=(22, 20), back=(9, 22))],
    "windup": [dict(lean=-2, bob=1, hand=(14, 10), blade=-2.3, back=(6, 19), step=1, behind=True),
               dict(lean=-3, bob=2, hand=(13, 7), blade=-2.75, back=(6, 18), step=1, roar=True, behind=True)],
    "attack": [dict(lean=3, bob=1, hand=(23, 20), blade=-0.15, back=(7, 17), step=1.6, roar=True),
               dict(lean=4, bob=2, hand=(22, 23), blade=0.5, back=(6, 18), step=1.6, roar=True)],
    "hurt": [dict(lean=-3, bob=1, head=-1, duck=1, hand=(13, 17), blade=-2.3, back=(5, 16), step=-0.6, hurt=True,
                  roar=True, behind=True)],
}


# ---- Cave bat (40 x 22) --------------------------------------------------------------------

BAT = {"o": INK, "a": (36, 24, 54), "b": (68, 46, 94), "c": (108, 78, 138), "d": (52, 28, 62),
       "e": (92, 46, 96), "f": (140, 70, 120), "y": (255, 214, 64), "m": (232, 238, 250), "p": (196, 62, 84)}


def bat(pose):
    f = Figure(40, 22)
    flap, bob = pose.get("flap", 0.0), pose.get("bob", 0)     # flap: -1 wings up .. 1 wings down
    cx, cy = 20, 13 + bob
    sweep = pose.get("sweep", 0)
    for side in (-1, 1):
        shoulder = cx + side * 3, cy - 1
        wrist = cx + side * (10 - sweep), cy - 3 + flap * 5
        tip = cx + side * (19 - sweep * 2), cy - 1 + flap * 8 - (1 - abs(flap)) * 2
        points = [shoulder, wrist, tip]
        low = (cx + side * 14, cy + 3 + flap * 6)
        mid = (cx + side * 9, cy + 2 + flap * 3)
        inner = (cx + side * 4, cy + 4)
        points += [(low[0] + side, low[1] - 3 * (flap < 0.5)), low, (mid[0] + side * 2, mid[1] - 2), mid,
                   (inner[0] + side, inner[1] - 3), inner]
        points = [(x, max(1, min(20, y))) for x, y in points]
        f.paint(f.poly(points), ("d", "e", "f") if side > 0 else ("d", "d", "e"))
        for end in (points[2], points[4], points[6]):          # finger bones
            f.line((points[1][0], points[1][1]), end, "b" if side > 0 else "a")
        f.line(shoulder, (points[1][0], points[1][1]), "c" if side > 0 else "b")
        f.set(points[1][0], points[1][1] - 1, "m")
    f.paint(f.ellipse(cx, cy + 1, 4.4, 4.8), ("a", "b", "c"))
    hy = cy - 3 + pose.get("duck", 0)
    for side in (-1, 1):
        f.paint(f.poly([(cx + side * 1, hy - 1), (cx + side * 5, hy - 7), (cx + side * 4, hy + 1)]),
                ("a", "b", "c"))
        f.line((cx + side * 3, hy - 2), (cx + side * 4, hy - 5), "f")
    f.paint(f.ellipse(cx, hy + 1, 4.2, 3.8), ("a", "b", "c"))
    if pose.get("hurt"):
        for side in (-1, 1):
            f.line((cx + side, hy), (cx + side * 3, hy + 1), "o")
    else:
        for side in (-1, 1):
            f.set(cx + side * 2 - (side < 0), hy, "y")
            f.set(cx + side * 2 - (side < 0), hy + 1, "p" if pose.get("flare") else "y")
    if pose.get("bite"):
        f.fill(f.poly([(cx - 3, hy + 2), (cx + 3, hy + 2), (cx, hy + 7)]), "p")
        f.set(cx - 2, hy + 3, "m")
        f.set(cx + 1, hy + 3, "m")
        f.set(cx - 1, hy + 5, "m")
    else:
        f.set(cx - 2, hy + 3, "m")
        f.set(cx + 1, hy + 3, "m")
    for side in (-1, 1):                                       # feet
        f.line((cx + side * 2, cy + 5), (cx + side * 2, cy + 7), "a")
    f.outline()
    return f


BAT_POSES = {
    "move": [dict(flap=-1.0, bob=1), dict(flap=-0.2, bob=0), dict(flap=0.9, bob=-1), dict(flap=0.1, bob=0)],
    "windup": [dict(flap=-1.1, bob=1, flare=True), dict(flap=-0.9, bob=2, flare=True, bite=True)],
    "attack": [dict(flap=0.2, bob=1, sweep=3, bite=True, flare=True),
               dict(flap=0.8, bob=2, sweep=4, bite=True, flare=True)],
    "hurt": [dict(flap=0.6, bob=0, duck=1, hurt=True, bite=True)],
}


# ---- Mossy troll (56 x 48) -------------------------------------------------------------------

BRUTE = {"o": INK, "a": (60, 46, 62), "b": (104, 82, 90), "c": (156, 128, 120), "d": (30, 62, 52),
         "e": (62, 108, 66), "g": (52, 30, 34), "h": (98, 62, 44), "i": (148, 102, 62), "m": (232, 226, 206),
         "y": (255, 214, 64), "p": (168, 52, 60)}
T_SKIN, T_WOOD, T_MOSS = ("a", "b", "c"), ("g", "h", "i"), ("d", "d", "e")


def brute(pose):
    f = Figure(56, 48)
    bob, lean, step = pose.get("bob", 0), pose.get("lean", 0), pose.get("step", 0)
    base = 24
    # Back arm and leg.
    back = pose.get("back", (11, 37))
    f.paint(f.limb(base - 8 + lean, 21 + bob, back[0] - 1 + lean * 0.5, back[1] - 7 + bob, 4.6, 3.4), ("a", "a", "b"))
    f.paint(f.limb(back[0] - 1 + lean * 0.5, back[1] - 7 + bob, back[0] + lean * 0.5, back[1] + bob, 3.4, 4.0),
            ("a", "a", "b"))
    f.paint(f.limb(base - 5, 33 + bob, base - 9 - step * 4, 44, 4.6, 3.8), ("a", "a", "b"))
    f.paint(f.poly([(base - 15 - step * 4, 43), (base - 5 - step * 4, 43), (base - 4 - step * 4, 47),
                    (base - 15 - step * 4, 47)]), ("a", "a", "b"))
    # Front leg.
    f.paint(f.limb(base + 4, 33 + bob, base + 7 + step * 4, 44, 4.8, 4.0), T_SKIN)
    f.paint(f.poly([(base + 2 + step * 4, 43), (base + 13 + step * 4, 43), (base + 14 + step * 4, 47),
                    (base + 2 + step * 4, 47)]), T_SKIN)
    # A great hunched body, mossed over.
    f.paint(f.ellipse(base - 2 + lean * 0.7, 24 + bob, 12.5, 11.5), T_SKIN, depth=3)
    f.paint(f.ellipse(base + 3 + lean * 0.6, 28 + bob, 8, 7), T_SKIN, line=False, depth=2)
    for mx, my, rx, ry in ((-9, 16, 7, 4.5), (-2, 13, 6, 3.5), (-12, 22, 4, 3)):
        patch = f.ellipse(base + mx + lean, my + bob, rx, ry)
        f.fill(patch, "d", only_over="abc")
        f.fill(f.ellipse(base + mx - 1 + lean, my - 1 + bob, rx - 1.5, ry - 1.5), "e", only_over="d")
    for sx, sy in ((-6, 22), (3, 26), (-10, 27), (6, 31)):
        f.set(base + sx + lean, sy + bob, "a")
        f.set(base + sx + 1 + lean, sy + bob, "a")
    f.paint(f.poly([(base - 10, 31 + bob), (base + 10, 31 + bob), (base + 11, 37 + bob), (base + 5, 35 + bob),
                    (base + 1, 40 + bob), (base - 4, 35 + bob), (base - 11, 38 + bob)]), T_WOOD)
    f.line((base - 9, 32 + bob), (base + 9, 32 + bob), "g")
    def head():
        # Small head thrust forward, with tusks.
        hx, hy = base + 9 + lean + pose.get("head", 0), 15 + bob + pose.get("duck", 0)
        f.paint(f.poly([(hx - 5, hy - 2), (hx - 10, hy - 4), (hx - 7, hy + 3)]), T_SKIN)
        f.paint(f.ellipse(hx, hy, 6.4, 6.0), T_SKIN)
        f.paint(f.poly([(hx - 3, hy + 2), (hx + 8, hy + 1), (hx + 7, hy + 7), (hx, hy + 8)]), T_SKIN)     # jaw
        f.paint(f.ellipse(hx - 1, hy - 5, 5.6, 2.6), T_MOSS)
        f.line((hx - 1, hy - 2), (hx + 6, hy - 1), "a")
        f.paint(f.ellipse(hx + 6, hy + 1, 2.2, 2.0), T_SKIN)
        if pose.get("hurt"):
            f.line((hx + 1, hy), (hx + 3, hy), "o")
        else:
            f.set(hx + 1, hy - 1, "y")
            f.set(hx + 2, hy - 1, "y")
            f.set(hx + 4, hy - 1, "y")
        if pose.get("roar"):
            f.fill(f.poly([(hx, hy + 3), (hx + 7, hy + 3), (hx + 6, hy + 7), (hx + 1, hy + 7)]), "p")
        else:
            f.line((hx, hy + 4), (hx + 7, hy + 3), "a")
        for tx in (hx + 1, hx + 6):
            f.set(tx, hy + 3, "m")
            f.set(tx, hy + 2, "m")
            f.set(tx + (tx > hx + 3), hy + 1, "m")
    def club_arm():
        # Front arm with a club torn from a root.
        hand = pose.get("hand", (40, 33))
        hand = hand[0] + lean * 0.5, hand[1] + bob
        angle = pose.get("club", -1.15)
        dx, dy = math.cos(angle), math.sin(angle)
        head_at = hand[0] + dx * 13, hand[1] + dy * 13
        f.paint(f.limb(hand[0] - dx * 4, hand[1] - dy * 4, head_at[0], head_at[1], 1.8, 3.0), T_WOOD)
        f.paint(f.ellipse(head_at[0] + dx * 2, head_at[1] + dy * 2, 4.8, 4.8), T_WOOD)
        for ox, oy in ((-2, -3), (3, 1), (0, 3)):
            f.set(head_at[0] + dx * 2 + ox, head_at[1] + dy * 2 + oy, "m")
        f.set(head_at[0] + dx * 2 - 1, head_at[1] + dy * 2 - 1, "g")
        shoulder = base + 3 + lean, 21 + bob
        elbow = (shoulder[0] + hand[0]) / 2 + pose.get("elbow", 2), (shoulder[1] + hand[1]) / 2 + 2
        f.paint(f.limb(shoulder[0], shoulder[1], elbow[0], elbow[1], 4.8, 3.6), T_SKIN)
        f.paint(f.limb(elbow[0], elbow[1], hand[0], hand[1], 3.4, 3.6), T_SKIN)
        f.paint(f.ellipse(hand[0], hand[1], 3.6, 3.4), T_SKIN)
        for k in (-1, 1):
            f.set(hand[0] + k, hand[1] + 1, "a")
        f.paint(f.ellipse(shoulder[0] - 1, shoulder[1] - 1, 5.4, 4.4), T_SKIN)
        f.fill(f.ellipse(shoulder[0] - 2, shoulder[1] - 4, 4, 2.2), "e", only_over="abc")

    for part in ((club_arm, head) if pose.get("behind") else (head, club_arm)):
        part()
    f.outline()
    return f


BRUTE_POSES = {
    "move": [dict(step=1, bob=0, hand=(40, 33), back=(11, 38)), dict(step=0, bob=-1, hand=(39, 32), back=(13, 37)),
             dict(step=-1, bob=0, hand=(38, 33), back=(16, 36)), dict(step=0, bob=-1, hand=(39, 32), back=(13, 37))],
    "windup": [dict(lean=-2, bob=1, hand=(25, 12), club=-2.15, back=(10, 33), elbow=-3, behind=True),
               dict(lean=-4, bob=2, hand=(22, 10), club=-2.65, back=(11, 31), elbow=-4, roar=True, behind=True)],
    "attack": [dict(lean=2, bob=1, hand=(41, 27), club=-0.3, back=(9, 33), roar=True, step=0.6),
               dict(lean=4, bob=3, hand=(40, 35), club=0.45, back=(8, 32), roar=True, step=0.8)],
    "hurt": [dict(lean=-4, bob=1, head=-2, duck=1, hand=(23, 27), club=-2.4, back=(7, 30), hurt=True, roar=True,
                  behind=True)],
}


# ---- The guardian (88 x 72) -------------------------------------------------------------------

BOSS = {"o": INK, "a": (46, 28, 36), "b": (86, 54, 46), "c": (134, 92, 62), "d": (46, 48, 70),
        "e": (82, 86, 112), "f": (132, 138, 164), "g": (30, 60, 50), "h": (66, 112, 66),
        "i": (58, 168, 136), "j": (140, 240, 188), "k": (236, 255, 232)}
B_BARK, B_STONE, B_LEAF = ("a", "b", "c"), ("d", "e", "f"), ("g", "g", "h")


def boss(pose):
    f = Figure(88, 72)
    bob, lean, step = pose.get("bob", 0), pose.get("lean", 0), pose.get("step", 0)
    cx = 38
    glow = pose.get("glow", 1)

    def root(points, r0, r1, ramp=B_BARK, line=True):
        total = len(points) - 1
        for k in range(total):
            a, b = points[k], points[k + 1]
            f.paint(f.limb(a[0], a[1], b[0], b[1], r0 + (r1 - r0) * k / total,
                           r0 + (r1 - r0) * (k + 1) / total), ramp, line=line and k == 0)
        for k in range(total):                                  # grain
            a, b = points[k], points[k + 1]
            f.line(((a[0] * 3 + b[0]) / 4 - 1, (a[1] * 3 + b[1]) / 4),
                   ((a[0] + b[0] * 3) / 4 - 1, (a[1] + b[1] * 3) / 4), ramp[0])

    # Far arm: a bundle of trailing roots.
    sway = pose.get("sway", 0)
    for dx, length in ((-2, 0), (2, 3), (-5, -4)):
        root([(cx - 11 + lean, 26 + bob), (cx - 18 + lean + sway, 37 + bob), (cx - 19 + dx + sway, 50 + length),
              (cx - 22 + dx * 2 + sway * 2, 57 + length)], 3.4, 1.0, ("a", "a", "b"))
    # Legs like the foot of a tree.
    for side, shift, ramp in ((-1, -step, ("a", "a", "b")), (1, step, B_BARK)):
        knee = cx + side * 9 + shift * 3, 55
        foot = cx + side * 11 + shift * 6, 68
        root([(cx + side * 5, 43 + bob), knee, foot], 6.2, 4.4, ramp)
        for toe in (-8, -2, 6, 10):
            root([foot, (foot[0] + toe, 70.5)], 3.0, 1.0, ramp, line=False)
        kx, ky = knee[0] + 1, knee[1]                          # a shard of the old stone at each knee
        f.paint(f.poly([(kx - 4, ky - 4), (kx + 3, ky - 5), (kx + 2, ky - 1), (kx + 4, ky), (kx, ky + 7)]), B_STONE)
        f.line((kx - 1, ky - 3), (kx, ky + 3), "d")
    # Trunk of a body: bark wrapped round old stone.
    f.paint(f.poly([(cx - 13 + lean, 24 + bob), (cx - 4 + lean, 17 + bob), (cx + 10 + lean, 19 + bob),
                    (cx + 16 + lean, 28 + bob), (cx + 10, 46 + bob), (cx - 7, 47 + bob)]), B_BARK, depth=3)
    f.paint(f.poly([(cx - 5 + lean, 23 + bob), (cx + 11 + lean, 23 + bob), (cx + 13 + lean, 31 + bob),
                    (cx + 6, 40 + bob), (cx - 2, 38 + bob)]), B_STONE, depth=2)
    for a, b in (((-11, 27), (-6, 44)), ((-7, 22), (-2, 30)), ((13, 33), (7, 45))):
        f.line((cx + a[0] + lean, a[1] + bob), (cx + b[0], b[1] + bob), "a")
        f.line((cx + a[0] + 1 + lean, a[1] + bob), (cx + b[0] + 1, b[1] + bob), "c")
    for ring in ((-12, 36, 8, 40), (-9, 42, 10, 44)):            # roots bound round the waist
        root([(cx + ring[0], ring[1] + bob), (cx + 1, ring[1] + 4 + bob), (cx + ring[2], ring[3] + bob)], 2.0, 1.6)
    # The heart in its chest.
    core = cx + 5 + lean, 30 + bob
    f.paint(f.ellipse(core[0], core[1], 5.4, 5.8), ("a", "a", "b"))
    f.fill(f.ellipse(core[0], core[1], 3.8 + (glow > 1) * 0.6, 4.2 + (glow > 1) * 0.6), "i")
    if glow:
        f.fill(f.ellipse(core[0] - 0.4, core[1] - 0.4, 2.6 + (glow > 1), 2.8 + (glow > 1)), "j")
        f.fill(f.ellipse(core[0] - 0.8, core[1] - 0.8, 1.2 + (glow > 1), 1.2 + (glow > 1)), "k")
    for tip in ((-9, -4), (8, -7), (7, 9), (-8, 8)):
        f.line((core[0] + tip[0] * 0.5, core[1] + tip[1] * 0.5), (core[0] + tip[0], core[1] + tip[1]),
               "j" if glow > 1 else "i")
    # The near shoulder, behind the head that juts forward.
    shoulder = cx + 13 + lean, 26 + bob
    f.paint(f.ellipse(shoulder[0] - 1, shoulder[1] - 2, 7.4, 6.2), B_STONE, depth=2)
    f.fill(f.ellipse(shoulder[0] - 3, shoulder[1] - 6, 5, 2.6), "h", only_over="def")
    f.fill(f.ellipse(shoulder[0] - 5, shoulder[1] - 5, 3, 1.8), "g", only_over="h")
    # Head: a stone mask under a crown of branches.
    hx, hy = cx + 7 + lean + pose.get("head", 0), 15 + bob + pose.get("duck", 0)
    for points, r0 in (([(hx - 4, hy - 5), (hx - 11, hy - 10), (hx - 19, hy - 10), (hx - 23, hy - 14)], 2.6),
                       ([(hx - 11, hy - 10), (hx - 12, hy - 15)], 1.6),
                       ([(hx + 3, hy - 6), (hx + 8, hy - 11), (hx + 15, hy - 12), (hx + 19, hy - 15)], 2.6),
                       ([(hx + 8, hy - 11), (hx + 8, hy - 15)], 1.6),
                       ([(hx - 1, hy - 7), (hx - 3, hy - 12), (hx, hy - 15)], 2.0)):
        root(points, r0, 0.8)
    for lx, ly in ((-22, -14), (-12, -15), (19, -14), (1, -15), (9, -15), (-18, -9)):
        f.paint(f.ellipse(hx + lx, hy + ly + 1, 2.4, 1.8), B_LEAF)
    f.paint(f.poly([(hx - 6, hy - 6), (hx + 5, hy - 7), (hx + 8, hy - 1), (hx + 5, hy + 8), (hx + 1, hy + 11),
                    (hx - 4, hy + 6), (hx - 7, hy)]), B_STONE, depth=2)
    f.line((hx - 5, hy - 2), (hx + 7, hy - 3), "d")
    f.line((hx + 1, hy - 2), (hx + 2, hy + 4), "f")
    eye = "o" if pose.get("hurt") else "k" if glow > 1 else "j"
    for ex in (hx - 3, hx + 3):
        f.fill(f.poly([(ex - 1, hy - 1), (ex + 3, hy - 1), (ex + 2, hy + 2), (ex, hy + 2)]), "o")
        f.set(ex, hy, eye)
        f.set(ex + 1, hy, eye)
        f.set(ex + 1, hy + 1, "i")
    f.line((hx - 2, hy + 6), (hx + 4, hy + 5), "d")
    for tx in (hx - 1, hx + 1, hx + 3):
        f.set(tx, hy + 6, "o")
    # Near arm: a great root fist with a blade of stone.
    elbow = pose.get("elbow", (57, 36))
    hand = pose.get("hand", (60, 49))
    elbow, hand = (elbow[0] + lean, elbow[1] + bob), (hand[0] + lean, hand[1] + bob)
    joint = shoulder[0] + 3, shoulder[1] + 3
    root([joint, elbow, hand], 5.6, 4.6)
    root([joint, (elbow[0] + 3, elbow[1] - 2), (hand[0] + 1, hand[1] - 3)], 2.2, 1.4)
    angle = pose.get("blade", 0.9)
    dx, dy = math.cos(angle), math.sin(angle)
    px, py = -dy, dx
    reach = pose.get("reach", 17)
    f.paint(f.poly([(hand[0] + px * 4, hand[1] + py * 4), (hand[0] + dx * reach + px * 2, hand[1] + dy * reach + py * 2),
                    (hand[0] + dx * (reach + 5), hand[1] + dy * (reach + 5)),
                    (hand[0] + dx * 8 - px * 5, hand[1] + dy * 8 - py * 5), (hand[0] - px * 3, hand[1] - py * 3)]),
            B_STONE, depth=2)
    f.line((hand[0] + dx * 4, hand[1] + dy * 4), (hand[0] + dx * (reach + 2), hand[1] + dy * (reach + 2)), "f")
    for k in (7, 12):
        f.set(hand[0] + dx * k - px, hand[1] + dy * k - py, "j")
    f.paint(f.ellipse(hand[0], hand[1], 5.0, 4.8), B_BARK)
    for k in (-2, 1):
        f.line((hand[0] + k, hand[1] - 2), (hand[0] + k + 1, hand[1] + 3), "a")
    sx, sy = joint
    moss = f.poly([(sx - 6, sy - 2), (sx - 3, sy - 6), (sx + 3, sy - 5), (sx + 6, sy - 1), (sx + 3, sy),
                   (sx + 1, sy - 2), (sx - 1, sy + 1), (sx - 3, sy - 2), (sx - 5, sy)])
    for x, y in sorted(moss):
        if f.g.get((x, y)) in ("a", "b", "c"):
            f.g[(x, y)] = "g" if (x * 7 + y * 3) % 5 == 0 else "h"
    f.outline()
    return f


BOSS_POSES = {
    "move": [dict(step=1, bob=0, hand=(60, 49), sway=1), dict(step=0, bob=-1, hand=(59, 48), sway=0),
             dict(step=-1, bob=0, hand=(58, 49), sway=-1), dict(step=0, bob=-1, hand=(59, 48), sway=0)],
    "windup": [dict(lean=-3, bob=1, elbow=(62, 34), hand=(70, 26), blade=-1.45, glow=2, sway=-1, reach=13),
               dict(lean=-4, bob=2, elbow=(66, 28), hand=(70, 17), blade=-1.85, glow=2, sway=-2, reach=12)],
    "attack": [dict(lean=2, bob=1, elbow=(60, 22), hand=(66, 24), blade=-0.35, glow=2, sway=2, reach=15),
               dict(lean=5, bob=3, elbow=(60, 40), hand=(64, 52), blade=0.62, glow=2, sway=3, step=0.7, reach=17),
               dict(lean=4, bob=3, elbow=(59, 42), hand=(62, 55), blade=0.5, glow=1, sway=2, step=0.7, reach=16)],
    "hurt": [dict(lean=-4, bob=1, head=-2, duck=2, elbow=(55, 34), hand=(55, 46), blade=1.4, glow=0, sway=-3,
                  hurt=True)],
}


# ---- Sheets ------------------------------------------------------------------------------------

CLIPS = {"move": (True, 9), "windup": (True, 8), "attack": (False, 4), "hurt": (False, 10)}


def sheet(name, draw, palette, poses, cell, ticks=None, light=None):
    frames = [pose for clip in CLIPS for pose in poses[clip]]
    canvas = Canvas(cell[0] * len(frames), cell[1])
    for i, pose in enumerate(frames):
        canvas.paste(draw(pose).picture(palette), i * cell[0], 0)
    canvas.save("enemy_" + name)
    animations, index = {}, 0
    for clip, (loop, default) in CLIPS.items():
        count = len(poses[clip])
        pace = (ticks or {}).get(clip, default)
        animations[clip] = {"loop": loop, "frames": [{"cell": index + i, "ticks": pace} for i in range(count)]}
        index += count
    data = {"schema": "faxanadu.spritesheet", "version": 1, "image": "../assets/enemy_" + name + ".png",
            "cell": list(cell), "animations": animations}
    if light:
        data["light"] = light
    folder = ROOT / "content" / "world" / "spritesheets"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (name + ".json")).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def main():
    sheet("grunt", grunt, GRUNT, GRUNT_POSES, (32, 32))
    sheet("bat", bat, BAT, BAT_POSES, (40, 22), {"move": 6, "windup": 6})
    sheet("brute", brute, BRUTE, BRUTE_POSES, (56, 48), {"move": 12, "windup": 10, "attack": 4})
    sheet("boss", boss, BOSS, BOSS_POSES, (88, 72), {"move": 14, "windup": 10, "attack": 5},
          light={"x": 43, "y": 30, "radius": 62, "color": [96, 232, 176], "glow": 70, "flicker": 8})  # its heart


if __name__ == "__main__":
    main()
