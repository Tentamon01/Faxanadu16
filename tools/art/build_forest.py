"""Forest path backgrounds for content/world.

    python tools/art/build_forest.py

Writes forest_far.png (768 x 112, ranks of pines in mist), forest_near.png (768 x 168, old twisted
trees and undergrowth), forest_front.png (768 x 56, dark ferns and grass passing in front of the path),
and two pictures that are added to what is behind them: forest_mist.png (768 x 56) and
forest_beams.png (768 x 168, moonlight between the trunks). All repeat seamlessly and use at most
15 colours. Needs Pillow. The output is the same on every run. All art is original.
"""
import math
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "content" / "world" / "assets"
W = 768


class Canvas:
    def __init__(self, height):
        self.h = height
        self.image = Image.new("RGBA", (W, height), (0, 0, 0, 0))
        self.pixels = self.image.load()

    def put(self, x, y, colour):
        x, y = int(x), int(y)
        if 0 <= y < self.h:
            self.pixels[x % W, y] = colour + (255,)

    def disc(self, cx, cy, r, colour):
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + 0.5:
                    self.put(x, y, colour)


def pine(c, rng, x, base, height, body, rim):
    """Ragged tiers of drooping boughs; the left edge catches the moon."""
    for row in range(height):
        t = row / height
        tier = (row % 7) / 7
        half = t * height * 0.26 * (0.55 + 0.6 * tier) + 0.5
        left, right = int(half + rng.uniform(-1, 1.4)), int(half + rng.uniform(-1, 1.4))
        y = base - height + row
        for dx in range(-left, right + 1):
            c.put(x + dx, y, body)
        if left > 2 and tier > 0.45:
            for dx in range(rng.randint(1, 3)):
                c.put(x - left + dx, y, rim)


def far_woods():
    c = Canvas(112)
    rng = random.Random(41)
    ranks = [((30, 52, 82), (46, 74, 108), 50, 16, 34, 150, (36, 60, 94)),
             ((20, 40, 62), (34, 66, 82), 68, 24, 46, 105, (28, 50, 78)),
             ((10, 26, 40), (22, 50, 58), 88, 28, 56, 70, None)]
    for body, rim, base, low, high, count, mist in ranks:
        for i in range(count):
            x = i * W / count + rng.uniform(-6, 6)
            # Stands of tall trees and gaps between them.
            swell = 0.5 + 0.5 * math.sin(x / W * math.tau * 5 + base) * math.sin(x / W * math.tau * 2 + 1)
            pine(c, rng, x, base + rng.randint(-3, 5), int(low + (high - low) * swell * rng.uniform(0.7, 1)),
                 body, rim)
        for y in range(base - 4, 112):
            for x in range(W):
                wave = 3 * math.sin(x / W * math.tau * 7 + base) + 2 * math.sin(x / W * math.tau * 17)
                depth = y - base + wave
                if depth > 2:
                    c.put(x, y, body)
                if mist and -4 < depth < 8 and (x + y * 2) % 4 < (2 if 0 <= depth < 4 else 1):
                    c.put(x, y, mist)
    return c.image


BARK = [(14, 10, 18), (30, 20, 32), (48, 32, 40), (70, 48, 48)]
LEAF = [(8, 22, 28), (14, 40, 42), (24, 60, 54), (40, 86, 66), (66, 116, 86)]
STONE = [(32, 40, 62), (56, 68, 94)]
CAP, SPOT = (92, 168, 188), (198, 240, 232)


def limb(c, rng, x, y, angle, length, width, tips, depth):
    """A crooked branch that thins as it goes and forks."""
    for step in range(int(length)):
        w = max(1.0, width * (1 - 0.45 * step / length))
        for k in range(int(-w), int(w) + 1):
            u = k / (w + 0.01)
            px, py = x - math.sin(angle) * k, y + math.cos(angle) * k
            groove = (int(px * 0.9 + math.sin(py / 5) * 2) % 4 == 0)
            side = u * -math.sin(angle) + (-u) * 0.0
            shade = 0 if abs(u) > 0.85 else 1 if groove or side > 0.3 else 3 if side < -0.55 else 2
            c.put(px, py, BARK[shade])
            c.put(px + 1, py, BARK[shade])
        angle += rng.uniform(-0.09, 0.09)
        x += math.cos(angle)
        y += math.sin(angle)
    if depth > 0 and width > 1.4:
        for turn in (rng.uniform(-1.0, -0.4), rng.uniform(0.4, 1.0)):
            a = angle + turn
            if math.sin(a) > 0.2:
                a = angle - turn
            limb(c, rng, x, y, a, length * rng.uniform(0.6, 0.8), width * 0.55, tips, depth - 1)
    else:
        tips.append((x, y))


