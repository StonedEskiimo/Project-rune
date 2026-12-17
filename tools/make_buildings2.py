# Buildings v2: hip roofs with lit/shaded slopes, textured walls, detailed windows
# and doors, foundations and soft shadows. Each image is 2x its footprint in world units.
import sys, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = sys.argv[1]
rng = np.random.default_rng(7)

def noise2(h, w, scale, seed):
    r = np.random.default_rng(seed)
    g = r.uniform(-1, 1, (h // scale + 2, w // scale + 2))
    return ndi.zoom(g, scale, order=1)[:h, :w]

class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rgb = np.zeros((h, w, 3), float)
        self.a = np.zeros((h, w), float)
    def fill(self, mask, color, alpha=1.0):
        c = np.array(color, float)
        self.rgb[mask] = self.rgb[mask] * (1 - alpha) + c * alpha
        self.a[mask] = np.maximum(self.a[mask], 1.0)
    def poly_mask(self, pts):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in pts], fill=255)
        return np.array(im) > 0
    def rect_mask(self, x0, y0, x1, y1):
        m = np.zeros((self.h, self.w), bool)
        m[max(0, int(y0)):max(0, int(y1)), max(0, int(x0)):max(0, int(x1))] = True
        return m
    def ellipse_mask(self, x0, y0, x1, y1):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).ellipse((x0, y0, x1, y1), fill=255)
        return np.array(im) > 0
    def shade(self, mask, factor):
        self.rgb[mask] *= factor
    def image(self, outline=(30, 22, 18), colors=48):
        a = self.a > 0
        rgb = np.clip(self.rgb, 0, 255).astype(np.uint8)
        img = Image.fromarray(rgb, "RGB").quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                                                  dither=Image.Dither.NONE).convert("RGB")
        out = np.dstack([np.array(img), (a * 255).astype(np.uint8)])
        grow = ndi.binary_dilation(a)
        out[grow & ~a] = (*outline, 255)
        return Image.fromarray(out, "RGBA")

