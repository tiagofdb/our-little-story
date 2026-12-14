# Music generator

`make_music.py` made every file in `Assets/Audio/`. The game does not use this folder; it is here so the music can be rebuilt or changed later.

**What it is:** all sound is synthesized in the script itself (plucked strings, electric piano, piano, pads, bass, bells, flute and reed tones, brushes and shakers; crowd murmur, wind, room tone and glass clinks for the ambience). No samples, recordings or existing songs are used. Chords and rhythms are written in the script; melodies come from a random generator with a fixed seed, so every run gives exactly the same files.

| Track | Mood (guessed from the place, nothing in the story says this) | Length |
|---|---|---|
| street | Lisbon street: nylon guitar, soft bass, accordion-like tune on the second pass, A minor, 88 bpm | 87 s |
| cafe | soft electric piano, walking bass, brushes, vibraphone tune on the second pass, F major, 84 bpm | 91 s |
| church | very quiet pad with a few piano notes and two soft bells, D major, 60 bpm | 64 s |
| bar | relaxed bossa feel, guitar, bass, rim and shaker, flute tune, G major, 104 bpm | 74 s |
| christmas | warm 3/4 waltz, celesta tune, plucked strings, light sleigh-like jingles, Bb major, 120 bpm | 72 s |
| romantic | calm piano arpeggios over strings with a simple piano tune, Eb major, 66 bpm | 58 s |
| ambience | street hum and passers-by; café talk and cups; quiet wind at the church; busier bar talk and glasses; square crowd and wind; soft bar talk | 36–40 s |
| effects | camera flash: shutter click and a short flash whine (0.7 s); photobooth start: rising four-note chime and a short motor sound (1.6 s) | |

**Run it** (Python 3.9+, `pip install numpy`, ffmpeg with MP3 support):

    python3 tools/music/make_music.py                      # everything, into tools/music/output/
    python3 tools/music/make_music.py OUT cafe-music.mp3   # only the files you name, into OUT

It **never overwrites**: a file that already exists in the output folder is skipped. Then copy the file you want over the one with the same name in `Assets/Audio/`.

**Loudness:** music is set to about -18 LUFS and ambience to about -23 LUFS, so all music tracks sound equally loud and all ambiences equally loud; the game then plays music at 50%, ambience at 30% and effects at 60%.

**Loops:** each track is built on a circular timeline (a note or echo that runs past the end continues at the start), and the MP3s carry the standard gapless information, so the file itself joins without a click. Browsers add their own short pause when an `<audio>` element jumps back to the start: in Chrome this measured about 10–20 ms. That comes from the browser, not from the files.
