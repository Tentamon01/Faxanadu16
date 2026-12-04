"""The nine house fronts of the town.

    python tools/art/build_houses.py

Writes one PNG per building into content/world/assets (at most 15 colours each), and
tools/content/house_points.json: where each house smokes and glows, for gen_world_maps.py.

Every house stands on the bottom row with its door in the horizontal centre. Shop signs are
pictures, not words. Light comes from the moon on the left. All art is original.
"""
import json
import math
import random

from pixels import ROOT, Canvas, Noise, dither

INK = (12, 10, 20)
S1, S2, S3, S4 = (32, 36, 56), (56, 64, 88), (84, 96, 118), (124, 138, 152)
P2 = (136, 122, 120)                            # plaster in the moonlight
P1 = S3                                         # its shadow is cool, like the stone
W1, W2, W3 = (40, 24, 32), (78, 48, 40), (124, 84, 52)
LAMP, GLOW = (255, 216, 120), (206, 122, 52)

ROOFS = {                                       # dark, light
    "red": ((98, 40, 52), (150, 68, 62)),
    "blue": ((40, 52, 94), (66, 88, 138)),
    "green": ((34, 66, 58), (62, 104, 78)),
    "violet": ((62, 36, 92), (104, 64, 138)),
    "teal": ((30, 62, 78), (52, 100, 112)),
    "thatch": ((96, 70, 40), (170, 132, 66)),
}


def hashed(*parts):
    value = 2166136261
    for part in parts:
        value = ((value ^ int(part)) * 16777619) & 0xFFFFFFFF
    return (value >> 8) % 1000


