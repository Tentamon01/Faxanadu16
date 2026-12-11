"""The caves under the four upper biomes, drawn with the methods of the root caves (build_caves.py).

    python tools/art/build_biome_caves.py [biome ...]

Each biome keeps the tile numbers of tiles_caves.png (so the layout tool places them the same way) but has its
own material, things growing on it and two backdrops of its own:

    lower_trunk   rotten heartwood in tall grain-split chunks under green slime; slime strands and glowing bulbs;
                  far: wet galleries of grain and falling water; near: an old timber mine with lanterns
    branches      bark strata in flat plates under yellow lichen; amber sap; far: flat strata of bark;
                  near: the ribs of a hollow branch arching overhead, sap dripping and beetle grubs glowing
    high_boughs   frozen rock with ice veins under a cap of snow; icicles and ice crystals; far: faceted ice;
                  near: columns of clear ice and curtains of icicles
    crown         a buried crypt of cut stone with a gold-lined marble floor; chains and urns; far: a vast wall
                  of blocks with dim arches; near: a colonnade of arches with alcoves, urns and hanging chains

Writes content/world/assets/tiles_caves_<biome>.png, cave_back_<biome>.png, cave_mid_<biome>.png (15 colours at
most each) and content/world/tilesets/caves_<biome>.json. The torch is shared.

Needs Pillow. The output is the same on every run. All art is original.
"""
import json
import math
import random
import sys

import build_caves as bc
from pixels import ASSETS, Canvas, Cells, Noise, dither, pick

TILESETS = ASSETS.parent / "tilesets"


class Saving:
    """Makes build_caves write <name>_<biome>.png instead of the roots pictures."""

    def __init__(self, biome):
        self.biome = biome
        self.original = Canvas.save

    def __enter__(self):
        biome, original = self.biome, self.original

        def save(canvas, name, limit=15, folder=ASSETS):
            original(canvas, f"{name}_{biome}", limit, folder)

        Canvas.save = save

    def __exit__(self, *_):
        Canvas.save = self.original


# ------------------------------------------------------------------------------------------ tile pieces


def make_rock(cell=(13, 11), squash=1.25, grain=None, veins=0, seed=5):
    def rock_block():
        p = Canvas(128, 64, wrap_x=True, wrap_y=True)
        cells = Cells(seed, cell[0], cell[1], width=128, height=64)
        noise = Noise(seed + 1)
        for y in range(64):
            for x in range(128):
                gap, dx, dy, tone = cells.at(x, y, squash=squash)
                lit = (-dx * 0.7 - dy * 1.1) / 8
                g = noise.fractal(x, y, 4, 2, 128, 64) - 0.5
                value = 0.30 + (tone - 0.5) * 0.35 + lit * 0.5 + g * 0.45
                if grain == "vertical" and (x + int(1.5 * math.sin(y / 5 + x))) % 4 == 0:
                    value -= 0.22
                if grain == "horizontal" and (y + int(math.sin(x / 7) * 1.2)) % 3 == 0:
                    value -= 0.18
                if gap < 1.3:
                    colour = bc.INK if gap < 0.7 else bc.ROCK[0]
                else:
                    colour = pick(bc.ROCK[:3], value, x, y, 0.5)
                p.put(x, y, colour)
        rng = random.Random(seed + 2)
        for _ in range(veins):                     # ice veins: thin bright cracks running down
            x, y = rng.randrange(128), rng.randrange(64)
            for _ in range(rng.randint(6, 16)):
                p.put(x, y, bc.CRYSTAL[0])
                p.put(x + 1, y, bc.ROCK[0])
                x += rng.choice((-1, 0, 0, 1))
                y += 1
        return p
    return rock_block


