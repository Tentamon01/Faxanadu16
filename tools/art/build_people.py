"""The twelve townsfolk.

    python tools/art/build_people.py

Writes content/world/assets/npc_<who>.png: eight 32 x 48 pictures side by side (breathing, a blink
and a small habit of their own), at most 15 colours each. All art is original.
"""
from figure import Figure
from pixels import Canvas

INK = (18, 12, 26)
SKINS = {"fair": [(160, 90, 84), (220, 150, 116), (250, 202, 162)],
         "tan": [(122, 66, 62), (176, 108, 80), (220, 156, 112)],
         "old": [(144, 96, 96), (196, 146, 130), (232, 192, 170)]}
HAIR = {"brown": [(62, 34, 36), (110, 66, 46)], "black": [(28, 22, 38), (58, 50, 72)],
        "red": [(112, 40, 34), (180, 82, 40)], "blond": [(150, 108, 50), (224, 184, 90)],
        "white": [(150, 152, 176), (226, 230, 240)], "grey": [(90, 90, 112), (150, 152, 176)]}
CLOTH = {"red": [(80, 24, 40), (138, 40, 52), (186, 72, 66)],
         "blue": [(28, 36, 84), (46, 70, 134), (86, 122, 186)],
         "green": [(26, 52, 48), (46, 92, 66), (88, 134, 82)],
         "brown": [(52, 30, 34), (92, 58, 44), (138, 94, 56)],
         "violet": [(44, 24, 74), (82, 46, 122), (126, 82, 168)],
         "grey": [(48, 50, 70), (82, 86, 108), (128, 134, 156)],
         "cream": [(138, 118, 118), (192, 172, 150), (236, 222, 190)],
         "teal": [(22, 56, 72), (36, 96, 110), (80, 144, 142)],
         "ochre": [(104, 66, 38), (162, 112, 46), (210, 162, 70)],
         "white": [(130, 130, 160), (190, 192, 212), (236, 238, 248)]}
STEEL = [(104, 116, 150), (222, 230, 244)]
GOLD = (240, 190, 72)


def palette(spec):
    """o outline; abc skin; gh hair; def main cloth; ij second cloth; lm metal; n gold; p a spare colour."""
    skin, hair = SKINS[spec["skin"]], HAIR[spec["hair_colour"]]
    wood = {"v": (70, 42, 36), "w": (124, 82, 52)} if spec.get("wood") else {}
    main, second = CLOTH[spec["cloth"]], CLOTH[spec["second"]]
    colours = {"o": INK, "a": skin[0], "b": skin[1], "c": skin[2], "g": hair[0], "h": hair[1],
               "d": main[0], "e": main[1], "f": main[2], "i": second[spec.get("tones", (0, 1))[0]],
               "j": second[spec.get("tones", (0, 1))[1]], "l": STEEL[0], "m": STEEL[1], "n": GOLD,
               "p": spec.get("spare", (190, 76, 80))}
    return dict(colours, **wood)


SKIN, HAIRS, MAIN, SECOND, METAL = ("a", "b", "c"), ("g", "g", "h"), ("d", "e", "f"), ("i", "i", "j"), ("l", "l", "m")


class Pose:
    def __init__(self, frame):
        self.frame = frame
        self.breath = (0, 0, 1, 1, 0, 0, 0, 0)[frame]
        self.blink = frame == 5
        self.act = {6: 1, 7: 2}.get(frame, 0)        # the little habit


