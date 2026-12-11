"""The painting methods of the Roots backdrops, made to take any palette, so every biome is painted the same way.

The Roots art (build_sky.py, build_forest.py, build_mountains.py) is the standard: few colours per picture (15 at
most), light from one side on every form, gradients only as dithered bands, organic shapes built from forked
limbs, leaf clumps and height fields, and mist and light shafts as dim pictures added over what is behind. This
module holds those methods with the colours taken out; build_biome_scenery.py uses them for each biome.

All art is original. Needs Pillow.
"""
import math
import random

from pixels import Canvas, Noise, dither, pick

W = 768
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def banded(levels, amount, x, y):
    """One of `levels` for amount 0..1, or None for nothing; dithered between neighbouring bands."""
    step = amount * len(levels) + (BAYER[int(y) % 4][int(x) % 4] + 0.5) / 16 - 0.5
    index = int(step)
    return levels[min(index, len(levels) - 1)] if step >= 0.5 and index >= 0 else None


def wave(x, *terms):
    """A sum of sines that repeats every W pixels: terms are (amplitude, cycles, phase)."""
    return sum(a * math.sin(x / W * math.tau * k + p) for a, k, p in terms)


# ------------------------------------------------------------------------------------------------ skies


def sky_bands(bands, stops, w=384, h=224, river=None, seed=1):
    """Bands of colour from the top down, dithered where they meet; a faint river of stars if asked."""
    p = Canvas(w, h)
    cloud = Noise(seed + 1)
    for y in range(h):
        for x in range(w):
            band = max(i for i, stop in enumerate(stops) if y >= stop)
            if band + 1 < len(stops) and stops[band + 1] - y <= 14:
                if (stops[band + 1] - y) / 14 - 0.5 < dither(x, y):
                    band += 1
            colour = bands[band]
            if river:
                slope, offset = river
                across = (y - (offset - x * slope)) / 30
                if abs(across) < 1.6 and band < len(bands) - 2:
                    thick = (1 - abs(across) / 1.6) * (cloud.fractal(x, y, 16, 4) - 0.34) * 2.4
                    if thick > 0.5 + dither(x, y) * 0.9:
                        colour = bands[band + 1]
            p.put(x, y, colour)
    return p


def stars(p, colours, count, ymax, seed=1, river=None, bright=()):
    rng = random.Random(seed)
    if river:
        slope, offset = river
        for _ in range(count * 2):
            x = rng.randrange(p.w)
            y = int(offset - x * slope + rng.gauss(0, 20))
            if 0 <= y < ymax:
                p.put(x, y, colours[0] if rng.random() < 0.86 else colours[1])
    for _ in range(count):
        x, y = rng.randrange(p.w), int(rng.random() ** 1.3 * ymax)
        roll = rng.random()
        p.put(x, y, colours[0] if roll < 0.72 else colours[1] if roll < 0.95 else colours[2])
    for x, y in bright:
        p.put(x, y, colours[2])
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p.put(x + dx, y + dy, colours[1])
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            p.put(x + dx, y + dy, colours[0])


def glow(p, at, r, ramp, haze, bands, marks_seed=3, craters=(), lit=(-1, -1)):
    """A moon (or sun, or opening): dithered rings of glow raising the band behind, then a shaded disc."""
    mx, my = at
    for y in range(int(my - r - 34), int(my + r + 35)):
        for x in range(int(mx - r - 34), int(mx + r + 35)):
            d = math.hypot(x + 0.5 - mx, y + 0.5 - my)
            under = p.get(x, y)
            if under is None or d <= r:
                continue
            level = bands.index(under) if under in bands else None
            if d < r + 6 and (r + 6 - d) / 6 + 0.45 > dither(x, y) + 0.5:
                p.put(x, y, haze)
            elif d < r + 28 and level is not None and (r + 28 - d) / 22 > dither(x, y) + 0.5:
                p.put(x, y, bands[min(len(bands) - 1, level + 1)])
    marks = Noise(marks_seed)
    for y in range(int(my - r - 1), int(my + r + 2)):
        for x in range(int(mx - r - 1), int(mx + r + 2)):
            dx, dy = x + 0.5 - mx, y + 0.5 - my
            if math.hypot(dx, dy) > r:
                continue
            light = 0.74 + (dx * lit[0] + dy * lit[1]) / r * 0.34 - (math.hypot(dx, dy) / r) ** 6 * 0.35
            if craters is not None:
                light -= max(0.0, marks.fractal(x, y, 8, 3) - 0.52) * 2.2
            p.put(x, y, pick(ramp, light, x, y, 0.6))
    for cx, cy, cr in craters or ():
        p.disc(mx + cx, my + cy, cr, ramp[0])
        p.disc(mx + cx + 0.7, my + cy + 0.7, cr * 0.6, ramp[1])


