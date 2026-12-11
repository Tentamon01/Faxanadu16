"""Interior backdrops of the dungeons, one pair per biome, drawn with the methods of the Roots art.

    python tools/art/build_dungeon_halls.py [biome ...]

    <biome>_hall      512 x 288, far: a wall of lit blocks (each block lit from the upper left, chipped, with dark
                      joints) with arched niches holding statues, lit vessels or barred windows; repeats both ways
    <biome>_hall_mid  512 x 288, near and mostly see-through: shaded pillars with capitals, and what hangs between
                      them (banners, chains, lanterns, icicles, roots); repeats both ways

    roots         rough stone with roots crossing it and moss in the joints, roots hanging from the vault
    lower_trunk   drowned timber: a wall of planks with slime; posts, braces, lanterns and dripping water
    branches      wind-cut sandstone in strata; pillars hung with orange wind banners
    high_boughs   blocks of ice with frozen glints; ice pillars and curtains of icicles
    crown         marble with a gold frieze; fluted columns, violet banners edged in gold, chains with lanterns

The layer list that uses them is in tools/content/build_layout.py (the dungeon theme). 15 colours at most per
picture. Needs Pillow. The output is the same on every run. All art is original.
"""
import math
import random
import sys

from pixels import Canvas, Noise, pick

W, H = 512, 288

LOOKS = {
    "roots": dict(ink=(8, 6, 14), stone=[(18, 14, 26), (28, 22, 36), (40, 32, 46), (56, 46, 58), (78, 66, 76)],
                  accent=[(46, 86, 66), (92, 150, 96)], extra=[(60, 40, 34), (100, 70, 50)],
                  light=[(70, 90, 140), (150, 180, 220)], block=(32, 16), kind="rough"),
    "lower_trunk": dict(ink=(4, 10, 12), stone=[(12, 22, 22), (20, 34, 32), (30, 48, 44), (44, 66, 58), (64, 90, 76)],
                        accent=[(30, 100, 76), (90, 200, 150)], extra=[(60, 44, 30), (110, 82, 52)],
                        light=[(170, 110, 50), (250, 200, 120)], block=(12, 48), kind="planks"),
    "branches": dict(ink=(18, 8, 18), stone=[(40, 20, 30), (62, 34, 42), (90, 52, 54), (124, 78, 68), (168, 112, 88)],
                     accent=[(190, 90, 40), (246, 160, 80)], extra=[(70, 40, 30), (120, 76, 44)],
                     light=[(200, 120, 70), (255, 200, 140)], block=(40, 10), kind="strata"),
    "high_boughs": dict(ink=(6, 10, 26), stone=[(20, 32, 60), (32, 50, 86), (48, 74, 116), (74, 108, 152),
                                                (116, 156, 200)],
                        accent=[(130, 196, 230), (230, 246, 255)], extra=[(40, 50, 80), (70, 84, 120)],
                        light=[(90, 160, 200), (190, 236, 255)], block=(48, 24), kind="ice"),
    "crown": dict(ink=(10, 4, 22), stone=[(26, 18, 46), (40, 30, 68), (60, 46, 94), (90, 72, 128), (136, 116, 176)],
                  accent=[(140, 100, 46), (230, 186, 96)], extra=[(90, 20, 56), (150, 40, 84)],
                  light=[(180, 140, 220), (240, 220, 255)], block=(32, 16), kind="marble"),
}


