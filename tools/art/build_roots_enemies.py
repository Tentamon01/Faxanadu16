"""The enemies of the root caves, drawn in code.

    python tools/art/build_roots_enemies.py

Writes content/world/assets/enemy_<name>.png and content/world/spritesheets/<name>.json for the moss beetle,
spore pod, bramble hopper, tusk boar, glow moth (a recoloured bat) and moss golem. All sprites face right and
stand on the bottom of their cell. All art is original.
"""
import math

from build_enemies import BAT, BAT_POSES, INK, bat, sheet
from figure import Figure

# ---- Moss beetle (28 x 16) ---------------------------------------------------------------------

BEETLE = {"o": INK, "a": (30, 50, 40), "b": (58, 92, 64), "c": (110, 150, 90), "d": (60, 40, 40),
          "e": (110, 80, 60), "f": (150, 112, 82), "g": (160, 200, 110), "y": (255, 214, 64), "m": (236, 232, 214)}


def beetle(pose):
    f = Figure(28, 16)
    bob, step, lunge, rise = pose.get("bob", 0), pose.get("step", 0), pose.get("lunge", 0), pose.get("rise", 0)
    for i, lx in enumerate((7, 12, 17)):
        sway = step * (1 if i % 2 else -1)
        f.paint(f.limb(lx, 11 + bob, lx - 2 + sway, 15, 1.3, 1.0), ("d", "d", "e"))
    f.paint(f.ellipse(12, 8 + bob, 10.5, 6.5), ("a", "b", "c"), depth=2)
    f.line((12, 3 + bob), (12, 13 + bob), "a")
    for mx, my, r in ((7, 5, 2.2), (16, 4, 2.0), (10, 8, 1.6)):
        f.fill(f.ellipse(mx, my + bob, r, r * 0.7), "g", only_over="bc")
    hx, hy = 23 + lunge, 10 + bob - rise
    f.paint(f.ellipse(hx, hy, 4.2, 3.6), ("d", "e", "f"))
    if pose.get("hurt"):
        f.line((hx, hy - 1), (hx + 2, hy), "o")
    else:
        f.set(hx + 1, hy - 1, "y")
        f.set(hx + 2, hy - 1, "y")
    jaw = 2 if pose.get("bite") else 0
    f.line((hx + 3, hy + 1), (hx + 5, hy + 1 + jaw), "m")
    f.line((hx + 3, hy + 2), (hx + 5, hy + 2 - jaw), "m")
    f.outline()
    return f


BEETLE_POSES = {
    "move": [dict(step=1.5), dict(step=0, bob=-1), dict(step=-1.5), dict(step=0, bob=-1)],
    "windup": [dict(rise=2, lunge=-1, bite=True), dict(rise=3, lunge=-2, bite=True, bob=1)],
    "attack": [dict(lunge=3, bite=True), dict(lunge=4, bite=True, rise=-1)],
    "hurt": [dict(hurt=True, lunge=-2, rise=1)],
}

# ---- Spore pod (24 x 28) -----------------------------------------------------------------------

POD = {"o": INK, "a": (34, 54, 44), "b": (62, 100, 70), "c": (110, 150, 92), "d": (60, 26, 70),
       "e": (108, 52, 112), "f": (168, 96, 160), "m": (236, 226, 200), "y": (255, 214, 64), "s": (190, 255, 150)}


