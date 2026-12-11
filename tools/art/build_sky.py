"""The night sky over the town and the forest: stars and moon, drifting clouds and the world tree far off.

    python tools/art/build_sky.py

Writes into content/world/assets (each at most 15 colours):
    sky_night.png    384 x 224, fixed behind everything
    clouds.png       768 x 80, thin moonlit clouds that drift
    world_tree.png   448 x 200, the great tree the world is climbing, seen from its roots

All art is original.
"""
import math
import random

from pixels import Canvas, Noise, dither, pick

SKY = [(8, 12, 28), (13, 19, 42), (20, 27, 56), (30, 39, 73), (46, 56, 94)]
STAR = [(66, 78, 122), (132, 152, 198), (232, 238, 255)]
MOON = [(150, 168, 208), (192, 206, 236), (232, 238, 250)]
HAZE = (62, 76, 118)

MOON_AT = (82, 47)                                  # on the left: the mountains are lit from that side
MOON_R = 13


def sky():
    w, h = 384, 224
    p = Canvas(w, h)
    cloud = Noise(2)
    rng = random.Random(1)
    # Bands from deep night overhead to a paler horizon, dithered where they meet.
    stops = (0, 34, 74, 126, 176)
    for y in range(h):
        for x in range(w):
            band = max(i for i, stop in enumerate(stops) if y >= stop)
            if band + 1 < len(stops) and stops[band + 1] - y <= 14:
                if (stops[band + 1] - y) / 14 - 0.5 < dither(x, y):
                    band += 1
            colour = SKY[band]
            # A faint river of far stars running up to the left.
            across = (y - (150 - x * 0.58)) / 30
            if abs(across) < 1.6 and band < 3:
                thick = (1 - abs(across) / 1.6) * (cloud.fractal(x, y, 16, 4) - 0.34) * 2.4
                if thick > 0.5 + dither(x, y) * 0.9:
                    colour = SKY[band + 1]
            p.put(x, y, colour)
    for _ in range(420):                                   # the star river itself
        x = rng.randrange(w)
        y = int(150 - x * 0.58 + rng.gauss(0, 20))
        if 0 <= y < 130:
            p.put(x, y, STAR[0] if rng.random() < 0.86 else STAR[1])
    for _ in range(190):
        x, y = rng.randrange(w), int(rng.random() ** 1.3 * 160)
        roll = rng.random()
        p.put(x, y, STAR[0] if roll < 0.72 else STAR[1] if roll < 0.95 else STAR[2])
    for x, y in ((46, 52), (150, 18), (214, 66), (262, 14), (368, 98), (92, 96), (188, 104)):
        p.put(x, y, STAR[2])
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p.put(x + dx, y + dy, STAR[1])
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            p.put(x + dx, y + dy, STAR[0])
    # The moon: two dithered rings of glow, then the disc with its seas and craters.
    mx, my = MOON_AT
    for y in range(my - 46, my + 47):
        for x in range(mx - 46, mx + 47):
            d = math.hypot(x + 0.5 - mx, y + 0.5 - my)
            under = p.get(x, y)
            if under is None or d <= MOON_R:
                continue
            level = SKY.index(under) if under in SKY else None
            if d < MOON_R + 6 and (MOON_R + 6 - d) / 6 + 0.45 > dither(x, y) + 0.5:
                p.put(x, y, HAZE)
            elif d < MOON_R + 28 and level is not None and (MOON_R + 28 - d) / 22 > dither(x, y) + 0.5:
                p.put(x, y, SKY[min(len(SKY) - 1, level + 1)])
    marks = Noise(3)
    for y in range(my - MOON_R - 1, my + MOON_R + 2):
        for x in range(mx - MOON_R - 1, mx + MOON_R + 2):
            dx, dy = x + 0.5 - mx, y + 0.5 - my
            if math.hypot(dx, dy) > MOON_R:
                continue
            lit = 0.74 + (-dx - dy) / MOON_R * 0.34 - (math.hypot(dx, dy) / MOON_R) ** 6 * 0.35
            lit -= max(0.0, marks.fractal(x, y, 8, 3) - 0.52) * 2.2
            p.put(x, y, pick(MOON, lit, x, y, 0.6))
    for cx, cy, r in ((-4, -3, 2.8), (3, 4, 2.2), (5, -5, 1.4), (-3, 6, 1.2)):
        p.disc(mx + cx, my + cy, r, MOON[0])
        p.disc(mx + cx + 0.7, my + cy + 0.7, r * 0.6, MOON[1])
    p.save("sky_night")