def blocks(look, seed):
    """The far wall: blocks in a running bond, lit from the upper left, chipped, darker toward the floor."""
    c = Canvas(W, H, wrap_x=True, wrap_y=True)
    rng = random.Random(seed)
    noise = Noise(seed)
    stone, ink, (bw, bh), kind = look["stone"], look["ink"], look["block"], look["kind"]
    tones = {}
    for y in range(H):
        course = y // bh
        shift = bw // 2 if course % 2 and kind != "planks" else 0
        for x in range(W):
            bx, by = (x + shift) % bw, y % bh
            key = (((x + shift) // bw) % (W // bw), course % (H // bh))
            tones.setdefault(key, rng.uniform(-0.12, 0.12))
            joint_x, joint_y = bx == bw - 1, by == bh - 1 and kind != "planks"
            if joint_x or joint_y:
                c.put(x, y, ink if joint_y or kind == "planks" else stone[0])
                continue
            value = 0.45 + tones[key] + (noise.fractal(x, y, 6, 2, W, H) - 0.5) * 0.35
            if kind == "planks":
                value += 0.25 if bx == 0 else -0.2 if bx == bw - 2 else 0
                if (y + key[0] * 13) % 48 == 0:
                    c.put(x, y, ink)                      # the end of a plank
                    continue
                if (x * 5 + y // 3) % 9 == 0:
                    value -= 0.15                         # grain
            else:
                if by == 0 or bx == 0:
                    value += 0.28
                elif by == bh - 2 or bx == bw - 2:
                    value -= 0.22
                if min(bx, bw - 2 - bx) + min(by, bh - 2 - by) == 0 and (x * 7 + y) % 3 == 0:
                    value -= 0.45                         # a chipped corner
            if kind == "strata" and (y + int(2 * math.sin(x / 23))) % 4 == 0:
                value -= 0.12
            if kind == "ice" and (x + y) % 23 == 0 and 2 < bx < bw - 4:
                c.put(x, y, look["accent"][0])            # a frozen glint
                continue
            value -= y / H * 0.15
            c.put(x, y, pick(stone[:4], value, x, y, 0.5))
    return c


def niche(c, look, cx, top, w, h):
    """An arched niche: a lit rim, deep shadow inside, a sill."""
    stone, ink = look["stone"], look["ink"]
    r = w / 2
    spring = top + r
    for y in range(top - 3, top + h + 4):
        for x in range(int(cx - r - 3), int(cx + r + 4)):
            dx = x - cx
            inside = abs(dx) < r and (y >= spring or math.hypot(dx, y - spring) < r) and y < top + h
            rim = abs(dx) < r + 3 and (y >= spring or math.hypot(dx, y - spring) < r + 3) and y < top + h + 3
            if inside:
                c.put(x, y, ink if (x + y) % 5 else stone[0])
            elif rim:
                c.put(x, y, stone[4] if dx < 0 and y < spring + 6 else stone[3] if dx < 0 else stone[1])
    for x in range(int(cx - r - 4), int(cx + r + 5)):    # the sill
        c.put(x, top + h, stone[4])
        c.put(x, top + h + 1, stone[2])
        c.put(x, top + h + 2, ink)


def statue(c, look, cx, base):
    """A hooded figure in the niche, lit on its left."""
    stone = look["stone"]
    for y in range(base - 40, base):
        t = (y - (base - 40)) / 40
        half = 4 if t < 0.2 else 6 + t * 5
        for x in range(int(cx - half), int(cx + half) + 1):
            c.put(x, y, stone[3] if x < cx - half * 0.3 else stone[2] if x < cx + half * 0.4 else stone[1])
    c.ellipse(cx, base - 41, 5, 5, stone[2])
    c.ellipse(cx - 1.5, base - 42, 2.5, 3, stone[3])


def vessel(c, look, cx, base):
    """An urn on the sill with the biome's light rising from it."""
    stone, accent, light = look["stone"], look["accent"], look["light"]
    for y in range(base - 18, base):
        half = {0: 3, 1: 2}.get(y - (base - 18), 6.5 - abs(y - (base - 9)) * 0.5)
        for x in range(int(cx - half), int(cx + half) + 1):
            c.put(x, y, stone[4] if x < cx - half * 0.4 else stone[3] if x < cx + half * 0.3 else stone[1])
    for x in range(int(cx - 6), int(cx + 7)):
        c.put(x, base - 9, accent[1] if x % 2 else accent[0])
    for k in range(6):
        for dx in range(-(3 - k // 2), 4 - k // 2):
            c.put(cx + dx, base - 19 - k, light[1] if abs(dx) < 2 and k < 3 else light[0])


def window(c, look, cx, top, bottom):
    light, ink = look["light"], look["ink"]
    for y in range(top, bottom):
        for x in range(cx - 14, cx + 15):
            if y > top + 14 or math.hypot(x - cx, y - top - 14) < 14:
                c.put(x, y, light[1] if (x + y) % 3 == 0 and y < top + 30 else light[0])
    for x in (cx - 7, cx, cx + 7):
        for y in range(top, bottom):
            c.put(x, y, ink)
    for y in (top + 30, top + 56):
        for x in range(cx - 14, cx + 15):
            c.put(x, y, ink)


def far_wall(name, look):
    stone, ink, accent, extra = look["stone"], look["ink"], look["accent"], look["extra"]
    c = blocks(look, len(name) * 31)
    rng = random.Random(len(name))
    for i in range(4):                                   # an arched niche every 128 px, each holding something
        cx = i * 128 + 64
        niche(c, look, cx, 54, 40, 120)
        what = (i + len(name)) % 3
        if what == 0:
            statue(c, look, cx, 174)
        elif what == 1:
            vessel(c, look, cx, 174)
        else:
            window(c, look, cx, 70, 150)
    if look["kind"] == "rough":                          # roots creeping across the stone
        for _ in range(6):
            x, y, angle = rng.randrange(W), rng.randrange(H), rng.uniform(0.6, 2.5)
            for _ in range(rng.randint(40, 120)):
                c.put(x, y, extra[1])
                c.put(x, y + 1, extra[0])
                c.put(x, y + 2, ink)
                angle += rng.uniform(-0.2, 0.2) + (math.pi / 2 - angle) * 0.02
                x += math.cos(angle)
                y += math.sin(angle)
    if look["kind"] in ("rough", "planks"):              # moss and slime in the joints
        for _ in range(160):
            x, y = rng.randrange(W), rng.randrange(H)
            if c.get(x, y) in (ink, stone[0]):
                for k in range(rng.randint(1, 5)):
                    c.put(x, y + k, accent[0] if k else accent[1])
    if look["kind"] == "marble":                         # a gold frieze every 144 px
        for y0 in (0, 144):
            for x in range(W):
                for y, colour in ((y0 + 2, stone[4]), (y0 + 3, accent[1] if (x // 4) % 2 else accent[0]),
                                  (y0 + 4, accent[0]), (y0 + 5, ink)):
                    c.put(x, y, colour)
    c.save(f"{name}_hall")


def near_layer(name, look):
    stone, ink, accent, extra, light = look["stone"], look["ink"], look["accent"], look["extra"], look["light"]
    kind = look["kind"]
    m = Canvas(W, H, wrap_x=True, wrap_y=True)
    rng = random.Random(len(name) * 7)
    noise = Noise(len(name) * 5)
    pillars, width = [40, 296], 30
    for x0 in pillars:
        for dx in range(width):
            u = dx / (width - 1)
            for y in range(H):
                tone = 4 if u < 0.1 else 3 if u < 0.3 else 1 if u > 0.78 else 2
                if kind == "marble" and dx % 5 == 4:
                    tone = max(0, tone - 1)               # fluting
                if kind == "planks" and dx % 10 == 9:
                    tone = 0                              # three posts bound together
                if kind == "ice" and noise.fractal(x0 + dx, y * 0.4, 8, 2) > 0.68:
                    tone = 4
                if kind == "rough" and noise.fractal(x0 + dx, y, 5, 2) > 0.7:
                    tone = 0
                if kind == "strata" and (y + dx // 6) % 5 == 0:
                    tone = max(0, tone - 1)
                m.put(x0 + dx, y, ink if dx in (0, width - 1) else stone[tone])
        for y0 in range(0, H, 144):                       # capitals
            band = accent[0] if kind in ("marble", "strata") else stone[2]
            for dx in range(-5, width + 5):
                for k, colour in enumerate((stone[4], stone[3], band, stone[2], stone[1], ink)):
                    m.put(x0 + dx, y0 + 4 + k, ink if dx in (-5, width + 4) else colour)
    for a, b in zip(pillars, pillars[1:] + [pillars[0] + W]):
        mid = (a + width + b) // 2
        if kind in ("marble", "strata"):                  # banners on a pole
            colours = (extra[1], extra[0]) if kind == "marble" else (accent[1], accent[0])
            amp = 3 if kind == "strata" else 1.5
            for y in range(12, 100):
                sway = round(amp * math.sin(y / 13))
                for k in range(-9, 10):
                    edge = abs(k) == 9
                    if edge:
                        colour = accent[1] if kind == "marble" else ink
                    else:
                        colour = colours[0] if k < -3 else colours[1]
                    m.put(mid + k + sway, y, colour)
            for k in range(-9, 10):
                tail = 100 + (9 - abs(k)) // 2 if kind == "marble" else 100 + (abs(k) % 6)
                for y in range(100, tail):
                    m.put(mid + k + round(math.sin(y / 13) * amp), y, colours[1])
            for k in range(-11, 12):
                m.put(mid + k, 11, stone[4] if k < 0 else stone[2])
                m.put(mid + k, 12, ink)
        if kind in ("planks", "rough", "marble"):         # a chain with a lantern
            cx = mid + 40
            for y in range(10, 150):
                if y % 4 < 3:
                    m.put(cx, y, stone[3] if y % 8 < 4 else stone[1])
            m.rect(cx - 3, 150, 7, 2, stone[2])
            m.rect(cx - 2, 152, 5, 7, light[0])
            m.rect(cx - 1, 153, 3, 4, light[1])
            m.rect(cx - 3, 159, 7, 2, stone[2])
        if kind == "planks":                              # braces and slime dripping from them
            for s in range(40):
                for k in range(3):
                    colour = extra[1] if k == 0 else extra[0] if k == 1 else ink
                    m.put(a + width + s, 150 - s + k, colour)
                    m.put(b - 1 - s, 150 - s + k, colour)
            for _ in range(8):
                x, y = rng.randrange(a + width, b), rng.randrange(H)
                for k in range(rng.randint(3, 9)):
                    m.put(x, y + k, accent[0])
                m.put(x, y + 10, accent[1])
        if kind == "ice":                                 # a curtain of icicles from the vault
            for x in range(a + width, b):
                t = (x - a - width) / (b - a - width)
                length = 4 + int(abs(math.sin(x * 1.3)) * 18 * math.sin(t * math.pi))
                for k in range(length):
                    m.put(x, 10 + k, accent[1] if k < 3 else accent[0] if x % 2 else stone[3])
        if kind == "rough":                               # roots hanging down through cracks in the vault
            for _ in range(5):
                x = rng.randrange(a + width + 4, b - 4)
                for y in range(rng.randint(30, 90)):
                    m.put(x + round(math.sin(y / 7)), y, extra[1] if y % 3 else extra[0])
                    m.put(x + 1 + round(math.sin(y / 7)), y, ink)
    m.save(f"{name}_hall_mid")


if __name__ == "__main__":
    for biome in sys.argv[1:] or LOOKS:
        far_wall(biome, LOOKS[biome])
        near_layer(biome, LOOKS[biome])
