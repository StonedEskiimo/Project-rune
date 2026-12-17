"""Marina's shell stall for the harbor: sea-blue awning, baskets of shells, a shell sign."""
import sys
import numpy as np
from PIL import Image, ImageDraw
from squash import squash

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
W, H = 320, 160
im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
rng = np.random.default_rng(7)

# posts
for x in (10, 300):
    d.rectangle([x, 50, x + 10, 158], fill=(118, 96, 70))
    d.rectangle([x, 50, x + 3, 158], fill=(146, 122, 92))
# driftwood counter with planks
d.rectangle([0, 98, W, 152], fill=(150, 126, 96))
for y in range(98, 152, 10):
    d.line([(0, y), (W, y)], fill=(112, 92, 68), width=2)
    for x in range(int(rng.integers(0, 40)), W, 64):
        d.line([(x, y), (x, y + 10)], fill=(122, 100, 74), width=1)
d.rectangle([0, 148, W, 152], fill=(96, 78, 58))
d.rectangle([14, 94, 306, 102], fill=(182, 156, 120))
# baskets of shells
SHELLS = [((246, 232, 214), (214, 190, 166)), ((246, 196, 178), (214, 150, 132)),
          ((255, 214, 220), (226, 160, 170)), ((236, 230, 220), (190, 180, 168))]
for i in range(6):
    x = 22 + i * 47
    d.ellipse([x, 78, x + 36, 102], fill=(140, 104, 64))
    d.ellipse([x + 3, 80, x + 33, 90], fill=(98, 70, 42))
    for j in range(7):
        c, s = SHELLS[(i + j) % 4]
        sx, sy = x + 4 + j * 4 + int(rng.integers(-1, 2)), 72 + (j % 3) * 3
        if (i + j) % 3 == 0:          # spiral shell
            d.ellipse([sx, sy, sx + 9, sy + 9], fill=c, outline=s)
            d.arc([sx + 2, sy + 2, sx + 7, sy + 7], 0, 270, fill=s)
        else:                         # cockle fan
            d.pieslice([sx - 1, sy, sx + 10, sy + 12], 180, 360, fill=c, outline=s)
            for k in range(3):
                d.line([(sx + 4.5, sy + 6), (sx + 1 + k * 3.5, sy + 1)], fill=s)
    if i == 2:                        # a pearl on a little dish
        d.ellipse([x + 12, 66, x + 24, 72], fill=(120, 140, 170))
        d.ellipse([x + 15, 62, x + 21, 68], fill=(250, 250, 255), outline=(200, 205, 220))
# striped awning (blue and white) with scalloped edge
for i in range(10):
    c = (52, 112, 170) if i % 2 == 0 else (236, 240, 244)
    d.rectangle([i * 32, 0, i * 32 + 32, 56], fill=c)
    d.pieslice([i * 32, 44, i * 32 + 32, 70], 0, 180, fill=c)
arr = np.array(im).astype(float)
yy = np.arange(H)[:, None]
shade = (0.8 + 0.28 * (1 - np.clip(yy / 60, 0, 1)))
mask = (np.arange(H)[:, None] < 70) & (arr[..., 3] > 0)
arr[..., :3] = np.where(mask[..., None], arr[..., :3] * shade[..., None], arr[..., :3])
im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 5], fill=(30, 72, 120))
# hanging shell sign
d.rectangle([132, 56, 188, 60], fill=(70, 56, 40))
d.rectangle([136, 60, 184, 90], fill=(226, 214, 186), outline=(120, 96, 66), width=2)
d.pieslice([148, 64, 172, 90], 180, 360, fill=(244, 170, 160), outline=(190, 110, 104))
for k in range(5):
    d.line([(160, 77), (150 + k * 5, 67)], fill=(190, 110, 104))
squash(im).save(f"{OUT}/shell_stall.png")
print("stall ok", squash(im).size)
