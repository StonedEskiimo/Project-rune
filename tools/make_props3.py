"""Beach, farm and ruins pieces (round 3)."""
import numpy as np
exec(open("/home/claude/tools/props_lib.py").read())

STONE = (150, 146, 140)
MOSS = (86, 132, 66)


def stone_blocks(a, x0, y0, x1, y1, color=STONE, bw=14, bh=8, seed=1):
    """Fill a rectangle with shaded stone blocks."""
    r = np.random.default_rng(seed)
    y = y0
    row = 0
    while y < y1:
        x = x0 - (bw // 2 if row % 2 else 0)
        while x < x1:
            t = r.uniform(-14, 14)
            c = tuple(np.clip(np.array(color) + t, 0, 255))
            a.put(R(max(x, x0) + 0.4, y + 0.4, min(x + bw, x1) - 0.4, min(y + bh, y1) - 0.4), c, shade=0.1, vshade=0.2)
            x += bw
        y += bh
        row += 1


# ---------------------------------------------------------------- RUINS
# Ruined keep: a broken stone tower-house with a dark arched doorway.
a = Art(300, 260)
stone_blocks(a, 14, 96, 286, 248, seed=2)                                   # front wall
stone_blocks(a, 30, 40, 120, 100, (140, 136, 132), seed=3)                  # left tower top
stone_blocks(a, 196, 20, 276, 100, (140, 136, 132), seed=4)                 # right tower (taller)
for x in range(30, 120, 18):                                               # crenellations, some missing
    if x not in (66,):
        stone_blocks(a, x, 30, x + 10, 40, seed=x)
for x in range(196, 276, 18):
    if x not in (232, 250):
        stone_blocks(a, x, 10, x + 10, 20, seed=x)
a.put(P((120, 100), (150, 70), (170, 84), (196, 70), (196, 100)), (124, 120, 116), tex=6, seed=5)   # broken middle wall
a.put(P((130, 248), (130, 170), (150, 150), (170, 170), (170, 248)), (24, 20, 22), shade=0)          # doorway
a.put(P((124, 248), (124, 168), (150, 144), (176, 168), (176, 248), (170, 248), (170, 172), (150, 156), (130, 172), (130, 248)),
      (120, 116, 112), shade=0.1)
for (x, y) in ((54, 130), (230, 130), (60, 58), (228, 44)):                 # arrow-slit windows
    a.put(R(x, y, x + 8, y + 26), (30, 26, 28), shade=0)
a.put(P((258, 248), (286, 200), (286, 248)), (60, 58, 56))                  # collapsed corner
for i, (x, y, w, h) in enumerate(((240, 236, 30, 14), (262, 226, 22, 12), (20, 238, 26, 12))):
    a.put(E(x, y, x + w, y + h), (130, 126, 122), tex=8, seed=40 + i)       # fallen blocks
for i, (x, y, w, h) in enumerate(((14, 96, 40, 60), (86, 180, 30, 70), (196, 100, 24, 40), (230, 200, 40, 48))):
    a.put(E(x, y, x + w, y + h), MOSS, tex=10, seed=50 + i)                 # ivy and moss
    a.put(E(x + 4, y + 6, x + w - 8, y + h - 10), (110, 160, 80), tex=8, seed=60 + i)
a.save("keep", 1.7)

# Gate arch: two broken posts and a fallen lintel. Walk between the posts.
a = Art(150, 120)
stone_blocks(a, 4, 20, 34, 118, seed=7)
stone_blocks(a, 116, 34, 146, 118, seed=8)
a.put(P((30, 24), (120, 40), (120, 52), (30, 38)), (136, 132, 126), tex=6, seed=9)   # cracked lintel, sagging
a.put(P((34, 20), (60, 6), (90, 14), (118, 34), (118, 40), (34, 24)), (126, 122, 118), tex=6, seed=10)
a.put(E(0, 104, 40, 120), MOSS, tex=8, seed=11)
a.put(E(112, 108, 150, 120), MOSS, tex=8, seed=12)
a.save("gate_arch")

for i, shape in enumerate(("round", "cross", "slab")):                     # tombstones
    a = Art(26, 36)
    if shape == "round":
        a.put(R(4, 12, 22, 34), (150, 148, 146), tex=6, seed=i)
        a.put(E(4, 3, 22, 21), (150, 148, 146), tex=6, seed=i + 5)
        a.put(R(9, 14, 17, 16), (100, 98, 96)); a.put(R(9, 19, 17, 21), (100, 98, 96))
    elif shape == "cross":
        a.put(R(10, 4, 16, 34), (156, 154, 150), tex=6, seed=i)
        a.put(R(3, 10, 23, 16), (156, 154, 150), tex=6, seed=i + 5)
    else:
        a.put(P((3, 34), (5, 8), (21, 6), (23, 34)), (138, 136, 134), tex=6, seed=i)
        a.put(P((14, 6), (21, 6), (23, 18)), (80, 78, 76))                  # broken corner
    a.put(E(0, 30, 26, 36), (100, 90, 70))                                  # earth mound
    a.put(E(2, 28, 12, 35), MOSS, tex=6, seed=i + 9)
    a.save(f"tomb_{i + 1}")

# ---------------------------------------------------------------- FARM
# A big red barn (front-on, tilted like the buildings).
a = Art(260, 190)
a.put(P((10, 80), (40, 30), (130, 6), (220, 30), (250, 80), (250, 90), (10, 90)), (96, 64, 44), tex=8, seed=13)   # gambrel roof
for y in range(16, 90, 8):                                                   # shingle lines, kept inside the roof
    yy = y + 6
    left = 40 + (30 - yy) / 24 * 90 if yy < 30 else 10 + (80 - yy) / 50 * 30
    if yy <= 80:
        a.put(L([(left + 2, yy), (260 - left - 2, yy)], 0.5), (76, 50, 34))
a.put(R(14, 88, 246, 186), (168, 58, 46), tex=6, seed=14)                   # red siding
for x in range(14, 246, 10):
    a.put(L([(x, 88), (x, 186)], 0.5), (130, 42, 34))
for x0 in (90, 130):                                                        # big doors with white X
    a.put(R(x0, 112, x0 + 40, 186), (150, 50, 40))
    a.put(R(x0, 112, x0 + 40, 116), (236, 232, 222))
    a.put(R(x0, 182, x0 + 40, 186), (236, 232, 222))
    a.put(L([(x0 + 2, 114), (x0 + 38, 184)], 2.4), (236, 232, 222))
    a.put(L([(x0 + 38, 114), (x0 + 2, 184)], 2.4), (236, 232, 222))
a.put(R(112, 50, 148, 80), (60, 40, 30))                                    # hay loft
a.put(R(116, 58, 144, 80), (220, 186, 100), tex=8, seed=15)
for x in (14, 242):
    a.put(R(x, 88, x + 4, 186), (236, 232, 222))
a.put(R(14, 86, 246, 90), (236, 232, 222))
a.put(E(20, 166, 66, 190), (214, 182, 96), tex=8, seed=16)                  # spilled hay
a.save("barn")

# Windmill: stone tower, cap, four sails.
a = Art(200, 280)
a.put(P((70, 276), (80, 110), (120, 110), (130, 276)), (196, 188, 170), tex=6, seed=17)
for y in range(120, 276, 14):
    a.put(L([(72 + (276 - y) * -0.0 + (y - 110) * 0.0, y), (128, y)], 0.4), (166, 158, 140))
a.put(P((74, 112), (100, 80), (126, 112)), (100, 70, 48), tex=6, seed=18)  # cap
a.put(R(90, 236, 110, 276), (80, 56, 38))                                   # door
a.put(R(94, 160, 106, 176), (60, 70, 90))                                   # window
hub = (100, 104)
for ang in (40, 130, 220, 310):                                             # sails
    t = np.radians(ang)
    d = np.array([np.cos(t), np.sin(t)])
    n = np.array([-d[1], d[0]])
    p0 = np.array(hub) + d * 8
    p1 = np.array(hub) + d * 92
    a.put(L([tuple(p0), tuple(p1)], 2.2), (110, 80, 54))
    q = [tuple(p0 + d * 14 + n * 3), tuple(p1 + n * 3), tuple(p1 + n * 22), tuple(p0 + d * 14 + n * 16)]
    a.put(P(*q), (230, 224, 206), shade=0.15, tex=4, seed=int(ang))
    for k in range(1, 5):
        u = p0 + d * (14 + k * 15)
        a.put(L([tuple(u + n * 3), tuple(u + n * 21)], 0.5), (150, 120, 90))
a.put(E(94, 98, 106, 110), (70, 50, 36))
a.save("windmill")

a = Art(96, 26)                                                             # a planted row of cabbages
for i, x in enumerate(range(8, 96, 16)):
    a.put(E(x - 7, 10, x + 7, 24), (70, 124, 60), tex=6, seed=i)
    a.put(E(x - 4.5, 11, x + 4.5, 20), (140, 196, 110), shade=0.25, tex=5, seed=i + 9)
a.save("row_cabbage")

a = Art(96, 24)                                                             # a planted row of carrots
for i, x in enumerate(range(5, 96, 7)):
    for dx in (-2.5, 0, 2.5):
        a.put(P((x, 21), (x + dx * 1.6 - 1, 7 + abs(dx)), (x + dx * 1.6 + 1, 7 + abs(dx))), (76, 150, 60), shade=0.2)
    a.put(E(x - 2, 19, x + 2, 23), (230, 130, 50), shade=0.2)
a.save("row_carrot")

a = Art(96, 26)                                                             # a row of pumpkins on vines
a.put(L([(2, 20), (94, 20)], 1.2), (80, 130, 60))
for i, x in enumerate((12, 40, 70)):
    a.put(E(x - 11, 8, x + 11, 24), (226, 128, 40), tex=5, seed=i)
    for dx in (-5, 0, 5):
        a.put(L([(x + dx, 9), (x + dx, 23)], 0.5), (190, 96, 30))
    a.put(R(x - 1, 4, x + 1, 9), (100, 80, 40))
for x in (26, 56, 86):
    a.put(E(x - 6, 12, x + 6, 22), (70, 130, 56), tex=5, seed=x)
a.save("row_pumpkin")

a = Art(40, 58)                                                             # corn stalks (tall)
for i, x in enumerate((10, 22, 32)):
    a.put(L([(x, 56), (x + 1, 8 + i * 3)], 2.0), (110, 150, 60))
    for k in range(3):
        y = 20 + k * 11 + i * 2
        side = 1 if (k + i) % 2 else -1
        a.put(P((x, y), (x + side * 12, y - 4), (x + side * 10, y + 2)), (96, 150, 56), shade=0.2)
    a.put(E(x + 1, 24 + i * 3, x + 6, 36 + i * 3), (236, 200, 90), shade=0.2)   # cob
    a.put(L([(x + 1, 8 + i * 3), (x - 2, 2 + i * 3)], 0.6), (210, 180, 110))   # tassel
a.save("corn")

a = Art(40, 60)                                                             # sunflowers (tall)
for i, (x, top) in enumerate(((10, 8), (28, 2))):
    a.put(L([(x, 58), (x, top + 10)], 1.6), (90, 140, 56))
    a.put(P((x, 40), (x + 9, 34), (x + 7, 42)), (90, 150, 60))
    a.put(P((x, 30), (x - 9, 24), (x - 7, 32)), (90, 150, 60))
    a.put(E(x - 10, top, x + 10, top + 20), (250, 200, 50), shade=0.2)
    a.put(E(x - 5, top + 5, x + 5, top + 15), (110, 70, 30), tex=6, seed=i)
a.save("sunflower")

# ---------------------------------------------------------------- BEACH
a = Art(70, 22)                                                             # driftwood
a.put(P((2, 14), (20, 8), (60, 10), (68, 16), (56, 20), (10, 20)), (190, 170, 140), tex=8, seed=19)
a.put(L([(20, 9), (30, 2)], 2.0), (176, 156, 126))
a.put(L([(14, 15), (58, 15)], 0.5), (150, 130, 104))
a.save("driftwood")

a = Art(34, 24)                                                             # beach grass tuft
for i, x in enumerate(range(4, 32, 3)):
    h = 8 + (i * 7) % 12
    a.put(P((x, 22), (x + (i % 3 - 1) * 4, 22 - h), (x + 2, 22)), (150, 170, 90) if i % 2 else (176, 182, 104), shade=0.2)
a.save("beach_grass")

a = Art(32, 20)                                                             # starfish and shells
for k, (cx, cy) in enumerate(((9, 9),)):
    pts = []
    for j in range(10):
        r = 7 if j % 2 == 0 else 3
        t = np.radians(-90 + j * 36)
        pts.append((cx + r * np.cos(t), cy + r * np.sin(t)))
    a.put(P(*pts), (236, 120, 80), shade=0.2)
a.put(E(20, 9, 28, 15), (246, 232, 214), shade=0.2)
a.put(E(23, 3, 29, 8), (240, 190, 176), shade=0.2)
a.save("starfish")

a = Art(40, 16)                                                             # seaweed washed up
for i in range(5):
    a.put(L([(4 + i * 7, 12 - (i % 2) * 3), (12 + i * 6, 6 + (i % 3) * 2), (18 + i * 4, 12)], 1.6), (70, 100, 60))
a.save("seaweed")

a = Art(60, 30)                                                             # little tide pool among rocks
a.put(E(6, 6, 54, 26), (120, 116, 110), tex=6, seed=20)
a.put(E(12, 10, 48, 23), (70, 130, 160), shade=0.15)
a.put(E(18, 12, 30, 16), (150, 200, 220), shade=0)
a.put(E(38, 16, 44, 20), (236, 120, 80))
a.save("tide_pool")

print("props3 ok")