def cloud_layer(body, layout, seed=11, light=(-1, -1), h=80):
    """Billows heaped on a flat base with trailing wisps; `light` is where the light comes from."""
    p = Canvas(W, h, wrap_x=True)
    rng = random.Random(seed)
    ragged = Noise(seed + 1)
    lx, ly = light

    def cloud(cx, base, length, tall):
        mask = set()

        def puff(x, y, r, stretch):
            for yy in range(int(y - r) - 1, base + 3):
                for xx in range(int(x - r * stretch) - 1, int(x + r * stretch) + 2):
                    if ((xx + 0.5 - x) / (r * stretch)) ** 2 + ((yy + 0.5 - y) / r) ** 2 <= 1:
                        if yy <= base + (ragged.fractal(xx, base * 7, 16, 3, W) - 0.5) * 5:
                            mask.add((xx % W, yy))

        count = max(3, int(length / (tall * 1.1)))
        for i in range(count):
            t = i / (count - 1)
            swell = 0.35 + 0.65 * math.sin(math.pi * (0.1 + 0.8 * t))
            r = tall * swell * rng.uniform(0.5, 1.1)
            x = cx - length / 2 + length * t + rng.uniform(-4, 4)
            puff(x, base - r * 0.4, r, 1.5)
            for _ in range(2):
                dx = rng.uniform(-r, r)
                puff(x + dx, base - r * 0.4 - r * rng.uniform(0.5, 0.9), r * rng.uniform(0.3, 0.45), 1.2)
        for end in (-1, 1):
            x = cx + end * (length / 2 + tall)
            for line in range(2):
                reach, y = rng.randint(8, 22), base - line * 3 - rng.randint(0, 1)
                start = int(x - end * rng.randint(6, 14))
                for step in range(reach):
                    if 1 - step / reach > dither(start + end * step, y) + 0.45:
                        mask.add(((start + end * step) % W, y))
                        if step < reach * 0.4:
                            mask.add(((start + end * step) % W, y + 1))

        def inside(x, y):
            return (x % W, y) in mask

        for x, y in mask:
            if not inside(x + lx, y + ly * 2):
                colour = body[3] if not inside(x, y + ly) else body[2]
            elif not inside(x + lx * 3, y + ly * 5):
                colour = body[2] if dither(x, y) > -0.15 else body[1]
            elif not inside(x - lx, y - ly * 3):
                colour = body[0]
            else:
                colour = pick(body[:3], 0.45 + (ragged.fractal(x, y * 3, 16, 3, W) - 0.5) * 1.4, x, y, 0.6)
            if inside(x, y - 1) or inside(x - 1, y) or inside(x + 1, y):
                p.put(x, y, colour)

    for cx, base, length, tall in layout:
        cloud(cx, base, length, tall)
    return p


# ------------------------------------------------------------------------------------------- trees


def pine(c, rng, x, base, height, body, rim, snow=None):
    """Ragged tiers of drooping boughs; the left edge catches the light; snow lies on each tier."""
    for row in range(height):
        t = row / height
        tier = (row % 7) / 7
        half = t * height * 0.26 * (0.55 + 0.6 * tier) + 0.5
        left, right = int(half + rng.uniform(-1, 1.4)), int(half + rng.uniform(-1, 1.4))
        y = base - height + row
        for dx in range(-left, right + 1):
            c.put(x + dx, y, body)
        if snow and tier < 0.3 and left > 1:
            for dx in range(-left + 1, right - 1):
                if (dx + row) % 5:
                    c.put(x + dx, y, snow[0] if dx > 0 else snow[1])
        elif left > 2 and tier > 0.45:
            for dx in range(rng.randint(1, 3)):
                c.put(x - left + dx, y, rim)


