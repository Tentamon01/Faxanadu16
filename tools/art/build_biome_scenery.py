"""Skies and backdrops for the four upper biomes, each its own place rather than a recolour of the forest.

    python tools/art/build_biome_scenery.py

    lower_trunk   the inside of the great trunk: tall bark ribs, hanging ropes and lanterns, teal light and water
    branches      a dusk sky with a low sun, floating islets, a vast limb with leaves, wind-bent grass
    high_boughs   aurora over icy peaks, a snowy pine forest, frosted shrubs
    crown         a violet sky with a ringed moon, a far city of spires, a colossal colonnade with arches

Each biome writes content/world/assets/<biome>_<layer>.png for the layers sky, far, near, mist, front, beams (and
clouds for branches). The layer list that uses them is in tools/content/biomes.py.

Needs Pillow. The output is the same on every run. All art is original.
"""
import math
import random

from PIL import Image

from pixels import Canvas, Noise, dither

W = 768


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def gradient_sky(stops, w=384, h=224):
    c = Canvas(w, h)
    for y in range(h):
        t = y / (h - 1)
        for i in range(len(stops) - 1):
            (t0, a), (t1, b) = stops[i], stops[i + 1]
            if t0 <= t <= t1:
                base = mix(a, b, (t - t0) / max(1e-6, t1 - t0))
                break
        for x in range(w):
            d = dither(x, y) * 10
            c.put(x, y, tuple(max(0, min(255, int(round((v + d) / 10)) * 10)) for v in base))
    return c


def stars(c, seed, count, ymax, colour=(230, 236, 255)):
    rng = random.Random(seed)
    for _ in range(count):
        x, y = rng.randrange(c.w), rng.randrange(ymax)
        c.put(x, y, colour if rng.random() < 0.7 else mix(colour, (80, 90, 140), 0.5))
        if rng.random() < 0.08:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.put(x + dx, y + dy, mix(colour, (40, 50, 100), 0.5))


def lighten(c, x, y, colour, amount):
    old = c.get(x, y)
    if old and amount > 0:
        c.put(x, y, tuple(int(old[i] + (colour[i] - old[i]) * min(1, amount)) for i in range(3)))


def glow_disc(c, cx, cy, radius, halo, colour, strength=0.55):
    for y in range(int(cy - radius * 3), int(cy + radius * 3)):
        for x in range(int(cx - radius * 3), int(cx + radius * 3)):
            d = math.hypot(x - cx, y - cy)
            if d > radius:
                lighten(c, x, y, halo, (1 - min(1, (d - radius) / (radius * 2))) ** 2 * strength)
    c.disc(cx, cy, radius, colour)


def profile(noise, width, cell, octaves=3):
    return lambda x: noise.fractal(x, 3.0, cell, octaves, width=width)


def silhouette(c, top_of, bottom, shade):
    """Fills each column from its top down to `bottom`; shade(x, y, depth) picks the colour."""
    for x in range(c.w):
        top = int(top_of(x))
        for y in range(max(0, top), bottom):
            c.put(x, y, shade(x, y, y - top))


def blobs(c, seed, count, rx, ry, colours, ymin, ymax):
    rng = random.Random(seed)
    for _ in range(count):
        x, y = rng.randrange(c.w), rng.randrange(ymin, ymax)
        a, b = rng.uniform(rx * 0.5, rx), rng.uniform(ry * 0.5, ry)
        for dx in (-c.w, 0, c.w):
            for i, colour in enumerate(colours):
                c.ellipse(x + dx, y, a * (1 - i * 0.25), b * (1 - i * 0.25), colour)


# ------------------------------------------------------------------ lower trunk


