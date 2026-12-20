"""Make the in-game character sheets from the full-size ones.

The full-size sheets (56x80 frames) live in tools/char_src/. The game uses them
at 0.6x, which blurred them. This shrinks every frame to 34x48 ahead of time,
cleanly, gives it the same dark outline as the buildings and props, and writes
it to art/ so the game can draw it crisp, pixel for pixel.

Usage:  python tools/shrink_sheets.py            (all sheets)
        python tools/shrink_sheets.py wanderer   (one sheet)
After cutting a new sheet with cut_sheets.py or build_doctor.py, copy it into
tools/char_src/ (same file name) and run this.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC = "tools/char_src"
FW, FH = 56, 80          # full-size frame
OW, OH = 34, 48          # in-game frame
OUTLINE = (34, 24, 20, 255)
DEST = {"plague_doctor.png": "art/plague_doctor.png"}   # everything else goes to art/characters/


def shrink_frame(fr):
    p = np.array(fr).astype(float)
    p[..., :3] *= p[..., 3:] / 255
    sm = np.array(Image.fromarray(p.astype(np.uint8)).resize((OW, OH), Image.LANCZOS)).astype(float)
    al = sm[..., 3:].clip(1e-3, 255)
    sm[..., :3] = (sm[..., :3] / (al / 255)).clip(0, 255)
    solid = sm[..., 3] > 100
    # a touch more contrast so small details read at this size
    rgb = sm[..., :3]
    mean = rgb[solid].mean(0) if solid.any() else 128
    rgb = (rgb - mean) * 1.12 + mean
    out = np.zeros((OH, OW, 4), np.uint8)
    out[..., :3] = rgb.clip(0, 255).astype(np.uint8)
    out[..., 3] = np.where(solid, 255, 0)
    ring = ndi.binary_dilation(solid) & ~solid
    ring[-1, :] = False                      # no outline line under the feet edge of the frame
    out[ring] = OUTLINE
    return Image.fromarray(out, "RGBA")


def shrink_sheet(name):
    src = Image.open(os.path.join(SRC, name)).convert("RGBA")
    cols, rows = src.width // FW, src.height // FH
    out = Image.new("RGBA", (cols * OW, rows * OH))
    for r in range(rows):
        for c in range(cols):
            fr = src.crop((c * FW, r * FH, (c + 1) * FW, (r + 1) * FH))
            out.paste(shrink_frame(fr), (c * OW, r * OH))
    dest = DEST.get(name, os.path.join("art/characters", name))
    out.save(dest)
    print(name, "->", dest, out.size)


if __name__ == "__main__":
    names = [n + ".png" for n in sys.argv[1:]] or sorted(f for f in os.listdir(SRC) if f.endswith(".png"))
    for n in names:
        shrink_sheet(n)
