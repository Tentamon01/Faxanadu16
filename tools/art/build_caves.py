"""The root caves under the world tree: rock tiles, two backdrops and a standing torch.

    python tools/art/build_caves.py

Writes into content/world/assets (each at most 15 colours):
    tiles_caves.png  16 x 16 tiles, eight per row (content/world/tilesets/caves.json)
    cave_back.png    512 x 288, far rock; repeats both ways
    cave_mid.png     512 x 320, great roots of the world tree; repeats both ways
    torch.png        4 frames of 16 x 40, a standing torch

Tile numbers (gen_world_maps.py places them):
    1 ladder   2 ladder posts above a hole   3-4 stalagmites   5-7 crystals (animated)   8 pebbles   9 bones
    10 roots   11-13 glowing mushrooms (animated)   14-15 stalactites   16-17 hanging roots   18-19 cobwebs
    20-23 walls (left end A B, right end A B)   24-31 floor on rock   32-39 floor with a ragged underside
    40-71 solid rock, 8 x 4   72-79 the underside of the rock overhead

All art is original.
"""
import math
import random

from pixels import ASSETS, Canvas, Cells, Noise, dither, pick

INK = (10, 8, 18)
ROCK = [(22, 20, 40), (34, 32, 58), (50, 48, 80), (74, 74, 108), (110, 112, 148)]
WOOD = [(44, 26, 30), (78, 48, 40), (122, 82, 52)]
MOSS = [(26, 58, 60), (56, 104, 82)]
CRYSTAL = [(66, 150, 188), (178, 238, 244)]
FUNGUS = [(150, 96, 206), (226, 196, 252)]


# ---- Rock -----------------------------------------------------------------------------------

def rock_block():
    """128 x 64 of solid rock that repeats both ways: rounded chunks, dark so that floors stand out."""
    p = Canvas(128, 64, wrap_x=True, wrap_y=True)
    cells = Cells(5, 13, 11, width=128, height=64)
    noise = Noise(6)
    for y in range(64):
        for x in range(128):
            gap, dx, dy, tone = cells.at(x, y, squash=1.25)
            lit = (-dx * 0.7 - dy * 1.1) / 8
            grain = noise.fractal(x, y, 4, 2, 128, 64) - 0.5
            value = 0.30 + (tone - 0.5) * 0.35 + lit * 0.5 + grain * 0.45
            if gap < 1.3:
                colour = INK if gap < 0.7 else ROCK[0]
            else:
                colour = pick(ROCK[:3], value, x, y, 0.5)
            p.put(x, y, colour)
    return p


def floor_strip(slab):
    """128 x 16 of floor. `slab` floors have air under them and a ragged, dripping underside."""
    p = Canvas(128, 16, wrap_x=True)
    rock = rock_block()
    for y in range(16):
        for x in range(128):
            p.put(x, y, rock.get(x, y + (40 if slab else 0)))
    stones = Cells(9, 11, 8, width=128)
    noise = Noise(12 if slab else 13)
    for x in range(128):
        for y in range(9):
            gap, dx, dy, tone = stones.at(x, y + 1)
            if gap < 1.0 and y > 2:
                p.put(x, y, INK)
                continue
            value = 0.78 - y * 0.075 + (-dx * 0.5 - dy) / 14 + (tone - 0.5) * 0.2
            if y < 8 or dither(x, y) > 0:
                p.put(x, y, pick(ROCK[1:], value, x, y, 0.5))
        p.put(x, 0, ROCK[4] if noise.fractal(x, 0, 8, 2, 128) > 0.42 else ROCK[3])
        moss = noise.fractal(x, 31, 16, 3, 128) - 0.52
        if moss > 0:
            depth = 1 + int(moss * 22) + (x * 7 % 5 == 0)
            for y in range(min(depth, 5)):
                p.put(x, y, MOSS[1] if y < max(1, depth - 2) and (x + y) % 3 else MOSS[0])
    if slab:
        rng = random.Random(21)
        spikes = {rng.randrange(128): rng.randint(14, 16) for _ in range(14)}
        for x in range(128):
            depth = 10 + int(noise.fractal(x, 63, 8, 3, 128) * 5)
            for dx in (-1, 0, 1):
                if (x + dx) % 128 in spikes:
                    depth = max(depth, spikes[(x + dx) % 128] - abs(dx) * 2)
            depth = min(depth, 16)
            for y in range(depth, 16):
                p.put(x, y, None)
            p.put(x, depth - 1, INK)
            if depth >= 3:
                p.put(x, depth - 2, ROCK[2] if x % 3 else ROCK[1])
    return p