def masonry_rock():
    """Cut blocks in a running bond, each lit from the upper left, with chipped corners."""
    p = Canvas(128, 64, wrap_x=True, wrap_y=True)
    rng = random.Random(9)
    noise = Noise(10)
    tones = {}
    for y in range(64):
        course = y // 8
        shift = 8 if course % 2 else 0
        for x in range(128):
            bx, by = (x + shift) % 16, y % 8
            key = (((x + shift) // 16) % 8, course)
            tones.setdefault(key, rng.uniform(-0.15, 0.15))
            if by == 7 or bx == 15:
                p.put(x, y, bc.INK if by == 7 else bc.ROCK[0])
                continue
            value = 0.42 + tones[key] + (noise.fractal(x, y, 4, 2, 128, 64) - 0.5) * 0.3
            if by == 0 or bx == 0:
                value += 0.25
            elif by == 6 or bx == 14:
                value -= 0.2
            if min(bx, 14 - bx) + min(by, 6 - by) == 0 and (x * 7 + y * 3) % 5 < 2:
                value -= 0.4
            p.put(x, y, pick(bc.ROCK[:3], value, x, y, 0.5))
    return p


def topping(kind):
    """What lies on top of a floor: drawn over the roots cave floor after build_caves made it."""
    def apply(p, slab):
        noise = Noise(15 if slab else 16)
        for x in range(128):
            n = noise.fractal(x, 3, 12, 3, 128)
            if kind == "snow":
                depth = 2 + int(n * 4)
                for y in range(depth):
                    p.put(x, y, bc.MOSS[1] if y < depth - 1 else bc.MOSS[0])
                if (x * 5) % 11 == 0:
                    for k in range(1, 4):
                        p.put(x, depth + k - 1, bc.CRYSTAL[1] if k < 3 else bc.CRYSTAL[0])
            elif kind == "slime":
                depth = 1 + int(n * 4)
                for y in range(depth):
                    p.put(x, y, bc.MOSS[1] if y == 0 or (x + y) % 3 == 0 else bc.MOSS[0])
                if (x * 7) % 13 == 0:
                    length = 2 + x % 4
                    for k in range(length):
                        p.put(x, depth + k, bc.MOSS[0])
                    p.put(x, depth + length, bc.CRYSTAL[1])
            elif kind == "lichen":
                if n > 0.45:
                    for y in range(1 + int((n - 0.45) * 10)):
                        p.put(x, y, bc.MOSS[1] if (x + y) % 2 else bc.MOSS[0])
                if (x * 3) % 17 == 0:
                    p.put(x, 1, bc.CRYSTAL[0])
            elif kind == "marble":
                p.put(x, 0, bc.ROCK[4])
                p.put(x, 1, bc.ROCK[3])
                p.put(x, 2, bc.CRYSTAL[1] if x % 8 else bc.CRYSTAL[0])
                p.put(x, 3, bc.CRYSTAL[0])
                p.put(x, 4, bc.INK)
    return apply


def make_floor(kind):
    original = bc.floor_strip

    def floor_strip(slab):
        p = original(slab)
        topping(kind)(p, slab)
        return p
    return floor_strip


def slime_strands(variant):
    p = Canvas(16, 16)
    for x, length in ((3, 9), (8, 14), (12, 6)) if variant == 0 else ((5, 12), (11, 8)):
        for y in range(length):
            p.put(x, y, bc.MOSS[1] if y < 2 else bc.MOSS[0])
            if y < length // 3:
                p.put(x + 1, y, bc.MOSS[0])
        p.put(x, length, bc.CRYSTAL[1])
        p.put(x, length + 1, bc.CRYSTAL[0])
    return p


def icicles(variant):
    p = Canvas(16, 16)
    for x, length, half in ((3, 10, 1.5), (8, 15, 2.5), (13, 7, 1.5)) if variant == 0 else ((5, 13, 2), (11, 9, 2)):
        for y in range(length):
            w = half * (1 - y / length)
            for dx in range(-round(w), round(w) + 1):
                p.put(x + dx, y, bc.CRYSTAL[1] if dx < 0 else bc.CRYSTAL[0] if dx == 0 else bc.ROCK[3])
        p.put(x, length, bc.CRYSTAL[1])
    return p


def chains(variant):
    p = Canvas(16, 16)
    for x, length in ((4, 16), (11, 10)) if variant == 0 else ((8, 13),):
        for y in range(length):
            if y % 4 < 3:
                if (y // 4) % 2:
                    p.put(x, y, bc.ROCK[4] if y % 4 == 0 else bc.ROCK[2])
                else:
                    p.put(x - 1, y, bc.ROCK[4])
                    p.put(x + 1, y, bc.ROCK[2])
        if length < 16:                              # a ring at the end
            for dx, dy in ((-1, 0), (1, 0), (0, 1), (-1, 1), (1, 1), (0, 2)):
                p.put(x + dx, length + dy, bc.CRYSTAL[1] if dx < 0 else bc.CRYSTAL[0])
    p.outline(bc.INK)
    return p


def snow_pile():
    p = Canvas(16, 16)
    for x in range(1, 15):
        top = 15 - int(round(4.5 * math.sin((x - 1) / 13 * math.pi)))
        for y in range(top, 16):
            p.put(x, y, bc.MOSS[1] if y == top else bc.MOSS[0] if y < top + 2 else bc.ROCK[3])
    p.outline(bc.INK)
    return p


def urn():
    p = Canvas(16, 16)
    for y in range(4, 16):
        half = {4: 2.5, 5: 1.5}.get(y, 4.6 - abs(y - 10) * 0.42 if y < 15 else 3)
        for x in range(16):
            if abs(x - 7.5) <= half:
                p.put(x, y, bc.ROCK[4] if x < 7.5 - half * 0.4 else bc.ROCK[3] if x < 7.5 + half * 0.4 else bc.ROCK[2])
    for x in range(3, 13):
        if p.get(x, 9):
            p.put(x, 9, bc.CRYSTAL[1] if x % 2 else bc.CRYSTAL[0])
    p.outline(bc.INK)
    return p


def sap_lump():
    p = Canvas(16, 16)
    p.ellipse(8, 13, 6, 3, bc.FUNGUS[0])
    p.ellipse(6.5, 12, 2.5, 1.2, bc.FUNGUS[1])
    p.outline(bc.INK)
    return p


# ------------------------------------------------------------------------------------------ backdrops


def far_mass(name, ramp, glow, stretch=(4, 1), seed=61, facets=False, sprinkle=14):
    """The far cavern of build_caves.backdrop_far, with its own stone and its own stretch."""
    w, h = 512, 288
    p = Canvas(w, h, wrap_x=True, wrap_y=True)
    noise, warp = Noise(seed), Noise(seed + 1)
    sx, sy = stretch
    cells = Cells(seed + 2, 34, 30, width=w, height=h) if facets else None

    def mass(x, y):
        x = x + (warp.fractal(x, y, 32, 3, w, h) - 0.5) * 26
        return noise.fractal(x * sx, y * sy, 128, 4, w * sx, h * sy)

    for y in range(h):
        for x in range(w):
            m = mass(x, y)
            if m > 0.54:
                if facets:                            # flat lit faces of ice, sharp edges between them
                    gap, dx, dy, tone = cells.at(x, y)
                    value = 0.5 + (tone - 0.5) * 0.7 + (-dx - dy) / 70
                    colour = ramp[0] if gap < 1.0 else pick(ramp[1:], value, x, y)
                else:
                    side = (m - mass(x + 3, y)) * 9
                    strata = (warp.fractal(x, y * 6, 64, 2, w, h * 6) - 0.5) * 0.6
                    colour = pick(ramp[1:], 0.62 + side + strata, x, y)
                if m < 0.553:
                    colour = ramp[4] if mass(x - 3, y) < m else ramp[0]
            else:
                depth = noise.fractal(x + 200, y + 90, 64, 4, w, h)
                colour = pick(ramp[:3], (depth - 0.3) * 1.5, x, y)
            p.put(x, y, colour)
    rng = random.Random(seed + 3)
    placed = 0
    while placed < sprinkle:
        x, y = rng.randrange(w), rng.randrange(h)
        if mass(x, y) < 0.58 or mass(x + 8, y) < 0.57:
            continue
        placed += 1
        inks = {"a": glow[0], "b": glow[1], "k": ramp[0]}
        for dy, row in enumerate(rng.choice(bc.FAR_CRYSTALS)):
            for dx, key in enumerate(row):
                if key in inks:
                    p.put(x - 5 + dx, y - 8 + dy, inks[key])
    return p


def falls(p, ramp_water, count, seed, h=288):
    """Thin threads of falling water over the far rock, broken into dashes as they fall."""
    rng = random.Random(seed)
    for _ in range(count):
        x, top, length = rng.randrange(p.w), rng.randrange(h), rng.randint(60, 200)
        for y in range(top, top + length):
            if (y * 3 + x) % 11 < 8:
                p.put(x, y, ramp_water[1] if (y // 3) % 3 else ramp_water[0])
                p.put(x + 1, y, ramp_water[0])
    return p


def lower_trunk_mid():
    """An old timber mine dug through the heartwood: posts, beams, braces, lanterns and ropes."""
    wood = [(26, 22, 22), (44, 36, 30), (66, 52, 40), (94, 74, 52), (130, 104, 70)]
    ink = (8, 10, 12)
    lamp = [(150, 90, 40), (230, 170, 80), (255, 236, 170)]
    rope = (70, 80, 60)
    slime = [(30, 80, 64), (70, 150, 110)]
    w, h = 512, 320
    p = Canvas(w, h, wrap_x=True, wrap_y=True)
    rng = random.Random(81)
    grain = Noise(82)

    def timber(x0, y0, x1, y1, half):
        """A squared timber between two points, lit on its upper left face."""
        length = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        for s in range(int(length) + 1):
            cx, cy = x0 + ux * s, y0 + uy * s
            for k in range(-half - 1, half + 2):
                x, y = cx - uy * k, cy + ux * k
                if abs(k) > half:
                    p.put(x, y, ink)
                    continue
                g = grain.fractal(s * 0.6, k * 3, 10, 2) - 0.5
                tone = 3 if k < -half // 2 else 2 if k < half // 2 else 1
                if g > 0.15:
                    tone -= 1
                if k == -half:
                    tone = 4
                p.put(x, y, wood[max(0, tone)])

    posts = [40, 168, 300, 430]
    for x in posts:
        timber(x, 0, x + rng.randint(-4, 4), h, 6)
    for y in (70, 230):                               # beams across, with braces at the posts
        for a, b in zip(posts, posts[1:] + [posts[0] + w]):
            timber(a, y, b, y + rng.randint(-3, 3), 4)
            timber(a + 6, y + 30, a + 30, y + 4, 2)
            timber(b - 6, y + 30, b - 30, y + 4, 2)
    for x, y in ((104, 74), (366, 74), (234, 234), (480, 234)):       # lanterns hanging from the beams
        for yy in range(y + 4, y + 18):
            p.put(x, yy, rope)
        p.rect(x - 3, y + 18, 7, 2, wood[1])
        p.rect(x - 2, y + 20, 5, 6, lamp[1])
        p.rect(x - 1, y + 21, 2, 3, lamp[2])
        p.rect(x - 3, y + 26, 7, 2, wood[1])
        p.put(x - 3, y + 21, lamp[0])
        p.put(x + 3, y + 21, lamp[0])
    for _ in range(40):                               # slime running down the posts
        x = rng.choice(posts) + rng.randint(-5, 5)
        y = rng.randrange(h)
        for k in range(rng.randint(3, 14)):
            p.put(x, y + k, slime[1] if k == 0 else slime[0])
    for a, b in zip(posts, posts[1:]):                # sagging ropes
        for x in range(a, b):
            t = (x - a) / (b - a)
            p.put(x, 140 + 14 * math.sin(t * math.pi), rope)
    return p


def branches_mid():
    """Ribs of the hollow branch arching overhead, amber sap welling from the cracks, glowing grubs."""
    bark = [(36, 18, 28), (58, 30, 38), (86, 46, 48), (122, 70, 60), (164, 102, 76)]
    ink = (14, 6, 14)
    sap = [(150, 80, 20), (226, 150, 50), (255, 220, 130)]
    grub = (200, 230, 120)
    w, h = 512, 320
    p = Canvas(w, h, wrap_x=True, wrap_y=True)
    rng = random.Random(91)
    grain = Noise(92)
    for cx, top, half_w, thick in ((128, 30, 150, 13), (384, 180, 140, 11), (0, 200, 110, 9), (256, 100, 90, 7)):
        for x in range(cx - half_w - thick, cx + half_w + thick + 1):
            u = (x - cx) / half_w
            if abs(u) > 1.05:
                continue
            arc = top + (1 - math.sqrt(max(0.0, 1 - min(1.0, u * u)))) * 160
            for k in range(-thick - 1, thick + 2):
                y = arc + k
                if abs(k) > thick:
                    p.put(x, y, ink)
                    continue
                g = grain.fractal(x * 0.4, k * 4 + cx, 10, 2) - 0.5
                tone = 3 if k < -thick // 2 else 2 if k < thick // 3 else 1
                if g > 0.12:
                    tone -= 1
                if k == -thick:
                    tone = 4
                p.put(x, y, bark[max(0, tone)])
            if rng.random() < 0.03:                   # sap welling out and hanging in a drop
                y = arc + thick + 1
                length = rng.randint(3, 12)
                for k in range(length):
                    p.put(x, y + k, sap[1] if k < length - 2 else sap[0])
                p.disc(x, y + length + 1, 1.6, sap[1])
                p.put(x - 1, y + length, sap[2])
    for _ in range(26):                               # grubs glowing in the dark between the ribs
        x, y = rng.randrange(w), rng.randrange(h)
        if p.get(x, y) is None:
            p.put(x, y, grub)
            p.put(x + 1, y, bark[3])
    return p


def high_boughs_mid():
    """Columns of clear ice standing in the dark, curtains of icicles hanging between them."""
    ice = [(30, 52, 86), (52, 88, 130), (90, 140, 180), (150, 200, 230), (226, 244, 255)]
    ink = (8, 12, 26)
    w, h = 512, 320
    p = Canvas(w, h, wrap_x=True, wrap_y=True)
    rng = random.Random(101)
    noise = Noise(102)
    turn = math.tau / h
    for number, (base, half, sway) in enumerate(((60, 16, 14), (220, 10, 22), (360, 22, 10), (470, 7, 18))):
        for y in range(h):
            cx = base + sway * math.sin(y * turn + number * 1.7)
            r = half * (1 + 0.25 * math.sin(y * turn * 3 + number))
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                u = (x + 0.5 - cx) / r
                if abs(u) > 1:
                    continue
                # clear ice: dark in the middle, bright at the edges where the light catches it
                value = 0.3 + abs(u) ** 3 * 0.5 + (noise.fractal(x, y * 0.3, 12, 2, None, h) - 0.5) * 0.4
                if u < -0.85:
                    value += 0.4
                colour = pick(ice[:4], value, x, y, 0.4)
                if abs(u) > 1 - 1.2 / r:
                    colour = ink
                if (x * 3 + y) % 37 == 0 and abs(u) < 0.6:
                    colour = ice[4]                   # a bubble frozen inside
                p.put(x, y, colour)
    for _ in range(18):                               # curtains of icicles
        x0, y0, span = rng.randrange(w), rng.randrange(h), rng.randint(20, 60)
        for x in range(x0, x0 + span):
            length = 4 + int(abs(math.sin(x * 1.7)) * 14 * (1 - abs(x - x0 - span / 2) / span))
            for k in range(length):
                p.put(x, y0 + k, ice[3] if k < length * 0.3 else ice[2] if x % 2 else ice[1])
            p.put(x, y0 - 1, ice[4] if x % 3 else ice[3])
    return p


def crown_mid():
    """A colonnade of arches in the crypt, alcoves with urns, chains hanging from the vault."""
    stone = [(24, 16, 40), (40, 28, 62), (60, 44, 88), (88, 68, 120), (128, 104, 160)]
    ink = (10, 6, 22)
    gold = [(120, 84, 40), (200, 150, 70), (250, 210, 120)]
    w, h = 512, 320
    p = Canvas(w, h, wrap_x=True, wrap_y=True)
    noise = Noise(111)
    span = 128
    for x in range(w):
        local = x % span
        for y in range(h):
            row = y % 160
            pier = local < 22
            if pier:
                u = local / 21
                tone = 4 if u < 0.12 else 3 if u < 0.3 else 1 if u > 0.8 else 2
                if row % 16 == 15:
                    tone = 0
                colour = stone[tone]
                if local in (0, 21):
                    colour = ink
                p.put(x, y, colour)
                continue
            # the arch springing between two piers
            cx, r = 22 + (span - 22) / 2, (span - 22) / 2
            dx = local - cx
            crown_y = 70 - math.sqrt(max(0.0, r * r - dx * dx)) * 0.7
            if row < crown_y:
                band = crown_y - row
                if band < 10:
                    tone = 3 if band > 8 else 2 if (local // 6) % 2 else 1
                    if band < 1:
                        tone = 0
                    p.put(x, y, stone[tone] if band >= 1 else ink)
                    if 4 < band < 6:
                        p.put(x, y, gold[1] if local % 5 else gold[0])
                else:
                    value = 0.3 + (noise.fractal(x, y, 8, 2, w, h) - 0.5) * 0.4
                    p.put(x, y, pick(stone[:3], value, x, y) if row % 12 else stone[0])
    for x0 in range(0, w, span):                       # an alcove with an urn under each arch
        ax, ay = x0 + 75, 110
        for y in range(ay, ay + 40):
            for x in range(ax - 14, ax + 15):
                top = ay + 14 - math.sqrt(max(0, 196 - (x - ax) ** 2))
                if y >= top:
                    p.put(x, y, ink if abs(x - ax) > 12 or y == int(top) else stone[0])
        for y in range(ay + 22, ay + 40):
            half = 6 - abs(y - ay - 31) * 0.35
            for x in range(int(ax - half), int(ax + half) + 1):
                p.put(x, y, stone[4] if x < ax - half * 0.4 else stone[3] if x < ax + half * 0.3 else stone[2])
        for x in range(ax - 6, ax + 7):
            p.put(x, ay + 30, gold[1])
        for y in range(160 + 10, 160 + 70):           # a chain hanging in the lower arch
            cx = x0 + 75 + round(math.sin(y / 9))
            if y % 4 < 3:
                p.put(cx, y, gold[2] if y % 8 < 4 else gold[0])
    return p


def crown_far():
    """Far, a vast wall of blocks with tall dim arches, darker toward the floor."""
    ramp = [(12, 8, 24), (18, 12, 34), (26, 18, 46), (36, 26, 60), (50, 38, 78)]
    glow = [(80, 60, 30), (150, 110, 50)]
    w, h = 512, 288
    p = Canvas(w, h, wrap_x=True, wrap_y=True)
    noise = Noise(121)
    for y in range(h):
        for x in range(w):
            local = x % 64
            course, shift = y // 12, (16 if (y // 12) % 2 else 0)
            joint = y % 12 == 11 or (x + shift) % 32 == 31
            dx = local - 32
            arch_top = 60 - math.sqrt(max(0, 18 * 18 - dx * dx)) * 1.4
            in_arch = abs(dx) < 18 and (y % 144) > arch_top + 40
            if in_arch:
                value = 0.15 + (noise.fractal(x, y, 16, 2, w, h) - 0.5) * 0.3
                colour = pick(ramp[:2], value, x, y)
                if abs(dx) > 16:
                    colour = ramp[3]
            else:
                value = 0.5 + (noise.fractal(x + course * 7, y, 6, 2, w, h) - 0.5) * 0.4
                colour = ramp[0] if joint else pick(ramp[1:4], value, x, y)
            p.put(x, y, colour)
    rng = random.Random(122)
    for _ in range(10):                                # far lit windows of gold
        x, y = rng.randrange(0, w, 64) + 30, rng.randrange(0, h, 144) + 108
        p.rect(x, y, 4, 7, glow[0])
        p.rect(x + 1, y + 1, 2, 4, glow[1])
    return p


# ------------------------------------------------------------------------------------------- the biomes


LOOKS = {
    "lower_trunk": dict(
        INK=(6, 10, 12), ROCK=[(18, 26, 26), (28, 40, 38), (42, 56, 50), (62, 80, 68), (96, 116, 92)],
        WOOD=[(44, 34, 28), (78, 60, 42), (126, 98, 64)], MOSS=[(28, 82, 64), (80, 168, 118)],
        CRYSTAL=[(70, 190, 150), (190, 250, 210)], FUNGUS=[(210, 150, 80), (255, 224, 150)],
        rock=make_rock(cell=(7, 16), squash=0.55, grain="vertical", seed=5), floor="slime",
        hanging=slime_strands,
        far=lambda: falls(far_mass("cave_back", [(8, 14, 14), (13, 22, 21), (19, 31, 29), (26, 42, 38), (36, 56, 48)],
                                   [(40, 110, 90), (100, 200, 160)], stretch=(6, 0.8), seed=131),
                          [(40, 80, 80), (90, 150, 140)], 12, 133),
        mid=lower_trunk_mid),
    "branches": dict(
        INK=(14, 6, 14), ROCK=[(36, 18, 28), (56, 30, 38), (82, 46, 50), (116, 70, 62), (160, 104, 80)],
        WOOD=[(50, 30, 24), (92, 58, 36), (146, 98, 56)], MOSS=[(98, 104, 50), (176, 170, 86)],
        CRYSTAL=[(216, 130, 40), (255, 210, 120)], FUNGUS=[(196, 104, 30), (250, 176, 70)],
        rock=make_rock(cell=(18, 6), squash=2.6, grain="horizontal", seed=7), floor="lichen",
        hanging=None, tangle=sap_lump,
        far=lambda: far_mass("cave_back", [(14, 7, 14), (22, 11, 20), (32, 17, 26), (44, 24, 32), (60, 34, 40)],
                             [(140, 80, 30), (220, 150, 60)], stretch=(0.6, 5), seed=141),
        mid=branches_mid),
    "high_boughs": dict(
        INK=(8, 10, 26), ROCK=[(24, 32, 58), (38, 50, 82), (56, 74, 110), (86, 110, 150), (130, 160, 200)],
        WOOD=[(40, 40, 60), (70, 72, 96), (120, 124, 150)], MOSS=[(170, 196, 228), (240, 246, 255)],
        CRYSTAL=[(110, 190, 230), (210, 244, 255)], FUNGUS=[(140, 110, 220), (210, 190, 255)],
        rock=make_rock(cell=(12, 10), squash=1.0, veins=10, seed=11), floor="snow",
        hanging=icicles, tangle=snow_pile,
        far=lambda: far_mass("cave_back", [(9, 13, 28), (14, 21, 42), (21, 31, 58), (30, 44, 76), (44, 62, 98)],
                             [(70, 130, 170), (160, 220, 245)], stretch=(2, 1.4), seed=151, facets=True),
        mid=high_boughs_mid),
    "crown": dict(
        INK=(12, 6, 24), ROCK=[(30, 22, 50), (46, 34, 72), (68, 52, 98), (100, 82, 132), (150, 132, 184)],
        WOOD=[(70, 46, 30), (120, 84, 44), (190, 140, 70)], MOSS=[(40, 60, 50), (80, 110, 76)],
        CRYSTAL=[(170, 120, 50), (246, 206, 110)], FUNGUS=[(150, 80, 210), (220, 180, 255)],
        rock=masonry_rock, floor="marble", hanging=chains, tangle=urn,
        far=crown_far, mid=crown_mid),
}


def build(name):
    look = LOOKS[name]
    saved = {k: getattr(bc, k) for k in ("INK", "ROCK", "WOOD", "MOSS", "CRYSTAL", "FUNGUS", "rock_block",
                                         "floor_strip", "hanging_roots", "root_tangle")}
    try:
        for k in ("INK", "ROCK", "WOOD", "MOSS", "CRYSTAL", "FUNGUS"):
            setattr(bc, k, look[k])
        bc.rock_block = look["rock"]
        bc.floor_strip = make_floor(look["floor"])
        if look.get("hanging"):
            bc.hanging_roots = look["hanging"]
        if look.get("tangle"):
            bc.root_tangle = look["tangle"]
        with Saving(name):
            bc.tiles()
            look["far"]().save("cave_back")
            look["mid"]().save("cave_mid")
    finally:
        for k, v in saved.items():
            setattr(bc, k, v)
    data = json.loads((TILESETS / "caves.json").read_text(encoding="utf-8"))
    data["image"] = f"../assets/tiles_caves_{name}.png"
    (TILESETS / f"caves_{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    for biome in sys.argv[1:] or LOOKS:
        build(biome)
