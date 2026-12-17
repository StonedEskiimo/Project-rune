# Step 1: trace the island picture into a terrain grid (1 image pixel = 1 cell = 16 world units).
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

src = cv2.imread("src.jpg")                       # BGR
H, W = src.shape[:2]
blur = cv2.bilateralFilter(src, 9, 40, 9)
hsv = cv2.cvtColor(blur, cv2.COLOR_BGR2HSV).astype(int)
b, g, r = [blur[..., i].astype(int) for i in range(3)]
h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]

# Water: blue hue and blue clearly above red.
water = (b > r + 25) & (b > g - 5) & (h >= 85) & (h <= 125)
water = ndi.binary_opening(water, iterations=1)
water = ndi.binary_closing(water, iterations=2)
# Ocean = water connected to the image border; the rest is rivers and lakes.
lab, n = ndi.label(water)
sizes0 = ndi.sum(water, lab, range(1, n + 1))
ocean = lab == (np.argmax(sizes0) + 1)          # the sea is the biggest body of water
ocean |= ~ndi.binary_dilation(~water, iterations=0) & False
frame = np.zeros_like(water); frame[:12] = frame[-12:] = True; frame[:, :12] = frame[:, -12:] = True
ocean |= frame                                    # the dark picture border counts as sea
inland = water & ~ocean
# drop tiny inland puddles
lab2, n2 = ndi.label(inland)
sizes = ndi.sum(inland, lab2, range(1, n2 + 1))
inland = np.isin(lab2, [i + 1 for i, sz in enumerate(sizes) if sz >= 40])
land = ~(ocean | inland)
# Fill small holes in land and remove tiny islands (keep the main island + rocky islets as rock)
land = ndi.binary_fill_holes(land | inland) & ~inland
lab3, n3 = ndi.label(land)
sizes3 = ndi.sum(land, lab3, range(1, n3 + 1))
main = np.argmax(sizes3) + 1
islets = land & (lab3 != main)
land = lab3 == main
ocean = ~land & ~inland
# Deep vs shallow ocean: shallow within 10 cells of land
dist = ndi.distance_transform_edt(~land)
np.savez("step1.npz", land=land, inland=inland, ocean=ocean, islets=islets, dist=dist)

vis = np.zeros((H, W, 3), np.uint8)
vis[ocean] = (30, 60, 120); vis[ocean & (dist < 10)] = (60, 110, 170)
vis[inland] = (70, 130, 200); vis[land] = (90, 150, 60); vis[islets] = (140, 140, 140)
Image.fromarray(vis).save("step1.png")
print("land %.1f%%  inland water %d cells  islets %d" % (land.mean() * 100, inland.sum(), islets.sum()))
