# Tree style options: each style in 3 variants, shaded like the buildings.
# Output: tree_options/<style>_<n>.png and a comparison sheet.
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

OUT = "/home/claude/tools/tree_options"
LIGHT = np.array([-0.55, -0.65, 0.52]); LIGHT /= np.linalg.norm(LIGHT)

def posterize(rgb, alpha, colors=14):
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    q = np.array(img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB"))
    return np.dstack([q, (alpha * 255).astype(np.uint8)])

def outline(a, color):
    s = a[..., 3] > 0
    g = ndi.binary_dilation(s)
    a[g & ~s] = (*color, 255)
    return a

def ground_shadow(w, h, cx, cy, rx, ry, alpha=80):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(8, 12, 6, alpha))
    return im

def bark_trunk(w, h, x0, x1, y0, y1, base, seed, flare=6):
    """Trunk with bark streaks and root flare, lit from the left."""
    a = np.zeros((h, w, 4), np.uint8)
    r = np.random.default_rng(seed)
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        fl = int(flare * max(0, t - 0.7) / 0.3)
        xa, xb = x0 - fl, x1 + fl
        for x in range(xa, xb):
            u = (x - xa) / max(1, xb - xa)
            shade = 1.15 - 0.6 * u
            c = np.array(base) * shade
            if (x * 7 + y * 3 + int(r.integers(0, 3))) % 9 == 0:
                c = c * 0.7
            a[y, x, :3] = np.clip(c, 0, 255); a[y, x, 3] = 255
    return a

def canopy(w, h, blobs, palette, seed, leafiness=1.0, clump=5):
    """Bubbly canopy from overlapping spheres, lit from the top-left, with leaf clumps."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    height = np.zeros((h, w)); mask = np.zeros((h, w), bool)
    for (cx, cy, rr) in blobs:
        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (rr * rr)
        inside = d2 < 1
        hgt = np.sqrt(np.clip(1 - d2, 0, 1)) * rr
        height = np.maximum(height, np.where(inside, hgt + cy * -0.02, 0))
        mask |= inside
    r = np.random.default_rng(seed)
    # leaf clumps: small bumps all over the surface
    bumps = np.zeros((h, w))
    for _ in range(int(mask.sum() / (clump * clump) * 1.6 * leafiness)):
        ys, xs = np.nonzero(mask)
        i = r.integers(len(xs))
        cx, cy, rr = xs[i], ys[i], r.uniform(clump * 0.6, clump * 1.2)
        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (rr * rr)
        bumps = np.maximum(bumps, np.sqrt(np.clip(1 - d2, 0, 1)) * rr * 0.8)
    hf = ndi.gaussian_filter(height, 1.0) + bumps * leafiness
    gy, gx = np.gradient(hf)
    n = np.dstack([-gx, -gy, np.ones_like(gx) * 1.6])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    lum = np.clip((n @ LIGHT), 0, 1)
    # ambient occlusion toward the bottom and in creases
    occ = np.clip(ndi.gaussian_filter(hf, 3) - hf, 0, 6) / 6
    lum = lum * (1 - 0.45 * occ) * (0.75 + 0.35 * (1 - yy / h))
    stops = palette
    rgb = np.zeros((h, w, 3))
    for c in range(3):
        rgb[..., c] = np.interp(lum, [p for p, _ in stops], [col[c] for _, col in stops])
    return rgb, mask

def compose(w, h, trunk, can_rgb, can_mask, shadow, outline_col, colors=16):
    can = posterize(can_rgb, can_mask.astype(float), colors)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.alpha_composite(shadow)
    img.alpha_composite(Image.fromarray(trunk, "RGBA"))
    img.alpha_composite(Image.fromarray(can, "RGBA"))
    a = np.array(img)
    solid = a[..., 3] > 200
    a2 = a.copy(); a2[..., 3] = np.where(solid, 255, a[..., 3])
    o = ndi.binary_dilation(solid) & ~solid & (a[..., 3] < 200)
    a2[o] = (*outline_col, 255)
    return Image.fromarray(a2, "RGBA")

# ------------------------------------------------------------------ styles
OAK_PAL = [(0, (22, 44, 26)), (0.35, (38, 72, 36)), (0.65, (64, 104, 48)), (0.85, (96, 134, 62)), (1, (138, 168, 84))]
OAK_DARK_PAL = [(0, (14, 30, 20)), (0.35, (24, 50, 30)), (0.65, (40, 76, 40)), (0.85, (64, 102, 52)), (1, (100, 134, 72))]

def style_oak(v, seed, pal=OAK_PAL):
    """A: Lush oak - big bubbly crown, rich greens like the houses' palette."""
    w, h = 104, 124
    sizes = [1.0, 0.85, 1.12][v]
    s = sizes
    blobs = [(52, 46, 30 * s), (30, 56, 22 * s), (74, 56, 22 * s), (40, 30, 20 * s), (64, 30, 20 * s), (52, 66, 22 * s)]
    if v == 1:
        blobs = [(52, 48, 28 * s), (34, 58, 20 * s), (70, 60, 20 * s), (52, 30, 22 * s)]
    if v == 2:
        blobs = [(52, 44, 31 * s), (26, 58, 21 * s), (78, 54, 22 * s), (38, 28, 21 * s), (66, 28, 19 * s), (54, 66, 22 * s), (72, 40, 18)]
    rgb, m = canopy(w, h, blobs, pal, seed)
    trunk = bark_trunk(w, h, 46, 58, 70, 118, (96, 64, 40), seed)
    return compose(w, h, trunk, rgb, m, ground_shadow(w, h, 56, 117, 30, 6), (18, 28, 16))

