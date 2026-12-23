"""A small sculpting kit for the creatures: solids as distance functions that melt into each other, cut into each other and carry
crisp patches of colour, turned into a mesh. A field is a function of an (n, 3) array of points that gives the distance to its surface."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "cold_block", "render"))
from kit3d import *
HERE = os.path.dirname(os.path.abspath(__file__))
from skimage.measure import marching_cubes
V3 = lambda p: np.asarray(p, np.float32)
norm = lambda a: np.sqrt((a * a).sum(-1))
def turn(axis, deg):
    """rotation matrix"""
    return np.array(Matrix.Rotation(math.radians(deg), 3, axis), np.float32)
def aim(d, up=(0, 0, 1)):
    """rotation that lays the x axis along d"""
    x = V3(d) / np.linalg.norm(d); y = np.cross(V3(up), x); y = y / max(1e-6, np.linalg.norm(y)); return np.stack([x, y, np.cross(x, y)], 1)

# ------------------------------------------------------------------ solids
def egg(c, r, rot=None):
    c, r = V3(c), V3(r)
    def f(p):
        q = p - c
        if rot is not None: q = q @ rot
        a = norm(q / r); b = norm(q / (r * r)); return a * (a - 1) / np.maximum(b, 1e-6)
    return f
def bone(a, b, ra, rb):
    """a rounded rod from a to b, its thickness going from ra to rb"""
    a, b = V3(a), V3(b); d = b - a; L = float(d @ d)
    def f(p): q = p - a; t = np.clip(q @ d / L, 0, 1); return norm(q - t[:, None] * d) - (ra + (rb - ra) * t)
    return f
def smooth(pts, n):
    """points on a soft curve through pts (each point may carry more numbers, like a thickness)"""
    P = np.array(pts, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []; m = len(P) - 3
    for t in np.linspace(0, m - 1e-6, n):
        i = int(t); u = t - i; a, b, c, d = P[i:i + 4]; out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)
def hose(pts, n=24, soft=True):
    """a bent tube; every point is x, y, z, thickness"""
    P = smooth(pts, n) if soft else np.array(pts, float); S = [bone(a[:3], b[:3], a[3], b[3]) for a, b in zip(P, P[1:])]
    return lambda p: np.minimum.reduce([s(p) for s in S])
def block(c, half, r=.01, rot=None):
    c, h = V3(c), V3(half) - r
    def f(p):
        q = p - c
        if rot is not None: q = q @ rot
        q = np.abs(q) - h; return norm(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
    return f
def plane(c, n):
    c, n = V3(c), V3(n) / np.linalg.norm(n); return lambda p: (p - c) @ n
def melt(a, b, k):
    """smallest of two distances, rounded over a width k"""
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def join(k, *f):
    def g(p):
        d = f[0](p)
        for h in f[1:]: d = melt(d, h(p), k)
        return d
    return g
def cut(a, b, k=.01): return lambda p: -melt(-a(p), b(p), k)
def both(a, b, k=.01): return lambda p: -melt(-a(p), -b(p), k)
def fat(a, r): return lambda p: a(p) - r
def moved(f, at=(0, 0, 0), rot=None, about=(0, 0, 0)):
    """f, turned about a point and then shifted"""
    at, o = V3(at), V3(about)
    return lambda p: f(((p - at - o) @ rot if rot is not None else p - at - o) + o)

# ------------------------------------------------------------------ mesh
def mesh(name, f, lo, hi, cell, m, masks=(), rot=None, at=None):
    """the surface of f inside the box lo..hi. masks: fields stored on the points as m0, m1, ... for the paint (negative = painted)"""
    lo, hi = V3(lo), V3(hi); B = 6; n = np.ceil((hi - lo) / (cell * B)).astype(int); N = n * B + 1
    ax = [lo[i] + cell * B * (np.arange(n[i]) + .5) for i in range(3)]; C = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    d = f(C).reshape(n); near = np.abs(d) < cell * B * 1.25; D = np.repeat(np.repeat(np.repeat(d, B, 0), B, 1), B, 2); D = np.pad(D, ((0, 1),) * 3, mode="edge").astype(np.float32)
    act = np.repeat(np.repeat(np.repeat(near, B, 0), B, 1), B, 2); act = np.pad(act, ((0, 1),) * 3, mode="edge")
    for i in range(3): act = act | np.roll(act, 1, i)
    I = np.argwhere(act); P = (lo + I * cell).astype(np.float32); D[act] = np.concatenate([f(q) for q in np.array_split(P, max(1, len(P) // 200000))])
    v, t, _, _ = marching_cubes(D, 0, mask=act); v = (v * cell + lo).astype(np.float32); e = cell * .8
    g = np.stack([f(v + V3([e if j == i else 0 for j in range(3)])) - f(v - V3([e if j == i else 0 for j in range(3)])) for i in range(3)], 1); g /= np.maximum(norm(g), 1e-9)[:, None]
    M = [k(v) for k in masks]
    if rot is not None: v = v @ rot.T; g = g @ rot.T
    if at is not None: v = v + V3(at)
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(len(t) * 3); me.loops.foreach_set("vertex_index", t.ravel().astype(np.int32)); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start", np.arange(0, len(t) * 3, 3, np.int32)); me.update(); me.validate()
    for i, q in enumerate(M): me.attributes.new("m%d" % i, "FLOAT", "POINT").data.foreach_set("value", q.astype(np.float32))
    me.shade_smooth(); me.normals_split_custom_set_from_vertices(g); return link(name, me, m)
def paint(name, base, patches=(), rough=.55, soft=.004, sheen=0):
    """a clean painted surface: the base colour, then each patch where its mask is negative, with a sharp edge"""
    def f(n):
        c = base
        for i, col in enumerate(patches): c = n.mix(n("ShaderNodeMapRange", {"interpolation_type": "SMOOTHSTEP"}, i0=n("ShaderNodeAttribute", {"attribute_name": "m%d" % i}).outputs["Fac"], i1=-soft, i2=soft, i3=1.0, i4=0.0).outputs[0], c, col)
        return n.bsdf(Base_Color=c, Roughness=rough, Specular_IOR_Level=.35, Coat_Weight=sheen, Coat_Roughness=.3)
    return mat(name, f)
def sheet(name, pts, m, thick=.012, masks=()):
    """a thin skin through a grid of points [rows][cols]; masks give (u, v) fields"""
    P = np.array(pts, float); R_, C_ = P.shape[:2]; me = bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in P.reshape(-1, 3)], [], [(j * C_ + i, j * C_ + i + 1, (j + 1) * C_ + i + 1, (j + 1) * C_ + i) for j in range(R_ - 1) for i in range(C_ - 1)])
    for k, fn in enumerate(masks): me.attributes.new("m%d" % k, "FLOAT", "POINT").data.foreach_set("value", [fn(i / (C_ - 1), j / (R_ - 1)) for j in range(R_) for i in range(C_)])
    me.shade_smooth(); o = link(name, me, m)
    if thick: s = o.modifiers.new("s", "SOLIDIFY"); s.thickness = thick; s.offset = 0
    return o
