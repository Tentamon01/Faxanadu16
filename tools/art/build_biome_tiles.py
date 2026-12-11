"""Outdoor tilesets for the four upper biomes, drawn with the methods of the Roots tiles (build_forest_tiles.py).

    python tools/art/build_biome_tiles.py

The Roots ground is the standard: chunky clods lit from the upper left and darker the deeper they lie, things
growing through it (roots), a ragged living fringe on top that hangs over the edge, dark ink seams, a value range
low enough that the hero stands out. Each biome keeps those methods and changes the material:

    lower_trunk   rotting wet wood in tall grain-split chunks, pale fungal threads, slime algae dripping off the top;
                  reeds, ghost-pale fungus, glowing bulbs, a fallen bough, a rope ladder
    branches      bark plates of the great branch with deep seams, cracks, lichen and fallen leaves on top;
                  dry grass, berries, a leafy twig, glowing seed pods, a twig bough, a rope-and-stick ladder
    high_boughs   frozen earth with ice veins and buried stones under a thick drift of snow with icicles;
                  frosted grass, ice berries, small pines, glinting crystals, an icy log, a frosted ladder
    crown         worn masonry blocks with chipped lit edges, moss in the joints, a marble slab with gold trim;
                  gilt grass, violets, urns, braziers, crystals, a marble beam, a golden ladder

Writes content/world/assets/tiles_forest_<biome>.png (128 x 192, 15 colours at most) and
content/world/tilesets/forest_<biome>.json, with the tile numbers of tiles_forest.png: 1-4 plants, 5-7 animated
glow, 8-9 decor, 10-15 ledge, 16-21 raised bank, 22 ladder, 24-29 map-edge walls, 32-95 ground.

Needs Pillow. The output is the same on every run. All art is original.
"""
import json
import math
import random

from build_forest_tiles import Patch
from pixels import ASSETS

TILESETS = ASSETS.parent / "tilesets"


class Look:
    """One biome's colours: ink, body (5, dark to light), top (5, the fringe), and named extras."""

    def __init__(self, ink, body, top, **extra):
        self.ink, self.body, self.top = ink, body, top
        self.__dict__.update(extra)


# ------------------------------------------------------------------------------------------ the ground


