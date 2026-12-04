"""The hero, drawn in layers so that equipment shows on screen.

    python tools/art/build_hero.py

Writes content/world/player/: one sheet per layer in layers/, the default combination (hero.png),
its animations (hero.json) and the look file (hero_look.json). Cells are 72 x 52, facing right,
soles on row 50, anchored at (26, 51). All layers together use at most 15 colours. All art is original.

Layers, back to front: cloak, shield_<shield>, arm_back_<armor>, body_<armor>, collar, head,
weapon_<weapon>, arm_front_<armor>. Every layer holds the same cells in the same order.
"""
import json
import math

from figure import Figure
from pixels import ROOT, Canvas

OUT = ROOT / "content" / "world" / "player"
W, H = 72, 52          # room for a raised blade above and a thrust in front
OX, OY = 12, 7

PALETTE = {
    "o": (18, 12, 28),
    "a": (146, 78, 72), "b": (212, 136, 102), "c": (250, 198, 154),   # skin
    "d": (30, 36, 86), "e": (46, 72, 142), "f": (86, 130, 196),       # blue cloth
    "g": (58, 32, 36), "h": (108, 62, 42), "i": (170, 110, 62),       # leather and hair
    "j": (92, 18, 40), "k": (166, 38, 50),                            # the cloak
    "l": (110, 124, 164), "m": (232, 238, 252),                       # steel
    "n": (242, 192, 76),                                              # gold
}
BLUE, FAR_BLUE = ("d", "e", "f"), ("d", "d", "e")
LEATHER, FAR_LEATHER = ("g", "h", "i"), ("g", "g", "h")
SKIN = ("a", "b", "c")


def chain(x, y, a1, l1, a2, l2):
    """Two bones from angles (0 = straight down, positive = forward)."""
    jx, jy = x + math.sin(a1) * l1, y + math.cos(a1) * l1
    return jx, jy, jx + math.sin(a2) * l2, jy + math.cos(a2) * l2


# ---- Poses --------------------------------------------------------------------------------------
# Coordinates are relative to (OX, OY); the soles rest on relative row 42 with the outline below.

UPPER, FORE = 7.5, 7.0


def solve_arm(sx, sy, hx, hy):
    """Elbow and wrist for a wanted hand. A hand out of reach is pulled in; of the two elbows the
    lower, rearward one is used."""
    vx, vy = hx - sx, hy - sy
    d = max(0.001, math.hypot(vx, vy))
    ux, uy = vx / d, vy / d
    d = max(4.0, min(UPPER + FORE - 0.3, d))
    along = (UPPER * UPPER - FORE * FORE + d * d) / (2 * d)
    side = math.sqrt(max(0.0, UPPER * UPPER - along * along))
    mx, my = sx + ux * along, sy + uy * along
    ax, ay, bx, by = mx - uy * side, my + ux * side, mx + uy * side, my - ux * side
    if by - bx * 0.6 > ay - ax * 0.6:
        ax, ay = bx, by
    return ax, ay, sx + ux * d, sy + uy * d


def leg_points(hx, hy, angles):
    kx, ky, fx, fy = chain(hx, hy, angles[0], 9, angles[1], 9)
    return [hx, hy, kx, ky, fx, fy]


def solve(p):
    p.setdefault("dx", 0)
    p.setdefault("dy", 0)
    p.setdefault("headx", p["dx"])
    p.setdefault("heady", p["dy"])
    far = leg_points(11.5 + p["dx"] * 0.5, 25, p["legs"][1])
    near = leg_points(16 + p["dx"] * 0.5, 25, p["legs"][0])
    # The lower foot stays on the ground unless the frame is airborne.
    shift = p["dy"] if p.get("air") else 41 - max(near[5], far[5])
    for leg in (near, far):
        for k in (1, 3, 5):
            leg[k] += shift
    p["near"], p["far"] = near, far
    p["heady"] = p["heady"] - p["dy"] + shift
    p["dy"] = shift
    p.setdefault("hand", [27 + p["dx"], 21 + p["dy"]])
    p.setdefault("backhand", [7 + p["dx"], 26 + p["dy"]])
    p.setdefault("blade", 0.5)
    return p


