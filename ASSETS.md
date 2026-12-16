# Asset reference

Replace any PNG with a file **of the same name** and the game uses it: no code or config edits. Use transparent PNGs (except full backgrounds) with hard pixel edges.
Sizes below are the placeholder sizes. The engine reads each image's real size, so redrawn art can be larger or smaller, except where a fixed layout is noted.

## Characters (`Assets/Characters/`): fixed 4×4 grid

`tiago.png`, `lara.png`: default 128×172 = **4 columns × 4 rows** (frame = image ÷ grid, default 32×43; any size works if the grid stays 4×4).

**Lara's jumper changes with the chapter (v7.1).** `lara.png` is the **chapter 1** drawing (red jumper). The game recolours her strongly-red pixels for chapter 2 (blue) and chapter 3 (dark navy, almost black), keeping the three tones (light / mid / shadow), so you only redraw `lara.png`. The colours are in `config.js` (`jumper`). The pictures that only exist in chapter 3 (`Animations/kiss.png`, `Scenes/ending.png`, the four `Photobooth/photo-0X.png`) are drawn with the dark navy jumper by hand.
All frames face **right**, feet touch the bottom of the frame, body centred horizontally. Walking left is mirrored automatically.

| Row | Animation | Frames used (from the left) | fps |
|-----|-----------|-----------------------------|-----|
| 1 | idle | 2 | 2 |
| 2 | walk | 4 | 8 |
| 3 | sit | 1 | – |
| 4 | talk | 2 | 5 |

Seated characters use `sit` and face each other (in the café and on the church steps alike).

## Animations (`Assets/Animations/`)

| File | Default | Layout |
|------|---------|--------|
| `kiss.png` | 192×52 | **3 frames in a row** (apart → closer → kiss); drawn bottom-centred on the table |

## Scenes (`Assets/Scenes/`): height 180, width free

A scene is as wide as its image: **320 = one screen**, wider = scrolls. Backgrounds must not contain the separate objects below. The ground line is y=150.

Since v6 the café, station, Chiado/church, Bairro Alto and Terreiro do Paço pictures are drawn after the real places (`tools/art/draw_location_scenes.py`, which writes to a separate folder and never touches `Assets/`). They are still placeholders: replace any of them with your own art of the same name.

