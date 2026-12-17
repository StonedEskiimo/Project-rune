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

    def save(self, name):
        rgba = np.dstack([np.clip(self.rgb, 0, 255), self.a * 255.0]).astype(np.uint8)
        im = Image.fromarray(rgba, "RGBA")
        alpha = np.array(im.split()[3].resize((self.w, self.h), Image.BOX)).astype(float)
        pre = np.array(im).astype(float)
        pre[..., :3] *= pre[..., 3:] / 255.0
        small = np.array(Image.fromarray(pre.astype(np.uint8)).resize((self.w, self.h), Image.BOX)).astype(float)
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


rng = np.random.default_rng(3)

# --- Farm --------------------------------------------------------------
a = Art(44, 24)                                   # a short row of cabbages
for i, x in enumerate((6, 21, 36)):
    a.put(E(x - 7, 9, x + 7, 22), (70, 124, 60), tex=6, seed=i)
    a.put(E(x - 4.5, 10, x + 4.5, 19), (140, 196, 110), shade=0.25, tex=5, seed=i + 9)
    a.put(L([(x, 12), (x, 17)], 0.6), (90, 140, 70))
a.save("crop_cabbage")

a = Art(44, 22)                                   # carrot tops
for i, x in enumerate(range(5, 42, 7)):
    for dx in (-2.5, 0, 2.5):
        a.put(P((x, 19), (x + dx * 1.6 - 1, 6 + abs(dx)), (x + dx * 1.6 + 1, 6 + abs(dx))), (76, 150, 60), shade=0.2)
    a.put(E(x - 2, 17, x + 2, 21), (230, 130, 50), shade=0.2)
a.save("crop_carrot")

a = Art(26, 20)                                   # pumpkin
a.put(E(1, 5, 25, 19), (226, 128, 40), tex=5, seed=4)
for x in (8, 13, 18):
    a.put(L([(x, 6), (x, 18)], 0.5), (190, 96, 30))
a.put(R(12, 1, 14, 6), (100, 80, 40))
a.put(E(14, 1, 21, 5), (90, 150, 60))
a.save("pumpkin")

a = Art(26, 36)                                   # wheat sheaf (stook)
a.put(P((13, 2), (24, 34), (2, 34)), (214, 178, 92), tex=8, seed=5)
for x in range(4, 24, 3):
    a.put(L([(13, 4), (x, 34)], 0.5), (176, 140, 64))
a.put(R(6, 20, 20, 23), (160, 120, 56))
a.save("wheat_sheaf")

# --- Forest ------------------------------------------------------------
a = Art(72, 28)                                   # fallen log
a.put(R(8, 8, 64, 24), (110, 76, 46), vshade=0.35, tex=8, seed=6)
for x in range(12, 62, 9):
    a.put(L([(x, 9), (x + 4, 23)], 0.5), (86, 58, 34))
a.put(E(60, 7, 70, 25), (176, 140, 96), shade=0.15)
a.put(E(62.5, 10.5, 67.5, 21.5), (150, 116, 76), shade=0.1)
a.put(E(4, 7, 14, 25), (96, 64, 38))
a.put(E(20, 4, 32, 10), (80, 140, 60), tex=6, seed=7)                # moss
a.put(E(40, 5, 48, 10), (80, 140, 60), tex=6, seed=8)
a.save("log")

a = Art(30, 24)                                   # tree stump
a.put(R(6, 8, 24, 22), (114, 80, 50), tex=6, seed=9)
a.put(E(5, 4, 25, 12), (190, 156, 108), shade=0.15)
a.put(E(10, 6, 20, 10), (166, 130, 86), shade=0.1)
a.put(P((2, 22), (8, 17), (10, 22)), (100, 70, 44))
a.put(P((28, 22), (22, 17), (20, 22)), (100, 70, 44))
a.save("stump")

a = Art(28, 18)                                   # red-capped mushrooms
for x, y, r in ((7, 10, 5), (17, 12, 4), (23, 8, 3)):
    a.put(R(x - 1, y, x + 1, y + 5), (236, 226, 206))
    a.put(E(x - r, y - r * 0.8, x + r, y + r * 0.4), (200, 50, 44), shade=0.25)
    a.put(E(x - 1, y - r * 0.5, x + 0.5, y - r * 0.2), (250, 240, 230))
a.save("mushrooms")

# --- Harbor ------------------------------------------------------------
a = Art(92, 42)                                   # rowboat pulled up on the sand
a.put(P((4, 20), (16, 8), (76, 8), (90, 18), (78, 34), (14, 34)), (120, 80, 48), tex=6, seed=10)
a.put(P((10, 20), (18, 12), (74, 12), (84, 18), (74, 28), (16, 28)), (78, 50, 30), shade=0.15)
for x in (32, 56):
    a.put(R(x, 11, x + 4, 29), (138, 96, 58))
a.put(L([(14, 31), (80, 31)], 1.0), (240, 236, 226))
a.put(L([(40, 20), (88, 4)], 1.2), (170, 136, 90))                 # oar
a.save("rowboat")

a = Art(64, 52)                                   # fishing net drying on a rack
for x in (6, 56):
    a.put(R(x, 6, x + 4, 50), (116, 84, 54))
a.put(R(4, 6, 62, 9), (136, 100, 64))
net = a.put(P((9, 9), (57, 9), (54, 38), (12, 40)), (150, 156, 140), shade=0.2)
for k in range(0, 50, 5):
    a.put(L([(10 + k, 9), (14 + k * 0.8, 40)], 0.4), (90, 96, 84))
for k in range(12, 40, 5):
    a.put(L([(10, k), (56, k - 1)], 0.4), (90, 96, 84))
for x in (18, 30, 44):
    a.put(E(x - 2, 38, x + 2, 42), (220, 120, 60))                  # floats
a.save("net_rack")

a = Art(46, 46)                                   # stack of crates
for x0, y0 in ((2, 22), (24, 22), (12, 2)):
    a.put(R(x0, y0, x0 + 20, y0 + 20), (164, 122, 76), tex=5, seed=int(x0 + y0))
    a.put(R(x0, y0, x0 + 20, y0 + 2), (188, 146, 96))
    a.put(L([(x0 + 1, y0 + 1), (x0 + 19, y0 + 19)], 0.8), (118, 84, 50))
    a.put(R(x0 + 18, y0, x0 + 20, y0 + 20), (120, 86, 52))
a.save("crate_stack")

# --- Ruins -------------------------------------------------------------
a = Art(44, 76)                                   # broken statue on a plinth
a.put(R(6, 58, 38, 74), (128, 124, 120), tex=6, seed=11)
a.put(R(4, 54, 40, 60), (150, 146, 142))
a.put(P((14, 54), (30, 54), (28, 26), (16, 26)), (150, 148, 144), tex=6, seed=12)       # robed body
a.put(P((16, 26), (28, 26), (31, 18), (13, 18)), (142, 140, 136))                         # shoulders, head gone
a.put(P((28, 30), (34, 22), (36, 24), (31, 34)), (136, 134, 130))                         # raised arm stump
a.put(L([(18, 30), (24, 50)], 0.6), (110, 108, 104))                                     # crack
a.put(E(26, 66, 40, 74), (90, 140, 70), tex=6, seed=13)                                   # moss
a.save("statue")

print("props ok")
