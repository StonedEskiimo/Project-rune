"""Remove the round lump between a monster's ears in front/back views.

Usage: python tools/remove_tuft.py art/monsters/wolf.png ROWS DEPTH [SHEET_ROWS]
  ROWS  = sheet rows to fix, e.g. 0,2,3 (6 frames each)
  DEPTH = how many pixels below the ear tips the new head top sits
Everything between the ears above that line is cleared and the new edge gets
the dark outline.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = np.array([20, 16, 14, 255], np.uint8)


def fix(f, depth):
    m = f[..., 3] > 0
    ys = np.nonzero(m.any(1))[0]
    top = ys.min()
    band = m[top:top + 14]
    xs = np.nonzero(band.any(0))[0]
    x0, x1 = xs.min(), xs.max()
    w = x1 - x0 + 1
    edge = max(2, int(w * 0.28))
    # ear tips: highest solid pixel near the left and right sides of the head
    def tip(c0, c1):
        r = np.nonzero(m[:, c0:c1].any(1))[0]
        return r.min()
    ear = max(tip(x0, x0 + edge), tip(x1 - edge + 1, x1 + 1))
    cut = ear + depth
    c0, c1 = x0 + edge, x1 - edge + 1
    clear = np.zeros_like(m)
    clear[:cut, c0:c1] = True
    clear &= m
    # only clear the lump: pixels connected to the top area, not the ears
    f = f.copy()
    f[clear] = 0
    m2 = f[..., 3] > 0
    newedge = m2 & ndi.binary_dilation(clear) 
    f[newedge] = OUT
    return f


def main(path, rows, depth, nrows):
    s = np.array(Image.open(path).convert("RGBA"))
    fh = s.shape[0] // nrows
    fw = s.shape[1] // 6
    for r in rows:
        for c in range(6):
            sl = (slice(r * fh, (r + 1) * fh), slice(c * fw, (c + 1) * fw))
            s[sl] = fix(s[sl], depth)
    Image.fromarray(s).save(path)


if __name__ == "__main__":
    main(sys.argv[1], [int(x) for x in sys.argv[2].split(",")], int(sys.argv[3]),
         int(sys.argv[4]) if len(sys.argv) > 4 else 5)
