"""What people built: houses with their own faces, the lab, the bridge, the dig, and the things that lie about."""
from nature import *
def rn(*k): return random.Random("|".join(map(str, k)))
def boards_mat(name, col, dark=.45, axis="X", w=.24):
    """painted timber cladding: one tone per board, the paint thin near the ground"""
    def f(n):
        s = n("ShaderNodeSeparateXYZ", Vector=n.pos()); u = n.math("DIVIDE", s.outputs[axis], w); i = n.math("FLOOR", u); fr = n.math("FRACT", u); t = n("ShaderNodeTexWhiteNoise", {"noise_dimensions": "1D"}, W=i).outputs[0]
        c = n.mix(n.math("MULTIPLY", t, .30), col, "#2a1a14"); g = n.noise(1, 7, .7, n.stretch(9, 9, .5)); c = n.mix(n.math("MULTIPLY", n.ramp(g, [(.5, 0.0), (.75, 1.0)]), dark), c, "#d9c7ae"); c = n.mix(n.math("MULTIPLY", n.ramp(s.outputs["Z"], [(.0, 1.0), (.1, 0.0)]), .5), c, "#4d3d2e")
        gap = n.math("LESS_THAN", fr, .07); return n.bsdf(Base_Color=n.mix(n.math("MULTIPLY", gap, .7), c, "#1c1310"), Roughness=.75, Normal=n.bump(n.math("ADD", n.math("MULTIPLY", gap, -1), n.math("MULTIPLY", g, .2)), .8, .02))
    return mat(name, f)
def paint_(col): return mat("paint" + col, lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(2, 7, .65), [(.5, 0.0), (.78, .5)]), col, "#8b7f6c"), Roughness=.6))
def wood(col="#7d5a3a"): return mat("wood" + col, lambda n: n.bsdf(Base_Color=n.mix(n.noise(1, 7, .7, n.stretch(7, 7, 7)), n.mix(.35, col, "#d5b994"), n.mix(.45, col, "#20150f")), Roughness=.8, Normal=n.bump(n.noise(9, 6), .3, .01)))
def stonework(): return mat("stonework", lambda n: (lambda v: n.bsdf(Base_Color=n.mix(n.ramp(v.outputs[0], [(.0, 1.0), (.06, 0.0)]), n.mix(n.noise(1.7, 6), "#aaa193", "#6f675c"), "#3e3831"), Roughness=.9, Normal=n.bump(v.outputs[0], .6, .04)))(n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=n.pos(), Scale=3.0)))
def tones(name, col, k=5):
    rr = rn(name); base = np.array([int(col[i:i + 2], 16) for i in (1, 3, 5)]); return [plain("%s%d" % (name, i), "#%02x%02x%02x" % tuple(int(max(0, min(255, c * (.72 + .5 * i / (k - 1)) + rr.uniform(-6, 6)))) for c in base), .85) for i in range(k)]
