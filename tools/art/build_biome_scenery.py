"""Skies and backdrops for the four upper biomes, painted with the methods of the Roots art (scenery_kit.py).

    python tools/art/build_biome_scenery.py [biome ...]

    lower_trunk   inside the hollow trunk: a far wall of grain with a bright knothole, ranks of root columns in
                  poison mist, a stilt village with lit windows, great roots hanging from above, bracket fungi
    branches      dusk: a low sun, clouds lit from below, the tree's far boughs, a sea of clouds far beneath,
                  a giant limb with turning leaves, grass bent by the wind
    high_boughs   aurora over icy mountains, ranks of snowy pines, old frosted trees, snowy ferns
    crown         a ringed moon over a far city of spires, a ruined colonnade with banners and gold

Each picture uses 15 colours at most, light comes from one side (the moon, the knothole or the sun), and mist and
light shafts are dim pictures added over the rest, as in the Roots art. Writes content/world/assets/<biome>_*.png;
the layer list is LAYERS in tools/content/biomes.py.

Needs Pillow. The output is the same on every run. All art is original.
"""
import math
import random
import sys

from build_mountains import height_field, render
from pixels import Canvas, Noise, dither, pick
from scenery_kit import (W, banded, blade, cloud_layer, foliage, frond, glow, ground_bank, limb, mist, old_tree, pine,
                         ranks, save, shafts, sky_bands, stars, wave)


def from_image(image):
    c = Canvas(image.width, image.height, wrap_x=True)
    c.image = image
    c.pixels = image.load()
    return c


# ============================================================================================ lower trunk


