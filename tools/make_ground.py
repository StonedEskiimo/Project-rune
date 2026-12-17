# Ground textures v2: one seamless 256x256 texture per ground type (8x8 tiles of 32px),
# so patterns flow across cells and only repeat every 128 world units.
# Atlas: 4x4 blocks of 256px (1024x1024), then soft-edge rows and interior walls below.
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

S = 256
R = np.random.default_rng(42)
yy, xx = np.mgrid[0:S, 0:S].astype(float)

def wrap_noise(cells, seed, order=3):
    """Smooth seamless noise in [-1, 1] with `cells` features across the texture."""
    r = np.random.default_rng(seed)
    g = r.uniform(-1, 1, (cells, cells))
    big = np.tile(g, (3, 3))
    z = ndi.zoom(big, S / cells, order=order, mode="wrap")
    return z[S:2 * S, S:2 * S]

def fbm(seed, octaves=((4, 1.0), (8, 0.5), (16, 0.25), (32, 0.12))):
    n = sum(wrap_noise(c, seed + i, 3) * a for i, (c, a) in enumerate(octaves))
    return n / sum(a for _, a in octaves)

def voronoi(n, seed, jitter_y=1.0):
    """Seamless Voronoi: returns (F1, F2, owner index, points)."""
    r = np.random.default_rng(seed)
    g = max(2, int(round(np.sqrt(n))))
    cell = S / g
    gx, gy = np.meshgrid(np.arange(g), np.arange(g))
    pts = np.stack([(gx.ravel() + r.uniform(0.15, 0.85, g * g)) * cell,
                    (gy.ravel() + r.uniform(0.15, 0.85, g * g)) * cell], 1)
    n = len(pts)
    f1 = np.full((S, S), 1e9); f2 = np.full((S, S), 1e9); own = np.zeros((S, S), int)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(xx - px); dx = np.minimum(dx, S - dx)
        dy = np.abs(yy - py); dy = np.minimum(dy, S - dy)
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < f1
        f2 = np.where(closer, f1, np.minimum(f2, d))
        own = np.where(closer, i, own)
        f1 = np.where(closer, d, f1)
    return f1, f2, own, pts

