"""Ground, ledge, trunk and plant tiles for the forest path.

    python tools/art/build_forest_tiles.py

Writes content/world/assets/tiles_forest.png: 16 x 16 tiles, eight per row, at most 15 colours. The ground
is painted as one 256 pixel wide strip and then cut into tiles, so roots and stones run across tile edges.
content/world/tilesets/forest.json describes the image and gen_world_maps.py places the tiles:

    1-4 plants          5-7 glowing mushrooms (animated)          8 stone          9 root
    10-15 log ledge (left end, four middles, right end)      22 vine ladder
    16-21 raised bank (top row, bottom row)                       24-29 trunks at the two ends of the map
    32-95 ground, sixteen across: turf, then three rows of soil

Needs Pillow. The output is the same on every run. All art is original.
"""
import math
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "content" / "world" / "assets"

INK = (12, 10, 18)
SOIL = [(30, 20, 32), (46, 30, 38), (66, 44, 44), (92, 64, 50), (128, 94, 62)]
GRASS = [(14, 40, 42), (26, 66, 56), (48, 98, 66), (86, 138, 78), (148, 188, 112)]
STONE = [(50, 60, 84), (92, 108, 134)]
GLOW, PALE = (92, 168, 188), (198, 240, 232)


class Patch:
    """A small picture that can wrap sideways or up and down."""

    def __init__(self, w, h, wrap_x=False, wrap_y=False):
        self.w, self.h, self.wrap_x, self.wrap_y = w, h, wrap_x, wrap_y
        self.image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.pixels = self.image.load()

    def put(self, x, y, colour):
        """`colour` None cuts a hole."""
        x, y = math.floor(x), math.floor(y)
        if self.wrap_x:
            x %= self.w
        if self.wrap_y:
            y %= self.h
        if 0 <= x < self.w and 0 <= y < self.h:
            self.pixels[x, y] = colour + (255,) if colour else (0, 0, 0, 0)