def idle(i):
    dy = (0, 0, 1, 1)[i]
    return dict(dy=dy, wave=(0, 1, 1, 0)[i], legs=((0.24, 0.06), (-0.28, -0.34)),
                hand=[27, 21 + dy], backhand=[7, 26 + dy])


# One leg through a whole cycle as (thigh angle, knee bend); the other is half a cycle behind.
WALK_LEG = ((0.45, 0.05), (0.3, 0.35), (0.0, 0.08), (-0.25, 0.05), (-0.45, 0.2), (-0.25, 0.8), (0.15, 1.1),
            (0.45, 0.5))
RUN_LEG = ((0.6, 0.35), (0.25, 0.75), (-0.35, 0.3), (-0.75, 0.7), (-0.55, 1.7), (0.1, 2.0), (0.8, 1.6),
           (0.85, 0.8))


def gait(cycle, i):
    thigh, bend = cycle[i % 8]
    return (thigh, thigh - bend)


def walk(i):
    swing = math.cos(i / 8 * 2 * math.pi)
    bob = (0, 1, 0, 0)[i % 4]
    return dict(dx=1, trail=3, wave=math.sin(i / 8 * 4 * math.pi), legs=(gait(WALK_LEG, i), gait(WALK_LEG, i + 4)),
                backhand=[10 + swing * 6, 26 + bob - abs(swing)], hand=[28 - swing * 1.5, 21 + bob], blade=0.6)


def run(i):
    swing = math.cos(i / 8 * 2 * math.pi)
    p = solve(dict(dx=2, headx=3, trail=9, wave=math.sin(i / 8 * 4 * math.pi) * 2,
                   legs=(gait(RUN_LEG, i), gait(RUN_LEG, i + 4)), backhand=[12 + swing * 8, 20 - swing * 2],
                   hand=[28 - swing * 3, 19 + swing], blade=0.9))
    lift = (0, 0, 1, 3)[i % 4]
    p["dy"] -= lift
    p["heady"] -= lift
    p["hand"][1] -= lift
    p["backhand"][1] -= lift
    for leg in (p["near"], p["far"]):
        for k in (1, 3, 5):
            leg[k] -= lift
    p["solved"] = True
    return p


JUMP = (
    dict(dx=1, dy=-2, air=True, legs=((0.9, -0.6), (-0.3, -0.5)), trail=2, hand=[29, 12], blade=0.4,
         backhand=[4, 18]),
    dict(dx=1, dy=-4, air=True, legs=((1.2, -0.4), (0.6, -1.0)), trail=6, hand=[30, 13], blade=0.8,
         backhand=[0, 15]),
    dict(dy=-2, air=True, legs=((0.4, 0.05), (-0.3, -0.55)), trail=7, wave=-2, hand=[29, 15], blade=0.9,
         backhand=[0, 14]),
)
# ready, wind up, cut, thrust through with the front knee bent, follow through, recover
ATTACK = (
    dict(dx=-1, legs=((0.3, 0.0), (-0.35, -0.55)), hand=[27, 16], blade=-0.1, backhand=[14, 22]),
    dict(dx=-2, legs=((0.35, 0.1), (-0.3, -0.75)), hand=[29, 7], blade=-0.8, trail=1, backhand=[15, 20]),
    dict(dx=3, legs=((0.7, 0.0), (-0.55, -0.7)), hand=[33, 10], blade=0.8, trail=6, backhand=[5, 20],
         swipe=(-0.65, 0.8)),
    dict(dx=4, legs=((0.95, -0.05), (-0.7, -0.75)), hand=[35, 22], blade=1.57, trail=7, backhand=[2, 18],
         swipe=(0.1, 1.57)),
    dict(dx=3, legs=((0.85, -0.05), (-0.6, -0.7)), hand=[30, 26], blade=2.2, trail=4, backhand=[4, 22]),
    dict(dx=1, legs=((0.45, 0.05), (-0.4, -0.45)), hand=[29, 21], blade=1.0, trail=2, backhand=[7, 25]),
)
# The blow throws the chest and head back and the arms out for balance.
HURT = (
    dict(dx=-2, headx=-3, legs=((0.5, -0.1), (-0.25, -0.7)), hand=[27, 20], blade=1.9, backhand=[-2, 17], hurt=True),
    dict(dx=-3, headx=-5, legs=((0.7, -0.05), (-0.25, -0.95)), hand=[26, 17], blade=2.0, backhand=[-5, 14],
         trail=-1, hurt=True),
    dict(dx=-1, headx=-2, legs=((0.35, -0.1), (-0.25, -0.55)), hand=[26, 22], blade=1.6, backhand=[3, 23], hurt=True),
)
LAND = (dict(legs=((0.95, -0.6), (0.15, -1.2)), hand=[28, 26], blade=1.2, backhand=[2, 22], trail=2),)
# Side view with the sword put away, hands and feet alternating.
CLIMB = (
    dict(air=True, legs=((1.1, -0.3), (0.1, -0.1)), hand=[28, 8], backhand=[5, 18], sheathed=True),
    dict(air=True, legs=((0.1, -0.1), (1.1, -0.3)), hand=[28, 17], backhand=[4, 6], sheathed=True),
)


