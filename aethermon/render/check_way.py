"""Proves the way through from the finished maps in gen/world: a person of 0.28 m radius, walking.

Route 1 must be one way through from the bridge to the gate, round the west bend, and every spot must be reachable. Run after export.py data."""
import json, os, sys
import numpy as np
import layout as L, solids as S
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen", "world"); idx = json.load(open(os.path.join(W, "index.json"))); bad = []
START = {"valley": "home_door", "bedroom": "stand", "kitchen": "stairs", "lab": "door"}
def say(ok, text): print("ok  " if ok else "FAIL", text); bad.append(text) if not ok else None
for k, p in idx.items():
    g = S.read(os.path.join(W, p["solid"])); say(g.shape == (round(p["h"] / S.CELL), round(p["w"] / S.CELL)), "%s: %d x %d cells" % (k, g.shape[1], g.shape[0])); ok = S.standing(g); area = S.reach(ok, *p["spots"][START[k]])
    for n, (x, y) in p["spots"].items():
        if n == "bed": continue              # he lies in it
        say(area[int(y / S.FINE), int(x / S.FINE)], "%s.%s %s" % (k, n, (x, y)))
    print("     %s: a person can stand on %.0f square metres" % (k, area.sum() * S.FINE ** 2))
    if k == "valley":
        x, y = (np.arange(ok.shape[1]) + .5) * S.FINE, (np.arange(ok.shape[0]) + .5)[:, None] * S.FINE; sp = p["spots"]; to = lambda block: S.reach(ok & ~block, *sp["bridge_w"])[int(sp["gate"][1] / S.FINE), int(sp["gate"][0] / S.FINE)]
        say(to(np.zeros_like(ok)), "bridge to gate, open"); say(not to((x < 27) & (abs(y - 44) < .5)), "bridge to gate, west bend closed: no way"); town = S.reach(ok & ~((x > 78) & (x < 87) & (abs(y - 35.6) < 3)), *sp["home_door"]); say(not town[int(sp["bridge_w"][1] / S.FINE), int(sp["bridge_w"][0] / S.FINE)], "without the bridge nobody crosses the river")
        beyond = S.reach(ok, *sp["gate"]); say(not (beyond & (y > L.GATE[1] + .6)).any(), "nobody gets past the gate"); edge = beyond[0].any() or beyond[-1].any() or beyond[:, 0].any() or beyond[:, -1].any(); say(not edge, "nobody reaches the edge of the map")
        import heapq; k_ = 5; o2 = ok[::k_, ::k_]; s = (int(sp["bridge_w"][1] / S.FINE) // k_, int(sp["bridge_w"][0] / S.FINE) // k_); e = (int(sp["gate"][1] / S.FINE) // k_, int(sp["gate"][0] / S.FINE) // k_); D = {s: 0}; Q = [(0, s)]; P = {}          # the shortest walk, on a 25 cm grid
        while Q:
            d, c = heapq.heappop(Q)
            if c == e: break
            if d > D[c]: continue
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    q = (c[0] + i, c[1] + j)
                    if (i or j) and 0 <= q[0] < o2.shape[0] and 0 <= q[1] < o2.shape[1] and o2[q] and d + (i * i + j * j) ** .5 < D.get(q, 1e9): D[q] = d + (i * i + j * j) ** .5; P[q] = c; heapq.heappush(Q, (D[q], q))
        n, far, grass, c = 0, 1e9, 0, e; gg = g
        while c in P: far = min(far, c[1] * .25); grass += gg[c[0], c[1]] == 2; c = P[c]; n += 1
        print("     shortest walk bridge to gate: %.0f m, furthest west x = %.1f, %d of %d steps in tall grass" % (D[e] * .25, far, grass, n))
print("all good" if not bad else "%d problems" % len(bad)); sys.exit(bool(bad))