def clouds():
    w, h = 768, 80
    p = Canvas(w, h, wrap_x=True)
    body = [(24, 30, 60), (34, 42, 76), (52, 64, 102), (92, 108, 154)]
    rng = random.Random(11)
    ragged = Noise(12)

    def cloud(cx, base, length, tall):
        """Billows heaped on a flat base, with wisps trailing from both ends."""
        mask = set()

        def puff(x, y, r, stretch):
            for yy in range(int(y - r) - 1, base + 3):
                for xx in range(int(x - r * stretch) - 1, int(x + r * stretch) + 2):
                    if ((xx + 0.5 - x) / (r * stretch)) ** 2 + ((yy + 0.5 - y) / r) ** 2 <= 1:
                        if yy <= base + (ragged.fractal(xx, base * 7, 16, 3, w) - 0.5) * 5:
                            mask.add((xx % w, yy))

        count = max(3, int(length / (tall * 1.1)))
        for i in range(count):
            t = i / (count - 1)
            swell = 0.35 + 0.65 * math.sin(math.pi * (0.1 + 0.8 * t))
            r = tall * swell * rng.uniform(0.5, 1.1)
            x = cx - length / 2 + length * t + rng.uniform(-4, 4)
            puff(x, base - r * 0.4, r, 1.5)
            for _ in range(2):                               # smaller heads on each billow
                dx = rng.uniform(-r, r)
                puff(x + dx, base - r * 0.4 - r * rng.uniform(0.5, 0.9), r * rng.uniform(0.3, 0.45), 1.2)
        for end in (-1, 1):
            x = cx + end * (length / 2 + tall)
            for line in range(2):
                reach, y = rng.randint(8, 22), base - line * 3 - rng.randint(0, 1)
                start = int(x - end * rng.randint(6, 14))
                for step in range(reach):
                    if 1 - step / reach > dither(start + end * step, y) + 0.45:
                        mask.add(((start + end * step) % w, y))
                        if step < reach * 0.4:
                            mask.add(((start + end * step) % w, y + 1))

        def inside(x, y):
            return (x % w, y) in mask

        for x, y in mask:
            if not inside(x - 1, y - 2):                    # moonlit on top and to the left
                colour = body[3] if not inside(x, y - 1) else body[2]
            elif not inside(x - 3, y - 5):
                colour = body[2] if dither(x, y) > -0.15 else body[1]
            elif not inside(x + 1, y + 3):
                colour = body[0]
            else:
                colour = pick(body[:3], 0.45 + (ragged.fractal(x, y * 3, 16, 3, w) - 0.5) * 1.4, x, y, 0.6)
            if inside(x, y - 1) or inside(x - 1, y) or inside(x + 1, y):
                p.put(x, y, colour)

    for cx, base, length, tall in ((70, 30, 90, 10), (300, 62, 70, 7), (428, 20, 46, 6), (590, 48, 120, 11),
                                   (196, 74, 52, 5), (704, 70, 38, 5)):
        cloud(cx, base, length, tall)
    p.save("clouds")


