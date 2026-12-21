# Cold Block: notes

Main menu for a new TurboWarp game (960x540, 30 FPS). COLD BLOCK is a working title. The intro and the game itself are not built yet.

## Build and test

```bash
cd cold_block
python3 gen/build.py                 # builds/Cold_Block.sb3
python3 ../tools/audit.py builds/Cold_Block.sb3     # must print CLEAN
(cd ../tests && npm install)         # once; the tests borrow the repo's TurboWarp player
node tests/check.js                  # plays the menu with keys and mouse
node tests/shots.js                  # screenshots/*.png at 2x
node tests/package.js                # builds/Cold_Block.html, one standalone page
```

The build needs only Python. It reuses the block DSL in `../gen/lib.py` and changes nothing in it.

## Where things are

- `gen/world.py`: every name and line of text (title, logo, city, tiles, places, photo titles, settings, hand-off). `FILE` is the build's file name; if it changes, change `build()` in `tests/session.js` too.
- `gen/game_menu.py`: the menu logic. `gen/art_ui.py`: logo, tabs, labels, hints. `gen/art_pages.py`: The City, Collectibles, Progress, Settings, hand-off. `gen/art_tiles.py`: the five tiles, their moving light, the train wipe.
- `gen/stills/`: finished pictures (JPEG at 2x display size). `render/`: the 3D scenes they come from.
- `gen/sound.py`: makes the music, city sound and clicks from scratch into `gen/audio/` (needs numpy and lameenc; only when a sound changes).

## Game state the menu reads

- `HasSave` (0/1): Continue is locked until it is 1.
- `Progress`: chapters finished, jobs closed, money, minutes played.
- `Places`: one 0/1 per place, in the order of `PLACES`. `Frames`: one 0/1 per photo, in the order of `FRAMES`.
- `Settings`: music, city sound, menu sounds (0-10), brightness (1-5), motion (1 full, 2 reduced), highlight (1-3). It lives in the project, so it resets when the page is reloaded until there is a save system.

## Where the intro plugs in

New Game (and Continue, once there is a save) runs the train wipe, switches to page `h` and broadcasts `Start Intro`. The sprite `Intro` receives it and shows the hand-off text. Replace that sprite's scripts with the opening. `Page Out` is broadcast when the player leaves; Esc, Backspace or the Back hint returns to the menu.

## Things that bite

- Scratch's SVG loader rewrites `transform="..."` but not blurs, clips or user-space gradients. `kit.css_transforms` turns transforms into CSS ones, which it leaves alone.
- TurboWarp scales bitmap costumes with hard pixels, so the pictures sit inside an SVG (`kit.still`).
- Count a transition in frames or wait for its broadcast; do not pair a frame-counted fade with a timed `wait`. On a slow machine the old page's `hide` lands after the new page is up. `check.js` plays a few pages at about 6 fps to catch this.
- Every `forever` needs a `wait(0)`, even when it only calls a custom block. Without one it uses up the whole frame, and the frame-stepped tests hang.
- A plain `repeat` that clones makes one clone per frame. Clones are made in run-without-refresh blocks.

## Rendering a picture again

Only needed to change a picture. `pip install bpy numpy pillow` (Blender 5 as a Python module), then:

```bash
export CB_RENDER_CACHE=/some/folder/outside/the/repo  MAKEHUMAN=/path/to/makehuman
python render/new_game.py 100 260          # percent of full size, samples; also continue_, collectibles, progress, settings
python render/new_game.py 100 1 post       # only redo the colour grade of the last render
python render/places.py 140 tamarack       # samples, then the city cards to redo (none = all ten)
```

Dressed people are kept in the cache as `person_*.blend`; delete one to rebuild it. A tile takes roughly 5 to 20 minutes on four cores.

The Settings picture in the repo was rendered at 70 percent (still larger than it is shown), the others at 100.

## Outside material

- People: base mesh, body shapes and rig from MakeHuman, github.com/makehumancommunity/makehuman at commit a8bc2d54ff0ac92e78ff71431b1023eda42bf482, released as CC0 1.0 (see its LICENSE.ASSETS.md). Only the renders are in this repo. Clothes, hair, skin, props, buildings and textures are made by the scripts here.
- Typefaces: Big Shoulders Display and Albert Sans, SIL Open Font License (`gen/fonts/OFL.txt`).
