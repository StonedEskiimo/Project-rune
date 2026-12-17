"""Turn a building picture on a white background into game art.

It removes the white, scales it to the width you give (world units), tilts it
to the game's camera angle (tools/squash.py), adds the outline, and makes a
matching soft shadow (art/objects/shadow_<name>.png).

Usage:
  python tools/use_building_art.py house_a=cottage.png@250 apothecary_shop=apoth.png@230 \
         farmhouse=porch.png@300:flip
Then rebuild the island (tools/build_island.py) so the new sizes are used.
The old pictures are kept in tools/old_art/buildings/ the first time.
"""
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from squash import squash            # noqa: E402
from use_object_art import cut_white  # noqa: E402


def scale_to_width(a, width):
    im = Image.fromarray(a, "RGBA")
    h = max(1, round(im.height * width / im.width))
    p = np.array(im).astype(float)
    p[..., :3] *= p[..., 3:] / 255
    sm = np.array(Image.fromarray(p.astype(np.uint8)).resize((width, h), Image.LANCZOS)).astype(float)
    al = sm[..., 3:].clip(1e-3, 255)
    sm[..., :3] = (sm[..., :3] / (al / 255)).clip(0, 255)
    return Image.fromarray(sm.clip(0, 255).astype(np.uint8), "RGBA")


def make_shadow(width):
    base = Image.open("tools/old_art/shadow_house_a.png" if os.path.exists("tools/old_art/shadow_house_a.png")
                      else "art/objects/shadow_house_a.png")
    return base.resize((round(width * 1.25), base.height), Image.LANCZOS)


def main(args):
    os.makedirs("tools/old_art/buildings", exist_ok=True)
    if not os.path.exists("tools/old_art/shadow_house_a.png"):
        Image.open("art/objects/shadow_house_a.png").save("tools/old_art/shadow_house_a.png")
    for a in args:
        name, rest = a.split("=", 1)
        flip = rest.endswith(":flip")
        rest = rest.removesuffix(":flip")
        path, width = rest.rsplit("@", 1)
        dest = f"art/buildings/{name}.png"
        backup = f"tools/old_art/buildings/{name}.png"
        if os.path.exists(dest) and not os.path.exists(backup):
            Image.open(dest).save(backup)
        img = squash(scale_to_width(cut_white(path), int(width)))
        if flip:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        img.save(dest)
        make_shadow(img.width).save(f"art/objects/shadow_{name}.png")
        print(name, img.size)


if __name__ == "__main__":
    main(sys.argv[1:])
