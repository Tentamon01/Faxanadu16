"""The town street, the village behind it and the things standing about in it.

    python tools/art/build_town.py

Writes into content/world/assets (each at most 15 colours):
    tiles_town.png   16 x 16 tiles, eight per row (content/world/tilesets/town.json)
    town_far.png     768 x 112, roofs and lit windows of the rest of the town
    town_near.png    768 x 80, garden walls, fences and trees just behind the street
    lamp.png well.png barrels.png crates.png bench.png cart.png bush.png flowers.png
    board.png signpost.png tower.png     props (lamp and well are animated, four frames)

Tile numbers: 1 wall top, 2-3 wall; 16-31 paving (sixteen across); 32-47 footings under it.

Colours follow the house fronts; light comes from the moon on the left. All art is original.
"""
import math
import random

from pixels import Canvas, Cells, Noise, dither, pick

INK = (12, 10, 20)
S = [(32, 36, 56), (56, 64, 88), (84, 96, 118), (124, 138, 152)]
MOONLIT = (166, 182, 204)
W = [(40, 24, 32), (78, 48, 40), (124, 84, 52)]
LAMP, GLOW = (255, 216, 120), (206, 122, 52)
LEAF = [(18, 38, 46), (30, 62, 56), (54, 94, 72)]


# ---- Street ---------------------------------------------------------------------------------

def block(p, x, y, w, h, fill, light, dark):
    """A stone with rounded corners, lit from the upper left."""
    for yy in range(h):
        for xx in range(w):
            if (xx in (0, w - 1)) and (yy in (0, h - 1)):
                continue
            colour = fill
            if yy == 0 or xx == 0:
                colour = light
            if yy == h - 1 or xx == w - 1:
                colour = dark
            p.put(x + xx, y + yy, colour)


def paving():
    """256 x 16: the worn lip of the street and two courses of cobbles."""
    p = Canvas(256, 16, wrap_x=True)
    p.rect(0, 0, 256, 16, INK)
    rng = random.Random(3)
    for row, (top, tall, fills) in enumerate(((1, 6, (S[2], S[2], S[1])), (7, 5, (S[1], S[1], S[0])),
                                              (12, 4, (S[0], S[0], S[0])))):
        x = row * 5
        end = x + 256
        while x < end:
            w = rng.randint(7, 12) if row < 2 else rng.randint(6, 10)
            w = min(w, end - x)
            fill = rng.choice(fills)
            light = S[3] if fill == S[2] else S[2] if fill == S[1] else S[1]
            dark = S[1] if fill == S[2] else S[0]
            block(p, x, top, w - 1 if w > 2 else w, tall, fill, light, dark)
            if row == 0 and w > 8 and rng.random() < 0.5:
                p.put(x + 3, top + 2, S[3])
                p.put(x + 4, top + 2, S[3])
            x += w
    worn = Noise(4)
    for x in range(256):                                    # the lip catches the moon
        lip = worn.fractal(x, 0, 8, 3, 256)
        p.put(x, 0, MOONLIT if lip > 0.6 else S[3] if lip > 0.34 else S[2])
        if worn.fractal(x, 40, 16, 3, 256) > 0.66:          # moss in the joints
            p.put(x, 1, LEAF[2] if x % 3 else LEAF[1])
    return p


def footings():
    """256 x 16: big dim stones under the street, sinking into the dark."""
    p = Canvas(256, 16, wrap_x=True)
    p.rect(0, 0, 256, 16, INK)
    stones = Cells(7, 18, 9, width=256)
    for y in range(16):
        for x in range(256):
            gap, dx, dy, tone = stones.at(x, y, squash=1.3)
            if gap < 1.4:
                continue
            value = 0.62 + (tone - 0.5) * 0.3 - (dx + dy * 2) / 40 - y / 24
            p.put(x, y, pick((INK, S[0], S[0], S[1]), value, x, y, 0.4))
    return p