def pod(pose):
    f = Figure(24, 28)
    swell, lean, puff = pose.get("swell", 0), pose.get("lean", 0), pose.get("puff", 0)
    f.paint(f.limb(12, 27, 12 + lean * 0.5, 15, 2.6, 2.0), ("a", "b", "c"))
    for dx in (-5, 5):
        f.paint(f.limb(12, 26, 12 + dx, 27.5, 1.4, 0.8), ("a", "a", "b"))
    cx, cy = 12 + lean, 11 - swell * 0.5
    f.paint(f.ellipse(cx, cy, 9.5 + swell, 7 + swell * 0.6), ("d", "e", "f"), depth=2)
    for sx, sy in ((-4, -3), (3, -4), (5, 1), (-1, 0)):
        f.fill(f.ellipse(cx + sx, cy + sy, 1.6, 1.2), "m", only_over="ef")
    f.fill(f.poly([(cx - 8, cy + 3), (cx + 8, cy + 3), (cx + 6, cy + 5), (cx - 6, cy + 5)]), "d")
    if pose.get("hurt"):
        f.line((cx - 3, cy + 1), (cx - 1, cy + 2), "o")
        f.line((cx + 2, cy + 1), (cx + 4, cy + 2), "o")
    else:
        for ex in (cx - 3, cx + 2):
            f.set(ex, cy + 1, "y")
            f.set(ex + 1, cy + 1, "y")
    if pose.get("open"):
        f.fill(f.ellipse(cx + 1, cy - 5, 2.5, 1.5), "o")
    for i in range(puff):
        f.set(cx + 4 + i * 3, cy - 9 - i * 2, "s")
        f.set(cx + 5 + i * 3, cy - 8 - i * 2, "s")
    f.outline()
    return f


POD_POSES = {
    "move": [dict(lean=-0.6), dict(lean=0.6)],
    "windup": [dict(swell=1, lean=-1), dict(swell=2, lean=-1.5)],
    "attack": [dict(swell=-1, open=True, puff=1, lean=1), dict(swell=0, open=True, puff=2, lean=1)],
    "hurt": [dict(hurt=True, lean=-2)],
}

# ---- Bramble hopper (26 x 24) ------------------------------------------------------------------

HOPPER = {"o": INK, "a": (48, 40, 24), "b": (96, 82, 40), "c": (150, 136, 70), "d": (90, 30, 36),
          "e": (150, 50, 50), "f": (214, 96, 72), "y": (255, 214, 64), "m": (236, 232, 214)}


def hopper(pose):
    f = Figure(26, 24)
    crouch, stretch = pose.get("crouch", 0), pose.get("stretch", 0)
    base = 21 - stretch * 0
    f.paint(f.limb(8, 17 + crouch, 4 - stretch * 2, base, 3.4, 1.8), ("a", "a", "b"))
    f.paint(f.poly([(1 - stretch * 2, base), (7 - stretch * 2, base - 1), (7 - stretch * 2, base + 2), (0 - stretch * 2, base + 2)]),
            ("a", "a", "b"))
    f.paint(f.ellipse(12, 14 + crouch - stretch, 8.5, 6.2 + stretch * 0.5), ("a", "b", "c"), depth=2)
    for tx in (6, 10, 14):
        ty = 9 + crouch - stretch
        f.paint(f.poly([(tx - 2, ty + 1), (tx, ty - 4), (tx + 2, ty + 1)]), ("d", "e", "f"))
    f.paint(f.limb(16, 18 + crouch, 19 + stretch * 2, 21, 1.8, 1.2), ("a", "b", "c"))
    f.paint(f.poly([(17 + stretch * 2, 20), (23 + stretch * 2, 21), (22 + stretch * 2, 23), (17 + stretch * 2, 23)]),
            ("a", "b", "c"))
    hx, hy = 20, 11 + crouch - stretch * 2
    f.paint(f.ellipse(hx, hy, 5.2, 4.2), ("a", "b", "c"))
    f.paint(f.ellipse(hx + 1, hy - 3, 2.2, 2.0), ("a", "b", "c"))
    if pose.get("hurt"):
        f.line((hx, hy - 3), (hx + 2, hy - 3), "o")
    else:
        f.set(hx + 1, hy - 3, "y")
        f.set(hx + 2, hy - 3, "y")
    f.line((hx - 1, hy + 2), (hx + 5, hy + 2), "o")
    if pose.get("mouth"):
        f.fill(f.poly([(hx, hy + 2), (hx + 5, hy + 2), (hx + 3, hy + 5)]), "d")
    f.outline()
    return f


HOPPER_POSES = {
    "move": [dict(crouch=0), dict(crouch=1)],
    "windup": [dict(crouch=3), dict(crouch=4)],
    "attack": [dict(stretch=3, mouth=True), dict(stretch=4, mouth=True)],
    "hurt": [dict(hurt=True, crouch=2)],
}

