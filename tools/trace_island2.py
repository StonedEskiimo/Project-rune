# Step 2: terrain types and zones on top of the land/water trace.
import numpy as np, cv2, json
from PIL import Image
from scipy import ndimage as ndi

d = np.load("step1.npz")
land, inland, islets = d["land"], d["inland"], d["islets"]
src = cv2.imread("src.jpg"); H, W = src.shape[:2]
blur = cv2.GaussianBlur(src, (0, 0), 2.0)
b, g, r = [blur[..., i].astype(float) for i in range(3)]
hsv = cv2.cvtColor(blur, cv2.COLOR_BGR2HSV).astype(float)
hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
yy, xx = np.mgrid[0:H, 0:W]

def ellipse(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
def poly(points):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array(points, np.int32)], 1)
    return m.astype(bool)

# Smooth coastline and rivers a little
land = ndi.binary_opening(land, iterations=2); land = ndi.binary_closing(land, iterations=2)
land &= ~inland

# ---- Districts drawn by hand over the picture ----
CITY = ellipse(687, 318, 200, 124)
RING = ellipse(687, 318, 232, 150) & ~CITY            # the river ring around the city
FARMS = poly([(285, 478), (420, 440), (610, 452), (800, 452), (860, 500), (800, 590), (600, 640), (380, 640), (270, 575)])
HARBOR = poly([(930, 500), (1010, 470), (1100, 500), (1120, 560), (1080, 610), (990, 620), (930, 590)])
CASTLE = ellipse(990, 165, 125, 88)
MOUNTAIN_BAND = poly([(410, 0), (840, 0), (830, 70), (720, 62), (620, 78), (520, 66), (420, 60)])
VILLAGE = ellipse(175, 370, 120, 95)

# Harbor: make it solid land (the picture's docks are separate specks), with water around the piers
land |= HARBOR & ~poly([(1040, 560), (1120, 560), (1120, 625), (1040, 625)])
islets &= ~HARBOR
# No inland water in the city or farms (the city is designed fresh); keep the ring river
inland_keep = inland & ~CITY & ~FARMS
land = (land | (inland & (CITY | FARMS))) & ~inland_keep
inland = inland_keep

T = {"deep": 0, "shallow": 1, "river": 2, "sand": 3, "grass": 4, "forest": 5, "dirt": 6, "cobble": 7,
     "plaza": 8, "wheat": 9, "tilled": 10, "veg": 11, "rock": 12, "mountain": 13, "flagstone": 14, "planks": 15}
ter = np.full((H, W), T["deep"], np.uint8)
dist_land = ndi.distance_transform_edt(~land)
ter[dist_land < 9] = T["shallow"]
ter[inland] = T["river"]
ter[islets] = T["rock"]
ter[land] = T["grass"]

# Forest: dark green, densely packed in the picture
dark_green = (g > r + 4) & (g >= b) & (vv < 95)
dens = ndi.uniform_filter(dark_green.astype(float), 9)
forest = land & (dens > 0.42) & ~CITY & ~FARMS & ~HARBOR & ~VILLAGE & ~CASTLE
forest = ndi.binary_opening(forest, iterations=2)
ter[forest] = T["forest"]

# Beaches: light tan near the sea
tan = (r > 150) & (r > b + 25) & (vv > 150)
dist_sea = ndi.distance_transform_edt(land)            # distance from water, on land
beach = land & (dist_sea < 7) & ndi.binary_dilation(tan, iterations=2) & ~HARBOR
beach = ndi.binary_closing(beach, iterations=2) & land
ter[beach] = T["sand"]

# Mountains in the north, rocky cliffs in the east
grey = (ss < 45) & (vv > 95)
mountain = land & MOUNTAIN_BAND & ndi.binary_closing(ndi.uniform_filter(grey.astype(float), 7) > 0.25, iterations=3)
ter[mountain] = T["mountain"]
east_rock = land & (xx > 1060) & ~CASTLE & (ndi.uniform_filter(grey.astype(float), 9) > 0.45)
east_rock = ndi.binary_opening(east_rock, iterations=2)
ter[east_rock] = T["rock"]

