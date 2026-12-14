# Our Little Story ❤️

A small pixel-art browser story. HTML5 + CSS3 + vanilla JavaScript, no dependencies.

## Running it

The text is loaded from `story.json`, so the game must be served over HTTP (double-clicking `index.html` shows an error on the title screen):

- **Locally:** run `python3 -m http.server` in this folder, then open `http://localhost:8000`.
- **GitHub Pages:** push the folder, then Settings → Pages → `main` branch root.

Esc or the **II** button opens the pause menu (Resume, Sound on/off, Music and Ambient volume sliders, Restart) at any moment. Pausing really stops the game: the kiss, the photobooth flashes, the photo strip and the hat moment all wait until Resume. Landscape is best on phones.

While loading, the title screen shows a loading bar; Start appears once every picture is loaded. If one picture stops arriving (a bad connection), the game waits 12 seconds without progress, then shows Start anyway and draws that picture as missing until it arrives. When the tab is hidden, the phone is locked or another app is opened, the sound stops and the game pauses; when you come back the sound returns (on iPhone it may need one tap), and Resume carries on. This also works when the phone is locked while a scene's music is still downloading: the music starts once you are back. Turning a phone between landscape and portrait in the middle of the game re-fits the picture.

## What you edit

| You want to… | Edit |
|--------------|------|
| Change artwork (including the four photobooth photos, the photo-strip frame, the hat, the bag and the speech bubble) | replace the PNG in `Assets/` with the **same filename** (specs in [ASSETS.md](ASSETS.md)) |
| Add music, ambience and sound effects | replace the MP3 in `Assets/Audio/` with the **same filename** (list in [ASSETS.md](ASSETS.md)); the shipped ones are original music made for this game (see `tools/music/`) |
| Change or add dialogue, labels, chapter titles, ending message | `story.json` only |
| Anything else (mechanics, positions, new interactions) | `config.js` / `script.js`: not meant for you to edit |

## story.json

```json
"cafeInterior": {
  "intro": ["Inside the café."],
  "interactions": {
    "counter": { "label": "Order drinks", "lines": ["At the counter, they order.", "Lara: A latte, please.", "Tiago: A galão for me."] }
  },
  "continue": "Leave the café ▶"
}
```

- A **line** is a string. Only lines starting with `Tiago:` or `Lara:` make that character speak **in a speech bubble above their head**; every other line is narration, shown in the box at the top, including lines like `Lisboa: dezembro…` or `19h30: …` (they are shown exactly as written). `\n` is a line break.
- Add, remove or reorder lines freely (keep commas between them). Long text splits into pages by itself, measured on screen: a bubble page holds up to five lines, a narration page up to three. A blank line (`\n\n`) always starts a new page. A single very long word (a long laugh, for example) is broken onto the next line rather than sticking out of the bubble.
- The `ending` `message` can be as long as you like: if it does not fit above the picture it is shown in pages (tap for the next one, ▼), and the signature and **Play again** appear with the last page.
- `label` is the small hover text, `lines` plays on click, `intro` plays when the scene starts, `continue` is the text of the button that moves on.
- Interactions off the main path (lamp, station sign, church, Christmas lights, bar counter) are **optional**: the story continues without them, and you can add lines to any of them.
- `kiss` also has `afterLines` (after the animation). `photobooth` has a `caption` (beside the photo strip). `hat` (in `kissBar`) is not clickable: it is the short moment after the photobooth where Lara gives Tiago the hat (`lines`), followed by `afterLines`.
- `ui` also holds the pause-menu words, including `music` and `ambient` (the slider labels), and `loading` (the word above the loading bar).
- A broken `story.json` (missing comma or quote) shows a message on the title screen. `tools/check_project.py` (below) tells you the exact line.

## After replacing art, audio or text: run the check

```
python3 tools/check_project.py
```