class House:
    def __init__(self, name, w, h, roof, seed):
        self.name, self.w, self.h = name, w, h
        self.c = Canvas(w, h)
        self.dark, self.light = ROOFS[roof]
        self.rng = random.Random(seed)
        self.seed = seed
        self.cx = w // 2
        self.smoke, self.glows, self.embers = [], [], []

    # ---- Materials -------------------------------------------------------------------------

    def block(self, x, y, w, h, fill, light, dark):
        for yy in range(h):
            for xx in range(w):
                colour = fill
                if yy == 0 or xx == 0:
                    colour = light
                if yy == h - 1 or xx == w - 1:
                    colour = dark
                self.c.put(x + xx, y + yy, colour)

    def stonework(self, x0, y0, w, h, quoins=True):
        c = self.c
        c.rect(x0, y0, w, h, INK)
        y, row = y0, 0
        while y < y0 + h:
            tall = min(self.rng.choice((7, 8, 8, 9)), y0 + h - y)
            x = x0 - self.rng.randint(0, 9)
            while x < x0 + w:
                wide = self.rng.randint(9, 18)
                left, right = max(x, x0), min(x + wide - 1, x0 + w)
                if right - left > 1 and tall > 2:
                    tone = hashed(x, y, self.seed) % 8
                    fill = S1 if tone == 0 else S3 if tone == 1 else S2
                    light = S2 if fill == S1 else S4 if fill == S3 else S3
                    self.block(left, y, right - left, tall - 1, fill, light, S1)
                    c.put(left, y, fill)                      # worn corners
                    c.put(right - 1, y + tall - 2, INK)
                    if tone > 5 and right - left > 6:
                        c.put(left + 3, y + 3, S1)
                        c.put(left + 4, y + 3, S1)
                        c.put(left + 3, y + 4, S3)
                x += wide
            y, row = y + tall, row + 1
        if quoins:
            for side in (0, 1):
                y, row = y0, 0
                while y < y0 + h - 3:
                    wide = 11 if row % 2 == 0 else 8
                    x = x0 if side == 0 else x0 + w - wide
                    c.rect(x, y, wide, 9, INK)
                    self.block(x, y, wide - (side == 0), min(8, y0 + h - y),
                               S3 if side == 0 else S2, S4 if side == 0 else S3, S1)
                    y, row = y + 9, row + 1
        c.rect(x0, y0 + h - 3, w, 3, S1)                      # plinth
        c.rect(x0, y0 + h - 3, w, 1, S3)
        for x in range(x0, x0 + w, 13):
            c.rect(x, y0 + h - 2, 1, 2, INK)

    def plaster(self, x0, y0, w, h):
        noise = Noise(self.seed + 5)
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                shade = noise.fractal(x, y, 8, 3)
                under_eave = (y - y0) < 3 + dither(x, y) * 4
                right = (x - x0) / w
                colour = P1 if under_eave or right + dither(x, y) * 0.3 > 0.93 else P2
                if shade < 0.24 and (x + y) % 2 == 0 or hashed(x, y, 3) % 131 == 0:
                    colour = P1                              # weathering
                self.c.put(x, y, colour)
        for _ in range(max(1, w // 50)):                      # hair cracks
            x, y = self.rng.randrange(x0 + 4, x0 + w - 4), self.rng.randrange(y0 + 4, y0 + h - 8)
            for _ in range(self.rng.randint(4, 10)):
                self.c.put(x, y, P1)
                x += self.rng.choice((-1, 0, 1))
                y += 1

    def beam(self, x, y, w, h):
        c = self.c
        c.rect(x, y, w, h, W2)
        if w >= h:
            c.rect(x, y, w, 1, W3)
            c.rect(x, y + h - 1, w, 1, W1)
            for gx in range(x + 3, x + w - 6, 11):
                c.rect(gx, y + 1 + hashed(gx, y) % max(1, h - 2), 3 + hashed(gx, 1) % 4, 1, W1)
            for px in (x + 2, x + w - 3):
                c.put(px, y + h // 2, INK)
        else:
            c.rect(x, y, 1, h, W3)
            c.rect(x + w - 1, y, 1, h, W1)
            for gy in range(y + 3, y + h - 6, 10):
                c.rect(x + 1 + hashed(x, gy) % max(1, w - 2), gy, 1, 3 + hashed(gy, 2) % 4, W1)
            for py in (y + 2, y + h - 3):
                c.put(x + w // 2, py, INK)

    def brace(self, x0, y0, x1, y1):
        self.c.line((x0, y0), (x1, y1), W2, 4)
        self.c.line((x0 - 1, y0 - 1), (x1 - 1, y1 - 1), W3)
        self.c.line((x0 + 1, y0 + 2), (x1 + 1, y1 + 2), W1)

    def shingles(self, points, split=None, tall=5, wide=8):
        """A tiled roof; slopes right of `split` are turned from the moon."""
        c = self.c
        top = min(p[1] for p in points)
        split = self.cx if split is None else split
        patch = Noise(self.seed + 9)

        def colour(x, y):
            row = int((y - top) // tall)
            along = x + (row % 2) * (wide // 2)
            ly, lx = (y - int(top)) % tall, along % wide
            tone = hashed(row, along // wide, self.seed) % 12
            moonlit = x < split + (y - top) * 0.15
            face = self.light if moonlit else self.dark
            if tone == 0:
                face = self.dark
            elif tone == 1 and not moonlit:
                face = self.light
            if patch.fractal(x, y, 16, 3) > 0.72:
                face = self.dark
            if ly == tall - 1:
                return INK
            if lx == 0:
                return self.dark if face == self.light else INK
            if ly == 0:
                return face
            if ly >= tall - 2 and (lx in (1, wide - 1)):
                return self.dark
            return face

        c.polygon(points, colour)
        for a, b in zip(points, points[1:] + points[:1]):
            if abs(a[1] - b[1]) < 1:
                continue                                      # eaves and ridges are drawn by the caller
            c.line(a, b, W1, 2)
            left_side = (a[0] + b[0]) / 2 < self.cx
            c.line((a[0] + (1 if left_side else -1), a[1]), (b[0] + (1 if left_side else -1), b[1]),
                   W3 if left_side else W2)

    def ridge(self, x0, x1, y):
        c = self.c
        c.rect(x0 - 1, y - 2, x1 - x0 + 2, 4, W1)
        c.rect(x0, y - 2, x1 - x0, 2, W3)
        c.rect(x0, y, x1 - x0, 1, W2)
        for x in range(int(x0) + 4, int(x1) - 2, 9):
            c.rect(x, y - 4, 2, 2, W2)

    def eave(self, x0, x1, y):
        """The fascia board under a roof and the shadow it throws on the wall."""
        c = self.c
        for x in range(int(x0), int(x1)):
            if c.get(x, y + 5) is not None:
                for dy in range(3, 7):
                    under = c.get(x, y + dy)
                    if under is None:
                        continue
                    if dy < 5 or (x + dy) % 2:
                        c.put(x, y + dy, {P2: P1, S4: S2, S3: S1, S2: S1, S1: INK, W3: W2, W2: W1,
                                          LAMP: GLOW}.get(under, under))
        c.rect(x0, y - 1, x1 - x0, 4, W2)
        c.rect(x0, y - 1, x1 - x0, 1, W3)
        c.rect(x0, y + 2, x1 - x0, 1, W1)
        for x in range(int(x0) + 3, int(x1) - 3, 12):
            c.rect(x, y + 3, 4, 2, W1)
            c.put(x + 1, y + 3, W2)

    # ---- Openings --------------------------------------------------------------------------

    def voussoirs(self, cx, cy, inner, outer, count=7):
        c = self.c
        for y in range(int(cy - outer) - 1, int(cy) + 1):
            for x in range(int(cx - outer) - 1, int(cx + outer) + 2):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                r = math.hypot(dx, dy)
                if not inner <= r < outer or dy > 0.5:
                    continue
                turn = (math.atan2(-dy, dx) / math.pi) * count
                joint = abs(turn - round(turn)) * math.pi / count * r < 0.6
                colour = INK if joint or r > outer - 1 else S4 if r < inner + 1.2 and dx < 0 else S3 if dx < 3 else S2
                c.put(x, y, colour)

    def door(self, bottom=None, window=True, wood=(W1, W2, W3), step=True):
        c = self.c
        cx, bottom = self.cx, self.h if bottom is None else bottom
        half, spring = 14, bottom - 30
        self.voussoirs(cx, spring, half, half + 7, 7)
        for side in (-1, 1):                                  # stone jambs
            x = cx - half - 6 if side < 0 else cx + half
            for i, y in enumerate(range(spring, bottom - 3, 9)):
                c.rect(x, y, 6, 9, INK)
                self.block(x, y, 6 if side > 0 else 5, 8, S3 if side < 0 else S2, S4 if side < 0 else S3, S1)
        dark, mid, light = wood
        for y in range(spring - half, bottom - 3):
            for x in range(cx - half, cx + half):
                if y < spring and math.hypot(x + 0.5 - cx, y + 0.5 - spring) > half:
                    continue
                plank = (x - cx + half) % 7
                colour = dark if plank == 0 else light if plank == 1 else mid
                if plank == 4 and hashed(x, y // 6) % 5 == 0:
                    colour = dark
                if y < spring - half + 4 or x < cx - half + 1:
                    colour = dark
                c.put(x, y, colour)
        for y in (spring + 2, bottom - 12):                   # iron straps
            c.rect(cx - half + 1, y, half * 2 - 6, 3, S1)
            c.rect(cx - half + 1, y, half * 2 - 6, 1, S2)
            for x in range(cx - half + 3, cx + half - 7, 5):
                c.put(x, y + 1, S4)
        c.disc(cx + 8.5, spring + 14.5, 3.2, S4)              # ring handle
        c.disc(cx + 8.5, spring + 14.5, 1.8, mid)
        c.rect(cx + 7, spring + 10, 3, 3, S3)
        if window:
            c.disc(cx, spring - 3, 5.5, S2)
            c.disc(cx, spring - 3, 4, GLOW)
            c.disc(cx - 0.8, spring - 3.8, 2.2, LAMP)
            c.rect(cx - 4, spring - 4, 8, 1, dark)
            c.rect(cx, spring - 7, 1, 8, dark)
        if step:
            c.rect(cx - half - 9, bottom - 3, half * 2 + 18, 3, S2)
            c.rect(cx - half - 9, bottom - 3, half * 2 + 18, 1, S4)
            c.rect(cx - half - 9, bottom - 1, half * 2 + 18, 1, S1)

    def glass(self, x, y, w, h, warm=(GLOW, LAMP)):
        for yy in range(h):
            for xx in range(w):
                bright = 1.0 - ((xx / w - 0.3) ** 2 + (yy / h - 0.35) ** 2) * 2.6
                self.c.put(x + xx, y + yy, warm[1] if bright > 0.55 + dither(xx, yy) * 0.7 else warm[0])

    def window(self, x, y, w=16, h=20, shutters=None, box=False, arch=False, curtain=True, bars=False,
               silhouette=None, warm=(GLOW, LAMP), light=True, transom=True):
        c = self.c
        if arch:
            self.voussoirs(x + w / 2, y + w / 2, w / 2 + 1, w / 2 + 5, 5)
            c.rect(x - 3, y + w // 2, 3, h - w // 2, S3)
            c.rect(x + w, y + w // 2, 3, h - w // 2, S2)
        else:
            c.rect(x - 3, y - 4, w + 6, h + 6, W1)
            c.rect(x - 2, y - 3, w + 4, h + 4, W2)
            c.rect(x - 2, y - 3, w + 4, 1, W3)
            c.rect(x - 2, y - 3, 1, h + 4, W3)
        before = {}
        if arch:
            for yy in range(y, y + w // 2):
                for xx in range(x, x + w):
                    if math.hypot(xx + 0.5 - (x + w / 2), yy + 0.5 - (y + w / 2)) > w / 2:
                        before[(xx, yy)] = c.get(xx, yy)
        self.glass(x, y, w, h, warm)
        if curtain:
            for yy in range(h):
                drape = max(1, int(w * 0.26 * (1 - (yy / h) * 0.8)))
                c.rect(x, y + yy, drape, 1, W2 if (yy % 5) else W1)
                c.rect(x + w - drape, y + yy, drape, 1, W2 if (yy % 4) else W1)
        if silhouette == "candle":
            c.rect(x + w // 2 - 4, y + h - 7, 2, 7, W1)
            c.put(x + w // 2 - 4, y + h - 8, LAMP)
        elif silhouette == "pot":
            c.ellipse(x + w // 2 + 2, y + h - 3, 4, 3, W1)
            c.rect(x + w // 2 + 1, y + h - 9, 1, 4, W1)
            c.put(x + w // 2 - 1, y + h - 8, W1)
            c.put(x + w // 2 + 3, y + h - 9, W1)
        elif silhouette == "person":
            c.disc(x + w // 2, y + h - 10, 3.4, W2)
            c.ellipse(x + w // 2, y + h, 6, 7, W2)
        c.rect(x + w // 2, y, 1, h, W1)
        if transom:
            c.rect(x, y + h // 2, w, 1, W1)
        if bars:
            for xx in range(x + 3, x + w - 1, 4):
                c.rect(xx, y, 1, h, S1)
        for (xx, yy), colour in before.items():
            c.put(xx, yy, colour)
        c.rect(x - 4, y + h, w + 8, 3, S3)                    # sill
        c.rect(x - 4, y + h, w + 8, 1, S4)
        c.rect(x - 3, y + h + 3, w + 6, 1, INK)
        if shutters:
            for sx in (x - 10, x + w + 3):
                c.rect(sx, y - 2, 7, h + 2, INK)
                c.rect(sx + 1, y - 1, 5, h, shutters[0])
                for yy in range(y + 1, y + h - 2, 4):
                    c.rect(sx + 1, yy, 5, 1, shutters[1])
                    c.rect(sx + 1, yy + 2, 5, 1, W1)
        if box:
            self.flower_box(x - 3, y + h + 3, w + 6)
        if light:
            self.glows.append([x + w // 2, y + h // 2, 36, 255, 170, 84, 30])

    def round_window(self, cx, cy, r, warm=(GLOW, LAMP), spokes=4, ring=(S2, S4)):
        c = self.c
        c.disc(cx, cy, r + 4, INK)
        c.disc(cx, cy, r + 3, ring[0])
        c.disc(cx - 0.6, cy - 0.6, r + 1.8, ring[1])
        c.disc(cx, cy, r + 1, INK)
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if d <= r:
                    c.put(x, y, warm[1] if d + dither(x, y) * 3 < r * 0.62 else warm[0])
        for i in range(spokes):
            a = i * math.pi / (spokes / 2) + math.pi / spokes * (spokes == 6)
            c.line((cx - 0.5, cy - 0.5), (cx - 0.5 + math.cos(a) * r, cy - 0.5 + math.sin(a) * r), W1)

    # ---- Dressing ---------------------------------------------------------------------------

    def flower_box(self, x, y, w, bloom=GLOW):
        c = self.c
        for xx in range(x + 1, x + w - 1):
            tall = 1 + hashed(xx, y) % 4
            c.rect(xx, y - tall + 1, 1, tall, self.leaf[0] if xx % 2 else self.leaf[1])
            if hashed(xx, y, 7) % 5 == 0:
                c.put(xx, y - tall, bloom)
                c.put(xx, y - tall + 1, bloom)
        c.rect(x, y + 1, w, 4, W2)
        c.rect(x, y + 1, w, 1, W3)
        c.rect(x, y + 4, w, 1, W1)

    def chimney(self, x, top, bottom, w=16):
        c = self.c
        c.rect(x - 1, top, w + 2, bottom - top, INK)
        y, row = top + 5, 0
        while y < bottom:
            xx = x - (row * 4) % 7
            while xx < x + w:
                left, right = max(x, xx), min(x + w, xx + 7)
                if right - left > 1:
                    self.block(left, y, right - left, min(5, bottom - y), S2 if left < x + w * 0.6 else S1,
                               S3 if left < x + w * 0.6 else S2, S1)
                xx += 7
            y, row = y + 5, row + 1
        c.rect(x - 3, top + 2, w + 6, 4, INK)
        self.block(x - 2, top + 2, w + 4, 3, S3, S4, S2)
        c.rect(x + 3, top, w - 6, 2, INK)
        self.smoke.append([x + w // 2, top])

    def sign(self, x, y, icon, ink=None):
        """A hanging board on an iron bracket; (x, y) is its top-left."""
        c = self.c
        c.rect(x - 5, y - 6, 30, 2, INK)
        c.rect(x - 5, y - 7, 30, 1, S3)
        c.line((x + 20, y - 6), (x + 25, y - 12), INK)
        for cx in (x + 2, x + 17):
            for yy in range(y - 4, y):
                c.put(cx, yy, S3 if yy % 2 else INK)
        c.rect(x - 1, y - 1, 22, 21, INK)
        c.rect(x, y, 20, 19, W3)
        c.rect(x + 1, y + 1, 19, 18, W1)
        c.rect(x + 2, y + 2, 16, 15, INK)
        colours = {"L": LAMP, "G": GLOW, "S": S4, "s": S3, "W": W3, "w": W2, "R": self.light, "r": self.dark,
                   "p": P2, "q": P1, "g": self.leaf[1], "K": INK}
        if ink:
            colours.update(ink)
        top = y + 2 + (15 - len(icon)) // 2
        left = x + 3 + (14 - len(icon[0])) // 2
        for row, line in enumerate(icon):
            for column, mark in enumerate(line):
                if mark != ".":
                    c.put(left + column, top + row, colours[mark])

    def lantern(self, x, y):
        c = self.c
        c.rect(x - 4, y - 4, 9, 1, INK)
        c.rect(x, y - 3, 1, 3, INK)
        c.rect(x - 3, y, 7, 10, INK)
        c.rect(x - 2, y + 1, 5, 7, GLOW)
        c.rect(x - 1, y + 2, 3, 4, LAMP)
        c.rect(x, y + 1, 1, 7, W1)
        c.rect(x - 2, y - 1, 5, 1, S3)
        c.rect(x - 1, y + 10, 3, 1, S2)
        self.glows.append([x, y + 4, 56, 255, 176, 92, 62])

    def ivy(self, x, top, bottom, spread=8):
        c = self.c
        cx = x
        for y in range(bottom, top, -2):
            cx = min(max(cx + self.rng.choice((-1, 0, 1)), x - 4), x + 4)
            c.put(cx, y, W1)
            c.put(cx, y - 1, W1)
            for _ in range(2 if y > (top + bottom) // 2 else 1):
                lx, ly = cx + self.rng.randint(-spread, spread) * (y - top) // (bottom - top + 1), y + self.rng.randint(-3, 3)
                c.rect(lx, ly, 3, 2, self.leaf[0])
                c.put(lx, ly, self.leaf[1])
                c.put(lx + 1, ly - 1, self.leaf[1])

    def moss(self, x0, x1, y, depth=3, chance=0.5):
        noise = Noise(self.seed + 31)
        for x in range(x0, x1):
            amount = noise.fractal(x, y, 8, 3) - (1 - chance)
            for dy in range(int(max(0.0, amount) * depth * 5)):
                if self.c.get(x, y - dy) is not None:
                    self.c.put(x, y - dy, self.leaf[1] if (x + dy) % 3 == 0 else self.leaf[0])

    def barrel(self, x, y, w=13, h=18):
        c = self.c
        for yy in range(h):
            bulge = int(round(1.6 * math.sin(math.pi * yy / (h - 1))))
            for xx in range(-bulge, w + bulge):
                u = (xx + bulge) / (w + bulge * 2 - 1)
                colour = W3 if u < 0.3 else W2 if u < 0.75 else W1
                if xx % 4 == 2:
                    colour = W1
                if yy in (3, h - 4):
                    colour = S4 if u < 0.2 else S3 if u < 0.7 else S1
                if xx in (-bulge, w + bulge - 1) or yy in (0, h - 1):
                    colour = INK
                c.put(x + xx, y + yy, colour)

    def save(self):
        self.c.save(self.name)

    leaf = ((40, 70, 58), (74, 114, 80))


# ---- Picture signs --------------------------------------------------------------------------

SACK = ["......pp......", ".....pqqp.....", "......WW......", "....pppppp....", "...ppppppqp...",
        "..pppLLLpppq..", "..ppLGGGLppq..", "..ppLGLGLppq..", "..ppLGGGLppq..", "..pppLLLpppq..",
        "...pppppppq...", "....qqqqqq...."]
SWORDS = ["S............S", "SS..........SS", ".SSs......sSS.", "..sSS....SSs..", "...sSS..SSs...",
          "....sSSSSs....", ".....sSSs.....", "....sSssSs....", ".G.sSs..sSs.G.", ".GGSs....sSGG.",
          "..GGG....GGG..", "..wGG....GGw..", ".ww..G..G..ww.", "ww..........ww"]
SHIELD = ["SSSSSSSSSSSS", "SRRRRRrrrrrS", "SRRRRRrrrrrS", "SRRRRSSrrrrS", "SRRRSSSSrrrS", "SRRSSLLSSrrS",
          "SRRRSSSSrrrS", ".SRRRSSrrrS.", ".SRRRRrrrrS.", "..SRRRrrrS..", "...SRRrrS...", "....SSSS....",
          ".....SS....."]
ORB = ["......L.......", "..L...L....L..", "....LLLLLL....", "...LppLLLLL...", "..LpLLLLGGGL..",
       "..LpLLLGGGGL..", "..LLLLGGGGGL..", "..LLLGGGGGGL..", "...LGGGGGGL...", "....LLLLLL....",
       "...WWWWWWWW...", "..wwwwwwwwww.."]
MOON = [".....LLLL.....", "...LLLG.......", "..LLG......L..", ".LLG......LLL.", ".LLG.......L..",
        "LLLG..........", "LLG...........", "LLLG..........", ".LLG..........", ".LLLGG.....G..",
        "..LLLLLLLLG...", "...LLLLLLG....", ".....LLL......"]
MUG = ["..pppppp......", ".ppppppppp....", ".pqppqpppp....", ".WWWWWWWWW....", ".WwwWwwwWWSS..",
       ".WLwWwwwW..SS.", ".WLwWwwwW...S.", ".WwwWwwwW...S.", ".WwwWwwwW..SS.", ".WwwWwwwWWSS..",
       ".WWWWWWWWW....", ".SSSSSSSSS...."]
SCROLL = [".GGGGGGGGGGG..", "GppppppppppqG.", ".GppppppppqG..", "..pwwwwwwwp...", "..ppppppppp...",
          "..pwwwwwppp...", "..ppppppppp...", "..pwwwwwwwp...", "..ppppppppq...", ".GppppppppqG..",
          "GppppppppppqG.", ".GGGGGGGGGGG.."]
SPRIG = [".....gg.......", "..gg.gw..gg...", ".ggg..w.ggg...", "..ggg.w.gg....", "....ggwggg....",
         ".gg...w...gg..", "gggg..w..gggg.", ".gggg.w.gggg..", "...gggwggg....", "......w.......",
         "....SSSSSS....", "....sSSSSs....", ".....ssss....."]
TREE = [".....gggg.....", "...gggGggg....", "..gGggggGgg...", ".ggggwggggg...", ".gGggwgwgGg...",
        "..ggwwwwgg....", "....gwwg......", ".....ww.......", ".....ww.......", "....wwww......",
        "..ww.ww.ww....", ".w...w....w..."]


# ---- The houses -----------------------------------------------------------------------------

def general_store():
    b = House("general_store", 176, 156, "red", 101)
    c, h = b.c, b.h
    b.chimney(126, 2, 36)
    b.stonework(14, h - 66, 148, 66)
    b.plaster(10, h - 112, 156, 46)
    for x in (10, 54, 117, 161):
        b.beam(x, h - 112, 5, 46)
    for x in (15, 122):
        b.brace(x + 1, h - 68, x + 14, h - 84)
    b.beam(8, h - 68, 160, 7)
    for x in (28, 79, 130):
        b.window(x, h - 103, 18, 22, shutters=(b.dark, b.light) if x != 79 else None, box=x == 79,
                 silhouette={28: "candle", 79: None, 130: "pot"}[x])
    b.shingles([(0, h - 112), (28, h - 148), (148, h - 148), (176, h - 112)])
    b.ridge(28, 148, h - 148)
    b.eave(2, 174, h - 112)
    b.door()
    # A shop window full of wares under a striped awning.
    b.window(24, h - 44, 36, 25, curtain=False, light=False)
    for x, kind in ((27, 0), (35, 1), (44, 0), (51, 1)):
        if kind == 0:
            c.ellipse(x + 3, h - 24, 4, 4, W2)
            c.rect(x + 2, h - 31, 3, 4, W2)
            c.put(x + 1, h - 25, W3)
        else:
            c.rect(x + 1, h - 29, 5, 10, W1)
            c.rect(x + 2, h - 32, 2, 3, W1)
            c.put(x + 2, h - 27, b.light)
    c.rect(24, h - 33, 36, 1, W1)
    for x in range(18, 66):
        stripe = ((x - 18) // 6) % 2
        sag = 1 if ((x - 18) % 6) in (2, 3) else 0
        for y in range(h - 58, h - 47 + sag):
            top = y < h - 55
            c.put(x, y, (W1 if top else b.dark) if stripe else (P1 if top else P2))
        c.put(x, h - 47 + sag, INK)
    c.rect(17, h - 59, 50, 1, W3)
    b.glows.append([42, h - 32, 40, 255, 170, 84, 34])
    b.window(134, h - 42, 14, 20, shutters=(b.dark, b.light), box=True)
    b.sign(106, h - 52, SACK)
    for x, y, s in ((1, h - 16, 16), (3, h - 29, 12)):        # crates
        b.block(x, y, s, s, W2, W3, W1)
        c.line((x + 2, y + 2), (x + s - 3, y + s - 3), W3)
        for xx, yy in ((x, y), (x + s - 1, y), (x, y + s - 1), (x + s - 1, y + s - 1)):
            c.put(xx, yy, INK)
    b.barrel(150, h - 18)
    c.ellipse(167, h - 7, 8, 7.4, W1)                         # a sack of flour
    c.ellipse(166.4, h - 7.6, 6.6, 6, W3)
    c.ellipse(164.6, h - 9, 3.2, 3.4, P2)
    c.polygon([(163, h - 13), (170, h - 13), (169, h - 18), (166, h - 15), (163, h - 18)], W3)
    c.rect(163, h - 13, 8, 1, W1)
    b.moss(14, 70, h - 2, 3, 0.45)
    b.save()
    return b


def weapon_smith():
    b = House("weapon_smith", 184, 138, "blue", 202)
    c, h, cx = b.c, b.h, b.cx
    b.stonework(26, h - 70, 108, 70)
    b.chimney(160, 6, h - 54, 18)
    b.shingles([(14, h - 70), (80, h - 134), (146, h - 70)], split=80)
    b.plaster(56, h - 100, 48, 24)
    b.c.polygon([(40, h - 76), (80, h - 116), (120, h - 76)], lambda x, y: P2 if x < 90 else P1)
    for x in (58, 100):
        b.beam(x, h - 94, 4, 20)
    b.beam(77, h - 114, 6, 40)
    b.brace(42, h - 77, 79, h - 114)
    b.brace(81, h - 114, 118, h - 77)
    b.round_window(80, h - 88, 7)
    b.eave(14, 146, h - 70)
    b.door()
    b.window(36, h - 46, 16, 20, bars=True, curtain=False)
    b.sign(112, h - 52, SWORDS)
    # The open forge under a lean-to, fire roaring.
    c.rect(136, h - 56, 46, 56, INK)
    c.rect(138, h - 54, 42, 54, W1)
    for y in range(h - 54, h):
        for x in range(138, 180):
            d = math.hypot((x - 166) / 1.1, (y - (h - 24)) / 0.9)
            if d < 13 + dither(x, y) * 8:
                c.put(x, y, W2)
    b.stonework(152, h - 38, 28, 38, quoins=False)
    c.rect(150, h - 42, 32, 5, INK)
    b.block(151, h - 42, 30, 4, S3, S4, S2)
    c.disc(166, h - 20, 9.5, INK)
    c.rect(157, h - 20, 19, 10, INK)
    for y in range(h - 27, h - 11):
        for x in range(158, 175):
            heat = 1 - math.hypot((x - 166) / 9, (y - (h - 12)) / 14)
            if y > h - 20 or math.hypot(x - 166, y - (h - 20)) < 8:
                c.put(x, y, LAMP if heat > 0.5 + dither(x, y) * 0.4 else GLOW if heat > 0.15 + dither(x, y) * 0.3
                      else W3)
    for x, tall in ((160, 7), (164, 11), (168, 8), (171, 5)):
        c.rect(x, h - 12 - tall, 2, tall, GLOW)
        c.put(x, h - 12 - tall, LAMP)
    b.glows.append([166, h - 22, 72, 255, 140, 60, 90])
    b.embers.append([166, h - 30])
    for x in (140, 145, 150):                                 # tongs and hammers on the wall
        c.rect(x, h - 52, 1, 14, S3)
    c.rect(139, h - 52, 4, 3, S4)
    c.rect(149, h - 41, 4, 2, S4)
    c.rect(136, h - 56, 4, 56, W2)
    c.rect(136, h - 56, 1, 56, W3)
    b.shingles([(130, h - 68), (184, h - 56), (184, h - 62), (140, h - 78)], split=0, tall=4)
    b.beam(132, h - 62, 52, 5)
    c.rect(140, h - 4, 14, 4, W2)                             # anvil on its stump
    c.rect(142, h - 8, 10, 4, S2)
    c.rect(144, h - 12, 6, 4, S1)
    c.rect(138, h - 17, 18, 5, S3)
    c.rect(138, h - 17, 18, 1, S4)
    c.rect(134, h - 16, 4, 2, S3)
    # A rack of blades by the west wall, hilts up.
    for x in (1, 24):
        c.rect(x, h - 38, 3, 38, W2)
        c.rect(x, h - 38, 1, 38, W3)
    b.beam(0, h - 8, 28, 4)
    for x, top, long in ((6, h - 44, 36), (13, h - 52, 44), (20, h - 40, 32)):
        c.rect(x - 1, top - 1, 5, long + 2, INK)
        c.rect(x, top + 10, 2, long - 10, S4)                 # blade
        c.rect(x + 2, top + 10, 1, long - 10, S3)
        c.rect(x - 3, top + 8, 9, 3, INK)                     # crossguard
        c.rect(x - 2, top + 9, 7, 1, GLOW)
        c.rect(x, top + 2, 3, 6, W2)                          # grip and pommel
        c.rect(x, top + 3, 3, 1, W1)
        c.rect(x, top + 6, 3, 1, W1)
        c.rect(x, top - 1, 3, 3, GLOW)
        c.put(x, top - 1, LAMP)
    b.beam(0, h - 26, 28, 3)
    b.moss(26, 70, h - 2, 3, 0.4)
    b.save()
    return b


def armorer():
    b = House("armorer", 168, 142, "green", 303)
    c, h, cx = b.c, b.h, b.cx
    b.chimney(124, 8, 60)
    b.stonework(20, h - 68, 128, 68)
    b.shingles([(4, h - 68), (cx, h - 140), (164, h - 68)])
    c.polygon([(28, h - 74), (cx, h - 120), (140, h - 74)], lambda x, y: P2 if x < 92 + dither(x, y) * 8 else P1)
    b.beam(cx - 3, h - 119, 6, 46)
    b.beam(48, h - 91, 72, 5)
    for x0, x1 in ((32, cx - 4), (136, cx + 4)):
        b.brace(x0, h - 75, x1, h - 117)
    for x in (52, 114):
        b.beam(x, h - 88, 4, 14)
    b.eave(6, 162, h - 70)
    b.door(window=False)
    for x in (36, 118):
        b.window(x, h - 48, 15, 21, bars=True, shutters=None, silhouette="candle" if x == 36 else None)
    # A great round shield hung in the gable.
    c.disc(cx, h - 86, 15, INK)
    c.disc(cx, h - 86, 13.6, S3)
    c.disc(cx - 0.7, h - 86.7, 12.4, S4)
    c.disc(cx, h - 86, 10.6, b.dark)
    c.polygon([(cx - 10, h - 90), (cx - 2, h - 97), (cx - 2, h - 76), (cx - 10, h - 82)], b.light)
    c.polygon([(cx + 0.5, h - 95.5), (cx + 9, h - 85.5), (cx + 0.5, h - 75.5), (cx - 8, h - 85.5)], S4)
    c.polygon([(cx + 0.5, h - 93), (cx + 7, h - 85.5), (cx + 0.5, h - 78), (cx - 6, h - 85.5)], b.light)
    c.disc(cx + 0.5, h - 85.5, 4, GLOW)
    c.disc(cx - 0.3, h - 86.3, 2.2, LAMP)
    for a in range(0, 360, 45):
        c.put(cx + math.cos(math.radians(a)) * 12.4, h - 86 + math.sin(math.radians(a)) * 12.4, INK)
    b.sign(112, h - 54, SHIELD)
    # An armour stand on show.
    c.rect(9, h - 22, 3, 20, W2)
    c.rect(3, h - 3, 15, 3, W2)
    c.rect(3, h - 3, 15, 1, W3)
    c.polygon([(1, h - 36), (19, h - 36), (17, h - 27), (14, h - 20), (6, h - 20), (3, h - 27)], S3)
    c.polygon([(3, h - 35), (9, h - 35), (9, h - 22), (6, h - 22), (4, h - 28)], S4)
    c.rect(9, h - 36, 2, 16, S2)
    for x in (0, 17):
        c.ellipse(x + 2, h - 35, 3.4, 2.6, S2)
        c.put(x + 1, h - 36, S4)
    c.disc(10, h - 43, 5.4, S3)
    c.disc(9, h - 44, 3.6, S4)
    c.rect(6, h - 43, 9, 2, INK)
    c.rect(9, h - 53, 2, 5, b.light)
    c.rect(5, h - 20, 11, 2, W1)
    for x, y in ((150, h - 20), (158, h - 20)):               # spears by the east wall
        c.rect(x, y - 34, 2, 54, W3)
        c.polygon([(x - 2, y - 34), (x + 1, y - 44), (x + 4, y - 34)], S4)
    b.barrel(148, h - 18)
    b.moss(90, 148, h - 2, 3, 0.42)
    b.save()
    return b


def magic_shop():
    b = House("magic_shop", 144, 176, "violet", 404)
    c, h, cx = b.c, b.h, b.cx
    violet, cyan = ((104, 64, 138), (190, 150, 240)), (110, 214, 220)
    b.plaster(34, h - 104, 76, 50)
    b.stonework(32, h - 56, 80, 56)
    for x in (34, 105):
        b.beam(x, h - 104, 5, 50)
    b.beam(30, h - 58, 84, 6)
    b.brace(40, h - 59, 54, h - 100)
    b.brace(103, h - 59, 90, h - 100)
    b.round_window(cx, h - 78, 12, warm=(b.light, violet[1]), spokes=6)
    b.glows.append([cx, h - 78, 60, 180, 120, 255, 70])
    # A tall crooked hat of a roof.
    b.shingles([(16, h - 100), (44, h - 124), (58, h - 148), (66, h - 164), (82, h - 172), (96, h - 166),
                (84, h - 163), (80, h - 150), (92, h - 126), (128, h - 100)], split=70, tall=5, wide=7)
    for x, y in ((50, h - 120), (88, h - 114), (68, h - 140), (40, h - 106), (106, h - 108)):
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            c.put(x + dx, y + dy, LAMP if not (dx or dy) else GLOW)
    c.disc(97, h - 165, 3.4, cyan)
    c.put(96, h - 166, LAMP)
    b.glows.append([97, h - 165, 30, 120, 220, 230, 90])
    b.eave(18, 126, h - 101)
    b.door(window=True, wood=(W1, b.dark, b.light))
    b.window(41, h - 42, 11, 17, arch=True, curtain=False, warm=(b.light, violet[1]), light=False)
    c.rect(44, h - 31, 5, 6, W1)
    c.put(46, h - 33, cyan)
    b.sign(110, h - 52, ORB, ink={"L": violet[1], "G": b.light, "p": LAMP})
    for x, length in ((24, 15), (30, 24), (114, 12)):         # charms on strings
        c.rect(x, h - 96, 1, length, W3)
        top = h - 96 + length
        c.polygon([(x - 2, top + 3), (x + 0.5, top - 1), (x + 3, top + 3), (x + 0.5, top + 7)], cyan)
        c.put(x, top + 2, LAMP)
        b.glows.append([x, top + 3, 24, 120, 220, 230, 60])
    for x, tall in ((16, 12), (122, 9), (130, 6)):            # glowing mushrooms in pots
        c.polygon([(x - 5, h - 8), (x + 6, h - 8), (x + 4, h), (x - 3, h)], W2)
        c.rect(x - 5, h - 9, 11, 2, W3)
        c.rect(x, h - 8 - tall, 2, tall, P2)
        c.ellipse(x + 1, h - 8 - tall, 5, 3, b.light)
        c.rect(x - 4, h - 8 - tall, 10, 2, b.light)
        c.put(x - 2, h - 10 - tall, violet[1])
        c.put(x + 1, h - 11 - tall, violet[1])
        b.glows.append([x, h - 9 - tall, 22, 180, 120, 255, 50])
    b.save()
    return b


def inn():
    b = House("inn", 208, 164, "blue", 505)
    c, h, cx = b.c, b.h, b.cx
    b.chimney(36, 2, 44)
    b.chimney(162, 8, 46, 14)
    b.stonework(16, h - 64, 176, 64)
    b.plaster(10, h - 114, 188, 50)
    for x in (10, 48, 83, 120, 155, 193):
        b.beam(x, h - 114, 5, 50)
    for x in (25, 61, 96, 133, 170):
        b.window(x, h - 104, 13, 22, silhouette={61: "person", 133: "candle"}.get(x), light=x != 96)
    b.shingles([(0, h - 114), (30, h - 156), (178, h - 156), (208, h - 114)])
    b.ridge(30, 178, h - 156)
    b.eave(2, 206, h - 114)
    for x in (66, 142):                                       # dormers
        b.plaster(x - 12, h - 142, 24, 22)
        b.window(x - 7, h - 138, 14, 15, curtain=False, light=True)
        b.shingles([(x - 18, h - 139), (x, h - 157), (x + 18, h - 139)], split=x, tall=4, wide=6)
        b.eave(x - 15, x + 15, h - 121)
    # A gallery runs the length of the upper floor.
    b.beam(6, h - 66, 196, 7)
    b.beam(8, h - 82, 192, 4)
    for x in range(12, 198, 9):
        c.rect(x, h - 78, 3, 12, W2)
        c.rect(x, h - 78, 1, 12, W3)
        c.rect(x + 3, h - 78, 1, 12, W1)
    for x in (9, 196):
        b.beam(x, h - 86, 5, 24)
    b.door()
    for x in (28, 52):
        b.window(x, h - 44, 13, 19, shutters=None, box=True)
    b.window(164, h - 44, 15, 19, box=True, silhouette="candle")
    b.lantern(cx - 30, h - 44)
    b.sign(122, h - 50, MOON)
    b.barrel(2, h - 18)
    b.barrel(189, h - 18)
    b.ivy(18, h - 62, h - 1, 7)
    b.moss(96, 190, h - 2, 3, 0.4)
    b.save()
    return b


def tavern():
    b = House("tavern", 208, 176, "red", 606)
    c, h, cx = b.c, b.h, b.cx
    b.chimney(160, 0, 52, 22)
    b.stonework(16, h - 68, 176, 68)
    b.plaster(10, h - 120, 188, 52)
    for x in (10, 52, 76, 128, 152, 193):
        b.beam(x, h - 120, 5, 52)
    b.brace(15, h - 71, 50, h - 116)
    b.brace(193, h - 71, 158, h - 116)
    for x in (26, 168):
        b.beam(x - 11, h - 95, 37, 4)
    for x in (95, 60, 135):
        b.window(x if x != 95 else 96, h - 108, 15, 23, box=x == 95, silhouette="person" if x == 135 else None)
    b.beam(8, h - 72, 192, 8)
    b.shingles([(0, h - 120), (42, h - 168), (166, h - 168), (208, h - 120)])
    b.ridge(42, 166, h - 168)
    b.eave(2, 206, h - 120)
    b.plaster(88, h - 148, 32, 22)                            # the big dormer
    b.window(97, h - 144, 14, 17, curtain=True)
    b.shingles([(76, h - 143), (cx, h - 172), (132, h - 143)], split=cx, tall=4, wide=7)
    b.eave(80, 128, h - 126)
    b.door(wood=(W1, W2, W3))
    b.window(34, h - 48, 22, 22, shutters=(b.dark, b.light), silhouette="person")
    b.window(154, h - 48, 22, 22, shutters=(b.dark, b.light), silhouette="pot")
    b.lantern(cx - 29, h - 46)
    b.sign(122, h - 52, MUG)
    b.barrel(0, h - 20, 14, 20)
    b.barrel(12, h - 16, 11, 16)
    c.rect(186, h - 10, 22, 4, W2)                            # a drinkers' bench
    c.rect(186, h - 10, 22, 1, W3)
    for x in (188, 204):
        c.rect(x, h - 6, 3, 6, W1)
    b.ivy(190, h - 118, h - 12, 12)
    b.ivy(197, h - 80, h - 12, 8)
    b.moss(20, 66, h - 2, 3, 0.45)
    b.save()
    return b


def elder_house():
    b = House("elder_house", 184, 162, "teal", 707)
    c, h, cx = b.c, b.h, b.cx
    b.chimney(34, 12, 60)
    b.chimney(138, 12, 60)
    b.stonework(18, h - 72, 148, 72)
    b.plaster(14, h - 100, 156, 28)
    for x in (14, 42, 138, 165):
        b.beam(x, h - 100, 5, 28)
    for x in (24, 148):
        b.window(x, h - 92, 12, 15, curtain=True)
    b.beam(12, h - 75, 160, 6)
    b.shingles([(2, h - 100), (40, h - 140), (144, h - 140), (182, h - 100)])
    b.ridge(40, 144, h - 140)
    b.eave(4, 180, h - 100)
    # The front gable with the tree's own window.
    c.polygon([(56, h - 74), (56, h - 108), (cx, h - 152), (128, h - 108), (128, h - 74)],
              lambda x, y: P2 if x < 108 + dither(x, y) * 10 else P1)
    b.beam(56, h - 108, 5, 34)
    b.beam(123, h - 108, 5, 34)
    b.beam(56, h - 80, 72, 5)
    b.shingles([(46, h - 106), (cx, h - 160), (138, h - 106), (126, h - 106), (cx, h - 146), (58, h - 106)])
    b.round_window(cx, h - 108, 13, spokes=4, ring=(W2, W3))
    for x, y, r in ((cx - 4, h - 113, 3.6), (cx + 4, h - 114, 3.2), (cx, h - 118, 3.4), (cx - 7, h - 107, 2.6),
                    (cx + 7, h - 108, 2.6)):
        c.disc(x, y, r, b.leaf[0])
        c.disc(x - 0.6, y - 0.6, r * 0.55, b.leaf[1])
    c.rect(cx - 1, h - 111, 3, 14, W2)
    c.line((cx, h - 104), (cx - 5, h - 109), W2)
    c.line((cx, h - 102), (cx + 5, h - 107), W2)
    b.glows.append([cx, h - 108, 56, 255, 190, 100, 50])
    b.door(window=False)
    for x in (36, 134):
        b.window(x, h - 50, 15, 24, arch=True, box=False, silhouette="candle" if x == 134 else None)
    # A porch on carved posts.
    for x in (cx - 30, cx + 25):
        b.beam(x, h - 56, 5, 53)
        for y in (h - 48, h - 30, h - 14):
            c.rect(x - 1, y, 7, 3, W3)
            c.rect(x - 1, y + 3, 7, 1, W1)
        c.rect(x - 2, h - 4, 9, 4, S3)
    b.shingles([(cx - 38, h - 54), (cx - 20, h - 68), (cx + 20, h - 68), (cx + 38, h - 54)], tall=4, wide=6)
    b.eave(cx - 37, cx + 37, h - 55)
    for x in (60, 117):                                       # banners of the tree
        c.rect(x - 1, h - 70, 9, 2, W3)
        c.rect(x, h - 68, 7, 22, b.dark)
        c.polygon([(x, h - 46), (x + 3.5, h - 50), (x + 7, h - 46)], b.dark)
        c.rect(x, h - 68, 2, 22, b.light)
        c.disc(x + 3.5, h - 62, 2.8, b.leaf[1])
        c.rect(x + 3, h - 60, 1, 7, LAMP)
    b.sign(148, h - 52, SCROLL)
    for x in (4, 20):
        b.flower_box(x, h - 6, 14)
    b.ivy(22, h - 70, h - 8, 8)
    b.moss(120, 166, h - 2, 3, 0.4)
    b.save()
    return b


def church():
    b = House("church", 160, 178, "blue", 808)
    c, h, cx = b.c, b.h, b.cx
    stained = (b.light, (150, 206, 214))
    b.stonework(24, h - 88, 112, 88)
    b.shingles([(10, h - 88), (cx, h - 148), (150, h - 88)])
    b.eave(12, 148, h - 89)
    # The gable front rises through the roof.
    c.polygon([(36, h - 88), (cx, h - 130), (124, h - 88)], INK)
    b.stonework(38, h - 100, 84, 14, quoins=False)
    for y in range(h - 124, h - 100, 8):
        half = (y - (h - 128)) * 1.9
        b.stonework(int(cx - half), y, int(half * 2), 8, quoins=False)
    for side in (-1, 1):
        c.line((cx + side * 46, h - 88), (cx, h - 131), INK, 4)
        c.line((cx + side * 46, h - 90), (cx, h - 132), S4 if side < 0 else S3, 2)
    # Bell tower and spire.
    b.stonework(64, h - 160, 32, 34)
    c.rect(70, h - 154, 20, 24, INK)
    c.disc(cx, h - 149, 10, INK)
    c.polygon([(73, h - 136), (76, h - 148), (80, h - 151), (84, h - 148), (87, h - 136)], GLOW)
    c.polygon([(75, h - 137), (77, h - 147), (80, h - 149), (80, h - 137)], LAMP)
    c.rect(72, h - 137, 16, 2, W3)
    c.rect(79, h - 135, 3, 3, W2)
    c.rect(73, h - 152, 14, 2, W2)
    c.rect(62, h - 128, 36, 4, S3)
    c.rect(62, h - 128, 36, 1, S4)
    b.shingles([(58, h - 159), (cx, h - 177), (102, h - 159)], split=cx, tall=4, wide=6)
    b.eave(60, 100, h - 160)
    c.rect(cx - 1, h - 178, 2, 5, LAMP)
    b.glows.append([cx, h - 144, 46, 255, 190, 100, 55])
    # The great window: a tree in coloured glass.
    b.round_window(cx, h - 79, 15, warm=stained, spokes=0, ring=(S2, S4))
    for x, y, r in ((cx - 5, h - 84, 4.2), (cx + 5, h - 84, 4), (cx, h - 89, 4.2), (cx - 8, h - 77, 3),
                    (cx + 8, h - 77, 3)):
        c.disc(x, y, r, b.leaf[0])
        c.disc(x - 0.7, y - 0.7, r * 0.6, b.leaf[1])
        c.put(x - 1, y - 1, LAMP)
    c.rect(cx - 1, h - 83, 3, 17, W2)
    c.line((cx, h - 74), (cx - 6, h - 80), W2)
    c.line((cx, h - 72), (cx + 6, h - 78), W2)
    c.line((cx - 1, h - 66), (cx - 7, h - 64), W2)
    c.line((cx + 1, h - 66), (cx + 7, h - 64), W2)
    b.glows.append([cx, h - 79, 62, 150, 200, 255, 62])
    b.door(window=False)
    for x in (38, 110):
        b.window(x, h - 58, 12, 38, arch=True, curtain=False, warm=stained, light=False, transom=False)
        for y in range(h - 50, h - 22, 7):
            c.line((x, y), (x + 5, y + 5), W1)
            c.line((x + 6, y + 5), (x + 11, y), W1)
        c.rect(x + 3, h - 44, 6, 4, GLOW)
        c.rect(x + 3, h - 32, 6, 4, b.leaf[1])
        b.glows.append([x + 6, h - 40, 42, 170, 200, 255, 38])
    for x, flip in ((14, 1), (136, -1)):                      # buttresses
        b.stonework(x, h - 62, 12, 62, quoins=False)
        c.polygon([(x - 1, h - 62), (x + 13, h - 62), (x + (13 if flip > 0 else -1), h - 76)], S2)
        c.line((x - 1 if flip > 0 else x + 13, h - 62), (x + 13 if flip > 0 else x - 1, h - 76), S4, 2)
    for x in (4, 150):                                        # votive lamps
        c.rect(x, h - 12, 6, 12, S2)
        c.rect(x, h - 12, 6, 2, S4)
        c.rect(x + 1, h - 18, 4, 6, GLOW)
        c.rect(x + 2, h - 17, 2, 3, LAMP)
        c.rect(x, h - 20, 6, 2, S3)
        b.glows.append([x + 3, h - 16, 34, 255, 180, 90, 56])
    b.moss(24, 62, h - 2, 4, 0.45)
    b.moss(100, 136, h - 2, 4, 0.4)
    b.save()
    return b


def healer():
    b = House("healer", 160, 134, "thatch", 909)
    c, h, cx = b.c, b.h, b.cx
    straw, shade = b.light, b.dark
    b.chimney(112, 2, 44, 14)
    b.plaster(22, h - 64, 116, 54)
    b.stonework(20, h - 14, 120, 14, quoins=False)
    for x in (22, 54, 101, 133):
        b.beam(x, h - 64, 5, 52)
    b.brace(27, h - 15, 52, h - 58)
    b.brace(133, h - 15, 108, h - 58)
    # Thick rounded thatch.
    outline = [(2, h - 54), (10, h - 80), (24, h - 100), (46, h - 112), (cx, h - 116), (114, h - 112),
               (136, h - 100), (150, h - 80), (158, h - 54), (150, h - 58), (10, h - 58)]
    grain = Noise(912)

    def thatch(x, y):
        band = (y + int(math.sin(x * 0.11) * 2)) % 15
        stroke = grain.fractal(x * 5, y, 12, 2)
        lit = x < 96 + (y - (h - 116)) * 0.3
        colour = straw if (stroke > 0.47 if lit else stroke > 0.62) else (W3 if lit else shade)
        if band > 11:
            colour = shade if stroke > 0.4 else W1
        return colour

    c.polygon(outline, thatch)
    for a, bb in zip(outline[:9], outline[1:9]):
        c.line(a, bb, W1, 2)
    for x in range(4, 157):                                   # ragged fringe
        edge = h - 57 + (hashed(x, 5) % 4)
        for y in range(h - 61, edge):
            c.put(x, y, straw if hashed(x, 9) % 3 == 0 and x < 100 else W3 if x % 3 else shade)
        c.put(x, edge, W1)
    c.polygon([(cx - 22, h - 62), (cx - 16, h - 86), (cx, h - 94), (cx + 16, h - 86), (cx + 22, h - 62)], shade)
    b.round_window(cx, h - 76, 9, spokes=4, ring=(W2, W3))
    for x in range(cx - 20, cx + 21):
        y = h - 94 + int(((x - cx) / 20) ** 2 * 18)
        c.rect(x, y - 3, 1, 3, straw if x < cx + 4 else W3)
        c.put(x, y, W1)
    b.glows.append([cx, h - 76, 42, 255, 190, 100, 40])
    b.door(window=False)
    b.round_window(40, h - 34, 10, spokes=4, ring=(W2, W3))
    b.glows.append([40, h - 34, 42, 255, 180, 90, 40])
    b.window(112, h - 44, 16, 20, box=True, silhouette="pot")
    for x, length, bloom in ((28, 12, GLOW), (47, 9, LAMP), (106, 11, b.leaf[1]), (130, 14, GLOW)):
        c.rect(x, h - 56, 1, 5, W1)                           # herbs hung to dry
        for i in range(length):
            half = 1 + min(i, length - i) // 2
            for dx in range(-half, half + 1):
                if (dx + i) % 2 == 0:
                    c.put(x + dx, h - 51 + i, b.leaf[1] if dx < 0 else b.leaf[0])
        for dx, dy in ((-1, length - 2), (1, length - 4), (0, length - 1)):
            c.put(x + dx, h - 51 + dy, bloom)
    b.sign(98, h - 52, SPRIG)
    for x, bloom in ((1, GLOW), (140, LAMP)):                 # beds of simples
        b.flower_box(x, h - 6, 19, bloom)
    c.polygon([(6, h - 24), (18, h - 24), (16, h - 16), (8, h - 16)], S3)   # a mortar and pestle
    c.rect(5, h - 25, 14, 2, S4)
    c.line((12, h - 25), (18, h - 33), W3, 2)
    c.rect(10, h - 16, 4, 10, W2)
    b.ivy(138, h - 52, h - 14, 6)
    b.save()
    return b


def main():
    made = [house() for house in (general_store, weapon_smith, armorer, magic_shop, inn, tavern, elder_house,
                                  church, healer)]
    points = {b.name: {"width": b.w, "height": b.h, "smoke": b.smoke, "embers": b.embers, "glows": b.glows}
              for b in made}
    path = ROOT / "tools" / "content" / "house_points.json"
    path.write_text(json.dumps(points, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
