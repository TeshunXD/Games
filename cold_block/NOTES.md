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
node tests/tab.js                    # opens that page and checks with real key events that Tab pauses and the page keeps the focus
```

The build needs only Python. It reuses the block DSL in `../gen/lib.py` and changes nothing in it.

## Where things are

- `gen/world.py`: every name and line of text (title, logo, city, tiles, places, photo titles, settings, everything said or shown in the intro). `FILE` is the build's file name; if it changes, change `build()` in `tests/session.js` too.
- `gen/game_menu.py`: the menu logic. `gen/art_ui.py`: logo, tabs, labels, hints. `gen/art_pages.py`: The City, Collectibles, Progress, Settings. `gen/art_tiles.py`: the five tiles, their moving light, the train wipe.
- `gen/controls.py`: every key and what it does. The game, the prompts on screen and the Controls page all read this one table, so change a key here and nowhere else.
- `gen/game_hud.py`: objective, subtitles, map, prompts, pause screen. `gen/art_hud.py`: their pictures and where they sit.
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

### Objectives, speech and the map

- **An objective is an order to the player:** `OBJECTIVES` in `world.py`, with the key word in braces. It has no name on it, and the key word has the accent colour (`ACCENT` in `art_hud.py`), which is also the colour of the markers in the world and the dots and the route on the map. Give one with `call("objective", n)`; 0 clears it. It stays for 10 seconds, leaves, and comes back after a line is said, after 5 seconds of standing still and on the pause screen. At the wires it stays up.
- **A line is a person talking:** it always carries the speaker's name. While `Word` is set the objective is hidden, so only one of the two is ever at the bottom centre. The build stops if a line or an objective is too wide to clear the map or the prompts.
- **The map** is one drawn picture (`yard_map`) with an arrow, a dot per place, one dashed line cut to 8 lengths and three digits on top: 13 clones, no pen. `Sheet` holds the place on screen, the corner of the world and the scale, so another place needs another `Sheet` and drawing. While he searches, every place he has not looked at has a dot and the distance is to the nearest; it never says which one is right. North is up in the world too.

### Pause and the Tab key

- While `IS` is set, `Page` is `h` (playing), `u` (pause list), `k` (Controls) or `e` (the menu's own Settings page). `intro tick` does not run while `Paused` is 1, and the menu's input loop drives the pages. The pause screen's clones exist only while it is open.
- Scratch blocks cannot sense Tab, and TurboWarp drops the key before a project sees it. `package.js` adds a small script to the packaged page that catches Tab and passes it on as the tab character, which the key block does accept. It also sets `HasTab` to 1, so the prompts say Tab.
- In the plain `.sb3`, `HasTab` is 0 and the prompts say P. On turbowarp.org Tab does nothing in the game and moves the focus to the project box, after which the game gets no keys until it is clicked. P works everywhere, Tab only in the packaged page.
- `read keys` remembers each key on its own (`Held`), so a held key counts once and a key held across a change of screen does nothing on the new one.

How it is put together, meant to be reused for later maps:

- **One tick.** `intro tick` on the stage does all the thinking once per frame. Clones only place pictures from the stage's numbers. Time runs on `DT` (30ths of a second since the last frame, at most 3), so a slow machine drops frames and not speed, until it falls under 10 fps.
- **Map.** Two layers of tiles cut from renders: the street, drawn at 80 percent and scrolling at 80 percent of the camera, and the deck above it with real holes. A tile is shown only while the camera sees it. The camera leans 8.5 degrees, so walls and the train show a sliver of their south side; `station.LEAN` and `PY` in `game_intro.py` must agree with the renders.
- **Framing.** `station.ZOOM` shrinks the map and the cars together so the whole street shows below the platform. People are not shrunk (`PX` in `walkers.py`), so they stay readable. `lift` in `walkers.py` gives them a light rim and a dark outline.
- **Light.** The lamps are baked into the tiles. A person is drawn once in neutral light, then again in black on top; how solid the black is comes from the lamps nearby (`light`), and so does the direction of the shadow. The failing lamp and the car that wakes up are overlays holding only the difference between two renders. Cars use the brightness effect, driven by the street lamps.
- **Collision.** `SOLIDS` and `WALK` in `station.py`, tested one axis at a time so he slides along things. Marcus and Walt are solid to each other: `BODY_X`, `BODY_Y` is how far apart two people must be before their pictures stop touching.
- **Walt leaving.** `walk walt` steers him round Marcus on the side with room (`pick side`, `find way`). Where two people cannot pass (tool trolley, bench, top of the stairs) he stops, and after `PATIENCE` seconds Marcus steps over to the train by himself (`step aside`), which takes the controls for a second or two. That is what guarantees Walt always gets home.
- **Traffic** keeps to the right, as in a US city: eastbound cars take the south lane of the avenue, northbound cars the east lane of the cross street. `intro.js` checks it from the way each picture moves and points. `LANES`, `STOP`, `CROSSWALKS`, `ISLAND` and `MAST` in `station.py` (the paint and the mast are rendered from them), `LANE`, `MODELS` and `MIX` in `game_intro.py`. Cars keep their distance, stop at the painted line and brake. Lanes start and end out of sight, headlights included.
- **Signals.** `Sig` (1-6: avenue green, yellow, all red, cross street green, yellow, all red) is the only truth: `drive` obeys it and the mast's picture is chosen by it, with lit lamps and glow in the same picture. Each head hangs over or beside the lane it is for and faces its drivers. The two on the arm sit `OUT` from it (`gant_street.py`), which keeps the lowest one clear of the prompts. All red lasts until the crossing is empty, so cars of the two roads can never meet, at any frame rate. A car is never the same model as the one before it in its lane (`LnLast`) or any coming the other way (`LnGone`), so no model passes twice in a row.
- **Cars.** Models are built by `vehicles.build(kind, colour, snow)`.
- **People.** 16 headings, 8 walk frames; the sprite turns the last few degrees itself. Frames follow the distance walked, so feet do not slide, walking or running (`SPEED`, `RUN`). Walt only has the headings he uses.
- **Loading.** The title card is a closed sheet. Behind it the camera crosses the map once, so every tile is on the graphics card before anything is seen.

## The drive home (the map)

- `gen/district.py` is the contract: roads, places in the story, and below the marker line `SOLIDS`, `LAMPS` and `BUILDINGS`, which `python render/district.py layout` writes. Never edit those three by hand.
- **Three streets.** Gant Avenue under the elevated line, Halloran Street past the alley, Alder Street with Ray's house. Both crossings are all-way stops, so no signals run. The camera leans 18 degrees: a point z metres up is drawn `z * tan(LEAN)` further north, and only tops and south faces are ever seen.
- **South sides.** A building south of a road is set back by its height times `tan(LEAN)`, so its roof edge is drawn exactly at the sidewalk and never over it. The strip behind the edge is solid, since anybody standing there would be drawn on the roof.
- **Pictures.** `gen/map/d_ground_N` lie under everything, `d_over_N` go above cars and people: the tracks over Halloran, lamp arms, tree crowns, wires. `gen/map/district.json` holds name -> width, height in stage units at zoom 1, and the middle in metres. A `d_over` picture that stays in its place keeps its number and a new one takes the next free number, so read the list from the file. A number can go missing when something is taken away.
- **Covered ground:** Gant Avenue y 0-38, Halloran Street x 132-190, Alder Street y 87-129, Ray's house x 24-60 up to y 137. Outside that nothing exists.
- **The station** above Gant Avenue is the intro's own platform picture laid on a slab at its real height, so it is the place he just left. After changing the intro's deck, render `gant1` again.
- **Stories in the picture.** Snow, slush, footprints, shovelled walks and tyre tracks are painted once for the whole map (`paint` in `render/district.py`) and every ground material reads that painting. Move a car or a path there and its marks follow.

```bash
export CB_RENDER_CACHE=/some/folder/outside/the/repo
python render/district.py preview          # the whole map at low quality, about 10 minutes on three cores
python render/district.py house hall       # parts at full quality (names in render_parts.py); CB_THREADS sets the cores
python render/district.py layout           # after moving anything: SOLIDS, LAMPS, BUILDINGS
python render/export_district.py           # cuts the cached renders into gen/map/ and writes district.json
```

`render/blocks.py` builds the houses, shops, roofs, fences and trees from plain numbers, and is meant for the next streets too.

## Things that bite

- Scratch's SVG loader rewrites `transform="..."` but not blurs, clips or user-space gradients. `kit.css_transforms` turns transforms into CSS ones, which it leaves alone.
- TurboWarp scales bitmap costumes with hard pixels, so the pictures sit inside an SVG (`kit.still`).
- Count a transition in frames or wait for its broadcast; do not pair a frame-counted fade with a timed `wait`. On a slow machine the old page's `hide` lands after the new page is up. `check.js` plays a few pages at about 6 fps to catch this.
- Every `forever` needs something that asks for a redraw, or it uses up the whole frame and the frame-stepped tests hang. The menu uses `wait(0)`, but that costs a second frame per round (15 rounds a second). While the intro runs, the stage sets its own ghost effect to 0 once per frame instead, and the intro's loops have no wait at all.
- A `repeat` inside a clone's `forever` gives up a frame on every pass. The cars once lagged five frames behind their own headlights because of it. Put such a loop in a run-without-refresh block (`light car`).
- A plain `repeat` that clones makes one clone per frame. Clones are made in run-without-refresh blocks.

## Speed of the intro

- 142 clones while walking (13 of them the map, 7 the words), 179 with the junction box open, 191 if it is paused there. About 44 MB of textures if every intro picture is loaded at 960x540; a larger window or a dense screen loads sharper copies and needs up to about four times that. Largest single picture: 968x548.
- Measured on a 4-core 2.1 GHz Xeon server with no graphics card. Script and draw calls while walking: 0.6 ms per frame (median), 2.7 ms at the 95th percentile, out of 33 ms.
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