It only reads files (it never changes anything) and needs nothing but Python 3. It lists **problems** (fix these) and **warnings** (check these): missing files, names that differ only in upper/lower case (GitHub Pages is case-sensitive, a Mac is not), PNGs the game does not use (usually a misspelt name), character sheets that do not split into the 4×4 grid, empty or floating frames, frame strips that do not divide evenly, a photo-strip frame without exactly four cut-outs, photos bigger than their cut-out, more than one #FF00FF marker in the ending art, audio that is not really MP3, a broken `story.json` with its line number, and `story.json` keys that match nothing in the game.

## Testing one scene: the debug link

Add `?scene=` and a scene id to the address, for example `http://localhost:8000/?scene=kissBar`. Start then goes straight to that scene, with **hitboxes** drawn: green = clickable now, grey = done or still locked, magenta = each PNG's edges, yellow = the ground line (y=150), small ticks = where Tiago stands to use an object, orange = seats, white = the characters' frames. The pointer position (in scene pixels) shows in the bottom-left corner. Press **H** to hide or show the boxes. Scene ids (in playing order): `cafeExterior`, `cafeInterior`, `station`, `chiado`, `terreiro`, `bairroBar`, `kissBar`, and `ending` (the final screen with the bag, hat and photo strip). `?debug` alone plays the whole game with the boxes. Without `?scene` the game is unchanged.

## Grid guides for drawing

`tools/art/draw_location_scenes.py <folder>` redraws the v6 location pictures (café outside and inside, Cais do Sodré, Chiado and the church, the Bairro Alto bar, Terreiro do Paço, plus the café door, café window, counter, chestnut cart, station sign and entrance, and the Christmas tree) into that folder. It never writes into `Assets/`, so your own art is safe.

`templates/` holds guide PNGs at the exact placeholder sizes: the character sheet (4×4, used cells white, unused grey, red = the row the feet stand on, yellow = centre), the kiss, Christmas tree and photobooth frame strips, the photo-strip frame (magenta = the four cut-outs that must stay fully transparent), the 9-slice borders of the box, bubble and button, the scenes (ground line, one-screen width, HUD band) and the ending (grey = the area the text panel may cover, dot = the default bag spot). Put a guide on a layer under your drawing and hide it before exporting. The game never reads this folder. `python3 tools/make_templates.py` recreates a missing guide (never overwrites).

## Interactions

The red arrow floats over whatever you can click right now and disappears once it is done. With a mouse, hovering swaps the arrow for a small label and the object reacts in its own way (door swings open, chestnuts steam, tree lights blink, photobooth light turns on, tables lift). On touch screens everything works by tapping; hover is never required.

Dependencies on the main path: the café table needs the order first; the steps need the chestnut vendor; the kiss needs the bar talk; the photobooth needs the kiss.

## Adding more to the story

**Only `story.json` (no code):**
- change, add, remove or reorder any line, label, intro, chapter title, button text, the photobooth caption, the hat moment and the ending message;
- add as many lines as you like to **any existing interaction** (the optional ones too: lamp, station sign, church, Christmas lights, bar counters). Long text is split into pages automatically, `\n` is a line break.

**Needs a small code edit** (ask me, or copy an existing line in `config.js`):
- a **new clickable object**: a PNG in `Assets/Objects/`, one line in the scene's `objects` and one line in its `hotspots` in `config.js` (copy the `lamp` ones), plus an entry with the same id in `story.json` under that scene's `interactions`. If the text is missing, the game logs a warning in the browser console and the click shows no text, but still counts: the object's arrow disappears, a `goto` still changes scene and an object that unlocks Continue still shows it;
- a **new scene**: a background PNG, a scene entry in `config.js` and a `scenes` entry in `story.json`;
- a **new kind of interaction** (beyond `talk`, `goto`, `sit`, `kiss`, `photobooth`): a few lines in `script.js`;
- different **music for a different place**: one `audio` line in that scene (or hotspot) in `config.js`.
