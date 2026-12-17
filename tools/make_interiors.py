# Interior rooms: a background image per room (floor, rugs, back wall with windows
# and decorations, side walls, doorway) plus furniture, lights and ambience in
# maps/interiors.json. Everything at 2 pixels per world unit.
import json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

ART = "/home/claude/project-rune/art/interiors"
FURN_DIR = "/home/claude/project-rune/art/furniture"
JSON_OUT = "/home/claude/project-rune/maps/interiors.json"

# Solid footprint of each piece (world units, relative to its foot point).
SOLID = {
    "bar_counter": (-130, -30, 260, 30), "stool": (-6, -4, 12, 4), "table_set": (-26, -14, 52, 14),
    "barrel_stack": (-21, -14, 42, 14), "fireplace": (-37, -10, 74, 10), "bed": (-32, -62, 64, 62),
    "nightstand": (-10, -10, 20, 10), "bookshelf": (-30, -10, 60, 10), "bottle_shelf": (-35, -10, 70, 10),
    "potion_shelf": (-30, -10, 60, 10), "goods_shelf": (-35, -10, 70, 10), "chest": (-18, -12, 36, 12),
    "plant": (-8, -6, 16, 6), "dining_table": (-40, -20, 80, 20), "chair": (-8, -5, 16, 5),
    "long_table": (-74, -22, 148, 22), "forge": (-50, -30, 100, 30), "anvil": (-16, -10, 32, 10),
    "workbench": (-34, -14, 68, 14), "weapon_rack": (-32, -8, 64, 8), "trough": (-17, -10, 34, 10),
    "coal_pile": (-18, -8, 36, 8), "cauldron": (-20, -12, 40, 12), "counter": (-60, -26, 120, 26),
    "sacks": (-16, -10, 32, 10), "basket": (-10, -6, 20, 6), "stove": (-26, -14, 52, 14), "candelabra": (-6, -4, 12, 4),
    "wardrobe": (-33, -12, 66, 12), "dresser": (-42, -14, 84, 14), "keg_rack": (-54, -10, 108, 10),
    "firewood": (-30, -10, 60, 10), "crate_stack": (-33, -14, 66, 14), "armor_stand": (-12, -6, 24, 6),
    "side_table": (-9, -6, 18, 6), "big_plant": (-12, -8, 24, 8), "bench_long": (-56, -8, 112, 8),
    "bookstack": (-8, -5, 16, 5), "floor_lantern": (-6, -4, 12, 4),
}
FLAT = {"clutter_mugs", "scraps"}
LAMP_ITEMS = {"side_table": (-32, 130, 0.5), "floor_lantern": (-18, 120, 0.5)}

