#!/usr/bin/env python3
"""Generates the original music, ambience and sound effects of Our Little Story.

Everything is synthesized from scratch in this file: no samples, no recordings and no
existing melodies. Chords, rhythms and melodies are written here or picked by a seeded
random generator, so every run gives the same result.

    python3 tools/music/make_music.py            # writes into tools/music/output/
    python3 tools/music/make_music.py OUTDIR     # writes into OUTDIR
    python3 tools/music/make_music.py OUTDIR street-music.mp3 camera-flash.mp3   # only these

It NEVER overwrites a file: a file that already exists in the output folder is skipped.
It never writes into Assets/Audio/ unless you name that folder yourself, and even then it
leaves every existing file alone. To use a new file in the game, copy it over the one with
the same name in Assets/Audio/.

Needs Python 3.9+, numpy (pip install numpy) and ffmpeg (with libmp3lame) on the PATH.

Loops: every music and ambience track is rendered on a circular timeline (notes, echoes
and reverb tails that run past the end continue at the start), so the end joins the start
without a click or a gap in the sound itself.
"""
import math, os, subprocess, sys, tempfile, wave
import numpy as np

SR = 44100
TAU = 2 * math.pi
MUSIC_LUFS, AMBIENT_LUFS, PEAK = -18.0, -23.0, 0.89     # loudness targets; the engine then scales music 50%, ambience 30%
BITRATE = {'music': '96k', 'ambient': '96k', 'sfx': '128k'}

# ---------------------------------------------------------------- helpers
def t_axis(n): return np.arange(n) / SR
def midi_hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def env_adsr(n, a=0.005, d=0.0, s=1.0, r=0.05):
    e = np.ones(n); na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na) if n > na else np.linspace(0, 1, n)[:n]
    if d > 0:
        nd = int(d * SR); seg = e[na:na + nd]; e[na:na + nd] = 1 - (1 - s) * np.linspace(0, 1, len(seg)); e[na + nd:] = s
    if n > nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e

