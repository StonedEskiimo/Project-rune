"""Shopkeeper sprites for Project Rune, drawn to sit beside the plague doctor.

Each is drawn big (4x) with simple shapes, shaded with light from the top-left,
then shrunk to a 56x80 frame (same as the doctor), colour-reduced and outlined.
Two frames per keeper (a gentle idle breath), side by side: 112x80.
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
S = 4                     # draw scale
W, H = 56 * S, 80 * S


class Fig:
    def __init__(self):
        self.rgb = np.zeros((H, W, 3), float)
        self.a = np.zeros((H, W), bool)

    def mask(self, fn):
        im = Image.new("L", (W, H), 0)
        fn(ImageDraw.Draw(im))
        return np.array(im) > 127

    def part(self, fn, color, shade=0.28, vshade=0.10, clip=None, tex=0.0, seed=0):
        m = self.mask(fn)
        if clip is not None:
            m &= clip
        yy, xx = np.mgrid[0:H, 0:W]
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            return m
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        gx = (xx - x0) / max(1, x1 - x0)
        gy = (yy - y0) / max(1, y1 - y0)
        k = 1.12 - shade * gx - vshade * gy
        col = np.array(color, float)[None, None, :] * k[..., None]
        if tex:
            n = np.random.default_rng(seed).normal(0, 1, (H // 8 + 1, W // 8 + 1))
            n = np.kron(n, np.ones((8, 8)))[:H, :W]
            col += (n * tex)[..., None]
        self.rgb[m] = col[m]
        self.a |= m
        return m

    def line(self, pts, color, width):
        m = self.mask(lambda d: d.line(pts, fill=255, width=max(1, int(round(width * S))), joint="curve"))
        self.rgb[m] = color
        self.a |= m

    def dot(self, x, y, r, color):
        m = self.mask(lambda d: d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=255))
        self.rgb[m] = color
        self.a |= m

    def frame(self):
        """Shrink to 56x80, reduce colours, crisp alpha, dark outline."""
        rgba = np.dstack([np.clip(self.rgb, 0, 255), self.a * 255.0]).astype(np.uint8)
        im = Image.fromarray(rgba, "RGBA")
        a = np.array(im.split()[3].resize((56, 80), Image.BOX)) > 110
        pre = np.array(im).astype(float)
        pre[..., :3] *= pre[..., 3:] / 255.0
        small = np.array(Image.fromarray(pre.astype(np.uint8)).resize((56, 80), Image.BOX)).astype(float)
        alpha = np.array(im.split()[3].resize((56, 80), Image.BOX)).astype(float)
        small[..., :3] /= np.maximum(alpha[..., None] / 255.0, 1e-3)
        rgb = Image.fromarray(np.clip(small[..., :3], 0, 255).astype(np.uint8)).quantize(
            colors=28, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
        out = np.dstack([np.array(rgb), a * 255]).astype(np.uint8)
        grow = ndi.binary_dilation(a)
        out[grow & ~a] = (28, 22, 20, 255)
        return Image.fromarray(out, "RGBA")


def R(x0, y0, x1, y1):
    return lambda d: d.rectangle([x0 * S, y0 * S, x1 * S, y1 * S], fill=255)


def E(x0, y0, x1, y1):
    return lambda d: d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=255)


def P(*pts):
    return lambda d: d.polygon([(x * S, y * S) for x, y in pts], fill=255)


def RR(x0, y0, x1, y1, r):
    return lambda d: d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, fill=255)


SKIN_LIGHT = (236, 192, 160)
SKIN_TAN = (204, 150, 112)
SKIN_OLD = (226, 186, 160)


def face(f, cx, top, skin, eyes=(40, 30, 28), brows=None, cheeks=True, mouth=True, w=7.4, h=9.4):
    f.part(E(cx - w, top, cx + w, top + 2 * h), skin, shade=0.22, vshade=0.12)
    ey = top + h * 1.0
    for dx in (-3.1, 3.1):
        f.part(R(cx + dx - 1.2, ey - 1.2, cx + dx + 1.0, ey + 1.2), eyes, shade=0, vshade=0)
        f.dot(cx + dx - 0.5, ey - 0.6, 0.45, (250, 250, 250))
    if brows:
        for dx in (-3.1, 3.1):
            f.part(R(cx + dx - 2, ey - 3.6, cx + dx + 2, ey - 2.6), brows, shade=0, vshade=0)
    f.part(R(cx - 0.6, ey + 1.5, cx + 1.4, ey + 4.2), tuple(c * 0.86 for c in skin), shade=0, vshade=0)
    if cheeks:
        for dx in (-4.6, 4.6):
            f.dot(cx + dx, ey + 3.4, 1.3, tuple(min(255, c * 1.0) for c in (232, 150, 140)))
    if mouth:
        f.part(R(cx - 2, ey + 6, cx + 2, ey + 6.9), (150, 80, 70), shade=0, vshade=0)


def folds(f, starts, bottom, color):
    """Soft vertical fold lines in cloth."""
    for x, y in starts:
        f.line([(x * S, y * S), ((x + (x - 28) * 0.15) * S, (bottom - 1) * S)], color, 0.6)


def boots(f, color, spread=6.5, top=70):
    for cx in (28 - spread, 28 + spread):
        f.part(RR(cx - 4.5, top, cx + 4.5, 79, 2), color, shade=0.25)


def arms(f, sleeve, skin, x_l=13, x_r=43, top=32, bottom=58, w=6):
    dark = tuple(c * 0.55 for c in sleeve)
    for side, x in ((-1, x_l), (1, x_r)):
        sx, hx = x - side * 1.5, x + side * 1.5          # shoulder tucks in, hand hangs out
        pts = [(sx - w / 2, top), (sx + w / 2, top), (hx + w / 2 - 0.5, bottom), (hx - w / 2 + 0.5, bottom)]
        f.part(P(*pts), dark, shade=0)
        inner = [(sx - w / 2 + 0.8, top + 0.6), (sx + w / 2 - 0.8, top + 0.6),
                 (hx + w / 2 - 1.2, bottom - 0.4), (hx - w / 2 + 1.2, bottom - 0.4)]
        f.part(P(*inner), sleeve, shade=0.35 if side > 0 else 0.15, vshade=0.2)
        f.part(R(hx - w / 2 + 1, bottom - 2.4, hx + w / 2 - 1, bottom - 1.2), dark, shade=0)
        f.part(E(hx - 2.6, bottom - 1.2, hx + 2.6, bottom + 4.2), skin, shade=0.25)


# ---------------------------------------------------------------------------
def mara(f, breathe):
    """General Store: warm, practical. Green dress, cream apron, auburn bun."""
    b = breathe
    boots(f, (78, 52, 36))
    f.part(P((23, 31 + b), (33, 31 + b), (39, 35 + b), (41, 52), (46, 74), (10, 74), (15, 52), (17, 35 + b)), (70, 112, 74), shade=0.34, tex=4, seed=1)   # dress
    folds(f, [(20, 56), (27, 58), (35, 56)], 74, (52, 86, 56))
    arms(f, (64, 104, 68), SKIN_LIGHT, top=33 + b)
    f.part(P((19, 40 + b), (37, 40 + b), (39, 72), (17, 72)), (232, 222, 196), shade=0.18, tex=3, seed=2)   # apron
    f.part(R(16, 45 + b, 40, 47.5 + b), (196, 180, 150), shade=0.1)                                   # apron tie
    f.part(R(23, 54, 33, 61), (214, 204, 178), shade=0.12)                                            # pocket
    f.part(R(25, 28 + b, 31, 34 + b), SKIN_LIGHT, shade=0.1)                                           # neck
    f.part(E(17, 5 + b, 39, 29 + b), (132, 62, 38), tex=6, seed=3)                                    # hair back
    face(f, 28, 8 + b, SKIN_LIGHT, eyes=(56, 40, 30), brows=(110, 52, 34))
    f.part(P((19, 11 + b), (28, 6 + b), (37, 11 + b), (36.5, 15 + b), (28, 10.5 + b), (19.5, 15 + b)), (146, 70, 42), tex=5, seed=4)   # fringe
    f.part(E(22, -1 + b, 34, 9 + b), (124, 58, 36), tex=5, seed=5)                                    # bun


def bram(f, breathe):
    """The Forge: broad smith with a big beard and a leather apron."""
    b = breathe
    boots(f, (54, 40, 32), spread=7.5)
    f.part(R(17, 58, 39, 72), (70, 64, 70), tex=4, seed=11)                                           # trousers
    f.part(P((22, 29 + b), (34, 29 + b), (43, 33 + b), (44, 62), (12, 62), (13, 33 + b)), (150, 52, 44), shade=0.34, tex=4, seed=12)   # shirt
    arms(f, (150, 52, 44), SKIN_TAN, x_l=10, x_r=46, top=32 + b, bottom=56, w=8)
    f.part(E(6, 50, 14, 58), SKIN_TAN)                                                                 # forearms (rolled sleeves)
    f.part(E(42, 50, 50, 58), SKIN_TAN)
    f.part(P((16, 36 + b), (40, 36 + b), (42, 70), (14, 70)), (110, 76, 46), shade=0.3, tex=5, seed=13)   # leather apron
    f.part(R(17, 50, 39, 52), (84, 58, 36), shade=0.1)
    f.line([(17 * S, 37 * S), (24 * S, 30 * S)], (70, 50, 32), 1)
    f.line([(39 * S, 37 * S), (32 * S, 30 * S)], (70, 50, 32), 1)
    f.part(R(25, 26 + b, 31, 32 + b), SKIN_TAN, shade=0.1)
    face(f, 28, 7 + b, SKIN_TAN, eyes=(40, 30, 26), brows=(70, 46, 32), cheeks=False, mouth=False, w=8.2)
    f.part(P((20.5, 18 + b), (35.5, 18 + b), (36.5, 29 + b), (32, 37 + b), (24, 37 + b), (19.5, 29 + b)), (112, 70, 42), shade=0.34, tex=6, seed=14)  # beard
    f.part(P((22, 18.5 + b), (34, 18.5 + b), (32, 21 + b), (24, 21 + b)), (132, 86, 54))               # moustache
    f.part(E(20, 5 + b, 36, 12 + b), (102, 66, 42), tex=4, seed=15)                                    # short hair
    f.part(E(21, 6.5 + b, 35, 11 + b), SKIN_TAN, shade=0.2)                                              # bald crown shine
    f.dot(24, 7.5 + b, 1.2, (240, 196, 160))


def hazel(f, breathe):
    """Apothecary: older herbalist, plum shawl, grey hair, little spectacles."""
    b = breathe
    boots(f, (70, 50, 40), spread=5.5)
    f.part(P((23, 31 + b), (33, 31 + b), (39, 35 + b), (40, 52), (45, 74), (11, 74), (16, 52), (17, 35 + b)), (88, 96, 82), shade=0.34, tex=4, seed=21)   # long dress
    folds(f, [(19, 58), (28, 60), (37, 58)], 74, (66, 74, 62))
    arms(f, (96, 104, 88), SKIN_OLD, top=33 + b)
    f.part(P((14, 32 + b), (22, 30 + b), (34, 30 + b), (42, 32 + b), (40, 47 + b), (28, 53 + b), (16, 47 + b)), (112, 62, 104), shade=0.32, tex=5, seed=22)  # shawl
    f.part(P((22, 48 + b), (34, 48 + b), (28, 54 + b)), (92, 50, 86))
    for x in range(14, 43, 4):                                                                          # fringe
        f.part(R(x, 48 + b - abs(x - 28) * 0.35, x + 1.2, 51 + b - abs(x - 28) * 0.35), (140, 88, 132), shade=0)
    f.part(R(30, 56, 36, 66), (196, 160, 110), shade=0.2)                                               # pouch of herbs
    f.part(E(30, 52, 36, 58), (98, 150, 80))
    f.part(R(25, 27 + b, 31, 33 + b), SKIN_OLD, shade=0.1)
    f.part(E(18, 4 + b, 38, 27 + b), (196, 196, 204), tex=5, seed=23)                                   # grey hair
    face(f, 28, 8 + b, SKIN_OLD, eyes=(60, 50, 50), brows=(170, 170, 176))
    for dx in (-3.1, 3.1):                                                                             # spectacles
        f.line([((28 + dx - 2.2) * S, (18.5 + b) * S), ((28 + dx + 2.2) * S, (18.5 + b) * S)], (190, 150, 70), 0.5)
    f.part(E(18, 4 + b, 38, 12 + b), (186, 186, 196), tex=4, seed=24)                                   # hair top
    f.part(E(23, -2 + b, 33, 7 + b), (176, 176, 186), tex=4, seed=25)                                   # bun


def orrin(f, breathe):
    """Rune scribe: deep blue hooded robe, gold trim, long white beard."""
    b = breathe
    f.part(P((23, 28 + b), (33, 28 + b), (40, 33 + b), (41, 50), (47, 78), (9, 78), (15, 50), (16, 33 + b)), (44, 56, 108), shade=0.36, tex=5, seed=31)   # robe
    folds(f, [(15, 60), (21, 56), (36, 56), (41, 60)], 78, (30, 38, 80))
    f.part(P((25, 30 + b), (31, 30 + b), (32, 78), (24, 78)), (196, 160, 72), shade=0.2)               # gold trim
    f.part(P((26, 30 + b), (30, 30 + b), (30.5, 78), (25.5, 78)), (52, 66, 122), shade=0.2)
    arms(f, (40, 52, 100), SKIN_OLD, x_l=13, x_r=43, top=32 + b, bottom=60, w=8)
    f.part(R(9, 56, 17, 60), (196, 160, 72), shade=0.1)                                               # cuffs
    f.part(R(39, 56, 47, 60), (196, 160, 72), shade=0.1)
    f.part(P((12, 27 + b), (19, 6 + b), (28, 1 + b), (37, 6 + b), (44, 27 + b), (40, 33 + b), (16, 33 + b)), (36, 46, 92), shade=0.34, tex=5, seed=32)   # hood
    face(f, 28, 9 + b, SKIN_OLD, eyes=(50, 60, 90), brows=(230, 230, 236), w=7)
    f.part(P((20, 22 + b), (36, 22 + b), (34, 34 + b), (30, 48 + b), (26, 48 + b), (22, 34 + b)), (236, 236, 240), shade=0.25, tex=4, seed=33)  # beard
    f.part(P((22, 21 + b), (34, 21 + b), (32, 23.5 + b), (24, 23.5 + b)), (250, 250, 252))
    f.part(P((18, 13 + b), (28, 6 + b), (38, 13 + b), (37, 15 + b), (28, 9.5 + b), (19, 15 + b)), (28, 36, 74))  # hood shadow
    f.part(E(33, 60, 41, 68), (150, 110, 60), shade=0.2)                                               # rune tablet in hand
    f.part(R(36, 62, 38, 66), (120, 220, 255), shade=0)


def marina(f, breathe):
    """Shell seller: sun-tanned, blue headscarf, striped shirt, rolled trousers."""
    b = breathe
    for cx in (21.5, 34.5):                                                                              # bare feet / sandals
        f.part(RR(cx - 4, 74, cx + 4, 79, 2), SKIN_TAN)
        f.part(R(cx - 4, 74, cx + 4, 75.5), (120, 80, 50), shade=0)
    f.part(R(16.5, 58, 26.5, 74), (196, 176, 136), tex=3, seed=41)                                     # trousers
    f.part(R(29.5, 58, 39.5, 74), (196, 176, 136), tex=3, seed=42)
    f.part(R(16.5, 68, 26.5, 71), (176, 156, 116), shade=0)                                            # rolled cuffs
    f.part(R(29.5, 68, 39.5, 71), (176, 156, 116), shade=0)
    shirt = f.part(P((23, 29 + b), (33, 29 + b), (40, 33 + b), (41, 60), (15, 60), (16, 33 + b)), (236, 236, 230), shade=0.3, tex=2, seed=43)
    for y in range(33, 60, 5):                                                                         # blue stripes
        f.part(R(14, y + b, 42, y + 2 + b), (70, 110, 170), shade=0.2, clip=shirt)
    arms(f, (236, 236, 230), SKIN_TAN, top=32 + b, bottom=50)
    f.part(E(10, 48, 16, 56), SKIN_TAN)
    f.part(E(40, 48, 46, 56), SKIN_TAN)
    f.part(R(14, 56, 42, 59), (130, 90, 56), shade=0.1)                                                 # belt
    f.part(E(36, 58, 46, 68), (170, 130, 80), shade=0.25)                                               # basket of shells
    f.part(E(37, 57, 45, 61), (240, 220, 200))
    f.dot(39, 58.5, 1.2, (240, 170, 160)); f.dot(42.5, 58.8, 1.1, (250, 250, 255))
    f.part(R(25, 27 + b, 31, 33 + b), SKIN_TAN, shade=0.1)
    f.part(E(17, 6 + b, 39, 31 + b), (60, 40, 32), tex=5, seed=44)                                      # dark hair
    face(f, 28, 8 + b, SKIN_TAN, eyes=(40, 30, 26), brows=(50, 34, 28))
    f.part(P((17.5, 13 + b), (20, 4 + b), (28, 1.5 + b), (36, 4 + b), (38.5, 13 + b), (28, 8.5 + b)), (54, 120, 176), tex=4, seed=45)   # headscarf
    f.part(P((36.5, 10 + b), (44, 16 + b), (41, 18 + b), (35.5, 14 + b)), (46, 104, 160))                   # scarf tail
    f.dot(20, 6 + b, 1.0, (250, 250, 250)); f.dot(27, 4 + b, 1.0, (250, 250, 250)); f.dot(34, 6 + b, 1.0, (250, 250, 250))


KEEPERS = {"mara": mara, "bram": bram, "hazel": hazel, "orrin": orrin, "marina": marina}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in KEEPERS.items():
        sheet = Image.new("RGBA", (112, 80))
        for i, breathe in enumerate((0.0, 0.8)):
            f = Fig()
            fn(f, breathe)
            sheet.alpha_composite(f.frame(), (i * 56, 0))
        sheet.save(f"{OUT}/{name}.png")
    print("npcs ok")
