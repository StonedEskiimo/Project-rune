# Generates building images in a top-down 3/4 view: roof on top, front wall below.
# Each image is exactly 2x its footprint in maps.gd, so it lines up with the walls.
import sys
import numpy as np
from PIL import Image, ImageDraw

OUT = sys.argv[1]

def noise(img, amount, seed):
    a = np.array(img).astype(int)
    n = np.random.default_rng(seed).integers(-amount, amount + 1, a.shape[:2])
    m = a[..., 3] > 0
    for c in range(3):
        a[..., c][m] = np.clip(a[..., c][m] + n[m], 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")

def outline(img, color=(24, 18, 14, 255)):
    a = np.array(img); s = a[..., 3] > 0; g = s.copy()
    g[1:] |= s[:-1]; g[:-1] |= s[1:]; g[:, 1:] |= s[:, :-1]; g[:, :-1] |= s[:, 1:]
    a[g & ~s] = color
    return Image.fromarray(a, "RGBA")

def shade(c, k):
    return tuple(max(0, min(255, int(v + k))) for v in c[:3]) + (255,)

def shingles(d, x0, y0, x1, y1, base, seed, tile_w=16, tile_h=10):
    r = np.random.default_rng(seed)
    for row, y in enumerate(range(y0, y1, tile_h)):
        off = 0 if row % 2 == 0 else tile_w // 2
        for x in range(x0 - off, x1, tile_w):
            k = int(r.integers(-10, 10)) - row * 0.6
            xa, xb = max(x, x0), min(x + tile_w - 1, x1)
            if xa >= xb:
                continue
            yb = min(y + tile_h - 1, y1)
            d.rectangle((xa, y, xb, yb), fill=shade(base, k))
            d.line((xa, yb, xb, yb), fill=shade(base, -38))          # shadow under each row
            d.line((xa, y, xa, yb), fill=shade(base, -22))
            d.line((xa + 1, y + 1, xb - 2, y + 1), fill=shade(base, 16))

def window(d, x, y, w, h, glow=(250, 206, 110)):
    d.rectangle((x - 3, y - 3, x + w + 3, y + h + 3), fill=(70, 46, 28, 255))
    d.rectangle((x, y, x + w, y + h), fill=glow + (255,))
    d.rectangle((x, y, x + w, y + h // 3), fill=shade(glow, 25))
    d.line((x + w // 2, y, x + w // 2, y + h), fill=(70, 46, 28, 255), width=3)
    d.line((x, y + h // 2, x + w, y + h // 2), fill=(70, 46, 28, 255), width=3)
    d.rectangle((x - 5, y + h + 3, x + w + 5, y + h + 8), fill=(96, 66, 40, 255))     # sill

def door(d, cx, bottom, w, h, wood=(104, 66, 38)):
    x0, y0 = cx - w // 2, bottom - h
    d.rectangle((x0 - 5, y0 - 5, x0 + w + 5, bottom), fill=(72, 48, 30, 255))
    d.rectangle((x0, y0, x0 + w, bottom), fill=wood + (255,))
    for x in range(x0 + 7, x0 + w, 8):
        d.line((x, y0, x, bottom), fill=shade(wood, -26))
    d.ellipse((x0 + w - 10, y0 + h // 2, x0 + w - 5, y0 + h // 2 + 5), fill=(220, 190, 90, 255))

def building(w, h, roof_frac, roof_color, wall_fn, seed, chimney=None):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    roof_h = int(h * roof_frac)
    wall_fn(d, 0, roof_h, w, h)
    # roof with a slight overhang
    shingles(d, 0, 0, w - 1, roof_h, roof_color, seed)
    d.rectangle((0, 0, w - 1, 6), fill=shade(roof_color, 26))                         # ridge
    d.rectangle((0, roof_h - 6, w - 1, roof_h + 2), fill=shade(roof_color, -50))    # eave
    d.rectangle((0, roof_h + 3, w - 1, roof_h + 12), fill=(0, 0, 0, 60))             # shadow on wall
    if chimney:
        cx, cw = chimney
        d.rectangle((cx, 10, cx + cw, roof_h // 2), fill=(118, 108, 104, 255))
        d.rectangle((cx - 4, 6, cx + cw + 4, 16), fill=(92, 84, 82, 255))
        for y in range(22, roof_h // 2, 10):
            d.line((cx, y, cx + cw, y), fill=(92, 84, 82, 255))
    return outline(noise(img, 5, seed))

# ---- The Rusty Tankard: plaster and timber, warm windows, red roof ----
def tavern_wall(d, x0, y0, x1, y1):
    d.rectangle((x0, y0, x1, y1), fill=(226, 210, 176, 255))
    for x in range(x0, x1, 95):
        d.rectangle((x, y0, x + 12, y1), fill=(92, 62, 38, 255))
    d.rectangle((x0, y0, x1, y0 + 10), fill=(92, 62, 38, 255))
    d.rectangle((x0, y1 - 12, x1, y1), fill=(118, 108, 100, 255))                   # stone base
    for i, x in enumerate((40, 150, 520, 630)):
        window(d, x, y0 + 40, 70, 64)
    door(d, (x0 + x1) // 2, y1, 80, 130)
    # hanging sign with a tankard (between the left windows and the door)
    sx = -205
    d.rectangle((488 + sx, y0 + 22, 492 + sx, y0 + 40), fill=(60, 44, 30, 255))
    d.rectangle((470 + sx, y0 + 40, 540 + sx, y0 + 82), fill=(150, 104, 60, 255), outline=(70, 46, 28, 255), width=3)
    d.rectangle((492 + sx, y0 + 50, 512 + sx, y0 + 74), fill=(214, 172, 80, 255))
    d.rectangle((512 + sx, y0 + 54, 520 + sx, y0 + 68), outline=(214, 172, 80, 255), width=3)
    d.rectangle((490 + sx, y0 + 46, 514 + sx, y0 + 52), fill=(245, 240, 225, 255))
tav = building(760, 480, 0.5, (150, 58, 44), tavern_wall, 1, chimney=(600, 36))
tav.save(f"{OUT}/tavern.png")

# ---- Homestead: wooden planks, slate roof ----
def home_wall(d, x0, y0, x1, y1):
    d.rectangle((x0, y0, x1, y1), fill=(170, 124, 80, 255))
    for y in range(y0 + 12, y1, 14):
        d.line((x0, y, x1, y), fill=(130, 92, 58, 255), width=2)
    d.rectangle((x0, y1 - 10, x1, y1), fill=(110, 104, 98, 255))
    window(d, 60, y0 + 34, 64, 56); window(d, 396, y0 + 34, 64, 56)
    door(d, (x0 + x1) // 2, y1, 72, 112)
    d.rectangle((x0 + 4, y0 + 6, x0 + 10, y1 - 10), fill=(110, 76, 46, 255))
    d.rectangle((x1 - 10, y0 + 6, x1 - 4, y1 - 10), fill=(110, 76, 46, 255))
home = building(520, 360, 0.55, (72, 88, 112), home_wall, 2, chimney=(90, 30))
home.save(f"{OUT}/homestead.png")

# ---- Blacksmith: stone walls, dark roof, glowing forge ----
def smith_wall(d, x0, y0, x1, y1):
    d.rectangle((x0, y0, x1, y1), fill=(118, 112, 108, 255))
    r = np.random.default_rng(5)
    for row, y in enumerate(range(y0, y1, 14)):
        off = 0 if row % 2 == 0 else 14
        for x in range(x0 - off, x1, 28):
            k = int(r.integers(-14, 14))
            d.rectangle((max(x, x0) + 1, y + 1, min(x + 27, x1) - 1, y + 12), fill=shade((128, 122, 118), k))
    cx = (x0 + x1) // 2
    d.rectangle((cx - 60, y1 - 100, cx + 60, y1), fill=(40, 30, 26, 255))          # forge opening
    d.rectangle((cx - 44, y1 - 40, cx + 44, y1 - 8), fill=(232, 110, 40, 255))
    d.rectangle((cx - 30, y1 - 34, cx + 30, y1 - 16), fill=(255, 196, 90, 255))
    d.rectangle((cx - 66, y1 - 106, cx + 66, y1 - 98), fill=(84, 58, 36, 255))
    # anvil out front
    d.rectangle((40, y1 - 30, 90, y1 - 20), fill=(60, 60, 66, 255))
    d.rectangle((54, y1 - 20, 76, y1 - 4), fill=(60, 60, 66, 255))
smith = building(440, 360, 0.5, (58, 54, 60), smith_wall, 3, chimney=(320, 40))
smith.save(f"{OUT}/blacksmith.png")

# ---- Market stall: striped awning over a counter of goods ----
img = Image.new("RGBA", (320, 160), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((10, 50, 18, 158), fill=(96, 66, 40, 255)); d.rectangle((302, 50, 310, 158), fill=(96, 66, 40, 255))
d.rectangle((14, 96, 306, 150), fill=(140, 98, 58, 255))
d.rectangle((14, 96, 306, 104), fill=(170, 124, 80, 255))
goods = [(214, 72, 52), (240, 180, 60), (120, 170, 70), (214, 72, 52), (180, 120, 200), (240, 180, 60)]
for i, c in enumerate(goods):
    x = 30 + i * 46
    d.ellipse((x, 82, x + 30, 104), fill=(120, 84, 50, 255))                     # basket
    for j in range(4):
        d.ellipse((x + 4 + j * 6, 78 + (j % 2) * 4, x + 12 + j * 6, 86 + (j % 2) * 4), fill=c + (255,))
for i in range(10):
    c = (190, 52, 44) if i % 2 == 0 else (242, 230, 206)
    d.rectangle((i * 32, 0, i * 32 + 31, 56), fill=c + (255,))
    d.polygon([(i * 32, 56), (i * 32 + 31, 56), (i * 32 + 16, 70)], fill=c + (255,))
d.rectangle((0, 0, 319, 6), fill=(150, 40, 34, 255))
market = outline(noise(img, 5, 4))
market.save(f"{OUT}/market.png")
print("buildings ok")

# ======== City houses (footprint 112x88 -> 224x176) ========
def house_wall(kind):
    def fn(d, x0, y0, x1, y1):
        if kind == "plaster":
            d.rectangle((x0, y0, x1, y1), fill=(222, 206, 172, 255))
            for x in (x0, x0 + 108, x1 - 12):
                d.rectangle((x, y0, x + 12, y1), fill=(92, 62, 38, 255))
        elif kind == "wood":
            d.rectangle((x0, y0, x1, y1), fill=(164, 118, 76, 255))
            for y in range(y0 + 10, y1, 12):
                d.line((x0, y, x1, y), fill=(126, 88, 56, 255), width=2)
        else:
            d.rectangle((x0, y0, x1, y1), fill=(132, 126, 120, 255))
            for row, y in enumerate(range(y0, y1, 12)):
                for x in range(x0 - (row % 2) * 12, x1, 24):
                    d.rectangle((max(x, x0) + 1, y + 1, min(x + 23, x1) - 1, y + 10), fill=(144, 138, 132, 255))
        d.rectangle((x0, y1 - 8, x1, y1), fill=(104, 98, 92, 255))
        window(d, 26, y0 + 18, 34, 30)
        window(d, 164, y0 + 18, 34, 30)
        door(d, (x0 + x1) // 2, y1, 40, 62)
    return fn
for name, roof, kind, seed in (("house_a", (156, 62, 46), "plaster", 11), ("house_b", (70, 86, 116), "wood", 12),
                               ("house_c", (112, 84, 52), "stone", 13)):
    building(224, 176, 0.52, roof, house_wall(kind), seed, chimney=(160, 16)).save(f"{OUT}/{name}.png")
print("houses ok")
