# Renders each room like the game: background, furniture sorted by feet, the player,
# then warm lighting (dim ambient + glowing light sources).
import json
import numpy as np
from PIL import Image
P = "/home/claude/project-rune/"
data = json.load(open(P + "maps/interiors.json"))
doc = Image.open(P + "art/plague_doctor.png").crop((0, 0, 56, 80))
doc = doc.resize((67, 96), Image.LANCZOS)                       # the player is now 20% bigger
# shopkeepers, from shops.gd
import re
NPCS = {}
for m in re.finditer(r'"look": "(\w+)",\s*"map": "(\w+)", "pos": Vector2\((\d+), (\d+)\)', open(P + "shops.gd").read()):
    NPCS.setdefault(m.group(2), []).append((m.group(1), (int(m.group(3)), int(m.group(4)))))
out = []
for rid, room in data["rooms"].items():
    w, h = room["size"]
    img = Image.open(P + room["background"].replace("res://", "")).convert("RGBA")
    items = [(f[2] - (10000 if (len(f) > 3 and f[3]) else 0), f[0], f[1], f[2]) for f in room["furniture"]]
    items.append((room["spawn"][1], "__player", room["spawn"][0], room["spawn"][1]))
    for look, (nx, ny) in NPCS.get(rid, []):
        items.append((ny, "__npc_" + look, nx, ny))
    for _, t, x, y in sorted(items):
        if t.startswith("__npc_"):
            im = Image.open(P + "art/npcs/%s.png" % t[6:]).crop((0, 0, 56, 80)).resize((67, 96), Image.LANCZOS)
        else:
            im = doc if t == "__player" else Image.open(P + f"art/furniture/{t}.png")
        img.alpha_composite(im, (int(x * 2 - im.width / 2), int(y * 2 - im.height)))
    a = np.array(img).astype(float)[..., :3] / 255
    yy, xx = np.mgrid[0:h * 2, 0:w * 2] / 2.0
    light = np.ones_like(a) * np.array(room["ambient"])
    lights = list(room["lights"]) + [[room["spawn"][0], room["spawn"][1] - 16, 150, (1.0, 0.82, 0.58), 0.4, True]]
    for lx, ly, r, col, energy, _ in lights:
        d = np.sqrt((xx - lx) ** 2 + (yy - ly) ** 2) / r
        f = np.interp(d, [0, 0.35, 0.7, 1.0], [1.0, 0.6, 0.2, 0.0]) * energy      # same falloff as the game
        light += f[..., None] * np.array(col)
    res = np.clip(a * np.clip(light, 0, 1.5), 0, 1)
    out.append((rid, Image.fromarray((res * 255).astype(np.uint8), "RGB")))
for rid, im in out:
    im.save(f"/home/claude/tools/room_{rid}.png")
# contact sheet
thumbs = [im.resize((im.width // 2, im.height // 2), Image.LANCZOS) for _, im in out]
cols = 2
cw = max(t.width for t in thumbs); ch = max(t.height for t in thumbs)
sheet = Image.new("RGB", (cw * cols + 10, (ch + 10) * ((len(thumbs) + 1) // 2)), (20, 16, 12))
for i, t in enumerate(thumbs):
    sheet.paste(t, ((i % cols) * (cw + 10), (i // cols) * (ch + 10)))
sheet.save("/home/claude/tools/rooms_sheet.png")
print("ok")
