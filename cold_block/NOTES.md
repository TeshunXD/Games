# Cold Block: notes

A new TurboWarp game (960x540, 30 FPS): the main menu and the playable intro. COLD BLOCK is a working title. Nothing after the intro is built yet.

## Build and test

```bash
cd cold_block
python3 gen/build.py                 # builds/Cold_Block.sb3
python3 ../tools/audit.py builds/Cold_Block.sb3     # must print CLEAN
(cd ../tests && npm install)         # once; the tests borrow the repo's TurboWarp player
node tests/check.js                  # plays the menu with keys and mouse
node tests/intro.js                  # plays the intro twice (keys, then mouse) and tries to break it; a few minutes
node tests/shots.js                  # screenshots/*.png at 2x
node tests/package.js                # builds/Cold_Block.html, one standalone page
```

The build needs only Python. It reuses the block DSL in `../gen/lib.py` and changes nothing in it.

## Where things are

- `gen/world.py`: every name and line of text (title, logo, city, tiles, places, photo titles, settings, everything said or shown in the intro). `FILE` is the build's file name; if it changes, change `build()` in `tests/session.js` too.
- `gen/game_menu.py`: the menu logic. `gen/art_ui.py`: logo, tabs, labels, hints. `gen/art_pages.py`: The City, Collectibles, Progress, Settings. `gen/art_tiles.py`: the five tiles, their moving light, the train wipe.
- `gen/stills/`: finished pictures (JPEG at 2x display size). `render/`: the 3D scenes they come from.
- `gen/game_intro.py`: the intro. `gen/art_intro.py`: its pictures and words. `gen/station.py`: every measurement of the station, shared by the renderer and the game. `gen/map/`: rendered map tiles, people and cars; `index.json` holds each picture's size and place.
- `gen/sound_intro.py`: the intro's sounds, made the same way as `gen/sound.py`.
- `gen/sound.py`: makes the music, city sound and clicks from scratch into `gen/audio/` (needs numpy and lameenc; only when a sound changes).

## Game state the menu reads

- `HasSave` (0/1): Continue is locked until it is 1.
- `Progress`: chapters finished, jobs closed, money, minutes played.
- `Places`: one 0/1 per place, in the order of `PLACES`. `Frames`: one 0/1 per photo, in the order of `FRAMES`.
- `Settings`: music, city sound, menu sounds (0-10), brightness (1-5), motion (1 full, 2 reduced), highlight (1-3). It lives in the project, so it resets when the page is reloaded until there is a save system.

## The intro

New Game (and Continue, once there is a save) runs the train wipe, switches to page `h` and broadcasts `Start Intro`. `Page Out` removes everything the intro made. `IS` holds the scene: `t` title, `d` talk, `w` walk, `i` looking, `p` junction box, `b` the line comes back, `x` end card, `z` leaving.

**Next scene:** `Intro Done` is broadcast once, behind a black screen, after the line is fixed. Today it brings up the end card. Search for WHERE THE NEXT SCENE PLUGS IN in `game_intro.py` and replace that.

How it is put together, meant to be reused for later maps:

- **One tick.** `intro tick` on the stage does all the thinking once per frame. Clones only place pictures from the stage's numbers. Time runs on `DT` (30ths of a second since the last frame, at most 3), so a slow machine drops frames and not speed, until it falls under 10 fps.
- **Map.** Two layers of tiles cut from renders: the street, drawn at 80 percent and scrolling at 80 percent of the camera, and the deck above it with real holes. A tile is shown only while the camera sees it. The camera leans 8.5 degrees, so walls and the train show a sliver of their south side; `station.LEAN` and `PY` in `game_intro.py` must agree with the renders.
- **Framing.** `station.ZOOM` shrinks the map and the cars together so the whole street shows below the platform. People are not shrunk (`PX` in `walkers.py`), so they stay readable. `lift` in `walkers.py` gives them a light rim and a dark outline.
- **Light.** The lamps are baked into the tiles. A person is drawn once in neutral light, then again in black on top; how solid the black is comes from the lamps nearby (`light`), and so does the direction of the shadow. The failing lamp and the car that wakes up are overlays holding only the difference between two renders. Cars use the brightness effect, driven by the street lamps.
- **Collision.** `SOLIDS` and `WALK` in `station.py`, tested one axis at a time so he slides along things. Marcus and Walt are solid to each other: `BODY_X`, `BODY_Y` is how far apart two people must be before their pictures stop touching.
- **Walt leaving.** `walk walt` steers him round Marcus on the side with room (`pick side`, `find way`). Where two people cannot pass (tool trolley, bench, top of the stairs) he stops, and after `PATIENCE` seconds Marcus steps over to the train by himself (`step aside`), which takes the controls for a second or two. That is what guarantees Walt always gets home.
- **Traffic.** `LANES`, `STOP`, `CROSSWALKS`, `ISLAND` and `MAST` in `station.py` (the paint and the mast are rendered from them), `LANE`, `MODELS` and `MIX` in `game_intro.py`. Cars keep their distance, stop at the painted line and brake. Lanes start and end out of sight, headlights included.
- **Signals.** `Sig` (1-6: avenue green, yellow, all red, cross street green, yellow, all red) is the only truth: `drive` obeys it and the mast's picture is chosen by it, with lit lamps and glow in the same picture. All red lasts until the crossing is empty, so cars of the two roads can never meet, at any frame rate. A car is never the same model as the one before it in its lane (`LnLast`) or any coming the other way (`LnGone`), so no model passes twice in a row.
- **Cars.** Models are built by `vehicles.build(kind, colour, snow)`.
- **People.** 16 headings, 8 walk frames; the sprite turns the last few degrees itself. Frames follow the distance walked, so feet do not slide. Walt only has the headings he uses.
- **Loading.** The title card is a closed sheet. Behind it the camera crosses the map once, so every tile is on the graphics card before anything is seen.

