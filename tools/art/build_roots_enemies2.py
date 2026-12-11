"""More enemies of the root caves, drawn in code (the second batch).

    python tools/art/build_roots_enemies2.py

Rootling, cave spider, lantern wisp, shale tortoise, and the mini-bosses bramble queen and thorn stag.
Same conventions as build_roots_enemies.py. All art is original.
"""
import math

from build_enemies import INK, sheet
from figure import Figure

# ---- Rootling (24 x 18) -------------------------------------------------------------------------

ROOTLING = {"o": INK, "a": (52, 36, 28), "b": (100, 70, 48), "c": (156, 116, 76), "d": (34, 80, 50),
            "e": (70, 134, 66), "f": (136, 190, 92), "y": (255, 214, 64), "m": (236, 232, 214)}


def rootling(pose):
    f = Figure(24, 18)
    bob, step, lunge = pose.get("bob", 0), pose.get("step", 0), pose.get("lunge", 0)
    for lx, s in ((8, -1), (14, 1)):
        f.paint(f.limb(lx, 12 + bob, lx + s * step * 2, 17, 1.6, 1.0), ("a", "a", "b"))
    f.paint(f.ellipse(12 + lunge * 0.5, 9 + bob, 7.2, 6.2), ("a", "b", "c"), depth=2)
    for lx, ly, tilt in ((-3, -5, -1), (1, -7, 0), (5, -5, 1)):
        f.paint(f.poly([(12 + lx - 2, 5 + bob), (12 + lx + tilt * 2, 5 + bob + ly), (12 + lx + 2, 5 + bob)]),
                ("d", "e", "f"))
    if pose.get("hurt"):
        f.line((13 + lunge, 8 + bob), (15 + lunge, 9 + bob), "o")
    else:
        f.set(14 + lunge, 8 + bob, "y")
        f.set(15 + lunge, 8 + bob, "y")
    f.line((13 + lunge, 12 + bob), (17 + lunge, 12 + bob), "o")
    if pose.get("bite"):
        f.set(14 + lunge, 12 + bob, "m")
        f.set(16 + lunge, 12 + bob, "m")
    f.outline()
    return f


ROOTLING_POSES = {
    "move": [dict(step=1), dict(step=0, bob=-1), dict(step=-1), dict(step=0, bob=-1)],
    "windup": [dict(bob=2, lunge=-1), dict(bob=3, lunge=-2)],
    "attack": [dict(lunge=3, bite=True), dict(lunge=4, bite=True)],
    "hurt": [dict(hurt=True, lunge=-2)],
}

# ---- Cave spider (28 x 20) ----------------------------------------------------------------------

SPIDER = {"o": INK, "a": (28, 24, 44), "b": (56, 48, 82), "c": (100, 88, 134), "d": (150, 40, 60),
          "e": (220, 70, 80), "m": (236, 232, 214), "y": (255, 214, 64)}


def spider(pose):
    f = Figure(28, 20)
    crouch, spread = pose.get("crouch", 0), pose.get("spread", 0)
    for i, lx in enumerate((8, 11, 15, 18)):
        for side in (0, 1):
            ox = lx + side * 0
            tipx = ox + (-6 - i + spread * 2 if side == 0 else 4 + i + spread * 2)
            tipx = max(1, min(26, tipx))
            kneey = 7 + crouch - 2
            kneex = (ox + tipx) / 2
            f.paint(f.limb(ox, 11 + crouch, kneex, kneey + 4 - spread, 1.0, 0.8), ("a", "a", "b"), line=False)
            f.paint(f.limb(kneex, kneey + 4 - spread, tipx, 19, 0.9, 0.6), ("a", "a", "b"), line=False)
    f.paint(f.ellipse(9, 11 + crouch, 7, 5.6), ("a", "b", "c"), depth=2)
    f.fill(f.poly([(9, 8 + crouch), (7, 12 + crouch), (11, 12 + crouch)]), "e")
    f.paint(f.ellipse(18, 11 + crouch, 5, 4.4), ("a", "b", "c"))
    for ex, ey in ((19, 9), (22, 10), (17, 9)):
        f.set(ex, ey + crouch, "o" if pose.get("hurt") else "y")
    f.line((21, 13 + crouch), (23, 15 + crouch), "m")
    f.line((19, 14 + crouch), (20, 16 + crouch), "m")
    f.outline()
    return f


SPIDER_POSES = {
    "move": [dict(crouch=0), dict(crouch=1)],
    "windup": [dict(crouch=3), dict(crouch=4)],
    "attack": [dict(spread=2, crouch=-2), dict(spread=3, crouch=-3)],
    "hurt": [dict(hurt=True, crouch=2)],
}

