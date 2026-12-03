"""Snowy mountain backgrounds for content/world, painted from a small 3D height field.

    python tools/art/build_mountains.py

Writes mountains_far.png and mountains_near.png (768 x 128, seamless horizontally, at most 15 colours
each). Each range is a set of uneven summits joined by crooked ridges, eroded with noise, lit from the
upper left and seen from the front. Needs Pillow. The output is the same on every run. All art is original.
"""
import math
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "content" / "world" / "assets"
W, H = 768, 128
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def noise_field(seed):
    rng = random.Random(seed)
    table = [rng.random() for _ in range(4096)]

    def value(x, y, period):
        xi, yi = math.floor(x), math.floor(y)
        fx, fy = x - xi, y - yi
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

        def at(i, j):
            return table[((i % period) * 131 + j * 1709) % 4096]

        top = at(xi, yi) + (at(xi + 1, yi) - at(xi, yi)) * fx
        bottom = at(xi, yi + 1) + (at(xi + 1, yi + 1) - at(xi, yi + 1)) * fx
        return top + (bottom - top) * fy

    return value


def fractal(value, x, y, cell, octaves, ridged=False):
    """Noise in 0..1 that repeats every W pixels in x. `cell` must divide W."""
    total, weight, amplitude = 0.0, 0.0, 1.0
    for _ in range(octaves):
        n = value(x / cell, y / cell, max(1, round(W / cell)))
        if ridged:
            n = 1 - abs(2 * n - 1)
        total += n * amplitude
        weight += amplitude
        amplitude *= 0.52
        cell /= 2
    return total / weight


def height_field(seed, summits, depth, ridge_z):
    """summits: (x, height, slope). Neighbouring summits are joined by sagging ridges."""
    value = noise_field(seed)
    rng = random.Random(seed + 1)
    segments = []
    for i, (x, h, slope) in enumerate(summits):
        nx, nh, nslope = summits[(i + 1) % len(summits)]
        if nx <= x:
            nx += W
        z = ridge_z + rng.uniform(-10, 10)
        # The crest between two summits drops to a saddle somewhere off-centre.
        t = rng.uniform(0.35, 0.65)
        saddle = (x + (nx - x) * t, min(h, nh) * rng.uniform(0.45, 0.68), z + rng.uniform(-14, 14))
        segments.append(((x, h, z), saddle, slope))
        segments.append((saddle, (nx, nh, z), nslope))
        # Spurs run from each summit toward the viewer, never straight.
        for side in (-1, 1):
            elbow = (x + side * rng.uniform(8, 26), h * rng.uniform(0.55, 0.72), z - rng.uniform(12, 22))
            foot = (elbow[0] + side * rng.uniform(-6, 30), h * rng.uniform(0.12, 0.3), z - rng.uniform(30, 44))
            segments.append(((x, h, z), elbow, slope * 1.5))
            segments.append((elbow, foot, slope * 1.7))

    field = []
    for zi in range(depth):
        row = []
        for x in range(W):
            wx = x + (fractal(value, x, zi, 48, 3) - 0.5) * 26
            wz = zi + (fractal(value, x, zi + 300, 32, 3) - 0.5) * 24
            best = 0.0
            for (ax, ah, az), (bx, bh, bz), slope in segments:
                for shift in (-W, 0, W):
                    px = wx + shift
                    if px < min(ax, bx) - 110 or px > max(ax, bx) + 110:
                        continue
                    dx, dz = bx - ax, bz - az
                    t = max(0.0, min(1.0, ((px - ax) * dx + (wz - az) * dz) / (dx * dx + dz * dz)))
                    d = math.hypot(px - ax - dx * t, wz - az - dz * t)
                    best = max(best, ah + (bh - ah) * t - d * slope)
            crag = fractal(value, wx, wz * 1.4, 24, 4, ridged=True) - 0.62
            fine = fractal(value, wx, wz, 8, 2) - 0.5
            strength = min(1.0, best / 30)
            row.append(max(0.0, best + (crag * 22 + fine * 5) * strength))
        field.append(row)
    return field, value


