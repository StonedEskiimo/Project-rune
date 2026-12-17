# Generates the ground tileset: 32x32 tiles, 16 columns.
#   row 0: grass 0-3, forest floor 4-7, sand 8-9, flagstone 10-11, rock 12-13, mountain 14-15
#   row 1: dirt 0-1, cobble 2-3, plaza 4-5, deep water 6-7, shallow water 8-9, planks 10-11,
#          wheat 12, tilled soil 13, vegetables 14, wood floor 15
#   row 2: interior wall 0, dark wall 1, wood floor (alt) 2
#   rows 3-6: soft edges of grass, forest, sand and shallow water spilling onto lower ground.
#          The column says which sides touch that ground (N=1, E=2, S=4, W=8).
import sys
import numpy as np
from PIL import Image

T = 32
rng = np.random.default_rng(7)
atlas = np.zeros((T * 7, T * 16, 4), np.uint8)

def put(col, row, tile):
    atlas[row*T:(row+1)*T, col*T:(col+1)*T] = tile

def noise_tile(base, spread, block=2, seed=None):
    r = np.random.default_rng(seed)
    n = r.normal(0, 1, (T // block, T // block))
    n = np.kron(n, np.ones((block, block)))
    img = np.clip(np.array(base)[None, None, :] + n[..., None] * spread, 0, 255)
    return np.dstack([img, np.full((T, T), 255)]).astype(np.uint8)

def speckle(tile, color, count, size=1, seed=0):
    r = np.random.default_rng(seed)
    for _ in range(count):
        x, y = r.integers(0, T - size + 1, 2)
        tile[y:y+size, x:x+size, :3] = color
    return tile

def tufts(tile, dark, light, count, seed):
    r = np.random.default_rng(seed)
    for _ in range(count):
        x, y = r.integers(1, T - 2), r.integers(3, T - 1)
        tile[y, x, :3] = dark; tile[y-1, x-1, :3] = dark; tile[y-1, x+1, :3] = dark
        tile[y-2, x-1, :3] = light; tile[y-2, x+1, :3] = light
    return tile

def flowers(tile, colors, count, seed):
    r = np.random.default_rng(seed)
    for _ in range(count):
        x, y = r.integers(1, T - 2, 2)
        c = colors[r.integers(len(colors))]
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            tile[y+dy, x+dx, :3] = c
        tile[y, x, :3] = (250, 230, 120)
    return tile


GRASS = ((84, 148, 58), (62, 118, 44), (112, 174, 74))
FOREST = ((44, 86, 40), (30, 64, 30), (64, 108, 52))

def grass_like(base, dark, light, v, seed, flowers_ok=True, tuft_n=6):
    t = noise_tile(base, 7, 2, seed=seed)
    t = speckle(t, dark, 18, 1, seed=seed + 1)
    t = speckle(t, light, 10, 1, seed=seed + 2)
    if v == 3:
        t = tufts(t, dark, light, tuft_n, seed=seed + 3)
    if v == 2 and flowers_ok:
        t = flowers(t, [(240, 240, 240), (240, 200, 90), (232, 130, 170)], 3, seed=seed + 4)
    return t

grass_src, forest_src = None, None
for v in range(4):
    g = grass_like(*GRASS, v, 100 + v * 10); put(v, 0, g)
    f = grass_like(*FOREST, v, 200 + v * 10, flowers_ok=False, tuft_n=9)
    if v == 2:
        f = speckle(f, (100, 74, 48), 10, 1, seed=299)          # fallen leaves
    put(4 + v, 0, f)
    if v == 0:
        grass_src, forest_src = g, f

# Sand
sand_src = None
for v in range(2):
    t = noise_tile((222, 204, 152), 6, 2, seed=300 + v)
    t = speckle(t, (196, 176, 126), 16, 1, seed=310 + v)
    t = speckle(t, (240, 228, 188), 10, 1, seed=320 + v)
    if v == 1:
        t = speckle(t, (250, 246, 236), 3, 2, seed=330)          # shells
    put(8 + v, 0, t)
    if v == 0:
        sand_src = t

def flagstones(seed, moss=False, crack=False):
    r = np.random.default_rng(seed)
    t = noise_tile((112, 106, 118), 6, 2, seed=seed)
    mortar = np.array((70, 64, 76))
    for y in (0, 15, 16, 31):
        t[y, :, :3] = mortar
    for x in (0, 31):
        t[:16, x, :3] = mortar
    for x in (15, 16):
        t[16:, x, :3] = mortar
    t[1, :, :3] = np.clip(t[1, :, :3] + 14, 0, 255)
    t[17, :, :3] = np.clip(t[17, :, :3] + 14, 0, 255)
    if moss:
        for _ in range(26):
            x, y = r.integers(0, T, 2)
            t[y, x, :3] = (78, 104, 62)
    if crack:
        x, y = 6, 4
        for _ in range(12):
            t[y, x, :3] = mortar; x = int(np.clip(x + r.integers(-1, 2), 0, 31)); y += 1
    return t
put(10, 0, flagstones(600, moss=True)); put(11, 0, flagstones(601, crack=True))

def rocky(base, seed, snow=False):
    r = np.random.default_rng(seed)
    t = noise_tile(base, 10, 4, seed=seed)
    for _ in range(5):                                            # cracks and ledges
        x, y = r.integers(0, T - 10), r.integers(2, T - 2)
        t[y, x:x + int(r.integers(5, 12)), :3] = np.clip(np.array(base) - 45, 0, 255)
        t[y - 1, x:x + 6, :3] = np.clip(np.array(base) + 22, 0, 255)
    if snow:
        t = speckle(t, (236, 238, 244), 22, 2, seed=seed + 5)
    return t
put(12, 0, rocky((112, 106, 100), 700)); put(13, 0, rocky((104, 98, 94), 701))
put(14, 0, rocky((150, 148, 154), 710, snow=True)); put(15, 0, rocky((140, 138, 146), 711, snow=True))

# Dirt
for v in range(2):
    t = noise_tile((168, 132, 86), 8, 2, seed=800 + v)
    t = speckle(t, (140, 108, 70), 14, 1, seed=810 + v)
    t = speckle(t, (190, 160, 112), 8, 1, seed=820 + v)
    t = speckle(t, (120, 112, 104), 3, 2, seed=830 + v)
    put(v, 1, t)

def cobble(seed):
    r = np.random.default_rng(seed)
    t = np.zeros((T, T, 4), np.uint8); t[..., :3] = (78, 74, 70); t[..., 3] = 255
    for row, y0 in enumerate(range(0, T, 8)):
        off = 0 if row % 2 == 0 else 5
        for x0 in range(-off, T, 10):
            base = np.array((140, 134, 124)) + r.integers(-12, 12)
            for y in range(y0 + 1, y0 + 7):
                for x in range(x0 + 1, x0 + 9):
                    if 0 <= x < T and 0 <= y < T:
                        c = base + (18 if (y == y0 + 1 or x == x0 + 1) else 0) - (22 if (y == y0 + 6 or x == x0 + 8) else 0)
                        t[y, x, :3] = np.clip(c, 0, 255)
    return t
put(2, 1, cobble(900)); put(3, 1, cobble(901))

for v in range(2):
    t = noise_tile((184, 172, 146), 5, 2, seed=1000 + v)
    for y in (0, 31): t[y, :, :3] = (136, 126, 106)
    for x in (0, 31): t[:, x, :3] = (136, 126, 106)
    t[1, 1:31, :3] = (204, 194, 170); t[1:31, 1, :3] = (204, 194, 170)
    if v == 1:
        t[16, 1:31, :3] = (136, 126, 106); t[16:31, 16, :3] = (136, 126, 106)
    put(4 + v, 1, t)

def water(base, ripple, ripple_dark, seed, n):
    t = noise_tile(base, 4, 4, seed=seed)
    r = np.random.default_rng(seed + 1)
    for _ in range(n):
        x, y = r.integers(2, T - 8), r.integers(2, T - 2)
        t[y, x:x + 6, :3] = ripple
        t[y + 1, x + 1:x + 5, :3] = ripple_dark
    return t
put(6, 1, water((30, 70, 128), (62, 108, 168), (40, 84, 146), 1100, 2))
put(7, 1, water((32, 74, 132), (62, 108, 168), (40, 84, 146), 1101, 3))
shallow_src = water((58, 116, 168), (130, 184, 220), (88, 146, 196), 1110, 4)
put(8, 1, shallow_src)
put(9, 1, water((60, 120, 172), (130, 184, 220), (88, 146, 196), 1111, 3))

for v in range(2):                                                 # bridge and pier planks
    t = noise_tile((150, 108, 66), 5, 1, seed=1200 + v)
    for x in range(0, T, 8):
        t[:, x, :3] = (88, 58, 34)
        t[:, x + 1, :3] = (176, 132, 86)
    r = np.random.default_rng(1210 + v)
    for _ in range(3):
        x, y = r.integers(2, T - 2), r.integers(2, T - 2)
        t[y, x, :3] = (70, 46, 28)                                 # nails
    put(10 + v, 1, t)

t = noise_tile((132, 100, 52), 6, 2, seed=1300)                    # wheat
for x in range(1, T, 4):
    t[:, x, :3] = (214, 176, 70); t[:, x + 1, :3] = (236, 204, 96)
    for y in range(2, T, 5):
        t[y, x:x + 2, :3] = (248, 222, 120)
put(12, 1, t)
t = noise_tile((118, 80, 48), 6, 2, seed=1310)                     # tilled soil
for y in range(0, T, 6):
    t[y, :, :3] = (92, 60, 36); t[y + 1, :, :3] = (140, 100, 62)
put(13, 1, t)
t = noise_tile((118, 80, 48), 6, 2, seed=1320)                     # vegetables
for y in range(3, T, 8):
    for x in range(3, T, 8):
        t[y - 2:y + 3, x - 2:x + 3, :3] = (70, 140, 60)
        t[y - 1:y + 2, x - 1:x + 2, :3] = (104, 176, 80)
        t[y - 2, x, :3] = (130, 196, 96)
put(14, 1, t)

def planks_floor(seed, base):
    t = noise_tile(base, 5, 1, seed=seed)
    for y in (7, 15, 23, 31): t[y, :, :3] = (82, 54, 34)
    r = np.random.default_rng(seed + 10)
    for i, y0 in enumerate((0, 8, 16, 24)):
        x = (int(r.integers(4, 28)) + i * 9) % 32
        t[y0:y0 + 7, x, :3] = (82, 54, 34)
    return t
put(15, 1, planks_floor(1400, (132, 92, 58)))
put(2, 2, planks_floor(1401, (124, 86, 54)))
t = noise_tile((78, 52, 34), 4, 1, seed=1500)
for x in range(0, T, 8): t[:, x, :3] = (52, 34, 22)
t[0:3, :, :3] = (104, 74, 48)
put(0, 2, t)
put(1, 2, noise_tile((40, 30, 24), 3, 2, seed=1501))

# Soft edges
yy, xx = np.mgrid[0:T, 0:T]
EDGE = [(grass_src, GRASS[1], 3), (forest_src, FOREST[1], 4), (sand_src, (196, 176, 126), 3), (shallow_src, (88, 146, 196), 4)]
for row, (src, blade, reach) in enumerate(EDGE):
    for mask in range(16):
        r = np.random.default_rng(2000 + row * 16 + mask)
        depth = np.full((T, T), 99.0)
        for bit, d in ((1, yy), (2, T - 1 - xx), (4, T - 1 - yy), (8, xx)):
            if mask & bit:
                jag = np.repeat(r.integers(0, 4, T // 4 + 1), 4)[:T]
                along = xx if bit in (1, 4) else yy
                depth = np.minimum(depth, d - jag[along])
        tile = np.zeros((T, T, 4), np.uint8)
        body = depth < reach
        tile[body] = src[body]
        if row < 3:                                                 # a soft shadow under grass and sand
            shadow = (depth >= reach) & (depth < reach + 1.5)
            tile[shadow] = (0, 0, 0, 60)
        else:                                                       # foam where shallow meets deep
            foam = (depth >= reach - 1) & (depth < reach)
            tile[foam] = (170, 210, 234, 255)
        for _ in range(8 if mask and row < 2 else 0):
            x, y = r.integers(0, T, 2)
            if reach <= depth[y, x] < reach + 2:
                tile[y, x] = (*blade, 255)
        put(mask, 3 + row, tile)

Image.fromarray(atlas, "RGBA").save(sys.argv[1])
print("tiles", atlas.shape)
