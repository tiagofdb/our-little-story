/* config.js — TECHNICAL setup for the engine (asset paths, scene layout, interaction rules).
   You never need to edit this to replace artwork or change text: use the PNGs in Assets/ and story.json.
   Objects are placed by x = horizontal centre, y = bottom edge, so redrawn art of any size still sits correctly. */
const CONFIG = {
  width: 320, height: 180,
  ui: { box: 'Assets/UI/box.png', button: 'Assets/UI/button.png', arrow: 'Assets/UI/arrow.png', heart: 'Assets/UI/heart.png',
        bubble: 'Assets/UI/bubble.png', tail: 'Assets/UI/bubble-tail.png' },   // bubble + tail = speech bubbles when Tiago or Lara speaks
  audio: { dir: 'Assets/Audio/', sfx: { flash: 'camera-flash.mp3', booth: 'photobooth-start.mp3' } },   // music/ambience are set per scene

  /* Spritesheets are a 4x4 grid (frame size = image size / grid, so any resolution works). */
  sheet: { cols: 4, rows: 4 },
  characters: {
    tiago: { name: 'Tiago', src: 'Assets/Characters/tiago.png', speed: 60 },
    lara: { name: 'Lara', src: 'Assets/Characters/lara.png', speed: 60,
      // Lara's jumper per chapter. lara.png keeps the chapter-1 (red) jumper; the game recolours its strongly-red pixels for the other chapters,
      // keeping the three tones (light / mid / shadow). Chapter 2 = blue, chapter 3 = dark navy, almost black (Tiago, 16 Dec).
      jumper: { '2': { light: [84, 130, 220], mid: [56, 104, 196], shadow: [36, 68, 140] },
                '3': { light: [44, 58, 112], mid: [26, 36, 80], shadow: [14, 20, 50] } } },
  },
  animations: { idle: { row: 0, frames: 2, fps: 2 }, walk: { row: 1, frames: 4, fps: 8 }, sit: { row: 2, frames: 1, fps: 1 }, talk: { row: 3, frames: 2, fps: 5 } },
  kiss: { src: 'Assets/Animations/kiss.png', frames: 3, fps: 1, hold: 1.5, x: 160, y: 150 },   // x = centre, y = bottom
  photobooth: { dir: 'Assets/Photobooth/', frame: 'photo-strip-frame.png', photos: ['photo-01.png', 'photo-02.png', 'photo-03.png', 'photo-04.png'] },
  carry: { hat: 'Assets/Objects/hat.png', bag: 'Assets/Objects/bag.png' },   // Lara's gift, carried by Tiago in the bag
  ending: { art: 'Assets/Scenes/ending.png', carry: { x: 148, y: 42 } },   // carry = where the bag hangs on the 320x180 art (default; a #FF00FF marker pixel in the PNG overrides it)
  npcSpeakers: ['Vendedor', 'Bartender'],   // v7.0: "Vendedor: ..." / "Bartender: ..." lines show in the dialogue box with that name (only Tiago and Lara get speech bubbles)
  start: 'cafeExterior',

  /* Scene: background (width = image width), ground, spawn, seats (for 'sit'), next (Continue button target),
     objects {id, src, x, y, frames?, fps?, flip?, front?, showWhen?, hover?}
       hover: open | frame (2nd frame) | blink (faster animation) | steam | nudge
     hotspots {id, obj | x,y,w,h, standX?, needs?, unlock?, audio?, hold?, type, to?}   (audio = switches the music when the interaction runs; hold = {tiago, lara} pictures they carry in the hand afterwards, put down when they sit)  — the red arrow shows while available
       type: talk | goto | sit | kiss | photobooth. Texts come from story.json (scenes.<scene>.interactions.<id>).
       standUp: true = if they are seated, both get up and walk to standX first (e.g. to pay at the counter)
     people {id?, src (4x4 sheet like Tiago's), x, y?, dir?, pose?, walk?: [x1, x2], speed?, layer?}: other people, not clickable.
       walk = they stroll back and forth; layer 'back' (default) = behind the objects (behind a counter), 'mid' = in front of them
     delivery {by, to, show, hold?, face?}: after the intro, person 'by' walks to x 'to' carrying 'hold', then objects with showWhen = 'show' appear */
  scenes: {
    cafeExterior: {
      chapter: '1', background: 'Assets/Scenes/cafe-exterior.png', audio: { music: 'street-music.mp3', ambient: 'street-ambient.mp3' }, ground: 150,
      spawn: { tiago: { x: 70 }, lara: { x: 44 } },
      objects: [
        { id: 'win1', src: 'Assets/Objects/cafe-window.png', x: 273, y: 134 }, { id: 'win2', src: 'Assets/Objects/cafe-window.png', x: 343, y: 134 },
        { id: 'door', src: 'Assets/Objects/cafe-door.png', x: 307, y: 150, hover: 'open' },
        { id: 'lamp', src: 'Assets/Objects/street-lamp.png', x: 120, y: 150 },
      ],
      hotspots: [{ id: 'door', obj: 'door', standX: 307, type: 'goto', to: 'cafeInterior' }, { id: 'lamp', obj: 'lamp', standX: 120, type: 'talk' }],
      people: [
        { src: 'Assets/People/man-yellow.png', x: 150, walk: [150, 460], speed: 24, layer: 'mid' },
        { src: 'Assets/People/woman-beige.png', x: 440, walk: [440, 20], speed: 28, layer: 'mid', pause: 1500 },
      ],
    },
    cafeInterior: {
      chapter: '1', background: 'Assets/Scenes/cafe-interior.png', audio: { music: 'cafe-music.mp3', ambient: 'cafe-ambient.mp3' }, ground: 150, next: 'station',
      spawn: { tiago: { x: 60 }, lara: { x: 34 } }, seats: { tiago: { x: 130 }, lara: { x: 190, dir: -1 } },
      objects: [
        { id: 'counter', src: 'Assets/Objects/counter.png', x: 271, y: 150, hover: 'nudge' },
        { id: 'chair1', src: 'Assets/Objects/chair.png', x: 125, y: 150 }, { id: 'chair2', src: 'Assets/Objects/chair.png', x: 195, y: 150, flip: true },
        { id: 'table', src: 'Assets/Objects/table.png', x: 160, y: 150, front: true, hover: 'nudge' },
        { id: 'galao1', src: 'Assets/Objects/galao.png', x: 153, y: 126, front: true, showWhen: 'table' }, { id: 'galao2', src: 'Assets/Objects/galao.png', x: 167, y: 126, front: true, showWhen: 'table' },
      ],
      people: [{ id: 'barista', src: 'Assets/People/barista.png', x: 285, y: 141, dir: -1 }],   // behind the counter
      hotspots: [
        { id: 'counter', obj: 'counter', standX: 245, type: 'talk', hold: { tiago: 'Assets/Objects/galao.png', lara: 'Assets/Objects/galao.png' } },
        { id: 'table', obj: 'table', needs: 'counter', standX: 160, type: 'sit' },
        { id: 'chat2', obj: 'table', needs: 'table', type: 'talk', unlock: true },   // v7.0: second conversation at the table, then the café can be left
      ],
    },
    station: {
      chapter: '1', background: 'Assets/Scenes/cais-do-sodre.png', audio: { music: 'street-music.mp3', ambient: 'street-ambient.mp3' }, ground: 150, next: 'chiado',
      spawn: { tiago: { x: 60 }, lara: { x: 34 } },
      objects: [{ id: 'sign', src: 'Assets/Objects/station-sign.png', x: 270, y: 86 }, { id: 'entrance', src: 'Assets/Objects/station-entrance.png', x: 270, y: 150 }],
      hotspots: [{ id: 'entrance', obj: 'entrance', standX: 270, type: 'talk', unlock: true }],   // the station sign is only scenery (no arrow, no label)
      people: [
        { src: 'Assets/People/man-green.png', x: 110, walk: [110, 450], speed: 30, layer: 'mid' },
        { src: 'Assets/People/woman-navy.png', x: 460, walk: [460, 160], speed: 26, layer: 'mid', pause: 1200 },
        { src: 'Assets/People/woman-blond.png', x: 335, dir: -1, layer: 'mid' },
      ],
    },
    chiado: {
      chapter: '2', background: 'Assets/Scenes/chiado-church.png', audio: { music: 'street-music.mp3', ambient: 'street-ambient.mp3' }, ground: 150, next: 'bairroBar',
      spawn: { tiago: { x: 60 }, lara: { x: 34 } }, seats: { tiago: { x: 300, y: 142 }, lara: { x: 322, y: 142 } },
      objects: [
        { id: 'vendor', src: 'Assets/Objects/vendor.png', x: 130, y: 150, hover: 'steam' },
        { id: 'chestnuts', src: 'Assets/Objects/chestnuts.png', x: 352, y: 134, hover: 'steam', showWhen: 'steps' },
        { id: 'churchName', src: 'Assets/Objects/church-name.png', x: 305, y: 59 },   // the church's name on the pediment (scenery, no hover)
      ],
      people: [
        { src: 'Assets/People/man-grey.png', x: 100, dir: 1, layer: 'mid' },   // another customer at the chestnut cart
        { src: 'Assets/People/woman-blond.png', x: 20, walk: [20, 215], speed: 22, layer: 'mid', pause: 2000 },
      ],
      hotspots: [
        { id: 'vendor', obj: 'vendor', standX: 160, type: 'talk', hold: { tiago: 'Assets/Objects/chestnut-cone.png' } },
        { id: 'steps', x: 230, y: 112, w: 150, h: 38, standX: 270, needs: 'vendor', type: 'sit',
          audio: { music: 'church-music.mp3', ambient: 'church-ambient.mp3' } },
        { id: 'chestnuts', obj: 'chestnuts', needs: 'steps', type: 'talk', unlock: true },
      ],
    },
    bairroBar: {
      chapter: '2', background: 'Assets/Scenes/bairro-alto-bar.png', audio: { music: 'bar-music.mp3', ambient: 'bar-ambient.mp3' }, ground: 150, next: 'terreiro',
      spawn: { tiago: { x: 175, pose: 'sit' }, lara: { x: 235, dir: -1, pose: 'sit' } },
      objects: [
        { id: 'counter', src: 'Assets/Objects/sideboard.png', x: 65, y: 150, hover: 'nudge' }, { id: 'bottles', src: 'Assets/Objects/bottles.png', x: 50, y: 123 },
        { id: 'table', src: 'Assets/Objects/glass-table.png', x: 205, y: 150, front: true }, { id: 'drinks', src: 'Assets/Objects/drinks.png', x: 205, y: 137, front: true, showWhen: 'waiter' },
      ],
      people: [
        { id: 'waiter', src: 'Assets/People/waiter.png', x: 45, dir: 1 },
        { src: 'Assets/People/woman-navy.png', x: 296, dir: -1 },
      ],
      delivery: { by: 'waiter', to: 205, show: 'waiter', hold: 'Assets/Objects/drinks.png' },   // the waiter brings the drinks to the table
      hotspots: [
        { id: 'table', x: 190, y: 112, w: 30, h: 38, type: 'talk' },
        { id: 'pay', obj: 'counter', needs: 'table', standX: 122, type: 'talk', standUp: true, unlock: true },   // they get up from the sofa and pay at the counter
      ],
    },
    terreiro: {
      chapter: '3', background: 'Assets/Scenes/terreiro-do-paco.png', audio: { music: 'christmas-music.mp3', ambient: 'christmas-ambient.mp3' }, ground: 150, next: 'kissBar',   // Tiago (13 Dec): the tree opens date 3, before the Machimbombo
      spawn: { tiago: { x: 70 }, lara: { x: 44 } },
      objects: [
        { id: 'lights0', src: 'Assets/Objects/christmas-lights.png', x: 0, y: 92 }, { id: 'lights1', src: 'Assets/Objects/christmas-lights.png', x: 120, y: 92 },
        { id: 'lights2', src: 'Assets/Objects/christmas-lights.png', x: 240, y: 92 }, { id: 'lights3', src: 'Assets/Objects/christmas-lights.png', x: 360, y: 92 },
        { id: 'lights4', src: 'Assets/Objects/christmas-lights.png', x: 480, y: 92 },
        { id: 'lights5', src: 'Assets/Objects/christmas-lights.png', x: 60, y: 76 }, { id: 'lights6', src: 'Assets/Objects/christmas-lights.png', x: 180, y: 76 },
        { id: 'lights7', src: 'Assets/Objects/christmas-lights.png', x: 300, y: 76 }, { id: 'lights8', src: 'Assets/Objects/christmas-lights.png', x: 420, y: 76 },
        { id: 'tree', src: 'Assets/Objects/christmas-tree.png', x: 250, y: 150, frames: 2, fps: 2, hover: 'blink' },   // in front of the lights
      ],
      people: [
        { src: 'Assets/People/man-yellow.png', x: 318, dir: -1, layer: 'mid' },     // looking at the tree
        { src: 'Assets/People/woman-beige.png', x: 336, dir: -1, layer: 'mid' },
        { src: 'Assets/People/man-green.png', x: 470, walk: [470, 20], speed: 26, layer: 'mid', pause: 1500 },
      ],
      hotspots: [
        { id: 'tree', obj: 'tree', standX: 190, type: 'talk', unlock: true },
      ],
    },
    kissBar: {
      chapter: '3', background: 'Assets/Scenes/first-kiss-bar.png', audio: { music: 'romantic-music.mp3', ambient: 'romantic-ambient.mp3' }, ground: 150, next: '@ending',
      spawn: { tiago: { x: 130, pose: 'sit' }, lara: { x: 190, dir: -1, pose: 'sit' } },
      objects: [
        { id: 'chair1', src: 'Assets/Objects/stool.png', x: 129, y: 150 }, { id: 'chair2', src: 'Assets/Objects/stool.png', x: 191, y: 150 },   // pink stools (third-date bar)
        { id: 'table', src: 'Assets/Objects/bar-table.png', x: 160, y: 150, front: true, hover: 'nudge' },
        { id: 'drinks', src: 'Assets/Objects/drinks.png', x: 160, y: 126, front: true },
        { id: 'photobooth', src: 'Assets/Objects/photobooth.png', x: 290, y: 150, frames: 2, hover: 'frame' },
      ],
      people: [],   // v7.0: no other people in the Machimbombo (Tiago, 16 Dec): they have the empty table at the back to themselves
      hotspots: [
        { id: 'table', obj: 'table', type: 'talk' },
        { id: 'kiss', x: 116, y: 110, w: 88, h: 40, needs: 'table', type: 'kiss' },
        { id: 'photobooth', obj: 'photobooth', needs: 'kiss', type: 'photobooth', unlock: true },
      ],
    },
  },
};
