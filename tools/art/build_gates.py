"""Fronts for the ways between areas in content/world: two town gates and two cave openings.

    python tools/art/build_gates.py

Writes into content/world/assets, each at most 15 colours: gate_to_forest.png, gate_to_town.png,
cave_mouth.png, cave_exit.png (each centred on its doorway and standing on the bottom row) and
eyes.png (eight frames of something watching from the dark). Also writes
tools/content/gate_points.json: where gen_world_maps.py puts their lights, as offsets from the middle
of the doorway at floor height. All art is original.
"""
import json
import math
import random

from pixels import ROOT, Canvas, Cells, Noise, dither, pick

INK = (12, 10, 20)
S1, S2, S3, S4 = (32, 36, 56), (56, 64, 88), (84, 96, 118), (124, 138, 152)
W1, W2, W3 = (40, 24, 32), (78, 48, 40), (124, 84, 52)
LAMP, GLOW = (255, 216, 120), (206, 122, 52)
R1, R2 = (98, 40, 52), (150, 68, 62)
LEAF1, LEAF2 = (34, 66, 56), (62, 104, 78)

# The caves' own colours (build_caves.py), for the openings.
ROCK = [(22, 20, 40), (34, 32, 58), (50, 48, 80), (74, 74, 108), (110, 112, 148)]
WOOD = [(44, 26, 30), (78, 48, 40), (122, 82, 52)]
MOSS = [(26, 58, 60), (56, 104, 82)]
FOUL = (126, 222, 150)
MOONLIGHT = (150, 184, 255)