# Paths from the picture: light, low-saturation lines across open land
pathy = (vv > 120) & (ss < 120) & (r > g - 10) & (r > b + 10)
pathy = land & pathy & ~CITY & ~FARMS & ~beach & ~mountain
thin = ndi.binary_opening(pathy, structure=np.ones((1, 3))) | ndi.binary_opening(pathy, structure=np.ones((3, 1)))
lab, n = ndi.label(thin)
sizes = ndi.sum(thin, lab, range(1, n + 1))
paths = np.isin(lab, [i + 1 for i, sz in enumerate(sizes) if sz >= 60])
paths = ndi.binary_dilation(paths, iterations=1) & land
ter[paths & (ter != T["mountain"])] = T["dirt"]

# Castle ruins: flagstone courtyard
ter[CASTLE & land] = T["flagstone"]

# Farm fields: blocks separated by dirt lanes; crop type from the picture's color
fy0, fx0 = 430, 260
for fy in range(fy0, 650, 34):
    for fx in range(fx0, 870, 44):
        cell = FARMS[fy:fy + 34, fx:fx + 44] & land[fy:fy + 34, fx:fx + 44]
        if cell.sum() < 300:
            continue
        rr, gg, bb2 = r[fy:fy + 34, fx:fx + 44][cell].mean(), g[fy:fy + 34, fx:fx + 44][cell].mean(), b[fy:fy + 34, fx:fx + 44][cell].mean()
        hint = "wheat" if rr > 140 and gg > 110 else ("veg" if gg > rr - 5 else "tilled")
        roll = (fx * 7 + fy * 13) % 10
        kind = hint if roll < 4 else ["wheat", "veg", "tilled", "wheat", "veg", "tilled"][roll - 4]
        sub = ter[fy:fy + 34, fx:fx + 44]
        inner = cell.copy(); inner[:3, :] = False; inner[:, :3] = False
        sub[cell] = T["dirt"]
        sub[inner] = T[kind]

# ---- Zones ----
Z = {"city": 1, "harbor": 2, "westvale": 3, "farmlands": 4, "northwood": 5, "ruins": 6, "highlands": 7}
anchors = [("westvale", 170, 360), ("westvale", 120, 220), ("westvale", 390, 330), ("westvale", 260, 470),
           ("farmlands", 550, 560), ("farmlands", 330, 590), ("farmlands", 830, 590), ("farmlands", 880, 540),
           ("northwood", 300, 110), ("northwood", 470, 150), ("northwood", 800, 120), ("northwood", 600, 120),
           ("northwood", 950, 360), ("northwood", 1150, 330), ("ruins", 990, 165), ("ruins", 1160, 200),
           ("highlands", 620, 40), ("highlands", 500, 50), ("highlands", 760, 40)]
best = np.full((H, W), 1e9); zone = np.zeros((H, W), np.uint8)
for name, ax, ay in anchors:
    dd = (xx - ax) ** 2 + (yy - ay) ** 2
    m = dd < best
    best[m] = dd[m]; zone[m] = Z[name]
zone[CITY | RING] = Z["city"]
zone[HARBOR] = Z["harbor"]
zone[CASTLE] = Z["ruins"]
np.savez("step2.npz", ter=ter, zone=zone, CITY=CITY, HARBOR=HARBOR, FARMS=FARMS, VILLAGE=VILLAGE, CASTLE=CASTLE)
json.dump(T, open("terrain_ids.json", "w"))

COL = {0: (28, 52, 110), 1: (52, 104, 164), 2: (70, 130, 196), 3: (222, 204, 150), 4: (96, 156, 62), 5: (40, 90, 40),
       6: (170, 134, 86), 7: (140, 134, 124), 8: (178, 166, 142), 9: (222, 190, 80), 10: (124, 84, 50), 11: (90, 140, 60),
       12: (120, 116, 112), 13: (160, 158, 162), 14: (120, 114, 128), 15: (150, 110, 70)}
vis = np.zeros((H, W, 3), np.uint8)
for k, c in COL.items():
    vis[ter == k] = c
Image.fromarray(vis).save("step2_terrain.png")
ZC = {0: (0, 0, 0), 1: (240, 240, 240), 2: (120, 200, 240), 3: (140, 220, 120), 4: (240, 220, 120), 5: (230, 120, 60),
      6: (180, 60, 60), 7: (140, 80, 160)}
zv = np.zeros((H, W, 3), np.uint8)
for k, c in ZC.items():
    zv[zone == k] = c
zv = (zv * 0.6 + vis * 0.4).astype(np.uint8)
Image.fromarray(zv).save("step2_zones.png")
print({k: int((ter == v).sum()) for k, v in T.items()})
