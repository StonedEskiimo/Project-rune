"""Build a monster sprite sheet from AI pictures of 6 frames each (2 rows x 3
on a white background), one picture per animation row.

Every frame is scaled by the same amount, lined up by the top and middle of
the head (so the body stays still and only cloth, tail and arms move), given
the dark outline the other art uses, and packed into one sheet:
    art/monsters/<name>.png   (columns = frames, rows = animations)

Usage:
  python tools/build_monster.py wraith 60 down.png:0,1,2,3,4,5 left.png:0,1,3,3,1,0 \
         up.png:0,1,2,3,4,5 attack.png:0,1,2,3,4,5
  60 = height in world units of the first frame. After each picture, the frames
  to use (numbered 0-5, left to right, top row first), always 6 per row.
  Add --feet to line frames up by the bottom instead of the head (for creatures
  that squash and stretch on the ground, like the slime).
  After the frames, "*0.55" scales that picture (when it was drawn bigger than
  the others) and a trailing "f" flips it left-right, e.g. side.png:0,1,2,3,4,5*0.55f
  Add --pixel to shrink without blurring and keep the picture's own outline.
  Add --same-width when the pictures were drawn at different sizes: each row's
  first frame is scaled to the same width as the first row's.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
from use_object_art import shrink  # noqa: E402


def cut_six(path):
    src = np.array(Image.open(path).convert("RGB")).astype(int)
    mn = src.min(-1)
    sat = src.max(-1) - mn
    fg = ~((mn > 200) & (sat < 40))            # white and the faint glow around the figures
    lab, n = ndi.label(ndi.binary_dilation(fg, iterations=6))
    sizes = ndi.sum(fg, lab, range(1, n + 1))
    objs = ndi.find_objects(lab)
    keep = [objs[i] for i in np.argsort(sizes)[::-1][:6]]
    # one row of 6 or two rows of 3: split into rows only where there's a clear gap
    mids = sorted((s[0].start + s[0].stop) / 2 for s in keep)
    gaps = [(mids[i + 1] - mids[i], i) for i in range(len(mids) - 1)]
    big_gap = max(gaps)
    split = (mids[big_gap[1]] + mids[big_gap[1] + 1]) / 2 if big_gap[0] > src.shape[0] * 0.2 else 1e9
    keep.sort(key=lambda s: (0 if (s[0].start + s[0].stop) / 2 < split else 1, s[1].start))
    frames = []
    for b in keep:
        p = np.zeros(src[b].shape[:2] + (4,), np.uint8)
        p[..., :3] = src[b]
        p[..., 3] = np.where(ndi.binary_fill_holes(fg[b] & (lab[b] == lab[b][fg[b]].max())) | fg[b], 255, 0)
        frames.append(p)
    return frames


DARK_SHARE = 0.5


def shrink_pixel(a, height, colors=64):
    """Shrink pixel art without blurring: every new pixel takes the colour that
    covers most of its patch of the picture. Thin dark outlines win a patch once
    they cover a third of it, so the art keeps its own outline (none is added)."""
    h, w = a.shape[:2]
    k = height / h
    W = max(1, round(w * k))
    pal_img = Image.fromarray(a[..., :3]).quantize(colors, method=Image.MEDIANCUT)
    idx = np.array(pal_img)
    pal = np.array(pal_img.getpalette()[:colors * 3]).reshape(-1, 3)
    dark = pal.sum(1) < 150
    out = np.zeros((height + 2, W + 2, 4), np.uint8)
    ys = np.linspace(0, h, height + 1).round().astype(int)
    xs = np.linspace(0, w, W + 1).round().astype(int)
    for j in range(height):
        for i in range(W):
            cell = idx[ys[j]:ys[j + 1], xs[i]:xs[i + 1]]
            al = a[ys[j]:ys[j + 1], xs[i]:xs[i + 1], 3] > 0
            if al.mean() < 0.45:
                continue
            c = np.bincount(cell[al], minlength=len(pal))
            if c[dark].sum() >= al.sum() * DARK_SHARE:
                c = np.where(dark, c, 0)
            out[j + 1, i + 1, :3] = pal[c.argmax()]
            out[j + 1, i + 1, 3] = 255
    return out


def head_anchor(a):
    """Top of the figure and the middle of its head, in pixels."""
    solid = a[..., 3] > 0
    ys = np.nonzero(solid.any(1))[0]
    top = ys.min()
    band = solid[top:top + max(4, int((ys.max() - top) * 0.25))]
    xs = np.nonzero(band.any(0))[0]
    return top, (xs.min() + xs.max()) / 2


def feet_anchor(a):
    """Bottom of the figure (as a negative 'top') and its middle."""
    solid = a[..., 3] > 0
    ys = np.nonzero(solid.any(1))[0]
    xs = np.nonzero(solid[ys.max() - max(2, len(ys) // 5):ys.max() + 1].any(0))[0]
    return ys.max(), (xs.min() + xs.max()) / 2


def main(name, height, specs, feet=False, same_width=False, pixel=False):
    rows = []
    mults = []
    for spec in specs:
        path, picks = spec.rsplit(":", 1)
        flip = picks.endswith("f")
        picks = picks.rstrip("f")
        mult = 1.0
        if "*" in picks:
            picks, m = picks.split("*")
            mult = float(m)
        frames = cut_six(path)
        row = [frames[int(i)] for i in picks.split(",")]
        if flip:
            row = [a[:, ::-1].copy() for a in row]
        rows.append(row)
        mults.append(mult)
    first = rows[0][0]
    scale = height / (first.shape[0] * mults[0])
    small = []
    for row in rows:
        # pictures can be drawn at different sizes: match each row's first frame
        # to the first row's width so the creature stays the same size
        if same_width:
            # match the amount of creature (its area) rather than just the width,
            # so a rounder drawing doesn't come out bigger
            area0 = (first[..., 3] > 0).sum()
            area = (row[0][..., 3] > 0).sum()
            k = scale * (area0 / area) ** 0.5
        else:
            k = scale * mults[len(small)]
        out = []
        for a in row:
            n = max(1, round(a.shape[0] * k))
            s = shrink_pixel(a, n) if pixel else shrink(a, n, 96)
            out.append(s)
        small.append(out)
    # line every frame up by its head; work out a frame size that fits them all
    anchors = [[(feet_anchor if feet else head_anchor)(s) for s in row] for row in small]
    left = max(ax for row, ar in zip(small, anchors) for s, (t, ax) in zip(row, ar))
    right = max(s.shape[1] - ax for row, ar in zip(small, anchors) for s, (t, ax) in zip(row, ar))
    fw = int(np.ceil(max(left, right) * 2)) + 2
    if feet:
        above = max(t for row, ar in zip(small, anchors) for s, (t, ax) in zip(row, ar))
        fh = int(np.ceil(above)) + 3
    else:
        below = max(s.shape[0] - t for row, ar in zip(small, anchors) for s, (t, ax) in zip(row, ar))
        fh = int(np.ceil(below)) + 2
    sheet = Image.new("RGBA", (fw * 6, fh * len(small)))
    for r, (row, ar) in enumerate(zip(small, anchors)):
        for c, (s, (t, ax)) in enumerate(zip(row, ar)):
            y = r * fh + (fh - 2 - t) if feet else r * fh + 1 - t
            sheet.alpha_composite(Image.fromarray(s, "RGBA"), (int(c * fw + fw / 2 - ax), int(y)))
    os.makedirs("art/monsters", exist_ok=True)
    sheet.save(f"art/monsters/{name}.png")
    print(f"art/monsters/{name}.png  frame {fw}x{fh}, {len(small)} rows")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], float(args[1]), args[2:], feet="--feet" in sys.argv, same_width="--same-width" in sys.argv,
         pixel="--pixel" in sys.argv)