def spec_filter(x, fn):
    """Filters x (1-D) through the magnitude curve fn(freqs) in the frequency domain (circular)."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * fn(f), len(x))
def lp(fc, order=2): return lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order))
def hp(fc, order=2): return lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order))
def bp(lo, hi, order=2): return lambda f: lp(hi, order)(f) * hp(lo, order)(f)
def peak(fc, q):            # resonant bump (for formants)
    return lambda f: 1 / (1 + ((f - fc) / (fc / q)) ** 2)

class Loop:
    """A stereo circular buffer: whatever runs past the end wraps round to the start."""
    def __init__(self, seconds):
        self.n = int(round(seconds * SR)); self.buf = np.zeros((2, self.n))
    def add(self, sig, t, pan=0.0, gain=1.0):
        start = int(round(t * SR)) % self.n
        k = min(len(sig), int(0.005 * SR))
        if k > 1: sig = sig.copy(); sig[-k:] *= np.linspace(1, 0, k)          # every sound ends at zero: no clicks
        l, r = math.cos((pan + 1) * math.pi / 4) * gain, math.sin((pan + 1) * math.pi / 4) * gain
        pos = 0
        while pos < len(sig):
            i = (start + pos) % self.n; k = min(len(sig) - pos, self.n - i)
            self.buf[0, i:i + k] += sig[pos:pos + k] * l; self.buf[1, i:i + k] += sig[pos:pos + k] * r
            pos += k
    def add_stereo(self, st, gain=1.0):
        self.buf += st * gain

def reverb(st, rt60=1.8, wet=0.25, damp=5000, predelay=0.012, seed=1):
    """Circular convolution with a synthetic decaying-noise room: tails wrap round the loop."""
    n = st.shape[1]; rng = np.random.default_rng(seed); out = st.copy()
    ln = min(n, int(rt60 * 1.3 * SR)); tt = t_axis(ln)
    for ch in range(2):
        ir = rng.standard_normal(ln) * np.exp(-6.91 * tt / rt60)
        ir = spec_filter(ir, lp(damp, 1)); ir[: int(predelay * SR)] = 0
        ir /= np.sqrt(np.sum(ir ** 2)) + 1e-12
        full = np.zeros(n); full[:ln] = ir
        out[ch] = st[ch] * (1 - wet) + np.fft.irfft(np.fft.rfft(st[ch]) * np.fft.rfft(full), n) * wet * 1.4
    return out

def tv_filter(x, centers, q, seg=4096):
    """Time-varying resonant filter, circular overlap-add. centers: one centre frequency per hop."""
    n = len(x); hop = seg // 2; win = np.hanning(seg + 1)[:-1]; out = np.zeros(n)
    f = np.fft.rfftfreq(seg, 1 / SR); steps = n // hop
    for k in range(steps):
        idx = (np.arange(seg) + k * hop) % n
        c = centers[k % len(centers)]
        out[idx] += np.fft.irfft(np.fft.rfft(x[idx] * win) * peak(c, q)(f), seg)
    return out

# ---------------------------------------------------------------- instruments (return mono arrays)
def pluck(freq, dur, bright=0.5, decay=0.996, rng=None):
    """Nylon-string-like Karplus-Strong pluck."""
    rng = rng or np.random.default_rng(int(freq * 7)); n = int((dur + 0.3) * SR)
    p = max(2, int(round(SR / freq - 0.5)))
    y = np.zeros(n + p + 2); burst = rng.uniform(-1, 1, p)
    for _ in range(int(3 * (1 - bright)) + 1): burst = 0.5 * (burst + np.roll(burst, 1))
    y[:p] = burst
    k = p
    while k < n + p:
        e = min(k + p, n + p)
        y[k:e] = decay * 0.5 * (y[k - p:e - p] + y[k - p - 1:e - p - 1]) if k > p else decay * 0.5 * (y[k - p:e - p] + np.concatenate(([0], y[k - p:e - p - 1])))
        k = e
    y = y[:n]; y *= env_adsr(n, 0.002, r=0.25)
    return y / (np.max(np.abs(y)) + 1e-9)

def epiano(freq, dur, vel=0.8):
    n = int((dur + 0.6) * SR); t = t_axis(n)
    idx = (0.6 + 1.6 * vel) * np.exp(-t * 3.5)
    y = np.sin(TAU * freq * t + idx * np.sin(TAU * freq * t))
    y += 0.12 * np.sin(TAU * freq * 7.0 * t) * np.exp(-t * 18)           # small tine
    e = np.exp(-t * 0.9) * env_adsr(n, 0.003, r=0.0)
    rel = int(dur * SR); e[rel:] *= np.exp(-np.arange(n - rel) / (0.12 * SR))
    return y * e * vel

def piano(freq, dur, vel=0.8):
    n = int((dur + 1.2) * SR); t = t_axis(n); y = np.zeros(n); B = 0.0004
    for h in range(1, 9):
        fh = freq * h * math.sqrt(1 + B * h * h)
        if fh > 9000: break
        amp = (0.9 ** h) / h ** (0.9 - 0.3 * vel)
        y += amp * np.sin(TAU * fh * t + h) * np.exp(-t * (0.5 + 0.45 * h) * (1 + freq / 1500))
    y += 0.03 * np.random.default_rng(int(freq)).standard_normal(n) * np.exp(-t * 120)   # hammer
    e = env_adsr(n, 0.002, r=0.0); rel = int(dur * SR); e[rel:] *= np.exp(-np.arange(n - rel) / (0.18 * SR))
    return y * e * vel

def pad(freqs, dur, attack=0.9, release=1.4, bright=2500, voices=3):
    n = int((dur + release) * SR); t = t_axis(n); y = np.zeros(n)
    for f0 in freqs:
        for v in range(voices):
            f = f0 * 2 ** ((v - (voices - 1) / 2) * 7 / 1200)
            ph = (v * 1.7 + f0) % TAU
            for h in range(1, 40):
                if f * h > bright * 1.6: break
                y += (1 / h ** 1.6) / (1 + (f * h / bright) ** 2) * np.sin(TAU * f * h * t + ph * h)
    e = env_adsr(n, attack, r=0.0); rel = int(dur * SR); e[rel:] *= np.linspace(1, 0, n - rel) ** 2
    return y * e / (len(freqs) * voices)

def soft_lead(freq, dur, vel=0.7, kind='flute', vib=5.0):
    """Breathy lead: 'flute' (mostly sine), 'reed' (accordion-ish, two detuned reeds), 'clar' (odd harmonics)."""
    n = int((dur + 0.25) * SR); t = t_axis(n)
    vibr = 1 + 0.004 * np.sin(TAU * vib * t) * np.clip((t - 0.25) / 0.4, 0, 1)
    ph = TAU * np.cumsum(freq * vibr) / SR
    if kind == 'flute':
        y = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
        y += 0.05 * spec_filter(np.random.default_rng(int(freq)).standard_normal(n), bp(freq, freq * 4)) * 4
    elif kind == 'reed':
        y = np.zeros(n)
        for det in (-4, 4):
            p2 = ph * 2 ** (det / 1200)
            for h in range(1, 12):
                if freq * h > 6000: break
                y += np.sin(h * p2) / h ** 1.25 * (1 if h % 2 else 0.7)
        y *= 0.5
    else:
        y = sum(np.sin(h * ph) / h ** 1.1 for h in (1, 3, 5, 7, 9) if freq * h < 6000)
    e = env_adsr(n, 0.07, r=0.0); rel = int(dur * SR); e[rel:] *= np.exp(-np.arange(n - rel) / (0.06 * SR))
    return y * e * vel

def bell(freq, dur, vel=0.6, kind='celesta'):
    n = int((dur + 2.0) * SR); t = t_axis(n); y = np.zeros(n)
    parts = [(1, 1, 1.2), (2.0, 0.25, 3), (3.0, 0.08, 5), (4.07, 0.06, 7)] if kind == 'celesta' else \
            [(1, 1, 0.9), (2.76, 0.45, 2.2), (5.40, 0.22, 4.5), (8.93, 0.1, 8)]
    for ratio, amp, dec in parts:
        if freq * ratio < 14000: y += amp * np.sin(TAU * freq * ratio * t) * np.exp(-t * dec)
    return y * env_adsr(n, 0.001, r=0.05) * vel

def bass(freq, dur, vel=0.8, pluck_decay=2.2):
    n = int((dur + 0.25) * SR); t = t_axis(n)
    y = np.sin(TAU * freq * t) + 0.35 * np.sin(TAU * 2 * freq * t) * np.exp(-t * 4) + 0.12 * np.sin(TAU * 3 * freq * t) * np.exp(-t * 7)
    e = np.exp(-t * pluck_decay) * env_adsr(n, 0.006, r=0.0); rel = int(dur * SR); e[rel:] *= np.exp(-np.arange(n - rel) / (0.04 * SR))
    return y * e * vel

_noise_rng = np.random.default_rng(99)
def shaker(vel=0.5, length=0.09):
    n = int(length * SR); t = t_axis(n)
    y = spec_filter(_noise_rng.standard_normal(n), bp(5000, 11000))
    return y * np.minimum(t / 0.012, 1) * np.exp(-t * 45) * vel * 0.5
def brush(vel=0.5, length=0.25):
    n = int(length * SR); t = t_axis(n)
    y = spec_filter(_noise_rng.standard_normal(n), bp(1800, 7000, 1))
    return y * np.minimum(t / 0.03, 1) * np.exp(-t * 14) * vel * 0.45
def rim(vel=0.5):
    n = int(0.08 * SR); t = t_axis(n)
    y = np.sin(TAU * 1750 * t) * np.exp(-t * 90) + 0.6 * spec_filter(_noise_rng.standard_normal(n), bp(2000, 6000)) * np.exp(-t * 160)
    return y * vel * 0.5
def kick(vel=0.5):
    n = int(0.35 * SR); t = t_axis(n); f = 48 + 60 * np.exp(-t * 35)
    return np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t * 9) * vel
def jingle(vel=0.4, rng=None):
    rng = rng or _noise_rng; n = int(0.35 * SR); y = np.zeros(n); t = t_axis(n)
    for _ in range(6):
        off = int(rng.uniform(0, 0.025) * SR); f = rng.uniform(3200, 7500)
        seg = t[: n - off]
        y[off:] += (np.sin(TAU * f * seg) + 0.4 * np.sin(TAU * f * 1.48 * seg)) * np.exp(-seg * rng.uniform(14, 25))
    return y * vel * 0.12

# ---------------------------------------------------------------- harmony
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
QUAL = {'': [0, 4, 7], 'm': [0, 3, 7], 'maj7': [0, 4, 7, 11], 'm7': [0, 3, 7, 10], '7': [0, 4, 7, 10],
        'sus4': [0, 5, 7], '7sus4': [0, 5, 7, 10], 'add9': [0, 4, 7, 14], 'maj9': [0, 4, 11, 14], 'm9': [0, 3, 10, 14],
        '9': [0, 4, 10, 14], 'm6': [0, 3, 7, 9], '6': [0, 4, 7, 9], 'm7b5': [0, 3, 6, 10], '7b9': [0, 4, 10, 13], 'dim7': [0, 3, 6, 9]}
def chord(sym):
    root = sym[:2] if len(sym) > 1 and sym[1] in '#b' else sym[:1]
    return NOTE[root], QUAL[sym[len(root):]]
def voicing(sym, center=62):
    r, iv = chord(sym); notes = []
    for i in iv:
        pc = (r + i) % 12; m = center - 6 + ((pc - (center - 6)) % 12); notes.append(m)
    return sorted(notes)
def bass_note(sym, lo=38):
    r, _ = chord(sym); return lo + ((r - lo) % 12)
def chord_pcs(sym):
    r, iv = chord(sym); return {(r + i) % 12 for i in iv}

def scale_of(key, minor=False):
    r = NOTE[key]; steps = [0, 2, 3, 5, 7, 8, 10] if minor else [0, 2, 4, 5, 7, 9, 11]
    return {(r + s) % 12 for s in steps}

def make_melody(prog, beats, scale, rng, lo, hi, rhythms, phrase=4):
    """Original melody: 4-bar phrases; bar rhythms repeat inside a phrase (call and answer);
    strong beats land on chord tones, other notes move by step through the scale."""
    allowed = [m for m in range(lo, hi + 1) if m % 12 in scale]
    notes = []; prev = allowed[len(allowed) // 2]; direction = 1
    for p0 in range(0, len(prog), phrase):
        a, b = rng.integers(len(rhythms)), rng.integers(len(rhythms))
        pattern = [rhythms[a], rhythms[b], rhythms[a], 'end']
        for k in range(phrase):
            bar = p0 + k
            if bar >= len(prog): break
            sym = prog[bar]; pcs = chord_pcs(sym)
            rh = pattern[k]
            if rh == 'end': rh = [(0, beats * 0.75)] if rng.random() < 0.6 else [(0, beats / 2), (beats / 2, beats / 2)]
            for (st, du) in rh:
                strong = st == 0 or (beats == 4 and st == 2)
                if rng.random() < 0.3: direction = -direction
                if strong:
                    cands = [m for m in allowed if m % 12 in pcs and abs(m - prev) <= 7] or [m for m in allowed if m % 12 in pcs]
                    cands.sort(key=lambda m: (abs(m - prev) + (0 if (m - prev) * direction >= 0 else 2) + rng.random() * 3))
                    m = cands[0] if cands[0] != prev or len(cands) == 1 else cands[1]
                else:
                    i = allowed.index(min(allowed, key=lambda x: abs(x - prev)))
                    step = direction * (1 if rng.random() < 0.75 else 2)
                    i = min(max(i + step, 0), len(allowed) - 1)
                    if i in (0, len(allowed) - 1): direction = -direction
                    m = allowed[i]
                notes.append((bar * beats + st, du, m, 0.55 + 0.3 * rng.random()))
                prev = m
    return notes

def humanize(t, rng, amt=0.008): return t + rng.uniform(-amt, amt)

# ---------------------------------------------------------------- music pieces
def piece(bpm, beats, prog, seed):
    rng = np.random.default_rng(seed); spb = 60 / bpm
    L = Loop(len(prog) * beats * spb); return L, rng, spb

def street_music():
    # Lisbon street: nylon-guitar arpeggios, soft bass, an accordion-like reed melody on the second pass. A minor, 88 bpm.
    prog = ['Am', 'Fmaj7', 'C', 'G', 'Am', 'Dm7', 'E7sus4', 'E7', 'F', 'C', 'Dm', 'Am', 'Fmaj7', 'G', 'E7sus4', 'E7'] * 2
    L, rng, spb = piece(88, 4, prog, 11)
    gtr, mel = Loop(L.n / SR), Loop(L.n / SR)
    arp = [0, 2, 1, 3, 2, 1, 3, 2]
    for bar, sym in enumerate(prog):
        v = voicing(sym, 60); b = bass_note(sym, 40); t0 = bar * 4 * spb
        for i, k in enumerate(arp):
            m = v[k % len(v)] + (12 if k == 3 and len(v) == 3 else 0)
            gtr.add(pluck(midi_hz(m), 1.2, 0.45, rng=rng) * (0.42 if i % 2 else 0.5), humanize(t0 + i * spb / 2, rng), pan=0.25 - 0.1 * (i % 2))
        gtr.add(pluck(midi_hz(b), 1.8, 0.3, 0.997, rng=rng) * 0.55, t0, pan=-0.1)
        L.add(bass(midi_hz(b - 12), 1.6 * spb, 0.55), t0); L.add(bass(midi_hz(b - 12 + 7), 1.6 * spb, 0.4), t0 + 2 * spb)
    rh = [[(0, 1.5), (1.5, 0.5), (2, 2)], [(0, 1), (1, 1), (2, 1), (3, 1)], [(0, 2), (2, 1), (3, 1)], [(0, 3), (3, 1)]]
    for (st, du, m, vel) in make_melody(prog[16:], 4, scale_of('A', True) | {8}, rng, 64, 79, rh):
        mel.add(soft_lead(midi_hz(m), du * spb * 0.95, vel * 0.55, 'reed', 5.5), humanize(16 * 4 * spb + st * spb, rng), pan=-0.25)
    for bar in range(0, 32, 2):                                   # very soft pad underneath
        L.add(pad([midi_hz(m) for m in voicing(prog[bar], 57)], 2 * 4 * spb - 0.3, 1.2, 1.5, 1400) * 0.13, bar * 4 * spb)
    L.add_stereo(gtr.buf, 1.0); L.add_stereo(mel.buf, 0.8)
    L.buf = reverb(L.buf, 1.6, 0.22, 4500, seed=3); return L

def cafe_music():
    # Café: soft electric piano, walking bass, brushes, a vibraphone-like melody on the second pass. F major, 84 bpm, swung.
    A = ['Fmaj7', 'Dm7', 'Gm7', 'C9', 'Am7', 'D7', 'Gm7', 'C7sus4']
    B = ['Bbmaj7', 'Bbm6', 'Am7', 'D7b9', 'Gm7', 'C9', 'Fmaj7', 'C7sus4']
    prog = (A + B) * 2
    L, rng, spb = piece(84, 4, prog, 22); sw = spb / 6
    comp = [[(0, 1.4), (2.5, 1.2)], [(0.5, 0.9), (2, 1.4)], [(0, 0.9), (1.5, 1.0), (3, 0.8)]]
    for bar, sym in enumerate(prog):
        t0 = bar * 4 * spb; v = voicing(sym, 60)
        for st, du in comp[rng.integers(len(comp))]:
            tt = t0 + st * spb + (sw if st % 1 else 0)
            for j, m in enumerate(v): L.add(epiano(midi_hz(m), du * spb, 0.33 + 0.08 * rng.random()), humanize(tt + j * 0.006, rng), pan=0.15)
        r = bass_note(sym, 36); pcs = sorted(chord_pcs(sym)); nxt = bass_note(prog[(bar + 1) % len(prog)], 36)
        walk = [r, r + (7 if (r + 7) % 12 in pcs else 3), r + (4 if (r + 4) % 12 in pcs else 3) + 12 * 0, nxt + (1 if rng.random() < 0.5 else -1)]
        for i, m in enumerate(walk): L.add(bass(midi_hz(m), spb * 0.9, 0.6 if i == 0 else 0.48, 3), humanize(t0 + i * spb, rng, 0.005))
        for i in range(4):
            L.add(brush(0.35 if i % 2 else 0.22, 0.3), t0 + i * spb, pan=-0.3)
            L.add(shaker(0.16), t0 + i * spb + spb / 2 + sw, pan=-0.35)
    rh = [[(0, 1.5), (1.5, 1), (2.5, 1.5)], [(0.5, 1), (1.5, 0.5), (2, 2)], [(0, 1), (1, 1), (2, 2)], [(0, 3), (3, 1)]]
    for (st, du, m, vel) in make_melody(prog[16:], 4, scale_of('F') | {8}, rng, 67, 84, rh):
        tt = 16 * 4 * spb + st * spb + (sw if st % 1 else 0)
        L.add(bell(midi_hz(m), du * spb, vel * 0.32, 'vibe'), humanize(tt, rng), pan=-0.2)
    L.buf = reverb(L.buf, 1.4, 0.2, 5500, seed=4); return L

def church_music():
    # Church steps: very quiet and still. Slow pad, a few soft piano notes, rare bells. D major, 60 bpm.
    prog = ['Dmaj9', 'Bm7', 'Gmaj7', 'Asus4', 'Dmaj7', 'Em7', 'Gmaj9', 'A7sus4', 'Bm7', 'Gmaj7', 'Dmaj7', 'Asus4', 'Gmaj9', 'Em7', 'Gmaj7', 'Asus4']
    L, rng, spb = piece(60, 4, prog, 33)
    for bar, sym in enumerate(prog):
        t0 = bar * 4 * spb
        L.add(pad([midi_hz(m) for m in voicing(sym, 60)], 4 * spb - 0.4, 1.8, 2.2, 1200, 3) * 0.5, t0)
        L.add(bass(midi_hz(bass_note(sym, 38)), 3.5 * spb, 0.35, 0.6), t0)
    rh = [[(0, 2), (2, 2)], [(1, 3)], [(0, 3), (3, 1)], [(0, 4)]]
    for (st, du, m, vel) in make_melody(prog, 4, scale_of('D'), rng, 66, 81, rh):
        if rng.random() < 0.85: L.add(piano(midi_hz(m), du * spb, vel * 0.42), humanize(st * spb, rng, 0.02), pan=0.2)
    for bar in (3, 11):
        L.add(bell(midi_hz(86), 3, 0.06, 'glock'), bar * 4 * spb + 2 * spb, pan=-0.4)
    L.buf = reverb(L.buf, 3.0, 0.38, 3500, 0.03, seed=5); return L

def bar_music():
    # Bairro Alto bar: relaxed bossa feel, a bit livelier. Guitar comping, bass, rim and shaker, flute melody on the second pass. G major, 104 bpm.
    A = ['Gmaj7', 'Gmaj7', 'Am7', 'D7', 'Bm7', 'E7', 'Am7', 'D7sus4']
    B = ['Cmaj7', 'Cm6', 'Bm7', 'E7b9', 'Am7', 'D7', 'Gmaj7', 'D7sus4']
    prog = (A + B) * 2
    L, rng, spb = piece(104, 4, prog, 44)
    gcomp = [0, 1.5, 3, 4.5, 6] ; rims = [0, 1.5, 3, 5, 6.5]       # in 8ths over the bar (bossa-like)
    for bar, sym in enumerate(prog):
        t0 = bar * 4 * spb; v = voicing(sym, 59); r = bass_note(sym, 38)
        for st in gcomp:
            for j, m in enumerate(v): L.add(pluck(midi_hz(m), 0.35 * spb * 2, 0.5, 0.993, rng=rng) * 0.22, humanize(t0 + st * spb / 2 + j * 0.008, rng, 0.004), pan=0.3)
        L.add(bass(midi_hz(r), 1.4 * spb, 0.62, 2.5), t0); L.add(bass(midi_hz(r + 7 - 12 * (r + 7 > 47)), 0.5 * spb, 0.45, 3), t0 + 1.5 * spb)
        L.add(bass(midi_hz(r + 7 - 12 * (r + 7 > 47)), 1.4 * spb, 0.5, 2.5), t0 + 2 * spb); L.add(bass(midi_hz(r), 0.5 * spb, 0.45, 3), t0 + 3.5 * spb)
        for st in rims: L.add(rim(0.22), humanize(t0 + st * spb / 2, rng, 0.004), pan=-0.25)
        for i in range(8): L.add(shaker(0.2 if i % 2 else 0.12), humanize(t0 + i * spb / 2, rng, 0.004), pan=0.4)
        L.add(kick(0.3), t0); L.add(kick(0.22), t0 + 2 * spb)
    rh = [[(0, 1), (1, 0.5), (1.5, 1.5), (3, 1)], [(0.5, 1), (1.5, 1), (2.5, 1.5)], [(0, 2), (2, 1), (3, 1)], [(0, 1.5), (1.5, 2.5)]]
    for (st, du, m, vel) in make_melody(prog[16:], 4, scale_of('G'), rng, 67, 83, rh):
        L.add(soft_lead(midi_hz(m), du * spb * 0.92, vel * 0.42, 'flute'), humanize(16 * 4 * spb + st * spb, rng), pan=-0.15)
    L.buf = reverb(L.buf, 1.2, 0.18, 6000, seed=6); return L

def christmas_music():
    # Christmas square: warm 3/4 waltz with celesta melody, plucked strings, soft sleigh-like jingles and a pad. Bb major, 120 bpm.
    A = ['Bb', 'Gm7', 'Ebmaj7', 'F7sus4', 'Bb', 'Dm7', 'Eb', 'F', 'Gm7', 'Ebmaj7', 'Bb', 'Cm7', 'Ebmaj7', 'F7sus4', 'Bbmaj7', 'F7']
    prog = A * 3
    L, rng, spb = piece(120, 3, prog, 55)
    for bar, sym in enumerate(prog):
        t0 = bar * 3 * spb; v = voicing(sym, 62)
        L.add(bass(midi_hz(bass_note(sym, 38)), 1.5 * spb, 0.55, 2.4), t0)
        for b_ in (1, 2):
            for j, m in enumerate(v): L.add(pluck(midi_hz(m), 0.5, 0.6, 0.99, rng=rng) * 0.16, humanize(t0 + b_ * spb + j * 0.004, rng, 0.004), pan=0.25)
            if bar >= 16: L.add(jingle(0.5 if b_ == 1 else 0.35, rng), t0 + b_ * spb, pan=-0.45)
        if bar % 2 == 0: L.add(pad([midi_hz(m) for m in voicing(sym, 58)], 6 * spb - 0.3, 0.9, 1.2, 1600) * 0.22, t0)
    rh = [[(0, 1), (1, 1), (2, 1)], [(0, 2), (2, 1)], [(0, 1.5), (1.5, 0.5), (2, 1)], [(0, 3)]]
    for (st, du, m, vel) in make_melody(prog[:16], 3, scale_of('Bb'), rng, 65, 79, rh):   # first pass: a quieter, lower celesta line
        if rng.random() < 0.7: L.add(bell(midi_hz(m), du * spb, vel * 0.3, 'celesta'), humanize(st * spb, rng), pan=0.15)
    mel = make_melody(prog[16:], 3, scale_of('Bb'), rng, 70, 86, rh)
    for (st, du, m, vel) in mel:
        L.add(bell(midi_hz(m), du * spb, vel * 0.5, 'celesta'), humanize(16 * 3 * spb + st * spb, rng), pan=-0.1)
    for (st, du, m, vel) in mel[: len(mel) // 2]:                   # first half of the tune also on a soft flute an octave below, third pass
        L.add(soft_lead(midi_hz(m - 12), du * spb * 0.9, vel * 0.16, 'flute'), 32 * 3 * spb + st * spb, pan=0.1)
    L.buf = reverb(L.buf, 2.0, 0.25, 5000, seed=7); return L

def romantic_music():
    # Kiss / photobooth / ending: calm piano arpeggios over strings, a simple piano melody. Eb major, 66 bpm.
    prog = ['Ebmaj7', 'Cm7', 'Abmaj7', 'Bb7sus4', 'Gm7', 'Cm9', 'Abmaj9', 'Bbsus4', 'Abmaj7', 'Bb', 'Gm7', 'Cm7', 'Fm7', 'Abmaj7', 'Bbsus4', 'Bb']
    L, rng, spb = piece(66, 4, prog, 66)
    for bar, sym in enumerate(prog):
        t0 = bar * 4 * spb; v = voicing(sym, 58); r = bass_note(sym, 39)
        L.add(piano(midi_hz(r - 12), 4 * spb, 0.45), t0)
        for i, k in enumerate([0, 1, 2, 3, 2, 1, 2, 3]):
            L.add(piano(midi_hz(v[k % len(v)] + (12 if k >= len(v) else 0)), spb, 0.22 + 0.06 * (i % 4 == 0)), humanize(t0 + i * spb / 2, rng, 0.01), pan=-0.15)
        L.add(pad([midi_hz(m) for m in voicing(sym, 64)], 4 * spb - 0.3, 1.2, 1.6, 1500) * 0.32, t0)
    rh = [[(0, 1.5), (1.5, 0.5), (2, 2)], [(0, 2), (2, 2)], [(1, 1), (2, 2)], [(0, 3), (3, 1)]]
    for (st, du, m, vel) in make_melody(prog, 4, scale_of('Eb'), rng, 67, 82, rh):
        if st >= 4 * 4 or rng.random() < 0.5:                      # first phrase is sparse, then the tune comes in
            L.add(piano(midi_hz(m), du * spb, vel * 0.55), humanize(st * spb, rng, 0.012), pan=0.15)
    L.buf = reverb(L.buf, 2.4, 0.3, 4200, 0.02, seed=8); return L

# ---------------------------------------------------------------- ambience
def murmur(L, voices, level, rng, lo_pitch=95, hi_pitch=230, talk=0.55):
    """Unintelligible crowd talk: buzzy voices through random vowel formants, chopped into syllables."""
    n = L.n; hop = 2048; steps = n // hop
    for v in range(voices):
        cycles = max(1, round(rng.uniform(0.1, 0.4) * n / SR))            # whole number of pitch wobbles per loop
        f0 = rng.uniform(lo_pitch, hi_pitch) * (1 + 0.06 * np.sin(TAU * cycles * np.arange(n) / n + rng.uniform(0, TAU)))
        f0 *= round(f0.sum() / SR) / (f0.sum() / SR)                          # whole number of periods: the buzz joins at the seam
        ph = np.cumsum(f0) / SR; src = (ph % 1.0) * 2 - 1 + 0.4 * rng.standard_normal(n)
        F1 = np.repeat(rng.uniform(300, 850, steps // 3 + 1), 3)[:steps]; F2 = np.repeat(rng.uniform(900, 2300, steps // 3 + 1), 3)[:steps]
        y = tv_filter(src, F1, 4) + 0.6 * tv_filter(src, F2, 6)
        env = np.zeros(n); t = 0.0                                   # syllables grouped into phrases, with pauses
        while t < n / SR:
            if rng.random() < talk:
                for _ in range(rng.integers(3, 12)):
                    d = rng.uniform(0.09, 0.26); a = rng.uniform(0.35, 1.0); k0 = int(t * SR); k1 = int((t + d) * SR)
                    idx = np.arange(k0, k1) % n; env[idx] = np.maximum(env[idx], a * np.sin(np.linspace(0, math.pi, len(idx))))
                    t += d + rng.uniform(0.0, 0.06)
            t += rng.uniform(0.4, 2.5)
        L.add(spec_filter(y * env, lp(2600)), 0, pan=rng.uniform(-0.7, 0.7), gain=level / voices ** 0.5)

def clinks(L, count, rng, level, kind='cup'):
    for _ in range(count):
        n = int(0.4 * SR); t = t_axis(n); f = rng.uniform(1900, 3400) if kind == 'cup' else rng.uniform(2600, 4200)
        y = sum(a * np.sin(TAU * f * r * t) * np.exp(-t * d) for r, a, d in [(1, 1, 22), (2.32, 0.5, 30), (4.25, 0.25, 45)])
        if kind == 'cup': y = y * 0.6 + 0.5 * spec_filter(rng.standard_normal(n), bp(300, 1200)) * np.exp(-t * 60)   # saucer knock
        L.add(y * rng.uniform(0.4, 1.0), rng.uniform(0, L.n / SR), pan=rng.uniform(-0.8, 0.8), gain=level)

def bed(n, rng, lo, hi, order=2):
    return spec_filter(rng.standard_normal(n), bp(lo, hi, order))

def wind(L, level, rng, lo=250, hi=1400):
    n = L.n; steps = n // 2048
    vals = rng.uniform(lo, hi, 8); c = np.interp(np.arange(steps), np.linspace(0, steps, 9), np.r_[vals, vals[0]])   # periodic sweep
    for ch in range(2):
        g = 0.6 + 0.4 * np.sin(TAU * np.arange(n) / n * rng.integers(2, 5) + rng.uniform(0, TAU))
        L.buf[ch] += spec_filter(tv_filter(rng.standard_normal(n), c, 1.5), lp(hi * 1.2, 2)) * g * level * 1.6

def passing(L, count, rng, level):                              # distant traffic / footsteps of people walking by
    for _ in range(count):
        d = rng.uniform(3, 7); n = int(d * SR); t = t_axis(n)
        y = spec_filter(rng.standard_normal(n), bp(50, 450, 2)) * np.sin(math.pi * t / d) ** 2
        L.add(y, rng.uniform(0, L.n / SR), pan=rng.uniform(-0.6, 0.6), gain=level)

def ambience(seconds, seed, build):
    rng = np.random.default_rng(seed); L = Loop(round(seconds * SR / 2048) * 2048 / SR)   # whole number of filter hops: even seam
    build(L, rng); return L

def street_amb(L, rng):
    for ch in range(2): L.buf[ch] += bed(L.n, rng, 40, 400, 1) * 0.10       # city hum
    passing(L, 8, rng, 0.35); murmur(L, 4, 0.18, rng, talk=0.35); wind(L, 0.05, rng)
    L.buf = reverb(L.buf, 1.0, 0.25, 4000, seed=9)
def cafe_amb(L, rng):
    for ch in range(2): L.buf[ch] += bed(L.n, rng, 80, 1500, 1) * 0.035     # room tone
    murmur(L, 9, 0.5, rng, talk=0.6); clinks(L, 14, rng, 0.06, 'cup')
    L.buf = reverb(L.buf, 0.8, 0.3, 5000, seed=10)
def church_amb(L, rng):
    wind(L, 0.11, rng, 200, 900); passing(L, 3, rng, 0.15)
    for ch in range(2): L.buf[ch] += bed(L.n, rng, 40, 250, 1) * 0.05
    murmur(L, 3, 0.07, rng, talk=0.25)
    L.buf = reverb(L.buf, 2.0, 0.3, 3000, seed=11)
def bar_amb(L, rng):
    for ch in range(2): L.buf[ch] += bed(L.n, rng, 60, 1200, 1) * 0.04
    murmur(L, 14, 0.6, rng, 100, 260, 0.7); clinks(L, 20, rng, 0.07, 'glass')
    L.buf = reverb(L.buf, 0.9, 0.3, 4500, seed=12)
def christmas_amb(L, rng):
    murmur(L, 10, 0.35, rng, talk=0.5); passing(L, 5, rng, 0.2); wind(L, 0.06, rng)
    L.buf = reverb(L.buf, 1.5, 0.3, 4000, seed=13)
def romantic_amb(L, rng):
    for ch in range(2): L.buf[ch] += bed(L.n, rng, 60, 1000, 1) * 0.035
    murmur(L, 6, 0.3, rng, talk=0.45); clinks(L, 7, rng, 0.04, 'glass')
    L.buf = reverb(L.buf, 1.0, 0.35, 3500, seed=14)

# ---------------------------------------------------------------- effects
def camera_flash():
    rng = np.random.default_rng(77); n = int(0.7 * SR); t = t_axis(n); y = np.zeros(n)
    click = spec_filter(rng.standard_normal(int(0.03 * SR)), bp(1500, 9000)) * np.exp(-t_axis(int(0.03 * SR)) * 180)
    y[:len(click)] += click * 0.9; o = int(0.055 * SR); y[o:o + len(click)] += click * 0.6          # shutter open / close
    whine = np.sin(TAU * np.cumsum(2400 + 2600 * t) / SR) * np.exp(-t * 11) * np.minimum(t / 0.02, 1) * 0.10   # flash recharge
    y += whine * (t > 0.08)
    pop = spec_filter(rng.standard_normal(n), bp(200, 3000)) * np.exp(-np.maximum(t - 0.02, 0) * 60) * (t > 0.02) * 0.3
    y += pop; y *= env_adsr(n, 0.001, r=0.08)
    return np.vstack([y, y])
def photobooth_start():
    rng = np.random.default_rng(78); n = int(1.6 * SR); y = np.zeros(n)
    for i, m in enumerate([72, 76, 79, 84]):                          # a cheerful rising chime
        s = bell(midi_hz(m), 0.3, 0.5, 'celesta'); k = int(i * 0.14 * SR); y[k:k + len(s)] += s[: n - k]
    tt = t_axis(n); motor = spec_filter(rng.standard_normal(n), bp(150, 900)) * (1 + 0.5 * np.sin(TAU * 31 * tt))
    y += motor * np.clip((tt - 0.6) / 0.1, 0, 1) * np.clip((1.45 - tt) / 0.15, 0, 1) * 0.12            # camera mechanism wakes up
    y *= env_adsr(n, 0.002, r=0.12)
    st = np.vstack([y, y]); return reverb(st, 0.8, 0.2, 5000, seed=15)

# ---------------------------------------------------------------- output
JOBS = {
    'street-music.mp3': ('music', street_music), 'cafe-music.mp3': ('music', cafe_music), 'church-music.mp3': ('music', church_music),
    'bar-music.mp3': ('music', bar_music), 'christmas-music.mp3': ('music', christmas_music), 'romantic-music.mp3': ('music', romantic_music),
    'street-ambient.mp3': ('ambient', lambda: ambience(40, 101, street_amb)), 'cafe-ambient.mp3': ('ambient', lambda: ambience(40, 102, cafe_amb)),
    'church-ambient.mp3': ('ambient', lambda: ambience(36, 103, church_amb)), 'bar-ambient.mp3': ('ambient', lambda: ambience(40, 104, bar_amb)),
    'christmas-ambient.mp3': ('ambient', lambda: ambience(40, 105, christmas_amb)), 'romantic-ambient.mp3': ('ambient', lambda: ambience(36, 106, romantic_amb)),
    'camera-flash.mp3': ('sfx', camera_flash), 'photobooth-start.mp3': ('sfx', photobooth_start),
}

def write_wav(path, st):
    data = (np.clip(st.T, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())

def lufs(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
    i = [l for l in r.stderr.splitlines() if l.strip().startswith('I:')]
    return float(i[-1].split()[1])

def master(st, kind, tmp):
    if kind == 'sfx':
        return st * (0.7 / (np.max(np.abs(st)) + 1e-9))
    target = MUSIC_LUFS if kind == 'music' else AMBIENT_LUFS
    st = st - st.mean(axis=1, keepdims=True)
    for _ in range(2):
        p = os.path.join(tmp, 'measure.wav'); write_wav(p, st * (0.5 / (np.max(np.abs(st)) + 1e-9)))
        g = 10 ** ((target - lufs(p)) / 20) * 0.5 / (np.max(np.abs(st)) + 1e-9); st = st * g
        if np.max(np.abs(st)) > PEAK: st = PEAK * np.tanh(st / PEAK)      # gentle soft-clip only on the rare peaks
    return st

def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.abspath(argv[0]) if argv else os.path.join(here, 'output')
    only = set(argv[1:]); os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, (kind, fn) in JOBS.items():
            if only and name not in only: continue
            dest = os.path.join(out, name)
            if os.path.exists(dest): print('skip (already exists, never overwritten):', dest); continue
            obj = fn(); st = obj.buf if isinstance(obj, Loop) else obj
            st = master(st, kind, tmp); wav = os.path.join(tmp, name + '.wav'); write_wav(wav, st)
            part = dest + '.part'
            subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-n', '-i', wav, '-c:a', 'libmp3lame', '-b:a', BITRATE[kind], '-f', 'mp3', part], check=True)
            if os.path.exists(dest): os.remove(part); print('skip (appeared meanwhile):', dest); continue
            os.rename(part, dest)
            if os.environ.get('KEEP_WAV'): os.replace(wav, dest[:-4] + '.wav') if not os.path.exists(dest[:-4] + '.wav') else None
            print(f'{name}: {st.shape[1] / SR:.1f} s, {os.path.getsize(dest) // 1024} KB')

if __name__ == '__main__':
    main(sys.argv[1:])