def ceiling_edge():
    """128 x 16: where the rock overhead ends, ragged and dripping."""
    p = Canvas(128, 16, wrap_x=True)
    rock = rock_block()
    noise = Noise(14)
    rng = random.Random(22)
    spikes = {rng.randrange(128): rng.randint(13, 16) for _ in range(12)}
    for x in range(128):
        depth = 5 + int(noise.fractal(x, 7, 16, 3, 128) * 9)
        for dx in (-2, -1, 0, 1, 2):
            if (x + dx) % 128 in spikes:
                depth = max(depth, spikes[(x + dx) % 128] - abs(dx) * 2)
        depth = min(depth, 16)
        for y in range(depth):
            colour = rock.get(x, y + 16)
            if y >= depth - 1:
                colour = INK
            elif y >= depth - 3:
                colour = ROCK[1] if x % 4 else ROCK[2]
            p.put(x, y, colour)
    return p


def wall(left_end):
    """16 x 32 (two tiles) of wall at one end of the map, ragged toward the open side."""
    p = Canvas(16, 32, wrap_y=True)
    rock = rock_block()
    noise = Noise(31 if left_end else 32)
    for y in range(32):
        edge = 12 + int(noise.fractal(0, y, 8, 3, None, 32) * 5)
        for x in range(16):
            reach = x if left_end else 15 - x
            if reach >= edge:
                continue
            colour = rock.get(x + 40, y)
            if reach == edge - 1:
                colour = INK
            elif reach >= edge - 3:
                colour = ROCK[3] if reach == edge - 2 else ROCK[2]
            p.put(x, y, colour)
    return p


# ---- Things on and under the floors ---------------------------------------------------------

RAILS = (1, 13)     # as wide as the tile, so that the climbing hero's hands, either side of the head, grip them


def ladder():
    p = Canvas(16, 16)
    for y in range(16):
        for x in RAILS:
            p.put(x - 1, y, INK)
            p.put(x, y, WOOD[2])
            p.put(x + 1, y, WOOD[1])
            p.put(x + 2, y, INK)
    for y in (1, 5, 9, 13):
        for x in range(3, 12):
            p.put(x, y, WOOD[2])
            p.put(x, y + 1, WOOD[0])
            p.put(x, y + 2, INK)
        for x in (1, 2, 13, 14):                  # rope lashings
            p.put(x, y, MOSS[1])
            p.put(x, y + 1, MOSS[0])
    return p


def ladder_posts():
    p = Canvas(16, 16)
    for x in RAILS:
        for y in range(7, 16):
            p.put(x, y, WOOD[2])
            p.put(x + 1, y, WOOD[1])
        p.rect(x, 9, 2, 2, MOSS[1])
    p.outline(INK)
    return p


def spike(p, x, base, half, height, hang=False):
    """A stalagmite (or, hanging, a stalactite) lit from the left."""
    for step in range(height):
        w = max(0, int(round(half * (1 - step / height) ** 0.85)))
        y = base + step if hang else base - step
        for dx in range(-w, w + 1):
            tone = 3 if dx < -w // 3 else 2 if dx <= w // 3 else 1
            if step > height - 3:
                tone = 4 if not hang else 3
            if hang and step < 2:
                tone = 1
            p.put(x + dx, y, ROCK[tone])
        if step % 4 == 2 and w > 0:
            p.put(x + w - 1, y, ROCK[1])


def stalagmites(variant):
    p = Canvas(16, 16)
    if variant == 0:
        spike(p, 8, 15, 4, 12)
        spike(p, 3, 15, 2, 5)
    else:
        spike(p, 5, 15, 3, 9)
        spike(p, 11, 15, 3, 6)
        spike(p, 14, 15, 1, 3)
    p.outline(INK)
    return p