# Extra furniture so rooms feel lived-in (checked for overlaps before placing).
EXTRA = {
    "tavern": [["keg_rack", 260, 94], ["keg_rack", 640, 94], ["firewood", 186, 150], ["crate_stack", 846, 250],
               ["table_set", 860, 330], ["table_set", 60, 330], ["bench_long", 120, 250], ["side_table", 330, 530],
               ["side_table", 570, 530], ["big_plant", 44, 150], ["big_plant", 856, 470], ["clutter_mugs", 260, 360],
               ["clutter_mugs", 620, 440], ["clutter_mugs", 760, 470], ["floor_lantern", 860, 200], ["barrel_stack", 700, 160]],
    "house": [["wardrobe", 236, 94], ["dresser", 60, 300], ["firewood", 526, 150], ["big_plant", 520, 250],
              ["side_table", 170, 210], ["bookstack", 360, 120], ["floor_lantern", 220, 360], ["bench_long", 120, 360]],
    "blacksmith": [["armor_stand", 80, 270], ["armor_stand", 560, 270], ["crate_stack", 590, 160], ["firewood", 430, 130],
                   ["workbench", 140, 330], ["scraps", 280, 280], ["scraps", 380, 300], ["barrel_stack", 60, 170],
                   ["sacks", 120, 400], ["floor_lantern", 460, 380]],
    "guildhall": [["armor_stand", 250, 110], ["armor_stand", 450, 110], ["side_table", 140, 300], ["side_table", 560, 300],
                  ["big_plant", 46, 200], ["big_plant", 654, 200], ["bench_long", 120, 410], ["bench_long", 580, 410],
                  ["chest", 600, 160], ["bookstack", 170, 130], ["crate_stack", 90, 160]],
    "apothecary": [["dresser", 190, 96], ["big_plant", 480, 200], ["crate_stack", 70, 220], ["side_table", 330, 300],
                   ["bookstack", 160, 300], ["clutter_mugs", 260, 330], ["floor_lantern", 470, 350], ["basket", 360, 350]],
    "store": [["crate_stack", 480, 220], ["crate_stack", 70, 220], ["dresser", 200, 96], ["big_plant", 520, 380],
              ["bench_long", 400, 380], ["sacks", 140, 300], ["floor_lantern", 70, 380], ["side_table", 360, 230], ["barrel_stack", 520, 180]],
    "harbor_inn": [["keg_rack", 450, 94], ["crate_stack", 550, 260], ["firewood", 130, 150], ["bench_long", 120, 400],
                   ["side_table", 220, 300], ["big_plant", 40, 300], ["clutter_mugs", 400, 340], ["floor_lantern", 540, 380],
                   ["barrel_stack", 60, 200]],
    "farmhouse": [["wardrobe", 300, 94], ["firewood", 400, 140], ["crate_stack", 520, 240], ["big_plant", 520, 330],
                  ["dresser", 180, 94], ["bench_long", 290, 370], ["side_table", 160, 220], ["basket", 450, 300], ["sacks", 80, 360]],
}

def add_extras(room):
    w, h = room["size"]
    def rect(t, x, y):
        sx, sy, sw, sh = SOLID.get(t) or (-4, -4, 8, 4)
        return (x + sx, y + sy, sw, sh)
    def hit(a, b, pad=6):
        return a[0] - pad < b[0] + b[2] and b[0] < a[0] + a[2] + pad and a[1] - pad < b[1] + b[3] and b[1] < a[1] + a[3] + pad
    taken = [rect(f[0], f[1], f[2]) for f in room["furniture"]]
    walkway = (w / 2 - 40, h - 110, 80, 110)                    # keep the way in from the door clear
    for t, x, y in EXTRA.get(room["id"], []):
        r = rect(t, x, y)
        if r[0] < 18 or r[0] + r[2] > w - 18 or r[1] + r[3] > h - 18 or hit(r, walkway, 0):
            continue
        if any(hit(r, o) for o in taken):
            continue
        room["furniture"].append([t, x, y])
        taken.append(r)
        if t in LAMP_ITEMS:
            dy, rad, en = LAMP_ITEMS[t]
            room["lights"].append([x, y + dy, rad, CANDLE, en, True])
WARM, CANDLE, FIRE, DAY, GREEN = (1.0, 0.72, 0.42), (1.0, 0.80, 0.52), (1.0, 0.56, 0.26), (0.70, 0.80, 1.0), (0.45, 1.0, 0.55)

