"""Face portraits for the townsfolk, shown beside what they say and in their shops.

    python tools/art/build_portraits.py

Writes content/world/assets/face_<who>.png, 48 x 44: head and shoulders turned a little towards the words
on the right, lit from the upper right. Forms are shaded as rounded solids, then features are placed by
hand. All art is original.
"""
import math

from pixels import Canvas

W, H = 48, 44
LIGHT = (0.55, -0.6, 0.58)
_n = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _n for c in LIGHT)

INK = (20, 12, 28)
WHITE = (240, 236, 228)

SKINS = {"fair": [(128, 62, 72), (192, 112, 98), (230, 156, 124), (248, 192, 154), (255, 222, 190)],
         "tan": [(98, 50, 54), (154, 90, 72), (196, 130, 92), (226, 166, 118), (244, 198, 152)],
         "old": [(116, 70, 80), (174, 120, 112), (212, 162, 140), (234, 196, 172), (248, 224, 206)]}
HAIR = {"brown": [(48, 26, 34), (92, 54, 44), (140, 88, 58), (184, 132, 86)],
        "black": [(22, 18, 34), (46, 40, 64), (74, 70, 102), (116, 116, 150)],
        "red": [(84, 26, 32), (146, 52, 38), (204, 96, 50), (240, 150, 84)],
        "blond": [(120, 76, 42), (182, 130, 62), (226, 182, 96), (250, 226, 150)],
        "white": [(96, 98, 130), (160, 164, 190), (210, 214, 230), (246, 248, 252)],
        "grey": [(66, 64, 86), (112, 112, 134), (160, 162, 180), (206, 208, 220)]}
CLOTH = {"red": [(72, 20, 40), (128, 36, 52), (184, 70, 66)],
         "blue": [(26, 32, 80), (44, 68, 132), (88, 124, 190)],
         "green": [(22, 46, 46), (44, 88, 64), (90, 136, 84)],
         "brown": [(48, 28, 32), (90, 56, 44), (138, 94, 58)],
         "violet": [(40, 22, 70), (80, 44, 122), (128, 84, 172)],
         "grey": [(46, 48, 68), (82, 86, 108), (130, 136, 158)],
         "cream": [(132, 110, 112), (192, 172, 150), (236, 224, 194)],
         "teal": [(20, 52, 70), (34, 94, 108), (80, 146, 142)],
         "ochre": [(100, 62, 36), (162, 112, 46), (212, 164, 72)],
         "white": [(128, 128, 160), (192, 194, 214), (238, 240, 250)],
         "leather": [(58, 34, 34), (104, 64, 46), (152, 100, 64)]}
GOLD = [(150, 92, 40), (246, 196, 82)]
STEEL = [(92, 104, 140), (214, 224, 242)]
EYES = {"brown": (92, 52, 40), "blue": (54, 96, 168), "green": (52, 112, 76), "grey": (90, 98, 120),
        "amber": (170, 110, 40), "violet": (110, 70, 160)}


def unit(x, y, z):
    n = math.sqrt(x * x + y * y + z * z) or 1
    return x / n, y / n, z / n


