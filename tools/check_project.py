"""Checks the game after you replace art, audio or text. It only reads files: it never changes anything.

Run it from the game folder:   python3 tools/check_project.py
It needs nothing but Python 3 (no Pillow).

It warns about:
  - missing files, and file names that differ only in upper/lower case (GitHub Pages is case-sensitive)
  - PNGs in Assets/ that the game does not use (often a wrong file name)
  - character sheets that do not split into the 4x4 grid, and empty frames the game uses
  - strips of frames (kiss, Christmas tree, photobooth) that do not split evenly
  - a photo-strip frame without exactly four transparent cut-outs, and photos larger than their cut-out
  - backgrounds that are not 180 pixels high, ending art with more than one #FF00FF marker pixel
  - story.json mistakes: broken JSON (with the line number), keys that match nothing, objects without text,
    lines like "Name: ..." that will show as narration because only Tiago: and Lara: speak
  - audio files that are not MP3s, and audio still on the silent placeholder
"""
import difflib, json, os, re, struct, sys, zlib

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
problems, warnings, notes = [], [], []
def problem(msg): problems.append(msg)
def warn(msg): warnings.append(msg)
def note(msg): notes.append(msg)


# ---------- config.js (a JavaScript object) -> Python ----------
def js_object_to_json(src):
    """Turns the CONFIG object literal into JSON: strips comments, quotes keys, converts 'strings', drops trailing commas."""
    start = src.index('{', src.index('CONFIG'))
    out, i, n, depth = [], start, len(src), 0
    while i < n:
        c = src[i]
        if c in '\'"`':
            j, buf = i + 1, []
            while src[j] != c:
                if src[j] == '\\':
                    buf.append(src[j:j + 2]); j += 2; continue
                buf.append(src[j]); j += 1
            s = ''.join(buf).replace("\\'", "'")
            out.append(json.dumps(json.loads('"' + s.replace('"', '\\"') + '"')))
            i = j + 1; continue
        if src.startswith('//', i):
            i = src.index('\n', i); continue
        if src.startswith('/*', i):
            i = src.index('*/', i) + 2; continue
        m = re.match(r'[A-Za-z_$][\w$]*', src[i:])
        if m:
            word = m.group(0); k = i + len(word)
            while k < n and src[k] in ' \t\r\n': k += 1
            out.append(json.dumps(word) if k < n and src[k] == ':' else word)
            i += len(word); continue
        if c == '{' or c == '[': depth += 1
        if c == '}' or c == ']':
            depth -= 1
            while out and out[-1].strip() == '': out.pop()
            if out and out[-1] == ',': out.pop()
            out.append(c); i += 1
            if depth == 0: break
            continue
        out.append(c); i += 1
    return json.loads(''.join(out))


