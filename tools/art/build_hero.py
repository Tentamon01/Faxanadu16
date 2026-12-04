"""The hero, drawn in layers so that equipment shows on screen.

    python tools/art/build_hero.py

Writes content/world/player/: one sheet per layer in layers/, the default combination (hero.png),
its animations (hero.json) and the look file (hero_look.json). Cells are 72 x 52, facing right,
soles on row 50, anchored at (26, 51). All layers together use at most 15 colours. All art is original.

The hero holds the sword in the left hand, so one mirrored picture would not do: facing right the sword
and its arm are behind the body and the free arm in front; facing left it is the other way round. The
layers, back to front, are RIGHT_LAYERS and LEFT_LAYERS below. Arm and sword layers for facing left are in
layers/left/, drawn facing right: the game mirrors them. Every layer holds the same cells in the same order.

In safe places the weapon is put away: SHEATHED_RIGHT and SHEATHED_LEFT swap the arms and the weapon for
the layers in layers/sheathed/ (and layers/sheathed/left/). WEAPONS says where each one rides.

A ladder is part of the background, so a climbing hero faces it and is seen from behind. That is a view of
its own, FROM_BEHIND, with its parts in layers/back/. It is never mirrored, and only the climbing cells
are drawn in it; those cells are empty in the other views.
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
# (where across the body, how far it turns against the hips): the sword arm's shoulder, then the free arm's.
# The near shoulder sits just under the head and the far one towards the front of the chest, so the two change
# places with the side the hero shows.
SHOULDERS = {"right": ((20, 1.2), (9.5, -0.8)), "left": ((10.5, 1.2), (19, -0.8))}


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


def pumping_arm(sx, sy, hx, hy):
    """Elbow and wrist while running. The elbow always bends backwards, so it never flips mid-swing."""
    vx, vy = hx - sx, hy - sy
    d = max(0.001, math.hypot(vx, vy))
    ux, uy = vx / d, vy / d
    d = max(4.0, min(UPPER + FORE - 0.3, d))
    along = (UPPER * UPPER - FORE * FORE + d * d) / (2 * d)
    side = math.sqrt(max(0.0, UPPER * UPPER - along * along))
    return sx + ux * along - uy * side, sy + uy * along + ux * side, sx + ux * d, sy + uy * d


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
                hand=[27, 21 + dy], backhand=[7, 26 + dy],
                # Put away, the free hand hangs a little back, clear of a scabbard at the hip.
                sheathed_hand=[21, 27 + dy], sheathed_backhand=[6, 25.5 + dy])


# One leg through a whole cycle as (thigh angle, knee bend); the other is half a cycle behind.
WALK_LEG = ((0.45, 0.05), (0.3, 0.35), (0.0, 0.08), (-0.25, 0.05), (-0.45, 0.2), (-0.25, 0.8), (0.15, 1.1),
            (0.45, 0.5))

# The run is set by where one ankle goes, not by joint angles; the other leg is five frames behind.
# (ahead of the hip, height off the floor, toe pointing down in radians). A planted foot moves back
# 6 px a frame, which is what the hero covers in the 3 ticks a frame lasts, so it does not slide.
RUN_FOOT = (
    (2, 0, 0.0),       # 0 under the body, carrying the weight
    (-4, 0, 0.0),      # 1 behind
    (-9, 2.5, 0.7),    # 2 pushing off the toe
    (-11, 7, 1.1),     # 3 off the ground, the leg stretched back
    (-9, 9, 1.35),     # 4 heel kicked up
    (-4, 8, 1.1),      # 5 folded, passing under the body
    (2, 7, 0.6),       # 6 the knee leading
    (8, 6.5, 0.15),    # 7 knee high
    (10, 3, -0.2),     # 8 reaching out
    (8, 0, -0.3),      # 9 the heel lands
)
RUN_HIP = (16, 16, 17, 18, 16)  # hip height through one step: low on the planted foot, high in flight
RUN_LEAN = (2, 2, 3, 2, 1)      # how far the shoulders are ahead of the hips: most in the push-off
RUN_FLY = (7, 8, 7, 5, 9)       # the cloak floats up as the body drops and hangs as it rises
BONE = 9                        # thigh and shin


def knee(hx, hy, ax, ay):
    """The knee for a wanted ankle. It always bends forwards."""
    vx, vy = ax - hx, ay - hy
    d = max(0.001, math.hypot(vx, vy))
    ux, uy = vx / d, vy / d
    d = min(2 * BONE - 0.1, d)
    side = math.sqrt(BONE * BONE - d * d / 4)
    return [hx, hy, hx + ux * d / 2 + uy * side, hy + uy * d / 2 - ux * side, hx + ux * d, hy + uy * d]


def gait(cycle, i):
    thigh, bend = cycle[i % 8]
    return (thigh, thigh - bend)


def walk(i):
    swing = math.cos(i / 8 * 2 * math.pi)
    bob = (0, 1, 0, 0)[i % 4]
    return dict(dx=1, trail=3, wave=math.sin(i / 8 * 4 * math.pi), legs=(gait(WALK_LEG, i), gait(WALK_LEG, i + 4)),
                backhand=[10 + swing * 6, 26 + bob - abs(swing)], hand=[28 - swing * 1.5, 21 + bob], blade=0.6,
                sheathed_hand=[21 - swing * 5, 26 + bob - abs(swing)])


def run(i):
    step = i % 5
    height = RUN_HIP[step]
    dy, lean = 16 - height, RUN_LEAN[step]
    # Arms swing against the legs: at +1 the sword hand is forward, as the near leg is back.
    swing = math.cos((i - 3) / 10 * 2 * math.pi)
    # The free hand swings like a pendulum: up in front of the chest, low past the hip, up behind.
    free = [13 - 9.25 * swing + 2.25 * swing * swing, 26.5 + 3 * swing - 7.5 * swing * swing + dy]
    p = dict(dx=1, dy=dy, lean=lean, twist=swing, headx=1 + lean, heady=dy, trail=7.5, fly=RUN_FLY[step],
             running=True, solved=True, wave=math.sin(i / 5 * 2 * math.pi) * 2.5,
             # The sword is carried in front, ready, and moves less than the free arm.
             hand=[27 + 2.5 * swing, 21 - swing + dy], blade=0.95 - 0.2 * swing, backhand=free,
             # Put away, the same hand swings like the other one, half a stride apart.
             sheathed_hand=[22.5 + 7.5 * swing + 0.5 * swing * swing, 25 - 3 * swing - 6 * swing * swing + dy])
    for name, hip, frame in (("near", 16, i), ("far", 15, i + 5)):
        ahead, off, toe = RUN_FOOT[frame % 10]
        p[name] = knee(hip, 41 - height, hip + ahead, 41 - off)
        p[name + "_toe"] = toe
    return p


JUMP = (
    dict(dx=1, dy=-2, air=True, legs=((0.9, -0.6), (-0.3, -0.5)), trail=2, hand=[29, 13], blade=0.4,
         backhand=[4, 24], sheathed_hand=[27, 15]),
    dict(dx=1, dy=-4, air=True, legs=((1.2, -0.4), (0.6, -1.0)), trail=6, hand=[30, 13], blade=0.8,
         backhand=[2, 20], sheathed_hand=[29, 13]),
    dict(dy=-2, air=True, legs=((0.4, 0.05), (-0.3, -0.55)), trail=7, wave=-2, hand=[29, 15], blade=0.9,
         backhand=[1, 22], sheathed_hand=[28, 16]),
)
# A free hand that goes behind the body stays low and nearly an arm's length from its shoulder. Folded up
# behind, the upper arm is lost against the torso and the elbow bends backwards: only a stray fist shows.
# Swinging or reaching turns the body: facing left, where the sword shoulder is the near one, it drives forward
# (which also keeps a raised arm clear of the face).
REACH = {"left": ((16, 1.2), (13, -0.8))}
# ready, wind up, cut, thrust through with the front knee bent, follow through, recover
ATTACK = (
    dict(dx=-1, legs=((0.3, 0.0), (-0.35, -0.55)), hand=[27, 17], blade=-0.1, backhand=[14, 22], shoulders=REACH),
    dict(dx=-2, legs=((0.35, 0.1), (-0.3, -0.75)), hand=[29, 9], blade=-0.8, trail=1, backhand=[15, 20],
         shoulders=REACH),
    dict(dx=3, legs=((0.7, 0.0), (-0.55, -0.7)), hand=[33, 11], blade=0.8, trail=6, backhand=[4, 24],
         swipe=(-0.65, 0.8), shoulders=REACH),
    dict(dx=4, legs=((0.95, -0.05), (-0.7, -0.75)), hand=[35, 22], blade=1.57, trail=7, backhand=[1, 23],
         swipe=(0.1, 1.57), shoulders=REACH),
    dict(dx=3, legs=((0.85, -0.05), (-0.6, -0.7)), hand=[30, 26], blade=2.2, trail=4, backhand=[4, 26],
         shoulders=REACH),
    dict(dx=1, legs=((0.45, 0.05), (-0.4, -0.45)), hand=[29, 21], blade=1.0, trail=2, backhand=[7, 25],
         shoulders=REACH),
)
# The blow throws the chest and head back, and the free hand goes to where it landed.
HURT = (
    dict(dx=-2, headx=-3, legs=((0.5, -0.1), (-0.25, -0.7)), hand=[27, 20], blade=1.9, backhand=[13, 17], hurt=True),
    dict(dx=-3, headx=-5, legs=((0.7, -0.05), (-0.25, -0.95)), hand=[26, 17], blade=2.0, backhand=[12, 15],
         trail=-1, hurt=True),
    dict(dx=-1, headx=-2, legs=((0.35, -0.1), (-0.25, -0.55)), hand=[26, 22], blade=1.6, backhand=[11, 22], hurt=True),
)
LAND = (dict(legs=((0.95, -0.6), (0.15, -1.2)), hand=[28, 26], blade=1.2, backhand=[4, 28], trail=2,
             sheathed_hand=[24, 27]),)
# Climbing, seen from behind. An arm is (elbow out, elbow down, hand out, hand down) and a leg (knee out,
# knee down, ankle out, ankle down): "out" from the middle of the body, "down" as the other poses' y.
# The hands grip the rails of the ladder, 7 out from the middle: no further in, or the head hides them.
REACHED = (10, 6, 7.2, -1.5)       # gripping above the head
HAULED = (11.5, 17, 7.5, 10)       # the hand by the shoulder, the elbow out: it has just pulled
PULLING = (11, 11.5, 7.5, 3.5)     # on the way down
REACHING = (11, 14, 8, 7)          # on the way up
STRAIGHT = (3.8, 33, 3.5, 40)      # standing on a rung
RAISED = (9.5, 28, 5.5, 32.5)      # knee out, the foot found a higher rung
PUSHING = (6.5, 31, 4, 37)
LIFTING = (5, 31.5, 4, 38.5)


def climbing(left, right, left_leg, right_leg, dy, swing):
    """One climbing frame, the left side first. `swing` is the way the hem of the cloak is trailing."""
    return dict(behind=True, arms=(left, right), legs=(left_leg, right_leg), dy=dy, swing=swing)


# Hand and opposite foot go up together, and the body rises as it is pushed.
CLIMB = (
    climbing(REACHED, HAULED, STRAIGHT, RAISED, dy=0, swing=-1),
    climbing(PULLING, REACHING, LIFTING, PUSHING, dy=-1, swing=0),
    climbing(HAULED, REACHED, RAISED, STRAIGHT, dy=0, swing=1),
    climbing(REACHING, PULLING, PUSHING, LIFTING, dy=-1, swing=0),
)

# Casting: the free hand is drawn in to the chest, then thrust out, palm first, as the spell leaves it.
CAST = (
    dict(dx=-2, legs=((0.4, 0.05), (-0.35, -0.5)), hand=[26, 24], blade=1.9, backhand=[12, 18],
         sheathed_hand=[20, 27], sheathed_backhand=[12, 18]),
    dict(dx=2, legs=((0.7, 0.0), (-0.5, -0.6)), hand=[24, 27], blade=2.1, backhand=[30, 17], trail=5,
         sheathed_hand=[15, 26], sheathed_backhand=[30, 17], shoulders=REACH),
    dict(dx=1, legs=((0.6, 0.0), (-0.45, -0.55)), hand=[25, 26], blade=2.0, backhand=[28, 18], trail=3,
         sheathed_hand=[17, 26], sheathed_backhand=[28, 18], shoulders=REACH),
)


def listed(poses):
    """A copy of one of the poses, so that solving it leaves the table alone."""
    def pose(i):
        return {k: list(v) if isinstance(v, list) else v for k, v in poses[i].items()}
    return pose


CLIPS = (("idle", 4, idle), ("walk", 8, walk), ("attack", 6, listed(ATTACK)), ("hurt", 3, listed(HURT)),
         ("run", 10, run), ("jump", 3, listed(JUMP)), ("land", 1, listed(LAND)), ("climb", 4, listed(CLIMB)),
         ("cast", 3, listed(CAST)))


def solved_poses(facing, sheathed=False):
    """Every frame for the hero facing "right" or "left". The sword is held in the left hand, so the sword
    arm is the one on the far side facing right and the near one facing left. With `sheathed` the weapon is
    put away and the sword arm moves as an empty one does."""
    out = []
    for name, count, make in CLIPS:
        for i in range(count):
            p = make(i)
            if p.get("behind"):                          # placed by hand: nothing to solve
                out.append(p)
                continue
            if not p.get("solved"):
                p = solve(p)
            own = p.get("shoulders", {}).get(facing)
            held = p.get("sheathed_hand", p["hand"]) if sheathed else p["hand"]
            free = p.get("sheathed_backhand", p["backhand"]) if sheathed else p["backhand"]
            arms = []
            for (shoulder, turn), hand, written_for in zip(own or SHOULDERS[facing], (held, free), SHOULDERS["right"]):
                # Hands are written for the shoulders facing right. A shoulder that sits elsewhere takes its
                # hand half the way along, unless the pose places that shoulder itself.
                reach = hand[0] + (0 if own else (shoulder - written_for[0]) * 0.5)
                # The shoulders lean with the body and turn against the hips.
                sx = OX + shoulder + p["dx"] + p.get("lean", 0) + turn * p.get("twist", 0)
                sy = OY + 13.5 + p["dy"]
                bend = pumping_arm if p.get("running") else solve_arm
                ex, ey, hx, hy = bend(sx, sy, OX + reach, OY + hand[1])
                arms.append((sx, sy, ex, ey, hx, hy))
            sword_arm, free_arm = arms
            p["front_arm"], p["back_arm"] = (free_arm, sword_arm) if facing == "right" else (sword_arm, free_arm)
            p["hand"] = [sword_arm[4] - OX, sword_arm[5] - OY]
            out.append(p)
    return out


# ---- Layers -------------------------------------------------------------------------------------

def cloak(f, p):
    x, y = OX + p["dx"], OY + p["dy"]
    trail, wave, fly = p.get("trail", 0), p.get("wave", 0), p.get("fly", 0)

    lean = p.get("lean", 0)

    def at(point):
        px, py = point
        low = max(0.0, (py - 11) / 28)          # 0 at the shoulders, 1 at the hem
        rise = trail * 0.8 * low * low + fly * min(low, 0.9) ** 2  # `fly` lifts the hem clear of running legs
        tip = lean * max(0.0, 1 - low)          # the cloak hangs from the leaning shoulders
        return x + px + tip - trail * 1.35 * low ** 1.3 + wave * low * low, min(y + py - rise, OY + 42)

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
    x, y = OX + p["dx"] + p.get("lean", 0), OY + p["dy"]
    f.paint(f.poly([(x + 6, y + 10), (x + 11, y + 9), (x + 13, y + 11), (x + 10, y + 13), (x + 7, y + 12.5)]),
            ("j", "k", "k"), line=False)
    for k in (8, 9, 10):
        f.set(x + k, y + 12, "j")
    f.set(x + 11, y + 11, "n")
    f.set(x + 12, y + 11, "n")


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


def leg(f, q, far, boots, toe=0.0):
    hx, hy, kx, ky, fx, fy = (OX + q[0], OY + q[1], OX + q[2], OY + q[3], OX + q[4], OY + q[5])
    cloth = ("d", "d", "d") if far else BLUE
    boot = FAR_LEATHER if far else boots
    f.paint(f.limb(hx, hy, kx, ky, 2.4, 1.9), cloth)
    mx, my = kx + (fx - kx) * 0.42, ky + (fy - ky) * 0.42    # the boot ends well below the knee
    f.paint(f.limb(kx, ky, mx, my, 1.9, 1.7), cloth)
    if not far:                                              # the near leg is the lighter of the two
        f.fill(f.limb(hx, hy, kx, ky, 1.2) | f.limb(kx, ky, mx, my, 1.0), "e", only_over="d")
    f.paint(f.limb(mx, my, fx, fy, 1.9, 1.5), boot)
    point = toe + 0.09
    f.paint(f.limb(fx, fy + 0.4, fx + 3.2 * math.cos(point), fy + 0.4 + 3.2 * math.sin(point), 1.5, 1.1), boot)
    ux, uy = (fx - kx) / BONE, (fy - ky) / BONE
    for k in (-1, 0, 1):                                     # the folded top of the boot, across the shin
        f.set(mx - uy * k, my + ux * k, boot[2])


def skirt(f, x, y, q_near, q_far):
    """The tail of the tunic, short enough to leave the thighs free, opening with the stride."""
    leans = sorted((q[2] - q[0]) * 0.35 for q in (q_near, q_far))
    back, front = max(-2.0, min(0.5, leans[0])), max(-0.5, min(2.5, leans[1]))  # each side follows a thigh
    f.paint(f.poly([(x + 9.5, y + 23), (x + 19, y + 23), (x + 20 + front, y + 27),
                    (x + 17 + front * 0.6, y + 26.3), (x + 14.5, y + 28), (x + 12 + back * 0.6, y + 26.3),
                    (x + 9.2 + back, y + 27.5)]), BLUE)
    f.fill(f.poly([(x + 15, y + 23.5), (x + 18.5, y + 23.5), (x + 19.3 + front, y + 25.5), (x + 16, y + 25.5)]),
           "f", only_over="e")
    f.line((x + 10.5 + back, y + 25.8), (x + 18.3 + front, y + 25.8), "n")
    f.line((x + 15, y + 24), (x + 14.5, y + 26.5), "d")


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


def leaning(f, p, draw):
    """Draws a part tipped forward: rows move further the nearer they are to the shoulders."""
    lean = p.get("lean", 0)
    if not lean:
        draw(f)
        return
    part = Figure(W, H)
    draw(part)
    top, hip = OY + p["dy"] + 13, OY + p["dy"] + 22
    for (px, py), key in part.g.items():
        f.set(px + round(lean * max(0.0, min(1.0, (hip - py) / (hip - top)))), py, key)


def body(armor):
    def paint(f, p):
        boots = LEATHER
        leg(f, p["far"], True, boots, p.get("far_toe", 0.0))
        leg(f, p["near"], False, boots, p.get("near_toe", 0.0))
        x, y = OX + p["dx"], OY + p["dy"]
        skirt(f, x, y, p["near"], p["far"])
        hx, hy, kx, ky = p["near"][:4]
        if p.get("running") and kx - hx > 4:                # a knee driven forward comes out over the tunic
            f.paint(f.limb(OX + hx + (kx - hx) * 0.45, OY + hy + (ky - hy) * 0.45, OX + kx, OY + ky, 2.1, 1.9), BLUE)
        torso = torso_leather if armor == "leather" else torso_tunic
        leaning(f, p, lambda part: torso(part, x, y))
        belt(f, x, y, armor != "leather")
        if armor == "leather":
            belt(f, x, y, True)
    return paint


def bones(f, armor, joints, far=False, running=False):
    """An arm from shoulder to hand: `joints` is (shoulder x, y, elbow x, y, hand x, y)."""
    sx, sy, ex, ey, hx, hy = joints
    sleeve = FAR_BLUE if far else BLUE
    leather = FAR_LEATHER if far else LEATHER
    # The far arm is flat and dim, except running, when it reaches out in front and needs to look round.
    skin = ("a", "a", "b" if running else "a") if far else SKIN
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


def shoulder(f, armor, sx, sy, far=False):
    """What covers the top of an arm."""
    sleeve = FAR_BLUE if far else BLUE
    if armor == "leather":                                  # a layered shoulder guard
        f.paint(f.ellipse(sx, sy + 0.2, 3.0, 2.6), FAR_LEATHER if far else LEATHER)
        for k in range(-2, 3):
            f.set(sx + k, sy + 1.4, "g")
        f.set(sx - 1, sy - 1.5, "i")
        f.set(sx, sy - 0.2, "l" if far else "m")
    else:
        f.paint(f.limb(sx - 0.2, sy, sx + 0.3, sy + 0.6, 2.2, 1.9), sleeve)
        for k in (-1, 0, 1):
            f.set(sx + k, sy + 2.2, "d")                    # the hem of a short sleeve


def arm(armor, side):
    far = side == "back_arm"

    def paint(f, p):
        bones(f, armor, p[side], far, p.get("running"))
        shoulder(f, armor, p[side][0], p[side][1], far)
    return paint


# A straight thing has to look straight. At this size only a few slopes step evenly; at any other angle the
# runs of pixels come out in mixed lengths and a blade looks bent, so blades and scabbards keep to these.
SLOPES = ((0, 1), (1, 2), (1, 1), (2, 1), (1, 0))


class Straight:
    """A line of evenly stepping pixels from (x, y), pointing as near to `angle` (a blade's) as it can."""

    def __init__(self, x, y, angle):
        dx, dy = math.sin(angle), -math.cos(angle)
        self.ax, self.ay = max(((a * i, b * j) for a, b in SLOPES for i in (1, -1) for j in (1, -1)),
                               key=lambda v: (v[0] * dx + v[1] * dy) / math.hypot(*v))
        self.x, self.y = math.floor(x), math.floor(y)
        self.sx, self.sy = (self.ax > 0) - (self.ax < 0), (self.ay > 0) - (self.ay < 0)
        self.flat = abs(self.ax) >= abs(self.ay)            # stepping along x, thickness along y
        self.major, self.minor = max(abs(self.ax), abs(self.ay)), min(abs(self.ax), abs(self.ay))

    def steps(self, distance):
        return round(distance * self.major / math.hypot(self.major, self.minor))

    def width(self, thick):
        """Pixels to stack, up and down or side by side, for the line to look `thick`."""
        return max(1, round(thick * math.hypot(self.major, self.minor) / self.major))

    def at(self, step, side=0):
        """The pixel `step` along the line, `side` pixels below it (or to its right)."""
        drift = step * self.minor // self.major
        if self.flat:
            return self.x + self.sx * step, self.y + self.sy * drift + side
        return self.x + self.sx * drift + side, self.y + self.sy * step

    def across(self, step):
        """The line at right angles to this one, through the pixel `step` along it."""
        return Straight(*self.at(step), math.atan2(self.ax, -self.ay) + math.pi / 2)


def sword(long):
    """A straight sword in the hand. A curved kind (sabre, falchion) would need a picture of its own."""
    def paint(f, p):
        line = Straight(OX + p["hand"][0], OY + p["hand"][1], p["blade"])
        length = 20 if long else 14
        wide = line.width(2.9 if long else 2.2)
        first = -((wide - 1) // 2)
        point = line.steps(length + 1.5)
        for step in range(line.steps(2.5), point + 1):
            for k in range(wide):
                if (step == point and first + k != 0) or (step == point - 1 and wide > 2 and k == wide - 1):
                    continue                                        # the point
                f.set(*line.at(step, first + k), "m" if k < (wide + 1) // 2 else "l")  # lit face, shaded face
        guard = line.across(line.steps(2.2))
        half = guard.steps(4 if long else 3)
        for t in range(-half, half + 1):
            gx, gy = guard.at(t)
            f.set(gx, gy, "n" if not long or abs(t) >= half - 1 else "l")
            if long and abs(t) == half:
                f.set(gx + line.sx, gy + line.sy, "n")              # the ends turn towards the point
        for step in (-1, -2):
            f.set(*line.at(step), "h")
        f.set(*line.at(-3), "n")
        f.set(*line.at(-3, 1), "n")
    return paint


def swipe(long):
    """The flash of a swung blade, added after the outline so it stays soft-edged."""
    def paint(f, p):
        if "swipe" not in p:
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


# ---- Put away -----------------------------------------------------------------------------------

# How each weapon looks and where it rides when it is not in the hand. A new straight sword is a line here
# and one in the `weapons` table main() writes; another kind (sabre, axe, spear, bow) also needs its own two
# pictures, in the hand and put away.
WEAPONS = {"short_sword": {"long": False, "carry": "hip"}, "long_sword": {"long": True, "carry": "back"}}


def scabbard(f, mx, my, angle, long):
    """A straight sword in its scabbard. (mx, my) is the mouth, where the hilt meets it; `angle` points to the
    tip, measured as a blade's. The guard is kept short, so that hilt and scabbard never read as a cross."""
    line = Straight(mx, my, angle)
    wide = line.width(2.4)
    first = -((wide - 1) // 2)
    tip = line.steps(21 if long else 14)
    for step in range(tip + 1):
        for k in range(wide):
            if step == tip and first + k != 0:
                continue
            key = "i" if k == 0 else "g" if k == wide - 1 else "h"
            if long and step == line.steps(2):                          # a gold band below the mouth
                key = "n"
            f.set(*line.at(step, first + k), key)
    for step, key in ((tip - 2, "l"), (tip - 1, "m"), (tip, "l")):     # the chape
        f.set(*line.at(step), key)
    end = line.steps(6.0 if long else 4.8)                              # the grip and pommel
    light, shade = ("f", "d") if long else ("i", "g")                   # the long sword's is wrapped in blue
    for step in range(1, end):
        f.set(*line.at(-step), light)
        f.set(*line.at(-step, 1), shade)
    px, py = line.at(-end)
    for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1)):                     # a square pommel: round ones read as "+"
        f.set(px + ox, py + oy, "n")
    guard = line.across(0)
    half = guard.steps(2.2 if long else 1.1)
    for t in range(-half, half + 1):
        f.set(*guard.at(t), "m" if long and abs(t) < half else "n")


def sheathed(name, slot, facing):
    """The put-away weapon for one slot: "behind" the body or in "front" of it. A sword worn on the right hip
    is near the viewer facing right and on the far side facing left; one on the back is always behind."""
    weapon = WEAPONS[name]

    def paint(f, p):
        x, y = OX + p["dx"], OY + p["dy"]
        if weapon["carry"] == "back":
            if slot == "behind":        # across the back, the hilt clear above the shoulder
                leaning(f, p, lambda part: scabbard(part, x + 5, y + 9.5, 2.7, weapon["long"]))
        elif slot == ("front" if facing == "right" else "behind"):
            # At the hip, from the belt. On the near side it hangs down over the thigh and its tip lifts when
            # running; on the far side the body hides the hilt and the tail shows behind.
            angle = -2.36 if facing == "right" and not p.get("running") else -2.03    # one down in one, or in two
            scabbard(f, x + (12.5 if facing == "right" else 12), y + 23.2, angle, weapon["long"])
    return paint


# ---- From behind --------------------------------------------------------------------------------
# On a ladder. Everything is placed about the middle of the collision box, and the sword hand is the one
# on the left, as it is seen from behind.

AXIS = 14           # that middle in pose x: the edge between cell columns 25 and 26
SPREAD = 6.5        # how far each shoulder is from it
HIP = 25


def joint(side, out, down):
    """The cell point `out` from the middle towards `side` (-1 left, 1 right) at pose height `down`."""
    return OX + AXIS + side * out, OY + down


def back_arms(armor):
    def paint(f, p):
        for side, (elbow_out, elbow_down, hand_out, hand_down) in zip((-1, 1), p["arms"]):
            top = joint(side, SPREAD, 13.5 + p["dy"])
            bones(f, armor, (*top, *joint(side, elbow_out, elbow_down), *joint(side, hand_out, hand_down)))
            if armor == "leather":                  # seen from behind, a sleeve needs no cap: it reads as a ball
                shoulder(f, armor, *top)
    return paint


def back_leg(f, side, hip_down, knee_out, knee_down, ankle_out, ankle_down):
    hip = joint(side, 3.2, hip_down)
    bend = joint(side, knee_out, knee_down)
    ankle = joint(side, ankle_out, ankle_down)
    top = (bend[0] + (ankle[0] - bend[0]) * 0.4, bend[1] + (ankle[1] - bend[1]) * 0.4)     # of the boot
    f.paint(f.limb(*hip, *bend, 2.6, 2.1), BLUE)
    f.paint(f.limb(*bend, *top, 2.1, 1.9), BLUE)
    f.paint(f.limb(*top, *ankle, 2.1, 1.8), LEATHER)
    f.paint(f.ellipse(ankle[0], ankle[1] + 0.8, 2.3, 1.9), LEATHER)                        # the heel
    f.line((ankle[0] - 1.6, ankle[1] + 1.6), (ankle[0] + 1.4, ankle[1] + 1.6), "g")        # above the sole


def back_body(armor):
    def paint(f, p):
        for side, pose in zip((-1, 1), p["legs"]):
            back_leg(f, side, HIP + p["dy"], *pose)
        x, y = OX + AXIS, OY + p["dy"]
        f.paint(f.poly([(x - 6, y + 22), (x + 6, y + 22), (x + 6, y + 27), (x, y + 26),
                        (x - 6, y + 27)]), BLUE)                                           # the tunic's tail
        f.paint(f.poly([(x - 6, y + 10.5), (x + 6, y + 10.5), (x + 8, y + 13.5), (x + 7, y + 18),
                        (x + 6.5, y + 23), (x - 6.5, y + 23), (x - 7, y + 18), (x - 8, y + 13.5)]),
                LEATHER if armor == "leather" else BLUE, depth=2)
        for k in range(-6, 6):                                                             # the belt
            f.set(x + k, y + 22, "h")
            f.set(x + k, y + 23, "g")
    return paint


def back_cloak(f, p):
    x, y = OX + AXIS, OY + p["dy"]

    def at(out, down):
        low = max(0.0, (down - 12) / 20)                    # 0 at the shoulders, 1 at the hem
        return x + out + p["swing"] * 1.5 * low * low, y + down

    def shape(points):
        return f.poly([at(*q) for q in points])

    cape = shape(((-4.5, 10), (4.5, 10), (6, 13), (6.5, 18), (7, 23), (7.5, 29), (5.5, 27), (3.5, 30), (1, 27.5),
                  (-1.5, 30.5), (-3.5, 27.5), (-5.5, 30), (-7.5, 28), (-7, 23), (-6.5, 18), (-6, 13)))
    f.fill(cape, "k")
    for fold in (((-3.5, 15), (-2, 15), (-2.5, 33), (-5.5, 33)), ((1.5, 18), (3, 18), (4.5, 33), (2, 33)),
                 ((4.5, 12), (6.5, 13), (9, 31), (6, 27))):    # two folds and the side away from the light
        f.fill(shape(fold) & cape, "j")
    f.paint(f.poly([(x - 5, y + 9.5), (x + 5, y + 9.5), (x + 5.5, y + 12), (x, y + 13.5), (x - 5.5, y + 12)]),
            ("j", "k", "k"))                                # the collar the cloak hangs from


# Hair only: locks running down from the crown. Spots here and there would read as a face.
BACK_HEAD_ROWS = (
    "....iiii....",
    "..iiihhhhh..",
    ".iihhhhhhhg.",
    ".ihhihhhhhg.",
    "nnnnnnnnnnnn",
    "ihhihhghhhgg",
    "cihihhghhhgc",
    "bhhghhghghga",
    ".hhghhghghg.",
    ".ghghggghgg.",
    "..gggghggg..",
    "...gg.gg....",
)


def back_head(f, p):
    f.stamp(BACK_HEAD_ROWS, OX + AXIS - 6, OY + p["dy"])


def back_weapon(name):
    weapon = WEAPONS[name]

    def paint(f, p):
        x, y = OX + AXIS, OY + p["dy"]
        if weapon["carry"] == "back":       # the hilt towards the sword hand's shoulder, clear of the raised arm
            scabbard(f, x - 2.5, y + 13.5, 2.7, weapon["long"])
        else:       # at the right hip, as in the side views; far enough out that a raised knee is not cut off
            scabbard(f, x + 7, y + 22, 2.7, weapon["long"])
    return paint


# ---- Sheets -------------------------------------------------------------------------------------

LAYERS = (
    ("cloak", cloak, None),
    ("arm_back_tunic", arm("tunic", "back_arm"), None),
    ("arm_back_leather", arm("leather", "back_arm"), None),
    ("body_tunic", body("tunic"), None),
    ("body_leather", body("leather"), None),
    ("collar", collar, None),
    ("head", head, open_neck),
) + tuple(
    (f"weapon_{name}", sword(w["long"]), swipe(w["long"])) for name, w in WEAPONS.items()
) + (
    ("arm_front_tunic", arm("tunic", "front_arm"), None),
    ("arm_front_leather", arm("leather", "front_arm"), None),
)
HANDED = ("arm_back_", "arm_front_", "weapon_")  # drawn again for facing left; the rest serve both ways


def sheathed_layers(facing):
    """The layers that differ with the weapon put away: the arms and the weapon on the body."""
    arms = tuple(entry for entry in LAYERS if entry[0].startswith("arm_"))
    return arms + tuple((f"{slot}_{name}", sheathed(name, slot, facing), None)
                        for name in WEAPONS for slot in ("behind", "front"))


# Back to front. Facing right the sword and its arm are behind the body; facing left they are in front. A
# shield has no layer: slung on the back it is not shown.
RIGHT_LAYERS = ("cloak", "weapon_{weapon}", "arm_back_{armor}", "body_{armor}", "collar", "head", "arm_front_{armor}")
LEFT_LAYERS = ("cloak", "left/arm_back_{armor}", "body_{armor}", "collar", "head", "left/weapon_{weapon}",
               "left/arm_front_{armor}")
SHEATHED_RIGHT = ("cloak", "sheathed/behind_{weapon}", "sheathed/arm_back_{armor}", "body_{armor}", "collar", "head",
                  "sheathed/front_{weapon}", "sheathed/arm_front_{armor}")
SHEATHED_LEFT = ("cloak", "sheathed/left/behind_{weapon}", "sheathed/left/arm_back_{armor}", "body_{armor}", "collar",
                 "head", "sheathed/left/front_{weapon}", "sheathed/left/arm_front_{armor}")

# Seen from behind the cloak covers the body, the arms reach up from the shoulders and the weapon lies on top.
LAYERS_BEHIND = (
    ("body_tunic", back_body("tunic"), None),
    ("body_leather", back_body("leather"), None),
    ("cloak", back_cloak, None),
    ("arms_tunic", back_arms("tunic"), None),
    ("arms_leather", back_arms("leather"), None),
    ("head", back_head, None),
) + tuple((f"weapon_{name}", back_weapon(name), None) for name in WEAPONS)
FROM_BEHIND = ("back/body_{armor}", "back/cloak", "back/arms_{armor}", "back/head", "back/weapon_{weapon}")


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
    out["run"] = {"loop": True, "frames": ticks(spans["run"], 3)}
    out["jump"] = {"loop": False, "frames": ticks(spans["jump"], 10)}
    out["rise"] = {"loop": False, "frames": ticks(spans["jump"][:1], 4)}
    out["fall"] = {"loop": False, "frames": ticks(spans["jump"][2:], 4)}
    out["land"] = {"loop": False, "frames": ticks(spans["land"], 6)}
    out["climb"] = {"loop": True, "frames": ticks(spans["climb"], 7)}
    out["cast"] = {"loop": False, "frames": [{"cell": c, "ticks": t} for c, t in zip(spans["cast"], (8, 6, 6))]}
    return out


def render(poses, draw, after, behind=False):
    """One layer with a cell for every pose. A pose seen the other way (from behind or not) stays empty."""
    canvas = Canvas(W * len(poses), H)
    for i, p in enumerate(poses):
        if p.get("behind", False) != behind:
            continue
        f = Figure(W, H)
        draw(f, p)
        f.outline()
        if after:
            after(f, p)
        canvas.paste(f.picture(PALETTE), i * W, 0)
    return canvas


def main():
    sheets = {}
    for facing, folder, prefix in (("right", OUT / "layers", ""), ("left", OUT / "layers" / "left", "left/")):
        poses = solved_poses(facing)
        for name, draw, after in LAYERS:
            if prefix and not name.startswith(HANDED):
                continue
            sheets[prefix + name] = render(poses, draw, after)
            sheets[prefix + name].save(name, folder=folder)
    for facing, folder, prefix in (("right", OUT / "layers" / "sheathed", "sheathed/"),
                                   ("left", OUT / "layers" / "sheathed" / "left", "sheathed/left/")):
        put_away = solved_poses(facing, sheathed=True)
        for name, draw, after in sheathed_layers(facing):
            sheets[prefix + name] = render(put_away, draw, after)
            sheets[prefix + name].save(name, folder=folder)
    climbing_poses = solved_poses("right")           # those seen from behind are the same either way round
    for name, draw, after in LAYERS_BEHIND:
        sheets["back/" + name] = render(climbing_poses, draw, after, behind=True)
        sheets["back/" + name].save(name, folder=OUT / "layers" / "back")
    combined = Canvas(W * len(poses), H)
    for entry in RIGHT_LAYERS:                       # the default kit, facing right
        combined.paste(sheets[entry.format(armor="tunic", weapon="short_sword")], 0, 0)
    combined.save("hero", folder=OUT)
    total = set()
    for canvas in sheets.values():
        total |= canvas.colours()
    assert len(total) <= 15, len(total)

    sheet = {"schema": "faxanadu.spritesheet", "version": 1, "image": "hero.png", "cell": [W, H],
             "animations": animations()}
    (OUT / "hero.json").write_text(json.dumps(sheet, indent=1) + "\n", encoding="utf-8")
    look = {"schema": "faxanadu.hero_look", "version": 1, "sheet": "hero.json", "layer_folder": "layers",
            "layers": list(RIGHT_LAYERS), "layers_facing_left": list(LEFT_LAYERS),
            "layers_sheathed": list(SHEATHED_RIGHT), "layers_sheathed_facing_left": list(SHEATHED_LEFT),
            "layers_from_behind": list(FROM_BEHIND),
            "anchor": [26, 51], "default_armor": "tunic", "armor": {"leather_armor": "leather"},
            "weapons": {"short_sword": {"art": "short_sword", "reach": 24},
                        "long_sword": {"art": "long_sword", "reach": 30}},
            "default_weapon": "short_sword"}
    (OUT / "hero_look.json").write_text(json.dumps(look, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