def style_round(v, seed):
    """B: Storybook round tree - smooth, softer clumps, slightly brighter."""
    w, h = 96, 120
    s = [1.0, 0.9, 1.08][v]
    blobs = [(48, 46, 34 * s), (48, 30, 22 * s)] if v != 2 else [(48, 48, 33 * s), (30, 52, 20), (66, 52, 20)]
    pal = [(0, (28, 56, 32)), (0.4, (48, 92, 44)), (0.7, (82, 128, 58)), (1, (150, 186, 96))]
    rgb, m = canopy(w, h, blobs, pal, seed, leafiness=0.55, clump=7)
    trunk = bark_trunk(w, h, 43, 53, 74, 114, (110, 74, 46), seed, 5)
    return compose(w, h, trunk, rgb, m, ground_shadow(w, h, 52, 113, 28, 6), (20, 32, 18))

def style_pine(v, seed):
    """C: Pine / fir - tall tiers, dark and moody."""
    w, h = 80, 140
    tiers = [4, 5, 4][v]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    mask = np.zeros((h, w), bool); hf = np.zeros((h, w))
    top, bottom = 8, 112
    r = np.random.default_rng(seed)
    for i in range(tiers):
        t0 = top + (bottom - top) * i / tiers * 0.85
        t1 = t0 + (bottom - top) / tiers * 1.35
        half = 8 + (i + 1) / tiers * 30
        y = yy[int(t0):int(t1)]
        prog = (y - t0) / (t1 - t0)
        wid = half * prog
        jag = np.sin(xx[int(t0):int(t1)] * 0.9 + i) * 2.0
        m = np.abs(xx[int(t0):int(t1)] - 40) < wid + jag * prog
        mask[int(t0):int(t1)] |= m
        hf[int(t0):int(t1)] = np.maximum(hf[int(t0):int(t1)], np.where(m, (wid - np.abs(xx[int(t0):int(t1)] - 40)) * 0.6 + prog * 6, 0))
    for _ in range(500):                                  # needle strokes
        ys, xs = np.nonzero(mask); i = r.integers(len(xs))
        hf[ys[i], xs[i]] += r.uniform(1, 3)
    gy, gx = np.gradient(ndi.gaussian_filter(hf, 0.8))
    n = np.dstack([-gx, -gy, np.ones_like(gx) * 1.2]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    lum = np.clip(n @ LIGHT, 0, 1)
    pal = [(0, (14, 32, 26)), (0.4, (24, 54, 38)), (0.7, (40, 80, 50)), (1, (84, 124, 76))]
    rgb = np.zeros((h, w, 3))
    for c in range(3):
        rgb[..., c] = np.interp(lum, [p for p, _ in pal], [col[c] for _, col in pal])
    if v == 2:                                            # a dusting of snow on the tiers
        snow = mask & (lum > 0.72)
        rgb[snow] = (214, 222, 232)
    trunk = bark_trunk(w, h, 36, 44, 104, 134, (84, 56, 38), seed, 4)
    return compose(w, h, trunk, rgb, mask, ground_shadow(w, h, 42, 133, 20, 5), (10, 22, 16), 14)

def style_gnarled(v, seed):
    """D: Old gnarled tree - twisting branches, darker clumps. Moody, fits the plague doctor."""
    w, h = 112, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = np.random.default_rng(seed)
    bark = (78, 60, 46, 255)
    # trunk leaning and splitting into branches
    pts = [(56, 122), (54 + v * 2, 96), (58, 76), (52, 60)]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=bark, width=12 - i * 2)
    branches = [((58, 78), (30, 52)), ((57, 72), (84, 44)), ((52, 60), (44, 30)), ((53, 64), (70, 36))]
    for (a, b) in branches:
        d.line([a, b], fill=bark, width=5)
    d.polygon([(44, 124), (52, 108), (50, 124)], fill=bark); d.polygon([(70, 124), (60, 106), (62, 124)], fill=bark)
    trunk = np.array(img)
    blobs = [(30, 44, 17), (84, 38, 18), (46, 26, 16), (68, 26, 15), (56, 46, 16)]
    if v == 1:
        blobs = blobs[:3] + [(62, 34, 18)]
    pal = [(0, (18, 30, 22)), (0.4, (32, 54, 34)), (0.7, (54, 80, 44)), (1, (100, 120, 68))]
    rgb, m = canopy(w, h, blobs, pal, seed, leafiness=1.3, clump=4)
    # holes in the crown so branches show through
    holes = ndi.gaussian_filter(np.random.default_rng(seed + 1).random((h, w)), 2.2) > 0.535
    m &= ~holes
    return compose(w, h, trunk, rgb, m, ground_shadow(w, h, 58, 121, 30, 6), (14, 18, 12), 14)

