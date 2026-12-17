import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
exec(open('/home/claude/tools/tour_lib.py').read())
d = json.load(open('/home/claude/island/island.json'))
Wc = d['width']
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
def label(path, text):
    im = Image.open(path).convert('RGB'); dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 14 * len(text) + 20, 34], fill=(0, 0, 0)); dr.text((10, 5), text, font=F, fill=(255, 220, 150)); im.save(path)
shots = []
for i, z in enumerate(d['zones']):
    sp = d['zone_spots'].get(str(i))
    if not sp: continue
    sp = np.array(sp); cx = int(np.median(sp % Wc)) * 16; cy = int(np.median(sp // Wc)) * 16
    # stand the doctor on a real walkable spot near the middle
    k = np.argmin(np.hypot(sp % Wc * 16 - cx, sp // Wc * 16 - cy)); px, py = sp[k] % Wc * 16 + 8, sp[k] // Wc * 16 + 8
    out = f'/tmp/tour_z{i}.png'
    render(px - 900, py - 560, px + 900, py + 460, out, 0.4, who=[(px, py)])
    label(out, z['name']); shots.append(out)
for door in d['doors']:
    x, y = door['pos']; out = f"/tmp/tour_d_{door['to']}.png"
    render(int(x) - 700, int(y) - 520, int(x) + 700, int(y) + 260, out, 0.5, who=[(x, y + 20)])
    label(out, door['label']); shots.append(out)
def sheet(paths, out, w=720):
    ims = [Image.open(p) for p in paths]
    ims = [im.resize((w, int(im.height * w / im.width))) for im in ims]
    h = max(im.height for im in ims)
    S = Image.new('RGB', (w * 2 + 10, (h + 10) * ((len(ims) + 1) // 2)), (20, 20, 20))
    for i, im in enumerate(ims): S.paste(im, ((i % 2) * (w + 10), (i // 2) * (h + 10)))
    S.save(out)
sheet(shots[:7] + [shots[7]], '/tmp/tour_zones.png')
sheet(shots[7:], '/tmp/tour_doors.png')
print(len(shots))