class Portrait:
    """Pixels hold (material, value 0..1) until the end, so that each material shades on its own ramp."""

    def __init__(self, spec):
        self.spec = spec
        self.px = {}
        self.ramps = {"skin": SKINS[spec["skin"]], "hair": HAIR[spec["hair_colour"]],
                      "main": CLOTH[spec["cloth"]], "second": CLOTH[spec["second"]],
                      "gold": GOLD, "steel": STEEL}
        if spec.get("beard_colour"):
            self.ramps["beard"] = HAIR[spec["beard_colour"]]
        else:
            self.ramps["beard"] = self.ramps["hair"]
        self.fixed = {}   # pixels with a final colour

    # ---- Shapes --------------------------------------------------------------------------------

    @staticmethod
    def ellipse_mask(cx, cy, rx, ry):
        out = {}
        for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
            for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
                u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                d = u * u + v * v
                if d <= 1 and 0 <= x < W and 0 <= y < H:
                    out[(x, y)] = unit(u, v, math.sqrt(max(0.0, 1 - d)) * 1.1)
        return out

    @staticmethod
    def poly_mask(points):
        out = set()
        ys = [p[1] for p in points]
        for y in range(max(0, math.floor(min(ys))), min(H, math.ceil(max(ys)) + 1)):
            xs = []
            j = len(points) - 1
            for i in range(len(points)):
                (ax, ay), (bx, by) = points[i], points[j]
                if (ay > y + 0.5) != (by > y + 0.5):
                    xs.append((bx - ax) * (y + 0.5 - ay) / (by - ay) + ax)
                j = i
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                for x in range(max(0, math.ceil(a - 0.5)), min(W, math.floor(b - 0.5) + 1)):
                    out.add((x, y))
        return out

    def solid(self, material, ellipses, clip=None, bias=0.0):
        """A union of rounded solids. Each pixel takes the normal of the nearest surface."""
        best = {}
        for (cx, cy, rx, ry, lift) in ellipses:
            for at, n in self.ellipse_mask(cx, cy, rx, ry).items():
                z = n[2] * min(rx, ry) + lift
                if at not in best or z > best[at][0]:
                    best[at] = (z, n)
        for at, (_, n) in best.items():
            if clip is None or at in clip:
                self.px[at] = (material, self.shade(n) + bias)
                self.fixed.pop(at, None)
        return set(best) if clip is None else set(best) & clip

    def flat(self, material, mask, tilt=(0.0, 0.0), bias=0.0):
        """A gently curved surface over a flat shape: rounded at its edges, facing out."""
        if not mask:
            return mask
        xs = [x for x, _ in mask]
        ys = [y for _, y in mask]
        cx, cy = (min(xs) + max(xs) + 1) / 2, (min(ys) + max(ys) + 1) / 2
        rx, ry = max(1, (max(xs) - min(xs) + 1) / 2), max(1, (max(ys) - min(ys) + 1) / 2)
        for (x, y) in mask:
            u, v = (x + 0.5 - cx) / rx * 0.8 + tilt[0], (y + 0.5 - cy) / ry * 0.5 + tilt[1]
            n = unit(u, v, math.sqrt(max(0.05, 1 - u * u - v * v)))
            self.px[(x, y)] = (material, self.shade(n) + bias)
            self.fixed.pop((x, y), None)
        return mask

    @staticmethod
    def shade(n):
        key = max(0.0, n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2])
        return 0.3 + 0.55 * key + 0.2 * max(0.0, n[2]) - 0.12 * max(0.0, n[1])

    def put(self, x, y, colour):
        if 0 <= x < W and 0 <= y < H:
            self.fixed[(x, y)] = colour

    def tone(self, material, index):
        return self.ramps[material][index]

    def darken(self, x, y, steps=1):
        """Moves an already shaded pixel down its ramp."""
        at = (x, y)
        if at in self.px:
            m, v = self.px[at]
            ramp = self.ramps[m]
            self.px[at] = (m, v - steps / len(ramp))
            self.fixed.pop(at, None)

    def lighten(self, x, y, steps=1):
        self.darken(x, y, -steps)

    def material_at(self, x, y):
        return self.px.get((x, y), (None, 0))[0]

    # ---- Output ---------------------------------------------------------------------------------

    def colour_of(self, at):
        if at in self.fixed:
            return self.fixed[at]
        m, v = self.px[at]
        ramp = self.ramps[m]
        return ramp[max(0, min(len(ramp) - 1, int(v * len(ramp))))]

    def picture(self):
        filled = set(self.px) | set(self.fixed)
        out = Canvas(W, H)
        for at in filled:
            out.put(at[0], at[1], self.colour_of(at))
        # An ink line round the figure, except along the bottom where the picture is cut.
        for y in range(H - 1):
            for x in range(W):
                if (x, y) in filled:
                    continue
                if any((x + dx, y + dy) in filled for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    out.put(x, y, INK)
        return out


# ---- The parts of a person ------------------------------------------------------------------------

def shoulders(p, s):
    """Body from the collar bones down, cut by the frame."""
    broad = s.get("broad", 0)
    top = 33 if not s.get("child") else 36
    body = p.poly_mask([(3 - broad, H), (5 - broad, top + 5), (12 - broad, top), (24, top - 2),
                        (36 + broad, top), (43 + broad, top + 5), (45 + broad, H)])
    material = "skin" if s.get("bare") else "main"
    p.solid(material, [(24, top + 16, 22 + broad, 16, 0)], clip=body)
    # Neck: shadowed under the jaw.
    neck = p.poly_mask([(20, 26), (29, 26), (30, top + 2), (19, top + 2)])
    p.solid("skin", [(25, 30, 6, 8, 0)], clip=neck, bias=-0.12)
    for x in range(19, 31):
        p.darken(x, 29, 1)
    return top


def collar(p, s, top):
    kind = s.get("collar", "v")
    if kind == "v":
        v = p.poly_mask([(19, top - 1), (30, top - 1), (25, top + 7)])
        p.solid("skin", [(25, top + 1, 6, 6, 0)], clip=v, bias=-0.1)
        for k in range(8):
            p.put(19 + k * 0.75, top - 1 + k, p.tone("second", 1))
            p.put(30 - k * 0.75, top - 1 + k, p.tone("second", 1))
    elif kind == "high":
        band = p.poly_mask([(18, top - 2), (31, top - 2), (32, top + 2), (17, top + 2)])
        p.solid("second", [(24.5, top, 8, 4, 0)], clip=band)
    elif kind == "round":
        for x in range(18, 32):
            y = top - 1 + round(((x - 24.5) / 7) ** 2 * -2 + 2)
            p.put(x, y, p.tone("second", 2))
            p.put(x, y + 1, p.tone("second", 1))


def head(p, s):
    """Skull, jaw, ear: the face is turned a quarter towards the right."""
    child = s.get("child")
    cy = (17 if not child else 20) + s.get("drop", 0)
    jaw = s.get("jaw", 0)
    shapes = [(23, cy, 10.5, 11.5, 0),                     # skull
              (26.5, cy + 6.5, 8 + jaw * 0.5, 8.5 - (2 if child else 0), 1.5),   # cheek and jaw
              (31.5, cy + 3, 3.4, 4.5, 1.2)]               # the near side of the face, towards us
    if child:
        shapes = [(23, cy, 11, 11.5, 0), (26.5, cy + 5, 8.5, 7, 1.5), (31, cy + 3, 3.6, 4.2, 1.2)]
    face = p.solid("skin", shapes)
    # Chin a little forward and the jaw line darker where it turns away.
    ear = p.solid("skin", [(15.5, cy + 4, 2.4, 3.6, 0)], bias=-0.05)
    for y in range(cy + 2, cy + 7):
        p.darken(16, y, 1)
    return cy, face


def features(p, s, cy):
    """Eyes, brows, nose, mouth. Near eye at the right, the far one narrower."""
    eye = EYES[s.get("eyes", "brown")]
    old = s.get("age", 0)
    ey = cy + 3
    brow = p.tone("hair", 1)
    if s.get("brow_light"):
        brow = p.tone("hair", 1)
    # Sockets: a soft shadow over both eyes.
    for x in range(19, 34):
        p.darken(x, ey - 1, 1)
    dark = tuple(int(c * 0.55) for c in eye)
    # Far eye (4 wide, foreshortened).
    fx = 19
    for k in range(1, 4):
        p.put(fx + k, ey - 1, INK)
    p.put(fx, ey, p.tone("skin", 1))
    p.put(fx + 1, ey, dark)
    p.put(fx + 2, ey, eye)
    p.put(fx + 3, ey, WHITE)
    p.put(fx + 1, ey + 1, eye)
    p.put(fx + 2, ey + 1, eye)
    # Near eye (5 wide), a dark pupil and a glint.
    nx = 27
    for k in range(0, 5):
        p.put(nx + k, ey - 1, INK)
    if s.get("lashes"):
        p.put(nx + 5, ey - 2, INK)
    p.put(nx, ey, WHITE)
    p.put(nx + 1, ey, dark)
    p.put(nx + 2, ey, dark)
    p.put(nx + 3, ey, WHITE)
    p.put(nx + 4, ey, WHITE)
    p.put(nx, ey + 1, p.tone("skin", 1))
    p.put(nx + 1, ey + 1, eye)
    p.put(nx + 2, ey + 1, eye)
    p.put(nx + 3, ey + 1, eye)
    p.put(nx + 4, ey + 1, p.tone("skin", 1))
    if s.get("lashes"):
        p.put(nx - 2, ey - 1, INK)
    for x in range(nx, nx + 5):
        p.darken(x, ey + 2, 1)          # lower lid
    # Brows.
    lift = s.get("brow_lift", 0)
    for x, dy in ((19, 1), (20, 0), (21, 0), (22, 0)):
        p.put(x, ey - 4 + dy - lift, brow)
    for x, dy in ((26, 1), (27, 0), (28, 0), (29, 0), (30, 0), (31, 1)):
        p.put(x, ey - 4 + dy - lift, brow)
    if s.get("bushy"):
        for x in (20, 21, 27, 28, 29):
            p.put(x, ey - 4 - lift, brow)
    # Nose: the bridge lit, the side and the tip's shadow.
    for y in range(ey, ey + 4):
        p.lighten(25 + (y - ey) // 2, y, 1)
        p.darken(24, y + 1, 1)
    tip = (26 + s.get("nose", 0), ey + 5)
    p.put(tip[0], tip[1], p.tone("skin", 3))
    p.put(tip[0] + 1, tip[1], p.tone("skin", 2))
    p.put(tip[0] - 1, tip[1] + 1, p.tone("skin", 0))
    p.put(tip[0], tip[1] + 1, p.tone("skin", 1))
    p.put(tip[0] + 1, tip[1] + 1, p.tone("skin", 1))
    for x, y in ((28, ey - 2), (29, ey - 2), (31, ey + 3), (32, ey + 3), (31, ey + 4), (26, ey + 2), (27, ey + 4)):
        if p.material_at(x, y) == "skin" and (x, y) not in p.fixed:
            p.put(x, y, p.tone("skin", 4))
    # Mouth.
    my = ey + 8
    lips = s.get("lips")
    if lips:
        for x in range(24, 29):
            p.put(x, my, lips[0])
        for x in range(25, 28):
            p.put(x, my + 1, lips[1])
        p.put(24, my, INK)
    else:
        for x in range(24, 29):
            p.put(x, my, p.tone("skin", 0))
        p.put(29, my - 1, p.tone("skin", 0) if s.get("smile") else p.tone("skin", 1))
        p.put(23, my - 1, p.tone("skin", 0) if s.get("smile") else p.tone("skin", 1))
        for x in range(25, 28):
            p.lighten(x, my + 1, 1)
    # Cheek colour and the years.
    if s.get("blush"):
        p.put(30, ey + 4, s["blush"])
        p.put(31, ey + 4, s["blush"])
    if old:
        p.put(32, ey + 2, p.tone("skin", 1))
        p.put(31, ey + 3, p.tone("skin", 1))
        p.put(22, my - 2, p.tone("skin", 1))
        p.put(30, my - 2, p.tone("skin", 1))
        for x in range(21, 24):
            p.put(x, ey - 6 - lift, p.tone("skin", 1))
        for x in range(26, 30):
            p.put(x, ey - 6 - lift, p.tone("skin", 1))


def hair(p, s, cy, face):
    style = s.get("hair", "short")
    vol = [(22.5, cy - 1.5, 12, 11.5, 0)]
    if style in ("long", "braid"):
        vol += [(16, cy + 14, 7, 14, -2)]
    if style == "bun":
        vol += [(16, cy - 9, 5, 4.5, 1)]
    if style == "curly":
        vol = [(22.5, cy - 1.5, 13, 12, 0), (13, cy + 5, 5, 7, -1)]
    mask = set()
    for (cx, y0, rx, ry, _) in vol:
        mask |= set(p.ellipse_mask(cx, y0, rx, ry))

    def fringe(x):
        # The hairline across the forehead, falling towards the back.
        base = {"short": cy - 5, "long": cy - 4, "bun": cy - 6, "crop": cy - 6, "braid": cy - 5,
                "curly": cy - 4, "sides": cy - 1, "swept": cy - 4}[style]
        wave = (0.9 * math.sin(x * 1.3)) if style in ("short", "long", "curly", "swept") else 0
        if style == "swept":
            base += (x - 24) * 0.18
        return base + wave + max(0, x - 32) * 0.6

    keep = set()
    for (x, y) in mask:
        in_face = (x, y) in face
        if style == "sides":
            # Bald on top: only the back and the side above the ear.
            if (x <= 18 and cy - 4 <= y <= cy + 6) or (x <= 14 and y <= cy + 9 and y >= cy - 6):
                keep.add((x, y))
            continue
        if not in_face:
            if style in ("long", "braid") or y < cy + 6 or x < 18:
                if style in ("short", "crop", "swept", "bun", "curly") and y > cy + 8 and x > 13:
                    continue
                keep.add((x, y))
        elif y < fringe(x) or (x < 18 and y < cy + 3):
            keep.add((x, y))
    if style == "long":
        # A lock in front of the far side of the face.
        keep |= p.poly_mask([(17, cy - 4), (21, cy - 4), (19, cy + 10), (16, cy + 12)])
    p.solid("hair", vol, clip=keep)
    # Strands: darker lines following the hair outward from the crown, and a band of shine.
    crown = (21, cy - 10)
    for (x, y) in keep:
        ang = math.atan2(y - crown[1], x - crown[0])
        phase = (ang * 11 + math.hypot(x - crown[0], y - crown[1]) * 0.12) % 1.0
        inner = all((x + dx, y + dy) in keep for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if phase < 0.2 and inner:
            p.darken(x, y, 1)
    for (x, y) in keep:
        r = math.hypot(x - 23, (y - (cy - 1)) * 1.05)
        if 8.2 < r < 9.6 and x > 18 and y < cy - 2:
            p.lighten(x, y, 2)
    if style == "braid":
        for k in range(5):
            p.solid("hair", [(13.5 - k * 0.3, cy + 12 + k * 4, 3, 2.4, 0)])
        p.solid("second", [(12.4, cy + 31, 2.2, 1.6, 0)])
    if style == "bun":
        for x in range(13, 20):
            p.put(x, cy - 6 - (1 if x in (15, 16, 17) else 0), p.tone("main", 2))


def beard(p, s, cy):
    kind = s.get("beard")
    ey = cy + 3
    my = ey + 8
    if not kind:
        return
    if kind in ("moustache", "full", "long"):
        must = p.poly_mask([(22, my - 2), (25, my - 3), (29, my - 3), (32, my - 1), (31, my + 1), (28, my - 1),
                            (24, my - 1), (22, my + 1)])
        p.flat("beard", must, bias=0.05)
    if kind == "full":
        m = p.poly_mask([(16, cy + 4), (19, cy + 7), (22, my + 1), (31, my + 1), (34, my - 4), (35, my + 1),
                         (32, my + 6), (26, my + 9), (20, my + 6), (16, cy + 10)])
        p.solid("beard", [(25, my + 1, 10, 9, 0)], clip=m - set((x, my) for x in range(24, 29)))
        for x in range(24, 29):
            p.put(x, my + 1, p.tone("skin", 0))
    if kind == "long":
        m = p.poly_mask([(17, cy + 5), (21, my), (31, my + 1), (34, my - 3), (34, my + 4), (31, my + 12),
                         (27, H), (21, H), (18, my + 8)])
        p.solid("beard", [(26, my + 6, 10, 14, 0)], clip=m - set((x, my) for x in range(24, 29)))
        for (x, y) in m:
            if (x * 3 + y) % 5 == 0 and y > my + 2:
                p.darken(x, y, 1)
    if kind == "stubble":
        for (x, y) in p.poly_mask([(19, cy + 7), (33, cy + 7), (32, my + 3), (26, my + 6), (20, my + 3)]):
            if (x + y) % 2 == 0 and p.material_at(x, y) == "skin":
                p.darken(x, y, 1)


def hat(p, s, cy):
    kind = s.get("hat")
    if kind == "cap":
        p.solid("main", [(23, cy - 7, 12, 6, 0)],
                clip=p.poly_mask([(10, cy - 4), (14, cy - 11), (23, cy - 14), (32, cy - 11), (36, cy - 4)]))
        p.flat("main", p.poly_mask([(24, cy - 5), (37, cy - 6), (40, cy - 3), (26, cy - 2)]), bias=-0.15)
    elif kind == "pointed":
        cone = p.poly_mask([(12, cy - 6), (17, cy - 12), (23, cy - 17), (30, cy - 19), (36, cy - 17),
                            (31, cy - 15), (29, cy - 11), (32, cy - 6)])
        p.solid("main", [(22, cy - 8, 12, 12, 0), (30, cy - 16, 6, 3, 0)], clip=cone)
        brim = p.poly_mask([(4, cy - 5), (14, cy - 9), (34, cy - 9), (44, cy - 5), (34, cy - 2), (14, cy - 2)])
        p.solid("main", [(24, cy - 5, 20, 5, 0)], clip=brim, bias=0.05)
        for x in range(14, 35):
            p.put(x, cy - 8, GOLD[1] if x % 6 else GOLD[0])
        p.put(36, cy - 17, GOLD[1])
        p.put(37, cy - 16, GOLD[1])
    elif kind == "kerchief":
        m = p.poly_mask([(10, cy + 2), (11, cy - 8), (18, cy - 13), (28, cy - 13), (34, cy - 8), (34, cy - 4),
                         (26, cy - 6), (18, cy - 3), (15, cy + 6), (12, cy + 10), (8, cy + 8)])
        p.solid("second", [(22, cy - 3, 13, 12, 0)], clip=m)
        for x in range(12, 34, 4):
            for y in range(cy - 12, cy + 8, 4):
                if p.material_at(x, y) == "second":
                    p.put(x, y, p.tone("main", 2))
    elif kind == "hood":
        outer = p.poly_mask([(6, H), (6, cy + 6), (8, cy - 6), (15, cy - 13), (25, cy - 15), (34, cy - 11),
                             (39, cy - 2), (38, cy + 10), (34, cy + 14), (33, cy - 3), (27, cy - 8),
                             (19, cy - 6), (15, cy + 2), (14, cy + 14), (16, H)])
        p.solid("second", [(22, cy, 17, 16, 0)], clip=outer)
        for y in range(cy - 7, cy + 14):
            p.darken(33 + (1 if y > cy + 2 else 0), y, 1)
    elif kind == "brim":
        crown = p.poly_mask([(14, cy - 5), (16, cy - 15), (31, cy - 15), (33, cy - 5)])
        p.solid("second", [(23.5, cy - 9, 10, 8, 0)], clip=crown)
        for x in range(15, 33):
            p.put(x, cy - 7, p.tone("main", 1))
        brim = p.poly_mask([(3, cy - 2), (10, cy - 6), (38, cy - 6), (45, cy - 2), (38, cy), (10, cy)])
        p.solid("second", [(24, cy - 3, 22, 4, 0)], clip=brim, bias=0.1)
        for x in range(9, 40):
            p.darken(x, cy, 1)
    elif kind == "band":
        for x in range(13, 34):
            y = cy - 6 + round(((x - 23) / 11) ** 2 * 2)
            p.put(x, y, GOLD[1] if x % 5 else GOLD[0])
        p.put(28, cy - 6, (110, 220, 230))
        p.put(29, cy - 6, (200, 250, 250))


def extras(p, s, cy, top):
    who = s["who"]
    if who in ("storekeeper", "smith", "herbalist", "innkeeper", "barkeep"):
        # Apron straps or bib.
        key = "second"
        if who == "smith":
            bib = p.poly_mask([(14, H), (16, top + 4), (33, top + 4), (35, H)])
            p.flat("second", bib, bias=-0.05)
            for x in (17, 32):
                p.put(x, top + 4, STEEL[1])
            for k in range(6):
                p.put(14 - k * 0.4, top + 3 - k, p.tone("second", 0))
                p.put(35 + k * 0.4, top + 3 - k, p.tone("second", 0))
        elif who == "barkeep":
            for side in (1, -1):
                vest = p.poly_mask([(24 - 6 * side, top + 2), (24 - 18 * side, top + 3), (24 - 20 * side, H),
                                    (24 - 7 * side, H)])
                p.flat("second", vest, bias=0.05 if side < 0 else -0.05)
            for y in range(top + 6, H, 4):
                p.put(18, y, GOLD[1])
        else:
            for x0 in (16, 33):
                for y in range(top + 1, H):
                    p.put(x0 + (y - top) * (0.15 if x0 < 24 else -0.15), y, p.tone(key, 2))
                    p.put(x0 + 1 + (y - top) * (0.15 if x0 < 24 else -0.15), y, p.tone(key, 1))
    if who == "armorer":
        for cx in (8, 40):
            p.solid("steel", [(cx, top + 6, 8, 6, 0)])
            p.put(cx - 2, top + 3, WHITE)
        p.put(24, top + 6, GOLD[1])
    if who == "mage":
        for x in range(18, 31):
            p.put(x, top - 1, GOLD[1])
        p.put(24, top + 2, (110, 220, 230))
        p.put(25, top + 2, (200, 250, 250))
    if who == "priest":
        for x0 in (17, 31):
            band = p.poly_mask([(x0 - 2, top - 1), (x0 + 2, top - 1), (x0 + 2, H), (x0 - 2, H)])
            p.flat("second", band)
            for y in (top + 7, top + 9):
                for x in range(x0 - 1, x0 + 2):
                    p.put(x, y, GOLD[1])
    if who == "elder":
        cloak = p.poly_mask([(2, H), (4, top + 6), (12, top - 1), (17, top + 3), (16, H)])
        p.flat("second", cloak, bias=-0.05)
        p.solid("gold", [(14, top + 4, 2, 2, 0)])
    if who == "woman":
        for x in range(17, 32, 3):
            p.put(x, top + 3, p.tone("second", 2))
    if who == "child":
        for x in range(20, 30):
            p.put(x, top + 1, p.tone("second", 1))


PEOPLE = {
    "storekeeper": dict(skin="fair", hair_colour="brown", cloth="brown", second="green", hair="short", hat="cap",
                        beard="moustache", eyes="brown", smile=True, collar="round", nose=1),
    "smith": dict(skin="tan", hair_colour="black", cloth="red", second="leather", hair="crop", beard="full",
                  bare=True, broad=2, jaw=1, eyes="amber", bushy=True, collar=None),
    "armorer": dict(skin="tan", hair_colour="red", cloth="teal", second="brown", hair="braid", eyes="green",
                    lips=((168, 74, 76), (200, 104, 96)), lashes=True, collar="high"),
    "mage": dict(skin="old", hair_colour="white", cloth="violet", second="violet", hair="long", beard="long",
                 hat="pointed", drop=2, eyes="violet", age=1, bushy=True, brow_light=True, collar=None),
    "innkeeper": dict(skin="fair", hair_colour="red", cloth="blue", second="white", hair="bun", eyes="blue",
                      lips=((172, 70, 80), (210, 110, 104)), lashes=True, smile=True, blush=(234, 136, 120),
                      collar="round"),
    "barkeep": dict(skin="fair", hair_colour="brown", cloth="white", second="brown", hair="sides",
                    beard="moustache", eyes="grey", broad=1, collar="v", jaw=1),
    "elder": dict(skin="old", hair_colour="white", cloth="teal", second="grey", hair="long", beard="long",
                  hat="band", eyes="grey", age=1, bushy=True, brow_light=True, collar=None),
    "priest": dict(skin="fair", hair_colour="grey", cloth="cream", second="green", hair="sides", eyes="brown",
                   age=1, smile=True, collar="high"),
    "herbalist": dict(skin="tan", hair_colour="brown", cloth="ochre", second="green", hair="long", hat="hood",
                      eyes="green", lips=((150, 64, 70), (190, 96, 86)), lashes=True, collar="v"),
    "woman": dict(skin="fair", hair_colour="blond", cloth="red", second="cream", hair="long", hat="kerchief",
                  eyes="blue", lips=((176, 70, 82), (214, 112, 106)), lashes=True, blush=(236, 140, 124),
                  collar="round"),
    "man": dict(skin="tan", hair_colour="brown", cloth="green", second="brown", hair="short", hat="brim",
                eyes="brown", beard="stubble", collar="v", jaw=1),
    "child": dict(skin="fair", hair_colour="blond", cloth="blue", second="brown", hair="swept", eyes="blue",
                  child=True, smile=True, blush=(240, 150, 130), collar="round", brow_lift=1),
}


def paint(who, spec):
    s = dict(spec, who=who)
    p = Portrait(s)
    if s.get("hair") in ("long", "braid") and s.get("hat") != "hood":
        pass
    top = shoulders(p, s)
    collar(p, s, top)
    extras(p, s, 0, top)
    if s.get("hat") == "hood":
        hat(p, s, 17)
    cy, face = head(p, s)
    hair(p, s, cy, face)
    if s.get("hair") in ("short", "crop", "sides", "swept", "bun", "curly") and s.get("hat") not in ("kerchief",):
        p.solid("skin", [(15.5, cy + 4, 2.4, 3.6, 0)], bias=-0.05)
        for y in range(cy + 2, cy + 7):
            p.darken(16, y, 1)
        p.put(15, cy + 3, p.tone("skin", 1))
        p.put(15, cy + 4, p.tone("skin", 1))
    features(p, s, cy)
    beard(p, s, cy)
    if s.get("hat") != "hood":
        hat(p, s, cy)
    return p.picture()


IMPORTED = {"smith", "herbalist", "mage", "priest", "child", "armorer", "man", "storekeeper", "innkeeper",
            "barkeep", "elder", "woman"}   # see import_reference.py


def main():
    for who, spec in PEOPLE.items():
        if who in IMPORTED:
            continue
        paint(who, spec).save("face_" + who, limit=24)


if __name__ == "__main__":
    main()
