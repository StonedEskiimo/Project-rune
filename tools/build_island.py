# Step 3: roads, the new city, harbor, village, castle ruins, scenery -> island.json
import numpy as np, cv2, json, base64, math
from PIL import Image
from scipy import ndimage as ndi

S = np.load("step2.npz")
ter, zone = S["ter"].copy(), S["zone"].copy()
CITY, HARBOR, FARMS, VILLAGE, CASTLE = S["CITY"], S["HARBOR"], S["FARMS"], S["VILLAGE"], S["CASTLE"]
T = json.load(open("terrain_ids.json"))
H, W = ter.shape
CELL = 16
# Rivers look and act like shallow water, so they share it; their number becomes
# the worn "yard" ground around buildings.
ter[ter == T["river"]] = T["shallow"]
T["yard"] = T.pop("river")
SOLID_T = [T["deep"], T["shallow"], T["rock"], T["mountain"]]
WATER_T = [T["deep"], T["shallow"]]
rng = np.random.default_rng(2026)
yy, xx = np.mgrid[0:H, 0:W]

# Remove the blotchy traced paths; roads are laid by hand below.
ter[ter == T["dirt"]] = T["grass"]
# ...but keep the farm lanes
ter[FARMS & (ter == T["grass"])] = T["dirt"]

CX, CY = 687, 318                     # city center, in cells
CENTER = np.array([CX * CELL, CY * CELL], float)

def paint_line(points, kind, width):
    m = np.zeros((H, W), np.uint8)
    cv2.polylines(m, [np.array(points, np.int32)], False, 1, thickness=width)
    m = m.astype(bool)
    water = np.isin(ter, WATER_T) & m
    land = m & ~np.isin(ter, [T["mountain"]]) & ~water
    ter[land] = T[kind]
    ter[water] = T["planks"]          # bridges where roads cross water
    return m

# ---- The city: grass parks, a fountain plaza, 8 cobbled streets and a ring street ----
city_ground = CITY & ~np.isin(ter, WATER_T)
ter[city_ground] = T["grass"]
ang8 = [i * math.pi / 4 for i in range(8)]
street_mask = np.zeros((H, W), bool)
for a in ang8:
    end = (CX + 245 * math.cos(a), CY + 158 * math.sin(a))
    street_mask |= paint_line([(CX, CY), end], "cobble", 5)
ring = cv2.ellipse2Poly((CX, CY), (150, 96), 0, 0, 360, 4)
street_mask |= paint_line([tuple(p) for p in ring] + [tuple(ring[0])], "cobble", 5)
plaza = ((xx - CX) ** 2 + (yy - CY) ** 2) <= 28 ** 2
ter[plaza] = T["plaza"]

# ---- Roads out to every district (dirt), following the picture's roads ----
roads = [
    [(447, 318), (400, 326), (330, 350), (250, 365), (175, 370)],              # west to Westvale
    [(517, 208), (470, 170), (400, 140), (320, 120), (240, 140)],              # north-west forest
    [(687, 163), (690, 125), (670, 90)],                                       # north to the highlands
    [(857, 208), (895, 195), (905, 200)],                                      # north-east to the castle gate
    [(927, 318), (1000, 325), (1080, 330), (1170, 350)],                       # east fields
    [(857, 428), (905, 455), (960, 490), (1010, 520)],                         # south-east to the harbor
    [(687, 473), (687, 545), (690, 640)],                                      # south through the farms
    [(517, 428), (450, 450), (380, 470), (300, 500), (240, 520)],              # south-west
    [(175, 370), (140, 300), (120, 230)],                                      # village north
    [(1080, 330), (1090, 260), (1075, 230)],                                   # east fields to the castle east gate
    [(990, 520), (1060, 545)],                                                  # harbor street
]
for r in roads:
    paint_line(r, "dirt", 3)

# ---- Castle ruins: broken outer wall with gates, overgrown courtyard ----
ccx, ccy, crx, cry = 990, 165, 125, 88
rad = np.sqrt(((xx - ccx) / crx) ** 2 + ((yy - ccy) / cry) ** 2)
angle = np.degrees(np.arctan2((yy - ccy) / cry, (xx - ccx) / crx))
gates = (np.abs(angle - 180) < 7) | (np.abs(angle + 180) < 7) | (np.abs(angle - 90) < 7) | (np.abs(angle) < 6) | (np.abs(angle - 125) < 6)
wall = (rad > 0.86) & (rad <= 1.0) & ~gates & ~np.isin(ter, WATER_T)
inner = rad <= 0.86
inner_land = inner & ~np.isin(ter, WATER_T)
ter[inner_land] = T["grass"]
ter[wall] = T["rock"]
# Stone paths from each gate to the keep, a paved court round the keep,
# and the floors of four fallen halls. The rest is overgrown grass.
GATE_ANGLES = (180, 90, 0, 125)
def rim(a, k=1.0):
    return (ccx + crx * k * math.cos(math.radians(a)), ccy + cry * k * math.sin(math.radians(a)))
for a in GATE_ANGLES:
    m = np.zeros((H, W), np.uint8)
    cv2.polylines(m, [np.array([(ccx, ccy), rim(a, 1.02)], np.int32)], False, 1, thickness=4)
    ter[m.astype(bool) & ~np.isin(ter, WATER_T)] = T["flagstone"]
KEEP_COURT = (ccx - 34, ccy - 20, ccx + 34, ccy + 24)          # cells: x0, y0, x1, y1
ter[KEEP_COURT[1]:KEEP_COURT[3], KEEP_COURT[0]:KEEP_COURT[2]] = T["flagstone"]
HALLS = []                                                      # cells: x0, y0, x1, y1
for a in (35, 145, 215, 325):
    hx_, hy_ = rim(a, 0.58)
    w_, h_ = 22, 14
    HALLS.append((int(hx_ - w_ / 2), int(hy_ - h_ / 2), int(hx_ + w_ / 2), int(hy_ + h_ / 2)))
for (x0_, y0_, x1_, y1_) in HALLS:
    ter[y0_:y1_, x0_:x1_][~np.isin(ter[y0_:y1_, x0_:x1_], WATER_T)] = T["flagstone"]
GRAVEYARD = rim(-90, 0.62)                                      # north side of the courtyard
_over = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 6)
ter[inner_land & (ter == T["grass"]) & (_over > 0.045)] = T["forest"]  # overgrown patches