def render(field, value, rock, snow, mist, base, snow_line, fade_from):
    """Front view: nearer rows are drawn first and hide what is behind them."""
    depth = len(field)
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pixels = image.load()
    light = (-0.78, 0.50, -0.38)
    for x in range(W):
        top = H
        for z in range(depth - 1):
            h = field[z][x]
            y = int(base - h - z * 0.16)
            if y >= top or h <= 0.5:
                continue
            dx = (field[z][(x + 2) % W] - field[z][(x - 2) % W]) / 4
            dz = (field[min(depth - 1, z + 2)][x] - field[max(0, z - 2)][x]) / 4
            length = math.sqrt(dx * dx + 1 + dz * dz)
            lit = (-dx * light[0] + light[1] - dz * light[2]) / length
            steep = math.hypot(dx, dz)
            for py in range(max(0, y), min(top, H)):
                d = (BAYER[py % 4][x % 4] + 0.5) / 16 - 0.5
                altitude = base - py - z * 0.16
                # Snow lies high up and in the gullies, and slides off steep rock.
                streak = fractal(value, x + py * 0.35, py * 0.22, 6, 2) - 0.5
                cover = (altitude - snow_line) / 20 + streak * 3.2 - max(0.0, steep - 1.15) * 0.9
                ramp = snow if cover + d * 0.35 > 0 else rock
                grain = fractal(value, x, py * 2.0, 4, 2) - 0.5
                tone = max(0.0, min(0.999, lit * 0.95 + 0.12 + grain * 0.22))
                colour = ramp[max(0, min(len(ramp) - 1, int(tone * len(ramp) + d * 0.7)))]
                haze = (py - fade_from) / 26 + (fractal(value, x, py * 3.0, 64, 3) - 0.5) * 1.4
                if haze + d > 0.5:
                    colour = mist[1] if haze + d > 1.15 else mist[0]
                pixels[x, py] = colour + (255,)
            top = y
        # The foot of the range is solid mist.
        for py in range(max(top, int(fade_from) + 30), H):
            pixels[x, py] = mist[1] + (255,)
    return image


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    far = [(40, 66, 0.95), (132, 84, 1.15), (214, 58, 0.85), (330, 94, 1.05), (418, 62, 1.0),
           (505, 76, 1.2), (610, 56, 0.8), (688, 88, 1.1)]
    field, value = height_field(11, far, 96, 62)
    image = render(field, value,
                   rock=[(30, 42, 82), (40, 56, 100), (52, 72, 118)],
                   snow=[(58, 82, 132), (76, 106, 158), (102, 138, 188), (136, 170, 212)],
                   mist=[(40, 52, 94), (30, 38, 76)], base=116, snow_line=34, fade_from=78)
    image.save(OUT / "mountains_far.png")

    near = [(96, 74, 1.2), (176, 44, 0.9), (268, 56, 1.1), (452, 84, 1.25), (546, 42, 0.85), (652, 52, 1.0)]
    field, value = height_field(29, near, 96, 60)
    image = render(field, value,
                   rock=[(12, 18, 42), (20, 30, 60), (32, 46, 80), (48, 64, 100)],
                   snow=[(46, 70, 118), (68, 100, 152), (106, 146, 194), (156, 192, 226), (212, 232, 246)],
                   mist=[(28, 38, 74), (18, 28, 58)], base=134, snow_line=38, fade_from=96)
    image.save(OUT / "mountains_near.png")

    for name in ("mountains_far.png", "mountains_near.png"):
        picture = Image.open(OUT / name).convert("RGBA")
        colours = {c for _, c in picture.getcolors(100000) if c[3]}
        assert len(colours) <= 15, (name, len(colours))
        print(name, picture.size, len(colours), "colours")


if __name__ == "__main__":
    main()