def hashed(*parts):
    value = 2166136261
    for part in parts:
        value = ((value ^ (int(part) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return (value >> 8) % 1000


def block(c, x, y, w, h, fill, light, dark):
    for yy in range(h):
        for xx in range(w):
            colour = light if yy == 0 or xx == 0 else dark if yy == h - 1 or xx == w - 1 else fill
            c.put(x + xx, y + yy, colour)


def light(x, y, radius, colour, flicker, glow):
    return [x, y, radius, colour[0], colour[1], colour[2], flicker, glow]


# ---- The town gates ------------------------------------------------------------------------------

def lantern(c, x, y):
    """An iron lantern hanging by a chain; (x, y) is where the chain starts."""
    for yy in range(y, y + 6):
        c.put(x, yy, S3 if yy % 2 else INK)
    block(c, x - 3, y + 6, 7, 2, S2, S4, S1)
    c.rect(x - 2, y + 8, 5, 7, GLOW)
    c.rect(x - 1, y + 9, 3, 4, LAMP)
    c.rect(x, y + 8, 1, 7, W2)
    block(c, x - 3, y + 15, 7, 2, S2, S3, S1)
    c.put(x, y + 17, S3)


def post(c, x, top, bottom, rooted):
    """A heavy squared log with grain and iron bands; a `rooted` one has a root grown up its foot."""
    for y in range(top, bottom):
        for dx in range(11):
            colour = W3 if dx < 3 else W2 if dx < 8 else W1
            if dx in (4, 7) and hashed(x + dx, y // 7) % 3:
                colour = W1
            c.put(x + dx, y, colour)
    for y in (top + 12, bottom - 14):
        block(c, x - 1, y, 13, 3, S2, S4, S1)
        c.put(x + 2, y + 1, LAMP)
    for k in range(34 if rooted else 0):
        t = k / 33
        px = x + 4 + math.sin(t * 7.5 + x) * 5
        py = bottom + 12 - t * 34
        c.disc(px, py, 2.3 - t * 1.4, W1)
        c.put(px - 1, py - 1, W3)


def shingled_roof(c, left, right, top, bottom, inset):
    """A roof seen from the front: rows of scalloped tiles inside a trapezoid."""
    tall = (bottom - top) // 4
    for y in range(top, bottom):
        share = (y - top) / (bottom - top)
        lo = int(left + inset * (1 - share))
        hi = int(right - inset * (1 - share))
        row = (y - top) // tall
        within = (y - top) % tall
        for x in range(lo, hi + 1):
            tile = (x + (row % 2) * 4) % 8
            edge = tall - 1 - (1 if tile in (0, 7) else 0)
            if within >= edge:
                colour = INK if within == edge else R1
            elif tile == 0:
                colour = R1
            else:
                colour = R2 if within < 2 or tile < 3 else R1
            c.put(x, y, colour)
        c.put(lo, y, INK)
        c.put(hi, y, INK)
    block(c, left + inset - 3, top - 4, right - left - inset * 2 + 7, 5, W2, W3, W1)     # ridge
    for x in (left + inset - 5, right - inset + 2):
        block(c, x, top - 7, 4, 8, W3, W3, W1)
    block(c, left, bottom, right - left + 1, 3, W2, W3, W1)                              # eave board
    for x in range(left + inset - 1, right - inset + 1):                                  # moss on the ridge
        if hashed(x // 3, 7) % 5 < 2:
            c.put(x, top - 4, LEAF2)
            if hashed(x, 8) % 3 == 0:
                c.put(x, top - 3, LEAF1)


def ivy(c, rng, x, top, bottom, spread):
    y = top
    while y < bottom:
        px = x + rng.randint(-spread, spread)
        c.put(px, y, LEAF1)
        c.put(px + 1, y, LEAF2)
        c.put(px, y + 1, LEAF2 if rng.random() < 0.5 else LEAF1)
        c.put(px - 1, y + 1, LEAF1)
        y += rng.randint(1, 3)


def sign(c, kind):
    for x in (40, 55):
        for y in range(35, 40):
            c.put(x, y, S3 if y % 2 else INK)
    block(c, 36, 40, 24, 18, W1, W3, INK)
    c.rect(37, 41, 22, 16, W2)
    c.rect(38, 42, 20, 14, W1)
    if kind == "house":
        c.polygon([(40, 49), (48, 42), (56, 49)], R2)
        c.rect(42, 49, 12, 6, S4)
        c.rect(47, 51, 3, 4, W2)
        c.rect(43, 50, 3, 2, LAMP)
        c.rect(51, 50, 2, 2, LAMP)
    else:
        for top, half in ((43, 4), (46, 6), (49, 8)):
            c.polygon([(48, top), (48 + half, top + 4), (48 - half, top + 4)], LEAF2)
        c.rect(47, 53, 3, 3, W3)


def gate(kind):
    """An open timber gate on stone footings under a small tiled roof. The middle is see-through."""
    rng = random.Random(3 if kind == "tree" else 4)
    c = Canvas(96, 96)
    for x in (9, 72):                                                         # footings
        for row, y in enumerate((75, 82, 89)):
            split = 7 + row % 2 * 4
            block(c, x, y, split, 7, S2, S3, S1)
            block(c, x + split, y, 15 - split, 7, S2, S3, S1)
    for x in (11, 74):
        post(c, x, 30, 75, kind == "tree")
    for a, b in (((22, 48), (36, 34)), ((73, 48), (59, 34))):                 # braces
        c.line(a, b, W1, 4)
        c.line((a[0], a[1] - 1), (b[0], b[1] - 1), W3, 2)
    block(c, 3, 28, 90, 8, W2, W3, W1)                                         # crossbeam
    for x in (7, 28, 66, 87):
        c.put(x, 31, LAMP)
        c.put(x + 1, 32, W1)
    shingled_roof(c, 2, 93, 9, 25, 13)
    sign(c, kind)
    for x in (4, 91):
        lantern(c, x, 36)
    if kind == "tree":
        ivy(c, rng, 15, 36, 72, 3)
        ivy(c, rng, 82, 36, 66, 3)
        ivy(c, rng, 24, 27, 38, 8)
    else:
        ivy(c, rng, 80, 46, 90, 4)
        ivy(c, rng, 13, 68, 94, 3)
    c.outline(INK)
    return c, [light(x - 48, 48 - 96, 56, (255, 184, 104), 10, 66) for x in (4, 91)]


# ---- The cave openings ------------------------------------------------------------------------------

def mound_shape(w, h, seed):
    noise = Noise(seed)

    def inside(x, y):
        dx = (x + 0.5 - w / 2) / (w / 2 - 4)
        dy = (h - y - 0.5) / (h - 10)
        wobble = (noise.fractal(x, y, 14, 3) - 0.5) * 0.55
        return dx * dx + dy * dy * 1.04 < 1 + wobble
    return inside


def boulders(c, inside, seed):
    cells = Cells(seed, 14, 12)
    noise = Noise(seed + 1)
    for y in range(c.h):
        for x in range(c.w):
            if not inside(x, y):
                continue
            gap, dx, dy, tone = cells.at(x, y, squash=1.2)
            value = 0.42 + (tone - 0.5) * 0.3 + (-dx * 0.7 - dy * 1.2) / 13 + (noise.fractal(x, y, 4, 2) - 0.5) * 0.3
            colour = pick(ROCK[1:], value, x, y, 0.6)
            if gap < 1.2:
                colour = INK if gap < 0.7 else ROCK[0]
            c.put(x, y, colour)


def moss_over(c, inside, seed, depth=7):
    noise = Noise(seed)
    for x in range(c.w):
        top = next((y for y in range(c.h) if inside(x, y)), None)
        if top is None:
            continue
        reach = int((noise.fractal(x, 0, 9, 3) - 0.38) * depth * 2.6) + (x % 5 == 0)
        for k in range(max(0, reach)):
            c.put(x, top + k, MOSS[1] if k < reach - 2 and (x + k) % 3 else MOSS[0])


def root(c, points, thick, thin, seed=1):
    """A knotted root of the world tree along a curve through three points, with rootlets off it."""
    (x0, y0), (x1, y1), (x2, y2) = points
    noise, rng = Noise(seed), random.Random(seed)
    path = []
    for i in range(121):
        t = i / 120
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t * t * x2
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t * t * y2
        x += math.sin(t * 9 + seed) * 1.8 + math.sin(t * 23 + seed * 2) * 0.9
        y += math.cos(t * 11 + seed) * 1.2
        swell = 0.75 + noise.fractal(i, seed, 9, 2) * 0.55
        path.append((x, y, max(0.7, (thick + (thin - thick) * t) * swell)))
    rootlets = []
    for i in range(14, 112, 17):                                           # thin ends hanging off
        x, y, r = path[i]
        px, py, dx = x, y, rng.choice((-1.0, 1.0))
        for step in range(rng.randint(6, 13)):
            rootlets.append((px, py, 1.5 if step < 4 else 0.8))
            px += dx * (0.9 if step < 5 else 0.35)
            py += 0.35 if step < 5 else 1.0
    for x, y, r in rootlets + path:
        c.disc(x, y, r + 1.0, INK)
    for x, y, r in rootlets:
        c.disc(x, y, r, WOOD[1])
        c.put(x, y - 1, WOOD[2])
    for x, y, r in path:
        c.disc(x, y, r, WOOD[1])
    for i, (x, y, r) in enumerate(path):
        c.disc(x - r * 0.42, y - r * 0.42, r * 0.3, WOOD[2])
        c.disc(x + r * 0.45, y + r * 0.45, r * 0.32, WOOD[0])
        if r > 3.0 and (i // 9) % 2 == 0:                                   # grooves in the bark
            c.put(x + math.sin(i * 0.3) * r * 0.3, y + math.cos(i * 0.3) * r * 0.2, WOOD[0])
        if i % 29 == 13 and r > 2.8:                                        # knots
            c.disc(x, y, 1.9, WOOD[0])
            c.disc(x - 0.7, y - 0.7, 0.9, WOOD[2])


def arch_shape(cx, half, height, h, seed, extra=0.0):
    """An opening standing on the bottom row, with an uneven edge."""
    noise = Noise(seed)

    def inside(x, y):
        dx = abs(x + 0.5 - cx) / (half + extra)
        dy = (h - y - 0.5) / (height + extra)
        wobble = (noise.fractal(x, y, 7, 2) - 0.5) * 0.28
        return dy >= 0 and dx ** 2 + dy ** 2.4 < 1 + wobble
    return inside


def toadstools(c, x, base, rng):
    for i, (tall, half) in enumerate(((6, 3), (10, 3), (4, 2))):
        mx = x + i * 5 + rng.randint(-1, 1)
        c.rect(mx, base - tall, 2, tall, ROCK[4])
        c.rect(mx - half + 1, base - tall - 2, half * 2, 2, MOSS[1])
        c.rect(mx - half + 2, base - tall - 3, half * 2 - 2, 1, FOUL)
        c.put(mx - half + 2, base - tall - 2, FOUL)


def loose_stones(c, places):
    for x, size in places:
        block(c, x - size, c.h - size - 2, size * 2, size + 2, ROCK[2], ROCK[4], ROCK[0])


def cave_mouth():
    """The way down: a mossy heap of rock gripped by two great roots, and a sick green light inside."""
    w, h = 112, 96
    c = Canvas(w, h)
    rng = random.Random(12)
    heap = mound_shape(w, h, 31)
    boulders(c, heap, 5)
    moss_over(c, heap, 41)
    mouth = arch_shape(56, 23, 60, h, 17)
    rim = arch_shape(56, 23, 60, h, 17, extra=2.6)
    for y in range(h):
        for x in range(w):
            if rim(x, y) and not mouth(x, y):
                c.put(x, y, INK)
            if mouth(x, y):
                glow = 1 - math.hypot((x - 56) / 19, (y - h + 2) / 34)       # light from somewhere below
                if glow > 0.7 and dither(x, y) > 0.2:
                    colour = MOSS[1]
                elif glow + dither(x, y) * 0.35 > 0.46:
                    colour = MOSS[0]
                elif glow + dither(x, y) * 0.5 > 0.12:
                    colour = ROCK[0]
                else:
                    colour = INK
                c.put(x, y, colour)
    for x, length in ((41, 9), (48, 14), (58, 8), (66, 12), (73, 7)):        # stone teeth
        top = next((y for y in range(h) if mouth(x, y)), None)
        if top is None:
            continue
        for k in range(length):
            half = max(0, round(3.2 * (1 - k / length)))
            for dx in range(-half, half + 1):
                c.put(x + dx, top + k, ROCK[3] if dx < 0 else ROCK[1])
            c.put(x - half - 1, top + k, INK)
            c.put(x + half + 1, top + k, INK)
        c.put(x, top + length, ROCK[2])
    root(c, ((5, 99), (0, 12), (70, 20)), 7.5, 1.8, seed=3)
    root(c, ((108, 99), (114, 30), (46, 10)), 6.5, 1.4, seed=8)
    root(c, ((10, 52), (30, 50), (22, 84)), 3.0, 1.0, seed=5)
    root(c, ((100, 60), (82, 52), (88, 80)), 2.6, 0.9, seed=11)
    for x in range(36, 80, 5):                                                 # tendrils over the opening
        top = next((y for y in range(h) if mouth(x, y)), None)
        if top is None:
            continue
        for k in range(rng.randint(3, 13)):
            c.put(x + (k // 4) % 2, top + k - 2, MOSS[1] if k % 5 == 4 else MOSS[0])
    toadstools(c, 8, h, rng)
    toadstools(c, 91, h, rng)
    loose_stones(c, ((28, 5), (35, 3), (79, 4), (86, 6)))
    c.outline(INK)
    lights = [light(0, -16, 50, FOUL, 36, 34), light(-42, -8, 24, FOUL, 8, 26), light(42, -8, 24, FOUL, 8, 26)]
    return c, lights


SKY = [(34, 56, 100), (58, 92, 142)]
FAR, PINE, MOON = ROCK[4], (14, 34, 46), (236, 240, 226)


def cave_exit():
    """The way back up: the same rock, and through it the night over the forest."""
    w, h = 112, 96
    c = Canvas(w, h)
    heap = mound_shape(w, h, 77)
    boulders(c, heap, 9)
    mouth = arch_shape(56, 24, 64, h, 19)
    rim = arch_shape(56, 24, 64, h, 19, extra=2.8)
    for y in range(h):
        for x in range(w):
            if rim(x, y) and not mouth(x, y):
                c.put(x, y, INK)
            if not mouth(x, y):
                continue
            colour = SKY[1] if (y - 34) / 40 + dither(x, y) * 0.5 > 0.45 else SKY[0]
            ridge = 66 + math.sin(x * 0.17) * 6 + math.sin(x * 0.45 + 1) * 3
            if y > ridge:
                colour = FAR if y < ridge + 3 else SKY[1]
            if hashed(x, y) % 67 == 0 and y < ridge - 6:
                colour = MOON
            if math.hypot(x - 66, y - 52) < 6.5:
                colour = MOON if math.hypot(x - 69, y - 50) > 4.8 else SKY[1]
            c.put(x, y, colour)
    for x, top, wide in ((36, 60, 6), (45, 72, 5), (58, 75, 4), (70, 66, 6), (78, 74, 4)):    # pines
        for k in range(h - top):
            half = int(min(wide + 3, (k % 9) * 0.5 + k * 0.17))
            for dx in range(-half, half + 1):
                if mouth(x + dx, top + k):
                    c.put(x + dx, top + k, PINE)
    for y in range(88, h):
        for x in range(w):
            if mouth(x, y):
                c.put(x, y, PINE)
    moss_over(c, heap, 43, depth=4)
    root(c, ((8, 99), (6, 22), (56, 15)), 6.0, 1.3, seed=21)
    root(c, ((105, 99), (106, 52), (72, 24)), 4.4, 1.1, seed=14)
    loose_stones(c, ((25, 4), (89, 5)))
    c.outline(INK)
    return c, [light(0, -36, 88, MOONLIGHT, 0, 60), light(0, -6, 44, MOONLIGHT, 0, 34)]


def eyes():
    """Eight frames of 14 x 6: two small lights that wait in the dark and now and then blink."""
    sheet = Canvas(14 * 8, 6)
    for frame in range(8):
        if frame == 6:
            continue
        for x, slant in ((1, 0), (9, 2)):
            sheet.rect(frame * 14 + x, 2, 3, 2, FOUL)
            sheet.put(frame * 14 + x + 1, 2, (236, 255, 220))
            sheet.put(frame * 14 + x + slant, 1, MOSS[1])
    return sheet


def main():
    points = {}
    for name, make in (("gate_to_forest", lambda: gate("tree")), ("gate_to_town", lambda: gate("house")),
                       ("cave_mouth", cave_mouth), ("cave_exit", cave_exit)):
        picture, points[name] = make()
        picture.save(name)
    eyes().save("eyes")
    path = ROOT / "tools" / "content" / "gate_points.json"
    path.write_text(json.dumps(points, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
