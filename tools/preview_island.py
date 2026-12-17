# Renders part of the island with the real tiles and sprites, the way the game draws it.
import sys, json, base64
import numpy as np
from PIL import Image
A = "/home/claude/project-rune/art/"
data = json.load(open("/home/claude/project-rune/maps/island.json"))
W, H = data["width"], data["height"]
cells = np.frombuffer(base64.b64decode(data["cells"]), np.uint8).reshape(H, W)
ground = cells & 0x0F
tiles = Image.open(A + "tiles.png")
TT = {}
def tile(c, r):
    if (c, r) not in TT:
        TT[(c, r)] = tiles.crop((c * 32, r * 32, c * 32 + 32, r * 32 + 32))
    return TT[(c, r)]
ORIGIN = [(0, 0), (8, 0), (16, 32), (16, 0), (24, 0), (0, 8), (8, 8), (16, 8), (24, 8), (0, 16), (8, 16), (16, 16),
          (24, 16), (0, 24), (8, 24), (16, 24)]
EDGE = {4: 32, 5: 33, 3: 34, 1: 35}
PRIO = [0, 1, 3, 4, 5, 6, 3, 3, 3, 3, 3, 3, 2, 2, 3, 3]
def g_at(cx, cy):
    return int(ground[cy, cx]) if 0 <= cx < W and 0 <= cy < H else -1

def render(x0, y0, x1, y1, out, scale=1.0):
    c0, r0, c1, r1 = x0 // 16, y0 // 16, x1 // 16, y1 // 16
    img = Image.new("RGBA", ((c1 - c0) * 32, (r1 - r0) * 32))
    for cy in range(r0, r1):
        for cx in range(c0, c1):
            g = g_at(cx, cy)
            if g < 0: continue
            ox, oy = ORIGIN[g]
            px, py = (cx - c0) * 32, (cy - r0) * 32
            img.paste(tile(ox + cx % 8, oy + cy % 8), (px, py))
            masks = {}
            for dx, dy, bit in ((0, -1, 1), (1, 0, 2), (0, 1, 4), (-1, 0, 8)):
                n2 = g_at(cx + dx, cy + dy)
                if n2 in EDGE and PRIO[n2] > PRIO[g]:
                    masks[n2] = masks.get(n2, 0) | bit
            for k in sorted(masks, key=lambda k: PRIO[k])[:2]:
                img.alpha_composite(tile(masks[k], EDGE[k]), (px, py))
    sprites = []
    for b in data["buildings"]:
        name, fx, fy, w, hh = b
        if x0 - 300 < fx < x1 + 300 and y0 < fy < y1 + 300:
            sprites.append((fy, "buildings/" + name, fx, fy))
    for d in data["decor"]:
        t, fx, fy = d
        if x0 - 100 < fx < x1 + 100 and y0 < fy < y1 + 150:
            flat = t in ("flowers", "fern", "rubble", "flowerbed") or t.startswith("shadow_")
            sprites.append((fy - (100000 if flat else 0), "objects/" + t, fx, fy))
    cache = {}
    for _, name, fx, fy in sorted(sprites):
        if name not in cache:
            src = Image.open(A + name + ".png")
            cache[name] = src.resize((src.width * 2, src.height * 2), Image.NEAREST)   # outdoor art is shown at 2x
        im = cache[name]
        img.alpha_composite(im, (int((fx - c0 * 16) * 2 - im.width / 2), int((fy - r0 * 16) * 2 - im.height)))
    sx, sy = data["spawn"]
    if x0 < sx < x1 and y0 < sy < y1:
        doc = Image.open(A + "plague_doctor.png").crop((0, 0, 56, 80)).resize((67, 96), Image.LANCZOS)
        img.alpha_composite(doc, (int((sx - c0 * 16) * 2 - 33), int((sy - r0 * 16) * 2 - 92)))
    LOOKS = {"shells": "marina"}
    for k, (nx, ny) in data.get("npcs", {}).items():
        if x0 < nx < x1 and y0 < ny < y1:
            npc = Image.open(A + "npcs/%s.png" % LOOKS.get(k, k)).crop((0, 0, 56, 80)).resize((67, 96), Image.LANCZOS)
            img.alpha_composite(npc, (int((nx - c0 * 16) * 2 - 33), int((ny - r0 * 16) * 2 - 94)))
            doc = Image.open(A + "plague_doctor.png").crop((0, 0, 56, 80)).resize((67, 96), Image.LANCZOS)
            img.alpha_composite(doc, (int((nx - 60 - c0 * 16) * 2 - 33), int((ny + 60 - r0 * 16) * 2 - 94)))
    if scale != 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    img.save(out)

sx, sy = data["spawn"]
render(int(sx) - 640, int(sy) - 400, int(sx) + 0, int(sy) - 40, "/home/claude/tools/isl_closeup.png", 1.0)
render(int(sx) - 1100, int(sy) - 1700, int(sx) + 1100, int(sy) - 300, "/home/claude/tools/isl_spawn.png", 0.4)
render(int(sx) - 640, int(sy) - 480, int(sx) + 640, int(sy) + 240, "/home/claude/tools/isl_plaza.png", 0.5)
render(380 * 16, 120 * 16, 380 * 16 + 1400, 120 * 16 + 800, "/home/claude/tools/isl_forest.png", 0.5)
render(int(sx) + 1300, int(sy) - 1400, int(sx) + 2900, int(sy) - 500, "/home/claude/tools/isl_street.png", 0.5)
render(90 * 16, 300 * 16, 90 * 16 + 1400, 300 * 16 + 800, "/home/claude/tools/isl_village.png", 0.5)
render(250 * 16, 520 * 16, 250 * 16 + 1400, 520 * 16 + 800, "/home/claude/tools/isl_coast.png", 0.5)
render(940 * 16, 190 * 16, 940 * 16 + 1400, 190 * 16 + 800, "/home/claude/tools/isl_castle.png", 0.5)
print("ok")

nx, ny = data["npcs"]["shells"]
render(int(nx) - 900, int(ny) - 500, int(nx) + 700, int(ny) + 400, "/home/claude/tools/isl_shells.png", 0.5)