def foliage(c, rng, cx, cy, rx, ry):
    """A flat-bottomed clump of small leaf sprigs, brighter toward the upper left."""
    for _ in range(int(rx * ry * 0.24)):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
        dx, dy = math.cos(a) * r, math.sin(a) * r
        if dy > 0.45:
            dy = 0.45 + (dy - 0.45) * 0.3
        light = -dx * 0.45 - dy * 0.9 + rng.uniform(-0.25, 0.25)
        tone = 3 if light > 0.5 else 2 if light > 0.1 else 1 if light > -0.35 else 0
        x, y = cx + dx * rx, cy + dy * ry
        for ox, oy in ((0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (2, 1)):
            c.put(x + ox, y + oy, LEAF[tone])
        if tone >= 2:
            c.put(x, y - 1, LEAF[tone + 1])
        c.put(x, y + 2, LEAF[0])


def old_tree(c, rng, x, base, trunk, width):
    tips = []
    # Roots first, so the trunk sits over them.
    for side in (-1, 1):
        for _ in range(2):
            rx, ry, w = x + side * width * 0.4, base - rng.uniform(8, 16), width * 0.4
            for step in range(rng.randint(18, 30)):
                c.disc(rx, ry, max(0.8, w), BARK[1])
                c.put(rx, ry - w, BARK[3])
                rx += side * rng.uniform(0.6, 1.2)
                ry = min(base, ry + rng.uniform(0.2, 1.0))
                w *= 0.93
    limb(c, rng, x, base, -math.pi / 2 + rng.uniform(-0.18, 0.18), trunk, width, tips, 3)
    # A hollow in the trunk.
    for y in range(-6, 7):
        for dx in range(-3, 4):
            if (dx / 3) ** 2 + (y / 6) ** 2 <= 1:
                c.put(x + dx, base - trunk * 0.4 + y, BARK[0])
    for tx, ty in tips:
        # Overlapping clumps make a full crown; a few branches stay bare.
        if rng.random() < 0.85:
            foliage(c, rng, tx + rng.uniform(-12, 12), ty + rng.uniform(2, 9), rng.uniform(12, 20), rng.uniform(7, 11))
            foliage(c, rng, tx, ty - 2, rng.uniform(18, 30), rng.uniform(10, 15))
            foliage(c, rng, tx + rng.uniform(-6, 6), ty - 7, rng.uniform(10, 18), rng.uniform(6, 10))


def undergrowth(c, rng, base):
    for x in range(0, W, 5):
        if rng.random() < 0.55:
            foliage(c, rng, x + rng.randint(-3, 3), base - rng.randint(1, 6), rng.uniform(7, 15), rng.uniform(5, 9))
    for _ in range(22):                                             # ferns
        x = rng.randrange(W)
        for frond in range(7):
            angle = -math.pi + math.pi * (frond + 0.5) / 7
            reach = rng.randint(9, 17)
            for s in range(reach):
                px = x + math.cos(angle) * s
                py = base + math.sin(angle) * s + s * s / (reach * 1.8)
                c.put(px, py, LEAF[3])
                if s % 2:
                    c.put(px, py + 1, LEAF[2])
                    c.put(px, py + 2, LEAF[1])
    for _ in range(9):                                              # mossy stones
        x, r = rng.randrange(W), rng.randint(4, 8)
        c.disc(x, base, r, STONE[0])
        c.disc(x - 1, base - 2, r - 3, STONE[1])
        for dx in range(-r + 2, r - 1):
            c.put(x + dx, base - r + abs(dx) // 3, LEAF[3])
    for _ in range(10):                                             # glowing mushrooms
        x = rng.randrange(W)
        for i in range(rng.randint(2, 4)):
            mx, h = x + i * 5 + rng.randint(-1, 1), rng.randint(3, 8)
            for y in range(h):
                c.put(mx, base - y, STONE[1])
            for dx in range(-2, 3):
                c.put(mx + dx, base - h, CAP)
            for dx in range(-1, 2):
                c.put(mx + dx, base - h - 1, CAP)
            c.put(mx - 1, base - h - 1, SPOT)


def near_trees():
    c = Canvas(168)
    rng = random.Random(7)
    for x, trunk, width in ((70, 62, 8), (262, 46, 6), (392, 70, 10), (590, 52, 7), (700, 38, 5)):
        old_tree(c, rng, x, 156, trunk, width)
    undergrowth(c, rng, 154)
    for y in range(155, 168):
        for x in range(W):
            c.put(x, y, LEAF[0])
    return c.image


BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))

# Added to the picture behind, so these are dim: a faint haze and a thicker one.
MIST = [(4, 7, 14), (8, 13, 24), (12, 19, 33)]
BEAM = [(3, 4, 10), (6, 9, 18), (9, 13, 25)]


def banded(levels, amount, x, y):
    """One of `levels` for amount 0..1, or None for nothing; dithered between neighbouring bands."""
    step = amount * len(levels) + (BAYER[y % 4][x % 4] + 0.5) / 16 - 0.5
    index = int(step)
    return levels[min(index, len(levels) - 1)] if step >= 0.5 and index >= 0 else None