def lower_trunk():
    out = {}
    sky = gradient_sky([(0, (3, 12, 20)), (0.5, (10, 40, 52)), (1, (26, 88, 92))])
    for y in range(0, 150):                              # light rippling through water far above
        for x in range(sky.w):
            v = math.sin(x / 7 + math.sin(y / 11) * 2) + math.sin(x / 13 - y / 9) + math.sin((x + y) / 17)
            if v > 2.0:
                lighten(sky, x, y, (120, 220, 200), 0.28 * (1 - y / 150))
    out["sky"] = sky

    far = Canvas(W, 224, wrap_x=True)
    rng = random.Random(1)
    x = 0
    n = Noise(11)
    while x < W:
        width = rng.randint(34, 70)
        gap = rng.randint(28, 90)
        for dx in range(width):
            edge = dx < 3
            shadow = dx > width - 6
            for y in range(224):
                furrow = n.at((x + dx) / 2.6, y / 40)
                colour = (6, 22, 28) if shadow else (30, 80, 76) if edge else (12, 38, 42) if furrow > 0.4 else (9, 30, 36)
                far.put(x + dx, y, colour)
        x += width + gap
    out["far"] = far

    near = Canvas(W, 224, wrap_x=True)
    rng = random.Random(2)
    for i in range(18):                                  # hanging ropes and roots, some with lanterns
        x, length = rng.randrange(W), rng.randint(60, 200)
        width = rng.choice((1, 2, 2, 3))
        for y in range(length):
            sway = round(math.sin(y / 18 + i) * 1.4)
            for k in range(width):
                near.put(x + sway + k, y, (36, 96, 84) if k == 0 else (6, 22, 24))
        if rng.random() < 0.35:
            lx, ly = x + round(math.sin(length / 18 + i) * 1.4), length
            near.rect(lx - 3, ly, 7, 8, (6, 20, 22))
            near.rect(lx - 2, ly + 1, 5, 6, (240, 184, 92))
            near.rect(lx - 1, ly + 2, 3, 3, (255, 236, 170))
    for i in range(7):                                   # nets sagging between two points
        x0, x1 = rng.randrange(W), 0
        x1 = x0 + rng.randint(80, 160)
        y0 = rng.randint(16, 70)
        for s in range(x1 - x0):
            sag = math.sin(s / (x1 - x0) * math.pi) * rng.choice((12, 14, 18))
            near.put(x0 + s, y0 + sag, (34, 92, 80))
            near.put(x0 + s, y0 + sag + 1, (6, 22, 24))
            if s % 8 == 0:
                for k in range(8):
                    near.put(x0 + s, y0 + sag + k, (6, 22, 24))
    out["near"] = near

    mist = Canvas(W, 56, wrap_x=True)
    blobs(mist, 3, 14, 70, 14, [(6, 22, 24), (10, 34, 34), (14, 48, 46)], 14, 46)
    out["mist"] = mist

    beams = Canvas(W, 224, wrap_x=True)
    for x in range(W):
        for y in range(224):
            phase = (x + y * 0.55) % 128
            if phase < 12 or 44 < phase < 52:
                strength = 1 - y / 224
                if strength > 0.12:
                    k = int(26 * strength)
                    beams.put(x, y, (k, int(k * 2.2), int(k * 2.0)))
    out["beams"] = beams

    front = Canvas(W, 56, wrap_x=True)
    rng = random.Random(5)
    for _ in range(60):
        x, h = rng.randrange(W), rng.randint(16, 54)
        lean = rng.uniform(-0.4, 0.4)
        for s in range(h):
            front.put(x + lean * s, 55 - s, (3, 14, 16))
            if s > h - 12:
                front.put(x + lean * s + 1, 55 - s, (3, 14, 16))
        front.rect(x + lean * h - 1, 54 - h, 3, 7, (60, 38, 28)) if rng.random() < 0.4 else None
    out["front"] = front
    return out


# ---------------------------------------------------------------------- branches