def roof(b, x0, x1, y0, y1, z, rise, col, seed, over=.5, ridge_axis="x"):
    """a pitched roof laid shingle by shingle, lifted and slipped here and there"""
    rr = rn("roof", seed); T = tones("shingle%s" % seed, col); u0, u1, v0, v1 = (x0, x1, y0, y1) if ridge_axis == "x" else (y0, y1, x0, x1); u0 -= over; u1 += over; mid = (v0 + v1) / 2; half = (v1 - v0) / 2 + over; drop = rise * over / ((v1 - v0) / 2); P = (lambda u, v, zz: (u, v, zz)) if ridge_axis == "x" else (lambda u, v, zz: (v, u, zz))
    top = z + rise; base = z - drop; sl = math.hypot(half, top - base); rows = int(sl / .26)
    for sgn in (-1, 1):
        b.quad([P(u0, mid + sgn * half, base - .03), P(u1, mid + sgn * half, base - .03), P(u1, mid, top - .03), P(u0, mid, top - .03)], T[0])
        for i in range(rows):
            t0, t1 = i / rows, min(1, (i + 1.35) / rows); u = u0 - rr.uniform(0, .3)
            while u < u1:
                w = rr.uniform(.24, .42); a, e = max(u0, u + .008), min(u1, u + w - .008); u += w
                if e - a < .03: continue
                s = rr.uniform(-.02, .02) / sl + (rr.random() < .015) * -.012; l = .045 + rr.uniform(0, .02); va, vb = mid + sgn * half * (1 - t0 - s), mid + sgn * half * (1 - t1); za, zb = base + (top - base) * (t0 + s) + l, base + (top - base) * t1 + .012; m = T[min(4, max(0, int(rr.gauss(2, 1.1))))]
                b._add(m, [P(a, va, za), P(e, va, za), P(e, vb, zb), P(a, vb, zb), P(a, va, za - .035), P(e, va, za - .035)], [(0, 1, 2, 3), (4, 5, 1, 0)])
    q = u0
    while q < u1: b.beam(P(q, mid, top + .05), P(min(u1, q + .38), mid, top + .065), .34, .05, T[rr.choice((1, 2, 3))]); q += .33
    return top
def glass_day(): return mat("dayglass", lambda n: n.bsdf(Base_Color=n.mix(n.noise(.9, 3), "#7fa9bb", "#33505f"), Roughness=.08, Specular_IOR_Level=.9))
def win(b, x, y, z, w, h, trim, hood=None, box=None, seed=0):
    g = glass_day(); b.box(x - w / 2, y - .03, z, x + w / 2, y, z + h, g); t = .11
    for a, c, d, e in ((-w / 2 - t, 0 - t, w / 2 + t, 0), (-w / 2 - t, h, w / 2 + t, h + t), (-w / 2 - t, 0, -w / 2, h), (w / 2, 0, w / 2 + t, h), (-.025, 0, .025, h), (-w / 2, h * .5 - .025, w / 2, h * .5 + .025)): b.box(x + a, y - .10, z + c, x + d, y, z + e, trim)
    b.box(x - w / 2 - .2, y - .26, z - .17, x + w / 2 + .2, y, z - .10, trim)
    if hood:
        n = 9
        for i in range(n): a = x - w / 2 - .22 + (w + .44) * i / n; c = a + (w + .44) / n; m = plain("hood%s%d" % (hood[i % 2], i % 2), hood[i % 2], .85); b.quad([(a, y, z + h + .42), (c, y, z + h + .42), (c, y - .5, z + h + .22), (a, y - .5, z + h + .22)], m); b.quad([(a, y - .5, z + h + .22), (c, y - .5, z + h + .22), (c, y - .5, z + h + .12), (a, y - .5, z + h + .12)], m)
    if box: b.box(x - w / 2 - .05, y - .42, z - .32, x + w / 2 + .05, y - .1, z - .10, wood()); flowers(x - w / 2, x + w / 2, y - .4, y - .12, z - .08, int(26 * w), box, seed)
_fl = {}
def flowers(x0, x1, y0, y1, z, n, cols, seed=0, s=1.0):
    rr = rn("fl", seed, x0)
    for _ in range(n):
        c = rr.choice(cols)
        if c not in _fl:
            r = np.random.default_rng(len(_fl)); k = 26; a = r.uniform(0, math.tau, k); m = 60; pet = cards("petal", np.stack([np.cos(a) * .012, np.sin(a) * .012, np.full(k, .17)], 1), np.stack([np.cos(a), np.sin(a), np.full(k, .35)], 1), np.tile([0, 0, 1.], (k, 1)), np.full(k, .055), np.full(k, .018), plain("petal" + c, c, .7)); stem = cards("stem", np.concatenate([r.normal(0, .04, (m, 2)), np.zeros((m, 1))], 1), r.normal(0, .7, (m, 3)) * [1, 1, .2] + [0, 0, 1], r.normal(0, 1, (m, 3)), r.uniform(.08, .17, m), np.full(m, .014), blade()); _fl[c] = (pet, stem)
        x, y, k, a = rr.uniform(x0, x1), rr.uniform(y0, y1), s * rr.uniform(.8, 1.3), rr.uniform(0, 6); [put(q, x, y, z, k, a) for q in _fl[c]]
