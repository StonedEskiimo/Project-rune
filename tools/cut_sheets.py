"""Cut the user's 8-row x 4-column character sheets (transparent PNG) into the
game's 8-direction format: 4 walk frames x 8 rows (down, down-left, left,
up-left, up, up-right, right, down-right), 56x80 frames, like the plague doctor.

Source rows: 0-3 face the camera, 4 walks left (side), 5 walks up-left
(three-quarter back), 6-7 face away. Right-facing rows are mirrored."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OW, OH = 56, 80
FIG_H = 77                     # how tall the figure is inside its frame


def blobs(alpha):
    m = ndi.binary_dilation(alpha > 40, iterations=2)
    lab, n = ndi.label(m)
    objs = ndi.find_objects(lab)
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    keep = np.argsort(sizes)[::-1][:32]
    found = []
    for k in keep:
        sl = objs[k]
        found.append((sl, k + 1))
    # rows by y centre, then columns by x
    found.sort(key=lambda t: (t[0][0].start + t[0][0].stop) / 2)
    rows = [sorted(found[i * 4:(i + 1) * 4], key=lambda t: t[0][1].start) for i in range(8)]
    return lab, rows


def cut(path, out):
    src = np.array(Image.open(path).convert("RGBA"))
    lab, rows = blobs(src[..., 3])
    # one scale for the whole sheet, from the tallest front-facing frame
    heights = [sl[0].stop - sl[0].start for sl, _ in rows[0]]
    scale = FIG_H / max(heights)
    def frame(r, c, mirror):
        sl, k = rows[r][c]
        piece = src[sl].copy()
        piece[lab[sl] != k, 3] = 0                           # only this figure
        ys, xs = np.nonzero(piece[..., 3] > 40)
        piece = piece[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        im = Image.fromarray(piece, "RGBA")
        if mirror:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        w, h = max(1, round(im.width * scale)), max(1, round(im.height * scale))
        # premultiplied resize so edges don't pick up dark/white fringes
        a = np.array(im).astype(float)
        a[..., :3] *= a[..., 3:] / 255
        sm = np.array(Image.fromarray(a.astype(np.uint8)).resize((w, h), Image.LANCZOS)).astype(float)
        al = sm[..., 3:].clip(1e-3, 255)
        sm[..., :3] = (sm[..., :3] / (al / 255)).clip(0, 255)
        sm[..., 3] = np.where(sm[..., 3] > 90, 255, 0)      # crisp pixel-art edge
        im = Image.fromarray(sm.astype(np.uint8), "RGBA")
        f = Image.new("RGBA", (OW, OH))
        # centre on the head (steadier than the whole body while legs swing), feet on the bottom
        head = np.array(im)[: max(4, h // 4), :, 3] > 0
        hx = int(np.nonzero(head.any(0))[0].mean()) if head.any() else w // 2
        f.alpha_composite(im, (int(OW / 2 - hx), OH - 1 - h))
        return f
    plan = [(0, False), (1, False), (4, False), (5, False), (6, False), (5, True), (4, True), (2, False)]
    sheet = Image.new("RGBA", (OW * 4, OH * 8))
    for row, (sr, mirror) in enumerate(plan):
        for c in range(4):
            sheet.alpha_composite(frame(sr, c, mirror), (c * OW, row * OH))
    sheet.save(out)


if __name__ == "__main__":
    cut(sys.argv[1], sys.argv[2])
