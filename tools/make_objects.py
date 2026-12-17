# Generates world objects (trees, bushes, rocks...) as separate transparent PNGs.
# Drawn at 2 pixels per world unit, so they match the plague doctor's detail.
import sys, math
import numpy as np
from PIL import Image, ImageDraw

OUT = sys.argv[1]

def finish(img, outline=(20, 24, 18, 255)):
    """Adds a 1px dark outline around everything opaque."""
    a = np.array(img)
    solid = a[..., 3] > 0
    grow = solid.copy()
    grow[1:] |= solid[:-1]; grow[:-1] |= solid[1:]; grow[:, 1:] |= solid[:, :-1]; grow[:, :-1] |= solid[:, 1:]
    edge = grow & ~solid
    a[edge] = outline
    return Image.fromarray(a, "RGBA")

def dither_noise(img, amount, seed):
    a = np.array(img).astype(int)
    r = np.random.default_rng(seed)
    n = r.integers(-amount, amount + 1, a.shape[:2])
    m = a[..., 3] > 0
    for c in range(3):
        a[..., c][m] = np.clip(a[..., c][m] + n[m], 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")

def blob_canopy(w, h, blobs, dark, mid, light, seed):
    """Round, bubbly tree canopy lit from the top-left."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for (cx, cy, r) in blobs:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=dark)
    for (cx, cy, r) in blobs:
        d.ellipse((cx - r + 1, cy - r + 1, cx + r - 4, cy + r - 5), fill=mid)
    for (cx, cy, r) in blobs:
        rr = r * 0.45
        d.ellipse((cx - r * 0.55 - rr / 2, cy - r * 0.55 - rr / 2, cx - r * 0.55 + rr, cy - r * 0.55 + rr), fill=light)
    return dither_noise(img, 6, seed)

def save(img, name):
    img.save(f"{OUT}/{name}.png")

# ---- Trees ----
def tree(name, dark, mid, light, trunk, seed, w=96, h=120):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # trunk + roots
    d.rectangle((w//2 - 7, h - 34, w//2 + 6, h - 6), fill=trunk)
    d.polygon([(w//2 - 12, h - 4), (w//2 - 7, h - 16), (w//2 - 3, h - 4)], fill=trunk)
    d.polygon([(w//2 + 11, h - 4), (w//2 + 6, h - 16), (w//2 + 2, h - 4)], fill=trunk)
    d.line((w//2 - 3, h - 30, w//2 - 3, h - 8), fill=tuple(max(0, c - 30) for c in trunk[:3]) + (255,))
    r = np.random.default_rng(seed)
    blobs = [(w//2, 40, 30), (w//2 - 22, 52, 22), (w//2 + 22, 52, 22), (w//2 - 10, 26, 20), (w//2 + 12, 28, 20),
             (w//2, 66, 24)]
    blobs = [(x + int(r.integers(-2, 3)), y + int(r.integers(-2, 3)), rad) for x, y, rad in blobs]
    can = blob_canopy(w, h, blobs, dark, mid, light, seed)
    img.alpha_composite(can)
    # shadow on the ground
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((w//2 - 26, h - 12, w//2 + 26, h - 1), fill=(0, 0, 0, 70))
    sh.alpha_composite(finish(img))
    save(sh, name)

tree("tree", (34, 84, 38, 255), (58, 126, 52, 255), (104, 170, 78, 255), (104, 70, 42, 255), 1)
tree("tree_dark", (18, 46, 26, 255), (32, 76, 40, 255), (58, 108, 58, 255), (76, 52, 34, 255), 2)

# Dead tree for the ruins
img = Image.new("RGBA", (80, 112), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
bark = (92, 84, 80, 255)
d.polygon([(34, 108), (38, 40), (44, 40), (48, 108)], fill=bark)
for (x0, y0, x1, y1, wdt) in [(40, 60, 18, 30, 4), (42, 50, 64, 22, 4), (22, 36, 12, 18, 2), (60, 26, 70, 12, 2),
                               (41, 42, 34, 10, 3), (42, 76, 60, 58, 3)]:
    d.line((x0, y0, x1, y1), fill=bark, width=wdt)
sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
ImageDraw.Draw(sh).ellipse((22, 100, 60, 111), fill=(0, 0, 0, 70))
sh.alpha_composite(finish(dither_noise(img, 8, 3)))
save(sh, "tree_dead")

# ---- Bush ----
img = blob_canopy(44, 34, [(14, 20, 12), (30, 20, 12), (22, 13, 11)], (36, 88, 40, 255), (62, 134, 56, 255),
                  (108, 176, 84, 255), 4)
d = ImageDraw.Draw(img)
for (x, y) in ((12, 14), (28, 22), (22, 8)):
    d.point((x, y), fill=(220, 70, 70, 255)); d.point((x + 1, y), fill=(220, 70, 70, 255))   # berries
save(finish(img), "bush")

# ---- Rock ----
img = Image.new("RGBA", (36, 28), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.polygon([(3, 24), (6, 10), (14, 4), (26, 5), (33, 14), (32, 24)], fill=(104, 104, 108, 255))
d.polygon([(8, 12), (14, 6), (24, 7), (18, 13)], fill=(150, 150, 154, 255))
d.polygon([(4, 24), (32, 24), (32, 20), (6, 21)], fill=(76, 76, 82, 255))
save(finish(dither_noise(img, 6, 5)), "rock")

# ---- Flowers (not solid) ----
img = Image.new("RGBA", (36, 22), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
r = np.random.default_rng(6)
for i in range(9):
    x, y = int(r.integers(4, 32)), int(r.integers(6, 19))
    d.line((x, y, x, y + 4), fill=(52, 110, 44, 255))
    c = [(250, 250, 250, 255), (250, 210, 70, 255), (232, 120, 168, 255)][i % 3]
    d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=c)
    d.point((x, y), fill=(250, 230, 120, 255))
save(img, "flowers")

# ---- Fern (not solid) ----
img = Image.new("RGBA", (36, 28), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
for ang in (-60, -30, 0, 30, 60, -80, 80):
    a = math.radians(ang - 90)
    x1, y1 = 18 + math.cos(a) * 15, 26 + math.sin(a) * 18
    d.line((18, 26, x1, y1), fill=(48, 104, 46, 255), width=3)
    d.line((18, 26, x1, y1), fill=(80, 146, 66, 255), width=1)
save(img, "fern")

# ---- Broken pillar (ruins) ----
img = Image.new("RGBA", (36, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((2, 54, 33, 62), fill=(118, 112, 124, 255))
d.polygon([(6, 54), (6, 18), (12, 12), (20, 16), (26, 8), (30, 14), (30, 54)], fill=(150, 144, 156, 255))
for x in (11, 18, 25):
    d.line((x, 20, x, 53), fill=(118, 112, 124, 255))
d.rectangle((2, 58, 33, 62), fill=(92, 86, 98, 255))
d.point((10, 30), fill=(78, 104, 62, 255)); d.point((24, 44), fill=(78, 104, 62, 255))
save(finish(dither_noise(img, 5, 7)), "pillar")

# ---- Rubble (not solid) ----
img = Image.new("RGBA", (36, 18), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
for (x, y, s) in ((4, 8, 6), (14, 10, 5), (22, 6, 7), (28, 11, 4)):
    d.rectangle((x, y, x + s, y + s - 1), fill=(128, 122, 134, 255))
save(finish(img), "rubble")

# ---- Barrel, crate ----
img = Image.new("RGBA", (26, 32), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse((2, 0, 23, 8), fill=(150, 104, 60, 255))
d.rectangle((2, 4, 23, 28), fill=(128, 86, 50, 255))
d.ellipse((2, 24, 23, 31), fill=(128, 86, 50, 255))
for y in (8, 22):
    d.line((2, y, 23, y), fill=(70, 70, 76, 255), width=2)
d.ellipse((5, 1, 20, 6), fill=(104, 70, 40, 255))
save(finish(dither_noise(img, 5, 8)), "barrel")

img = Image.new("RGBA", (30, 30), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((1, 6, 28, 28), fill=(160, 120, 70, 255))
d.polygon([(1, 6), (6, 1), (28, 1), (28, 6)], fill=(186, 146, 92, 255))
d.rectangle((1, 6, 28, 28), outline=(110, 78, 44, 255))
d.line((1, 6, 28, 28), fill=(110, 78, 44, 255), width=2)
save(finish(dither_noise(img, 5, 9)), "crate")

# ---- Lamp post ----
img = Image.new("RGBA", (18, 68), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((7, 14, 10, 64), fill=(48, 44, 50, 255))
d.rectangle((4, 62, 13, 66), fill=(48, 44, 50, 255))
d.rectangle((3, 3, 14, 15), fill=(48, 44, 50, 255))
d.rectangle((5, 5, 12, 13), fill=(255, 214, 120, 255))
d.polygon([(2, 3), (9, 0), (15, 3)], fill=(48, 44, 50, 255))
save(finish(img), "lamp")

# ---- Fence stake (zone borders) ----
img = Image.new("RGBA", (10, 28), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.polygon([(2, 26), (2, 6), (5, 1), (8, 6), (8, 26)], fill=(122, 86, 52, 255))
d.line((3, 7, 3, 25), fill=(150, 112, 72, 255))
save(finish(img), "stake")

# ---- Sign board (zone borders) ----
img = Image.new("RGBA", (92, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((14, 30, 19, 63), fill=(96, 66, 40, 255)); d.rectangle((72, 30, 77, 63), fill=(96, 66, 40, 255))
d.rectangle((2, 2, 89, 40), fill=(126, 88, 52, 255))
for y in (12, 22, 32):
    d.line((3, y, 88, y), fill=(104, 72, 42, 255))
d.rectangle((2, 2, 89, 40), outline=(86, 58, 34, 255), width=2)
save(finish(dither_noise(img, 4, 10)), "sign")

# ---- Job board ----
img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((8, 30, 12, 63), fill=(96, 66, 40, 255)); d.rectangle((51, 30, 55, 63), fill=(96, 66, 40, 255))
d.rectangle((2, 4, 61, 40), fill=(126, 88, 52, 255))
d.rectangle((2, 4, 61, 40), outline=(86, 58, 34, 255), width=2)
for (x, y, c) in ((7, 10, (238, 228, 200)), (24, 8, (230, 214, 180)), (41, 12, (238, 228, 200)), (14, 24, (226, 210, 176)), (34, 24, (238, 228, 200))):
    d.rectangle((x, y, x + 14, y + 12), fill=c + (255,))
    d.line((x + 2, y + 4, x + 11, y + 4), fill=(120, 110, 100, 255)); d.line((x + 2, y + 7, x + 9, y + 7), fill=(120, 110, 100, 255))
    d.point((x + 7, y + 1), fill=(190, 50, 40, 255))
d.polygon([(0, 6), (32, -2), (63, 6)], fill=(90, 60, 36, 255))
save(finish(img), "jobboard")

# ---- Well ----
img = Image.new("RGBA", (60, 76), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse((4, 40, 55, 72), fill=(128, 124, 120, 255))
d.ellipse((10, 44, 49, 64), fill=(30, 50, 72, 255))
for i in range(8):
    a = i / 8 * 2 * math.pi
    x, y = 30 + math.cos(a) * 23, 56 + math.sin(a) * 13
    d.rectangle((x - 3, y - 2, x + 3, y + 2), fill=(150, 146, 140, 255))
d.rectangle((8, 14, 11, 52), fill=(100, 70, 42, 255)); d.rectangle((48, 14, 51, 52), fill=(100, 70, 42, 255))
d.polygon([(2, 16), (30, 2), (58, 16)], fill=(140, 60, 44, 255))
d.line((10, 24, 50, 24), fill=(100, 70, 42, 255), width=2)
d.line((30, 24, 30, 40), fill=(180, 170, 140, 255))
d.rectangle((26, 40, 34, 46), fill=(110, 80, 50, 255))
save(finish(dither_noise(img, 4, 11)), "well")
print("objects ok")

# ======== Island objects ========
# Fountain (town square centerpiece)
img = Image.new("RGBA", (180, 120), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.ellipse((4, 40, 175, 116), fill=(150, 146, 140, 255))
d.ellipse((14, 48, 165, 108), fill=(58, 116, 168, 255))
d.ellipse((24, 56, 155, 100), fill=(76, 138, 190, 255))
for i in range(5):
    x = 40 + i * 24
    d.line((x, 70 + (i % 2) * 8, x + 12, 70 + (i % 2) * 8), fill=(150, 200, 230, 255))
d.rectangle((80, 30, 100, 78), fill=(170, 166, 160, 255))
d.ellipse((62, 22, 118, 40), fill=(186, 182, 176, 255))
d.ellipse((70, 24, 110, 36), fill=(76, 138, 190, 255))
for (x0, y0, x1, y1) in ((90, 4, 72, 46), (90, 4, 108, 46), (90, 4, 90, 26)):
    d.line((x0, y0, x1, y1), fill=(170, 214, 240, 255), width=3)
save(finish(dither_noise(img, 4, 20)), "fountain")

# Mountain peak (drawn over solid mountain ground)
img = Image.new("RGBA", (112, 104), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.polygon([(4, 100), (56, 4), (108, 100)], fill=(124, 120, 128, 255))
d.polygon([(56, 4), (108, 100), (60, 100)], fill=(96, 92, 102, 255))
d.polygon([(56, 4), (40, 34), (48, 30), (56, 40), (66, 28), (72, 32)], fill=(238, 240, 246, 255))
for (x0, y0, x1, y1) in ((30, 60, 44, 70), (70, 56, 84, 72), (50, 80, 62, 90)):
    d.line((x0, y0, x1, y1), fill=(80, 76, 86, 255), width=2)
save(finish(dither_noise(img, 6, 21)), "peak")

# Boulder (cliffs and rocky shores)
img = Image.new("RGBA", (52, 40), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.polygon([(3, 36), (6, 16), (18, 4), (36, 4), (48, 16), (49, 36)], fill=(110, 106, 102, 255))
d.polygon([(10, 16), (18, 8), (32, 8), (24, 18)], fill=(152, 148, 144, 255))
d.polygon([(4, 36), (49, 36), (49, 28), (8, 30)], fill=(80, 76, 74, 255))
save(finish(dither_noise(img, 7, 22)), "boulder")

# Ruin wall segment and tower
img = Image.new("RGBA", (132, 72), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.polygon([(2, 70), (2, 24), (20, 20), (30, 8), (52, 14), (70, 4), (96, 16), (112, 10), (130, 30), (130, 70)], fill=(126, 120, 132, 255))
for y in range(20, 70, 10):
    d.line((2, y, 130, y), fill=(92, 86, 98, 255))
    for x in range(2 + (y // 10 % 2) * 10, 130, 20):
        d.line((x, y, x, y + 10), fill=(92, 86, 98, 255))
d.rectangle((2, 62, 130, 70), fill=(100, 94, 106, 255))
for (x, y) in ((24, 40), (90, 30), (60, 50)):
    d.ellipse((x, y, x + 10, y + 6), fill=(78, 104, 62, 255))       # moss
save(finish(dither_noise(img, 6, 23)), "ruin_wall")

img = Image.new("RGBA", (92, 140), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((6, 30, 86, 136), fill=(126, 120, 132, 255))
d.rectangle((6, 30, 86, 40), fill=(146, 140, 152, 255))
for x in range(6, 86, 16):
    d.rectangle((x, 16, x + 9, 30), fill=(126, 120, 132, 255))      # battlements
d.polygon([(60, 16), (86, 16), (86, 60), (70, 40)], fill=(0, 0, 0, 0))   # broken corner
for y in range(48, 136, 12):
    d.line((6, y, 86, y), fill=(92, 86, 98, 255))
d.rectangle((36, 96, 56, 136), fill=(40, 34, 40, 255))
d.rectangle((40, 56, 50, 72), fill=(40, 34, 40, 255))
d.ellipse((12, 100, 26, 110), fill=(78, 104, 62, 255))
save(finish(dither_noise(img, 6, 24)), "ruin_tower")

# Ship moored at the pier
img = Image.new("RGBA", (380, 240), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.polygon([(20, 170), (360, 170), (330, 232), (50, 232)], fill=(110, 70, 40, 255))
d.rectangle((20, 160, 360, 172), fill=(146, 100, 60, 255))
for x in range(60, 330, 40):
    d.ellipse((x, 186, x + 12, 198), fill=(50, 34, 24, 255))         # portholes
for mx in (120, 250):
    d.rectangle((mx, 20, mx + 8, 166), fill=(96, 66, 40, 255))
    d.polygon([(mx - 60, 40), (mx + 68, 40), (mx + 58, 130), (mx - 50, 130)], fill=(236, 228, 206, 255))
    d.line((mx - 55, 85, mx + 63, 85), fill=(206, 196, 170, 255), width=2)
d.polygon([(254, 14), (290, 22), (254, 30)], fill=(190, 52, 44, 255))   # flag
save(finish(dither_noise(img, 4, 25)), "ship")

# Scarecrow
img = Image.new("RGBA", (40, 64), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((18, 16, 22, 62), fill=(110, 78, 46, 255))
d.rectangle((4, 24, 36, 28), fill=(110, 78, 46, 255))
d.rectangle((10, 22, 30, 44), fill=(110, 60, 50, 255))
d.ellipse((12, 6, 28, 22), fill=(222, 196, 120, 255))
d.polygon([(8, 10), (20, 0), (32, 10)], fill=(90, 70, 46, 255))
d.point((17, 13), fill=(40, 30, 20, 255)); d.point((23, 13), fill=(40, 30, 20, 255))
save(finish(img), "scarecrow")
print("island objects ok")

# ======== Around-the-house props ========
from PIL import ImageFilter

# Low hedge
img = blob_canopy(60, 30, [(12, 18, 10), (26, 15, 11), (40, 17, 11), (50, 19, 9)], (30, 72, 34, 255),
                  (50, 110, 48, 255), (88, 150, 70, 255), 30)
save(finish(img), "hedge")

# Flower bed: soil border with flowers
img = Image.new("RGBA", (52, 22), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((1, 6, 50, 21), 4, fill=(86, 62, 42, 255))
d.rounded_rectangle((3, 8, 48, 19), 3, fill=(70, 50, 34, 255))
r = np.random.default_rng(31)
for i in range(11):
    x, y = 6 + i * 4 + int(r.integers(-1, 2)), int(r.integers(7, 15))
    d.line((x, y, x, y + 5), fill=(52, 104, 46, 255))
    c = [(214, 70, 76, 255), (238, 200, 84, 255), (236, 236, 228, 255), (176, 110, 200, 255)][i % 4]
    d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=c)
save(finish(img), "flowerbed")

# Flower pot
img = Image.new("RGBA", (18, 24), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.polygon([(3, 12), (15, 12), (13, 23), (5, 23)], fill=(168, 92, 60, 255))
d.rectangle((2, 11, 16, 13), fill=(190, 110, 74, 255))
d.ellipse((2, 1, 16, 13), fill=(54, 110, 50, 255))
for (x, y, c) in ((6, 4, (220, 80, 90)), (11, 6, (240, 210, 90)), (8, 8, (220, 80, 90))):
    d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=c + (255,))
save(finish(img), "flowerpot")

# Picket fence pieces (horizontal 32 units wide, vertical 32 units tall)
def picket_h():
    img = Image.new("RGBA", (64, 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 12, 63, 15), fill=(150, 112, 70, 255))
    d.rectangle((0, 21, 63, 24), fill=(150, 112, 70, 255))
    for x in range(2, 64, 10):
        d.polygon([(x, 28), (x, 6), (x + 3, 2), (x + 6, 6), (x + 6, 28)], fill=(186, 150, 102, 255))
        d.line((x, 7, x, 27), fill=(214, 182, 134, 255))
    return finish(img, (60, 42, 26, 255))
save(picket_h(), "fence_h")
img = Image.new("RGBA", (14, 72), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((5, 0, 9, 70), fill=(150, 112, 70, 255))
for y in range(4, 70, 12):
    d.polygon([(2, y), (7, y - 4), (12, y), (12, y + 6), (2, y + 6)], fill=(186, 150, 102, 255))
save(finish(img, (60, 42, 26, 255)), "fence_v")

# Woodpile
img = Image.new("RGBA", (48, 30), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
for row, y in enumerate((20, 13, 6)):
    for i in range(4 - row):
        x = 4 + row * 5 + i * 10
        d.ellipse((x, y, x + 10, y + 9), fill=(122, 84, 50, 255))
        d.ellipse((x + 2, y + 2, x + 8, y + 7), fill=(196, 160, 110, 255))
        d.point((x + 5, y + 4), fill=(150, 110, 70, 255))
save(finish(img), "woodpile")

# Hay bale
img = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((2, 6, 37, 28), 5, fill=(204, 168, 84, 255))
d.rounded_rectangle((2, 6, 37, 12), 4, fill=(226, 196, 112, 255))
for x in range(5, 37, 4):
    d.line((x, 12, x + 1, 27), fill=(178, 140, 64, 255))
d.line((12, 6, 12, 28), fill=(120, 84, 46, 255), width=2); d.line((27, 6, 27, 28), fill=(120, 84, 46, 255), width=2)
save(finish(dither_noise(img, 5, 32)), "haybale")

# Bench and outdoor table
img = Image.new("RGBA", (48, 24), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((2, 6, 45, 11), fill=(140, 98, 60, 255)); d.rectangle((2, 6, 45, 7), fill=(176, 130, 84, 255))
d.rectangle((5, 11, 8, 22), fill=(96, 66, 40, 255)); d.rectangle((39, 11, 42, 22), fill=(96, 66, 40, 255))
save(finish(img), "bench")
img = Image.new("RGBA", (52, 40), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((2, 6, 49, 20), fill=(140, 98, 60, 255)); d.rectangle((2, 6, 49, 8), fill=(176, 130, 84, 255))
d.rectangle((6, 20, 9, 38), fill=(96, 66, 40, 255)); d.rectangle((42, 20, 45, 38), fill=(96, 66, 40, 255))
d.rectangle((14, 2, 20, 9), fill=(214, 170, 76, 255)); d.rectangle((32, 3, 37, 9), fill=(214, 170, 76, 255))
save(finish(img), "table")

# Hand cart
img = Image.new("RGBA", (72, 46), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rectangle((6, 8, 54, 28), fill=(132, 92, 56, 255))
d.rectangle((6, 8, 54, 11), fill=(164, 120, 76, 255))
for x in range(14, 54, 10):
    d.line((x, 11, x, 28), fill=(104, 70, 42, 255))
d.line((54, 20, 70, 14), fill=(104, 70, 42, 255), width=3)
d.ellipse((14, 22, 36, 44), fill=(80, 56, 36, 255)); d.ellipse((19, 27, 31, 39), fill=(132, 92, 56, 255))
d.ellipse((23, 31, 27, 35), fill=(60, 44, 30, 255))
for (x, c) in ((12, (176, 56, 44)), (24, (222, 168, 60)), (36, (104, 150, 60))):
    d.ellipse((x, 2, x + 12, 12), fill=c + (255,))
save(finish(dither_noise(img, 4, 33)), "cart")

# Soft shadows cast down-right of each building (drawn flat, under the building).
# Footprints in world units; images are 2px per unit. The shadow's foot sits 6 units
# below the building's foot.
FOOT = {"tavern": (380, 240), "homestead": (260, 180), "blacksmith": (220, 180), "market": (160, 80),
        "house_a": (112, 88), "house_b": (112, 88), "house_c": (112, 88)}
D = 28
for name, (fw, fh) in FOOT.items():
    W, H = fw * 2, fh * 2
    img = Image.new("L", (W + 2 * D, H + 12 + D), 0)
    d = ImageDraw.Draw(img)
    top = img.height - 12 - H
    d.rectangle((D + 18, top + 16, D + W + 18, img.height - 1), fill=95)      # cast to the bottom-right
    d.rectangle((D - 4, img.height - 18, D + W + 6, img.height - 6), fill=130)   # contact shadow at the base
    img = img.filter(ImageFilter.GaussianBlur(6))
    out = Image.new("RGBA", img.size, (10, 14, 8, 0))
    out.putalpha(img)
    out.save(f"{OUT}/shadow_{name}.png")
print("props ok")