def noise(h, w, s, seed):
    g = np.random.default_rng(seed).uniform(-1, 1, (h // s + 2, w // s + 2))
    return ndi.zoom(g, s, order=1)[:h, :w]

# ---------------- floors ----------------
def floor_wood(W, H, base, seed, board=24):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.random.default_rng(seed)
    row = yy // board
    tone = r.uniform(-12, 12, (H // board + 2,))[row]
    off = r.integers(0, 300, (H // board + 2,))[row]
    seg = 180
    joint = ((xx + off) % seg) == 0
    streak = ndi.zoom(np.random.default_rng(seed + 9).uniform(-1, 1, (H // 2 + 2, W // 40 + 2)), (2, 40), order=1)[:H, :W]
    grain = streak * 5 + np.sin((xx + off) / 9.0) * 1.5            # long streaks along the boards
    rgb = np.array(base, float) + (tone + grain)[..., None]
    rel = yy % board
    rgb[rel == 0] = np.array(base) * 0.45
    rgb[rel == 1] += 14
    rgb[rel == board - 1] -= 16
    rgb[joint] = np.array(base) * 0.5
    return rgb

def floor_stone(W, H, base, seed):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.random.default_rng(seed)
    bh, bw = 40, 56
    row = yy // bh
    col = (xx + (row % 2) * (bw // 2)) // bw
    tone = r.uniform(-14, 14, (H // bh + 2, W // bw + 3))[row, col]
    ly, lx = yy % bh, (xx + (row % 2) * (bw // 2)) % bw
    rgb = np.array(base, float) + tone[..., None] + noise(H, W, 4, seed)[..., None] * 6
    rgb[(ly < 2) | (lx < 2)] += 14
    rgb[(ly > bh - 3) | (lx > bw - 3)] -= 20
    rgb[(ly == 0) | (lx == 0)] = np.array(base) * 0.5
    return rgb

# ---------------- walls ----------------
def wall_texture(W, Hw, kind, seed):
    yy, xx = np.mgrid[0:Hw, 0:W]
    if kind == "plaster":
        rgb = np.array((196, 178, 146), float) + noise(Hw, W, 6, seed)[..., None] * 9
        for x in range(0, W, 180):
            rgb[:, x:x + 16] = np.array((82, 56, 36), float) + noise(Hw, 16, 3, seed + x)[..., None] * 6 if x + 16 <= W else rgb[:, x:x + 16]
    elif kind == "stone":
        bh, bw = 24, 44
        row = yy // bh
        col = (xx + (row % 2) * (bw // 2)) // bw
        tone = np.random.default_rng(seed).uniform(-16, 16, (Hw // bh + 2, W // bw + 3))[row, col]
        ly, lx = yy % bh, (xx + (row % 2) * (bw // 2)) % bw
        rgb = np.array((112, 106, 102), float) + tone[..., None]
        rgb[(ly < 2) | (lx < 2)] += 16
        rgb[(ly > bh - 3) | (lx > bw - 3)] -= 22
        rgb[(ly == 0) | (lx == 0)] = (64, 58, 56)
    else:  # wood paneling
        r = np.random.default_rng(seed)
        rgb = np.zeros((Hw, W, 3))
        for x in range(0, W, 22):
            rgb[:, x:x + 22] = np.array((104, 70, 44), float) + r.uniform(-10, 10)
            rgb[:, x] = (60, 40, 26)
            rgb[:, x + 1] += 14
        rgb += (np.sin(yy / 5.0 + xx * 0.3) * 4)[..., None]
    return rgb

def window(d, x, y, w, h, curtain):
    d.rectangle((x - 6, y - 6, x + w + 6, y + h + 8), fill=(70, 48, 30))
    for k in range(h):
        t = k / h
        d.line((x, y + k, x + w, y + k), fill=(int(150 + 60 * t), int(184 + 40 * t), int(214 + 20 * t)))
    d.polygon([(x + 4, y + h * 0.6), (x + w * 0.45, y + 4), (x + w * 0.6, y + 4), (x + 4, y + h * 0.8)], fill=(214, 232, 240))
    d.rectangle((x + w // 2 - 2, y, x + w // 2 + 2, y + h), fill=(70, 48, 30))
    d.rectangle((x, y + h // 2 - 2, x + w, y + h // 2 + 2), fill=(70, 48, 30))
    d.rectangle((x - 10, y + h + 6, x + w + 10, y + h + 12), fill=(110, 78, 48))
    if curtain:
        for sx in (x - 14, x + w - 4):
            d.polygon([(sx, y - 10), (sx + 18, y - 10), (sx + 14, y + h + 4), (sx + 2, y + h + 4)], fill=curtain)
            d.line((sx + 9, y - 10, sx + 8, y + h + 4), fill=tuple(int(c * 0.75) for c in curtain), width=2)
        d.rectangle((x - 18, y - 14, x + w + 18, y - 9), fill=(92, 64, 40))

def painting(d, x, y, w, h):
    d.rectangle((x, y, x + w, y + h), fill=(150, 112, 56)); d.rectangle((x + 5, y + 5, x + w - 5, y + h - 5), fill=(120, 160, 190))
    d.rectangle((x + 5, y + h // 2, x + w - 5, y + h - 5), fill=(80, 120, 60))
    d.polygon([(x + 10, y + h // 2), (x + w // 3, y + 12), (x + w // 2, y + h // 2)], fill=(110, 110, 120))
    d.ellipse((x + w - 22, y + 9, x + w - 12, y + 19), fill=(250, 230, 150))

def banner(d, x, y, color, emblem=(220, 186, 90)):
    d.rectangle((x - 4, y - 4, x + 44, y), fill=(92, 64, 40))
    d.rectangle((x, y, x + 40, y + 90), fill=color)
    d.polygon([(x, y + 90), (x + 40, y + 90), (x + 20, y + 108)], fill=color)
    d.ellipse((x + 10, y + 26, x + 30, y + 46), fill=emblem); d.rectangle((x + 18, y + 46, x + 22, y + 66), fill=emblem)

def shield(d, x, y):
    d.polygon([(x, y), (x + 36, y), (x + 36, y + 24), (x + 18, y + 44), (x, y + 24)], fill=(140, 40, 40))
    d.line((x + 18, y, x + 18, y + 44), fill=(220, 186, 90), width=4); d.line((x, y + 14, x + 36, y + 14), fill=(220, 186, 90), width=4)
    for sx in (x - 14, x + 50):
        d.line((sx, y - 6, sx + 0, y + 50), fill=(150, 150, 160), width=3)

def herbs(d, x0, x1, y):
    d.line((x0, y, x1, y), fill=(120, 90, 60), width=2)
    for x in range(x0 + 10, x1, 26):
        d.line((x, y, x, y + 10), fill=(120, 90, 60))
        d.ellipse((x - 7, y + 8, x + 7, y + 30), fill=[(80, 120, 60), (110, 130, 70), (130, 100, 60)][(x // 26) % 3])

def nets(d, x, y, w, h):
    for k in range(0, w + h, 16):
        d.line((x + k, y, x + k - h, y + h), fill=(160, 140, 100), width=1)
        d.line((x + k - h, y, x + k, y + h), fill=(160, 140, 100), width=1)
    d.line((x, y, x + w, y), fill=(120, 90, 60), width=3)

def ship_wheel(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(110, 74, 44), width=6)
    for a in range(0, 360, 45):
        ex, ey = cx + math.cos(math.radians(a)) * (r + 10), cy + math.sin(math.radians(a)) * (r + 10)
        d.line((cx, cy, ex, ey), fill=(110, 74, 44), width=4)
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(80, 54, 32))

def map_board(d, x, y):
    d.rectangle((x, y, x + 90, y + 64), fill=(110, 76, 46)); d.rectangle((x + 5, y + 5, x + 85, y + 59), fill=(222, 206, 164))
    d.line((x + 14, y + 40, x + 40, y + 20), fill=(110, 90, 60), width=2); d.line((x + 40, y + 20, x + 72, y + 34), fill=(110, 90, 60), width=2)
    d.ellipse((x + 68, y + 30, x + 76, y + 38), fill=(170, 40, 40))

def plates(d, x, y):
    d.rectangle((x, y + 20, x + 90, y + 25), fill=(110, 76, 46))
    for k in range(4):
        d.ellipse((x + 4 + k * 22, y, x + 22 + k * 22, y + 20), fill=(226, 222, 210)); d.ellipse((x + 8 + k * 22, y + 4, x + 18 + k * 22, y + 16), fill=(90, 120, 170))

def pots(d, x, y):
    d.line((x, y, x + 120, y), fill=(60, 50, 44), width=3)
    for k, (w, h) in enumerate(((24, 20), (30, 24), (20, 18), (26, 22))):
        cx = x + 14 + k * 30
        d.line((cx, y, cx, y + 8), fill=(60, 50, 44))
        d.ellipse((cx - w // 2, y + 8, cx + w // 2, y + 8 + h), fill=(150, 90, 60) if k % 2 else (70, 70, 76))

def rug(d, x, y, w, h, base, border, accent):
    d.rounded_rectangle((x, y, x + w, y + h), 6, fill=border)
    d.rectangle((x + 8, y + 8, x + w - 8, y + h - 8), fill=base)
    for cx in range(x + 30, x + w - 20, 40):
        cy = y + h // 2
        d.polygon([(cx, cy - 14), (cx + 12, cy), (cx, cy + 14), (cx - 12, cy)], fill=accent)
    for k in range(x + 4, x + w - 4, 8):                                 # tassels
        d.line((k, y + h, k, y + h + 5), fill=border); d.line((k, y, k, y - 5), fill=border)

# ---------------- rooms ----------------
def build_room(room):
    w, h = room["size"]
    W, H = w * 2, h * 2
    Hw = room["wall_h"] * 2
    if room["floor"] == "stone":
        rgb = floor_stone(W, H, (110, 104, 98), 3)
    else:
        rgb = floor_wood(W, H, room.get("floor_color", (124, 86, 54)), 4)
    rgb[:Hw] = wall_texture(W, Hw, room["wall"], 5)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    for r_ in room.get("rugs", []):
        rug(d, r_[0] * 2, r_[1] * 2, r_[2] * 2, r_[3] * 2, *r_[4:])
    d.rectangle((0, 0, W, 18), fill=(54, 38, 26))                         # ceiling beam
    for x in range(0, W, 160):
        d.rectangle((x, 0, x + 12, 26), fill=(66, 46, 30))
    for wx in room.get("windows", []):
        window(d, wx * 2 - 32, 40, 64, 70, room.get("curtain"))
    for item in room.get("wall_decor", []):
        kind, x, y = item[0], item[1] * 2, item[2] * 2
        {"painting": lambda: painting(d, x, y, 76, 56), "banner": lambda: banner(d, x, y, tuple(item[3])),
         "shield": lambda: shield(d, x, y), "herbs": lambda: herbs(d, x, x + item[3] * 2, y),
         "nets": lambda: nets(d, x, y, item[3] * 2, item[4] * 2), "wheel": lambda: ship_wheel(d, x, y, 28),
         "map": lambda: map_board(d, x, y), "plates": lambda: plates(d, x, y), "pots": lambda: pots(d, x, y)}[kind]()
    d.rectangle((0, Hw - 14, W, Hw), fill=(70, 48, 30)); d.rectangle((0, Hw - 14, W, Hw - 11), fill=(110, 78, 48))   # baseboard
    # soft shadow where the wall meets the floor, and along the side walls
    a = np.array(img).astype(float)
    for k in range(22):
        a[Hw + k] *= 0.62 + 0.38 * (k / 22)
    for k in range(18):
        a[:, 32 + k] *= 0.7 + 0.3 * (k / 18); a[:, W - 33 - k] *= 0.7 + 0.3 * (k / 18)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    # side walls and the front wall with the doorway
    for x0 in (0, W - 32):
        d.rectangle((x0, 0, x0 + 31, H), fill=(58, 40, 28)); d.rectangle((x0 + (24 if x0 == 0 else 0), 0, x0 + (31 if x0 == 0 else 7), H), fill=(82, 58, 38))
    d.rectangle((0, H - 30, W, H), fill=(58, 40, 28)); d.rectangle((0, H - 30, W, H - 24), fill=(82, 58, 38))
    dx = W // 2
    d.rectangle((dx - 44, H - 30, dx + 44, H), fill=(24, 18, 14))
    d.rectangle((dx - 50, H - 34, dx + 50, H - 30), fill=(110, 78, 48))
    d.rectangle((dx - 40, H - 8, dx + 40, H), fill=(140, 120, 90))            # doormat
    img.save(f"{ART}/{room['id']}.png")

ROOMS = [
    {"id": "tavern", "name": "The Rusty Tankard", "size": [900, 560], "wall_h": 84, "floor": "wood", "wall": "plaster",
     "windows": [120, 300, 600, 780], "curtain": (120, 44, 40),
     "wall_decor": [["painting", 180, 4], ["shield", 690, 6], ["plates", 400, 10]],
     "rugs": [[270, 290, 360, 170, (120, 40, 36), (80, 30, 26), (196, 150, 70)]],
     "furniture": [["bar_counter", 450, 192], ["bottle_shelf", 380, 92], ["bottle_shelf", 522, 92],
                   ["stool", 360, 222], ["stool", 410, 222], ["stool", 460, 222], ["stool", 510, 222], ["stool", 560, 222],
                   ["fireplace", 120, 96], ["candelabra", 196, 104], ["barrel_stack", 820, 160], ["barrel_stack", 770, 140],
                   ["table_set", 220, 340], ["table_set", 400, 410], ["table_set", 580, 340], ["table_set", 740, 420],
                   ["table_set", 200, 480], ["table_set", 680, 500], ["plant", 46, 530], ["plant", 856, 530]],
     "lights": [[120, 70, 280, FIRE, 1.1, True], [450, 150, 230, WARM, 0.8, False],
                [220, 318, 120, CANDLE, 0.7, True], [400, 388, 120, CANDLE, 0.7, True], [580, 318, 120, CANDLE, 0.7, True],
                [740, 398, 120, CANDLE, 0.7, True], [200, 458, 120, CANDLE, 0.7, True], [680, 478, 120, CANDLE, 0.7, True],
                [120, 60, 110, DAY, 0.35, False], [300, 60, 110, DAY, 0.35, False], [600, 60, 110, DAY, 0.35, False],
                [780, 60, 110, DAY, 0.35, False]],
     "ambient": [0.42, 0.36, 0.33]},
    {"id": "house", "name": "Your House", "size": [560, 400], "wall_h": 76, "floor": "wood", "wall": "plaster",
     "windows": [170, 410], "curtain": (70, 90, 130),
     "wall_decor": [["painting", 250, 8]],
     "rugs": [[190, 220, 200, 120, (60, 80, 120), (40, 54, 84), (200, 180, 110)]],
     "furniture": [["bed", 82, 158], ["nightstand", 140, 100], ["bookshelf", 300, 92], ["fireplace", 470, 90],
                   ["chest", 82, 196], ["dining_table", 300, 300], ["chair", 270, 272], ["chair", 330, 272],
                   ["plant", 40, 376], ["plant", 520, 376], ["candelabra", 410, 100]],
     "lights": [[470, 62, 230, FIRE, 1.0, True], [140, 80, 110, CANDLE, 0.7, True], [300, 276, 120, CANDLE, 0.7, True],
                [410, 82, 90, CANDLE, 0.6, True], [170, 56, 110, DAY, 0.35, False], [410, 56, 100, DAY, 0.3, False]],
     "ambient": [0.44, 0.38, 0.35]},
    {"id": "blacksmith", "name": "The Forge", "size": [640, 440], "wall_h": 80, "floor": "stone", "wall": "stone",
     "windows": [520], "curtain": None,
     "wall_decor": [["shield", 120, 8], ["shield", 200, 10]],
     "furniture": [["forge", 320, 112], ["anvil", 320, 230], ["workbench", 130, 132], ["weapon_rack", 520, 96],
                   ["trough", 450, 240], ["coal_pile", 210, 220], ["barrel_stack", 580, 380], ["sacks", 70, 380]],
     "lights": [[320, 80, 330, FIRE, 1.3, True], [320, 210, 150, FIRE, 0.5, True], [520, 56, 110, DAY, 0.35, False]],
     "ambient": [0.36, 0.32, 0.30]},
    {"id": "guildhall", "name": "The Guildhall", "size": [700, 480], "wall_h": 84, "floor": "wood", "wall": "stone",
     "floor_color": (98, 66, 42), "windows": [200, 500], "curtain": (120, 40, 44),
     "wall_decor": [["banner", 40, 10, (120, 40, 44)], ["banner", 620, 10, (50, 70, 120)], ["map", 300, 8]],
     "rugs": [[180, 230, 340, 140, (110, 36, 40), (70, 24, 26), (210, 170, 80)]],
     "furniture": [["long_table", 350, 310], ["chair", 290, 262], ["chair", 350, 262], ["chair", 410, 262],
                   ["chair", 470, 262], ["chair", 230, 262], ["bookshelf", 110, 96], ["bookshelf", 590, 96],
                   ["fireplace", 350, 98], ["candelabra", 60, 130], ["candelabra", 640, 130], ["plant", 46, 450], ["plant", 654, 450]],
     "lights": [[350, 70, 250, FIRE, 1.0, True], [290, 290, 120, CANDLE, 0.7, True], [420, 290, 120, CANDLE, 0.7, True],
                [60, 112, 100, CANDLE, 0.7, True], [640, 112, 100, CANDLE, 0.7, True],
                [200, 60, 110, DAY, 0.3, False], [500, 60, 110, DAY, 0.3, False]],
     "ambient": [0.40, 0.35, 0.33]},
    {"id": "apothecary", "name": "The Apothecary", "size": [520, 380], "wall_h": 76, "floor": "wood", "wall": "wood",
     "windows": [260], "curtain": (70, 110, 70),
     "wall_decor": [["herbs", 40, 18, 120], ["herbs", 360, 18, 120]],
     "furniture": [["potion_shelf", 100, 92], ["potion_shelf", 420, 92], ["counter", 260, 200], ["cauldron", 420, 300],
                   ["basket", 90, 300], ["plant", 40, 350], ["candelabra", 180, 210], ["sacks", 110, 340]],
     "lights": [[420, 270, 160, GREEN, 0.9, True], [180, 190, 110, CANDLE, 0.7, True], [260, 56, 110, DAY, 0.35, False],
                [260, 180, 150, WARM, 0.5, False]],
     "ambient": [0.38, 0.36, 0.34]},
    {"id": "store", "name": "General Store", "size": [560, 400], "wall_h": 76, "floor": "wood", "wall": "wood",
     "windows": [280], "curtain": (140, 110, 60),
     "wall_decor": [["pots", 200, 30]],
     "rugs": [[200, 260, 160, 90, (120, 90, 50), (80, 60, 34), (190, 60, 50)]],
     "furniture": [["goods_shelf", 100, 92], ["goods_shelf", 460, 92], ["counter", 280, 212], ["sacks", 80, 330],
                   ["sacks", 120, 360], ["barrel_stack", 480, 340], ["basket", 360, 320], ["basket", 400, 330],
                   ["chest", 220, 360], ["candelabra", 190, 220]],
     "lights": [[280, 180, 170, WARM, 0.7, False], [190, 202, 100, CANDLE, 0.7, True], [280, 56, 120, DAY, 0.35, False]],
     "ambient": [0.44, 0.39, 0.35]},
    {"id": "harbor_inn", "name": "The Salt & Lantern", "size": [600, 420], "wall_h": 80, "floor": "wood", "wall": "wood",
     "floor_color": (112, 84, 58), "windows": [130, 470], "curtain": (50, 80, 110),
     "wall_decor": [["nets", 210, 14, 90, 46], ["wheel", 360, 38]],
     "rugs": [[220, 280, 160, 100, (50, 70, 100), (34, 48, 70), (200, 190, 150)]],
     "furniture": [["bar_counter", 300, 186], ["bottle_shelf", 300, 92], ["stool", 230, 214], ["stool", 280, 214],
                   ["stool", 330, 214], ["stool", 380, 214], ["table_set", 140, 320], ["table_set", 470, 320],
                   ["table_set", 300, 380], ["barrel_stack", 540, 170], ["fireplace", 70, 96], ["plant", 560, 396]],
     "lights": [[70, 68, 230, FIRE, 1.0, True], [300, 150, 200, WARM, 0.7, False], [140, 298, 110, CANDLE, 0.7, True],
                [470, 298, 110, CANDLE, 0.7, True], [300, 358, 110, CANDLE, 0.7, True],
                [130, 56, 110, DAY, 0.3, False], [470, 56, 110, DAY, 0.3, False]],
     "ambient": [0.40, 0.37, 0.36]},
    {"id": "farmhouse", "name": "Westvale Farmhouse", "size": [560, 400], "wall_h": 76, "floor": "wood", "wall": "plaster",
     "windows": [200, 380], "curtain": (150, 110, 60),
     "wall_decor": [["plates", 250, 30], ["herbs", 420, 18, 100]],
     "rugs": [[200, 230, 170, 110, (140, 100, 50), (90, 64, 34), (110, 140, 70)]],
     "furniture": [["stove", 470, 104], ["dining_table", 290, 300], ["chair", 260, 272], ["chair", 320, 272],
                   ["bed", 82, 158], ["chest", 82, 196], ["sacks", 470, 360], ["basket", 410, 360], ["basket", 290, 268],
                   ["plant", 40, 376], ["candelabra", 150, 100]],
     "lights": [[470, 90, 200, FIRE, 0.9, True], [290, 276, 120, CANDLE, 0.7, True], [150, 82, 100, CANDLE, 0.6, True],
                [200, 56, 110, DAY, 0.35, False], [380, 56, 110, DAY, 0.35, False]],
     "ambient": [0.45, 0.40, 0.36]},
]

def add_sconces_and_fill(room):
    """Sconces along the back wall where there's room, and a soft fill light so no corner is black."""
    w, h = room["size"]; wall = room["wall_h"]
    busy = [x for x in room.get("windows", [])]
    busy += [f[1] for f in room["furniture"] if f[2] < wall + 40]
    busy += [it[1] + 20 for it in room.get("wall_decor", [])]
    x = 90
    while x < w - 70:
        if all(abs(x - b) > 70 for b in busy):
            room["furniture"].append(["sconce", x, wall - 22])
            room["lights"].append([x, wall - 40, 170, CANDLE, 0.45, True])
            busy.append(x)
            x += 200
        else:
            x += 30
    room["lights"].append([w / 2, h * 0.55, max(w, h) * 0.75, WARM, 0.22, False])
    # brighter base light: keeps every detail readable, fires still glow
    room["ambient"] = [min(1.0, c + 0.22) for c in room["ambient"]]
    # soften strong lights a little so they don't wash out
    room["lights"] = [[l[0], l[1], l[2] * 1.1, l[3], round(l[4] * 0.85, 3), l[5]] for l in room["lights"]]

SOLID["sconce"] = None
out = {"solids": {k: (list(v) if v else []) for k, v in SOLID.items()}, "rooms": {}}
for room in ROOMS:
    add_extras(room)
    add_sconces_and_fill(room)
    build_room(room)
    w, h = room["size"]
    out["rooms"][room["id"]] = {
        "name": room["name"], "size": [w, h], "wall_h": room["wall_h"],
        "background": f"res://art/interiors/{room['id']}.png",
        "spawn": [w / 2, h - 50], "door": [w / 2, h - 26],
        "furniture": [[f[0], f[1], f[2], f[0] in FLAT] for f in room["furniture"]],
        "lights": [[l[0], l[1], l[2], list(l[3]), l[4], l[5]] for l in room["lights"]],
        "ambient": room["ambient"],
    }
json.dump(out, open(JSON_OUT, "w"), indent=1)
print("rooms:", list(out["rooms"]))
