"""Build a game character sheet from an AI sheet of 8 rows x 4 walk frames
on a WHITE background (no transparency).

Source rows (AI order): down, down-right, right, up-right, up, up-left, left, down-left
Game rows:              down, down-left, left, up-left, up, up-right, right, down-right

Usage:  python tools/build_doctor.py source.png art/plague_doctor.png
        python tools/build_doctor.py source.png art/plague_doctor_hd.png --hd
--hd makes a double-size sheet (68x96 frames) straight from the picture; the game
draws it at half size, so the character is the same size but keeps more detail.
Mark the skin with "hd": true in skins.gd.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OW, OH, FIG = 56, 80, 77
SRC_FOR_GAME_ROW = [0, 7, 6, 5, 4, 3, 2, 1]


def cut(path):
    src = np.array(Image.open(path).convert("RGB")).astype(int)
    mn = src.min(-1)
    sat = src.max(-1) - mn
    whiteish = (mn > 225) & (sat < 18)
    lab, n = ndi.label(whiteish)
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    big = np.zeros(n + 1, bool)
    big[1:] = sizes > 40                     # tiny light specks inside the figure stay
    bg = big[lab]
    rgba = np.dstack([src.astype(np.uint8), np.where(bg, 0, 255).astype(np.uint8)])

    m = ndi.binary_dilation(~bg, iterations=2)
    l2, n2 = ndi.label(m)
    objs = ndi.find_objects(l2)
    s2 = ndi.sum(np.ones_like(l2), l2, range(1, n2 + 1))
    blobs = [(objs[k], k + 1) for k in np.argsort(s2)[::-1][:32]]
    blobs.sort(key=lambda t: (t[0][0].start + t[0][0].stop) / 2)
    rows = [sorted(blobs[i * 4:(i + 1) * 4], key=lambda t: t[0][1].start) for i in range(8)]
    figs = []
    for r in range(8):
        row = []
        for sl, k in rows[r]:
            p = rgba[sl].copy()
            p[l2[sl] != k, 3] = 0
            ys, xs = np.nonzero(p[..., 3] > 0)
            row.append(p[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
        figs.append(row)
    return figs


def frame(a, scale):
    im = Image.fromarray(a, "RGBA")
    w, h = max(1, round(im.width * scale)), max(1, round(im.height * scale))
    p = np.array(im).astype(float)
    p[..., :3] *= p[..., 3:] / 255
    sm = np.array(Image.fromarray(p.astype(np.uint8)).resize((w, h), Image.LANCZOS)).astype(float)
    al = sm[..., 3:].clip(1e-3, 255)
    sm[..., :3] = (sm[..., :3] / (al / 255)).clip(0, 255)
    solid = sm[..., 3] > 110
    sm[..., 3] = np.where(solid, 255, 0)
    out = sm.astype(np.uint8)
    # light grey left over from the white background -> dark outline
    ring = solid & ~ndi.binary_erosion(solid)
    rgb = out[..., :3].astype(int)
    out[ring & (rgb.sum(-1) > 330) & ((rgb.max(-1) - rgb.min(-1)) < 28)] = (28, 22, 20, 255)
    im = Image.fromarray(out, "RGBA")
    f = Image.new("RGBA", (OW, OH))
    head = np.array(im)[:max(4, h // 4), :, 3] > 0
    hx = int(np.nonzero(head.any(0))[0].mean())
    f.alpha_composite(im, (int(OW / 2 - hx), OH - 1 - h))
    return f


def main(src, out):
    figs = cut(src)
    scale = FIG / max(f.shape[0] for row in figs for f in row)
    sheet = Image.new("RGBA", (4 * OW, 8 * OH))
    for gr, sr in enumerate(SRC_FOR_GAME_ROW):
        for c in range(4):
            sheet.alpha_composite(frame(figs[sr][c], scale), (c * OW, gr * OH))
    sheet.save(out)
    print("wrote", out)


if __name__ == "__main__":
    if "--hd" in sys.argv:
        OW, OH, FIG = 68, 96, 92
    main(sys.argv[1], sys.argv[2])
