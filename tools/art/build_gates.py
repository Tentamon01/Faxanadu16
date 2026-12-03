"""Fronts for the ways between areas in content/world: two town gates and two cave openings.

    python tools/art/build_gates.py

Each picture is centred on its doorway and stands on the bottom row. At most 15 colours each.
Needs Pillow. The output is the same on every run. All art is original.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "content" / "world" / "assets"

INK = (12, 10, 20)
S1, S2, S3, S4 = (32, 36, 56), (56, 64, 88), (84, 96, 118), (124, 138, 152)
W1, W2, W3 = (40, 24, 32), (78, 48, 40), (124, 84, 52)
LAMP, GLOW = (255, 216, 120), (206, 122, 52)
R1, R2 = (96, 40, 54), (146, 66, 62)
LEAF, MIST = (34, 66, 56), (44, 84, 128)


def new(w, h):
    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return image, ImageDraw.Draw(image)


def box(d, x0, y0, x1, y1, fill, light, dark):
    d.rectangle((x0, y0, x1, y1), fill=fill)
    d.line((x0, y0, x1, y0), fill=light)
    d.line((x0, y0, x0, y1), fill=light)
    d.line((x0, y1, x1, y1), fill=dark)
    d.line((x1, y0, x1, y1), fill=dark)


def gate(sign):
    """An open timber gate on stone footings, with a small tiled roof. The middle is see-through."""
    image, d = new(96, 88)
    for side, x in ((1, 12), (-1, 72)):
        # Stone footing and the post above it.
        d.rectangle((x - 2, 63, x + 13, 87), fill=INK)
        for row, y in enumerate((64, 72, 80)):
            split = x + (3 if row % 2 else 7)
            box(d, x - 1, y, split, y + 7, S2, S3, S1)
            box(d, split + 1, y, x + 12, y + 7, S2, S3, S1)
        box(d, x + 1, 24, x + 10, 63, W2, W3, W1)
        for gx in (x + 4, x + 7):
            d.line((gx, 27, gx, 60), fill=W1)
        for y in (34, 54):
            box(d, x, y, x + 11, y + 2, S1, S3, INK)
        # The gate leaf, swung open, seen almost edge on.
        leaf = x + 12 if side > 0 else x - 6
        box(d, leaf, 42, leaf + 5, 85, W2, W3, W1)
        d.line((leaf + 2, 44, leaf + 2, 83), fill=W1)
        for y in (49, 76):
            d.line((leaf, y, leaf + 5, y), fill=INK)
        # A lantern on the outer face of each post.
        lx = x - 7 if side > 0 else x + 13
        d.line((lx + 2, 38, x + 5, 38), fill=INK)
        d.line((lx + 2, 38, lx + 2, 41), fill=INK)
        box(d, lx, 42, lx + 5, 50, GLOW, INK, INK)
        d.rectangle((lx + 2, 44, lx + 3, 47), fill=LAMP)
    # Braces, crossbeam and roof.
    for a, b in (((23, 38), (33, 28)), ((72, 38), (62, 28))):
        d.line((a, b), fill=INK, width=4)
        d.line((a, b), fill=W2, width=2)
    box(d, 6, 22, 89, 29, W2, W3, W1)
    d.polygon(((1, 21), (14, 4), (81, 4), (94, 21)), fill=R1, outline=INK)
    for row, y in enumerate(range(6, 21, 4)):
        half = (y - 4) * 13 // 17
        left, right = 14 - half, 81 + half
        d.line((left + 1, y + 3, right - 1, y + 3), fill=INK)
        for x in range(left + 2 + row % 2 * 4, right - 3, 8):
            d.line((x, y, x + 4, y), fill=R2)
            d.line((x + 6, y, x + 6, y + 2), fill=INK)
    box(d, 13, 2, 82, 4, W2, W3, INK)
    box(d, 0, 20, 95, 22, W2, W3, INK)
    # Hanging picture sign.
    for x in (41, 54):
        d.line((x, 30, x, 33), fill=S3)
    box(d, 37, 33, 58, 49, W1, W3, INK)
    if sign == "house":
        d.polygon(((41, 41), (47, 36), (48, 36), (54, 41)), fill=R2)
        d.rectangle((43, 42, 52, 46), fill=S4)
        d.rectangle((47, 43, 48, 46), fill=W1)
        d.rectangle((44, 43, 45, 44), fill=LAMP)
    else:
        for top, half in ((35, 3), (38, 5), (41, 7)):
            d.polygon(((47, top), (48, top), (48 + half, top + 4), (47 - half, top + 4)), fill=LEAF, outline=S4)
        d.rectangle((47, 46, 48, 47), fill=W3)
    return image


def cave(seed, outside):
    """A mound of boulders around an opening: dark going in, moonlit forest going out."""
    rng = random.Random(seed)
    w, h = 96, 80
    image, d = new(w, h)
    pixels = image.load()

    def edge(cx, rx, ry, jitter):
        points = []
        for i in range(15):
            angle = math.pi * i / 14
            wobble = 1 + rng.uniform(-jitter, jitter)
            points.append((cx - math.cos(angle) * rx * wobble, h - 1 - math.sin(angle) * ry * wobble))
        return [(cx - rx, h)] + points + [(cx + rx, h)]

    mound = edge(48, 46, 74, 0.09)
    mask = Image.new("1", (w, h), 0)
    ImageDraw.Draw(mask).polygon(mound, fill=1)
    # Boulders: each pixel belongs to its nearest seed, and is lit from the upper left of that seed.
    seeds = [(gx * 13 + rng.randint(-4, 4), gy * 11 + rng.randint(-4, 4) + (gx % 2) * 5)
             for gx in range(9) for gy in range(9)]
    for y in range(h):
        for x in range(w):
            if not mask.getpixel((x, y)):
                continue
            near = sorted((math.hypot(x - sx, (y - sy) * 1.15), sx, sy) for sx, sy in seeds)[:2]
            gap = near[1][0] - near[0][0]
            _, sx, sy = near[0]
            lit = (sx - x) + (sy - y) * 1.5 + rng.uniform(-2.5, 2.5)
            pixels[x, y] = (INK if gap < 1.2 else S4 if lit > 8 else S3 if lit > 3 else S2 if lit > -4 else S1) + (255,)
    d.line(mound, fill=INK)

    mouth = edge(48, 21, 52, 0.1)
    d.polygon(mouth, fill=S1 if not outside else MIST)
    inner = [(48 + (x - 48) * 0.78, h - (h - y) * 0.84) for x, y in mouth]
    if outside:
        d.polygon(inner, fill=MIST)
        for x, top in ((34, 52), (41, 44), (55, 48), (63, 56)):
            for step in range(4):
                y = top + step * 6
                d.polygon(((x, y), (x + 3 + step * 2, y + 9), (x - 3 - step * 2, y + 9)), fill=LEAF)
        d.rectangle((30, 72, 66, 79), fill=LEAF)
        d.ellipse((50, 36, 55, 41), fill=LAMP)
    else:
        d.polygon(inner, fill=INK)
    d.line(mouth, fill=INK, width=2)
    # Stalactites over the opening and a few loose stones at its feet.
    for x, length in ((37, 7), (44, 11), (53, 8), (60, 5)):
        top = next(y for y in range(h) if pixels[x, y][:3] in (INK, MIST, S1) and y > 20)
        d.polygon(((x - 3, top), (x + 3, top), (x, top + length)), fill=S2, outline=INK)
    for x, size in ((22, 5), (29, 3), (69, 4), (76, 6)):
        box(d, x - size, h - size - 1, x + size, h - 1, S2, S4, INK)
    # Roots from the world tree creep over the rock.
    for start in (24, 66, 78):
        x, y = start, next(y for y in range(h) if pixels[start, y][3])
        for _ in range(rng.randint(18, 30)):
            d.rectangle((x, y, x + 1, y + 1), fill=W2)
            d.point((x, y), fill=W3)
            x, y = x + rng.choice((-1, 0, 0, 1)), y + 1
    return image


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pictures = {"gate_to_forest": gate("tree"), "gate_to_town": gate("house"),
                "cave_mouth": cave(5, outside=False), "cave_exit": cave(9, outside=True)}
    for name, picture in pictures.items():
        colours = {c for _, c in picture.getcolors(100000) if c[3]}
        assert len(colours) <= 15, (name, len(colours))
        picture.save(OUT / (name + ".png"))
        print(name, picture.size, len(colours), "colours")


if __name__ == "__main__":
    main()
