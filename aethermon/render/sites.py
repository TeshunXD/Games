"""The places with a story: the field lab, the dig, the gate at the end of Route 1 and the landmarks along the way."""
from nature import *
from nature import _tree, _ico
from solids import walkable, disc
rn = lambda *k: random.Random("|".join(map(str, k)))
wood = lambda col="#7d5a3a": _w["wood"](col)
stonework = lambda: _w["stonework"]()
paint_ = lambda col: _w["paint_"](col)
flowers = lambda *a: _w["flowers"](*a)
_w = {}                                      # filled in by town.py, which owns these materials
steel = lambda: plain("steelframe", "#4a5358", .4, .7)
cloth = lambda name, col: mat("cloth_" + name, lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(2.2, 7, .65), [(.42, 0.0), (.75, .55)]), col, "#6d5f49"), Roughness=.95, Normal=n.bump(n.noise(3.5, 5, .6), .5, .05)))
def board_sign(b, x, y, lines, arrow="", w=None, posts=True, z=1.0, col="#a87d50", tilt=48):
    """a board on two posts, leaning back so it can be read from above; the first line is the large one"""
    face = "label"; em = [.40] + [.25] * (len(lines) - 1); wd = w or max(1.25, max(e * (.62 * len(s) + .35) for e, s in zip(em, lines)) + (.55 if arrow else 0)); hh = .30 + sum(e * 1.08 for e in em) - .06; t = math.radians(tilt); up = Vector((0, math.sin(t), math.cos(t))); out = Vector((0, -math.cos(t), math.sin(t))); o = Vector((x, y, z)); m = wood(col); rr = rn("sign", x)
    k = max(2, round(hh / .24))
    for i in range(k): c = o + up * (hh * (i + .5) / k); e = rr.uniform(-.02, .03); b.beam(c - Vector((wd / 2 + e, 0, 0)), c + Vector((wd / 2 - e, 0, 0)), hh / k - .012, .05, m, up=tuple(out))
    if posts: [b.beam((x + s * wd * .36, y + .05, -.2), (x + s * wd * .36, y + .05, z + .10), .10, .10, wood("#6b4d35"), up=(0, 1, 0)) for s in (-1, 1)]; [b.beam(o + Vector((s * wd * .36, 0, 0)) - out * .06, o + Vector((s * wd * .36, 0, 0)) + up * hh - out * .06, .07, .06, wood("#6b4d35")) for s in (-1, 1)]
    ink = plain("signpaint", "#f3e9d2", .8); at_ = hh - .13; dx = {"<": .26, ">": -.26}.get(arrow, 0)
    for s, e in zip(lines, em):
        at_ -= e * .72; q = lettering(s, e, ink, face); q.rotation_euler = (math.pi / 2 - t, 0, 0); q.location = o + up * at_ + out * .032 + Vector((dx, 0, 0)); at_ -= e * .36
    if arrow in ("<", ">") and arrow:
        s = -1 if arrow == "<" else 1; c = o + up * (hh / 2) + out * .034 + Vector((s * (wd / 2 - .26), 0, 0)); P = lambda u, v: tuple(c + Vector((s * u, 0, 0)) + up * v); b.quad([P(.16, 0), P(-.02, .15), P(-.02, .05), P(-.18, .05), P(-.18, -.05), P(-.02, -.05), P(-.02, -.15)], ink)
    return wd, hh
def fingerpost(b, x, y, arms):
    """a post with one board per place: (word, direction -1 west or 1 east, height)"""
    m = wood("#6b4d35"); b.rod((x, y, -.3), (x, y, 2.5), .09, m, 10); b.rod((x, y, 2.5), (x, y, 2.62), .13, m, 10); ink = plain("signpaint", "#f3e9d2", .8); t = math.radians(48); up = Vector((0, math.sin(t), math.cos(t))); out = Vector((0, -math.cos(t), math.sin(t)))
    for s, d, z in arms:
        L_ = .30 * .66 * len(s) + .55; o = Vector((x + d * .07, y - .12, z)); P = lambda u, v, k=0: tuple(o + Vector((d * u, 0, 0)) + up * v + out * k); h = .20; w = wood("#a87d50"); f = [P(0, -h, .03), P(L_ - .22, -h, .03), P(L_, 0, .03), P(L_ - .22, h, .03), P(0, h, .03)]; f = f if d > 0 else f[::-1]
        with walkable(): b._add(w, f + [tuple(Vector(q) - out * .05) for q in f], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)])
        q = lettering(s, .33, ink, "label"); q.rotation_euler = (math.pi / 2 - t, 0, 0); q.location = Vector(P((L_ - .18) / 2, -.115, .036))