# ---- Lantern wisp (20 x 26) ---------------------------------------------------------------------

WISP = {"o": INK, "a": (28, 52, 40), "b": (52, 92, 62), "c": (96, 140, 84), "y": (255, 214, 64),
        "m": (255, 246, 214), "s": (255, 142, 64), "d": (120, 60, 52)}


def wisp(pose):
    f = Figure(20, 26)
    bob, flare, burst = pose.get("bob", 0), pose.get("flare", 0), pose.get("burst", 0)
    f.paint(f.limb(10, 1 + bob, 10, 6 + bob, 0.9, 0.9), ("a", "b", "c"), line=False)
    r = 6.2 + flare * 0.7
    cx, cy = 10, 14 + bob
    f.fill(f.ellipse(cx, cy, r + 1.6, r + 1.6), "d")
    f.fill(f.ellipse(cx, cy, r, r), "s")
    f.fill(f.ellipse(cx, cy, r * 0.65, r * 0.65), "y")
    f.fill(f.ellipse(cx, cy, r * 0.32, r * 0.32), "m")
    for k in range(-2, 3):                                  # vines holding the flame
        f.line((cx + k * 2.4, cy - r - 1), (cx + k * 3.4, cy), "b")
        f.line((cx + k * 3.4, cy), (cx + k * 2.4, cy + r + 1), "a")
    f.fill(f.ellipse(cx, 23 + bob, 3.4, 2.2), "a")
    f.line((cx, cy + r), (cx, 22 + bob), "a")
    if pose.get("hurt"):
        f.line((cx - 2, cy), (cx - 1, cy + 1), "o")
        f.line((cx + 1, cy + 1), (cx + 2, cy), "o")
    else:
        f.set(cx - 2, cy, "o")
        f.set(cx + 2, cy, "o")
    for i in range(burst):
        f.set(cx + 6 + i * 2, cy - i, "m")
    f.outline()
    return f


WISP_POSES = {
    "move": [dict(bob=0), dict(bob=-1), dict(bob=-2), dict(bob=-1)],
    "windup": [dict(flare=1, bob=-1), dict(flare=2, bob=-2)],
    "attack": [dict(flare=-1, burst=2), dict(flare=0, burst=3)],
    "hurt": [dict(hurt=True, bob=1)],
}

# ---- Shale tortoise (36 x 22) -------------------------------------------------------------------

TORTOISE = {"o": INK, "a": (40, 44, 60), "b": (76, 84, 104), "c": (124, 134, 150), "d": (34, 70, 48),
            "e": (84, 126, 72), "f": (120, 100, 70), "g": (170, 150, 110), "y": (255, 214, 64), "m": (236, 232, 214)}