def fence(b, pts, col="#e9e2d2", h=.85, gap=None, seed=0):
    """pickets, no two quite level"""
    m = paint_(col); rr = rn("fence", seed)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = math.hypot(x1 - x0, y1 - y0); n = max(1, int(d / .19)); f = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        for z in (.28, .62): b.beam((*f(0), z), (*f(1), z), .04, .08, m)
        for i in range(n + 1): x, y = f(i / n); t = h + rr.uniform(-.03, .03); post = i % 9 == 0; b.beam((x, y, -.1), (x + rr.uniform(-.012, .012), y, t + .12 * post), .11 if not post else .13, .03 if not post else .13, m, up=(0, 1, 0) if abs(x1 - x0) > abs(y1 - y0) else (1, 0, 0))
def house(b, key):
    x, y, w, d, floors, wall, rf, trim, seed = L.HOUSES[key]; x0, x1, y1 = x - w / 2, x + w / 2, y + d; h = 2.9 * floors + .35; rr = rn("house", seed); W, S, t = boards_mat("wall_" + key, wall), boards_mat("side_" + key, wall, axis="Y"), paint_(trim); k = .06
    b.box(x0 - .08, y - .08, -.3, x1 + .08, y1 + .08, .32, stonework()); b.box(x0, y, .3, x1, y1, h, W); [b.box(a - .012, y + .02, .3, a + .012, y1 - .02, h, S) for a in (x0, x1)]; rise = d * (.36 if floors > 1 else .42); mid = (y + y1) / 2
    for a in (x0, x1): b._add(S, [(a, y, h), (a, y1, h), (a, mid, h + rise)], [(0, 1, 2)])
    for a in (x0, x1): b.box(a - .11, y - k, .3, a + .11, y + .14, h - .1, t)
    b.box(x0 - .1, y - k - .02, h - .34, x1 + .1, y, h - .1, t)
    if floors > 1: b.box(x0 - .1, y - k - .02, 3.05, x1 + .1, y, 3.27, t)
    roof(b, x0, x1, y, y1, h, rise, rf, seed); [b.beam((a, y - .5, h - rise * .5 / (d / 2) - .02), (a, mid, h + rise - .02), .07, .22, t) for a in (x0 - .5, x1 + .5)]; b.box(x0 - .5, y - .62, h - rise * .5 / (d / 2) - .16, x1 + .5, y - .48, h - rise * .5 / (d / 2) - .03, plain("gutter", "#b9b4a6", .4, .6)); b.rod((x1 + .2, y - .1, h - .5), (x1 + .2, y - .1, .1), .05, plain("gutter", "#b9b4a6", .4, .6))
    dx = x if key != "jake" else x; door = {"home": "#e07a5f", "jake": "#e9b44c", "south": "#2f6f73", "east": "#b5452f", "north": "#7a4632"}[key]; b.box(dx - .55, y - .07, .3, dx + .55, y, 2.5, mat("door" + key, lambda n: n.bsdf(Base_Color=door, Roughness=.45))); b.box(dx - .28, y - .09, 1.5, dx + .28, y, 2.2, glass_day()); b.rod((dx + .4, y - .15, 1.25), (dx + .4, y - .07, 1.25), .05, plain("brass", "#c79a3f", .3, .9)); [b.box(dx + a, y - .13, .3, dx + a + .14, y, 2.64, t) for a in (-.7, .56)]; b.box(dx - .8, y - .16, 2.5, dx + .8, y, 2.68, t)
    b.box(dx - 1.0, y - 1.5, -.1, dx + 1.0, y, .24, stonework()); b.box(dx - .55, y - .95, .24, dx + .55, y - .25, .27, plain("mat" + key, "#6e4a35", 1))
    hood = {"home": ("#ef8d78", "#f4e4d2"), "jake": None, "south": ("#2f6f73", "#ecdfc4"), "east": None, "north": None}[key]; boxes = {"home": ["#f2c14e", "#f7f3ea"], "jake": ["#d9543f", "#f7f3ea"], "south": ["#d9543f", "#f2c14e"], "east": ["#b57edc", "#f7f3ea"], "north": ["#e86a92", "#f2c14e"]}[key]
    cols = [x0 + w * q for q in ((.12, .32, .72, .9) if key == "home" else (.17, .83, .33) if w < 9 else (.14, .34, .7, .88))]
    for i, wx in enumerate(cols):
        if abs(wx - dx) > 1.2: win(b, wx, y, 1.15, 1.15, 1.25, t, hood, boxes if i % 2 == 0 else None, seed * 9 + i)
        if floors > 1: win(b, wx, y, 4.0, 1.1, 1.3, t, hood if key == "home" else None, boxes if key == "jake" and i in (1, 2) else None, seed * 9 + 5 + i)
    if floors > 1 and key == "home": win(b, x, y, 4.0, .8, 1.1, t)
    # what sits on the roof
    cx = x1 - w * .2 if seed % 2 else x0 + w * .22; b.box(cx - .45, mid + .6, h, cx + .45, mid + 1.45, h + rise + .75, brick("chim", "#8f4a36", "#6d3527", "#9a8a78", .3)); b.box(cx - .55, mid + .5, h + rise + .75, cx + .55, mid + 1.55, h + rise + .9, stonework()); b.rod((cx, mid + 1.02, h + rise + .85), (cx, mid + 1.02, h + rise + 1.25), .15, plain("pot", "#a5583c", .8), 12)
    sz = lambda yy: h + rise * (yy - y) / (d / 2)
    if key == "jake": yy = y + 1.2; b.quad([(x0 + 1.4, yy, sz(yy) + .16), (x0 + 3.6, yy, sz(yy) + .16), (x0 + 3.6, yy + 1.4, sz(yy + 1.4) + .16), (x0 + 1.4, yy + 1.4, sz(yy + 1.4) + .16)], mat("solar", lambda n: (lambda s: n.bsdf(Base_Color=n.mix(s.outputs["Fac"], "#152d52", "#b9c4cc"), Roughness=.15))(n("ShaderNodeTexBrick", {"offset": 0}, Vector=n.stretch(1, 1, 0), Mortar_Size=.02, Brick_Width=.37, Row_Height=.33))))
    if key in ("home", "north"):
        gx = x - w * .22; gw = 2.7; gy = y + .5; gz = sz(gy); b.box(gx - gw / 2, gy, gz - .2, gx + gw / 2, mid, gz + 1.25, W); b._add(W, [(gx - gw / 2, gy, gz + 1.25), (gx + gw / 2, gy, gz + 1.25), (gx, gy, gz + 2.0)], [(0, 1, 2)]); win(b, gx, gy, gz + .25, 1.0, .85, t); roof(b, gx - gw / 2, gx + gw / 2, gy, mid + .7, gz + 1.25, .85, rf, seed + 20, .25, "y")