def crystals(frame):
    p = Canvas(16, 16)
    for points, light in (([(6, 15), (4, 8), (6, 3), (9, 8), (9, 15)], 6),
                          ([(10, 15), (11, 10), (14, 7), (15, 11), (13, 15)], 13),
                          ([(2, 15), (1, 11), (3, 9), (5, 12), (5, 15)], 3)):
        p.polygon(points, CRYSTAL[0])
        top = min(points, key=lambda q: q[1])
        p.line((light - 1, top[1] + 2), (light - 1, 13), CRYSTAL[1] if frame == 1 else ROCK[4])
        p.put(top[0], top[1] + 1, CRYSTAL[1])
    p.rect(1, 14, 14, 2, ROCK[2])
    p.rect(3, 13, 3, 1, ROCK[3])
    p.rect(10, 13, 3, 1, ROCK[3])
    p.outline(INK)
    if frame:
        sparkle = ((6, 1), (14, 5))[frame - 1]
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            p.put(sparkle[0] + dx, sparkle[1] + dy, CRYSTAL[1])
    return p


def mushrooms(frame):
    p = Canvas(16, 16)
    for x, tall, half in ((5, 8, 4), (12, 5, 3), (9, 3, 2)):
        top = 15 - tall
        for y in range(top, 16):
            p.put(x, y, ROCK[4])
            p.put(x + 1, y, ROCK[3])
        for dx in range(-half, half + 2):
            p.put(x + dx, top, FUNGUS[0])
        for dx in range(-half + 1, half + 1):
            p.put(x + dx, top - 1, FUNGUS[0])
        for dx in range(-half + 2, half):
            p.put(x + dx, top - 2, FUNGUS[0])
        p.put(x - half + 2, top - 1, FUNGUS[1])
        p.put(x + 1, top - 2, FUNGUS[1] if frame != 2 else FUNGUS[0])
        if frame >= 1:
            p.put(x - 1, top, FUNGUS[1])
    p.outline(INK)
    if frame == 1:
        p.put(1, 5, FUNGUS[1])
    if frame == 2:
        p.put(14, 4, FUNGUS[1])
        p.put(8, 2, FUNGUS[1])
    return p


def pebbles():
    p = Canvas(16, 16)
    for x, y, rx, ry in ((4, 14, 3, 2), (10, 14.5, 2, 1.5), (13, 14, 2.5, 2)):
        p.ellipse(x, y, rx, ry, ROCK[2])
        p.ellipse(x - 0.6, y - 0.7, rx * 0.5, ry * 0.5, ROCK[4])
    p.outline(INK)
    return p


def bones():
    p = Canvas(16, 16)
    p.line((2, 14), (9, 13), ROCK[4])
    for x, y in ((2, 13), (2, 15), (9, 12), (9, 14)):
        p.put(x, y, ROCK[4])
    for x in (10, 12, 14):                         # a few ribs
        p.line((x, 15), (x - 1, 11), ROCK[3])
        p.put(x - 2, 11, ROCK[4])
    p.outline(INK)
    return p


def root_tangle():
    p = Canvas(16, 16)
    for start, high, end in ((0, 8, 13), (5, 11, 15)):
        for x in range(start, end + 1):
            t = (x - start) / (end - start)
            y = 15 - int(round((15 - high) * math.sin(t * math.pi)))
            p.put(x, y, WOOD[2])
            p.put(x, y + 1, WOOD[1])
            p.put(x, y + 2, WOOD[0])
    p.outline(INK)
    return p


def stalactites(variant):
    p = Canvas(16, 16)
    if variant == 0:
        spike(p, 7, 0, 4, 13, hang=True)
        spike(p, 13, 0, 2, 6, hang=True)
    else:
        spike(p, 3, 0, 2, 7, hang=True)
        spike(p, 10, 0, 3, 9, hang=True)
    p.outline(INK, only_below=False)
    for x in range(16):                            # no line where they join the rock above
        if p.get(x, 0) == INK:
            p.put(x, 0, None)
    return p


def hanging_roots(variant):
    p = Canvas(16, 16)
    rng = random.Random(51 + variant)
    for x, length in ((3, 12), (8, 15), (12, 8)) if variant == 0 else ((5, 10), (11, 14)):
        for y in range(length):
            p.put(x, y, WOOD[1] if y % 3 else WOOD[2])
            if y < length // 2:
                p.put(x + 1, y, WOOD[0])
            if rng.random() < 0.18:
                p.put(x + rng.choice((-1, 1)), y, MOSS[1] if variant else WOOD[1])
            x += rng.choice((-0.5, 0, 0, 0.5))
        p.put(x, length, MOSS[1])
    return p


