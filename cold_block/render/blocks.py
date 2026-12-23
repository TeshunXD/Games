"""The buildings and street furniture of the drive home, seen from above at district.LEAN: two-flats, cottages, shops, warehouses,
roofs and what stands on them, fences, bare trees, street lamps. Only south faces and tops are ever seen, so only those carry detail.
Every maker takes a Batch and plain numbers in metres; nothing here knows where on the map it is used (that is district.py)."""
from topdown import *
import district as D
TAN = math.tan(math.radians(D.LEAN))                                                      # a point z metres up is drawn this much of z further north
def srnd(*k): return random.Random("|".join(map(str, k)))

# ------------------------------------------------------------------ materials
def roofing(name, base="#1b1b1e", snow=.5, scale=.38, kind="tar", dirt=None, ofs=0):
    """tar, gravel, silver coat, shingle or sheet roof under wind-blown snow; snow 0..1 is how much of it is covered. The wind came from the north-west"""
    dirt = dirt or "#0c0c0e"
    def f(n):
        P = n("ShaderNodeVectorMath", {"operation": "ADD"}, i0=n.pos(), i1=(ofs * 7.3, ofs * 3.1, 0)).outputs[0]; W = n("ShaderNodeMapping", Vector=P, Rotation=(0, 0, math.radians(35 + 11 * math.sin(ofs))), Scale=(.55, 1.7, 1)).outputs[0]; q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); x, y = q.outputs["X"], q.outputs["Y"]; m = lambda a, b: n.math("MULTIPLY", a, b)
        line = lambda v, d, w: n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", v, d)), w)
        c = n.mix(n.ramp(n.noise(.8, 7, .65, P), [(.35, 0.0), (.7, 1.0)]), base, n.mix(.55, base, dirt)); h = n.noise(20, 5, .6, P)
        if kind in ("tar", "silver", "gravel"):
            c = n.mix(m(line(x if ofs % 2 else y, 1.0, .04), .55), c, "#3a3b3f" if kind == "tar" else "#1c1b1a"); c = n.mix(n.ramp(n.noise(.55, 2, .3, P), [(.60, 0.0), (.61, .75)]), c, "#08080a" if kind != "gravel" else "#3a342c"); c = n.mix(n.ramp(n.noise(1.3, 6, .7, P), [(.55, 0.0), (.72, .5)]), c, "#5a4a3a")
            if kind == "gravel": c = n.mix(n.ramp(n.noise(42, 3, .7, P), [(.42, 0.0), (.60, .6)]), c, "#8d8272")
        if kind == "shingle": row = n.math("FRACT", n.math("DIVIDE", y, .22)); c = n.mix(m(n.math("LESS_THAN", row, .16), .8), c, "#060606"); c = n.mix(m(n("ShaderNodeTexBrick", {"offset": .5}, Vector=n.stretch(1, 1, 0), Color1=0, Color2=1, Mortar=0, Scale=1, Brick_Width=.34, Row_Height=.22, Mortar_Size=.004).outputs[0], .35), c, "#55504a"); h = row
        if kind == "sheet": w = n.math("SINE", m(x, 22)); c = n.mix(n.ramp(w, [(.2, 0.0), (1, .5)]), c, "#000000"); h = w; c = n.mix(n.ramp(n.noise(.9, 8, .7, P), [(.52, 0.0), (.64, .8)]), c, "#4a2c1c")
        fine = n.noise(5, 8, .68, P); big = n.math("ADD", m(n.noise(scale, 4, .55, W), .7), m(n.noise(scale * .42, 3, .5, P), .3)); v = n.math("ADD", big, m(n.math("SUBTRACT", fine, .5), .30)); t = .80 - .60 * snow
        thick = n.ramp(v, [(t, 0.0), (t + .10, 1.0)]); thin = n.ramp(v, [(t - .13, 0.0), (t + .03, .52)]); k = n.math("MAXIMUM", thick, thin); sc = n.mix(m(n.noise(1.6, 7, .7, P), .5), "#dfe5ee", "#7d828b"); bump = n.math("ADD", m(thick, 2.4), n.math("ADD", m(n.noise(2.2, 6, .6, W), m(thick, 2.2)), m(h, .35)))
        return n.bsdf(Base_Color=n.mix(k, c, sc), Roughness=n.mix(k, n.ramp(n.noise(1.1, 4, .5, P), [(.45, .75), (.7, .28)]), .8), Normal=n.bump(bump, .6, .05))
    return mat(name, f)
ROOFS = [("#1d1d20", "tar"), ("#6e7276", "silver"), ("#4b4238", "gravel"), ("#26272b", "tar"), ("#57504a", "gravel"), ("#8b8d8c", "silver"), ("#2c2422", "tar")]       # tar, silver paint, gravel
def roofpick(seed): return ROOFS[(seed * 5 + 2) % len(ROOFS)]
def lee(b, x0, y0, x1, y1, z, seed):
    """snow the wind dropped behind the parapets"""
    m = sn_(); rr = srnd("lee", seed); w = rr.uniform(.6, 1.5)
    grid("lee", frange(x0, x1, max(6, int((x1 - x0) / .12))), frange(y1 - w, y1, 22), lambda x, y: z - .02 + .42 * max(0, (y - y1 + w) / w) ** 1.6 * max(0, .55 + .9 * fbm(x * .5 + seed, y * .3, 2)), m); w = rr.uniform(.4, 1.1)
    grid("lee", frange(x0, x0 + w, 18), frange(y0, y1, max(6, int((y1 - y0) / .12))), lambda x, y: z - .02 + .34 * max(0, (x0 + w - x) / w) ** 1.6 * max(0, .5 + .9 * fbm(y * .5 + seed, x * .3, 4)), m)
def curtain(name, col, power, dark=.35):
    """a lit window with somebody's curtains in it"""
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); fold = n.noise(1, 4, .6, n.stretch(9, 1, .5)); c = n.mix(n.ramp(fold, [(.35, 0.0), (.65, 1.0)]), n.mix(dark, col, "#1a0a04"), col); return n("ShaderNodeEmission", Color=c, Strength=power)
    m = mat(name, f); m.cycles.emission_sampling = "NONE"; return m
def board(): return mat("plywood", lambda n: n.bsdf(Base_Color=n.mix(n.noise(1, 6, .7, n.stretch(2, 2, 22)), "#8b6a43", "#4e3a24"), Roughness=.8))
def glasses(rr, lit):
    """what a window shows: dark, lit warm, lit cold, a television"""
    k = rr.random()
    if k > lit: return window_glass("pane", "#10141c")
    return rr.choice([curtain("win_warm", "#ffb45e", 1.25), curtain("win_amber", "#ff9a3c", .8), curtain("win_cream", "#ffd9a0", 1.0), curtain("win_tv", "#6f9be8", .55)])
def white(): return mat("oldwhite", lambda n: snowed(n, n.mix(n.noise(3, 6), "#c9c5b8", "#8e897c"), .6, .75))
def coping(): return stone("coping", "#a39c8c")
def sn_(): return snow_mat("roofsnow", .25, "#cfd7e2")
def iron(): return painted_steel("iron", "#17181b", .15, True, .5)
def galv(): return painted_steel("galv", "#8b9094", .25, True, .45)
def oldwood(): return mat("oldwood", lambda n: snowed(n, n.mix(n.noise(1, 6, .7, n.stretch(12, 2, 12)), "#5b5148", "#2f2a26"), .85, .8))