def lower_trunk():
    # The far inner wall of the hollow: dark bands with faint vertical grain, lit through a knothole.
    bands = [(4, 12, 14), (7, 19, 20), (10, 27, 27), (15, 37, 35), (22, 50, 45)]
    sky = sky_bands(bands, (0, 40, 84, 134, 180))
    grain = Noise(51)
    for y in range(224):
        for x in range(384):
            level = bands.index(sky.get(x, y))
            streak = grain.fractal(x * 3, y * 0.15, 24, 3) - 0.5
            if streak > 0.17 + dither(x, y) * 0.2 and level < 4:
                sky.put(x, y, bands[level + 1])
            elif streak < -0.2 + dither(x, y) * 0.2 and level > 0:
                sky.put(x, y, bands[level - 1])
    glow(sky, (82, 44), 14, [(120, 184, 140), (176, 226, 186), (228, 250, 222)], (54, 96, 78), bands, craters=None)
    for t in range(0, 360, 2):                           # the ragged bark lip of the knothole
        rr = 15 + 2.5 * math.sin(math.radians(t) * 3) + 1.5 * math.sin(math.radians(t) * 7)
        for k in range(3):
            x, y = 82 + math.cos(math.radians(t)) * (rr + k), 44 + math.sin(math.radians(t)) * (rr + k) * 1.25
            sky.put(x, y, bands[0] if k else bands[2])
    stars(sky, [(30, 66, 54), (70, 130, 100), (170, 230, 190)], 70, 200, seed=52)        # drifting spores
    save(sky, "lower_trunk_sky")

    # Ranks of great root columns standing in the hollow, the farther ones paler in the haze.
    far = Canvas(W, 160, wrap_x=True)
    rng = random.Random(53)

    def column(c, rng, x, base, height, body, rim):
        width = rng.uniform(5, 11)
        phase = rng.uniform(0, math.tau)
        for y in range(0, base + 1):
            swell = width * (1 + 0.5 * max(0, (y - base + 30) / 30) ** 2 + 0.35 * max(0, (24 - y) / 24) ** 2)
            bend = 3 * math.sin(y / 40 + phase)
            for dx in range(int(-swell), int(swell) + 1):
                c.put(x + bend + dx, y, rim if dx < -swell + 2 else body)
        for side in (-1, 1):                          # roots splaying out at the foot
            rx, ry, w = x + side * width, base - 10, width * 0.5
            for _ in range(16):
                c.disc(rx, ry, max(0.8, w), body)
                rx += side * 1.4
                ry += 0.7
                w *= 0.9

    ranks(far, rng, [((26, 50, 48), (38, 70, 62), 112, 0, 0, 7, (22, 44, 42)),
                     ((16, 36, 36), (28, 58, 52), 132, 0, 0, 6, (14, 32, 32)),
                     ((9, 24, 25), (20, 46, 42), 150, 0, 0, 5, None)], column)
    save(far, "lower_trunk_far")

    # A stilt village built across the hollow: walkways on posts, huts with peaked roofs, warm windows.
    village = Canvas(W, 150, wrap_x=True)
    rng = random.Random(54)
    body, rim, dark = (12, 30, 30), (34, 66, 58), (7, 19, 20)
    lamp, dim, rope = (226, 176, 96), (140, 102, 62), (44, 76, 62)
    walk_y = 104
    for x in range(W):                                 # the walkway and its posts
        y = walk_y + round(wave(x, (2, 3, 0)))
        village.put(x, y, rim)
        village.put(x, y + 1, body)
        village.put(x, y + 2, dark)
        if x % 37 < 3:
            for yy in range(y + 3, 150):
                village.put(x, yy, body if x % 37 else rim)
        sag = y - 12 + round(4 * math.sin(x / 37 * math.pi) ** 2)
        village.put(x, sag, rope)                      # the hand rope
        if x % 37 in (0, 18):
            for yy in range(sag, y):
                village.put(x, yy, rope)
    for x0 in (30, 150, 236, 380, 470, 600, 690):    # huts
        w, h = rng.randint(26, 44), rng.randint(22, 34)
        base = walk_y + round(wave(x0, (2, 3, 0)))
        top = base - h
        for x in range(x0, x0 + w):
            for y in range(top, base):
                village.put(x, y, rim if x == x0 else body)
        peak = top - rng.randint(10, 16)
        village.polygon([(x0 - 4, top + 1), (x0 + w / 2, peak), (x0 + w + 4, top + 1)],
                        lambda px, py, x0=x0, w=w, top=top: rim if px < x0 + w / 2 and py < top - 2 else dark)
        for k in range(rng.randint(1, 3)):             # lit windows, some dim
            wx = x0 + 5 + k * 11
            if wx + 4 < x0 + w:
                village.rect(wx, top + 6, 4, 5, lamp if rng.random() < 0.7 else dim)
                village.put(wx + 1, top + 8, dark)
        if rng.random() < 0.6:                         # a lantern hanging from the eave
            lx = x0 + w + 2
            for yy in range(top + 1, top + 7):
                village.put(lx, yy, rope)
            village.rect(lx - 1, top + 7, 3, 3, lamp)
    save(village, "lower_trunk_village")

    save(mist([(4, 12, 8), (8, 22, 14), (12, 32, 20)], seed=1), "lower_trunk_mist")
    save(shafts([(3, 8, 7), (6, 15, 13), (9, 22, 19)], slope=-0.46, seed=55), "lower_trunk_beams")

    # Near: great roots hanging from the dark above and rising from the floor, bracket fungi, reeds.
    near = Canvas(W, 168, wrap_x=True)
    rng = random.Random(56)
    bark = [(6, 14, 16), (14, 28, 28), (24, 44, 40), (38, 64, 54)]
    leaf = [(6, 20, 18), (10, 34, 28), (18, 52, 40), (32, 78, 56), (56, 110, 76)]
    cap, spot = (90, 190, 150), (190, 250, 210)
    water = (20, 50, 48)
    for x in (40, 200, 330, 470, 610, 720):
        limb(near, rng, x + rng.uniform(-10, 10), -6, math.pi / 2 + rng.uniform(-0.2, 0.2), rng.uniform(60, 90),
             rng.uniform(6, 10), [], 3, bark, hang=True)
    for x, height, width in ((110, 110, 9), (420, 130, 11), (660, 96, 8)):
        old_tree(near, rng, x, 156, height, width, bark, None, hollow=True)
        for i in range(4):                             # bracket fungi stacked up the trunk
            fy = 150 - i * rng.randint(16, 24)
            side = rng.choice((-1, 1))
            fx = x + side * (width + 1)
            near.ellipse(fx + side * 4, fy, 6, 2.2, cap)
            near.ellipse(fx + side * 4 - 1, fy - 1, 4, 1, spot)
            for k in range(-5, 6):
                near.put(fx + side * 4 + k, fy + 2, bark[0])
    for x in range(0, W, 5):                           # reeds and low ferns along the floor
        if rng.random() < 0.55:
            foliage(near, rng, x + rng.randint(-3, 3), 154 - rng.randint(1, 6), rng.uniform(7, 14), rng.uniform(4, 8), leaf)
    for _ in range(26):
        x, h = rng.randrange(W), rng.randint(10, 24)
        for k in range(rng.randint(2, 4)):
            blade(near, x + k * 2, 156, h + rng.randint(-3, 3), rng.randint(-3, 3), leaf[2], leaf[4])
    for x0 in (60, 300, 540):                          # still pools with a pale line of reflection
        for x in range(x0, x0 + 40):
            near.put(x, 156, water)
            if (x * 7) % 9 < 4:
                near.put(x, 157, leaf[3])
    for y in range(155, 168):
        for x in range(W):
            if near.get(x, y) is None or y > 157:
                near.put(x, y, leaf[0])
    save(near, "lower_trunk_near")

    front = Canvas(W, 56, wrap_x=True)
    rng = random.Random(57)
    dark, body, tip = (5, 13, 14), (14, 36, 32), (60, 130, 100)
    ground_bank(front, 46, dark)
    for x in range(0, W, 10):                          # reeds standing straight up with heads
        x += rng.randint(-3, 3)
        for k in range(rng.randint(2, 4)):
            h = rng.randint(14, 34)
            blade(front, x + k * 2, 52, h, rng.randint(-2, 2), body if rng.random() < 0.4 else dark,
                  tip if rng.random() < 0.2 else None)
            if rng.random() < 0.3:
                front.rect(x + k * 2 - 1, 52 - h - 1, 2, 5, dark)
    for x in (90, 260, 410, 560, 700):                 # bracket fungus on a stump
        x += rng.randint(-20, 20)
        front.rect(x - 5, 30, 11, 26, dark)
        for i, y in enumerate((34, 42)):
            front.ellipse(x + 8, y, 8, 2.5, body)
            front.put(x + 4 + i * 3, y - 2, tip)
    save(front, "lower_trunk_front")


