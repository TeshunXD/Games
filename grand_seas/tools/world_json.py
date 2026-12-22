# Dump the generator's world data (actors, zones, items, discoveries...) as JSON for the test harness.
# usage: python3 tools/world_json.py [out.json]      (runs the generator in memory; writes nothing else)
import sys, os, json, io, contextlib, tempfile
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
GEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen")
os.chdir(GEN); sys.path.insert(0, GEN)
ns = {"__name__": "world_json"}
tmp = os.path.join(tempfile.gettempdir(), "gs_world_probe.sb3")
sys.argv = ["build.py", tmp]
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("build.py").read(), ns)
os.remove(tmp)
M = ns["M"]
out = {
    "spawn": list(ns["SPAWN_PT"]),
    "actors": [{"i": i + 1, "key": a[0], "name": a[1], "x": a[3], "y": a[4]} for i, a in enumerate(ns["ACTORS"])],
    "zones": [{"name": z[0], "x": z[1], "y": z[2], "r": z[3]} for z in M.ZONES],
    "discoveries": [{"name": d[0], "x": d[1], "y": d[2]} for d in ns["DISCOVERIES"]],
    "items": [{"id": it[0], "name": it[1], "type": it[2], "price": it[4]} for it in ns["ITEMS"]],
    "swordOf": ns["SWORD_OF"],
    "milestones": [m[0] for m in ns["MILESTONES"]],
    "bounties": [b[0] for b in ns["BOUNTIES"]],
    "enemySpawns": [{"type": s[0], "x": s[1], "y": s[2]} for s in M.SPAWNS],
    "houseDoor": list(ns["HOUSE_DOOR"]), "sealPos": list(ns["SEAL_POS"]), "room": [ns["RCX"], ns["RCY"]],
    "idx": {k: ns[k] for k in ("SHIP_I", "CHEST_I", "BOARD_I", "KADE_I", "DOOR_I", "EXIT_I", "SEAL_I", "SHUSUI")},
}
s = json.dumps(out, indent=1)
if OUT: open(OUT, "w").write(s)
else: print(s)
