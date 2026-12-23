# Grand Seas: technical notes

Grand Seas is a 2D top-down vector adventure game for TurboWarp (960x540 widescreen since v0.13, 30 FPS logic with TurboWarp interpolation for smooth motion), in the spirit of One Piece, Blox Fruits and Rell Seas. The legendary treasure is the **Grand Tide**. The project was called **Sunken Crown** until v0.12, and the in-game title, logo and file names still say Sunken Crown because no rename build has been made yet.

The game is not edited in the Scratch editor. A Python generator in `gen/` writes the whole `.sb3` (sprites, scripts, vector costumes).

## Project rules (from the owner)

- No difficulty setting. Challenge comes from player skill and powers.
- Menu text stays still, with no bobbing or sliding. The main menu and Options are ONE sprite (MainMenu, using clones).
- No code rot: when something changes, remove unused blocks, variables, costumes and broadcasts. The audit must stay CLEAN.
- No placeholder or fake functionality. Anything that looks usable must work.
- Preserve existing systems. Integrate new features into the dialogue, quest, combat and save engines that already exist, instead of rebuilding them.
- It must run well on a Chromebook: few clones, run-without-screen-refresh custom blocks, data in lists.
- Designs must be original. Do not copy copyrighted designs (swords, characters, logos).
- Do not change things that weren't asked for.
- Implement directly and fix obvious issues as you go. Do not spend time on repetitive testing or long test reports.
- Ask at most one question, and only if it's needed. Otherwise pick a sensible default and say what was picked.
- Settings live in the list "Settings" (1-4 volumes 0-16, 5-9 game, 10-13 controls, 14-17 display). New systems read from it.

## Build, audit, test

```bash
cd gen
python3 build.py ../builds/Grand_Seas_v0_13.sb3   # prints "ok <assets> assets <blocks> blocks"
python3 ../tools/audit.py ../builds/Grand_Seas_v0_13.sb3   # must print CLEAN
```

Screen size lives in one place: `SCR_W, SCR_H` (960x540) and `SCR_HW, SCR_HH` at the top of `gen/lib.py`. Every screen-space layout (HUD anchors, panels, menus, full-screen art, culling margins, camera clamp) derives from them, so never write bare 640/480/960/540 literals. The TurboWarp config comment (`cfg` in build.py) carries the stage size, 30 FPS, maxClones 400 and interpolation.

Package a build as a standalone game page (autoplays, fills the window, fullscreen button, no TurboWarp UI):

```bash
cd tests && node package.js ../builds/Grand_Seas_v0_13.sb3     # writes builds/Grand_Seas_v0_13.html
node tour.js out/tour                                            # screenshots of every screen + out/tour/contact.png
```

Block IDs are random on each build, so two builds of the same source won't be byte-identical. The block and costume counts per sprite do match.

### Test harness: TurboWarp runtime, jump anywhere

`tests/` runs builds on TurboWarp's own runtime: the TurboWarp VM (`scratch-vm` from github:TurboWarp/scratch-vm, pinned) headless in Node, and the TurboWarp player (`@turbowarp/packager` scaffolding, with TurboWarp's renderer) in Chromium for screenshots. The project's TurboWarp config (30 FPS, maxClones 400, compiler) applies in both.

**Never play through the game to reach a point. Jump there.** `tests/gs.js` (and `tests/harness/`) boots a build, loads a generated SC6 save code through the game's own LOAD GAME path, and puts the player at a named spot:

```bash
cd tests && npm install
node gs.js list                                    # scenarios + jump targets (actors, zones, discoveries, items)
node gs.js jump chief                              # headless: prints the game state at the Bandit Chief fight
node gs.js jump shusui-seal --keys "e,wait:1" --shot out/seal.png      # input script + TurboWarp-rendered screenshot
node gs.js jump swords --state '{"equip":{"sword":"shusui"}}' --at mara --set HP=10 --run 3
node gs.js jump new --level 9 --gold 5000 --at "Bandit Camp"
node gs.js code shusui-return                      # a real save code to paste into LOAD GAME on turbowarp.org
node gs.js repl chief                              # live session with `g`
```

From a script: `const g = await require('./harness').open({ render })`, then `await g.jump(name | {state, at, set})`, `g.press/hold/keyDown/keyUp/mouse`, `g.step(frames)/seconds(s)/until(expr)`, `g.get/set/item/setItem`, `g.sprites(name, filter)`, `g.status()`, `g.shot(file)` (render only), `g.errors()`.

