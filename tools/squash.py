"""Tilt building art toward the ground (the 'Option B' camera angle) by squashing it vertically."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

TILT = 0.72


def squash(im, f=TILT):
    w, h = im.size
    nh = int(round(h * f))
    a = np.array(im.convert("RGBA"))
    rgb = a[..., :3].astype(float) * (a[..., 3:] / 255.0)
    al = a[..., 3].astype(float)
    R = np.array(Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).resize((w, nh), Image.LANCZOS)).astype(float)
    A = np.array(Image.fromarray(al.astype(np.uint8)).resize((w, nh), Image.LANCZOS)).astype(float)
    m = A > 128
    R = R / np.maximum(A[..., None] / 255.0, 1e-3)
    img = Image.fromarray(R.clip(0, 255).astype(np.uint8)).quantize(
        colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    out = np.dstack([np.array(img), (m * 255).astype(np.uint8)])
    grow = ndi.binary_dilation(m)
    out[grow & ~m] = (40, 30, 26, 255)
    return Image.fromarray(out, "RGBA")