def world_tree():
    """Seen from far below: the trunk climbs out of sight and its boughs fill the upper sky, half bare."""
    w, h = 448, 200
    p = Canvas(w, h)
    bark = [(21, 24, 52), (28, 31, 64), (37, 41, 80), (54, 62, 108)]
    rim = (88, 106, 152)
    leaf = [(18, 30, 52), (27, 45, 70), (46, 72, 98)]
    sap, lamp = (62, 112, 124), (214, 160, 104)
    grain = Noise(21)
    rng = random.Random(22)

    def curve(points, radii, seed):
        """A tapering limb along a Catmull-Rom path, lit from the right."""
        samples = []
        for i in range(len(points) - 1):
            p0, p1 = points[max(0, i - 1)], points[i]
            p2, p3 = points[i + 1], points[min(len(points) - 1, i + 2)]
            steps = int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) * 1.6) + 2
            for s in range(steps):
                t = s / steps
                pos = [0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t
                              + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)]
                samples.append((pos[0], pos[1], radii[i] + (radii[i + 1] - radii[i]) * t))
        travelled = 0.0
        for i, (x, y, r) in enumerate(samples):
            nx, ny = samples[min(len(samples) - 1, i + 1)][0] - x, samples[min(len(samples) - 1, i + 1)][1] - y
            if i + 1 == len(samples):
                nx, ny = x - samples[i - 1][0], y - samples[i - 1][1]
            travelled += math.hypot(nx, ny)
            length = math.hypot(nx, ny) or 1.0
            nx, ny = -ny / length, nx / length
            if nx < 0:
                nx, ny = -nx, -ny
            for k in range(int(-r * 2), int(r * 2) + 1):
                off = k / 2
                u = off / max(r, 0.5)
                px, py = x + nx * off, y + ny * off
                furrow = grain.fractal(off * 3 + seed * 61, travelled, 16, 2) - 0.5
                value = 0.45 + u * 0.28 - (0.3 if furrow > 0.09 else 0) + (0.14 if furrow < -0.12 else 0)
                colour = pick(bark[:3], value, px, py, 0.5)
                if u > 1 - 1.6 / max(r, 1) and r > 2:
                    colour = rim if furrow < 0.09 else bark[3]
                elif u > 1 - 4 / max(r, 1) and r > 6 and furrow < 0.05:
                    colour = bark[3] if dither(px, py) > -0.1 else bark[2]
                p.put(px, py, colour)

    def foliage(cx, cy, rx, ry, count):
        """A ragged cloud of leaves."""
        for _ in range(count):
            a, d = rng.uniform(0, math.tau), rng.random() ** 0.6
            x, y = cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d
            size = rng.uniform(2.2, 4.6)
            p.ellipse(x, y, size, size * 0.7, leaf[0])
            p.ellipse(x + 0.8, y - 0.9, size * 0.7, size * 0.45, leaf[1])
            if rng.random() < 0.3 and (x - cx) / rx - (y - cy) / ry > 0.1:
                p.put(x + size * 0.5, y - size * 0.5, leaf[2])
                p.put(x + size * 0.5 - 1, y - size * 0.5, leaf[2])

    cx = 150
    # Leaves behind the boughs first.
    for x, y, rx, ry, n in ((cx - 102, 6, 46, 18, 76), (cx - 46, -4, 52, 18, 76), (cx + 48, -4, 50, 20, 86),
                            (cx + 112, 8, 40, 18, 62), (cx - 138, 32, 24, 12, 26)):
        foliage(x, y, rx, ry, n)
    # Great roots spreading at the foot, then the trunk and its boughs.
    curve([(cx - 26, 122), (cx - 50, 162), (cx - 90, 186), (cx - 138, 204)], [25, 18, 13, 8], 1)
    curve([(cx + 26, 126), (cx + 54, 164), (cx + 94, 188), (cx + 142, 206)], [25, 18, 13, 8], 2)
    curve([(cx - 5, 150), (cx - 26, 184), (cx - 34, 210)], [21, 15, 12], 3)
    curve([(cx + 2, 214), (cx - 4, 166), (cx - 7, 116), (cx + 4, 70), (cx, 38)], [62, 48, 41, 38, 40], 4)
    curve([(cx - 16, 56), (cx - 42, 32), (cx - 76, 18), (cx - 98, -6)], [24, 17, 12, 7], 5)
    curve([(cx + 14, 52), (cx + 46, 30), (cx + 62, 10), (cx + 68, -14)], [25, 17, 13, 9], 6)
    curve([(cx - 2, 44), (cx - 12, 22), (cx + 3, 2), (cx - 6, -18)], [22, 14, 11, 9], 7)
    curve([(cx - 46, 30), (cx - 86, 40), (cx - 114, 30), (cx - 146, 36)], [10, 6.5, 4, 1.5], 8)
    curve([(cx + 50, 28), (cx + 86, 30), (cx + 112, 14), (cx + 144, 10)], [11, 7, 4.5, 2], 9)
    curve([(cx - 80, 18), (cx - 108, 10), (cx - 124, -6)], [6, 3.5, 1.5], 10)
    curve([(cx + 62, 12), (cx + 92, 4), (cx + 100, -10)], [6, 4, 2], 11)
    curve([(cx + 28, 92), (cx + 62, 78), (cx + 76, 60), (cx + 104, 56)], [10, 6, 3.5, 1], 12)
    curve([(cx - 30, 100), (cx - 62, 86), (cx - 72, 66)], [9, 5, 1.2], 13)
    for x, y, dx in ((cx + 112, 14, 10), (cx - 114, 30, -9), (cx + 76, 60, 8), (cx - 72, 66, -7),
                     (cx + 86, 30, 5), (cx - 86, 40, -6)):                       # bare twigs: the tree is tired
        curve([(x, y), (x + dx, y - 12), (x + dx * 1.5, y - 22)], [2, 1.2, 0.5], 14)
    for x, y, rx, ry, n in ((cx - 72, -2, 28, 12, 32), (cx + 20, -8, 34, 12, 38), (cx + 136, 4, 22, 12, 22),
                            (cx + 80, 0, 24, 10, 22)):
        foliage(x, y, rx, ry, n)
    # Far-off windows of the villages built on the trunk, and faint veins of sap.
    for x, y in ((cx - 18, 96), (cx - 13, 98), (cx - 16, 103), (cx + 15, 62), (cx + 20, 65), (cx - 4, 38),
                 (cx - 1, 41), (cx + 3, 132), (cx + 8, 133), (cx + 58, 22), (cx - 60, 24), (cx + 22, 66)):
        p.put(x, y, lamp)
        p.put(x, y + 1, bark[0])
    for start_x, start_y, length in ((cx + 14, 150, 54), (cx - 22, 92, 46), (cx + 8, 56, 30)):
        x = start_x
        for y in range(start_y, start_y - length, -1):
            if rng.random() < 0.45:
                x += rng.choice((-1, 1))
            if p.get(x, y) in bark and rng.random() < 0.72:
                p.put(x, y, sap)
            if rng.random() < 0.08:                           # a short side vein
                side, bx, by = rng.choice((-1, 1)), x, y
                for _ in range(rng.randint(3, 7)):
                    bx, by = bx + side, by - (rng.random() < 0.5)
                    if p.get(bx, by) in bark and rng.random() < 0.6:
                        p.put(bx, by, sap)
    # Mist swallows the foot of the tree.
    mist = Noise(23)
    for y in range(118, h):
        for x in range(w):
            if p.get(x, y) is None:
                continue
            thick = (y - 118) / 70 + (mist.fractal(x, y * 4, 64, 3) - 0.5) * 1.4
            if thick > 0.55 + dither(x, y):
                p.put(x, y, SKY[3] if y < 160 else SKY[4])
    p.flipped().save("world_tree")                  # drawn lit from the right, so mirrored to face the moon


def main():
    sky()
    clouds()
    world_tree()


if __name__ == "__main__":
    main()