# ============================================================================================== branches


def branches():
    bands = [(22, 14, 42), (42, 22, 62), (78, 34, 78), (132, 52, 86), (196, 86, 90), (236, 140, 96)]
    sky = sky_bands(bands, (0, 34, 70, 108, 146, 184))
    stars(sky, [(70, 48, 92), (150, 116, 160), (240, 220, 240)], 60, 60, seed=61,
          bright=((40, 20), (210, 12), (330, 30)))
    glow(sky, (306, 176), 16, [(250, 186, 116), (255, 218, 146), (255, 244, 206)], (244, 172, 110), bands,
         craters=None, lit=(1, 1))
    save(sky, "branches_sky")

    clouds = cloud_layer([(56, 28, 70), (92, 42, 86), (170, 76, 96), (246, 150, 108)],
                         ((80, 30, 110, 9), (300, 58, 80, 7), (430, 22, 60, 6), (580, 46, 130, 10),
                          (200, 72, 56, 5), (700, 66, 44, 5)), seed=62, light=(1, 1))
    save(clouds, "branches_clouds")

    # The far boughs of the tree itself, hazy against the dusk, lit from the sun on the right.
    far = Canvas(W, 150, wrap_x=True)
    rng = random.Random(63)
    hazy_bark = [(70, 34, 74), (84, 40, 80), (100, 48, 86), (128, 62, 92)]
    hazy_leaf = [(66, 32, 72), (80, 40, 80), (98, 50, 86), (126, 66, 92), (176, 96, 98)]
    for x, y, angle, length, width in ((0, 130, -0.25, 260, 9), (250, 140, -0.4, 220, 8), (480, 120, -0.15, 300, 10),
                                       (640, 150, -0.6, 160, 7)):
        tips = []
        limb(far, rng, x, y, angle, length, width, tips, 3, hazy_bark)
        for tx, ty in tips:
            foliage(far, rng, tx, ty, rng.uniform(16, 26), rng.uniform(8, 12), hazy_leaf, light=(1, -0.4))
    save(far, "branches_far")

    # A sea of clouds far below the branches, its billows lit by the low sun.
    sea = Canvas(W, 80, wrap_x=True)
    tones = [(96, 44, 82), (140, 62, 90), (200, 100, 96), (246, 172, 114)]
    bumps = Noise(64)
    for x in range(W):
        top = 18 + wave(x, (5, 4, 0), (3, 11, 2)) - abs(math.sin(x / W * math.tau * 33)) * 6 \
            - bumps.fractal(x, 0, 32, 3, W) * 8
        for y in range(int(top), 80):
            depth = y - top
            light = 1 - depth / 14 + math.sin(x / W * math.tau * 33) * 0.3
            sea.put(x, y, banded(tones, max(0.0, min(0.999, light)), x, y) or tones[0])
    save(sea, "branches_cloudsea")

    save(mist([(10, 5, 6), (18, 9, 10), (26, 13, 14)], seed=2), "branches_mist")
    save(shafts([(8, 5, 3), (14, 9, 5), (20, 13, 7)], slope=0.9, seed=65, width=(10, 24)), "branches_beams")

    # Near: the great limb the path runs along, its turning leaves, moss hanging underneath.
    near = Canvas(W, 168, wrap_x=True)
    rng = random.Random(66)
    bark = [(30, 14, 26), (56, 26, 40), (92, 44, 52), (140, 72, 66)]
    rim = (214, 120, 84)
    leaf = [(28, 24, 22), (52, 44, 30), (88, 72, 40), (140, 110, 56), (206, 160, 80)]
    moss = (44, 58, 36)
    furrows = Noise(67)
    for x in range(W):                                 # the limb: a centreline that repeats, bark lit from the right
        mid = 120 + wave(x, (10, 2, 0), (4, 5, 1))
        half = 13 + wave(x, (3, 3, 2))
        for y in range(int(mid - half), int(mid + half) + 1):
            u = (y - mid) / half
            furrow = furrows.fractal(x * 0.5, y * 3, 12, 2, W // 2) - 0.5
            value = 0.55 - u * 0.35 - (0.3 if furrow > 0.1 else 0) + (0.12 if furrow < -0.14 else 0)
            colour = pick(bark[:3], value, x, y, 0.5)
            if u < -0.82:
                colour = rim if furrow < 0.1 else bark[3]
            elif u > 0.9:
                colour = bark[0]
            near.put(x, y, colour)
        if x % 9 == 0 and rng.random() < 0.6:          # moss and roots hanging from the underside
            for yy in range(int(mid + half), int(mid + half) + rng.randint(4, 20)):
                near.put(x + math.sin(yy / 4), yy, moss)
    for x in range(14, W, 58):                        # twigs from the top of the limb, each with a crown of leaves
        x += rng.randint(-12, 12)
        mid = 120 + wave(x, (10, 2, 0), (4, 5, 1)) - 12
        tips = []
        limb(near, rng, x, mid, -math.pi / 2 + rng.uniform(-0.5, 0.5), rng.uniform(26, 50), 3.5, tips, 2, bark)
        for tx, ty in tips:
            foliage(near, rng, tx, ty, rng.uniform(12, 20), rng.uniform(7, 10), leaf, light=(1, -0.6))
    for i in range(6):                                 # leaves blown off and drifting
        x, y = rng.randrange(W), rng.randint(10, 90)
        near.put(x, y, leaf[4])
        near.put(x + 1, y, leaf[3])
    save(near, "branches_near")

    front = Canvas(W, 56, wrap_x=True)
    rng = random.Random(68)
    dark, body, tip = (20, 8, 20), (44, 20, 36), (220, 130, 90)
    ground_bank(front, 47, dark)
    for x in range(0, W, 9):                           # grass bent hard to the left by the wind
        x += rng.randint(-3, 3)
        for _ in range(rng.randint(3, 5)):
            blade(front, x + rng.randint(-2, 2), 52, rng.randint(8, 22), -rng.randint(6, 14),
                  body if rng.random() < 0.4 else dark, tip if rng.random() < 0.25 else None)
    for x in (70, 330, 600):                           # broken twigs with a few leaves still on
        x += rng.randint(-20, 20)
        for s in range(30):
            front.put(x - s * 0.6, 54 - s, dark)
            if s % 6 == 5:
                front.ellipse(x - s * 0.6 - 3, 54 - s, 3, 1.5, body)
                front.put(x - s * 0.6 - 1, 53 - s, tip)
    save(front, "branches_front")


# =========================================================================================== high boughs


def high_boughs():
    bands = [(4, 8, 24), (8, 15, 40), (14, 25, 58), (22, 38, 78), (34, 56, 102)]
    sky = sky_bands(bands, (0, 34, 74, 126, 176), river=(0.5, 160), seed=71)
    aurora = [(24, 80, 84), (46, 140, 116), (110, 226, 168)]
    curtain = Noise(72)
    for x in range(384):                               # the aurora: curtains hanging from rippling ribbons
        for ribbon, (base, length) in enumerate(((44, 52), (74, 40))):
            top = base + 12 * math.sin(x / 41 + ribbon * 2.3) + 4 * math.sin(x / 13 + ribbon)
            fold = 0.55 + 0.45 * math.sin(x / 5.5 + ribbon * 4 + 3 * math.sin(x / 31))
            for y in range(int(top), int(top + length)):
                amount = (1 - (y - top) / length) ** 1.6 * fold * (0.7 + 0.6 * curtain.fractal(x, y, 16, 2))
                colour = banded(aurora, min(0.999, amount), x, y)
                if colour:
                    sky.put(x, y, colour)
    stars(sky, [(60, 80, 124), (140, 160, 210), (236, 240, 255)], 150, 150, seed=73, river=(0.5, 160),
          bright=((210, 20), (330, 60), (150, 100)))
    glow(sky, (70, 40), 9, [(170, 188, 220), (210, 222, 244), (244, 248, 255)], (70, 90, 130), bands,
         craters=((-2, -2, 1.6), (3, 2, 1.2)))
    save(sky, "high_boughs_sky")

    summits = [(30, 80, 1.4), (120, 96, 1.6), (205, 66, 1.3), (318, 102, 1.5), (412, 74, 1.4), (500, 88, 1.7),
               (604, 64, 1.2), (684, 98, 1.6)]
    field, value = height_field(81, summits, 96, 62)
    save(from_image(render(field, value, rock=[(34, 50, 90), (44, 64, 108), (56, 80, 126)],
                           snow=[(64, 92, 140), (86, 120, 170), (116, 152, 200), (156, 190, 228)],
                           mist=[(44, 60, 104), (34, 46, 86)], base=116, snow_line=20, fade_from=80)),
         "high_boughs_mountains_far")
    near_summits = [(90, 82, 1.5), (176, 52, 1.2), (270, 66, 1.4), (450, 92, 1.6), (548, 50, 1.1), (650, 60, 1.3)]
    field, value = height_field(82, near_summits, 96, 60)
    save(from_image(render(field, value, rock=[(14, 22, 48), (22, 34, 66), (34, 50, 86), (50, 68, 106)],
                           snow=[(50, 76, 124), (74, 108, 160), (112, 152, 200), (164, 198, 232), (222, 238, 250)],
                           mist=[(30, 42, 80), (20, 30, 62)], base=134, snow_line=22, fade_from=98)),
         "high_boughs_mountains_near")

    far = Canvas(W, 112, wrap_x=True)
    rng = random.Random(74)
    snows = {(40, 62, 100): ((150, 180, 215), (110, 140, 180)), (24, 44, 72): ((190, 214, 238), (140, 170, 205)),
             (12, 28, 46): ((230, 240, 250), (170, 196, 226))}
    ranks(far, rng, [((40, 62, 100), (56, 82, 124), 50, 16, 34, 120, (36, 58, 94)),
                     ((24, 44, 72), (36, 62, 92), 68, 24, 46, 90, (28, 50, 80)),
                     ((12, 28, 46), (24, 48, 62), 88, 28, 56, 60, None)],
          lambda c, rng, x, base, height, body, rim: pine(c, rng, x, base, height, body, rim, snow=snows[body]))
    save(far, "high_boughs_far")

    save(mist([(6, 9, 14), (11, 16, 24), (16, 23, 34)], seed=3), "high_boughs_mist")
    save(shafts([(3, 10, 7), (6, 18, 13), (9, 26, 19)], slope=0.0, count=7, seed=75, width=(6, 14), fade_from=10),
         "high_boughs_beams")

    near = Canvas(W, 168, wrap_x=True)
    rng = random.Random(76)
    bark = [(14, 14, 30), (28, 28, 48), (46, 46, 70), (70, 72, 100)]
    snow = [(40, 60, 100), (80, 110, 150), (140, 170, 205), (200, 220, 240), (245, 250, 255)]
    ice = (150, 200, 230)
    for x, trunk, width in ((70, 60, 8), (262, 44, 6), (392, 68, 9), (590, 50, 7), (700, 36, 5)):
        tips = old_tree(near, rng, x, 156, trunk, width, bark, snow, bare=0.35)
        for tx, ty in tips[:4]:                        # icicles hanging from the lowest boughs
            for k in range(rng.randint(2, 6)):
                near.put(tx, ty + 3 + k, ice)
    for x in range(0, W, 6):                           # snow drifts
        if rng.random() < 0.6:
            r = rng.uniform(5, 12)
            cx = x + rng.randint(-3, 3)
            near.ellipse(cx, 156, r, r * 0.45, snow[2])
            near.ellipse(cx - 1, 155, r * 0.7, r * 0.25, snow[3])
    for _ in range(12):                                # frozen ferns poking through
        x = rng.randrange(W)
        for i in range(5):
            frond(near, x, 154, -math.pi + math.pi * (i + 0.5) / 5, rng.randint(8, 14), snow[1], bark[1], snow[4])
    for y in range(156, 168):
        for x in range(W):
            near.put(x, y, snow[0] if y > 158 else snow[1])
    save(near, "high_boughs_near")

    front = Canvas(W, 56, wrap_x=True)
    rng = random.Random(77)
    dark, body, tip = (6, 12, 26), (16, 30, 52), (220, 236, 250)
    ground_bank(front, 46, dark)
    for x in range(0, W, 12):
        x += rng.randint(-4, 4)
        for _ in range(rng.randint(2, 4)):
            blade(front, x + rng.randint(-2, 2), 52, rng.randint(6, 15), rng.choice((-1, 1)) * rng.randint(2, 7),
                  body if rng.random() < 0.4 else dark, tip if rng.random() < 0.35 else None)
    for x in (60, 250, 420, 610):                      # snow-laden shrubs: dark mounds with white caps
        x += rng.randint(-20, 20)
        r = rng.randint(10, 16)
        front.ellipse(x, 52, r, r * 0.8, dark)
        for dx in range(-r + 2, r - 1):
            top = 52 - int(r * 0.8 * math.sqrt(max(0, 1 - (dx / r) ** 2)))
            front.put(x + dx, top, tip)
            if abs(dx) < r - 4:
                front.put(x + dx, top + 1, body)
    save(front, "high_boughs_front")


# ================================================================================================= crown


def crown():
    bands = [(8, 4, 24), (16, 8, 40), (28, 14, 58), (44, 22, 78), (66, 34, 100)]
    sky = sky_bands(bands, (0, 34, 74, 126, 176), river=(0.58, 150), seed=81)
    stars(sky, [(80, 60, 130), (160, 140, 210), (250, 240, 255)], 170, 160, seed=82, river=(0.58, 150),
          bright=((46, 120), (150, 18), (262, 14), (368, 98), (214, 66)))
    mx, my, r = 96, 58, 21
    for a in range(180, 360):                           # the far half of the ring, behind the moon
        x, y = mx + math.cos(math.radians(a)) * 44, my + math.sin(math.radians(a)) * 8
        sky.put(x, y, (140, 100, 190))
    glow(sky, (mx, my), r, [(170, 150, 210), (214, 198, 240), (246, 240, 255)], (90, 70, 140), bands,
         craters=((-6, -4, 3.5), (5, 6, 2.6), (7, -7, 1.8), (-4, 8, 1.6)))
    for a in range(0, 180):                             # the near half crosses in front
        x, y = mx + math.cos(math.radians(a)) * 44, my + math.sin(math.radians(a)) * 8
        sky.put(x, y, (236, 204, 255))
        sky.put(x, y + 1, (140, 100, 190))
    save(sky, "crown_sky")

    clouds = cloud_layer([(30, 16, 52), (44, 24, 70), (70, 44, 104), (130, 104, 170)],
                         ((70, 30, 90, 10), (300, 62, 70, 7), (428, 20, 46, 6), (590, 48, 120, 11),
                          (196, 74, 52, 5), (704, 70, 38, 5)), seed=83)
    save(clouds, "crown_clouds")

    # A far city of spires on a high ridge, windows still lit, the near towers darker.
    city = Canvas(W, 150, wrap_x=True)
    rng = random.Random(84)
    levels = [((58, 40, 100), (80, 60, 124), 112, (64, 46, 108)), ((40, 26, 78), (62, 42, 104), 128, None),
              ((26, 14, 56), (46, 30, 86), 146, None)]
    window, dim_window = (232, 192, 112), (160, 118, 78)
    for body, rim, ridge, mist_colour in levels:
        x = rng.randint(0, 20)
        while x < W:
            w = rng.randint(8, 18)
            h = int(rng.randint(20, 70) * (1.3 if ridge > 120 else 1))
            top = ridge - h
            for xx in range(x, x + w):
                for y in range(top, ridge + 1):
                    city.put(xx, y, rim if xx < x + 2 else body)
            kind = rng.random()
            if kind < 0.45:                            # a spire
                city.polygon([(x - 1, top), (x + w / 2, top - rng.randint(12, 30)), (x + w + 1, top)],
                             lambda px, py, x=x, w=w, rim=rim, body=body: rim if px < x + w / 2 else body)
            elif kind < 0.75:                          # a dome
                city.ellipse(x + w / 2, top, w / 2 + 1, w / 2.6, body)
                city.ellipse(x + w / 2 - 2, top - 1, w / 4, w / 7, rim)
            for _ in range(int(w * h / 90)):
                wx, wy = rng.randrange(x + 2, x + w), rng.randrange(top + 4, ridge - 2)
                city.put(wx, wy, window if rng.random() < 0.6 else dim_window)
            x += w + rng.randint(-2, 10)
        for y in range(ridge - 4, 150):
            for xx in range(W):
                depth = y - ridge + wave(xx, (3, 5, ridge), (2, 13, 0))
                if depth > 0:
                    city.put(xx, y, body)
                if mist_colour and -3 < depth < 6 and (xx + y * 2) % 4 < (2 if depth >= 0 else 1):
                    city.put(xx, y, mist_colour)
    save(city, "crown_far")

    save(mist([(8, 4, 12), (14, 8, 22), (20, 12, 32)], seed=4), "crown_mist")
    save(shafts([(9, 7, 3), (16, 12, 5), (24, 18, 8)], slope=0.46, seed=85), "crown_beams")

    # Near: a ruined colonnade. Fluted columns lit from the moon, broken lintels, banners and creepers.
    near = Canvas(W, 168, wrap_x=True)
    rng = random.Random(86)
    stone = [(16, 10, 32), (32, 22, 56), (54, 40, 88), (86, 68, 128), (138, 118, 180)]
    gold, gold_dark = (200, 150, 70), (120, 84, 40)
    banner, banner_lit = (110, 24, 60), (160, 40, 80)
    leaf = [(16, 24, 30), (30, 46, 44), (52, 76, 58), (78, 104, 70), (112, 140, 86)]
    cracks = Noise(87)
    columns = [(30, 18, 0), (150, 18, 30), (270, 18, 0), (390, 18, 64), (510, 18, 0), (630, 18, 20)]
    for x0, w, broken in columns:
        top = 22 + broken
        for x in range(x0, x0 + w):
            u = (x - x0) / (w - 1)
            flute = (x - x0) % 4 == 3
            for y in range(top, 156):
                tone = 4 if u < 0.12 else 3 if u < 0.3 else 1 if u > 0.8 else 2
                if flute:
                    tone = max(0, tone - 1)
                if cracks.fractal(x, y, 6, 2) > 0.7:
                    tone = 0
                near.put(x, y, stone[tone])
        if broken:                                     # a jagged break
            for x in range(x0, x0 + w):
                for y in range(top - rng.randint(0, 6), top + 1):
                    near.put(x, y, stone[3] if x < x0 + 4 else stone[2])
        else:                                          # capital with a band of gold
            for x in range(x0 - 4, x0 + w + 4):
                for y in range(top - 8, top):
                    near.put(x, y, stone[4] if y == top - 8 else stone[3] if x < x0 + 2 else stone[2])
                near.put(x, top - 2, gold if x % 3 else gold_dark)
        for x in range(x0 - 5, x0 + w + 5):            # base
            for y in range(148, 156):
                near.put(x, y, stone[3] if y == 148 else stone[2] if x < x0 + 3 else stone[1])
    for (x0, _, b0), (x1, w1, b1) in zip(columns, columns[1:] + [(columns[0][0] + W, 18, 0)]):
        if b0 == 0 and b1 == 0:                        # an unbroken lintel between two whole columns
            for x in range(x0, x1 + w1):
                for y in range(4, 14):
                    near.put(x, y, stone[4] if y == 4 else stone[2] if y < 12 else stone[0])
                near.put(x, 9, gold if x % 6 else gold_dark)
            bx = (x0 + x1 + w1) // 2                   # a banner hanging from it
            for y in range(14, 70):
                sway = round(2 * math.sin(y / 14))
                for k in range(-6, 7):
                    near.put(bx + k + sway, y, gold if abs(k) == 6 else banner_lit if k < -2 else banner)
            for k in range(-6, 7):
                near.put(bx + k, 70 + abs(k) // 2, gold)
    for x0, w, broken in columns:                      # creepers climbing the columns, leaves catching the moon
        for side in (0, w - 1):
            if rng.random() < 0.35:
                continue
            reach = rng.randint(40, 120 - broken)
            for s in range(reach):
                y = 154 - s
                vx = x0 + side + round(2.2 * math.sin(s / 7 + side))
                near.put(vx, y, leaf[1])
                if s % 5 == 0:
                    lx = vx + (-2 if side == 0 else 2)
                    near.ellipse(lx, y, 2, 1.2, leaf[2])
                    near.put(lx - 1, y - 1, leaf[4] if side == 0 else leaf[3])
    for x in range(0, W, 7):                           # rubble
        if rng.random() < 0.5:
            r = rng.uniform(2, 6)
            cx = x + rng.randint(-2, 2)
            near.ellipse(cx, 155, r, r * 0.6, stone[2])
            near.ellipse(cx - 1, 154, r * 0.6, r * 0.3, stone[3])
    for y in range(156, 168):
        for x in range(W):
            near.put(x, y, stone[1] if y < 158 else stone[0])
    save(near, "crown_near")

    front = Canvas(W, 56, wrap_x=True)
    rng = random.Random(88)
    dark, body, tip = (10, 4, 22), (26, 14, 44), (210, 160, 80)
    ground_bank(front, 47, dark)
    for x in (40, 230, 420, 610):                      # broken column drums lying about
        x += rng.randint(-20, 20)
        w, h = rng.randint(16, 26), rng.randint(14, 24)
        for xx in range(x, x + w):
            for y in range(56 - h + abs(xx - x - w // 2) // 4, 56):
                front.put(xx, y, dark)
        for xx in range(x + 2, x + w - 2):
            front.put(xx, 56 - h + abs(xx - x - w // 2) // 4, tip if xx % 3 else body)
    for x in range(0, W, 14):
        x += rng.randint(-4, 4)
        for _ in range(rng.randint(2, 4)):
            blade(front, x + rng.randint(-2, 2), 52, rng.randint(6, 16), rng.choice((-1, 1)) * rng.randint(2, 8),
                  body if rng.random() < 0.4 else dark, tip if rng.random() < 0.15 else None)
    save(front, "crown_front")


BIOMES = {"lower_trunk": lower_trunk, "branches": branches, "high_boughs": high_boughs, "crown": crown}

if __name__ == "__main__":
    for name in (sys.argv[1:] or BIOMES):
        BIOMES[name]()
