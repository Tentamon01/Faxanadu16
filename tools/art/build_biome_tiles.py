"""Outdoor tilesets for the four upper biomes, each drawn from scratch with its own materials.

    python tools/art/build_biome_tiles.py

    lower_trunk   wet planks and bark of the great trunk, reeds, glowing algae, rope ladders
    branches      layered cliff rock under dry grass, wind flags, rope bridges
    high_boughs   packed ice under snow, frozen shrubs and pines, icy branches
    crown         cut marble blocks with gold trim, urns, braziers and crystals, chain ladders

Writes content/world/assets/tiles_forest_<biome>.png (128 x 192, 15 colours at most) and
content/world/tilesets/forest_<biome>.json. The tile numbers are the same as tiles_forest.png (see
build_forest_tiles.py), so the layout tool needs no change: 1-4 plants, 5-7 animated glow, 8-9 decor, 10-15 ledge,
16-21 raised bank, 22 ladder, 24-29 map-edge walls, 32-95 ground.

Needs Pillow. The output is the same on every run. All art is original.
"""
import json
import math
import random

from pixels import ASSETS, Canvas, Cells, Noise

TILESETS = ASSETS.parent / "tilesets"


def stalk(c, x, y0, y1, colour, lean=0.0):
    for y in range(y1, y0 - 1, -1):
        c.put(x + round(lean * (y1 - y) / max(1, y1 - y0)), y, colour)


class Style:
    """What a biome's ground is made of. Subclasses fill in the colours and the little drawings."""

    ink = (8, 8, 16)

    def top(self, x):
        """Rows left empty above the surface in this column (0 or 1)."""
        return 0

    def cap(self, x, d):
        """Colour of the surface layer `d` rows down, or None once the body begins."""
        return None

    def body(self, x, y, row):
        raise NotImplementedError


