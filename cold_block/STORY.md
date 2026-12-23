# Cold Block: story and script

Keep every line short, direct and plain. People say exactly what they mean. No riddles.

## The story in short

- **Prologue (built):** Marcus fixes a train, drives home, picks Ray up from Lot 40, and finds the police emptying Ray's house. They take Marcus's gun.
- **Main mission 1, "The Packs":** Ray sleeps on Marcus's couch. In the morning he tells Marcus what he owes: two big bags of coke and pills. A man from a rival gang, **Kessler Row**, robbed him of them. Curtis pays $20,000 to whoever brings them back. Marcus says yes to protect his family, and because the money is good. Ray gives him a gun and a Lot 40 bandana to hide his face. At the Kessler Row warehouse a man catches him, and Marcus shoots him. It shocks him. He drops the bandana without noticing, loads the bags and drives home at sunset. Ray hands the bags to Curtis. $20,000, split in half.
- **What the player sees and Marcus does not:** Kessler Row finds the Lot 40 bandana beside the body. That starts the war.

## Flow

1. The prologue ends on Ray's lawn. Card: PROLOGUE, then the title COLD BLOCK.
2. "10:40 AM. Marcus's house." Marcus wakes up and gets out of bed. The player is free: the house, the yard, the garage, the car and the streets, by day.
3. The mission is **optional**. A yellow marker stands at Ray on the couch and on the map. Nothing starts until the player goes there and presses the key.
4. The mission (below). It can fail, and then restarts from the last checkpoint.
5. Afterwards it is night and the player is free again.

## Script

**Waking up.** No talk. Objective: none, only the yellow marker. If the player talks to nobody, nothing nags him.

**1. The talk (living room)**
- MARCUS: What are these packs, Ray?
- RAY: Coke and pills. Two big bags.
- MARCUS: So give them back.
- RAY: I can't. A dude from Kessler Row robbed me.
- MARCUS: Does Curtis know that?
- RAY: He don't care. He wants his bags.
- MARCUS: Where are they now?
- RAY: Kessler Row's warehouse on Slip Road. One man watches it.
- RAY: Curtis is paying twenty grand to get them back.
- MARCUS: Twenty grand?
- RAY: Half is yours.
- MARCUS: That's more than I make in three months.
- MARCUS: And they leave the family alone?
- RAY: That's the deal.
- RAY: Take my gun. And take this. *(hands him the pistol and the bandana)*
- MARCUS: This is a Lot 40 bandana.
- RAY: Cover your face with it.
- MARCUS: I grab the bags and I leave. That's it.

**2. The drive.** Objective: Drive to the {warehouse}. No talk.

**3. The warehouse.** Objectives: Get {inside}, then Find the {bags}.
- KESSLER ROW GUARD: Hey! Get away from those bags!
- MARCUS: I just want the bags, man.
- GUARD: You're Lot 40? You're dead! *(goes for his gun)*
- Objective: {Shoot} him. The player aims and fires. Too slow: Marcus is shot, the mission fails, retry from here.
- MARCUS: Oh, God.
- MARCUS: I shot him. I really shot him.
- *(the bandana slips off and falls beside the body; the camera shows it for a moment, Marcus does not look)*
- MARCUS: Get the bags. Just get the bags.
- Objective: Put the {bags} in your car (0/2, then 1/2). He carries one at a time.

**4. The drive back.** The sun goes down on the way. Objective: Take the bags to {Ray}.
- RAY *(outside the house)*: You got them! Both of them?
- MARCUS: Both.
- RAY: What happened?
- MARCUS: The guard pulled a gun. I shot him.
- RAY: Is he dead?
- MARCUS: Yeah.
- RAY: Okay. Let's just get rid of these.
- Objective: Drive to {Curtis}. It is the alley from the prologue.