| File | Default | Scene |
|------|---------|-------|
| `cafe-exterior.png` | 480×180 | Ch.1 Copenhagen Coffee Lab, Rua de S. Paulo 62 (drawn from Tiago's Street View photo) |
| `cafe-interior.png` | 320×180 | Ch.1 inside Copenhagen Coffee Lab (white walls, light wood; layout guessed) |
| `cais-do-sodre.png` | 480×180 | Ch.1 Cais do Sodré station (Art Deco front after descriptions; colours and clock guessed) |
| `chiado-church.png` | 480×180 | Ch.2 Chiado street with the chestnut vendor, then the steps of Igreja de São Nicolau (sitting surface at y≈134; keep the steps where they are) |
| `bairro-alto-bar.png` | 320×180 | Ch.2 RAW Culture Art Bar, Rua do Norte 90 (from Tiago's photo; the couple sit on the black sofa on the right, seat top y≈136) |
| `terreiro-do-paco.png` | 480×180 | Ch.2 (before the Bairro Alto bar) Terreiro do Paço at Christmas: yellow arcades, Arco da Rua Augusta, statue of King José I |
| `first-kiss-bar.png` | 320×180 | Ch.3 Machimbombo bar (kiss, photobooth), from Tiago's photos: pink room, disco ball, blue velvet banquettes |
| `ending.png` | 320×180 | final screen (the text panel covers at most the bottom 115px; a longer message is shown in pages instead of growing upwards) |

## Objects (`Assets/Objects/`)

Each object is placed by the engine at a fixed spot, **anchored bottom-centre**, so a different size grows from the same spot.

| File | Default | Hover effect | Notes |
|------|---------|--------------|-------|
| `cafe-door.png` | 22×46 | swings open | |
| `cafe-window.png` | 34×26 | – | used twice |
| `street-lamp.png` | 16×56 | – | |
| `table.png` | 30×24 | lifts slightly | drawn in front of the couple |
| `chair.png` | 14×26 | – | faces right; mirrored for Lara |
| `stool.png` | 14×12 | – | pink stool in the Ch.3 bar (the couple sit on it; keep the top at the same height) |
| `bar-table.png` | 30×24 | lifts slightly | round table in the Ch.3 bar, drawn in front of the couple |
| `counter.png` | 90×36 | lifts slightly | café counter |
| `sideboard.png` | 90×36 | lifts slightly | dark wooden sideboard in the Bairro Alto bar (RAW Culture) |
| `glass-table.png` | 34×13 | – | low glass table in front of the sofa (Bairro Alto bar); the drinks stand on it |
| `galao.png` | 5×9 | – | a galão: carried in the hand from the café counter, then shown twice on the table once they sit |
| `chestnut-cone.png` | 7×9 | – | the chestnuts Tiago carries from the vendor to the church steps |
| `bottles.png` | 40×20 | – | |
| `drinks.png` | 20×8 | – | |
| `vendor.png` | 40×44 | steam | chestnut vendor |
| `chestnuts.png` | 14×12 | steam | appears on the steps after sitting |
| `station-entrance.png` | 56×60 | – | |
| `station-sign.png` | 70×16 | – | |
| `christmas-tree.png` | 128×110 | lights blink faster | **2 frames side by side** (64×110 each) |
| `christmas-lights.png` | 120×16 | – | used twice |
| `photobooth.png` | 80×70 | indicator light turns on | **2 frames side by side**: off, on (40×70 each). Shows "off" until hovered; "on" while hovered and while the photobooth runs |
| `hat.png` | 20×10 | – | Lara's gift. Neutral grey placeholder: design it freely |
| `bag.png` | 16×20 | – | the bag Tiago carries (hangs just behind him; its top edge is where the hat and photo strip peek out). Neutral placeholder |

## UI (`Assets/UI/`)

| File | Default | Notes |
|------|---------|-------|
| `box.png` | 24×24 | narration box and panels, 9-slice: keep an **8px** border |
| `bubble.png` | 24×24 | speech bubble for Tiago's and Lara's lines, 9-slice: keep an **8px** border (corners stay as drawn, the middle stretches). The text is dark, so keep the inside **light** |
| `bubble-tail.png` | 9×6 | the bubble's tail, **pointing down** at the speaker. Its **top 2 pixel rows are drawn over the bubble's bottom edge**: paint them in the bubble's inside colour so the outline opens where the tail joins (see the placeholder) |
| `button.png` | 16×16 | buttons and labels, 9-slice: keep a **4px** border |
| `arrow.png` | 9×5 | the interaction arrow (red with a dark outline since v6.5, so it shows on every background) |
| `heart.png` | 9×8 | floating hearts on the final screen |

**Speech bubbles:** a line that starts with `Tiago:` or `Lara:` appears in a bubble just above that character's head, with the tail pointing at them. The bubble is as wide as its text (up to 220px), stays inside the screen near the edges (the tail slides along to keep pointing at the speaker) and follows the characters when the scene scrolls. A bubble page shows about five lines; longer text is split into pages automatically. Narration (no name) still uses `box.png` at the top of the screen.

## Photobooth (`Assets/Photobooth/`): five independent PNGs

| File | Default | What it is |
|------|---------|------------|
| `photo-01.png` … `photo-04.png` | 96×72 each (v6.9: the game's Tiago and Lara in the poses of the real strip, drawn at 48×36 and doubled; placeholder was 40×32) | the four photographs, in the order they are taken. Any size, they need not match each other |
| `photo-strip-frame.png` | 56×170 | the keepsake strip that the photos are assembled into |

How it plays: flash → `photo-01` appears on its own (enlarged by a whole number to fill the screen, so it stays crisp) → flash → `photo-02` … → the four photos are then placed into the strip one after another.
**The photos are never scaled, cropped or altered**: they are drawn into the strip pixel for pixel.

**Strip frame rule (this is what makes it work without any configuration):** make **four fully transparent rectangular cut-outs** in `photo-strip-frame.png`, one per photo. The game finds them by itself (top to bottom), centres each photo in its cut-out and draws the frame **on top** of the photos. The current frame (v6.9, 112×340) has 96×72 cut-outs at x=8, y=8, 88, 168, 248 (the placeholder had 40×32). The strip is shown at most 168px tall on the 320×180 stage, so this 340px frame is drawn at half size. The photos are drawn at 48×36 and saved doubled, so their pixels are the same size as the characters' pixels in the game. A photo larger than its cut-out is hidden by the frame art around it, so draw the photos at most as large as the cut-outs. The outer area of the frame can be transparent too (cut-outs touching the image edge are ignored).
If the frame does not have exactly four cut-outs, the game draws the frame **behind** and stacks the photos in the middle of it, 4px apart. If a photo file is missing it is skipped.

## Hat and bag (`Assets/Objects/hat.png`, `bag.png`)

After the photobooth, Lara hands Tiago the hat (it flies in an arc between her hand and his), the bag appears just behind him, the hat drops into it and the photo strip slides in (shown as a small copy of the strip, about 40% of the bag's width). The bag is never part of Tiago's sprite. The engine places everything relative to the sizes of the PNGs, so redrawn art of another size works:
- The **bag hangs from the top-centre of `bag.png`**, slightly behind Tiago: 14% of his frame width behind his centre, 50% of his frame height above his feet (so its bottom is just above the ground). The hat travels from Lara's hand to his hand (12% in front of his centre, 48% up) and then into the bag.
- The **hat and the photo strip are drawn behind the bag**, with their lower part hidden by it: the hat's bottom sits 35% down the bag, the strip's bottom 60% down. Keep the bag's opening near its top edge so the contents look like they come out of it.
- The bag is shown on Tiago in the bar after the hat moment and again on the final screen.

**Final screen:** the bag is drawn on top of `Scenes/ending.png` at a default spot behind Tiago in the placeholder art (148, 42 on the 320×180 image). If you redraw the ending, mark the spot **without editing any code**: paint **one single opaque pixel of exactly #FF00FF** (magenta) in `ending.png` where the top-centre of the bag should hang. The game finds it, hangs the bag there, and paints the marker pixel over with its neighbour so it never shows. No marker = default spot.

## Audio (`Assets/Audio/`)

**Format:** MP3 (the safest choice for every desktop and phone browser; AAC `.m4a` or Ogg also play in most, but then the file name in `config.js` would have to change, so keep the names below). Stereo or mono, 96–128 kbps is plenty. Replace a file with another **of the same name** and nothing else changes.
**Music and ambience loop**, so make them loop-friendly (no fade-out at the end). Mind the file size: they stream, but players on mobile data download them.
The files shipped here are **original music, ambience and effects made for this game**: synthesized from scratch by a script (`tools/music/make_music.py`), with no samples, recordings or existing melodies, so there is no copyright or licence to worry about. The moods were guessed from the place names only (gentle and warm, nothing loud); replace any file you do not like with your own of the same name. Music loops are 58–91 seconds, ambience loops 36–40 seconds, and the end of each joins its start. All 14 files together are about 8 MB. A missing or broken file is skipped (the layer simply fades out). Large MP3s are fine: they play while they download, and locking the phone while one is still loading does not lose it. Loudness is balanced by the engine (music at 50%, ambience at 30%, effects at 60%); the pause menu has Music and Ambient sliders and a Sound on/off switch (the settings are remembered on the device).

| File | Where it plays | Kind |
|------|----------------|------|
| `street-music.mp3`, `street-ambient.mp3` | outside the café, Cais do Sodré station, Chiado street with the chestnut vendor (one continuous track across these three scenes: it pauses inside the café and carries on where it stopped at the station, then keeps playing into Chiado) | gentle music + street ambience |
| `cafe-music.mp3`, `cafe-ambient.mp3` | inside the café | soft music + cups, distant conversations |
| `church-music.mp3`, `church-ambient.mp3` | after the couple sit on the steps of Igreja de São Nicolau | very subtle, peaceful music + quiet outdoor ambience |
| `bar-music.mp3`, `bar-ambient.mp3` | Bairro Alto bar | relaxed, slightly livelier music + bar ambience |
| `christmas-music.mp3`, `christmas-ambient.mp3` | Terreiro do Paço, the Christmas tree | warm Christmas-inspired music + square ambience |
| `romantic-music.mp3`, `romantic-ambient.mp3` | the second bar: first kiss, photobooth, hat, and the final screen | romantic, calm music + soft bar ambience |
| `camera-flash.mp3` | each of the four flashes in the photobooth | short effect (under 1 s) |
| `photobooth-start.mp3` | when the photobooth starts | short effect (under 2 s) |

Scene changes **crossfade** over 1.5 seconds. The photobooth does **not** touch the music: the second bar's music keeps playing, only the two effects are added. If the two effect files are silent or missing, the game plays a small generated beep for each flash instead. Audio only starts after the Start button is pressed (browsers do not allow it earlier). On iPhone the game asks for "playback" audio (iOS 17 and later), so sound should play even with the silent switch on; this has not been tried on a real iPhone yet. Sound stops while the tab is hidden or the phone is locked and comes back afterwards (on iPhone possibly after one tap).

## The music generator (optional)

`tools/music/make_music.py` made the shipped audio. It is only for rebuilding or tweaking it: the game never runs it. `python3 tools/music/make_music.py` writes into `tools/music/output/` (needs numpy and ffmpeg) and **never overwrites a file**: an existing file is skipped. To use a file it made, copy it over the one with the same name in `Assets/Audio/`. See `tools/music/README.md`.

## Regenerating placeholders (optional)

`python3 tools/make_placeholders.py` only ever creates files that are **missing** (a missing MP3 comes back as a silent placeholder, not as the music). It has no option to overwrite: a file that already exists (your artwork or your audio) is never touched, under any circumstances. To get a placeholder back, delete that one file and run it again. It needs Pillow (`pip install pillow`) and never creates the character sheets, only reads your `tiago.png` and `lara.png` (any size, 4×4 grid) to build the placeholder kiss animation and ending art.

## Grid guides and the check tool

`templates/` has a guide PNG for every file with a fixed layout (character sheets, frame strips, photo-strip frame, 9-slice UI, scenes, ending). See README.md. After replacing files, run `python3 tools/check_project.py`: it checks every rule on this page that a script can check, and never changes a file.