def head(f, spec, x, y, pose):
    """Face looking out and a little to the left; (x, y) is the centre of the head."""
    style = spec.get("hair", "short")
    if style in ("long", "braid"):
        f.paint(f.poly([(x - 6, y - 2), (x + 6, y - 2), (x + 7, y + 11), (x + 3, y + 10), (x + 2, y + 4),
                        (x - 3, y + 4), (x - 4, y + 10), (x - 7, y + 11)]), HAIRS)    # parted round the neck
    # The face is lit softly: no shadow along the jaw, which would read as stubble.
    face = f.ellipse(x, y, 4.8, 5.6)
    f.paint(face, ("a", "c", "c"), line=False)      # a ring of dark skin round the face reads as a beard
    for px, py in face:
        if (px + 1, py) in face:
            f.g[(px, py)] = "b" if px >= x + 2 or (px + 2, py + 2) not in face and px > x - 2 else "c"
    # Eyes, brows, nose and mouth.
    for ex in (x - 3, x + 1):
        f.set(ex, y, "a" if pose.blink else "o")
        f.set(ex + 1, y, "a" if pose.blink else "c")
        f.set(ex, y - 2, "g")
        f.set(ex + 1, y - 2, "g")
    f.set(x - 1, y + 1, "b")
    f.set(x - 1, y + 2, "b")
    f.set(x - 2, y + 4, "a")
    f.set(x - 1, y + 4, "a")
    f.set(x - 4, y + 3, "c")
    if spec.get("lips"):
        f.set(x - 2, y + 4, "p")
        f.set(x - 1, y + 4, "p")
    if spec.get("lips"):
        f.set(x - 4, y + 2, "b")
        f.set(x + 2, y + 2, "b")
    # Hair on top.
    if style != "bald":
        fringe = {"short": [(x - 5, y - 1), (x - 5, y - 4), (x - 2, y - 7), (x + 3, y - 7), (x + 6, y - 3),
                            (x + 5, y + 2), (x + 4, y - 2), (x + 1, y - 3), (x - 2, y - 3), (x - 4, y - 2)],
                  "long": [(x - 6, y + 4), (x - 5, y - 4), (x - 2, y - 7), (x + 3, y - 7), (x + 6, y - 3),
                           (x + 6, y + 5), (x + 4, y - 2), (x, y - 4), (x - 4, y - 1)],
                  "braid": [(x - 6, y + 2), (x - 5, y - 4), (x - 2, y - 7), (x + 3, y - 7), (x + 6, y - 3),
                            (x + 5, y + 2), (x + 3, y - 3), (x - 1, y - 3), (x - 4, y - 1)],
                  "bun": [(x - 5, y + 1), (x - 5, y - 4), (x - 2, y - 6), (x + 3, y - 6), (x + 5, y - 3),
                          (x + 5, y + 1), (x + 3, y - 3), (x - 3, y - 3)],
                  "crop": [(x - 5, y - 2), (x - 4, y - 5), (x - 1, y - 7), (x + 3, y - 6), (x + 5, y - 2),
                           (x + 3, y - 3), (x - 3, y - 4)],
                  "sides": [(x - 5, y + 2), (x - 5, y - 2), (x - 3, y - 3), (x - 4, y + 1)]}[style]
        f.paint(f.poly(fringe), HAIRS)
        if style == "sides":
            f.paint(f.poly([(x + 3, y - 3), (x + 5, y - 2), (x + 5, y + 3), (x + 3, y + 1)]), HAIRS)
            f.set(x - 1, y - 5, "c")
        if style == "bun":
            f.paint(f.ellipse(x + 3, y - 7, 3, 2.6), HAIRS)
        if style == "braid":
            for k in range(4):
                f.paint(f.ellipse(x + 5.6, y + 5 + k * 3.2, 2, 2), HAIRS)
            f.set(x + 5, y + 18, "p")
    beard = spec.get("beard")
    if beard == "long":
        f.paint(f.poly([(x - 5, y + 2), (x - 2, y + 3), (x + 1, y + 3), (x + 4, y + 2), (x + 3, y + 8),
                        (x + 1, y + 13), (x - 1, y + 15), (x - 3, y + 11), (x - 5, y + 7)]), HAIRS)
        f.line((x - 1, y + 6), (x - 1, y + 12), "g")
        f.line((x - 4, y + 3), (x + 2, y + 3), "h")
    elif beard == "full":
        f.paint(f.poly([(x - 5, y + 1), (x - 3, y + 3), (x + 2, y + 3), (x + 5, y + 1), (x + 4, y + 7),
                        (x - 1, y + 9), (x - 5, y + 6)]), HAIRS)
        f.set(x - 2, y + 4, "a")
        f.set(x - 1, y + 4, "a")
    elif beard == "moustache":
        f.line((x - 4, y + 3), (x + 1, y + 3), "g")
        f.set(x - 5, y + 4, "g")
        f.set(x + 2, y + 4, "g")
    hat = spec.get("hat")
    if hat == "cap":
        f.paint(f.poly([(x - 6, y - 3), (x - 4, y - 7), (x, y - 8), (x + 4, y - 7), (x + 6, y - 3),
                        (x + 2, y - 4)]), MAIN)
        f.line((x - 7, y - 3), (x + 1, y - 4), "d")
    elif hat == "pointed":
        f.paint(f.poly([(x - 5, y - 4), (x - 2, y - 9), (x + 3, y - 13), (x + 8, y - 12), (x + 4, y - 11),
                        (x + 3, y - 8), (x + 5, y - 4)]), MAIN)
        f.paint(f.poly([(x - 8, y - 4), (x - 4, y - 5), (x + 4, y - 5), (x + 8, y - 4), (x + 3, y - 2),
                        (x - 3, y - 2)]), MAIN)
        f.line((x - 4, y - 5), (x + 4, y - 5), "n")
        f.set(x + 1, y - 8, "n")
    elif hat == "kerchief":
        f.paint(f.poly([(x - 5, y - 1), (x - 5, y - 5), (x - 1, y - 8), (x + 4, y - 6), (x + 6, y - 1),
                        (x + 7, y + 4), (x + 4, y + 1), (x + 2, y - 3), (x - 2, y - 4)]), SECOND)
    elif hat == "hood":
        f.paint(f.poly([(x - 6, y + 6), (x - 7, y - 2), (x - 4, y - 7), (x + 1, y - 8), (x + 5, y - 6),
                        (x + 7, y), (x + 6, y + 8), (x + 4, y + 2), (x + 3, y - 3), (x - 1, y - 5),
                        (x - 4, y - 2), (x - 4, y + 4)]), SECOND)
    elif hat == "band":
        f.line((x - 5, y - 4), (x + 4, y - 4), "n")
        f.set(x - 2, y - 4, "p")
    elif hat == "brim":
        f.paint(f.poly([(x - 4, y - 4), (x - 3, y - 8), (x + 3, y - 8), (x + 4, y - 4)]), SECOND)
        f.paint(f.poly([(x - 8, y - 4), (x + 8, y - 4), (x + 6, y - 2), (x - 6, y - 2)]), SECOND)
        f.line((x - 3, y - 5), (x + 3, y - 5), "p")


