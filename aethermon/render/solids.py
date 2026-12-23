"""What people bump into, taken from the geometry itself: every solid part leaves its footprint while it is built, so picture and collision cannot drift apart.

Parts are convex (boxes, bars, posts), so the outline of the slice between LOW and HIGH above the ground is enough. The terrain adds its own (cliffs, river, pond)."""
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import layout as L
LOW, HIGH = .36, 1.5                         # lower things are stepped over, higher ones walked under
FINE, CELL, R = .05, .25, .28                # metres: drawing grid, the game's grid, a person's radius
REC = []; _off = [0]
class walkable:
    """with walkable(): ... = parts people stand on or that are in nobody's way"""
    def __enter__(s): _off[0] += 1
    def __exit__(s, *a): _off[0] -= 1
def hull(p):
    p = sorted(set((round(x, 4), round(y, 4)) for x, y in p))
    if len(p) < 3: return p
    def half(q):
        h = []
        for c in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (c[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (c[0] - h[-2][0]) <= 0: h.pop()
            h.append(c)
        return h
    a, b = half(p), half(p[::-1]); return a[:-1] + b[:-1]
def part(v, f):
    """one convex part"""
    if _off[0]: return
    z = [q[2] for q in v]
    if min(z) >= HIGH or max(z) <= LOW: return
    pts = [(q[0], q[1]) for q in v if LOW <= q[2] <= HIGH]
    for face in f:
        for i, j in zip(face, face[1:] + face[:1]):
            a, b = v[i], v[j]
            for lim in (LOW, HIGH):
                if (a[2] - lim) * (b[2] - lim) < 0: t = (lim - a[2]) / (b[2] - a[2]); pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    if pts: REC.append(hull(pts))
def disc(x, y, r):
    if not _off[0]: REC.append([(x + r * math.cos(i * math.tau / 14), y + r * math.sin(i * math.tau / 14)) for i in range(14)])
def cells(w, h, extra=None):
    """the game's grid, first row = south. extra = a mask of more solid ground on the fine grid"""
    W, H = round(w / FINE), round(h / FINE); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); f = lambda p: (p[0] / FINE - .5, p[1] / FINE - .5)
    for p in REC:
        q = [f(c) for c in p]
        if len(q) > 2: d.polygon(q, fill=1, outline=1)
        elif len(q) == 2: d.line(q, fill=1)
    a = np.asarray(im) > 0
    if extra is not None: a = a | extra
    k = round(CELL / FINE); ny, nx = round(h / CELL), round(w / CELL); return a[:ny * k, :nx * k].reshape(ny, k, nx, k).sum((1, 3)) >= 4       # a thin fence counts, a corner that just touches the cell does not
def write(path, g): open(path, "w").write("\n".join("".join(map(str, r)) for r in g.astype(int)) + "\n")
def read(path): return np.array([[int(c) for c in l] for l in open(path).read().split()])
def standing(g, r=R):
    """where a person's middle can be, on a grid of 5 cm"""
    k = round(CELL / FINE); s = np.kron(g == 1, np.ones((k, k), bool)); s = np.pad(s, 1, constant_values=True); return (ndi.distance_transform_edt(~s)[1:-1, 1:-1] - .5) * FINE >= r
def reach(ok, x, y):
    lab, _ = ndi.label(ok); n = lab[int(y / FINE), int(x / FINE)]; return (lab == n) if n else np.zeros_like(ok)
