"""Distinct fronts for the special buildings, so you can spot them from the street.
Same footprint as a cottage (224x176 before the camera tilt)."""
import sys
sys.argv = [sys.argv[0], "/tmp/special"]
import os
os.makedirs("/tmp/special", exist_ok=True)
exec(open("/home/claude/tools/bld_lib.py").read())
from squash import squash

def banner(cv, x, y0, h, cloth, emblem):
    cv.fill(cv.rect_mask(x - 2, y0 - 3, x + 18, y0), (60, 50, 40))
    cv.fill(cv.rect_mask(x, y0, x + 16, y0 + h), cloth)
    cv.fill(cv.poly_mask([(x, y0 + h), (x + 16, y0 + h), (x + 8, y0 + h + 8)]), cloth)
    cv.fill(cv.rect_mask(x + 5, y0 + 10, x + 11, y0 + 22), emblem)
    cv.rgb[cv.rect_mask(x + 12, y0, x + 16, y0 + h)] *= 0.8

def guild(cv, y0, y1):
    w = cv.w
    window(cv, 30, y0 + 16, 30, 40, box=False)
    window(cv, w - 60, y0 + 16, 30, 40, box=False)
    door(cv, w // 2 - 15, y1 - 10, 30, 60, wood=(70, 44, 30))       # double doors
    door(cv, w // 2 + 15, y1 - 10, 30, 60, wood=(70, 44, 30))
    cv.fill(cv.ellipse_mask(w // 2 - 11, y0 + 2, w // 2 + 11, y0 + 22), (210, 176, 84))   # gold crest
    cv.fill(cv.ellipse_mask(w // 2 - 7, y0 + 6, w // 2 + 7, y0 + 18), (60, 70, 130))
    for bx in (6, 72, w - 88, w - 22):
        banner(cv, bx, y0 + 4, 40 if bx in (6, w - 22) else 30, (54, 64, 130), (220, 186, 90))

def apothecary(cv, y0, y1):
    w = cv.w
    for x in (24, w - 64):                                            # windows full of coloured bottles
        window(cv, x, y0 + 16, 40, 30, box=False, glow=True)
        for i, c in enumerate([(120, 220, 120), (220, 90, 200), (90, 160, 255), (255, 170, 60)]):
            bx = x + 3 + i * 9
            cv.fill(cv.rect_mask(bx, y0 + 34, bx + 6, y0 + 44), c)
            cv.fill(cv.rect_mask(bx + 2, y0 + 30, bx + 4, y0 + 34), c)
    door(cv, w // 2, y1 - 10, 40, 64, wood=(60, 96, 60))
    for hx in range(16, w - 10, 26):                                  # herb bundles under the eave
        cv.fill(cv.rect_mask(hx + 4, y0 + 2, hx + 5, y0 + 8), (70, 50, 30))
        cv.fill(cv.poly_mask([(hx, y0 + 8), (hx + 9, y0 + 8), (hx + 6, y0 + 18), (hx + 3, y0 + 18)]),
                [(96, 150, 70), (130, 160, 80), (150, 110, 160)][hx % 3])

def store(cv, y0, y1):
    w = cv.w
    window(cv, 20, y0 + 22, 50, 30, box=False)                        # wide display windows
    window(cv, w - 70, y0 + 22, 50, 30, box=False)
    door(cv, w // 2, y1 - 10, 40, 64)
    for x0 in (12, w - 78):                                           # striped awnings
        for i in range(6):
            c = (170, 52, 44) if i % 2 == 0 else (232, 220, 196)
            cv.fill(cv.poly_mask([(x0 + i * 11, y0 + 8), (x0 + i * 11 + 11, y0 + 8),
                                  (x0 + i * 11 + 12, y0 + 20), (x0 + i * 11 - 1, y0 + 20)]), c)
        cv.fill(cv.rect_mask(x0 - 2, y0 + 6, x0 + 68, y0 + 9), (110, 36, 30))
    for x, c in ((6, (150, 120, 80)), (w - 30, (180, 160, 110))):     # sacks and a crate by the door
        cv.fill(cv.rect_mask(x, y1 - 32, x + 24, y1 - 10), (128, 92, 56))
        cv.fill(cv.rect_mask(x, y1 - 32, x + 24, y1 - 29), (150, 112, 72))
        cv.fill(cv.ellipse_mask(x + 2, y1 - 46, x + 20, y1 - 30), c)

def inn(cv, y0, y1):
    w = cv.w
    for x in (0, 70, w - 84, w - 14):
        timber(cv, x, y0, x + 14, y1 - 10)
    timber(cv, 0, y0, w, y0 + 8)
    window(cv, 24, y0 + 20, 36, 30, shutters=(40, 90, 110))
    window(cv, w - 60, y0 + 20, 36, 30, shutters=(40, 90, 110))
    door(cv, w // 2, y1 - 10, 40, 64)
    for lx in (w // 2 - 36, w // 2 + 24):                             # lanterns either side of the door
        cv.fill(cv.rect_mask(lx, y1 - 66, lx + 12, y1 - 48), (50, 44, 40))
        cv.fill(cv.rect_mask(lx + 3, y1 - 63, lx + 9, y1 - 51), (255, 214, 120))
    cv.fill(cv.ellipse_mask(w // 2 - 9, y0 + 2, w // 2 + 9, y0 + 18), (60, 60, 64))     # anchor plaque
    cv.fill(cv.rect_mask(w // 2 - 1, y0 + 5, w // 2 + 1, y0 + 15), (200, 190, 170))
    cv.fill(cv.rect_mask(w // 2 - 5, y0 + 13, w // 2 + 5, y0 + 15), (200, 190, 170))

def farm(cv, y0, y1):
    w = cv.w
    for x in (0, w - 10):
        timber(cv, x, y0, x + 10, y1 - 10, (230, 226, 214))
    timber(cv, 0, y0, w, y0 + 6, (230, 226, 214))
    cx = w // 2                                                        # barn doors with white X braces
    cv.fill(cv.rect_mask(cx - 34, y1 - 72, cx + 34, y1 - 10), (120, 44, 36))
    for x0 in (cx - 34, cx):
        cv.fill(cv.rect_mask(x0, y1 - 72, x0 + 34, y1 - 69), (230, 226, 214))
        cv.fill(cv.rect_mask(x0, y1 - 13, x0 + 34, y1 - 10), (230, 226, 214))
        im = Image.new("L", (cv.w, cv.h), 0); d = ImageDraw.Draw(im)
        d.line([(x0 + 2, y1 - 70), (x0 + 32, y1 - 12)], fill=255, width=3)
        d.line([(x0 + 32, y1 - 70), (x0 + 2, y1 - 12)], fill=255, width=3)
        m = np.array(im) > 0
        cv.rgb[m] = (230, 226, 214)
    window(cv, 18, y0 + 18, 30, 24, box=True)
    window(cv, w - 48, y0 + 18, 30, 24, box=True)

SPECIAL = [
    ("guild_hall",      (52, 60, 96),  "stone",   guild,      21, (176, 14), (122, 118, 116)),
    ("apothecary_shop", (58, 100, 78), "plaster", apothecary, 22, (40, 14),  (214, 206, 176)),
    ("general_store",   (118, 64, 40), "siding",  store,      23, (170, 14), (150, 110, 70)),
    ("inn",             (46, 90, 104), "plaster", inn,        24, (36, 14),  (220, 204, 170)),
    ("farmhouse",       (78, 58, 42),  "siding",  farm,       25, (164, 14), (164, 60, 46)),
]
for name, roof_c, kind, details, seed, chim, wall_c in SPECIAL:
    img = make(name, 224, 176, 0.5, roof_c, kind, details, seed, chimney_at=chim, wall_color=wall_c)
    squash(Image.open(f"/tmp/special/{name}.png")).save(f"/home/claude/project-rune/art/buildings/{name}.png")
print("special ok")