def mist():
    """Low banks of fog, thickest along the ground."""
    c = Canvas(56)
    for y in range(56):
        for x in range(W):
            swirl = (math.sin(x / W * math.tau * 3 + y * 0.09) + 0.6 * math.sin(x / W * math.tau * 7 - y * 0.17)
                     + 0.35 * math.sin(x / W * math.tau * 17 + y * 0.31))
            height = y / 55                                       # 0 at the top, 1 at the ground
            amount = (height ** 1.6) * (0.62 + 0.34 * swirl) - 0.06
            if y > 48:
                amount *= (56 - y) / 8                            # thins out again under the path
            colour = banded(MIST, max(0.0, min(0.999, amount)), x, y)
            if colour:
                c.put(x, y, colour)
    return c.image


def beams():
    """Slanting shafts of moonlight, fading towards the ground."""
    c = Canvas(168)
    rng = random.Random(9)
    shafts = [(i * W / 5 + rng.uniform(-40, 40), rng.uniform(8, 20), rng.uniform(0.5, 0.95)) for i in range(5)]
    for y in range(168):
        fade = 1.0 if y < 60 else max(0.0, 1 - (y - 60) / 100)
        for x in range(W):
            amount = 0.0
            for start, width, strength in shafts:
                centre = start - y * 0.46                          # they fall from the upper right
                away = ((x - centre + W / 2) % W) - W / 2
                if abs(away) < width:
                    amount = max(amount, strength * (1 - (away / width) ** 2))
            colour = banded(BEAM, min(0.999, amount * fade), x, y)
            if colour:
                c.put(x, y, colour)
    return c.image


def front():
    """What grows between the traveller and the eye: nearly black, with a few moonlit tips."""
    c = Canvas(56)
    rng = random.Random(23)
    dark, body, tip = (8, 15, 23), (19, 43, 48), (52, 108, 94)

    def blade(x, base, height, lean, colour, lit):
        steps = (height + abs(lean)) * 2                       # close enough together to leave no gaps
        for i in range(steps + 1):
            t = i / steps
            px, py = x + lean * t * t, base - height * t * (1.35 - 0.35 * t)
            c.put(px, py, tip if lit and t > 0.8 else colour)
            if t < 0.4:
                c.put(px + 1, py, colour)

    def frond(x, base, angle, reach):
        def at(s):
            return x + math.cos(angle) * s, base + math.sin(angle) * s + s * s / (reach * 2.8)
        for s in range(reach):
            px, py = at(s)
            if s > 3 and s % 2 == 0:                                # paired leaflets, shorter towards the end
                for k in range(1, int(6.5 * (1 - s / reach)) + 2):
                    c.put(px + math.cos(angle - 1.15) * k, py + math.sin(angle - 1.15) * k, body)
                    c.put(px + math.cos(angle + 1.15) * k, py + math.sin(angle + 1.15) * k, dark)
            c.put(px, py, body)
            c.put(px, py + 1, dark)
        for s in (reach - 1, reach - 2, reach - 4):                  # the moon catches the end
            c.put(*at(s), tip)

    for y in range(46, 56):                                        # a solid bank along the very bottom
        for x in range(W):
            edge = 46 + 3 * math.sin(x / W * math.tau * 11) + 2 * math.sin(x / W * math.tau * 29 + 1)
            if y >= edge:
                c.put(x, y, dark)
    for x in range(0, W, 12):                                      # grass in tufts, each fanning from one root
        x += rng.randint(-4, 4)
        for i in range(rng.randint(3, 5)):
            lean = rng.choice((-1, 1)) * rng.randint(3, 10)
            blade(x + rng.randint(-2, 2), 52, rng.randint(7, 17), lean, body if rng.random() < 0.4 else dark,
                  rng.random() < 0.2)
    for x in (40, 170, 300, 430, 585, 700):                         # big ferns
        x += rng.randint(-20, 20)
        base = 55
        for i in range(7):
            angle = -math.pi + math.pi * (i + 0.5) / 7 + rng.uniform(-0.12, 0.12)
            frond(x, base, angle, rng.randint(30, 50))
    for x in (110, 520, 650):                                       # stones
        r = rng.randint(7, 11)
        c.disc(x, 55, r, dark)
        for dx in range(-r + 3, r - 3):
            c.put(x + dx, 55 - r + abs(dx) // 3, body)
    return c.image


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, picture in (("forest_far", far_woods()), ("forest_near", near_trees()), ("forest_mist", mist()),
                          ("forest_beams", beams()), ("forest_front", front())):
        colours = {col for _, col in picture.getcolors(200000) if col[3]}
        assert len(colours) <= 15, (name, len(colours))
        picture.save(OUT / (name + ".png"))
        print(name, picture.size, len(colours), "colours")


if __name__ == "__main__":
    main()
