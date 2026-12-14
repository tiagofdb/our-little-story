"""Makes the grid guide PNGs in templates/ (draw on a layer above them, then hide the guide before exporting).
Only creates MISSING files, never overwrites. Needs Pillow. The game never reads templates/.
Colours: blue lines = frame / cell edges, red = ground or feet line, grey fill = cells the game does not use,
magenta = must stay fully transparent, yellow = centre line, green = 9-slice border."""
import os
from PIL import Image, ImageDraw

T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'templates') + '/'
BLUE, RED, GREY, MAG, YEL, GREEN = (60, 120, 255, 255), (230, 40, 40, 255), (0, 0, 0, 70), (255, 0, 255, 110), (240, 200, 40, 160), (40, 200, 80, 255)


def save(img, name):                      # 'x' mode: fails rather than overwrite
    os.makedirs(T, exist_ok=True)
    if os.path.exists(T + name): return
    with open(T + name, 'xb') as f: img.save(f, 'PNG')


def cells(w, h, cols, rows, unused=(), feet=True, centre=True):
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img); fw, fh = w // cols, h // rows
    for r in range(rows):
        for c in range(cols):
            x, y = c * fw, r * fh
            if (r, c) in unused: d.rectangle([x, y, x + fw - 1, y + fh - 1], fill=GREY)
            d.rectangle([x, y, x + fw - 1, y + fh - 1], outline=BLUE)
            if centre: d.line([x + fw // 2, y + 1, x + fw // 2, y + fh - 2], fill=YEL)
            if feet: d.line([x + 1, y + fh - 1, x + fw - 2, y + fh - 1], fill=RED)   # the feet stand on this bottom row
    return img


# characters: 4x4, rows idle(2) walk(4) sit(1) talk(2), facing right, feet on the red line
used = {0: 2, 1: 4, 2: 1, 3: 2}
save(cells(128, 172, 4, 4, unused={(r, c) for r in range(4) for c in range(4) if c >= used[r]}), 'character-sheet-guide-128x172.png')
save(cells(256, 344, 4, 4, unused={(r, c) for r in range(4) for c in range(4) if c >= used[r]}), 'character-sheet-guide-256x344-double.png')
# strips of frames
save(cells(192, 52, 3, 1), 'kiss-guide-192x52.png')
save(cells(128, 110, 2, 1), 'christmas-tree-guide-128x110.png')
save(cells(80, 70, 2, 1), 'photobooth-guide-80x70.png')

# photo strip frame: magenta = the four cut-outs (must be fully transparent in the final PNG)
img = Image.new('RGBA', (56, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
d.rectangle([0, 0, 55, 169], outline=BLUE)
for y in (8, 44, 80, 116): d.rectangle([8, y, 47, y + 31], fill=MAG)
save(img, 'photo-strip-frame-guide-56x170.png')

# 9-slice: green lines = the border that is never stretched
for name, size, b in (('box', 24, 8), ('bubble', 24, 8), ('button', 16, 4)):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for v in (b, size - b - 1):
        d.line([v, 0, v, size - 1], fill=GREEN); d.line([0, v, size - 1, v], fill=GREEN)
    d.rectangle([0, 0, size - 1, size - 1], outline=BLUE)
    save(img, f'{name}-9slice-guide-{size}x{size}.png')

# scenes: red = ground (y=150), blue = one screen (320), grey band = HUD / chapter title (top 16 px)
for w in (320, 480):
    img = Image.new('RGBA', (w, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, 15], fill=GREY)
    d.line([0, 150, w - 1, 150], fill=RED)
    for x in range(0, w, 320): d.rectangle([x, 0, min(w, x + 320) - 1, 179], outline=BLUE)
    save(img, f'scene-guide-{w}x180.png')

# ending: grey = where the text panel can cover the picture (bottom 115 px at most), magenta dot = default bag spot (148, 42)
img = Image.new('RGBA', (320, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
d.rectangle([0, 65, 319, 179], fill=GREY); d.rectangle([0, 0, 319, 179], outline=BLUE)
d.rectangle([146, 40, 150, 44], outline=MAG[:3] + (255,)); d.point((148, 42), fill=(255, 90, 255, 255))   # not the exact marker colour, so a merged guide never moves the bag
save(img, 'ending-guide-320x180.png')
print('templates/ ready (existing files were left alone).')