def listed(poses):
    def pose(i):
        return {k: list(v) if isinstance(v, list) else v for k, v in poses[i].items()}
    return pose


CLIPS = (("idle", 4, idle), ("walk", 8, walk), ("attack", 6, listed(ATTACK)), ("hurt", 3, listed(HURT)),
         ("run", 8, run), ("jump", 3, listed(JUMP)), ("land", 1, listed(LAND)), ("climb", 2, listed(CLIMB)))


def solved_poses():
    out = []
    for name, count, make in CLIPS:
        for i in range(count):
            p = make(i)
            if not p.get("solved"):
                p = solve(p)
            for key, shoulder, hand in (("front_arm", 20, p["hand"]), ("back_arm", 9.5, p["backhand"])):
                sx, sy = OX + shoulder + p["dx"], OY + 13.5 + p["dy"]
                ex, ey, hx, hy = solve_arm(sx, sy, OX + hand[0], OY + hand[1])
                p[key] = (sx, sy, ex, ey, hx, hy)
            p["hand"] = [p["front_arm"][4] - OX, p["front_arm"][5] - OY]
            out.append(p)
    return out


# ---- Layers -------------------------------------------------------------------------------------

def cloak(f, p):
    x, y = OX + p["dx"], OY + p["dy"]
    trail, wave = p.get("trail", 0), p.get("wave", 0)

    def at(point):
        px, py = point
        low = max(0.0, (py - 11) / 28)          # 0 at the shoulders, 1 at the hem
        return x + px - trail * 1.35 * low ** 1.3 + wave * low * low, min(y + py - trail * 0.8 * low * low, OY + 42)

    def shape(points):
        return f.poly([at(q) for q in points])

    cape = shape(((8, 10), (17, 10), (20, 13), (21, 22), (22, 31), (23, 39), (20, 37), (17, 40), (14, 38),
                  (11, 40), (8, 38), (5, 41), (3, 38), (0, 40), (0.5, 31), (2.5, 21), (5, 13)))
    f.fill(cape, "k")
    for fold in (((7, 14), (9, 14), (7, 39), (3, 39)), ((9, 13), (18, 13), (19, 39), (15, 40), (12, 37), (9, 40)),
                 ((14, 22), (15, 22), (17, 40), (13, 39)), ((2, 26), (3, 25), (2, 39), (0, 39))):
        f.fill(shape(fold) & cape, "j")
    for a, b in (((5, 15), (1, 33)), ((6, 20), (5, 35))):          # a lit ridge down the back
        f.line(at(a), at(b), "k")


def collar(f, p):
    x, y = OX + p["dx"], OY + p["dy"]
    f.paint(f.poly([(x + 6, y + 10), (x + 11, y + 9), (x + 13, y + 11), (x + 10, y + 13), (x + 7, y + 12.5)]),
            ("j", "k", "k"), line=False)
    for k in (8, 9, 10):
        f.set(x + k, y + 12, "j")
    f.set(x + 11, y + 11, "n")
    f.set(x + 12, y + 11, "n")


