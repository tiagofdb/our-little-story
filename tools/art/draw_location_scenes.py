"""Draws the location-based placeholder art for v6 (real places Tiago named), into an OUTPUT folder.
Usage: python3 draw_location_scenes.py <out_dir>
It never writes into Assets/ by itself: copy the PNGs you want over the old placeholders.
Same file names and sizes as before, so no code or config change is needed.
  Scenes/cafe-exterior.png   480x180  Copenhagen Coffee Lab, Rua de S. Paulo 62 (from Tiago's Street View photo)
  Scenes/cafe-interior.png   320x180  inside the café (Scandinavian style: white walls, light wood; layout guessed)
  Scenes/chiado-church.png   480x180  Chiado street with calcada, then the steps of Igreja de Sao Nicolau
  Scenes/bairro-alto-bar.png 320x180  RAW Culture Art Bar, Bairro Alto (from Tiago's photo: black sofa on the right)
  Objects/cafe-door.png 22x46, cafe-window.png 34x26 (green frames), counter.png 90x36 (light wood), vendor.png 40x44 (chestnut cart)
  Objects/galao.png, chestnut-cone.png (carried), sideboard.png, glass-table.png (RAW Culture), UI/arrow.png (red)
  Scenes/first-kiss-bar.png 320x180 (Machimbombo, from Tiago's photos), Objects/stool.png 14x12, bar-table.png 30x24
  Scenes/cais-do-sodre.png 480x180, Scenes/terreiro-do-paco.png 480x180, Objects/station-sign.png 70x16, station-entrance.png 56x60, christmas-tree.png 128x110 (2 frames)
Needs Pillow. Deterministic (fixed random seed)."""
import os, sys, random
from PIL import Image, ImageDraw

if len(sys.argv) < 2: sys.exit('usage: python3 draw_location_scenes.py <output folder>')
OUT = os.path.abspath(sys.argv[1])
if 'Assets' in OUT.split(os.sep): sys.exit('Refusing to write inside an Assets folder: pick another output folder.')
R = random.Random(2026)

# ---------- tiny helpers ----------
class Pic:
    def __init__(s, w, h, bg=(0, 0, 0, 0)):
        s.im = Image.new('RGBA', (w, h), bg); s.d = ImageDraw.Draw(s.im); s.w, s.h = w, h
    def r(s, x, y, w, h, c):
        if w > 0 and h > 0: s.d.rectangle([x, y, x + w - 1, y + h - 1], fill=c)
    def p(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h: s.im.putpixel((x, y), hexc(c))
    def hline(s, x, y, w, c): s.r(x, y, w, 1, c)
    def vline(s, x, y, h, c): s.r(x, y, 1, h, c)
    def arch(s, x, y, w, h, c):                 # filled round-top arch, x,y = top-left, w wide, h tall
        rad = w // 2
        for yy in range(h):
            if yy < rad:
                dy = rad - yy - 0.5
                half = int(round((rad * rad - dy * dy) ** 0.5)) if rad * rad - dy * dy > 0 else 0
                s.r(x + rad - half, y + yy, half * 2 + (w % 2), 1, c)
            else:
                s.r(x, y + yy, w, 1, c)
    def text(s, x, y, txt, c):                  # 3x5 pixel font, 1px spacing
        for ch in txt.upper():
            g = FONT.get(ch)
            if g:
                for j, row in enumerate(g):
                    for i, b in enumerate(row):
                        if b == '1': s.p(x + i, y + j, c)
            x += 4
    def save(s, rel):
        path = os.path.join(OUT, rel); os.makedirs(os.path.dirname(path), exist_ok=True); s.im.save(path)

def hexc(c):
    if isinstance(c, tuple): return c if len(c) == 4 else c + (255,)
    c = c.lstrip('#'); return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), 255)

def tw(txt): return len(txt) * 4 - 1

FONT = {k: v.split() for k, v in {
 'A': '010 101 111 101 101', 'B': '110 101 110 101 110', 'C': '011 100 100 100 011', 'D': '110 101 101 101 110',
 'E': '111 100 110 100 111', 'F': '111 100 110 100 100', 'G': '011 100 101 101 011', 'H': '101 101 111 101 101',
 'I': '111 010 010 010 111', 'J': '001 001 001 101 010', 'K': '101 101 110 101 101', 'L': '100 100 100 100 111',
 'M': '101 111 111 101 101', 'N': '110 101 101 101 101', 'O': '010 101 101 101 010', 'P': '110 101 110 100 100',
 'Q': '010 101 101 110 011', 'R': '110 101 110 101 101', 'S': '011 100 010 001 110', 'T': '111 010 010 010 010',
 'U': '101 101 101 101 111', 'V': '101 101 101 101 010', 'W': '101 101 111 111 101', 'X': '101 101 010 101 101',
 'Y': '101 101 010 010 010', 'Z': '111 001 010 100 111', ' ': '000 000 000 000 000', '.': '000 000 000 000 010',
 '0': '111 101 101 101 111', '2': '110 001 010 100 111', '6': '011 100 111 101 111', '8': '111 101 111 101 111',
}.items()}

def noise(pic, x, y, w, h, colors, n):
    for _ in range(n): pic.p(x + R.randrange(w), y + R.randrange(h), R.choice(colors))