def paint_mass(c, ox, oy, w, h, style, sides, cap_rows=16):
    for x in range(w):
        t = style.top(x)
        for y in range(h):
            if y < t:
                continue
            colour = style.cap(x, y - t) if y < cap_rows else None
            if colour is None:
                colour = style.body(x, y % 16, min(y // 16, 3))
            c.put(ox + x, oy + y, colour)
    if sides:
        for y in range(h):
            c.put(ox, oy + y, style.ink)
            c.put(ox + w - 1, oy + y, style.ink)
        for x, y in ((0, 0), (1, 0), (0, 1), (w - 1, 0), (w - 2, 0), (w - 1, 1)):
            c.put(ox + x, oy + y, None)


def ground_strip(style):
    c = Canvas(256, 64, wrap_x=True)
    paint_mass(c, 0, 0, 256, 64, style, False, cap_rows=16)
    return c


def bank_block(style):
    c = Canvas(48, 32)
    paint_mass(c, 0, 0, 48, 32, style, True, cap_rows=16)
    return c


# ---------------------------------------------------------------- lower trunk


class Trunk(Style):
    ink = (6, 10, 14)
    W = [(20, 30, 30), (34, 50, 46), (54, 78, 64), (88, 118, 88)]
    T = [(24, 80, 96), (50, 150, 152), (150, 226, 206)]
    ALGAE, ROPE, AMBER = (70, 200, 150), (170, 136, 80), (240, 184, 92)

    def __init__(self):
        self.n = Noise(31)
        self.knots = Cells(7, 22, 11, 256, 16, 0.3)

    def top(self, x):
        return 1 if self.n.at(x / 3, 4) > 0.72 else 0

    def cap(self, x, d):
        t = self.top(x)
        if d == 0:
            return self.T[2] if (x * 5) % 7 < 4 else self.W[3]
        if d == 1:
            return self.T[1] if (x + t) % 5 else self.W[3]
        if d == 2 and self.n.at(x / 2, 9) > 0.45:
            return self.T[0]
        return None

    def body(self, x, y, row):
        furrow = self.n.at(x / 2.4, 2)
        gap, dx, dy, tone = self.knots.at(x, y)
        level = 2 if furrow > 0.55 else 1 if furrow > 0.25 else 0
        if gap < 2.5 and abs(dy) < 5:
            level = 3 if dx < 0 else 0          # a knot: lit on its left, dark on the right
        if x % 9 == 0:
            level = 0                           # plank seams
        level = max(0, level - (1 if row >= 2 else 0))
        return self.W[level]


class Cliff(Style):
    ink = (22, 10, 26)
    R = [(58, 36, 52), (98, 60, 68), (146, 90, 82), (200, 128, 96), (238, 176, 118)]
    G = [(120, 110, 56), (178, 164, 84), (220, 204, 120)]

    def __init__(self):
        self.n = Noise(32)
        rng = random.Random(4)
        self.cracks = {(rng.randrange(256), rng.randrange(0, 12)): rng.randint(3, 8) for _ in range(40)}

    def top(self, x):
        return 1 if self.n.at(x / 2, 7) > 0.66 else 0

    def cap(self, x, d):
        blade = (x * 7 + x // 3) % 5
        if d == 0:
            return self.G[2] if blade < 2 else self.G[1]
        if d == 1:
            return self.G[1] if blade < 3 else self.G[0]
        if d == 2 and blade != 0:
            return self.G[0]
        return None

    def body(self, x, y, row):
        band = (y + int(self.n.at(x / 9, 3) * 6)) // 5
        tone = [2, 1, 3, 1, 2][band % 5]
        if (y + int(self.n.at(x / 9, 3) * 6)) % 5 == 0:
            tone = max(0, tone - 2)             # the dark seam under each stratum
        for (cx, cy), length in self.cracks.items():
            if x % 256 == cx and 0 <= (y - cy) < length:
                tone = 0
        if self.n.at(x / 1.7, y / 1.7 + 11) > 0.78:
            tone = min(4, tone + 1)             # sunlit grit
        return self.R[max(0, tone - (1 if row >= 2 else 0))]


class Ice(Style):
    ink = (8, 12, 30)
    I = [(38, 64, 112), (66, 108, 162), (116, 168, 210), (176, 216, 238)]
    S = [(168, 196, 226), (222, 238, 250), (255, 255, 255)]

    def __init__(self):
        self.n = Noise(33)
        self.slabs = Cells(9, 26, 12, 256, 16, 0.3)

    def top(self, x):
        return 1 if self.n.at(x / 2.5, 5) > 0.7 else 0

    def cap(self, x, d):
        depth = 3 + int(self.n.at(x / 3, 8) * 3.2)      # drifts: the snow lies thicker in places
        if d == 0:
            return self.S[2] if (x * 3) % 7 < 5 else self.S[1]
        if d < depth - 1:
            return self.S[1] if d < 2 else self.S[0]
        if d == depth - 1:
            return self.S[0] if x % 2 else self.I[3]
        return None

    def body(self, x, y, row):
        gap, dx, dy, tone = self.slabs.at(x, y, 1.6)
        if gap < 1.3:
            return self.I[0]
        light = -dx - dy * 1.6
        level = 1 + (1 if light > 3 else 0) + (1 if light > 8 else 0) - (1 if light < -5 else 0)
        if tone > 0.85:
            level += 1                         # a pale, clear slab
        level -= 1 if row >= 2 else 0
        return self.I[max(0, min(3, level))]


class Marble(Style):
    ink = (12, 6, 24)
    M = [(38, 28, 66), (70, 54, 110), (112, 92, 156), (170, 150, 200), (222, 210, 238)]
    Y = [(110, 74, 34), (190, 140, 56), (250, 214, 110)]

    def __init__(self):
        self.n = Noise(34)

    def top(self, x):
        return 1 if self.n.at(x / 2, 2) > 0.86 else 0       # an occasional chipped corner

    def cap(self, x, d):
        if d == 0:
            return self.M[4]
        if d == 1:
            return self.Y[2]
        if d == 2:
            return self.Y[1] if x % 4 else self.Y[0]
        return None

    def body(self, x, y, row):
        course = y // 8                                  # blocks 8 high, 24 wide, laid in a running bond
        shift = 12 if course % 2 else 0
        bx = (x + shift) % 24
        if y % 8 == 7:
            return self.M[0]
        if bx == 23:
            return self.M[0]
        if y % 8 == 0:
            return self.M[3] if row < 2 else self.M[2]
        if bx == 0:
            return self.M[2]
        index = ((x + shift) // 24) * 3 + course * 5 + (row * 2)
        tone = 1 + (index % 3 == 0)
        if y % 16 == 11 and 8 < bx < 15:
            return self.Y[1]                             # a gold rivet in the middle of some blocks
        if self.n.at(x / 3, y / 3 + course * 5) > 0.74:
            tone -= 1                                    # veins in the stone
        return self.M[max(1, min(2, tone + 1))] if tone >= 1 else self.M[1]


# ------------------------------------------------------------------ the small pieces


def tile(draw):
    c = Canvas(16, 16)
    draw(c)
    return c


class Pieces:
    """Plants, ledges, ladders and walls of one biome, each a 16 x 16 picture."""

    def __init__(self, style):
        self.style = style

    def plants(self):
        raise NotImplementedError

    def ledge(self):
        """left end, four middles, right end"""
        raise NotImplementedError

    def ladder(self):
        raise NotImplementedError


def build_trunk_pieces(s):
    W, T, A, R, AM, INK = s.W, s.T, s.ALGAE, s.ROPE, s.AMBER, s.ink

    def reeds(heights, heads):
        def draw(c):
            for i, h in enumerate(heights):
                x = 2 + i * 4
                stalk(c, x, 15 - h, 15, W[3], lean=(-1 if i % 2 else 1))
                stalk(c, x + 1, 15 - h + 2, 15, W[2])
                if heads:
                    c.rect(x - 1 + (1 if i % 2 else 0), 15 - h - 2, 2, 4, R)
                    c.put(x + (1 if i % 2 else 0), 15 - h - 3, W[0])
        return tile(draw)

    def pads(c):
        for cx, cy, r in ((5, 13, 4), (11, 14, 3)):
            c.ellipse(cx, cy, r, 1.6, A)
            c.ellipse(cx, cy - 0.3, r - 1, 1, W[3])
            c.put(cx + 1, cy, INK)
        c.rect(8, 9, 1, 4, W[2])
        c.disc(8.5, 8.5, 2, (240, 240, 230))
        c.put(8, 8, AM)

    def fern(c):
        for sx, lean in ((7, -1), (8, 1)):
            for k in range(3):
                for step in range(6):
                    c.put(sx + lean * (step + 1), 14 - k * 2 - step // 2 + (0 if lean > 0 else 0), W[3] if step < 4 else W[2])
            stalk(c, sx, 6, 15, W[2])

    def glow(frame):
        def draw(c):
            for cx, cy in ((4, 12), (9, 10), (13, 13)):
                c.rect(cx, cy, 1, 15 - cy, W[2])
                r = (1.6, 2.2, 1.9)[(frame + cx) % 3]
                c.disc(cx + 0.5, cy - 0.5, r + 0.6, A if frame != 1 else (190, 255, 200))
                c.put(cx, cy - 1, (230, 255, 230))
        return tile(draw)

    def lamp(c):
        c.rect(7, 4, 2, 12, W[1])
        c.rect(5, 4, 6, 1, W[3])
        c.rect(5, 5, 6, 5, AM)
        c.rect(6, 6, 4, 3, (255, 232, 160))
        c.outline(INK)
        c.rect(4, 3, 8, 1, W[2])

    def puddle(c):
        c.ellipse(8, 14.5, 7, 1.5, T[1])
        c.ellipse(8, 14.2, 5, 0.9, T[2])
        c.put(3, 13, INK)

    plants = {1: reeds((5, 8, 6), False), 2: reeds((9, 12, 10, 7), True), 3: tile(pads), 4: tile(fern),
              5: glow(0), 6: glow(1), 7: glow(2), 8: tile(lamp), 9: tile(puddle)}

    def plank_strip():
        c = Canvas(64, 16, wrap_x=True)
        for x in range(64):
            for y in range(0, 7):
                seam = x % 16 == 15
                colour = INK if y == 6 else W[3] if y == 0 else W[1] if seam else W[2] if y < 3 else W[1]
                c.put(x, y, colour)
        for x in (4, 12, 20, 28, 36, 44, 52, 60):
            c.put(x, 3, W[0])
        for x in range(0, 64, 16):                     # rope lashings
            c.rect(x + 6, 0, 2, 7, R)
            c.put(x + 6, 6, INK)
        return c

    def strip_tile(strip, i):
        c = Canvas(16, 16)
        for y in range(16):
            for x in range(16):
                p = strip.get(i * 16 + x, y)
                if p:
                    c.put(x, y, p)
        return c

    strip = plank_strip()
    left = strip_tile(strip, 0)
    right = strip_tile(strip, 3)
    for y in range(7):
        left.put(0, y, INK)
        right.put(15, y, INK)
    for y in range(7, 11):                              # rope tails hanging from the ends
        left.put(2, y, R)
        right.put(13, y, R)
    ledge = [left] + [strip_tile(strip, i) for i in range(4)] + [right]

    def ladder(c):
        for rail in (3, 12):
            stalk(c, rail, 0, 15, R)
            stalk(c, rail + 1, 0, 15, W[1])
        for y in (1, 9):
            c.rect(2, y, 12, 2, W[3])
            c.rect(2, y + 2, 12, 1, INK)
        for y in (5, 13):
            c.put(3, y, R)
            c.put(12, y, R)
    return plants, ledge, tile(ladder)


def build_cliff_pieces(s):
    R, G, INK = s.R, s.G, s.ink
    WOOD = [(110, 70, 50), (160, 104, 66)]
    ROPE, RED = (214, 180, 130), (200, 60, 70)

    def grass(heights):
        def draw(c):
            for i, h in enumerate(heights):
                x = 1 + i * 3
                stalk(c, x, 15 - h, 15, G[1], lean=2)
                stalk(c, x + 1, 15 - h + 2, 15, G[0], lean=1)
                c.put(x + 2, 15 - h, G[2])
        return tile(draw)

    def flowers(c):
        for x, h in ((3, 6), (8, 9), (12, 5)):
            stalk(c, x, 15 - h, 15, G[0])
            c.rect(x - 1, 14 - h, 3, 2, RED)
            c.put(x, 14 - h, (250, 200, 140))
        for x in (5, 10):
            stalk(c, x, 11, 15, G[1])

    def bush(c):
        c.ellipse(8, 11, 6, 4, G[0])
        c.ellipse(7, 10, 4, 3, G[1])
        c.ellipse(6, 9, 2, 1.5, G[2])
        c.outline(INK, only_below=True)
        stalk(c, 8, 13, 15, R[1])

    def flag(frame):
        def draw(c):
            stalk(c, 3, 1, 15, WOOD[1])
            c.put(3, 0, ROPE)
            wave = (0, 1, 0)[frame]
            for x in range(4, 14):
                y0 = 2 + round(math.sin(x * 0.7 + frame * 2.1) * 1.4) + wave
                for y in range(y0, y0 + 5 - (x - 4) // 3):
                    c.put(x, y, RED if (x + frame) % 5 else (150, 30, 50))
            c.put(5, 3 + wave, (250, 200, 140))
        return tile(draw)

    def cairn(c):
        for cx, cy, rx, ry in ((8, 13, 6, 2.5), (8, 10, 4, 2), (8, 7.5, 2.4, 1.6)):
            c.ellipse(cx, cy, rx, ry, R[2])
            c.ellipse(cx - 1, cy - 0.5, rx - 1.5, ry - 0.8, R[3])
        c.outline(INK, only_below=True)

    def mound(c):
        for x in range(1, 15):
            top = 15 - int(5 * math.sin((x - 1) / 13 * math.pi))
            for y in range(top, 16):
                c.put(x, y, R[3] if y == top else R[2] if x < 8 else R[1])
            c.put(x, top - 1, INK)

    plants = {1: grass((5, 7, 4, 6, 5)), 2: grass((10, 8, 11, 9, 7)), 3: tile(flowers), 4: tile(bush),
              5: flag(0), 6: flag(1), 7: flag(2), 8: tile(cairn), 9: tile(mound)}

    def bridge_strip():
        c = Canvas(64, 16, wrap_x=True)
        for x in range(64):
            for y in range(0, 4):
                c.put(x, y, INK if x % 8 == 7 else WOOD[1] if y == 0 else WOOD[0])
            c.put(x, 4, INK)
            sag = 7 + round(math.sin(x / 64 * math.tau * 2) * 1.0)
            c.put(x, sag, ROPE)
            c.put(x, sag + 1, WOOD[0])
        for x in range(4, 64, 16):
            stalk(c, x, 5, 7, ROPE)
        return c

    strip = bridge_strip()

    def cut(i):
        c = Canvas(16, 16)
        for y in range(16):
            for x in range(16):
                p = strip.get(i * 16 + x, y)
                if p:
                    c.put(x, y, p)
        return c

    left, right = cut(0), cut(3)
    for y in range(0, 12):                              # a post at each end, rope looped over it
        left.put(1, y, WOOD[1])
        left.put(2, y, WOOD[0])
        right.put(13, y, WOOD[1])
        right.put(14, y, WOOD[0])
    ledge = [left] + [cut(i) for i in range(4)] + [right]

    def ladder(c):
        for rail in (3, 12):
            stalk(c, rail, 0, 15, ROPE)
            stalk(c, rail + 1, 0, 15, WOOD[0])
        for y in (0, 5, 10):
            c.rect(3, y, 10, 2, WOOD[1])
            c.rect(3, y + 2, 10, 1, INK)
    return plants, ledge, tile(ladder)


def build_ice_pieces(s):
    I, S, INK = s.I, s.S, s.ink
    BARK = [(50, 44, 70), (94, 82, 110)]
    PINE = [(20, 56, 66), (44, 104, 96)]
    AURORA = (130, 255, 200)

    def tuft(c):
        c.ellipse(8, 13.5, 6, 2.5, S[1])
        c.ellipse(7, 13, 4, 1.6, S[2])
        for x in (4, 9, 12):
            stalk(c, x, 9 + x % 3, 13, BARK[1])
        c.outline(INK, only_below=True)

    def spikes(c):
        for i, h in enumerate((4, 8, 5, 10, 6)):
            x = 2 + i * 3
            stalk(c, x, 15 - h, 15, I[2])
            c.put(x, 15 - h, S[2])
            c.put(x + 1, 15 - h + 2, I[1])

    def berries(c):
        c.ellipse(8, 11, 6, 3.5, PINE[0])
        for x, y in ((4, 10), (7, 8), (10, 11), (12, 9)):
            c.disc(x + 0.5, y + 0.5, 1.1, (170, 120, 230))
        c.ellipse(7, 8.5, 3.5, 1.5, S[1])
        c.outline(INK, only_below=True)
        stalk(c, 8, 13, 15, BARK[1])

    def pine(c):
        stalk(c, 8, 12, 15, BARK[0])
        for top, half in ((2, 3), (5, 5), (8, 7)):
            c.polygon([(8, top), (8 - half, top + 5), (8 + half + 1, top + 5)], PINE[1] if top > 2 else PINE[1])
            c.polygon([(8, top), (8 - half, top + 5), (8, top + 5)], PINE[0])
            for x in range(8 - half, 9 + half):
                c.put(x, top + 4, S[1])
        c.outline(INK)

    def crystal(frame):
        def draw(c):
            for x, h in ((4, 6), (8, 10), (12, 7)):
                for y in range(15 - h, 16):
                    w = max(1, (y - (15 - h)) // 3 + 1)
                    for dx in range(-w // 2, w - w // 2):
                        c.put(x + dx, y, I[3] if dx <= 0 else I[2])
                c.put(x, 15 - h, S[2])
            glint_x, glint_y = ((8, 6), (4, 10), (12, 11))[frame]
            c.put(glint_x, glint_y, AURORA)
            c.put(glint_x - 1, glint_y, S[2] if frame != 1 else I[3])
            c.put(glint_x + 1, glint_y, S[2])
            c.put(glint_x, glint_y - 1, S[2])
            c.put(glint_x, glint_y + 1, S[2])
            c.outline(INK, only_below=True)
        return tile(draw)

    def rock(c):
        c.ellipse(8, 12, 6, 4, BARK[1])
        c.ellipse(7, 11, 4, 3, I[1])
        c.ellipse(8, 8.5, 5, 2, S[1])
        c.ellipse(7, 8, 3, 1, S[2])
        c.outline(INK, only_below=True)

    def drift(c):
        for x in range(1, 15):
            top = 15 - int(4 * math.sin((x - 1) / 13 * math.pi))
            for y in range(top, 16):
                c.put(x, y, S[2] if y == top else S[1] if x > 5 else S[0])

    plants = {1: tile(tuft), 2: tile(spikes), 3: tile(berries), 4: tile(pine), 5: crystal(0), 6: crystal(1),
              7: crystal(2), 8: tile(rock), 9: tile(drift)}

    def branch_strip():
        c = Canvas(64, 16, wrap_x=True)
        for x in range(64):
            wob = round(math.sin(x / 64 * math.tau * 2) * 0.8)
            for y in range(2 + wob, 7 + wob):
                c.put(x, y, BARK[1] if y < 4 + wob else BARK[0])
            c.put(x, 7 + wob, INK)
            c.put(x, 1 + wob, S[2] if x % 5 else S[1])
            c.put(x, 2 + wob, S[1])
            if x % 11 < 4:
                c.put(x, 3 + wob, S[0])
        for x in (5, 21, 37, 50):
            for k in range(3):
                c.put(x + k // 2, 8 + k, I[3])
        return c

    strip = branch_strip()

    def cut(i):
        c = Canvas(16, 16)
        for y in range(16):
            for x in range(16):
                p = strip.get(i * 16 + x, y)
                if p:
                    c.put(x, y, p)
        return c

    left, right = cut(0), cut(3)
    for y in range(2, 9):
        left.put(0, y, INK)
        right.put(15, y, INK)
    ledge = [left] + [cut(i) for i in range(4)] + [right]

    def ladder(c):
        for rail in (3, 12):
            stalk(c, rail, 0, 15, I[3])
            stalk(c, rail + 1, 0, 15, I[1])
        for y in (1, 8):
            c.rect(3, y, 10, 2, S[1])
            c.rect(3, y + 2, 10, 1, I[0])
        for y in (5, 12):
            c.put(3, y, S[2])
            c.put(12, y, S[2])
    return plants, ledge, tile(ladder)


def build_marble_pieces(s):
    M, Y, INK = s.M, s.Y, s.ink
    V = [(150, 80, 210), (236, 170, 255)]
    FLAME = [(255, 140, 60), (255, 220, 120), (255, 250, 220)]
    BANNER = (170, 40, 80)

    def blades(heights):
        def draw(c):
            for i, h in enumerate(heights):
                x = 2 + i * 3
                stalk(c, x, 15 - h, 15, Y[1], lean=1)
                c.put(x + 1, 15 - h, Y[2])
        return tile(draw)

    def violets(c):
        for x, h in ((3, 6), (8, 9), (12, 5)):
            stalk(c, x, 15 - h, 15, M[2])
            c.rect(x - 1, 14 - h, 3, 2, V[0])
            c.put(x, 14 - h, V[1])

    def urn(c):
        c.ellipse(8, 11, 4.5, 4.5, M[2])
        c.ellipse(7, 10, 2.5, 2.5, M[3])
        c.rect(5, 6, 6, 2, M[2])
        c.rect(6, 14, 4, 2, M[1])
        c.rect(4, 10, 8, 1, Y[1])
        c.outline(INK)

    def stub(c):
        c.rect(4, 6, 8, 10, M[2])
        c.rect(4, 6, 2, 10, M[3])
        c.rect(10, 6, 2, 10, M[1])
        c.rect(3, 4, 10, 2, M[3])
        c.polygon([(3, 4), (7, 2), (9, 3), (13, 4)], M[4])
        c.rect(4, 11, 8, 1, Y[1])
        c.outline(INK)

    def brazier(frame):
        def draw(c):
            c.polygon([(3, 8), (13, 8), (11, 11), (5, 11)], Y[1])
            c.rect(7, 11, 2, 4, M[2])
            c.rect(4, 15, 8, 1, M[1])
            c.rect(3, 8, 10, 1, Y[2])
            rise = (5, 7, 6)[frame]
            sway = (0, 1, -1)[frame]
            c.polygon([(5, 8), (11, 8), (8 + sway, 8 - rise)], FLAME[0])
            c.polygon([(6, 8), (10, 8), (8 + sway, 8 - rise + 2)], FLAME[1])
            c.polygon([(7, 8), (9, 8), (8 + sway, 8 - rise + 4)], FLAME[2])
            c.outline(INK, only_below=True)
        return tile(draw)

    def crystals(c):
        for x, h, col in ((4, 8, V[0]), (8, 12, V[1]), (12, 7, V[0])):
            c.polygon([(x - 2, 15), (x - 1, 15 - h + 3), (x, 15 - h), (x + 1, 15 - h + 3), (x + 2, 15)], col)
            c.line((x - 1, 15 - h + 4), (x - 1, 14), (250, 230, 255))
        c.outline(INK, only_below=True)

    def rubble(c):
        for cx, cy, rx, ry, col in ((5, 13, 4, 2.4, M[2]), (11, 13, 4, 2.6, M[1]), (8, 10, 3, 2, M[3])):
            c.ellipse(cx, cy, rx, ry, col)
        c.rect(7, 9, 2, 1, Y[1])
        c.outline(INK, only_below=True)

    plants = {1: blades((5, 7, 4, 6, 5)), 2: blades((9, 12, 8, 11, 7)), 3: tile(violets), 4: tile(urn),
              5: brazier(0), 6: brazier(1), 7: brazier(2), 8: tile(crystals), 9: tile(rubble)}

    def beam_strip():
        c = Canvas(64, 16, wrap_x=True)
        for x in range(64):
            c.put(x, 0, M[4])
            c.put(x, 1, M[3])
            for y in range(2, 6):
                c.put(x, y, M[2] if y < 4 else M[1])
            c.put(x, 6, INK)
            if x % 16 == 8:
                c.put(x, 3, Y[2])
                c.put(x, 4, Y[1])
        return c

    strip = beam_strip()

    def cut(i):
        c = Canvas(16, 16)
        for y in range(16):
            for x in range(16):
                p = strip.get(i * 16 + x, y)
                if p:
                    c.put(x, y, p)
        return c

    left, right = cut(0), cut(3)
    for y in range(0, 7):
        left.put(0, y, INK)
        left.put(1, y, Y[2] if 0 < y < 6 else left.get(1, y))
        right.put(15, y, INK)
        right.put(14, y, Y[2] if 0 < y < 6 else right.get(14, y))
    ledge = [left] + [cut(i) for i in range(4)] + [right]

    def ladder(c):
        for rail in (3, 12):
            for y in range(0, 16, 2):
                c.put(rail, y, Y[2])
                c.put(rail + 1, y + 1, Y[1])
        for y in (1, 8):
            c.rect(3, y, 10, 2, Y[1])
            c.rect(3, y, 10, 1, Y[2])
            c.rect(3, y + 2, 10, 1, INK)
    return plants, ledge, tile(ladder)


def walls(style, left_edge):
    """Tiles 24-29: the wall at a map's end, two kinds of body and a foot."""
    out = []
    for row in range(2):
        c = Canvas(16, 16)
        for y in range(16):
            for x in range(16):
                c.put(x, y, style.body(x + (0 if left_edge else 5), y + row * 16, 1))
        inner = 15 if left_edge else 0
        for y in range(16):
            c.put(inner, y, style.ink)
            c.put(inner - 1 if left_edge else 1, y, getattr(style, "edge", style.body(3, y, 0)))
        out.append(c)
    base = out[1]
    foot = Canvas(16, 16)
    foot.paste(base, 0, 0)
    for y in range(12, 16):
        for x in range(16):
            foot.put(x, y, style.body(x, y + 8, 3))
    return out[0], out[1], foot


BIOMES = {
    "lower_trunk": (Trunk, build_trunk_pieces),
    "branches": (Cliff, build_cliff_pieces),
    "high_boughs": (Ice, build_ice_pieces),
    "crown": (Marble, build_marble_pieces),
}


def build(name):
    cls, pieces = BIOMES[name]
    style = cls()
    plants, ledge, ladder = pieces(style)
    sheet = Canvas(128, 192)

    def place(tile_id, picture, sx=0, sy=0):
        for y in range(16):
            for x in range(16):
                p = picture.get(sx + x, sy + y)
                if p:
                    sheet.put(tile_id % 8 * 16 + x, tile_id // 8 * 16 + y, p)

    for tile_id, picture in plants.items():
        place(tile_id, picture)
    for i, picture in enumerate(ledge):
        place(10 + i, picture)
    bank = bank_block(style)
    for row in range(2):
        for column in range(3):
            place(16 + row * 3 + column, bank, column * 16, row * 16)
    place(22, ladder)
    west_a, west_b, west_foot = walls(style, True)
    east_a, east_b, east_foot = walls(style, False)
    place(24, west_a), place(25, west_b), place(26, east_a), place(27, east_b)
    place(28, west_foot), place(29, east_foot)
    strip = ground_strip(style)
    for row in range(4):
        for column in range(16):
            place(32 + row * 16 + column, strip, column * 16, row * 16)
    sheet.save(f"tiles_forest_{name}")
    TILESETS.mkdir(parents=True, exist_ok=True)
    data = {"schema": "faxanadu.tileset", "version": 1, "image": f"../assets/tiles_forest_{name}.png", "tile_size": 16,
            "animations": [{"tile": 5, "frames": [5, 6, 7, 6], "ticks_per_frame": 18}]}
    (TILESETS / f"forest_{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    for biome in BIOMES:
        build(biome)