def shade_from_height(h, strength=1.0):
    """Light from the top-left: returns -1..1 brightness from a height map (seamless)."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    return np.clip(-(gx * 0.7 + gy * 0.7) * strength, -1, 1)

def colorize(stops, t):
    """Map t (0..1) through a list of (position, (r,g,b)) color stops."""
    t = np.clip(t, 0, 1)
    out = np.zeros((S, S, 3))
    pos = [p for p, _ in stops]
    for c in range(3):
        out[..., c] = np.interp(t, pos, [col[c] for _, col in stops])
    return out

def posterize(rgb, colors=18):
    """Snap to a small palette so it reads as pixel art, not a photo."""
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    q = img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    return np.array(q.convert("RGB")).astype(float)

def pixelate(rgb, block=2):
    """Average into 2x2 blocks: chunkier pixels, like the character art."""
    a = rgb.reshape(S // block, block, S // block, block, 3).mean(axis=(1, 3))
    return np.repeat(np.repeat(a, block, 0), block, 1)

def stamp(rgb, x, y, pattern, colors):
    """Draw a small pixel pattern with wraparound. pattern: list of strings."""
    for j, row in enumerate(pattern):
        for i, ch in enumerate(row):
            if ch in colors:
                rgb[(y + j) % S, (x + i) % S] = colors[ch]

# ------------------------------------------------------------------
FINE = ((16, 1.0), (32, 0.6), (64, 0.3))      # no big patches, so the repeat doesn't show

def grass(seed, base_dark, base_mid, base_light, blade_dark, blade_light, flowers=True, leaves=False):
    n = fbm(seed, FINE)
    t = 0.5 + 0.32 * n
    rgb = colorize([(0, base_dark), (0.5, base_mid), (1, base_light)], t)
    rgb = pixelate(rgb)
    r = np.random.default_rng(seed)
    rgb *= (1 + np.repeat(np.repeat(r.normal(0, 0.05, (S // 2, S // 2)), 2, 0), 2, 1))[..., None]
    # grass blades: little V and | strokes, lighter on top, darker at the root
    for _ in range(2600):
        x, y = r.integers(0, S, 2)
        local = 0.5 + 0.5 * n[y, x]
        dark = np.array(blade_dark) * (0.75 + 0.3 * local)
        light = np.array(blade_light) * (0.85 + 0.35 * local)
        kind = r.integers(3)
        pat = [["l.l", "d.d", ".d."], [".l", ".d", "d."], ["l.", "d.", ".d"]][kind]
        stamp(rgb, x, y, pat, {"l": light, "d": dark})
    if flowers:
        for _ in range(14):
            x, y = r.integers(0, S, 2)
            c = [(226, 222, 210), (222, 190, 90), (196, 120, 150), (150, 160, 210)][r.integers(4)]
            stamp(rgb, x, y, [".p.", "pcp", ".p."], {"p": c, "c": (240, 210, 110)})
    if leaves:
        for _ in range(160):
            x, y = r.integers(0, S, 2)
            c = [(120, 76, 40), (146, 96, 46), (98, 64, 36), (70, 90, 44)][r.integers(4)]
            stamp(rgb, x, y, ["ll", "l."], {"l": c})
        for _ in range(14):                                      # twigs
            x, y = r.integers(0, S, 2)
            for k in range(6):
                rgb[(y + k // 2) % S, (x + k) % S] = (70, 50, 34)
    return posterize(rgb, 24)

def dirt(seed):
    n = fbm(seed, FINE)
    rgb = colorize([(0, (104, 76, 50)), (0.5, (134, 100, 66)), (1, (160, 124, 84))], 0.5 + 0.3 * n)
    rgb = pixelate(rgb)
    r = np.random.default_rng(seed)
    rgb *= (1 + np.repeat(np.repeat(r.normal(0, 0.07, (S // 2, S // 2)), 2, 0), 2, 1))[..., None]
    for _ in range(420):                                         # pebbles with light and shadow
        x, y = r.integers(0, S, 2)
        c = np.array([(120, 112, 104), (140, 128, 112), (98, 92, 86)][r.integers(3)])
        stamp(rgb, x, y, ["hc", "cs"], {"h": c + 30, "c": c, "s": c - 34})
    for _ in range(900):
        x, y = r.integers(0, S, 2)
        rgb[y, x] = rgb[y, x] * r.choice([0.78, 1.12])
    return posterize(rgb, 18)

def stones(seed, n_pts, base, var, mortar, jitter_y=1.0, bevel=2.2, edge=2.2, moss=None, crack=False):
    f1, f2, own, pts = voronoi(n_pts, seed, jitter_y)
    r = np.random.default_rng(seed)
    tone = r.uniform(-1, 1, len(pts))[own]
    h = np.clip((f2 - f1) / 6.0, 0, 1)                       # 0 at the gaps, 1 inside a stone
    light = shade_from_height(ndi.uniform_filter(h, 3, mode="wrap"), 6.0 * bevel)
    grain = fbm(seed + 7, ((16, 1.0), (32, 0.6))) * 0.5
    base = np.array(base, float)
    rgb = base + (tone[..., None] * var) + light[..., None] * 34 + grain[..., None] * 14
    gap = (f2 - f1) < edge
    rgb[gap] = np.array(mortar)
    if moss is not None:
        m = (fbm(seed + 3) > 0.25) & ((f2 - f1) < edge + 2.5)
        rgb[m] = np.array(moss) + r.integers(-8, 8, (m.sum(), 1))
    if crack:
        for _ in range(10):
            x, y = r.integers(0, S, 2)
            for k in range(int(r.integers(6, 16))):
                rgb[y % S, x % S] = np.array(mortar)
                x += int(r.integers(-1, 2)); y += 1
    return posterize(pixelate(rgb), 18)

def slabs(seed):
    """Big square-ish town square slabs in staggered rows."""
    r = np.random.default_rng(seed)
    rgb = np.zeros((S, S, 3))
    grain = fbm(seed, ((16, 1), (32, 0.5)))
    for row in range(4):
        y0 = row * 64
        off = 0 if row % 2 == 0 else 32
        for col in range(5):
            x0 = col * 64 - off
            tone = r.uniform(-12, 12)
            for y in range(y0, y0 + 64):
                for x in range(x0, x0 + 64):
                    X, Y = x % S, y % S
                    c = np.array((162, 150, 128)) + tone + grain[Y, X] * 10
                    if y - y0 < 3 or x - x0 < 3:
                        c = c + 18                                  # lit top-left bevel
                    if y - y0 > 60 or x - x0 > 60:
                        c = c - 26                                  # shaded bottom-right
                    if y - y0 in (0,) or x - x0 in (0,):
                        c = np.array((96, 88, 74))                  # joint
                    rgb[Y, X] = c
    for _ in range(14):                                              # cracks
        x, y = r.integers(0, S, 2)
        for k in range(int(r.integers(5, 14))):
            rgb[y % S, x % S] = (112, 102, 86); x += int(r.integers(-1, 2)); y += 1
    return posterize(pixelate(rgb), 16)

def sand(seed):
    n = fbm(seed, FINE)
    ripple = np.sin((yy + wrap_noise(8, seed + 5) * 10) * (2 * np.pi / 16)) * 0.5 + 0.5
    rgb = colorize([(0, (176, 154, 108)), (0.5, (200, 180, 132)), (1, (220, 204, 158))], 0.45 + 0.35 * n + 0.2 * ripple)
    rgb = pixelate(rgb)
    r = np.random.default_rng(seed)
    for _ in range(500):
        x, y = r.integers(0, S, 2)
        rgb[y, x] = rgb[y, x] * r.choice([0.86, 1.08])
    for _ in range(10):
        x, y = r.integers(0, S, 2)
        stamp(rgb, x, y, [".w", "wp"], {"w": (236, 226, 210), "p": (206, 160, 150)})
    return posterize(rgb, 14)

def water(seed, deep):
    n = fbm(seed)
    a = wrap_noise(8, seed + 1); b = wrap_noise(8, seed + 2)
    caust = np.abs(np.sin((xx / S * 2 * np.pi * 8) + a * 4) + np.sin((yy / S * 2 * np.pi * 8) + b * 4))
    if deep:
        stops = [(0, (18, 40, 74)), (0.5, (26, 54, 96)), (1, (36, 72, 120))]
    else:
        stops = [(0, (40, 92, 120)), (0.5, (54, 116, 146)), (1, (76, 144, 168))]
    rgb = colorize(stops, 0.5 + 0.4 * n)
    hi = caust < (0.10 if deep else 0.16)
    rgb[hi] = rgb[hi] * 0.72 + np.array((110, 150, 190) if deep else (150, 206, 220)) * 0.28
    rgb = pixelate(rgb)
    r = np.random.default_rng(seed)
    for _ in range(18 if not deep else 8):                         # sparkles
        x, y = r.integers(0, S, 2)
        stamp(rgb, x, y, [".s.", "sSs", ".s."], {"s": (170, 214, 230), "S": (236, 248, 252)})
    return posterize(rgb, 14)

def rows(seed, kind):
    """Farm fields: rows of crops on dark soil."""
    r = np.random.default_rng(seed)
    soil = colorize([(0, (58, 40, 28)), (1, (96, 68, 44))], 0.5 + 0.3 * fbm(seed, FINE))
    rgb = pixelate(soil)
    rgb *= (1 + np.repeat(np.repeat(r.normal(0, 0.08, (S // 2, S // 2)), 2, 0), 2, 1))[..., None]
    spacing = 12 if kind == "wheat" else 16
    for y0 in range(0, S, spacing):
        rgb[y0:y0 + 2] *= 0.72                                        # trough
        rgb[y0 + spacing - 4:y0 + spacing - 2] *= 1.18                # ridge
        if kind == "tilled":
            for _ in range(40):                                       # clods along the ridge
                x = int(r.integers(0, S))
                stamp(rgb, x, y0 + spacing - 5, ["hc", "cs"], {"h": (124, 92, 62), "c": (96, 68, 44), "s": (60, 42, 30)})
            continue
        if kind == "wheat":
            for x in range(0, S, 3):
                h = int(r.integers(7, 11))
                x2 = (x + int(r.integers(0, 2))) % S
                for k in range(h):
                    rgb[(y0 + 11 - k) % S, x2] = (170, 132, 52) if k < h - 3 else (232, 196, 96)
                rgb[(y0 + 11 - h) % S, x2] = (250, 222, 130)
        else:
            for x0 in range(0, S, 12):
                x = (x0 + int(r.integers(0, 3))) % S
                c = [(66, 116, 50), (82, 134, 58), (58, 104, 66)][int(r.integers(3))]
                leaf = ["..LLL..", ".LlLLL.", "LlLLlLL", "LLLlLL.", ".LLLL..", "..ss..."]
                stamp(rgb, x, y0 + 4, leaf, {"L": c, "l": tuple(min(255, v + 46) for v in c), "s": (44, 70, 34)})
    return posterize(rgb, 18)

def planks(seed, base=(120, 84, 52), plank_h=16, horizontal=True):
    r = np.random.default_rng(seed)
    rgb = np.zeros((S, S, 3))
    grain = wrap_noise(64, seed, 1) * 0.5 + fbm(seed + 1, ((4, 1), (64, 0.4))) * 0.5
    for p, y0 in enumerate(range(0, S, plank_h)):
        tone = r.uniform(-14, 14)
        seg = r.integers(60, 140)
        joint = r.integers(0, S)
        for y in range(y0, y0 + plank_h):
            c = np.array(base) + tone + (np.sin((xx[y] + p * 37) / 6.0 + grain[y] * 6) * 8)[:, None]
            if y == y0:
                c = np.tile(np.array([54, 36, 24], float), (S, 1))
            elif y == y0 + 1:
                c = c + 20
            elif y == y0 + plank_h - 1:
                c = c - 26
            rgb[y] = c
        for x in range(int(joint), int(joint) + S, int(seg)):
            rgb[y0:y0 + plank_h, x % S] = (54, 36, 24)
            rgb[y0 + 4, (x + 3) % S] = (40, 30, 26); rgb[y0 + plank_h - 5, (x + 3) % S] = (40, 30, 26)  # nails
    out = posterize(pixelate(rgb), 16)
    return out if horizontal else np.transpose(out, (1, 0, 2))

def mountain(seed):
    rock = stones(seed, 26, (118, 114, 120), 16, (62, 58, 66), 1.0, 2.6, 2.0)
    snow = fbm(seed + 9) > 0.18
    snow_rgb = np.array((226, 230, 238), float)
    rock[snow] = snow_rgb - (np.random.default_rng(seed).integers(0, 14, (snow.sum(), 1)))
    edge = snow & ~ndi.binary_erosion(snow, iterations=1, border_value=1)
    rock[edge] = (176, 184, 200)
    return rock

# ------------------------------------------------------------------
TEX = {}
TEX["deep"] = water(1, True)
TEX["shallow"] = water(2, False)
TEX["sand"] = sand(3)
TEX["grass"] = grass(4, (48, 80, 40), (64, 100, 48), (84, 118, 58), (40, 70, 34), (104, 140, 70))
TEX["forest"] = grass(5, (28, 46, 28), (38, 60, 34), (50, 74, 40), (24, 40, 24), (70, 98, 52), flowers=False, leaves=True)
TEX["dirt"] = dirt(6)
TEX["cobble"] = stones(7, 150, (118, 112, 106), 14, (52, 48, 46), 1.0, 2.0, 2.4)
TEX["plaza"] = slabs(8)
TEX["wheat"] = rows(9, "wheat")
TEX["tilled"] = rows(10, "tilled")
TEX["veg"] = rows(11, "veg")
TEX["rock"] = stones(12, 22, (96, 90, 86), 14, (46, 42, 40), 1.0, 3.0, 2.0)
TEX["mountain"] = mountain(13)
TEX["flagstone"] = stones(14, 40, (100, 96, 106), 12, (58, 54, 62), 1.0, 1.6, 2.2, moss=(60, 84, 48), crack=True)
TEX["planks"] = planks(15)
TEX["floor"] = planks(16, (112, 78, 48), 16)

def yard(seed):
    """Worn ground around houses: packed earth with patchy grass and small stones."""
    n = fbm(seed, FINE)
    patches = fbm(seed + 3, ((8, 1.0), (16, 0.6), (32, 0.3)))
    r = np.random.default_rng(seed)
    earth = colorize([(0, (92, 72, 50)), (0.5, (116, 92, 64)), (1, (136, 110, 78))], 0.5 + 0.3 * n)
    grassy = colorize([(0, (50, 80, 40)), (1, (74, 104, 52))], 0.5 + 0.3 * n)
    mix = np.clip((patches + 0.05) * 3.0, 0, 1)[..., None]
    rgb = pixelate(earth * (1 - mix) + grassy * mix)
    rgb *= (1 + np.repeat(np.repeat(r.normal(0, 0.06, (S // 2, S // 2)), 2, 0), 2, 1))[..., None]
    for _ in range(900):
        x, y = r.integers(0, S, 2)
        if mix[y, x, 0] > 0.5:
            stamp(rgb, x, y, [".l", "d."], {"l": (96, 128, 62), "d": (40, 66, 34)})
    for _ in range(160):
        x, y = r.integers(0, S, 2)
        c = np.array((128, 120, 110))
        stamp(rgb, x, y, ["hc", "cs"], {"h": c + 26, "c": c, "s": c - 40})
    return posterize(rgb, 20)
TEX["yard"] = yard(18)
ORDER = ["deep", "shallow", "sand", "grass", "forest", "dirt", "cobble", "plaza", "wheat", "tilled", "veg",
         "rock", "mountain", "flagstone", "planks", "floor"]

atlas = np.zeros((1280, 1024, 4), np.uint8)
for i, name in enumerate(ORDER):
    bx, by = (i % 4) * S, (i // 4) * S
    atlas[by:by + S, bx:bx + S, :3] = np.clip(TEX[name], 0, 255).astype(np.uint8)
    atlas[by:by + S, bx:bx + S, 3] = 255

# Yard texture sits beside the edge rows, at (512, 1024)
atlas[1024:1280, 512:768, :3] = np.clip(TEX["yard"], 0, 255).astype(np.uint8)
atlas[1024:1280, 512:768, 3] = 255

# Soft edges (rows of 16 tiles at y = 1024 + row*32), sampled from each texture
T = 32
ty, tx = np.mgrid[0:T, 0:T]
EDGE_SRC = [("grass", (40, 70, 34), 4.0, "shadow"), ("forest", (24, 40, 24), 5.0, "shadow"),
            ("sand", (176, 154, 108), 4.0, "shadow"), ("shallow", (150, 206, 220), 5.0, "foam")]
for row, (name, blade, reach, style) in enumerate(EDGE_SRC):
    src = TEX[name][0:T, 0:T]
    for mask in range(16):
        r = np.random.default_rng(5000 + row * 16 + mask)
        depth = np.full((T, T), 99.0)
        wob = lambda: ndi.gaussian_filter1d(r.uniform(0, 4.5, T), 1.2, mode="wrap")
        for bit, d, along in ((1, ty, tx), (2, T - 1 - tx, ty), (4, T - 1 - ty, tx), (8, tx, ty)):
            if mask & bit:
                w = wob()
                depth = np.minimum(depth, d - w[along])
        # rounded inner corners
        tile = np.zeros((T, T, 4), np.uint8)
        body = depth < reach
        tile[body, :3] = src[body].astype(np.uint8); tile[body, 3] = 255
        rim = (depth >= reach - 1) & (depth < reach)
        if style == "foam":
            tile[rim] = (186, 222, 232, 255)
            spray = (depth >= reach) & (depth < reach + 1.5) & (r.random((T, T)) < 0.4)
            tile[spray] = (186, 222, 232, 150)
        else:
            tile[rim, :3] = (np.array(blade) * 0.9).astype(np.uint8)
            sh = (depth >= reach) & (depth < reach + 2)
            tile[sh] = (0, 0, 0, 55)
            for _ in range(10 if mask else 0):                     # blades poking over the edge
                x, y = r.integers(0, T, 2)
                if reach <= depth[y, x] < reach + 2.5:
                    tile[y, x] = (*blade, 255)
        y0 = 1024 + row * T
        atlas[y0:y0 + T, mask * T:(mask + 1) * T] = tile

# Interior walls at y = 1152
wall = planks(17, (84, 56, 36), 8, horizontal=False)[0:T, 0:T]
atlas[1152:1184, 0:32, :3] = wall.astype(np.uint8); atlas[1152:1184, 0:32, 3] = 255
atlas[1152:1155, 0:32, :3] = (110, 80, 52)
dark = (wall * 0.45).astype(np.uint8)
atlas[1152:1184, 32:64, :3] = dark; atlas[1152:1184, 32:64, 3] = 255

Image.fromarray(atlas, "RGBA").save(sys.argv[1])
print("atlas", atlas.shape)