def soil(p, rng):
    """Chunky clods, lit from the upper left and darker the deeper they lie."""
    ramp = [INK] + SOIL[:4]
    seeds = [(gx * 7 + (gy % 2) * 3.5 + rng.uniform(-2.5, 2.5), gy * 6 + rng.uniform(-2, 2), rng.uniform(-0.55, 0.55))
             for gy in range(p.h // 6 + 2) for gx in range(math.ceil(p.w / 7))]
    for y in range(p.h):
        for x in range(p.w):
            near = []
            for sx, sy, tone in seeds:
                dx, dy = x - sx, y - sy
                if p.wrap_x:
                    dx = (dx + p.w / 2) % p.w - p.w / 2
                if abs(dx) < 15 and abs(dy) < 13:
                    near.append((math.hypot(dx, dy * 1.2), dx, dy, tone))
            near.sort()
            d, dx, dy, tone = near[0]
            level = 3.2 - y / 20 + tone
            if near[1][0] - d < 1.0:
                level -= 1.2
            elif -dx - dy * 1.4 > 2.4:
                level += 0.8
            elif -dx - dy * 1.4 < -3.0:
                level -= 0.6
            p.put(x, y, ramp[max(0, min(4, int(level + 0.5)))])


def stone(p, cx, cy, rx, ry, glint=0.7):
    for y in range(int(cy - ry - 1), int(cy + ry + 3)):
        for x in range(int(cx - rx - 1), int(cx + rx + 3)):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if d <= 1:
                light = -(x - cx) / rx - (y - cy) / ry * 1.3
                p.put(x, y, STONE[1] if light > glint else STONE[0] if light > -0.7 else SOIL[0])
            elif ((x - cx - 1) / rx) ** 2 + ((y - cy - 1) / ry) ** 2 <= 1:
                p.put(x, y, INK)


def root(p, rng, x, y, length, width, drift):
    """Creeps downward, thinning, with a lit left side."""
    for step in range(length):
        w = max(1, round(width * (1 - step / length)))
        p.put(x - 1, y, INK)
        for k in range(w):
            p.put(x + k, y, SOIL[4] if k == 0 and w > 1 else SOIL[3])
        p.put(x + w, y, INK)
        x += drift + rng.uniform(-0.5, 0.5)
        y += rng.choice((1, 1, 1, 0.5))
        drift = max(-0.9, min(0.9, drift + rng.uniform(-0.25, 0.25)))


def turf(p, rng, thickness=5):
    """Grass along the top: a bright edge to walk on and a ragged fringe hanging over the soil."""
    for x in range(p.w):
        turn = x / 128 * math.tau
        fringe = thickness + 1.6 * math.sin(turn * 5) + math.sin(turn * 13 + 2) + rng.uniform(-1, 1)
        if rng.random() < 0.09:
            fringe += rng.randint(2, 4)
        fringe = int(fringe)
        blade = (x * 7 + x // 3) % 5
        for y in range(fringe + 1):
            if y == 0:
                colour = GRASS[4] if blade < 2 else GRASS[3]
            elif y < 3:
                colour = GRASS[3] if (blade + y) % 4 < 2 else GRASS[2]
            elif y < fringe:
                colour = GRASS[2] if (blade + y // 2) % 4 == 0 else GRASS[1]
            else:
                colour = GRASS[0]
            p.put(x, y, colour)
        p.put(x, fringe + 1, INK)
        if rng.random() < 0.1:
            p.put(x, 0, None)


def ground():
    """Turf and three rows of soil in one 256 x 64 piece."""
    p = Patch(256, 64, wrap_x=True)
    rng = random.Random(3)
    soil(p, rng)
    for _ in range(34):
        r = rng.uniform(1.2, 2.4)
        stone(p, rng.randrange(256), rng.randint(14, 56), r, r * 0.75, glint=1.1)
    for x, y, rx, ry in ((37, 36, 8, 5), (140, 49, 11, 6), (150, 42, 4, 3), (214, 27, 5, 3.5)):
        stone(p, x, y, rx, ry, glint=2.0)           # dim, so the repeat does not catch the eye
    # Roots at uneven spacing: a few thick and deep, the rest short.
    for x, length, width, drift in ((6, 14, 2, 0.5), (31, 40, 4, 0.3), (58, 10, 1, -0.4), (92, 24, 3, -0.7),
                                    (104, 9, 1, 0.6), (163, 34, 3, -0.2), (188, 12, 2, 0.8), (233, 44, 4, -0.5)):
        root(p, rng, x, 5, length, width, drift)
        if length > 20:
            root(p, rng, x + drift * length * 0.4, 5 + length * 0.4, length // 3, 1, -drift - 0.5)
    for step in range(70):                                  # one root running sideways
        x, y = 62 + step, 29 + 5 * math.sin(step / 15) + step * 0.09
        p.put(x, y - 1, INK)
        p.put(x, y, SOIL[3] if step < 46 else SOIL[2])
        if step < 52:
            p.put(x, y + 1, SOIL[1])
            p.put(x, y + 2, INK)
        else:
            p.put(x, y + 1, INK)
    turf(p, rng)
    return p


def log(p, rng):
    """A fallen bough with moss on top and vines underneath."""
    bands = [SOIL[4], SOIL[3], SOIL[3], SOIL[2], SOIL[2], SOIL[1], SOIL[0]]
    for x in range(p.w):
        for y, colour in enumerate(bands, start=2):
            p.put(x, y, colour)
        p.put(x, 9, INK)
    for _ in range(p.w // 5):
        gx, gy = rng.randrange(p.w), rng.randint(4, 7)
        for k in range(rng.randint(3, 8)):
            p.put(gx + k, gy, SOIL[1] if gy < 7 else SOIL[0])
            p.put(gx + k, gy - 1, SOIL[4] if gy < 5 else SOIL[3])
    for x in range(p.w):
        depth = 2 + (math.sin(x / 64 * math.tau * 5) > 0.3) + 2 * (rng.random() < 0.12)
        for y in range(depth + 1):
            colour = GRASS[4] if y == 0 and x % 5 < 2 else GRASS[3] if y < 2 else GRASS[2] if y < depth else GRASS[1]
            p.put(x, y, colour)
    for i in range(p.w // 9):
        x = i * 9 + rng.randint(1, 6)
        for y in range(10, 10 + rng.randint(2, 6)):
            p.put(x, y, GRASS[1])
            if y % 2:
                p.put(x + rng.choice((-1, 1)), y, GRASS[2])


def log_end(left):
    """The ledge's end, showing the rings where the bough broke off."""
    p = Patch(16, 16)
    log(p, random.Random(11 if left else 12))
    centre = 4 if left else 11
    for x in range(16):
        outside = x < centre if left else x > centre
        for y in range(16):
            d = ((x - centre) / 3.8) ** 2 + ((y - 5.5) / 4.4) ** 2
            if d <= 1:
                p.put(x, y, INK if d > 0.72 else SOIL[3] if d > 0.42 else SOIL[4] if d > 0.14 else SOIL[2])
            elif outside:
                p.put(x, y, None)
    for x in range(centre - 3, centre + 4):
        p.put(x, 1 + abs(x - centre) // 2, GRASS[3])
        p.put(x, 2 + abs(x - centre) // 2, GRASS[2])
    return p


def bank():
    """A raised hump of earth, 3 x 2 tiles."""
    p = Patch(48, 32)
    rng = random.Random(19)
    soil(p, rng)
    for x, y, r in ((12, 20, 3), (33, 25, 2.4), (39, 14, 1.8)):
        stone(p, x, y, r, r * 0.75)
    root(p, rng, 22, 6, 18, 3, 0.4)
    root(p, rng, 37, 6, 12, 2, -0.5)
    turf(p, rng)
    for y in range(32):
        round_off = int(round(6 - math.sqrt(max(0, 36 - (6 - y) ** 2)))) if y < 6 else 0
        for left in (True, False):
            cut = round_off + (rng.random() < 0.3)
            for k in range(cut):
                p.put(k if left else 47 - k, y, None)
            p.put(cut if left else 47 - cut, y, GRASS[1] if y < 6 else INK)
    for x in range(2, 46, 3):
        for y in range(31 - rng.randint(0, 3), 32):
            p.put(x + rng.randint(0, 1), y, GRASS[2] if y < 31 else GRASS[1])
    return p


def trunk(left_end):
    """A giant trunk closing off one end of the map, 16 x 32 and repeating upward."""
    p = Patch(16, 32, wrap_y=True)
    rng = random.Random(23 if left_end else 24)
    for y in range(32):
        turn = y / 32 * math.tau
        edge = int(round(13.4 + 1.2 * math.sin(turn * 2) + 0.8 * math.sin(turn * 3 + 1)))
        for x in range(16):
            reach = x if left_end else 15 - x              # distance from the map's edge
            if reach > edge:
                continue
            ridge = int(x + 1.4 * math.sin(turn + x * 0.55)) % 5
            colour = [INK, SOIL[3], SOIL[2], SOIL[1], SOIL[0]][ridge]
            if reach >= edge - 2:                          # moonlight comes from the left
                colour = SOIL[0] if left_end else SOIL[3] if reach < edge - 1 else SOIL[4]
            if reach == edge:
                colour = INK
            p.put(x, y, colour)
    for _ in range(7):                                     # breaks across the bark
        x, y = rng.randint(2, 11), rng.randrange(32)
        for k in range(rng.randint(2, 4)):
            p.put(x + k, y, INK)
            p.put(x + k, y + 1, SOIL[3])
    for _ in range(3):                                     # moss
        cx, cy = rng.randint(3, 11), rng.randrange(32)
        for _ in range(22):
            dx, dy = rng.randint(-3, 3), rng.randint(-2, 2)
            p.put(cx + dx, cy + dy, GRASS[3] if dy < -1 else GRASS[2] if dy < 1 else GRASS[1])
    return p


def trunk_base(whole, left_end):
    """The lowest tile of a trunk, spreading into roots."""
    p = Patch(16, 16)
    p.image.paste(whole.image.crop((0, 16, 16, 32)), (0, 0))
    p.pixels = p.image.load()
    rng = random.Random(31)
    for start, rise in ((4, 9), (9, 6), (12, 3)):
        for step in range(16 - start):
            reach = start + step
            y = 15 - rise + int(rise * (step / max(1, 15 - start)) ** 2)
            x = reach if left_end else 15 - reach
            p.put(x, y - 1, INK)
            p.put(x, y, SOIL[4])
            p.put(x, y + 1, SOIL[3])
            p.put(x, y + 2, SOIL[1])
    for x in range(16):
        for y in range(15 - rng.randint(0, 2), 16):
            p.put(x, y, GRASS[1] if y == 15 else GRASS[2])
    return p


def tuft(seed, blades, height):
    p = Patch(16, 16)
    rng = random.Random(seed)
    for _ in range(blades):
        base, tall, lean = rng.randint(4, 11), rng.randint(height // 2, height), rng.uniform(-4, 4)
        for s in range(tall):
            t = s / tall
            colour = GRASS[1] if t < 0.3 else GRASS[2] if t < 0.65 else GRASS[4] if s == tall - 1 else GRASS[3]
            p.put(base + lean * t * t, 15 - s, colour)
    return p


def flowers():
    p = tuft(41, 5, 6)
    for x, tall in ((4, 8), (8, 11), (12, 6)):
        for y in range(16 - tall, 16):
            p.put(x, y, GRASS[2])
        top = 15 - tall
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            p.put(x + dx, top + dy, PALE)
        p.put(x, top, SOIL[4])
    return p


def fern():
    p = Patch(16, 16)
    for angle, reach in ((-2.8, 8), (-2.25, 11), (-1.65, 12), (-1.05, 11), (-0.4, 8)):
        for s in range(reach):
            x = 8 + math.cos(angle) * s
            y = 15 + math.sin(angle) * s + s * s / (reach * 2.2)
            p.put(x, y, GRASS[4] if s > reach - 3 else GRASS[3])
            if s % 2:
                p.put(x, y + 1, GRASS[2])
                p.put(x, y + 2, GRASS[1])
    return p


def mushrooms(frame):
    """Three frames of a slow pulse."""
    p = tuft(43, 4, 4)
    for x, tall, half in ((5, 6, 3), (11, 4, 2), (8, 2, 1)):
        top = 15 - tall
        for y in range(top + 1, 16):
            p.put(x, y, STONE[1])
        for dx in range(-half, half + 1):
            p.put(x + dx, top, GLOW)
        for dx in range(-half + 1, half):
            p.put(x + dx, top - 1, PALE if frame == 2 else GLOW)
        p.put(x - 1 if half > 1 else x, top - 1, PALE)
        if frame >= 1:
            p.put(x, top - 2, GLOW)
    if frame == 2:
        for x, y in ((1, 7), (9, 6), (14, 9), (3, 4)):
            p.put(x, y, GLOW)
    return p


def mossy_stone():
    p = Patch(16, 16)
    stone(p, 7.5, 12.5, 5.5, 3.4)
    for x in range(4, 12):
        p.put(x, 9 + (x in (4, 11)), GRASS[3])
        if x % 3:
            p.put(x, 10 + (x in (4, 11)), GRASS[2])
    return p


def root_hump():
    p = Patch(16, 16)
    for x in range(1, 15):
        y = 15 - int(round(5 * math.sin((x - 1) / 13 * math.pi)))
        p.put(x, y - 1, INK)
        p.put(x, y, SOIL[4])
        p.put(x, y + 1, SOIL[3])
        p.put(x, y + 2, SOIL[1])
    return p


def vine_ladder():
    """Two hanging vines joined by wooden rungs, to climb. Stacks without a seam."""
    p = Patch(16, 16)
    for y in range(16):
        for x, wobble in ((3, 0), (12, 1)):
            sway = 1 if (y // 4) % 2 else 0
            p.put(x + sway * wobble, y, GRASS[2])
            p.put(x + sway * wobble - 1, y, GRASS[0])
            p.put(x + sway * wobble + 1, y, GRASS[3])
    for y in (1, 9):                                   # the rungs: pale wood with a dark underside
        for x in range(2, 14):
            p.put(x, y, SOIL[4])
            p.put(x, y + 1, SOIL[3])
            p.put(x, y + 2, INK)
    for y, x in ((5, 1), (12, 14), (14, 2), (3, 13)):  # a few leaves
        p.put(x, y, GRASS[4])
        p.put(x + 1, y, GRASS[3])
    return p


def main():
    sheet = Image.new("RGBA", (128, 192), (0, 0, 0, 0))

    def place(tile, patch, x=0, y=0):
        sheet.paste(patch.image.crop((x, y, x + 16, y + 16)), (tile % 8 * 16, tile // 8 * 16))

    plants = {1: tuft(51, 6, 7), 2: tuft(52, 8, 12), 3: flowers(), 4: fern(), 5: mushrooms(0), 6: mushrooms(1),
              7: mushrooms(2), 8: mossy_stone(), 9: root_hump()}
    for tile, patch in plants.items():
        place(tile, patch)

    earth = ground()
    for row in range(4):
        for column in range(16):
            place(32 + row * 16 + column, earth, column * 16, row * 16)

    middle = Patch(64, 16, wrap_x=True)
    log(middle, random.Random(10))
    place(10, log_end(True))
    for i in range(4):
        place(11 + i, middle, i * 16)
    place(15, log_end(False))

    hump = bank()
    for row in range(2):
        for column in range(3):
            place(16 + row * 3 + column, hump, column * 16, row * 16)

    west, east = trunk(True), trunk(False)
    for tile, patch, y in ((24, west, 0), (25, west, 16), (26, east, 0), (27, east, 16)):
        place(tile, patch, 0, y)
    place(22, vine_ladder())
    place(28, trunk_base(west, True))
    place(29, trunk_base(east, False))

    colours = {c for _, c in sheet.getcolors(100000) if c[3]}
    assert len(colours) <= 15, len(colours)
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / "tiles_forest.png")
    print("tiles_forest", sheet.size, len(colours), "colours")


if __name__ == "__main__":
    main()