- Scenarios live in `tests/harness/scenarios.js` (state fields mirror the SC6 save). Add one when a new feature needs a starting point. When the save format changes, update `saveFields` there too (it throws if the field count drifts).
- Jump targets and item names come from the generator through `tools/world_json.py`, so they follow `gen/` automatically.
- Time is virtual: the VM is stepped frame by frame and `Date.now()` only advances with the frames, so 10 game seconds take about 0.15 s headless and a jump takes about 30 ms. Waits are written in frames or game seconds (`g.seconds(2)`), never real time.
- Headless fidelity: the harness requests a redraw wherever TurboWarp's renderer would, so loops run once per frame like in the real player. (Plain headless scratch-vm runs them several times per frame.)
- Every jump restores the project's initial state before the green flag (same as reopening the file), so timer-based cooldowns from an earlier run can't leak into the next one.
- Render mode: the first jump takes about 30 s while Chromium rasterizes the art. Later jumps plus a screenshot take under 1 s.

The older suites (`sword_test.js`, `life_test.js`, `test10.js` generated by `mk_test*.py` from `test5.js`, `abilities.js`, `npc.js` and `quest.js`) still run, now on the TurboWarp VM, but they wait in real time (`test10.js` takes ~25 min) and poll short-lived effects with real-time sleeps, so a few effect and energy checks are flaky there. New checks should use the harness. `shots11.py`/`shots12.py` load `render.html`, which now uses the TurboWarp player.

## Generator layout (`gen/`)

- `lib.py`: the block DSL: `setv, chv, if_, ifelse, repeat, until, item, replace, addl, delitem, join, mathop, rround, call, define, Arg, B, costume, gotoxy, point, setsize, seteff, show/hide, front, clone, wait, toast, fxpush, onscreen, can_act, open_panel` and more.
- `build.py`: execs `game_stage.py`, then `game_sprites.py`, then `game_panel.py` in one shared namespace, then writes the `.sb3`. Order matters: a name must be defined before a later file uses it.
- `game_stage.py`: stage scripts and data tables (ACTORS, DIALOGS, MOVES, DISCOVERIES, BOUNTIES, MILESTONES, SWORD_OF, COMBOS, HEAVY, SW_MOVES), the hit pipeline, the quest engine, the notify queue and the save/load code.
- `game_sprites.py`: Avatar, Enemy, NPC, Fx, Ambient, HUD and other sprites.
- `game_panel.py`: the Panel sprite (dialogs, shops, stats, pause, save code, Quest Journal, Bounty board).
- Art modules (SVG costumes): `art_map.py` (Driftwood Cay tiles, HOUSES, ROADS, SOLIDS, ZONES), `art_world.py` (characters, ICONS), `art_npc.py`, `art_fx.py` (move animation frames), `art_life.py` (ambient life), `art_quest.py` (cards, journal), `art_menu.py`, `art_sword.py` (v0.12 swords, poses, sheaths, icons).
- **Map scenery:** trees and bushes are `<symbol>`s in `art_map.SYMS` (oak/elm/apple/wood canopies, fir/firw tiers, palms, bushes), drawn at 2x and placed with `use()`; each tile's `<defs>` carries only the symbols it uses, and the overhead layer gets shadow-free `_o` copies. Ground shadows use fill `#0b2a10` (that is how `_SHADOW` strips them from the overhead copy). Roads are `road_mk` + `road_edges` chunks; tents are `tent()`; stalls are `stand_*` in art_npc. Check new tile SVGs parse as XML (a duplicate attribute makes the browser drop the whole tile).

## Key systems

