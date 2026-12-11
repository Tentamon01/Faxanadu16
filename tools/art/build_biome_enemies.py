"""The monsters of the four upper biomes, drawn in code with the part painter (figure.py), and their tuning.

    python tools/art/build_biome_enemies.py [name ...]

Eight body plans, some worn by more than one biome in its own colours and trim, and four mini-bosses:

    lower trunk   bog slug (walker), bog toad (hopper), marsh eye (shooter), bogman (walker, club)
                  mini-boss: the bog wyrm (bite, slime spit, tail quake)
    branches      ember kite (swooper), bark knight (walker, spear), seed spitter (shooter), gale wolf (charger)
                  mini-boss: the talon roc (peck, flying leap, feather volley)
    high boughs   frost slug (walker), frost owl (swooper), ice eye (shooter), rime wolf (charger)
                  mini-boss: the rime troll (club, leap, ice quake)
    crown         gilded gargoyle (swooper), vault sentinel (walker, halberd), watcher eye (shooter),
                  vault mimic (hopper)
                  mini-boss: the gilded wyvern (bite, fire breath, charge)

The roles follow the classic castle bestiary (walkers, flyers, hoppers, shooters, armed guards, a big beast at the
end), but every design here is new. Mini-bosses keep to the bestiary band of ordinary enemies (60 HP, attack 8 at
most; content_tests.cpp) and grow harder through defence and moves. Writes content/world/assets/enemy_<name>.png (one row of cells, 15 colours at
most), content/world/spritesheets/<name>.json and content/world/enemies/<name>.json. All sprites face right and
stand on the bottom of their cell. Needs Pillow. All art is original.
"""
import json
import math
import sys

from build_enemies import INK, sheet
from figure import Figure
from pixels import ROOT

ENEMIES = ROOT / "content" / "world" / "enemies"


def union(*masks):
    out = set()
    for m in masks:
        out |= m
    return out


# ================================================================================ slug (32 x 18), walker


def slug(pose, crest):
    f = Figure(32, 18)
    wave, rear, lunge = pose.get("wave", 0), pose.get("rear", 0), pose.get("lunge", 0)
    points = []
    for i in range(6):
        t = i / 5
        points.append((3 + i * 3.8 + lunge * t, 13.5 - math.sin(i * 0.9 + wave) * 1.1 - rear * t * t,
                       2.6 + i * 0.45))
    body = union(*(f.limb(x1, y1, x2, y2, r1, r2) for (x1, y1, r1), (x2, y2, r2) in zip(points, points[1:])))
    for x in range(1, 30):                                # the slime trail it leaves
        if x % 3 and x < 24:
            f.set(x, 17, "k")
    f.paint(body, ("a", "b", "c"), depth=2)
    f.fill({(x, y) for (x, y) in body if y >= 15 - rear * (x / 30) ** 2}, "d", only_over="abc")
    hx, hy, hr = points[-1]
    if crest == "spots":                                  # glowing spots along the back
        for i in (1, 2, 3, 4):
            x, y, r = points[i]
            f.fill(f.ellipse(x, y - r * 0.55, 1.3, 0.9), "g", only_over="bc")
            f.set(x - 1, y - r * 0.55 - 1, "h")
    else:                                                 # ice crystals growing from the back
        for i, tall in ((1, 4), (2, 6), (3, 5), (4, 3)):
            x, y, r = points[i]
            f.paint(f.poly([(x - 1.6, y - r + 1), (x + 0.3, y - r - tall), (x + 1.8, y - r + 1)]), ("g", "h", "h"))
    for dx, lean in ((-1, -1.5), (1.5, 0.5)):             # eye stalks
        top = (hx + dx + lean + lunge * 0.2, hy - hr - 5 - rear * 0.4)
        f.paint(f.limb(hx + dx, hy - hr + 1, top[0], top[1], 0.9, 0.7), ("a", "b", "c"))
        f.fill(f.ellipse(top[0], top[1], 1.6, 1.6), "m")
        f.set(top[0] + 0.5, top[1], "o" if not pose.get("hurt") else "a")
    f.line((hx + hr - 1, hy + 1), (hx + hr + 1, hy + 1 + (1 if pose.get("bite") else 0)), "o")
    f.outline()
    return f


SLUG_POSES = {
    "move": [dict(wave=0), dict(wave=1.6), dict(wave=3.2), dict(wave=4.8)],
    "windup": [dict(rear=3, lunge=-1), dict(rear=4, lunge=-2)],
    "attack": [dict(rear=1, lunge=4, bite=True), dict(rear=0, lunge=5, bite=True)],
    "hurt": [dict(hurt=True, rear=-1, lunge=-2)],
}
BOG_SLUG = {"o": INK, "a": (24, 46, 40), "b": (46, 86, 66), "c": (90, 140, 96), "d": (120, 120, 80),
            "g": (90, 230, 170), "h": (210, 255, 220), "k": (50, 110, 90), "m": (230, 236, 210)}
FROST_SLUG = {"o": INK, "a": (40, 54, 92), "b": (80, 104, 150), "c": (150, 180, 220), "d": (190, 210, 236),
              "g": (110, 180, 220), "h": (220, 246, 255), "k": (120, 150, 190), "m": (240, 244, 255)}


# ================================================================================ toad (30 x 24), hopper


def toad(pose):
    f = Figure(30, 24)
    crouch, stretch = pose.get("crouch", 0), pose.get("stretch", 0)
    by = 15 + crouch - stretch * 1.5
    f.paint(f.ellipse(9 - stretch, by + 3, 6, 4.5 - stretch * 0.6), ("a", "b", "c"))
    f.paint(f.poly([(3 - stretch * 3, 23), (12 - stretch * 2, 21.5), (13 - stretch * 2, 23.5), (2 - stretch * 3, 23.5)]),
            ("a", "b", "c"))
    f.paint(f.ellipse(14, by, 10, 7 + stretch * 0.6), ("a", "b", "c"), depth=2)
    f.fill(f.ellipse(16, by + 3.5, 7, 3.2), "d", only_over="abc")
    f.fill(f.ellipse(15, by + 2.6, 5, 1.2), "e", only_over="d")
    for wx, wy in ((8, by - 4), (12, by - 6), (6, by), (16, by - 5)):      # warts
        f.set(wx, wy, "a")
        f.set(wx - 1, wy - 1, "c")
    f.paint(f.limb(20, by + 4, 22 + stretch * 2, 23, 1.8, 1.3), ("a", "b", "c"))
    hx, hy = 21 + stretch, by - 3
    f.paint(f.ellipse(hx, hy, 7, 5), ("a", "b", "c"), depth=2)
    f.paint(f.ellipse(hx - 1, hy - 5, 2.8, 2.6), ("a", "b", "c"))
    if pose.get("hurt"):
        f.line((hx - 2, hy - 5), (hx, hy - 5), "o")
    else:
        f.fill(f.ellipse(hx - 0.5, hy - 5.5, 1.4, 1.4), "y")
        f.set(hx, hy - 5, "o")
    f.line((hx - 2, hy + 1), (hx + 7, hy), "o")
    if pose.get("sac"):
        f.fill(f.ellipse(hx + 1, hy + 4, 3.8 + pose["sac"], 2.4 + pose["sac"] * 0.5), "g")
        f.set(hx, hy + 3, "h")
    if pose.get("tongue"):
        f.line((hx + 6, hy + 1), (hx + 6 + pose["tongue"], hy + 2), "p")
        f.set(hx + 6 + pose["tongue"], hy + 2, "p")
    f.outline()
    return f


TOAD_POSES = {
    "move": [dict(crouch=0, sac=0.5), dict(crouch=1)],
    "windup": [dict(crouch=3, sac=1), dict(crouch=4, sac=1.5)],
    "attack": [dict(stretch=3, tongue=2), dict(stretch=4, tongue=3)],
    "hurt": [dict(hurt=True, crouch=2)],
}
BOG_TOAD = {"o": INK, "a": (40, 52, 30), "b": (76, 98, 44), "c": (130, 150, 70), "d": (170, 160, 100),
            "e": (220, 210, 150), "g": (214, 150, 80), "h": (255, 210, 140), "p": (210, 70, 90), "y": (255, 214, 64)}


# =========================================================================== floating eye (28 x 28), shooter