# ---------- PNG reader (standard library only) ----------
class Png:
    def __init__(self, path):
        with open(path, 'rb') as f: data = f.read()
        if data[:8] != b'\x89PNG\r\n\x1a\n': raise ValueError('not a PNG file (maybe another format renamed to .png)')
        pos, idat, self.palette, self.trns = 8, [], None, None
        while pos < len(data):
            ln, typ = struct.unpack('>I4s', data[pos:pos + 8]); body = data[pos + 8:pos + 8 + ln]; pos += 12 + ln
            if typ == b'IHDR': self.w, self.h, self.depth, self.ctype, _, _, self.interlace = struct.unpack('>IIBBBBB', body)
            elif typ == b'PLTE': self.palette = body
            elif typ == b'tRNS': self.trns = body
            elif typ == b'IDAT': idat.append(body)
            elif typ == b'IEND': break
        self._idat = b''.join(idat); self._alpha = None

    def alpha(self):
        """Alpha of every pixel, as rows of 0..255 (decoded on first use)."""
        if self._alpha is not None: return self._alpha
        if self.interlace: raise ValueError('interlaced PNG: please export without interlacing')
        ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[self.ctype]
        bits = self.depth * ch; bpp = max(1, bits // 8); stride = (self.w * bits + 7) // 8
        raw = zlib.decompress(self._idat); prev = bytearray(stride); rows = []; p = 0
        for _ in range(self.h):
            ft = raw[p]; line = bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
                if ft == 1: line[x] = (line[x] + a) & 255
                elif ft == 2: line[x] = (line[x] + b) & 255
                elif ft == 3: line[x] = (line[x] + (a + b) // 2) & 255
                elif ft == 4:
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            rows.append(line); prev = line
        out = []
        for line in rows:
            if self.ctype == 6: out.append(line[3::4] if self.depth == 8 else line[6::8])
            elif self.ctype == 4: out.append(line[1::2] if self.depth == 8 else line[2::4])
            elif self.ctype == 3:
                idx = line if self.depth == 8 else [(line[i * self.depth // 8] >> (8 - self.depth - (i * self.depth) % 8)) & ((1 << self.depth) - 1) for i in range(self.w)]
                t = self.trns or b''
                out.append(bytearray(t[v] if v < len(t) else 255 for v in idx[:self.w]))
            else: out.append(bytearray([255]) * self.w)        # grey / RGB without alpha: fully opaque
        self._alpha = out
        return out


def find_magenta(path):
    """Counts opaque #FF00FF pixels (8-bit RGB / RGBA / palette PNGs)."""
    img = Png(path); img.alpha()
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[img.ctype]
    if img.depth != 8 or img.ctype in (0, 4): return 0
    raw = zlib.decompress(img._idat); stride = img.w * ch; prev = bytearray(stride); p = 0; count = 0; bpp = ch
    for y in range(img.h):
        ft = raw[p]; line = bytearray(raw[p + 1:p + 1 + stride]); p += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if ft == 1: line[x] = (line[x] + a) & 255
            elif ft == 2: line[x] = (line[x] + b) & 255
            elif ft == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif ft == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        for x in range(img.w):
            if img.ctype == 3:
                v = line[x]; r, g, bl = img.palette[v * 3:v * 3 + 3]; al = img._alpha[y][x]
            else:
                r, g, bl = line[x * ch:x * ch + 3]; al = line[x * ch + 3] if ch == 4 else 255
            if (r, g, bl, al) == (255, 0, 255, 255): count += 1
    return count


def cutouts(img):
    """Same rule as the game: fully transparent areas (alpha <= 8) not touching the edge, at least 16 pixels."""
    al = img.alpha(); w, h = img.w, img.h; seen = bytearray(w * h); out = []
    for s in range(w * h):
        if seen[s] or al[s // w][s % w] > 8: continue
        x0, y0, x1, y1, edge, st = w, h, 0, 0, False, [s]; seen[s] = 1
        while st:
            q = st.pop(); px, py = q % w, q // w
            x0, x1, y0, y1 = min(x0, px), max(x1, px), min(y0, py), max(y1, py)
            if px in (0, w - 1) or py in (0, h - 1): edge = True
            for r in ((q - 1) if px > 0 else -1, (q + 1) if px < w - 1 else -1, (q - w) if py > 0 else -1, (q + w) if py < h - 1 else -1):
                if r >= 0 and not seen[r] and al[r // w][r % w] <= 8: seen[r] = 1; st.append(r)
        if not edge and (x1 - x0 + 1) * (y1 - y0 + 1) >= 16: out.append((x0, y0, x1 - x0 + 1, y1 - y0 + 1))
    return sorted(out, key=lambda r: (r[1], r[0]))


def empty(img, x, y, w, h):
    al = img.alpha()
    return all(al[yy][xx] <= 8 for yy in range(y, y + h) for xx in range(x, x + w))


# ---------- file checks ----------
def exact_exists(rel):
    """True if the file exists with exactly this upper/lower case. Returns (exists, close_match)."""
    parts, cur = rel.split('/'), ROOT
    for part in parts:
        try: names = os.listdir(cur)
        except OSError: return False, None
        if part not in names:
            lower = [n for n in names if n.lower() == part.lower()]
            return False, (os.path.join(os.path.relpath(cur, ROOT), lower[0]).replace('\\', '/').lstrip('./') if lower else None)
        cur = os.path.join(cur, part)
    return True, None


checked_png = {}
def png(rel, what):
    """Opens a PNG the game uses; reports missing / wrong case / unreadable. Returns Png or None."""
    if rel in checked_png: return checked_png[rel]
    ok, case = exact_exists(rel); img = None
    if not ok:
        if case: problem(f'{rel}: not found, but "{case}" exists. Rename it to exactly "{os.path.basename(rel)}" (upper/lower case matters online).')
        else: problem(f'{rel}: missing ({what}).')
    else:
        try: img = Png(os.path.join(ROOT, rel))
        except Exception as e: problem(f'{rel}: cannot be read: {e}.')
    checked_png[rel] = img
    return img


def main():
    try:
        with open(os.path.join(ROOT, 'config.js'), encoding='utf-8') as f: C = js_object_to_json(f.read())
    except Exception as e:
        print('Could not read config.js (' + str(e) + '). This file belongs to the builder: ask for help.'); return 2

    # characters
    cols, rows = C['sheet']['cols'], C['sheet']['rows']
    for key, ch in C['characters'].items():
        img = png(ch['src'], f'{ch["name"]}\'s spritesheet')
        if not img: continue
        if img.w % cols or img.h % rows:
            problem(f'{ch["src"]}: {img.w}x{img.h} does not split into a {cols}x{rows} grid (width must divide by {cols}, height by {rows}). Frames will be cut in the wrong place.')
            continue
        fw, fh = img.w // cols, img.h // rows
        try:
            for name, a in C['animations'].items():
                for f in range(a['frames']):
                    if empty(img, f * fw, a['row'] * fh, fw, fh): warn(f'{ch["src"]}: frame {f + 1} of row {a["row"] + 1} ({name}) is empty, the character will blink out.')
            al = img.alpha(); low = []
            for f in range(C['animations']['idle']['frames']):
                bottom = max((y for y in range(fh) if any(al[y][x] > 8 for x in range(f * fw, f * fw + fw))), default=None)
                if bottom is not None: low.append(fh - 1 - bottom)
            if low and min(low) > 2: warn(f'{ch["src"]}: the feet are {min(low)} px above the bottom of the idle frame, so {ch["name"]} will float above the ground.')
        except ValueError as e: warn(f'{ch["src"]}: {e}')
        note(f'{ch["src"]}: {img.w}x{img.h}, frames {fw}x{fh}.')

    # kiss
    K = C['kiss']; img = png(K['src'], 'kiss animation')
    if img and img.w % K['frames']: problem(f'{K["src"]}: width {img.w} does not divide into {K["frames"]} frames side by side.')

    # UI
    for key, rel in C['ui'].items():
        img = png(rel, 'interface art')
        border = {'box': 8, 'bubble': 8, 'button': 4}.get(key)
        if img and border and (img.w < 2 * border + 1 or img.h < 2 * border + 1):
            problem(f'{rel}: {img.w}x{img.h} is too small for a {border}px 9-slice border (needs at least {2 * border + 1}x{2 * border + 1}).')

    # scenes and objects
    used_story = {}
    for sid, s in C['scenes'].items():
        bg = png(s['background'], f'background of {sid}')
        if bg:
            if bg.h != C['height']: warn(f'{s["background"]}: height {bg.h}, the game expects {C["height"]}. The picture will not line up with the ground (y=150).')
            if bg.w < C['width']: problem(f'{s["background"]}: width {bg.w} is narrower than one screen ({C["width"]}).')
        for o in s['objects']:
            img = png(o['src'], f'object "{o["id"]}" in {sid}')
            n = o.get('frames', 1)
            if img and n > 1 and img.w % n: problem(f'{o["src"]}: width {img.w} does not divide into {n} frames side by side.')
        for h in s['hotspots']:
            for who, rel in (h.get('hold') or {}).items(): png(rel, f'what {who} carries after "{h["id"]}" in {sid}')
        for i, pp in enumerate(s.get('people', [])):          # other people: 4x4 sheets like Tiago's
            img = png(pp['src'], f'person {pp.get("id", i + 1)} in {sid}')
            if img and (img.w % C['sheet']['cols'] or img.h % C['sheet']['rows']): problem(f'{pp["src"]}: {img.w}x{img.h} does not divide into a {C["sheet"]["cols"]}x{C["sheet"]["rows"]} grid.')
        if s.get('delivery', {}).get('hold'): png(s['delivery']['hold'], f'what is brought to the table in {sid}')
        used_story[sid] = {h['id'] for h in s['hotspots']}
    used_story.get('kissBar', set()).add('hat')

    # carry + ending
    for rel in C['carry'].values(): png(rel, 'hat / bag')
    end = png(C['ending']['art'], 'ending art')
    if end:
        if (end.w, end.h) != (C['width'], C['height']): warn(f'{C["ending"]["art"]}: {end.w}x{end.h}; it is stretched to {C["width"]}x{C["height"]}, so draw it at that size (or a whole multiple).')
        try:
            m = find_magenta(os.path.join(ROOT, C['ending']['art']))
            if m > 1: problem(f'{C["ending"]["art"]}: {m} pixels are exactly #FF00FF. Use ONE marker pixel for the bag; the game only uses the first.')
            if m <= 1: note(f'{C["ending"]["art"]}: ' + ('bag marker pixel found.' if m == 1 else 'no #FF00FF marker, the bag uses the default spot (148, 42).'))
        except Exception: pass

    # photobooth
    P = C['photobooth']; frame = png(P['dir'] + P['frame'], 'photo strip frame')
    photos = [png(P['dir'] + f, 'photobooth photo') for f in P['photos']]
    if frame:
        try:
            win = cutouts(frame)
            if len(win) != len(P['photos']):
                problem(f'{P["dir"] + P["frame"]}: found {len(win)} transparent cut-outs, needs exactly {len(P["photos"])}. Without them the photos are stacked behind the frame. Cut-outs must be fully transparent and must not touch the image edge.')
            else:
                for i, (r, p) in enumerate(zip(win, photos)):
                    if p and (p.w > r[2] or p.h > r[3]): warn(f'{P["dir"] + P["photos"][i]}: {p.w}x{p.h} is bigger than its cut-out ({r[2]}x{r[3]}), the frame will hide its edges.')
                note(f'{P["dir"] + P["frame"]}: {len(win)} cut-outs: ' + ', '.join(f'{r[2]}x{r[3]} at ({r[0]},{r[1]})' for r in win) + '.')
        except ValueError as e: warn(f'{P["dir"] + P["frame"]}: {e}')

    # unused PNGs in Assets (often a misspelt name)
    used = {k for k in checked_png}
    for dp, _, files in os.walk(os.path.join(ROOT, 'Assets')):
        for fn in files:
            rel = os.path.relpath(os.path.join(dp, fn), ROOT).replace('\\', '/')
            if fn.lower().endswith('.png') and rel not in used:
                close = difflib.get_close_matches(rel, list(used), 1, 0.75)
                warn(f'{rel}: the game does not use this file.' + (f' Did you mean "{close[0]}"?' if close else ''))
            if fn.startswith('.') or fn.lower().endswith(('.psd', '.aseprite', '.ase', '.kra', '.xcf')):
                note(f'{rel}: working file inside Assets/; it is harmless but will be uploaded too.')

    # audio
    A = C['audio']; files = set(A['sfx'].values())
    for s in C['scenes'].values():
        files.update(v for v in s.get('audio', {}).values() if v)
        for h in s['hotspots']: files.update(v for v in h.get('audio', {}).values() if v)
    placeholders = 0
    for fn in sorted(files):
        rel = A['dir'] + fn; ok, case = exact_exists(rel)
        if not ok:
            warn(f'{rel}: missing' + (f', but "{case}" exists: rename it exactly.' if case else ' (that sound is simply skipped).')); continue
        with open(os.path.join(ROOT, rel), 'rb') as f: head = f.read(4)
        if not (head[:3] == b'ID3' or (head[0] == 0xFF and head[1] & 0xE0 == 0xE0)):
            problem(f'{rel}: this is not an MP3 file (it may be a WAV/M4A renamed). Export it as MP3.')
        if fn not in A['sfx'].values() and os.path.getsize(os.path.join(ROOT, rel)) < 40000: placeholders += 1
    if placeholders: note(f'{placeholders} music/ambience files are under 40 KB, so they are probably still the silent 1-second placeholders.')
    for dp, _, fs in os.walk(os.path.join(ROOT, A['dir'])):
        for fn in fs:
            if fn not in files and not fn.startswith('.'):
                close = difflib.get_close_matches(fn, list(files), 1, 0.75)
                warn(f'{A["dir"] + fn}: the game does not use this file.' + (f' Did you mean "{close[0]}"?' if close else ''))

    # story.json
    try:
        with open(os.path.join(ROOT, 'story.json'), encoding='utf-8') as f: text = f.read()
        S = json.loads(text)
    except json.JSONDecodeError as e:
        problem(f'story.json: broken at line {e.lineno}, column {e.colno}: {e.msg}. Usually a missing comma or quote just before that spot.')
        S = None
    except Exception as e:
        problem(f'story.json: cannot be read: {e}'); S = None
    if S is not None:
        speakers = {c['name'] for c in C['characters'].values()}
        npc = set(C.get('npcSpeakers') or [])                                    # v7.0: named people shown in the dialogue box (Vendedor, Bartender)
        def lines_of(where, arr):
            if arr is None: return
            if not isinstance(arr, list): problem(f'story.json {where}: should be a list in [ ] of lines in quotes.'); return
            for i, l in enumerate(arr):
                if not isinstance(l, str): problem(f'story.json {where}: line {i + 1} is not text in quotes.'); continue
                m = re.match(r'^([^\s:]+):', l)
                if m and m.group(1) not in speakers and m.group(1) not in npc and not re.match(r'^\d', m.group(1)):
                    note(f'story.json {where}: "{m.group(1)}:" is shown as narration (only {" and ".join(sorted(speakers))} speak in a bubble).')
                if not l.strip(): warn(f'story.json {where}: line {i + 1} is empty.')
        for k in ('title', 'subtitle', 'start', 'paused', 'resume', 'soundOn', 'soundOff', 'restart', 'again', 'rotate'):
            if k not in S.get('ui', {}): warn(f'story.json ui: "{k}" is missing (that button or label will be blank).')
        chapters = {s['chapter'] for s in C['scenes'].values()}
        for c in chapters:
            if c not in S.get('chapters', {}): warn(f'story.json chapters: "{c}" is missing.')
        for c in S.get('chapters', {}):
            if c not in chapters: warn(f'story.json chapters: "{c}" matches no chapter.')
        for k in ('tiago', 'lara'): lines_of(f'characters.{k}', S.get('characters', {}).get(k))
        for sid, sc in S.get('scenes', {}).items():
            if sid not in C['scenes']:
                close = difflib.get_close_matches(sid, list(C['scenes']), 1, 0.6)
                warn(f'story.json scenes: "{sid}" matches no scene' + (f' (did you mean "{close[0]}"?)' if close else '') + '.'); continue
            lines_of(f'{sid}.intro', sc.get('intro'))
            for iid, it in sc.get('interactions', {}).items():
                if iid not in used_story[sid]:
                    close = difflib.get_close_matches(iid, list(used_story[sid]), 1, 0.6)
                    warn(f'story.json {sid}.interactions: "{iid}" matches nothing in that scene' + (f' (did you mean "{close[0]}"?)' if close else '') + '.')
                    continue
                for part in ('lines', 'afterLines'): lines_of(f'{sid}.{iid}.{part}', it.get(part))
                for key in it:
                    if key not in ('label', 'lines', 'afterLines', 'caption'): warn(f'story.json {sid}.{iid}: "{key}" is not used (expected label, lines, afterLines or caption).')
            for key in sc:
                if key not in ('intro', 'interactions', 'continue'): warn(f'story.json {sid}: "{key}" is not used (expected intro, interactions or continue).')
        for sid, ids in used_story.items():
            for iid in ids:
                if not S.get('scenes', {}).get(sid, {}).get('interactions', {}).get(iid, {}).get('lines'):
                    warn(f'story.json {sid}.interactions.{iid}: no "lines", so clicking it shows no text.')
        if not S.get('ending', {}).get('message'): warn('story.json ending: "message" is empty.')

    # report
    print('Our Little Story: project check\n')
    for title, items in (('PROBLEMS (fix these)', problems), ('WARNINGS (check these)', warnings), ('Info', notes)):
        if items:
            print(title); [print('  - ' + m) for m in items]; print()
    if not problems and not warnings: print('All good: every file is in place and story.json matches the game.')
    else: print(f'{len(problems)} problem(s), {len(warnings)} warning(s).')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