# ---- Harbor: piers into the water ----
piers = [[(1040, 560), (1040, 610)], [(1060, 560), (1075, 600)], [(1085, 555), (1110, 590)], [(990, 600), (990, 625)]]
for p in piers:
    m = np.zeros((H, W), np.uint8)
    cv2.polylines(m, [np.array(p, np.int32)], False, 1, thickness=3)
    ter[m.astype(bool)] = T["planks"]

# Re-mark the city zone over the streets/bridges, and the harbor
zone[CITY] = 1

# ---- Beaches: sand along the sea coast (not rivers or lakes) ----
_wat = np.isin(ter, WATER_T)
_lab, _n = ndi.label(_wat)
_edge_labels = set(np.unique(np.concatenate([_lab[0], _lab[-1], _lab[:, 0], _lab[:, -1]]))) - {0}
sea = np.isin(_lab, list(_edge_labels))
sea_dist = ndi.distance_transform_edt(~sea)
_soft = np.isin(ter, [T["grass"], T["forest"]]) & ~CITY & ~CASTLE & ~FARMS
_wob = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 6) * 9          # wavy inner edge
ter[_soft & (sea_dist <= 4 + np.clip(_wob, -2, 3))] = T["sand"]
# The harbor beach: wide and long, running both ways along the shore
_hb = np.zeros((H, W), bool)
_hb[500:720, 930:1210] = True
ter[_hb & np.isin(ter, [T["grass"], T["forest"]]) & (sea_dist <= 17 + np.clip(_wob, -3, 4))] = T["sand"]

# =====================================================================
# Objects (world units). Each: [type, x, y] where (x, y) is the foot.
# =====================================================================
decor, buildings = [], []
occupied = []                      # rects (x, y, w, h) that scenery must avoid

def free(rect, pad=8):
    x, y, w, h = rect
    for (ox, oy, ow, oh) in occupied:
        if x - pad < ox + ow and ox < x + w + pad and y - pad < oy + oh and oy < y + h + pad:
            return False
    return True

