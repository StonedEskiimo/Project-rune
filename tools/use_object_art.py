"""Turn a big object picture on a white background into game art.

It removes the white, shrinks it to the size of the object it replaces
(same height), reduces the colours a little, adds the dark outline the
other art uses, and gently matches its colours to the old picture.

Usage:
  python tools/use_object_art.py barrel=barrel.png crate=crate.png rock=rock.png \
         tree=tree.png [--match 0.4]
Add @height to pick a size: flowers=flowers.png@30
Each name is a file in art/objects/ (barrel -> art/objects/barrel.png).
The old file is kept as tools/old_art/<name>.png the first time. The new picture
is drawn on the same canvas as the old one (same foot point, old shadow kept).
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUTLINE = (40, 28, 22, 255)


def cut_white(path):
    im = Image.open(path).convert("RGBA")
    src = np.array(im).astype(int)
    if (src[..., 3] < 10).mean() > 0.05:          # already transparent
        a = src.astype(np.uint8)
        bg = a[..., 3] < 10
    else:
        rgb = src[..., :3]
        mn = rgb.min(-1)
        sat = rgb.max(-1) - mn
        wh = (mn > 222) & (sat < 22)
        lab, n = ndi.label(wh)
        sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
        big = np.zeros(n + 1, bool)
        big[1:] = sizes > 200
        bg = big[lab]
        a = np.dstack([rgb.astype(np.uint8), np.where(bg, 0, 255).astype(np.uint8)])
    ys, xs = np.nonzero(~bg)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def shrink(a, height, colors=32):
    im = Image.fromarray(a, "RGBA")
    s = height / im.height
    w = max(1, round(im.width * s))
    p = np.array(im).astype(float)
    p[..., :3] *= p[..., 3:] / 255
    sm = np.array(Image.fromarray(p.astype(np.uint8)).resize((w, height), Image.LANCZOS)).astype(float)
    al = sm[..., 3:].clip(1e-3, 255)
    sm[..., :3] = (sm[..., :3] / (al / 255)).clip(0, 255)
    solid = sm[..., 3] > 120
    rgb = np.array(Image.fromarray(sm[..., :3].astype(np.uint8))
                   .quantize(colors, method=Image.MEDIANCUT).convert("RGB"))
    out = np.zeros((height + 2, w + 2, 4), np.uint8)
    out[1:-1, 1:-1, :3] = rgb
    out[1:-1, 1:-1, 3] = np.where(solid, 255, 0)
    m = out[..., 3] > 0
    out[ndi.binary_dilation(m) & ~m] = OUTLINE
    return out


def tone_match(new, old, amount):
    nm, om = new[..., 3] > 0, old[..., 3] > 0
    out = new.copy().astype(float)
    for c in range(3):
        n, o = out[..., c][nm], old[..., c][om].astype(float)
        matched = (n - n.mean()) * (0.6 + 0.4 * o.std() / (n.std() + 1e-6)) + o.mean()
        out[..., c][nm] = n * (1 - amount) + matched * amount
    return np.clip(out, 0, 255).astype(np.uint8)


def main(args):
    amount = 0.4
    if "--match" in args:
        amount = float(args[args.index("--match") + 1])
    colors = 32
    if "--colors" in args:                   # more colours keeps small details (like a purple potion) in pixel art
        colors = int(args[args.index("--colors") + 1])
    for a in args:
        if "=" not in a:
            continue
        name, path = a.split("=", 1)
        want_h = None
        if "@" in path:                      # name=file.png@30 sets the height in pixels
            path, want_h = path.rsplit("@", 1)
            want_h = int(want_h)
        dest = f"art/objects/{name}.png"
        backup = f"tools/old_art/{name}.png"
        if not os.path.exists(backup):
            os.makedirs("tools/old_art", exist_ok=True)
            Image.open(dest).save(backup)
        old = np.array(Image.open(backup).convert("RGBA"))
        ys = np.nonzero(old[..., 3].any(1))[0]
        h = (want_h or int(ys.max() - ys.min() + 1)) - 2
        new = shrink(cut_white(path), h, colors)
        new = tone_match(new, old, amount)
        # same canvas as the old picture: keep its soft shadow, line up the feet
        solid = old[..., 3] == 255
        sy, sx = np.nonzero(solid)
        bottom, centre = int(sy.max()), int(round((sx.min() + sx.max()) / 2))
        canvas = old.copy()
        canvas[solid] = 0
        H, W = canvas.shape[:2]
        x0 = centre - new.shape[1] // 2
        y0 = bottom + 1 - new.shape[0]
        pad_l, pad_r = max(0, -x0), max(0, x0 + new.shape[1] - W)
        pad_t = max(0, -y0)
        if pad_l or pad_r or pad_t:          # new picture is wider: grow evenly so the centre stays put
            p = max(pad_l, pad_r)
            canvas = np.pad(canvas, ((pad_t, 0), (p, p), (0, 0)))
            x0 += p
            y0 += pad_t
        img = Image.fromarray(canvas, "RGBA")
        img.alpha_composite(Image.fromarray(new, "RGBA"), (x0, y0))
        img.save(dest)
        print(name, "->", img.size)


if __name__ == "__main__":
    main(sys.argv[1:])