def style_autumn(v, seed):
    """E: Seasonal accent - birch-like pale trunk, warm autumn crowns (mix in for color)."""
    w, h = 96, 124
    blobs = [(48, 44, 26), (32, 54, 18), (64, 54, 18), (48, 28, 18)]
    pals = [[(0, (88, 40, 22)), (0.4, (150, 72, 32)), (0.75, (204, 120, 48)), (1, (240, 186, 92))],
            [(0, (90, 60, 20)), (0.4, (160, 112, 34)), (0.75, (212, 168, 60)), (1, (244, 216, 120))],
            [(0, (74, 28, 26)), (0.4, (132, 46, 38)), (0.75, (182, 80, 56)), (1, (224, 140, 96))]]
    rgb, m = canopy(w, h, blobs, pals[v], seed, leafiness=0.9, clump=5)
    trunk = bark_trunk(w, h, 44, 52, 66, 118, (214, 210, 198), seed, 4)
    tr = trunk[..., 3] > 0
    stripes = (np.arange(h)[:, None] % 7 == 0) & tr
    trunk[stripes, :3] = (60, 56, 52)
    return compose(w, h, trunk, rgb, m, ground_shadow(w, h, 50, 117, 26, 6), (40, 22, 14), 14)

STYLES = [("A_lush_oak", style_oak), ("B_storybook", style_round), ("C_pine", style_pine),
          ("D_gnarled", style_gnarled), ("E_autumn", style_autumn)]
made = {}
for name, fn in STYLES:
    made[name] = []
    for v in range(3):
        im = fn(v, 100 + v * 17 + len(name))
        im.save(f"{OUT}/{name}_{v + 1}.png")
        made[name].append(im)

# ---- comparison sheet on the game's grass, next to a house ----
tiles = Image.open("/home/claude/project-rune/art/tiles.png").convert("RGBA")
grass = tiles.crop((768, 0, 1024, 256))
house = Image.open("/home/claude/project-rune/art/buildings/house_a.png")
shadow = Image.open("/home/claude/project-rune/art/objects/shadow_house_a.png")
row_h = 200
W, Hs = 1180, row_h * len(STYLES)
sheet = Image.new("RGBA", (W, Hs))
for y in range(0, Hs, 256):
    for x in range(0, W, 256):
        sheet.paste(grass, (x, y))
font = ImageFont.load_default(size=22)
d = ImageDraw.Draw(sheet)
for i, (name, _) in enumerate(STYLES):
    y0 = i * row_h
    base = y0 + row_h - 16
    sheet.alpha_composite(shadow, (40 - 28, base - shadow.height + 12))
    sheet.alpha_composite(house, (40, base - house.height))
    x = 300
    for im in made[name]:
        sheet.alpha_composite(im, (x, base - im.height + 4))
        x += im.width + 30
    # two more in a cluster to show how they look together
    for k, im in enumerate([made[name][0], made[name][2], made[name][1]]):
        sheet.alpha_composite(im, (x + k * 52, base - im.height + 4 - (k % 2) * 22))
    label = name.replace("_", " ", 1).replace("_", " ")
    d.rectangle((300, y0 + 6, 300 + 14 * len(label), y0 + 34), fill=(0, 0, 0, 150))
    d.text((306, y0 + 8), label, font=font, fill=(255, 244, 214, 255))
    d.line((0, y0 + row_h - 1, W, y0 + row_h - 1), fill=(0, 0, 0, 90))
sheet.save("/home/claude/tools/tree_styles.png")
print("ok")

# ---- Write the chosen style into the game ----
GAME = "/home/claude/project-rune/art/objects"
for v, suffix in enumerate(["", "_2", "_3"]):
    style_oak(v, 300 + v * 11).save(f"{GAME}/tree{suffix}.png")
    style_oak(v, 400 + v * 11, OAK_DARK_PAL).save(f"{GAME}/tree_dark{suffix}.png")
print("game trees written")