def tortoise(pose):
    f = Figure(36, 22)
    bob, step, neck = pose.get("bob", 0), pose.get("step", 0), pose.get("neck", 0)
    for lx, s in ((9, -1), (23, 1)):
        f.paint(f.limb(lx, 16 + bob, lx + s * step, 21, 2.6, 2.0), ("f", "f", "g"))
    f.paint(f.ellipse(16, 11 + bob, 14, 9.2), ("a", "b", "c"), depth=2)
    for px in (8, 14, 20):
        f.line((px, 4 + bob), (px - 1 + (px - 14) // 6, 17 + bob), "a")
    f.line((4, 10 + bob), (28, 10 + bob), "a")
    f.fill(f.ellipse(13, 4 + bob, 6, 1.8), "e", only_over="abc")
    f.fill(f.ellipse(22, 6 + bob, 3, 1.3), "d", only_over="abc")
    hx, hy = 28 + neck, 14 + bob - (neck < 0) * 2
    f.paint(f.limb(23, 15 + bob, hx, hy, 3, 3.4), ("f", "f", "g"))
    f.paint(f.ellipse(hx + 3, hy, 4.4, 3.6), ("f", "g", "g"))
    if pose.get("hurt"):
        f.line((hx + 3, hy - 1), (hx + 5, hy), "o")
    else:
        f.set(hx + 4, hy - 1, "y")
    f.line((hx + 3, hy + 2), (hx + 7, hy + 2), "o")
    if pose.get("bite"):
        f.set(hx + 5, hy + 3, "m")
    f.outline()
    return f


TORTOISE_POSES = {
    "move": [dict(step=1), dict(step=0, bob=-1), dict(step=-1), dict(step=0, bob=-1)],
    "windup": [dict(neck=-4, bob=1), dict(neck=-5, bob=1)],
    "attack": [dict(neck=4, bite=True), dict(neck=5, bite=True)],
    "hurt": [dict(hurt=True, neck=-3, bob=1)],
}

# ---- Bramble queen, a mini-boss (56 x 60) -------------------------------------------------------

QUEEN = {"o": INK, "a": (38, 30, 28), "b": (84, 60, 44), "c": (140, 104, 70), "d": (34, 80, 50),
         "e": (70, 140, 72), "f": (140, 196, 96), "r": (150, 30, 60), "p": (226, 70, 100),
         "y": (255, 214, 64), "k": (255, 150, 190)}


def queen(pose):
    f = Figure(56, 60)
    bob, lean, arm, sway = pose.get("bob", 0), pose.get("lean", 0), pose.get("arm", 0), pose.get("sway", 0)
    # A skirt of roots that spreads over the ground.
    for i in range(-4, 5):
        x0 = 28 + i * 3
        x1 = 28 + i * 6.2 + sway * (i % 2)
        f.paint(f.limb(x0, 40 + bob, x1, 58, 3.0, 1.4), ("a", "b", "c"), line=False)
    f.paint(f.poly([(18, 40 + bob), (38, 40 + bob), (44, 56), (12, 56)]), ("a", "b", "c"), line=False)
    for i in range(0, 9):
        f.line((14 + i * 3.6, 42 + bob), (10 + i * 4.6, 57), "a")
    # Thorny bodice.
    tx = 28 + lean
    f.paint(f.poly([(tx - 9, 22 + bob), (tx + 9, 22 + bob), (tx + 11, 42 + bob), (tx - 11, 42 + bob)]),
            ("d", "e", "f"), depth=2)
    for i in range(5):
        y = 25 + i * 3.4 + bob
        f.paint(f.poly([(tx - 9 + i * 0.4, y), (tx - 13, y - 2), (tx - 9, y - 3)]), ("r", "r", "p"), line=False)
        f.paint(f.poly([(tx + 9, y), (tx + 13, y - 2), (tx + 9, y - 3)]), ("r", "r", "p"), line=False)
    f.fill(f.ellipse(tx, 32 + bob, 2.4, 2.4), "p")
    f.set(tx, 32 + bob, "k")
    # Arms of vine.
    for side in (-1, 1):
        sh = (tx + side * 9, 24 + bob)
        up = arm if side > 0 else arm * 0.6
        hand = (sh[0] + side * (6 + up * 2.5), 40 + bob - up * 9)
        elbow = (sh[0] + side * (7 + up), 32 + bob - up * 3)
        f.paint(f.limb(sh[0], sh[1], elbow[0], elbow[1], 2.4, 2.0), ("d", "e", "f"))
        f.paint(f.limb(elbow[0], elbow[1], hand[0], hand[1], 2.0, 1.6), ("d", "e", "f"))
        for k in (-1, 0, 1):
            f.line(hand, (hand[0] + k * 3 + side, hand[1] - 4 - (k == 0) * 2), "r")
    # Head and crown.
    hx, hy = tx + 2 + pose.get("head", 0), 14 + bob
    f.paint(f.ellipse(hx, hy, 6.4, 7.0), ("b", "c", "c"))
    f.fill(f.poly([(hx - 7, hy - 3), (hx + 7, hy - 3), (hx + 8, hy - 9), (hx - 8, hy - 9)]), "a", only_over="bc")
    for i in range(-3, 4):
        h = 5 + (3 - abs(i)) * 1.4
        f.paint(f.poly([(hx + i * 2.4 - 1.4, hy - 6), (hx + i * 2.8, hy - 6 - h), (hx + i * 2.4 + 1.4, hy - 6)]),
                ("r", "p", "k") if i % 2 == 0 else ("d", "e", "f"), line=False)
    for ex in (hx - 3, hx + 1):
        f.fill(f.poly([(ex, hy - 1), (ex + 3, hy - 1), (ex + 2, hy + 1), (ex, hy + 1)]), "o")
        if not pose.get("hurt"):
            f.set(ex + 1, hy, "y")
            f.set(ex + 2, hy, "y")
    f.line((hx - 2, hy + 4), (hx + 3, hy + 4), "r")
    f.outline()
    return f


QUEEN_POSES = {
    "move": [dict(sway=1), dict(sway=0, bob=-1), dict(sway=-1), dict(sway=0, bob=-1)],
    "windup": [dict(arm=2, lean=-1, bob=1), dict(arm=3, lean=-2, bob=2)],
    "attack": [dict(arm=-1, lean=3, bob=1, head=2), dict(arm=-2, lean=4, bob=2, head=2)],
    "hurt": [dict(hurt=True, lean=-3, head=-2, bob=1)],
}

# ---- Thorn stag, a mini-boss (56 x 44) ----------------------------------------------------------

STAG = {"o": INK, "a": (46, 32, 28), "b": (92, 64, 48), "c": (150, 110, 76), "d": (84, 74, 52),
        "e": (150, 134, 90), "f": (206, 190, 140), "g": (70, 120, 60), "y": (255, 214, 64), "p": (190, 50, 70)}


def stag(pose):
    f = Figure(56, 44)
    bob, stride, dip, rage = pose.get("bob", 0), pose.get("stride", 0), pose.get("dip", 0), pose.get("rage", False)
    for lx, s, ramp in ((10, -1, ("a", "a", "b")), (36, 1, ("a", "a", "b"))):
        f.paint(f.limb(lx, 26 + bob, lx - s * stride * 3, 43, 2.8, 1.8), ramp)
    f.paint(f.ellipse(24, 24 + bob, 18.5, 9.4), ("a", "b", "c"), depth=2)
    f.fill(f.ellipse(18, 17 + bob, 8, 2.0), "g", only_over="abc")
    for lx, s in ((15, 1), (40, -1)):
        f.paint(f.limb(lx, 27 + bob, lx + s * stride * 3, 43, 3.0, 2.0), ("a", "b", "c"))
    # Neck and head.
    nx, ny = 40, 18 + bob + dip * 0.5
    hx, hy = 47 + pose.get("head", 0), 14 + bob + dip
    f.paint(f.limb(nx - 3, ny + 2, hx - 2, hy, 5.0, 3.6), ("a", "b", "c"))
    f.paint(f.poly([(hx - 4, hy - 4), (hx + 3, hy - 4), (hx + 8, hy + 1), (hx + 7, hy + 4), (hx - 3, hy + 4)]),
            ("a", "b", "c"))
    f.fill(f.ellipse(hx + 8, hy + 2, 1.5, 1.5), "o")
    if pose.get("hurt"):
        f.line((hx, hy - 1), (hx + 3, hy), "o")
    else:
        f.set(hx + 1, hy - 1, "p" if rage else "y")
        f.set(hx + 2, hy - 1, "p" if rage else "y")
    # Antlers of root.
    base = (hx - 1, hy - 4)
    for dx_, dy_, tip in ((-4, -9, (-12, -16)), (2, -10, (0, -22)), (8, -6, (12, -14))):
        mid = (base[0] + dx_, base[1] + dy_)
        f.paint(f.limb(base[0], base[1], mid[0], mid[1], 1.6, 1.3), ("d", "e", "f"), line=False)
        f.paint(f.limb(mid[0], mid[1], tip[0] + base[0], tip[1] + base[1] + 4, 1.3, 0.8), ("d", "e", "f"), line=False)
    for tx_, ty_ in ((-12, -10), (-2, -17), (12, -9)):
        f.line((base[0] + tx_, base[1] + ty_), (base[0] + tx_ + 3, base[1] + ty_ - 3), "f")
    f.outline()
    return f


STAG_POSES = {
    "move": [dict(stride=1), dict(stride=0, bob=-1), dict(stride=-1), dict(stride=0, bob=-1)],
    "windup": [dict(dip=5, head=-3, rage=True, bob=1), dict(dip=6, head=-4, rage=True, bob=2)],
    "attack": [dict(stride=2, dip=5, head=2, rage=True, bob=1), dict(stride=-2, dip=5, head=2, rage=True, bob=1)],
    "hurt": [dict(hurt=True, head=-3, dip=-1)],
}


def main():
    sheet("rootling", rootling, ROOTLING, ROOTLING_POSES, (24, 18), {"move": 6, "windup": 8, "attack": 5})
    sheet("cave_spider", spider, SPIDER, SPIDER_POSES, (28, 20), {"move": 20, "windup": 8, "attack": 8})
    sheet("lantern_wisp", wisp, WISP, WISP_POSES, (20, 26), {"move": 10, "windup": 10, "attack": 6},
          light={"x": 10, "y": 14, "radius": 34, "color": [255, 170, 80], "glow": 60, "flicker": 10})
    sheet("shale_tortoise", tortoise, TORTOISE, TORTOISE_POSES, (36, 22), {"move": 14, "windup": 12, "attack": 6})
    sheet("bramble_queen", queen, QUEEN, QUEEN_POSES, (56, 60), {"move": 14, "windup": 12, "attack": 6})
    sheet("thorn_stag", stag, STAG, STAG_POSES, (56, 44), {"move": 8, "windup": 10, "attack": 5})


if __name__ == "__main__":
    main()