# ---------------------------------------------------------------
def roof(cv, y_eave, color, seed, tile_w=14, tile_h=9, hip=0.16):
    """Hip roof seen from the front: back slope, two hips and a lit front slope."""
    w = cv.w
    ridge_y = int(y_eave * 0.32)
    hx = int(w * hip)
    whole = cv.rect_mask(0, 0, w, y_eave)
    front = cv.poly_mask([(0, y_eave), (w, y_eave), (w - hx, ridge_y), (hx, ridge_y)])
    left = cv.poly_mask([(0, 0), (hx, ridge_y), (0, y_eave)])
    right = cv.poly_mask([(w, 0), (w - hx, ridge_y), (w, y_eave)])
    back = whole & ~front & ~left & ~right
    front, left, right, back = front[:y_eave], left[:y_eave], right[:y_eave], back[:y_eave]
    base = np.array(color, float)
    r = np.random.default_rng(seed)
    # shingle pattern over the whole roof
    yy, xx = np.mgrid[0:y_eave, 0:w]
    row = yy // tile_h
    col = (xx + (row % 2) * (tile_w // 2)) // tile_w
    tone = r.uniform(-14, 14, (row.max() + 2, col.max() + 2))[row, col]
    ly = yy % tile_h
    lx = (xx + (row % 2) * (tile_w // 2)) % tile_w
    pat = np.zeros_like(yy, float)
    pat[ly == 0] += 18                               # top highlight of each tile
    pat[ly == tile_h - 1] -= 38                       # shadow under each tile row
    pat[lx == 0] -= 22                                # gap between tiles
    rgb = base + tone[..., None] + pat[..., None]
    grad = np.clip((yy - ridge_y) / max(1, (y_eave - ridge_y)), 0, 1)
    region = np.zeros((cv.h, cv.w), bool); region[:y_eave] = True
    cv.rgb[:y_eave] = rgb
    cv.a[:y_eave] = 1
    cv.rgb[:y_eave][front] *= (1.08 - 0.22 * grad[front])[..., None]
    cv.rgb[:y_eave][left] *= 0.86
    cv.rgb[:y_eave][right] *= 0.66
    cv.rgb[:y_eave][back] *= 0.72
    # ridge and hip lines
    ImageDraw_lines = [((hx, ridge_y), (w - hx, ridge_y)), ((0, 0), (hx, ridge_y)), ((w, 0), (w - hx, ridge_y)),
                       ((hx, ridge_y), (0, y_eave)), ((w - hx, ridge_y), (w, y_eave))]
    im = Image.new("L", (cv.w, cv.h), 0); d = ImageDraw.Draw(im)
    for p0, p1 in ImageDraw_lines:
        d.line([p0, p1], fill=255, width=3)
    lines = np.array(im) > 0
    cv.rgb[lines] = base * 1.18 + 10
    # eave trim and its shadow on the wall
    cv.fill(cv.rect_mask(0, y_eave - 6, w, y_eave), tuple(base * 0.45))
    cv.fill(cv.rect_mask(0, y_eave - 6, w, y_eave - 4), tuple(base * 0.75))
    return ridge_y

def wall_shadow(cv, y0, depth=14):
    for i in range(depth):
        m = cv.rect_mask(0, y0 + i, cv.w, y0 + i + 1) & (cv.a > 0)
        cv.rgb[m] *= 0.62 + 0.38 * (i / depth)

def plaster(cv, y0, y1, color=(206, 190, 158), seed=1):
    m = cv.rect_mask(0, y0, cv.w, y1)
    n = noise2(cv.h, cv.w, 6, seed) * 10 + noise2(cv.h, cv.w, 2, seed + 1) * 5
    cv.fill(m, color)
    cv.rgb[m] += n[m][..., None]
    # grime toward the bottom
    yy = np.arange(cv.h)[:, None] * np.ones((1, cv.w))
    g = np.clip((yy - (y1 - 40)) / 40, 0, 1)
    cv.rgb[m] *= (1 - 0.16 * g[m])[..., None]

def siding(cv, y0, y1, color=(140, 98, 62), board=12, seed=2):
    m = cv.rect_mask(0, y0, cv.w, y1)
    cv.fill(m, color)
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    grain = np.sin(xx / 5.0 + noise2(cv.h, cv.w, 8, seed) * 5) * 7
    rel = (yy - y0) % board
    shade = np.where(rel == 0, -34, np.where(rel == 1, 16, 0)) + grain
    tone = np.random.default_rng(seed).uniform(-10, 10, (cv.h // board + 2,))[((yy - y0) // board).clip(0)]
    cv.rgb[m] += (shade + tone)[m][..., None]

def stone_wall(cv, y0, y1, color=(118, 112, 108), bw=26, bh=13, seed=3):
    m = cv.rect_mask(0, y0, cv.w, y1)
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    row = (yy - y0) // bh
    col = (xx + (row % 2) * (bw // 2)) // bw
    r = np.random.default_rng(seed)
    tone = r.uniform(-16, 16, (cv.h // bh + 3, cv.w // bw + 3))[row.clip(0), col]
    ly = (yy - y0) % bh
    lx = (xx + (row % 2) * (bw // 2)) % bw
    rgb = np.array(color, float) + tone[..., None]
    rgb[(ly == 1) | (lx == 1)] += 18
    rgb[(ly == bh - 2) | (lx == bw - 2)] -= 24
    rgb[(ly == 0) | (lx == 0)] = (70, 64, 62)
    cv.rgb[m] = rgb[m]; cv.a[m] = 1

def foundation(cv, y1, h=10, color=(96, 90, 86)):
    stone_wall(cv, y1 - h, y1, color, 18, h // 2 + 1, seed=9)
    m = cv.rect_mask(0, y1 - 2, cv.w, y1)
    cv.rgb[m] *= 0.6

def timber(cv, x0, y0, x1, y1, color=(78, 52, 32)):
    m = cv.rect_mask(x0, y0, x1, y1)
    cv.fill(m, color)
    cv.rgb[m] += noise2(cv.h, cv.w, 3, int(x0) + 50)[m][..., None] * 8
    cv.rgb[cv.rect_mask(x0, y0, x0 + 2, y1)] += 18
    cv.rgb[cv.rect_mask(x1 - 2, y0, x1, y1)] -= 18

def window(cv, x, y, w, h, shutters=None, box=True, glow=True):
    frame = (70, 48, 30)
    cv.fill(cv.rect_mask(x - 5, y - 5, x + w + 5, y + h + 5), frame)
    cv.fill(cv.rect_mask(x - 5, y - 5, x + w + 5, y - 3), (104, 74, 48))
    yy = np.arange(cv.h)[:, None] * np.ones((1, cv.w))
    glass = cv.rect_mask(x, y, x + w, y + h)
    if glow:
        t = np.clip((yy - y) / max(1, h), 0, 1)
        col = np.stack([250 - 30 * t, 210 - 50 * t, 120 - 50 * t], -1)
    else:
        col = np.stack([80 + 0 * yy, 100 + 0 * yy, 120 + 0 * yy], -1)
    cv.rgb[glass] = col[glass]; cv.a[glass] = 1
    refl = cv.poly_mask([(x + 3, y + h * 0.55), (x + w * 0.45, y + 2), (x + w * 0.6, y + 2), (x + 3, y + h * 0.75)])
    cv.rgb[refl & glass] = cv.rgb[refl & glass] * 0.7 + 255 * 0.3
    cv.fill(cv.rect_mask(x + w // 2 - 2, y, x + w // 2 + 2, y + h), frame)
    cv.fill(cv.rect_mask(x, y + h // 2 - 2, x + w, y + h // 2 + 2), frame)
    if shutters:
        for sx in (x - 5 - w // 3, x + w + 5):
            m = cv.rect_mask(sx, y - 4, sx + w // 3, y + h + 4)
            cv.fill(m, shutters)
            for k in range(y, y + h, 6):
                cv.rgb[cv.rect_mask(sx, k, sx + w // 3, k + 1)] *= 0.7
    cv.fill(cv.rect_mask(x - 8, y + h + 4, x + w + 8, y + h + 9), (96, 66, 40))         # sill
    if box:
        cv.fill(cv.rect_mask(x - 4, y + h + 9, x + w + 4, y + h + 17), (100, 64, 38))
        r = np.random.default_rng(x * 7 + y)
        for i in range(int(w / 5)):
            fx = x - 2 + i * 5 + int(r.integers(0, 3))
            c = [(196, 70, 70), (226, 196, 90), (226, 226, 220), (170, 110, 190)][int(r.integers(4))]
            cv.fill(cv.ellipse_mask(fx, y + h + 4, fx + 5, y + h + 9), (60, 110, 50))
            cv.fill(cv.ellipse_mask(fx + 1, y + h + 3, fx + 4, y + h + 6), c)

def door(cv, cx, bottom, w, h, wood=(96, 60, 34)):
    x0, y0 = cx - w // 2, bottom - h
    arch = cv.ellipse_mask(x0 - 6, y0 - 6, x0 + w + 6, y0 + w // 2 + 6) | cv.rect_mask(x0 - 6, y0 + w // 4, x0 + w + 6, bottom)
    cv.fill(arch, (88, 80, 76))                                         # stone surround
    inner = cv.ellipse_mask(x0, y0, x0 + w, y0 + w // 2) | cv.rect_mask(x0, y0 + w // 4, x0 + w, bottom)
    cv.fill(inner, wood)
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    planks_ = ((xx - x0) % 10 == 0)
    cv.rgb[inner & planks_] *= 0.62
    cv.rgb[inner] += (np.sin(yy / 4.0 + xx * 0.7) * 5)[inner][..., None]
    for hy in (y0 + h // 3, bottom - h // 4):
        cv.fill(cv.rect_mask(x0, hy, x0 + w * 0.6, hy + 4), (44, 40, 40))      # iron hinges
    cv.fill(cv.ellipse_mask(x0 + w - 12, y0 + h // 2, x0 + w - 6, y0 + h // 2 + 6), (210, 180, 90))
    cv.fill(cv.rect_mask(x0 - 10, bottom - 4, x0 + w + 10, bottom), (110, 104, 98))  # step

def chimney(cv, x, w, top, bottom):
    stone_wall(cv, top, bottom, (110, 100, 96), 12, 7, seed=x)
    m = cv.rect_mask(x, top, x + w, bottom)
    keep = cv.a.copy(); cv.a[~m & (cv.rect_mask(0, top, cv.w, bottom))] = keep[~m & (cv.rect_mask(0, top, cv.w, bottom))]
    return m

def draw_chimney(cv, x, w, top, bottom):
    sub = Canvas(w, bottom - top)
    stone_wall(sub, 0, bottom - top, (112, 102, 98), 12, 7, seed=x)
    sub.rgb[:, :3] += 14; sub.rgb[:, -3:] -= 20
    cv.rgb[top:bottom, x:x + w] = sub.rgb; cv.a[top:bottom, x:x + w] = 1
    cv.fill(cv.rect_mask(x - 4, top, x + w + 4, top + 7), (84, 78, 76))
    cv.fill(cv.rect_mask(x + 3, top + 1, x + w - 3, top + 4), (40, 34, 32))

# ---------------------------------------------------------------
def make(name, w, h, roof_frac, roof_color, wall_kind, details, seed, chimney_at=None, wall_color=None):
    cv = Canvas(w, h)
    y_eave = int(h * roof_frac)
    if wall_kind == "plaster":
        plaster(cv, y_eave, h, wall_color or (206, 190, 158), seed)
    elif wall_kind == "siding":
        siding(cv, y_eave, h, wall_color or (140, 98, 62), seed=seed)
    else:
        stone_wall(cv, y_eave, h, wall_color or (118, 112, 108), seed=seed)
    foundation(cv, h)
    details(cv, y_eave, h)
    roof(cv, y_eave, roof_color, seed)
    wall_shadow(cv, y_eave)
    if chimney_at:
        cx, cw = chimney_at
        draw_chimney(cv, cx, cw, 6, int(y_eave * 0.5))
    img = cv.image()
    img.save(f"{OUT}/{name}.png")
    return img

def tavern_details(cv, y0, y1):
    w = cv.w
    for x in (0, 120, 250, 370, 500, 630, w - 14):
        timber(cv, x, y0, x + 14, y1 - 10)
    timber(cv, 0, y0, w, y0 + 10)
    timber(cv, 0, y0 + 112, w, y0 + 122)                                # floor beam
    for x in (40, 150, 530, 660):
        window(cv, x, y0 + 30, 56, 56, shutters=(110, 50, 40))
    for x in (280, 400):
        window(cv, x, y0 + 30, 56, 56, box=False)
    door(cv, w // 2, y1 - 10, 72, 116)
    # hanging sign with a tankard
    sx = w // 2 + 70
    cv.fill(cv.rect_mask(sx, y0 + 128, sx + 60, y0 + 132), (50, 40, 32))
    cv.fill(cv.rect_mask(sx + 8, y0 + 132, sx + 56, y0 + 172), (126, 86, 50))
    cv.fill(cv.rect_mask(sx + 20, y0 + 140, sx + 38, y0 + 164), (210, 168, 76))
    cv.fill(cv.rect_mask(sx + 18, y0 + 138, sx + 40, y0 + 144), (240, 234, 220))
    cv.fill(cv.rect_mask(sx + 38, y0 + 144, sx + 44, y0 + 158), (210, 168, 76))
    for lx in (w // 2 - 70, w // 2 + 46):                               # lanterns by the door
        cv.fill(cv.rect_mask(lx, y1 - 110, lx + 14, y1 - 90), (50, 44, 40))
        cv.fill(cv.rect_mask(lx + 3, y1 - 107, lx + 11, y1 - 94), (255, 214, 120))

def home_details(cv, y0, y1):
    w = cv.w
    for x in (60, w - 124):
        window(cv, x, y0 + 30, 60, 52, shutters=(62, 84, 110))
    door(cv, w // 2, y1 - 10, 64, 104)
    for x in (0, w - 12):
        timber(cv, x, y0, x + 12, y1 - 10, (100, 70, 44))

def smith_details(cv, y0, y1):
    w = cv.w; cx = w // 2
    cv.fill(cv.rect_mask(cx - 64, y1 - 112, cx + 64, y1 - 10), (34, 26, 22))
    yy = np.arange(cv.h)[:, None] * np.ones((1, cv.w))
    glow = cv.rect_mask(cx - 50, y1 - 56, cx + 50, y1 - 14)
    t = np.clip((yy - (y1 - 56)) / 42, 0, 1)
    cv.rgb[glow] = np.stack([255 - 20 * t, 150 - 70 * t, 50 - 30 * t], -1)[glow]
    cv.fill(cv.rect_mask(cx - 30, y1 - 44, cx + 30, y1 - 26), (255, 214, 120))
    timber(cv, cx - 72, y1 - 120, cx + 72, y1 - 110, (70, 48, 30))
    window(cv, 40, y0 + 36, 48, 44, box=False)
    window(cv, w - 88, y0 + 36, 48, 44, box=False)
    # anvil and barrel out front
    cv.fill(cv.rect_mask(46, y1 - 38, 104, y1 - 28), (64, 64, 70))
    cv.fill(cv.rect_mask(62, y1 - 28, 88, y1 - 12), (54, 54, 60))
    cv.fill(cv.rect_mask(46, y1 - 38, 104, y1 - 36), (110, 110, 118))
    cv.fill(cv.ellipse_mask(w - 100, y1 - 58, w - 60, y1 - 12), (108, 74, 44))
    cv.fill(cv.rect_mask(w - 100, y1 - 44, w - 60, y1 - 40), (60, 60, 64))

def house_details(cv, y0, y1):
    w = cv.w
    window(cv, 26, y0 + 18, 36, 30, shutters=None)
    window(cv, w - 62, y0 + 18, 36, 30, shutters=None)
    door(cv, w // 2, y1 - 10, 40, 64)

def guild_details(cv, y0, y1):
    house_details(cv, y0, y1)
    for bx in (6, cv.w - 22):                                          # banners
        cv.fill(cv.rect_mask(bx, y0 + 4, bx + 16, y0 + 50), (120, 40, 44))
        cv.fill(cv.poly_mask([(bx, y0 + 50), (bx + 16, y0 + 50), (bx + 8, y0 + 58)]), (120, 40, 44))
        cv.fill(cv.rect_mask(bx + 5, y0 + 16, bx + 11, y0 + 28), (220, 186, 90))

make("tavern", 760, 480, 0.48, (128, 52, 42), "plaster", tavern_details, 1, chimney_at=(600, 30))
make("homestead", 520, 360, 0.52, (64, 78, 98), "siding", home_details, 2, chimney_at=(90, 26))
make("blacksmith", 440, 360, 0.48, (56, 52, 58), "stone", smith_details, 3, chimney_at=(320, 36))
make("house_a", 224, 176, 0.5, (130, 56, 44), "plaster", house_details, 11, chimney_at=(164, 14))
make("house_b", 224, 176, 0.5, (62, 76, 102), "siding", house_details, 12, chimney_at=(40, 14))
make("house_c", 224, 176, 0.5, (100, 74, 50), "stone", guild_details, 13, chimney_at=(160, 14))

# Market stall: awning over a counter of goods
cv = Canvas(320, 160)
cv.fill(cv.rect_mask(10, 50, 20, 158), (86, 58, 36)); cv.fill(cv.rect_mask(300, 50, 310, 158), (86, 58, 36))
siding(cv, 98, 150, (120, 82, 50), 10, seed=21)
cv.a[:98] = 0
cv.a[:, :14] = np.where(cv.rect_mask(0, 0, 14, 160)[:, :14], cv.a[:, :14], cv.a[:, :14])
cv.fill(cv.rect_mask(14, 94, 306, 102), (150, 108, 70))
goods = [(176, 56, 44), (222, 168, 60), (104, 150, 60), (176, 56, 44), (150, 100, 176), (222, 168, 60)]
for i, c in enumerate(goods):
    x = 26 + i * 47
    cv.fill(cv.ellipse_mask(x, 80, x + 34, 102), (104, 72, 44))
    cv.fill(cv.ellipse_mask(x + 3, 82, x + 31, 90), (70, 48, 30))
    for j in range(5):
        cv.fill(cv.ellipse_mask(x + 3 + j * 6, 74 + (j % 2) * 4, x + 11 + j * 6, 82 + (j % 2) * 4), c)
        cv.fill(cv.ellipse_mask(x + 5 + j * 6, 75 + (j % 2) * 4, x + 8 + j * 6, 78 + (j % 2) * 4), tuple(min(255, v + 50) for v in c))
for i in range(10):
    c = (150, 44, 38) if i % 2 == 0 else (226, 214, 190)
    m = cv.rect_mask(i * 32, 0, i * 32 + 32, 56) | cv.poly_mask([(i * 32, 56), (i * 32 + 32, 56), (i * 32 + 16, 70)])
    cv.fill(m, c)
yy = np.arange(160)[:, None] * np.ones((1, 320))
aw = cv.rect_mask(0, 0, 320, 70)
cv.rgb[aw] *= (0.82 + 0.25 * (1 - np.clip(yy / 60, 0, 1)))[aw][..., None]
cv.fill(cv.rect_mask(0, 0, 320, 5), (120, 36, 30))
cv.image().save(f"{OUT}/market.png")
print("buildings v2 ok")