def cobweb():
    p = Canvas(16, 16)
    for end in ((15, 1), (13, 8), (8, 13), (1, 15)):
        p.line((0, 0), end, ROCK[3])
    for radius in (6, 11):
        points = [(radius * 1.25, 0), (radius, radius * 0.55), (radius * 0.55, radius), (0, radius * 1.25)]
        for a, b in zip(points, points[1:]):
            p.line(a, b, ROCK[3])
    return p


def tiles():
    sheet = Canvas(128, 160)

    def place(tile, source, x=0, y=0):
        for yy in range(16):
            for xx in range(16):
                sheet.put(tile % 8 * 16 + xx, tile // 8 * 16 + yy, source.get(x + xx, y + yy))

    singles = {1: ladder(), 2: ladder_posts(), 3: stalagmites(0), 4: stalagmites(1), 5: crystals(0),
               6: crystals(1), 7: crystals(2), 8: pebbles(), 9: bones(), 10: root_tangle(), 11: mushrooms(0),
               12: mushrooms(1), 13: mushrooms(2), 14: stalactites(0), 15: stalactites(1), 16: hanging_roots(0),
               17: hanging_roots(1), 18: cobweb(), 19: cobweb().flipped()}
    for tile, picture in singles.items():
        place(tile, picture)
    west, east = wall(True), wall(False)
    for tile, picture, y in ((20, west, 0), (21, west, 16), (22, east, 0), (23, east, 16)):
        place(tile, picture, 0, y)
    ground, slab, block, edge = floor_strip(False), floor_strip(True), rock_block(), ceiling_edge()
    for column in range(8):
        place(24 + column, ground, column * 16)
        place(32 + column, slab, column * 16)
        place(72 + column, edge, column * 16)
        for row in range(4):
            place(40 + row * 8 + column, block, column * 16, row * 16)
    sheet.save("tiles_caves")


# ---- Backdrops ------------------------------------------------------------------------------

# Crystal clusters seen from far off: b the lit facet, a the shaded one, k the dark between the shards.
FAR_CRYSTALS = (("....b......",
                 "...bba.....",
                 "...baa.....",
                 "...baak..b.",
                 ".b.baak.ba.",
                 ".bakbakbaa.",
                 ".bbakakbak.",
                 "..baakbaak.",
                 "..kbakbak..",
                 ".kkkkkkkkk."),
                ("......b....",
                 ".....ba....",
                 "..b..baa...",
                 "..ba.baa...",
                 "..baakaak..",
                 "b.kbakbak.b",
                 "bakbakbakba",
                 ".bakakbakak",
                 "..bakkbaak.",
                 ".kkkkkkkkk."))


def backdrop_far():
    """Pillars and strata of a vast cavern, barely lit."""
    ramp = [(11, 9, 21), (16, 14, 31), (22, 20, 41), (29, 27, 52), (39, 37, 66)]
    glow = [(36, 64, 96), (66, 118, 142)]
    w, h = 512, 288
    p = Canvas(w, h, wrap_x=True, wrap_y=True)
    noise, warp = Noise(61), Noise(62)

    def mass(x, y):
        x = x + (warp.fractal(x, y, 32, 3, w, h) - 0.5) * 26
        return noise.fractal(x * 4, y, 128, 4, w * 4, h)  # stretched into upright columns

    for y in range(h):
        for x in range(w):
            m = mass(x, y)
            if m > 0.54:
                side = (m - mass(x + 3, y)) * 9
                strata = (warp.fractal(x, y * 6, 64, 2, w, h * 6) - 0.5) * 0.6
                value = 0.62 + side + strata
                colour = pick(ramp[1:], value, x, y)
                if m < 0.553:
                    colour = ramp[4] if mass(x - 3, y) < m else ramp[0]
            else:
                depth = noise.fractal(x + 200, y + 90, 64, 4, w, h)
                colour = pick(ramp[:3], (depth - 0.3) * 1.5, x, y)
            p.put(x, y, colour)
    rng = random.Random(63)
    placed = 0
    while placed < 14:                             # far-off crystal clusters on the rock
        x, y = rng.randrange(w), rng.randrange(h)
        if mass(x, y) < 0.58 or mass(x + 8, y) < 0.57:
            continue
        placed += 1
        inks = {"a": glow[0], "b": glow[1], "k": ramp[0]}
        for dy, row in enumerate(rng.choice(FAR_CRYSTALS)):
            for dx, key in enumerate(row):
                if key in inks:
                    p.put(x - 5 + dx, y - 8 + dy, inks[key])
    p.save("cave_back")


def backdrop_roots():
    """Roots of the world tree winding down through the dark; mostly see-through."""
    bark = [(24, 15, 26), (38, 25, 36), (55, 36, 45), (74, 51, 53), (97, 70, 62)]
    ink = (11, 8, 19)
    rim = (58, 56, 94)                              # cold light catching the far side
    moss = [(26, 54, 58), (46, 86, 74)]
    shelf = [(84, 56, 128), (146, 108, 196)]
    gleam = (80, 164, 176)
    w, h = 512, 320
    p = Canvas(w, h, wrap_x=True, wrap_y=True)
    noise, grain, lumps = Noise(71), Noise(73), Noise(74)
    rng = random.Random(72)
    turn = math.tau / h
    paths = []

    def root(number, base, sway, waves, phase, half):
        spine = []
        for y in range(h):
            cx = (base + sway * math.sin(y * turn * waves + phase) + 7 * math.sin(y * turn * (waves + 3) + phase * 2)
                  + (lumps.fractal(number * 97, y, 40, 3, None, h) - 0.5) * 26)
            r = half * (1 + 0.16 * math.sin(y * turn * (waves + 1) + phase * 3)
                        + (lumps.fractal(number * 41 + 500, y, 32, 3, None, h) - 0.5) * 0.7)
            spine.append((cx, r))
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                u = (x + 0.5 - cx) / r
                if abs(u) > 1:
                    continue
                around = math.asin(max(-1.0, min(1.0, u))) * r          # wraps the grain round the root
                furrow = grain.fractal(around * 4 + number * 313, y, 20, 2, None, h) - 0.5
                value = 0.60 - u * 0.36 - u * u * 0.12 + (noise.fractal(x, y, 16, 3, None, h) - 0.5) * 0.35
                if furrow > 0.08:
                    value -= 0.34
                elif furrow < -0.12:
                    value += 0.20
                colour = pick(bark, value, x, y, 0.35)
                if abs(u) > 1 - 1.1 / r:
                    colour = ink
                elif u > 1 - 2.6 / r and r > 4:
                    colour = rim if furrow <= 0.08 else bark[1]
                p.put(x, y, colour)
        paths.append(spine)

    root(0, 52, 20, 1, 0.4, 14)
    root(1, 196, 30, 2, 2.1, 8)
    root(2, 318, 16, 1, 4.0, 19)
    root(3, 440, 34, 1, 1.3, 10)
    root(4, 236, 56, 1, 5.1, 4.5)

    def rootlet(x, y, angle, half, length):
        trail = []
        for step in range(length):
            trail.append((x, y, max(0.6, half * (1 - step / length))))
            angle += rng.uniform(-0.16, 0.16)
            angle += (math.pi / 2 - angle) * 0.045          # gravity pulls it downward
            x += math.cos(angle)
            y += math.sin(angle)
        for px, py, r in trail:
            p.disc(px + 0.5, py + 0.5, r + 0.8, ink)
        for px, py, r in trail:
            p.disc(px + 0.5, py + 0.5, r, bark[1])
        for px, py, r in trail:
            if r > 1.2:
                p.put(px - r * 0.45, py, bark[3])
            elif r > 0.7:
                p.put(px, py, bark[2])

    for number in (0, 2, 3, 1):                     # side rootlets splitting off
        for y in rng.sample(range(0, h, 24), 4):
            cx, r = paths[number][y]
            side = rng.choice((-1, 1))
            rootlet(cx + side * (r - 3), y, math.pi / 2 - side * rng.uniform(0.9, 1.4), rng.uniform(2.0, 3.4),
                    rng.randint(34, 74))

    for number, y in ((0, 40), (2, 120), (2, 262), (3, 196), (0, 214)):          # knots
        cx, r = paths[number][y]
        kx = cx - r * 0.18
        p.ellipse(kx, y, 5, 7, bark[0])
        p.ellipse(kx - 0.5, y - 0.5, 3.6, 5.4, bark[3])
        p.ellipse(kx, y, 2.4, 4, bark[0])
        p.ellipse(kx, y + 0.5, 1.2, 2.4, bark[2])

    def bracket(x, y, side, size):
        """A shelf fungus growing out of a root edge toward `side`."""
        for dx in range(size + 1):
            t = dx / size
            top = y - int(round(size * 0.42 * math.sqrt(max(0.0, 1 - t * t))))
            for yy in range(top, y + 1):
                p.put(x + side * dx, yy, shelf[1] if yy == top or (yy == top + 1 and dx % 3 == 0) else shelf[0])
            p.put(x + side * dx, y + 1, ink)
            p.put(x + side * dx, top - 1, ink)
            if dx % 2 == 0 and dx < size - 1:
                p.put(x + side * dx, y + 2, shelf[0])          # gills underneath
        p.put(x + side * (size + 1), y, ink)

    for number, y in ((0, 96), (2, 30), (3, 70), (2, 196), (0, 270), (1, 150), (3, 280)):
        side = -1 if number % 2 == 0 else 1
        for step, size in enumerate((9, 7, 5)[:2 + y % 2]):
            row = y + step * 8
            cx, r = paths[number][row % h]
            bracket(cx + side * (r - 2), row, side, size)

    for number, y in ((0, 150), (2, 72), (2, 222), (3, 120), (1, 40), (3, 300)):      # moss clumps and drips
        cx, r = paths[number][y]
        for _ in range(34):
            dx, dy = rng.gauss(-r * 0.35, r * 0.3), rng.gauss(0, 3.4)
            gx, gy = cx + dx, y + dy - dx * 0.25
            if p.get(gx, gy) not in bark:
                continue
            tall = 2 if rng.random() < 0.8 else rng.randint(4, 9)
            for k in range(tall):
                p.put(gx, gy + k, moss[1] if k == 0 else moss[0])
            if tall == 2:
                p.put(gx + 1, gy, moss[1] if dy < 0 else moss[0])

    placed = 0
    while placed < 9:                               # glowing grubs in clusters
        x, y = rng.randrange(w), rng.randrange(h)
        if p.get(x, y) not in bark or p.get(x + 4, y) not in bark:
            continue
        placed += 1
        for _ in range(4):
            gx, gy = x + rng.randint(-5, 5), y + rng.randint(-8, 8)
            if p.get(gx, gy) in bark:
                p.put(gx, gy, gleam)
                p.put(gx, gy + 1, bark[0])
    p.save("cave_mid")


# ---- Torch ----------------------------------------------------------------------------------

def torch():
    iron = [(24, 22, 38), (70, 70, 100), (122, 124, 156)]
    flame = [(142, 50, 40), (232, 126, 48), (255, 214, 104), (255, 248, 210)]
    sheet = Canvas(64, 40)
    for frame in range(4):
        f = Canvas(16, 40)
        for y in range(18, 40):                    # post
            f.put(7, y, WOOD[2])
            f.put(8, y, WOOD[1])
        f.rect(5, 38, 6, 2, iron[1])
        f.rect(6, 36, 4, 2, iron[0])
        f.rect(6, 26, 4, 2, iron[1])
        f.rect(5, 16, 6, 3, iron[1])               # basket
        f.rect(5, 16, 6, 1, iron[2])
        f.rect(6, 19, 4, 1, iron[0])
        f.outline((10, 8, 18))
        lean = (0, 1, 0, -1)[frame]
        tall = (13, 11, 14, 12)[frame]
        for step in range(tall):
            t = step / tall
            half = 3.4 * math.sin(min(1.0, t * 1.7 + 0.35) * math.pi / 2) * (1 - t ** 2)
            cx = 8 + lean * t * 2.4 + math.sin(step * 0.9 + frame * 1.7) * t
            for x in range(int(round(cx - half)), int(round(cx + half))):
                inner = abs(x + 0.5 - cx) / max(0.5, half)
                heat = (1 - t) * (1 - inner * 0.8)
                f.put(x, 15 - step, flame[3] if heat > 0.72 else flame[2] if heat > 0.4
                      else flame[1] if heat > 0.14 else flame[0])
        spark = ((4, 3), (11, 1), (6, 0), (10, 4))[frame]
        f.put(spark[0], spark[1], flame[2])
        sheet.paste(f, frame * 16, 0)
    sheet.save("torch")


def main():
    tiles()
    backdrop_far()
    backdrop_roots()
    torch()


if __name__ == "__main__":
    main()
