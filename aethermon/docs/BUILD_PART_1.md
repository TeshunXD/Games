# Part 1: how the pieces fit

`STORY_PART_1.md` says what happens. This says who makes what and in what form, so the pieces fit without anyone waiting. The rules in `../NOTES.md` and `/docs/TOP_DOWN_STYLE.md` hold for everything.

Owner's words: the look of `screenshots/world/` is approved; **characters must not look uncanny**; Route 1 is **one way through**; wild battles, catching and running away come later (grass is on the map, nothing jumps out yet, nothing pretends to).

## Space

- Map metres (x east, y north) as in `render/layout.py`. Shown at **40 stage units per metre** across, `40 * cos(28°)` = 35.318 per metre north-south. So the stage shows 24 x 15.3 m. Height z moves a thing up the screen by `40 * sin(28°) * z` = 18.78 per metre.
- Heading: 0 = east, counting anticlockwise in steps of 22.5 degrees (4 = north, 8 = west, 12 = south).
- Light: sun from the south west (`daylight()` in `render/town.py`). Interiors: soft daylight from their windows plus lamps.

## 1. World (`gen/world/`, `render/`)

Places: `valley`, `bedroom`, `kitchen`, `lab`. `gen/world/index.json`:

```json
{"valley": {"w": 150, "h": 86, "x0": 0, "y0": 0,
  "ground": [{"file": "valley_g_0.webp", "x": 0, "y": 86, "w": 16, "h": 16}],
  "over":   [ ...same form, only tiles with something in them... ],
  "cell": 0.25, "solid": "valley_solid.txt",
  "spots": {"home_door": [101, 39.2], "...": [0, 0]}}}
```

- Tile `x, y` = its north west corner, `w, h` = its size, all in map metres. No picture wider or taller than 1024 px. The pixels per metre is the owner's choice of sharpness against memory (aim: sharp at 1.5x stage size or better; the tiles touching one screen together under 40 MB decoded, the whole `gen/world` under 16 MB as files).
- `over` holds only what is **above z = 2.0 m** (roofs, crowns, arch, pole tops, wires, mesa and south rim), with alpha. The game draws ground, then people, then over. A person right in front of a wall is therefore drawn over the wall, and behind a house is hidden by the roof. Shadows stay in the ground picture. Laid over each other the two must match the full render without a seam.
- `*_solid.txt`: one line per row of cells, **first line = southernmost**, one character per cell: `0` free, `1` solid, `2` tall grass, `3` the bridge deck (free). A person is a circle of 0.28 m radius; the map holds the true footprints, not widened. Only footprints on the ground, not what hangs overhead.
- `spots` (metres): `home_door, jake_door, lab_door, dig, plaza, bridge_w, bridge_e, gate`; bedroom: `bed, stand, stairs`; kitchen: `stairs, door`; lab: `door, prof, table, mom, dad, jake, battle`. More are welcome.
- The gate at the end of Route 1 (66, 78) is a real, shut gate with a sign; the end of this part.

## 2. People (`gen/people/`, `render/people.py`)

`gen/people/index.json`: `name -> {"file", "w", "h", "ax", "ay"}` in stage units, anchor = the point on the ground between the feet; files at 2x, cropped tight. Names: `<who>_<pose>_<heading>`, e.g. `boy_w3_12`.

- `boy`, the player: walk `w0`..`w7` and `s` (standing) in 16 headings. `jake, mom, dad, prof`: `w0`..`w7`, `s` in 8 headings (0, 2, ... 14). `aide1, aide2, town1, town2, town3`: `s` in 8 headings. Bed: `boy_sleep`, `boy_sit` (for the bedroom's camera, one heading each).
- `card_boy` (head and shoulders for the Trainer Card, about 150 x 150) and `duel_jake` (full figure from the front, about 200 tall) and `duel_boy` (from behind) for the battle.
- About 1.75 m tall for a grown-up, 1.5 for the boy and Jake, heads a little larger than life. **Clean, friendly, stylised figures like good vinyl toys**: simple eyes, no realistic skin, no realistic lips or teeth, no stare. Readable at 60 px.

## 3. Aethermon and the battle's pictures (`gen/mons/`, `render/mons.py`)

Same index form, anchor = the ground under the body.

- Four creatures of our own: three starters (nature, fire, water) and Jake's (plain type). For each `<name>_front_0..7` (faces the viewer three-quarters, turned to the left, an idle loop, about 170 tall on stage), `<name>_back_0..7` (seen from behind at the lower left, about 230 tall), `<name>_pick` (for the choice, about 190 tall).
- `battle_lab` (960 x 540, the lab's hall seen from eye height, with the two places to stand), move effects as short strips `fx_<move>_0..`, `ball_0..7` (the capture item turning, our own design, not a red and white ball), `keepsake` (the gift from the dig, about 260 wide), `card_dex`.
- `gen/mons/mons.json`: per creature `name, type, line` (one sentence) `, hp, atk, def, spd` (at level 5), `moves` (4 for each: `name, type, power, accuracy, uses, effect, fx`), and the type chart.

## 4. The game (`gen/*.py`, `tests/`, `builds/`)

Reads the three folders above through their index files; `--draft` stands in for whatever is not there yet.
