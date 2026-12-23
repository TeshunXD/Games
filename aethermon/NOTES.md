# Aethermon: notes

A new TurboWarp game, built from scratch by a Python generator. **960x540, 60 FPS**, interpolation off. The old Aethermon (0.2) is reference only: none of its art, sounds or code is used here.

Playable now: the opening, the main menu and **part 1 of the adventure** (waking up, the house, Jake, Mom and Dad at the dig, the lab, choosing a first Aethermon, the duel with Jake, the gifts, over the bridge and along Route 1 to its shut gate). `docs/STORY_PART_1.md` is the story, `docs/BUILD_PART_1.md` the form of the pictures the game reads. Wild Aethermon in the grass, catching and the world behind the gate are later parts, and nothing in the game promises them.

## Rules

- Original art and names. The reference video shows the timing, layout and mood to match. Never trace, sample or copy its logo, characters or textures, and never use the names Pokemon, Roria, Cheshma, Gale Forest or Loomian. **Mitis Town** is the town's name for now only: it comes from the owner's reference, stands in one constant (`TOWN` in `gen/words.py`) and needs a name of our own before any public release.
- **The music is the one exception.** The theme song is supplied by the owner and comes from Pokemon Brick Bronze, so its rights are not ours. It needs replacing, or permission, before any public release. The exception covers the music only; every other sound is original.
- It must not look AI-made: no glossy gradients on everything, no glow on everything, no random sparkles, no generic rounded-sans-in-a-teal-pill. Few elements, exact spacing, one idea per screen, big areas of plain black.
- No fake buttons. Anything that looks usable works. Nothing decorative pretends to be a feature.
- Menu text stays still.
- Runs well on a Chromebook: one loop, few clones, no texture wider or taller than 2048 px, only the tiles in view are drawn.
- No unused blocks, variables, costumes or sounds.

## Timeline (seconds from the green flag; `gen/timeline.py` is the only place these live)

| Time | What happens |
|---|---|
| 0.00 | The song's first part (`theme_a`) starts. Black. NOW (emblem) LOADING in grey, centred; the emblem turns |
| 0.45 | Two dark textured shutters open away from the middle while the emblem grows and fades |
| 1.10 | Black |
| 3.20 | `Teshun` types on letter by letter (each letter fades in), coral, large, upper left of centre |
| 3.90 | `presents...` types on below in white. Only the words, on plain black |
| 6.10 | `in association with` types on in the middle of the screen |
| 6.60 | `Teshun`, then `presents...`, rub out letter by letter from the left |
| 7.70 | `Jockstar Games` types on below, large, mint; the Jockstar logo fades in beside it at the left and drifts slowly right |
| 10.30 | `in association with` rubs out, then `Jockstar Games`; the logo fades |
| 12.40 | Black |
| 13.75 | HIT. Screen eases up to near-white (peak 13.88) and back to black by 14.05, with a creature's silhouette in it. AETHERMON wipes on from left to right in the same 0.3 s |
| 14.05 | AETHERMON alone on black |
| 20.20 | SECOND HIT. The subtitle SHATTERED RUNES cuts in, two lines, cast metal, below the logo |
| 20.375 | The song's second part (`theme_b`) starts on a beat, under the last 0.1 s of `theme_a`, which fades out. It starts again whenever it ends (177.28 s) and plays on without a break from the title into the menu |
| 22.00 | Smoke bursts start: crimson or violet, from the bottom, behind the lettering, 0.4-1.2 s each, black gaps of 0.4-2.5 s, random from here on |
| 23.90 | CLICK TO PLAY fades in at the bottom. The music goes on. Waits for a click or key |

The one white flash is a single ease up and down, never a strobe, and smoke fades in and out over at least 0.12 s.

SKIP sits in the bottom right corner from 1.10 until 23.90 (mouse, Enter, Space or Escape). It goes straight to the 23.90 state, stops `theme_a` and starts `theme_b` at once; if `theme_b` is already playing, it is left alone.

## Main menu (after CLICK TO PLAY)

Black screen, like the owner's two menu pictures:

- **Continue card**, large mint rounded panel (#66ffcc family), dark grey heading `Continue`, mid grey rows, labels left, values right: Trainer, Time (`2d:2h:34m:59s`), Start (`January 11, 2026`), Badges, Aetherdex. It exists only when a save exists.
- **More Adventures**, dark grey rounded button with a chevron: opens the list of the three save slots, to choose which one the card shows. Only when more than one save exists.
- **New Game**, dark grey rounded button at the right. With no save it is the only thing, centred.
- Version bottom right.

New Game fades straight into the adventure. If all three places are full it asks which one to replace first, with a clear confirm; nothing is overwritten until the new trainer has a name. Continue goes back to the exact spot. Time played counts only while that adventure is open.

## The adventure

| Step (`Step`) | What happens | Objective |
|---|---|---|
| 0 | A flight over Route 1 and the dig (Skip, bottom right), waking up, the name on the Trainer Card, "Did I write that correctly?" | |
| 1 | Down the stairs and out of the house | Go outside |
| 2 | Jake runs up. The bridge keeper lets nobody over the bridge without an Aethermon | Find Mom and Dad at the old dig |
| 3 | They lead the way and wait for you. Professor Quill, the three panels, the Aetherdex | Follow Mom and Dad to the lab |
| 4 | Jake stops you at the lab's ring | Go to the door |
| 5 | The duel is over: rested, the Rune Shard, five Rune Cases | |
| 6 | The bridge is open, Route 1, Jake at the gate | Cross the bridge / Follow Route 1 to the gate |
| 7 | "To be continued": main menu or keep walking | |

Controls: arrows or WASD, Shift runs, E / Space / Enter / click talks and goes on, Escape, P or Tab opens the menu (Tab only on the packaged page: TurboWarp itself never reports it, `tests/package.js` passes it on).

### The game's code

`gen/build.py` runs these in this order in one namespace: 

| File | Subject |
|---|---|
| `words.py` | **every text of the adventure** and every scene as a list of `do(...)` and `say(...)`. `^` is the player's name, `&` their Aethermon, `@` its type, `$` Jake's |
| `game_core.py` | variables, keys, the picture list, text, saves |
| `game_opening.py`, `game_menu.py` | loading to title, main menu |
| `game_world.py` | places, tiles, people, walking, the camera |
| `game_scenes.py` | speech, the scene player, doors, things to look at, objectives, small map |
| `game_battle.py` | the duel. Everything about creatures, moves and the formula is read from `gen/mons/mons.json` |
| `game_panels.py` | Trainer Card and naming, choosing, pause menu, end card |
| `game_run.py` | sound beds, starting and leaving, mouse, the one loop |
| `art_ui.py` | the shapes of everything drawn as interface; `draft.py` the stand-ins of `--draft` (missing creatures and move effects only) |

- `Scr` is `w` in the adventure, and `Md` says what is going on there: `f` walking, `s` a scene, `n` naming, `c` choosing, `b` the duel, `p` the pause menu, `e` the end card.
- **A scene** is played by `scene on` from the lists `SO SA SB SC SD`. `settle` puts everybody where they belong for a step, so a save made in the middle of a scene starts from before it (step 5: from its beginning) and never leaves anyone in a wall.
- **Walking** moves east-west and north-south apart, so you slide along walls. Solid cells are 0.25 m, a person is a circle of 0.28 m. People are solid too, but walking away from one is always allowed.
- **The duel** works out a whole round first, writes it into the lists `EvO EvA EvB EvT` and then plays that back. Order by speed; damage and stat changes as `formula` in `mons.json`. Jake picks his best move 55 times in 100. A win gives level 6 and 120 coins, a loss changes nothing, and both are healed.
- **Saves:** `AE2|name|seconds|year|month|day|badges|aetherdex|...|check`, 27 parts and a check number (`save2` in `tests/session.js` lists them): place, position, heading, step, the Aethermon with level, experience, health and uses, bag, money, seen, how the duel ended. Written every ten seconds while walking, at every step, on Save and on leaving. `AE1` saves (before the adventure existed) still load and start part 1 with their name.

- **Picture memory.** TurboWarp never lets go of a picture it has drawn. All of the valley is 193 MB, one screen of it about 27 MB. The packaged page therefore frees the large pictures seen longest ago once they pass 110 MB (`free` in `tests/package.js`); opened in the TurboWarp editor the game has no such help and can grow to everything it has shown, once, and no further. Measured (23 Dec 2026): script time 0.1 ms a frame at the median and 0.3 ms at the 95th percentile while walking, at most 143 pictures stamped in a frame (the duel); the packaged page stays at 154 to 157 MB on two walks to the gate and back, the editor reaches about 225 MB. `tests/memory.js` walks to the gate and back twice and prints what is held.
- **The lab's table** is one picture with three Rune Cases on it. `empty_mat` in `game_world.py` makes three patches from that picture at build time; the one you chose is drawn over it from then on.
- **Doors.** Just after coming through one, only a fresh press straight at it takes you back (`Fresh`, `Rest`); walking off at a slant does not.
- **Shadows.** Outdoors people have the long `shadow_sun` where the sun reaches the ground (list `Sun`, worked out from the valley's picture at build time) and only the soft `shadow` in the shade and indoors.
- **Place names** (`PLACE_SIGNS` in `words.py`): "Mitis Town" and "Route 1", with "Mesa Track", the name painted on the signs, as its second line.

### Changing the Aethermon

Everything about them comes from `gen/mons/`; no script, text or test names one. To replace them, write a new `mons.json` and `index.json` with the same form (`docs/BUILD_PART_1.md`, part 3) and build:

- `mons.json`: `duel.player` (three keys) and `duel.foe` say who plays; per creature `name`, `type`, `line`, the four numbers and four moves. Types and the chart are read from it too. A type nobody has a colour for is grey (`TYPE_COL` in `art_ui.py` and the move stones in `game_battle.py`).
- pictures: `<key>_front_0..`, `<key>_back_0..` (not for the foe), `<key>_pick`. Any size: one that is larger than its room is shown smaller. Any loop length, the same for all.
- A save holds the **place in `duel.player`** (1 to 3), never a name or a key, so saves survive new creatures: the first stays the first. Health and uses above the new numbers are cut to them. Keep the order.

### Sound

`tools/sounds.py` makes every effect. `tools/music.py` composes the five pieces (`air_house`, `air_town`, `air_route`, `air_lab`, `air_duel`): our own, mono, 56 kbps, looped by two small sprites that take turns. The menu's song stops when the adventure starts.

## Who makes what

| Files | Owner |
|---|---|
| `gen/art/title/`, `tools/title_art.py` | title: logo, subtitle, silhouette, loading emblem. `jockstar.png` is **the owner's own logo**: used unchanged, and not made or written by any script |
| `gen/art/smoke/`, `tools/smoke.py`, `gen/art/shutter/`, `tools/shutter.py` | smoke bursts, loading shutters |
| `gen/audio/theme_a.mp3`, `theme_b.mp3` | the owner's song (see Rules), prepared by the coordinator |
| the rest of `gen/audio/`, `tools/sounds.py`, `tools/music.py` | the sounds and the adventure's music |
| `gen/world/`, `render/` | the four places (rendered) |
| `gen/people/`, `render/people.py` | people |
| `gen/mons/`, `render/mons*.py` | Aethermon, moves, the duel's pictures |
| `gen/*.py`, `tests/`, `builds/` | the game itself, fonts, menu, skip button, tests |

Each art folder has an `index.json`: `name -> {"file","w","h","ax","ay"}` in stage units (960x540), `ax, ay` = the anchor from the picture's top left. Files are PNG or WebP with alpha at 2x stage size (or SVG). `gen/audio/index.json`: `name -> {"file","seconds","loop"}`.

### Names the game expects

- title: `logo` (AETHERMON, about 580 wide), `logo_cut_1`..`logo_cut_8` (the same picture revealed left to right, same size and anchor), `subtitle` (SHATTERED / RUNES, about 660 wide), `silhouette` (dark shape on transparent, about 400 tall), `jockstar` (240x240, supplied by the owner), `loader` (about 128, grey, turns round its anchor). Anchors in the middle.
- smoke: `red_01`.. and `violet_01`.., each a full burst played at 20 pictures a second, 960x540 when shown, stored smaller; `index.json` also has `"bursts": {"red_a": ["red_01", ...], ...}`.
- shutter: `shutter_top`, `shutter_bottom` (960x270 each).
- audio: `theme_a` (20.475 s, from 0.00, ends in a 0.1 s fade) and `theme_b` (177.28 s, from 20.375, ends in its own fade), both mono 44.1 kHz 64 kbps MP3; `ui_move`, `ui_ok`, `ui_back`, `type` (one soft letter tick), `whoosh` (shutters). The song's two files and their times are named only in `MUSIC` in `gen/timeline.py`, so another song needs no other change.

## Build and test

```bash
cd aethermon
python3 gen/build.py                 # builds/Aethermon.sb3; stops and names what is missing
python3 gen/build.py --draft         # the same with labelled stand-ins for missing creatures
python3 ../grand_seas/tools/audit.py builds/Aethermon.sb3     # must print CLEAN
(cd ../grand_seas/tests && npm install)         # once; the tests borrow the repo's TurboWarp player
node tests/check.js                  # every part, three at a time
node tests/check.js skip save        # only these: timeline title skip held keys mouse save slow, and for the adventure (tests/check_game.js)
                                     #   story1 story2 story3 lose resume midway older wide walls bump pace mash pause duels duel talk shut
SB3=other.sb3 node tests/check.js    # another build; HTML=page.html for a packaged page
node tests/speed.js                  # script time per frame, pictures stamped and textures held, place by place
node tests/memory.js                 # what the packaged page holds in picture memory on a long walk (run package.js first)
node tests/shots.js                  # screenshots/*.png at 2x
node tests/package.js                # builds/Aethermon.html, one standalone page that works offline
node tests/page.js                   # plays that page in real time: song timing on the audio clock, frame rate, script time, a save after a reload
```

The build needs Python and Pillow. `gen/make_font.py` is only for changing the typeface.

The song (`gen/audio/theme_a.mp3`, `theme_b.mp3`) and `builds/` are not in the repository, because the repository is public and the song's rights are not ours. In a fresh checkout, get the song from the owner and run `python3 tools/theme.py song.mp3` before building.

## The first area

`docs/STORY_PART_1.md` is the order of events, `docs/BUILD_PART_1.md` the formats. The valley, its buildings, rooms, landmarks and signs are our own designs; the reference video only gives the order of events. All in `render/`, built in Blender with `cold_block/render/`:

- `layout.py`: the valley and the three rooms in metres, and the spots the game uses. `nature.py`: ground, cliffs, water, plants. `town.py`: houses, bridge, props. `sites.py`: field lab, dig, gate, landmarks. `rooms.py`: bedroom, kitchen, lab hall.
- `solids.py`: every solid part leaves its footprint while it is built, so picture and collision agree. `with walkable():` marks what people stand on.
- `export.py`: writes `gen/world/`. The upper layer is the same picture where the thing seen is above 2 m and a person can come near it, so the two layers always add up to the full picture. Blocks overlap and are blended, so tile borders do not show.
- `check_way.py`: proves from the finished maps that Route 1 has one way through and that every spot can be reached.
- The camera leans 28 degrees, more than Cold Block's streets, because front doors matter here.

```bash
pip install bpy numpy pillow scipy scikit-image
export CB_RENDER_CACHE=/some/folder/outside/the/repo
cd render
python3 town.py home 90 112 32 46 40 6       # looks at places: name, x0 x1 y0 y1 in metres, pixels per metre, samples (repeat for more)
python3 export.py data && python3 check_way.py                 # after any change to the layout
python3 export.py look valley 60 6           # final valley; RESUME=1 goes on with a stopped one. Rooms: 80 32
python3 export.py cut valley                 # only cut the tiles again
```

## How it works

- **One sprite, one loop, no clones.** `tick` (in `gen/game_run.py`) works out what is on screen and writes the picture list, back to front: `DC` costume number, `DX DY` place, `DS` size, `DG` ghost, `DB` brightness, `DR` turn, `DN` how many. Only when the list differs from the last one does `paint` stamp all of it with the pen, so a still screen costs nearly nothing. The pen must be in high quality mode, which the TurboWarp comment in the project turns on.
- **Clock.** `T` is seconds since the green flag and every picture in the opening is a function of it (`gen/timeline.py`), so a slow machine drops frames and never falls behind the song. `Clock` runs the song: `SongAt` is when the second part starts next, and it begins on the frame nearest to that.
- **A picture behind the credits** is one line in `PICTURES` in `gen/timeline.py` (place, size, drift, times) and a PNG in `gen/art/title/` with its entry in that `index.json`. The Jockstar logo is the only one now.
- **Changing the song:** replace the two files in `gen/audio/` and the numbers in `MUSIC` in `gen/timeline.py`. Nothing else names them.
- **Screens.** `Scr`: `o` opening and title, `m` menu, `e` menu without a save, `l` More Adventures, `r` which one to replace, `c` is that sure, `w` the adventure. `go(screen, seconds)` fades there, `arrive` sets the first choice, `Sel` is the chosen item. Clickable boxes are the table `HITS`, places are in `gen/art_ui.py`.
- **The chosen thing is mint, everything else is dark grey.** The card stays mint and goes a shade darker while something else is chosen.
- **Keys.** `Held` remembers every key until it comes up, so a key counts once and never on the next screen. `Lock` drops anything else that goes down in the frame a screen changes. The pointer only takes over when it moves or clicks.
- **Text** is outlines from `gen/art/ui/font.json`. Fixed text is one picture per line. Names and numbers are stamped letter by letter with the font's widths and kerning (`write`), white glyphs tinted with brightness, narrowed to fit their room. A letter is found by putting its costume on, because Scratch lists do not tell capitals from small letters.
- **Names:** Scratch cannot see Caps Lock. The first letter of each word is a capital, the others with Shift.
- **Saves** are three texts in the Local Storage extension, namespace `aethermon`, keys `save1`-`save3` and `last` (form: see The adventure). A text that is not exactly that counts as an empty place.
- **Pictures** sit inside SVGs because TurboWarp draws plain bitmaps with hard pixels. Smoke is the exception: small bitmaps shown larger, since full-size textures would take hundreds of megabytes. Each is stamped twice, half a pixel of its own apart, to soften the pixel steps; the build thins their alpha so the density stays the same. The large pictures are drawn once in the dark after the shutters, so nothing stutters later.
- **Tests** step the game frame by frame on a virtual clock (`tests/session.js`; `tests/play.js` walks, talks and duels through the game's own keys, finding its way on the map of solid cells; `Date.now` and `performance.now` both stand still between frames) and read the picture list. `tests/vendor/local-storage.js` is the extension file as extensions.turbowarp.org serves it (MIT and MPL-2.0).