def eye(pose, kind):
    f = Figure(28, 28)
    bob, lid, glow, spin = pose.get("bob", 0), pose.get("lid", 1.0), pose.get("glow", 0), pose.get("spin", 0)
    cx, cy = 13, 11 + bob
    if kind == "marsh":                                   # dripping tendrils
        for i, dx in enumerate((-5, -2, 1.5, 5)):
            sway = math.sin(i * 1.7 + bob * 2) * 2
            f.paint(f.limb(cx + dx, cy + 5, cx + dx + sway, cy + 13 + (i % 2) * 3, 1.5, 0.6), ("d", "e", "f"))
    elif kind == "ice":                                   # a ring of shards turning around it
        for i in range(6):
            a = i / 6 * math.tau + spin
            px, py = cx + math.cos(a) * 11.5, cy + math.sin(a) * 10
            f.paint(f.poly([(px - math.sin(a) * 1.8, py + math.cos(a) * 1.8),
                            (px + math.cos(a) * 3.5, py + math.sin(a) * 3.5),
                            (px + math.sin(a) * 1.8, py - math.cos(a) * 1.8)]), ("d", "e", "f"))
    else:                                                 # watcher: small stone wings
        for side, flap in ((-1, pose.get("flap", 0)), (1, -pose.get("flap", 0))):
            f.paint(f.poly([(cx + side * 6, cy - 2), (cx + side * 13, cy - 7 + flap * 3), (cx + side * 12, cy + 1),
                            (cx + side * 7, cy + 3)]), ("d", "e", "f"))
    f.paint(f.ellipse(cx, cy, 8.5, 8.5), ("a", "b", "c"), depth=2)
    if kind == "watcher":                                 # a gold band round the eye
        for t in range(0, 360, 6):
            f.set(cx + math.cos(math.radians(t)) * 7.2 + 1.5, cy + math.sin(math.radians(t)) * 7.2, "g")
    if lid > 0:
        white = f.ellipse(cx + 1.5, cy, 5.6, max(0.6, 5.6 * lid))
        f.fill(white, "m")
        f.fill(f.ellipse(cx + 2.5, cy, 3.2, max(0.5, 3.2 * lid)), "y" if glow else "k")
        f.fill(f.ellipse(cx + 3, cy, 1.2 if glow else 1.5, max(0.4, 2.0 * lid)), "o")
        f.set(cx + 0.5, cy - 2 * lid, "m")
    else:
        f.line((cx - 3, cy), (cx + 6, cy), "a")
    f.outline()
    return f


EYE_POSES = {
    "move": [dict(bob=0, spin=0, flap=0), dict(bob=-1, spin=0.35, flap=1), dict(bob=-1.5, spin=0.7, flap=0),
             dict(bob=-1, spin=1.05, flap=-1)],
    "windup": [dict(glow=1, lid=1.0, spin=1.4), dict(glow=1, lid=1.0, bob=1, spin=1.8, flap=1)],
    "attack": [dict(glow=1, lid=0.6, bob=-1, spin=2.2), dict(lid=0.8, spin=2.6, flap=-1)],
    "hurt": [dict(lid=0, bob=1)],
}
MARSH_EYE = {"o": INK, "a": (40, 60, 52), "b": (70, 104, 80), "c": (120, 156, 110), "d": (30, 70, 60),
             "e": (50, 120, 96), "f": (100, 190, 150), "m": (230, 236, 200), "k": (200, 160, 60), "y": (255, 240, 140)}
ICE_EYE = {"o": INK, "a": (40, 56, 100), "b": (76, 104, 160), "c": (140, 176, 220), "d": (90, 160, 210),
           "e": (150, 210, 240), "f": (230, 250, 255), "m": (240, 246, 255), "k": (70, 130, 220), "y": (180, 240, 255)}
WATCHER_EYE = {"o": INK, "a": (44, 30, 74), "b": (80, 60, 120), "c": (130, 110, 170), "d": (60, 50, 80),
               "e": (100, 90, 120), "f": (150, 140, 170), "g": (230, 180, 80), "m": (244, 236, 255),
               "k": (180, 60, 140), "y": (255, 150, 220)}


# ===================================================================== armed warrior (36 x 40), walker


def warrior(pose, kit):
    f = Figure(36, 40)
    step, bob, swing = pose.get("step", 0), pose.get("bob", 0), pose.get("swing", "rest")
    hunch = 2 if kit == "bog" else 0
    hip = (15, 26 + bob)
    sh = (16 + hunch, 15 + bob + hunch)
    back_sh = (12 + hunch, 15 + bob + hunch)
    # the back arm and leg first
    f.paint(f.limb(hip[0] - 1, hip[1], 12 - step * 3, 37, 2.6, 2.0), ("a", "a", "b"))
    f.paint(f.ellipse(12 - step * 3, 38, 3.4, 1.8), ("w", "w", "x") if kit == "bog" else ("d", "d", "e"))
    f.paint(f.limb(back_sh[0], back_sh[1], back_sh[0] - 2 - step, back_sh[1] + 9, 2.2, 1.8), ("a", "a", "b"))
    f.paint(f.limb(hip[0] + 1, hip[1], 17 + step * 3, 37, 2.8, 2.1), ("a", "b", "c"))
    f.paint(f.ellipse(18 + step * 3, 38, 3.6, 1.8), ("w", "w", "x") if kit == "bog" else ("d", "d", "e"))
    if kit == "bog":                                      # a hunched lump of mud with moss hanging off it
        f.paint(f.ellipse(15 + hunch, 20 + bob, 8.5, 9), ("a", "b", "c"), depth=2)
        for mx in (9, 12, 16, 20):
            f.fill(f.limb(mx + hunch, 13 + bob, mx + hunch - 1, 18 + bob + (mx % 3) * 2, 1.2, 0.6), "g", only_over="abc")
            f.set(mx + hunch, 13 + bob, "h")
    elif kit == "bark":                                   # armour of bark plates over a wooden body
        f.paint(f.ellipse(15, 20 + bob, 7, 8), ("a", "b", "c"), depth=2)
        for top in (13, 18, 23):
            f.paint(f.poly([(9, top + bob), (21, top + bob - 1), (21, top + bob + 4), (9, top + bob + 5)]),
                    ("d", "e", "f"))
        f.fill(f.ellipse(15, 27 + bob, 7, 1.4), "g")
    else:                                                 # sentinel: a breastplate with a gold edge
        f.paint(f.ellipse(15, 20 + bob, 7, 8), ("a", "b", "c"), depth=2)
        f.paint(f.poly([(8, 13 + bob), (22, 13 + bob), (21, 25 + bob), (15, 28 + bob), (9, 25 + bob)]),
                ("d", "e", "f"), depth=2)
        f.line((9, 13 + bob), (21, 13 + bob), "g")
        f.line((15, 14 + bob), (15, 27 + bob), "g")
        f.paint(f.ellipse(9, 14 + bob, 3.6, 2.6), ("d", "e", "f"))
        f.paint(f.ellipse(21, 14 + bob, 3.6, 2.6), ("d", "e", "f"))
    hx, hy = 18 + hunch * 1.5, 8 + bob + hunch * 2
    if kit == "bog":
        f.paint(f.ellipse(hx, hy, 4.8, 4.4), ("a", "b", "c"))
        f.fill(f.ellipse(hx - 1, hy - 3.5, 4, 1.4), "g", only_over="abc")
    elif kit == "bark":
        f.paint(f.ellipse(hx, hy, 4.4, 4.6), ("a", "b", "c"))
        f.paint(f.poly([(hx - 5, hy - 1), (hx - 1, hy - 7), (hx + 5, hy - 2), (hx + 5, hy + 1), (hx - 5, hy + 1)]),
                ("d", "e", "f"))
        for lx, ly in ((-4, -7), (-1, -9), (2, -8)):      # leaves on the helm
            f.paint(f.ellipse(hx + lx, hy + ly, 1.8, 1.2), ("g", "h", "h"))
    else:
        f.paint(f.poly([(hx - 5, hy + 3), (hx - 5, hy - 3), (hx, hy - 6), (hx + 5, hy - 3), (hx + 5, hy + 3)]),
                ("d", "e", "f"), depth=2)
        f.line((hx - 1, hy), (hx + 5, hy), "o")           # the visor slit
        for i in range(6):                                # the plume
            f.paint(f.ellipse(hx - 2 - i * 1.4, hy - 6 - math.sin(i / 2) * 2, 2.0, 1.6), ("p", "p", "q"))
        f.line((hx - 5, hy + 3), (hx + 5, hy + 3), "g")
    if not pose.get("hurt"):
        f.set(hx + 2, hy, "y")
        f.set(hx + 3, hy, "y")
    # the weapon arm: the hand moves, the weapon points along `angle`
    hand, angle = {"rest": ((23, 22 + bob), -1.1), "raise": ((11, 7 + bob), -2.5),
                   "strike": ((28, 19 + bob), -0.05 if kit != "bog" else 0.6)}[swing]
    length = {"bog": 11, "bark": 22, "sentinel": 22}[kit]
    tip = (hand[0] + math.cos(angle) * length, hand[1] + math.sin(angle) * length)
    butt = (hand[0] - math.cos(angle) * (3 if kit == "bog" else 8), hand[1] - math.sin(angle) * (3 if kit == "bog" else 8))
    f.paint(f.limb(sh[0], sh[1], hand[0], hand[1], 2.4, 2.0), ("a", "b", "c"))
    if kit == "bog":                                      # a knotted club
        f.paint(f.limb(butt[0], butt[1], tip[0], tip[1], 1.4, 3.2), ("x", "w", "w"))
        f.set(tip[0] - 1, tip[1] - 1, "c")
    else:
        f.line(butt, tip, "w")
        f.line((butt[0] + 0.6, butt[1] + 0.6), (tip[0] + 0.6, tip[1] + 0.6), "x")
        ux, uy = math.cos(angle), math.sin(angle)
        if kit == "bark":                                 # a leaf-shaped spear head
            f.paint(f.poly([(tip[0] - uy * 1.8, tip[1] + ux * 1.8), (tip[0] + ux * 6, tip[1] + uy * 6),
                            (tip[0] + uy * 1.8, tip[1] - ux * 1.8)]), ("s", "t", "t"))
        else:                                             # a halberd: spike and axe blade
            f.line(tip, (tip[0] + ux * 5, tip[1] + uy * 5), "t")
            f.paint(f.poly([(tip[0] - ux * 1, tip[1] - uy * 1), (tip[0] - ux * 1 + uy * 5, tip[1] - uy * 1 - ux * 5),
                            (tip[0] + ux * 4 + uy * 6, tip[1] + uy * 4 - ux * 6), (tip[0] + ux * 3, tip[1] + uy * 3)]),
                    ("s", "t", "t"))
    f.paint(f.ellipse(hand[0], hand[1], 2.2, 2.2), ("a", "b", "c"))
    f.outline()
    return f