**5. The handoff (Ray carries the bags)**
- RAY: Two bags. Everything's there.
- CURTIS: Took you long enough. Who got them?
- RAY: My cousin.
- CURTIS: By himself? *(looks at Marcus)* Pay them.
- CURTIS: Twenty thousand. Me and Ray are good.
- CURTIS: You ever need work, come see me.
- *(back at the car)* RAY: Ten for you, ten for me.
- MARCUS: We're done with them, Ray.
- RAY: We're done.
- Card: THE PACKS, mission complete, $10,000.

**6. The warehouse, night (nobody controls anything)**
- KESSLER ROW MAN: They killed him. The bags are gone.
- KESSLER ROW BOSS *(picks up the bandana)*: Lot 40.
- KESSLER ROW BOSS: Then we kill Lot 40.

# The plan for building it (shared by everybody working on it)

Three branches: `cb/world`, `cb/cast`, `cb/game`. Each commits small and often, so the others can `git merge` it. Only the owner edits a file.

| Branch | Owns |
|---|---|
| `cb/world` | `gen/district.py`, `gen/warehouse.py`, `render/district*.py`, `render/blocks.py`, `render/warehouse.py`, `render/export_district.py`, `gen/map/d_*`, `gen/map/n_*` (day), `gen/map/w_*` (warehouse), `district*.json` |
| `cb/cast` | `gen/house.py`, `render/house.py`, `render/cast*.py`, `gen/map/h_*` (house inside), `gen/map/c_*`, `cast.json`, `house.json`, `gen/art_icons.py` |
| `cb/game` | all other `gen/*.py`, `tests/`, `NOTES.md` |

## Places

- **Marcus's house** stays at the far west end of Alder Street on the south side, across from Ray's. The camera only ever sees tops and faces that look south, so the house shows its front to the south: a driveway comes in from Alder Street along one side of the lot and opens into a front court south of the house, with the front yard, the porch and the garage door all facing the camera. New ground: about x 0-34, y 58-91.
- **The way to the warehouse:** by day the snow is cleared from the north end of Halloran Street. It goes on north over a canal bridge to Slip Road, and west to the warehouse yard on the north side of Slip Road, its front facing south behind a rolling gate that stands open. New ground north of y 142. From Marcus's house it is about 450-600 m.
- **Inside** are two separate rooms the player enters through a door with a short fade: `gen/house.py` (living room open to the kitchen, bedroom, small hall, bathroom door that stays shut) and `gen/warehouse.py`. Both lean like the street, with the south walls cut low so nothing hides the player.
- `Area`: 1 station, 2 street, 3 Marcus's house, 4 warehouse.

## Data both sides rely on

- `district.py` keeps its present names and meaning, so the prologue goes on working. Added: `ROADS`, `CLOSED_DAY` (what closes the roads by day; `CLOSED` stays for the night), `SOLIDS_DAY` when it differs from `SOLIDS`, `HOME_DOOR`, `HOME_PARK` (x, y, heading: where his car stands in the morning), `HOME_STOP` (where a car stops for the house), `GARAGE`, `YARD_GATE`, `WARE_PARK`, `WARE_DOOR`, `RAY_WAITS`.
- `house.py` and `warehouse.py`: `ROOM` (x0, y0, x1, y1), `SOLIDS`, `LAMPS`, `DOOR` (where he stands coming in), `EXIT` (where the key leaves), `SPOTS` (name -> x, y, heading). House spots: `bed`, `wake`, `couch`, `ray_sits`, `talk`, `tv`, `fridge`, `sink`, `window`, `closet`. Warehouse spots: `bag1`, `bag2`, `guard_from`, `guard_stands`, `body`, `bandana`, `marcus_stands`, `boss`, `man`.
- Pictures follow the present scheme: name -> `[w, h, x, y]` in a json, files at 2x, inside `gen/map/`.
- **Light:** day is rendered. Sunset is the day pictures under a colour laid over them, with lamps and windows glowing; night is the present render. Never have more ground pictures in memory than one time of day needs, if TurboWarp allows it.
