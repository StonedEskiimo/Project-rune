# Builds the 8-direction plague doctor sheet from the AI-generated 8x4 sheet.
# Output: 4 cols x 8 rows (down, down-left, left, up-left, up, up-right, right, down-right), 56x80 frames.
import sys
import numpy as np
from PIL import Image

src = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float)
d = 765.0 - src.sum(axis=2)                     # distance from white
alpha = np.clip((d - 30.0) / 90.0, 0.0, 1.0)
a3 = np.maximum(alpha, 1e-3)[..., None]
color = np.clip((src - (1 - alpha[..., None]) * 255.0) / a3, 0, 255)   # remove the white fringe
img = Image.fromarray(np.dstack([color, alpha * 255]).astype(np.uint8), "RGBA")

ROWS = [(0, 139), (139, 273), (273, 398), (398, 521), (521, 640), (640, 756), (756, 877), (877, 1024)]
COLS = [(110, 300), (300, 505), (505, 710), (710, 920)]
CW, CH = 94, 134
OW, OH = 56, 80

def frame(r, c, mirror=False):
    x0, x1 = COLS[c]; y0, y1 = ROWS[r]
    m = alpha[y0:y1, x0:x1] > 0.5
    ys, xs = np.nonzero(m)
    top = ys.min()
    cx = x0 + int(round(xs[ys < top + 22].mean()))     # hat center: steady while walking
    fb = y0 + ys.max()
    box = (cx - CW // 2, fb + 3 - CH, cx + CW // 2, fb + 3)
    f = np.array(img.crop(box))
    for yy in range(f.shape[0]):                     # drop anything from neighboring rows
        if not (y0 <= box[1] + yy < y1):
            f[yy, :, 3] = 0
    for xx in range(f.shape[1]):                     # ...and neighboring columns
        if not (x0 <= box[0] + xx < x1):
            f[:, xx, 3] = 0
    out = Image.fromarray(f, "RGBA")
    if mirror:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    return out.resize((OW, OH), Image.LANCZOS)

# source rows: 0-3 front, 4 side (facing left), 5 back walking left, 6-7 back
plan = [(0, False), (1, False), (4, False), (5, False), (6, False), (5, True), (4, True), (2, False)]
sheet = Image.new("RGBA", (OW * 4, OH * 8), (0, 0, 0, 0))
for row, (sr, mirror) in enumerate(plan):
    for c in range(4):
        sheet.paste(frame(sr, c, mirror), (c * OW, row * OH))
sheet.save(sys.argv[2])
prev = Image.new("RGBA", sheet.size, (84, 148, 58, 255))
prev.alpha_composite(sheet)
prev.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save("/home/claude/tools/doctor8_preview.png")
print(sheet.size)