def lab(b):
    x, y, w, d = L.LAB; x0, x1 = x - w / 2, x + w / 2; c = mat("labwall", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(1, 6, .65, n.stretch(2, 2, .25)), [(.5, 0.0), (.75, .5)]), "#dcdcd4", "#9a9a90"), Roughness=.7)); s = plain("steelframe", "#4a5358", .4, .7); red = paint_("#b8392c"); g = glass_day()
    for i in range(4): b.box(x - 5.2 + i * .4, y - 3.6 + i * .42, -.1, x + 1.2 - i * .4, y, .15 * (i + 1), stonework() if i % 2 else c)
    b.box(x0, y, -.2, x1, y + d, 4.4, c); b.box(x0 - .15, y - .15, 4.4, x1 + .15, y + d + .15, 4.7, c); b.box(x0 + .2, y + .2, 4.7, x1 - .2, y + d - .2, 4.72, mat("gravel", lambda n: n.bsdf(Base_Color=n.mix(n.noise(14, 5), "#8b8a84", "#5f5e5a"), Roughness=1)))
    for i in range(6): a = x0 + 9.6 + i * 1.15; b.box(a, y - .06, .7, a + 1.05, y, 3.9, g); b.box(a + 1.05, y - .12, .6, a + 1.15, y, 4.0, s)
    b.box(x - 2.9, y - .08, .6, x - .9, y, 3.1, g); b.box(x - 1.94, y - .12, .6, x - 1.86, y, 3.1, s); b.box(x - 3.4, y - 1.6, 3.2, x - .4, y, 3.42, red)
    [b.box(x0 + .7 + i * .5, y - .1, .3, x0 + .9 + i * .5, y, 4.4, red) for i in range(3)]
    b.rod((x0 + 3.4, y + 4.2, 4.6), (x0 + 3.4, y + 4.2, 6.5), 2.2, c, 40); b.rod((x0 + 3.4, y + 4.2, 5.2), (x0 + 3.4, y + 4.2, 6.2), 2.23, g, 40); b.rod((x0 + 3.4, y + 4.2, 6.5), (x0 + 3.4, y + 4.2, 6.7), 2.4, s, 40); dish(b, x0 + 3.4, y + 4.2, 6.7, 1.7, c)
    for i in range(3): yy = y + 1.4 + i * 1.9; b.quad([(x + 1, yy, 4.95), (x + 7.4, yy, 4.95), (x + 7.4, yy + 1.4, 5.6), (x + 1, yy + 1.4, 5.6)], mat("solar", None))
    b.box(x - 2.6, y + 3.4, 4.7, x - .6, y + 5, 5.6, plain("unit", "#9aa2a4", .5, .4)); [b.rod((x - 2.1 + i, y + 4.2, 5.6), (x - 2.1 + i, y + 4.2, 5.66), .4, s, 20) for i in (0, 1)]
