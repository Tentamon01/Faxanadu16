"""Turns generated reference pictures into true pixel art for the game.

    python tools/art/import_reference.py faces|bodies <sheet> <output folder> <who> ...   (8 names; "-" skips one)
    python tools/art/import_reference.py strip <sheet> <output folder> <who> ...   (a row of faces over a row of
        standing bodies, as many columns as names; labels under the faces are ignored)

Generated "pixel art" has a blurry, uneven grid and thousands of colours. This takes a figure out of its
sheet, scales it onto the game's pixel grid, reduces it to a small shared palette, removes stray single
pixels, restores the dark outline, and writes
    content/world/assets/face_<who>.png   48 x 44, a dark backdrop baked in
    content/world/assets/npc_<who>.png    eight 32 x 48 pictures (breathing, a blink, a little habit)
The reference pictures stay outside the repository. All resulting art is original.
"""
import sys
from pathlib import Path
from collections import Counter, deque

from PIL import Image

from pixels import ASSETS, Canvas

INK = (20, 12, 28)
BACKDROP = [(22, 24, 50), (30, 34, 66)]


def background_mask(img, tolerance, corner=(2, 2)):
    """Pixels joined to the border that look like the backdrop; everything else is the figure."""
    w, h = img.size
    px = img.load()
    ref = px[corner]

    def near(c):
        return sum(abs(c[i] - ref[i]) for i in range(3)) <= tolerance

    seen = [[False] * w for _ in range(h)]
    queue = deque()
    for x in range(w):
        queue.append((x, 0))
        queue.append((x, h - 1))
    for y in range(h):
        queue.append((0, y))
        queue.append((w - 1, y))
    while queue:
        x, y = queue.popleft()
        if not (0 <= x < w and 0 <= y < h) or seen[y][x] or not near(px[x, y][:3]):
            continue
        seen[y][x] = True
        queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return seen


def cut(img, box, tolerance=60, keep_bottom=False):
    """The figure inside `box` as an RGBA image with a clear backdrop, trimmed to its edges."""
    part = img.crop(box).convert("RGB")
    gone = background_mask(part, tolerance)
    out = Image.new("RGBA", part.size, (0, 0, 0, 0))
    src, dst = part.load(), out.load()
    for y in range(part.height):
        for x in range(part.width):
            if not gone[y][x]:
                dst[x, y] = src[x, y] + (255,)
    return out.crop(out.getbbox())


def fit(figure, width, height, align="bottom"):
    """Scales a figure down, keeping its shape, to the largest size within width x height."""
    scale = min(width / figure.width, height / figure.height)
    w, h = max(1, round(figure.width * scale)), max(1, round(figure.height * scale))
    # Area averaging gives each game pixel the average of the blurry block it covers.
    return figure.resize((w, h), Image.BOX)


def is_skin(c):
    r, g, b = c
    return r > 140 and r > g + 18 and g > b + 8 and r - b < 140


def dist(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(3))


def weighted_palette(colours, weights, k, rounds=12):
    """k-means over (colour, weight) pairs, seeded by repeatedly taking the colour farthest from the palette."""
    unique = {}
    for c, w in zip(colours, weights):
        unique[c] = unique.get(c, 0) + w
    pts = list(unique.items())
    centres = [max(pts, key=lambda t: t[1])[0]]
    while len(centres) < k and len(centres) < len(pts):
        far = max(pts, key=lambda t: min(dist(t[0], c) for c in centres) * (t[1] ** 0.5))
        centres.append(far[0])
    for _ in range(rounds):
        sums = [[0.0, 0.0, 0.0, 0.0] for _ in centres]
        for c, w in pts:
            i = min(range(len(centres)), key=lambda j: dist(c, centres[j]))
            for ch in range(3):
                sums[i][ch] += c[ch] * w
            sums[i][3] += w
        centres = [tuple(round(v / t[3]) for v in t[:3]) if t[3] else c for t, c in zip(sums, centres)]
    return centres