# ------------------------------------------------------------------ geometry helpers
def prism(b, pts, z0, z1, m):
    """upright solid over a counter-clockwise footprint"""
    n = len(pts); b._add(m, [(x, y, z) for z in (z0, z1) for x, y in pts], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
def slab(b, x0, y0, x1, y1, z0, z1, m, r=0, corners="", k=8):
    """a pavement block with some corners rounded: sw se ne nw"""
    p = []
    for name, cx, cy, a in (("sw", x0, y0, 180), ("se", x1, y0, 270), ("ne", x1, y1, 0), ("nw", x0, y1, 90)):
        if name in corners.split(): ox = cx + (r if cx == x0 else -r); oy = cy + (r if cy == y0 else -r); p += [(ox + r * math.cos(math.radians(a + 90 * i / k)), oy + r * math.sin(math.radians(a + 90 * i / k))) for i in range(k + 1)]
        else: p.append((cx, cy))
    prism(b, p, z0, z1, m)
def ridge(x0, y0, x1, y1, h, m, seed=0, cell=.16, rough=1.0):
    """a bank of ploughed snow along a line, lumpy, thinner at both ends"""
    s = srnd(seed).uniform(0, 90); along = (x1 - x0) > (y1 - y0); L_ = max(x1 - x0, y1 - y0); W_ = min(x1 - x0, y1 - y0); nx, ny = max(6, int((x1 - x0) / cell)), max(6, int((y1 - y0) / cell))
    def f(x, y):
        u, v = (x - x0, (y - y0) / W_) if along else (y - y0, (x - x0) / W_); e = min(1, u / .8, (L_ - u) / .8); a = max(0, 1 - (2 * v - 1) ** 2)
        return -.03 + h * max(0, e) ** .5 * a ** .7 * (.55 + rough * (.75 * fbm(x * .9 + s, y * .9, 2) + .30 * fbm(x * 3.3 + s, y * 3.3, 6, 3)))
    return grid("ridge", frange(x0, x1, nx), frange(y0, y1, ny), f, m)
def drift(x0, y0, x1, y1, z, h, m, seed=0, cell=.25, fn=None):
    s = srnd(seed).uniform(0, 90); return grid("drift", frange(x0, x1, max(3, int((x1 - x0) / cell))), frange(y0, y1, max(3, int((y1 - y0) / cell))), lambda x, y: z + h * (.35 + .8 * fbm(x * .45 + s, y * .45, 1)) * (fn(x, y) if fn else 1), m)
def sign(text, x, y, z, size, m, up=90, face="label", track=0, wide=1.0):
    """letters reading from the south; up = tilt of the board they lie on (90 = upright, 0 = flat on a roof)"""
    o = lettering(text, size, m, face, .012, track); o.rotation_euler = (math.radians(up), 0, 0); o.location = (x, y, z); o.scale = (wide, 1, 1); return o
def window(b, x, z, w, h, y, m, trim, frame, lintel=True, mull=True, normal=(0, -1), ox=0):
    """a sash window standing out of a wall by its frame; (x, y) = its middle on the wall, normal = which way the wall looks"""
    nx, ny = normal; tx, ty = -ny, nx; at = lambda u, d: (x + tx * u + nx * d, y + ty * u + ny * d)
    def bar(u0, u1, z0, z1, d, mm):
        a, c, e, g = at(u0, 0), at(u1, 0), at(u1, d), at(u0, d); pts = [a, g, e, c]; area_ = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])); prism(b, pts if area_ > 0 else pts[::-1], z0, z1, mm)
    bar(-w / 2, w / 2, z, z + h, .02, m); f = .07
    for u0, u1, z0, z1 in ((-w / 2 - f, -w / 2, z, z + h), (w / 2, w / 2 + f, z, z + h), (-w / 2 - f, w / 2 + f, z + h, z + h + f)): bar(u0, u1, z0, z1, .06, frame)
    if mull: bar(-w / 2, w / 2, z + h * .52, z + h * .52 + .07, .045, frame)
    bar(-w / 2 - .14, w / 2 + .14, z - .14, z, .15, trim)
    if lintel: bar(-w / 2 - .16, w / 2 + .16, z + h + f, z + h + f + .26, .08, trim)
def posts(b, a, c, m, h=.9, step=.16, z=0, rail=.06, r=.02):
    """railing with balusters from a to c (xy pairs, or xyz)"""
    a = Vector((*a, z) if len(a) == 2 else a); c = Vector((*c, z) if len(c) == 2 else c); up = Vector((0, 0, h)); n = max(1, int((c - a).length / step)); b.beam(a + up, c + up, rail, rail * .8, m); b.beam(a + up * .15, c + up * .15, rail * .7, rail * .7, m)
    for i in range(n + 1): p = a.lerp(c, i / n); b.beam(p, p + up, r * 2, r * 2, m, (0, 1, 0))
def mesh_mat():
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); u = n.math("ADD", q.outputs["X"], q.outputs["Y"]); z = q.outputs["Z"]; ln = lambda s: n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", n.math(s, u, z), .10)), .17); k = n.math("MAXIMUM", ln("ADD"), ln("SUBTRACT"))
        return n("ShaderNodeMixShader", Fac=k, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n.bsdf(Base_Color="#a7acb0", Metallic=.6, Roughness=.45).outputs[0])
    return mat("chainlink", f)
def chain(b, pts, h=1.2, step=2.4, z=.15, barbed=False, gaps=()):
    """chain-link fence through points; a snow line lies on the top rail"""
    m = galv(); ml = mesh_mat()
    for a, c in zip(pts, pts[1:]):
        a, c = Vector((*a, z)), Vector((*c, z)); L_ = (c - a).length; n = max(1, round(L_ / step))
        for i in range(n + 1): p = a.lerp(c, i / n); b.rod(p, p + Vector((0, 0, h + .10)), .035, m, 8); b.rod(p + Vector((0, 0, h + .10)), p + Vector((0, 0, h + .14)), .05, m, 8)
        b.rod(a + Vector((0, 0, h)), c + Vector((0, 0, h)), .024, m, 6); b.quad([a, c, c + Vector((0, 0, h)), a + Vector((0, 0, h))], ml)
        if barbed:
            for k in (.12, .24, .36): b.rod(a + Vector((0, -k * .5, h + k)), c + Vector((0, -k * .5, h + k)), .010, m, 4)
def ironfence(b, a, c, h=1.5, z=.15, piers=3.6, pm=None):
    """black pickets between brick piers with stone caps"""
    m = iron(); a, c = Vector((*a[:2], z)), Vector((*c[:2], z)); L_ = (c - a).length; n = max(1, round(L_ / piers)); cp = coping()
    for i in range(n + 1): p = a.lerp(c, i / n); b.box(p.x - .23, p.y - .23, z, p.x + .23, p.y + .23, z + h, pm); b.box(p.x - .29, p.y - .29, z + h, p.x + .29, p.y + .29, z + h + .12, cp)
    k = max(2, int(L_ / .13)); [b.beam(a.lerp(c, i / k), a.lerp(c, i / k) + Vector((0, 0, h * .92)), .022, .022, m, (0, 1, 0)) for i in range(k + 1)]
    for q in (.2, .8): b.beam(a + Vector((0, 0, h * q)), c + Vector((0, 0, h * q)), .05, .04, m)
def boards(b, x0, x1, y, h, m, z=.15, seed=0):
    """wooden plank fence along x"""
    rr = srnd(seed, x0); x = x0
    while x < x1 - .05: b.box(x, y - .02, z, min(x1, x + .135), y + .02, z + h * rr.uniform(.93, 1.02), m); x += .15 if rr.random() > .03 else .34
    b.box(x0, y + .02, z + h * .25, x1, y + .08, z + h * .25 + .08, m); b.box(x0, y + .02, z + h * .75, x1, y + .08, z + h * .75 + .08, m)