def arm(f, shoulder, elbow, hand, sleeve, bare=False, wide=False, thick=2.2):
    sx, sy = shoulder
    ex, ey = elbow
    hx, hy = hand
    f.paint(f.limb(sx, sy, ex, ey, thick, thick - 0.2), sleeve)
    lower = SKIN if bare else sleeve
    f.paint(f.limb(ex, ey, hx, hy, thick - 0.3, thick - 0.5 + (1.3 if wide else 0)), lower)
    f.paint(f.ellipse(hx, hy + 1.2, 1.8, 1.8), SKIN)


def legs(f, spec):
    boot = ("o", "g", "h") if spec.get("boots") == "hair" else ("o", "i", "j")
    for x, lean in ((13, -0.6), (19, 0.6)):
        f.paint(f.limb(x, 31, x + lean, 41, 2.6, 2.0), ("o", "g", "h") if spec.get("trousers") else SECOND)
        f.paint(f.limb(x + lean, 40, x + lean, 45, 2.2, 2.0), boot)
        f.paint(f.poly([(x + lean - 3.5, 44), (x + lean + 2, 44), (x + lean + 2, 47), (x + lean - 4, 47)]), boot)


def torso(f, spec, dy, broad=0):
    body = spec.get("body", "tunic")
    top = 17 + dy
    if body == "tunic":
        f.paint(f.poly([(10 - broad, top + 1), (13, top - 1), (19, top - 1), (22 + broad, top + 1),
                        (21 + broad, 27 + dy), (23, 35), (9, 35), (11 - broad, 27 + dy)]), MAIN, depth=2)
        f.fill(f.poly([(10, 29), (22, 29), (22, 31.5), (10, 31.5)]), "g", only_over="def")
        f.set(15, 29, "n")
        f.set(16, 29, "n")
        f.set(15, 30, "n")
        f.line((16, top), (16, 27 + dy), "d")
    elif body in ("robe", "dress"):
        waist = 28 + dy if body == "dress" else 29
        f.paint(f.poly([(10 - broad, top + 1), (13, top - 1), (19, top - 1), (22 + broad, top + 1),
                        (21 + broad, waist), (11 - broad, waist)]), MAIN)
        flare = 3 if body == "dress" else 1
        f.paint(f.poly([(11 - broad, waist - 1), (21 + broad, waist - 1), (24 + flare, 46), (8 - flare, 46)]), MAIN,
                depth=2)
        for x, bend in ((13, -1.5), (18, 1.0), (22, 2.5)):
            f.line((x, waist + 4), (x + bend, 44), "d")
        f.line((11, waist - 1), (21, waist - 1), spec.get("belt", "n"))
        f.paint(f.ellipse(12, 46, 2.4, 1.4), ("o", "g", "h"))
        f.paint(f.ellipse(19, 46, 2.4, 1.4), ("o", "g", "h"))
    # Neck and collar.
    f.paint(f.poly([(14, top - 3), (18, top - 3), (18, top + 1), (14, top + 1)]), SKIN, line=False)
    f.line((13, top), (16, top + 2), spec.get("collar", "j"))
    f.line((19, top), (16, top + 2), spec.get("collar", "j"))