def branches():
    out = {}
    sky = gradient_sky([(0, (24, 16, 56)), (0.4, (96, 40, 88)), (0.7, (214, 96, 92)), (0.88, (255, 186, 120)),
                        (1, (255, 214, 150))])
    glow_disc(sky, 280, 150, 20, (255, 200, 130), (255, 236, 170))
    for y in range(158, 224):                            # the sun's road across the haze below
        for x in range(sky.w):
            if abs(x - 280) < 30 - (y - 158) // 3 and (y + x) % 5 == 0:
                lighten(sky, x, y, (255, 230, 170), 0.5)
    stars(sky, 3, 40, 60, (255, 230, 220))
    out["sky"] = sky

    clouds = Canvas(W, 72, wrap_x=True)
    rng = random.Random(6)
    for _ in range(11):
        x, y = rng.randrange(W), rng.randrange(8, 60)
        rx, ry = rng.randint(40, 100), rng.randint(3, 6)
        for dx in (-W, 0, W):
            clouds.ellipse(x + dx, y, rx, ry, (116, 56, 98))
            clouds.ellipse(x + dx, y + 1, rx - 2, ry - 1, (150, 74, 106))
            clouds.ellipse(x + dx, y + ry - 1, rx * 0.8, 1.2, (250, 150, 110))
    out["clouds"] = clouds

    far = Canvas(W, 180, wrap_x=True)
    n = Noise(12)
    top = profile(n, W, 96)
    silhouette(far, lambda x: 90 + top(x) * 50, 180,
               lambda x, y, d: (178, 84, 100) if d < 2 else (120, 58, 92) if d < 30 else (98, 46, 84))
    rng = random.Random(7)
    for _ in range(7):                                   # floating islets with hanging rock and tufted tops
        x, y = rng.randrange(W), rng.randint(14, 64)
        rx = rng.randint(14, 30)
        for dx in (-W, 0, W):
            for k in range(rx * 2):
                depth = int((1 - abs(k - rx) / rx) * rx * 0.9)
                for yy in range(depth):
                    far.put(x + dx - rx + k, y + 3 + yy, (84, 40, 76) if yy < depth - 3 else (60, 28, 62))
                far.put(x + dx - rx + k, y + 2, (170, 130, 80))
                far.put(x + dx - rx + k, y + 1, (214, 170, 100) if k % 3 else (170, 130, 80))
    out["far"] = far

    near = Canvas(W, 224, wrap_x=True)
    rng = random.Random(8)
    for x in range(W):                                   # one huge limb winds across the view
        mid = 78 + math.sin(x / W * math.tau * 2) * 16 + math.sin(x / W * math.tau * 5) * 5
        half = 17 + math.sin(x / W * math.tau * 3) * 4
        for y in range(int(mid - half), int(mid + half)):
            t = (y - (mid - half)) / (2 * half)
            ridge = (x * 3 + y // 3 * 7) % 11 < 2
            near.put(x, y, (150, 82, 70) if t < 0.12 else (84, 40, 56) if t < 0.7 else (46, 22, 46))
            if ridge and 0.12 < t < 0.9:
                near.put(x, y, (62, 30, 50))
    for _ in range(16):                                  # twigs rise from it and carry leaf clusters
        x = rng.randrange(W)
        mid = 78 + math.sin(x / W * math.tau * 2) * 16 + math.sin(x / W * math.tau * 5) * 5
        h = rng.randint(18, 44)
        for s in range(h):
            near.put(x + s * 0.2, mid - 15 - s, (62, 30, 50))
        for k in range(rng.randint(5, 9)):
            lx, ly = x + rng.randint(-14, 14), mid - 15 - h + rng.randint(-10, 8)
            near.ellipse(lx, ly, 6, 3, (96, 92, 44))
            near.ellipse(lx - 1, ly - 1, 4, 1.8, (170, 150, 70))
    for _ in range(9):                                   # rope hanging from the limb, with a plank bridge piece
        x = rng.randrange(W)
        mid = 78 + math.sin(x / W * math.tau * 2) * 16 + math.sin(x / W * math.tau * 5) * 5
        for y in range(int(mid + 14), int(mid + 14 + rng.randint(30, 120))):
            near.put(x, y, (214, 180, 130))
            near.put(x + 1, y, (60, 30, 40))
    out["near"] = near

    mist = Canvas(W, 56, wrap_x=True)
    blobs(mist, 4, 14, 80, 12, [(26, 14, 12), (40, 22, 16), (58, 32, 20)], 14, 46)
    out["mist"] = mist

    beams = Canvas(W, 224, wrap_x=True)
    for x in range(W):
        for y in range(224):
            phase = (x - y * 0.8) % 150
            if phase < 16 or 60 < phase < 66:
                k = int(34 * (1 - y / 224))
                if k > 3:
                    beams.put(x, y, (k, int(k * 0.62), int(k * 0.3)))
    out["beams"] = beams

    front = Canvas(W, 56, wrap_x=True)
    rng = random.Random(9)
    for _ in range(90):                                  # grass leaning with the wind
        x, h = rng.randrange(W), rng.randint(10, 34)
        for s in range(h):
            front.put(x + (s * s) / (h * 2.2), 55 - s, (30, 12, 30))
            front.put(x + (s * s) / (h * 2.2) + 1, 55 - s, (30, 12, 30))
    for x in (110, 420, 640):                            # pennant poles
        for s in range(52):
            front.put(x, 55 - s, (30, 12, 30))
        for k in range(14):
            front.put(x + 1 + k, 4 + round(math.sin(k * 0.8) * 1.2) + k // 6, (170, 40, 70))
            front.put(x + 1 + k, 5 + round(math.sin(k * 0.8) * 1.2) + k // 6, (170, 40, 70))
    out["front"] = front
    return out


# -------------------------------------------------------------------- high boughs


def high_boughs():
    out = {}
    sky = gradient_sky([(0, (4, 8, 26)), (0.45, (14, 34, 84)), (0.8, (44, 96, 150)), (1, (120, 170, 204))])
    stars(sky, 5, 120, 130)
    glow_disc(sky, 96, 44, 10, (170, 200, 255), (214, 232, 255), 0.4)
    for ribbon, (base, colour) in enumerate(((52, (60, 255, 170)), (84, (80, 200, 255)), (30, (150, 120, 255)))):
        for x in range(sky.w):
            top = base + math.sin(x / 38 + ribbon * 2) * 14 + math.sin(x / 15 + ribbon) * 4
            length = 40 + math.sin(x / 21 + ribbon * 3) * 16
            for y in range(int(top), int(top + length)):
                lighten(sky, x, y, colour, (1 - (y - top) / length) ** 1.7 * 0.55)
    out["sky"] = sky

    far = Canvas(W, 150, wrap_x=True)
    n = Noise(13)
    sharp = lambda x: abs(n.fractal(x, 3.0, 70, 4, width=W) - 0.5) * 2
    silhouette(far, lambda x: 150 - 30 - sharp(x) * 110, 150,
               lambda x, y, d: (240, 248, 255) if d < 4 else (186, 214, 240) if d < 14 and (x + y) % 3 else
               (52, 84, 144) if (x // 3 + d // 2) % 4 else (38, 64, 118))
    out["far"] = far

    near = Canvas(W, 168, wrap_x=True)
    rng = random.Random(10)
    trees = sorted((rng.randrange(W), rng.randint(40, 84), rng.random()) for _ in range(34))
    for x, h, tone in trees:
        base = 150 + round(tone * 14)
        body = (12, 40, 54) if tone < 0.5 else (18, 56, 68)
        for tier in range(5):
            top = base - h + tier * h // 5.2
            half = 5 + tier * h // 14
            for yy in range(int(top), int(top + h // 4)):
                spread = half * (yy - top) / max(1, h // 4)
                for dx in range(-int(spread), int(spread) + 1):
                    edge = abs(dx) > spread - 1.5
                    snow = yy > top + h // 4 - 3 and abs(dx) < spread - 1
                    near.put(x + dx, yy, (190, 216, 240) if snow and tier < 4 else body if not edge else (8, 28, 42))
        for yy in range(base - 4, base + 14):
            near.put(x, yy, (40, 30, 46))
    out["near"] = near

    mist = Canvas(W, 56, wrap_x=True)
    blobs(mist, 6, 14, 80, 12, [(14, 24, 40), (24, 40, 60), (40, 60, 80)], 14, 46)
    out["mist"] = mist

    beams = Canvas(W, 224, wrap_x=True)
    rng = random.Random(11)
    for _ in range(26):                                  # a faint aurora curtain falling in streaks
        x, h = rng.randrange(W), rng.randint(60, 190)
        for y in range(h):
            k = int(40 * (1 - y / h) ** 1.5 * (0.5 + 0.5 * math.sin(y / 9 + x)))
            if k > 3:
                for dx in range(2):
                    beams.put(x + dx, y, (int(k * 0.3), k, int(k * 0.7)))
    out["beams"] = beams

    front = Canvas(W, 56, wrap_x=True)
    rng = random.Random(12)
    for _ in range(40):                                  # frosted shrubs and bare twigs
        x, h = rng.randrange(W), rng.randint(14, 44)
        for s in range(h):
            front.put(x + math.sin(s / 6 + x) * 1.5, 55 - s, (6, 14, 30))
            if s % 7 == 3:
                for k in range(1, 5):
                    front.put(x + k * (1 if x % 2 else -1), 55 - s - k // 2, (6, 14, 30))
        for k in range(-5, 6):
            front.put(x + k, 55 - h, (200, 224, 246))
            if abs(k) < 4:
                front.put(x + k, 54 - h, (255, 255, 255))
    out["front"] = front
    return out


# ------------------------------------------------------------------------ crown


def crown():
    out = {}
    sky = gradient_sky([(0, (6, 2, 26)), (0.35, (40, 14, 80)), (0.7, (110, 40, 120)), (0.9, (214, 110, 150)),
                        (1, (250, 180, 160))])
    stars(sky, 7, 110, 140, (255, 236, 250))
    glow_disc(sky, 290, 70, 26, (200, 150, 255), (250, 236, 250), 0.45)
    for k in range(-34, 35):                            # craters, then the ring crossing in front
        pass
    for cx, cy, r in ((282, 62, 5), (298, 78, 4), (292, 56, 3)):
        sky.disc(cx, cy, r, (214, 196, 236))
    for a in range(0, 360):
        x = 290 + math.cos(math.radians(a)) * 52
        y = 70 + math.sin(math.radians(a)) * 9
        front = math.sin(math.radians(a)) > 0
        if front or abs(x - 290) > 26:
            sky.put(x, y, (236, 190, 255))
            sky.put(x, y + 1, (150, 90, 200))
    out["sky"] = sky

    far = Canvas(W, 170, wrap_x=True)
    rng = random.Random(14)
    x = 0
    while x < W:
        width = rng.randint(12, 30)
        height = rng.randint(36, 100)
        kind = rng.choice(("spire", "dome", "flat"))
        body = (58, 28, 94)
        for dx in range(width):
            for y in range(170 - height, 170):
                far.put(x + dx, y, body if dx > 2 else (96, 52, 132))
        mid = x + width / 2
        if kind == "spire":
            far.polygon([(x - 2, 170 - height), (mid, 170 - height - 36), (x + width + 2, 170 - height)], (74, 36, 112))
        elif kind == "dome":
            far.ellipse(mid, 170 - height, width / 2 + 2, width / 2.4, (74, 36, 112))
            far.ellipse(mid - 2, 170 - height - 1, width / 4, 2, (214, 150, 80))
        for _ in range(width * height // 70):
            far.put(x + rng.randrange(2, width), rng.randrange(170 - height + 6, 168), (250, 214, 110))
        x += width + rng.randint(-4, 8)
    out["far"] = far

    near = Canvas(W, 224, wrap_x=True)
    spacing, col_w = 192, 36
    for k in range(W // spacing):
        x0 = k * spacing + 20
        for dx in range(col_w):                         # the column: lit left, dark right, fluted
            flute = (dx % 6 == 0)
            colour = (84, 56, 130) if dx < 4 else (20, 8, 44) if dx > col_w - 8 else (46, 24, 84) if not flute else (30, 14, 62)
            for y in range(0, 224):
                near.put(x0 + dx, y, colour)
        for dx in range(-6, col_w + 6):                 # capital and base
            for y in range(52, 62):
                near.put(x0 + dx, y, (150, 110, 60) if y == 52 else (84, 56, 130) if dx < 6 else (46, 24, 84))
            for y in range(212, 224):
                near.put(x0 + dx, y, (84, 56, 130) if dx < 6 else (36, 18, 68))
        nx = x0 + spacing
        for dx in range(col_w, spacing):                # the arch: a heavy beam above, round hole below
            for y in range(0, 62):
                near.put(x0 + dx, y, (28, 12, 52))
        cx = x0 + (col_w + spacing) / 2
        r = (spacing - col_w) / 2 - 6
        for dx in range(col_w, spacing):
            for y in range(0, 224):
                inside = math.hypot(x0 + dx - cx, y - 70) <= r if y < 70 else abs(x0 + dx - cx) <= r
                if inside:
                    near.put(x0 + dx, y, None)
                elif y < 224 and math.hypot(x0 + dx - cx, y - 70) <= r + 3 and y < 70:
                    near.put(x0 + dx, y, (190, 140, 56) if math.hypot(x0 + dx - cx, y - 70) > r + 1.5 else (60, 36, 98))
    out["near"] = near

    mist = Canvas(W, 56, wrap_x=True)
    blobs(mist, 8, 14, 80, 12, [(20, 10, 32), (34, 16, 48), (56, 28, 64)], 14, 46)
    out["mist"] = mist

    beams = Canvas(W, 224, wrap_x=True)
    for x in range(W):
        for y in range(224):
            phase = (x + y * 0.4) % 160
            if phase < 14 or 70 < phase < 76:
                k = int(34 * (1 - y / 224))
                if k > 3:
                    beams.put(x, y, (k, int(k * 0.78), int(k * 0.36)))
    out["beams"] = beams

    front = Canvas(W, 56, wrap_x=True)
    rng = random.Random(15)
    for _ in range(9):                                  # broken pillars and hanging banners
        x, h, w = rng.randrange(W), rng.randint(18, 44), rng.randint(8, 14)
        for dx in range(w):
            for y in range(55 - h + dx % 3, 56):
                front.put(x + dx, y, (10, 4, 24))
        for dx in range(w):
            front.put(x + dx, 55 - h + dx % 3, (190, 140, 56))
    for _ in range(14):
        x = rng.randrange(W)
        for y in range(14 + rng.randint(0, 8)):
            front.put(x, y, (10, 4, 24))
    out["front"] = front
    return out


BIOMES = {"lower_trunk": lower_trunk, "branches": branches, "high_boughs": high_boughs, "crown": crown}

if __name__ == "__main__":
    for biome, make in BIOMES.items():
        for layer, canvas in make().items():
            if len(canvas.colours()) > 48:               # skies blend many tones: keep a 40 colour palette
                canvas.image = canvas.image.convert("RGB").quantize(40, Image.Quantize.MEDIANCUT).convert("RGBA")
                canvas.pixels = canvas.image.load()
            canvas.save(f"{biome}_{layer}", limit=48)