WARRIOR_POSES = {
    "move": [dict(step=1), dict(step=0, bob=-1), dict(step=-1), dict(step=0, bob=-1)],
    "windup": [dict(swing="raise", step=-0.5), dict(swing="raise", step=-0.8, bob=1)],
    "attack": [dict(swing="strike", step=1, bob=1), dict(swing="strike", step=1.2, bob=1)],
    "hurt": [dict(hurt=True, step=-1, bob=1)],
}
BOGMAN = {"o": INK, "a": (40, 34, 28), "b": (74, 62, 44), "c": (120, 104, 70), "g": (60, 120, 70),
          "h": (130, 200, 110), "w": (90, 64, 40), "x": (54, 36, 26), "y": (230, 255, 120)}
BARK_KNIGHT = {"o": INK, "a": (54, 32, 30), "b": (96, 60, 46), "c": (150, 100, 70), "d": (70, 40, 34),
               "e": (120, 76, 54), "f": (182, 126, 86), "g": (200, 120, 50), "h": (250, 190, 90),
               "w": (110, 76, 44), "x": (60, 40, 26), "s": (110, 120, 120), "t": (220, 226, 220), "y": (255, 200, 80)}
SENTINEL = {"o": INK, "a": (30, 22, 44), "b": (56, 44, 76), "c": (96, 82, 120), "d": (70, 64, 96),
            "e": (130, 124, 160), "f": (210, 206, 230), "g": (230, 180, 80), "p": (150, 30, 70), "q": (220, 70, 110),
            "w": (120, 84, 44), "x": (70, 46, 24), "s": (130, 130, 150), "t": (240, 240, 250), "y": (160, 220, 255)}


# ========================================================================== bird (42 x 28), swooper


def bird(pose, kind):
    f = Figure(42, 28)
    flap, bob, claws, dive = pose.get("flap", 0), pose.get("bob", 0), pose.get("claws", 0), pose.get("dive", 0)
    cx, cy = 20, 13 + bob + dive

    def wing(shoulder_x, reach, near):
        tip_y = cy - 12 + flap * 18 - dive * 2
        tip = (cx + shoulder_x - reach - dive * 3, tip_y)
        pts = [(cx + shoulder_x + 4, cy - 2), tip, (cx + shoulder_x - reach * 0.55, cy + 3 + flap * 4),
               (cx + shoulder_x - 3, cy + 3)]
        ramp = ("d", "e", "f") if near else ("d", "d", "e")
        f.paint(f.poly(pts), ramp)
        if kind == "gargoyle":                            # the bones of a stone wing
            f.line((cx + shoulder_x + 2, cy - 1), tip, "a")
            f.line((cx + shoulder_x + 1, cy), (cx + shoulder_x - reach * 0.55, cy + 3 + flap * 4), "a")
        else:                                             # feathers along the trailing edge
            for k in range(1, 5):
                t = k / 5
                x = tip[0] + (pts[2][0] - tip[0]) * t
                y = tip[1] + (pts[2][1] - tip[1]) * t
                f.set(x, y, "o")
                f.set(x + 1, y - 1, "f" if near else "e")

    wing(-1, 9, False)
    if kind == "kite":                                    # a long forked tail
        f.paint(f.poly([(cx - 6, cy - 1), (cx - 18, cy - 4), (cx - 14, cy + 1), (cx - 18, cy + 5), (cx - 6, cy + 2)]),
                ("d", "e", "f"))
    elif kind == "owl":
        f.paint(f.poly([(cx - 6, cy - 1), (cx - 13, cy - 1), (cx - 12, cy + 4), (cx - 6, cy + 3)]), ("d", "e", "f"))
    else:                                                 # gargoyle: a whip tail with a spade
        f.paint(f.limb(cx - 6, cy + 1, cx - 15, cy + 4 - flap * 2, 1.4, 0.8), ("a", "b", "c"))
        f.paint(f.poly([(cx - 15, cy + 2 - flap * 2), (cx - 19, cy + 4 - flap * 2), (cx - 15, cy + 6 - flap * 2)]),
                ("a", "b", "c"))
    if claws:
        for dx in (-1, 3):
            f.paint(f.limb(cx + dx, cy + 3, cx + dx + 2, cy + 7 + claws, 1.1, 0.8), ("k", "k", "k"))
            f.set(cx + dx + 3, cy + 8 + claws, "k")
    f.paint(f.ellipse(cx, cy, 8 if kind != "owl" else 7.5, 5 if kind != "owl" else 6), ("a", "b", "c"), depth=2)
    f.fill(f.ellipse(cx + 2, cy + 2.5, 5, 2.2), "g", only_over="abc")
    hx, hy = cx + 8 - (2 if kind == "owl" else 0), cy - 3
    f.paint(f.ellipse(hx, hy, 4.5 if kind != "owl" else 5.5, 4 if kind != "owl" else 5), ("a", "b", "c"))
    if kind == "owl":
        for ex in (hx - 2, hx + 2):
            f.fill(f.ellipse(ex, hy, 1.8, 1.8), "m")
            f.set(ex + 0.5, hy, "o" if not pose.get("hurt") else "a")
        for side in (-1, 1):                              # ear tufts
            f.paint(f.poly([(hx + side * 2 - 1.5, hy - 4), (hx + side * 4, hy - 8), (hx + side * 3.5, hy - 3)]),
                    ("a", "b", "c"))
        f.paint(f.poly([(hx - 0.8, hy + 1), (hx + 1.6, hy + 1), (hx + 0.4, hy + 3.5)]), ("k", "k", "k"))
    else:
        f.paint(f.poly([(hx + 3, hy - 1.5), (hx + 8, hy + 0.5), (hx + 3, hy + 2)]), ("k", "k", "k"))
        if kind == "gargoyle":                            # horns
            f.paint(f.poly([(hx - 3, hy - 3), (hx - 6, hy - 8), (hx - 1, hy - 3.5)]), ("m", "m", "m"))
            f.paint(f.poly([(hx, hy - 3.5), (hx, hy - 8.5), (hx + 2, hy - 3)]), ("m", "m", "m"))
        else:                                             # a crest of flame-coloured feathers
            for i in range(3):
                f.paint(f.poly([(hx - 2 - i * 2, hy - 2), (hx - 5 - i * 2.5, hy - 6 + i), (hx - i * 2, hy - 3)]),
                        ("g", "h", "h"))
        if pose.get("hurt"):
            f.line((hx + 1, hy - 1), (hx + 3, hy - 1), "o")
        else:
            f.set(hx + 1, hy - 1, "y")
            f.set(hx + 2, hy - 1, "y")
    wing(2, 14, True)
    f.outline()
    return f


