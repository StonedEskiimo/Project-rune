# Furniture sprites (2px per world unit, foot at the bottom of each image), drawn with
# the same lighting as the buildings: lit from the top-left, rich muted colors.
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = "/home/claude/project-rune/art/furniture"

WOOD = (118, 80, 50); WOOD_D = (84, 56, 34); WOOD_L = (150, 106, 68)
IRON = (62, 62, 68); BRASS = (206, 170, 86)

def finish(img, outline=(28, 20, 16), noise=4, seed=0):
    a = np.array(img).astype(int)
    m = a[..., 3] > 0
    n = np.random.default_rng(seed).integers(-noise, noise + 1, a.shape[:2])
    for c in range(3):
        a[..., c][m] = np.clip(a[..., c][m] + n[m], 0, 255)
    a = a.astype(np.uint8)
    g = ndi.binary_dilation(m)
    a[g & ~m] = (*outline, 255)
    return Image.fromarray(a, "RGBA")

def box(d, x0, y0, x1, y1, top_h, color, top=None, grain=True):
    """A 3/4-view box: lit top surface, front face with grain, darker right edge."""
    top = top or tuple(min(255, int(c * 1.22)) for c in color)
    d.rectangle((x0, y0, x1, y0 + top_h), fill=top + (255,))
    d.rectangle((x0, y0 + top_h, x1, y1), fill=color + (255,))
    d.line((x0, y0 + top_h, x1, y0 + top_h), fill=tuple(int(c * 0.6) for c in color) + (255,), width=2)
    d.rectangle((x1 - 3, y0 + top_h, x1, y1), fill=tuple(int(c * 0.75) for c in color) + (255,))
    if grain:
        for y in range(y0 + top_h + 6, y1, 7):
            d.line((x0 + 2, y, x1 - 4, y), fill=tuple(int(c * 0.86) for c in color) + (255,))

def save(img, name, seed=0, outline=(28, 20, 16)):
    finish(img, outline, seed=seed).save(f"{OUT}/{name}.png")

def new(w, h):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)

# ---- Tavern ----
img, d = new(520, 90)                                     # bar counter (260 units wide)
box(d, 0, 10, 519, 88, 18, WOOD, (170, 124, 80))
for x in range(20, 520, 64):
    d.rectangle((x, 34, x + 44, 80), outline=WOOD_D + (255,), width=3)
for x in (60, 150, 300, 420):
    d.rectangle((x, 0, x + 12, 16), fill=(214, 170, 76, 255)); d.rectangle((x, 0, x + 12, 3), fill=(244, 238, 220, 255))
d.ellipse((230, 2, 250, 14), fill=(70, 110, 60, 255))
save(img, "bar_counter", 1)

img, d = new(30, 40)                                      # bar stool
d.ellipse((2, 2, 27, 14), fill=(140, 52, 44, 255)); d.ellipse((4, 3, 25, 9), fill=(170, 70, 58, 255))
for x in (6, 21):
    d.rectangle((x, 10, x + 3, 39), fill=WOOD_D + (255,))
d.line((6, 28, 24, 28), fill=WOOD_D + (255,), width=2)
save(img, "stool", 2)

img, d = new(112, 92)                                     # round table with chairs and a candle
for cx in (14, 98):
    d.rectangle((cx - 12, 40, cx + 12, 86), fill=WOOD_D + (255,))
    d.rectangle((cx - 12, 40, cx + 12, 50), fill=WOOD + (255,))
    d.rectangle((cx - 10, 60, cx + 10, 66), fill=WOOD_L + (255,))
d.ellipse((18, 30, 94, 66), fill=WOOD_D + (255,))
d.ellipse((18, 26, 94, 60), fill=WOOD + (255,))
d.ellipse((24, 29, 88, 55), fill=(140, 98, 62, 255))
d.rectangle((52, 58, 60, 88), fill=WOOD_D + (255,))
d.rectangle((48, 10, 54, 34), fill=(238, 226, 196, 255)); d.ellipse((47, 2, 55, 12), fill=(255, 214, 120, 255))
d.rectangle((64, 30, 74, 42), fill=(214, 170, 76, 255)); d.rectangle((64, 30, 74, 33), fill=(244, 238, 220, 255))
save(img, "table_set", 3)

