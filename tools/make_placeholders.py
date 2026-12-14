"""Regenerates the placeholder PNGs in Assets/ (backgrounds, objects, UI incl. the speech bubble, kiss animation, ending art).
Only ever creates MISSING files and never overwrites anything. Needs Pillow. Characters are NOT touched. You will replace these files with your own art, so this is optional."""
import os, random
from PIL import Image, ImageDraw, ImageOps
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Assets') + '/'
random.seed(7)
def canvas(w, h): return Image.new('RGBA', (w, h), (0, 0, 0, 0))
def rects(img, cmds):
    d = ImageDraw.Draw(img)
    for x, y, w, h, c in cmds: d.rectangle([x, y, x + w - 1, y + h - 1], fill=c)
    return img
def out(img, p):                    # NEVER overwrites: a file that already exists (your artwork) is always left alone
    if os.path.exists(A + p): return
    os.makedirs(os.path.dirname(A + p), exist_ok=True)
    with open(A + p, 'xb') as f: img.save(f, 'PNG')      # 'x' = fail rather than overwrite
def scene(p, w, cmds): out(rects(canvas(w, 180), cmds), p)
def obj(p, w, h, cmds): out(rects(canvas(w, h), cmds), p)

# ---- backgrounds (no doors/lamps/tables: those are separate objects) ----
scene('Scenes/cafe-exterior.png', 480,
 [(0,0,480,150,'#2e3270')] + [(x,50+x//48%3*10,40,100,'#232652') for x in range(0,480,48)]
 + [(x,66,110,84,'#4a3f6b') for x in (0,130,390)]
 + [(w,78,12,16,'#f7d774') for x in (0,130,390) for w in range(x+10,x+100,26)]
 + [(w,106,12,16,'#2a2550') for x in (0,130,390) for w in range(x+10,x+100,26)]
 + [(250,70,120,80,'#7a4a3a'),(250,70,120,8,'#5a3328'),(285,76,50,12,'#f2e3b3'),(305,79,6,6,'#7a4a3a')]
 + [(x,92,10,10,'#c0393b' if x//10%2 else '#f2e3b3') for x in range(250,370,10)]
 + [(0,150,480,30,'#5b5b70'),(0,150,480,2,'#8a8aa0')] + [(x,164,16,1,'#4a4a5e') for x in range(0,480,32)])
scene('Scenes/cafe-interior.png', 320,
 [(0,0,320,128,'#7a4a3a'),(0,92,320,36,'#5a3328'),(0,128,320,52,'#a8754a')]
 + [(0,y,320,1,'#8a5c38') for y in range(140,180,12)] + [(100,44,120,5,'#3a2418')]
 + [(x,34,6,10,c) for x,c in ((108,'#f2e3b3'),(130,'#c0393b'),(160,'#f2e3b3'),(190,'#e0a030'))]
 + [(158,0,2,26,'#1a1a1a'),(146,26,26,10,'#ffe28a')])
steps = [(190+i*10, 142-8*i, 220-i*20, 8, '#cfc3b0' if i%2 else '#b8ab98') for i in range(4)]
scene('Scenes/chiado-church.png', 480,
 [(0,0,480,150,'#e8956a'),(0,0,480,50,'#c96a5a'),(0,60,190,90,'#c9a27a'),(410,60,70,90,'#b8906a')]
 + [(x,76,12,16,'#f7d774') for x in (20,60,100,140)] + [(x,106,12,16,'#7a4a3a') for x in (20,60,100,140)]
 + [(200,60,210,90,'#d9c7a0'),(205,40,36,110,'#cdb68a'),(369,40,36,110,'#cdb68a'),(205,32,36,10,'#8a5a4a'),
    (369,32,36,10,'#8a5a4a'),(285,72,40,46,'#5a3328'),(298,50,14,14,'#f7d774'),(303,36,4,12,'#8a5a4a'),(298,40,14,4,'#8a5a4a')]
 + [(0,150,480,30,'#8a7a70')] + steps
 + [(random.randrange(0,470),random.randrange(152,178),4,2,random.choice(['#d9722a','#b8452a','#e0a030'])) for _ in range(40)])
scene('Scenes/bairro-alto-bar.png', 320,
 [(0,0,320,120,'#3a2236'),(0,120,320,60,'#5a3a28')] + [(x,y,24,1,'#2a1626') for y in range(10,120,12) for x in range(0,320,48)]
 + [(x,0,1,20,'#1a1a1a') for x in (60,130,200,270)] + [(x-4,20,9,7,'#ffb347') for x in (60,130,200,270)]
 + [(130,40,60,14,'#e0566b'),(133,43,54,8,'#3a2236'),(250,50,30,40,'#c0393b'),(40,50,24,34,'#f2e3b3'),(0,120,320,2,'#2a1626')])
scene('Scenes/terreiro-do-paco.png', 480,
 [(0,0,480,150,'#14173a')] + [(random.randrange(480),random.randrange(50),1,1,'#f2e3b3') for _ in range(50)]
 + [(0,56,480,8,'#8a4a3a'),(0,64,480,60,'#d9a441'),(0,124,480,26,'#c18f36')]
 + [(x+6,84,18,40,'#3a2a20') for x in range(0,480,40)] + [(x+14,70,6,8,'#ffe28a') for x in range(0,480,40)]
 + [(24,30,72,94,'#e8d9b0'),(48,70,24,54,'#14173a'),(56,16,8,14,'#e8d9b0'),(24,30,72,4,'#b8a880')]
 + [(0,150,480,30,'#4a4a6a')] + [(x,y,24,1,'#3a3a58') for y in (158,168) for x in range(0,480,40)])
scene('Scenes/first-kiss-bar.png', 320,
 [(0,0,320,120,'#4a2040'),(0,120,320,60,'#3a1a2a'),(0,114,320,6,'#2a1020'),(230,30,50,50,'#1a2a5a'),(250,40,10,10,'#f2e3b3'),
  (226,26,58,4,'#2a1020'),(226,80,58,4,'#2a1020'),(224,26,6,58,'#7a2a4a'),(280,26,6,58,'#7a2a4a')]
 + [(x,0,1,18,'#1a1a1a') for x in (50,100)] + [(x-3,18,7,6,'#ffcf8a') for x in (50,100)]
 + [(30,60,40,4,'#2a1020'),(34,50,5,10,'#e0a030'),(48,48,5,12,'#c0393b'),(58,52,5,8,'#f2e3b3')])

# ---- objects ----
obj('Objects/cafe-door.png', 22, 46, [(0,0,22,46,'#3a2418'),(3,3,16,18,'#2a180e'),(3,24,16,19,'#2a180e'),(16,24,2,2,'#ffe28a')])
obj('Objects/cafe-window.png', 34, 26, [(0,0,34,26,'#3a2418'),(2,2,30,22,'#f7d774'),(16,2,2,22,'#3a2418')])
obj('Objects/street-lamp.png', 16, 56, [(7,6,2,50,'#14141e'),(3,2,10,4,'#14141e'),(4,6,8,3,'#ffe28a'),(4,52,8,4,'#14141e')])
obj('Objects/table.png', 30, 24, [(0,0,30,4,'#7a4a3a'),(0,4,30,1,'#5a3328'),(3,5,3,19,'#5a3328'),(24,5,3,19,'#5a3328')])
obj('Objects/chair.png', 14, 26, [(0,0,3,26,'#5a3328'),(0,16,14,3,'#5a3328'),(11,19,3,7,'#5a3328')])
obj('Objects/chestnuts.png', 14, 12, [(2,4,10,8,'#c9a27a'),(1,2,12,3,'#a88a5e'),(4,0,3,3,'#6a3a1c'),(8,1,3,3,'#6a3a1c')])
obj('Objects/counter.png', 90, 36, [(0,0,90,5,'#8a5a3a'),(0,5,90,31,'#5a3328')] + [(x,9,18,24,'#6a4030') for x in (4,26,48,70)])
obj('Objects/bottles.png', 40, 20, [r for x,c in ((2,'#3a8a4a'),(10,'#c0393b'),(18,'#e0a030'),(26,'#3a6ac8'),(33,'#3a8a4a')) for r in ((x,6,5,14,c),(x+1,2,3,4,c))])
obj('Objects/drinks.png', 20, 8, [(2,0,6,8,'#e8f0ff'),(3,3,4,5,'#e0a030'),(12,0,6,8,'#e8f0ff'),(13,3,4,5,'#c0393b')])
cols = ['#e0566b', '#ffe28a', '#5aa0ff', '#f2e3b3']
tree = canvas(128, 110); d = ImageDraw.Draw(tree)          # 2 frames of 64x110: the lights alternate
for f in range(2):
    o = f * 64
    d.rectangle([o+28,100,o+35,109], fill='#5a3328')
    for y in range(8, 100):
        hw = int((y-8)*0.33) + 4; d.rectangle([o+32-hw,y,o+31+hw,y], fill='#2f7a4a' if (y//6)%2 else '#256a3c')
    d.rectangle([o+29,0,o+34,6], fill='#ffe28a')
    for k in range(18):
        y = 14 + k*5; hw = int((y-8)*0.33); x = o + 32 + ((k*7) % (2*hw+1)) - hw
        d.rectangle([x,y,x+1,y+1], fill=cols[(k+f)%4])
out(tree, 'Objects/christmas-tree.png')
obj('Objects/christmas-lights.png', 120, 16, [(x,abs(x//8%4-2)*3+1,8,1,'#14141e') for x in range(0,120,8)] + [(x,abs(x//8%4-2)*3+2,3,3,cols[x//8%4]) for x in range(0,120,8)])

# ---- UI ----
b = canvas(24, 24); d = ImageDraw.Draw(b); d.rectangle([0,0,23,23], fill='#1b1b33'); d.rectangle([2,2,21,21], outline='#f2e3b3'); out(b, 'UI/box.png')
out(rects(canvas(16,16), [(0,0,16,16,'#1b1b33'),(1,1,14,14,'#e0566b'),(1,1,14,1,'#ff8a9a'),(1,1,1,14,'#ff8a9a'),(1,14,14,1,'#a33a4c'),(14,1,1,14,'#a33a4c')]), 'UI/button.png')
out(rects(canvas(9,5), [(0,0,9,1,'#ffe28a'),(1,1,7,1,'#ffe28a'),(2,2,5,1,'#ffe28a'),(3,3,3,1,'#ffe28a'),(4,4,1,1,'#ffe28a')]), 'UI/arrow.png')
# speech bubble (9-slice, 8px border, light inside: the text is dark) + its tail (points down at the speaker; top 2 rows overlap the bubble's bottom edge)
bub = canvas(24, 24); d = ImageDraw.Draw(bub); d.rounded_rectangle([0,0,23,23], radius=4, fill='#fff8e7', outline='#1b1b33'); out(bub, 'UI/bubble.png')
tl = canvas(9, 6)
for y, r in enumerate(['fffffffff','offfffffo','.offfffo.','..offfo..','...ofo...','....o....']):
    for x, c in enumerate(r):
        if c != '.': tl.putpixel((x, y), (255, 248, 231, 255) if c == 'f' else (27, 27, 51, 255))
out(tl, 'UI/bubble-tail.png')
heart = canvas(9, 8)
for y, r in enumerate(['.xx...xx.','xxxx.xxxx','xxxxxxxxx','xxxxxxxxx','.xxxxxxx.','..xxxxx..','...xxx...','....x....']):
    for x, c in enumerate(r):
        if c == 'x': heart.putpixel((x, y), (224, 86, 107, 255))
out(heart, 'UI/heart.png')

# ---- kiss animation + ending art (built from the character sheets) ----
FW, FH = 32, 43
def first_frame(name):                                       # idle frame 1 (top-left of the 4x4 sheet), whatever size your sheet is; scaled to 32x43 for the placeholder
    path = A + 'Characters/' + name
    if not os.path.exists(path): raise SystemExit('Assets/Characters/' + name + ' is missing. This script never creates the character sheets; put your tiago.png and lara.png there first.')
    im = Image.open(path).convert('RGBA'); im = im.crop((0, 0, im.width // 4, im.height // 4))
    return im if im.size == (FW, FH) else im.resize((FW, FH), Image.NEAREST)
ti = first_frame('tiago.png'); la = ImageOps.mirror(first_frame('lara.png'))
k = canvas(192, 52)                                          # 3 frames of 64x52: apart, closer, kiss
for f, gap in enumerate((34, 24, 14)):
    fr = canvas(64, 52); fr.alpha_composite(la, (32+gap//2-16, 9)); fr.alpha_composite(ti, (32-gap//2-16, 9))
    if f == 2: fr.alpha_composite(heart, (27, 0))
    k.paste(fr, (f*64, 0))
out(k, 'Animations/kiss.png')
e = rects(canvas(320, 180), [(0,0,320,180,'#3b2a6a'),(0,40,320,40,'#4a3278'),(0,80,320,100,'#5a3a86'),(0,63,320,117,'#2a2050')]
          + [(random.randrange(320),random.randrange(60),1,1,'#f2e3b3') for _ in range(40)])
e.alpha_composite(la, (151, 20)); e.alpha_composite(ti, (137, 20)); e.alpha_composite(heart, (155, 8)); out(e, 'Scenes/ending.png')

# ---- station, vendor, photobooth, photo strip ----
scene('Scenes/cais-do-sodre.png', 480,
 [(0,0,480,150,'#2a2f5a'),(0,90,480,12,'#3a4a7a'),(0,102,200,48,'#23406e')]
 + [(random.randrange(0,200),random.randrange(104,148),6,1,'#5a7ab0') for _ in range(20)]
 + [(220,60,220,90,'#8a6a5a'),(210,48,240,14,'#5a3a30')] + [(x,80,10,14,'#f7d774') for x in (232,252,272,386,406,426)]
 + [(0,150,480,30,'#5b5b70'),(0,166,480,2,'#3a3a48'),(0,172,480,2,'#3a3a48')])
obj('Objects/station-entrance.png', 56, 60, [(0,0,56,60,'#4a3a34'),(8,10,40,50,'#14141e'),(0,0,56,6,'#c0393b')])
obj('Objects/station-sign.png', 70, 16, [(0,0,70,16,'#2a4a8a'),(2,2,66,12,'#f2e3b3'),(6,6,58,4,'#2a4a8a')])
obj('Objects/vendor.png', 40, 44, [(0,16,40,28,'#7a4a3a'),(2,14,36,4,'#5a3328'),(4,0,32,14,'#c0393b'),(6,20,28,8,'#14141e'),
    (8,22,4,3,'#6a3a1c'),(16,22,4,3,'#6a3a1c'),(24,22,4,3,'#6a3a1c'),(4,40,8,4,'#14141e'),(28,40,8,4,'#14141e')])
pb = []
for f in range(2):                                   # frame 0 = light off, frame 1 = light on
    o = f * 40
    pb += [(o,0,40,70,'#2a2a4a'),(o+2,2,36,10,'#14141e'),(o+14,5,12,4,'#ffe28a' if f else '#6a5a3a'),(o+6,18,28,52,'#8a2a3a'),
           (o+16,18,2,52,'#6a1a2a'),(o+26,18,2,52,'#6a1a2a'),(o+6,66,28,4,'#14141e')]
obj('Objects/photobooth.png', 80, 70, pb)
# ---- photobooth: 4 independent photos + a strip frame whose 4 transparent windows are found automatically ----
bt, bl = ti.crop((7,0,25,32)), la.crop((7,0,25,32))
for i, (gap, bg) in enumerate(((22,'#8a2a3a'),(20,'#7a2a4a'),(18,'#2a4a8a'),(14,'#8a2a3a')), 1):
    fr = Image.new('RGBA', (40,32), bg); fr.alpha_composite(bl, (20+gap//2-9, 0)); fr.alpha_composite(bt, (20-gap//2-9, 0))
    if i == 4: fr.alpha_composite(heart, (16, 0))
    out(fr, f'Photobooth/photo-0{i}.png')
frame = rects(canvas(56,170), [(0,0,56,170,'#f2e3b3'),(0,0,56,2,'#1b1b33'),(0,168,56,2,'#1b1b33'),(26,152,4,4,'#e0566b')])
for i in range(4):
    for y in range(8+36*i, 40+36*i):
        for x in range(8, 48): frame.putpixel((x, y), (0, 0, 0, 0))
out(frame, 'Photobooth/photo-strip-frame.png')

# ---- hat and bag (neutral placeholders) ----
obj('Objects/hat.png', 20, 10, [(0,6,20,4,'#8a8a96'),(4,0,12,8,'#9a9aa8')])
obj('Objects/bag.png', 16, 20, [(1,4,14,16,'#b8b0a0'),(0,4,16,2,'#8a8478'),(4,0,2,5,'#8a8478'),(10,0,2,5,'#8a8478'),(4,0,8,1,'#8a8478')])

# ---- audio: silent placeholder MP3s (also never overwritten) so nothing 404s; replace them with your own tracks ----
SILENT = (b'\xff\xfb\x90\xc0' + b'\x00' * 413) * 40
def silent(p):
    if os.path.exists(A + p): return
    os.makedirs(os.path.dirname(A + p), exist_ok=True)
    with open(A + p, 'xb') as f: f.write(SILENT)
for n in ('street', 'cafe', 'church', 'bar', 'christmas', 'romantic'):
    silent(f'Audio/{n}-music.mp3'); silent(f'Audio/{n}-ambient.mp3')
silent('Audio/camera-flash.mp3'); silent('Audio/photobooth-start.mp3')
