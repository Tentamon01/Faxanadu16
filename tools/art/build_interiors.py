"""The rooms inside the nine buildings of the town.

    python tools/art/build_interiors.py

Writes content/world/assets/room_<building>.png (384 x 224, walking floor on row 192), room_exit.png
(the door out), fire.png (four frames) and cauldron.png, each at most 15 colours, and
tools/content/room_points.json: what gen_world_maps.py adds to each room (lights, burning fires and
what stands in front of them, smoke and sparks).

The rooms use the materials of the house fronts (build_houses.py), and each room's cloth takes its
house's roof colour. The exit door covers x 40..88 and the keeper stands around x 256. All art is original.
"""
import json
import math
import random
from pathlib import Path

from build_houses import GLOW, INK, LAMP, ROOFS, S1, S2, S3, S4, W1, W2, W3
from pixels import ROOT, Canvas, Noise, dither

W, H, FLOOR = 384, 224, 192
P1, P2, P3 = (104, 86, 98), (140, 120, 116), (172, 150, 132)       # plaster: shadow, wall, lit

# Light colours and where the engine should put them.
WARM, FIRE, MOON, ARCANE = (255, 188, 112), (255, 146, 72), (120, 160, 255), (190, 128, 255)


def hashed(*parts):
    value = 2166136261
    for part in parts:
        value = ((value ^ (int(part) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return (value >> 8) % 1000


class Room:
    def __init__(self, name, roof, wainscot, seed):
        self.name = name
        self.dark, self.light = ROOFS[roof]
        self.wainscot = wainscot                    # the top row of the stone half of the wall
        self.seed = seed
        self.rng = random.Random(seed)
        self.noise = Noise(seed)
        self.c = Canvas(W, H)
        self.lights, self.props, self.smoke, self.embers = [], [], [], []
        self.darker = {S4: S3, S3: S2, S2: S1, S1: INK, P3: P2, P2: P1, P1: S2, W3: W2, W2: W1, W1: INK,
                       LAMP: GLOW, GLOW: W3, self.light: self.dark, self.dark: W1}

    # ---- Tools -----------------------------------------------------------------------------

    def shade(self, x, y, steps=1):
        colour = self.c.get(x, y)
        if colour is None:
            return
        for _ in range(steps):
            colour = self.darker.get(colour, colour)
        self.c.put(x, y, colour)

    def lamp(self, x, y, radius, colour=WARM, flicker=10, glow=60):
        self.lights.append([int(x), int(y), int(radius), colour[0], colour[1], colour[2], flicker, glow])

    def piece(self, x, y, w, h, draw, shadow=True):
        """Draws furniture on its own canvas, rings it with ink and sets it down at (x, y)."""
        part = Canvas(w + 2, h + 2)
        draw(part, 1, 1)
        part.outline(INK)
        self.c.paste(part, x - 1, y - 1)
        if shadow and y + h >= FLOOR - 1:           # standing on the floor: a soft shadow under it
            for xx in range(x - 3, x + w + 3):
                for yy in range(FLOOR + 1, FLOOR + 4):
                    if (xx + yy) % 2 == 0 or yy == FLOOR + 1:
                        self.shade(xx, yy)

    @staticmethod
    def block(c, x, y, w, h, fill, light, dark):
        for yy in range(h):
            for xx in range(w):
                colour = fill
                if yy == 0 or xx == 0:
                    colour = light
                if yy == h - 1 or xx == w - 1:
                    colour = dark
                c.put(x + xx, y + yy, colour)

    # ---- The shell of a room ---------------------------------------------------------------

    def stone(self, x0, y0, w, h):
        c = self.c
        c.rect(x0, y0, w, h, INK)
        y, row = y0, 0
        while y < y0 + h:
            tall = min(self.rng.choice((8, 8, 9, 10)), y0 + h - y)
            x = x0 - self.rng.randint(0, 10)
            while x < x0 + w:
                wide = self.rng.randint(11, 20)
                left, right = max(x, x0), min(x + wide - 1, x0 + w)
                if right - left > 2 and tall > 2:
                    tone = hashed(x, y, self.seed) % 9
                    fill = S1 if tone < 2 else S2
                    self.block(c, left, y, right - left, tall - 1, fill, S3 if fill == S2 else S2, S1)
                    c.put(left, y, fill)
                    c.put(right - 1, y + tall - 2, INK)
                    if tone == 8 and right - left > 8:          # a crack
                        for k in range(tall - 3):
                            c.put(left + 5 + k // 2, y + 1 + k, S1)
                x += wide
            y += tall
            row += 1

    def plaster(self, x0, y0, w, h):
        c = self.c
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                n = self.noise.fractal(x, y * 1.5, 34, 3) + (dither(x, y) - 0.5) * 0.05
                colour = P3 if n > 0.71 else P1 if n < 0.29 else P2
                c.put(x, y, colour)
        for i in range(26):                                     # trowel marks and hairline cracks
            x, y = x0 + 20 + hashed(i, self.seed) % (w - 40), y0 + 22 + hashed(self.seed, i) % max(1, h - 30)
            if i % 4 == 0:
                for k in range(7):
                    c.put(x + k // 2, y + k, P1)
            else:
                c.rect(x, y, 3 + i % 3, 1, P3 if i % 2 else P1)

    def timber(self, x, y, w, h):
        c = self.c
        c.rect(x - 1, y - 1, w + 2, h + 2, INK)
        self.block(c, x, y, w, h, W2, W3, W1)
        along = w >= h
        for i in range(3, (w if along else h) - 4, 9):          # grain
            length = 3 + hashed(x, y, i) % 4
            for k in range(length):
                if along:
                    c.put(x + i + k, y + 2 + hashed(i, x) % max(1, h - 4), W1)
                else:
                    c.put(x + 2 + hashed(i, y) % max(1, w - 4), y + i + k, W1)

    def peg(self, x, y):
        self.c.put(x, y, P3)
        self.c.put(x + 1, y, W1)
        self.c.put(x, y + 1, W1)

    def brace(self, x1, y1, x2, y2):
        steps = max(abs(x2 - x1), abs(y2 - y1))
        for i in range(steps + 1):
            x, y = x1 + (x2 - x1) * i // steps, y1 + (y2 - y1) * i // steps
            for k, colour in enumerate((INK, W3, W2, W2, W1, INK)):
                self.c.put(x + k, y, colour)

    def shell(self):
        c = self.c
        top = self.wainscot
        self.plaster(0, 0, W, top)
        self.stone(0, top, W, FLOOR - top)
        # Ceiling boards and a heavy beam carried on corbels.
        c.rect(0, 0, W, 8, W1)
        for x in range(0, W, 24):
            c.rect(x, 0, 1, 8, INK)
            c.rect(x + 1, 0, 1, 8, W2)
        self.timber(0, 9, W, 10)
        for x in (24, 112, 208, 304, 356):
            for i in range(7):
                c.rect(x - 1 + i // 2, 20 + i, 11 - i, 1, W2 if i else W3)
                c.put(x - 2 + i // 2, 20 + i, INK)
                c.put(x - 1 + 11 - i // 2 - 1, 20 + i, INK)
        if top - 20 > 12:                                       # posts and braces between beam and stone
            for x in (16, 112, 208, 304, 361):
                self.timber(x, 20, 7, top - 24)
                self.peg(x + 2, 24)
                self.peg(x + 2, top - 10)
            self.brace(21, top - 6, 44, 20)
            self.brace(357, top - 6, 334, 20)
        self.timber(0, top - 3, W, 6)                           # the rail where stone meets plaster
        for x in range(36, W, 72):
            self.peg(x, top - 2)
        # Stone side walls, as thick as the walls you cannot walk through.
        for side in (0, W - 16):
            self.stone(side, 0, 16, FLOOR)
            edge = 16 if side == 0 else W - 17
            c.rect(edge, 0, 1, FLOOR, INK)
        self.sconce(99, 150)
        # Floorboards seen a little from above: rows widen towards the viewer.
        c.rect(0, FLOOR, W, H - FLOOR, W2)
        c.rect(0, FLOOR, W, 1, P2)
        c.rect(0, FLOOR + 1, W, 1, W3)
        y, tall = FLOOR + 2, 5
        row = 0
        while y < H:
            c.rect(0, y + tall - 1, W, 1, INK)
            c.rect(0, y, W, 1, W3 if row < 2 else W2)
            x = -hashed(row, self.seed) % 60
            while x < W:
                length = 40 + hashed(x, row, self.seed) % 34
                c.rect(x, y, 1, tall - 1, INK)
                c.put(x + 3, y + 2, W1)
                c.put(x + length - 3, y + 2, W1)
                for k in range(hashed(x, row) % 3 + 1):                     # grain
                    gx = x + 8 + hashed(x, k, row) % max(1, length - 16)
                    c.rect(gx, y + 1 + k % max(1, tall - 2), 5 + k * 2, 1, W1)
                x += length
            y += tall
            tall += 2
            row += 1

    def ambient_shade(self):
        """Corners and the space under the beams sit a step darker."""
        for y in range(H):
            for x in range(W):
                depth = 0.0
                if 19 <= y < 36:
                    depth = max(depth, (36 - y) / 17)
                edge = min(x, W - 1 - x)
                if edge < 52:
                    depth = max(depth, (52 - edge) / 52)
                if y > FLOOR + 16:
                    depth = max(depth, (y - FLOOR - 16) / 16)
                if depth > 0 and depth + dither(x, y) * 0.5 > 0.55:
                    self.shade(x, y)

    # ---- Openings ---------------------------------------------------------------------------

    def night(self, x, y, w, h, moon=False, clip=None):
        """The sky and the far hills seen through glass."""
        c = self.c
        for yy in range(h):
            for xx in range(w):
                if clip and not clip(x + xx, y + yy):
                    continue
                ridge = h * 0.68 + math.sin((x + xx) * 0.19) * 3 + math.sin((x + xx) * 0.47 + 2) * 2
                if yy > ridge:
                    colour = INK
                elif yy > ridge - 1:
                    colour = S2
                else:
                    colour = S1
                    if hashed(x + xx, y + yy) % 41 == 0:
                        colour = S4
                c.put(x + xx, y + yy, colour)
        if moon:
            for yy in range(-5, 6):
                for xx in range(-5, 6):
                    if xx * xx + yy * yy <= 22 and (xx - 2) ** 2 + (yy + 2) ** 2 > 12:
                        c.put(x + w * 2 // 3 + xx, y + h // 4 + 2 + yy, P3)

    def window(self, x, y, w, h, moon=False, curtains=True):
        c = self.c
        c.rect(x - 4, y - 5, w + 8, h + 8, INK)
        self.block(c, x - 3, y - 4, w + 6, h + 6, W2, W3, W1)
        self.night(x, y, w, h, moon)
        for yy in range(h):                                     # leaded diamonds
            for xx in range(w):
                if (xx + yy) % 7 == 0 or (xx - yy) % 7 == 0:
                    c.put(x + xx, y + yy, S2)
        c.rect(x + w // 2 - 1, y, 2, h, W2)
        c.rect(x + w // 2 - 1, y, 1, h, W3)
        c.rect(x, y, w, 1, INK)
        c.rect(x, y, 1, h, INK)
        self.block(c, x - 6, y + h + 2, w + 12, 4, S3, S4, S1)
        c.rect(x - 5, y + h + 6, w + 10, 1, INK)
        if curtains:
            c.rect(x - 8, y - 8, w + 16, 2, W3)
            c.rect(x - 8, y - 6, w + 16, 1, INK)
            for side in (-1, 1):
                base = x - 7 if side < 0 else x + w - 1
                for yy in range(h + 6):
                    tie = h * 0.62
                    wide = 8 - int(4 * math.exp(-((yy - tie) / 6.0) ** 2))
                    left = base if side < 0 else base + 8 - wide
                    for xx in range(wide):
                        fold = (xx + yy // 9) % 4
                        c.put(left + xx, y - 6 + yy, self.light if fold == 1 else self.dark)
                    c.put(left - 1 if side < 0 else left + wide, y - 6 + yy, INK)
                c.rect(base + (1 if side < 0 else 2), y - 6 + int(h * 0.62), 5, 2, GLOW)
        self.lamp(x + w / 2, y + h / 2, 40, MOON, 0, 18)

    def arch_window(self, cx, top, half, bottom, painter):
        """A tall window with a rounded head; painter(x, y) colours the glass."""
        c = self.c
        spring = top + half

        def inside(x, y, extra=0):
            dx = x + 0.5 - cx
            if y < spring:
                return math.hypot(dx, spring - y - 0.5) <= half + extra
            return abs(dx) <= half + extra and y < bottom + extra
        for y in range(top - 6, bottom + 6):
            for x in range(cx - half - 7, cx + half + 7):
                if inside(x, y):
                    c.put(x, y, painter(x, y))
                elif inside(x, y, 1.2):
                    c.put(x, y, INK)
                elif inside(x, y, 5.5) and y < bottom + 1:
                    if y < spring:
                        angle = math.atan2(spring - y, x + 0.5 - cx)
                        seam = (angle * (half + 4)) % 9 < 1
                    else:
                        seam = (y - spring) % 9 == 0
                    c.put(x, y, INK if seam else S4 if x < cx else S3)
        self.block(c, cx - half - 7, bottom, half * 2 + 14, 4, S3, S4, S1)
        c.rect(cx - half - 6, bottom + 4, half * 2 + 12, 1, INK)

    # ---- Lamps and fires ---------------------------------------------------------------------

    def lantern(self, x, y=38):
        c = self.c
        for yy in range(19, y):                                 # chain
            c.put(x, yy, S3 if yy % 3 else INK)
            c.put(x + 1, yy, INK)

        def draw(p, ox, oy):
            p.rect(ox + 2, oy, 5, 2, S3)
            p.rect(ox, oy + 2, 9, 2, S2)
            p.rect(ox + 1, oy + 4, 7, 9, GLOW)
            p.rect(ox + 2, oy + 5, 4, 7, LAMP)
            p.rect(ox + 4, oy + 4, 1, 9, W2)
            p.rect(ox, oy + 13, 9, 2, S2)
            p.rect(ox + 3, oy + 15, 3, 2, S3)
        self.piece(x - 4, y, 9, 17, draw, shadow=False)
        self.lamp(x, y + 9, 112, WARM, 8, 86)

    def candle(self, x, y, light=True):
        """y is the surface the candle stands on."""
        c = self.c
        c.rect(x - 1, y - 1, 5, 2, S4)
        c.rect(x, y - 8, 3, 7, P3)
        c.rect(x + 2, y - 8, 1, 7, P2)
        c.put(x + 1, y - 9, INK)
        c.put(x + 1, y - 10, GLOW)
        c.put(x + 1, y - 11, LAMP)
        c.put(x + 1, y - 12, LAMP)
        c.put(x + 1, y - 13, GLOW)
        c.put(x, y - 11, GLOW)
        c.put(x + 2, y - 11, GLOW)
        if light:
            self.lamp(x + 1, y - 11, 34, WARM, 18, 44)

    def sconce(self, x, y):
        c = self.c
        c.rect(x - 1, y - 2, 3, 10, INK)
        c.rect(x, y - 1, 1, 8, S3)
        c.rect(x - 4, y - 1, 9, 3, INK)
        c.rect(x - 3, y, 7, 1, S3)
        self.candle(x - 1, y, light=False)
        self.lamp(x, y - 10, 64, WARM, 18, 44)

    def hearth(self, x, w, chimney=True, cauldron=False):
        """A stone fireplace; the engine animates the fire in it."""
        c = self.c
        if chimney:
            self.stone(x + 6, 19, w - 12, FLOOR - 62 - 19)
            c.rect(x + 5, 19, 1, FLOOR - 81, INK)
            c.rect(x + w - 6, 19, 1, FLOOR - 81, INK)

        def draw(p, ox, oy):
            self.block(p, ox, oy, w, 9, S3, S4, S2)             # mantel
            self.block(p, ox + 3, oy + 9, w - 6, 53, S2, S3, S1)
            for yy in range(oy + 14, oy + 60, 9):
                p.rect(ox + 3, yy, w - 6, 1, S1)
            for yy in range(24):                                # the arched mouth
                half = w // 2 - 9 if yy > 8 else int((w // 2 - 9) * math.sqrt(1 - ((8 - yy) / 9) ** 2))
                p.rect(ox + w // 2 - half, oy + 18 + yy, half * 2, 1, INK)
            p.rect(ox + 9, oy + 42, w - 18, 20, INK)
            for k in range(3):                                  # logs
                lx = ox + 12 + k * (w - 30) // 2
                p.rect(lx, oy + 56 - k % 2 * 2, 10, 4, W2)
                p.rect(lx, oy + 56 - k % 2 * 2, 10, 1, W3)
                p.rect(lx + 8, oy + 56 - k % 2 * 2, 2, 4, GLOW)
        self.piece(x, FLOOR - 62, w, 62, draw)
        self.block(c, x + 2, FLOOR - 3, w - 4, 3, S3, S4, S1)
        self.props.append(["fire", x + w // 2, FLOOR - 3, 4, 6])
        self.embers.append([x + w // 2, FLOOR - 26])
        self.lamp(x + w // 2, FLOOR - 16, 122, FIRE, 26, 64)
        if cauldron:                                            # hung over the flames, so a prop of its own
            pot = Canvas(25, 24)
            pot.ellipse(12, 13, 11, 9, S1)
            pot.ellipse(10, 11, 5, 4, S2)
            pot.rect(1, 4, 23, 3, S3)
            pot.rect(3, 5, 19, 1, self.light)
            for bx, by in ((7, 4), (13, 3), (17, 4)):
                pot.put(bx, by, self.light)
            pot.outline(INK)
            pot.save("cauldron")
            c.rect(x + w // 2 - 1, FLOOR - 44, 2, 9, S3)        # the chain it hangs from
            self.props.append(["cauldron", x + w // 2, FLOOR - 13, 1, 8])
            self.smoke.append([x + w // 2, FLOOR - 36])

    # ---- Furniture -------------------------------------------------------------------------

    def shelf(self, x, y, w, goods):
        c = self.c
        for side in (x + 4, x + w - 9):                         # brackets
            for i in range(6):
                c.rect(side + i // 2, y + 4 + i, 5 - i, 1, W1)
        c.rect(x - 1, y - 1, w + 2, 6, INK)
        self.block(c, x, y, w, 4, W2, W3, W1)
        px, i = x + 3, 0
        while px < x + w - 9:
            px += goods(px, y, i)
            i += 1
        for xx in range(x, x + w):                              # the shelf shades the wall
            for yy in (y + 5, y + 6):
                if (xx + yy) % 2 == 0:
                    self.shade(xx, yy)

    def jar(self, x, y, i):
        tall = 10 + hashed(x, y) % 5
        body = (S3, self.light, W3, S2, P2)[hashed(x, y, 1) % 5]

        def draw(p, ox, oy):
            p.rect(ox + 1, oy, 6, 2, W3)
            p.rect(ox, oy + 2, 8, tall - 2, body)
            p.rect(ox + 1, oy + 3, 1, tall - 5, P3)
            p.rect(ox, oy + tall - 3, 8, 1, INK)
        self.piece(x, y - tall, 8, tall, draw, shadow=False)
        return 12

    def bottle(self, x, y, i):
        tall = 12 + hashed(x, y) % 5
        body = (self.dark, S3, W3, self.light)[hashed(x, y, 2) % 4]

        def draw(p, ox, oy):
            p.rect(ox + 2, oy, 2, 2, W3)
            p.rect(ox + 2, oy + 2, 2, 3, body)
            p.rect(ox, oy + 5, 6, tall - 5, body)
            p.put(ox + 1, oy + 6, P3)
            p.rect(ox + 1, oy + 8, 4, 3, P2)
        self.piece(x, y - tall, 6, tall, draw, shadow=False)
        return 9 + hashed(x, 3) % 4

    def crockery(self, x, y, i):
        kind = hashed(x, y, 5) % 3

        def plate(p, ox, oy):
            p.disc(ox + 6, oy + 6, 5.5, P3)
            p.disc(ox + 6, oy + 6, 3, P2)

        def mug(p, ox, oy):
            p.rect(ox, oy, 7, 8, S4)
            p.rect(ox, oy, 7, 2, P3)
            p.rect(ox + 8, oy + 2, 2, 4, S3)

        def pot(p, ox, oy):
            p.ellipse(ox + 6, oy + 6, 6, 5, W3)
            p.rect(ox + 3, oy, 6, 2, W2)
            p.put(ox + 3, oy + 4, P3)
        if kind == 0:
            self.piece(x, y - 12, 12, 12, plate, shadow=False)
            return 15
        if kind == 1:
            self.piece(x, y - 8, 10, 8, mug, shadow=False)
            return 13
        self.piece(x, y - 11, 12, 11, pot, shadow=False)
        return 15

    def books(self, x, y, w, h, colours):
        def draw(p, ox, oy):
            self.block(p, ox, oy, w, h, W1, W3, W1)
            row = oy + 4
            while row + 16 < oy + h:
                px = ox + 4
                while px < ox + w - 6:
                    wide = 2 + hashed(px, row) % 3
                    tall = 10 + hashed(row, px) % 5
                    colour = colours[hashed(px, row, 4) % len(colours)]
                    if hashed(px, row, 9) % 11 == 0:             # a gap and a leaning volume
                        for k in range(tall - 2):
                            p.rect(px + k // 3, row + 15 - tall + 2 + k, wide, 1, colour)
                        px += wide + 5
                        continue
                    p.rect(px, row + 15 - tall, wide, tall, colour)
                    p.rect(px, row + 15 - tall, 1, tall, P3 if colour == P2 else P2 if colour != S1 else S2)
                    p.rect(px, row + 15 - tall + 3, wide, 1, INK)
                    px += wide + 1
                self.block(p, ox + 2, row + 15, w - 4, 3, W3, W3, W1)
                row += 19
            self.block(p, ox - 1, oy, w + 2, 4, W2, W3, W1)
        self.piece(x, y, w, h, draw)

    def barrel(self, x, floor=FLOOR, tap=False):
        def draw(p, ox, oy):
            for yy in range(28):
                half = 10 + int(round(math.sin((yy + 0.5) / 28 * math.pi) * 3))
                for dx in range(-half, half + 1):
                    colour = W3 if dx < -half * 0.4 else W1 if dx > half * 0.45 else W2
                    if (dx + 40) % 5 == 0:
                        colour = W1
                    if yy in (4, 5, 22, 23):
                        colour = S3 if dx < -2 else S2 if dx < 6 else S1
                    p.put(ox + 13 + dx, oy + yy, colour)
            p.rect(ox + 4, oy, 19, 2, W3)
            if tap:
                p.ellipse(ox + 13, oy + 13, 6, 6, W2)
                p.ellipse(ox + 12, oy + 12, 3, 3, W3)
                p.rect(ox + 11, oy + 17, 4, 5, S3)
                p.rect(ox + 12, oy + 22, 2, 2, GLOW)
        self.piece(x - 13, floor - 28, 27, 28, draw)

    def crate(self, x, floor, size):
        def draw(p, ox, oy):
            self.block(p, ox, oy, size, size, W2, W3, W1)
            self.block(p, ox + 3, oy + 3, size - 6, size - 6, W1, INK, W3)
            for i in range(size - 6):
                p.put(ox + 3 + i, oy + 3 + i, W2)
                p.put(ox + 4 + i, oy + 3 + i, W3)
            for cx, cy in ((1, 1), (size - 3, 1), (1, size - 3), (size - 3, size - 3)):
                p.put(ox + cx, oy + cy, S4)
        self.piece(x, floor - size, size, size, draw)

    def sack(self, x, floor, wide=16):
        def draw(p, ox, oy):
            p.ellipse(ox + wide / 2, oy + 13, wide / 2, 8, P1)
            p.ellipse(ox + wide / 2 - 2, oy + 11, wide / 3, 6, P2)
            p.rect(ox + wide // 2 - 3, oy + 3, 6, 4, P2)
            p.rect(ox + wide // 2 - 4, oy + 1, 3, 3, P3)
            p.rect(ox + wide // 2 + 1, oy + 1, 3, 3, P1)
            p.rect(ox + wide // 2 - 3, oy + 5, 6, 1, W2)
        self.piece(x, floor - 21, wide, 21, draw)

    def counter(self, x, w, floor=FLOOR):
        def draw(p, ox, oy):
            self.block(p, ox, oy, w + 8, 6, W3, P3, W1)
            self.block(p, ox + 4, oy + 6, w, 28, W2, W3, W1)
            px = ox + 9
            while px + 12 <= ox + w + 1:
                self.block(p, px, oy + 11, 12, 18, W1, INK, W3)
                self.block(p, px + 3, oy + 14, 6, 12, W2, W3, W1)
                px += 17
            p.rect(ox + 4, oy + 31, w, 1, INK)
        self.piece(x - 4, floor - 34, w + 8, 34, draw)

    def table(self, x, w, floor=FLOOR, cloth=False):
        def draw(p, ox, oy):
            self.block(p, ox, oy, w, 5, W3, P3, W1)
            for lx in (ox + 3, ox + w - 7):
                self.block(p, lx, oy + 5, 4, 17, W2, W3, W1)
            p.rect(ox + 7, oy + 13, w - 14, 2, W1)
            if cloth:
                p.rect(ox + w // 4, oy, w // 2, 5, self.light)
                for i in range(7):
                    p.rect(ox + w // 4 + i, oy + 5 + i, w // 2 - i * 2, 1, self.dark)
        self.piece(x, floor - 22, w, 22, draw)

    def stool(self, x, floor=FLOOR):
        def draw(p, ox, oy):
            self.block(p, ox, oy, 13, 4, W3, P3, W1)
            for lx in (ox + 1, ox + 9):
                p.rect(lx, oy + 4, 3, 9, W2)
                p.rect(lx, oy + 4, 1, 9, W3)
        self.piece(x, floor - 13, 13, 13, draw)

    def chair(self, x, floor=FLOOR, facing=1):
        def draw(p, ox, oy):
            # About half the hero's height: a seat 12 pixels up and a back 26 pixels tall.
            back = ox if facing > 0 else ox + 8
            self.block(p, back, oy, 4, 26, W2, W3, W1)
            p.rect(back, oy + 2, 4, 3, W3)
            self.block(p, ox, oy + 17, 12, 3, W3, P3, W1)
            p.rect(ox + (8 if facing > 0 else 1), oy + 20, 3, 6, W2)
            p.rect(ox + (1 if facing > 0 else 4), oy + 14, 7, 3, self.light)
            p.rect(ox + (1 if facing > 0 else 4), oy + 16, 7, 1, self.dark)
        self.piece(x, floor - 26, 12, 26, draw)

    def mug(self, x, y):
        def draw(p, ox, oy):
            p.rect(ox, oy + 1, 7, 8, W3)
            p.rect(ox, oy + 3, 7, 1, S3)
            p.rect(ox, oy + 6, 7, 1, S3)
            p.rect(ox, oy, 7, 2, P3)
            p.rect(ox + 8, oy + 3, 2, 4, W2)
        self.piece(x, y - 9, 10, 9, draw, shadow=False)

    def banner(self, x, y, h, emblem):
        c = self.c
        c.rect(x - 3, y - 3, 26, 3, W3)
        c.rect(x - 3, y, 26, 1, INK)
        c.put(x - 4, y - 2, GLOW)
        c.put(x + 23, y - 2, GLOW)
        for i in range(h):
            cut = max(0, i - (h - 10))
            for xx in range(20):
                if abs(xx - 9.5) < cut * 0.95:
                    continue
                fold = (xx + i // 11) % 7
                colour = self.light if fold in (1, 2) else self.dark
                if xx in (0, 19):
                    colour = GLOW
                c.put(x + xx, y + i, colour)
            if cut == 0:
                c.put(x - 1, y + i, INK)
                c.put(x + 20, y + i, INK)
        emblem(c, x + 10, y + h // 3 + 2)

    def rug(self, x, w):
        c = self.c
        for i, colour in ((0, self.dark), (2, GLOW), (3, self.dark), (4, self.light), (7, self.dark)):
            inset = i
            c.rect(x + inset, 197 + i // 2, w - inset * 2, max(1, 15 - i), colour)
        for i in range(x + 10, x + w - 10, 10):                  # a row of diamonds
            for k, wide in enumerate((1, 3, 5, 3, 1)):
                c.rect(i - wide // 2, 201 + k, wide, 1, GLOW if k == 2 else self.dark)
        for i in range(x + 1, x + w - 1, 3):                     # fringes
            c.put(i, 212, P2)
            c.put(i, 213, P1)
            c.put(i, 196, P2)

    def plant(self, x, floor, leaves, pot=True):
        def draw(p, ox, oy):
            for i in range(26):
                lx = ox + 3 + hashed(i, x) % 14
                ly = oy + 2 + hashed(x, i) % 13
                p.disc(lx, ly, 2.2, leaves[0] if i % 3 else leaves[1])
                p.put(lx - 1, ly - 1, leaves[1])
            p.rect(ox + 5, oy + 15, 11, 2, W3)
            p.rect(ox + 6, oy + 17, 9, 7, self.dark)
            p.rect(ox + 7, oy + 17, 2, 7, self.light)
        self.piece(x - 10, floor - 24, 20, 24, draw)

    def beam_goods(self, x, kind, variant=0):
        """Things hung from the ceiling beam."""
        c = self.c
        for yy in range(19, 30):
            c.put(x, yy, P1 if yy % 2 else W1)

        def onions(p, ox, oy):
            for i, (dx, dy) in enumerate(((3, 3), (7, 6), (3, 9), (7, 12), (4, 15))):
                p.disc(ox + dx, oy + dy, 3.2, W3 if i % 2 else GLOW)
                p.put(ox + dx - 1, oy + dy - 1, LAMP)

        def ham(p, ox, oy):
            p.rect(ox + 4, oy, 3, 4, P3)
            p.ellipse(ox + 5, oy + 11, 5, 8, self.dark)
            p.ellipse(ox + 4, oy + 9, 3, 5, self.light)

        def herbs(p, ox, oy):
            tip = (self.light, P3, W3, S3)[variant % 4]
            for dx, dy in ((1, 13), (3, 17), (5, 15), (7, 18), (9, 12)):
                p.line((ox + 5, oy + 3), (ox + dx, oy + dy), W2)
                p.disc(ox + dx, oy + dy, 1.9, tip)
                p.put(ox + (dx + 5) // 2, oy + (dy + 3) // 2 + 2, tip)
            p.rect(ox + 3, oy, 5, 3, W1)
            p.rect(ox + 3, oy + 1, 5, 1, P3)

        def pan(p, ox, oy):
            p.rect(ox + 4, oy, 2, 7, S2)
            p.ellipse(ox + 5, oy + 12, 5, 6, S2)
            p.ellipse(ox + 4, oy + 11, 3, 4, S1)

        draw = {"onions": onions, "ham": ham, "herbs": herbs, "pan": pan}[kind]
        self.piece(x - 5, 29, 11, 20, draw, shadow=False)

    def save(self):
        self.ambient_shade()
        self.c.save("room_" + self.name)
        return {"lights": self.lights, "props": self.props, "smoke": self.smoke, "embers": self.embers}


# ---- Emblems -----------------------------------------------------------------------------------

def emblem_sun(c, x, y):
    c.disc(x, y, 4.5, GLOW)
    c.disc(x - 0.5, y - 0.5, 2.5, LAMP)


def emblem_tree(c, x, y, base=True):
    c.rect(x - 1, y - 1, 3, 9, GLOW)
    for dx, dy, r in ((0, -5, 4), (-4, -2, 3), (4, -2, 3), (0, -1, 3)):
        c.disc(x + dx, y + dy, r, GLOW)
    c.disc(x - 1, y - 6, 1.6, LAMP)
    if base:
        c.rect(x - 4, y + 8, 9, 1, GLOW)


def emblem_moon(c, x, y):
    for yy in range(-5, 6):
        for xx in range(-5, 6):
            if xx * xx + yy * yy <= 24 and (xx - 2.5) ** 2 + (yy + 1.5) ** 2 > 14:
                c.put(x + xx, y + yy, LAMP)


# ---- Wall decorations ---------------------------------------------------------------------------

def sword_on_wall(r, x, y, long=False):
    length = 32 if long else 27

    def draw(p, ox, oy):
        p.rect(ox + 4, oy, 3, 3, GLOW)                          # pommel
        p.put(ox + 4, oy, LAMP)
        p.rect(ox + 4, oy + 3, 3, 6, W3)                        # grip
        p.rect(ox + 4, oy + 4, 3, 1, W1)
        p.rect(ox + 4, oy + 7, 3, 1, W1)
        p.rect(ox, oy + 9, 11, 2, GLOW)                         # guard
        p.rect(ox + 1, oy + 9, 5, 1, LAMP)
        p.rect(ox + 3, oy + 11, 5, length, S4)                  # blade
        p.rect(ox + 6, oy + 11, 2, length, S3)
        p.rect(ox + 5, oy + 12, 1, length - 6, S2)
        p.rect(ox + 4, oy + 11 + length, 3, 2, S4)
        p.put(ox + 5, oy + 13 + length, S4)
    r.piece(x, y, 11, 14 + length, draw, shadow=False)


def shield_on_wall(r, x, y, field, mark):
    def draw(p, ox, oy):
        for yy in range(30):
            half = 12 if yy < 14 else int(12 * math.sqrt(max(0, 1 - ((yy - 14) / 16) ** 2)))
            p.rect(ox + 12 - half, oy + yy, half * 2 + 1, 1, S4 if yy < 2 else S3)
        for yy in range(3, 26):
            half = 9 if yy < 14 else int(9 * math.sqrt(max(0, 1 - ((yy - 14) / 12.5) ** 2)))
            p.rect(ox + 12 - half, oy + yy, half * 2 + 1, 1, field)
        for k in range(-6, 7):
            wide = 6 - abs(k)
            p.rect(ox + 12 - wide, oy + 13 + k, wide * 2 + 1, 1, mark)
        p.disc(ox + 12, oy + 13, 2, S4)
        for dx, dy in ((2, 2), (22, 2), (12, 28)):
            p.put(ox + dx, oy + dy, LAMP)
    r.piece(x - 12, y, 25, 30, draw, shadow=False)


def armor_stand(r, x, metal=True):
    fill, light, dark = (S3, S4, S2) if metal else (W2, W3, W1)

    def draw(p, ox, oy):
        mid = ox + 19
        p.rect(mid - 1, oy + 56, 3, 23, W3)                      # post on a tripod
        p.rect(mid + 1, oy + 56, 1, 23, W1)
        p.line((mid - 1, oy + 69), (mid - 10, oy + 78), W2, 2)
        p.line((mid + 1, oy + 69), (mid + 10, oy + 78), W2, 2)
        for i in range(3):                                       # skirt plates
            wide = 19 + i * 3
            r.block(p, mid - wide // 2, oy + 46 + i * 4, wide, 5, fill, light, dark)
        p.rect(mid - 9, oy + 42, 19, 4, W1)                      # belt
        p.rect(mid - 2, oy + 42, 5, 4, GLOW)
        for i in range(24):                                      # breastplate, narrowing to the waist
            half = 12 - max(0, i - 9) // 4
            y = oy + 18 + i
            p.rect(mid - half, y, half * 2 + 1, 1, fill)
            p.rect(mid - half + 2, y, 3, 1, light)
            p.rect(mid + half - 2, y, 3, 1, dark)
        p.rect(mid, oy + 24, 1, 17, light)
        p.rect(mid + 1, oy + 24, 1, 17, dark)
        for side in (-1, 1):                                     # pauldrons
            px = mid + side * 13
            p.ellipse(px + 0.5, oy + 23, 6, 6, fill)
            p.ellipse(px - 1, oy + 21, 3, 2.5, light)
            p.rect(px - 5, oy + 25, 11, 1, dark)
            p.rect(px - 4, oy + 28, 9, 1, dark)
        r.block(p, mid - 6, oy + 15, 13, 5, fill, light, dark)   # gorget
        p.ellipse(mid + 0.5, oy + 8, 7.5, 8.5, fill)             # helmet
        p.ellipse(mid - 3, oy + 5, 3, 3, light)
        p.rect(mid - 6, oy + 8, 13, 2, INK)
        p.rect(mid, oy + 10, 1, 6, INK)
        p.rect(mid - 2, oy, 5, 2, r.light)                       # crest
        p.rect(mid + 1, oy + 1, 6, 2, r.light)
        p.rect(mid + 5, oy + 3, 3, 3, r.dark)
    r.piece(x - 19, FLOOR - 80, 39, 80, draw)


def hanging_tool(r, x, y, kind):
    def hammer(p, ox, oy):
        r.block(p, ox, oy, 12, 6, S3, S4, S1)
        p.rect(ox + 5, oy + 6, 3, 16, W3)
        p.rect(ox + 7, oy + 6, 1, 16, W2)

    def tongs(p, ox, oy):
        p.line((ox + 2, oy), (ox + 8, oy + 22), S3)
        p.line((ox + 9, oy), (ox + 3, oy + 22), S3)
        p.rect(ox + 5, oy + 10, 2, 2, S4)

    def horseshoe(p, ox, oy):
        p.ellipse(ox + 6, oy + 7, 6, 7, S3)
        p.ellipse(ox + 6, oy + 8, 3, 5, INK)
        p.rect(ox + 3, oy + 11, 7, 3, INK)
    draw, w, h = {"hammer": (hammer, 12, 22), "tongs": (tongs, 12, 23), "horseshoe": (horseshoe, 13, 14)}[kind]
    r.c.rect(x + w // 2 - 1, y - 3, 3, 3, S4)
    r.piece(x, y, w, h, draw, shadow=False)


# ---- The nine rooms ---------------------------------------------------------------------------

def general_store():
    r = Room("general_store", "red", 112, 11)
    r.shell()
    r.window(46, 50, 24, 30, moon=True)
    for y in (52, 84):
        r.shelf(126, y, 76, r.jar)
    r.shelf(278, 48, 80, r.bottle)
    r.shelf(278, 80, 80, r.crockery)
    for x, kind in ((226, "onions"), (240, "ham"), (256, "pan"), (272, "herbs")):
        r.beam_goods(x, kind)
    r.lantern(94, 40)
    r.shelf(122, 138, 66, r.jar)
    r.barrel(130)
    r.barrel(156)
    r.crate(172, FLOOR, 24)
    r.crate(178, FLOOR - 24, 18)
    r.sack(200, FLOOR)
    r.sack(214, FLOOR, 14)
    r.counter(290, 60)
    r.candle(296, FLOOR - 34)

    def scales(p, ox, oy):
        p.rect(ox + 10, oy + 3, 2, 14, GLOW)
        p.rect(ox, oy + 3, 22, 2, GLOW)
        for dx in (0, 15):
            p.line((ox + dx, oy + 4), (ox + dx + 3, oy + 11), S4)
            p.line((ox + dx + 6, oy + 4), (ox + dx + 3, oy + 11), S4)
            p.rect(ox + dx, oy + 11, 7, 2, S3)
        p.rect(ox + 6, oy + 17, 10, 3, GLOW)
    r.piece(318, FLOOR - 54, 22, 20, scales, shadow=False)
    r.sack(346, FLOOR - 34, 12)
    r.rug(224, 70)
    return r


def weapon_smith():
    r = Room("weapon_smith", "blue", 44, 22)
    r.shell()
    r.window(44, 70, 22, 28, curtains=False)
    for y in (66, 88):                                            # sword rack
        r.c.rect(121, y - 1, 98, 6, INK)
        r.block(r.c, 122, y, 96, 4, W2, W3, W1)
        r.peg(125, y + 1)
        r.peg(213, y + 1)
    for i, x in enumerate((130, 148, 166, 184, 202)):
        sword_on_wall(r, x, 55, long=i % 2 == 1)
    r.banner(236, 52, 58, emblem_sun)
    for x, kind in ((120, "hammer"), (140, "tongs"), (164, "hammer"), (188, "horseshoe"), (206, "tongs")):
        hanging_tool(r, x, 120, kind)
    r.lantern(106, 34)
    r.hearth(296, 64)

    def tub(p, ox, oy):
        for yy in range(18):
            half = 11 - yy // 7
            for dx in range(-half, half + 1):
                colour = W3 if dx < -half * 0.4 else W1 if dx > half * 0.45 or (dx + 40) % 5 == 0 else W2
                if yy in (4, 5, 13, 14):
                    colour = S3 if dx < 0 else S2
                p.put(ox + 12 + dx, oy + yy, colour)
        p.rect(ox + 2, oy, 21, 3, S1)
        p.rect(ox + 5, oy + 1, 7, 1, S3)
        p.rect(ox + 15, oy + 1, 3, 1, S2)
    r.piece(270, FLOOR - 18, 25, 18, tub)

    def anvil(p, ox, oy):
        r.block(p, ox + 6, oy, 28, 8, S3, S4, S1)
        for i in range(6):
            p.rect(ox + i, oy + 1 + i // 2, 6 - i, 4 - i // 2, S3)
        r.block(p, ox + 14, oy + 8, 13, 6, S2, S3, S1)
        r.block(p, ox + 9, oy + 14, 23, 5, S2, S3, S1)
        r.block(p, ox + 8, oy + 19, 25, 12, W2, W3, W1)
    r.piece(176, FLOOR - 31, 34, 31, anvil)
    r.lamp(194, FLOOR - 34, 26, FIRE, 40, 30)                     # a glowing bar on the anvil
    r.c.rect(186, FLOOR - 33, 14, 2, GLOW)
    r.c.rect(188, FLOOR - 33, 8, 1, LAMP)
    for k, x in enumerate((126, 134, 142)):                       # blades kept point down in a barrel
        sword_on_wall(r, x, FLOOR - 48 - (k % 2) * 5)
    r.barrel(138)
    return r


def armorer():
    r = Room("armorer", "green", 84, 33)
    r.shell()
    r.window(44, 46, 22, 28)
    shield_on_wall(r, 138, 40, r.light, P3)
    shield_on_wall(r, 176, 44, S2, GLOW)
    shield_on_wall(r, 244, 40, W3, LAMP)
    r.banner(284, 36, 62, emblem_tree)

    def hide(p, ox, oy):
        p.polygon([(ox, oy), (ox + 6, oy + 4), (ox + 20, oy + 2), (ox + 28, oy), (ox + 24, oy + 12),
                   (ox + 27, oy + 28), (ox + 20, oy + 25), (ox + 14, oy + 31), (ox + 7, oy + 24), (ox + 1, oy + 28),
                   (ox + 4, oy + 13)], W3)
        p.ellipse(ox + 13, oy + 13, 7, 9, W2)
    r.piece(320, 34, 29, 32, hide, shadow=False)
    r.lantern(106, 36)
    r.lantern(222, 34)
    r.shelf(114, 100, 82, r.crockery)
    armor_stand(r, 134)
    armor_stand(r, 182, metal=False)
    armor_stand(r, 340)
    r.counter(286, 24)

    def helm(p, ox, oy):
        p.ellipse(ox + 7, oy + 6, 7, 6, S3)
        p.ellipse(ox + 5, oy + 4, 3, 2, S4)
        p.rect(ox + 1, oy + 7, 13, 2, INK)
        p.rect(ox, oy + 11, 15, 2, S2)
    r.piece(288, FLOOR - 47, 15, 13, helm, shadow=False)
    r.rug(212, 72)
    return r


def magic_shop():
    r = Room("magic_shop", "violet", 60, 44)
    r.shell()
    r.books(112, 62, 74, 130, (r.dark, r.light, S3, P2, S2))
    cx, cy = 232, 76
    r.c.disc(cx, cy, 27, INK)
    r.c.disc(cx, cy, 26, S3)
    r.c.disc(cx - 1, cy - 1, 23, S4)
    r.c.disc(cx, cy, 22, INK)
    r.night(cx - 20, cy - 20, 40, 40, moon=False, clip=lambda x, y: (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= 400)
    emblem_moon(r.c, cx + 6, cy - 7)
    for x, y in ((-12, -8), (-6, 3), (-15, 4), (4, 6), (11, 10)):
        r.c.put(cx + x, cy + y, LAMP)
    for a, b in (((-12, -8), (-6, 3)), ((-6, 3), (-15, 4)), ((-6, 3), (4, 6)), ((4, 6), (11, 10))):
        r.c.line((cx + a[0], cy + a[1]), (cx + b[0], cy + b[1]), S3)
        r.c.put(cx + a[0], cy + a[1], LAMP)
    r.lamp(cx, cy, 56, MOON, 0, 30)
    r.banner(40, 46, 62, emblem_moon)
    for x, drop, size in ((188, 34, 3), (262, 46, 4), (280, 30, 3)):   # stars on threads
        for y in range(19, drop):
            r.c.put(x, y, P1)
        for k in range(-size, size + 1):
            r.c.put(x + k, drop + size, GLOW)
            r.c.put(x, drop + size + k, GLOW)
        r.c.put(x, drop + size, LAMP)
        r.c.put(x - 1, drop + size - 1, LAMP)
        r.c.put(x + 1, drop + size + 1, GLOW)
    r.shelf(198, 124, 68, r.bottle)
    r.books(320, 60, 44, 132, (r.dark, S2, W3, r.light, P2))
    r.table(276, 38, cloth=True)

    def orb(p, ox, oy):
        p.disc(ox + 11, oy + 11, 10.5, r.dark)
        p.disc(ox + 10, oy + 10, 8, r.light)
        p.disc(ox + 7, oy + 7, 3, P3)
        p.put(ox + 6, oy + 6, LAMP)
        p.rect(ox + 3, oy + 20, 17, 4, GLOW)
        p.rect(ox + 3, oy + 20, 17, 1, LAMP)
    r.piece(284, FLOOR - 46, 23, 24, orb, shadow=False)
    r.lamp(295, FLOOR - 35, 88, ARCANE, 22, 96)
    r.candle(277, FLOOR - 22)
    r.candle(309, FLOOR - 22)
    def pile(p, ox, oy):
        for i, (w, cover) in enumerate(((18, r.dark), (15, W3), (13, r.light))):
            x, y = ox + (18 - w) // 2 + i % 2, oy + 8 - i * 4
            p.rect(x, y, w, 4, cover)
            p.rect(x + 3, y + 1, w - 4, 2, P2)
    r.piece(192, FLOOR - 12, 19, 12, pile)
    r.candle(200, FLOOR - 12)
    r.candle(214, FLOOR)
    r.rug(206, 96)
    r.rune_circle = True
    return r


def inn():
    r = Room("inn", "blue", 96, 55)
    r.shell()
    r.window(44, 46, 22, 30, moon=True)
    r.window(146, 44, 34, 34)
    r.window(250, 46, 22, 30)
    r.lantern(216, 36)
    for x in (112, 176):                                          # two beds with high headboards
        def bed(p, ox, oy):
            r.block(p, ox, oy, 7, 44, W3, P3, W1)
            p.disc(ox + 3, oy, 3, W3)
            r.block(p, ox + 48, oy + 14, 6, 30, W2, W3, W1)
            r.block(p, ox + 7, oy + 28, 41, 8, P2, P3, P1)
            r.block(p, ox + 8, oy + 22, 15, 8, P3, P3, P2)
            r.block(p, ox + 21, oy + 24, 27, 13, r.light, r.light, r.dark)
            p.rect(ox + 21, oy + 24, 4, 13, P3)
            for k in range(28, 48, 7):
                p.rect(ox + k, oy + 28, 2, 9, r.dark)
            r.block(p, ox + 5, oy + 36, 45, 4, W2, W3, W1)
        r.piece(x - 3, FLOOR - 44, 55, 44, bed)
    r.table(228, 17)

    def vase(p, ox, oy):
        p.rect(ox + 3, oy + 9, 6, 8, r.light)
        p.rect(ox + 4, oy + 7, 4, 2, r.dark)
        for dx, dy in ((2, 3), (6, 1), (9, 4), (5, 5)):
            p.line((ox + 6, oy + 8), (ox + dx, oy + dy), W2)
            p.disc(ox + dx, oy + dy, 2, GLOW if dx % 2 else LAMP)
    r.piece(231, FLOOR - 40, 12, 18, vase, shadow=False)
    r.hearth(298, 62)
    r.candle(302, FLOOR - 62)
    r.candle(352, FLOOR - 62)

    def clock(p, ox, oy):
        r.block(p, ox, oy, 18, 24, W2, W3, W1)
        p.disc(ox + 9, oy + 9, 6.5, P3)
        p.line((ox + 9, oy + 9), (ox + 9, oy + 5), INK)
        p.line((ox + 9, oy + 9), (ox + 12, oy + 10), INK)
        p.rect(ox + 8, oy + 17, 2, 5, GLOW)
    r.piece(318, 56, 18, 24, clock, shadow=False)
    r.rug(230, 62)
    return r


def tavern():
    r = Room("tavern", "red", 100, 66)
    r.shell()
    r.window(44, 46, 22, 28)
    r.window(180, 46, 26, 30)
    for y in (52, 84):
        r.shelf(276, y, 84, r.bottle)

    def antlers(p, ox, oy):
        r.block(p, ox + 14, oy + 12, 12, 12, W2, W3, W1)
        p.ellipse(ox + 20, oy + 15, 4, 6, P2)
        for side in (-1, 1):
            base = (ox + 20 + side * 3, oy + 11)
            tip = (ox + 20 + side * 17, oy + 1)
            p.line(base, (ox + 20 + side * 12, oy + 6), P3, 2)
            p.line((ox + 20 + side * 12, oy + 6), tip, P3)
            p.line((ox + 20 + side * 8, oy + 8), (ox + 20 + side * 9, oy), P3)
            p.line((ox + 20 + side * 13, oy + 6), (ox + 20 + side * 18, oy + 9), P3)
    r.piece(224, 40, 41, 25, antlers, shadow=False)
    r.lantern(134, 36)
    r.lantern(258, 34)
    r.barrel(122, FLOOR, tap=True)
    r.barrel(150, FLOOR, tap=True)
    r.barrel(136, FLOOR - 28, tap=True)
    r.table(186, 46)
    r.stool(168)
    r.stool(236)
    r.mug(192, FLOOR - 22)
    r.mug(215, FLOOR - 22)
    r.candle(206, FLOOR - 22)
    r.counter(286, 70)
    for x in (298, 314, 332):
        r.mug(x, FLOOR - 34)
    r.candle(350, FLOOR - 34)
    r.rug(222, 60)
    return r


def elder_house():
    r = Room("elder_house", "teal", 96, 77)
    r.shell()
    r.books(104, 44, 66, 148, (r.dark, r.light, S3, P2, W3))
    r.window(214, 40, 42, 42, moon=True)

    def chart(p, ox, oy):                                          # a map of the tree and its roots
        r.block(p, ox, oy, 66, 46, P3, P3, P1)
        p.rect(ox - 0, oy, 66, 3, W3)
        p.rect(ox, oy + 43, 66, 3, W3)
        p.line((ox + 33, oy + 8), (ox + 33, oy + 36), W2, 3)
        for a, b in (((33, 18), (18, 9)), ((33, 15), (46, 8)), ((33, 24), (52, 18)), ((33, 26), (14, 20)),
                     ((33, 34), (20, 40)), ((33, 34), (48, 41)), ((25, 37), (12, 36)), ((42, 38), (56, 33))):
            p.line((ox + a[0], oy + a[1]), (ox + b[0], oy + b[1]), W2)
        for x, y in ((18, 9), (46, 8), (52, 18), (14, 20)):
            p.disc(ox + x, oy + y, 2.5, r.light)
        p.disc(ox + 48, oy + 41, 2, r.dark)
        p.rect(ox + 6, oy + 30, 9, 1, P1)
        p.rect(ox + 52, oy + 26, 8, 1, P1)
    r.piece(278, 34, 66, 46, chart, shadow=False)
    r.lantern(188, 34)
    r.hearth(178, 44, chimney=False)

    def kettle(p, ox, oy):
        p.ellipse(ox + 7, oy + 7, 6, 5, S3)
        p.put(ox + 4, oy + 5, S4)
        p.rect(ox + 4, oy, 7, 2, S2)
        p.line((ox + 12, oy + 5), (ox + 15, oy + 2), S3)
    r.piece(192, FLOOR - 74, 16, 13, kettle, shadow=False)
    r.chair(276, FLOOR, facing=1)
    r.table(296, 56, cloth=False)

    def papers(p, ox, oy):
        p.rect(ox, oy + 4, 16, 3, P3)
        p.rect(ox + 2, oy + 2, 16, 3, P2)
        p.rect(ox + 20, oy + 1, 7, 6, r.light)
        p.rect(ox + 20, oy + 1, 7, 1, P3)
        p.line((ox + 8, oy + 3), (ox + 14, oy - 0), W3)
    r.piece(302, FLOOR - 29, 30, 8, papers, shadow=False)
    r.candle(338, FLOOR - 22)
    r.candle(345, FLOOR - 22)
    r.banner(38, 40, 62, emblem_tree)
    r.rug(222, 96)
    return r


def church():
    r = Room("church", "blue", 40, 88)
    r.shell()

    def stained(kind, cx):
        spring = 51

        def region(x, y):
            """Which pane a pixel belongs to, and the colour of that glass."""
            dx, dy = x + 0.5 - cx, y + 0.5
            reach = math.hypot(dx, spring - dy) if dy < spring else abs(dx)
            if reach > 9 or dy > 117:                               # the border panes
                if dy < spring:
                    part = int(math.atan2(spring - dy, dx) / math.pi * 5)
                    return ("rim", part), S3 if part % 2 else W3
                part = int((dy - spring) // 11)
                return ("rim", part, dx < 0), S3 if (part + (dx < 0)) % 2 else W3
            if kind == "sun":
                d = math.hypot(dx, dy - 70)
                if d < 4.5:
                    return "core", LAMP
                if d < 7:
                    return "halo", GLOW
                ray = int((math.atan2(dy - 70, dx) + math.pi) / (math.pi / 6))
                if d < 17 and ray % 2 == 0:
                    return ("ray", ray), GLOW
                if dy > 100 + math.sin(dx * 0.4) * 3:
                    return "hill", W3 if dy < 109 else W2
            elif kind == "tree":
                crown = ((0, 63, 7.5), (-5, 70, 6), (5, 70, 6), (-4.5, 79, 5.5), (4.5, 79, 5.5), (0, 74, 7))
                if any(math.hypot(dx - lx, dy - ly) < rad for lx, ly, rad in crown):
                    leaves = ((-4, 62, LAMP), (4, 63, GLOW), (-6, 72, GLOW), (2, 72, LAMP), (7, 75, W3),
                              (-3, 81, W3), (5, 82, GLOW))
                    pane = min(range(len(leaves)),                  # the nearest leaf of glass
                               key=lambda i: (dx - leaves[i][0]) ** 2 + (dy - leaves[i][1]) ** 2)
                    return ("leaf", pane), leaves[pane][2]
                if 82 <= dy < 92 and abs(abs(dx) - (92 - dy) * 0.55) < 1.1:
                    return "branch", W3
                if abs(dx) < 2 and 80 <= dy < 104:
                    return "trunk", W3
                if 99 <= dy < 114 and (abs(abs(dx) - (dy - 99) * 0.6) < 1.6 or abs(dx) < 1.5):
                    return "root", W3
                if dy >= 106:
                    return "earth", W2
            else:
                if math.hypot(dx, dy - 64) < 7 and math.hypot(dx - 4, dy - 61) > 6:
                    return "moon", LAMP
                if math.hypot(dx, dy - 88) < 4.5 or (79 <= dy < 87 and abs(dx) < (dy - 79) * 0.5):
                    return "drop", S4
                wave = dy + math.sin(dx * 0.55) * 2.2
                if wave > 97:
                    band = int((wave - 97) // 5)
                    return ("wave", band), S4 if band % 2 else S3
            pane = ((x + y) // 10, (x - y) // 10)
            return ("sky",) + pane, r.light if sum(pane) % 2 else r.dark

        def painter(x, y):
            key, colour = region(x, y)
            if region(x + 1, y)[0] != key or region(x, y + 1)[0] != key:
                return INK
            return colour
        return painter

    for cx, kind in ((134, "sun"), (190, "tree"), (340, "water")):
        r.arch_window(cx, 38, 13, 126, stained(kind, cx))
        r.lamp(cx, 80, 56, (200, 170, 255), 0, 34)
    r.c.disc(274, 72, 27, INK)
    r.c.disc(274, 72, 26, S3)
    r.c.disc(273, 71, 24, S4)
    r.c.disc(274, 72, 22, INK)
    emblem_tree(r.c, 274, 72, base=False)                      # a bar across the big trunk would make a cross
    for dx, dy, rad in ((0, -10, 7), (-9, -4, 6), (9, -4, 6)):
        r.c.disc(274 + dx, 72 + dy, rad, W3)
        r.c.disc(274 + dx - 1, 72 + dy - 1, rad - 3, GLOW)
    r.c.rect(272, 70, 5, 18, W3)
    r.c.rect(272, 70, 2, 18, GLOW)
    for dx in (-8, -4, 4, 8):
        r.c.line((274, 86), (274 + dx, 90), W3)
    r.c.disc(274, 58, 2.5, LAMP)
    r.lamp(274, 66, 74, WARM, 6, 60)
    for x in (114, 164):                                          # pews
        def pew(p, ox, oy):
            r.block(p, ox, oy, 5, 27, W2, W3, W1)                 # a pew: back 27 tall, seat 12 up, 30 long
            p.disc(ox + 2, oy, 2.5, W3)
            r.block(p, ox + 4, oy + 14, 26, 4, W3, P3, W1)
            r.block(p, ox + 25, oy + 18, 4, 9, W2, W3, W1)
            p.rect(ox + 4, oy + 6, 3, 8, W1)
        r.piece(x, FLOOR - 27, 30, 27, pew)

    def altar(p, ox, oy):
        r.block(p, ox, oy, 62, 7, S4, P3, S2)
        r.block(p, ox + 4, oy + 7, 54, 23, S3, S4, S1)
        p.rect(ox + 20, oy + 7, 22, 23, r.light)
        p.rect(ox + 20, oy + 7, 3, 23, r.dark)
        p.rect(ox + 39, oy + 7, 3, 23, r.dark)
        p.rect(ox + 20, oy + 27, 22, 3, GLOW)
        emblem_sun(p, ox + 31, oy + 16)
    r.piece(272, FLOOR - 30, 62, 30, altar)
    for x in (276, 284, 316, 324):
        r.candle(x, FLOOR - 30)

    def great_book(p, ox, oy):
        p.polygon([(ox, oy + 3), (ox + 9, oy + 1), (ox + 12, oy + 3), (ox + 15, oy + 1), (ox + 24, oy + 3),
                   (ox + 24, oy + 7), (ox, oy + 7)], P3)
        p.rect(ox, oy + 8, 25, 2, W3)                             # the cover under the open pages
        p.rect(ox + 12, oy + 3, 1, 5, W2)
        for k in (4, 6):
            p.rect(ox + 3, oy + k, 7, 1, P1)
            p.rect(ox + 15, oy + k, 7, 1, P1)
    r.piece(291, FLOOR - 40, 24, 10, great_book, shadow=False)
    r.banner(40, 42, 68, emblem_tree)
    r.rug(226, 108)
    return r


def healer():
    r = Room("healer", "thatch", 112, 99)
    r.shell()
    r.window(46, 50, 24, 28)
    r.window(286, 46, 28, 30, moon=True)
    r.c.rect(120, 33, 154, 4, W3)                                  # drying rail
    r.c.rect(120, 37, 154, 1, INK)
    for i, x in enumerate((130, 150, 170, 190, 210, 230, 250, 266)):
        r.beam_goods(x, "herbs", i)
    r.lantern(94, 40)
    r.shelf(122, 118, 76, r.jar)
    r.shelf(122, 146, 76, r.jar)
    r.shelf(204, 86, 56, r.crockery)
    r.hearth(294, 58, cauldron=True)
    def basket(p, ox, oy):
        for i, tip in enumerate((P3, r.light, S3, r.light, P3, W3)):
            sx, sy = ox + 4 + i * 3, oy + 3 + (i * 5) % 7
            p.line((ox + 11, oy + 15), (sx, sy), W2)
            p.disc(sx, sy, 2.3, tip)
        r.block(p, ox + 2, oy + 12, 19, 10, W3, P2, W1)
        p.rect(ox + 2, oy + 12, 19, 2, W2)
        for yy in (15, 18):
            for xx in range(4, 20, 4):
                p.rect(ox + xx + (yy // 3) % 2, oy + yy, 2, 2, W1)
    r.piece(180, FLOOR - 22, 23, 22, basket)
    r.plant(340, FLOOR - 62, (W3, r.light))
    r.table(212, 34)

    def mortar(p, ox, oy):
        p.ellipse(ox + 7, oy + 9, 7, 5, S3)
        p.rect(ox, oy + 4, 15, 3, S4)
        p.line((ox + 8, oy + 6), (ox + 13, oy), W3, 2)
    r.piece(217, FLOOR - 36, 15, 14, mortar, shadow=False)
    r.candle(238, FLOOR - 22)
    r.sack(108, FLOOR, 18)
    r.rug(234, 58)
    return r


ROOMS = (general_store, weapon_smith, armorer, magic_shop, inn, tavern, elder_house, church, healer)


def exit_door():
    """The way out: a planked door in a stone arch, as the street doors are."""
    c = Canvas(48, 60)
    cx, spring = 24, 28
    for y in range(4, 60):
        for x in range(2, 46):
            dx, dy = x + 0.5 - cx, max(0.0, spring - y - 0.5)
            d = math.hypot(dx, dy)
            if d <= 16:
                colour = W1 if int(dx + 600) % 6 == 0 else W3 if dx < -2 else W2
                if d > 14.6:
                    colour = W1
                c.put(x, y, colour)
            elif d <= 17.2:
                c.put(x, y, INK)
            elif d <= 22:
                if dy > 0:
                    seam = (math.atan2(dy, dx) * 19) % 9 < 1
                else:
                    seam = (y - spring) % 9 == 0
                c.put(x, y, INK if seam else S4 if dx < 0 else S3)
            elif d <= 23:
                c.put(x, y, INK)
    for y in (31, 49):
        c.rect(9, y, 24, 3, INK)
        c.rect(9, y, 24, 1, S2)
        for x in range(11, 33, 6):
            c.put(x, y + 1, S4)
    c.disc(31, 41, 3, S3)
    c.disc(31, 41, 1.6, W2)
    c.put(30, 38, S4)
    c.disc(24, 21, 4.5, INK)                                       # a spy window onto the night
    c.disc(24, 21, 3.4, S1)
    c.line((20, 21), (27, 21), S3)
    c.line((24, 17), (24, 24), S3)
    c.put(22, 19, S4)
    c.rect(4, 57, 40, 3, S3)
    c.rect(4, 57, 40, 1, S4)
    c.save("room_exit")


def fire():
    """Four frames of a hearth fire, 28 x 24, standing on the bottom row."""
    w, h = 28, 24
    sheet = Canvas(w * 4, h)
    noise = Noise(5)
    for frame in range(4):
        for y in range(h):
            for x in range(w):
                nx = (x - w / 2 + 0.5) / (w / 2)
                rise = (h - 1 - y) / h                       # 0 at the bottom, 1 at the top
                wobble = noise.fractal(x + frame * 3, y * 1.4 + frame * 11, 6, 2) - 0.5
                reach = 1.02 - nx * nx * 0.9
                heat = reach - rise * 1.15 + wobble * 0.9
                if heat > 0.62:
                    colour = LAMP
                elif heat > 0.32 + dither(x, y) * 0.1:
                    colour = GLOW
                elif heat > 0.14 + dither(x, y) * 0.16:
                    colour = W3
                else:
                    continue
                sheet.put(frame * w + x, y, colour)
        for k in range(3):                                   # sparks
            sheet.put(frame * w + 6 + hashed(frame, k) % 16, 2 + hashed(k, frame) % 8, GLOW)
    sheet.save("fire")


def main():
    points = {}
    for make in ROOMS:
        room = make()
        points[room.name] = room.save()
    exit_door()
    fire()
    path = ROOT / "tools" / "content" / "room_points.json"
    path.write_text(json.dumps(points, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