## Things that bite

- Scratch's SVG loader rewrites `transform="..."` but not blurs, clips or user-space gradients. `kit.css_transforms` turns transforms into CSS ones, which it leaves alone.
- TurboWarp scales bitmap costumes with hard pixels, so the pictures sit inside an SVG (`kit.still`).
- Count a transition in frames or wait for its broadcast; do not pair a frame-counted fade with a timed `wait`. On a slow machine the old page's `hide` lands after the new page is up. `check.js` plays a few pages at about 6 fps to catch this.
- Every `forever` needs something that asks for a redraw, or it uses up the whole frame and the frame-stepped tests hang. The menu uses `wait(0)`, but that costs a second frame per round (15 rounds a second). While the intro runs, the stage sets its own ghost effect to 0 once per frame instead, and the intro's loops have no wait at all.
- A `repeat` inside a clone's `forever` gives up a frame on every pass. The cars once lagged five frames behind their own headlights because of it. Put such a loop in a run-without-refresh block (`light car`).
- A plain `repeat` that clones makes one clone per frame. Clones are made in run-without-refresh blocks.

## Speed of the intro

- 127 clones while walking, 164 with the junction box open. About 44 MB of textures if every intro picture is loaded at 960x540; a larger window or a dense screen loads sharper copies and needs up to about four times that. Largest single picture: 968x548.
- Measured on a 4-core 2.1 GHz Xeon server with no graphics card. Script and draw calls while walking: 0.5 ms per frame (median), 3.6 ms with the processor slowed six times, out of 33 ms.
- Frame rate there is held back by drawing in software: 25 FPS walking at 960x540 (the menu gives 24), and a steady 30 in a 480x270 window with the same game work. It has not been measured on a Chromebook.

## Rendering a picture again

Only needed to change a picture. `pip install bpy numpy pillow` (Blender 5 as a Python module), then:

```bash
export CB_RENDER_CACHE=/some/folder/outside/the/repo  MAKEHUMAN=/path/to/makehuman
python render/new_game.py 100 260          # percent of full size, samples; also continue_, collectibles, progress, settings
python render/new_game.py 100 1 post       # only redo the colour grade of the last render
python render/places.py 140 tamarack       # samples, then the city cards to redo (none = all ten)
```

The intro's pictures (numbers in `gen/station.py`):

```bash
python render/gant_station.py              # deck, canopy, lamp head and the two light overlays; add preview for a quick look
python render/gant_street.py street signals   # the street below, and the signal mast in its five states
python render/export_map.py                # cuts both into gen/map/ and writes index.json
python render/walkers.py marcus walt       # people; python render/vehicles.py for the cars; python render/junction_box.py for the box
```

The deck takes about 20 minutes on four cores, the others 2 to 8.

Dressed people are kept in the cache as `person_*.blend`; delete one to rebuild it (needed after changing `STAND` in `walkers.py`). A tile takes roughly 5 to 20 minutes on four cores.

The Settings picture in the repo was rendered at 70 percent (still larger than it is shown), the others at 100.

## Outside material

- People: base mesh, body shapes and rig from MakeHuman, github.com/makehumancommunity/makehuman at commit a8bc2d54ff0ac92e78ff71431b1023eda42bf482, released as CC0 1.0 (see its LICENSE.ASSETS.md). Only the renders are in this repo. Clothes, hair, skin, props, buildings and textures are made by the scripts here.
- Typefaces: Big Shoulders Display and Albert Sans, SIL Open Font License (`gen/fonts/OFL.txt`).