def limb(c, rng, x, y, angle, length, width, tips, depth, bark, hang=False):
    """A crooked branch that thins as it goes and forks. `hang` lets it grow downward (roots from above)."""
    for step in range(int(length)):
        w = max(1.0, width * (1 - 0.45 * step / length))
        for k in range(int(-w), int(w) + 1):
            u = k / (w + 0.01)
            px, py = x - math.sin(angle) * k, y + math.cos(angle) * k
            groove = (int(px * 0.9 + math.sin(py / 5) * 2) % 4 == 0)
            side = u * -math.sin(angle)
            shade = 0 if abs(u) > 0.85 else 1 if groove or side > 0.3 else 3 if side < -0.55 else 2
            c.put(px, py, bark[shade])
            c.put(px + 1, py, bark[shade])
        angle += rng.uniform(-0.09, 0.09)
        x += math.cos(angle)
        y += math.sin(angle)
    if depth > 0 and width > 1.4:
        for turn in (rng.uniform(-1.0, -0.4), rng.uniform(0.4, 1.0)):
            a = angle + turn
            if not hang and math.sin(a) > 0.2:
                a = angle - turn
            if hang and math.sin(a) < 0.2:
                a = angle - turn
            limb(c, rng, x, y, a, length * rng.uniform(0.6, 0.8), width * 0.55, tips, depth - 1, bark, hang)
    else:
        tips.append((x, y))