def earth(p, rng, look, cell=(7, 6), squash=1.2, grain=None, light=3.2):
    """Clods lit from the upper left, darker with depth (the Roots soil), in cells of any shape."""
    ramp = [look.ink] + look.body[:4]
    cw, ch = cell
    seeds = [(gx * cw + (gy % 2) * cw / 2 + rng.uniform(-cw * 0.36, cw * 0.36), gy * ch + rng.uniform(-ch * 0.33, ch * 0.33),
              rng.uniform(-0.55, 0.55))
             for gy in range(p.h // ch + 2) for gx in range(math.ceil(p.w / cw))]
    for y in range(p.h):
        for x in range(p.w):
            near = []
            for sx, sy, tone in seeds:
                dx, dy = x - sx, y - sy
                if p.wrap_x:
                    dx = (dx + p.w / 2) % p.w - p.w / 2
                if abs(dx) < cw * 2.2 and abs(dy) < ch * 2.2:
                    near.append((math.hypot(dx, dy * squash), dx, dy, tone))
            near.sort()
            d, dx, dy, tone = near[0]
            level = light - y / 20 + tone
            if near[1][0] - d < 1.0:
                level -= 1.2
            elif -dx - dy * 1.4 > 2.4:
                level += 0.8
            elif -dx - dy * 1.4 < -3.0:
                level -= 0.6
            if grain == "vertical" and (x + int(1.6 * math.sin(y / 5 + x))) % 4 == 0:
                level -= 0.7
            elif grain == "horizontal" and (y + int(1.2 * math.sin(x / 6))) % 3 == 0 and near[1][0] - d > 1.6:
                level -= 0.5
            p.put(x, y, ramp[max(0, min(4, int(level + 0.5)))])


def masonry(p, rng, look, block=(16, 8), light=3.4):
    """Cut blocks in a running bond: each block lit from the upper left, chipped corners, dark joints."""
    ramp = [look.ink] + look.body[:4]
    bw, bh = block
    tones = {}
    for y in range(p.h):
        course = y // bh
        shift = bw // 2 if course % 2 else 0
        for x in range(p.w):
            bx, by = (x + shift) % bw, y % bh
            key = (((x + shift) // bw) % (p.w // bw), course)
            if key not in tones:
                tones[key] = rng.uniform(-0.6, 0.5)
            if by == bh - 1 or bx == bw - 1:
                p.put(x, y, look.ink if by == bh - 1 and bx != bw - 1 else ramp[1])
                continue
            level = light - y / 22 + tones[key]
            if by == 0 or bx == 0:
                level += 0.9                                   # the lit edges
            elif by == bh - 2 or bx == bw - 2:
                level -= 0.8
            corner = min(bx, bw - 2 - bx) + min(by, bh - 2 - by)
            if corner == 0 and rng.random() < 0.5:
                level -= 2                                     # a chipped corner
            if rng.random() < 0.05:
                level -= 0.8                                   # pitting
            p.put(x, y, ramp[max(0, min(4, int(level + 0.5)))])


def vein(p, rng, x, y, length, width, drift, light, mid, dark):
    """Creeps downward, thinning, with a lit left side: a root, a fungal thread or a crack of ice."""
    for step in range(length):
        w = max(1, round(width * (1 - step / length)))
        p.put(x - 1, y, dark)
        for k in range(w):
            p.put(x + k, y, light if k == 0 and w > 1 else mid)
        p.put(x + w, y, dark)
        x += drift + rng.uniform(-0.5, 0.5)
        y += rng.choice((1, 1, 1, 0.5))
        drift = max(-0.9, min(0.9, drift + rng.uniform(-0.25, 0.25)))


def pebble(p, cx, cy, rx, ry, lit, body, dark, ink, glint=0.7):
    for y in range(int(cy - ry - 1), int(cy + ry + 3)):
        for x in range(int(cx - rx - 1), int(cx + rx + 3)):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1:
                light = -(x - cx) / rx - (y - cy) / ry * 1.3
                p.put(x, y, lit if light > glint else body if light > -0.7 else dark)
            elif ((x - cx - 1) / rx) ** 2 + ((y - cy - 1) / ry) ** 2 <= 1:
                p.put(x, y, ink)


def fringe(p, rng, look, thickness=5, style="moss"):
    """The living top: a bright edge to walk on and a ragged fringe hanging over the body (the Roots turf)."""
    top = look.top
    for x in range(p.w):
        turn = x / 128 * math.tau
        hang = thickness + 1.6 * math.sin(turn * 5) + math.sin(turn * 13 + 2) + rng.uniform(-1, 1)
        if rng.random() < 0.09:
            hang += rng.randint(2, 4)
        hang = int(hang)
        blade = (x * 7 + x // 3) % 5
        for y in range(hang + 1):
            if style == "snow":                                  # soft and rounded, shadowed underneath
                colour = top[4] if y == 0 else top[3] if y < hang - 2 else top[2] if y < hang else top[1]
            elif style == "trim":                                # a straight marble edge with gold under it
                colour = [top[4], top[3], look.gold[2], look.gold[1], look.gold[0]][min(y, 4)] if y < 5 else top[1]
            else:
                if y == 0:
                    colour = top[4] if blade < 2 else top[3]
                elif y < 3:
                    colour = top[3] if (blade + y) % 4 < 2 else top[2]
                elif y < hang:
                    colour = top[2] if (blade + y // 2) % 4 == 0 else top[1]
                else:
                    colour = top[0]
            p.put(x, y, colour)
        p.put(x, hang + 1, look.ink)
        if style == "trim":
            continue
        if rng.random() < 0.1:
            p.put(x, 0, None)
        if style == "moss" and rng.random() < 0.12:              # strands hanging below the fringe
            for k in range(rng.randint(2, 5)):
                p.put(x, hang + 1 + k, top[1] if k % 2 else top[2])
        if style == "drip" and rng.random() < 0.08:              # slime drips with a bright bead
            length = rng.randint(2, 7)
            for k in range(length):
                p.put(x, hang + 1 + k, top[1])
            p.put(x, hang + 1 + length, look.glow)
        if style == "snow" and rng.random() < 0.07:              # icicles under the drift
            length = rng.randint(2, 6)
            for k in range(length):
                p.put(x, hang + 1 + k, look.ice if k < length - 1 else top[4])


def strip(look, rng, body, top_style, thickness, decorate):
    p = Patch(256, 64, wrap_x=True)
    body(p, rng)
    decorate(p, rng)
    if top_style:
        fringe(p, rng, look, thickness, top_style)
    return p


def bank(look, body, top_style, thickness, decorate, seed=19):
    """A raised hump, 3 x 2 tiles, its upper corners rounded off (the Roots bank)."""
    p = Patch(48, 32)
    rng = random.Random(seed)
    body(p, rng)
    decorate(p, rng)
    fringe(p, rng, look, thickness, top_style)
    edge = look.top[1]
    for y in range(32):
        round_off = int(round(6 - math.sqrt(max(0, 36 - (6 - y) ** 2)))) if y < 6 else 0
        for left in (True, False):
            cut = round_off + (rng.random() < 0.3 and top_style != "trim")
            for k in range(cut):
                p.put(k if left else 47 - k, y, None)
            p.put(cut if left else 47 - cut, y, edge if y < 6 else look.ink)
    return p


def wall(look, left_end, body_tones, patches):
    """The wall closing one end of a map, 16 x 32 repeating upward (the Roots trunk)."""
    p = Patch(16, 32, wrap_y=True)
    rng = random.Random(23 if left_end else 24)
    dark4 = [look.ink] + body_tones
    for y in range(32):
        turn = y / 32 * math.tau
        edge = int(round(13.4 + 1.2 * math.sin(turn * 2) + 0.8 * math.sin(turn * 3 + 1)))
        for x in range(16):
            reach = x if left_end else 15 - x
            if reach > edge:
                continue
            ridge = int(x + 1.4 * math.sin(turn + x * 0.55)) % 5
            colour = [dark4[0], dark4[4], dark4[3], dark4[2], dark4[1]][ridge]
            if reach >= edge - 2:
                colour = dark4[1] if left_end else dark4[4] if reach < edge - 1 else look.body[4]
            if reach == edge:
                colour = look.ink
            p.put(x, y, colour)
    for _ in range(7):
        x, y = rng.randint(2, 11), rng.randrange(32)
        for k in range(rng.randint(2, 4)):
            p.put(x + k, y, look.ink)
            p.put(x + k, y + 1, body_tones[3])
    for _ in range(3):
        cx, cy = rng.randint(3, 11), rng.randrange(32)
        for _ in range(22):
            dx, dy = rng.randint(-3, 3), rng.randint(-2, 2)
            p.put(cx + dx, cy + dy, patches[2] if dy < -1 else patches[1] if dy < 1 else patches[0])
    return p


def wall_foot(look, whole, left_end):
    p = Patch(16, 16)
    p.image.paste(whole.image.crop((0, 16, 16, 32)), (0, 0))
    p.pixels = p.image.load()
    rng = random.Random(31)
    for start, rise in ((4, 9), (9, 6), (12, 3)):
        for step in range(16 - start):
            reach = start + step
            y = 15 - rise + int(rise * (step / max(1, 15 - start)) ** 2)
            x = reach if left_end else 15 - reach
            p.put(x, y - 1, look.ink)
            p.put(x, y, look.body[4])
            p.put(x, y + 1, look.body[3])
            p.put(x, y + 2, look.body[1])
    for x in range(16):
        for y in range(15 - rng.randint(0, 2), 16):
            p.put(x, y, look.top[1] if y == 15 else look.top[2])
    return p


def bough(look, rng, bands, top_style, under, w=64):
    """A ledge: a bough or beam with a living top and things hanging underneath (the Roots log)."""
    p = Patch(w, 16, wrap_x=True)
    for x in range(p.w):
        for y, colour in enumerate(bands, start=2):
            p.put(x, y, colour)
        p.put(x, 2 + len(bands), look.ink)
    for _ in range(p.w // 5):                             # grain and knots
        gx, gy = rng.randrange(p.w), rng.randint(4, 1 + len(bands))
        for k in range(rng.randint(3, 8)):
            p.put(gx + k, gy, bands[-2] if gy < 6 else bands[-1])
            p.put(gx + k, gy - 1, bands[0])
    top = look.top
    for x in range(p.w):
        depth = 2 + (math.sin(x / 64 * math.tau * 5) > 0.3) + 2 * (rng.random() < 0.12)
        for y in range(depth + 1):
            if top_style == "snow":
                colour = top[4] if y < 2 else top[3] if y < depth else top[2]
            elif top_style == "trim":
                colour = top[4] if y == 0 else look.gold[2] if y == 1 else top[3]
            else:
                colour = top[4] if y == 0 and x % 5 < 2 else top[3] if y < 2 else top[2] if y < depth else top[1]
            p.put(x, y, colour)
    for i in range(p.w // 9):
        x = i * 9 + rng.randint(1, 6)
        under(p, rng, x, 3 + len(bands))
    return p


def bough_end(look, middle_seed, bands, top_style, under, left, rings):
    p = bough(look, random.Random(middle_seed), bands, top_style, under, w=16)
    centre = 4 if left else 11
    for x in range(16):
        outside = x < centre if left else x > centre
        for y in range(16):
            d = ((x - centre) / 3.8) ** 2 + ((y - 5.5) / 4.4) ** 2
            if d <= 1:
                p.put(x, y, look.ink if d > 0.72 else rings[0] if d > 0.42 else rings[1] if d > 0.14 else rings[2])
            elif outside:
                p.put(x, y, None)
    return p


def tuft(seed, blades, height, ramp, base_range=(4, 11)):
    p = Patch(16, 16)
    rng = random.Random(seed)
    for _ in range(blades):
        base, tall, lean = rng.randint(*base_range), rng.randint(height // 2, height), rng.uniform(-4, 4)
        for s in range(tall):
            t = s / tall
            colour = ramp[1] if t < 0.3 else ramp[2] if t < 0.65 else ramp[4] if s == tall - 1 else ramp[3]
            p.put(base + lean * t * t, 15 - s, colour)
    return p


def fern(ramp):
    p = Patch(16, 16)
    for angle, reach in ((-2.8, 8), (-2.25, 11), (-1.65, 12), (-1.05, 11), (-0.4, 8)):
        for s in range(reach):
            x = 8 + math.cos(angle) * s
            y = 15 + math.sin(angle) * s + s * s / (reach * 2.2)
            p.put(x, y, ramp[4] if s > reach - 3 else ramp[3])
            if s % 2:
                p.put(x, y + 1, ramp[2])
                p.put(x, y + 2, ramp[1])
    return p


def hump(look, ramp_top, ramp_body):
    p = Patch(16, 16)
    for x in range(1, 15):
        y = 15 - int(round(5 * math.sin((x - 1) / 13 * math.pi)))
        p.put(x, y - 1, look.ink)
        p.put(x, y, ramp_top)
        p.put(x, y + 1, ramp_body[1])
        p.put(x, y + 2, ramp_body[0])
        for yy in range(y + 3, 16):
            p.put(x, yy, ramp_body[0])
    return p


def ladder(rails, rung, rung_under, ink, leaves=None, chain=False):
    p = Patch(16, 16)
    for y in range(16):
        for x, wobble in ((3, 0), (12, 1)):
            sway = 1 if (y // 4) % 2 and not chain else 0
            if chain:
                p.put(x, y, rails[2] if y % 3 == 0 else rails[1])
                p.put(x - 1, y, rails[0] if y % 3 else None)
                p.put(x + 1, y, rails[0] if y % 3 else None)
            else:
                p.put(x + sway * wobble, y, rails[1])
                p.put(x + sway * wobble - 1, y, rails[0])
                p.put(x + sway * wobble + 1, y, rails[2])
    for y in (1, 9):
        for x in range(2, 14):
            p.put(x, y, rung)
            p.put(x, y + 1, rung_under)
            p.put(x, y + 2, ink)
    for y, x in ((5, 1), (12, 14), (14, 2), (3, 13)) if leaves else ():
        p.put(x, y, leaves[1])
        p.put(x + 1, y, leaves[0])
    return p


# =========================================================================================== the biomes


def lower_trunk():
    look = Look((6, 10, 14), [(16, 22, 26), (24, 34, 36), (36, 48, 46), (54, 66, 58), (80, 90, 72)],
                [(10, 34, 34), (16, 58, 52), (30, 92, 72), (62, 140, 100), (130, 200, 150)],
                glow=(96, 210, 176), pale=(200, 226, 214), amber=(226, 170, 90))
    wood = lambda p, rng: earth(p, rng, look, cell=(6, 12), squash=0.55, grain="vertical")

    def threads(p, rng):                                  # pale fungal threads and dark knots in the wood
        for _ in range(9):
            vein(p, rng, rng.randrange(p.w), rng.randint(6, 30), rng.randint(8, 30), 1, rng.uniform(-0.6, 0.6),
                 look.top[2], look.top[1], look.ink)
        for _ in range(p.w // 40 + 1):
            cx, cy = rng.randrange(p.w), rng.randint(12, p.h - 8)
            for r, colour in ((3.2, look.ink), (2.2, look.body[3]), (1.2, look.body[1])):
                for yy in range(int(cy - r - 1), int(cy + r + 2)):
                    for xx in range(int(cx - r * 0.7 - 1), int(cx + r * 0.7 + 2)):
                        if ((xx - cx) / (r * 0.7)) ** 2 + ((yy - cy) / r) ** 2 <= 1:
                            p.put(xx, yy, colour)

    def drips(p, rng, x, y):
        for k in range(rng.randint(2, 6)):
            p.put(x, y + k, look.top[1] if k % 2 else look.top[2])
        if rng.random() < 0.5:
            p.put(x, y + 6, look.glow)

    def bulbs(frame):
        p = tuft(43, 4, 4, look.top)
        for x, tall, r in ((4, 7, 2.0), (9, 5, 1.6), (13, 8, 2.2)):
            for y in range(15 - tall, 16):
                p.put(x, y, look.top[2])
            size = r + (0.0, 0.5, 0.25)[frame]
            for yy in range(int(15 - tall - size - 1), int(15 - tall + size + 1)):
                for xx in range(int(x - size - 1), int(x + size + 2)):
                    if (xx - x) ** 2 + (yy - (15 - tall)) ** 2 <= size * size:
                        p.put(xx, yy, look.glow)
            p.put(x - 1, 15 - tall - 1, look.pale)
        if frame == 1:
            for x, y in ((1, 6), (8, 3), (15, 9)):
                p.put(x, y, look.glow)
        return p

    def ghost(c):
        for x, tall in ((5, 9), (9, 11), (12, 7)):
            for y in range(16 - tall, 16):
                c.put(x, y, look.pale if y < 16 - tall + 3 else look.body[4])
            c.put(x + 1, 16 - tall + 1, look.pale)
            c.put(x - 1, 16 - tall + 2, look.body[4])

    def reeds(seed, tall, heads):
        p = tuft(seed, 6, tall, look.top)
        for x in heads:
            h = rng_heads.randint(tall - 3, tall)
            for y in range(15 - h, 15 - h + 4):
                p.put(x, y, look.amber if y > 15 - h else look.body[4])
                p.put(x + 1, y, look.body[3])
        return p

    rng_heads = random.Random(7)
    stone = Patch(16, 16)
    pebble(stone, 7.5, 12.5, 5.5, 3.4, look.body[4], look.body[2], look.body[0], look.ink)
    for x in range(4, 12):
        stone.put(x, 9 + (x in (4, 11)), look.top[3])
        if x % 3:
            stone.put(x, 10 + (x in (4, 11)), look.top[2])
    ghost_patch = Patch(16, 16)
    ghost(ghost_patch)
    plants = {1: tuft(41, 6, 8, look.top), 2: reeds(42, 13, (4, 10)), 3: ghost_patch, 4: fern(look.top),
              5: bulbs(0), 6: bulbs(1), 7: bulbs(2), 8: stone, 9: hump(look, look.top[3], look.body)}
    bands = [look.body[4], look.body[3], look.body[3], look.body[2], look.body[2], look.body[1], look.body[0]]
    return look, dict(body=wood, decorate=threads, top="drip", thickness=5, plants=plants, bands=bands,
                      under=drips, rings=(look.body[3], look.body[4], look.body[2]),
                      ladder=ladder([look.body[1], look.amber, look.body[4]], look.body[4], look.body[2], look.ink,
                                    leaves=(look.top[2], look.top[3])),
                      wall_tones=look.body[:4], wall_patches=look.top[1:4])


def branches():
    look = Look((16, 8, 18), [(34, 18, 30), (54, 28, 40), (80, 42, 50), (114, 64, 62), (158, 96, 76)],
                [(40, 44, 30), (64, 70, 40), (98, 104, 56), (146, 146, 80), (206, 196, 120)],
                leaf=(214, 120, 60), berry=(178, 52, 58), pod=(250, 190, 90), pale=(255, 232, 170))
    bark = lambda p, rng: earth(p, rng, look, cell=(15, 5), squash=2.4, grain="horizontal", light=3.4)

    def cracks(p, rng):
        for _ in range(8):                                # splits running down through the plates
            vein(p, rng, rng.randrange(p.w), rng.randint(6, 24), rng.randint(6, 18), 1, rng.uniform(-0.3, 0.3),
                 look.body[1], look.ink, look.ink)
        for _ in range(p.w // 12):                        # lichen spots
            cx, cy = rng.randrange(p.w), rng.randint(8, p.h - 4)
            for _ in range(6):
                p.put(cx + rng.randint(-2, 2), cy + rng.randint(-1, 1), look.top[2] if rng.random() < 0.6 else look.top[3])

    def leaves_fallen(p, rng):
        for _ in range(p.w // 10):                        # turning leaves lying on the lichen
            x = rng.randrange(p.w)
            p.put(x, 0, look.leaf if rng.random() < 0.7 else look.berry)
            p.put(x + 1, 0, look.leaf)

    def decorate(p, rng):
        cracks(p, rng)

    def strands(p, rng, x, y):
        for k in range(rng.randint(2, 5)):
            p.put(x + (k % 2), y + k, look.top[1])

    def pods(frame):
        p = tuft(44, 5, 6, look.top)
        for x, tall in ((4, 9), (9, 12), (13, 8)):
            sway = (0, 1, -1)[(frame + x) % 3]
            for s in range(tall):
                p.put(x + round(sway * s / tall), 15 - s, look.top[2])
            tx = x + sway
            p.put(tx, 15 - tall, look.pod)
            p.put(tx, 14 - tall, look.pale if frame == 1 else look.pod)
            p.put(tx + 1, 15 - tall, look.leaf)
        return p

    def berries():
        p = tuft(45, 5, 7, look.top)
        for x, y in ((4, 10), (6, 8), (9, 11), (11, 9), (12, 12)):
            p.put(x, y, look.berry)
            p.put(x, y - 1, look.pale if (x + y) % 3 == 0 else look.berry)
        return p

    def twig():
        p = Patch(16, 16)
        for s in range(12):
            p.put(3 + s, 15 - s // 2, look.body[2])
            p.put(3 + s, 16 - s // 2, look.ink)
        for x, y in ((6, 11), (9, 9), (13, 8), (11, 12)):
            for dx, dy in ((0, 0), (1, 0), (0, -1), (1, -1), (2, -1)):
                p.put(x + dx, y + dy, look.leaf if (dx + dy) % 2 else look.top[3])
        return p

    knob = Patch(16, 16)
    pebble(knob, 7.5, 12.5, 5.5, 3.4, look.body[4], look.body[3], look.body[1], look.ink)
    for x in range(5, 11):
        knob.put(x, 9, look.top[3])
    pile = hump(look, look.leaf, [look.berry, look.body[2]])
    plants = {1: tuft(46, 6, 7, look.top), 2: tuft(47, 8, 13, look.top), 3: berries(), 4: twig(),
              5: pods(0), 6: pods(1), 7: pods(2), 8: knob, 9: pile}
    bands = [look.body[4], look.body[3], look.body[3], look.body[2], look.body[2], look.body[1], look.body[0]]
    return look, dict(body=bark, decorate=decorate, after=leaves_fallen, top="moss", thickness=4, plants=plants,
                      bands=bands, under=strands, rings=(look.body[3], look.body[4], look.body[2]),
                      ladder=ladder([look.body[1], look.pale, look.body[3]], look.body[4], look.body[2], look.ink),
                      wall_tones=look.body[:4], wall_patches=look.top[1:4])


def high_boughs():
    look = Look((8, 10, 24), [(24, 28, 48), (36, 42, 66), (52, 62, 90), (76, 90, 120), (108, 126, 158)],
                [(70, 94, 140), (120, 146, 190), (168, 192, 226), (214, 230, 246), (250, 252, 255)],
                ice=(130, 200, 230), pine=[(20, 48, 56), (40, 84, 84)], berry=(170, 110, 230))
    frozen = lambda p, rng: earth(p, rng, look)

    def ice_and_stones(p, rng):
        for _ in range(8):
            vein(p, rng, rng.randrange(p.w), rng.randint(8, 30), rng.randint(6, 22), 1, rng.uniform(-0.8, 0.8),
                 look.ice, look.top[1], look.ink)
        for _ in range(p.w // 10):
            r = rng.uniform(1.2, 2.4)
            pebble(p, rng.randrange(p.w), rng.randint(12, p.h - 6), r, r * 0.75, look.top[2], look.body[3], look.body[1],
                   look.ink, glint=1.1)

    def icicles(p, rng, x, y):
        for k in range(rng.randint(2, 6)):
            p.put(x, y + k, look.ice if k < 3 else look.top[3])

    def crystal(frame):
        p = Patch(16, 16)
        for x, h in ((4, 6), (8, 11), (12, 7)):
            for y in range(15 - h, 16):
                w = max(1, (y - (15 - h)) // 3 + 1)
                for dx in range(-w // 2, w - w // 2):
                    p.put(x + dx, y, look.top[3] if dx <= 0 else look.ice)
            p.put(x, 15 - h, look.top[4])
        gx, gy = ((8, 5), (4, 10), (12, 10))[frame]
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            p.put(gx + dx, gy + dy, look.top[4])
        return p

    def berries():
        p = Patch(16, 16)
        for y in range(9, 16):
            for x in range(3, 14):
                if ((x - 8) / 5.5) ** 2 + ((y - 12) / 3.6) ** 2 <= 1:
                    p.put(x, y, look.pine[0] if y > 11 else look.pine[1])
        for x in range(4, 13):
            p.put(x, 9 + (x in (4, 12)), look.top[3])
        for x, y in ((5, 12), (8, 11), (11, 13), (10, 10)):
            p.put(x, y, look.berry)
        return p

    def small_pine():
        p = Patch(16, 16)
        for y in range(13, 16):
            p.put(8, y, look.body[2])
        for top, half in ((2, 3), (5, 5), (8, 6)):
            for yy in range(top, top + 5):
                spread = half * (yy - top) / 5
                for dx in range(-int(spread), int(spread) + 1):
                    p.put(8 + dx, yy, look.pine[1] if dx < 0 else look.pine[0])
            for dx in range(-half + 1, half):
                p.put(8 + dx, top + 4, look.top[3])
        return p

    stone = Patch(16, 16)
    pebble(stone, 7.5, 12.5, 5.5, 3.4, look.body[4], look.body[2], look.body[0], look.ink)
    for x in range(3, 13):
        stone.put(x, 9 + (x in (3, 12)), look.top[4])
        stone.put(x, 10 + (x in (3, 12)), look.top[2])
    plants = {1: tuft(48, 6, 7, look.top), 2: tuft(49, 7, 12, [look.body[2], look.body[3], look.top[1], look.top[2],
                                                                  look.top[4]]),
              3: berries(), 4: small_pine(), 5: crystal(0), 6: crystal(1), 7: crystal(2), 8: stone,
              9: hump(look, look.top[4], [look.top[2], look.top[1]])}
    bands = [look.body[4], look.body[3], look.body[3], look.body[2], look.body[2], look.body[1], look.body[0]]
    return look, dict(body=frozen, decorate=ice_and_stones, top="snow", thickness=6, plants=plants, bands=bands,
                      under=icicles, rings=(look.body[3], look.body[4], look.body[2]),
                      ladder=ladder([look.body[1], look.top[2], look.top[4]], look.top[3], look.top[1], look.ink),
                      wall_tones=look.body[:4], wall_patches=look.top[2:5])


def crown():
    look = Look((12, 6, 24), [(30, 22, 50), (46, 34, 72), (68, 52, 98), (98, 80, 130), (140, 122, 172)],
                [(30, 44, 40), (52, 74, 56), (90, 114, 74), (170, 150, 200), (222, 210, 238)],
                gold=[(110, 74, 36), (186, 138, 58), (246, 208, 110)], violet=(170, 100, 230), flame=(255, 150, 70))
    stone = lambda p, rng: masonry(p, rng, look)

    def moss_in_joints(p, rng):
        for _ in range(p.w // 6):
            x, y = rng.randrange(p.w), rng.choice((7, 15, 23, 31, 39, 47, 55))
            for k in range(rng.randint(2, 6)):
                p.put(x + k, y, look.top[1] if k % 2 else look.top[2])
        for _ in range(p.w // 32):                         # a gold rivet
            x, y = rng.randrange(p.w), rng.choice((3, 11, 19, 27))
            p.put(x, y, look.gold[2])
            p.put(x + 1, y + 1, look.gold[0])

    def tassels(p, rng, x, y):
        if rng.random() < 0.5:
            for k in range(rng.randint(2, 4)):
                p.put(x, y + k, look.top[1])

    def brazier(frame):
        p = Patch(16, 16)
        for x in range(3, 13):
            for y in range(8, 11):
                if abs(x - 7.5) < 5.5 - (y - 8) * 0.7:
                    p.put(x, y, look.gold[1] if y > 8 else look.gold[2])
        for y in range(11, 15):
            p.put(7, y, look.body[3])
            p.put(8, y, look.body[1])
        for x in range(4, 12):
            p.put(x, 15, look.body[2])
        rise, sway = (5, 7, 6)[frame], (0, 1, -1)[frame]
        for y in range(8 - rise, 8):
            t = (8 - y) / rise
            half = int(3 * (1 - t)) + 1
            for dx in range(-half, half):
                p.put(7 + dx + round(sway * t), y, look.gold[2] if abs(dx) < half - 1 and t < 0.6 else look.flame)
        return p

    def violets():
        p = tuft(50, 5, 6, look.top)
        for x, tall in ((4, 8), (8, 11), (12, 6)):
            for y in range(16 - tall, 16):
                p.put(x, y, look.top[2])
            top = 15 - tall
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                p.put(x + dx, top + dy, look.violet)
            p.put(x, top, look.gold[2])
        return p

    def urn():
        p = Patch(16, 16)
        for y in range(5, 16):
            for x in range(2, 14):
                half = {5: 3, 6: 2}.get(y, 4.5 - abs(y - 10.5) * 0.35 if y < 14 else 2.5)
                if abs(x - 7.5) <= half:
                    lit = x < 7.5 - half * 0.3
                    p.put(x, y, look.top[3] if lit else look.body[3] if x < 7.5 + half * 0.5 else look.body[1])
        for x in range(4, 12):
            p.put(x, 10, look.gold[1])
        return p

    def crystals():
        p = Patch(16, 16)
        for x, h, light in ((4, 8, False), (8, 12, True), (12, 7, False)):
            for y in range(15 - h, 16):
                w = 1 + (y - (15 - h)) // 3
                for dx in range(-w // 2, w - w // 2 + 1):
                    p.put(x + dx, y, look.top[4] if dx < 0 and light else look.violet)
            p.put(x, 15 - h, look.top[4])
        return p

    rubble = Patch(16, 16)
    for cx, cy, rx, ry in ((5, 13, 4, 2.4), (11, 13, 4, 2.6), (8, 10, 3, 2)):
        pebble(rubble, cx, cy, rx, ry, look.body[4], look.body[3], look.body[1], look.ink)
    plants = {1: tuft(51, 6, 7, [look.gold[0], look.gold[0], look.gold[1], look.gold[1], look.gold[2]]),
              2: tuft(52, 7, 12, look.top), 3: violets(), 4: urn(), 5: brazier(0), 6: brazier(1), 7: brazier(2),
              8: crystals(), 9: rubble}
    bands = [look.body[4], look.body[3], look.body[3], look.body[2], look.body[2], look.body[1], look.body[0]]
    return look, dict(body=stone, decorate=moss_in_joints, top="trim", thickness=4, plants=plants, bands=bands,
                      under=tassels, rings=(look.gold[1], look.gold[2], look.body[3]),
                      ladder=ladder(look.gold, look.gold[2], look.gold[0], look.ink, chain=True),
                      wall_tones=look.body[:4], wall_patches=look.top[1:4])


BIOMES = {"lower_trunk": lower_trunk, "branches": branches, "high_boughs": high_boughs, "crown": crown}


def build(name):
    look, kit = BIOMES[name]()
    sheet = Patch(128, 192)

    def place(tile_id, patch, sx=0, sy=0):
        sheet.image.paste(patch.image.crop((sx, sy, sx + 16, sy + 16)), (tile_id % 8 * 16, tile_id // 8 * 16))

    for tile_id, patch in kit["plants"].items():
        place(tile_id, patch)
    middle = bough(look, random.Random(10), kit["bands"], kit["top"] if kit["top"] != "drip" else "moss", kit["under"])
    for i in range(4):
        place(11 + i, middle, i * 16)
    place(10, bough_end(look, 11, kit["bands"], kit["top"], kit["under"], True, kit["rings"]))
    place(15, bough_end(look, 12, kit["bands"], kit["top"], kit["under"], False, kit["rings"]))
    hump_patch = bank(look, kit["body"], kit["top"], kit["thickness"], kit["decorate"])
    for row in range(2):
        for column in range(3):
            place(16 + row * 3 + column, hump_patch, column * 16, row * 16)
    place(22, kit["ladder"])
    west, east = wall(look, True, kit["wall_tones"], kit["wall_patches"]), wall(look, False, kit["wall_tones"],
                                                                                  kit["wall_patches"])
    for tile, patch, y in ((24, west, 0), (25, west, 16), (26, east, 0), (27, east, 16)):
        place(tile, patch, 0, y)
    place(28, wall_foot(look, west, True))
    place(29, wall_foot(look, east, False))
    rng = random.Random(3)
    ground = strip(look, rng, kit["body"], kit["top"], kit["thickness"], kit["decorate"])
    if "after" in kit:
        kit["after"](ground, rng)
    for row in range(4):
        for column in range(16):
            place(32 + row * 16 + column, ground, column * 16, row * 16)
    colours = {c for _, c in sheet.image.getcolors(100000) if c[3]}
    assert len(colours) <= 15, (name, len(colours), sorted(colours))
    sheet.image.save(ASSETS / f"tiles_forest_{name}.png")
    print(f"tiles_forest_{name}", len(colours), "colours")
    data = {"schema": "faxanadu.tileset", "version": 1, "image": f"../assets/tiles_forest_{name}.png", "tile_size": 16,
            "animations": [{"tile": 5, "frames": [5, 6, 7, 6], "ticks_per_frame": 18}]}
    (TILESETS / f"forest_{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    for biome in BIOMES:
        build(biome)
