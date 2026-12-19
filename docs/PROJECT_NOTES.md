# Grand Seas: technical notes

Grand Seas is a 2D top-down vector adventure game for TurboWarp (640x480, 30 FPS), in the spirit of One Piece, Blox Fruits and Rell Seas. The legendary treasure is the **Grand Tide**. The project was called **Sunken Crown** until v0.12, and the in-game title, logo and file names still say Sunken Crown because no rename build has been made yet.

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

Block IDs are random on each build, so two builds of the same source won't be byte-identical. The block and costume counts per sprite do match.

Tests use scratch-vm in Node (headless) plus a Playwright page for screenshots:

```bash
cd tests && npm install
node sword_test.js ../builds/X.sb3      # v0.12 sword + Shusui quest checks (~70)
node life_test.js  ../builds/X.sb3      # v0.11 island life checks
python3 mk_test6.py && python3 mk_test7.py && python3 mk_test8.py && python3 mk_test9.py && python3 mk_test10.py
node test10.js ../builds/X.sb3          # full regression (~220 checks, ~25 min)
python3 shots12.py ../builds/X.sb3      # renderer screenshots (needs playwright + chromium)
```

The `mk_test*.py` scripts generate `test10.js` from `test5.js`, `abilities.js`, `npc.js` and `quest.js`. Run them from `tests/`. Run suites one at a time, because the machine has about 2 cores. The tests override TurboWarp's clone cap with `Object.defineProperty(vm.runtime.constructor,'MAX_CLONES',{get:()=>400})`, since the project sets maxClones 400 in its TurboWarp config.

## Generator layout (`gen/`)

- `lib.py`: the block DSL: `setv, chv, if_, ifelse, repeat, until, item, replace, addl, delitem, join, mathop, rround, call, define, Arg, B, costume, gotoxy, point, setsize, seteff, show/hide, front, clone, wait, toast, fxpush, onscreen, can_act, open_panel` and more.
- `build.py`: execs `game_stage.py`, then `game_sprites.py`, then `game_panel.py` in one shared namespace, then writes the `.sb3`. Order matters: a name must be defined before a later file uses it.
- `game_stage.py`: stage scripts and data tables (ACTORS, DIALOGS, MOVES, DISCOVERIES, BOUNTIES, MILESTONES, SWORD_OF, COMBOS, HEAVY, SW_MOVES), the hit pipeline, the quest engine, the notify queue and the save/load code.
- `game_sprites.py`: Avatar, Enemy, NPC, Fx, Ambient, HUD and other sprites.
- `game_panel.py`: the Panel sprite (dialogs, shops, stats, pause, save code, Quest Journal, Bounty board).
- Art modules (SVG costumes): `art_map.py` (Driftwood Cay tiles, HOUSES, ROADS, SOLIDS, ZONES), `art_world.py` (characters, ICONS), `art_npc.py`, `art_fx.py` (move animation frames), `art_life.py` (ambient life), `art_quest.py` (cards, journal), `art_menu.py`, `art_sword.py` (v0.12 swords, poses, sheaths, icons).

## Key systems

- **World:** Driftwood Cay is a 3200x2400 world in 12 vector tiles of 800x800. Its zones are the village, Whispering Woods, Bandit Camp (NE), Raider Beach (W), Training Grounds + Dojo (NW), Lily Pond and Driftwood Harbor (SE).
- **Hit pipeline:** every hitter writes EDmg, EKb, EStun, EBurn and EFear for each enemy slot, and the Enemy applies them. Combo and hit-stop live in `apply_hit`. Fire patches use combo=0, and hit-stop applies only to melee (gHS).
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