- **World:** Driftwood Cay is a 3200x2400 world in 12 vector tiles of 800x800. Its zones are the village, Whispering Woods, Bandit Camp (NE), Raider Beach (W), Training Grounds + Dojo (NW), Lily Pond and Driftwood Harbor (SE).
- **Collision:** `M.SOLIDS` (art_map COLLISION section) holds ground footprints only: house front wall base back to the far eave (`house_solid`), tree trunks (`tree_trunk`), counters, fences, rocks, water (boxes approximate circles/ellipses). The stage buckets them into a 160 px grid (SGS/SGN/SGI) so `can walk` and `enemy walk` only scan their own cell. `move player` moves each axis separately, retries a blocked step at 1/2 and 1/4, and nudges up to 18 px round corners.
- **Roof layer:** items added with `over=rect` (roofs, canopies, tents, umbrellas) plus the stall/board sprites (`ROOF_PROPS`) are copied into 12 overhead tiles (`M.overhead_tiles`). While the player stands in an over rect (`roof check`, grid OG*), the Roof sprite shows the tile next to the player above the characters at ghost `ROOF_GHOST`; the opaque copy in the ground tile keeps everything else unchanged.
- **Hit pipeline:** every hitter writes EDmg, EKb, EStun, EBurn and EFear for each enemy slot, and the Enemy applies them. Combo and hit-stop live in `apply_hit`. Fire patches use combo=0, and hit-stop applies only to melee (gHS).
- **NPCs:** top-down art comes from the `fig()` kit in `art_npc.py` (own torso width, forearms, open/closed hands, creases, shoes on stride frames). Each NPC has costumes `npc{i}_i1..i3` driven by the IdleSeq timeline strings; Sera also has `npc5_w1..w4`, villagers `vil{k}_0` (standing) and `_1.._4` (walk). NPCs turn smoothly toward TD and face the player while near, hovered, or in their dialog/shop (stage TalkI from the TalkOf list). Villagers and Sera walk with the sprite's `npc step` / `npc walk` procs (the shared grid collision, axis slide, give up after ~1.5 s stuck). Y-sort: characters publish what they draw into ChC/ChX/ChY/ChD/ChS, and one overlay clone made at Build Air (above the player and the Roof layer) redraws the one standing just south of the player. Labels (bubbles, nameplates, CLICK badges, quest marks) are also made at Build Air so roofs never cover them.
- **Quests:** Captain Rook's chain uses QStep/QActive/QProg (0 none, 1 active, 2 done means return to turn in). Notification cards go through the `notify` proc and the NoteQ/NoteP lists. The Journal opens with L.
- **Fruits:** Gust, Ember, Volt and Pebble, with 4 moves each on Z X C V (MOVES table). Energy is 100 + 5 per Fruit point.
- **Haki:** F Armament (Lv 3), Q Observation (Lv 6), R Conqueror's (after the Bandit Chief).
- **Swords (v0.12):** `SWORD_OF = {4:1 rusty, 8:2 sailor, 5:3 saber, 11:4 shusui}`. The tables expand into lists CbN, CbAnim, CbDur, CbOff, CbRad, CbMul, CbKb, CbStun, HvCD, HvMul, SwMvN, SwMvCost, SwMvCD, SwMvMul, SwCD, SwCDLen. Each tick the stage computes SwIdx, MSet (>4 means the sword move set) and SwPose from SwA/SwT0/SwDur (anim 1 A, 2 B, 3 thrust, 4 wide, 5 heavy release, 6 windup, 7 spin). Avatar layer 3 shows costume `w{SwIdx}_{SwPose}`, and layer 7 shows the sheath `sh{SwIdx}`. J is the combo, K is the heavy (Fx "swh"), and Z/X/C are sword moves while ActiveSlot==2.
- **Adding a sword:** add its art in `art_sword.py`, an item row, then SWORD_OF, COMBOS, HEAVY, SW_MOVES and its Fx kinds.
- **Hidden quest "The Weight of the Past":** ShuQ runs 0-3, and the stage watcher LastShuQ fires notify ns_1..3. The actors are KADE_I=13, DOOR_I=14, EXIT_I=15 and SEAL_I=16. The room interior sits at RCX,RCY=-1250,880 (300x200). Other names: HOUSE_DOOR=(-605,-462), SEAL_POS=(-1215,-565), the InDoor flag and the "leave house" proc.
- **Save codes (SC6, 51 fields):** `SC6|name|look x6|level|xp|points|stats x5|gold|owned x10|equip x3|slot|qstep|qactive|qprog|trackpin|disc|miles|chest|title|kills|maxcombo|bclaimed|bstate x3|bprog x3|shusui|sidequest|checksum`. The checksum covers fields 3..50 (`call("checksum",48)`). The loader upgrades SC1 through SC5. Any new save field means a new SC version plus an upgrade path.

## Scratch / TurboWarp gotchas learned the hard way

- A hidden loop without screen redraw doesn't yield a frame. Put `wait(0)` in each iteration (TICK()).
- A boolean inside `join` becomes "true"/"false", so costume names must match those strings.
- Fx `spawn()` clobbers V/Tv/D on the parent. Keep values you need in "Life".
- The stage's `notify` uses gI, so watchers and loops that call it need their own loop vars (gD/gQ).
- The Panel can't call stage procs directly. Use a stage-side watcher variable (as LastShuQ does).
- The headless VM ignores `setsize` because there's no renderer. Check sizes with the renderer screenshot scripts.
- Clone budget: ambient glints and foam are 6+6 clones that hop near the camera. Watch the total against the 400 cap.
- Define custom procs before the code that calls them (forward references raise NameError at build time).
- TurboWarp's renderer ignores clip-path (and masks) in costumes. Make shapes fit instead (portrait shoulders follow the r48 frame circle).
- Art style kit: `ck_*` helpers in lib.py (shadow tone lower-right, light from top-left, outline = dark shade of the part's own colour, one weight). New art should use them so everything stays one style.