# ---- Tusk boar (44 x 28) -----------------------------------------------------------------------

BOAR = {"o": INK, "a": (44, 30, 30), "b": (86, 60, 52), "c": (138, 102, 80), "d": (176, 164, 140),
        "e": (240, 234, 214), "g": (70, 110, 60), "p": (176, 54, 62), "y": (255, 214, 64)}


def boar(pose):
    f = Figure(44, 28)
    bob, stride, dip, paw = pose.get("bob", 0), pose.get("stride", 0), pose.get("dip", 0), pose.get("paw", 0)
    for hx, sx, ramp in ((9, -1, ("a", "a", "b")), (28, 1, ("a", "a", "b"))):
        f.paint(f.limb(hx, 20 + bob, hx + stride * -sx * 2.5, 27, 2.6, 1.8), ramp)
    f.paint(f.ellipse(19, 15 + bob, 14.5, 8.2), ("a", "b", "c"), depth=2)
    for mx in range(8, 28, 4):
        f.paint(f.poly([(mx - 2, 9 + bob), (mx + 1, 4 + bob - (mx % 3)), (mx + 3, 9 + bob)]), ("a", "b", "b"))
    f.fill(f.ellipse(15, 9 + bob, 6, 1.8), "g", only_over="abc")
    for hx, sx in ((13, 1), (32, -1)):
        f.paint(f.limb(hx, 20 + bob, hx + stride * sx * 2.5 + paw * (hx > 20) * -3, 27 - paw * (hx > 20) * 3, 2.8, 2.0),
                ("a", "b", "c"))
    hx, hy = 33 + pose.get("head", 0), 15 + bob + dip
    f.paint(f.poly([(hx - 6, hy - 6), (hx + 3, hy - 7), (hx + 10, hy), (hx + 10, hy + 4), (hx + 2, hy + 7),
                    (hx - 6, hy + 5)]), ("a", "b", "c"), depth=2)
    f.paint(f.poly([(hx - 4, hy - 6), (hx - 3, hy - 11), (hx, hy - 6)]), ("a", "b", "c"))
    f.paint(f.poly([(hx + 6, hy + 2), (hx + 12, hy - 4), (hx + 13, hy - 1), (hx + 8, hy + 4)]), ("d", "e", "e"))
    f.fill(f.ellipse(hx + 9, hy + 1, 1.6, 1.8), "o")
    if pose.get("hurt"):
        f.line((hx + 1, hy - 2), (hx + 4, hy - 1), "o")
    else:
        f.set(hx + 2, hy - 2, "y")
        f.set(hx + 3, hy - 2, "p" if pose.get("rage") else "y")
    f.line((hx + 3, hy + 4), (hx + 8, hy + 5), "o")
    f.outline()
    return f


BOAR_POSES = {
    "move": [dict(stride=1), dict(stride=0, bob=-1), dict(stride=-1), dict(stride=0, bob=-1)],
    "windup": [dict(dip=3, paw=1, head=-1, rage=True), dict(dip=4, paw=0, head=-2, rage=True, bob=1)],
    "attack": [dict(stride=2, dip=2, head=1, rage=True, bob=1), dict(stride=-2, dip=2, head=1, rage=True, bob=1)],
    "hurt": [dict(hurt=True, head=-2, dip=-1)],
}

# ---- Moss golem, a mini-boss (64 x 56) --------------------------------------------------------------

GOLEM = {"o": INK, "a": (40, 44, 60), "b": (76, 84, 104), "c": (124, 134, 150), "d": (34, 70, 48),
         "e": (66, 120, 64), "f": (126, 176, 90), "k": (120, 255, 200), "j": (60, 170, 140)}


