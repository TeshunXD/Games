# Grand Seas

A 2D top-down pirate adventure for TurboWarp (640x480, 30 FPS), generated from Python. Latest build: v0.12 (`builds/Sunken_Crown_v0_12.sb3`; the in-game name is still Sunken Crown until the rename build).

## Folders

- `gen/`: the Python generator that writes the whole `.sb3`
- `tools/audit.py`: checks a build for orphan blocks, unused variables, dead broadcasts and similar leftovers
- `tests/`: headless scratch-vm tests and screenshot scripts
- `builds/`: built `.sb3` files
- `screenshots/`: reference screenshots and the Driftwood Cay map
- `docs/PROJECT_NOTES.md`: rules, architecture, systems, save format and Scratch gotchas
- `docs/MASTER_PROMPT.md`: the master prompt, status table and changelog

## Setup

You'll need Python 3 for building, plus Node 18+ and Playwright if you want to run the tests and screenshots.

```bash
cd gen
python3 build.py ../builds/out.sb3
python3 ../tools/audit.py ../builds/out.sb3   # should print CLEAN

cd ../tests
npm install
node sword_test.js ../builds/out.sb3
```

To play, open the `.sb3` at https://turbowarp.org.

## Using this with Claude Code

Open this folder in Claude Code. To have Claude load the project notes in every session, add this line to `CLAUDE.md`:

```
@docs/PROJECT_NOTES.md
```
