"""Build art/plague_doctor.png from the 8x4 AI sheet, adding a small arm swing
(hands move a little each step) since the AI drew the arms frozen."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
SRC, OUT = sys.argv[1], sys.argv[2]
OW, OH, FIG = 56, 80, 77

rgba = np.array(Image.open(SRC).convert('RGBA'))
m = ndi.binary_dilation(rgba[..., 3] > 40, iterations=2)
lab, n = ndi.label(m); objs = ndi.find_objects(lab)
sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
bl = [(objs[k], k + 1) for k in np.argsort(sizes)[::-1][:32]]
bl.sort(key=lambda t: (t[0][0].start + t[0][0].stop) / 2)
rows = [sorted(bl[i*4:(i+1)*4], key=lambda t: t[0][1].start) for i in range(8)]
F = []
for r in range(8):
    R = []
    for sl, k in rows[r]:
        p = rgba[sl].copy(); p[lab[sl] != k, 3] = 0
        ys, xs = np.nonzero(p[..., 3] > 40)
        R.append(p[ys.min():ys.max()+1, xs.min():xs.max()+1])
    F.append(R)
scale = FIG / max(f.shape[0] for f in F[0])

def fix_spots(a):
    a = a.copy(); rgb = a[..., :3].astype(int); h = a.shape[0]
    low = np.zeros(a.shape[:2], bool); low[int(h*.6):] = True
    g = (a[..., 3] > 40) & low & (rgb.sum(-1) > 360) & ((rgb.max(-1) - rgb.min(-1)) < 30)
    g = ndi.binary_dilation(g, iterations=2) & (a[..., 3] > 40) & low & (rgb.sum(-1) > 240)
    if g.any():
        good = (a[..., 3] > 40) & ~g
        idx = ndi.distance_transform_edt(~good, return_distances=False, return_indices=True)
        a[g, :3] = a[idx[0][g], idx[1][g], :3]
    return a

def hand_masks(a):
    rgb = a[..., :3].astype(int); r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin = (a[..., 3] > 100) & (r > 150) & (r > g + 15) & (g > b)
    skin[:int(a.shape[0]*0.35)] = False
    skin = ndi.binary_closing(skin, iterations=2)
    lab, n = ndi.label(skin)
    hs = []
    for i in range(1, n+1):
        mk = lab == i
        if mk.sum() > 40:
            hs.append(mk)
    hs.sort(key=lambda mk: np.nonzero(mk)[1].mean())
    return hs   # left to right

def move(a, mk, dx, dy):
    """Lift a hand (with its outline) and put it down shifted by (dx, dy)."""
    if dx == 0 and dy == 0: return a
    mk = ndi.binary_dilation(mk, iterations=3) & (a[..., 3] > 0)
    piece = a.copy(); piece[~mk] = 0
    out = a.copy()
    # fill the hole from the pixels around it (sleeve above, coat or air beside)
    keep = ~mk
    idx = ndi.distance_transform_edt(~keep, return_distances=False, return_indices=True)
    out[mk] = a[idx[0][mk], idx[1][mk]]
    pad = 12
    big = np.zeros((a.shape[0]+2*pad, a.shape[1]+2*pad, 4), np.uint8)
    big[pad:-pad, pad:-pad] = out
    sh = np.roll(np.roll(np.pad(piece, ((pad, pad), (pad, pad), (0, 0))), dy, 0), dx, 1)
    on = sh[..., 3] > 0
    big[on] = sh[on]
    ys, xs = np.nonzero(big[..., 3] > 40)
    return big[ys.min():ys.max()+1, xs.min():xs.max()+1]

# arm swing per column: stride frames swing, passing frames rest
SW = [1, 0, -1, 0]
def swing(a, kind, c):
    s = SW[c]
    if s == 0: return a
    hs = hand_masks(a)
    if len(hs) < 2: return a
    L, R = hs[0], hs[-1]
    if kind == 'front':      # hands bob opposite each other (arm toward you looks lower)
        a = move(a, L, 0, 5*s); R = hand_masks(a)[-1]; a = move(a, R, 0, -5*s)
    elif kind == 'back':
        a = move(a, L, 0, -4*s); R = hand_masks(a)[-1]; a = move(a, R, 0, 4*s)
    elif kind == 'side':     # near (front) hand and far hand swing opposite ways
        a = move(a, R, 7*s, -2*abs(s)); L = hand_masks(a)[0]; a = move(a, L, -6*s, 0)
    return a

def prep(a, mirror=False):
    im = Image.fromarray(a, 'RGBA')
    if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    w, h = max(1, round(im.width*scale)), max(1, round(im.height*scale))
    p = np.array(im).astype(float); p[..., :3] *= p[..., 3:] / 255
    sm = np.array(Image.fromarray(p.astype(np.uint8)).resize((w, h), Image.LANCZOS)).astype(float)
    al = sm[..., 3:].clip(1e-3, 255); sm[..., :3] = (sm[..., :3] / (al/255)).clip(0, 255)
    sm[..., 3] = np.where(sm[..., 3] > 90, 255, 0)
    im = Image.fromarray(sm.astype(np.uint8), 'RGBA')
    f = Image.new('RGBA', (OW, OH)); head = np.array(im)[:max(4, h//4), :, 3] > 0
    hx = int(np.nonzero(head.any(0))[0].mean()); f.alpha_composite(im, (int(OW/2-hx), OH-1-h))
    return f

# game rows: down, down-left, left, up-left, up, up-right, right, down-right
plan = [(0, False, 'front'), (1, True, 'front'), (3, True, 'side'), (4, False, 'back'),
        (4, False, 'back'), (4, False, 'back'), (3, False, 'side'), (1, False, 'front')]
sheet = Image.new('RGBA', (4*OW, 8*OH))
for gr, (sr, mir, kind) in enumerate(plan):
    for c in range(4):
        sheet.alpha_composite(prep(swing(fix_spots(F[sr][c]), kind, c), mir), (c*OW, gr*OH))
sheet.save(OUT)