def golem(pose):
    f = Figure(64, 56)
    bob, lean, arm = pose.get("bob", 0), pose.get("lean", 0), pose.get("arm", 0)
    step = pose.get("step", 0)
    for lx, s in ((22, -1), (38, 1)):
        f.paint(f.poly([(lx - 7, 37 + bob), (lx + 7, 37 + bob), (lx + 8 + s * step, 54), (lx - 8 + s * step, 54)]),
                ("a", "b", "c"), depth=2)
    cx = 30 + lean
    f.paint(f.ellipse(cx, 28 + bob, 17, 14), ("a", "b", "c"), depth=3)
    for mx, my, r in ((-9, -9, 6), (6, -12, 5), (-2, -2, 4), (10, 0, 4)):
        f.fill(f.ellipse(cx + mx, 28 + bob + my, r, r * 0.55), "e", only_over="abc")
        f.fill(f.ellipse(cx + mx - 1, 28 + bob + my - 1, r * 0.6, r * 0.3), "f", only_over="e")
    f.fill(f.ellipse(cx, 36 + bob, 3, 3), "j")
    f.set(cx, 36 + bob, "k")
    hx, hy = cx + 5 + pose.get("head", 0), 12 + bob + pose.get("duck", 0)
    f.paint(f.poly([(hx - 7, hy - 5), (hx + 7, hy - 5), (hx + 8, hy + 5), (hx, hy + 8), (hx - 8, hy + 5)]),
            ("a", "b", "c"), depth=2)
    f.fill(f.ellipse(hx - 2, hy - 6, 5, 1.6), "e", only_over="abc")
    for ex in (hx - 4, hx + 2):
        f.fill(f.poly([(ex, hy - 1), (ex + 4, hy - 1), (ex + 3, hy + 2), (ex, hy + 2)]), "o")
        f.set(ex + 1, hy, "o" if pose.get("hurt") else "k")
        f.set(ex + 2, hy, "o" if pose.get("hurt") else "k")
    f.line((hx - 3, hy + 5), (hx + 4, hy + 5), "o")
    for side in (-1, 1):
        sh = cx + side * 17, 24 + bob
        reach = arm if side > 0 else 0
        hand = (sh[0] + side * 3 + reach * 4 * side * 0.4, 44 + bob - reach * 9 + (side < 0) * pose.get("back", 0))
        f.paint(f.limb(sh[0], sh[1], hand[0], hand[1], 6.5, 6.0), ("a", "b", "c"), depth=2)
        f.paint(f.ellipse(hand[0], hand[1] + 2, 7.2, 6.8), ("a", "b", "c"), depth=2)
        f.fill(f.ellipse(hand[0] - 1, hand[1] - 2, 3.5, 1.5), "e", only_over="abc")
    f.outline()
    return f


GOLEM_POSES = {
    "move": [dict(step=2), dict(step=0, bob=-1), dict(step=-2), dict(step=0, bob=-1)],
    "windup": [dict(arm=2, lean=-2, bob=1), dict(arm=3, lean=-3, bob=2)],
    "attack": [dict(arm=-1, lean=4, bob=2, duck=2), dict(arm=-2, lean=5, bob=3, duck=2)],
    "hurt": [dict(hurt=True, lean=-3, bob=1, head=-2, duck=2)],
}


def main():
    sheet("moss_beetle", beetle, BEETLE, BEETLE_POSES, (28, 16), {"move": 8, "windup": 8, "attack": 5})
    sheet("spore_pod", pod, POD, POD_POSES, (24, 28), {"move": 20, "windup": 12, "attack": 8})
    sheet("bramble_hopper", hopper, HOPPER, HOPPER_POSES, (26, 24), {"move": 24, "windup": 8, "attack": 8})
    sheet("tusk_boar", boar, BOAR, BOAR_POSES, (44, 28), {"move": 8, "windup": 8, "attack": 5})
    moth = dict(BAT)
    moth.update({"a": (24, 60, 56), "b": (40, 104, 96), "c": (96, 170, 150), "d": (40, 52, 80), "e": (80, 110, 150),
                 "f": (150, 200, 230), "y": (200, 255, 160), "p": (100, 220, 190)})
    sheet("glow_moth", bat, moth, BAT_POSES, (40, 22), {"move": 6, "windup": 6})
    sheet("moss_golem", golem, GOLEM, GOLEM_POSES, (64, 56), {"move": 14, "windup": 12, "attack": 6},
          light={"x": 36, "y": 36, "radius": 40, "color": [96, 232, 176], "glow": 50, "flicker": 6})


if __name__ == "__main__":
    main()