BIRD_POSES = {
    "move": [dict(flap=0), dict(flap=0.5, bob=1), dict(flap=1, bob=1), dict(flap=0.5)],
    "windup": [dict(flap=-0.15, claws=1, bob=-1), dict(flap=-0.2, claws=2, bob=-2)],
    "attack": [dict(flap=0.9, dive=2, claws=2), dict(flap=0.7, dive=3, claws=2)],
    "hurt": [dict(hurt=True, flap=0.3, bob=1)],
}
EMBER_KITE = {"o": INK, "a": (70, 30, 30), "b": (140, 60, 40), "c": (210, 110, 60), "d": (60, 26, 36),
              "e": (120, 50, 50), "f": (200, 100, 70), "g": (240, 170, 80), "h": (255, 230, 150), "k": (230, 190, 80),
              "y": (255, 240, 160)}
FROST_OWL = {"o": INK, "a": (90, 104, 140), "b": (160, 176, 210), "c": (230, 236, 250), "d": (70, 84, 120),
             "e": (130, 150, 190), "f": (210, 222, 246), "g": (250, 252, 255), "k": (230, 190, 90),
             "m": (250, 220, 120)}
GARGOYLE = {"o": INK, "a": (46, 40, 60), "b": (84, 78, 100), "c": (130, 124, 146), "d": (40, 34, 56),
            "e": (70, 62, 92), "f": (110, 100, 136), "g": (100, 92, 120), "k": (200, 150, 70), "m": (230, 186, 90),
            "y": (255, 90, 120)}


# ========================================================================= seed spitter (26 x 32), shooter


def spitter(pose):
    f = Figure(26, 32)
    lean, jaw, seed, puff = pose.get("lean", 0), pose.get("jaw", 0), pose.get("seed", 0), pose.get("puff", 0)
    for side, tilt in ((-1, 0.2), (1, -0.1)):             # two broad leaves on the ground
        f.paint(f.poly([(12, 31), (12 + side * 11, 27 - tilt * 6), (12 + side * 8, 31.5)]), ("d", "e", "f"))
        f.line((12, 31), (12 + side * 9, 28.5), "d")
    stem = [(12, 31), (8, 25), (9, 18), (12 + lean, 13)]
    for (x1, y1), (x2, y2) in zip(stem, stem[1:]):
        f.paint(f.limb(x1, y1, x2, y2, 2.0, 1.8), ("d", "e", "f"))
    hx, hy = 13 + lean * 1.5, 9
    f.paint(f.ellipse(hx, hy, 7, 6), ("a", "b", "c"), depth=2)
    for sx, sy in ((-4, -2), (-1, -4), (-5, 2)):
        f.fill(f.ellipse(hx + sx, hy + sy, 1.1, 0.9), "h", only_over="bc")
    mouth = f.poly([(hx + 1, hy - 1 - jaw), (hx + 8, hy - 2 - jaw * 1.5), (hx + 8, hy + 2 + jaw), (hx + 1, hy + 2)])
    f.fill(mouth, "p")
    for k in range(3):                                    # teeth
        f.set(hx + 3 + k * 2, hy - 1 - jaw - k * 0.4, "m")
        f.set(hx + 3 + k * 2, hy + 1 + jaw * 0.8, "m")
    if seed:
        f.fill(f.ellipse(hx + 5, hy + 0.5, 1.8, 1.6), "g")
    if pose.get("hurt"):
        f.line((hx - 3, hy - 3), (hx - 1, hy - 2), "o")
    else:
        f.set(hx - 2, hy - 2, "y")
    for i in range(puff):
        f.set(hx + 10 + i * 2, hy - 2 - i, "k")
    f.outline()
    return f


SPITTER_POSES = {
    "move": [dict(lean=-0.5), dict(lean=0.5)],
    "windup": [dict(lean=-1.5, jaw=1, seed=1), dict(lean=-2, jaw=2, seed=1)],
    "attack": [dict(lean=1.5, jaw=3, puff=2), dict(lean=1, jaw=2, puff=3)],
    "hurt": [dict(hurt=True, lean=-2)],
}
SEED_SPITTER = {"o": INK, "a": (110, 40, 30), "b": (180, 80, 40), "c": (240, 150, 70), "d": (60, 64, 30),
                "e": (100, 110, 46), "f": (160, 166, 76), "g": (240, 200, 90), "h": (255, 220, 140),
                "k": (230, 210, 150), "m": (250, 240, 210), "p": (60, 14, 24), "y": (255, 240, 120)}


# ============================================================================== wolf (46 x 28), charger


def wolf(pose, kind):
    f = Figure(46, 28)
    stride, bob, dip, stretch = pose.get("stride", 0), pose.get("bob", 0), pose.get("dip", 0), pose.get("stretch", 0)
    by = 14 + bob
    for hx, s in ((10, -1), (26, 1)):                     # far legs
        f.paint(f.limb(hx, by + 3, hx + s * stride * 3 - stretch * s, 27, 1.8, 1.2), ("a", "a", "b"))
    tail_end = (2 - stretch * 2, by - 6 + bob * 2 + stretch)
    f.paint(f.limb(8, by - 1, tail_end[0], tail_end[1], 2.6, 1.6), ("a", "b", "c"))
    f.paint(f.ellipse(17, by, 11 + stretch, 5.5), ("a", "b", "c"), depth=2)
    f.paint(f.ellipse(27 + stretch, by - 1, 6.5, 6.5), ("a", "b", "c"), depth=2)
    f.fill(f.ellipse(18, by + 3.5, 8, 1.8), "d", only_over="abc")
    if kind == "gale":                                    # a mane of wind-blown streaks
        for i in range(5):
            x = 26 - i * 3.5
            f.paint(f.poly([(x + 2, by - 5), (x - 4, by - 8 - (i % 2) * 2), (x - 1, by - 4)]), ("g", "h", "h"))
    else:                                                 # spikes of ice along the spine
        for i, tall in enumerate((5, 7, 6, 4, 3)):
            x = 26 - i * 4
            f.paint(f.poly([(x - 1.8, by - 4), (x - 0.5, by - 5 - tall), (x + 1.6, by - 4)]), ("g", "h", "h"))
    for hx, s in ((13, 1), (29, -1)):                     # near legs
        f.paint(f.limb(hx, by + 3, hx + s * stride * 3 + stretch * (1 if hx > 20 else -1) * 2, 27, 2.0, 1.4),
                ("a", "b", "c"))
    hx, hy = 34 + stretch * 1.5, by - 4 + dip
    f.paint(f.poly([(hx - 5, hy - 4), (hx + 2, hy - 4), (hx + 10, hy + 1), (hx + 9, hy + 3), (hx + 1, hy + 4),
                    (hx - 5, hy + 3)]), ("a", "b", "c"), depth=2)
    for ex in (hx - 4, hx - 1):                           # ears
        f.paint(f.poly([(ex - 1.5, hy - 3), (ex, hy - 8), (ex + 1.5, hy - 3)]), ("a", "b", "c"))
    f.set(hx + 9, hy + 1, "o")
    if pose.get("hurt"):
        f.line((hx, hy - 1), (hx + 2, hy - 1), "o")
    else:
        f.set(hx + 1, hy - 1, "y")
        f.set(hx + 2, hy - 1, "y")
    if pose.get("snarl"):
        f.line((hx + 3, hy + 3), (hx + 9, hy + 2), "o")
        f.set(hx + 5, hy + 3.5, "m")
        f.set(hx + 7, hy + 3, "m")
    f.outline()
    return f


WOLF_POSES = {
    "move": [dict(stride=1), dict(stride=0, bob=-1), dict(stride=-1), dict(stride=0, bob=-1)],
    "windup": [dict(dip=3, stride=-0.5, snarl=True, bob=1), dict(dip=4, stride=-0.8, snarl=True, bob=2)],
    "attack": [dict(stretch=2, stride=1.4, snarl=True), dict(stretch=2, stride=-1.4, snarl=True, bob=-1)],
    "hurt": [dict(hurt=True, dip=-1, stride=0.5)],
}
GALE_WOLF = {"o": INK, "a": (50, 36, 60), "b": (96, 74, 104), "c": (150, 126, 150), "d": (190, 170, 180),
             "g": (220, 120, 60), "h": (255, 190, 110), "m": (250, 246, 230), "y": (255, 214, 64)}