def rough(name, x, y, z, sx, sy, sz, m, seed=0, amp=.10, rot=(0, 0, 0), solid=True):
    """a hewn block: a cube with worn corners"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=7, use_grid_fill=True)
    for v in bm.verts: c = v.co; r = max(abs(c.x), abs(c.y), abs(c.z)); l = c.length; c *= (1 - .32 * max(0, l / r - 1.12)); c *= 1 + amp * fbm(*(c * 2.3 + Vector((seed * 3.7, seed, 0))), 4)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = link(name, me, m); o.location = (x, y, z); o.scale = (sx, sy, sz); o.rotation_euler = rot
    if solid: M = Matrix.LocRotScale(Vector((x, y, z)), Euler(rot), Vector((sx, sy, sz)) * .92); P = [tuple(M @ Vector((a, c, d))) for d in (-.5, .5) for a, c in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]; solids.part(P, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return o
def crate(b, x, y, z, w, d, h, a=0, col="#9a7750", lid=True):
    m, k = wood(col), wood("#6f5236"); c, s = math.cos(a), math.sin(a); P = lambda u, v, q: (x + u * c - v * s, y + u * s + v * c, z + q); B = lambda u0, v0, q0, u1, v1, q1, mm: b._add(mm, [P(u, v, q) for q in (q0, q1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    n = max(2, round(h / .16)); [B(-w / 2, -d / 2, h * i / n + .006, w / 2, d / 2, h * (i + 1) / n - .006, m) for i in range(n)]
    for u in (-1, 1):
        for v in (-1, 1): B(u * w / 2 - .035, v * d / 2 - .035, 0, u * w / 2 + .035, v * d / 2 + .035, h + .01, k)
    if lid: n = max(3, round(w / .16)); [B(-w / 2 + w * i / n + .006, -d / 2 - .02, h, -w / 2 + w * (i + 1) / n - .006, d / 2 + .02, h + .03, m) for i in range(n)]
def shrub(x, y, z, r, k=0, seed=0):
    """a clipped bush of real leaves"""
    key = ("shrub", k)
    if key not in _tree:
        q = np.random.default_rng(70 + k); n = 5200; d = q.normal(0, 1, (n, 3)); d[:, 2] = np.abs(d[:, 2]) * .9; d /= np.linalg.norm(d, axis=1, keepdims=True); c = d * (q.random(n) ** .22)[:, None] * (1 + .12 * np.sin(d[:, :1] * 7 + k)); m = leafy("shrub%d" % k, [[(0, "#26431f"), (.6, "#4a6d30"), (1, "#7d9447")], [(0, "#3a4a2a"), (.6, "#6f7f45"), (1, "#a7a866")], [(0, "#6b2b22"), (.6, "#9c4630"), (1, "#c98a4a")]][k], .25); _tree[key] = cards("shrub%d" % k, c, d + q.normal(0, .5, (n, 3)), q.normal(0, 1, (n, 3)) + [0, 0, 1], q.uniform(.10, .18, n), q.uniform(.03, .055, n), m)
    o = put(_tree[key], x, y, z, r, seed * 1.9); o.scale = (r, r, r * .85); disc(x, y, r * .8) if z < .6 else None; return o
def lantern(b, x, y, z, on=True):
    k = plain("iron_", "#2b2f31", .5, .7); b.box(x - .11, y - .11, z, x + .11, y + .11, z + .05, k); b.rod((x, y, z + .05), (x, y, z + .27), .075, glow("lampglow", "#ffcf87", 5) if on else plain("lampoff", "#e9e2cf", .3), 10); b.box(x - .12, y - .12, z + .27, x + .12, y + .12, z + .31, k); b.rod((x, y, z + .31), (x, y, z + .40), .03, k, 6)

# ------------------------------------------------------------------ the field lab: a stone foot, limewashed walls, a glasshouse at one end and an observatory dome at the other
def lab(b):
    x, y, w, d = L.LAB; x0, x1 = x - w / 2, x + w / 2; gx = x0 + 4.7; H = 4.3; rr = rn("lab"); st, s = stonework(), steel()
    lime = mat("limewash", lambda n: (lambda z: n.bsdf(Base_Color=n.mix(n.math("MULTIPLY", n.ramp(n.noise(1, 7, .7, n.stretch(3.5, 3.5, .22)), [(.50, 0.0), (.74, 1.0)]), n.ramp(z, [(.0, .75), (.45, .35), (1.0, .15)])), n.mix(n.ramp(n.noise(.9, 7, .62), [(.38, 0.0), (.7, 1.0)]), "#e8e0cd", "#cfc3aa"), "#7f7461"), Roughness=.85, Normal=n.bump(n.noise(7, 6), .35, .02)))(n("ShaderNodeMapRange", Value=n.pos_z(), i1=0, i2=4.4, i3=0, i4=1).outputs[0])); cop = mat("copper", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(1.3, 7, .65, n.stretch(1, 1, .5)), [(.36, 0.0), (.66, 1.0)]), "#5f9c86", "#3f6e62"), Roughness=.6, Metallic=.3, Normal=n.bump(n.noise(8, 5), .2, .01)))
    red = paint_("#a8402c"); tim = [wood(c) for c in ("#8d6844", "#7c5a3a", "#9b7650")]; g = _w["glass_day"](); lit = mat("litglass", lambda n: (lambda q: n("ShaderNodeAddShader", i0=n.bsdf(Base_Color=n.mix(q, "#6f5b3e", "#3c4a4c"), Roughness=.08).outputs[0], i1=n("ShaderNodeEmission", Color=n.mix(q, "#ffc878", "#b5834b"), Strength=.55).outputs[0]))(n.ramp(n.noise(1.1, 3, .5), [(.35, 0.0), (.65, 1.0)])))
    # the main house
    b.box(gx - .06, y - .10, -.3, x1 + .10, y + d + .1, .75, st); b.box(gx, y, .75, x1, y + d, H, lime); b.box(gx - .04, y - .15, .72, x1 + .15, y, .80, plain("sill", "#b7ab95", .8))
    for a0, a1, c0, c1 in ((gx - .12, x1 + .12, y - .14, y + .16), (gx - .12, x1 + .12, y + d - .16, y + d + .14), (gx - .12, gx + .18, y, y + d), (x1 - .18, x1 + .12, y, y + d)): e = .012 * (a1 - a0 < 1); b.box(a0 + e, c0 + e, H, a1 - e, c1 - e, H + .42 - e, lime); b.box(a0 - .05 + e, c0 - .05 + e, H + .42 - e, a1 + .05 - e, c1 + .05 - e, H + .50 - e, cop)
    b.box(gx, y + .1, H, x1 - .1, y + d - .1, H + .05, mat("gravel", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(.7, 5), [(.5, 0.0), (.7, .6)]), n.mix(n.noise(14, 5), "#a39a88", "#6f675a"), "#5a6440"), Roughness=1, Normal=n.bump(n.noise(20, 4), .6, .03))))
    [b.beam((q, y - .12, H - .02), (q, y + .3, H - .02), .10, .14, tim[i % 3], up=(0, 0, 1)) for i, q in enumerate(frange(gx + .5, x1 - .5, 13))]              # beam ends under the parapet
    # the entrance: a timber porch front that stands proud of the wall, two glazed doors, the name above
    px = x; b.box(px - 1.95, y - .42, -.1, px + 1.95, y, 3.75, tim[1])
    for i in range(16): a = px - 1.95 + 3.9 * i / 16; b.box(a + .012, y - .47 - .02 * (i % 2), .0, a + 3.9 / 16 - .012, y - .40, 3.75, tim[rr.randrange(3)])
    b.box(px - 2.1, y - .62, 3.72, px + 2.1, y + .1, 3.86, cop); b.box(px - 1.22, y - .54, 0, px + 1.22, y - .44, 2.62, red); [b.box(px + a - .50, y - .56, .10, px + a + .50, y - .53, 2.46, lit) for a in (-.55, .55)]; b.box(px - .05, y - .60, .0, px + .05, y - .52, 2.5, red)
    for a in (-.55, .55): b.box(px + a - .5, y - .585, .95, px + a + .5, y - .55, 1.06, red); b.box(px + a - .5, y - .585, .04, px + a + .5, y - .55, .34, red); b.rod((px + a * .27, y - .66, 1.0), (px + a * .27, y - .66, 1.45), .022, plain("brass", "#c79a3f", .3, .9), 8)
    q = lettering("FIELD LAB", .62, plain("signpaint", "#f3e9d2", .8), "label", .03); place(q, (px, y - .50, 2.86)); [b.rod((px + a, y - .55, 2.55), (px + a, y - .78, 2.6), .02, steel(), 6) or lantern(b, px + a, y - .82, 2.2) for a in (-1.6, 1.6)]
    with walkable(): b.box(px - 2.6, y - 2.5, -.2, px + 2.6, y - .4, .07, st); b.box(px - .95, y - 1.35, .07, px + .95, y - .62, .10, plain("coir", "#6e5534", 1))
    for a in (-1, 1): b.box(px + a * 2.55 - .34, y - 2.4, -.1, px + a * 2.55 + .34, y - .35, .52, st); [shrub(px + a * 2.55, y - 2.05 + .62 * i, .46, .36, (0, 1, 0)[i], i + a) for i in range(3)]; flowers(px + a * 2.55 - .3, px + a * 2.55 + .3, y - 2.38, y - .5, .5, 26, ["#f2c14e", "#f7f3ea", "#d9543f"], 5 + a, 1.3)
    # windows with deep reveals and shutters on the wall between porch and corner
    for i, a in enumerate((px + 3.45, px + 5.55, px + 7.4)): ww = 1.45 if i < 2 else 1.0; b.box(a - ww / 2, y - .03, 1.25, a + ww / 2, y + .02, 3.05, lit if i == 1 else g); [b.box(a + u, y - .09, 1.2, a + u + .07, y, 3.1, red) for u in (-ww / 2 - .07, -.035, ww / 2)]; [b.box(a - ww / 2, y - .08, zz, a + ww / 2, y, zz + .07, red) for zz in (1.18, 2.1, 3.05)]; b.box(a - ww / 2 - .15, y - .24, 1.06, a + ww / 2 + .15, y, 1.16, plain("sill", "#b7ab95", .8))
    a = px - 3.05; b.box(a - .45, y - .03, 1.45, a + .45, y + .02, 2.85, g); [b.box(a + u, y - .09, 1.4, a + u + .06, y, 2.9, red) for u in (-.5, .44)]; [b.box(a - .5, y - .08, zz, a + .5, y, zz + .06, red) for zz in (1.4, 2.12, 2.84)]
    # climbing plants, a downpipe, the instruments' cable box, gas bottles, crates waiting to be unpacked
    rq = np.random.default_rng(8); n = 9000; u = rq.random(n); hx = x1 - .02 - 2.1 * u ** 1.6 * (.6 + .4 * rq.random(n)); hz = .1 + 3.9 * rq.random(n) ** 1.1 * (1 - .75 * ((x1 - hx) / 2.2)); keep = (np.sin(hx * 9) + np.sin(hz * 7 + hx * 3) + rq.normal(0, .8, n)) > -.9; hx, hz = hx[keep], hz[keep]; n = len(hx); put(cards("ivy", np.stack([hx, np.full(n, y - .06) - .16 * rq.random(n), hz], 1), np.stack([rq.normal(0, .5, n), np.full(n, -.55), rq.normal(-.35, .4, n)], 1), rq.normal(0, .4, (n, 3)) + [0, -.4, 1], rq.uniform(.09, .17, n), rq.uniform(.035, .06, n), leafy("ivy", [(0, "#29481f"), (.6, "#4c7030"), (.86, "#7f8f3d"), (1, "#a8502e")], .25)), 0, 0, 0)
    b.rod((gx + .35, y - .12, H - .2), (gx + .35, y - .12, .0), .055, cop, 10); b.box(gx + .75, y - .2, .95, gx + 1.15, y, 1.5, plain("cabbox", "#7d8a83", .5, .3)); [b.rod((x1 - 3.6 + .3 * i, y - .32, 0), (x1 - 3.6 + .3 * i, y - .32, 1.25), .13, paint_(("#c79a3f", "#6f7f86")[i % 2]), 14) for i in range(2)]
    crate(b, x1 - 1.9, y - .85, 0, .95, .7, .62, .1); crate(b, x1 - 1.0, y - .75, 0, .7, .7, .5, -.2, "#86684a"); crate(b, x1 - 1.75, y - .80, .65, .6, .5, .36, .35, "#a8845a")
    # the glasshouse: painted ribs, panes that let you see the green, a stone foot
    fr = paint_("#dfe3d6"); pane = mat("greenhouse", lambda n: n("ShaderNodeMixShader", Fac=n.ramp(n.noise(1.4, 5), [(.4, .20), (.75, .42)]), i1=n("ShaderNodeBsdfTransparent", Color=(.90, .97, .95, 1)).outputs[0], i2=n.bsdf(Base_Color="#b9d3d0", Roughness=.12).outputs[0])); y1 = y + 6.6; mid = (y + y1) / 2; zt = 4.15; ze = 2.55
    b.box(x0 - .05, y - .05, -.3, gx, y1 + .05, .62, st); [b.box(x0 + .1, y + .1, .6, gx, y1 - .1, .64, plain("soil", "#3b2b1f", 1))]
    P = [(y, .62), (y, ze), (mid, zt), (y1, ze), (y1, .62)]
    for (ya, za), (yb, zb) in zip(P, P[1:]): b.quad([(x0, ya, za), (gx, ya, za), (gx, yb, zb), (x0, yb, zb)], pane)
    b._add(pane, [(x0, *q) for q in P], [(0, 1, 2, 3, 4)])
    for i in range(8):
        a = x0 + (gx - x0) * i / 7
        for (ya, za), (yb, zb) in zip(P, P[1:]): b.beam((a, ya, za), (a, yb, zb), .06, .07, fr, up=(1, 0, 0))
    for ya, za in P[1:4] + [(y, 1.6), ((y + mid) / 2, (ze + zt) / 2), ((y1 + mid) / 2, (ze + zt) / 2)]: b.beam((x0 - .04, ya, za), (gx, ya, za), .07, .08, fr)
    [b.beam((x0 + 1.4 + q, mid + .1, zt + .02), (x0 + 1.4 + q, mid - 1.5, zt - .25), .07, .05, fr) for q in (-.6, 0, .6)]; [b.beam((x0 + .77, mid + .1 - 1.6 * q, zt + .02 - .27 * q), (x0 + 2.03, mid + .1 - 1.6 * q, zt + .02 - .27 * q), .07, .05, fr) for q in (0, .5, 1)]; b.quad([(x0 + .8, mid - 1.5, zt - .25), (x0 + 2.0, mid - 1.5, zt - .25), (x0 + 2.0, mid + .1, zt + .02), (x0 + .8, mid + .1, zt + .02)], pane)                            # one vent propped open
    for i in range(16): shrub(x0 + .55 + (i % 4) * 1.12, y + .75 + (i // 4) * 1.55, .62, .42 + .2 * rr.random(), rr.randrange(3) if i % 5 else 1, i)
    flowers(x0 + .3, gx - .3, y + .2, y1 - .4, .9, 70, ["#e86a92", "#f2c14e", "#f7f3ea"], 9, 2.2)
    # the roof: dome, panels, a skylight, vents, the weather mast
    cx, cy, r = x1 - 3.1, y + 4.5, 2.25; b.rod((cx, cy, H), (cx, cy, H + .85), r + .06, lime, 44); b.rod((cx, cy, H + .85), (cx, cy, H + .97), r + .16, cop, 44); N, K = 40, 11; V = [(cx + r * math.cos(t) * math.cos(e), cy + r * math.sin(t) * math.cos(e), H + .97 + r * .92 * math.sin(e)) for e in frange(0, math.pi / 2 - .03, K) for t in frange(0, math.tau * (N - 1) / N, N - 1)]
    gap = lambda i: 28 <= i <= 31; b._add(cop, V, [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(K) for i in range(N) if not (gap(i) and j < 9)]); b.rod((cx, cy, H + .9), (cx, cy, H + 1.6), r - .25, plain("void", "#050404", 1), 30)
    for i in range(0, N, 5): [b.beam(V[j * N + i], V[(j + 1) * N + i], .05, .05, cop) for j in range(K - 1)]
    for i in (28, 32): [b.beam(V[j * N + i], V[(j + 1) * N + i], .11, .10, s) for j in range(9)]
    b.rod((cx, cy - .2, H + 1.7), (cx - .05, cy - 1.75, H + 2.75), .24, paint_("#e8e0cd"), 16); b.rod((cx - .05, cy - 1.72, H + 2.73), (cx - .052, cy - 1.82, H + 2.80), .28, s, 16)
    for i in range(2): yy = y + 1.5 + i * 2.3; b.quad([(gx + .9, yy, H + .28), (gx + 5.0, yy, H + .28), (gx + 5.0, yy + 1.5, H + 1.0), (gx + .9, yy + 1.5, H + 1.0)], _w["solar"]()); [b.beam((gx + .9 + 4.1 * k, yy, H + .24), (gx + .9 + 4.1 * k, yy + 1.5, H + .96), .05, .05, s) or b.beam((gx + .9 + 4.1 * k, yy + 1.4, H), (gx + .9 + 4.1 * k, yy + 1.4, H + .95), .05, .05, s) for k in (0, 1)]
    b.box(gx + 5.6, y + 4.9, H, gx + 6.7, y + 6.6, H + .32, fr); b._add(g, [(gx + 5.65, y + 4.95, H + .32), (gx + 6.65, y + 4.95, H + .32), (gx + 6.65, y + 6.55, H + .32), (gx + 5.65, y + 6.55, H + .32), (gx + 6.15, y + 5.3, H + .75), (gx + 6.15, y + 6.2, H + .75)], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)])
    [b.rod((gx + 5.7 + i * .7, y + 1.7, H), (gx + 5.7 + i * .7, y + 1.7, H + .5), .13, plain("gutter", "#b9b4a6", .4, .6), 12) or b.rod((gx + 5.7 + i * .7, y + 1.7, H + .5), (gx + 5.7 + i * .7, y + 1.7, H + .58), .20, plain("gutter", "#b9b4a6", .4, .6), 12) for i in range(2)]
    mx, my = gx + .7, y + 7.2; b.rod((mx, my, H), (mx, my, H + 3.2), .04, s, 8); b.beam((mx - .5, my, H + 2.9), (mx + .5, my, H + 2.9), .035, .035, s); [b.rod((mx - .5 + .18 * math.cos(t), my + .18 * math.sin(t), H + 3.0), (mx - .5 + .18 * math.cos(t), my + .18 * math.sin(t), H + 3.1), .05, red, 8) for t in (0, 2.1, 4.2)]; b.beam((mx + .3, my, H + 3.02), (mx + .75, my + .12, H + 3.02), .02, .16, red)
    # a bicycle rack's worth of life: rain barrel, bench, planted beds along the wall
    b.rod((gx + .35, y - .50, 0), (gx + .35, y - .50, .92), .33, wood("#7a5636"), 18); [b.rod((gx + .35, y - .50, zz), (gx + .35, y - .50, zz + .05), .345, s, 18) for zz in (.18, .66)]; b.rod((gx + .35, y - .50, .92), (gx + .35, y - .50, .925), .29, plain("barrelwater", "#24434a", .08), 18)
    for i in range(6): shrub(px + 3.1 + i * .46, y - .55, 0, .27 + .06 * (i % 3), (1, 0, 2)[i % 3], i)
    flowers(px + 2.95, px + 5.7, y - 1.15, y - .75, .0, 60, ["#b57edc", "#f7f3ea", "#f2c14e"], 6, 1.3); flowers(x0 + .1, gx - .1, y - .65, y - .12, .0, 80, ["#e86a92", "#f7f3ea", "#f2c14e"], 7, 1.35)

# ------------------------------------------------------------------ the dig
def dig(b):
    """a doorway older than the town: two leaning stones and a lintel with cut marks, closed off with planks, rope and ribbons"""
    x, y = L.CAVE; st = stonework(); rr = rn("dig"); tm = wood("#7a5636"); k = plain("iron_", "#2b2f31", .5, .7); old = mat("menhir", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(1.4, 8, .66), [(.36, 0.0), (.70, 1.0)]), n.mix(n.ramp(n.noise(2.6, 7), [(.52, 0.0), (.66, .8)]), "#a8a08f", "#78804e"), "#5d574c"), Roughness=.95, Normal=n.bump(n.noise(4.5, 8, .62), .7, .05))); cut = plain("cut", "#2e2a24", 1)
    b._add(plain("void", "#050404", 1), [(x - 1.75, y - .42, -.2), (x + 1.75, y - .42, -.2), (x + 1.25, y - .42, 3.0), (x - 1.25, y - .42, 3.0)], [(0, 1, 2, 3)])
    for s in (-1, 1): rough("menhir", x + s * 1.95, y - .55, 1.45, 1.05, .95, 3.5, old, 31 + s, .10, (0, -s * .15, s * .08)); ball(x + s * 2.75, y - .75, .25, .55, old, .8, .35, 3 + s)
    rough("menhir", x, y - .55, 3.40, 4.7, 1.05, .95, old, 40, .09, (0, .025, 0))
    for i in range(9): a = x - 1.65 + i * .41; q = i % 4; [b.beam((a + u0, y - 1.09, 3.36 + v0), (a + u1, y - 1.09, 3.36 + v1), .055, .05, cut, up=(0, 1, 0)) for u0, v0, u1, v1 in (((-.1, -.18, -.1, .2), (-.1, .2, .1, .02)), ((0, -.2, 0, .2), (-.12, .0, .12, .1)), ((-.12, -.18, .0, .2), (.0, .2, .12, -.18)), ((-.1, -.16, .1, .18), (-.1, .18, .1, -.16)))[q]]
    [b.beam((x - 1.75, y - 1.05, z0), (x + 1.75, y - 1.07, z1), .26, .06, wood(c), up=(0, 1, 0)) for z0, z1, c in ((.55, .90, "#9a7350"), (1.05, 1.0, "#a07a50"), (2.30, 1.85, "#8a6440"))]; [b.beam((x + s, y - 1.0, -.1), (x + s, y - 1.0, 2.5), .14, .10, tm, up=(0, 1, 0)) for s in (-1.1, 1.1)]
    b.beam((x - 1.0, y - 1.13, 1.45), (x + 1.0, y - 1.13, 1.45), .60, .04, paint_("#efe6d2"), up=(0, 1, 0)); place(lettering("NO ENTRY", .40, plain("signred", "#a8321f", .8), "label"), (x, y - 1.16, 1.30))
    # a rope with ribbons on hazel stakes, open in the middle where the track comes in
    rope, rib = plain("rope", "#c9b78f", .9), [plain("ribbon%d" % i, c, .8) for i, c in enumerate(("#e0603a", "#efe6d2", "#3f7a6d"))]
    for pts in (((-5.6, -2.2), (-3.7, -1.9), (-1.9, -2.15)), ((1.9, -2.15), (3.6, -2.0), (5.2, -2.6), (6.9, -3.4), (7.2, -5.2))):
        for px, py in pts: b.rod((x + px, y + py, -.1), (x + px + rr.uniform(-.04, .04), y + py, 1.0), .045, tm, 7)
        for (ax, ay), (cx, cy) in zip(pts, pts[1:]):
            A, B_ = Vector((x + ax, y + ay, .92)), Vector((x + cx, y + cy, .92)); hang(A, B_, .13, .016, rope); solids.REC.append([(A.x, A.y), (B_.x, B_.y)]); n = max(3, int((B_ - A).length / .36))
            for i in range(1, n): t = i / n; p = A.lerp(B_, t) - Vector((0, 0, .13 * 4 * t * (1 - t))); w = Vector((.09, -.05, 0)); b._add(rib[i % 3], [tuple(p - w), tuple(p + w), tuple(p + Vector((.05, -.10, -.27)))], [(0, 1, 2)])
    # west of the track: the tarp, slung between poles, over the table with last night's finds
    tx, ty = x - 4.6, y - 5.2; hgt = [(tx - 1.7, ty - 1.2, 2.25), (tx + 1.7, ty - 1.25, 2.1), (tx + 1.75, ty + 1.25, 2.75), (tx - 1.65, ty + 1.2, 2.9)]; [b.rod((p, q_, -.2), (p, q_, z + .12), .045, tm, 8) for p, q_, z in hgt]; n = 26; tarp = cloth("tarp", "#c4803a"); V = []
    for j in range(n + 1):
        for i in range(n + 1): u, v = i / n, j / n; e = [(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v]; sag = .42 * math.sin(math.pi * u) * math.sin(math.pi * v) + .10 * (math.sin(math.pi * u) * abs(2 * v - 1) + math.sin(math.pi * v) * abs(2 * u - 1)); V.append((sum(c * p[0] for c, p in zip(e, hgt)) + .16 * math.sin(math.pi * v) * (1 - 2 * u), sum(c * p[1] for c, p in zip(e, hgt)) + .16 * math.sin(math.pi * u) * (1 - 2 * v), sum(c * p[2] for c, p in zip(e, hgt)) - sag + .02 * fbm(u * 6, v * 6)))
    me = bpy.data.meshes.new("tarp"); me.from_pydata(V, [], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]); me.shade_smooth(); link("tarp", me, tarp); [tube([(p, q_, z + .05), (p + (p - tx) * .45, q_ + (q_ - ty) * .5, 0)], .012, plain("rope", "#c9b78f", .9), smooth=False) for p, q_, z in hgt]
    [b.box(tx - 1.0 + .34 * i, ty - 2.35, .72, tx - .68 + .34 * i, ty - 1.55, .77, wood("#a07a50")) for i in range(6)]; [b.beam((tx + p, ty - 1.95 + s * .32, 0), (tx + p, ty - 1.95 - s * .32, .72), .05, .07, tm) for p in (-.8, .85) for s in (-1, 1)]
    bone = plain("bone", "#d9cdb0", .8); [ball(tx - .8 + .3 * i, ty - 1.95 + rr.uniform(-.2, .2), .80, rr.uniform(.05, .10), (bone, st, plain("clay", "#a5623f", .9))[i % 3], .6, .3, i) for i in range(6)]; b.box(tx + .35, ty - 2.2, .77, tx + .85, ty - 1.75, .785, plain("paper", "#e9e0c8", .9)); crate(b, tx - 1.0, ty + .2, 0, .9, .65, .5, .15); crate(b, tx + .1, ty + .4, 0, .7, .6, .45, -.25, "#86684a", False); [ball(tx + .1 + rr.uniform(-.22, .22), ty + .4 + rr.uniform(-.18, .18), .44, .09, st, .8, .3, i + 5) for i in range(7)]
    # east: the open square, strings on pegs, layers of soil, a fossil half free
    ex, ey, ew, ed = x + 4.6, y - 4.6, 1.5, 1.05; dark = mat("dugsoil", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(1.6, 7, .65), [(.36, 0.0), (.66, 1.0)]), "#8a6340", "#54391f"), Roughness=1, Normal=n.bump(n.noise(7, 6), .8, .04))); 
    with walkable(): grid("pit", frange(ex - ew - .35, ex + ew + .35, 60), frange(ey - ed - .35, ey + ed + .35, 46), lambda p, q_: at("h", p, q_) + .11 + .07 * fbm(p * 2, q_ * 2) * (1 if max(abs(p - ex) - ew, abs(q_ - ey) - ed) > 0 else .4) - .06 * (max(abs(p - ex) - ew, abs(q_ - ey) - ed) < 0), dark)
    for i, a in enumerate(frange(.3, 5.4, 17)): r_ = .10 + .075 * a; ball(ex - .1 + r_ * math.cos(a), ey + r_ * math.sin(a), at("h", ex - .1 + r_ * math.cos(a), ey + r_ * math.sin(a)) + .10, .035 + .013 * a, bone, .8, .12, i)
    for p, q_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): b.rod((ex + p * ew, ey + q_ * ed, 0), (ex + p * ew, ey + q_ * ed, .5), .03, tm, 6)
    for z in (.42,): [tube([(ex + a * ew, ey + c * ed, z), (ex + e * ew, ey + f * ed, z)], .009, plain("string", "#efe6d2", .9), smooth=False) for a, c, e, f in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1), (0, -1, 0, 1), (-1, 0, 1, 0))]
    solids.part([(ex + p * ew, ey + q_ * ed, z) for z in (0, 1) for p, q_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3), (4, 5, 6, 7)])
    # tools: wheelbarrow, shovels, a sieve frame, buckets, two lamps on tripods with their cable to the generator
    wx, wy = ex - .2, ey - 2.6; tub = paint_("#4f7a6a"); b._add(tub, [(wx - .35, wy - .28, .32), (wx + .4, wy - .28, .32), (wx + .4, wy + .28, .32), (wx - .35, wy + .28, .32), (wx - .55, wy - .42, .68), (wx + .6, wy - .42, .62), (wx + .6, wy + .42, .62), (wx - .55, wy + .42, .68)], [(0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); [b.beam((wx + .75, wy + s * .12, .22), (wx - 1.15, wy + s * .36, .56), .05, .05, tm) for s in (-1, 1)]; b.rod((wx + .75, wy - .05, .2), (wx + .75, wy + .05, .2), .2, k, 16); ball(wx + .02, wy, .60, .42, dark, .35, .3, 3); [b.beam((wx - .3, wy + s * .3, 0), (wx - .25, wy + s * .3, .4), .04, .04, k) for s in (-1, 1)]
    for i, (sx, sy) in enumerate(((ex - 1.9, ey + .9), (ex - 2.05, ey + .55))): b.rod((sx, sy, .05), (sx + .1, sy + .25, 1.35), .022, tm, 7); b.beam((sx - .02, sy - .04, -.05), (sx + .02, sy + .06, .34), .22, .03, k, up=(0, 1, .2)); b.beam((sx + .02, sy + .25, 1.35), (sx + .18, sy + .25, 1.35), .035, .035, tm)
    for i, (bx, by) in enumerate(((ex + 1.95, ey - .7), (ex + 2.3, ey - .35), (tx + 1.9, ty - 1.9))): b.rod((bx, by, 0), (bx, by, .34), .16, paint_(("#4f7a6a", "#b0a48c", "#a8402c")[i]), 14); ball(bx, by, .31, .14, dark, .5, .25, i)
    for lx, ly, s in ((x - 2.9, y - 3.2, 1), (x + 2.9, y - 3.6, -1)): b.rod((lx, ly, -.1), (lx, ly, 2.2), .035, k, 8); [b.rod((lx + s * (.30 - .30 * math.cos(p)), ly, 2.2 + .22 * math.sin(p)), (lx + s * (.30 - .30 * math.cos(p + .55)), ly, 2.2 + .22 * math.sin(p + .55)), .028, k, 6) for p in frange(0, 2.5, 5)]; lantern(b, lx + s * .58, ly - .02, 1.75)
    sx, sy = x + 6.9, y - 6.9; [b.beam((sx + p * .5, sy + q_ * .36, .0), (sx + p * .5, sy, .92), .05, .05, tm) for p in (-1, 1) for q_ in (-1, 1)]; [b.beam((sx - .55, sy + q_ * .3, .92), (sx + .55, sy + q_ * .3, .92), .05, .12, tm) for q_ in (-1, 1)]; [b.beam((sx + p * .55, sy - .3, .92), (sx + p * .55, sy + .3, .92), .05, .12, tm) for p in (-1, 1)]; b.box(sx - .52, sy - .28, .90, sx + .52, sy + .28, .91, plain("mesh", "#8d8a80", .7)); ball(sx + .1, sy, .90, .22, dark, .35, .3, 2); ball(sx, sy, .02, .5, dark, .35, .3, 6)      # the sieve
    ball(ex + 3.0, ey + 1.5, .12, .8, dark, .55, .35, 7); disc(ex + 3.0, ey + 1.5, .6)

# ------------------------------------------------------------------ the end of Route 1
def gate(b):
    x, y, span = L.GATE; st = stonework(); rr = rn("gate"); k = plain("iron_", "#2b2f31", .5, .7); pl = [wood(c) for c in ("#8a6440", "#7a5636", "#96704b")]
    for s in (-1, 1):
        px = x + s * 2.35; b.box(px - .50, y - .50, -.4, px + .50, y + .50, 3.05, st); b.box(px - .62, y - .62, 3.05, px + .62, y + .62, 3.27, plain("cap", "#a39a88", .85)); lantern(b, px, y, 3.27)
        for i in range(8): a = x + s * (2.35 - .50 - i * .222 - .111); b.box(a - .104, y - .09 + rr.uniform(-.012, .012), .06, a + .104, y + .04, 2.55 + rr.uniform(-.03, .03) + .10 * math.sin(i / 7 * math.pi / 2), pl[rr.randrange(3)])
        for z in (.45, 1.95): b.box(x + s * .06, y - .16, z, x + s * 1.84, y - .08, z + .16, wood("#6b4d35")); b.box(x + s * .75, y - .185, z + .04, x + s * 1.85, y - .155, z + .11, k)
        b.beam((x + s * 1.75, y - .12, .55), (x + s * .15, y - .12, 1.95), .15, .06, wood("#6b4d35"), up=(0, 1, 0))
        # dry stone wall into the rock on both sides
        q = x + s * 2.95
        for lay in range(4):
            a = 2.9 + rr.uniform(0, .3)
            while a < span / 2 + .7: ln = rr.uniform(.42, .75); rough("wallstone", x + s * (a + ln / 2), y + rr.uniform(-.05, .05), .14 + lay * .33, ln, rr.uniform(.55, .72) - lay * .06, .37, _drystone(rr.randrange(3)), rr.randrange(99), .16, (0, 0, rr.uniform(-.06, .06))); a += ln * .96
    b.box(x - .30, y - .24, 1.18, x + .30, y - .19, 1.26, k); [b.rod((x + .10 * math.cos(t) * 1.3, y - .22, 1.12 + .13 * math.sin(t)), (x + .10 * math.cos(t + .7) * 1.3, y - .22, 1.12 + .13 * math.sin(t + .7)), .022, k, 6) for t in frange(0, math.tau, 9)]; b.box(x - .10, y - .27, .84, x + .10, y - .19, 1.02, plain("brass", "#c79a3f", .3, .9))
    board_sign(b, x - 2.75, y - 2.6, ["GATE SHUT", "ROCKFALL AHEAD"], z=.85)
    for i, (px, py, r) in enumerate(((x + 1.0, y + 2.0, .7), (x - .8, y + 2.6, .9), (x + .2, y + 3.3, .8), (x + 1.7, y + 3.0, .6), (x - 1.9, y + 1.6, .5))): ball(px, py, r * .35, r, _drystone(2), .8, .4, i)
def _drystone(i): return mat("drystone%d" % i, lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(2.2, 7, .65), [(.35, 0.0), (.72, 1.0)]), ("#b3a48c", "#a08d74", "#a9714a")[i], ("#75695a", "#685b4a", "#6a4029")[i]), Roughness=.95, Normal=n.bump(n.noise(7, 7), .6, .04)))

# ------------------------------------------------------------------ along Route 1
def ruins(b):
    """seven stones older than the town, cut with marks nobody reads yet"""
    x, y = L.RUINS; m = mat("menhir", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(1.4, 8, .66), [(.36, 0.0), (.70, 1.0)]), n.mix(n.ramp(n.noise(2.6, 7), [(.52, 0.0), (.66, .8)]), "#a8a08f", "#78804e"), "#5d574c"), Roughness=.95, Normal=n.bump(n.noise(4.5, 8, .62), .7, .05))); cut = plain("cut", "#2e2a24", 1); rr = rn("ruin")
    for i in range(7):
        a = math.tau * (i + .25) / 7; px, py = x + 2.9 * math.cos(a), y + 2.35 * math.sin(a); h = (1.9, 1.4, 1.75, .7, 1.55, 1.95, 1.2)[i]
        if i == 3: rough("menhir", px - .5, py, .26, 1.7, .72, .52, m, i, .14, (0, .06, .5)); continue
        rough("menhir", px, py, h / 2 - .15, .78, .52, h + .3, m, i, .14, (rr.uniform(-.09, .09), rr.uniform(-.10, .10), rr.uniform(-.3, .3)))
    rough("altar", x, y, .16, 1.9, 1.45, .44, m, 11, .08)
    for i in range(30): t = i / 30; a = .8 + t * 9.5; r = .10 + .43 * t; b.box(x + r * math.cos(a) * 1.25 - .045, y + r * math.sin(a) - .045, .30, x + r * math.cos(a) * 1.25 + .045, y + r * math.sin(a) + .045, .395, cut)
    for i in range(16): t = math.tau * i / 16 + rr.uniform(-.1, .1); q = rr.uniform(1.0, 1.9); ball(x + 1.35 * q * math.cos(t), y + 1.0 * q * math.sin(t), .02, rr.uniform(.12, .22), m, .4, .3, i)
    flowers(x - 2.4, x + 2.4, y - 2.0, y + 2.0, .0, 46, ["#f7f3ea", "#b57edc"], 21, 1.2)
def camp(b):
    x, y = L.CAMP; tx, ty = x - 2.6, y - .3; c = cloth("tent", "#b5533a"); c2 = cloth("fly", "#d8c49a"); h = 1.65; w, d = 1.25, 1.5; tm = wood("#7a5636")
    V = [(tx - w, ty - d, 0), (tx, ty - d, h), (tx + w, ty - d, 0), (tx - w, ty + d, 0), (tx, ty + d, h), (tx + w, ty + d, 0)]; b._add(c, V, [(0, 3, 4, 1), (1, 4, 5, 2), (3, 5, 4)]); b._add(plain("tentin", "#2b1b14", 1), [(tx - w * .8, ty - d + .3, 0), (tx, ty - d + .3, h * .8), (tx + w * .8, ty - d + .3, 0)], [(0, 1, 2)]); [b.quad([(tx + s * w, ty - d, 0), (tx, ty - d, h), (tx + s * .42, ty - d - .25, .55), (tx + s * .85, ty - d - .3, 0)], c2) for s in (-1, 1)]; b.beam((tx, ty - d - .25, h + .05), (tx, ty + d + .2, h + .05), .06, .06, tm)
    [tube([(tx + s * w * .55, ty + e * d, h * .45), (tx + s * (w + .7), ty + e * (d + .15), 0)], .012, plain("rope", "#c9b78f", .9), smooth=False) for s in (-1, 1) for e in (-1, 1)]
    fx, fy = x - .55, y - 2.6; st = stonework(); [ball(fx + .52 * math.cos(math.tau * i / 9), fy + .52 * math.sin(math.tau * i / 9), .08, .17, st, .8, .3, i) for i in range(9)]; disc(fx, fy, .5); b.rod((fx, fy, .0), (fx, fy, .03), .44, plain("ash", "#4b4743", 1), 20); [b.rod((fx + .34 * math.cos(t), fy + .34 * math.sin(t), .06), (fx - .1 * math.cos(t), fy - .1 * math.sin(t), .22), .05, plain("charred", "#241c17", .9), 8) for t in (.4, 1.9, 3.3, 4.8)]; b.rod((fx, fy, .10), (fx, fy, .12), .12, glow("ember", "#ff7a2a", 1.5), 10)
    for px, py, a in ((fx - 1.35, fy - .1, 1.45), (fx + .1, fy - 1.25, .1)): d_ = Vector((math.cos(a), math.sin(a), 0)) * .62; b.rod(Vector((px, py, .2)) - d_, Vector((px, py, .2)) + d_, .2, wood("#6e5138"), 14); [b.rod(Vector((px, py, .2)) + s * d_, Vector((px, py, .2)) + s * d_ * 1.01, .17, wood("#c9a474"), 14) for s in (-1, 1)]
    ball(tx + 1.75, ty - 1.2, .30, .32, cloth("pack", "#3f6076"), 1.25, .15, 1); b.box(tx + 1.6, ty - 1.55, .1, tx + 1.9, ty - 1.42, .32, cloth("pocket", "#2f4a5c")); b.rod((tx + 1.5, ty - 1.2, .66), (tx + 2.0, ty - 1.2, .66), .11, cloth("roll", "#c9a24e"), 12)
def cart(b):
    """a hay cart with one wheel off, its load on the ground"""
    x, y = L.CART; m, k = wood("#94683f"), plain("iron_", "#2b2f31", .5, .7); M = Matrix.Translation((x, y, .62)) @ Euler((0, math.radians(-13), .22)).to_matrix().to_4x4(); P = lambda *p: tuple(M @ Vector(p)); [b.beam(P(-1.25, -.62 + i * .207, 0), P(1.25, -.62 + i * .207, 0), .19, .05, m, up=tuple(M.to_3x3() @ Vector((0, 0, 1)))) for i in range(7)]
    for s in (-1, 1): [b.beam(P(-1.25, s * .72, z), P(1.25, s * .72, z), .05, .16, m) for z in (.12, .34)]; [b.beam(P(a, s * .72, -.05), P(a, s * .72, .46), .06, .06, m, up=(1, 0, 0)) for a in (-1.2, 0, 1.2)]; b.beam(P(1.2, s * .42, -.05), P(3.0, s * .30, .05), .07, .07, m)
    def wheel(c, ax, r=.55):
        ax = Vector(ax).normalized(); u = ax.orthogonal().normalized(); v = ax.cross(u); c = Vector(c); n = 18; q = [c + (u * math.cos(math.tau * i / n) + v * math.sin(math.tau * i / n)) * r for i in range(n)]; [b.beam(q[i], q[(i + 1) % n], .08, .09, m, up=tuple(ax)) for i in range(n)]; [b.beam(c, q[i], .05, .05, m, up=tuple(ax)) for i in range(0, n, 3)]; b.rod(c - ax * .10, c + ax * .10, .09, k, 12)
    wheel(P(.0, -.98, -.08), M.to_3x3() @ Vector((0, 1, 0))); wheel(P(.0, .98, -.08), M.to_3x3() @ Vector((0, 1, 0))); wheel((x - 2.05, y - 1.0, .10), (.12, .05, 1))
    hay = leafy("hay", [(0, "#8d7434"), (.5, "#c4a24e"), (1, "#e2ca7c")], .2); q = np.random.default_rng(3)
    for i, (px, py, pz, r) in enumerate(((x + .35, y + .05, .95, .62), (x - .5, y, .80, .5), (x - 1.75, y + .55, .05, .55), (x - 2.5, y + .35, .02, .4))): n = 2600; d = q.normal(0, 1, (n, 3)); d[:, 2] = np.abs(d[:, 2]); d /= np.linalg.norm(d, axis=1, keepdims=True); put(cards("hay%d" % i, d * (q.random(n) ** .4)[:, None] * [r * 1.3, r, r * .62], q.normal(0, 1, (n, 3)) * [1, 1, .5], q.normal(0, 1, (n, 3)), q.uniform(.16, .34, n), q.uniform(.006, .012, n), hay), px, py, pz)
    disc(x - 1.9, y + .5, .5); crate(b, x + 2.1, y - 1.0, 0, .7, .55, .4, .5); [ball(x + 1.7 + .23 * i, y - 1.7 + .12 * math.sin(i * 2.2), .09, .12, plain("squash", "#d9822b", .5), .75, .06, i) for i in range(4)]
def lookout(b):
    """the surveyors' table: a level on its tripod, stakes with ribbon, a map weighted with stones"""
    x, y = L.LOOKOUT; k = plain("iron_", "#2b2f31", .5, .7); tm = wood("#a07a50"); tx = x + 1.3; [b.box(tx - .75, y - .42 + i * .21, .74, tx + .75, y - .23 + i * .21, .78, tm) for i in range(4)]; [b.beam((tx + p, y + s * .36, 0), (tx + p, y - s * .36, .74), .05, .06, tm) for p in (-.6, .6) for s in (-1, 1)]; b.box(tx - .55, y - .32, .78, tx + .35, y + .30, .79, plain("paper", "#e9e0c8", .9)); [b.beam((tx - .45 + .15 * i, y - .25 + .05 * math.sin(i * 2), .793), (tx - .32 + .15 * i, y - .1 + .12 * math.cos(i), .793), .02, .004, plain("ink", "#3f5a5e", .9)) for i in range(5)]; [ball(tx + a, y + c, .81, .05, stonework(), .7, .2, 1) for a, c in ((-.5, .24), (.3, -.26))]; b.rod((tx + .58, y, .78), (tx + .58, y, .92), .05, paint_("#3f6076"), 10)
    sx = x - .9; [b.rod((sx, y, 1.35), (sx + .5 * math.cos(t), y + .5 * math.sin(t), 0), .028, paint_("#c79a3f"), 7) for t in (.6, 2.7, 4.8)]; b.rod((sx, y, 1.33), (sx, y, 1.42), .11, k, 12); b.rod((sx - .18, y - .05, 1.52), (sx + .20, y + .05, 1.52), .065, paint_("#3f7a6d"), 12)
    for i, (a, c) in enumerate(((-3.6, -.3), (-2.2, .7), (3.3, .5), (4.4, -.5))): b.rod((x + a, y + c, -.1), (x + a, y + c, 1.15), .025, wood("#c9a474"), 6); b.beam((x + a, y + c, 1.05), (x + a + .32, y + c - .06, .95), .01, .16, plain("ribbon", "#e0603a", .8))
    crate(b, x + 2.7, y + .5, 0, .6, .5, .4, .2)