def shield_wood(f, p):
    """A round wooden shield slung on the back: planks, an iron rim and a boss."""
    x, y = OX + p["dx"], OY + p["dy"]
    trail = p.get("trail", 0)
    cx, cy = x + 7 - trail * 0.3, y + 19 + (1 if trail > 5 else 0)
    f.paint(f.ellipse(cx, cy, 6.4, 7.0), ("l", "l", "m"), line=False)
    face = f.ellipse(cx, cy, 4.8, 5.4)
    f.fill(face, "h")
    for fx, fy in face:
        if (fx - int(cx)) % 3 == 0:
            f.g[(fx, fy)] = "g"
        elif fx < cx - 2 and fy < cy:
            f.g[(fx, fy)] = "i"
    for ax, ay in ((-4, -4), (3, -5), (-5, 3), (3, 4)):
        f.set(cx + ax, cy + ay, "m")
    f.paint(f.ellipse(cx, cy, 2.0, 2.0), ("l", "l", "m"), line=False)
    f.set(cx - 1, cy - 1, "m")


HEAD_ROWS = (
    ".....iiiii....",
    "...iihhhhhii..",
    "..ihhhhhhhhhi.",
    ".ghhhhhhhhhhhi",
    ".ghnnnnnnnnnnn",
    "gghhhhchhcchc.",
    "gghhhbccccaac.",
    "ggh.gbccccmoc.",
    "gg.gabcccccccc",
    ".g..abbcccaac.",
    ".....aabbbbb..",
    "........aab...",
)


