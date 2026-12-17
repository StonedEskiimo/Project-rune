"""More outdoor scenery: crops, forest bits, harbor gear, a broken statue.
Drawn at 4x with simple shapes, light from the top-left, then shrunk, colour-reduced
and outlined like the other objects. Art density matches the rest: 1 art pixel =
1 world unit once the game shows outdoor art at 2x."""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = "/home/claude/project-rune/art/objects"
S = 4


class Art:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rgb = np.zeros((h * S, w * S, 3), float)
        self.a = np.zeros((h * S, w * S), bool)

    def _mask(self, fn):
        im = Image.new("L", (self.w * S, self.h * S), 0)
        fn(ImageDraw.Draw(im))
        return np.array(im) > 127

    def put(self, fn, color, shade=0.3, vshade=0.15, tex=0.0, seed=0):
        m = self._mask(fn)
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            return m
        yy, xx = np.mgrid[0:self.h * S, 0:self.w * S]
        gx = (xx - xs.min()) / max(1, xs.max() - xs.min())
        gy = (yy - ys.min()) / max(1, ys.max() - ys.min())
        col = np.array(color, float)[None, None] * (1.12 - shade * gx - vshade * gy)[..., None]
        if tex:
            n = np.random.default_rng(seed).normal(0, 1, (self.h + 1, self.w + 1))
            n = np.kron(n, np.ones((S, S)))[:self.h * S, :self.w * S]
            col += (n * tex)[..., None]
        self.rgb[m] = col[m]
        self.a |= m
        return m

    def save(self, name, scale=1.0):
        """scale > 1 makes the finished piece bigger (same design, more pixels)."""
        if scale != 1.0:
            self.w, self.h = int(self.w * scale), int(self.h * scale)
        rgba = np.dstack([np.clip(self.rgb, 0, 255), self.a * 255.0]).astype(np.uint8)
        im = Image.fromarray(rgba, "RGBA")
        alpha = np.array(im.split()[3].resize((self.w, self.h), Image.LANCZOS)).astype(float).clip(0, 255)
        pre = np.array(im).astype(float)
        pre[..., :3] *= pre[..., 3:] / 255.0
        small = np.array(Image.fromarray(pre.astype(np.uint8)).resize((self.w, self.h), Image.LANCZOS)).astype(float)
        small[..., :3] /= np.maximum(alpha[..., None] / 255.0, 1e-3)
        a = alpha > 110
        rgb = Image.fromarray(np.clip(small[..., :3], 0, 255).astype(np.uint8)).quantize(
            colors=32, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
        out = np.dstack([np.array(rgb), a * 255]).astype(np.uint8)
        grow = ndi.binary_dilation(a)
        out[grow & ~a] = (34, 28, 22, 255)
        Image.fromarray(out, "RGBA").save(f"{OUT}/{name}.png")


def E(x0, y0, x1, y1):
    return lambda d: d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=255)


def R(x0, y0, x1, y1):
    return lambda d: d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=255)


def P(*pts):
    return lambda d: d.polygon([(x * S, y * S) for x, y in pts], fill=255)


def L(pts, w):
    return lambda d: d.line([(x * S, y * S) for x, y in pts], fill=255, width=int(w * S))