# ------------------------------------------------------------------ things on roofs
def parapet(b, x0, y0, x1, y1, z, h, wall, cap, t=.28, sides="nsew", snowy=True):
    """walls round a roof with stone coping and snow lying on some of it"""
    rr = srnd(x0, y0); seg = dict(s=(x0, y0, x1, y0 + t), n=(x0, y1 - t, x1, y1), w=(x0, y0, x0 + t, y1), e=(x1 - t, y0, x1, y1))
    for k in sides:
        a, c, d, e = seg[k]; b.box(a, c, z, d, e, z + h, wall); b.box(a - .05, c - .05, z + h, d + .05, e + .05, z + h + .09, cap)
        if snowy:
            L_ = max(d - a, e - c); p = 0
            while p < L_ - .5:
                q = min(L_, p + rr.uniform(.8, 3.5)); 
                if rr.random() < .62: snow_cap(*((a + p, c - .02, a + q, e + .02) if d - a > e - c else (a - .02, c + p, d + .02, c + q)), z + h + .085, .07, sn_(), .10, .05)
                p = q + rr.uniform(.1, 1.0)
def rtu(b, x, y, z, w=2.2, d=1.5, h=1.1, fans=1, seed=0, col="#7d8286"):
    """rooftop heating unit on rails with fan grilles; warm ones have melted the snow round them"""
    m = painted_steel("rtu" + col, col, .3, True, .5); dk = plain("grille", "#0b0c0e", .6); b.box(x - w / 2, y - d / 2, z + .16, x + w / 2, y + d / 2, z + h, m); [b.box(x - w / 2 - .1, y + s * d * .32 - .06, z, x + w / 2 + .1, y + s * d * .32 + .06, z + .16, dk) for s in (-1, 1)]
    for i in range(fans):
        cx = x + (i - (fans - 1) / 2) * w / fans; r = min(d, w / fans) * .36; b.rod((cx, y, z + h), (cx, y, z + h + .10), r + .06, m, 24); b.rod((cx, y, z + h + .10), (cx, y, z + h + .105), r, dk, 24); [b.beam((cx - r * math.cos(a), y - r * math.sin(a), z + h + .115), (cx + r * math.cos(a), y + r * math.sin(a), z + h + .115), .025, .015, m) for a in (0, .78, 1.57, 2.36)]; b.rod((cx, y, z + h + .1), (cx, y, z + h + .135), r * .22, m, 12)
    for i in range(int(w / .14)): b.box(x - w / 2 + .08 + i * .14, y - d / 2 - .015, z + .3, x - w / 2 + .14 + i * .14, y - d / 2, z + h - .15, dk)
def pipe(b, x, y, z, h=.7, r=.07, hat=False, m=None):
    m = m or galv(); b.rod((x, y, z), (x, y, z + h), r, m, 12)
    if hat: b.rod((x, y, z + h + .05), (x, y, z + h + .10), r * 2.0, m, 14)
    else: b.rod((x, y, z + h), (x, y, z + h + .004), r * .72, plain("hole", "#030303", 1), 10)
def turbine(b, x, y, z, r=.24):
    m = galv(); b.rod((x, y, z), (x, y, z + .3), r * .8, m, 16); [b.beam((x + r * math.cos(a), y + r * math.sin(a), z + .3), (x + r * .5 * math.cos(a + .5), y + r * .5 * math.sin(a + .5), z + .62), .07, .02, m) for a in [math.tau * i / 14 for i in range(14)]]; b.rod((x, y, z + .60), (x, y, z + .64), r * .6, m, 16)
def chimney(b, x, y, z, h, m, w=.7, d=.55, pots=1):
    b.box(x - w / 2, y - d / 2, z - .5, x + w / 2, y + d / 2, z + h, m); b.box(x - w / 2 - .06, y - d / 2 - .06, z + h, x + w / 2 + .06, y + d / 2 + .06, z + h + .10, coping())
    for i in range(pots): px = x + (i - (pots - 1) / 2) * .32; b.rod((px, y, z + h + .1), (px, y, z + h + .42), .11, plain("clay", "#7a3f28", .8), 14); b.rod((px, y, z + h + .42), (px, y, z + h + .424), .08, plain("hole", "#030303", 1), 12)
def skylight(b, x, y, z, w=1.6, d=1.2, lit=False, bars=4):
    f = galv(); g = curtain("sky_lit", "#ffc477", .9) if lit else window_glass("pane", "#10141c"); b.box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + .32, f); r = z + .32 + d * .22
    b.quad([(x - w / 2, y - d / 2, z + .33), (x + w / 2, y - d / 2, z + .33), (x + w / 2, y, r), (x - w / 2, y, r)], g); b.quad([(x - w / 2, y, r), (x + w / 2, y, r), (x + w / 2, y + d / 2, z + .33), (x - w / 2, y + d / 2, z + .33)], g)
    for i in range(bars + 1): u = x - w / 2 + w * i / bars; b.beam((u, y - d / 2, z + .35), (u, y, r + .02), .04, .04, f); b.beam((u, y, r + .02), (u, y + d / 2, z + .35), .04, .04, f)
    b.beam((x - w / 2, y, r + .03), (x + w / 2, y, r + .03), .07, .05, f)