def calcada_waves(pic, x0, y0, w, h, light, dark, speck):
    """Portuguese pavement: light limestone with black basalt waves (Rossio / Chiado style)."""
    pic.r(x0, y0, w, h, light)
    noise(pic, x0, y0, w, h, [speck], w * h // 12)
    import math
    for band in range(0, h, 9):
        for x in range(x0, x0 + w):
            yy = y0 + band + int(round(2 * math.sin((x - x0) / 6.0)))
            for t in range(2):
                if y0 <= yy + t < y0 + h: pic.p(x, yy + t, dark)

def cobbles(pic, x0, y0, w, h, base, joint, light):
    pic.r(x0, y0, w, h, base)
    for y in range(y0, y0 + h, 3):
        off = (y // 3) % 2 * 2
        for x in range(x0 + off, x0 + w, 4): pic.p(x, y, joint)
    noise(pic, x0, y0, w, h, [light], w * h // 10)

def balcony(pic, x, y, w, rail='#2b302d', slab='#c9c2b2', slab_dark='#9d968a'):
    """Iron balcony: stone slab + rail with balusters."""
    pic.r(x, y + 9, w, 2, slab); pic.r(x, y + 11, w, 1, slab_dark)
    pic.hline(x, y, w, rail); pic.hline(x, y + 8, w, rail)
    for bx in range(x, x + w, 2): pic.vline(bx, y + 1, 7, rail)
    pic.vline(x + w - 1, y, 9, rail)

def tall_window(pic, x, y, w, h, frame, glass, glass2, sill=None):
    pic.r(x, y, w, h, frame)
    pic.r(x + 1, y + 1, w - 2, h - 2, glass)
    pic.vline(x + w // 2, y + 1, h - 2, frame)
    for yy in range(y + h // 3, y + h - 1, h // 3): pic.hline(x + 1, yy, w - 2, frame)
    pic.r(x + 1, y + 1, (w - 2) // 2, 2, glass2)
    if sill: pic.r(x - 1, y + h, w + 2, 1, sill)


# =====================================================================
# 1) CAFÉ EXTERIOR: Copenhagen Coffee Lab, Rua de S. Paulo 62 (480x180)
#    From the Street View photo: cream upper floor, green-framed tall windows, continuous iron balconies,
#    pink-washed ground floor with stone surrounds, two arched entrances with dark awnings
#    "COPENHAGEN COFFEE LAB", bus shelter with bench, black bollards, cobbled pavement, tram tracks,
#    overhead tram wires, pink neighbour building on the right.
#    Objects drawn by the game on top: windows at x=273/343 (y 108-134), door at x=307 (y 104-150), lamp at x=120.
# =====================================================================
def cafe_exterior():
    P = Pic(480, 180, '#bcd6e4')
    P.r(0, 0, 480, 6, '#a9cadb')
    # --- left neighbour (pale yellow, x 0-150) ---
    P.r(0, 4, 150, 136, '#e6d29a'); P.r(0, 4, 150, 3, '#cdb77d')
    for wx in range(10, 150, 34):
        tall_window(P, wx, 16, 14, 26, '#f4efe2', '#5f7f8e', '#8fb0bd', '#cdb77d')
        tall_window(P, wx, 58, 14, 26, '#f4efe2', '#5f7f8e', '#8fb0bd')
        balcony(P, wx - 3, 76, 20)
    P.r(0, 96, 150, 44, '#d9c48c'); P.hline(0, 96, 150, '#bfa96f')
    P.r(14, 104, 34, 36, '#3d3a36'); P.r(16, 106, 30, 34, '#6b8792')
    P.r(84, 106, 20, 34, '#5a4030'); P.r(86, 108, 16, 30, '#4a3324')
    # --- café building (x 150-410) ---
    X0, X1 = 150, 410
    P.r(X0, 0, X1 - X0, 140, '#ece3cf')                       # cream upper floors
    P.r(X0, 0, X1 - X0, 2, '#d8ccb2')
    P.vline(X0, 0, 140, '#d5c9b0'); P.vline(X1 - 1, 0, 140, '#d5c9b0')
    win_x = [176, 222, 266, 312, 356, 392]
    for wx in win_x:                                           # 2nd floor
        tall_window(P, wx - 7, 6, 14, 28, '#3f6b4a', '#7d968c', '#a9bdb4', '#d8ccb2')
    for wx in win_x:                                           # 1st floor (balcony floor)
        tall_window(P, wx - 7, 42, 14, 30, '#3f6b4a', '#4c5b55', '#7d968c')
    balcony(P, 158, 62, 88); balcony(P, 250, 62, 70); balcony(P, 324, 62, 80)
    # ground floor: pink wash with stone surrounds
    P.r(X0, 74, X1 - X0, 66, '#e7c3b8'); P.r(X0, 74, X1 - X0, 2, '#cfc6b4')
    for px in (150, 210, 250, 290, 324, 362, 400):            # stone pilasters
        P.r(px, 76, 6, 64, '#ddd5c4'); P.vline(px + 5, 76, 64, '#c2b9a6')
    # left big shop window with "COFFEE LAB" lettering (behind the bus shelter)
    P.r(158, 92, 50, 48, '#cfc6b4'); P.r(160, 94, 46, 44, '#2f3a3a'); P.r(161, 95, 44, 8, '#43504f')
    P.r(162, 112, 42, 2, '#6a5a44'); P.r(164, 108, 6, 4, '#c99a5a'); P.r(172, 109, 5, 3, '#e0b878'); P.r(190, 108, 8, 4, '#c99a5a')
    P.text(173, 118, 'COFFEE', '#f2efe6'); P.text(179, 124, 'LAB', '#f2efe6')
    # stone frames where the two window objects sit (x 256-290, 326-360; y 108-134) + their awnings
    for cx in (273, 343):
        P.r(cx - 19, 100, 38, 40, '#cfc6b4'); P.r(cx - 17, 106, 34, 34, '#2f3a3a')
        P.r(cx - 18, 98, 36, 2, '#3a3d40')
        for k in range(5): P.r(cx - 18 + k, 100 + k, 36 - 2 * k, 1, '#45494c')    # slanted awning
        P.r(cx - 18, 104, 36, 2, '#2c2f31')
    # arched entrance 1 (door object at x=307, 22 wide, top y=104): stone arch + awning with the name
    P.arch(290, 80, 34, 60, '#cfc6b4'); P.arch(293, 83, 28, 57, '#2a2726')
    P.r(281, 82, 52, 2, '#3a3d40')
    for k in range(3): P.r(281 + k, 84 + k, 52 - 2 * k, 1, '#45494c')
    P.r(281, 87, 52, 15, '#2c2f31')
    P.text(307 - tw('COPENHAGEN') // 2, 89, 'COPENHAGEN', '#f2efe6')
    P.text(307 - tw('COFFEE LAB') // 2, 95, 'COFFEE LAB', '#f2efe6')
    # arched entrance 2 (open doorway, right) with awning
    P.arch(366, 84, 32, 56, '#cfc6b4'); P.arch(369, 87, 26, 53, '#2a2726')
    P.r(371, 108, 22, 32, '#4a3a30'); P.r(374, 112, 6, 6, '#c99a5a')            # warm interior glimpse
    P.r(360, 90, 44, 3, '#3a3d40')
    for k in range(3): P.r(360 + k, 93 + k, 44 - 2 * k, 1, '#45494c')
    P.r(360, 96, 44, 8, '#2c2f31'); P.text(382 - tw('BAKERY') // 2, 98, 'BAKERY', '#f2efe6')
    # wall lamp + small grille box (from photo)
    P.r(230, 82, 2, 6, '#3a3d40'); P.r(228, 80, 6, 3, '#3a3d40'); P.r(229, 83, 4, 2, '#f2e3b3')
    # --- pink neighbour on the right (x 410-480) ---
    P.r(410, 10, 70, 130, '#e9a89a'); P.r(410, 10, 70, 3, '#d38f80'); P.r(476, 10, 4, 130, '#cfc6b4')
    for wx in (420, 448):
        for wy in (20, 52):
            tall_window(P, wx, wy, 14, 22, '#f2efe6', '#6b7f88', '#97aab2', '#d9d2c4')
    P.r(412, 88, 64, 52, '#cfc6b4'); P.r(420, 100, 18, 40, '#4a4440'); P.r(446, 100, 22, 26, '#38403f')
    # --- overhead tram wires ---
    for y0, y1 in ((1, 4), (3, 7)):                           # kept in the top rows, above the HUD text
        for x in range(0, 480):
            P.p(x, y0 + (y1 - y0) * x // 480, '#4a4a4a')
    P.r(406, 3, 3, 3, '#4a4a4a')
    # --- pavement (cobbled calçada), curb, street with tram rails ---
    cobbles(P, 0, 140, 480, 20, '#d9d3c6', '#bdb6a8', '#e9e4d9')
    P.r(0, 160, 480, 2, '#b4ada0'); P.r(0, 162, 480, 1, '#8f897e')
    P.r(0, 163, 480, 17, '#7d7f80'); noise(P, 0, 163, 480, 17, ['#868889', '#737576'], 900)
    for ry in (168, 176):
        P.r(0, ry, 480, 1, '#a7aaab'); P.r(0, ry + 1, 480, 1, '#55585a')
    # --- bus shelter in front of the shop window (x 150-214) ---
    P.r(150, 88, 66, 3, '#5f6669'); P.r(150, 91, 66, 1, '#3e4447')
    P.r(152, 91, 2, 59, '#4a5154'); P.r(212, 91, 2, 59, '#4a5154')
    for x in range(155, 211):                                   # glass back panel (light tint)
        for y in range(96, 138):
            if (x + y) % 7 == 0: P.p(x, y, '#9fb2b6')
    P.r(186, 104, 22, 16, '#e8e6df'); P.r(187, 105, 20, 14, '#9cc0d8'); P.r(190, 108, 6, 3, '#e07a4a'); P.r(198, 112, 5, 4, '#6aa86a')
    P.r(160, 132, 40, 3, '#8e9a9d'); P.r(162, 135, 2, 9, '#5f6669'); P.r(196, 135, 2, 9, '#5f6669')   # bench
    # --- street-sign pole (right) and black bollards on the curb ---
    P.r(432, 96, 2, 54, '#5f6669'); P.arch(428, 96, 10, 10, '#2f6db5'); P.r(430, 100, 5, 1, '#f2efe6'); P.r(434, 99, 1, 3, '#f2efe6')
    P.r(428, 108, 10, 4, '#e8c040'); P.r(429, 109, 8, 2, '#2c2f31')
    for bx in (232, 262, 352, 392, 452):
        P.r(bx, 138, 3, 16, '#222324'); P.p(bx + 1, 138, '#4a4c4e')
    P.save('Scenes/cafe-exterior.png')


# =====================================================================
# 2) CAFÉ INTERIOR (320x180): Scandinavian style ("white dominates, light woods"; Time Out on the chain,
#    and the chain's page "Scandinavian design"). Old Lisbon building: arched openings, green window frames.
#    Layout and details are GUESSED.  Objects on top: windows x=57/257 (y 50-76), counter x=271, table 160, chairs.
# =====================================================================
def cafe_interior():
    P = Pic(320, 180, '#f1ede4')
    P.r(0, 0, 320, 6, '#e3ddd0'); P.hline(0, 6, 320, '#d6cfbf')
    noise(P, 0, 7, 320, 110, ['#ece7dc'], 500)
    # recessed arches in the back wall (old building)
    for ax in (98, 178):
        P.arch(ax, 28, 44, 88, '#e6e0d3'); P.arch(ax + 3, 31, 38, 85, '#ddd6c7')
    # shelf with coffee bags + cups in the left arch
    P.r(102, 58, 36, 2, '#c9a878'); P.r(102, 82, 36, 2, '#c9a878')
    for i, c in enumerate(('#2f2f2f', '#c9a878', '#2f2f2f', '#e9e4d9', '#2f2f2f')):
        P.r(104 + i * 7, 50, 5, 8, c); P.p(105 + i * 7, 52, '#f1ede4')
    for i in range(5): P.r(105 + i * 7, 78, 4, 4, '#f7f5f0'); P.p(109 + i * 7, 79, '#f7f5f0')
    # plant in the right arch
    P.r(194, 98, 12, 18, '#e9e4d9'); P.r(195, 98, 10, 2, '#d6cfbf')
    for (x, y) in ((192, 88), (198, 82), (204, 86), (196, 92), (202, 92), (190, 94), (208, 94), (199, 76)):
        P.r(x, y, 5, 6, '#4f7f55'); P.p(x + 1, y + 1, '#6fa073')
    # wall sign above where the counter stands
    P.r(240, 30, 64, 14, '#2c2f31'); P.text(272 - tw('COPENHAGEN') // 2, 32, 'COPENHAGEN', '#f2efe6')
    P.text(272 - tw('COFFEE LAB') // 2, 38, 'COFFEE LAB', '#f2efe6')
    # menu board + pastry shelf behind the counter
    P.r(284, 70, 28, 22, '#3b3b3b'); [P.hline(287, 74 + k * 4, 16 + (k % 2) * 6, '#d9d4c8') for k in range(4)]
    P.r(278, 62, 36, 2, '#c9a878')
    for i in range(5): P.r(280 + i * 7, 57, 5, 5, '#d39a54'); P.p(282 + i * 7, 58, '#f0c98a')
    # pendant lamps
    for lx in (50, 160, 270):
        P.vline(lx, 0, 18, '#2c2f31'); P.r(lx - 5, 18, 11, 4, '#2c2f31'); P.r(lx - 4, 22, 9, 1, '#fff3c8')
    # wainscot + skirting
    P.r(0, 116, 320, 12, '#e7e1d4'); P.hline(0, 116, 320, '#d6cfbf'); P.r(0, 126, 320, 2, '#c9a878')
    # light wood floor
    P.r(0, 128, 320, 52, '#dcc095')
    for y in range(128, 180, 5):
        P.hline(0, y, 320, '#c9a878')
        off = (y // 5) % 3 * 23
        for x in range(off, 320, 70): P.vline(x, y + 1, 4, '#c9a878')
    noise(P, 0, 129, 320, 51, ['#e6cca4', '#d2b486'], 400)
    P.save('Scenes/cafe-interior.png')


# =====================================================================
# 3) CHIADO + IGREJA DE SÃO NICOLAU (480x180)
#    Left: Chiado (Tiago: the chestnuts were "no meio do Chiado"): Pombaline facades with iron balconies,
#    black-and-white calçada, tram rails. Exact spot is GENERIC.
#    Right: Igreja de São Nicolau (named in the brief): pale neoclassical facade with two bell towers
#    ("facade with two towers": quovadislisboa) and wide steps. Colours/proportions are stylised.
#    Kept identical to the old placeholder: steps 4 x 8px (tops y=118/126/134/142, x 190-410),
#    church door region x 285-325 y 72-118 (the 'church' hotspot). Vendor object at x=130, chestnuts at x=352.
# =====================================================================
def chiado_church():
    P = Pic(480, 180)
    sky = ['#f0b48a', '#eda884', '#e89a80', '#df8c7e', '#d07f80']   # late-afternoon sky (time of day guessed)
    for i, c in enumerate(sky): P.r(0, i * 8, 480, 8, c)
    P.r(0, 40, 480, 110, '#d07f80')
    # --- Chiado buildings (x 0-186) ---
    blds = [(0, 46, 12, '#e9d7a4', '#cdb77d'), (46, 52, 6, '#f1ebe0', '#d6cfbf'), (98, 50, 16, '#e7b0a0', '#cf9584'), (148, 40, 8, '#d9c3a0', '#bfa983')]
    for bx, bw, by, col, dark in blds:
        P.r(bx, by, bw, 150 - by, col); P.r(bx, by, bw, 3, dark); P.vline(bx + bw - 1, by, 150 - by, dark)
        for wx in range(bx + 6, bx + bw - 10, 14):
            for wy in range(by + 10, 92, 26):
                tall_window(P, wx, wy, 9, 16, '#f6f1e6', '#5a6e78', '#86a0aa')
                balcony(P, wx - 2, wy + 10, 13)
        P.r(bx, 108, bw, 42, dark)                           # ground-floor shop band
        P.r(bx + 4, 114, bw - 12, 30, '#2f3637'); P.r(bx + 5, 115, bw - 14, 5, '#4a5556')
        P.r(bx + 4, 110, bw - 12, 3, '#3c5a46')
    # old-style street lamp painted on the left building corner
    P.r(92, 70, 6, 8, '#2c2f31'); P.r(93, 72, 4, 4, '#ffe8a8'); P.r(94, 78, 2, 6, '#2c2f31')
    # --- transition lane / shadow between Chiado and the church square ---
    P.r(186, 40, 14, 110, '#b9746f')
    # --- Igreja de São Nicolau (x 200-410) ---
    stone, stone_d, stone_l, roof = '#eadfc4', '#cbbd9c', '#f6efdc', '#8c6a52'
    P.r(200, 60, 210, 90, stone); P.r(200, 60, 210, 2, stone_d)
    # central pediment
    for k in range(18): P.r(241 + k * 3, 60 - k, 128 - k * 6, 1, stone)
    for k in range(18): P.p(241 + k * 3, 60 - k, stone_d); P.p(368 - k * 3, 60 - k, stone_d)
    P.hline(241, 60, 128, stone_d); P.r(302, 36, 6, 4, stone_d); P.r(304, 30, 2, 8, '#6b5a48'); P.r(302, 32, 6, 2, '#6b5a48')  # cross
    # cornice + pilasters
    P.r(200, 62, 210, 3, stone_l); P.hline(200, 65, 210, stone_d)
    for px in (241, 268, 340, 367): P.r(px, 66, 4, 52, stone_l); P.vline(px + 3, 66, 52, stone_d)
    # two bell towers
    for tx in (205, 369):
        P.r(tx, 26, 36, 124, stone); P.vline(tx + 35, 26, 124, stone_d); P.vline(tx, 26, 124, stone_l)
        P.r(tx - 1, 24, 38, 3, stone_d)
        P.arch(tx + 10, 32, 16, 20, stone_d); P.arch(tx + 12, 34, 12, 18, '#4a3a32')   # bell opening
        P.r(tx + 15, 38, 6, 6, '#a8843a')                                               # bell
        P.r(tx + 2, 14, 32, 10, stone)                                                  # cap
        for k in range(6): P.r(tx + 6 + k * 2, 8 - k, 24 - k * 4, 1, roof)
        P.r(tx + 2, 14, 32, 1, stone_d); P.r(tx + 17, 0, 2, 4, '#6b5a48')
        P.arch(tx + 12, 74, 12, 18, '#4a5560'); P.r(tx + 12, 92, 12, 1, stone_d)         # tower window
        P.r(tx - 1, 64, 38, 2, stone_d)
    # main portal (dark door with stone surround) inside the 'church' hotspot x 285-325, y 72-118
    P.arch(285, 72, 40, 46, stone_d); P.arch(289, 76, 32, 42, '#5a3b2c')
    P.vline(305, 84, 34, '#3f2a20'); P.r(295, 96, 2, 2, '#c9a24a'); P.r(313, 96, 2, 2, '#c9a24a')
    # windows over side doors
    for wx in (252, 350): P.arch(wx, 74, 10, 20, '#4a5560'); P.r(wx - 1, 94, 12, 1, stone_d)
    # --- right neighbour ---
    P.r(410, 44, 70, 106, '#d9b88c'); P.r(410, 44, 70, 3, '#bf9f74')
    for wx in (418, 446):
        for wy in (56, 84): tall_window(P, wx, wy, 10, 18, '#f6f1e6', '#5a6e78', '#86a0aa')
    P.r(410, 112, 70, 38, '#bf9f74'); P.r(420, 118, 16, 32, '#4a4440')
    # --- ground: black-and-white calçada waves everywhere, tram rails on the Chiado side ---
    calcada_waves(P, 0, 150, 480, 30, '#e6e1d3', '#6a6a6e', '#d6d0c0')
    for ry in (170, 177):
        P.r(0, ry, 186, 1, '#a7aaab'); P.r(0, ry + 1, 186, 1, '#55585a')
    # --- the church steps (same geometry as before: characters sit on them at y=142) ---
    for i in range(4):
        x, y, w = 190 + i * 10, 142 - 8 * i, 220 - i * 20
        P.r(x, y, w, 8, '#d9d0bd' if i % 2 else '#cfc5b0'); P.hline(x, y, w, '#efe8d8'); P.hline(x, y + 7, w, '#b3a890')
    P.save('Scenes/chiado-church.png')


# =====================================================================
# 4) RAW CULTURE ART BAR, Rua do Norte 90 / Bairro Alto (320x180)
#    Drawn from Tiago's photo (2026-12-08): grey gallery walls, concrete ceiling beam with black track spotlights,
#    big painting of orange and white flowers on dark green, colourful painting on the left wall, fire extinguisher,
#    window with blue neon and dark teal curtains, white radiator, BLACK LEATHER SOFA with black-and-white striped
#    cushions on the right (where Tiago and Lara sat: the game seats them at x=175 and x=235), wooden armchair,
#    dark rug, polished grey concrete floor. Paintings are simplified, not copies.
#    Objects on top: counter x=65 (wooden sideboard in the photo), bottles x=50 (standing on it), table + drinks x=205.
# =====================================================================
def raw_culture_bar():
    P = Pic(320, 180, '#6f706e')
    noise(P, 0, 22, 320, 100, ['#737472', '#6b6c6a'], 900)
    # ceiling, beam and track lights
    P.r(0, 0, 320, 18, '#a9aaa6'); P.r(0, 18, 320, 4, '#8e8f8b'); P.r(120, 0, 26, 22, '#b9bab6'); P.vline(146, 0, 22, '#8e8f8b')
    P.hline(0, 9, 320, '#1c1c1c')
    for lx in (30, 80, 178, 236, 292):
        P.r(lx, 10, 2, 3, '#1c1c1c'); P.r(lx - 2, 13, 6, 4, '#1c1c1c'); P.r(lx - 1, 17, 4, 1, '#fff1c4')
    # colourful painting on the left wall (figures in pastel colours, simplified)
    P.r(0, 26, 26, 96, '#1a1a1c'); P.r(0, 28, 24, 92, '#d9d4e8')
    for (x, y, w, h, c) in ((2, 32, 10, 14, '#7a62b0'), (12, 40, 10, 10, '#e7a0b8'), (3, 52, 8, 20, '#f2efe6'), (12, 56, 10, 8, '#4a7ad0'),
                            (4, 76, 16, 10, '#b84a6a'), (2, 90, 9, 14, '#e8c040'), (13, 92, 9, 18, '#6a4a9a'), (6, 108, 12, 8, '#f2efe6')):
        P.r(x, y, w, h, c)
    # big flower painting (orange and white flowers on dark green)
    P.r(84, 30, 82, 66, '#1a1a1c'); P.r(85, 31, 80, 64, '#2f4a2a')
    for _ in range(330):
        x, y = 85 + R.randrange(80), 31 + R.randrange(64)
        c = R.choice(['#f08a2a', '#f08a2a', '#f4b040', '#f2efe6', '#e86a2a', '#5a7a3a'])
        P.p(x, y, c); P.p(x + 1, y, c) if x < 164 else None
    P.hline(85, 62, 80, '#c9c4b0')                                     # thin white line across, as in the photo
    # fire extinguisher + sign
    P.r(171, 62, 4, 4, '#d8d8d8'); P.p(172, 63, '#c0393b'); P.r(171, 80, 4, 12, '#c0303a'); P.r(172, 77, 2, 3, '#1c1c1c')
    # window with blue neon, dark teal curtains, radiator
    P.r(204, 34, 82, 66, '#3a3a38'); P.r(206, 36, 78, 62, '#52574f')
    P.vline(232, 36, 62, '#3a3a38'); P.vline(258, 36, 62, '#3a3a38'); P.hline(206, 64, 78, '#3a3a38')
    for _ in range(90): P.p(232 + R.randrange(50), 66 + R.randrange(30), R.choice(['#6a8a4a', '#d98a3a', '#3f5a34']))  # painting reflected in the glass
    for x in range(238, 274):                                          # blue neon sign seen through the window
        if x % 4: P.p(x, 46, '#5ad8ff'); P.p(x, 50, '#5ad8ff')
    P.r(236, 44, 40, 1, '#2a6a8a'); P.r(236, 52, 40, 1, '#2a6a8a')
    for cx in (192, 286):
        P.r(cx, 22, 14, 104, '#1f3f4f')
        for k in range(cx + 2, cx + 14, 4): P.vline(k, 22, 104, '#2a5466')
    P.r(250, 104, 32, 20, '#e6e6e0'); [P.vline(x, 106, 16, '#c9c9c2') for x in range(252, 282, 3)]
    # floor: polished grey concrete + dark rug under the seating
    P.r(0, 122, 320, 2, '#5a5b59'); P.r(0, 124, 320, 56, '#7c7d7a')
    noise(P, 0, 124, 320, 56, ['#848582', '#747572'], 600)
    for x in range(204, 286):
        P.p(x, 128 + (x % 3), '#8e8f8c')
    P.r(120, 146, 170, 14, '#3a2e26'); noise(P, 120, 146, 170, 14, ['#46382e'], 150)
    # wooden mid-century armchair (left of the sofa)
    P.r(118, 118, 4, 30, '#6a3e22'); P.r(122, 120, 14, 14, '#1c1c1e'); P.r(122, 134, 18, 6, '#202022')
    P.r(120, 132, 22, 3, '#7a4a28'); P.r(138, 132, 3, 16, '#6a3e22'); P.r(120, 140, 2, 8, '#6a3e22')
    # BLACK LEATHER SOFA (drawn a little lighter, lit by the spots, so Tiago's black trousers stand out) (Tiago x=175, Lara x=235; seat top at y=136 to match the sitting pose)
    P.r(152, 110, 108, 27, '#403a3e')                                  # backrest
    for tx in range(158, 258, 12):                                     # tufting
        for ty in (116, 126): P.p(tx, ty, '#2e2a2e'); P.p(tx + 1, ty - 1, '#6a6268')
    P.hline(152, 110, 108, '#6a6268')
    for cx in (156, 200, 246):                                         # black-and-white striped cushions
        P.r(cx, 120, 12, 14, '#f2efe6')
        for k in range(cx, cx + 12, 3): P.vline(k, 120, 14, '#1c1c1c')
    P.r(150, 136, 112, 9, '#4c464a'); P.hline(150, 136, 112, '#7a7278')   # seat cushions
    P.vline(206, 136, 9, '#342e32')
    P.r(146, 122, 8, 24, '#3a3438'); P.r(258, 122, 8, 24, '#3a3438')       # arms
    P.hline(146, 122, 8, '#7a7278'); P.hline(258, 122, 8, '#7a7278')
    P.r(148, 145, 116, 2, '#262226'); P.r(150, 147, 3, 3, '#262226'); P.r(259, 147, 3, 3, '#262226')
    P.save('Scenes/bairro-alto-bar.png')


# =====================================================================
# 5) CAIS DO SODRÉ STATION (480x180)
#    Sourced (Wikipedia, Cais do Sodré railway station): Art Deco, Pardal Monteiro, 1928; facade in three parts,
#    centre with five tall bays, long flat canopies on corbels, wide upper surface under a flattened arch with small
#    triangle ornaments, bronze columns, side parts divided by mosaic panels, plain two-floor annexes (the northern one tiled).
#    Colours, the clock and the left street are GUESSED. Dusk (time of day guessed).
#    Objects on top: station-sign x=270 (y 70-86), station-entrance x=270 (y 90-150).
# =====================================================================
def cais_do_sodre():
    P = Pic(480, 180)
    sky = ['#2c3a6e', '#3a4880', '#4e5a92', '#6a6aa0', '#8a7aa6', '#b08aa2', '#d49a96']
    for i, c in enumerate(sky): P.r(0, i * 7, 480, 7, c)
    P.r(0, 49, 480, 101, '#d49a96')
    stone, stone_d, stone_l = '#e6dcc6', '#c4b89c', '#f4eedd'
    # left: Praça / street side, a row of Pombaline buildings and a tree (generic)
    P.r(0, 56, 120, 94, '#d9b86a'); P.r(0, 56, 120, 3, '#bf9f54')
    for wx in range(8, 116, 18):
        for wy in (66, 92): tall_window(P, wx, wy, 9, 16, '#f6f1e6', '#f2d68a', '#f7e3a8')
    P.r(0, 118, 120, 32, '#bf9f54')
    for ax in range(6, 116, 22): P.arch(ax, 122, 14, 28, '#3a3426')
    # station: north annex (tiled), central body, south annex
    P.r(126, 70, 92, 80, '#cfe0ea'); P.r(126, 70, 92, 3, stone_d)                         # tiled annex (azulejo-ish)
    for y in range(74, 150, 4):
        for x in range(126 + (y // 4) % 2 * 2, 218, 4): P.p(x, y, '#8fb0c8')
    for wx in range(134, 214, 20):
        for wy in (82, 112): P.r(wx, wy, 12, 20, stone); P.r(wx + 1, wy + 1, 10, 18, '#f2d68a'); P.vline(wx + 6, wy + 1, 18, stone_d)
    P.r(322, 70, 92, 80, stone); P.r(322, 70, 92, 3, stone_d)                              # plain south annex
    for wx in range(330, 410, 20):
        for wy in (82, 112): P.r(wx, wy, 12, 20, stone_d); P.r(wx + 1, wy + 1, 10, 18, '#f2d68a'); P.vline(wx + 6, wy + 1, 18, stone_d)
    for px in (218, 316):                                                                  # mosaic panels between parts
        P.r(px, 52, 6, 98, '#b8a888')
        for y in range(54, 148, 3): P.p(px + 1 + (y // 3) % 4, y, '#7a6a50')
    # central body
    P.r(224, 40, 92, 110, stone); P.vline(224, 40, 110, stone_l); P.vline(315, 40, 110, stone_d)
    for k in range(8): P.r(224 + k * 2, 40 - k, 92 - k * 4, 1, stone)                     # flattened arch top
    P.hline(224, 41, 92, stone_d)
    for tx in range(232, 310, 8):                                                          # little triangle ornaments
        P.p(tx + 2, 44, stone_d); P.r(tx + 1, 45, 3, 1, stone_d); P.r(tx, 46, 5, 1, stone_d)
    P.arch(262, 50, 16, 16, stone_d); P.arch(263, 51, 14, 14, '#f4eedd')                   # clock (guessed)
    P.vline(270, 53, 5, '#2c2f31'); P.r(270, 58, 4, 1, '#2c2f31')
    for bx in range(230, 312, 16):                                                         # five tall bays + bronze columns
        P.r(bx, 70, 12, 22, '#3a3a40'); P.r(bx + 1, 71, 10, 20, '#f2d68a'); P.vline(bx + 6, 71, 20, '#3a3a40')
        P.r(bx - 3, 68, 2, 82, '#8a6a3a'); P.vline(bx - 3, 68, 82, '#b08a4a')
    P.r(311, 68, 2, 82, '#8a6a3a')
    P.r(226, 92, 88, 3, stone_d); P.r(226, 95, 88, 1, '#a89878')                         # long flat canopy
    for cx in (234, 258, 282, 306): P.r(cx, 95, 3, 3, stone_d)                            # corbels
    # ground: pavement + tram rails + river glimpse at far right
    P.r(414, 96, 66, 54, '#3a5a78'); P.hline(414, 96, 66, '#6a8aa8')
    for x in range(416, 478, 6): P.p(x, 104 + (x // 6) % 3 * 8, '#9ab8d0')
    P.r(440, 70, 2, 26, '#2c2f31'); P.r(436, 70, 10, 2, '#2c2f31')                        # ferry-terminal lamp mast (generic)
    cobbles(P, 0, 150, 480, 14, '#c9c2b4', '#a9a294', '#d9d3c6')
    P.r(0, 164, 480, 16, '#6d6f70'); noise(P, 0, 164, 480, 16, ['#77797a', '#636566'], 700)
    for ry in (168, 175): P.r(0, ry, 480, 1, '#a7aaab'); P.r(0, ry + 1, 480, 1, '#4a4c4e')
    P.save('Scenes/cais-do-sodre.png')


# =====================================================================
# 6) TERREIRO DO PAÇO / PRAÇA DO COMÉRCIO at Christmas, night (480x180)
#    Well-known features: yellow Pombaline buildings with a continuous arcade of round arches on the ground floor,
#    the Arco da Rua Augusta (triumphal arch with a clock and statues), the equestrian statue of King José I in the
#    middle, the paved square. The Christmas tree itself is drawn as a separate object (look GUESSED: no photo of the
#    tree of their year). Objects on top: tree x=250 (y 40-150), lights x=120 and x=360 (y 76-92).
# =====================================================================
def terreiro_do_paco():
    P = Pic(480, 180, '#121636')
    for _ in range(60): P.p(R.randrange(480), R.randrange(36), '#f2e3b3')
    P.r(0, 0, 480, 8, '#0e1230')
    yel, yel_d, yel_l, roof = '#e3b54a', '#c4962e', '#f0cc72', '#8a4a3a'
    # arcaded yellow buildings across the whole back
    P.r(0, 50, 480, 4, roof); P.r(0, 54, 480, 76, yel); P.hline(0, 54, 480, yel_l)
    for wx in range(6, 480, 20):
        for wy in (60, 80):
            P.r(wx, wy, 9, 13, yel_l); P.r(wx + 1, wy + 1, 7, 11, '#3a2a4a' if R.random() < .6 else '#ffd98a')
    P.hline(0, 96, 480, yel_d); P.hline(0, 97, 480, yel_l)
    for ax in range(0, 480, 16):                                         # arcade
        P.arch(ax + 2, 102, 12, 28, '#5a3a2a'); P.arch(ax + 4, 106, 8, 24, '#7a5236')
        for k in range(3): P.p(ax + 6 + k, 110, '#ffd98a')               # warm lamps in the arcade
    # Arco da Rua Augusta (right side, x 372-452)
    ax = 372
    P.r(ax, 26, 80, 104, '#ead9b0'); P.r(ax, 26, 80, 3, '#c8b488'); P.vline(ax + 79, 26, 104, '#c8b488')
    P.arch(ax + 24, 66, 32, 64, '#2a2140'); P.arch(ax + 26, 68, 28, 62, '#3a2e50')       # big opening
    for cx in (ax + 6, ax + 16, ax + 60, ax + 70): P.r(cx, 60, 4, 70, '#f4e8c8'); P.vline(cx + 3, 60, 70, '#c8b488')   # columns
    P.r(ax + 4, 56, 72, 4, '#c8b488')
    P.arch(ax + 34, 34, 12, 12, '#c8b488'); P.arch(ax + 35, 35, 10, 10, '#f4eedd'); P.vline(ax + 40, 37, 4, '#2c2f31'); P.r(ax + 40, 41, 3, 1, '#2c2f31')
    for k in range(10): P.r(ax + 16 + k * 2, 26 - k, 48 - k * 4, 1, '#ead9b0')         # attic / top group base
    P.r(ax + 34, 6, 12, 12, '#d8c49a'); P.r(ax + 38, 0, 4, 8, '#d8c49a')                # statue group on top (simplified)
    P.r(ax + 2, 40, 8, 14, '#d8c49a'); P.r(ax + 70, 40, 8, 14, '#d8c49a')               # side statues
    # equestrian statue of King José I (left of centre, x ~ 150)
    P.r(134, 112, 34, 38, '#cfc6b4'); P.r(132, 110, 38, 3, '#e0d8c8'); P.r(132, 147, 38, 3, '#b4ab98')
    P.r(140, 96, 22, 8, '#3c5a4a'); P.r(136, 92, 6, 10, '#3c5a4a'); P.r(158, 100, 3, 12, '#3c5a4a'); P.r(142, 104, 3, 8, '#3c5a4a')
    P.r(148, 82, 6, 14, '#3c5a4a'); P.r(147, 80, 8, 3, '#3c5a4a'); P.r(150, 76, 2, 4, '#3c5a4a')
    # ground: the square's pavement with diagonal pattern, lit warm near the buildings
    P.r(0, 130, 480, 20, '#6a6a7a'); P.r(0, 150, 480, 30, '#5a5a6e')
    for y in range(130, 180, 2):
        for x in range((y * 2) % 12, 480, 12): P.p(x, y, '#4e4e62')
    for x in range(0, 480): P.p(x, 131, '#8a7a6a')
    P.save('Scenes/terreiro-do-paco.png')


# =====================================================================
# 7) THIRD-DATE BAR (Machimbombo, Lisboa), interior (320x180), from Tiago's Google Maps photos (2026-12-08):
#    pink/magenta room, half disco ball on the ceiling, mirror/brass panels above, royal-blue velvet banquettes with
#    vertical channel stitching along the walls, warm LED strip at their base, barred window with pink frame and a
#    small blue bench under it, wooden floor. The couple sit on pink stools (stool.png) at a round wooden table on a
#    pink pedestal (bar-table.png). Photobooth object stays at x=290.
# =====================================================================
def first_kiss_bar():
    P = Pic(320, 180, '#d0479a')
    # ceiling
    P.r(0, 0, 320, 26, '#e070b8'); P.hline(0, 26, 320, '#b03a86')
    for x in (30, 90, 230, 290): P.r(x, 10, 4, 2, '#fff0fa')                       # small ceiling spots
    for y in range(0, 15):                                                          # half disco ball hanging from the ceiling
        half = int((14.5 ** 2 - y * y) ** 0.5)
        for x in range(160 - half, 160 + half):
            c = '#b8a070'
            if (x // 2 + y // 2) % 2 == 0: c = '#d8c898'
            if (x + y * 3) % 7 == 0: c = '#fff6d8'
            if x < 160 - half + 2 or y == 14 - 0: c = '#8a7650'
            P.p(x, y, c)
    for (x0, y0, x1, y1) in ((140, 18, 120, 30), (180, 18, 204, 32), (160, 18, 160, 40), (150, 20, 132, 44), (170, 20, 192, 46)):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(0, n, 2): P.p(x0 + (x1 - x0) * i // n, y0 + (y1 - y0) * i // n, '#ffe2f4')   # light beams
    # walls: magenta with mirror / brass panels
    P.r(0, 27, 320, 45, '#c8408e')
    for px in range(0, 320, 40):
        P.r(px + 2, 30, 36, 36, '#d98a7a'); P.r(px + 3, 31, 34, 34, '#e9a38a')
        for k in range(4): P.hline(px + 4, 38 + k * 7 + (px // 40) % 2, 32, '#c06a6a')
    for sx in (22, 268): P.r(sx, 34, 10, 12, '#2a1a2a'); P.r(sx + 2, 36, 6, 8, '#3a2a3a')   # speakers
    # barred window, pink frame, small blue bench under it (back centre)
    P.r(132, 32, 56, 66, '#ff86c8'); P.r(136, 36, 48, 58, '#f4e6f0')
    for x in range(140, 184, 5): P.vline(x, 36, 58, '#c8a0b8')
    for (x, y) in ((156, 50), (157, 52), (158, 54), (160, 55), (162, 56), (158, 58), (157, 62), (159, 66), (163, 68)): P.p(x, y, '#e070b8')  # line drawing on the glass
    # royal-blue velvet banquettes with vertical channels, along the back wall
    for (x0, x1) in ((0, 128), (192, 320)):
        P.r(x0, 70, x1 - x0, 58, '#3a2cc0')
        for x in range(x0 + 3, x1, 6): P.vline(x, 72, 54, '#2a1e96'); P.vline(x + 1, 72, 54, '#5a4ad8')
        P.hline(x0, 70, x1 - x0, '#6a5ae0')
    P.r(136, 100, 48, 14, '#3a2cc0'); P.hline(136, 100, 48, '#6a5ae0'); P.r(136, 114, 48, 14, '#2a1e96')
    P.r(0, 126, 320, 6, '#4a3ad0'); P.hline(0, 126, 320, '#7a6ae8')                   # seat cushions
    P.r(0, 132, 320, 8, '#e060a8'); P.hline(0, 139, 320, '#ffd27a'); P.hline(0, 140, 320, '#ffe8b0')   # pink plinth + warm LED strip
    # wooden floor, pink-lit
    P.r(0, 141, 320, 39, '#c27a62')
    for y in range(141, 180, 4):
        P.hline(0, y, 320, '#a8604e')
        for x in range((y // 4) % 3 * 29, 320, 64): P.vline(x, y + 1, 3, '#a8604e')
    noise(P, 0, 142, 320, 38, ['#d08a6e', '#b46c58'], 300)
    for _ in range(40): P.p(R.randrange(320), 142 + R.randrange(38), '#ffe9a0')       # disco-ball light dots
    for _ in range(30): P.p(R.randrange(320), 30 + R.randrange(95), '#fff0c0')
    P.save('Scenes/first-kiss-bar.png')


# =====================================================================
# Objects (same sizes)
# =====================================================================
def objects():
    # café door 22x46: dark green-framed glass door
    D = Pic(22, 46)
    D.r(0, 0, 22, 46, '#2f5a3d'); D.r(2, 2, 18, 41, '#3a4a46'); D.r(3, 3, 16, 18, '#7d968c'); D.r(3, 24, 16, 18, '#5f7a72')
    D.r(3, 3, 6, 2, '#a9bdb4'); D.r(16, 22, 2, 4, '#d9c48c'); D.r(0, 43, 22, 3, '#253f2d')
    D.save('Objects/cafe-door.png')
    # café window 34x26: green frames, warm glass
    W = Pic(34, 26)
    W.r(0, 0, 34, 26, '#3f6b4a'); W.r(2, 2, 30, 22, '#9cb7ad'); W.vline(16, 2, 22, '#3f6b4a'); W.vline(17, 2, 22, '#3f6b4a')
    W.hline(2, 12, 30, '#3f6b4a'); W.r(3, 3, 8, 2, '#c9dad3'); W.r(19, 3, 8, 2, '#c9dad3')
    W.r(3, 18, 13, 6, '#d9b07a'); W.r(19, 18, 12, 6, '#d9b07a'); W.r(0, 24, 34, 2, '#2f5038')
    W.save('Objects/cafe-window.png')
    # counter 90x36: light wood top, white front with light-wood slats (fits the café and the bar)
    C = Pic(90, 36)
    C.r(0, 0, 90, 5, '#d8b98a'); C.hline(0, 0, 90, '#ead3ac'); C.hline(0, 4, 90, '#b9976a')
    C.r(0, 5, 90, 31, '#efebe3'); C.vline(89, 5, 31, '#d6cfbf')
    for x in range(4, 88, 6): C.r(x, 8, 3, 25, '#dcc095')
    C.r(0, 33, 90, 3, '#b9976a')
    C.save('Objects/counter.png')
    # chestnut cart 40x44 (Lisbon "carrinho de castanhas": cart with a smoking chimney, paper cones)
    V = Pic(40, 44)
    V.r(26, 0, 4, 16, '#3a3a3a'); V.r(25, 0, 6, 2, '#2a2a2a')                 # chimney
    V.r(4, 16, 32, 6, '#5a5a5a'); V.r(6, 14, 28, 3, '#3a3a3a')                 # roasting drum lid
    V.r(2, 22, 36, 14, '#a33a2e'); V.r(2, 22, 36, 2, '#c24c3c'); V.r(4, 26, 32, 7, '#8c2e24')
    for k in range(5): V.r(6 + k * 6, 18, 4, 3, '#6a3a1c'); V.p(7 + k * 6, 18, '#a0602c')   # chestnuts on top
    V.r(5, 26, 6, 7, '#f2efe6'); V.r(6, 27, 4, 2, '#6a3a1c')                    # paper cones
    V.r(30, 25, 6, 8, '#f2efe6')
    V.r(6, 36, 2, 4, '#2a2a2a'); V.r(32, 36, 2, 4, '#2a2a2a')
    V.r(4, 38, 8, 6, '#2a2a2a'); V.r(6, 40, 4, 2, '#6a6a6a')                    # wheel
    V.r(28, 38, 8, 6, '#2a2a2a'); V.r(30, 40, 4, 2, '#6a6a6a')
    V.r(36, 24, 4, 2, '#5a3a20')                                                 # handle
    V.save('Objects/vendor.png')
    # station sign 70x16: lettering on the facade
    G = Pic(70, 16)
    G.r(0, 0, 70, 16, '#e6dcc6'); G.r(0, 0, 70, 1, '#f4eedd'); G.r(0, 15, 70, 1, '#c4b89c')
    G.text(35 - tw('CAIS DO SODRE') // 2, 3, 'CAIS DO SODRE', '#6a4a22'); G.r(25, 10, 20, 1, '#8a6a3a')
    G.p(57, 2, '#6a4a22')                                                       # accent on the E
    G.save('Objects/station-sign.png')
    # station entrance 56x60: tall bronze-framed doors under the canopy
    E = Pic(56, 60)
    E.r(0, 0, 56, 60, '#c4b89c'); E.r(4, 4, 48, 56, '#8a6a3a'); E.r(6, 6, 44, 54, '#2a2620')
    for x in (6, 20, 34): E.r(x + 1, 8, 12, 50, '#4a5a66'); E.r(x + 2, 9, 4, 20, '#6a7a86')
    E.vline(20, 6, 54, '#8a6a3a'); E.vline(34, 6, 54, '#8a6a3a'); E.hline(6, 30, 44, '#8a6a3a')
    E.r(0, 0, 56, 3, '#e6dcc6')
    E.save('Objects/station-entrance.png')
    # Christmas tree 128x110 = 2 frames of 64x110 (lights blink between frames). Look GUESSED (no photo of their tree):
    # layered cone, gold garland, many multicoloured lights, red/gold/silver baubles, big star with a glow.
    T = Pic(128, 110)
    lights = ['#ffe28a', '#fff4cf', '#ff5a6a', '#6ad0ff', '#b8ff7a', '#ff9ad8']
    for f in range(2):
        o = f * 64; rr = random.Random(77)                         # same layout in both frames, only the light colours change
        T.r(o + 28, 100, 8, 10, '#5a3328'); T.r(o + 22, 106, 20, 4, '#a3202a'); T.hline(o + 22, 106, 20, '#d8a640')   # trunk + red skirt
        for y in range(12, 101):
            tier = (y - 12) % 22
            hw = int((y - 12) * 0.30) + 3 - (3 if tier < 4 and y > 30 else 0)
            for x in range(o + 32 - hw, o + 32 + hw):
                c = '#1f5a3a' if (x + y) % 4 else '#2a7048'
                if x < o + 32 - hw + 2: c = '#174a30'
                T.p(x, y, c)
        for k in range(5):                                          # gold garland swoops
            y0 = 24 + k * 16
            for x in range(-30, 31):
                y = y0 + int(abs(x) * 0.25) + (2 if k % 2 else 0) - int(x * 0.18)
                hw = int((y - 12) * 0.30) + 2
                if abs(x) < hw: T.p(o + 32 + x, y, '#e8c040' if x % 2 else '#fff0a0')
        for i in range(60):                                         # lights
            y = rr.randrange(16, 98); hw = int((y - 12) * 0.30) + 1
            x = o + 32 + rr.randrange(-hw, hw + 1)
            T.p(x, y, lights[(i + f * 3) % len(lights)])
        for i in range(16):                                         # baubles 2x2
            y = rr.randrange(22, 96); hw = int((y - 12) * 0.30) - 1
            x = o + 32 + rr.randrange(-hw, hw)
            c = ['#d8202a', '#e8c040', '#d8d8e8', '#3a6ad8'][i % 4]
            T.r(x, y, 2, 2, c); T.p(x, y, '#ffffff')
        T.r(o + 30, 1, 5, 10, '#ffe28a'); T.r(o + 27, 4, 11, 4, '#ffe28a'); T.r(o + 31, 3, 3, 6, '#fff8d8')   # star
        if f: [T.p(o + 32 + dx, 5 + dy, '#fff8d8') for dx, dy in ((-7, -3), (7, -3), (-6, 6), (6, 6), (0, -5))]  # sparkle
    T.save('Objects/christmas-tree.png')
    # galão (tall glass with milky coffee) 5x9, carried in the hand and then on the café table
    Gl = Pic(5, 9)
    Gl.r(0, 0, 5, 9, '#e8f0f4'); Gl.r(1, 2, 3, 6, '#d8b48a'); Gl.r(1, 2, 3, 2, '#f4ecdc'); Gl.hline(0, 8, 5, '#b8c4ca')
    Gl.save('Objects/galao.png')
    # paper cone of roasted chestnuts 7x9, carried by Tiago to the church steps
    Cn = Pic(7, 9)
    Cn.r(1, 0, 2, 2, '#6a3a1c'); Cn.r(3, 0, 2, 2, '#7a4626'); Cn.p(5, 1, '#6a3a1c')
    for y in range(2, 9):
        w = max(1, 7 - (y - 2)); x0 = (7 - w) // 2
        Cn.r(x0, y, w, 1, '#f2efe6' if y % 3 else '#c9c2b0')
    Cn.save('Objects/chestnut-cone.png')
    # dark wooden sideboard 90x36 (RAW Culture bar, from Tiago's photo)
    Sb = Pic(90, 36)
    Sb.r(0, 0, 90, 4, '#7a3a1e'); Sb.hline(0, 0, 90, '#a8582e'); Sb.r(0, 4, 90, 28, '#5a2a14')
    for x in (2, 31, 60): Sb.r(x, 7, 27, 22, '#6a321a'); Sb.hline(x, 7, 27, '#8a4626'); Sb.r(x + 12, 17, 3, 2, '#c99a5a')
    Sb.r(4, 32, 3, 4, '#2a1408'); Sb.r(83, 32, 3, 4, '#2a1408')
    Sb.save('Objects/sideboard.png')
    # low glass coffee table 34x13 (RAW Culture bar)
    Gt = Pic(34, 13)
    Gt.r(0, 0, 34, 2, (190, 220, 228, 200)); Gt.hline(0, 0, 34, (240, 250, 255, 230)); Gt.r(1, 7, 32, 1, (170, 200, 210, 160))
    for x in (1, 31): Gt.r(x, 2, 2, 11, '#5a3a24')
    Gt.save('Objects/glass-table.png')
    # interaction arrow 9x5: red with a dark outline so it shows on light and dark backgrounds
    Ar = Pic(9, 5)
    for y in range(5):
        Ar.r(y, y, 9 - 2 * y, 1, '#4a0a12')
    for y in range(4):
        if 7 - 2 * y - 2 > 0: Ar.r(y + 1, y, 7 - 2 * y, 1, '#ff2a3a')
    Ar.r(2, 0, 2, 1, '#ff9aa4')
    Ar.save('UI/arrow.png')
    # pink cylindrical stool 14x12 (third-date bar): seat top level with the sitting pose
    K = Pic(14, 12)
    K.r(0, 0, 14, 3, '#f2a6cc'); K.hline(0, 0, 14, '#ffd0e6'); K.r(3, 3, 8, 7, '#e47ab0'); K.vline(4, 3, 7, '#f6b0d4')
    K.r(1, 10, 12, 2, '#e47ab0')
    K.save('Objects/stool.png')
    # round wooden bar table on a pink pedestal 30x24 (third-date bar)
    B = Pic(30, 24)
    B.r(0, 0, 30, 4, '#a8643a'); B.hline(0, 0, 30, '#c88458'); B.hline(0, 3, 30, '#7a4426')
    B.r(13, 4, 4, 17, '#f2a6cc'); B.vline(13, 4, 17, '#ffd0e6'); B.r(7, 21, 16, 3, '#e47ab0')
    B.save('Objects/bar-table.png')


if __name__ == '__main__':
    cafe_exterior(); cafe_interior(); chiado_church(); raw_culture_bar(); cais_do_sodre(); terreiro_do_paco(); first_kiss_bar(); objects()
    print('written to', os.path.abspath(OUT))