RIME_WOLF = {"o": INK, "a": (70, 86, 120), "b": (140, 160, 196), "c": (214, 226, 244), "d": (240, 246, 255),
             "g": (100, 180, 220), "h": (210, 244, 255), "m": (250, 250, 255), "y": (120, 220, 255)}


# ============================================================================ vault mimic (26 x 24), hopper


def mimic(pose):
    f = Figure(26, 24)
    crouch, stretch, lid = pose.get("crouch", 0), pose.get("stretch", 0), pose.get("lid", 0.1)
    top = 12 + crouch - stretch * 2
    if stretch:                                           # stubby legs when it leaps
        for lx in (7, 18):
            f.paint(f.limb(lx, top + 9, lx + 1, 23, 1.6, 1.2), ("a", "a", "b"))
    box = f.poly([(3, top), (23, top), (23, top + 10), (3, top + 10)])
    f.paint(box, ("a", "b", "c"), depth=2)
    for x in (6, 19):
        f.fill({(x, y) for y in range(int(top), int(top + 10))} | {(x + 1, y) for y in range(int(top), int(top + 10))},
               "g")
    # the lid hinges at the back and opens upward
    a = -lid * 1.2
    hinge = (3, top)
    corners = [(0, 0), (20, 0), (20, -5), (0, -5)]
    lid_pts = [(hinge[0] + x * math.cos(a) - y * math.sin(a), hinge[1] + x * math.sin(a) + y * math.cos(a))
               for x, y in corners]
    if lid > 0.15:                                        # the mouth inside
        f.fill(f.poly([hinge, lid_pts[1], (23, top + 1)]), "p")
        for k in range(4):
            t = (k + 0.5) / 4
            f.set(hinge[0] + (lid_pts[1][0] - hinge[0]) * t, hinge[1] + (lid_pts[1][1] - hinge[1]) * t + 1, "m")
            f.set(5 + k * 5, top - 1, "m")
        if not pose.get("hurt"):
            f.set(12, top - 2 - lid * 2, "y")
            f.set(15, top - 2 - lid * 2, "y")
        if pose.get("tongue"):
            f.paint(f.limb(18, top, 24, top + 3, 1.5, 1.2), ("k", "k", "k"))
    f.paint(f.poly(lid_pts), ("a", "b", "c"))
    f.fill(f.limb(lid_pts[0][0], lid_pts[0][1], lid_pts[1][0], lid_pts[1][1], 0.6), "h")
    f.paint(f.ellipse(13, top + 2, 2, 2.2), ("g", "h", "h"))             # the lock
    f.set(13, top + 2.5, "o")
    f.outline()
    return f


MIMIC_POSES = {
    "move": [dict(crouch=0, lid=0.1), dict(crouch=1, lid=0.25)],
    "windup": [dict(crouch=3, lid=0.4), dict(crouch=4, lid=0.6)],
    "attack": [dict(stretch=2, lid=1.0, tongue=True), dict(stretch=3, lid=1.1, tongue=True)],
    "hurt": [dict(hurt=True, crouch=2, lid=0.2)],
}
VAULT_MIMIC = {"o": INK, "a": (60, 34, 30), "b": (110, 66, 44), "c": (160, 104, 66), "g": (190, 140, 60),
               "h": (250, 210, 120), "k": (210, 70, 100), "m": (250, 246, 230), "p": (30, 8, 18), "y": (255, 120, 80)}


# ================================================================================ the mini-bosses (64 x 56)


def wyrm(pose):
    """The bog wyrm: a great eel-serpent risen from the slime, fins along its neck, a glowing throat."""
    f = Figure(64, 56)
    sway, rear, lunge = pose.get("sway", 0), pose.get("rear", 0), pose.get("lunge", 0)
    spine = []
    for i in range(10):
        t = i / 9
        x = 6 + t * 34 + math.sin(t * 5 + sway) * 4 * (1 - t) + lunge * t * t * 10 - rear * t * t * 8
        y = 52 - t * 36 - math.sin(t * math.pi) * 2 - rear * t * t * 4 + lunge * t * t * 6
        spine.append((x, y, 7.5 - t * 2.5))
    coil = f.ellipse(14, 50, 13, 5.5)
    f.paint(coil, ("a", "b", "c"), depth=2)
    body = union(*(f.limb(x1, y1, x2, y2, r1, r2) for (x1, y1, r1), (x2, y2, r2) in zip(spine, spine[1:])))
    f.paint(body, ("a", "b", "c"), depth=2)
    for (x, y, r) in spine[1:-1]:                         # belly plates and fins
        f.fill(f.ellipse(x + r * 0.6, y + 1, r * 0.45, 1.6), "d", only_over="abc")
        f.paint(f.poly([(x - r * 0.4, y - r + 1), (x - r * 0.9 - 2, y - r - 4), (x + 1, y - r + 0.5)]), ("g", "h", "h"))
    hx, hy, _ = spine[-1]
    jaw = pose.get("jaw", 0)
    f.paint(f.poly([(hx - 7, hy - 5), (hx + 4, hy - 7), (hx + 14, hy - 3), (hx + 13, hy + 1), (hx - 6, hy + 3)]),
            ("a", "b", "c"), depth=2)
    f.paint(f.poly([(hx - 5, hy + 2), (hx + 12, hy + 1 + jaw), (hx + 10, hy + 5 + jaw), (hx - 4, hy + 6)]),
            ("a", "b", "c"))
    if jaw:
        f.fill(f.poly([(hx, hy + 1), (hx + 12, hy + 0.5), (hx + 11, hy + 1 + jaw)]), "k")
        for k in range(4):
            f.set(hx + 3 + k * 2.5, hy + 1, "m")
    f.paint(f.poly([(hx - 6, hy - 5), (hx - 12, hy - 12), (hx - 2, hy - 6)]), ("g", "h", "h"))
    if pose.get("hurt"):
        f.line((hx + 3, hy - 4), (hx + 6, hy - 3), "o")
    else:
        f.fill(f.ellipse(hx + 4.5, hy - 3.5, 1.8, 1.3), "y")
    for i in range(pose.get("spit", 0)):
        f.fill(f.ellipse(hx + 16 + i * 4, hy + 2 + i, 1.8, 1.6), "k")
    f.outline()
    return f


WYRM_POSES = {
    "move": [dict(sway=0), dict(sway=1.5), dict(sway=3), dict(sway=4.5)],
    "windup": [dict(rear=1.5, jaw=2), dict(rear=2.2, jaw=3, sway=1)],
    "attack": [dict(lunge=1.2, jaw=4, spit=2), dict(lunge=1.5, jaw=3, spit=1)],
    "hurt": [dict(hurt=True, rear=1)],
}
BOG_WYRM = {"o": INK, "a": (20, 44, 44), "b": (40, 80, 72), "c": (80, 130, 106), "d": (170, 170, 110),
            "g": (60, 150, 120), "h": (140, 230, 180), "k": (160, 255, 150), "m": (240, 240, 220), "y": (255, 230, 90)}


