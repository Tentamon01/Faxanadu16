"""Interior backdrops of the dungeons, one per biome: a far wall of bricks and arched niches, and a nearer row of
pillars. Both repeat in both directions.

    python tools/art/build_dungeon_halls.py

Writes content/world/assets/<biome>_hall.png and <biome>_hall_mid.png (512 x 288). The layer list that uses
them is DUNGEON_LAYERS in tools/content/biomes.py. Needs Pillow. All art is original.
"""
import math
import random

from pixels import Canvas, Noise

# dark, mid, light, accent per biome: what its walls are built from
LOOKS = {
    "roots": ((14, 10, 22), (30, 22, 34), (52, 38, 46), (92, 150, 96)),         # soil and roots, moss in the seams
    "lower_trunk": ((6, 16, 18), (14, 34, 34), (30, 64, 58), (70, 200, 150)),   # drowned timber
    "branches": ((26, 12, 28), (60, 32, 50), (110, 64, 70), (240, 176, 118)),   # wind-carved sandstone
    "high_boughs": ((8, 14, 34), (24, 44, 84), (56, 92, 140), (170, 216, 240)),  # ice blocks
    "crown": ((14, 6, 28), (34, 20, 62), (70, 50, 110), (210, 160, 70)),        # marble and gold
}


def hall(name):
    dark, mid, light, accent = LOOKS[name]
    n = Noise(len(name))
    c = Canvas(512, 288, wrap_x=True, wrap_y=True)
    for y in range(288):
        course = y // 16
        shift = 16 if course % 2 else 0
        for x in range(512):
            bx = (x + shift) % 32
            tone = mid
            if y % 16 == 15 or bx == 31:
                tone = dark                                   # mortar
            elif y % 16 == 0 or bx == 0:
                tone = light if n.at(x / 9, y / 9) > 0.35 else mid
            elif n.at(x / 4 + course, y / 4, 128, 72) > 0.72:
                tone = dark if (x + y) % 3 else mid
            c.put(x, y, tone)
    for i in range(4):                                        # arched niches, one per 128 px
        cx = i * 128 + 64
        for x in range(cx - 22, cx + 22):
            for y in range(40, 200):
                inside = abs(x - cx) < 20 and (y > 62 or math.hypot(x - cx, y - 62) < 20)
                rim = abs(x - cx) < 22 and (y > 60 or math.hypot(x - cx, y - 62) < 22)
                if inside:
                    c.put(x, y, dark if (x + y) % 7 else (dark[0] + 4, dark[1] + 4, dark[2] + 6))
                elif rim:
                    c.put(x, y, light)
        for y in range(120, 200, 12):                          # a faint trim of the accent colour in each niche
            c.put(cx - 19, y, tuple(v // 2 for v in accent))
            c.put(cx + 19, y, tuple(v // 2 for v in accent))
    c.save(f"{name}_hall", limit=None)

    m = Canvas(512, 288, wrap_x=True, wrap_y=True)
    rng = random.Random(len(name) * 7)
    for i in range(2):                                         # two big pillars per 512 px
        x0 = 60 + i * 256 + rng.randint(-10, 10)
        for dx in range(30):
            colour = light if dx < 4 else dark if dx > 24 else mid if dx % 7 else dark
            for y in range(288):
                m.put(x0 + dx, y, colour)
        for y in range(0, 288, 96):                            # bands of the accent colour and a capital block
            for dx in range(-4, 34):
                m.put(x0 + dx, y + 6, light)
                m.put(x0 + dx, y + 7, accent if dx % 3 else dark)
                m.put(x0 + dx, y + 8, dark)
    m.save(f"{name}_hall_mid", limit=None)


if __name__ == "__main__":
    for biome in LOOKS:
        hall(biome)