def apron(f, dy, key=SECOND, full=True, bib=True):
    top = 19 + dy
    if bib:
        f.paint(f.poly([(13, top + 2), (19, top + 2), (20, 28 + dy), (12, 28 + dy)]), key)
        f.line((13, top + 2), (12, top - 2), key[0])
        f.line((19, top + 2), (20, top - 2), key[0])
    f.paint(f.poly([(11, 28 + dy), (21, 28 + dy), (22 if full else 21, 41), (10 if full else 11, 41)]), key)
    f.line((11, 28 + dy), (21, 28 + dy), key[0])


def draw(spec, frame):
    pose = Pose(frame)
    f = Figure(32, 48)
    who = spec["who"]
    child = who == "child"
    dy = pose.breath
    if child:
        return draw_child(spec, pose)
    stoop = 2 if who == "elder" else 0
    broad = {"smith": 2, "innkeeper": 1, "barkeep": 1}.get(who, 0)
    if spec.get("body", "tunic") == "tunic":
        legs(f, spec)
    cloak = spec.get("cloak")
    if cloak:
        f.paint(f.poly([(10, 18 + dy), (22, 18 + dy), (27, 43), (22, 45), (10, 45), (5, 43)]), SECOND)
    torso(f, spec, dy, broad)
    shoulder_l, shoulder_r = (10 - broad, 20 + dy), (22 + broad, 20 + dy)
    sleeve = spec.get("sleeve", MAIN)
    bare = spec.get("bare", False)
    wide = spec.get("body") == "robe"
    thick = 2.8 if who == "smith" else 2.2

    def left(elbow, hand):
        arm(f, shoulder_l, (elbow[0], elbow[1] + dy), (hand[0], hand[1] + dy), sleeve, bare, wide, thick)

    def right(elbow, hand):
        arm(f, shoulder_r, (elbow[0], elbow[1] + dy), (hand[0], hand[1] + dy), sleeve, bare, wide, thick)

    act = pose.act
    hy = 11 + dy + stoop + (1 if who == "priest" and act else 0)
    hx = 16 - (1 if who == "elder" else 0)

    if who == "storekeeper":
        apron(f, dy, SECOND)
        head(f, spec, hx, hy, pose)
        right((25, 27), (24, 32))
        lift = (0, 3, 5)[act]
        left((6, 26 - lift // 2), (10, 28 - lift))
        jar = 10, 28 - lift + dy
        f.paint(f.ellipse(jar[0], jar[1] - 1, 3.4, 3.8), METAL)
        f.paint(f.poly([(jar[0] - 2, jar[1] - 6), (jar[0] + 2, jar[1] - 6), (jar[0] + 2, jar[1] - 4),
                        (jar[0] - 2, jar[1] - 4)]), ("o", "g", "h"))
        f.fill(f.ellipse(jar[0], jar[1] + 0.4, 2.4, 2), "p", only_over="lm")
        f.paint(f.ellipse(jar[0] + 1, jar[1] + 2, 1.6, 1.4), SKIN)
    elif who == "smith":
        apron(f, dy, ("o", "i", "j"))
        head(f, spec, hx, hy, pose)
        right((26, 27), (25, 33))
        raise_ = (0, 6, 2)[act]
        left((6, 26 - raise_), (8, 30 - raise_ * 2))
        grip = 8, 31 - raise_ * 2 + dy
        f.line((grip[0], grip[1] - 7), (grip[0], grip[1] + 4), "j")
        f.paint(f.poly([(grip[0] - 4, grip[1] - 10), (grip[0] + 4, grip[1] - 10), (grip[0] + 4, grip[1] - 6),
                        (grip[0] - 4, grip[1] - 6)]), METAL)
        f.paint(f.ellipse(grip[0], grip[1] + 1, 1.8, 1.8), SKIN)
        f.line((10, 24 + dy), (22, 24 + dy), "i")
    elif who == "armorer":
        head(f, spec, hx, hy, pose)
        for x in (10, 22):
            f.paint(f.ellipse(x, 20 + dy, 3.6, 2.8), METAL)
        f.paint(f.poly([(12, 20 + dy), (20, 20 + dy), (19, 27 + dy), (13, 27 + dy)]), ("o", "i", "j"))
        right((25, 26), (20, 28))
        left((7, 26), (11, 29))
        # A helmet held to the hip, polished now and then.
        f.paint(f.ellipse(15, 29 + dy, 5, 4.6), METAL)
        f.paint(f.poly([(10, 29 + dy), (20, 29 + dy), (20, 32 + dy), (10, 32 + dy)]), METAL)
        f.line((11, 30 + dy), (19, 30 + dy), "o")
        f.line((15, 24 + dy), (15, 28 + dy), "m")
        f.paint(f.ellipse(11, 31 + dy, 1.8, 1.8), SKIN)
        rag = (19, 27, 15) if act == 1 else (21, 29, 17) if act == 2 else (20, 28, 16)
        f.paint(f.ellipse(rag[0], rag[1] + dy, 2.6, 2), ("i", "j", "j"))
        f.paint(f.ellipse(rag[0] + 1, rag[1] + dy - 1, 1.6, 1.6), SKIN)
        if act == 1:
            f.set(13, 26 + dy, "n")
            f.set(13, 25 + dy, "n")
            f.set(12, 26 + dy, "n")
    elif who == "mage":
        head(f, spec, hx, hy, pose)
        right((24, 27), (22, 30))
        left((6, 26), (7, 29))
        f.line((6, 9 + dy), (7, 46), "w")
        f.line((7, 11 + dy), (8, 46), "v")
        f.paint(f.poly([(6, 2 + dy), (10, 6 + dy), (6, 11 + dy), (2, 6 + dy)]), ("l", "p", "m"))
        f.paint(f.ellipse(7, 30 + dy, 1.9, 1.9), SKIN)
        if act:
            for sx, sy in (((2, 1), (11, 2), (1, 11)) if act == 1 else ((0, 6), (10, 0), (12, 10))):
                f.set(sx, sy + dy, "m")
                f.set(sx + 1, sy + dy, "p")
        f.line((10, 43), (22, 43), "n")                  # a gilded hem
    elif who == "innkeeper":
        apron(f, dy, ("i", "j", "j"), bib=False)
        head(f, spec, hx, hy, pose)
        right((25, 26), (21, 28))
        lift = (0, 2, 3)[act]
        left((6, 25), (8, 24 - lift))
        f.paint(f.poly([(7, 18 - lift + dy), (10, 18 - lift + dy), (10, 25 - lift + dy), (7, 25 - lift + dy)]),
                ("i", "j", "j"))
        flame = ((8, 16), (8, 15), (9, 15))[act]
        f.set(flame[0], flame[1] - lift + dy, "n")
        f.set(flame[0], flame[1] + 1 - lift + dy, "n")
        f.set(flame[0] + 1, flame[1] + 1 - lift + dy, "p")
        f.set(8, 17 - lift + dy, "o")
        f.paint(f.ellipse(8, 26 - lift + dy, 2, 1.8), SKIN)
    elif who == "barkeep":
        f.paint(f.poly([(10, 19 + dy), (14, 18 + dy), (15, 31), (10, 31)]), SECOND)
        f.paint(f.poly([(22, 19 + dy), (18, 18 + dy), (17, 31), (22, 31)]), SECOND)
        apron(f, dy, ("l", "m", "m"), full=False, bib=False)
        head(f, spec, hx, hy, pose)
        right((25, 26), (19, 27))
        left((7, 26), (11, 27))
        f.paint(f.poly([(9, 22 + dy), (15, 22 + dy), (15, 30 + dy), (9, 30 + dy)]), ("g", "h", "n"))
        f.line((9, 24 + dy), (14, 24 + dy), "o")
        f.line((9, 28 + dy), (14, 28 + dy), "o")
        f.paint(f.ellipse(12, 22 + dy, 3.2, 1.6), ("l", "m", "m"))
        f.paint(f.ellipse(10, 27 + dy, 1.8, 1.8), SKIN)
        wipe = ((17, 25), (15, 22), (17, 28))[act]
        f.paint(f.ellipse(wipe[0], wipe[1] + dy, 2.4, 1.8), ("l", "m", "m"))
        f.paint(f.ellipse(wipe[0] + 2, wipe[1] + dy, 1.8, 1.8), SKIN)
    elif who == "elder":
        head(f, spec, hx, hy, pose)
        right((24, 28), (21, 31 + (1 if act else 0)))
        left((6, 27), (7, 30))
        f.line((6, 17 + dy), (6, 46), "w")
        f.line((7, 19 + dy), (7, 46), "v")
        f.paint(f.limb(6, 17 + dy, 9, 15 + dy, 1.6, 1.4), ("v", "v", "w"))
        f.paint(f.ellipse(7, 31 + dy, 1.9, 1.9), SKIN)
        f.line((13, 31), (13, 38), "n")                  # trim stops short of the belt: lines that cross
        f.line((19, 31), (19, 38), "n")                  # it would read as a symbol
    elif who == "priest":
        head(f, spec, hx, hy, pose)
        for x in (12, 20):
            f.paint(f.poly([(x - 1.5, 19 + dy), (x + 1.5, 19 + dy), (x + 1.5, 39), (x - 1.5, 39)]), SECOND)
            for band in (34, 37):                         # plain bands: no real-world symbols
                f.line((x - 1, band), (x + 1, band), "n")
        right((25, 27), (18, 28 - act))
        left((7, 27), (14, 28 - act))
        f.paint(f.ellipse(16, 29 + dy - act, 2.4, 2.6), SKIN)
        f.line((16, 27 + dy - act), (16, 31 + dy - act), "a")
    elif who == "herbalist":
        apron(f, dy, ("i", "j", "j"), full=False, bib=False)
        head(f, spec, hx, hy, pose)
        left((6, 27), (9, 30))
        sniff = act == 1
        right((26, 24) if sniff else (25, 27), (20, 19) if sniff else (22, 31))
        for k, (bx, key) in enumerate(((20, "p"), (21, "n"), (23, "p")) if sniff else ((22, "p"), (24, "n"),
                                                                                       (23, "p"))):
            base = (19 if sniff else 31) + dy
            f.line((bx - 1, base), (bx - 2 + k, base - 6), "i")
            f.set(bx - 2 + k, base - 7, key)
            f.set(bx - 1 + k, base - 6, key)
        # A basket of cuttings on the other arm.
        f.paint(f.poly([(4, 31 + dy), (13, 31 + dy), (12, 37 + dy), (5, 37 + dy)]), ("o", "g", "h"))
        for x in range(5, 12, 2):
            f.line((x, 33 + dy), (x, 36 + dy), "g")
        for x in range(5, 13, 2):
            f.set(x, 30 + dy, "j")
            f.set(x + 1, 29 + dy, "i")
        f.line((5, 30 + dy), (9, 25 + dy), "h")
        f.line((12, 30 + dy), (9, 25 + dy), "h")
    elif who == "woman":
        head(f, spec, hx, hy, pose)
        right((25, 26), (22, 22 + act) if act else (24, 32))
        left((6, 27), (7, 31))
        # The bucket she carries to the spring.
        f.paint(f.poly([(3, 33 + dy), (12, 33 + dy), (11, 41 + dy), (4, 41 + dy)]), ("o", "g", "h"))
        f.line((3, 35 + dy), (11, 35 + dy), "l")
        f.line((4, 39 + dy), (10, 39 + dy), "l")
        f.line((4, 33 + dy), (7, 30 + dy), "l")
        f.line((11, 33 + dy), (8, 30 + dy), "l")
        f.line((4, 32 + dy), (10, 32 + dy), "m" if act == 1 else "l")
        f.paint(f.ellipse(7.5, 31 + dy, 1.9, 1.9), SKIN)
    elif who == "man":
        f.paint(f.poly([(10, 19 + dy), (13, 18 + dy), (14, 30), (10, 30)]), SECOND)
        f.paint(f.poly([(22, 19 + dy), (19, 18 + dy), (18, 30), (22, 30)]), SECOND)
        head(f, spec, hx, hy, pose)
        if act:                                              # a shrug
            left((6, 25), (4, 22 if act == 1 else 24))
            right((26, 25), (28, 22 if act == 1 else 24))
        else:
            left((7, 27), (8, 32))
            right((25, 27), (24, 32))
    f.outline()
    return f


def draw_child(spec, pose):
    f = Figure(32, 48)
    dy = pose.breath
    act = pose.act
    for x, lean in ((14, -0.4), (18, 0.4)):
        f.paint(f.limb(x, 36, x + lean, 42, 2.1, 1.7), SECOND)
        f.paint(f.limb(x + lean, 42, x + lean, 45, 1.4, 1.4), SKIN)
        f.paint(f.poly([(x + lean - 3, 45), (x + lean + 1.5, 45), (x + lean + 1.5, 47), (x + lean - 3, 47)]),
                ("o", "g", "h"))
    f.paint(f.poly([(11.5, 26 + dy), (14, 24 + dy), (18, 24 + dy), (20.5, 26 + dy), (21, 37), (11, 37)]), MAIN,
            depth=2)
    f.line((11, 34), (20, 34), "g")
    f.set(15, 34, "n")
    head(f, spec, 16, 19 + dy, pose)
    # A wooden sword and big ideas.
    if act == 1:
        arm(f, (11, 27 + dy), (7, 27), (7, 21), MAIN, bare=True, thick=1.7)
        arm(f, (21, 27 + dy), (23, 31), (22, 35), MAIN, bare=True, thick=1.7)
        grip = 7, 20
        f.line(grip, (4, 8), "h")
        f.line((grip[0] + 1, grip[1]), (5, 8), "g")
    elif act == 2:
        arm(f, (11, 27 + dy), (7, 30), (4, 30), MAIN, bare=True, thick=1.7)
        arm(f, (21, 27 + dy), (23, 31), (22, 35), MAIN, bare=True, thick=1.7)
        grip = 4, 31
        f.line(grip, (0, 24), "h")
        f.line((grip[0] + 1, grip[1]), (1, 24), "g")
    else:
        arm(f, (11, 27 + dy), (8, 31), (8, 34 + dy), MAIN, bare=True, thick=1.7)
        arm(f, (21, 27 + dy), (23, 31), (22, 35 + dy), MAIN, bare=True, thick=1.7)
        grip = 8, 35 + dy
        f.line((8, 36 + dy), (3, 44), "h")
        f.line((9, 36 + dy), (4, 44), "g")
    f.line((grip[0] - 2, grip[1] - 1), (grip[0] + 2, grip[1] + 1), "n")
    f.paint(f.ellipse(grip[0] + 0.5, grip[1] + 0.8, 1.7, 1.7), SKIN)
    f.outline()
    return f


PEOPLE = {
    "storekeeper": dict(skin="fair", hair_colour="brown", cloth="brown", second="green", hair="short", hat="cap",
                        beard="moustache", spare=(196, 76, 70), tones=(1, 2)),
    "smith": dict(skin="tan", hair_colour="black", cloth="red", second="brown", hair="crop", beard="full",
                  bare=True, boots="hair", trousers=True, tones=(1, 2)),
    "armorer": dict(skin="tan", hair_colour="red", cloth="teal", second="brown", hair="braid", lips=True,
                    tones=(0, 2)),
    "mage": dict(skin="old", hair_colour="white", cloth="violet", second="violet", hair="long", beard="long",
                 wood=True,
                 hat="pointed", body="robe", spare=(110, 220, 230), collar="n"),
    "innkeeper": dict(skin="fair", hair_colour="red", cloth="blue", second="white", hair="bun", body="dress",
                      lips=True, tones=(0, 2)),
    "barkeep": dict(skin="fair", hair_colour="brown", cloth="white", second="brown", hair="sides",
                    beard="moustache", tones=(0, 1), boots="hair"),
    "elder": dict(skin="old", hair_colour="white", cloth="teal", second="grey", hair="long", beard="long",
                  wood=True,
                  hat="band", body="robe", cloak=True, belt="n"),
    "priest": dict(skin="fair", hair_colour="grey", cloth="cream", second="green", hair="sides", body="robe",
                   tones=(1, 2), belt="i"),
    "herbalist": dict(skin="tan", hair_colour="brown", cloth="ochre", second="green", hair="long", hat="hood",
                      body="dress", lips=True, tones=(1, 2), spare=(214, 98, 150)),
    "woman": dict(skin="fair", hair_colour="blond", cloth="red", second="cream", hair="long", hat="kerchief",
                  body="dress", lips=True, tones=(1, 2), belt="j"),
    "man": dict(skin="tan", hair_colour="brown", cloth="green", second="brown", hair="short", hat="brim",
                boots="hair"),
    "child": dict(skin="fair", hair_colour="blond", cloth="blue", second="brown", hair="short"),
}


IMPORTED = {"smith", "herbalist", "mage", "priest", "child", "armorer", "man", "storekeeper", "innkeeper",
            "barkeep", "elder", "woman"}   # see import_reference.py


def main():
    for who, spec in PEOPLE.items():
        if who in IMPORTED:
            continue
        spec = dict(spec, who=who)
        sheet = Canvas(32 * 8, 48)
        colours = palette(spec)
        for frame in range(8):
            sheet.paste(draw(spec, frame).picture(colours), frame * 32, 0)
        sheet.save("npc_" + who)


if __name__ == "__main__":
    main()