def roc(pose):
    """The talon roc: a giant bird of the branches, wings folded in its walk and spread to strike."""
    f = Figure(64, 56)
    step, spread, peck, bob = pose.get("step", 0), pose.get("spread", 0), pose.get("peck", 0), pose.get("bob", 0)
    cx, cy = 28, 26 + bob
    for lx, s in ((24, -1), (32, 1)):                     # legs and talons
        foot = (lx + s * step * 4, 53)
        f.paint(f.limb(lx, cy + 8, foot[0], foot[1], 2.6, 1.8), ("k", "k", "l"))
        for k in (-3, 0, 3):
            f.line(foot, (foot[0] + k + 2, foot[1] + 2), "l")
    if spread:                                            # the far wing raised
        f.paint(f.poly([(cx - 2, cy - 6), (cx - 18, cy - 24 - spread * 4), (cx - 26, cy - 12), (cx - 10, cy + 4)]),
                ("d", "d", "e"))
    f.paint(f.poly([(cx - 10, cy - 2), (cx - 26, cy + 4), (cx - 22, cy + 8), (cx - 8, cy + 6)]), ("d", "e", "f"))
    f.paint(f.ellipse(cx, cy, 13, 11), ("a", "b", "c"), depth=3)
    f.fill(f.ellipse(cx + 5, cy + 4, 7, 6), "g", only_over="abc")
    for k in range(5):                                    # chest feathers
        f.set(cx + 2 + k * 2, cy + 3 + (k % 2) * 3, "h")
    if not spread:                                        # the near wing folded against the body
        f.paint(f.poly([(cx - 8, cy - 7), (cx + 6, cy - 5), (cx + 2, cy + 6), (cx - 18, cy + 9)]), ("d", "e", "f"),
                depth=2)
    hx, hy = cx + 12 + peck * 4, cy - 15 + peck * 6
    f.paint(f.limb(cx + 6, cy - 6, hx - 2, hy + 2, 5, 4), ("a", "b", "c"))
    f.paint(f.ellipse(hx, hy, 6, 5.5), ("a", "b", "c"), depth=2)
    for i in range(4):                                    # crest
        f.paint(f.poly([(hx - 3 - i, hy - 3), (hx - 9 - i * 2, hy - 9 + i * 2), (hx - 1 - i, hy - 5)]), ("g", "h", "h"))
    f.paint(f.poly([(hx + 4, hy - 2), (hx + 13, hy + 1), (hx + 11, hy + 5), (hx + 4, hy + 2)]), ("k", "k", "l"))
    f.line((hx + 4, hy + 1), (hx + 11, hy + 3), "o")
    if pose.get("hurt"):
        f.line((hx, hy - 2), (hx + 3, hy - 1), "o")
    else:
        f.fill(f.ellipse(hx + 1.5, hy - 1.5, 1.4, 1.4), "y")
        f.set(hx + 2, hy - 1.5, "o")
    if spread:                                            # the near wing spread
        f.paint(f.poly([(cx + 2, cy - 6), (cx - 12, cy - 30 - spread * 3), (cx - 22, cy - 18), (cx - 6, cy + 4)]),
                ("d", "e", "f"))
        for k in range(1, 5):
            t = k / 5
            f.set(cx - 12 + (-10) * t, cy - 30 - spread * 3 + 12 * t, "o")
    for i in range(pose.get("volley", 0)):
        f.paint(f.limb(hx + 14 + i * 4, hy - 4 + i * 4, hx + 18 + i * 4, hy - 5 + i * 4, 0.9, 0.6), ("g", "h", "h"))
    f.outline()
    return f


ROC_POSES = {
    "move": [dict(step=1), dict(step=0, bob=-1), dict(step=-1), dict(step=0, bob=-1)],
    "windup": [dict(spread=1, bob=-1), dict(spread=2, bob=-2)],
    "attack": [dict(peck=1, bob=1, volley=2), dict(peck=1.3, bob=1, volley=3)],
    "hurt": [dict(hurt=True, bob=1, peck=-0.5)],
}
TALON_ROC = {"o": INK, "a": (70, 36, 34), "b": (130, 70, 50), "c": (190, 120, 76), "d": (60, 30, 44),
             "e": (110, 56, 64), "f": (180, 100, 86), "g": (230, 150, 80), "h": (255, 214, 140), "k": (220, 170, 60),
             "l": (140, 100, 30), "y": (255, 250, 200)}


def troll(pose):
    """The rime troll: a hulking giant with a frozen beard and a club of ice."""
    f = Figure(64, 56)
    step, bob, swing, lean = pose.get("step", 0), pose.get("bob", 0), pose.get("swing", 0), pose.get("lean", 0)
    for lx, s in ((22, -1), (36, 1)):
        f.paint(f.limb(lx, 36 + bob, lx + s * step * 3, 52, 5.5, 4.5), ("a", "b", "c"), depth=2)
        f.paint(f.ellipse(lx + s * step * 3 + 1, 53, 6, 2.6), ("a", "b", "c"))
    cx = 29 + lean
    f.paint(f.limb(cx - 14, 20 + bob, cx - 16, 38 + bob, 5, 4.5), ("a", "a", "b"))          # back arm
    f.paint(f.ellipse(cx, 28 + bob, 16, 13), ("a", "b", "c"), depth=3)
    f.fill(f.ellipse(cx + 3, 33 + bob, 10, 6), "d", only_over="abc")
    hx, hy = cx + 7, 13 + bob + max(0, lean) * 0.5
    f.paint(f.ellipse(hx, hy, 7, 6.5), ("a", "b", "c"), depth=2)
    beard = f.poly([(hx - 4, hy + 2), (hx + 7, hy + 2), (hx + 5, hy + 12), (hx + 1, hy + 9), (hx - 2, hy + 13)])
    f.paint(beard, ("g", "h", "i"))
    f.paint(f.poly([(hx - 7, hy - 3), (hx - 3, hy - 9), (hx + 3, hy - 8), (hx + 6, hy - 5), (hx - 6, hy - 1)]),
            ("g", "h", "i"))
    f.fill(f.ellipse(hx + 4, hy - 1, 2.4, 1.4), "o")
    if not pose.get("hurt"):
        f.set(hx + 4, hy - 1, "y")
        f.set(hx + 5, hy - 1, "y")
    f.paint(f.poly([(hx + 6, hy + 1), (hx + 9, hy + 3), (hx + 6, hy + 4)]), ("a", "b", "c"))           # nose
    sh = (cx + 12, 21 + bob)
    hand, angle = {0: ((cx + 20, 34 + bob), -1.3), 1: ((cx + 2, 6 + bob), -2.6), 2: ((cx + 26, 40 + bob), 0.4)}[swing]
    tip = (hand[0] + math.cos(angle) * 18, hand[1] + math.sin(angle) * 18)
    f.paint(f.limb(sh[0], sh[1], hand[0], hand[1], 5, 4.5), ("a", "b", "c"), depth=2)
    f.paint(f.limb(hand[0], hand[1], tip[0], tip[1], 2.2, 5.5), ("j", "h", "i"))
    for k in range(3):
        a = angle + (k - 1) * 0.5
        f.paint(f.poly([(tip[0], tip[1]), (tip[0] + math.cos(a) * 6, tip[1] + math.sin(a) * 6),
                        (tip[0] + math.cos(a + 0.3) * 3, tip[1] + math.sin(a + 0.3) * 3)]), ("j", "h", "i"))
    f.paint(f.ellipse(hand[0], hand[1], 4.2, 4.2), ("a", "b", "c"))
    f.outline()
    return f


TROLL_POSES = {
    "move": [dict(step=1.5), dict(step=0, bob=-1), dict(step=-1.5), dict(step=0, bob=-1)],
    "windup": [dict(swing=1, lean=-2, bob=1), dict(swing=1, lean=-3, bob=2)],
    "attack": [dict(swing=2, lean=3, bob=2), dict(swing=2, lean=4, bob=3)],
    "hurt": [dict(hurt=True, lean=-3, bob=1)],
}
RIME_TROLL = {"o": INK, "a": (50, 60, 84), "b": (86, 100, 130), "c": (130, 146, 176), "d": (150, 160, 180),
              "g": (110, 150, 196), "h": (190, 220, 244), "i": (250, 252, 255), "j": (70, 130, 190),
              "y": (120, 230, 255)}


