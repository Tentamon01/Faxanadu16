"""Small helpers shared by the art scripts: a wrapping canvas, noise, cell patterns and dithering.

Needs Pillow. Everything is deterministic: the same script gives the same pictures.
"""
import math
import random
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "content" / "world" / "assets"

BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def dither(x, y):
    """-0.5 .. 0.5 in an ordered 4 x 4 pattern."""
    return (BAYER[int(y) % 4][int(x) % 4] + 0.5) / 16 - 0.5


def pick(ramp, value, x=None, y=None, spread=0.8):
    """A colour from `ramp` (dark to light) for value 0..1, dithered between neighbours when x, y are given."""
    level = value * len(ramp)
    if x is not None:
        level += dither(x, y) * spread
    return ramp[max(0, min(len(ramp) - 1, int(level)))]


class Canvas:
    """RGBA pixels that can wrap sideways or up and down. A colour of None is transparent."""

    def __init__(self, w, h, wrap_x=False, wrap_y=False):
        self.w, self.h, self.wrap_x, self.wrap_y = w, h, wrap_x, wrap_y
        self.image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.pixels = self.image.load()

    def _place(self, x, y):
        x, y = math.floor(x), math.floor(y)
        if self.wrap_x:
            x %= self.w
        if self.wrap_y:
            y %= self.h
        if 0 <= x < self.w and 0 <= y < self.h:
            return x, y
        return None

    def put(self, x, y, colour):
        at = self._place(x, y)
        if at:
            self.pixels[at] = (colour[0], colour[1], colour[2], 255) if colour else (0, 0, 0, 0)

    def get(self, x, y):
        at = self._place(x, y)
        if at:
            r, g, b, a = self.pixels[at]
            if a:
                return (r, g, b)
        return None

    def rect(self, x, y, w, h, colour):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.put(xx, yy, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry)) + 1):
            for x in range(int(math.floor(cx - rx)), int(math.ceil(cx + rx)) + 1):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                    self.put(x, y, colour)

    def disc(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def polygon(self, points, colour):
        """Fills by pixel centres; `colour` may be a function of (x, y)."""
        ys = [p[1] for p in points]
        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
            crossings = []
            j = len(points) - 1
            for i in range(len(points)):
                (ax, ay), (bx, by) = points[i], points[j]
                if (ay > y + 0.5) != (by > y + 0.5):
                    crossings.append((bx - ax) * (y + 0.5 - ay) / (by - ay) + ax)
                j = i
            crossings.sort()
            for left, right in zip(crossings[::2], crossings[1::2]):
                for x in range(int(math.ceil(left - 0.5)), int(math.floor(right - 0.5)) + 1):
                    self.put(x, y, colour(x, y) if callable(colour) else colour)

    def line(self, a, b, colour, width=1):
        (x0, y0), (x1, y1) = a, b
        steps = int(max(abs(x1 - x0), abs(y1 - y0), 1) * 2)
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s / steps
            y = y0 + (y1 - y0) * s / steps
            if width <= 1:
                self.put(x, y, colour)
            else:
                self.disc(x + 0.5, y + 0.5, width / 2, colour)

    def outline(self, colour, only_below=False):
        """Rings the opaque pixels with `colour`."""
        ring = []
        sides = ((0, -1),) if only_below else ((1, 0), (-1, 0), (0, 1), (0, -1))
        for y in range(self.h):
            for x in range(self.w):
                if self.get(x, y) is None and any(self.get(x + dx, y + dy) for dx, dy in sides):
                    ring.append((x, y))
        for x, y in ring:
            self.put(x, y, colour)

    def paste(self, other, x, y):
        for yy in range(other.h):
            for xx in range(other.w):
                c = other.get(xx, yy)
                if c:
                    self.put(x + xx, y + yy, c)

    def flipped(self):
        out = Canvas(self.w, self.h, self.wrap_x, self.wrap_y)
        out.image = self.image.transpose(Image.FLIP_LEFT_RIGHT)
        out.pixels = out.image.load()
        return out

    def colours(self):
        return {c[:3] for _, c in self.image.getcolors(1000000) if c[3]}

    def save(self, name, limit=15, folder=ASSETS):
        count = len(self.colours())
        assert limit is None or count <= limit, (name, count)
        folder.mkdir(parents=True, exist_ok=True)
        self.image.save(folder / (name + ".png"))
        print(f"{name}: {self.w}x{self.h}, {count} colours")


class Noise:
    """Smooth value noise. `px` / `py` make it repeat every that many cells."""

    def __init__(self, seed):
        rng = random.Random(seed)
        self.table = [rng.random() for _ in range(4096)]

    def at(self, x, y, px=None, py=None):
        xi, yi = math.floor(x), math.floor(y)
        fx, fy = x - xi, y - yi
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

        def corner(i, j):
            if px:
                i %= px
            if py:
                j %= py
            return self.table[(i * 157 + j * 2309) % 4096]

        top = corner(xi, yi) + (corner(xi + 1, yi) - corner(xi, yi)) * fx
        bottom = corner(xi, yi + 1) + (corner(xi + 1, yi + 1) - corner(xi, yi + 1)) * fx
        return top + (bottom - top) * fy

    def fractal(self, x, y, cell, octaves=3, width=None, height=None):
        """0..1. Repeats every `width` / `height` pixels when given (they should be multiples of `cell`)."""
        total, weight, amplitude = 0.0, 0.0, 1.0
        for _ in range(octaves):
            px = max(1, round(width / cell)) if width else None
            py = max(1, round(height / cell)) if height else None
            total += self.at(x / cell, y / cell, px, py) * amplitude
            weight += amplitude
            amplitude *= 0.5
            cell /= 2
        return total / weight


class Cells:
    """Jittered cells (stones, clods, leaves). at() gives (gap to the next cell, dx, dy, id)."""

    def __init__(self, seed, cell_w, cell_h, width=None, height=None, jitter=0.42):
        self.seed, self.cw, self.ch = seed, cell_w, cell_h
        self.columns = round(width / cell_w) if width else None
        self.rows = round(height / cell_h) if height else None
        if self.columns:
            self.cw = width / self.columns
        if self.rows:
            self.ch = height / self.rows
        self.jitter = jitter
        self.cache = {}

    def _seed_at(self, i, j):
        key = (i % self.columns if self.columns else i, j % self.rows if self.rows else j)
        if key not in self.cache:
            rng = random.Random(self.seed * 1000003 + key[0] * 7919 + key[1] * 104729)
            self.cache[key] = (rng.uniform(-self.jitter, self.jitter), rng.uniform(-self.jitter, self.jitter),
                               rng.random())
        jx, jy, tone = self.cache[key]
        offset = 0.5 if j % 2 else 0.0
        return (i + 0.5 + offset + jx) * self.cw, (j + 0.5 + jy) * self.ch, tone, key

    def at(self, x, y, squash=1.0):
        ci, cj = int(x // self.cw), int(y // self.ch)
        best = second = (1e9, 0.0, 0.0, 0.0, None)
        for j in range(cj - 2, cj + 3):
            for i in range(ci - 2, ci + 3):
                sx, sy, tone, key = self._seed_at(i, j)
                dx, dy = x - sx, y - sy
                d = math.hypot(dx, dy * squash)
                if d < best[0]:
                    second, best = best, (d, dx, dy, tone, key)
                elif d < second[0]:
                    second = (d, dx, dy, tone, key)
        return second[0] - best[0], best[1], best[2], best[3]