def clean(canvas_rgba, colours, passes=1):
    """Palette reduction that spends colours on skin and on the small marks round it (eyes, brows, mouth),
    then removal of single odd pixels. Returns {(x, y): colour} for the opaque pixels."""
    w, h = canvas_rgba.size
    px = canvas_rgba.load()
    opaque = {(x, y) for y in range(h) for x in range(w) if px[x, y][3] >= 128}
    rgb = {at: px[at][:3] for at in opaque}
    skin = {at for at, c in rgb.items() if is_skin(c)}
    weights = {}
    for at, c in rgb.items():
        near_skin = any((at[0] + dx, at[1] + dy) in skin for dx in range(-2, 3) for dy in range(-2, 3))
        weights[at] = 4.0 if at in skin else (5.0 if near_skin else 1.0)
    ats = list(rgb)
    palette = weighted_palette([rgb[a] for a in ats], [weights[a] for a in ats], colours)
    labels = {at: min(range(len(palette)), key=lambda j: dist(rgb[at], palette[j])) for at in ats}
    for _ in range(passes):
        changed = {}
        for (x, y), label in labels.items():
            near = [labels.get((x + dx, y + dy)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            near = [n for n in near if n is not None]
            if len(near) >= 3 and all(n != label for n in near):
                best = Counter(near).most_common(1)[0][0]
                if dist(palette[label], palette[best]) < 3600:     # only a near miss; a pupil stays
                    changed[(x, y)] = best
        labels.update(changed)
    return {at: palette[label] for at, label in labels.items()}, opaque


def drop_specks(pixels, minimum=6):
    """Removes pieces smaller than `minimum` pixels that float free of the figure."""
    left = set(pixels)
    keep = {}
    while left:
        start = left.pop()
        part, todo = {start}, [start]
        while todo:
            x, y = todo.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    at = (x + dx, y + dy)
                    if at in left:
                        left.discard(at)
                        part.add(at)
                        todo.append(at)
        if len(part) >= minimum:
            keep.update({at: pixels[at] for at in part})
    return keep


def outline(pixels, colour=INK, keep_edge=None):
    """A one pixel dark line round the shape, except along edges named in keep_edge (a set of 'b')."""
    solid = set(pixels)
    edge = {}
    for (x, y) in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            at = (x + dx, y + dy)
            if at not in solid:
                edge[at] = colour
    return edge


def darken_rim(pixels, colour=INK):
    """The reference outlines are uneven. Dark pixels on the rim all become the one ink colour."""
    solid = set(pixels)
    out = dict(pixels)
    for (x, y) in solid:
        if any((x + dx, y + dy) not in solid for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            if sum(pixels[(x, y)]) < 210:
                out[(x, y)] = colour
    return out


def face_picture(img, cell, colours=16):
    figure = cut(img, cell, tolerance=70)
    small = fit(figure, 46, 43)
    reduced, opaque = clean(small, colours)
    px = drop_specks(darken_rim(reduced))
    canvas = Canvas(48, 44)
    # A dark backdrop, a little lighter at the top left where the light falls.
    for y in range(44):
        for x in range(48):
            canvas.put(x, y, BACKDROP[1] if (x + y) % 11 == 0 and x + y < 40 else BACKDROP[0])
    ox = (48 - small.width) // 2
    oy = 44 - small.height
    for (x, y), colour in px.items():
        canvas.put(x + ox, y + oy, colour)
    for (x, y), colour in outline({(x + ox, y + oy): 1 for (x, y) in px}).items():
        if y < 44:
            canvas.put(x, y, colour)
    return canvas


SHEET_COLUMNS = (110, 288, 466, 644, 822, 1000, 1178, 1356)      # the eight characters of the body sheet
SHEET_ROWS = {"idle": (4, 140), "walk": (142, 282)}
BODY_SCALE = 0.39


def body_cells(img, column, colours=13):
    """Two cells (standing, stepping) of 32 x 48 sharing one palette, for the character in `column`."""
    figures = []
    for row in ("idle", "walk"):
        y0, y1 = SHEET_ROWS[row]
        x0 = SHEET_COLUMNS[column]
        figures.append(cut(img, (x0, y0, x0 + 178, y1), tolerance=70))
    # One scale for everybody keeps the cast in proportion; the standing figure sets the height.
    scale = min(BODY_SCALE, 46 / figures[0].height, 30 / max(f.width for f in figures))
    smalls = [f.resize((max(1, round(f.width * scale)), max(1, round(f.height * scale))), Image.BOX)
              for f in figures]
    tall = Image.new("RGBA", (max(s.width for s in smalls), sum(s.height for s in smalls)), (0, 0, 0, 0))
    y = 0
    for s in smalls:
        tall.paste(s, (0, y))
        y += s.height
    pixels, _ = clean(tall, colours)
    pixels = darken_rim(pixels)
    cells, y = [], 0
    for s in smalls:
        cell = {}
        ox = (32 - s.width) // 2
        oy = 47 - s.height
        for (px, py), colour in pixels.items():
            if y <= py < y + s.height:
                cell[(px + ox, py - y + oy)] = colour
        cell = drop_specks(cell)
        for at, colour in outline(cell).items():
            if 0 <= at[0] < 32 and 0 <= at[1] < 48:
                cell[at] = colour
        cells.append(cell)
        y += s.height
    return cells


def breathe(cell, shift):
    """The upper body sinks a pixel: rows above the waist move down, and the seam row is repeated."""
    if not shift:
        return cell
    ys = [y for _, y in cell]
    seam = min(ys) + round((max(ys) - min(ys)) * 0.55)
    out = {}
    for (x, y), colour in cell.items():
        if y < seam:
            out[(x, y + 1)] = colour
        else:
            out[(x, y)] = colour
        if y == seam:
            out[(x, y)] = colour
    for (x, y), colour in cell.items():
        if y == seam and (x, y + 0) not in out:
            out[(x, y)] = colour
    return out


def body_sheet(img, column, who, out_dir):
    idle, walk = body_cells(img, column)
    frames = [idle, idle, breathe(idle, 1), breathe(idle, 1), idle, breathe(idle, 1), walk, idle]
    sheet = Canvas(32 * 8, 48)
    for i, cell in enumerate(frames):
        for (x, y), colour in cell.items():
            sheet.put(i * 32 + x, y, colour)
    sheet.save("npc_" + who, limit=15, folder=out_dir)


def mode_resize(figure, width, height):
    """Each new pixel takes the most common colour of the block it covers: crisp where the source is already
    pixel art on a coarse grid, where averaging would smear small details such as eyes and cap brims."""
    sx, sy = figure.width / width, figure.height / height
    src = figure.load()
    out = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    dst = out.load()
    for y in range(height):
        for x in range(width):
            x0, x1 = int(x * sx), max(int(x * sx) + 1, int((x + 1) * sx))
            y0, y1 = int(y * sy), max(int(y * sy) + 1, int((y + 1) * sy))
            block = [src[i, j] for j in range(y0, min(y1, figure.height)) for i in range(x0, min(x1, figure.width))]
            solid = [c[:3] for c in block if c[3] >= 128]
            if len(solid) * 2 >= len(block) and solid:
                dst[x, y] = Counter((c[0] // 12, c[1] // 12, c[2] // 12) for c in solid).most_common(1)[0][0] + (0,)
                best = Counter((c[0] // 12, c[1] // 12, c[2] // 12) for c in solid).most_common(1)[0][0]
                mean = [c for c in solid if (c[0] // 12, c[1] // 12, c[2] // 12) == best]
                dst[x, y] = tuple(sum(c[k] for c in mean) // len(mean) for k in range(3)) + (255,)
    return out


STRIP_FACES = (10, 195)     # rows of the strip sheet: faces, then (below their labels) the standing bodies
STRIP_BODIES = (232, 445)


def strip_sheet(img, names, out_dir):
    cw = img.width / len(names)
    boxes = lambda y0, y1: [(round(i * cw), y0, round((i + 1) * cw), y1) for i in range(len(names))]
    for who, box in zip(names, boxes(*STRIP_FACES)):
        if who != "-":
            face_picture(img, box).save("face_" + who, limit=22, folder=out_dir)
    figures = [cut(img, box, tolerance=20) for box in boxes(*STRIP_BODIES)]   # dark hair is close to the backdrop
    scale = min(0.39, 46 / max(f.height for f in figures), 30 / max(f.width for f in figures))
    for who, figure in zip(names, figures):
        if who == "-":
            continue
        small = mode_resize(figure, max(1, round(figure.width * scale)), max(1, round(figure.height * scale)))
        pixels, _ = clean(small, 13)
        pixels = darken_rim(pixels)
        cell = {}
        ox, oy = (32 - small.width) // 2, 47 - small.height
        for (x, y), colour in pixels.items():
            cell[(x + ox, y + oy)] = colour
        # The sheet draws its own dark rim; drop it so the one outline added below is not a double ring.
        rim = {at for at, c in cell.items() if sum(c) < 150 and
               any((at[0] + dx, at[1] + dy) not in cell for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
        cell = drop_specks({at: c for at, c in cell.items() if at not in rim})
        for at, colour in outline(cell).items():
            if 0 <= at[0] < 32 and 0 <= at[1] < 48:
                cell[at] = colour
        step = {(x, y - 1): c for (x, y), c in cell.items()}   # one picture only: stepping is a small hop
        frames = [cell, cell, breathe(cell, 1), breathe(cell, 1), cell, breathe(cell, 1), step, cell]
        sheet = Canvas(32 * 8, 48)
        for i, frame in enumerate(frames):
            for (x, y), colour in frame.items():
                if 0 <= y < 48:
                    sheet.put(i * 32 + x, y, colour)
        sheet.save("npc_" + who, limit=15, folder=out_dir)


def main():
    mode = sys.argv[1]
    img = Image.open(sys.argv[2]).convert("RGB")
    out_dir = Path(sys.argv[3])
    names = sys.argv[4:]
    if mode == "strip":
        strip_sheet(img, names, out_dir)
        return
    if mode == "bodies":
        for i, who in enumerate(names):
            if who != "-":
                body_sheet(img, i, who, out_dir)
        return
    portraits = img
    cw, ch = portraits.width / 4, portraits.height / 2
    for i, who in enumerate(names):
        if who == "-":
            continue
        cell = (round((i % 4) * cw), round((i // 4) * ch), round((i % 4 + 1) * cw), round((i // 4 + 1) * ch))
        face_picture(portraits, cell).save("face_" + who, limit=22, folder=out_dir)


if __name__ == "__main__":
    main()