def bridge(b):
    x0, x1, y, w = L.BRIDGE; m = [wood(c) for c in ("#8a6440", "#7a5636", "#9a7350", "#6d4d32")]; rr = rn("bridge"); arch = lambda x: .16 + .42 * (1 - ((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2); q = x0
    while q < x1: a = rr.uniform(-.09, .09); b.beam((q, y - w / 2 + a - .1, arch(q)), (q + rr.uniform(-.02, .02), y + w / 2 + a + .1, arch(q)), .25, .09, rr.choice(m), up=(0, 0, 1)); q += .275
    for yy in (y - w / 2, y + w / 2):
        n = 8
        for i in range(n + 1): x = x0 + (x1 - x0) * i / n; b.beam((x, yy, -1.6), (x, yy, arch(x) + 1.12), .17, .17, m[1], up=(1, 0, 0)); b.box(x - .12, yy - .12, arch(x) + 1.12, x + .12, yy + .12, arch(x) + 1.18, m[2])
        for i in range(n):
            a, c = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n; [b.beam((a, yy, arch(a) + z), (c, yy, arch(c) + z), .09, .13, m[0]) for z in (.55, 1.0)]
def dig(b):
    x, y = L.CAVE; st = stonework(); b.box(x - 1.9, y - .35, -.2, x + 1.9, y - .1, 3.5, plain("void", "#050404", 1))
    for i in range(11): a = math.pi * i / 10; px, pz = x + math.cos(a) * 2.15, 1.9 + math.sin(a) * 2.0; ball(px, y - .4, pz, .52, st, .95, .25, i)
    for s in (-1, 1): [ball(x + s * 2.15, y - .4, .3 + i * .55, .5, st, .8, .25, i + 20) for i in range(4)]
    Y, K = plain("hazard", "#e8b21e", .6), plain("hazardk", "#1d1b19", .7)
    for bx, by in ((x - 1.6, y - 2.6), (x + 1.7, y - 2.4), (x + 5, y - 4.5)):
        for z in (.45, .85): [b.box(bx - .9 + i * .3, by - .03, z, bx - .6 + i * .3, by + .03, z + .24, Y if i % 2 else K) for i in range(6)]
        [b.beam((bx + s * .8, by - .3 * q, -.05), (bx + s * .8, by, 1.15), .07, .07, wood()) for s in (-1, 1) for q in (-1, 1)]
def pole_(b, x, y): m = wood("#6b4d35"); b.rod((x, y, -.3), (x, y, 7.4), .13, m, 12); b.beam((x - .9, y, 6.8), (x + .9, y, 6.8), .12, .12, m); [b.rod((x + a, y, 6.85), (x + a, y, 7.08), .05, plain("insul", "#4f8f8a", .2)) for a in (-.8, -.35, .35, .8)]; b.beam((x, y, 5.6), (x + 1.2, y - .3, 5.9), .07, .07, m); b.rod((x + 1.2, y - .3, 5.65), (x + 1.2, y - .3, 5.85), .24, plain("lampshade", "#3d5a52", .5), 16)
def bench(b, x, y, a=0): m = wood("#94683f"); [b.box(x - .85, y + i * .16, .44, x + .85, y + i * .16 + .13, .49, m) for i in range(3)]; [b.box(x - .85, y + .48, .62 + i * .17, x + .85, y + .52, .75 + i * .17, m) for i in range(2)]; [b.box(x + s - .04, y, 0, x + s + .04, y + .52, .95, plain("iron_", "#2b2f31", .5, .7)) for s in (-.7, .7)]
def props(b):
    P = [(94.6, 38.4), (111.5, 32.8), (125, 38.4), (114.6, 50.6), (127, 18.6)]; [pole_(b, *p) for p in P]; w = plain("wire", "#17181a", .6)
    for p, q in ((0, 1), (1, 2), (1, 4), (2, 3)): [hang((P[p][0] + a, P[p][1], 7.05), (P[q][0] + a, P[q][1], 7.05), .75, .014, w) for a in (-.8, .8)]
    bench(b, 114.2, 40.6); bench(b, 121.6, 40.2)
    # the plaza's planter with the old stone in the middle
    for i in range(24): a = math.tau * i / 24; ball(118 + 1.75 * math.cos(a), 36 + 1.75 * math.sin(a), .22, .27, stonework(), .85, .2, i)
    flowers(116.8, 119.2, 34.8, 37.2, .12, 130, ["#f2c14e", "#d9543f", "#f7f3ea"], 3, 1.5); ball(118, 36, .8, .85, stonework(), 1.35, .3, 2)
    # home: the front garden, washing line, wood pile, mailbox
    hx = L.HOUSES["home"]; fence(b, [(99.7, 36.7), (94.9, 36.7), (94.9, 40)], seed=1); fence(b, [(102.3, 36.7), (107.1, 36.7), (107.1, 40)], seed=2); flowers(95.7, 99.5, 39.0, 39.7, .0, 70, ["#f2c14e", "#e86a92", "#f7f3ea"], 1, 1.35); flowers(102.6, 106.6, 39.0, 39.7, .0, 60, ["#d9543f", "#f7f3ea", "#f2c14e"], 2, 1.35)
    b.box(102.55, 36.1, 0, 102.65, 36.2, 1.0, wood()); b.box(102.4, 35.9, 1.0, 102.8, 36.4, 1.28, paint_("#b8392c")); rr = rn("logs")
    for i in range(4):
        for j in range(5 - i): b.rod((107.5 + rr.uniform(-.05, .05), 41 + j * .27 + i * .13, .14 + i * .23), (108.5 + rr.uniform(-.05, .05), 41 + j * .27 + i * .13, .14 + i * .23), .13, wood("#a07a50"), 9)
    fence(b, [(130, 35.6), (126.4, 35.6), (126.4, 39)], "#5b4336", .8, seed=3); fence(b, [(132, 35.6), (135.6, 35.6), (135.6, 39)], "#5b4336", .8, seed=4)
    # route: stepping stones of a broken fence, sign by the bridge
    fence(b, [(73.4, 38.6), (69.5, 37.4), (65.8, 35.4)], "#9a7a55", .8, seed=5); m = wood("#8a6440")
    for sx, sy in ((90.2, 38.6), (74.4, 32.0), (68.8, 73)): b.box(sx - .06, sy - .05, -.2, sx + .06, sy + .05, 1.4, m); b.box(sx - .75, sy - .1, .95, sx + .75, sy - .03, 1.5, wood("#a87d50"))
def wildflowers():
    for x, y, r, c in ((106, 30, 1.6, ["#f7f3ea", "#f2c14e"]), (91.5, 42.5, 1.4, ["#b57edc", "#f7f3ea"]), (123, 32, 1.2, ["#f2c14e"]), (71, 28.5, 1.4, ["#f7f3ea", "#e86a92"]), (31, 20, 1.6, ["#f2c14e", "#f7f3ea"]), (20, 63, 1.4, ["#b57edc"]), (109, 45, 1.0, ["#f7f3ea"])): flowers(x - r, x + r, y - r * .8, y + r * .8, .02, int(45 * r), c, x, 1.1)
def daylight():
    world("#5f93cf", "#a9c9e2", "#d9d2bd", .62); d = bpy.data.lights.new("sun", "SUN"); d.energy = 4.6; d.color = kelvin(4700)[:3]; d.angle = math.radians(1.1); o = link("sun", d); o.rotation_euler = Vector((.62, .55, -.80)).to_track_quat("-Z", "Y").to_euler()
def build(x0, x1, y0, y1, dense=1.0):
    """only what this view can see, or what throws a shadow into it"""
    reset(5); daylight(); m = 7; ground(x0 - m, x1 + m, y0 - m, y1 + m + 3); water(); b = Batch("town"); hit = lambda x, y, r: x0 - r < x < x1 + r and y0 - r < y < y1 + r
    [house(b, k) for k, v in L.HOUSES.items() if hit(v[0], v[1] + 3, 11)]
    if hit(L.LAB[0], L.LAB[1], 14): mat("solar", lambda n: (lambda s: n.bsdf(Base_Color=n.mix(s.outputs["Fac"], "#152d52", "#b9c4cc"), Roughness=.15))(n("ShaderNodeTexBrick", {"offset": 0}, Vector=n.stretch(1, 1, 0), Mortar_Size=.02, Brick_Width=.37, Row_Height=.33))); lab(b)
    bridge(b); dig(b); props(b); wildflowers(); b.done(); [tree_(k, x, y, v, i) for i, (k, x, y, v) in enumerate(L.TREES) if hit(x, y, 8)]
    if dense: grass(x0 - .5, x1 + .5, y0 - 1.5, y1 + .5, dense)
    rocks(x0 - 1, x1 + 1, y0 - 1, y1 + 1)
from blocks import dish
if __name__ == "__main__":
    # python town.py NAME x0 x1 y0 y1 pixels-per-metre samples grass
    name = sys.argv[1]; x0, x1, y0, y1, ppm, smp, dense = map(float, sys.argv[2:9]); build(x0, x1, y0, y1, dense); bpy.context.scene.render.threads_mode = "AUTO"
    a = shoot(name, x0, x1, y0, y1, ppm, int(smp), L.LEAN, clear=False, bounces=4, top=60, thr=.04); g = grade(a, 1.0, 1.06, .03, ppm / 40, .004, 0); Image.fromarray(g[..., :3]).save(os.path.join(CACHE, name + ".png")); print(name, g.shape)
