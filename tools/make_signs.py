# Hanging shop signs on a post, placed beside the doors of enterable shops.
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
OUT = "/home/claude/project-rune/art/objects"

def finish(img):
    a = np.array(img); m = a[..., 3] > 0; g = ndi.binary_dilation(m)
    a[g & ~m] = (28, 20, 16, 255); return Image.fromarray(a, "RGBA")

def sign(name, icon):
    img = Image.new("RGBA", (64, 84), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rectangle((6, 4, 11, 82), fill=(92, 62, 38, 255)); d.rectangle((6, 4, 7, 82), fill=(128, 90, 56, 255))
    d.rectangle((6, 8, 58, 12), fill=(92, 62, 38, 255))
    d.line((22, 12, 22, 20), fill=(60, 60, 64, 255)); d.line((50, 12, 50, 20), fill=(60, 60, 64, 255))
    d.rectangle((16, 20, 58, 56), fill=(150, 108, 66, 255)); d.rectangle((16, 20, 58, 23), fill=(182, 136, 88, 255))
    d.rectangle((16, 20, 58, 56), outline=(96, 64, 40, 255), width=2)
    icon(d)
    finish(img).save(f"{OUT}/{name}.png")

def potion(d):
    d.ellipse((26, 32, 48, 52), fill=(80, 180, 100, 255)); d.rectangle((33, 26, 41, 34), fill=(190, 220, 220, 255))
    d.rectangle((32, 24, 42, 27), fill=(120, 84, 50, 255)); d.ellipse((30, 36, 36, 42), fill=(190, 250, 200, 255))
def store(d):
    d.rounded_rectangle((24, 30, 50, 52), 6, fill=(214, 190, 140, 255)); d.line((28, 34, 46, 34), fill=(150, 120, 80, 255), width=2)
    d.ellipse((33, 38, 41, 46), fill=(206, 170, 86, 255))
def inn(d):
    d.rectangle((26, 30, 42, 52), fill=(214, 170, 76, 255)); d.rectangle((24, 28, 44, 33), fill=(244, 238, 220, 255))
    d.rectangle((42, 34, 48, 46), outline=(214, 170, 76, 255), width=2)
def farm(d):
    for x in range(26, 50, 5):
        d.line((x, 52, x + 2, 32), fill=(214, 176, 72, 255), width=2); d.ellipse((x, 28, x + 5, 35), fill=(244, 210, 112, 255))
def guild(d):
    d.polygon([(27, 28), (47, 28), (47, 42), (37, 54), (27, 42)], fill=(130, 40, 44, 255)); d.line((37, 28, 37, 54), fill=(220, 186, 90, 255), width=2)
def smith(d):
    d.polygon([(22, 38), (52, 38), (48, 44), (40, 44), (40, 50), (34, 50), (34, 44), (26, 44)], fill=(70, 70, 78, 255))
    d.line((22, 38, 52, 38), fill=(150, 150, 160, 255), width=2)
for n, f in (("sign_potion", potion), ("sign_store", store), ("sign_inn", inn), ("sign_farm", farm), ("sign_guild", guild), ("sign_smith", smith)):
    sign(n, f)
print("signs ok")
