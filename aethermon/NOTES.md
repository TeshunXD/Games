# Aethermon: notes

A new TurboWarp game, built from scratch by a Python generator. **960x540, 60 FPS**, interpolation off. The old Aethermon (0.2) is reference only: none of its art, sounds or code is used here.

Part 1 is the opening (loading, credits, logo, title screen) and the main menu.

## Rules

- Original art and names. The reference video shows the timing, layout and mood to match. Never trace, sample or copy its logo, characters or textures, and never use the names Pokemon, Roria, Mitis, Cheshma, Gale Forest or Loomian.
- **The music is the one exception.** The theme song is supplied by the owner and comes from Pokemon Brick Bronze, so its rights are not ours. It needs replacing, or permission, before any public release. The exception covers the music only; every other sound is original.
- It must not look AI-made: no glossy gradients on everything, no glow on everything, no random sparkles, no generic rounded-sans-in-a-teal-pill. Few elements, exact spacing, one idea per screen, big areas of plain black.
- No fake buttons. Anything that looks usable works. Nothing decorative pretends to be a feature.
- Menu text stays still.
- Runs well on a Chromebook: one loop, few clones, no texture wider or taller than 2048 px, all pictures together under 80 MB decoded.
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

New Game asks the trainer's name (1-12 characters, own on-screen name box, typed with the keyboard), writes a real save in the first free slot, and if all three are full asks which to replace, with a clear confirm. New Game and Continue then fade to a plain black card saying the trainer's name and that the first town is the next part, and any key goes back to the menu. Time played counts only while that adventure is open. Saves persist through TurboWarp's own Local Storage extension.

## Who makes what

| Files | Owner |
|---|---|
| `gen/art/title/`, `tools/title_art.py` | title: logo, subtitle, silhouette, loading emblem. `jockstar.png` is **the owner's own logo**: used unchanged, and not made or written by any script |
| `gen/art/smoke/`, `tools/smoke.py`, `gen/art/shutter/`, `tools/shutter.py` | smoke bursts, loading shutters |
| `gen/audio/theme_a.mp3`, `theme_b.mp3` | the owner's song (see Rules), prepared by the coordinator |
| the rest of `gen/audio/`, `tools/sounds.py` | the interface sounds |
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
python3 gen/build.py --draft         # the same with labelled stand-ins
python3 ../grand_seas/tools/audit.py builds/Aethermon.sb3     # must print CLEAN
(cd ../grand_seas/tests && npm install)         # once; the tests borrow the repo's TurboWarp player
node tests/check.js                  # every part, three at a time, under two minutes
node tests/check.js skip save        # only these: timeline title skip held keys mouse save slow
node tests/shots.js                  # screenshots/*.png at 2x
node tests/package.js                # builds/Aethermon.html, one standalone page that works offline
node tests/page.js                   # plays that page in real time: song timing on the audio clock, frame rate, script time, a save after a reload
```

The build needs Python and Pillow. `gen/make_font.py` is only for changing the typeface.

The song (`gen/audio/theme_a.mp3`, `theme_b.mp3`) and `builds/` are not in the repository, because the repository is public and the song's rights are not ours. In a fresh checkout, get the song from the owner and run `python3 tools/theme.py song.mp3` before building.

## The first area

`docs/STORY_PART_1.md` is the order of events. `render/layout.py` is the map in metres (one valley: town, river, dig, lab, Route 1), `render/nature.py` and `render/town.py` build it in Blender with `cold_block/render/`. The camera leans 28 degrees, more than Cold Block's streets, because front doors matter here. Not in the game yet.

```bash
pip install bpy numpy pillow scipy
export CB_RENDER_CACHE=/some/folder/outside/the/repo
cd render && python3 town.py home 89 113 31 46.5 40 20 1      # name, x0 x1 y0 y1 in metres, pixels per metre, samples, grass (0 = none)
```

## How it works

- **One sprite, one loop, no clones.** `tick` (in `gen/game.py`) works out what is on screen and writes the picture list, back to front: `DC` costume number, `DX DY` place, `DS` size, `DG` ghost, `DB` brightness, `DR` turn, `DN` how many. Only when the list differs from the last one does `paint` stamp all of it with the pen, so a still screen costs nearly nothing. The pen must be in high quality mode, which the TurboWarp comment in the project turns on.
- **Clock.** `T` is seconds since the green flag and every picture in the opening is a function of it (`gen/timeline.py`), so a slow machine drops frames and never falls behind the song. `Clock` runs the song: `SongAt` is when the second part starts next, and it begins on the frame nearest to that.
- **A picture behind the credits** is one line in `PICTURES` in `gen/timeline.py` (place, size, drift, times) and a PNG in `gen/art/title/` with its entry in that `index.json`. The Jockstar logo is the only one now.
- **Changing the song:** replace the two files in `gen/audio/` and the numbers in `MUSIC` in `gen/timeline.py`. Nothing else names them.
- **Screens.** `Scr`: `o` opening and title, `m` menu, `e` menu without a save, `l` More Adventures, `n` name, `r` which one to replace, `c` is that sure, `g` the plain card. `go(screen, seconds)` fades there, `arrive` sets the first choice, `Sel` is the chosen item. Clickable boxes are the table `HITS`, places are in `gen/art_ui.py`.
- **The chosen thing is mint, everything else is dark grey.** The card stays mint and goes a shade darker while something else is chosen.
- **Keys.** `Held` remembers every key until it comes up, so a key counts once and never on the next screen. `Lock` drops anything else that goes down in the frame a screen changes. The pointer only takes over when it moves or clicks.
- **Text** is outlines from `gen/art/ui/font.json`. Fixed text is one picture per line. Names and numbers are stamped letter by letter with the font's widths and kerning (`write`), white glyphs tinted with brightness, narrowed to fit their room. A letter is found by putting its costume on, because Scratch lists do not tell capitals from small letters.
- **Names:** Scratch cannot see Caps Lock. The first letter of each word is a capital, the others with Shift.
- **Saves** are three texts in the Local Storage extension, namespace `aethermon`, keys `save1`-`save3` and `last`: `AE1|name|seconds|year|month|day|badges|aetherdex|check`. A text that is not exactly that counts as an empty place. The adventure being played is written every ten seconds and on leaving.
- **Pictures** sit inside SVGs because TurboWarp draws plain bitmaps with hard pixels. Smoke is the exception: small bitmaps shown larger, since full-size textures would take hundreds of megabytes. Each is stamped twice, half a pixel of its own apart, to soften the pixel steps; the build thins their alpha so the density stays the same. The large pictures are drawn once in the dark after the shutters, so nothing stutters later.
- **Tests** step the game frame by frame on a virtual clock (`tests/session.js`; `Date.now` and `performance.now` both stand still between frames) and read the picture list. `tests/vendor/local-storage.js` is the extension file as extensions.turbowarp.org serves it (MIT and MPL-2.0).
