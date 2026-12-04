"""Part-by-part painter for characters, the method of the hero's rig.

A part is a mask of pixels. Painting it lays a flat middle tone with a lit edge towards the upper
left, a shadow edge towards the lower right and a dark line where it overlaps what is already there.
Colours are one-letter keys until the figure is turned into a picture.
"""
import math

from pixels import Canvas


class Figure:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = {}

    # ---- Masks -----------------------------------------------------------------------------

    def _inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def limb(self, x1, y1, x2, y2, r1, r2=None):
        """A capsule that tapers from r1 to r2."""
        r2 = r1 if r2 is None else r2
        vx, vy = x2 - x1, y2 - y1
        length = vx * vx + vy * vy
        reach = max(r1, r2)
        mask = set()
        for y in range(math.floor(min(y1, y2) - reach), math.ceil(max(y1, y2) + reach) + 1):
            for x in range(math.floor(min(x1, x2) - reach), math.ceil(max(x1, x2) + reach) + 1):
                px, py = x + 0.5, y + 0.5
                t = max(0.0, min(1.0, ((px - x1) * vx + (py - y1) * vy) / length)) if length else 0.0
                radius = r1 + (r2 - r1) * t
                if (px - x1 - vx * t) ** 2 + (py - y1 - vy * t) ** 2 <= radius * radius and self._inside(x, y):
                    mask.add((x, y))
        return mask

    def poly(self, points):
        mask = set()
        ys = [p[1] for p in points]
        for y in range(max(0, math.floor(min(ys))), min(self.h, math.ceil(max(ys)) + 1)):
            crossings = []
            j = len(points) - 1
            for i in range(len(points)):
                (ax, ay), (bx, by) = points[i], points[j]
                if (ay > y + 0.5) != (by > y + 0.5):
                    crossings.append((bx - ax) * (y + 0.5 - ay) / (by - ay) + ax)
                j = i
            crossings.sort()
            for left, right in zip(crossings[::2], crossings[1::2]):
                for x in range(max(0, math.ceil(left - 0.5)), min(self.w, math.floor(right - 0.5) + 1)):
                    mask.add((x, y))
        return mask

    def ellipse(self, cx, cy, rx, ry):
        return {(x, y)
                for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1)
                for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1)
                if self._inside(x, y) and ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1}

    # ---- Painting ----------------------------------------------------------------------------

    def paint(self, mask, ramp, line=True, depth=1):
        """ramp is (shadow, middle, light). `depth` widens the shadow side."""
        shadow, middle, light = ramp
        if line:
            for (x, y) in list(self.g):
                if (x, y) not in mask and ((x - 1, y) in mask or (x + 1, y) in mask or (x, y - 1) in mask
                                           or (x, y + 1) in mask):
                    self.g[(x, y)] = shadow
        for x, y in mask:
            colour = middle
            if (x + 1, y) not in mask or (x, y + 1) not in mask or any(
                    (x + k, y + k - 1) not in mask for k in range(2, depth + 2)):
                colour = shadow
            elif (x - 1, y) not in mask or (x, y - 1) not in mask:
                colour = light
            self.g[(x, y)] = colour

    def fill(self, mask, key, only_over=None):
        """Colours the mask; with `only_over`, only where the figure already has one of those keys."""
        for at in mask:
            if only_over is None or (at in self.g and self.g[at] in only_over):
                self.g[at] = key

    def set(self, x, y, key):
        x, y = math.floor(x), math.floor(y)
        if self._inside(x, y):
            if key is None:
                self.g.pop((x, y), None)
            else:
                self.g[(x, y)] = key

    def line(self, a, b, key):
        (x0, y0), (x1, y1) = a, b
        steps = int(max(abs(x1 - x0), abs(y1 - y0), 1) * 2)
        for s in range(steps + 1):
            self.set(x0 + (x1 - x0) * s / steps, y0 + (y1 - y0) * s / steps, key)

    def stamp(self, rows, ox, oy):
        """Hand-placed pixel rows; '.' leaves the pixel alone."""
        ox, oy = round(ox), round(oy)
        for r, text in enumerate(rows):
            for c, key in enumerate(text):
                if key != ".":
                    self.set(ox + c, oy + r, key)

    def outline(self, key="o"):
        edge = [(x, y) for y in range(self.h) for x in range(self.w)
                if (x, y) not in self.g and any((x + dx, y + dy) in self.g
                                                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for at in edge:
            self.g[at] = key

    def picture(self, palette, mirrored=False):
        out = Canvas(self.w, self.h)
        for (x, y), key in self.g.items():
            out.put(self.w - 1 - x if mirrored else x, y, palette[key])
        return out