def wyvern(pose):
    """The gilded wyvern: a dragon of the crown, gold horns and violet wings, fire in its throat."""
    f = Figure(72, 56)
    step, bob, rear, breath = pose.get("step", 0), pose.get("bob", 0), pose.get("rear", 0), pose.get("breath", 0)
    cx, cy = 28, 32 + bob
    f.paint(f.poly([(cx - 4, cy - 6), (cx - 14, cy - 30 - rear * 4), (cx - 26, cy - 22), (cx - 30, cy - 8),
                    (cx - 10, cy + 2)]), ("d", "d", "e"))                                  # far wing
    for lx, s in ((22, -1), (34, 1)):
        f.paint(f.limb(lx, cy + 6, lx + s * step * 3, 52, 3.6, 2.6), ("a", "b", "c"), depth=2)
        f.paint(f.ellipse(lx + s * step * 3 + 2, 53, 4.4, 2.2), ("a", "b", "c"))
    tail = [(cx - 12, cy + 2), (cx - 22, cy + 6), (cx - 30, cy + 2 - step), (cx - 36, cy - 4)]
    for (x1, y1), (x2, y2) in zip(tail, tail[1:]):
        f.paint(f.limb(x1, y1, x2, y2, 4.5 - (x1 < cx - 20) * 2, 3 - (x1 < cx - 20) * 1.5), ("a", "b", "c"))
    f.paint(f.poly([(cx - 36, cy - 4), (cx - 40, cy - 9), (cx - 37, cy), (cx - 41, cy + 2)]), ("g", "h", "h"))
    f.paint(f.ellipse(cx, cy, 14, 9), ("a", "b", "c"), depth=3)
    f.fill(f.ellipse(cx + 4, cy + 4, 9, 3.5), "k", only_over="abc")
    for k in range(5):
        f.set(cx - 2 + k * 3, cy + 4, "l")
    neck = [(cx + 10, cy - 4), (cx + 16 - rear * 3, cy - 14 - rear * 3), (cx + 22 - rear * 2, cy - 20 - rear * 2)]
    for (x1, y1), (x2, y2) in zip(neck, neck[1:]):
        f.paint(f.limb(x1, y1, x2, y2, 5, 4), ("a", "b", "c"))
    hx, hy = neck[-1][0] + 4, neck[-1][1]
    jaw = 3 if breath else 0
    f.paint(f.poly([(hx - 6, hy - 4), (hx + 2, hy - 6), (hx + 12, hy - 2), (hx + 12, hy + 1), (hx - 4, hy + 3)]),
            ("a", "b", "c"), depth=2)
    f.paint(f.poly([(hx - 3, hy + 2), (hx + 10, hy + 1 + jaw), (hx + 8, hy + 4 + jaw), (hx - 3, hy + 5)]),
            ("a", "b", "c"))
    for hx2, tall in ((hx - 4, 9), (hx - 1, 7)):          # gold horns
        f.paint(f.poly([(hx2 - 1.5, hy - 4), (hx2 - 6, hy - 4 - tall), (hx2 + 1.5, hy - 4.5)]), ("g", "h", "h"))
    if pose.get("hurt"):
        f.line((hx + 2, hy - 3), (hx + 5, hy - 2), "o")
    else:
        f.fill(f.ellipse(hx + 3.5, hy - 2.5, 1.6, 1.1), "y")
    for i in range(breath):                               # fire
        r = 2 + i * 1.2
        f.fill(f.ellipse(hx + 14 + i * 4.5, hy + 2 + i, r, r * 0.8), "p" if i % 2 else "q")
        f.fill(f.ellipse(hx + 14 + i * 4.5, hy + 2 + i, r * 0.5, r * 0.4), "y")
    f.paint(f.poly([(cx - 2, cy - 6), (cx - 8, cy - 34 - rear * 4), (cx - 20, cy - 26), (cx - 24, cy - 10),
                    (cx - 6, cy + 2)]), ("d", "e", "f"))                                   # near wing
    f.line((cx - 2, cy - 6), (cx - 8, cy - 34 - rear * 4), "g")
    for k in (0.3, 0.6):
        f.line((cx - 3, cy - 5), (cx - 8 - 12 * k * 1.3, cy - 34 + 8 * k * 3 - rear * 4 * (1 - k)), "d")
    f.outline()
    return f


WYVERN_POSES = {
    "move": [dict(step=1), dict(step=0, bob=-1), dict(step=-1), dict(step=0, bob=-1)],
    "windup": [dict(rear=1.5, bob=-1), dict(rear=2.2, bob=-2)],
    "attack": [dict(breath=3, rear=0.5), dict(breath=4, rear=0.3)],
    "hurt": [dict(hurt=True, rear=1, bob=1)],
}
GILDED_WYVERN = {"o": INK, "a": (40, 26, 66), "b": (76, 52, 110), "c": (126, 100, 164), "d": (60, 24, 70),
                 "e": (110, 44, 110), "f": (170, 90, 160), "g": (200, 150, 60), "h": (250, 214, 120),
                 "k": (170, 140, 190), "l": (110, 84, 130), "p": (230, 90, 40), "q": (255, 170, 60),
                 "y": (255, 246, 190)}


# ============================================================================================ the roster