img, d = new(84, 96)                                      # stack of barrels
for (x, y) in ((0, 50), (42, 50), (21, 6)):
    d.rectangle((x + 2, y + 6, x + 40, y + 44), fill=(126, 84, 50, 255))
    d.ellipse((x + 2, y, x + 40, y + 12), fill=(154, 106, 64, 255))
    d.ellipse((x + 8, y + 2, x + 34, y + 10), fill=(110, 74, 44, 255))
    for yy in (y + 16, y + 34):
        d.line((x + 2, yy, x + 40, yy), fill=IRON + (255,), width=3)
    d.rectangle((x + 34, y + 6, x + 40, y + 44), fill=(96, 64, 38, 255))
save(img, "barrel_stack", 4)

# ---- Fireplace (against the back wall) ----
img, d = new(150, 150)
d.rectangle((6, 0, 143, 148), fill=(116, 108, 104, 255))
for row, y in enumerate(range(0, 148, 14)):
    for x in range(6 - (row % 2) * 12, 144, 24):
        d.rectangle((max(x, 6) + 1, y + 1, min(x + 23, 143) - 1, y + 12), fill=(128 + (x * 7 + y) % 18, 120 + (x * 3) % 14, 114, 255))
d.rectangle((0, 40, 149, 52), fill=(92, 64, 42, 255)); d.rectangle((0, 40, 149, 43), fill=(130, 92, 60, 255))   # mantel
d.rectangle((34, 70, 116, 148), fill=(28, 20, 18, 255))
d.polygon([(34, 70), (75, 58), (116, 70)], fill=(28, 20, 18, 255))
for (x0, x1, top, col) in ((46, 104, 96, (220, 90, 30)), (54, 96, 106, (250, 160, 50)), (64, 86, 118, (255, 224, 120))):
    d.polygon([(x0, 142), (x0 + 6, top + 10), ((x0 + x1) // 2, top), (x1 - 6, top + 12), (x1, 142)], fill=col + (255,))
d.rectangle((40, 136, 110, 146), fill=(70, 46, 30, 255))
for x in (20, 120):
    d.rectangle((x, 24, x + 10, 40), fill=(214, 170, 76, 255))       # candlesticks on the mantel
    d.rectangle((x + 3, 12, x + 7, 24), fill=(240, 230, 210, 255)); d.ellipse((x + 2, 6, x + 8, 13), fill=(255, 214, 120, 255))
save(img, "fireplace", 5)

# ---- House ----
img, d = new(130, 150)                                    # bed with a quilt
d.rectangle((4, 0, 125, 30), fill=WOOD_D + (255,)); d.rectangle((4, 0, 125, 6), fill=WOOD_L + (255,))   # headboard
d.rectangle((8, 24, 121, 140), fill=WOOD + (255,))
d.rectangle((12, 28, 117, 60), fill=(234, 228, 214, 255))
d.rounded_rectangle((18, 32, 62, 56), 6, fill=(246, 242, 232, 255)); d.rounded_rectangle((68, 32, 112, 56), 6, fill=(246, 242, 232, 255))
d.rectangle((10, 60, 119, 136), fill=(126, 48, 44, 255))
for x in range(10, 120, 18):
    for y in range(60, 136, 18):
        if (x // 18 + y // 18) % 2:
            d.rectangle((x, y, x + 17, y + 17), fill=(150, 66, 56, 255))
d.line((10, 62, 119, 62), fill=(176, 92, 74, 255), width=3)
d.rectangle((8, 136, 121, 148), fill=WOOD_D + (255,))
save(img, "bed", 6)

img, d = new(40, 52)                                      # nightstand with a candle
box(d, 2, 18, 37, 50, 8, WOOD)
d.rectangle((8, 30, 31, 40), outline=WOOD_D + (255,)); d.ellipse((17, 33, 22, 37), fill=BRASS + (255,))
d.rectangle((16, 4, 22, 18), fill=(240, 230, 210, 255)); d.ellipse((15, 0, 23, 7), fill=(255, 214, 120, 255))
save(img, "nightstand", 7)

def shelf(name, items, seed, w=120, h=150):
    img, d = new(w, h)
    d.rectangle((2, 0, w - 3, h - 2), fill=WOOD_D + (255,))
    d.rectangle((8, 6, w - 9, h - 10), fill=(60, 40, 26, 255))
    r = np.random.default_rng(seed)
    for sy in range(6, h - 10, 34):
        d.rectangle((6, sy + 28, w - 7, sy + 32), fill=WOOD_L + (255,))
        x = 10
        while x < w - 16:
            kind = items[int(r.integers(len(items)))]
            if kind == "book":
                bw = int(r.integers(6, 10)); bh = int(r.integers(18, 27))
                c = [(120, 40, 40), (50, 70, 110), (60, 100, 60), (140, 110, 50), (90, 50, 90)][int(r.integers(5))]
                d.rectangle((x, sy + 28 - bh, x + bw, sy + 28), fill=c + (255,))
                d.line((x + 1, sy + 31 - bh, x + bw - 1, sy + 31 - bh), fill=(220, 190, 110, 255))
                x += bw + 1
            elif kind == "bottle":
                c = [(70, 120, 60), (120, 50, 40), (60, 80, 130), (170, 130, 60), (140, 70, 150)][int(r.integers(5))]
                d.rectangle((x + 2, sy + 10, x + 10, sy + 28), fill=c + (255,))
                d.rectangle((x + 4, sy + 4, x + 8, sy + 10), fill=c + (255,)); d.rectangle((x + 4, sy + 2, x + 8, sy + 4), fill=(120, 90, 60, 255))
                d.line((x + 3, sy + 12, x + 3, sy + 24), fill=(230, 240, 240, 200))
                x += 13
            elif kind == "jar":
                c = [(170, 200, 190), (190, 160, 120), (150, 170, 120)][int(r.integers(3))]
                d.rectangle((x, sy + 14, x + 12, sy + 28), fill=c + (255,)); d.rectangle((x, sy + 12, x + 12, sy + 15), fill=(110, 76, 46, 255))
                x += 15
            elif kind == "goods":
                c = [(180, 140, 90), (140, 110, 80), (200, 180, 140)][int(r.integers(3))]
                d.rectangle((x, sy + 12, x + 16, sy + 28), fill=c + (255,)); d.line((x, sy + 18, x + 16, sy + 18), fill=(120, 90, 60, 255))
                x += 19
    save(img, name, seed)
shelf("bookshelf", ["book", "book", "book", "jar"], 8)
shelf("bottle_shelf", ["bottle", "bottle", "jar"], 9, 140, 116)
shelf("potion_shelf", ["bottle", "bottle", "bottle", "jar"], 10)
shelf("goods_shelf", ["goods", "jar", "goods", "bottle"], 11, 140, 150)

img, d = new(72, 52)                                      # chest
box(d, 2, 14, 69, 50, 14, (120, 76, 44), (148, 98, 58))
d.rectangle((2, 24, 69, 28), fill=IRON + (255,)); d.rectangle((30, 22, 41, 34), fill=BRASS + (255,))
d.rectangle((10, 14, 14, 50), fill=IRON + (255,)); d.rectangle((57, 14, 61, 50), fill=IRON + (255,))
save(img, "chest", 12)

img, d = new(40, 60)                                      # potted plant
d.polygon([(8, 38), (32, 38), (28, 58), (12, 58)], fill=(164, 88, 58, 255)); d.rectangle((6, 36, 34, 40), fill=(188, 106, 70, 255))
for (cx, cy, rr) in ((20, 20, 14), (10, 26, 9), (30, 26, 9), (20, 8, 8)):
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(48, 100, 48, 255))
for (cx, cy) in ((16, 14), (26, 20), (12, 24)):
    d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(86, 140, 70, 255))
save(img, "plant", 13)

img, d = new(170, 100)                                    # dining table for two
box(d, 6, 24, 163, 74, 24, WOOD, (156, 112, 72))
for x in (14, 150):
    d.rectangle((x, 70, x + 8, 98), fill=WOOD_D + (255,))
d.ellipse((40, 26, 64, 38), fill=(220, 216, 206, 255)); d.ellipse((104, 26, 128, 38), fill=(220, 216, 206, 255))
d.rectangle((80, 8, 86, 30), fill=(240, 230, 210, 255)); d.ellipse((79, 2, 87, 10), fill=(255, 214, 120, 255))
d.ellipse((88, 24, 102, 34), fill=(196, 150, 80, 255))
save(img, "dining_table", 14)

img, d = new(36, 58)                                      # chair (seen from the front)
d.rectangle((4, 0, 31, 30), fill=WOOD_D + (255,)); d.rectangle((8, 4, 27, 26), fill=WOOD + (255,))
d.rectangle((2, 28, 33, 38), fill=WOOD_L + (255,))
for x in (4, 27):
    d.rectangle((x, 36, x + 4, 57), fill=WOOD_D + (255,))
save(img, "chair", 15)

# ---- Guildhall ----
img, d = new(300, 110)                                    # long meeting table
box(d, 4, 30, 295, 84, 30, (98, 62, 38), (128, 86, 54))
for x in (14, 280):
    d.rectangle((x, 80, x + 10, 108), fill=WOOD_D + (255,))
d.rectangle((110, 32, 190, 50), fill=(220, 206, 170, 255))                       # a map on the table
d.line((120, 40, 170, 36), fill=(140, 60, 50, 255), width=2); d.ellipse((168, 33, 174, 39), fill=(170, 40, 40, 255))
for x in (40, 250):
    d.rectangle((x, 12, x + 6, 34), fill=(240, 230, 210, 255)); d.ellipse((x - 1, 6, x + 7, 14), fill=(255, 214, 120, 255))
save(img, "long_table", 16)

# ---- Blacksmith ----
img, d = new(200, 170)                                    # forge
d.rectangle((10, 0, 190, 168), fill=(96, 90, 88, 255))
for row, y in enumerate(range(0, 168, 16)):
    for x in range(10 - (row % 2) * 14, 190, 28):
        d.rectangle((max(x, 10) + 1, y + 1, min(x + 27, 190) - 1, y + 14), fill=(110 + (x * 5 + y) % 20, 102 + (x * 3) % 14, 98, 255))
d.rectangle((0, 96, 199, 168), fill=(84, 78, 76, 255)); d.rectangle((0, 96, 199, 104), fill=(120, 114, 110, 255))
d.rectangle((30, 104, 170, 136), fill=(30, 22, 20, 255))
for (x0, x1, col) in ((36, 164, (210, 80, 30)), (52, 148, (250, 150, 50)), (76, 124, (255, 220, 120))):
    d.rectangle((x0, 112 + (x0 - 36) // 6, x1, 134), fill=col + (255,))
d.rectangle((60, 20, 140, 96), fill=(70, 64, 62, 255))                            # hood
d.polygon([(40, 96), (60, 40), (140, 40), (160, 96)], fill=(80, 74, 72, 255))
save(img, "forge", 17)

img, d = new(90, 64)                                      # anvil on a stump
d.ellipse((20, 40, 70, 62), fill=(110, 74, 44, 255)); d.rectangle((20, 30, 70, 52), fill=(126, 86, 52, 255)); d.ellipse((20, 22, 70, 38), fill=(160, 116, 74, 255))
d.ellipse((28, 25, 62, 35), fill=(132, 92, 56, 255))
d.polygon([(6, 6), (84, 6), (76, 18), (58, 18), (58, 26), (32, 26), (32, 18), (14, 18)], fill=(70, 70, 78, 255))
d.line((6, 6, 84, 6), fill=(140, 140, 150, 255), width=3)
d.rectangle((60, 0, 70, 8), fill=(40, 40, 44, 255)); d.line((60, 4, 84, 0), fill=(110, 80, 50, 255), width=3)   # hammer
save(img, "anvil", 18)

img, d = new(140, 80)                                     # workbench with tools
box(d, 4, 18, 135, 62, 20, (110, 76, 48), (140, 100, 64))
for x in (10, 124):
    d.rectangle((x, 58, x + 8, 78), fill=WOOD_D + (255,))
d.rectangle((20, 14, 50, 22), fill=(80, 80, 88, 255)); d.rectangle((70, 10, 74, 24), fill=(150, 110, 70, 255)); d.rectangle((66, 6, 80, 12), fill=(70, 70, 78, 255))
d.ellipse((96, 12, 116, 22), fill=(60, 60, 66, 255))
save(img, "workbench", 19)

img, d = new(130, 120)                                    # weapon rack
d.rectangle((4, 10, 125, 18), fill=WOOD_D + (255,)); d.rectangle((4, 96, 125, 104), fill=WOOD_D + (255,))
for x in (8, 118):
    d.rectangle((x, 6, x + 6, 118), fill=WOOD + (255,))
for i, x in enumerate(range(24, 112, 20)):
    if i % 2 == 0:
        d.rectangle((x + 4, 2, x + 8, 104), fill=(150, 150, 160, 255)); d.polygon([(x, 2), (x + 6, -6), (x + 12, 2)], fill=(190, 190, 200, 255))
        d.rectangle((x, 84, x + 12, 88), fill=BRASS + (255,)); d.rectangle((x + 4, 88, x + 8, 110), fill=(90, 60, 40, 255))
    else:
        d.rectangle((x + 4, 8, x + 8, 112), fill=(110, 80, 50, 255)); d.polygon([(x - 4, 8), (x + 6, 0), (x + 16, 8), (x + 6, 26)], fill=(150, 150, 160, 255))
save(img, "weapon_rack", 20)

img, d = new(70, 44)                                      # water trough
box(d, 2, 10, 67, 42, 10, (100, 70, 44), (126, 90, 58))
d.rectangle((8, 12, 61, 18), fill=(60, 110, 150, 255)); d.line((14, 14, 30, 14), fill=(150, 200, 220, 255))
save(img, "trough", 21)

img, d = new(80, 40)                                      # coal pile
for (cx, cy, rr) in ((40, 30, 30), (22, 32, 16), (58, 32, 16), (40, 20, 18)):
    d.ellipse((cx - rr, cy - rr * 0.55, cx + rr, cy + rr * 0.55), fill=(34, 32, 34, 255))
for k in range(20):
    x, y = 10 + (k * 13) % 60, 16 + (k * 7) % 18
    d.rectangle((x, y, x + 3, y + 2), fill=(70, 68, 74, 255))
save(img, "coal_pile", 22)

# ---- Apothecary ----
img, d = new(90, 90)                                      # bubbling cauldron
d.ellipse((6, 30, 84, 86), fill=(42, 40, 44, 255)); d.ellipse((10, 26, 80, 44), fill=(60, 58, 62, 255))
d.ellipse((14, 28, 76, 42), fill=(80, 200, 110, 255)); d.ellipse((26, 30, 46, 38), fill=(160, 240, 170, 255))
for (x, y, r_) in ((30, 18, 5), (50, 10, 4), (60, 22, 3)):
    d.ellipse((x - r_, y - r_, x + r_, y + r_), fill=(140, 230, 160, 200))
d.polygon([(20, 82), (30, 70), (40, 86)], fill=(210, 90, 30, 255)); d.polygon([(46, 86), (56, 68), (66, 84)], fill=(250, 160, 50, 255))
save(img, "cauldron", 23)

img, d = new(240, 86)                                     # shop counter
box(d, 0, 14, 239, 84, 18, (112, 76, 48), (150, 108, 70))
for x in range(14, 240, 56):
    d.rectangle((x, 40, x + 40, 78), outline=WOOD_D + (255,), width=3)
d.rectangle((30, 2, 56, 16), fill=(200, 180, 140, 255)); d.line((30, 8, 56, 8), fill=(140, 110, 70, 255))   # ledger
d.ellipse((150, 4, 170, 16), fill=BRASS + (255,)); d.rectangle((159, 0, 161, 6), fill=BRASS + (255,))       # bell
d.rectangle((190, 0, 200, 16), fill=(90, 150, 80, 255)); d.rectangle((210, 4, 218, 16), fill=(150, 70, 160, 255))
save(img, "counter", 24)

img, d = new(70, 50)                                      # grain sacks
for (x, y, w_) in ((2, 16, 34), (32, 18, 34), (16, 2, 34)):
    d.rounded_rectangle((x, y, x + w_, y + 30), 10, fill=(196, 172, 128, 255))
    d.line((x + 8, y + 4, x + w_ - 8, y + 4), fill=(150, 124, 86, 255), width=2)
save(img, "sacks", 25)

img, d = new(44, 30)                                      # basket of apples
d.ellipse((2, 10, 41, 28), fill=(140, 100, 56, 255)); d.rectangle((2, 12, 41, 20), fill=(140, 100, 56, 255))
for (x, y) in ((8, 6), (18, 4), (28, 6), (13, 10), (24, 10)):
    d.ellipse((x, y, x + 10, y + 9), fill=(186, 46, 40, 255)); d.point((x + 3, y + 2), fill=(240, 150, 140, 255))
save(img, "basket", 26)

img, d = new(110, 120)                                    # iron cooking stove
d.rectangle((6, 40, 103, 118), fill=(52, 50, 54, 255)); d.rectangle((6, 40, 103, 50), fill=(84, 82, 88, 255))
d.rectangle((20, 66, 90, 104), fill=(30, 26, 26, 255)); d.rectangle((28, 76, 82, 100), fill=(230, 110, 40, 255))
d.rectangle((40, 84, 70, 98), fill=(255, 200, 100, 255))
d.rectangle((44, 0, 60, 40), fill=(60, 58, 62, 255))
d.ellipse((14, 30, 44, 42), fill=(140, 140, 150, 255)); d.ellipse((60, 32, 90, 42), fill=(110, 80, 50, 255))
save(img, "stove", 27)

img, d = new(46, 60)                                      # standing candelabra
d.rectangle((20, 20, 26, 56), fill=BRASS + (255,)); d.ellipse((10, 50, 36, 60), fill=BRASS + (255,))
d.line((8, 22, 38, 22), fill=BRASS + (255,), width=3)
for x in (8, 20, 34):
    d.rectangle((x, 8, x + 4, 22), fill=(240, 230, 210, 255)); d.ellipse((x - 1, 1, x + 5, 9), fill=(255, 214, 120, 255))
save(img, "candelabra", 28)
img, d = new(30, 46)                                      # wall sconce (candle on an iron bracket)
d.rectangle((12, 20, 18, 40), fill=IRON + (255,)); d.rectangle((6, 18, 24, 22), fill=IRON + (255,))
d.ellipse((5, 14, 25, 22), fill=(80, 80, 88, 255))
d.rectangle((12, 4, 18, 16), fill=(240, 230, 210, 255)); d.ellipse((11, 0, 19, 7), fill=(255, 214, 120, 255))
d.rectangle((10, 40, 20, 45), fill=IRON + (255,))
save(img, "sconce", 29)
# ======== More furniture for fuller rooms ========
img, d = new(70, 132)                                     # wardrobe
box(d, 2, 4, 67, 130, 10, (104, 68, 42), (134, 92, 58))
d.line((35, 16, 35, 126), fill=WOOD_D + (255,), width=3)
for x in (8, 40):
    d.rectangle((x, 20, x + 22, 70), outline=WOOD_D + (255,), width=2); d.rectangle((x, 78, x + 22, 120), outline=WOOD_D + (255,), width=2)
d.ellipse((28, 70, 32, 74), fill=BRASS + (255,)); d.ellipse((38, 70, 42, 74), fill=BRASS + (255,))
d.rectangle((0, 0, 69, 8), fill=WOOD_D + (255,))
save(img, "wardrobe", 30)

img, d = new(90, 78)                                      # dresser with a mirror and a vase
box(d, 2, 30, 87, 76, 8, WOOD, WOOD_L)
for y in (42, 56):
    d.rectangle((8, y, 82, y + 11), outline=WOOD_D + (255,), width=2); d.ellipse((42, y + 4, 47, y + 8), fill=BRASS + (255,))
d.ellipse((24, 0, 62, 32), fill=WOOD_D + (255,)); d.ellipse((28, 3, 58, 29), fill=(170, 196, 206, 255)); d.line((34, 8, 44, 20), fill=(230, 240, 244, 255), width=2)
d.rectangle((70, 16, 78, 32), fill=(110, 140, 170, 255)); d.ellipse((66, 8, 82, 18), fill=(200, 80, 90, 255))
save(img, "dresser", 31)

img, d = new(110, 92)                                     # keg rack (behind the bar)
d.rectangle((4, 10, 105, 90), fill=WOOD_D + (255,)); d.rectangle((4, 10, 105, 16), fill=WOOD + (255,)); d.rectangle((4, 50, 105, 55), fill=WOOD + (255,))
for (x, y) in ((8, 18), (56, 18), (8, 58), (56, 58)):
    d.ellipse((x, y, x + 44, y + 30), fill=(134, 90, 54, 255)); d.ellipse((x + 8, y + 5, x + 36, y + 25), fill=(160, 112, 70, 255))
    d.ellipse((x + 18, y + 11, x + 26, y + 19), fill=IRON + (255,)); d.rectangle((x + 20, y + 18, x + 24, y + 26), fill=BRASS + (255,))
save(img, "keg_rack", 32)

img, d = new(64, 44)                                      # firewood stack
for row, y in enumerate((30, 20, 10)):
    for i in range(5 - row):
        x = 4 + row * 6 + i * 11
        d.ellipse((x, y, x + 12, y + 12), fill=(110, 74, 44, 255)); d.ellipse((x + 3, y + 3, x + 9, y + 9), fill=(196, 160, 110, 255))
d.line((2, 42, 62, 42), fill=WOOD_D + (255,), width=3)
save(img, "firewood", 33)

img, d = new(70, 80)                                      # stacked crates
for (x, y, w_) in ((2, 38, 36), (32, 42, 34), (14, 4, 36)):
    box(d, x, y, x + w_, y + 36, 8, (150, 112, 68), (182, 142, 92))
    d.line((x + 2, y + 10, x + w_ - 4, y + 34), fill=(110, 78, 44, 255), width=2)
save(img, "crate_stack", 34)

img, d = new(50, 98)                                      # armor stand
d.rectangle((22, 30, 28, 92), fill=WOOD_D + (255,)); d.ellipse((8, 86, 42, 97), fill=WOOD_D + (255,))
d.polygon([(8, 32), (42, 32), (38, 70), (12, 70)], fill=(150, 150, 160, 255))
d.polygon([(8, 32), (42, 32), (40, 40), (10, 40)], fill=(186, 186, 196, 255))
d.line((25, 40, 25, 70), fill=(110, 110, 120, 255), width=2)
d.ellipse((14, 6, 36, 32), fill=(150, 150, 160, 255)); d.rectangle((16, 16, 34, 20), fill=(40, 40, 46, 255))
d.ellipse((18, 8, 26, 14), fill=(210, 210, 220, 255))
d.rectangle((2, 34, 8, 60), fill=(120, 40, 40, 255)); d.rectangle((42, 34, 48, 60), fill=(120, 40, 40, 255))
save(img, "armor_stand", 35)

img, d = new(40, 70)                                      # side table with an oil lamp
d.ellipse((2, 30, 37, 46), fill=WOOD + (255,)); d.ellipse((4, 31, 35, 42), fill=WOOD_L + (255,))
d.rectangle((17, 40, 22, 66), fill=WOOD_D + (255,)); d.ellipse((8, 62, 31, 69), fill=WOOD_D + (255,))
d.ellipse((12, 24, 27, 36), fill=BRASS + (255,)); d.rectangle((15, 6, 24, 26), fill=(240, 220, 170, 200))
d.ellipse((16, 10, 23, 20), fill=(255, 214, 120, 255)); d.rectangle((14, 4, 25, 7), fill=BRASS + (255,))
save(img, "side_table", 36)

img, d = new(56, 90)                                      # big potted plant
d.polygon([(14, 62), (42, 62), (38, 88), (18, 88)], fill=(150, 84, 56, 255)); d.rectangle((12, 60, 44, 65), fill=(176, 100, 66, 255))
for (cx, cy, rr) in ((28, 36, 20), (14, 44, 13), (42, 44, 13), (28, 16, 14), (18, 24, 11), (40, 24, 11)):
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(42, 92, 44, 255))
for (cx, cy) in ((22, 18), (34, 28), (16, 40), (40, 40), (28, 46)):
    d.ellipse((cx - 5, cy - 4, cx + 5, cy + 4), fill=(80, 136, 66, 255))
save(img, "big_plant", 37)

img, d = new(120, 40)                                     # long bench
box(d, 2, 8, 117, 22, 8, WOOD, WOOD_L)
for x in (8, 104):
    d.rectangle((x, 22, x + 7, 38), fill=WOOD_D + (255,))
save(img, "bench_long", 38)

img, d = new(40, 20)                                      # floor clutter: mugs and a bottle
d.rectangle((4, 6, 12, 16), fill=(214, 170, 76, 255)); d.rectangle((4, 6, 12, 8), fill=(244, 238, 220, 255))
d.rectangle((20, 2, 26, 16), fill=(80, 120, 70, 255)); d.rectangle((21, 0, 25, 3), fill=(120, 90, 60, 255))
d.polygon([(28, 14), (38, 10), (39, 16), (30, 18)], fill=(150, 110, 70, 255))
save(img, "clutter_mugs", 39)

img, d = new(36, 26)                                      # stack of books
for i, c in enumerate([(120, 40, 40), (50, 70, 110), (60, 100, 60), (140, 110, 50)]):
    d.rectangle((2 + i % 2 * 3, 18 - i * 5, 32 - i % 2 * 2, 23 - i * 5), fill=c + (255,))
    d.line((4 + i % 2 * 3, 19 - i * 5, 30 - i % 2 * 2, 19 - i * 5), fill=(220, 200, 150, 255))
save(img, "bookstack", 40)

img, d = new(44, 22)                                      # metal scraps (forge floor)
d.polygon([(2, 16), (14, 8), (20, 14), (8, 20)], fill=(120, 120, 130, 255))
d.rectangle((22, 10, 40, 14), fill=(90, 90, 100, 255)); d.ellipse((28, 14, 38, 20), fill=(70, 70, 78, 255))
save(img, "scraps", 41)

img, d = new(30, 50)                                      # floor lantern
d.rectangle((10, 10, 20, 40), fill=(240, 210, 140, 200)); d.ellipse((11, 18, 19, 30), fill=(255, 214, 120, 255))
d.rectangle((8, 8, 22, 12), fill=IRON + (255,)); d.rectangle((8, 40, 22, 46), fill=IRON + (255,))
d.line((10, 12, 10, 40), fill=IRON + (255,), width=2); d.line((20, 12, 20, 40), fill=IRON + (255,), width=2)
d.arc((10, 0, 20, 12), 180, 360, fill=IRON + (255,), width=2)
save(img, "floor_lantern", 42)
print("furniture ok")