def hatch(b, x, y, z, ajar=False): m = galv(); b.box(x - .45, y - .55, z, x + .45, y + .55, z + .35, m); b.beam((x, y - .58, z + .39), (x, y + .58, z + (.39 if not ajar else .9)), .98, .05, m); 
def dish(b, x, y, z, a=2.2, m=None):
    m = plain("dish", "#b8babb", .45); d = Vector((math.cos(a) * .7, math.sin(a) * .7, .55)).normalized(); o = Vector((x, y, z + .55)); b.rod((x, y, z), o, .025, galv(), 6); u = d.orthogonal().normalized(); v = d.cross(u); n = 18
    ring = lambda r, k: [tuple(o + (u * math.cos(math.tau * i / n) + v * math.sin(math.tau * i / n)) * r + d * k) for i in range(n)]; b._add(m, ring(.10, 0) + ring(.38, .10), [tuple(range(n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); b.rod(o, o + d * .42, .012, galv(), 5)
def antenna(b, x, y, z, h=2.0, a=0): 
    m = galv(); b.rod((x, y, z), (x, y, z + h), .02, m, 6); c, s = math.cos(a), math.sin(a); b.beam((x - c * .8, y - s * .8, z + h), (x + c * .8, y + s * .8, z + h), .025, .02, m); [b.beam((x + c * k - s * q, y + s * k + c * q, z + h), (x + c * k + s * q, y + s * k - c * q, z + h), .014, .014, m) for k, q in ((-.7, .55), (-.4, .5), (-.1, .45), (.2, .4), (.5, .34), (.75, .3))]
def bulkhead(b, x, y, z, seed):
    """the head of the stairs, with a caged lamp over its door that nobody switches off"""
    m = bricks("bulk%d" % (seed % 2), *(("#4b3226", "#2f211b"), ("#5e5a52", "#47443e"))[seed % 2]); w, d, h = 1.7, 2.6, 2.1; b.box(x - w / 2, y - d / 2, z, x + w / 2, y + d / 2, z + h, m); b.quad([(x - w / 2 - .1, y - d / 2 - .1, z + h + .03), (x + w / 2 + .1, y - d / 2 - .1, z + h + .03), (x + w / 2 + .1, y + d / 2 + .1, z + h + .03), (x - w / 2 - .1, y + d / 2 + .1, z + h + .03)], roofing("bulkroof", "#26262a", .75, .8)); b.box(x - .42, y - d / 2 - .04, z, x + .42, y - d / 2, z + 1.85, plain("bulkdoor", "#3d4a44", .5))
    if seed % 3 != 1: b.box(x - .10, y - d / 2 - .16, z + 1.92, x + .10, y - d / 2, z + 2.04, glow("bulklamp", "#ffc27a", 8)); area((x, y - d / 2 - .2, z + 1.9), (x, y - d / 2 - 1.8, z), .2, 16, kelvin(2600))
def tank(b, x, y, z, r=1.5, h=2.6):
    """wooden water tank on a steel frame"""
    st = painted_steel("tankleg", "#5b3a28", .7); wd = oldwood(); [b.ibeam((x + sx * r * .7, y + sy * r * .7, z), (x + sx * r * .7, y + sy * r * .7, z + 1.8), .16, .16, st) for sx in (-1, 1) for sy in (-1, 1)]; b.box(x - r, y - r, z + 1.75, x + r, y + r, z + 1.95, st); b.rod((x, y, z + 1.95), (x, y, z + 1.95 + h), r, wd, 40)
    for k in range(6): b.rod((x, y, z + 2.1 + k * h / 6), (x, y, z + 2.14 + k * h / 6), r + .02, iron(), 40)
    n = 32; t = z + 1.95 + h; b._add(roofing("tankroof", "#24211f", .72, .5, "tar"), [(x + (r + .18) * math.cos(math.tau * i / n), y + (r + .18) * math.sin(math.tau * i / n), t) for i in range(n)] + [(x, y, t + .85)], [(i, (i + 1) % n, n) for i in range(n)])
def clutter(b, x0, y0, x1, y1, z, seed=0, n=6, clear=None):
    """a believable scatter of vents, pipes, hatches and dishes, kept off each other"""
    rr = srnd("clutter", seed); used = []; kinds = ["pipe", "pipe", "hat", "turbine", "hatch", "dish", "sky", "antenna", "rtu", "bucket"]
    for i in range(n * 4):
        if len(used) >= n: break
        x, y = rr.uniform(x0 + .7, x1 - .7), rr.uniform(y0 + .7, y1 - .7)
        if any(math.hypot(x - a, y - c) < 1.3 for a, c in used) or (clear and math.dist((x, y), clear) < 2.7): continue
        k = kinds[(len(used) * 3 + seed) % len(kinds)]; used.append((x, y))
        if k == "pipe": pipe(b, x, y, z, rr.uniform(.4, 1.0), rr.choice((.05, .07, .10)))
        elif k == "hat": pipe(b, x, y, z, rr.uniform(.6, 1.1), .10, True)
        elif k == "turbine": turbine(b, x, y, z)
        elif k == "hatch": hatch(b, x, y, z)
        elif k == "dish": dish(b, x, y, z, rr.uniform(1.8, 2.8))
        elif k == "sky": skylight(b, x, y, z, 1.2, .9, rr.random() < .35, 3)
        elif k == "antenna": antenna(b, x, y, z, 1.8, rr.uniform(0, 3))
        elif k == "rtu": rtu(b, x, y, z, 1.5, 1.0, .8, 1)
        else: b.rod((x, y, z), (x, y, z + .32), .16, plain("bucket", "#a9471c", .6), 14)

# ------------------------------------------------------------------ buildings
def awning(b, x0, x1, y, z, col, stripe=None, out=1.1, drop=.75, scallop=True):
    """canvas or tin awning over a shop front; its slope faces the sky, so its lettering reads from above"""
    m = mat("awn" + col + str(stripe), lambda n: snowed(n, n.mix(n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", n("ShaderNodeSeparateXYZ", Vector=n.pos()).outputs["X"], .5)), .5), col, stripe) if stripe else n.mix(n.noise(2, 5), col, n.mix(.45, col, "#0b0b0c")), .75, .93)); b.quad([(x0, y - out, z - drop), (x1, y - out, z - drop), (x1, y, z), (x0, y, z)], m); b.quad([(x0, y - out, z - drop - .22), (x1, y - out, z - drop - .22), (x1, y - out, z - drop), (x0, y - out, z - drop)], m)
    return math.degrees(math.atan2(drop, out))
def bricks(name, a, c, mortar="#8a8072", soot=.30):
    """brickwork for a wall facing south, more than twice its real size: at true size the courses vanish from up here"""
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); v = n("ShaderNodeCombineXYZ", X=q.outputs["X"], Y=q.outputs["Z"]); br = n("ShaderNodeTexBrick", {"offset": .5}, Vector=v, Color1=a, Color2=c, Mortar=mortar, Scale=1, Mortar_Size=.020, Mortar_Smooth=.3, Bias=-.2, Brick_Width=.46, Row_Height=.165)
        k = n.mix(.45, br.outputs[0], n.mix(br.outputs["Fac"], a, mortar), "SCREEN"); k = n.mix(n.ramp(n.noise(.6, 5), [(.52, 0.0), (.70, .5)]), k, n.mix(.6, k, mortar)); k = n.mix(n.math("MULTIPLY", n.ramp(n.noise(1, 6, .6, n.stretch(3.2, 3.2, .22)), [(.42, 0.0), (.75, 1.0)]), soot), k, "#0d0b0b")
        return n.bsdf(Base_Color=k, Roughness=.86, Normal=n.bump(n.math("MULTIPLY", br.outputs["Fac"], -1), .6, .02))
    return mat(name, f)
def two_flat(b, x0, x1, y0, y1, h=7.8, seed=0, wall=("#5b2e20", "#3f2118"), cap="#a89f8c", bay="l", bay_cap=False, porch="balcony", lit=.4, boarded=0, roof_snow=.55, roof="#1b1b1e", dent=True, name=None, base="#8f897c", porch_x=None, step_y=None, rail=None, lights=None):
    """a Chicago two-flat: brick front with a bay, stone bands, a porch on brick piers, a parapet with corner piers, a flat tar roof"""
    rr = srnd("flat", seed); w = x1 - x0; m = bricks("br_%s" % (name or seed), *wall); side = bricks("side_%s" % (seed % 3), "#4b3226", "#2f211b", "#3a332e", .7); st = stone("trim" + cap, cap); wh = white(); bs = stone("base" + base, base, snow=False); rail = rail or wh; z1 = .9; f = (h - z1 - .5) / 2
    b.box(x0, y0 + .32, 0, x1, y1, h, side); b.box(x0, y0, z1, x1, y0 + .33, h, m); b.box(x0 - .04, y0 - .05, 0, x1 + .04, y0 + .3, z1, bs)
    bw = w * .47; bx0 = x0 + .25 if bay == "l" else x1 - .25 - bw; bx1 = bx0 + bw; out = .95; px0, px1 = porch_x or ((bx1 + .25, x1 - .05) if bay == "l" else (x0 + .05, bx0 - .25)); H = h + .75
    pane = lambda k: board() if boarded and rr.random() < boarded else glasses(rr, lit)
    if bay:
        foot = [(bx0, y0 + .1), (bx0 + bw * .24, y0 - out), (bx1 - bw * .24, y0 - out), (bx1, y0 + .1)]; top = H if not bay_cap else h - .35; prism(b, foot, z1, top, m); grow = lambda k: [(bx0 - k, y0 + .1), (bx0 + bw * .24 - k * .6, y0 - out - k), (bx1 - bw * .24 + k * .6, y0 - out - k), (bx1 + k, y0 + .1)]; prism(b, grow(.05), 0, z1, bs)
        for z in (z1, z1 + f - .30, h - .55): prism(b, grow(.09), z, z + .22, st)
        if bay_cap: prism(b, grow(.22), top, top + .16, wh); q = grow(.18); b._add(roofing("baycap", "#77797a", .7, .7, "tar"), [(x, y, top + .16) for x, y in q] + [(bx0 + bw * .3, y0, top + .75), (bx1 - bw * .3, y0, top + .75)], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5)])
        else: prism(b, grow(.10), H, H + .12, st)
        ww = bw * .52 - .5
        for r in (0, 1):
            z = z1 + r * f + .72; window(b, (bx0 + bx1) / 2, z, ww, 1.75, y0 - out, pane(0), st, wh)
            for s in (-1, 1): a = Vector((bw * .24, -(out + .1))).normalized(); cx = (bx0 + bw * .12) if s < 0 else (bx1 - bw * .12); window(b, cx, z, .62, 1.75, y0 - out / 2 + .05, pane(0), st, wh, normal=(s * abs(a.y), -abs(a.x)))
    else:
        for r in (0, 1):
            for cx in (x0 + w * .16, x1 - w * .16): window(b, cx, z1 + r * f + .72, 1.15, 1.75, y0, pane(0), st, wh)
    b.box(x0, y0 - .06, h - .55, x1, y0 + .05, h - .33, st); b.box(x0, y0 - .08, z1, x1, y0 + .05, z1 + .18, st)
    if dent:
        k = x0 + .15
        while k < x1 - .2: b.box(k, y0 - .14, h - .05, k + .16, y0 + .02, h + .18, m); k += .34
        b.box(x0, y0 - .18, h + .18, x1, y0 + .05, h + .28, m)
    # the front parapet stands higher and carries stone-capped piers at its ends
    b.box(x0, y0, h, x1, y0 + .33, H, m); b.box(x0 - .06, y0 - .08, H, x1 + .06, y0 + .40, H + .10, st); [(b.box(x - .32, y0 - .10, H - .3, x + .32, y0 + .5, H + .38, m), b.box(x - .40, y0 - .18, H + .38, x + .40, y0 + .58, H + .50, st)) for x in (x0 + .32, x1 - .32)]
    if rr.random() < .5: cx = (x0 + x1) / 2; b.box(cx - .9, y0, H, cx + .9, y0 + .33, H + .45, m); b.box(cx - 1.0, y0 - .08, H + .45, cx + 1.0, y0 + .40, H + .55, st)
    parapet(b, x0, y0 + .2, x1, y1, h, .55, side, st, .25, "new"); b.quad([(x0, y0, h + .06), (x1, y0, h + .06), (x1, y1, h + .06), (x0, y1, h + .06)], roofing("roof%d" % seed, roofpick(seed)[0], roof_snow, .4, roofpick(seed)[1], ofs=seed)); lee(b, x0 + .25, y0 + .4, x1 - .25, min(y1, y0 + 12) if y1 - y0 > 14 else y1 - .25, h + .06, seed)
    clutter(b, x0 + .4, y0 + 1.2, x1 - .4, y1 - .4, h + .06, seed, 6 + seed % 3); chimney(b, x0 + w * rr.uniform(.12, .2) if seed % 2 else x1 - w * .15, y0 + rr.uniform(3, 6), h, 1.1, side, .9, .6, 1 + seed % 2)
    if porch: porch_(b, px0, px1, y0, z1, f, m, st, wh, rail, porch, pane(1), rr, step_y)
    if lights: xmas(bx0, y0 - out - .1, bx1, z1 + f - .1, lights, seed); xmas(px0, y0 - 2.4, px1, z1 + f + .85 if porch == "balcony" else z1 + .95, lights, seed + 1)
    return dict(porch=(px0, px1), bay=(bx0, bx1), base=z1, floor=f, top=H)
def porch_(b, x0, x1, y0, z1, f, m, st, wh, rail, kind, pane, rr, step_y=None, depth=2.4):
    y = y0 - depth; fl = oldwood(); b.box(x0, y, z1 - .16, x1, y0, z1, fl); b.box(x0 + .05, y + .1, 0, x1 - .05, y + .2, z1 - .16, mat("lattice", lambda n: n.bsdf(Base_Color="#191512", Roughness=.9))); d = .92; cx = (x0 + x1) / 2
    door = plain("door%d" % rr.randint(0, 3), rr.choice(("#3a1a12", "#14281f", "#1b2436", "#4a4238")), .5); b.box(cx - d / 2 - .1, y0 - .05, z1, cx + d / 2 + .1, y0, z1 + 2.35, wh); b.box(cx - d / 2, y0 - .08, z1, cx + d / 2, y0, z1 + 2.1, door); b.box(cx - .26, y0 - .09, z1 + 1.1, cx + .26, y0, z1 + 1.9, pane)
    zr = z1 + f - .12
    if kind != "open":
        for x in (x0 + .25, x1 - .25): b.box(x - .25, y, 0, x + .25, y + .5, zr if kind == "roof" else zr + 1.05, m); b.box(x - .31, y - .06, zr + (0 if kind == "roof" else 1.05), x + .31, y + .56, zr + (.1 if kind == "roof" else 1.17), st)
        b.box(x0 - .1, y - .1, zr - .28, x1 + .1, y0, zr, wh); b.quad([(x0 - .1, y - .1, zr + .01), (x1 + .1, y - .1, zr + .01), (x1 + .1, y0, zr + .01), (x0 - .1, y0, zr + .01)], roofing("porchroof%d" % rr.randint(0, 2), "#24262a", .7, .8))
        if kind == "balcony": posts(b, (x0 + .5, y + .2), (x1 - .5, y + .2), rail, .95, .17, zr); [posts(b, (x, y + .3), (x, y0), rail, .95, .2, zr) for x in (x0 + .1, x1 - .1)]; b.box(cx - .4, y0 - .06, zr + .05, cx + .4, y0, zr + 2.0, pane)
    sw = min(1.9, x1 - x0 - .8); n = 5; s0 = step_y or y - n * .29
    for i in range(n): a = y - (n - i) * (y - s0) / n; b.box(cx - sw / 2, a, 0, cx + sw / 2, y + .02, (i + 1) * z1 / n - .02, fl)
    for s in (-1, 1):
        x = cx + s * (sw / 2 + .04); b.beam((x, s0 + .05, .95), (x, y, z1 + .92), .07, .06, rail); [b.beam((x, s0 + .05 + (y - s0) * t, z1 * t + .1), (x, s0 + .05 + (y - s0) * t, z1 * t + .95), .045, .045, rail, (0, 1, 0)) for t in [k / 7 for k in range(8)]]; b.box(x - .07, s0 - .02, 0, x + .07, s0 + .12, 1.12, rail)
        e = x0 + .5 if s < 0 else x1 - .5
        if abs(e - x) > .3: posts(b, (min(e, x), y + .1), (max(e, x), y + .1), rail, .9, .16, z1)
def xmas(x0, y, x1, z, kind="mix", seed=0):
    """a string of coloured bulbs, sagging, with a few dead ones"""
    rr = srnd("xmas", seed); cols = dict(mix=("#ff2a12", "#18d04a", "#2a6bff", "#ffb21c"), warm=("#ffc46a",), blue=("#3a7bff",), red=("#ff2a12", "#fff0d0"))[kind]; b = Batch("bulbs"); n = max(4, int((x1 - x0) / .24)); wire = plain("wire", "#0a120c", .8); pt = lambda i: (x0 + (x1 - x0) * i / n, y, z - .13 * abs(math.sin(i * math.pi / 6)))
    for i in range(n + 1):
        if i < n: b.rod(pt(i), pt(i + 1), .010, wire, 4)
        if rr.random() > .08: p = pt(i); m = glow("bulb" + cols[i % len(cols)], cols[i % len(cols)], 9); m.cycles.emission_sampling = "NONE"; b.box(p[0] - .035, p[1] - .035, p[2] - .10, p[0] + .035, p[1] + .035, p[2] - .02, m)
    b.done(); c = [srgb(k) for k in cols]; col = tuple(sum(k[i] for k in c) / len(c) for i in range(3)); mx = max(col); area(((x0 + x1) / 2, y - .3, z), ((x0 + x1) / 2, y - 1.6, 0), x1 - x0, 14, tuple(k / mx for k in col) + (1,), .2)
def cottage(b, x0, x1, y0, y1, h=4.6, rise=2.7, seed=0, wall="#5f6f68", trim="#c9c5b8", roof="#2a2524", snow=.6, lit=.6, boarded=0, front="s", tarp=False, porch=True, lights=None):
    """a worker's cottage: gable to the street, clapboard, shingles"""
    rr = srnd("cottage", seed); m = mat("clap%d" % seed, lambda n: n.bsdf(Base_Color=n.mix(n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", n.pos_z(), .16)), .14), n.mix(n.noise(2, 6, .7), wall, n.mix(.4, wall, "#2a2420")), "#0f0f10"), Roughness=.75)); wh = mat("sash" + trim, lambda n: snowed(n, trim, .6, .75)); cx = (x0 + x1) / 2; o = .35; R_ = roofing("shingle%d" % seed, roof, snow, .45, "shingle", ofs=seed)
    b.box(x0, y0, 0, x1, y1, h, m)
    for y in ((y0, y1) if front == "s" else (y1, y0)): b._add(m, [(x0, y, h), (x1, y, h), (cx, y, h + rise)], [(0, 1, 2)])
    ze = h - o * rise / (cx - x0)
    for s in (-1, 1): xe = cx + s * (cx - x0 + o); b._add(R_, [(xe, y0 - .35, ze + .05), (xe, y1 + .2, ze + .05), (cx, y1 + .2, h + rise + .08), (cx, y0 - .35, h + rise + .08)], [(0, 1, 2, 3)]); b.beam((xe, y0 - .33, ze - .05), (cx, y0 - .33, h + rise - .02), .06, .24, wh, (0, 0, 1))
    b.beam((cx, y0 - .35, h + rise + .10), (cx, y1 + .2, h + rise + .10), .22, .05, plain("ridgecap", "#141212", .7)); chimney(b, cx + rr.choice((-1, 1)) * 1.1, y0 + rr.uniform(3.5, 6), h + rise * .6, 1.5, bricks("chim", "#5b2e20", "#3f2118"), .65, .55)
    if tarp: t = mat("tarp", lambda n: snowed(n, n.mix(n.noise(2, 6), "#1f4f9a", "#153a72"), .35, 1.12, n.bump(n.noise(3, 6, .6, n.stretch(1, 3, 1)), .8, .05))); b._add(t, [(cx + .2, y0 + 1.2, h + rise + .02), (x1 + .2, y0 + 1.6, ze + .28), (x1 + .1, y0 + 6.2, ze + .32), (cx + .1, y0 + 5.7, h + rise + .06)], [(0, 1, 2, 3)]); [b.beam((cx + .4 + k * .9, y0 + 1.3, h + rise - .2 - k * .9 * rise / (cx - x0) + .2), (cx + .4 + k * .9, y0 + 6, h + rise - k * .9 * rise / (cx - x0) + .2), .10, .06, oldwood()) for k in (0, 1.4, 3)]
    pane = lambda: board() if rr.random() < boarded else glasses(rr, lit)
    if front == "s":
        w = x1 - x0; window(b, cx, h + .5, .9, 1.2, y0, pane(), wh, wh, False); window(b, x0 + w * .28, 1.5, 1.9, 1.6, y0, pane(), wh, wh, False); b.box(x1 - w * .33, y0 - .06, .7, x1 - w * .33 + 1.0, y0, 2.85, plain("doorc%d" % seed, rr.choice(("#5a1b16", "#23402f", "#d0c9b4")), .5))
        if porch:
            y = y0 - 2.1; b.box(x0, y, .5, x1, y0, .7, oldwood()); z = 3.0; b._add(roofing("porchs%d" % seed, roof, min(1, snow + .1), .7, "shingle", ofs=seed + 4), [(x0 - .2, y - .25, z), (x1 + .2, y - .25, z), (x1 + .2, y0, z + .75), (x0 - .2, y0, z + .75)], [(0, 1, 2, 3)]); b.box(x0 - .2, y - .27, z - .2, x1 + .2, y - .2, z, wh)
            [b.box(x - .07, y - .07, .5, x + .07, y + .07, z, wh) for x in (x0 + .1, x0 + w * .52, x1 - w * .38, x1 - .1)]; posts(b, (x0 + .1, y), (x0 + w * .52, y), wh, .85, .18, .7); [b.box(x1 - w * .36, y - (3 - i) * .3, 0, x1 - .3, y, .7 * (i + 1) / 3 - .02, oldwood()) for i in range(3)]
            if lights: xmas(x0 - .1, y - .32, x1 + .1, z - .05, lights, seed)
def flatroof(b, x0, x1, y0, y1, h, seed=0, wall=("#4b3226", "#2f211b"), cap="#8d8778", snow=.5, roof="#1c1c1f", kind="tar", par=.7, items=8, sides="nsew", scale=.38):
    """any flat-roofed block whose front is out of sight: walls, parapet, roof and its clutter"""
    m = bricks("blk_%s%s" % wall, *wall); st = stone("trim" + cap, cap); b.box(x0, y0, 0, x1, y1, h, m); parapet(b, x0, y0, x1, y1, h, par, m, st, .30, sides); b.quad([(x0, y0, h + .05), (x1, y0, h + .05), (x1, y1, h + .05), (x0, y1, h + .05)], roofing("roofb%d" % seed, *((roof, snow, scale, kind) if kind != "tar" else (roofpick(seed)[0], snow, scale, roofpick(seed)[1])), ofs=seed + 20)); lee(b, x0 + .3, y0 + .3, x1 - .3, y1 - .3, h + .05, seed)
    if items:
        at = (x0 + (x1 - x0) * (.28 if seed % 2 else .68), y0 + (y1 - y0) * .55) if items > 6 else None; clutter(b, x0 + .5, y0 + .5, x1 - .5, y1 - .5, h + .05, seed + 3, items, at)
        if at: bulkhead(b, *at, h + .05, seed)
    return m
def shopfront(b, x0, x1, y, h, seed, text, wall=("#5b2e20", "#3f2118"), awn=("#1d3a2c", None), mode="lit", depth=9, size=.62, col="#e8dcc0", door="r", snow=.55, par=.55, glasscol="#ffd9a0", board_sign=None, power=1.0):
    """a one-storey shop facing south. mode: lit (somebody left the lights on), open, dark, gate (steel shutter down), board"""
    m = bricks("shop%d" % seed, *wall); st = stone("trim#8d8778", "#8d8778"); fr = plain("shopframe%d" % (seed % 3), ("#2a2c2e", "#5b5f62", "#38281c")[seed % 3], .45); b.box(x0, y + .06, 0, x1, y + depth, h, m); par_ = parapet(b, x0, y + .06, x1, y + depth, h, par, m, st, .28, "nsew"); b.quad([(x0, y, h + .05), (x1, y, h + .05), (x1, y + depth, h + .05), (x0, y + depth, h + .05)], roofing("roofs%d" % seed, "#1a1a1d", snow, .5, "tar", ofs=seed + 50))
    b.box(x0, y, 0, x1, y + .1, .55, st); [b.box(x - .18, y - .04, 0, x + .18, y + .1, h, m) for x in (x0 + .18, x1 - .18)]; a0, a1 = x0 + .4, x1 - .4; dw = 1.0; dx = a1 - dw if door == "r" else a0; g0, g1 = (a0, a1 - dw - .15) if door == "r" else (a0 + dw + .15, a1); top = h - 1.0
    face = dict(lit=curtain("shopglass%d" % seed, glasscol, 1.05 * power, .5), open=curtain("shopopen%d" % seed, glasscol, 1.45 * power, .35), dark=window_glass("pane", "#10141c"), board=board()).get(mode)
    if mode == "gate": gm = mat("shutter", lambda n: snowed(n, n.mix(n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", n.pos_z(), .10)), .3), n.mix(n.ramp(n.noise(.9, 5, .6), [(.45, 0.0), (.6, .8)]), "#6b7074", "#4a2f20"), "#17181a"), .5, .9)); b.box(a0, y - .01, .1, a1, y + .02, top, gm)
    else:
        b.box(g0, y - .01, .6, g1, y + .02, top, face); b.box(dx, y - .01, .08, dx + dw, y + .02, top - .2, face); n = max(1, round((g1 - g0) / 1.7)); [b.box(g0 + (g1 - g0) * i / n - .04, y - .05, .55, g0 + (g1 - g0) * i / n + .04, y + .03, top + .05, fr) for i in range(n + 1)]; [b.box(p - .05, y - .05, .05, p + .05, y + .03, top, fr) for p in (dx, dx + dw)]
        b.box(a0, y - .05, top, a1, y + .03, top + .10, fr)
    if awn: t = awning(b, x0 + .2, x1 - .2, y, h + .02, *awn, 1.15, .72); lm = plain("awntext" + col, col, .7); s = size; o = sign(text, (x0 + x1) / 2, y - .98, h - .59, s, lm, t, wide=1.12)
    elif text:
        bd = plain("signboard%d" % seed, board_sign or "#16181c", .5); b.beam(((x0 + .3), y - .22, h + .20), (x1 - .3, y - .22, h + .20), .10, 1.0, bd, (0, .75, 1)); lm = glow("signtext%d" % seed, col, 2.4 * power) if mode in ("lit", "open") else plain("signdead" + col, col, .6); sign(text, (x0 + x1) / 2, y - .50, h - .10, size, lm, 53, wide=1.12)
    if mode in ("lit", "open"): area(((g0 + g1) / 2, y - .25, 1.7), ((g0 + g1) / 2, y - 3.2, 0), g1 - g0, (150 if mode == "open" else 55) * power, srgb(glasscol), 1.6)
    return a0, a1
def dumpster(b, x, y, rot=0, col="#1e3b2c", z=.15, open_=False):
    m = painted_steel("dump" + col, col, .6, False, .5); lid = mat("dumplid", lambda n: snowed(n, "#111214", .5, .72)); w, d = (1.9, 1.15) if not rot else (1.15, 1.9); b.box(x - w / 2, y - d / 2, z + .1, x + w / 2, y + d / 2, z + 1.15, m); b.box(x - w / 2 - .05, y - d / 2 - .05, z + 1.12, x + w / 2 + .05, y + d / 2 + .05, z + 1.2, m)
    for s in (-1, 1):
        if open_ and s > 0: b.box(x + .02, y - d / 2 + .05, z + 1.0, x + w / 2 - .06, y + d / 2 - .06, z + 1.21, plain("trash", "#0a0a0b", .9)); [b.box(x + .15 + i * .22, y - .3 + (i % 3) * .2, z + 1.15, x + .40 + i * .2, y + (i % 3) * .2, z + 1.40, plain("bag%d" % (i % 2), ("#0c0c0e", "#5b574e")[i % 2], .3), .05) for i in range(3)]
        else: b.box(x + (0.02 if s > 0 else -w / 2), y - d / 2, z + 1.2, x + (w / 2 if s > 0 else -.02), y + d / 2, z + 1.26, lid)
def bin_(b, x, y, z=.15, col="#22303c", wheel=True):
    m = plain("bin" + col, col, .55); lid = mat("binlid" + col, lambda n: snowed(n, col, .5, .8)); b.box(x - .27, y - .30, z, x + .27, y + .30, z + .98, m); b.box(x - .30, y - .36, z + .98, x + .30, y + .33, z + 1.05, lid)
def hydrant(b, x, y, z=.15):
    m = mat("hydrant", lambda n: snowed(n, n.mix(n.noise(6), "#a3261a", "#6d1710"), .45, .85)); b.rod((x, y, z), (x, y, z + .62), .12, m, 16); b.rod((x, y, z + .6), (x, y, z + .74), .15, m, 16); b.rod((x, y, z + .74), (x, y, z + .84), .07, m, 10); b.rod((x - .24, y, z + .45), (x + .24, y, z + .45), .07, m, 10); b.rod((x, y - .22, z + .42), (x, y, z + .42), .085, m, 10); b.rod((x, y, z), (x, y, z + .05), .18, m, 16)
def tyres(b, x, y, z, n=4):
    t = mat("oldtyre", lambda n: snowed(n, "#0c0c0d", .9, .85))
    for i in range(n):
        o = Vector((x + .03 * (i % 2), y, z + .1 + i * .2)); k = 22; bm = [(o + Vector((math.cos(math.tau * j / k) * r, math.sin(math.tau * j / k) * r, dz))) for r, dz in ((.18, 0), (.33, -.09), (.33, .09), (.18, .09)) for j in range(k)]; b._add(t, [tuple(p) for p in bm], [(c * k + j, c * k + (j + 1) % k, (c + 1) * k + (j + 1) % k, (c + 1) * k + j) for c in range(3) for j in range(k)])
def jersey(b, x0, y0, x1, y1, m=None):
    """concrete barrier from one end to the other"""
    m = m or stone("jersey", "#8b8881"); a, c = Vector((x0, y0, 0)), Vector((x1, y1, 0)); L_ = (c - a).length; n = max(1, round(L_ / 2.4)); d = (c - a) / L_; r = Vector((d.y, -d.x, 0))
    for i in range(n):
        p, q = a + d * (L_ * i / n + .04), a + d * (L_ * (i + 1) / n - .04); sec = [(-.32, 0), (.32, 0), (.30, .12), (.13, .34), (.09, .86), (-.09, .86), (-.13, .34), (-.30, .12)]; v = [tuple(e + r * u + Vector((0, 0, z))) for e in (p, q) for u, z in sec]; k = len(sec); b._add(m, v, [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(j, k + j, k + (j + 1) % k, (j + 1) % k) for j in range(k)])
def sawhorse(b, x, y, rot=0, w=2.2, lamp=True, z=0):
    """striped works barricade with an amber lamp"""
    o, wh = plain("barorange", "#d8500e", .5), plain("barwhite", "#d5d5d0", .5); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); p = lambda u, v, h: (x + c * u - s * v, y + s * u + c * v, z + h)
    for h in (.55, .95):
        n = 8
        for i in range(n): u0, u1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n; b.beam(p(u0, 0, h), p(u1, 0, h), .05, .24, o if i % 2 else wh, (0, -.5, 1))
    for u in (-w / 2 + .15, w / 2 - .15): [b.beam(p(u, v, 0), p(u, 0, 1.05), .05, .05, wh) for v in (-.35, .35)]
    if lamp: q = p(w / 2 - .2, 0, 1.12); b.rod(q, (q[0], q[1], q[2] + .22), .10, glow("amber_on", "#ff8a12", 9), 14); point((q[0], q[1], q[2] + .35), 16, srgb("#ff8a12"), .1)
def pole(b, x, y, h=9.5, z=.15, arms=1):
    """timber utility pole with crossarms, insulators and a can transformer"""
    w = mat("timber", lambda n: n.bsdf(Base_Color=n.mix(n.noise(1, 6, .7, n.stretch(8, 8, .6)), "#4a3a2c", "#231b15"), Roughness=.9)); b.rod((x, y, z), (x, y, h), .15, w, 14); tips = []
    for i in range(arms): zz = h - .4 - i * .8; b.beam((x - 1.2, y - .17, zz), (x + 1.2, y - .17, zz), .10, .13, w); [(b.rod((x + u, y - .17, zz + .06), (x + u, y - .17, zz + .22), .04, plain("glassy", "#6a8f86", .2), 8), tips.append((x + u, y - .17, zz + .22))) for u in (-1.1, -.55, .55, 1.1)]
    b.rod((x + .38, y, h - 2.6), (x + .38, y, h - 1.7), .24, galv(), 18); return tips
def fire_escape(b, x0, x1, y, floors, m=None):
    """iron balconies and slanted ladders on a south wall; floors = heights of the landings"""
    m = m or painted_steel("escape", "#23262a", .5); d = 1.0
    for i, z in enumerate(floors):
        k = y - d
        while k < y: b.box(x0, k, z, x1, k + .035, z + .04, m); k += .10
        b.box(x0, y - d, z - .06, x1, y - d + .05, z + .02, m); posts(b, (x0, y - d), (x1, y - d), m, .95, .14, z, .04, .010); [posts(b, (x, y - d), (x, y), m, .95, .14, z, .04, .010) for x in (x0, x1)]
        if i: a, c = Vector((x0 + .5, y - .5, floors[i - 1])), Vector((x1 - .6, y - .5, z)); [b.beam(a + Vector((0, s * .28, 0)), c + Vector((0, s * .28, 0)), .04, .14, m) for s in (-1, 1)]; [b.beam(a.lerp(c, t / 10) + Vector((0, -.28, 0)), a.lerp(c, t / 10) + Vector((0, .28, 0)), .18, .03, m) for t in range(1, 10)]

def weeds(b, x0, y0, x1, y1, n, seed=0, z=.15, tall=.6):
    """dead stalks standing out of the snow in tufts"""
    rr = srnd("weeds", seed, x0); m = [plain("straw%d" % i, c, .9) for i, c in enumerate(("#8a7648", "#6d5a36", "#4d4028"))]
    for _ in range(n):
        x, y = rr.uniform(x0, x1), rr.uniform(y0, y1); c = rr.choice(m)
        for _ in range(rr.randint(5, 14)): a = rr.uniform(0, math.tau); h = tall * rr.uniform(.4, 1.1); d = h * rr.uniform(.15, .7); u, v = x + rr.uniform(-.14, .14), y + rr.uniform(-.14, .14); b.beam((u, v, z), (u + d * math.cos(a), v + d * math.sin(a), z + h), .012, .018, c)
def litter(b, x0, y0, x1, y1, n, seed=0, z=.17):
    """cups, cans, paper and bags, mostly caught along fences"""
    rr = srnd("litter", seed, x0); cs = ["#c9c6bb", "#c9c6bb", "#a92d1f", "#2f5f94", "#d8b23a", "#7d6a50", "#e2e0d8", "#17181a"]
    for i in range(n):
        x, y = rr.uniform(x0, x1), rr.uniform(y0, y1); c = rr.choice(cs); m = plain("litter" + c, c, .6); a = rr.uniform(0, math.pi); s = rr.uniform(.07, .20); d = Vector((math.cos(a), math.sin(a), rr.uniform(-.15, .3))) * s; e = Vector((-math.sin(a), math.cos(a), rr.uniform(-.1, .4))) * s * rr.uniform(.5, 1); p = Vector((x, y, z + .04))
        if rr.random() < .3: b.rod(p, p + d * .9, .035, m, 8)
        else: b.quad([p - d - e, p + d - e * .7, p + d * .8 + e, p - d * .9 + e * .8], m)
# ------------------------------------------------------------------ trees
def tree(x, y, h=8.5, seed=0, spread=1.0, lean=(0, 0), trunk=.22, over=False, z=.12, style="elm", white_=False):
    """a bare winter tree, grown branch by branch; snow lies along the tops of the limbs"""
    rr = srnd("tree", seed); V = []; F = []
    def seg(p, q, r0, r1, n):
        d = (q - p).normalized(); a = d.orthogonal().normalized(); c = d.cross(a); k = len(V); V.extend([tuple(e + (a * math.cos(math.tau * i / n) + c * math.sin(math.tau * i / n)) * r) for e, r in ((p, r0), (q, r1)) for i in range(n)]); F.extend([(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)])
    def grow(p, d, L_, r, lvl):
        n = 4 if lvl < 3 else 3; q = p
        for i in range(n):
            d = (d + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-.5, .8))) * (.16 + .06 * lvl)).normalized(); e = q + d * (L_ / n); r1 = r * (1 - .16 * (i + 1) / n * (1 + .3 * lvl)); seg(q, e, r * (1 - .16 * i / n * (1 + .3 * lvl)), r1, 7 if lvl < 2 else 4 if lvl < 4 else 3); q = e
            if lvl < 5 and i >= (1 if lvl else 2):
                for _ in range(rr.choice((1, 1, 2)) if lvl < 4 else rr.choice((0, 1))): a = rr.uniform(0, math.tau); t = d.orthogonal().normalized(); u = d.cross(t); s = t * math.cos(a) + u * math.sin(a); grow(q, (d * rr.uniform(.5, .9) + s * rr.uniform(.6, 1.05) * spread + Vector((0, 0, .12))).normalized(), L_ * rr.uniform(.52, .74), r1 * rr.uniform(.45, .62), lvl + 1)
        if lvl < 5: grow(q, d, L_ * .62, r1 * .8, lvl + 1)
    p = Vector((x, y, z)); d = Vector((lean[0], lean[1], 1)).normalized(); seg(p, p + d * .25, trunk * 1.5, trunk * 1.05, 10); base = p + d * .25; L_ = h * (.30 if style == "elm" else .20); q = base + d * L_ * .55; seg(base, q, trunk * 1.05, trunk * .92, 10); k = rr.choice((3, 4)) if style == "elm" else 5
    for i in range(k): a = math.tau * (i + rr.uniform(-.25, .25)) / k; grow(q, Vector((math.cos(a) * .62 * spread, math.sin(a) * .62 * spread, 1 if style == "elm" else .6)).normalized(), h * .30, trunk * rr.uniform(.52, .72), 1)
    m = mat("bark", lambda n: snowed(n, n.mix(n.noise(9, 6, .7), "#3f352c", "#1d1814"), .9, .82, None, 0, .25, 3)); me = bpy.data.meshes.new("tree"); me.from_pydata(V, [], F); me.shade_smooth(); o = link("tree", me, m)
    if white_: b = Batch("limewash"); b.rod((x, y, z), (x, y, z + 1.1), trunk * 1.12, plain("lime", "#b9b6aa", .8), 14); b.done()
    if over: o["over"] = 1
    return o

# ------------------------------------------------------------------ street lamps
def street_lamp(x, y, ax, ay, power=420, k=2700, h=7.6, reach=2.3, lit=True):
    """a curved steel davit lamp; (ax, ay) = which way its arm goes. The foot belongs to the ground, the rest hangs over the street"""
    st = painted_steel("davit", "#5d666b", .2, False, .4); f = Batch("lampfoot"); f.rod((x, y, .15), (x, y, .75), .16, st, 16); f.rod((x, y, .15), (x, y, .22), .26, st, 16); f.done(); b = Batch("lamp"); b.rod((x, y, .7), (x, y, h - 1.4), .085, st, 12); pts = [(x + ax * reach * (1 - math.cos(a)), y + ay * reach * (1 - math.cos(a)), h - 1.4 + 1.4 * math.sin(a)) for a in [math.pi / 2 * i / 12 for i in range(13)]]
    for p, q in zip(pts, pts[1:]): b.rod(p, q, .055, st, 10)
    e = pts[-1]; hx, hy = ax * .42, ay * .42; b.beam((e[0] - hx * .2, e[1] - hy * .2, h), (e[0] + hx * 1.9, e[1] + hy * 1.9, h - .02), .30, .15, st); b.beam((e[0] + hx * .2, e[1] + hy * .2, h - .10), (e[0] + hx * 1.7, e[1] + hy * 1.7, h - .10), .24, .06, glow("lamphead", "#ffd08a", 7))
    for o in b.done(.01): o["over"] = 1
    if lit:
        cx, cy = e[0] + hx, e[1] + hy; col = [a * .62 + c * .38 for a, c in zip(kelvin(k), (1, 1, 1))]; m = area((cx, cy, h - .2), (cx + ax * .4, cy + ay * .4, 0), .5, power, col, None, math.radians(156)); m.visible_glossy = False; area((cx, cy, h - .25), (cx, cy, 0), 2.2, power * .007, col, None, math.radians(120))
    return x, y