def parapet(top):
    """16 x 16 of town wall; `top` has a battlement."""
    p = Canvas(16, 16)
    p.rect(0, 5 if top else 0, 16, 11 if top else 16, INK)
    rows = ((6, 5), (11, 5)) if top else ((0, 8), (8, 8))
    for i, (y, h) in enumerate(rows):
        offset = 0 if i % 2 else 7
        for x, w in ((offset - 16, 15), (offset, 15)):
            block(p, x, y, w, h - 1, S[1], S[2], S[0])
    if top:
        for x in (0, 9):
            p.rect(x, 0, 7, 6, INK)
            block(p, x, 0, 7, 5, S[2], S[3], S[1])
    return p


def tiles():
    sheet = Canvas(128, 96)

    def place(tile, source, x=0, y=0):
        for yy in range(16):
            for xx in range(16):
                sheet.put(tile % 8 * 16 + xx, tile // 8 * 16 + yy, source.get(x + xx, y + yy))

    place(1, parapet(True))
    place(2, parapet(False))
    place(3, parapet(False).flipped())
    road, under = paving(), footings()
    for column in range(16):
        place(16 + column, road, column * 16)
        place(32 + column, under, column * 16)
    sheet.save("tiles_town")


# ---- The village behind ---------------------------------------------------------------------

def town_far():
    w, h = 768, 112
    p = Canvas(w, h, wrap_x=True)
    back = {"wall": (35, 45, 78), "roof": (29, 37, 68), "edge": (56, 70, 112), "dim": (28, 37, 66)}
    front = {"wall": (24, 31, 55), "roof": (40, 31, 58), "edge": (70, 76, 118), "dim": (19, 24, 44)}
    window, ember = (236, 176, 98), (156, 100, 76)
    tree = [(18, 33, 52), (29, 50, 70)]
    rng = random.Random(41)

    def window_at(x, y, lit):
        p.rect(x - 1, y - 1, 5, 6, (14, 18, 36))
        p.rect(x, y, 3, 4, window if lit else ember)
        p.rect(x + 1, y, 1, 4, ember if lit else (14, 18, 36))

    def house(x, base, width, wall, roof, tone, gable):
        p.rect(x, base - wall, width, wall, tone["wall"])
        p.rect(x + width - 4, base - wall, 4, wall, tone["dim"])
        top = base - wall - roof
        if gable:
            peak = x + width / 2
            p.polygon([(x - 3, base - wall), (peak, top), (x + width + 3, base - wall)], tone["roof"])
            p.line((x - 3, base - wall - 1), (peak - 0.5, top), tone["edge"])
        else:
            p.polygon([(x - 3, base - wall), (x + width * 0.22, top), (x + width * 0.78, top),
                       (x + width + 3, base - wall)], tone["roof"])
            p.line((x - 3, base - wall - 1), (x + width * 0.22, top), tone["edge"])
            p.line((x + width * 0.22, top), (x + width * 0.78, top), tone["edge"])
        for row in range(int(top) + 4, base - wall - 1, 4):         # courses of tiles
            for cx in range(x - 3, x + width + 3):
                if p.get(cx, row) == tone["roof"] and cx % 3 == 0:
                    p.put(cx, row, tone["dim"])
        p.rect(x - 3, base - wall, width + 6, 1, tone["dim"])
        if rng.random() < 0.7:
            cx = x + rng.randint(4, max(5, width - 10))
            cy = int(top) + rng.randint(2, 6)
            p.rect(cx, cy - 6, 5, 10, tone["wall"])
            p.rect(cx - 1, cy - 7, 7, 2, tone["edge"])
        for i in range(max(1, (width - 8) // 12)):
            if rng.random() < 0.62:
                window_at(x + 5 + i * 12, base - wall + 4 + (wall > 22) * rng.choice((0, 9)), rng.random() < 0.7)

    def round_tree(x, base, r):
        p.rect(x - 1, base - r, 2, r, tree[0])
        for _ in range(int(r * 2.4)):
            a, d = rng.uniform(0, math.tau), rng.random() ** 0.5 * r * 0.75
            cx, cy = x + math.cos(a) * d, base - r - 2 + math.sin(a) * d * 0.8
            p.disc(cx, cy, r * 0.36, tree[0])
            if math.cos(a) < 0.2 and math.sin(a) < 0.3:
                p.disc(cx - 1, cy - 1, r * 0.2, tree[1])

    def pine(x, base, tall):
        for tier in range(4):
            y = base - tall + tier * tall // 5
            half = 3 + tier * 2
            p.polygon([(x, y), (x + half, y + tall // 3), (x - half, y + tall // 3)], tree[0])
            p.line((x - 1, y + 1), (x - half + 1, y + tall // 3 - 1), tree[1])

    # Back row, hazier, with a watchtower and a spire.
    x = 0
    while x < w - 30:
        if 200 <= x < 240:
            p.rect(212, 46, 18, 56, back["wall"])
            p.rect(225, 46, 5, 56, back["dim"])
            p.polygon([(208, 48), (221, 26), (234, 48)], back["roof"])
            p.line((208, 47), (221, 26), back["edge"])
            p.rect(207, 48, 28, 2, back["edge"])
            window_at(219, 56, True)
            x = 246
            continue
        if 520 <= x < 560:
            p.rect(536, 58, 12, 44, back["wall"])
            p.polygon([(533, 60), (542, 24), (551, 60)], back["roof"])
            p.line((533, 59), (542, 24), back["edge"])
            p.rect(541, 18, 2, 8, back["edge"])
            window_at(541, 66, False)
            x = 560
            continue
        width = rng.randint(24, 42)
        house(x, 98, width, rng.randint(12, 20), rng.randint(12, 22), back, rng.random() < 0.6)
        x += width + rng.randint(6, 26)
        if rng.random() < 0.55:
            round_tree(x - rng.randint(2, 10), 98, rng.randint(8, 13))
    p.rect(0, 98, w, h - 98, back["dim"])
    # Front row, darker, lower.
    x = 14
    while x < w - 50:
        width = rng.randint(28, 50)
        house(x, 108, width, rng.randint(13, 18), rng.randint(11, 18), front, rng.random() < 0.5)
        x += width + rng.randint(14, 48)
        if rng.random() < 0.6:
            pine(x - rng.randint(6, 12), 108, rng.randint(24, 40))
    p.rect(0, 106, w, h - 106, front["dim"])
    p.save("town_far")


def town_near():
    w, h = 768, 80
    p = Canvas(w, h, wrap_x=True)
    stone = [(23, 27, 46), (38, 45, 68), (58, 68, 94), (88, 100, 128)]
    wood = [(30, 20, 32), (58, 40, 44), (86, 62, 56)]
    leaf = [(13, 28, 40), (22, 47, 50), (38, 72, 62), (62, 102, 82)]
    flower = [(150, 98, 150), (206, 188, 128)]
    rng = random.Random(51)
    ground = 72

    def bush(x, base, rx, ry):
        for _ in range(int(rx * ry / 7)):
            a, d = rng.uniform(0, math.tau), rng.random() ** 0.5
            cx, cy = x + math.cos(a) * rx * d, base - ry + math.sin(a) * ry * d * 0.8
            p.disc(cx, cy, 3.2, leaf[0])
            p.disc(cx - 0.8, cy - 0.9, 2.2, leaf[1])
            if math.cos(a) < 0 and math.sin(a) < 0.1 and rng.random() < 0.6:
                p.put(cx - 2, cy - 2, leaf[3])
                p.put(cx - 1, cy - 2, leaf[2])

    def pine(x, base, tall):
        p.rect(x - 1, base - 8, 3, 8, wood[0])
        tiers = max(4, tall // 11)
        for tier in range(tiers):
            y = base - tall + tier * (tall - 14) // tiers
            half = 4 + tier * (tall // 3 - 4) // tiers
            drop = (tall - 14) // tiers + 9
            for step in range(drop):
                reach = int(half * step / drop) + (step % 3 == 2)
                for dx in range(-reach, reach + 1):
                    p.put(x + dx, y + step, leaf[1] if dx < -reach // 3 else leaf[0])
                if reach > 2:
                    p.put(x - reach, y + step, leaf[2] if step % 3 == 2 else leaf[1])

    def tree(x, base, tall):
        for y in range(base - tall // 2, base):
            p.rect(x - 2, y, 4, 1, wood[0])
            p.put(x - 2, y, wood[1])
        p.line((x, base - tall // 2 + 6), (x - 8, base - tall // 2 - 6), wood[0], 2)
        p.line((x, base - tall // 2 + 2), (x + 9, base - tall // 2 - 8), wood[0], 2)
        bush(x, base - tall // 2 + 8, 17, 19)
        bush(x - 8, base - tall // 2 + 12, 11, 12)
        bush(x + 10, base - tall // 2 + 10, 11, 11)

    def wall(x, length, top):
        p.rect(x, top, length, h - top, INK)
        y, row = top + 3, 0
        while y < h:
            cx = x - (row * 5) % 9
            while cx < x + length:
                width = rng.randint(8, 13)
                left, right = max(cx, x), min(cx + width - 1, x + length)
                if right - left > 2:
                    block(p, left, y, right - left, 5, stone[1], stone[2], stone[0])
                cx += width
            y, row = y + 6, row + 1
        p.rect(x - 1, top - 1, length + 2, 4, stone[2])
        p.rect(x - 1, top - 1, length + 2, 1, stone[3])
        for cx in range(x, x + length):
            if rng.random() < 0.16:
                p.put(cx, top - 1, leaf[3])
                p.put(cx, top, leaf[2])

    def fence(x, length, top):
        p.rect(x, top + 5, length, 3, wood[1])
        p.rect(x, top + 14, length, 3, wood[1])
        p.rect(x, top + 5, length, 1, wood[2])
        p.rect(x, top + 14, length, 1, wood[2])
        for cx in range(x + 1, x + length - 2, 7):
            tall = top + rng.randint(0, 2)
            p.rect(cx, tall + 1, 3, h - tall, wood[1])
            p.rect(cx, tall + 1, 1, h - tall, wood[2])
            p.put(cx + 1, tall, wood[2])
            p.rect(cx + 3, tall + 1, 1, h - tall, wood[0])

    # Trees first, then walls and fences in front of their trunks, then low planting.
    for x, kind, tall in ((36, 0, 58), (118, 1, 50), (214, 0, 44), (262, 0, 66), (360, 1, 58), (452, 0, 50),
                          (548, 1, 46), (610, 0, 62), (640, 0, 42), (724, 1, 54)):
        (pine if kind == 0 else tree)(x, ground, tall)
    for x, length, top in ((0, 54, 58), (150, 74, 60), (330, 66, 57), (486, 48, 61), (668, 70, 59)):
        wall(x, length, top)
    for x, length in ((70, 56), (278, 40), (420, 52), (572, 60)):
        fence(x, length, 55)
    for x, rx, ry in ((60, 12, 9), (140, 14, 11), (234, 10, 8), (318, 13, 10), (406, 11, 9), (476, 9, 7),
                      (540, 15, 12), (650, 12, 9), (744, 10, 8), (190, 8, 6)):
        bush(x, ground + 4, rx, ry)
    for _ in range(46):
        x, y = rng.randrange(w), rng.randint(62, 73)
        if p.get(x, y) in leaf:
            p.put(x, y, flower[rng.random() < 0.35])
            p.put(x + 1, y, flower[0])
    for x in range(w):
        for y in range(ground, h):
            if p.get(x, y) is None:
                p.put(x, y, leaf[0])
        if rng.random() < 0.5:
            p.put(x, ground - 1, leaf[1])
            if rng.random() < 0.3:
                p.put(x, ground - 2, leaf[2])
    p.save("town_near")


# ---- Props ----------------------------------------------------------------------------------

def lamp():
    sheet = Canvas(64, 60)
    flicker = ((0, 5), (1, 4), (0, 6), (-1, 4))
    for frame, (lean, tall) in enumerate(flicker):
        p = Canvas(16, 60)
        p.rect(7, 18, 2, 40, S[1])                          # post
        p.rect(7, 18, 1, 40, S[2])
        p.rect(5, 56, 6, 4, S[1])
        p.rect(4, 58, 8, 2, S[0])
        p.rect(6, 44, 4, 2, S[2])
        p.rect(6, 22, 4, 2, S[2])
        p.rect(4, 16, 8, 2, S[1])                           # lantern floor
        p.rect(4, 7, 8, 9, GLOW)                            # glass
        p.rect(5, 8, 6, 7, LAMP)
        for x in (4, 11):
            p.rect(x, 6, 1, 11, S[0])
        p.rect(3, 5, 10, 2, S[1])                           # cap
        p.rect(4, 4, 8, 1, S[2])
        p.rect(6, 2, 4, 2, S[1])
        p.rect(7, 0, 2, 2, S[2])
        for step in range(tall):
            x = 7 + (lean if step > tall // 2 else 0)
            p.rect(x, 14 - step, 2 if step < tall - 2 else 1, 1, (255, 250, 222))
        p.put(7, 14, GLOW)
        p.outline(INK)
        sheet.paste(p, frame * 16, 0)
    sheet.save("lamp")


def well():
    """The town well that has turned foul: green light stirs in the shaft."""
    foul = [(40, 86, 58), (96, 168, 96), (178, 236, 150)]
    sheet = Canvas(208, 60)
    for frame in range(4):
        p = Canvas(52, 60)
        for x in (9, 40):                                   # posts
            p.rect(x, 12, 3, 30, W[1])
            p.rect(x, 12, 1, 30, W[2])
        p.polygon([(1, 15), (26, 1), (51, 15), (47, 17), (26, 6), (5, 17)], W[1])
        p.polygon([(4, 15), (26, 4), (48, 15)], (96, 40, 54))
        for y in range(7, 15, 3):
            for x in range(6, 47):
                if p.get(x, y) == (96, 40, 54) and (x + y) % 4:
                    p.put(x, y, W[0])
        p.line((2, 14), (26, 1), (146, 66, 62))
        p.rect(11, 20, 30, 2, W[1])                         # windlass and rope
        p.rect(11, 20, 30, 1, W[2])
        p.rect(24, 19, 6, 4, W[2])
        p.line((26, 23), (26, 32), S[3])
        p.rect(23, 31, 7, 6, W[1])
        p.rect(23, 31, 7, 1, W[2])
        p.rect(23, 33, 7, 1, S[2])
        p.ellipse(26, 42, 21, 5, INK)                       # mouth of the shaft
        p.ellipse(26, 42.5, 18, 3.6, foul[0])
        for bx, by, phase in ((17, 42, 0), (31, 43, 2), (37, 41, 1), (23, 43, 3)):
            step = (frame + phase) % 4
            if step < 3:
                p.disc(bx, by - step * 0.4, 0.8 + step * 0.5, foul[1])
                p.put(bx, by - step, foul[2])
        for x in range(5, 48):                              # rim stones
            lip = int(round(42 + 5 * math.sqrt(max(0.0, 1 - ((x + 0.5 - 26) / 21) ** 2))))
            p.put(x, lip, S[3] if x % 7 else S[1])
            p.put(x, lip + 1, S[2])
        for row, top in enumerate((46, 52)):
            x = 5 - row * 4
            while x < 47:
                width = 9
                left, right = max(5, x), min(47, x + width)
                lip = int(round(42 + 5 * math.sqrt(max(0.0, 1 - ((left + 4 - 26) / 22) ** 2))))
                if right - left > 2:
                    start = max(top, lip + 2)
                    block(p, left, start, right - left, top + 6 - start + 2, S[1], S[2], S[0])
                x += width
        p.rect(5, 59, 42, 1, S[0])
        for x, y in ((7, 50), (8, 51), (9, 51), (40, 55), (41, 55)):
            p.put(x, y, LEAF[1])
        p.outline(INK)
        for x, y, phase in ((15, 36, 0), (36, 34, 1), (21, 28, 2), (33, 25, 3)):    # motes rising
            rise = (frame + phase) % 4
            p.put(x + (rise % 2), y - rise * 2, foul[2] if rise < 2 else foul[1])
        sheet.paste(p, frame * 52, 0)
    sheet.save("well")


def barrel(p, x, y, w, h):
    for yy in range(h):
        bulge = int(round(2 * math.sin(math.pi * yy / (h - 1))))
        for xx in range(-bulge, w + bulge):
            u = (xx + bulge) / (w + bulge * 2 - 1)
            colour = W[2] if u < 0.3 else W[1] if u < 0.75 else W[0]
            if (xx + 20) % 5 == 0:
                colour = W[0] if colour != W[0] else INK
            if yy in (3, 4, h - 5, h - 4):
                colour = S[3] if u < 0.2 else S[2] if u < 0.7 else S[1]
            p.put(x + xx, y + yy, colour)
    p.ellipse(x + w / 2, y + 0.5, w / 2, 2.4, W[2])
    p.ellipse(x + w / 2, y + 0.5, w / 2 - 2, 1.2, W[1])


def barrels():
    p = Canvas(36, 34)
    barrel(p, 4, 8, 13, 25)
    p.outline(INK)
    front = Canvas(36, 34)
    barrel(front, 21, 14, 11, 19)
    front.outline(INK)
    p.paste(front, 0, 0)
    p.save("barrels")


def crate(p, x, y, s):
    p.rect(x, y, s, s, W[1])
    for xx in range(x, x + s):
        if xx % 6 == 0:
            p.rect(xx, y, 1, s, W[0])
    p.rect(x, y, s, 3, W[2])
    p.rect(x, y + s - 3, s, 3, W[2])
    p.rect(x, y, 3, s, W[2])
    p.rect(x + s - 3, y, 3, s, W[1])
    p.line((x + 3, y + 3), (x + s - 4, y + s - 4), W[2])
    p.line((x + 3, y + 4), (x + s - 4, y + s - 3), W[0])
    for cx, cy in ((x + 1, y + 1), (x + s - 2, y + 1), (x + 1, y + s - 2), (x + s - 2, y + s - 2)):
        p.put(cx, cy, S[3])


def crates():
    p = Canvas(40, 36)
    for x, y, s in ((2, 17, 18), (20, 21, 14), (8, 3, 13)):
        one = Canvas(40, 36)
        crate(one, x, y, s)
        one.outline(INK)
        p.paste(one, 0, 0)
    p.rect(35, 30, 4, 5, S[2])                              # a pail
    p.rect(35, 30, 4, 1, S[3])
    p.outline(INK)
    p.save("crates")


def bench():
    p = Canvas(44, 24)
    for x in (6, 35):
        p.rect(x, 12, 3, 11, W[1])
        p.rect(x, 12, 1, 11, W[2])
        p.rect(x, 2, 2, 10, W[1])
    for y in (3, 7):
        p.rect(2, y, 40, 3, W[1])
        p.rect(2, y, 40, 1, W[2])
    p.rect(1, 13, 42, 3, W[2])
    p.rect(1, 16, 42, 1, W[0])
    p.outline(INK)
    p.save("bench")


def wheel(p, cx, cy, r):
    p.disc(cx, cy, r, W[1])
    p.disc(cx, cy, r - 2, INK)
    for a in range(0, 360, 45):
        p.line((cx, cy), (cx + math.cos(math.radians(a)) * (r - 1.5), cy + math.sin(math.radians(a)) * (r - 1.5)),
               W[2] if 90 <= a <= 270 else W[1])
    p.disc(cx, cy, 2.2, S[2])
    p.put(cx - 1, cy - 1, S[3])


def cart():
    hay = [(110, 82, 44), (160, 126, 60), (206, 174, 90)]
    p = Canvas(60, 40)
    rng = random.Random(8)
    for _ in range(170):
        x, y = rng.gauss(30, 12), rng.gauss(15, 4)
        if 8 < x < 52 and 5 < y < 22:
            angle = rng.uniform(-0.7, 0.7)
            p.line((x, y), (x + math.cos(angle) * 5, y + math.sin(angle) * 4), rng.choice(hay))
    p.ellipse(30, 18, 21, 8, hay[1])
    for _ in range(90):
        x, y = rng.uniform(11, 49), rng.uniform(10, 22)
        p.line((x, y), (x + rng.uniform(-3, 3), y - rng.uniform(1, 3)), hay[2] if x < 30 else hay[0])
    p.polygon([(5, 18), (55, 18), (50, 31), (10, 31)], W[1])
    p.rect(5, 18, 50, 2, W[2])
    for x in range(12, 52, 7):
        p.line((x, 20), (x - 1, 30), W[0])
    p.line((52, 24), (59, 34), W[2], 2)
    p.outline(INK)
    spoked = Canvas(60, 40)
    wheel(spoked, 22, 30.5, 8.5)
    spoked.outline(INK)
    p.paste(spoked, 0, 0)
    p.save("cart")


def bush():
    p = Canvas(34, 22)
    rng = random.Random(9)
    for _ in range(60):
        a, d = rng.uniform(0, math.tau), rng.random() ** 0.5
        x, y = 17 + math.cos(a) * 13 * d, 14 + math.sin(a) * 6 * d
        p.disc(x, y, 3.4, LEAF[0])
        p.disc(x - 0.7, y - 0.8, 2.2, LEAF[1])
        if rng.random() < 0.4 and math.sin(a) < 0.2:
            p.put(x - 2, y - 2, LEAF[2])
            p.put(x - 1, y - 2, LEAF[2])
    p.outline(INK)
    p.save("bush")


def flowers():
    bloom = [(196, 96, 120), (228, 206, 120), (142, 140, 226)]
    p = Canvas(30, 18)
    rng = random.Random(10)
    for x in range(4, 27, 3):
        tall = rng.randint(3, 7)
        p.line((x, 11), (x + rng.randint(-1, 1), 11 - tall), LEAF[2])
        p.put(x - 1, 9, LEAF[1])
        colour = rng.choice(bloom)
        top = 11 - tall
        for dx, dy in ((0, 0), (1, 0), (0, -1), (-1, 0)):
            p.put(x + dx, top + dy, colour)
        p.put(x, top, LAMP)
    p.rect(2, 11, 26, 6, W[1])
    p.rect(2, 11, 26, 1, W[2])
    p.rect(2, 16, 26, 1, W[0])
    for x in (6, 22):
        p.rect(x, 11, 1, 6, S[2])
    p.outline(INK)
    p.save("flowers")


def board():
    paper = [(150, 134, 128), (206, 190, 160)]
    p = Canvas(36, 42)
    for x in (5, 28):
        p.rect(x, 6, 3, 35, W[1])
        p.rect(x, 6, 1, 35, W[2])
    p.polygon([(1, 8), (18, 1), (35, 8), (35, 10), (1, 10)], (96, 40, 54))
    p.line((1, 8), (18, 1), (146, 66, 62))
    p.rect(3, 10, 30, 19, W[0])
    p.rect(4, 11, 28, 17, W[1])
    rng = random.Random(12)
    for x, y, w, h in ((6, 13, 9, 12), (17, 12, 8, 8), (26, 15, 5, 10), (17, 22, 8, 5)):
        p.rect(x, y, w, h, paper[1])
        p.rect(x + w - 1, y + 1, 1, h - 1, paper[0])
        for line in range(y + 2, y + h - 1, 2):
            p.rect(x + 1, line, rng.randint(2, w - 3) if w > 5 else w - 2, 1, paper[0])
        p.put(x + w // 2, y, (196, 76, 70))
    p.outline(INK)
    p.save("board")


def signpost():
    """An arrow pointing right with a pine on it: the forest is that way. No words."""
    p = Canvas(36, 46)
    p.rect(13, 8, 4, 37, W[1])
    p.rect(13, 8, 1, 37, W[2])
    p.rect(12, 6, 6, 3, W[2])
    p.polygon([(3, 11), (25, 11), (33, 19), (25, 27), (3, 27)], W[1])
    p.polygon([(4, 12), (24, 12), (31, 19), (24, 26), (4, 26)], W[2])
    p.rect(4, 19, 20, 1, W[1])
    for tier, (y, half) in enumerate(((13, 3), (16, 4), (19, 5))):
        p.polygon([(14, y), (14 + half + 1, y + 5), (14 - half, y + 5)], LEAF[1])
        p.line((13, y + 1), (14 - half + 1, y + 4), LEAF[2])
    p.rect(13, 24, 2, 3, W[0])
    for x in (6, 24):
        p.put(x, 14, S[3])
        p.put(x, 24, S[3])
    for x, y in ((9, 43), (10, 42), (18, 44), (19, 43), (20, 44)):
        p.put(x, y, LEAF[2])
    p.outline(INK)
    p.save("signpost")


def tower():
    """The old watch tower at the west end of the street."""
    p = Canvas(52, 152)
    p.rect(8, 22, 36, 130, INK)
    rng = random.Random(14)
    y, row = 24, 0
    while y < 152:
        x = 8 - (row * 7) % 11
        while x < 44:
            width = rng.randint(10, 16)
            left, right = max(8, x), min(44, x + width - 1)
            if right - left > 2:
                side = (left + right) / 2
                fill, light, dark = (S[2], S[3], S[1]) if side < 18 else (S[1], S[2], S[0])
                if side > 34:
                    fill, light = S[0], S[1]
                block(p, left, y, right - left, 7, fill, light, dark)
            x += width
        y, row = y + 8, row + 1
    p.rect(4, 15, 44, 9, INK)                               # the walk and its battlements
    block(p, 5, 16, 42, 7, S[2], S[3], S[1])
    for x in (4, 16, 29, 40):
        p.rect(x - 1 if x > 4 else x, 3, 10 if x == 4 else 9, 13, INK)
        block(p, x + (x == 4), 4, 7, 11, S[1], S[2], S[0])
    for top in (44, 92):                                    # arrow slits with a lamp behind
        p.rect(23, top - 2, 7, 18, S[0])
        p.rect(25, top, 3, 14, GLOW)
        p.rect(26, top + 2, 1, 9, LAMP)
        p.rect(22, top + 14, 9, 2, S[3])
    p.rect(44, 6, 2, 22, W[1])                              # a banner on its pole
    p.rect(37, 28, 13, 26, (96, 40, 54))
    p.polygon([(37, 54), (43.5, 49), (50, 54)], (96, 40, 54))
    p.rect(37, 28, 2, 26, (146, 66, 62))
    p.disc(43.5, 39, 3.4, LAMP)
    p.disc(44.5, 38, 2.8, (96, 40, 54))
    for _ in range(70):
        x, y = rng.randint(8, 22), rng.randint(110, 151)
        if rng.random() < (y - 105) / 60:
            p.put(x, y, LEAF[1] if rng.random() < 0.6 else LEAF[2])
    p.outline(INK)
    p.save("tower")


def main():
    tiles()
    town_far()
    town_near()
    for prop in (lamp, well, barrels, crates, bench, cart, bush, flowers, board, signpost, tower):
        prop()


if __name__ == "__main__":
    main()