def head(f, p):
    x, y = OX + p["headx"] + 6, OY + p["heady"]
    f.stamp(HEAD_ROWS, x, y)
    if p.get("hurt"):
        f.stamp(("oo",), x + 10, y + 7)
    flow = p.get("trail", 0)
    if flow > 2:                                  # hair streaming back when moving
        for k in range(min(3, int(flow) // 3 + 1)):
            f.set(x - 1 - k, y + 7 + k // 2, "h" if k else "i")
            f.set(x - k, y + 8 + k // 2, "g")


def open_neck(f, p):
    """The head layer has no outline below the chin, so no line cuts across the neck."""
    for key in [k for k in f.g if k[1] >= OY + 10 + p["heady"]]:
        if f.g[key] == "o":
            del f.g[key]


def leg(f, q, far, boots):
    hx, hy, kx, ky, fx, fy = (OX + q[0], OY + q[1], OX + q[2], OY + q[3], OX + q[4], OY + q[5])
    cloth = ("d", "d", "d") if far else ("d", "d", "e")
    boot = FAR_LEATHER if far else boots
    f.paint(f.limb(hx, hy, kx, ky, 2.5, 2.0), cloth)
    mx, my = kx + (fx - kx) * 0.15, ky + (fy - ky) * 0.15
    f.paint(f.limb(mx, my, fx, fy, 2.1, 1.7), boot)
    f.paint(f.limb(fx, fy + 0.4, fx + 3.2, fy + 0.7, 1.7, 1.3), boot)
    for k in range(-2, 3):                       # the folded top of the boot
        f.set(mx + k, my - 0.3, boot[2])
        f.set(mx + k, my + 0.7, "g")
    if not far:
        f.set(kx + 1, ky - 2, "e")


def skirt(f, x, y, q_near, q_far):
    """The tail of the tunic, following the thighs a little."""
    lean_near = (q_near[2] - q_near[0]) * 0.45
    lean_far = (q_far[2] - q_far[0]) * 0.45
    f.paint(f.poly([(x + 9.5, y + 23), (x + 19, y + 23), (x + 20.5 + lean_near, y + 29),
                    (x + 17 + lean_near * 0.6, y + 28), (x + 14.5, y + 30), (x + 12 + lean_far * 0.6, y + 28),
                    (x + 9 + lean_far, y + 29.5)]), BLUE)
    f.fill(f.poly([(x + 15, y + 24), (x + 18.5, y + 24), (x + 19.5 + lean_near, y + 27), (x + 16, y + 27)]), "f",
           only_over="e")
    f.line((x + 10.5 + lean_far, y + 27.5), (x + 18.5 + lean_near, y + 27.5), "n")
    f.line((x + 15, y + 24), (x + 14.5, y + 28), "d")


def torso_tunic(f, x, y):
    f.paint(f.poly([(x + 10.5, y + 11), (x + 18, y + 10.5), (x + 20.5, y + 13.5), (x + 20, y + 18),
                    (x + 18, y + 22), (x + 19, y + 24), (x + 10, y + 24), (x + 10.5, y + 20), (x + 9, y + 15),
                    (x + 9.2, y + 12.5)]), BLUE)
    front = f.poly([(x + 15.5, y + 11), (x + 20.5, y + 13), (x + 20, y + 18), (x + 17.5, y + 22), (x + 16, y + 17)])
    f.fill(front, "f", only_over="e")                                # the lamp-lit front of the tunic
    for a, b in (((12, 17), (11, 21)), ((17, 19), (17, 21))):
        f.line((x + a[0], y + a[1]), (x + b[0], y + b[1]), "d")
    f.line((x + 12, y + 13), (x + 12, y + 16), "f")
    # An open collar with a pale trim.
    f.fill(f.poly([(x + 13, y + 10.5), (x + 18, y + 10.5), (x + 16, y + 14)]), "b")
    f.line((x + 13, y + 11), (x + 15.5, y + 14), "m")
    f.line((x + 18, y + 11), (x + 16, y + 14), "m")
    f.line((x + 11, y + 13), (x + 19, y + 20), "h")                  # the strap of a satchel
    f.line((x + 11, y + 14), (x + 18, y + 21), "g")


def torso_leather(f, x, y):
    torso_tunic(f, x, y)
    f.paint(f.poly([(x + 10, y + 11.5), (x + 14, y + 11.5), (x + 15.5, y + 13.5), (x + 17, y + 11.5),
                    (x + 19.5, y + 12), (x + 21, y + 15), (x + 20, y + 20), (x + 19, y + 23), (x + 10, y + 23),
                    (x + 10, y + 19), (x + 9, y + 15)]), LEATHER, depth=2)
    f.line((x + 15.5, y + 14), (x + 15.5, y + 22), "g")              # laced seam
    for k in (15, 17, 19, 21):
        f.set(x + 14.5, y + k, "i")
        f.set(x + 16.5, y + k - 0.5, "g")
    f.line((x + 10, y + 19), (x + 20, y + 19), "g")
    for sx, sy in ((11, 16), (11, 21), (19, 16), (19, 21)):
        f.set(x + sx, y + sy, "m")
        f.set(x + sx, y + sy + 1, "l")
    f.line((x + 12, y + 12.5), (x + 12, y + 17), "i")


def belt(f, x, y, pouch):
    for k in range(10, 20):
        f.set(x + k, y + 22, "h")
        f.set(x + k, y + 23, "g")
    for k, j in ((15, 22), (16, 22), (15, 23), (16, 23)):
        f.set(x + k, y + j, "n")
    f.set(x + 16, y + 23, "g")
    if pouch:
        f.paint(f.poly([(x + 9.5, y + 23), (x + 12.5, y + 23), (x + 12.5, y + 26), (x + 9.5, y + 26)]), LEATHER)
        f.set(x + 11, y + 24, "n")


def body(armor):
    def paint(f, p):
        boots = LEATHER
        leg(f, p["far"], True, boots)
        leg(f, p["near"], False, boots)
        x, y = OX + p["dx"], OY + p["dy"]
        skirt(f, x, y, p["near"], p["far"])
        (torso_leather if armor == "leather" else torso_tunic)(f, x, y)
        belt(f, x, y, armor != "leather")
        if armor == "leather":
            belt(f, x, y, True)
    return paint


def arm(armor, side):
    far = side == "back_arm"

    def paint(f, p):
        sx, sy, ex, ey, hx, hy = p[side]
        sleeve = FAR_BLUE if far else BLUE
        leather = FAR_LEATHER if far else LEATHER
        skin = ("a", "a", "a") if far else SKIN
        f.paint(f.limb(sx, sy, ex, ey, 2.3, 1.9), sleeve)
        f.paint(f.limb(ex, ey, hx, hy, 1.8, 1.5), leather if armor == "leather" else skin)
        vx, vy = (hx - ex) / FORE, (hy - ey) / FORE
        for k in range(2, 8):                                   # light along the top of each bone
            t = k / 10
            f.set(sx + (ex - sx) * t - 0.5, sy + (ey - sy) * t - 0.5, "e" if far else "f")
        if armor == "leather":
            for k in range(2, 7):                               # bracer with a stud
                f.set(ex + (hx - ex) * k / 10 - 0.5, ey + (hy - ey) * k / 10 - 0.5, "h" if far else "i")
            f.set(ex + vx * 3, ey + vy * 3, "l" if far else "m")
        for k in (-1, 0, 1):                                    # wrist wrap
            f.set(hx - vx * 2.2 - vy * k, hy - vy * 2.2 + vx * k, "g" if armor == "tunic" else "n")
        f.paint(f.limb(hx, hy, hx + vx * 0.6, hy + vy * 0.6, 1.7, 1.5), ("a", "b", "c"))
        if armor == "leather":                                  # a layered shoulder guard
            f.paint(f.ellipse(sx, sy + 0.2, 3.0, 2.6), leather)
            for k in range(-2, 3):
                f.set(sx + k, sy + 1.4, "g")
            f.set(sx - 1, sy - 1.5, "i")
            f.set(sx, sy - 0.2, "l" if far else "m")
        else:
            f.paint(f.limb(sx - 0.2, sy, sx + 0.3, sy + 0.6, 2.2, 1.9), sleeve)
            for k in (-1, 0, 1):
                f.set(sx + k, sy + 2.2, "d")                    # the hem of a short sleeve
    return paint


def sword(long):
    def paint(f, p):
        if p.get("sheathed"):
            return
        hx, hy = OX + p["hand"][0], OY + p["hand"][1]
        dx, dy = math.sin(p["blade"]), -math.cos(p["blade"])
        px, py = -dy, dx
        length = 20 if long else 14
        half = 1.4 if long else 1.15
        blade = f.poly([(hx + dx * 2.5 + px * half, hy + dy * 2.5 + py * half),
                        (hx + dx * (length - 2) + px * half, hy + dy * (length - 2) + py * half),
                        (hx + dx * (length + 1.5), hy + dy * (length + 1.5)),
                        (hx + dx * (length - 2) - px * half, hy + dy * (length - 2) - py * half),
                        (hx + dx * 2.5 - px * half, hy + dy * 2.5 - py * half)])
        f.fill(blade, "m")
        for step in range(5, int(length * 2)):
            d = step / 2
            f.set(hx + dx * d + px * (half - 0.4), hy + dy * d + py * (half - 0.4), "l")
            if long and 6 < d < length - 5:
                f.set(hx + dx * d, hy + dy * d, "l")                    # a fuller down the middle
        f.set(hx + dx * (length + 1), hy + dy * (length + 1), "m")
        guard = 4 if long else 3
        for t in range(-guard, guard + 1):
            gx, gy = hx + dx * 2.2 + px * t, hy + dy * 2.2 + py * t
            f.set(gx, gy, "n" if (not long or abs(t) >= 3) else "l")
        if long:
            for t in (-guard, guard):
                f.set(hx + dx * 3.2 + px * t, hy + dy * 3.2 + py * t, "n")
        for d in (-1.0, -2.0):
            f.set(hx + dx * d, hy + dy * d, "h")
        f.set(hx - dx * 3.2, hy - dy * 3.2, "n")
        f.set(hx - dx * 3.2 + px, hy - dy * 3.2 + py, "n")
    return paint


def swipe(long):
    """The flash of a swung blade, added after the outline so it stays soft-edged."""
    def paint(f, p):
        if p.get("sheathed") or "swipe" not in p:
            return
        hx, hy = OX + p["hand"][0], OY + p["hand"][1]
        start, end = p["swipe"]
        length = 19 if long else 13
        steps = 40
        for s in range(steps):
            t = s / steps                                         # 0 = where the swing began
            angle = start + (end - start) * t
            width = 1 + int(t * (5 if long else 4))
            for w in range(width):
                r = length + 0.5 - w
                x, y = hx + math.sin(angle) * r, hy - math.cos(angle) * r
                key = (math.floor(x), math.floor(y))
                if key in f.g or not (0 <= key[0] < f.w and 0 <= key[1] < f.h):
                    continue
                if t < 0.45 and (key[0] + key[1]) % 2:
                    continue
                f.g[key] = "m" if w == 0 and t > 0.4 else "f" if w < 3 else "e"
    return paint


# ---- Sheets -------------------------------------------------------------------------------------

LAYERS = (
    ("cloak", cloak, None),
    ("shield_wood", shield_wood, None),
    ("arm_back_tunic", arm("tunic", "back_arm"), None),
    ("arm_back_leather", arm("leather", "back_arm"), None),
    ("body_tunic", body("tunic"), None),
    ("body_leather", body("leather"), None),
    ("collar", collar, None),
    ("head", head, open_neck),
    ("weapon_short_sword", sword(False), swipe(False)),
    ("weapon_long_sword", sword(True), swipe(True)),
    ("arm_front_tunic", arm("tunic", "front_arm"), None),
    ("arm_front_leather", arm("leather", "front_arm"), None),
)
DEFAULT = ("cloak", "arm_back_tunic", "body_tunic", "collar", "head", "weapon_short_sword", "arm_front_tunic")


def ticks(cells, count):
    return [{"cell": c, "ticks": count} for c in cells]


def animations():
    out, index = {}, 0
    spans = {}
    for name, count, _ in CLIPS:
        spans[name] = list(range(index, index + count))
        index += count
    out["idle"] = {"loop": True, "frames": ticks(spans["idle"], 14)}
    out["walk"] = {"loop": True, "frames": ticks(spans["walk"], 6)}
    out["attack"] = {"loop": False, "frames": [{"cell": c, "ticks": t}
                                               for c, t in zip(spans["attack"], (2, 2, 3, 3, 3, 3))]}
    out["hurt"] = {"loop": False, "frames": ticks(spans["hurt"], 8)}
    out["run"] = {"loop": True, "frames": ticks(spans["run"], 4)}
    out["jump"] = {"loop": False, "frames": ticks(spans["jump"], 10)}
    out["rise"] = {"loop": False, "frames": ticks(spans["jump"][:1], 4)}
    out["fall"] = {"loop": False, "frames": ticks(spans["jump"][2:], 4)}
    out["land"] = {"loop": False, "frames": ticks(spans["land"], 6)}
    out["climb"] = {"loop": True, "frames": ticks(spans["climb"], 10)}
    return out


def main():
    poses = solved_poses()
    sheets = {}
    for name, draw, after in LAYERS:
        canvas = Canvas(W * len(poses), H)
        for i, p in enumerate(poses):
            f = Figure(W, H)
            draw(f, p)
            f.outline()
            if after:
                after(f, p)
            canvas.paste(f.picture(PALETTE), i * W, 0)
        sheets[name] = canvas
        canvas.save(name, folder=OUT / "layers")
    combined = Canvas(W * len(poses), H)
    for name in DEFAULT:
        combined.paste(sheets[name], 0, 0)
    combined.save("hero", folder=OUT)
    total = set()
    for canvas in sheets.values():
        total |= canvas.colours()
    assert len(total) <= 15, len(total)

    sheet = {"schema": "faxanadu.spritesheet", "version": 1, "image": "hero.png", "cell": [W, H],
             "animations": animations()}
    (OUT / "hero.json").write_text(json.dumps(sheet, indent=1) + "\n", encoding="utf-8")
    look = {"schema": "faxanadu.hero_look", "version": 1, "sheet": "hero.json", "layer_folder": "layers",
            "layers": ["cloak", "shield_{shield}", "arm_back_{armor}", "body_{armor}", "collar", "head",
                       "weapon_{weapon}", "arm_front_{armor}"],
            "anchor": [26, 51], "default_armor": "tunic", "armor": {"leather_armor": "leather"},
            "shields": {"wood_shield": "wood"},
            "weapons": {"short_sword": {"art": "short_sword", "reach": 24},
                        "long_sword": {"art": "long_sword", "reach": 30}},
            "default_weapon": "short_sword"}
    (OUT / "hero_look.json").write_text(json.dumps(look, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