def pond():
    x, y, a, c = L.POND; r = np.random.default_rng(12); reed = leafy("reed", [(0, "#4b6a2f"), (.6, "#7c9242"), (1, "#c2ae62")], .25); T = []
    for v in range(3): n = 60; q = np.concatenate([r.normal(0, .13, (n, 2)), np.zeros((n, 1))], 1); T.append(cards("reeds", q, q * [2, 2, 0] + r.normal(0, .10, (n, 3)) + [0, 0, 1], r.normal(0, 1, (n, 3)), r.uniform(.7, 1.35, n), r.uniform(.013, .022, n), reed))
    for t in list(r.uniform(.2, 2.6, 26)) + list(r.uniform(3.4, 4.3, 12)): put(T[r.integers(3)], x + a * .99 * math.cos(t), y + c * 1.0 * math.sin(t), -.35, r.uniform(.8, 1.15), t)
    lily = plain("lily", "#5b8a3e", .5); b = Batch("lilies")
    for i in range(15):
        t, q, s = r.uniform(0, 6.28), r.uniform(.2, .72), r.uniform(.13, .24); px, py = x + a * q * math.cos(t), y + c * q * math.sin(t); a0 = r.uniform(0, 6.28); b._add(lily, [(px, py, -.40)] + [(px + s * math.cos(a0 + u), py + s * math.sin(a0 + u), -.395) for u in frange(.25, 6.0, 14)], [tuple(range(16))])
        if i % 4 == 0: flowers(px - .02, px + .02, py - .02, py + .02, -.5, 1, ["#f3c3d4"], i, 1.4)
    b.done()
def cairns(b):
    st = stonework()
    for i, (x, y) in enumerate(((71.2, 37.0), (41.9, 20.4), (18.6, 24.0), (23.4, 59.8), (62.4, 60.6))): [ball(x + .05 * math.sin(k * 2 + i), y + .04 * math.cos(k * 3), .10 + k * .19, .30 - k * .055, st, .55, .18, i + k) for k in range(5)]; disc(x, y, .27)