def foliage(c, rng, cx, cy, rx, ry, leaf, light=(-1, -1)):
    """A flat-bottomed clump of small sprigs, brighter on the lit side. `leaf` has five tones."""
    lx, ly = light
    for _ in range(int(rx * ry * 0.24)):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
        dx, dy = math.cos(a) * r, math.sin(a) * r
        if dy > 0.45:
            dy = 0.45 + (dy - 0.45) * 0.3
        lit = dx * lx * 0.45 + dy * ly * 0.9 + rng.uniform(-0.25, 0.25)
        tone = 3 if lit > 0.5 else 2 if lit > 0.1 else 1 if lit > -0.35 else 0
        x, y = cx + dx * rx, cy + dy * ry
        for ox, oy in ((0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (2, 1)):
            c.put(x + ox, y + oy, leaf[tone])
        if tone >= 2:
            c.put(x, y - 1, leaf[tone + 1])
        c.put(x, y + 2, leaf[0])


def old_tree(c, rng, x, base, trunk, width, bark, leaf, light=(-1, -1), bare=0.15, hollow=True):
    tips = []
    for side in (-1, 1):
        for _ in range(2):
            rx, ry, w = x + side * width * 0.4, base - rng.uniform(8, 16), width * 0.4
            for step in range(rng.randint(18, 30)):
                c.disc(rx, ry, max(0.8, w), bark[1])
                c.put(rx, ry - w, bark[3])
                rx += side * rng.uniform(0.6, 1.2)
                ry = min(base, ry + rng.uniform(0.2, 1.0))
                w *= 0.93
    limb(c, rng, x, base, -math.pi / 2 + rng.uniform(-0.18, 0.18), trunk, width, tips, 3, bark)
    if hollow:
        for y in range(-6, 7):
            for dx in range(-3, 4):
                if (dx / 3) ** 2 + (y / 6) ** 2 <= 1:
                    c.put(x + dx, base - trunk * 0.4 + y, bark[0])
    for tx, ty in tips:
        if rng.random() > bare and leaf:
            foliage(c, rng, tx + rng.uniform(-12, 12), ty + rng.uniform(2, 9), rng.uniform(12, 20), rng.uniform(7, 11),
                    leaf, light)
            foliage(c, rng, tx, ty - 2, rng.uniform(18, 30), rng.uniform(10, 15), leaf, light)
            foliage(c, rng, tx + rng.uniform(-6, 6), ty - 7, rng.uniform(10, 18), rng.uniform(6, 10), leaf, light)
    return tips


def ranks(c, rng, layers, draw):
    """Rows of things from far to near, each row sunk into a solid band of its own colour, with mist above.

    layers: (body, rim, base, low, high, count, mist). draw(c, rng, x, base, height, body, rim) draws one thing.
    """
    for body, rim, base, low, high, count, mist in layers:
        for i in range(count):
            x = i * W / count + rng.uniform(-6, 6)
            swell = 0.5 + 0.5 * math.sin(x / W * math.tau * 5 + base) * math.sin(x / W * math.tau * 2 + 1)
            draw(c, rng, x, base + rng.randint(-3, 5), int(low + (high - low) * swell * rng.uniform(0.7, 1)), body, rim)
        for y in range(base - 4, c.h):
            for x in range(W):
                depth = y - base + wave(x, (3, 7, base), (2, 17, 0))
                if depth > 2:
                    c.put(x, y, body)
                if mist and -4 < depth < 8 and (x + y * 2) % 4 < (2 if 0 <= depth < 4 else 1):
                    c.put(x, y, mist)


# ----------------------------------------------------------------------------------- mist, light, front


def mist(levels, h=56, seed=0):
    """Low banks of fog, thickest along the ground. Added to what is behind, so `levels` are dim."""
    c = Canvas(W, h, wrap_x=True)
    for y in range(h):
        for x in range(W):
            swirl = (math.sin(x / W * math.tau * 3 + y * 0.09 + seed) + 0.6 * math.sin(x / W * math.tau * 7 - y * 0.17)
                     + 0.35 * math.sin(x / W * math.tau * 17 + y * 0.31 + seed * 2))
            height = y / (h - 1)
            amount = (height ** 1.6) * (0.62 + 0.34 * swirl) - 0.06
            if y > h - 8:
                amount *= (h - y) / 8
            colour = banded(levels, max(0.0, min(0.999, amount)), x, y)
            if colour:
                c.put(x, y, colour)
    return c


def shafts(levels, h=168, count=5, slope=0.46, seed=9, width=(8, 20), fade_from=60):
    """Slanting shafts of light fading towards the ground; positive slope falls from the upper right."""
    c = Canvas(W, h, wrap_x=True)
    rng = random.Random(seed)
    lines = [(i * W / count + rng.uniform(-40, 40), rng.uniform(*width), rng.uniform(0.5, 0.95)) for i in range(count)]
    for y in range(h):
        fade = 1.0 if y < fade_from else max(0.0, 1 - (y - fade_from) / 100)
        for x in range(W):
            amount = 0.0
            for start, wide, strength in lines:
                centre = start - y * slope
                away = ((x - centre + W / 2) % W) - W / 2
                if abs(away) < wide:
                    amount = max(amount, strength * (1 - (away / wide) ** 2))
            colour = banded(levels, min(0.999, amount * fade), x, y)
            if colour:
                c.put(x, y, colour)
    return c


def blade(c, x, base, height, lean, colour, tip=None):
    steps = (height + abs(lean)) * 2
    for i in range(steps + 1):
        t = i / steps
        px, py = x + lean * t * t, base - height * t * (1.35 - 0.35 * t)
        c.put(px, py, tip if tip and t > 0.8 else colour)
        if t < 0.4:
            c.put(px + 1, py, colour)


def frond(c, x, base, angle, reach, body, dark, tip):
    def at(s):
        return x + math.cos(angle) * s, base + math.sin(angle) * s + s * s / (reach * 2.8)
    for s in range(reach):
        px, py = at(s)
        if s > 3 and s % 2 == 0:
            for k in range(1, int(6.5 * (1 - s / reach)) + 2):
                c.put(px + math.cos(angle - 1.15) * k, py + math.sin(angle - 1.15) * k, body)
                c.put(px + math.cos(angle + 1.15) * k, py + math.sin(angle + 1.15) * k, dark)
        c.put(px, py, body)
        c.put(px, py + 1, dark)
    if tip:
        for s in (reach - 1, reach - 2, reach - 4):
            c.put(*at(s), tip)


def ground_bank(c, top, colour, amp=(3, 2)):
    """A solid dark bank along the bottom of a front picture."""
    for y in range(top - 6, c.h):
        for x in range(W):
            edge = top + wave(x, (amp[0], 11, 0), (amp[1], 29, 1))
            if y >= edge:
                c.put(x, y, colour)


def save(canvas, name, limit=15):
    canvas.save(name, limit=limit)