def cells_ok(rect, allowed):
    x, y, w, h = rect
    c0, c1 = int(x // CELL), int((x + w) // CELL)
    r0, r1 = int(y // CELL), int((y + h) // CELL)
    if c0 < 0 or r0 < 0 or c1 >= W or r1 >= H:
        return False
    return np.isin(ter[r0:r1 + 1, c0:c1 + 1], allowed).all()

from PIL import Image as _Img
_SIZES = {}
def art_size(name):
    """Width and height of a building picture, read from art/buildings/."""
    if name not in _SIZES:
        _SIZES[name] = _Img.open(f"/home/claude/project-rune/art/buildings/{name}.png").size
    return _SIZES[name]

def add_building(image, fx, fy, w, h, allowed=(T["grass"], T["sand"], T["dirt"], T["forest"]), force=False):
    rect = (fx - w / 2, fy - h, w, h)
    if not force and (not free(rect, 10) or not cells_ok(rect, list(allowed))):
        return False
    buildings.append([image, round(fx), round(fy), w, h])
    occupied.append(rect)
    return True

def add(type_, x, y, rect=None):
    if type_ in ("tree", "tree_dark"):                  # three shapes of each tree
        type_ += ["", "_2", "_3"][int(rng.integers(3))]
    decor.append([type_, round(float(x), 1), round(float(y), 1)])
    if rect:
        occupied.append((x + rect[0], y + rect[1], rect[2], rect[3]))

# Key buildings around the plaza, between the streets
def around(angle_deg, dist):
    a = math.radians(angle_deg)
    return CENTER + np.array([math.cos(a), math.sin(a)]) * dist

key = {}
K = 2.0                                       # everything outdoors is drawn and sized at 2x
for name, img, ang, dist, w, h in [("Tavern", "grand_inn", -112.5, 1560, 592, 334),
                                    ("Homestead", "homestead", -64, 1300, *art_size("homestead")),
                                    ("Blacksmith", "blacksmith", -160, 1200, *art_size("blacksmith")),
                                    ("Guildhall", "house_c", -22.5, 1100, *art_size("guild_hall"))]:
    fx, fy = around(ang, dist)
    add_building(img, fx, fy, w, h, force=True)
    key[name] = (fx, fy)
for name in ("Tavern", "Homestead", "Blacksmith", "Guildhall"):
    fx, fy = key[name]
    occupied.append((fx - 130, fy, 260, 180))          # keep the front of each building clear
market_spots = []
for ang in (67.5, 112.5):
    fx, fy = around(ang, 900)
    add_building("market", fx, fy, *art_size("market"), force=True)
    market_spots.append((fx, fy))
fountain = CENTER
add("fountain", fountain[0], fountain[1] + 60, (-88, -80, 176, 88))
jb = CENTER + np.array([260, 300])
add("jobboard", jb[0], jb[1], (-30, -8, 60, 10))
well = CENTER + np.array([-300, 280])
add("well", well[0], well[1], (-36, -72, 72, 72))
for a in range(0, 360, 30):                                      # lamps around the plaza
    p = CENTER + np.array([math.cos(math.radians(a + 15)), math.sin(math.radians(a + 15))]) * 430
    if min(np.hypot(*(p - jb)), np.hypot(*(p - well))) < 140:
        continue
    add("lamp", p[0], p[1], (-6, -6, 12, 8))
# dress the plaza: flowerbeds round the fountain, benches facing it, shade trees, pots
for a in range(0, 360, 30):
    p = CENTER + np.array([math.cos(math.radians(a)), math.sin(math.radians(a)) * 0.8]) * 165 + np.array([0, 40])
    decor.append(["flowerbed", round(float(p[0]), 1), round(float(p[1]), 1)])
for a in (200, 340, 160, 20):
    p = CENTER + np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * 250 + np.array([0, 40])
    add("bench", p[0], p[1], (-24, -6, 48, 8))
for a in (225, 315, 135, 45):
    p = CENTER + np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * 360
    add("tree", p[0], p[1], (-14, -12, 28, 14))
    decor.append(["flowerbed", round(float(p[0] - 40), 1), round(float(p[1] + 6), 1)])
    decor.append(["flowerbed", round(float(p[0] + 40), 1), round(float(p[1] + 6), 1)])
for dx in (-90, 90):
    add("flowerpot", jb[0] + dx * 0.6, jb[1] + 6, (-8, -6, 16, 8))
add("barrel", well[0] + 60, well[1] - 6, (-12, -12, 24, 14))
add("bench", well[0] - 80, well[1] + 10, (-24, -6, 48, 8))


# Houses lining the streets
HOUSES = ["house_a", "house_b", "house_c"]
# Town houses (your art): taller, timber-framed, used in Lanternhold's streets.
TOWN = [("town_gable", 354, 244), ("town_tall", 238, 246), ("town_narrow", 210, 265)]
def city_house():
    """Mostly town houses in the city, with some cottages mixed in."""
    if rng.random() < 0.55:
        return TOWN[int(rng.integers(len(TOWN)))]
    h_ = HOUSES[int(rng.integers(3))]
    return (h_, *art_size(h_))
# The Tailor and the Bakery: one each, facing the plaza
for img, ang, w_, h_ in (("tailor", 157.5, 288, 233), ("bakery", 22.5, 307, 223)):
    fx, fy = around(ang, 1080)
    add_building(img, fx, fy, w_, h_, force=True)
    occupied.append((fx - 120, fy, 240, 150))
def line_houses(p0, p1, step=290, side_off=160):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0; L = np.linalg.norm(d); u = d / L; n = np.array([-u[1], u[0]])
    t = 0.0
    while t < L:
        for s in (-1, 1):
            c = p0 + u * t + n * s * side_off
            fy = c[1] + 88
            img, w_, h_ = city_house()
            add_building(img, c[0], fy, w_, h_)
        t += step + rng.integers(0, 40)
for a in ang8:
    p0 = CENTER + np.array([math.cos(a), math.sin(a)]) * 820
    p1 = np.array([(CX + 200 * math.cos(a)) * CELL, (CY + 120 * math.sin(a)) * CELL])
    line_houses(p0, p1)
for i in range(len(ring) - 1):
    a, bpt = ring[i] * CELL, ring[i + 1] * CELL
    line_houses(a, bpt, step=320)

# Fill the city blocks with houses, leaving gaps for small parks
for gy in np.arange((CY - 118) * CELL, (CY + 118) * CELL, 250):
    for gx in np.arange((CX - 195) * CELL, (CX + 195) * CELL, 290):
        jx, jy = gx + rng.uniform(-14, 14), gy + rng.uniform(-10, 10)
        e = ((jx / CELL - CX) / 190) ** 2 + ((jy / CELL - CY) / 115) ** 2
        if e > 1.0 or np.hypot(jx - CENTER[0], jy - CENTER[1]) < 1900 or rng.random() < 0.3:
            continue
        img, w_, h_ = city_house()
        add_building(img, jx, jy, w_, h_)

# Westvale village: houses around a small green with a well
vx, vy = 175 * CELL, 370 * CELL
add("well", vx, vy + 100, (-36, -72, 72, 72))
for k in range(22):
    a = rng.uniform(0, 2 * math.pi); dist = rng.uniform(360, 1400)
    h_ = HOUSES[int(rng.integers(3))]
    add_building(h_, vx + math.cos(a) * dist, vy + math.sin(a) * dist * 0.8, *art_size(h_))

# Harbor: warehouses, houses, crates, a ship at the end of the long pier
hx, hy = 1010 * CELL, 545 * CELL
# A sandy beach along the harbor shore (good digging, right by Marina's stall).
from scipy import ndimage as _ndi
_water = np.isin(ter, WATER_T)
# (the big harbor beach is painted with the other beaches, above)
# Marina's shell stall: on the beach sand nearest the harbor, with Marina beside it.
npcs = {}
best = None
sy_, sx_ = np.nonzero(ter == T["sand"])
order = np.argsort(np.hypot(sx_ * CELL - hx, sy_ * CELL - hy))
for k in order[::3][:4000]:
    fx, fy = sx_[k] * CELL + 8, sy_[k] * CELL + 8
    area = (fx - 200, fy - 140, 440, 230)              # stall + Marina + room in front
    c0, r0 = int(area[0] // CELL), int(area[1] // CELL)
    c1, r1 = int((area[0] + area[2]) // CELL), int((area[1] + area[3]) // CELL)
    if r0 < 0 or c0 < 0 or r1 >= ter.shape[0] or c1 >= ter.shape[1]:
        continue
    sand_share = (ter[r0:r1, c0:c1] == T["sand"]).mean()
    land = [T["sand"], T["grass"], T["dirt"]]
    stall = (fx - 190, fy - 230, 420, 300)             # shop, Marina by the door, a strip in front
    if sand_share > 0.3 and free(stall, 0) and cells_ok(stall, land):
        best = (fx, fy)
        break
if best:
    add_building("shell_shop", best[0], best[1], 328, 223, force=True)
    npcs["shells"] = [round(best[0] - 40), round(best[1] + 34)]      # Marina out front, under the awning
    occupied.append((best[0] - 200, best[1], 420, 110))  # keep the front of the shop clear
    print("shell shop at", [round(v) for v in best])
else:
    print("WARNING: no beach spot for the shell stall")
# The Salt & Lantern (your anchor building), on open ground near the harbor
harbor_inn_b = None
for r in range(200, 1600, 60):
    for k in range(int(r / 30)):
        a = 2 * math.pi * k / int(r / 30)
        fx, fy = hx + math.cos(a) * r, hy + math.sin(a) * r * 0.6
        area = (fx - 140, fy - 260, 280, 360)
        if free(area, 0) and cells_ok(area, [T["grass"], T["dirt"], T["sand"]]):
            add_building("harbor_house", fx, fy, 242, 253, force=True)
            occupied.append((fx - 110, fy, 220, 120))
            harbor_inn_b = (fx, fy)
            break
    if harbor_inn_b:
        break
print("harbor inn at", harbor_inn_b)
for k in range(14):
    a = rng.uniform(0, 2 * math.pi); dist = rng.uniform(220, 1000)
    h_ = HOUSES[int(rng.integers(3))]
    add_building(h_, hx + math.cos(a) * dist, hy + math.sin(a) * dist * 0.6, *art_size(h_),
                 allowed=(T["grass"], T["dirt"], T["forest"]))
add("ship", 1052 * CELL, 640 * CELL)
for k in range(16):
    p = np.array([hx, hy]) + rng.uniform(-500, 500, 2) * np.array([1, 0.5])
    r = (p[0] - 16, p[1] - 16, 32, 20)
    if free(r) and cells_ok(r, [T["grass"], T["dirt"], T["sand"], T["planks"]]):
        add(["crate", "barrel"][k % 2], p[0], p[1], (-14, -14, 28, 16))

# Castle ruins: towers on the wall, broken walls and pillars inside
for a in range(0, 360, 36):
    if any(abs(((a - g + 180) % 360) - 180) < 12 for g in (180, 90, 0, 125)):
        continue
    x = (ccx + crx * 0.93 * math.cos(math.radians(a))) * CELL
    y = (ccy + cry * 0.93 * math.sin(math.radians(a))) * CELL
    add("ruin_tower", x, y, (-44, -32, 88, 36))

# =====================================================================
# Buildings you can walk into: doors, where you come back out, shop signs
# =====================================================================
ROOMS = json.load(open("/home/claude/project-rune/maps/interiors.json"))["rooms"]
def nearest(image_prefix, point, exclude=()):
    best, bd = None, 1e18
    for b in buildings:
        if b[0].startswith(image_prefix) and tuple(b) not in exclude:
            d2 = (b[1] - point[0]) ** 2 + (b[2] - point[1]) ** 2
            if d2 < bd:
                best, bd = b, d2
    return best
enter = {}                                    # room id -> building
enter["tavern"] = nearest("grand_inn", CENTER)
enter["house"] = nearest("homestead", CENTER)
enter["blacksmith"] = nearest("blacksmith", CENTER)
enter["guildhall"] = nearest("house_c", key["Guildhall"])
enter["apothecary"] = nearest("house_a", CENTER, {tuple(enter["guildhall"])})
enter["store"] = nearest("house_b", CENTER)
enter["harbor_inn"] = nearest("harbor_house", (hx, hy))
enter["farmhouse"] = nearest("house", (vx, vy))
# Special buildings get their own fronts so you can spot them from the street.
SPECIAL_ART = {"guildhall": "guild_hall", "apothecary": "apothecary_shop", "store": "general_store",
               "farmhouse": "farmhouse"}
for rid, art in SPECIAL_ART.items():
    enter[rid][0] = art
    enter[rid][3], enter[rid][4] = art_size(art)
SIGNS = {"apothecary": "sign_potion", "store": "sign_store", "farmhouse": "sign_farm",
         "guildhall": "sign_guild", "blacksmith": "sign_smith"}
LABELS = {"house": "Enter your house"}
DOOR_DX = {"grand_inn": -76, "apothecary_shop": 53, "homestead": 50}                          # world units from the building's middle to its door
for rid, b in enter.items():
    _, fx, fy, w, h = b
    room = ROOMS[rid]
    door_inside = [room["spawn"][0], room["spawn"][1]]
    LABELS.setdefault(rid, "Enter " + room["name"])
    fx += DOOR_DX.get(b[0], 0)                       # door isn't always in the middle of the art
    doors_extra = {"pos": [fx, fy + 22], "to": rid, "to_pos": door_inside, "label": LABELS[rid]}
    enter[rid] = (b, doors_extra)
    if rid in SIGNS:
        add(SIGNS[rid], fx + w / 2 - 10, fy + 40, (-6, -8, 12, 8))
    occupied.append((fx - 50, fy, 100, 70))            # keep the doorstep clear

# =====================================================================
# Dress up every building: shadow, worn yard, a path to the street, props
# =====================================================================
from collections import deque
bmask = np.zeros((H, W), bool)
for _, fx, fy, w, h in buildings:
    bmask[int((fy - h) // CELL):int(fy // CELL), int((fx - w / 2) // CELL):int((fx + w / 2) // CELL) + 1] = True
solid_ground = np.isin(ter, SOLID_T)
PAVED_T = [T["cobble"], T["plaza"], T["dirt"], T["planks"]]
YARD_OK = [T["grass"], T["forest"]]          # sand stays sand round the beach shops
PROP_OK = [T["grass"], T["forest"], T["sand"], T["yard"]]

def door_path(fx, fy, width=1):
    """Shortest walk from the door to the nearest road; painted as dirt."""
    sr, sc = int((fy + 10) // CELL), int(fx // CELL)
    if not (0 <= sr < H and 0 <= sc < W):
        return
    if np.isin(ter[sr, sc], PAVED_T):
        return
    prev = {(sr, sc): None}
    q = deque([(sr, sc)])
    goal = None
    while q:
        r, c = q.popleft()
        if abs(r - sr) > 45 or abs(c - sc) > 45:
            continue
        if (r, c) != (sr, sc) and ter[r, c] in PAVED_T:
            goal = (r, c)
            break
        for dr, dc in ((1, 0), (0, -1), (0, 1), (-1, 0)):
            n = (r + dr, c + dc)
            if n in prev or not (0 <= n[0] < H and 0 <= n[1] < W):
                continue
            if bmask[n] or solid_ground[n]:
                continue
            prev[n] = (r, c)
            q.append(n)
    if goal is None:
        return
    node = prev[goal]
    while node is not None:
        r, c = node
        if ter[r, c] != T["sand"]:                    # on the beach the walk to the door stays sand
            ter[r, c] = T["dirt"]
        if width > 1 and c + 1 < W and not bmask[r, c + 1] and not solid_ground[r, c + 1] and ter[r, c + 1] != T["sand"]:
            ter[r, c + 1] = T["dirt"]
        node = prev[node]

def place(type_, x, y, rect, allowed=PROP_OK, pad=0):
    r = (x + rect[0], y + rect[1], rect[2], rect[3])
    if free(r, pad) and cells_ok(r, allowed):
        add(type_, x, y, rect)
        return True
    return False

R_HEDGE, R_POT, R_WOOD, R_BARREL, R_CRATE = (-28, -12, 56, 14), (-8, -6, 16, 8), (-24, -12, 48, 14), (-12, -12, 24, 14), (-14, -14, 28, 16)
R_FENCE_H, R_FENCE_V, R_BENCH, R_TABLE, R_CART, R_HAY = (-32, -6, 64, 8), (-6, -72, 12, 72), (-24, -6, 48, 8), (-26, -16, 52, 18), (-36, -16, 72, 18), (-20, -12, 40, 14)
R_TREE = (-14, -12, 28, 14)

for image, fx, fy, w, h in buildings:
    decor.append(["shadow_" + image, float(fx), float(fy + 12)])
    # worn yard around the base
    c0, c1 = int((fx - w / 2) // CELL) - 1, int((fx + w / 2) // CELL) + 1
    r0, r1 = int((fy - h) // CELL), int(fy // CELL) + 2
    sub = ter[r0:r1 + 1, c0:c1 + 1]
    m = np.isin(sub, YARD_OK) & ~bmask[r0:r1 + 1, c0:c1 + 1]
    sub[m] = T["yard"]
for image, fx, fy, w, h in buildings:
    door_path(fx, fy, 2 if image in ("tavern", "homestead", "blacksmith") else 1)

for image, fx, fy, w, h in buildings:
    x0, x1, top = fx - w / 2, fx + w / 2, fy - h
    far_out = np.hypot(fx - CENTER[0], fy - CENTER[1]) > 1500
    if image.startswith("house") or image.startswith("town_") or image in ("tailor", "bakery", "harbor_house", "shell_shop", "homestead", "guild_hall", "apothecary_shop", "general_store", "inn", "farmhouse"):
        for side in (-1, 1):                                       # hedge or flower bed beside the door
            hx = fx + side * (w / 2 - 36)
            if rng.random() < 0.55:
                place("hedge", hx, fy + 16, R_HEDGE)
            else:
                decor.append(["flowerbed", round(hx, 1), round(fy + 14.0, 1)])
        if rng.random() < 0.45:                                    # pots by the door
            place("flowerpot", fx - 52, fy + 18, R_POT)
            place("flowerpot", fx + 52, fy + 18, R_POT)
        side = 1 if rng.random() < 0.5 else -1                    # a little clutter to one side
        sx = (x1 + 28) if side > 0 else (x0 - 28)
        pick = rng.random()
        if pick < 0.35:
            place("woodpile", sx, fy - 8, R_WOOD)
        elif pick < 0.65:
            place("barrel", sx, fy - 12, R_BARREL); place("barrel", sx + side * 24, fy - 4, R_BARREL)
        elif pick < 0.85:
            place("crate", sx, fy - 8, R_CRATE); place("barrel", sx, fy - 40, R_BARREL)
        if rng.random() < 0.45:                                    # a tree behind, peeking over the roof
            place(["tree", "tree", "tree_dark"][int(rng.integers(3))], x0 + rng.uniform(20, w - 20), top - 6, R_TREE,
                  PROP_OK + [T["dirt"]], pad=1)
        if far_out and rng.random() < 0.4:                         # picket fence round the front yard
            yf = fy + 88
            x = x0 - 16
            while x < x1 + 16:
                if abs(x - fx) > 52:
                    place("fence_picket", x + 32, yf, R_FENCE_H, PROP_OK + [T["dirt"]], pad=0)
                x += 64
            place("fence_v_picket", x0 - 20, yf, R_FENCE_V, PROP_OK, pad=0)
            place("fence_v_picket", x1 + 20, yf, R_FENCE_V, PROP_OK, pad=0)
    elif image == "grand_inn":
        for dx in (-260, 260):                                     # outdoor tables and benches
            place("table", fx + dx, fy + 88, R_TABLE, PROP_OK + [T["dirt"], T["plaza"], T["cobble"]])
            place("bench", fx + dx, fy + 124, R_BENCH, PROP_OK + [T["dirt"], T["plaza"], T["cobble"]])
        for dx in (-320, -200, 200, 320):
            decor.append(["flowerbed", float(fx + dx), float(fy + 14)])
        place("barrel", x1 + 28, fy - 16, R_BARREL); place("barrel", x1 + 52, fy - 4, R_BARREL)
        place("crate", x0 - 28, fy - 12, R_CRATE)
    elif image == "blacksmith":
        place("woodpile", x1 + 32, fy - 8, R_WOOD)
        place("haybale", x0 - 28, fy - 12, R_HAY)
        place("barrel", x1 + 32, fy - 52, R_BARREL)
        place("cart", fx + 140, fy + 60, R_CART, PROP_OK + [T["dirt"], T["plaza"], T["cobble"]])
    elif image == "market":
        place("cart", x1 + 48, fy - 4, R_CART, PROP_OK + [T["dirt"], T["plaza"], T["cobble"]])
        place("crate", x0 - 24, fy - 8, R_CRATE, PROP_OK + [T["dirt"], T["plaza"], T["cobble"]])
        place("crate", x0 - 24, fy - 40, R_CRATE, PROP_OK + [T["dirt"], T["plaza"], T["cobble"]])
# hay bales around the farms
crops_m = np.isin(ter, [T["wheat"], T["veg"], T["tilled"]])
near_fields = ndi.binary_dilation(crops_m, iterations=2) & (ter == T["dirt"])
ys, xs = np.nonzero(near_fields[::9, ::9])
for r0, c0 in zip(ys * 9, xs * 9):
    if rng.random() < 0.18:
        place("haybale", c0 * CELL + 16, r0 * CELL + 24, R_HAY, PROP_OK + [T["dirt"]])

# =====================================================================
# Scattered scenery by terrain
# =====================================================================
def solid_ok(x, y, pad=20):
    c, r = int(x // CELL), int(y // CELL)
    if not (0 < c < W - 1 and 0 < r < H - 1):
        return False
    return free((x - pad / 2, y - pad / 2, pad, pad), 4)

def scatter(mask, type_by_zone, every, jitter, rect, prob=1.0):
    ys, xs = np.nonzero(mask[::every, ::every])
    for r0, c0 in zip(ys * every, xs * every):
        if rng.random() > prob:
            continue
        x = (c0 + rng.uniform(0, jitter)) * CELL
        y = (r0 + rng.uniform(0, jitter)) * CELL
        c, r = int(x // CELL), int(y // CELL)
        if not (0 <= c < W and 0 <= r < H) or not mask[r, c]:
            continue
        t = type_by_zone(zone[r, c])
        if t is None:
            continue
        if rect is not None and not solid_ok(x, y, max(rect[2], 16) + 6):
            continue
        add(t, x, y, rect)

# =====================================================================
# Landmarks first, so the trees and rocks fit around them
# =====================================================================
# --- The castle ruins -------------------------------------------------
kx, ky = ccx * CELL, (ccy + 6) * CELL
add("keep", kx, ky, (-248, -140, 496, 140))
for dx in (-140, 140):                                 # statues flanking the keep door, pillars at the court corners
    add("statue", kx + dx, ky + 90, (-16, -12, 32, 14))
for (cx_, cy_) in ((KEEP_COURT[0], KEEP_COURT[1]), (KEEP_COURT[2], KEEP_COURT[1]), (KEEP_COURT[0], KEEP_COURT[3]), (KEEP_COURT[2], KEEP_COURT[3])):
    add("pillar", cx_ * CELL + (40 if cx_ == KEEP_COURT[0] else -40), cy_ * CELL + (60 if cy_ == KEEP_COURT[1] else -20), (-16, -16, 32, 18))
for a in (90, 125):                                    # broken gate arches over the south paths
    gx_, gy_ = rim(a, 0.9)
    add("gate_arch", gx_ * CELL, gy_ * CELL + 30)
    occupied.append((gx_ * CELL - 75, gy_ * CELL - 60, 150, 40))
for a in (180, 0):                                     # pillars flanking the west and east gates
    gx_, gy_ = rim(a, 0.9)
    for dy in (-56, 56):
        add("pillar", gx_ * CELL, gy_ * CELL + dy, (-16, -16, 32, 18))
for (x0_, y0_, x1_, y1_) in HALLS:                     # the fallen halls
    X0, Y0, X1, Y1 = x0_ * CELL, y0_ * CELL, x1_ * CELL, y1_ * CELL
    for x in np.arange(X0 + 64, X1 - 40, 128):         # back wall, one piece missing
        if rng.random() < 0.8:
            add("ruin_wall", x, Y0 + 24, (-64, -20, 128, 24))
    add("ruin_wall", X0 + 64, Y1 - 4, (-64, -20, 128, 24))     # front wall: corners only, open middle
    add("ruin_wall", X1 - 64, Y1 - 4, (-64, -20, 128, 24))
    for y in np.arange(Y0 + 90, Y1 - 40, 64):          # side colonnades
        for x in (X0 + 18, X1 - 18):
            if rng.random() < 0.8:
                add("pillar", x, y, (-16, -16, 32, 18))
    add("statue" if rng.random() < 0.6 else "rubble", (X0 + X1) / 2, (Y0 + Y1) / 2 + 30, (-16, -12, 32, 14))
gx0, gy0 = GRAVEYARD[0] * CELL - 190, GRAVEYARD[1] * CELL - 60
for row in range(4):                                   # the old graveyard, in rows
    for col in range(9):
        if rng.random() < 0.85:
            x, y = gx0 + col * 48 + rng.uniform(-4, 4), gy0 + row * 58 + rng.uniform(-3, 3)
            if solid_ok(x, y, 26):
                add("tomb_%d" % int(rng.integers(1, 4)), x, y, (-10, -6, 20, 7))
for (dx, dy) in ((-60, -60), (470, -40), (-40, 210), (460, 200)):
    if solid_ok(gx0 + dx, gy0 + dy, 30):
        add("tree_dead", gx0 + dx, gy0 + dy, (-12, -12, 24, 14))
n_wall = int(2 * math.pi * math.sqrt((crx ** 2 + cry ** 2) / 2) * CELL / 136)
for k in range(n_wall):                                 # what's left of the curtain wall, on the rocky ring
    a = 360.0 * k / n_wall
    x, y = rim(a, 0.93)
    if ter[int(y), int(x)] == T["rock"] and rng.random() < 0.7:
        add("ruin_wall", x * CELL, y * CELL + 10)

# --- The Farmlands: every field planted, fenced, with barns and a windmill ---
FIELD_CROPS = ["row_cabbage", "corn", "row_carrot", "sunflower", "row_pumpkin"]
crop_i = 0
fields_done = []
for kind in (T["veg"], T["tilled"], T["wheat"]):
    lab, n = ndi.label(ter == kind)
    objs = ndi.find_objects(lab)
    for comp in range(1, n + 1):
        sl = objs[comp - 1]
        m = lab[sl] == comp
        if m.sum() < 60:
            continue
        r0, r1, c0, c1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        X0, X1, Y0, Y1 = c0 * CELL, c1 * CELL, r0 * CELL, r1 * CELL
        inside = lambda x, y: 0 <= int(y // CELL) - r0 < m.shape[0] and 0 <= int(x // CELL) - c0 < m.shape[1] \
            and m[int(y // CELL) - r0, int(x // CELL) - c0]
        # A picket fence round tidy, rectangular fields, with a gap for a gate
        if m.mean() > 0.75 and (X1 - X0) > 200 and (Y1 - Y0) > 160:
            mid = (X0 + X1) / 2
            for x in np.arange(X0 + 32, X1 - 31, 64):
                if abs(x - mid) > 70:
                    add("fence_h", x, Y0 + 2, (-32, -6, 64, 8))
                    add("fence_h", x, Y1 + 6, (-32, -6, 64, 8))
            for y in np.arange(Y0 + 74, Y1 + 6, 72):
                add("fence_v", X0 + 4, y, (-6, -72, 12, 72))
                add("fence_v", X1 - 4, y, (-6, -72, 12, 72))
        if kind == T["wheat"]:
            for y in np.arange(Y0 + 60, Y1 - 20, 110):        # stooks standing in rows
                for x in np.arange(X0 + 50, X1 - 30, 90):
                    if inside(x, y) and rng.random() < 0.6:
                        add("wheat_sheaf", x + rng.uniform(-8, 8), y, (-8, -4, 16, 5))
            continue
        crop = FIELD_CROPS[crop_i % len(FIELD_CROPS)]
        crop_i += 1
        if crop.startswith("row_"):
            for y in np.arange(Y0 + 30, Y1 - 6, 36):
                for x in np.arange(X0 + 56, X1 - 48, 98):
                    if inside(x - 46, y) and inside(x + 46, y) and inside(x, y):
                        add(crop, x, y)
        else:
            for y in np.arange(Y0 + 60, Y1 - 6, 52):
                for x in np.arange(X0 + 30, X1 - 20, 38):
                    if inside(x, y) and rng.random() < 0.85:
                        add(crop, x + rng.uniform(-3, 3), y + rng.uniform(-2, 2))
        fields_done.append((X0, Y0, X1, Y1))
# barns and a windmill on open ground in the farmlands, near the middle
farm_c = np.array([604, 575]) * CELL
spots = np.argwhere((zone == 4) & np.isin(ter, [T["grass"], T["dirt"]]))
spots = spots[np.argsort(np.hypot(spots[:, 1] * CELL - farm_c[0], spots[:, 0] * CELL - farm_c[1]))]
placed_big = []
for want, rect, area in (("windmill", (-32, -24, 64, 26), (-80, -290, 160, 300)),
                         ("barn", (-128, -80, 256, 80), (-140, -200, 280, 240)),
                         ("barn", (-128, -80, 256, 80), (-140, -200, 280, 240))):
    for r_, c_ in spots[::7]:
        x, y = c_ * CELL + 8, r_ * CELL + 8
        full = (x + area[0], y + area[1], area[2], area[3])
        if any(np.hypot(x - px, y - py) < 700 for px, py in placed_big):
            continue
        if free(full, 6) and cells_ok(full, [T["grass"], T["dirt"]]):
            add(want, x, y, rect)
            occupied.append(full)
            placed_big.append((x, y))
            break
print("landmarks: halls", len(HALLS), "fields", len(fields_done), "farm buildings", len(placed_big))

# Keep scenery off roads: grow a no-go mask around anything paved
paved = np.isin(ter, [T["dirt"], T["cobble"], T["plaza"], T["planks"], T["flagstone"]])
clear = ~ndi.binary_dilation(paved, iterations=2)
grassy = (ter == T["grass"]) & clear
forest = (ter == T["forest"]) & clear

tree_kind = lambda z: "tree_dark" if z in (5, 7) else ("tree_dead" if z == 6 else "tree")
scatter(forest & ~(CASTLE & (rad < 0.9)), tree_kind, 5, 5, (-14, -12, 28, 14))
scatter(grassy & ~CITY & ~(CASTLE & (rad < 0.9)), tree_kind, 13, 13, (-14, -12, 28, 14), 0.35)
in_walls = CASTLE & (rad < 0.86) & clear & np.isin(ter, [T["grass"], T["forest"]])
scatter(in_walls, lambda z: "tree_dead", 26, 20, (-12, -12, 24, 14), 0.4)
scatter(in_walls, lambda z: "bush", 12, 10, (-20, -16, 40, 18), 0.35)
scatter(grassy & CITY, lambda z: "tree", 20, 20, (-14, -12, 28, 14), 0.5)
scatter(grassy, lambda z: "bush" if z != 6 else "rubble", 17, 17, (-20, -16, 40, 18), 0.3)
scatter(grassy | forest, lambda z: {3: "flowers", 4: "flowers", 1: "flowers", 5: "fern", 7: "fern", 6: "rubble"}.get(int(z), "flowers"), 9, 9, None, 0.35)
scatter((ter == T["grass"]) & ~CITY & clear, lambda z: "rock", 22, 22, (-16, -14, 32, 16), 0.3)
scatter((ter == T["sand"]) & clear, lambda z: "rock", 18, 18, (-16, -14, 32, 16), 0.25)
clear_of_center = ((xx - ccx) ** 2 + ((yy - ccy) * 1.4) ** 2) > 34 ** 2
ruin_floor = (ter == T["flagstone"]) & CASTLE & ~ndi.binary_dilation((ter == T["flagstone"]) & ((xx - ccx) ** 2 + ((yy - ccy) * 1.4) ** 2 < 30 ** 2), iterations=3)
ruin_area = np.isin(ter, [T["flagstone"], T["grass"]]) & CASTLE & (rad <= 0.84) & clear_of_center
scatter(ruin_floor | ((ter == T["grass"]) & CASTLE), lambda z: "rubble", 9, 9, None, 0.4)
# Mountain peaks drawn over the solid mountain terrain
mt = ter == T["mountain"]
ys, xs = np.nonzero(mt[::7, ::7])
for r0, c0 in zip(ys * 7, xs * 7):
    add("peak", (c0 + rng.uniform(0, 5)) * CELL, (r0 + rng.uniform(2, 7)) * CELL)
ys, xs = np.nonzero((ter == T["rock"])[::5, ::5])
for r0, c0 in zip(ys * 5, xs * 5):
    if rng.random() < 0.5:
        add("boulder", (c0 + rng.uniform(0, 3)) * CELL, (r0 + rng.uniform(2, 5)) * CELL)
# Scarecrows in the fields
crops = np.isin(ter, [T["wheat"], T["veg"], T["tilled"]])
scatter(crops, lambda z: "scarecrow", 34, 30, (-10, -10, 20, 12), 0.35)

# --- The Farmlands: hay bales between the fields (the planting is done above) ---
scatter(np.isin(ter, [T["dirt"], T["grass"]]) & (zone == 4) & clear, lambda z: "haybale", 24, 20, (-20, -12, 40, 14), 0.3)

# --- Northwood: a proper forest - more trees, fallen logs, stumps, mushrooms ---
north = (zone == 5) & clear & np.isin(ter, [T["grass"], T["forest"]])
scatter(north & (ter == T["grass"]), lambda z: "tree_dark", 7, 7, (-14, -12, 28, 14), 0.55)
scatter(north, lambda z: "log", 24, 20, (-30, -12, 60, 12), 0.35)
scatter(north, lambda z: "stump", 15, 12, (-10, -8, 20, 8), 0.35)
scatter(north, lambda z: "mushrooms", 9, 8, None, 0.35)
scatter((zone == 7) & clear & (ter == T["forest"]), lambda z: "mushrooms", 11, 9, None, 0.3)

# --- The Ruins: colonnades, broken halls, statues -------------------------------
roads = ndi.binary_dilation(np.isin(ter, [T["dirt"], T["cobble"], T["planks"]]), iterations=2)
ruins_ok = (zone == 6) & ~roads & np.isin(ter, [T["grass"], T["flagstone"]])
outskirts = ruins_ok & (rad > 1.08)
ys, xs = np.nonzero(outskirts[::30, ::30])
for r0, c0 in zip(ys * 30, xs * 30):
    x0, y0 = (c0 + rng.uniform(0, 10)) * CELL, (r0 + rng.uniform(0, 10)) * CELL
    pick = rng.random()
    if pick < 0.4:                                                # a colonnade: a row of pillars
        for k in range(5):
            if rng.random() < 0.8:
                x = x0 + k * 64
                if solid_ok(x, y0, 40):
                    add("pillar", x, y0, (-16, -16, 32, 18))
    elif pick < 0.8:                                              # the walls of a fallen hall
        for (dx, dy) in ((0, 0), (128, 0), (0, 200), (128, 200)):
            if rng.random() < 0.75 and solid_ok(x0 + dx, y0 + dy, 140):
                add("ruin_wall", x0 + dx, y0 + dy, (-64, -20, 128, 24))
        if solid_ok(x0 + 64, y0 + 110, 40):
            add("statue", x0 + 64, y0 + 110, (-16, -12, 32, 14))
    else:
        if solid_ok(x0, y0, 40):
            add("statue", x0, y0, (-16, -12, 32, 14))
scatter(ruins_ok & (rad > 1.0), lambda z: "tree_dead", 15, 12, (-12, -12, 24, 14), 0.35)
scatter(ruins_ok, lambda z: "rubble", 7, 6, None, 0.5)


# --- The Harbor: boats pulled up on the sand, nets drying, stacked cargo ----------
water = np.isin(ter, WATER_T)
near_water = ndi.distance_transform_edt(~water)
near_planks = ndi.distance_transform_edt(ter != T["planks"])
harbor_land = (zone == 2) & np.isin(ter, [T["sand"], T["grass"]])
def place_on(mask, type_, count, min_dist, rect):
    """Pick spots straight from the cells of a (thin) mask, spaced apart."""
    rs, cs = np.nonzero(mask)
    placed = []
    for k in rng.permutation(len(rs)):
        if len(placed) >= count:
            break
        x, y = cs[k] * CELL + 8, rs[k] * CELL + 12
        if any((x - px) ** 2 + (y - py) ** 2 < min_dist ** 2 for px, py in placed):
            continue
        if solid_ok(x, y, max(rect[2], 16) + 6):
            add(type_, x, y, rect)
            placed.append((x, y))
place_on(harbor_land & (ter == T["sand"]) & (near_water <= 2), "rowboat", 14, 240, (-42, -18, 84, 18))
place_on(harbor_land & (near_water <= 9) & (near_water > 3), "net_rack", 8, 300, (-30, -4, 60, 5))
place_on(harbor_land & (near_planks <= 4) & (near_planks > 1), "crate_stack", 12, 120, (-20, -10, 40, 12))
place_on(harbor_land & (near_planks <= 6) & (near_planks > 1), "barrel", 14, 80, (-12, -12, 24, 14))

# --- Beaches: driftwood, washed-up seaweed, beach grass, starfish, tide pools ----
beach = (ter == T["sand"]) & ~CITY & clear
scatter(beach & (sea_dist <= 2), lambda z: "seaweed", 7, 6, None, 0.3)
scatter(beach & (sea_dist <= 6), lambda z: "driftwood", 15, 12, (-30, -8, 60, 8), 0.35)
scatter(beach & (sea_dist > 3), lambda z: "beach_grass", 6, 5, None, 0.35)
scatter(beach, lambda z: "starfish", 10, 8, None, 0.25)
scatter(beach & (sea_dist <= 4), lambda z: "tide_pool", 28, 20, None, 0.3)

# =====================================================================
# Zones, doors, job stops, spawn
# =====================================================================
ZONES = [
    {"name": "The Sea", "safe": True, "pvp": False, "min_level": 1, "monster": "", "monster_count": 0, "loot": ""},
    {"name": "Lanternhold", "safe": True, "pvp": False, "min_level": 1, "monster": "", "monster_count": 0, "loot": ""},
    {"name": "The Harbor", "safe": True, "pvp": False, "min_level": 1, "monster": "", "monster_count": 0, "loot": ""},
    {"name": "Westvale", "safe": False, "pvp": False, "min_level": 1, "monster": "slime", "monster_count": 30, "loot": "meadow"},
    {"name": "The Farmlands", "safe": False, "pvp": False, "min_level": 1, "monster": "slime", "monster_count": 30, "loot": "meadow"},
    {"name": "Northwood", "safe": False, "pvp": True, "min_level": 5, "monster": "wolf", "monster_count": 60, "loot": "wilds"},
    {"name": "The Ruins", "safe": False, "pvp": True, "min_level": 10, "monster": "wraith", "monster_count": 35, "loot": "ruins"},
    {"name": "The Highlands", "safe": False, "pvp": True, "min_level": 10, "monster": "wraith", "monster_count": 15, "loot": "ruins"},
]
tav = key["Tavern"]; home = key["Homestead"]; smith = key["Blacksmith"]
doors = [door for (_, door) in enter.values()]
exits = {rid: [b[1] + DOOR_DX.get(b[0], 0), b[2] + 60] for rid, (b, _) in enter.items()}
job_stops = {
    "Job Board": [jb[0], jb[1] + 40],
    "Tavern": [tav[0] + 200, tav[1] + 40],
    "Blacksmith": [smith[0], smith[1] + 40],
    "Market": [market_spots[0][0], market_spots[0][1] + 40],
    "Well": [well[0], well[1] + 40],
    "Guildhall": [key["Guildhall"][0] - 120, key["Guildhall"][1] + 40],
}
spawn = [CENTER[0], CENTER[1] + 220]

# Walkable cells per zone, for spawning monsters and loot
walk = ~np.isin(ter, SOLID_T)
blocked = np.zeros((H, W), bool)
for (x, y, w, h) in occupied:
    blocked[int(y // CELL):int((y + h) // CELL) + 1, int(x // CELL):int((x + w) // CELL) + 1] = True
spots = {}
for zi in range(1, len(ZONES)):
    cells = np.flatnonzero((zone == zi) & walk & ~blocked & ~paved)
    if len(cells):
        spots[zi] = rng.choice(cells, min(4000, len(cells)), replace=False).astype(int).tolist()

packed = (ter.astype(np.uint8) & 0x0F) | (zone.astype(np.uint8) << 4)
data = {
    "width": W, "height": H, "cell": CELL,
    "terrain_ids": T, "solid_terrain": SOLID_T,
    "cells": base64.b64encode(packed.tobytes()).decode(),
    "zones": ZONES, "zone_spots": {str(k): v for k, v in spots.items()},
    "buildings": buildings, "decor": decor,
    "doors": doors, "exits": exits, "job_stops": job_stops, "spawn": spawn,
    "npcs": npcs,
}
json.dump(data, open("island.json", "w"), separators=(",", ":"))
np.save("ter_final.npy", ter); np.save("zone_final.npy", zone)
print("buildings", len(buildings), "decor", len(decor), "size MB", round(len(json.dumps(data)) / 1e6, 2))
from collections import Counter
print(Counter(d[0] for d in decor).most_common())

# Preview
COL = {0: (28, 52, 110), 1: (52, 104, 164), 2: (70, 130, 196), 3: (222, 204, 150), 4: (96, 156, 62), 5: (40, 90, 40),
       6: (170, 134, 86), 7: (140, 134, 124), 8: (190, 178, 152), 9: (222, 190, 80), 10: (124, 84, 50), 11: (90, 140, 60),
       12: (110, 104, 100), 13: (170, 168, 172), 14: (130, 124, 138), 15: (160, 116, 70)}
vis = np.zeros((H, W, 3), np.uint8)
for k, c in COL.items():
    vis[ter == k] = c
img = Image.fromarray(vis).resize((W * 2, H * 2), Image.NEAREST)
from PIL import ImageDraw
dr = ImageDraw.Draw(img)
for b in buildings:
    _, x, y, w, h = b
    dr.rectangle((x / 8 - w / 16, y / 8 - h / 8, x / 8 + w / 16, y / 8), fill=(150, 60, 50))
for d in decor:
    if d[0] in ("tree", "tree_dark"):
        dr.point((d[1] / 8, d[2] / 8), fill=(20, 60, 20))
img.save("island_preview.png")
