/* script.js — engine. Content and every asset path live in config.js. */
(() => {
  'use strict';
  const { width: W, height: H } = CONFIG;
  const $ = s => document.querySelector(s);
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, u) => a + (b - a) * u;
  /* Game clock: it stands still while the game is paused, so timed moments (kiss, photobooth, hat) wait for the player */
  const Clock = {
    t: 0, timers: [],
    advance(dt) {
      this.t += dt;
      const due = this.timers.filter(x => x.at <= this.t); if (!due.length) return;
      this.timers = this.timers.filter(x => x.at > this.t); due.forEach(x => x.fn());
    },
    after(ms, fn) { const x = { at: this.t + ms / 1000, fn }; this.timers.push(x); return x; },
    cancel(x) { this.timers = this.timers.filter(y => y !== x); },
  };
  const realWait = ms => new Promise(r => setTimeout(r, ms));                    // wall time (screen fades only)
  const wait = ms => new Promise(r => Clock.after(ms, r));                        // game time (stops while paused)
  const tween = (sec, fn) => new Promise(res => {                              // runs fn(0..1) over `sec` seconds of game time
    const t0 = Clock.t;
    const step = () => { const u = clamp((Clock.t - t0) / sec, 0, 1); fn(u); if (u < 1) Clock.after(0, step); else res(); };
    step();
  });
  const images = new Map();                        // every PNG is loaded once (the loading screen fills this) and reused
  /* A picture that never finishes downloading (bad mobile connection) must not hold the game: when no picture has
     arrived for STALL seconds, the ones still on their way are skipped (drawn as missing). They keep loading in the
     background and are used by any scene that starts after they arrive. */
  const STALL = 12; let pending = 0, lastProgress = performance.now(), giveUp, gaveUp = false;
  const stalled = new Promise(r => { giveUp = r; });
  setInterval(() => {
    if (!gaveUp && pending > 0 && performance.now() - lastProgress > STALL * 1000) { gaveUp = true; console.warn('Pictures still loading after ' + STALL + ' s: continuing without them'); giveUp(); }
  }, 1000);
  const loadImage = src => {
    if (!src) return Promise.resolve(null);
    if (!images.has(src)) {
      pending++;
      const p = new Promise(done => {
        const img = new Image();
        img.onload = () => done(img);
        img.onerror = () => { console.warn('Missing asset:', src); done(null); };   // a missing PNG never blocks the game
        img.src = src;
      });
      p.then(img => { pending--; lastProgress = performance.now(); p.value = img; p.settled = true; });
      images.set(src, p);
    }
    const p = images.get(src);
    if (p.settled) return Promise.resolve(p.value);
    return Promise.race([p, stalled.then(() => { if (!p.settled) console.warn('Skipped (still loading):', src); return p.settled ? p.value : null; })]);
  };
  const params = new URLSearchParams(location.search);                          // debug link: ?scene=kissBar (or ?scene=ending), ?debug = hitboxes
  const DEBUG = { scene: params.get('scene'), boxes: params.has('scene') || params.has('debug') };

  const stage = $('#game'), cv = $('#view'), ctx = cv.getContext('2d'), fadeEl = $('#fade');
  const hud = $('#hud'), chapterEl = $('#chapter'), continueBtn = $('#continue'), pauseEl = $('#pause'), soundBtn = $('#sound');
  const tip = $('#tip'), boothEl = $('#booth'), stripCv = $('#strip'), flashEl = $('#flash');
  const shotEl = $('#shot'), shotImg = $('#shot-img'), boothCap = $('#booth-cap');
  cv.width = W; cv.height = H; ctx.imageSmoothingEnabled = false;
  stage.style.width = cv.style.width = W + 'px';
  stage.style.height = cv.style.height = H + 'px';
  for (const k of ['box', 'button', 'bubble']) stage.style.setProperty('--' + k, `url("${CONFIG.ui[k]}")`);

  /* ---------- Scaling: fixed resolution, proportional, never stretched ---------- */
  function fit() {                                 // sized from the page's own box (not innerWidth: a phone that zoomed out reports the zoomed size)
    const root = document.documentElement, vw = root.clientWidth || innerWidth, vh = root.clientHeight || innerHeight;
    let s = Math.min(vw / W, vh / H);
    if (s >= 2) s = Math.floor(s);
    stage.style.transform = `scale(${s})`;
    stage.style.left = (vw - W * s) / 2 + 'px';
    stage.style.top = (vh - H * s) / 2 + 'px';
  }
  addEventListener('resize', fit); addEventListener('orientationchange', () => { fit(); setTimeout(fit, 300); });
  if (window.visualViewport) visualViewport.addEventListener('resize', fit);
  fit();
  const fade = async on => { fadeEl.classList.toggle('on', on); await realWait(450); };
  const tapOnly = (btn, fn) => {                   // a button acts only if the press started on it: the tap that closes a dialogue
    let down = false;                              // and makes the button appear under the finger must not press it as well
    btn.addEventListener('pointerdown', () => { down = !btn.hidden && getComputedStyle(btn).visibility !== 'hidden'; });
    btn.addEventListener('click', e => { const ok = down || e.detail === 0; down = false; if (ok) fn(e); });   // detail 0 = keyboard
  };

  /* ---------- Sound: scene music + ambience (crossfaded), sound effects, volumes ---------- */
  const SILENT = 'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBAAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA';
  const Sound = {
    on: true, ac: null, master: null, bus: {}, slots: {}, cur: {}, sfxBuf: {}, vol: { music: 1, ambient: 1 }, last: 0,
    BASE: { music: 0.5, ambient: 0.3, sfx: 0.6 }, FADE: 1.5,          // base loudness of each layer, crossfade length in seconds
    save() { try { localStorage.setItem('ols-audio', JSON.stringify({ on: this.on, ...this.vol })); } catch (e) { /* private mode */ } },
    restore() {
      try {
        const s = JSON.parse(localStorage.getItem('ols-audio') || '{}'); if (s.on === false) this.on = false;
        for (const k of ['music', 'ambient']) if (typeof s[k] === 'number') this.vol[k] = clamp(s[k], 0, 1);
      } catch (e) { /* ignore */ }
    },
    unlock() {                                     // called from the Start click: browsers only allow audio after a gesture
      if (this.ac) { if (this.ac.resume) this.ac.resume(); return; }
      try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) { /* older browsers */ }   // iPhone: play even with the silent switch on (iOS 17+)
      try {
        const ac = (this.ac = new (window.AudioContext || window.webkitAudioContext)());
        if (ac.resume) ac.resume();
        this.master = ac.createGain(); this.master.gain.value = this.on ? 1 : 0; this.master.connect(ac.destination);
        for (const k of ['music', 'ambient', 'sfx']) {
          const g = (this.bus[k] = ac.createGain()); g.gain.value = this.BASE[k] * (this.vol[k] ?? 1); g.connect(this.master);
        }
        for (const k of ['music', 'ambient']) this.slots[k] = [0, 1, 2].map(() => this.slot(k));   // 3 players per layer: old fades out while new fades in
        this.last = performance.now(); setInterval(() => this.tick(), 50);
        this.loadSfx();
      } catch (e) { this.ac = null; }              // no audio support: the game simply stays silent
    },
    slot(kind) {
      const el = new Audio(); el.loop = true; el.preload = 'auto'; el.src = SILENT;
      const p = el.play(); if (p) p.then(() => { if (el.src === SILENT) el.pause(); }).catch(() => {});   // played once inside the gesture so iOS lets it play later
      const g = this.ac.createGain(); g.gain.value = 0;
      this.ac.createMediaElementSource(el).connect(g); g.connect(this.bus[kind]);
      return { el, g, level: 0, target: 0, file: null, token: 0, starting: false, failed: false, used: 0 };
    },
    play(kind, file) {                             // crossfade to `file`; the same file keeps playing (never restarts); no file = fade out
      const cur = this.cur[kind], want = file || null;
      if ((cur ? cur.file : null) === want) return;
      if (cur) cur.target = 0;
      this.cur[kind] = null;
      if (!want) return;
      const slots = this.slots[kind], now = performance.now();
      const kept = slots.find(x => x !== cur && x.file === want && !x.failed);     // still loaded (e.g. street music during the café): carry on where it stopped
      if (kept) {
        ++kept.token; kept.used = now; this.cur[kind] = kept;
        this.start(kind, kept);
        return;
      }
      const free = slots.filter(x => x !== cur && x.level < 0.01).sort((p, q) => (p.file ? 1 : 0) - (q.file ? 1 : 0) || p.used - q.used);   // empty first, then least recently used
      const s = free[0] || slots.find(x => x !== cur);
      const token = ++s.token, fail = () => { if (s.token === token) { s.target = 0; s.failed = true; console.warn('Missing or unplayable audio:', want); } };
      Object.assign(s, { file: want, level: 0, target: 0, starting: true, failed: false, used: now }); s.g.gain.value = 0;
      s.el.onerror = fail; s.el.src = CONFIG.audio.dir + want;   // only a real load error (missing / broken file) marks it failed
      this.cur[kind] = s;
      this.start(kind, s);
    },
    start(kind, s) {                               // (re)start the current track; an interrupted start (phone locked while it was
      const token = s.token, p = s.el.play();      // still loading, iOS refusing outside a tap) is not a broken file: kick() tries again
      if (!p) { s.target = 1; s.starting = false; return; }
      s.starting = true;
      p.then(() => { if (s.token === token && this.cur[kind] === s && !s.failed) s.target = 1; })
       .catch(e => { if (e && e.name === 'NotSupportedError' && s.token === token) s.el.onerror && s.el.onerror(); })
       .finally(() => { if (s.token === token) s.starting = false; });
    },
    scene(a) { if (!this.ac) return; this.play('music', a && a.music); this.play('ambient', a && a.ambient); },
    tick() {
      const now = performance.now(), step = Math.min(0.25, (now - this.last) / 1000) / this.FADE; this.last = now;
      for (const k of ['music', 'ambient']) for (const s of this.slots[k]) {
        if (s.level !== s.target) {
          s.level = s.level < s.target ? Math.min(s.target, s.level + step) : Math.max(s.target, s.level - step);
          s.g.gain.value = Math.sin(s.level * Math.PI / 2);                       // equal-power fade
        } else if (s.level === 0 && !s.starting && !s.el.paused) s.el.pause();
      }
    },
    setOn(on) { this.on = on; if (this.master) this.master.gain.setTargetAtTime(on ? 1 : 0, this.ac.currentTime, 0.12); this.save(); },
    setVol(kind, v) { this.vol[kind] = v; if (this.bus[kind]) this.bus[kind].gain.setTargetAtTime(this.BASE[kind] * v, this.ac.currentTime, 0.05); this.save(); },
    hidden: false,
    sleep() {                                      // tab hidden, phone locked, app switched: stop all sound
      this.hidden = true; if (!this.ac) return;
      for (const k of ['music', 'ambient']) for (const s of this.slots[k]) if (!s.el.paused) s.el.pause();
      if (this.ac.suspend) this.ac.suspend().catch(() => {});
    },
    wake() { this.hidden = false; this.kick(); },  // back again: sound resumes (on iPhone it may need the next tap, see kick)
    kick() {                                       // also called on every tap: restarts audio that iOS stopped (lock screen, calls, Siri)
      if (!this.ac || this.hidden) return;
      if (this.ac.state !== 'running' && this.ac.resume) this.ac.resume().catch(() => {});
      for (const k of ['music', 'ambient']) for (const s of this.slots[k]) {
        if (!s.file || s.failed || !s.el.paused) continue;
        if (this.cur[k] === s) { if (!s.starting) this.start(k, s); }                 // the scene's track (also one that never got going)
        else if (s.level > 0) { const p = s.el.play(); if (p) p.catch(() => {}); }   // a track still fading out
      }
    },
    async loadSfx() {                              // short effects are decoded once; a missing or silent file falls back to a small generated blip
      for (const [name, file] of Object.entries(CONFIG.audio.sfx)) {
        try {
          const r = await fetch(CONFIG.audio.dir + file); if (!r.ok) continue;
          const ab = await r.arrayBuffer(), buf = await new Promise((ok, no) => this.ac.decodeAudioData(ab, ok, no));
          const d = buf.getChannelData(0); let peak = 0; for (let i = 0; i < d.length; i += 16) peak = Math.max(peak, Math.abs(d[i]));
          if (peak > 0.001) this.sfxBuf[name] = buf;
        } catch (e) { /* optional file */ }
      }
    },
    sfx(name, fallback) {
      if (!this.on || !this.ac) return;
      const b = this.sfxBuf[name];
      if (!b) { if (fallback) this.blip(fallback); return; }
      const src = this.ac.createBufferSource(); src.buffer = b; src.connect(this.bus.sfx); src.start();
    },
    blip(f = 520) {                                // dialogue / click blips (generated, no file)
      if (!this.on || !this.ac) return;
      try {
        const o = this.ac.createOscillator(), g = this.ac.createGain();
        o.type = 'square'; o.frequency.value = f; g.gain.value = 0.03;
        o.connect(g); g.connect(this.master); o.start(); o.stop(this.ac.currentTime + 0.05);
      } catch (e) { /* audio unavailable */ }
    },
  };

  /* ---------- Character ---------- */
  const recolorJumper = (img, pal) => {            // swaps the strongly-red pixels (Lara's jumper) for another colour, keeping its three tones
    try {
      const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
      const c = cv.getContext('2d'); c.drawImage(img, 0, 0);
      const d = c.getImageData(0, 0, cv.width, cv.height), px = d.data;
      const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
      for (let i = 0; i < px.length; i += 4) {
        const r = px[i], g = px[i + 1], b = px[i + 2];
        if (px[i + 3] === 0 || r < 100 || g > r * 0.38 || b > r * 0.42) continue;           // skin, hair, shoes and trousers are not that red
        const col = r <= 150 ? pal.shadow : r >= 216 ? pal.light : r <= 200 ? mix(pal.shadow, pal.mid, (r - 150) / 50) : mix(pal.mid, pal.light, (r - 200) / 16);
        px[i] = col[0]; px[i + 1] = col[1]; px[i + 2] = col[2];
      }
      c.putImageData(d, 0, 0); return cv;
    } catch (e) { console.warn('Could not recolour the sheet:', e); return null; }
  };
  class Character {
    constructor(def, sheet) {
      this.def = def; this.sheet = sheet; this.lineIdx = 0; this.lines = [];
      this.fw = sheet ? sheet.width / CONFIG.sheet.cols : 0; this.fh = sheet ? sheet.height / CONFIG.sheet.rows : 0;   // frame size = sheet / grid
      this.place({ x: 0 }, 0);
    }
    place(s, ground) {
      Object.assign(this, { x: s.x, y: s.y ?? ground, dir: s.dir ?? 1, pose: s.pose ?? null,
        anim: s.pose ?? 'idle', t: 0, target: null, done: null, talking: false, hold: null });   // hold = picture carried in the hand (dropped when they sit)
    }
    play(a) { if (this.anim !== a) { this.anim = a; this.t = 0; } }
    walkTo(x, done) { this.target = x; this.done = done; }
    update(dt) {
      this.t += dt;
      if (this.target !== null) {
        const d = this.target - this.x;
        if (Math.abs(d) <= 1) {
          this.x = this.target; this.target = null;
          const cb = this.done; this.done = null; if (cb) cb();
        } else {
          this.dir = Math.sign(d); this.x += this.dir * Math.min(Math.abs(d), this.def.speed * dt);
          return this.play('walk');
        }
      }
      this.play(this.pose || (this.talking ? 'talk' : 'idle'));
    }
    hit(wx, wy) { const w = this.fw, h = this.fh; return Math.abs(wx - this.x) < w / 2 && wy > this.y - h && wy < this.y; }
    nextLine() { return this.lines[this.lineIdx++ % this.lines.length]; }
    draw() {
      if (!this.sheet) return;
      const w = this.fw, h = this.fh, a = CONFIG.animations[this.anim];
      const f = Math.floor(this.t * a.fps) % a.frames;
      const bob = this.pose && this.talking && Math.floor(this.t * 5) % 2 ? 1 : 0;   // seated characters bob while talking
      ctx.save(); ctx.translate(Math.round(this.x), Math.round(this.y) + bob);
      if (this.dir < 0) ctx.scale(-1, 1);
      ctx.drawImage(this.sheet, f * w, a.row * h, w, h, -w / 2, -h, w, h);
      if (this.hold) ctx.drawImage(this.hold, Math.round(0.14 * w - this.hold.width / 2), Math.round(-0.48 * h - this.hold.height + 3));   // e.g. a galão or the chestnuts, in front of the body
      ctx.restore();
    }
  }

  /* ---------- Dialogue (click / tap / Space / Enter to advance) ---------- */
  /* Tiago's and Lara's lines appear in a speech bubble above the speaker (tail pointing at them);
     narration and any other name keep the rectangular box. */
  const Dialogue = {
    box: $('#dialogue'), who: $('#dlg-who'), txt: $('#dlg-text'),
    bub: $('#bubble'), bubOn: $('#bub-on'), bubOff: $('#bub-off'), tail: $('#bub-tail'),
    queue: [], active: false, typing: false, full: '', speaker: '', char: null, timer: null, onDone: null,
    open(lines, onDone) { this.queue = lines.flatMap(l => this.fit(l)); this.onDone = onDone; this.active = true; this.next(); },
    reset() { clearInterval(this.timer); this.typing = false; this.queue = []; this.onDone = null; this.active = false; this.char = null; this.box.hidden = this.bub.hidden = this.tail.hidden = true; },
    measure(bubble, who, text) {                   // height the bubble or the box would have with this text (measured invisibly, then restored)
      const el = bubble ? this.bub : this.box, keep = [el.hidden, el.style.visibility, this.bubOn.textContent, this.bubOff.textContent, this.txt.textContent, this.who.textContent];
      el.hidden = false; el.style.visibility = 'hidden';
      if (bubble) { this.bubOn.textContent = text; this.bubOff.textContent = ''; } else { this.txt.textContent = text; this.who.textContent = who; }
      const h = el.offsetHeight;
      [el.hidden, el.style.visibility, this.bubOn.textContent, this.bubOff.textContent, this.txt.textContent, this.who.textContent] = keep;
      return h;
    },
    fit(l) {                                       // split a page that is too tall (measured, so it matches the real font) at word breaks
      const bubble = !!Object.values(CONFIG.characters).find(c => c.name === l.who), max = bubble ? 5 : 3;   // bubble: 5 text lines, box: 3
      const limit = this.measure(bubble, l.who, Array(max).fill('A').join('\n')) + 1;
      if (this.measure(bubble, l.who, l.text) <= limit) return [l];
      const pages = []; let cur = '';
      for (const w of l.text.split(' ')) {
        const tryIt = cur ? cur + ' ' + w : w;
        if (cur && this.measure(bubble, l.who, tryIt) > limit) { pages.push(cur); cur = w; } else cur = tryIt;
      }
      return pages.concat(cur).map(text => ({ who: l.who, text }));
    },
    show(i) {                                      // first i letters typed; in a bubble the rest is invisible so the size never jumps
      if (this.char) { this.bubOn.textContent = this.full.slice(0, i); this.bubOff.textContent = this.full.slice(i); }
      else this.txt.textContent = this.full.slice(0, i);
    },
    next() {
      if (this.typing) { clearInterval(this.timer); this.show(this.full.length); this.typing = false; return; }
      const l = this.queue.shift();
      if (!l) return this.close();
      const key = Object.keys(CONFIG.characters).find(k => CONFIG.characters[k].name === l.who);
      this.char = key && Game.scene ? Game[key] : null;
      this.speaker = l.who; this.full = l.text;
      this.box.hidden = !!this.char; this.bub.hidden = !this.char; this.tail.hidden = !this.char || !this.tail.naturalWidth;
      if (!this.char) this.who.textContent = l.who;
      this.show(0); if (this.char) this.place();
      let i = 0; this.typing = true;
      this.timer = setInterval(() => {
        if (Game.paused) return;                   // typing waits behind the pause menu
        this.show(++i);
        if (i % 3 === 0) Sound.blip(l.who === 'Lara' ? 640 : 460);
        if (i >= this.full.length) { clearInterval(this.timer); this.typing = false; }
      }, 28);
    },
    place() {                                      // every frame: bubble above the speaker's head, kept on screen, tail under it
      const c = this.char; if (!c || this.bub.hidden) return;
      const K = CONFIG.kiss, kiss = Game.kissAnim && Game.kissImg;
      const headY = kiss ? K.y - Game.kissImg.height : c.y - (c.fh || 43);
      const sx = clamp(c.x - Game.camX, 6, W - 6), OVER = 2, TOP = 18, EDGE = 3;   // OVER = tail's top rows drawn over the bubble's bottom edge
      const tw = this.tail.naturalWidth, th = this.tail.naturalHeight, bw = this.bub.offsetWidth, bh = this.bub.offsetHeight;
      const top = Math.round(Math.max(TOP, headY - 2 - (th ? th - OVER : 2) - bh));
      const left = Math.round(clamp(sx - bw / 2, EDGE, W - EDGE - bw));
      this.bub.style.transform = `translate(${left}px, ${top}px)`;
      if (th) this.tail.style.transform = `translate(${Math.round(clamp(sx - tw / 2, left + 6, left + bw - 6 - tw))}px, ${top + bh - OVER}px)`;
    },
    close() {
      this.active = false; this.box.hidden = this.bub.hidden = this.tail.hidden = true; this.char = null;
      const cb = this.onDone; this.onDone = null; if (cb) cb();
    },
  };
  Dialogue.tail.src = CONFIG.ui.tail;

  /* ---------- Story text: story.json ---------- */
  let Story = null;
  const paginate = (text, max = 400) => text.split(/\n\n+/).flatMap(par => {      // long text becomes several dialogue pages
    const pages = []; let cur = '';
    for (const w of par.split(' ')) {
      if (cur && (cur + ' ' + w).length > max) { pages.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w;
    }
    return pages.concat(cur);
  });
  const speakers = [...Object.values(CONFIG.characters).map(c => c.name), ...(CONFIG.npcSpeakers || [])];
  const parse = lines => (lines || []).flatMap(s => {                              // only "Tiago: text" and "Lara: text" speak; anything else is narration
    const m = /^([^\s:]+):\s*([\s\S]*)$/.exec(String(s)), who = m && speakers.includes(m[1]) ? m[1] : '';
    return paginate(who ? m[2] : String(s)).map(text => ({ who, text }));
  });
  const say = (lines, done) => Dialogue.open(parse(lines), done);
  const story = (sceneId, id) => Story.scenes[sceneId]?.interactions?.[id] || {};

  /* ---------- Image helpers ---------- */
  function scan(img) {                             // pixels of an image (empty if the browser blocks reading them)
    try {
      const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
      const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0);
      return { c, x, d: x.getImageData(0, 0, img.width, img.height) };
    } catch (e) { return null; }
  }
  function findWindows(img) {                      // the fully transparent cut-outs of photo-strip-frame.png, top to bottom
    const sc = scan(img); if (!sc) return [];
    const w = img.width, h = img.height, a = sc.d.data, seen = new Uint8Array(w * h), out = [];
    for (let s = 0; s < w * h; s++) {
      if (seen[s] || a[s * 4 + 3] > 8) continue;
      let x0 = w, y0 = h, x1 = 0, y1 = 0, edge = false; const st = [s]; seen[s] = 1;
      const push = q => { if (!seen[q] && a[q * 4 + 3] <= 8) { seen[q] = 1; st.push(q); } };
      while (st.length) {
        const p = st.pop(), px = p % w, py = (p / w) | 0;
        x0 = Math.min(x0, px); x1 = Math.max(x1, px); y0 = Math.min(y0, py); y1 = Math.max(y1, py);
        if (px === 0 || py === 0 || px === w - 1 || py === h - 1) edge = true;
        if (px > 0) push(p - 1); if (px < w - 1) push(p + 1); if (py > 0) push(p - w); if (py < h - 1) push(p + w);
      }
      if (!edge && (x1 - x0 + 1) * (y1 - y0 + 1) >= 16) out.push({ x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 });
    }
    return out.sort((p, q) => p.y - q.y || p.x - q.x);
  }
  function findMarker(img) {                       // one opaque #FF00FF pixel in ending.png = where Tiago's hand holds the bag
    const sc = scan(img); if (!sc) return null;
    const d = sc.d, w = img.width;
    for (let i = 0; i < d.data.length; i += 4) {
      if (d.data[i] !== 255 || d.data[i + 1] !== 0 || d.data[i + 2] !== 255 || d.data[i + 3] !== 255) continue;
      const p = i / 4, j = p % w > 0 ? i - 4 : i + 4;
      d.data.set(d.data.slice(j, j + 4), i); sc.x.putImageData(d, 0, 0);            // hide the marker: copy its neighbour over it
      return { pos: { x: (p % w) * W / w, y: Math.floor(p / w) * H / img.height }, clean: sc.c.toDataURL() };
    }
    return null;
  }
  function drawCarry(c, x, y, s, now) {            // the bag hangs from (x, y); the hat and the photo strip peek out of its top
    const bag = Game.bagImg, hat = Game.hatImg; if (!bag) return;
    const bx = Math.round(x - bag.width / 2 + Math.sin(now * 2.2) * 0.7), by = Math.round(y + (1 - s.bagIn) * 10);
    c.save(); c.globalAlpha = s.bagIn;
    if (s.photoIn > 0) {
      const sw = Math.max(4, Math.round(bag.width * 0.4)), sh = Math.round(sw * stripCv.height / stripCv.width);
      c.drawImage(stripCv, bx + Math.round(bag.width * 0.55), Math.round(by + bag.height * 0.6 - sh - (1 - s.photoIn) * 10), sw, sh);
    }
    if (s.hat && hat) c.drawImage(hat, Math.round(bx + (bag.width - hat.width) / 2 - 2), Math.round(by + bag.height * 0.35 - hat.height));
    c.drawImage(bag, bx, by);
    c.restore();
  }

  /* ---------- Game ---------- */
  const Game = {
    busy: true, paused: false, scene: null, camX: 0, seated: false, seating: false, hover: null, kissAnim: null, done: new Set(), tapFn: null,
    carry: { bag: false, hat: false, bagIn: 0, photoIn: 0, hatPos: null },   // what Tiago carries: Lara's hat + the photo strip, in the bag
    async init() {
      const C = CONFIG.characters, P = CONFIG.photobooth;
      const [ts, ls, ks, arrow, frame, hat, bag, endArt, ...photos] = await Promise.all([C.tiago.src, C.lara.src, CONFIG.kiss.src, CONFIG.ui.arrow,
        P.dir + P.frame, CONFIG.carry.hat, CONFIG.carry.bag, CONFIG.ending.art, ...P.photos.map(f => P.dir + f)].map(loadImage));
      this.tiago = new Character(C.tiago, ts); this.lara = new Character(C.lara, ls);
      this.baseSheets = { tiago: ts, lara: ls }; this.recoloured = {};
      Object.assign(this, { kissImg: ks, arrow, frameImg: frame, hatImg: hat, bagImg: bag, endImg: endArt, photos, windows: frame ? findWindows(frame) : [] });
    },
    sheetFor(key, chapter) {                       // the sheet of Tiago / Lara for a chapter (config 'jumper' = another jumper colour)
      const base = this.baseSheets[key], pal = CONFIG.characters[key].jumper?.[chapter], id = key + chapter;
      if (!base || !pal) return base;
      if (!(id in this.recoloured)) this.recoloured[id] = recolorJumper(base, pal) || base;
      return this.recoloured[id];
    },
    async loadScene(id) {
      const def = CONFIG.scenes[id];
      for (const k of ['tiago', 'lara']) this[k].sheet = this.sheetFor(k, def.chapter);          // each chapter's jumper colour
      const [bg, ...imgs] = await Promise.all([loadImage(def.background), ...def.objects.map(o => loadImage(o.src))]);
      const objs = def.objects.map((o, i) => {                                      // size comes from the PNG; x = centre, y = bottom
        const img = imgs[i], n = o.frames || 1, w = img ? img.width / n : 0, h = img ? img.height : 0;
        return { ...o, img, n, w, h, tx: o.x - w / 2, ty: o.y - h };
      });
      const pSheets = await Promise.all((def.people || []).map(p => loadImage(p.src)));   // other people in the scene (same 4x4 sheet layout as Tiago and Lara)
      const people = (def.people || []).map((p, i) => {
        const c = new Character({ name: '', speed: p.speed || 30 }, pSheets[i]);
        c.place({ x: p.x, y: p.y ?? def.ground, dir: p.dir ?? 1, pose: p.pose }, def.ground); c.npc = p; c.home = p.x; c.next = 0;
        return c;
      });
      const holds = await Promise.all(def.hotspots.map(h => Promise.all(['tiago', 'lara'].map(k => h.hold?.[k] ? loadImage(h.hold[k]) : null))));
      const hot = def.hotspots.map((h, i) => {
        const o = h.obj && objs.find(q => q.id === h.obj);
        return { ...h, o, holdImg: { tiago: holds[i][0], lara: holds[i][1] }, r: o ? { x: o.tx, y: o.ty, w: o.w, h: o.h } : h };
      });
      this.scene = { id, def, bg, objs, hot, people, width: bg ? bg.width : W };
      if (def.delivery?.hold) this.scene.deliveryImg = await loadImage(def.delivery.hold);
      this.done = new Set(); this.shown = new Set(); this.seated = !!def.spawn.tiago.pose; this.seating = false; this.hover = null;
      this.tiago.place(def.spawn.tiago, def.ground); this.lara.place(def.spawn.lara, def.ground);
      this.camX = clamp(this.tiago.x - W / 2, 0, this.scene.width - W);
      tip.hidden = true; boothEl.hidden = true; chapterEl.textContent = Story.chapters?.[def.chapter] || ''; chapterEl.dataset.ch = def.chapter; hud.hidden = false;
      for (const h of def.hotspots) if (!story(id, h.id).lines) console.warn(`story.json: no text for "${h.id}" in scene "${id}"`);
      Sound.scene(def.audio);                      // crossfades to this scene's music + ambience (same file = keeps playing)
    },
    unlock() { continueBtn.textContent = Story.scenes[this.scene.id]?.continue || 'Continuar ▶'; continueBtn.hidden = false; },
    async changeScene(id, first) {                 // fade out, swap, fade in, play the scene intro
      this.busy = true; continueBtn.hidden = true;
      for (const c of [this.tiago, this.lara]) { c.target = null; c.done = null; }   // a walk still under way must not finish in the next scene
      Dialogue.reset(); this.seating = false; this.hover = null;
      try {
        await fade(true); if (first) $('#title').hidden = true;
        await this.loadScene(id); await fade(false);
      } finally { this.busy = false; fadeEl.classList.remove('on'); }
      const intro = Story.scenes[id]?.intro, after = () => this.sceneStart();
      if (intro?.length) say(intro, after); else after();
    },
    sceneStart() {                                 // config 'delivery': after the intro someone (e.g. the waiter) brings something to the table
      const sc = this.scene, D = sc?.def.delivery; if (!D) return;
      const w = sc.people.find(p => p.npc.id === D.by); if (!w) { this.shown.add(D.show); return; }
      this.busy = true; w.hold = sc.deliveryImg || null;
      w.walkTo(D.to, () => {
        if (this.scene !== sc) return;
        w.dir = D.face ?? w.dir; w.hold = null; this.shown.add(D.show);
        Clock.after(500, () => { if (this.scene !== sc) return; this.busy = false; w.walkTo(w.home, () => { w.dir = w.npc.dir ?? 1; }); });
      });
    },
    async ending() {
      this.busy = true; await fade(true);
      this.scene = null; continueBtn.hidden = true; hud.hidden = true; tip.hidden = true; boothEl.hidden = true; shotEl.hidden = true; $('#title').hidden = true;
      if (this.paused) setPause(false);
      $('#ending').hidden = false; this.endScreen(); this.endPages();
      await fade(false); this.busy = false; fadeEl.classList.remove('on');
    },
    endPage: -1, endList: [],
    endPages() {                                   // the message is split into pages that leave the art visible (panel at most END_MAX px tall)
      const box = $('#end-text'), msg = $('#end-msg'), extra = [$('#end-sign'), $('#again')], text = String(Story.ending?.message || '').trim(), END_MAX = 115;
      for (const el of extra) el.hidden = false;
      const fits = (t, last) => { for (const el of extra) el.style.display = last ? '' : 'none'; msg.textContent = t; return box.offsetHeight <= END_MAX; };
      const pages = []; let cur = '';
      const add = (piece, sep) => {                // whole paragraphs when they fit, otherwise word by word
        const tryIt = cur ? cur + sep + piece : piece;
        if (!cur || fits(tryIt, false)) { cur = tryIt; return true; }
        return false;
      };
      for (const par of text.split(/\n\n+/)) {
        if (add(par, '\n\n')) continue;
        if (cur) { pages.push(cur); cur = ''; }
        if (fits(par, false)) { cur = par; continue; }
        for (const w of par.split(' ')) if (!add(w, ' ')) { pages.push(cur); cur = w; }
      }
      pages.push(cur);
      let last = pages.pop();                       // the last page also holds the signature and Play again: move words on if it is too tall
      while (!fits(last, true) && last.includes(' ')) {
        const ws = last.split(' '); let k = ws.length - 1;                          // keep the longest ending that still fits with them
        while (k > 1 && fits(ws.slice(k - 1).join(' '), true)) k--;
        pages.push(ws.slice(0, k).join(' ')); last = ws.slice(k).join(' ');
      }
      pages.push(last);
      for (const el of extra) el.style.display = '';
      this.endList = pages.filter(Boolean); if (!this.endList.length) this.endList = [''];
      this.endPage = -1; this.endNext();
    },
    endNext() {                                    // tap / Space / Enter: next page; the signature and Play again come with the last page
      if (this.endPage >= this.endList.length - 1) return;
      const i = ++this.endPage, last = i === this.endList.length - 1;
      $('#end-msg').textContent = this.endList[i];
      for (const el of [$('#end-sign'), $('#again')]) el.hidden = !last;
      $('#end-more').hidden = last;
    },
    endScreen() {                                  // Tiago leaves holding the bag: drawn over ending.png at the #FF00FF marker pixel (or the default spot)
      let at = CONFIG.ending.carry;
      if (this.endImg) { const m = findMarker(this.endImg); if (m) { at = m.pos; $('#end-art').src = m.clean; } }
      const c = $('#end-carry').getContext('2d'); c.imageSmoothingEnabled = false;
      const loop = now => {
        c.clearRect(0, 0, W, H);
        if (this.carry.bag) drawCarry(c, at.x, at.y, { ...this.carry, bagIn: 1 }, now / 1000);
        requestAnimationFrame(loop);
      };
      requestAnimationFrame(loop);
    },
    avail(h) { return !this.done.has(h.id) && (!h.needs || this.done.has(h.needs)); },     // arrow + clicks only while available
    hotAt(wx, wy) { return this.scene.hot.find(h => this.avail(h) && wx >= h.r.x && wx <= h.r.x + h.r.w && wy >= h.r.y && wy <= h.r.y + h.r.h); },
    run(h) {                                       // the interaction itself (independent of hover)
      this.done.add(h.id); if (h.type !== 'sit') this.shown.add(h.id);           // objects with showWhen: a 'sit' one appears once they are seated
      if (h.audio) Sound.scene({ ...this.scene.def.audio, ...h.audio });
      const I = story(this.scene.id, h.id), end = () => {
        if (h.hold) { this.tiago.hold = h.holdImg.tiago; this.lara.hold = h.holdImg.lara; }   // config 'hold': what they carry from here
        if (h.unlock) this.unlock();
      };
      if (h.standUp && this.seated) return this.standUp(h, () => say(I.lines, end));
      if (h.type === 'sit') return this.sit(I, end, h);
      if (h.type === 'kiss') return say(I.lines, () => this.kiss(I));
      if (h.type === 'photobooth') return this.photobooth(h, I, end);
      if (h.type === 'goto') return say(I.lines, () => this.changeScene(h.to));
      say(I.lines, end);                           // 'talk'
    },
    standUp(h, then) {                             // config 'standUp': both get up and walk over (e.g. to the bar counter to pay), Lara behind Tiago
      const def = this.scene.def, t = this.tiago, l = this.lara, x = h.standX ?? h.r.x + h.r.w / 2; let n = 0;
      this.seated = false; this.seating = true;
      t.place({ x: t.x, dir: Math.sign(x - t.x) || 1 }, def.ground); l.place({ x: l.x, dir: Math.sign(x - l.x) || 1 }, def.ground);
      const face = Math.sign((h.r.x + h.r.w / 2) - x) || -1;
      const arrive = () => { if (++n < 2) return; t.dir = face; l.dir = face; this.seating = false; then(); };
      t.walkTo(x, arrive); l.walkTo(clamp(x - face * 22, 8, this.scene.width - 8), arrive);
    },
    sit(I, end, h) {                                  // both walk to their seats, sit, then talk
      const def = this.scene.def, S = def.seats; let n = 0; this.seating = true;
      const arrive = () => {
        if (++n < 2) return;
        const face = Math.sign(S.lara.x - S.tiago.x) || 1;                           // seated, they face each other unless config.js says otherwise
        this.tiago.place({ dir: face, ...S.tiago, pose: 'sit' }, def.ground); this.lara.place({ dir: -face, ...S.lara, pose: 'sit' }, def.ground);
        this.seated = true; this.seating = false; if (h) this.shown.add(h.id); say(I.lines, end);   // sitting puts down what they carried
      };
      this.tiago.walkTo(S.tiago.x, arrive); this.lara.walkTo(S.lara.x, arrive);
    },
    async kiss(I) {                                // approach, kiss, then the "afterLines"
      const K = CONFIG.kiss; this.busy = true; this.kissAnim = { t: 0 };
      await wait((K.frames / K.fps + K.hold) * 1000);
      this.busy = false; say(I.afterLines, () => { this.kissAnim = null; });
    },
    tap(ms) {                                      // wait for a tap / click / key, but never longer than ms (the player cannot get stuck)
      return new Promise(res => {
        const done = () => { Clock.cancel(timer); Clock.cancel(arm); this.tapFn = null; res(); };
        const timer = Clock.after(ms, done), arm = Clock.after(700, () => { this.tapFn = done; });
      });
    },
    async photobooth(h, I, end) {                  // one flash -> the strip comes out with all 4 photos at once -> Lara's hat
      await new Promise(r => say(I.lines, r));
      this.busy = true; h.active = true; Sound.sfx('booth');
      await wait(600); flashEl.classList.add('on'); Sound.sfx('flash', 900); await wait(150); flashEl.classList.remove('on'); await wait(250);
      await this.assembleStrip(I.caption);
      await this.tap(6000); boothEl.hidden = true; h.active = false;
      if (I.afterLines && I.afterLines.length) { this.busy = false; await new Promise(r => say(I.afterLines, r)); }   // busy off: while it is on, clicks are ignored and only Enter works   // v7.0: "the photos are ready" line, before the hat
      await this.giveHat(story(this.scene.id, 'hat'), end);
    },
    async assembleStrip(caption) {                 // photo PNGs are drawn as they are (no scaling or cropping) into the frame's cut-outs
      const f = this.frameImg, ph = this.photos, win = this.windows.length === ph.length ? this.windows : null, gap = 4;
      const have = ph.filter(Boolean), total = have.reduce((n, p) => n + p.height, 0) + gap * Math.max(0, have.length - 1);
      const cw = f ? f.width : Math.max(8, ...have.map(p => p.width)) + 8, ch = f ? f.height : total + 8;
      stripCv.width = cw; stripCv.height = ch;
      const c = stripCv.getContext('2d'); c.imageSmoothingEnabled = false;
      const paint = n => {
        c.clearRect(0, 0, cw, ch);
        if (f && !win) c.drawImage(f, 0, 0);       // frame without 4 cut-outs: it goes behind, photos are stacked in the middle
        let y = Math.max(0, Math.round((ch - total) / 2));
        ph.forEach((p, i) => {
          if (!p) return;
          const r = win && win[i];
          if (i < n) c.drawImage(p, r ? r.x + Math.round((r.w - p.width) / 2) : Math.round((cw - p.width) / 2), r ? r.y + Math.round((r.h - p.height) / 2) : y);
          y += p.height + gap;
        });
        if (f && win) c.drawImage(f, 0, 0);        // cut-outs: the frame goes on top of the photos
      };
      boothCap.textContent = ''; boothEl.hidden = false;
      paint(ph.length);                            // all photos at once
      boothCap.textContent = caption || '';
    },
    hand(c) { return { x: c.x + c.dir * 0.12 * c.fw, y: c.y - 0.48 * c.fh }; },   // where a character's hand is, as a share of the sprite frame
    bagAt(c) { return { x: c.x - c.dir * 0.14 * c.fw, y: c.y - 0.5 * c.fh }; },   // where Tiago's bag hangs: slightly behind him, its bottom just above the ground
    async giveHat(I, end) {                        // Lara hands Tiago the hat; he puts it and the photo strip in his bag
      const C = this.carry, a = this.hand(this.lara), b = this.hand(this.tiago), g = this.bagAt(this.tiago), bag = this.bagImg;
      this.busy = false; await new Promise(r => say(I.lines, r)); this.busy = true;
      if (this.hatImg) await tween(0.9, u => { C.hatPos = { x: lerp(a.x, b.x, u), y: lerp(a.y, b.y, u) - 14 * Math.sin(Math.PI * u) }; });
      C.bag = true; await tween(0.45, u => { C.bagIn = u; });
      if (this.hatImg) {
        const m = g.y + (bag ? bag.height * 0.35 : 8) - this.hatImg.height / 2;
        await tween(0.4, u => { C.hatPos = { x: lerp(b.x, g.x - 2, u), y: lerp(b.y, m, u) }; }); C.hat = true; C.hatPos = null;
      }
      await tween(0.4, u => { C.photoIn = u; });
      this.busy = false; say(I.afterLines, end);
    },
    drawDebug() {                                  // ?scene=… or ?debug: hitboxes (green = clickable now, grey = done or locked), PNG bounds, ground, seats
      const { def, objs, hot, width } = this.scene, line = (x, y, w, h, c) => { ctx.strokeStyle = c; ctx.strokeRect(Math.round(x) + 0.5, Math.round(y) + 0.5, Math.max(0, Math.round(w) - 1), Math.max(0, Math.round(h) - 1)); };
      ctx.save(); ctx.lineWidth = 1; ctx.font = '6px monospace'; ctx.textBaseline = 'top';
      ctx.fillStyle = '#ffe28a'; ctx.fillRect(0, def.ground, width, 1);
      for (const o of objs) if (o.img) line(o.tx, o.ty, o.w, o.h, 'rgba(255,0,255,.8)');
      for (const h of hot) {
        const c = this.avail(h) ? '#3dff6e' : '#9a9a9a'; line(h.r.x, h.r.y, h.r.w, h.r.h, c);
        ctx.fillStyle = c; ctx.fillText(h.id, Math.round(h.r.x) + 2, Math.round(h.r.y) + 2);
        const sx = h.standX ?? h.r.x + h.r.w / 2; ctx.fillRect(Math.round(sx), def.ground - 4, 1, 4);
      }
      if (def.seats) for (const k of ['tiago', 'lara']) { ctx.fillStyle = '#ff9a3d'; ctx.fillRect(Math.round(def.seats[k].x) - 2, (def.seats[k].y ?? def.ground) - 1, 5, 1); }
      for (const c of [this.tiago, this.lara]) if (c.sheet) line(c.x - c.fw / 2, c.y - c.fh, c.fw, c.fh, 'rgba(255,255,255,.7)');
      ctx.restore();
    },
    click(wx, wy) {
      if (this.seating) return;
      const t = this.tiago, hs = this.hotAt(wx, wy);
      if (hs) {
        Sound.blip(780); hs.pressT = performance.now() / 1000 + 0.15;                  // click feedback, separate from hover
        const sc = this.scene;
        return this.seated ? this.run(hs) : t.walkTo(hs.standX ?? hs.r.x + hs.r.w / 2, () => { if (this.scene === sc && !this.busy) this.run(hs); });
      }
      const who = [this.lara, t].find(c => c.hit(wx, wy));
      if (who && who.lines.length) { Sound.blip(); return Dialogue.open([who.nextLine()]); }
      if (!this.seated) t.walkTo(clamp(wx, 12, this.scene.width - 12));
    },
    update(dt) {
      const t = this.tiago, l = this.lara, sw = this.scene.width;
      for (const c of [t, l]) c.talking = Dialogue.typing && Dialogue.speaker === c.def.name;
      if (this.kissAnim) this.kissAnim.t += dt;
      if (!this.seated && !this.seating) {         // Lara follows from her own side
        const gap = t.x - l.x;
        if (Math.abs(gap) > 34 || (l.target !== null && Math.abs(gap) > 26)) l.walkTo(clamp(t.x - Math.sign(gap) * 26, 8, sw - 8));
        else if (l.target === null) l.dir = gap >= 0 ? 1 : -1;
      }
      t.update(dt); l.update(dt);
      for (const p of this.scene.people) {         // passers-by walk back and forth between the two x of 'walk'
        const wk = p.npc.walk;
        if (wk && p.target === null && !p.wait) { p.next ^= 1; const to = wk[p.next]; p.wait = true; Clock.after(p.npc.pause ?? 600, () => { p.wait = false; p.walkTo(to); }); }
        p.update(dt);
      }
      this.camX += (clamp(t.x - W / 2, 0, sw - W) - this.camX) * Math.min(1, dt * 6);
    },
    draw() {
      const { bg, objs, hot } = this.scene, now = performance.now() / 1000;
      ctx.clearRect(0, 0, W, H);
      ctx.save(); ctx.translate(-Math.round(this.camX), 0);
      if (bg) ctx.drawImage(bg, 0, 0);
      const drawObj = o => {
        if (!o.img || (o.showWhen && !this.shown.has(o.showWhen))) return;
        const hs = hot.find(h => h.o === o), on = hs && (hs.active || (this.avail(hs) && hs === this.hover));
        const fx = on ? o.hover : '', press = hs && (hs.pressT || 0) > now ? 1 : 0;   // each object has its own hover effect
        const f = o.hover === 'frame' ? (fx ? 1 : 0) : Math.floor(now * (o.fps || 1) * (fx === 'blink' ? 4 : 1)) % o.n;   // 'frame' objects only light up on hover
        ctx.save(); ctx.translate(Math.round(o.tx), Math.round(o.ty) + press - (fx === 'nudge' ? 1 : 0));
        if (o.flip) { ctx.translate(o.w, 0); ctx.scale(-1, 1); }
        let dw = o.w;
        if (fx === 'open') { ctx.fillStyle = '#ffe28a'; ctx.globalAlpha = 0.55; ctx.fillRect(0, 0, o.w, o.h); ctx.globalAlpha = 1; dw = o.w * 0.55; }
        ctx.drawImage(o.img, f * o.w, 0, o.w, o.h, 0, 0, dw, o.h);
        if (fx === 'steam') for (let i = 0; i < 3; i++) {
          const u = (now * 1.5 + i / 3) % 1; ctx.globalAlpha = 0.7 * (1 - u); ctx.fillStyle = '#fff';
          ctx.fillRect(Math.round(o.w / 2 - 3 + i * 3 + Math.sin(now * 5 + i)), Math.round(-3 - u * 10), 2, 2);
        }
        ctx.restore();
      };
      const ppl = this.scene.people;
      ppl.filter(p => p.npc.layer !== 'mid').forEach(p => p.draw());
      objs.filter(o => !o.front).forEach(drawObj);
      ppl.filter(p => p.npc.layer === 'mid').forEach(p => p.draw());
      if (this.kissAnim) {
        const K = CONFIG.kiss, img = this.kissImg;
        if (img) {
          const kw = img.width / K.frames, f = Math.min(K.frames - 1, Math.floor(this.kissAnim.t * K.fps));
          ctx.drawImage(img, f * kw, 0, kw, img.height, Math.round(K.x - kw / 2), K.y - img.height, kw, img.height);
        }
      } else { this.lara.draw(); this.tiago.draw(); }
      objs.filter(o => o.front).forEach(drawObj);
      const C = this.carry;                                                         // Lara's hat in flight, then Tiago's bag (hat + photo strip inside)
      if (C.hatPos && this.hatImg) ctx.drawImage(this.hatImg, Math.round(C.hatPos.x - this.hatImg.width / 2), Math.round(C.hatPos.y - this.hatImg.height / 2));
      if (C.bag) { const p = this.bagAt(this.tiago); drawCarry(ctx, p.x, p.y, C, now); }
      if (DEBUG.boxes) this.drawDebug();
      const ready = !Dialogue.active && !this.busy && !this.seating;
      if (ready && this.arrow) for (const h of hot) {                               // interaction arrow (red): floats while the interaction is available
        if (!this.avail(h) || h === this.hover) continue;
        ctx.drawImage(this.arrow, Math.round(h.r.x + h.r.w / 2 - this.arrow.width / 2), Math.round(h.r.y - this.arrow.height - 3 + Math.sin(now * 4) * 1.5));
      }
      ctx.restore();
      const hv = this.hover;                                                         // hovering swaps the arrow for a small label
      const label = ready && hv && this.avail(hv) ? story(this.scene.id, hv.id).label : '';
      tip.hidden = !label;
      Dialogue.place();
      if (DEBUG.boxes && this.mouse) {                                              // pointer position in scene pixels, to check positions
        ctx.save(); ctx.font = '6px monospace'; ctx.fillStyle = '#000'; ctx.fillRect(2, H - 10, 64, 8); ctx.fillStyle = '#3dff6e';
        ctx.fillText(`${this.scene.id} ${Math.round(this.mouse[0])},${Math.round(this.mouse[1])}`, 3, H - 9); ctx.restore();
      }
      if (label) { tip.textContent = label; tip.style.left = Math.round(hv.r.x + hv.r.w / 2 - this.camX) + 'px'; tip.style.top = Math.max(2, Math.round(hv.r.y - 16)) + 'px'; }
    },
  };

  /* ---------- Input: pointer (mouse + touch) and keyboard ---------- */
  const toWorld = e => { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) * W / r.width + Game.camX, (e.clientY - r.top) * H / r.height]; };
  stage.addEventListener('pointerdown', e => {
    if (e.target.closest('button') || Game.paused) return;
    if (Game.tapFn) return Game.tapFn();
    if (Game.busy) return;
    if (!$('#ending').hidden) return Game.endNext();
    if (Dialogue.active) return Dialogue.next();
    if (Game.scene) Game.click(...toWorld(e));
  });
  stage.addEventListener('pointermove', e => {
    if (Game.scene) Game.mouse = toWorld(e);
    if (e.pointerType !== 'mouse' || !Game.scene || Game.paused) return;
    Game.hover = Game.hotAt(...toWorld(e)) || null; stage.style.cursor = Game.hover ? 'pointer' : 'default';
  });
  function setPause(on) {                         // pausing stops the game clock: timed moments wait too
    Game.paused = on; pauseEl.hidden = !on;
    const f = document.activeElement; if (f && f !== document.body && f.blur) f.blur();   // a clicked II / menu button must not keep the keyboard: Space reads on
  }       // pausing stops the game clock: timed moments wait too
  addEventListener('keydown', e => {
    if (e.target.closest && e.target.closest('button') && (e.key === ' ' || e.key === 'Enter')) return;   // a focused button handles its own key
    if ((e.key === ' ' || e.key === 'Enter') && Game.tapFn && !Game.paused) { e.preventDefault(); Game.tapFn(); }
    else if ((e.key === ' ' || e.key === 'Enter') && Dialogue.active && !Game.paused) { e.preventDefault(); Dialogue.next(); }
    else if ((e.key === ' ' || e.key === 'Enter') && !$('#ending').hidden && !Game.busy) { e.preventDefault(); Game.endNext(); }
    if (e.key === 'Escape' && Game.scene) setPause(!Game.paused);
    if ((e.key === 'h' || e.key === 'H') && (DEBUG.scene || params.has('debug'))) DEBUG.boxes = !DEBUG.boxes;
  });
  addEventListener('pointerdown', () => Sound.kick(), true);                     // any tap brings back sound that iOS stopped
  document.addEventListener('visibilitychange', () => {                          // tab hidden / phone locked / app switched
    if (document.hidden) { if (Game.scene && !Game.paused) setPause(true); Sound.sleep(); } else Sound.wake();
  });

  /* ---------- Menus and boot ---------- */
  const label = (sel, txt) => { $(sel).textContent = txt; };
  $('#end-art').src = CONFIG.ending.art;
  for (let i = 0; i < 10; i++) {
    const h = new Image(); h.src = CONFIG.ui.heart;
    h.style.cssText = `left:${8 + i * 30}px;animation-delay:${(i * 0.7) % 4}s`; $('#hearts').append(h);
  }
  $('#pause-btn').onclick = () => setPause(true);
  $('#resume').onclick = () => setPause(false);
  $('#restart').onclick = () => location.reload();
  tapOnly($('#again'), () => location.reload());
  Sound.restore();
  const soundLabel = () => { soundBtn.textContent = Sound.on ? Story.ui.soundOn : Story.ui.soundOff; };
  soundBtn.onclick = () => { Sound.setOn(!Sound.on); soundLabel(); };
  for (const k of ['music', 'ambient']) {
    const r = $('#vol-' + k); r.value = Math.round(Sound.vol[k] * 100); r.oninput = () => Sound.setVol(k, r.value / 100);
  }
  tapOnly(continueBtn, () => {
    if (Game.busy || continueBtn.hidden) return;
    Sound.blip(660); const n = CONFIG.scenes[Game.scene.id].next;
    if (n === '@ending') Game.ending(); else Game.changeScene(n);
  });
  stage.addEventListener('pointerleave', () => { Game.hover = null; });

  const storyReady = fetch('story.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(s => {
    Story = s; const U = s.ui;
    label('#t-title', U.title); label('#t-sub', U.subtitle); label('#start', U.start); label('#pause h2', U.paused); label('#rotate', U.rotate);
    label('#resume', U.resume); label('#restart', U.restart); label('#again', U.again); soundLabel();
    label('#lbl-music', U.music ?? 'Music'); label('#lbl-ambient', U.ambient ?? 'Ambient');
    label('#end-msg', s.ending.message); label('#end-sign', s.ending.sign);
  });
  storyReady.catch(e => { label('#t-sub', 'Problema no story.json: ' + e.message + ' (abre o jogo através de um servidor web, ver README)'); $('#start').disabled = true; });
  /* Loading screen: every PNG is loaded before Start appears, so scenes never pop in (audio streams when it plays) */
  const pngs = new Set();
  (function walk(o) {
    for (const [k, v] of Object.entries(o)) {
      if (k === 'photobooth') continue;                                          // its file names are relative to its dir, added below
      if (typeof v === 'string' && /\.png$/i.test(v)) pngs.add(v); else if (v && typeof v === 'object') walk(v);
    }
  })(CONFIG);
  { const P = CONFIG.photobooth; for (const f of [P.frame, ...P.photos]) pngs.add(P.dir + f); }
  let loaded = 0; const bar = $('#load-bar i');
  const preload = Promise.all([...pngs].map(src => loadImage(src).then(() => { bar.style.width = Math.round(++loaded / pngs.size * 100) + '%'; })));
  storyReady.then(() => label('#load-text', Story.ui.loading ?? 'Loading…'), () => {});
  const ready = Promise.all([storyReady, preload, Game.init()]).then(() => {
    Game.tiago.lines = parse(Story.characters?.tiago); Game.lara.lines = parse(Story.characters?.lara);
    $('#loading').hidden = true; $('#start').hidden = false;
    if (DEBUG.scene) label('#t-sub', `Debug: ${DEBUG.scene}${DEBUG.scene === 'ending' || CONFIG.scenes[DEBUG.scene] ? '' : ' (unknown scene: normal start)'} · H = hitboxes`);
  });
  ready.catch(() => { $('#loading').hidden = true; $('#start').hidden = false; });
  $('#start').onclick = async () => {
    $('#start').disabled = true; Sound.unlock(); Sound.blip(660);
    await ready;
    if (DEBUG.scene === 'ending') {                // debug: the final screen with the bag, hat and photo strip
      $('#title').hidden = true; await Game.assembleStrip(''); boothEl.hidden = true;
      Object.assign(Game.carry, { bag: true, hat: true, bagIn: 1, photoIn: 1 });
      Sound.scene(CONFIG.scenes.kissBar.audio); return Game.ending();
    }
    Game.changeScene(CONFIG.scenes[DEBUG.scene] ? DEBUG.scene : CONFIG.start, true);
  };

  let last = performance.now();
  (function frame(now) {
    if (!Game.paused) Clock.advance(Math.min(0.25, (now - last) / 1000));      // game time: frozen while paused
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    if (Game.scene) { if (!Game.paused) Game.update(dt); Game.draw(); }
    requestAnimationFrame(frame);
  })(last);
  Game.sound = Sound; Game.dialogue = Dialogue; window.game = Game;                             // debug handle (browser console)
})();