def tuning(name, behaviour, body, hp, defence, attack, contact, exp, gold, extra):
    """Enemy JSON in the shape of the roots enemies: the box and hitbox follow from the body size."""
    w, h = body
    data = {"schema": "faxanadu.enemy", "version": 1, "behaviour": behaviour, "name": name,
            "sprite": "", "box": {"offset_x": 0, "offset_y": 0, "width": max(8, w - 4), "height": max(6, h - 4)},
            "hitbox": {"offset_x": max(6, w - 6), "offset_y": 2, "width": max(8, w // 3), "height": max(6, h // 2)},
            "gravity": 10, "max_fall_speed": 200, "hurt_ticks": 12, "invuln_ticks": 18, "knockback_x": 40,
            "knockback_y": -48, "experience": exp, "gold": gold, "body_width": w, "body_height": h, "max_hp": hp,
            "defence": defence, "attack_power": attack, "contact_damage": contact}
    data.update(extra)
    return data


WALK = dict(patrol_speed=12, chase_speed=24, aggro_range=120, attack_range=12, windup_ticks=20, attack_ticks=8,
            recover_ticks=30)
GUARD = dict(patrol_speed=12, chase_speed=22, aggro_range=150, attack_range=26, windup_ticks=24, attack_ticks=10,
             recover_ticks=36)
HOP = dict(patrol_speed=14, chase_speed=30, aggro_range=150, attack_range=16, windup_ticks=16, attack_ticks=6,
           recover_ticks=30, hop_speed=108, hop_ticks=42)
SWOOP = dict(gravity=0, patrol_speed=20, chase_speed=20, aggro_range=150, attack_range=70, windup_ticks=22,
             attack_ticks=60, recover_ticks=50, swoop_speed=64, hurt_ticks=10, invuln_ticks=16, knockback_x=32,
             knockback_y=-24)
SHOOT_FLOAT = dict(gravity=0, patrol_speed=8, chase_speed=16, aggro_range=240, attack_range=180, windup_ticks=26,
                   attack_ticks=6, recover_ticks=80, keep_distance=90, shot_speed=38, shot_aim=True, shot_ticks=140,
                   shot_size=6)
SHOOT_ROOTED = dict(patrol_speed=0, chase_speed=12, aggro_range=220, attack_range=150, windup_ticks=24,
                    attack_ticks=6, recover_ticks=70, keep_distance=60, shot_speed=26, shot_lift=44, shot_gravity=2,
                    shot_ticks=160, shot_size=6)
CHARGE = dict(patrol_speed=12, chase_speed=24, aggro_range=200, attack_range=110, windup_ticks=32, attack_ticks=50,
              recover_ticks=46, charge_speed=84, knockback_x=48)


def boss(moves, minion=None, shot=None):
    extra = dict(patrol_speed=8, chase_speed=16, aggro_range=240, attack_range=40, windup_ticks=32, attack_ticks=14,
                 recover_ticks=40, armoured=True, bread_chance_pct=100, knockback_x=48, moves=moves)
    extra.update(shot or dict(shot_speed=40, shot_aim=True, shot_ticks=140, shot_size=8))
    if minion:
        extra.update(minion=minion + ".json", max_minions=2)
    return extra


ROSTER = {
    # ---- lower trunk
    "bog_slug": (lambda p: slug(p, "spots"), BOG_SLUG, SLUG_POSES, (32, 18), {"move": 10, "windup": 8, "attack": 5},
                 dict(light={"x": 14, "y": 10, "radius": 22, "color": [90, 230, 170], "glow": 30, "flicker": 4}),
                 tuning("Bog Slug", "walker", (24, 12), 5, 1, 3, 2, 140, 14, dict(WALK, patrol_speed=8, chase_speed=16,
                                                                                    bread_chance_pct=10))),
    "bog_toad": (toad, BOG_TOAD, TOAD_POSES, (30, 24), {"move": 24, "windup": 8, "attack": 8}, {},
                 tuning("Bog Toad", "hopper", (22, 18), 5, 1, 3, 2, 170, 18, dict(HOP, bread_chance_pct=15))),
    "marsh_eye": (lambda p: eye(p, "marsh"), MARSH_EYE, EYE_POSES, (28, 28), {"move": 10, "windup": 10, "attack": 6},
                  dict(light={"x": 15, "y": 11, "radius": 30, "color": [230, 200, 90], "glow": 40, "flicker": 6}),
                  tuning("Marsh Eye", "shooter", (16, 16), 4, 0, 3, 1, 200, 20, SHOOT_FLOAT)),
    "bogman": (lambda p: warrior(p, "bog"), BOGMAN, WARRIOR_POSES, (36, 40), {"move": 10, "windup": 10, "attack": 6},
               {}, tuning("Bogman", "walker", (18, 32), 8, 2, 4, 2, 260, 28, dict(GUARD, bread_chance_pct=25))),
    "bog_wyrm": (wyrm, BOG_WYRM, WYRM_POSES, (64, 56), {"move": 12, "windup": 12, "attack": 6},
                 dict(light={"x": 44, "y": 18, "radius": 44, "color": [140, 255, 160], "glow": 50, "flicker": 6}),
                 tuning("Bog Wyrm", "walker", (44, 46), 40, 2, 5, 2, 900, 200,
                        boss([dict(name="bite", kind="strike", windup=30, active=12, recover=40, max_range=56),
                              dict(name="spit", kind="fire", windup=30, active=6, recover=50, min_range=56, count=3),
                              dict(name="thrash", kind="wave", windup=34, active=6, recover=50, min_range=40,
                                   speed=46)], minion="bog_slug"))),
    # ---- branches
    "ember_kite": (lambda p: bird(p, "kite"), EMBER_KITE, BIRD_POSES, (42, 28), {"move": 6, "windup": 6}, {},
                   tuning("Ember Kite", "swooper", (20, 14), 6, 1, 4, 2, 300, 30, dict(SWOOP, swoop_speed=72))),
    "bark_knight": (lambda p: warrior(p, "bark"), BARK_KNIGHT, WARRIOR_POSES, (36, 40),
                    {"move": 10, "windup": 10, "attack": 5}, {},
                    tuning("Bark Knight", "walker", (18, 32), 12, 3, 5, 2, 420, 44,
                           dict(GUARD, attack_range=32, bread_chance_pct=25))),
    "seed_spitter": (spitter, SEED_SPITTER, SPITTER_POSES, (26, 32), {"move": 20, "windup": 12, "attack": 8}, {},
                     tuning("Seed Spitter", "shooter", (16, 26), 8, 1, 4, 1, 320, 32,
                            dict(SHOOT_ROOTED, bread_chance_pct=15))),
    "gale_wolf": (lambda p: wolf(p, "gale"), GALE_WOLF, WOLF_POSES, (46, 28), {"move": 6, "windup": 8, "attack": 4}, {},
                  tuning("Gale Wolf", "charger", (32, 20), 10, 2, 5, 2, 400, 40, dict(CHARGE, bread_chance_pct=25))),
    "talon_roc": (roc, TALON_ROC, ROC_POSES, (64, 56), {"move": 10, "windup": 12, "attack": 6}, {},
                  tuning("Talon Roc", "walker", (40, 48), 56, 3, 6, 3, 1400, 300,
                         boss([dict(name="peck", kind="strike", windup=28, active=12, recover=40, max_range=56),
                               dict(name="swoop", kind="leap", windup=26, active=70, recover=40, min_range=50,
                                    max_range=180, speed=56, lift=130, damage_bonus=1),
                               dict(name="feathers", kind="fire", windup=30, active=6, recover=50, min_range=60,
                                    count=3)]))),
    # ---- high boughs
    "frost_slug": (lambda p: slug(p, "crystals"), FROST_SLUG, SLUG_POSES, (32, 18),
                   {"move": 10, "windup": 8, "attack": 5}, {},
                   tuning("Frost Slug", "walker", (24, 12), 14, 4, 6, 3, 520, 50,
                          dict(WALK, patrol_speed=8, chase_speed=16, bread_chance_pct=15))),
    "frost_owl": (lambda p: bird(p, "owl"), FROST_OWL, BIRD_POSES, (42, 28), {"move": 7, "windup": 6}, {},
                  tuning("Frost Owl", "swooper", (20, 16), 12, 2, 6, 3, 560, 56, dict(SWOOP, swoop_speed=70))),
    "ice_eye": (lambda p: eye(p, "ice"), ICE_EYE, EYE_POSES, (28, 28), {"move": 8, "windup": 10, "attack": 6},
                dict(light={"x": 15, "y": 11, "radius": 30, "color": [150, 220, 255], "glow": 40, "flicker": 4}),
                tuning("Ice Eye", "shooter", (16, 16), 10, 2, 6, 2, 600, 60, dict(SHOOT_FLOAT, shot_speed=44))),
    "rime_wolf": (lambda p: wolf(p, "rime"), RIME_WOLF, WOLF_POSES, (46, 28), {"move": 6, "windup": 8, "attack": 4}, {},
                  tuning("Rime Wolf", "charger", (32, 20), 16, 3, 7, 3, 640, 64,
                         dict(CHARGE, charge_speed=92, bread_chance_pct=25))),
    "rime_troll": (troll, RIME_TROLL, TROLL_POSES, (64, 56), {"move": 14, "windup": 12, "attack": 6}, {},
                   tuning("Rime Troll", "walker", (44, 50), 60, 5, 8, 3, 2000, 420,
                          boss([dict(name="club", kind="strike", windup=34, active=14, recover=40, max_range=60),
                                dict(name="quake", kind="wave", windup=32, active=6, recover=50, min_range=40,
                                     speed=50),
                                dict(name="leap", kind="leap", windup=28, active=70, recover=40, min_range=60,
                                     max_range=170, speed=44, lift=110, damage_bonus=2)]))),
    # ---- crown
    "gilded_gargoyle": (lambda p: bird(p, "gargoyle"), GARGOYLE, BIRD_POSES, (42, 28), {"move": 6, "windup": 6}, {},
                        tuning("Gilded Gargoyle", "swooper", (20, 14), 18, 5, 8, 3, 800, 80,
                               dict(SWOOP, swoop_speed=76))),
    "vault_sentinel": (lambda p: warrior(p, "sentinel"), SENTINEL, WARRIOR_POSES, (36, 40),
                       {"move": 10, "windup": 10, "attack": 5}, {},
                       tuning("Vault Sentinel", "walker", (18, 32), 24, 6, 8, 3, 960, 100,
                              dict(GUARD, attack_range=34, bread_chance_pct=30))),
    "watcher_eye": (lambda p: eye(p, "watcher"), WATCHER_EYE, EYE_POSES, (28, 28),
                    {"move": 8, "windup": 10, "attack": 6},
                    dict(light={"x": 15, "y": 11, "radius": 30, "color": [255, 140, 220], "glow": 40, "flicker": 4}),
                    tuning("Watcher Eye", "shooter", (16, 16), 16, 4, 8, 2, 880, 90,
                           dict(SHOOT_FLOAT, shot_speed=48, recover_ticks=64))),
    "vault_mimic": (mimic, VAULT_MIMIC, MIMIC_POSES, (26, 24), {"move": 24, "windup": 8, "attack": 8}, {},
                    tuning("Vault Mimic", "hopper", (22, 16), 22, 6, 8, 3, 1000, 240,
                           dict(HOP, bread_chance_pct=40, hop_speed=116))),
    "gilded_wyvern": (wyvern, GILDED_WYVERN, WYVERN_POSES, (72, 56), {"move": 12, "windup": 12, "attack": 6},
                      dict(light={"x": 60, "y": 14, "radius": 46, "color": [255, 170, 80], "glow": 50, "flicker": 10}),
                      tuning("Gilded Wyvern", "walker", (48, 46), 60, 8, 8, 4, 3000, 600,
                             boss([dict(name="bite", kind="strike", windup=30, active=12, recover=40, max_range=60),
                                   dict(name="breath", kind="fire", windup=34, active=6, recover=50, min_range=56,
                                        count=4),
                                   dict(name="charge", kind="charge", windup=30, active=60, recover=60,
                                        min_range=70, speed=88)], minion="gilded_gargoyle"))),
}

BIOME_ENEMIES = {
    "lower_trunk": dict(ground=["bog_slug", "bog_toad", "bogman"], air=["marsh_eye"], boss="bog_wyrm"),
    "branches": dict(ground=["bark_knight", "seed_spitter", "gale_wolf"], air=["ember_kite"], boss="talon_roc"),
    "high_boughs": dict(ground=["frost_slug", "rime_wolf"], air=["frost_owl", "ice_eye"], boss="rime_troll"),
    "crown": dict(ground=["vault_sentinel", "vault_mimic"], air=["gilded_gargoyle", "watcher_eye"],
                  boss="gilded_wyvern"),
}


def build(name):
    draw, palette, poses, cell, ticks, options, data = ROSTER[name]
    sheet(name, draw, palette, poses, cell, ticks, light=options.get("light"))
    data = dict(data, sprite=f"../spritesheets/{name}.json")
    ENEMIES.mkdir(parents=True, exist_ok=True)
    (ENEMIES / f"{name}.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    for enemy in sys.argv[1:] or ROSTER:
        build(enemy)
