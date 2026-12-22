# Grand Seas

A 2D top-down pirate adventure for TurboWarp (960x540 widescreen, 30 FPS with smooth interpolation), generated from Python. Latest build: v0.13 (`builds/Grand_Seas_v0_13.sb3`, plus `builds/Grand_Seas_v0_13.html`, a standalone page: open it in a browser to play fullscreen. The in-game name is still Sunken Crown until the rename build).

## Folders

- `gen/`: the Python generator that writes the whole `.sb3`
- `tools/audit.py`: checks a build for orphan blocks, unused variables, dead broadcasts and similar leftovers
- `tests/`: TurboWarp-runtime test harness (`gs.js`: jump to any point in the game, screenshots), plus the older suites
- `builds/`: built `.sb3` files
- `screenshots/`: reference screenshots and the Driftwood Cay map
- `docs/PROJECT_NOTES.md`: rules, architecture, systems, save format and Scratch gotchas
- `docs/MASTER_PROMPT.md`: the master prompt, status table and changelog

## Setup

You'll need Python 3 for building, plus Node 18+ for the tests (and Playwright with Chromium for screenshots).

```bash
cd gen
python3 build.py ../builds/out.sb3
python3 ../tools/audit.py ../builds/out.sb3   # should print CLEAN

cd ../tests
npm install
node gs.js list                      # jump points
node gs.js jump chief --shot chief.png
node gs.js code shusui-seal          # save code to paste into LOAD GAME
```

To play, open the `.sb3` at https://turbowarp.org.

## Using this with Claude Code

Open the repository in Claude Code. The `CLAUDE.md` at its top loads `grand_seas/docs/PROJECT_NOTES.md` in every session.
