"""Put your own 256x256 seamless ground textures into art/tiles.png.

Each new texture is gently tone-matched to the old one (same overall brightness,
colour and contrast), so it still sits with the rest of the art. The soft edges
for grass and sand are re-coloured from the new textures too.

Usage:
  python tools/use_ground_art.py grass=grass.png sand=sand.png dirt=dirt.png \
         cobble=cobble.png flagstone=flag.png [--match 0.6]

Names: deep shallow sand grass forest dirt cobble plaza wheat tilled veg rock
       mountain flagstone planks floor
"""
import sys
import numpy as np
from PIL import Image

ATLAS = "art/tiles.png"
S = 256
ORDER = ["deep", "shallow", "sand", "grass", "forest", "dirt", "cobble", "plaza", "wheat", "tilled", "veg",
         "rock", "mountain", "flagstone", "planks", "floor"]
EDGE_ROW = {"grass": 0, "forest": 1, "sand": 2, "shallow": 3}   # rows of 16 edge tiles at y = 1024 + row*32


def tone_match(new, old, amount):
    """Move new's per-channel mean and contrast part-way toward old's."""
    out = new.copy()
    for c in range(3):
        n, o = new[..., c], old[..., c]
        # keep more of the new texture's detail than its contrast suggests
        matched = (n - n.mean()) * (0.5 + 0.5 * o.std() / (n.std() + 1e-6)) + o.mean()
        out[..., c] = n * (1 - amount) + matched * amount
    return np.clip(out, 0, 255)


def main(args):
    amount = 0.6
    pairs = []
    for a in args:
        if a.startswith("--match"):
            continue
        if "=" in a:
            pairs.append(a.split("=", 1))
        else:
            amount = float(a)
    if "--match" in args:
        amount = float(args[args.index("--match") + 1])
    atlas = np.array(Image.open(ATLAS).convert("RGBA"))
    for name, path in pairs:
        i = ORDER.index(name)
        bx, by = (i % 4) * S, (i // 4) * S
        old = atlas[by:by + S, bx:bx + S, :3].astype(float)
        new = np.array(Image.open(path).convert("RGB").resize((S, S), Image.LANCZOS)).astype(float)
        new = tone_match(new, old, amount)
        if name in EDGE_ROW:
            y0 = 1024 + EDGE_ROW[name] * 32
            old_src = old[0:32, 0:32]
            for m in range(16):
                tile = atlas[y0:y0 + 32, m * 32:(m + 1) * 32]
                body = (tile[..., 3] == 255) & (np.abs(tile[..., :3].astype(float) - old_src).sum(-1) < 3)
                tile[body, :3] = new[0:32, 0:32][body].astype(np.uint8)
        atlas[by:by + S, bx:bx + S, :3] = new.astype(np.uint8)
        atlas[by:by + S, bx:bx + S, 3] = 255
        print("replaced", name)
    Image.fromarray(atlas, "RGBA").save(ATLAS)


if __name__ == "__main__":
    main(sys.argv[1:])
