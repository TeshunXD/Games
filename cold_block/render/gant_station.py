"""Gant Yard station from above, for the playable intro. Run: python render/gant_station.py [layer ...] [preview]
layers: deck (platform, train, tracks), canopy, lit (what changes when the train wakes up), flicker (the failing lamp), street"""
from topdown import *
import station as St
from PIL import ImageDraw, ImageFilter
X0, X1, Y0, Y1 = St.DECK; PW = St.EDGE

# ------------------------------------------------------------------ where the snow lies, painted from who walked where
def snow_mask():
    k = 50; w, h = int((X1 - X0) * k), int((Y1 - Y0) * k); yy, xx = np.mgrid[0:h, 0:w]; x = X0 + xx / k; y = Y1 - yy / k; rng = random.Random(12)
    small = np.array([[fbm(i * .16, j * .16, 3) for i in range(w // 8 + 2)] for j in range(h // 8 + 2)]); n = np.asarray(Image.fromarray(small.astype(np.float32)).resize((w, h), Image.BICUBIC))
    fine = np.array([[fbm(i * .5, j * .5, 9) for i in range(w // 4 + 2)] for j in range(h // 4 + 2)]); f = np.asarray(Image.fromarray(fine.astype(np.float32)).resize((w, h), Image.BICUBIC))
    s = .80 + .34 * n + .10 * f
    lane = 2.55 + .22 * np.sin(x * .55) + .10 * np.sin(x * 1.7); s -= .62 * np.exp(-((y - lane) / .55) ** 2)                                # the way everybody walks
    s -= .50 * np.exp(-((y - 3.5) / .30) ** 2)                                                                                            # salted along the edge
    s += .55 * np.exp(-((y - .05) / .28) ** 2)                                                                                            # banked against the railing
    cx0, cx1, cy0, cy1 = St.CANOPY; inside = np.minimum(np.minimum(x - cx0, cx1 - x), cy1 - y - .15); s -= 1.15 * np.clip(inside / .75 + .15 * f, 0, 1)      # the roof keeps it off
    for (px, py, r) in ((33.8, 2.7, 1.5), (30.9, 2.3, 1.1), (5.6, 1.4, 1.1), (21.6, 3.0, .7), (15.0, 3.1, .7)): s -= .55 * np.exp(-(((x - px) ** 2 + (y - py) ** 2) / r ** 2))      # stood about
    im = Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    def walk(pts, seed, deep=.16):
        r = random.Random(seed); side = 1; acc = 0
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L_ = math.hypot(bx - ax, by - ay); a = math.atan2(by - ay, bx - ax); q = acc
            while q < L_:
                a2 = a + side * .12 + r.uniform(-.1, .1); cx = ax + math.cos(a) * q - math.sin(a) * side * .11 + r.uniform(-.03, .03); cy = ay + math.sin(a) * q + math.cos(a) * side * .11 + r.uniform(-.03, .03)
                for u, ln, wd in ((.055, .115, .052), (-.095, .06, .042)):                                            # ball of the foot and heel
                    px, py = cx + math.cos(a2) * u, cy + math.sin(a2) * u; pts4 = [(px + math.cos(a2 + t) * 0 + math.cos(a2) * math.cos(t) * ln - math.sin(a2) * math.sin(t) * wd, py + math.sin(a2) * math.cos(t) * ln + math.cos(a2) * math.sin(t) * wd) for t in [math.tau * i / 12 for i in range(12)]]
                    p = [((X - X0) * k, (Y1 - Y) * k) for X, Y in pts4]; v = im.getpixel((min(w - 1, max(0, int(p[0][0]))), min(h - 1, max(0, int(p[0][1])))))
                    d.polygon(p, fill=int(max(0, v * (1 - deep * 3.6))))
                side = -side; q += r.uniform(.62, .76)
            acc = q - L_
    walk([(4.9, 1.2), (6.2, 2.0), (12, 2.3), (20, 2.7), (27.5, 2.2), (30.2, 2.5), (33.2, 2.6)], 1); walk([(4.9, 1.1), (7, 1.9), (15, 2.6), (24, 2.2), (31, 2.3), (34.4, 2.9)], 2); walk([(33, 2.4), (32.2, 1.4), (32.3, .8)], 3)
    walk([(34.6, 2.6), (37.4, 1.7), (39.0, 1.3), (39.3, 2.2), (36.8, 2.9), (35.2, 2.8)], 4); walk([(27.6, 1.0), (28.2, 1.9), (29.6, 2.3)], 5); walk([(8.0, 2.6), (8.9, 3.1)], 6); walk([(24.8, 1.5), (25.0, 2.3), (23, 2.5)], 7)
    im = im.filter(ImageFilter.GaussianBlur(.8)); os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, "snowmask.png"); im.save(p); return p

def m_planks(mask):
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); idx = n.math("FLOOR", n.math("DIVIDE", q.outputs["X"], .185)); w = n("ShaderNodeTexWhiteNoise", {"noise_dimensions": "1D"}); n.put(w.inputs["W"], idx); tone = w.outputs[0]
        v = n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", q.outputs["X"], 26), Y=n.math("ADD", n.math("MULTIPLY", q.outputs["Y"], 1.6), n.math("MULTIPLY", tone, 40)), Z=0); grain = n.noise(1, 7, .65, v)
        base = n.mix(tone, "#3b3632", "#625a50"); c = n.mix(n.ramp(grain, [(.35, 0.0), (.68, .8)]), base, "#1d1814"); c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(1.4, 7, .7, n.pos()), [(.42, 0.0), (.7, 1.0)]), .55), c, "#15120f")
        edge = n.math("MULTIPLY", n.math("MULTIPLY", n.math("GREATER_THAN", q.outputs["Y"], 3.30), n.math("LESS_THAN", q.outputs["Y"], 3.56)), n.ramp(n.noise(5, 8, .75, n.pos()), [(.46, 1.0), (.58, .12)])); c = n.mix(n.math("MULTIPLY", edge, .85), c, "#9a7a2c")                      # worn yellow line
        s = image_tex(n, mask, X0, Y0, X1 - X0, Y1 - Y0).outputs[0]; ragged = n.math("ADD", s, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(15, 9, .74, n.pos()), .5), .62)); cov = n.ramp(ragged, [(.36, 0.0), (.50, 1.0)]); slush = n.ramp(ragged, [(.34, .0), (.44, 1.0), (.62, 0.0)])
        sn = n.mix(n.math("MULTIPLY", slush, .75), "#dbe2ea", "#6d6c6c"); c = n.mix(cov, c, sn); wet = n.ramp(n.noise(1.9, 6, .55, n.pos()), [(.40, .16), (.62, .6)])
        rough = n.mix(cov, wet, .75); h = n.math("ADD", n.math("MULTIPLY", s, 5.0), n.math("ADD", n.math("MULTIPLY", grain, .35), n.math("MULTIPLY", n.math("MULTIPLY", n.noise(22, 7, .7, n.pos()), cov), 1.5)))
        return n.bsdf(Base_Color=c, Roughness=rough, Specular_IOR_Level=.45, Normal=n.bump(h, .75, .03))
    return mat("planks", f)
def m_blanket(mask):
    """the deep snow, lying across the gaps between the boards; fades out where the boards show"""
    def f(n):
        s = image_tex(n, mask, X0, Y0, X1 - X0, Y1 - Y0).outputs[0]; lump = n.noise(15, 9, .74, n.pos()); ragged = n.math("ADD", s, n.math("MULTIPLY", n.math("SUBTRACT", lump, .5), .62)); k = n.ramp(ragged, [(.50, 0.0), (.55, 1.0)])
        c = n.mix(n.ramp(ragged, [(.50, 1.0), (.74, 0.0)]), "#d9e0e9", "#8b8b8d"); h = n.math("ADD", n.math("MULTIPLY", s, 9.0), n.math("MULTIPLY", lump, 2.2)); b = n.bsdf(Base_Color=c, Roughness=.78, Normal=n.bump(h, .9, .035))
        return n("ShaderNodeMixShader", Fac=k, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=b.outputs[0])
    return mat("blanket", f)

def edge_rail(b, x0, x1, y, m):
    """white pipe railing: posts, three rails"""
    x = x0
    while x < x1 + .01: b.rod((x, y, 0), (x, y, 1.12), .028, m, 10); b.box(x - .07, y - .07, 0, x + .07, y + .07, .02, m); x += (x1 - x0) / max(1, round((x1 - x0) / 1.9))
    for z in (.42, .78, 1.12): b.rod((x0, y, z), (x1, y, z), .024, m, 10)

def rivets(b, x0, x1, y, z, m, step=.17):
    x = x0
    while x < x1: b.rod((x, y, z), (x, y, z + .016), .022, m, 7); x += step

def lamp_box(loc, m, on, col, power, strength=1.0, z=None):
    """boxy hanging lamp: painted housing, pale diffuser, and the light it gives"""
    x, y, h = loc; b = Batch("lamp"); b.box(x - .52, y - .19, h, x + .52, y + .19, h + .2, m); b.box(x - .46, y - .15, h - .02, x + .46, y + .15, h, on); out = b.done(.012)
    if power: a = area((x, y, h - .04), (x, y, 0), .9, power * strength, col, .28, math.radians(118)); a.visible_camera = False; out.append(a)
    return out

# ------------------------------------------------------------------ the train
def car(b, x0, x1, number, front=None, seed=0, wake=0, house=True):
    """one wooden-bodied car. front = +1 when its x1 end is a cab. wake: 0 as found, 1 with the call circuit live"""
    rr = random.Random(seed); y0, y1 = St.TRAIN_Y; cy = (y0 + y1) / 2; W = (y1 - y0) / 2; Z = 2.34
    orange = painted_steel("orange", "#d4691c", .30, False, .42); brown = painted_steel("brown", "#5a3322", .35, False, .45); black = plain("undergear", "#0c0c0d", .7); brass = plain("brass", "#8c7a4a", .4, .8)
    def canvas(n):
        c = n.mix(n.ramp(n.noise(1.1, 8, .65), [(.35, 0.0), (.70, .8)]), "#b9b4a6", "#5d594f"); q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); seam = n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", q.outputs["X"], 1.42)), .02); c = n.mix(n.math("MULTIPLY", seam, .7), c, "#2b2926")
        streak = n.noise(1, 6, .6, n.stretch(3.5, .5, 1)); c = n.mix(n.math("MULTIPLY", n.ramp(streak, [(.5, 0.0), (.72, 1.0)]), .5), c, "#3a342c"); d = n.math("ABSOLUTE", n.math("SUBTRACT", q.outputs["Y"], cy))
        keep = n.math("ADD", n.math("SUBTRACT", n.math("MULTIPLY", n.noise(.55, 7, .62), 2.1), n.math("MULTIPLY", d, .16)), n.math("MULTIPLY", n.noise(9, 5), .22)); s = n.ramp(keep, [(.93, 0.0), (1.02, 1.0)])
        return n.bsdf(Base_Color=n.mix(s, c, "#dfe5ec"), Roughness=n.mix(s, .5, .8), Normal=n.bump(n.math("ADD", n.math("MULTIPLY", s, 3.0), n.math("ADD", n.math("MULTIPLY", seam, 1.0), n.noise(30, 5))), .6, .02))
    roof = mat("roofcanvas", canvas); HW = W - .13; R0 = .75
    def rz(x, y):
        v = min(1, abs(y - cy) / HW); e = min(1, min(x - x0 - .10, x1 - .10 - x) / R0); e = max(0, e); return Z + .50 * math.sqrt(max(0, 1 - v ** 2.6)) * math.sqrt(max(0, 1 - (1 - e) ** 2.2)) + .02
    grid("roof", frange(x0 + .10, x1 - .10, 260), [cy - HW * math.cos(math.pi * i / 36) for i in range(37)], rz, roof)
    b.box(x0 + .02, y0, .05, x1 - .02, y1, .98, brown); b.box(x0 + .02, y0, Z - .34, x1 - .02, y1, Z, orange); b.box(x0, y0 - .02, Z - .02, x1, y1 + .02, Z + .03, orange); [b.rod((x0 + .2 + i * .24, y, Z + .03), (x0 + .2 + i * .24, y, Z + .042), .016, orange, 7) for i in range(int((x1 - x0 - .3) / .24)) for y in (y0 + .035, y1 - .035)]                                                         # lower panels, letterboard, eave
    b.box(x0 + .3, y0 - .025, .95, x1 - .3, y1 + .025, 1.0, plain("sill", "#c9b995", .5)); b.box(x0 + .06, y0 + .06, 1.0, x1 - .06, y1 - .06, 1.04, black)
    n = 15; step = (x1 - x0 - 1.9) / n; warm = glow("house%d" % wake, "#ffcf8c", 2.6 if wake else .42) if house else black
    for i in range(n + 1): x = x0 + .95 + i * step; b.box(x - .06, y0, .98, x + .06, y1, Z - .3, orange)
    b.quad([(x0 + .3, y0 + .045, 1.0), (x1 - .3, y0 + .045, 1.0), (x1 - .3, y0 + .045, Z - .33), (x0 + .3, y0 + .045, Z - .33)], warm)
    for dx in (x0 + .42, x1 - 1.22): b.box(dx, y0 - .018, .06, dx + .80, y0 + .02, Z - .36, brown); b.box(dx + .12, y0 - .03, 1.0, dx + .68, y0, Z - .5, warm); b.box(dx - .05, y0 - .16, .0, dx + .85, y0, .05, plain("step", "#6b5a2a", .6)); b.rod((dx + .9, y0 - .05, .7), (dx + .9, y0 - .05, 1.7), .018, brass, 8)
    # on the roof: ventilators in two rows, a duckboard, hatches, the number painted for the yard crane
    for i in range(7):
        x = x0 + 1.25 + i * (x1 - x0 - 2.5) / 6
        for s in (-1, 1): z = rz(x, cy + s * .72); b.box(x - .26, cy + s * .72 - .15, z - .05, x + .26, cy + s * .72 + .15, z + .13, painted_steel("vent", "#8f8a7c", .5, False)); b.box(x - .20, cy + s * .72 - .16, z + .02, x + .20, cy + s * .72 + .16, z + .08, black)
    for s in (-.09, .09): b.box(x0 + 1.0, cy + s - .07, Z + .54, x1 - 1.0, cy + s + .07, Z + .57, plain("duck", "#57493a", .85))
    for i in range(int((x1 - x0 - 2) / 1.2)): x = x0 + 1.1 + i * 1.2; b.box(x, cy - .2, Z + .50, x + .06, cy + .2, Z + .54, black)
    o = lettering(number, .62, plain("roofpaint", "#2a2622", .8), "label", .0, .03); o.rotation_euler = (0, 0, 0); o.location = (x0 + 1.25 + (.5 if front is None else 5.5) * (x1 - x0 - 2.5) / 6, cy - .98, Z + .515)
    tube([(x0 + .5, cy + .42, Z + .52), (x0 + 4, cy + .40, Z + .53), (x0 + 9, cy + .43, Z + .53), (x1 - .5, cy + .41, Z + .52)], .018, black)
    # both ends: buffer sill, coupler; a cab gets its windows, curved apron, markers and headlight
    for e, s in ((x0, -1), (x1, 1)):
        b.box(e - .02 * s, y0 + .12, -.18, e + .20 * s, y1 - .12, .06, black); b.box(e + .05 * s, cy - .16, -.12, e + .42 * s, cy + .16, .10, painted_steel("coupler", "#3b3431", .6, False)); b.box(e, y0 + .05, .05, e + .06 * s, y1 - .05, .98, brown); b.box(e, y0 + .05, .98, e + .05 * s, y1 - .05, Z, orange)
        for yy in (cy - .42, cy + .42): b.rod((e + .08 * s, yy, .1), (e + .08 * s, yy, 1.9), .016, brass, 8)
    if front:
        for k in range(9): a = -1.05 + 2.1 * k / 8; a2 = a + 2.1 / 8; b.box(x1, cy + math.sin(a) * 1.25, .02, x1 + .20 + .40 * math.cos(a * 1.25), cy + math.sin(a2) * 1.25, .10, painted_steel("apron", "#25211f", .6, False))
        b.box(x1, cy - .46, .1, x1 + .16, cy + .46, Z + .02, orange); b.box(x1, y0 + .02, Z - .22, x1 + .12, y1 - .02, Z + .03, orange)
        for yy in (cy - .95, cy + .95): b.box(x1 + .04, yy - .24, 1.12, x1 + .07, yy + .24, 1.86, warm); b.box(x1 + .06, yy - .06, .55, x1 + .14, yy + .06, .92, black)
        b.rod((x1 - .16, cy, Z + .36), (x1 + .20, cy, Z + .36), .15, painted_steel("headlamp", "#777268", .4, False), 20); b.rod((x1 + .20, cy, Z + .36), (x1 + .215, cy, Z + .36), .125, glow("beam1", "#ffe9bd", 60) if wake else plain("lensoff", "#6d6f6a", .1), 20)

def train(b, wake=0):
    (a0, a1), (c0, c1) = St.CARS_X; car(b, a0, a1, "127", None, 3, wake); car(b, c0, c1, "113", 1, 5, wake); y = St.TRAIN_Y[0]; gap = (a1 + c0) / 2; cy = sum(St.TRAIN_Y) / 2
    dead = plain("calloff", "#33261a", .3); live = glow("callon", "#ffb13d", 26); housing = plain("callbox", "#1c1b1a", .5)
    for i, x in enumerate(St.CALL_LAMPS): b.box(x - .11, y - .10, 2.02, x + .11, y, 2.20, housing); b.box(x - .07, y - .13, 2.05, x + .07, y - .10, 2.17, live if wake or i >= 3 else dead); point((x, y - .22, 2.08), 1.4 if (wake or i >= 3) else 0, kelvin(2100), .04)
    rub = plain("jumper", "#141414", .5)                                                           # between the cars: two jumpers, a hose, safety chains
    hang((a1 - .02, cy - .62, 1.0), (c0 + .02, cy - .62, 1.0), .38, .034, rub); hang((a1 - .02, cy - .38, .9), (c0 + .02, cy - .40, .9), .44, .034, plain("jumper2", "#3a3f2a", .5)); hang((a1, cy + .5, .5), (c0, cy + .5, .5), .3, .03, rub)
    for yy in (cy - .95, cy + .95): hang((a1, yy, .95), (c0, yy, .95), .22, .014, plain("chain", "#7d7a72", .35, .9))
    b.box(a1 - .05, cy - .74, .9, a1 + .08, cy - .26, 1.12, painted_steel("socket", "#6b6a63", .4, False)); b.box(c0 - .08, cy - .74, .9, c0 + .05, cy - .26, 1.12, _mats_get("socket"))
    # the things he can look at, each a real object on the side of the train
    steel = painted_steel("boxsteel", "#7b7d78", .55, False, .4); x = 15.0; b.box(x - .34, y - .13, .52, x + .34, y, 1.02, steel); b.box(x - .30, y - .125, .54, x + .30, y - .115, 1.0, plain("boxhole", "#0a0a0a", .9))
    b.beam((x + .36, y - .14, .77), (x + .60, y - .46, .77), .50, .018, steel, (0, 0, 1)); [tube([(x + d, y - .12, .62), (x + d * 1.4, y - .27 - e, .50), (x + d * 1.8 + .04, y - .33 - e, .34), (x + d * 1.3, y - .30, .22 + e)], .011, plain("loose%d" % i, c, .45)) for i, (d, e, c) in enumerate(((-.16, .05, "#b3261c"), (-.02, .10, "#c9a227"), (.12, .03, "#2b5fa0")))]
    x = 30.6; b.box(x - .22, y - .08, .60, x + .22, y, 1.05, steel); b.rod((x + .12, y - .10, .82), (x + .12, y - .08, .82), .03, plain("knob", "#101010", .4), 10)
    x = 9.2; b.box(x - .20, y - .06, 1.72, x + .20, y, 1.98, housing); [b.box(x - .17, y - .066, 1.75 + .045 * i, x + .17, y - .06, 1.765 + .045 * i, plain("grille", "#8a836f", .4, .6)) for i in range(5)]
def _mats_get(k): return __import__("kit3d")._mats[k]

# ------------------------------------------------------------------ platform, tracks, girders, the wall across the way
def platform(b, mask):
    pl = m_planks(mask); r = random.Random(5); x = X0
    while x < 40.0:
        if not (St.STAIR[0] - .05 < x + .09 < St.STAIR[2]): b.box(x + .004, -.08, -.07 - r.uniform(0, .006), x + .181, PW + r.uniform(-.012, .012), r.uniform(-.004, .004), pl)
        else: b.box(x + .004, -.08, -.07, x + .181, St.STAIR[1], 0, pl); b.box(x + .004, St.STAIR[3], -.07, x + .181, PW, 0, pl)
        x += .185
    sx0, sy0, sx1, sy1 = St.STAIR; bl = m_blanket(mask)
    for x0, y0, x1, y1 in ((X0, -.08, sx0 - .05, PW), (sx0 - .05, -.08, sx1, sy0), (sx0 - .05, sy1, sx1, PW), (sx1, -.08, 40, PW)): b.quad([(x0, y0, .012), (x1, y0, .012), (x1, y1, .012), (x0, y1, .012)], bl)
    white = painted_steel("whitepipe", "#c9c8bf", .35, False, .45); black = plain("black", "#0b0b0c", .7); yellow = painted_steel("girder", "#a8791c", .55, True, .5)
    edge_rail(b, .1, 39.9, .02, white); edge_rail(b, X0 + .1, 1.25, 3.62, white)
    for y in np.arange(.4, PW, .8): b.rod((39.92, y, 0), (39.92, y, 1.12), .026, white, 10)
    for z in (.42, .78, 1.12): b.rod((39.92, .02, z), (39.92, PW - .1, z), .024, white, 10)
    b.box(40.0, -.08, -.30, 40.06, PW, .02, yellow)
    # stairs going down to the street, facing east
    sx0, sy0, sx1, sy1 = St.STAIR; st = mat("tread", lambda n: snowed(n, "#4d4a45", .7, .95, n.bump(n.noise(30, 4), .4, .01)))
    for i in range(12): x = sx1 - i * .285; b.box(x - .30, sy0, -.18 * (i + 1) - .05, x, sy1, -.18 * (i + 1), st); b.box(x - .30, sy0, -.18 * (i + 1) - .006, x - .26, sy1, -.18 * (i + 1) + .008, yellow)
    for y in (sy0 - .04, sy1 + .04): edge_rail(b, sx0 - .06, sx1 - .1, y, white); b.box(sx0, y - .03, -2.6, sx1, y + .03, -.02, black)
    edge = sx0 - .06; [b.rod((edge, sy0 - .04, z), (edge, sy1 + .04, z), .024, white, 10) for z in (.42, .78, 1.12)]
    # tracks: near one mostly under the train, far one open to the street
    wood = mat("tie", lambda n: snowed(n, n.mix(n.noise(4, 7, .7, n.stretch(7, 1, 1)), "#2a221c", "#51453a"), .8, .86, n.bump(n.noise(24, 5), .4, .01), 0, .10, 7)); rail = plain("railhead", "#9a9ca0", .2, 1); web = painted_steel("railweb", "#3a2a22", .8, False)
    for cy, off in ((sum(St.TRAIN_Y) / 2, 0), (7.80, .21)):
        x = X0 - .3 + off
        while x < X1: q = r.uniform(-.05, .05); b.box(x, cy - 1.12 + q, -.42, x + .22, cy + 1.12 + q, -.22, wood, .008); x += .56 + r.uniform(-.02, .02)
        for s in (-1, 1): y = cy + s * .74; b.box(X0, y - .065, -.22, X1, y + .065, -.20, web); b.box(X0, y - .012, -.20, X1, y + .012, -.09, web); b.box(X0, y - .034, -.09, X1, y + .034, -.05, rail)
        for s in (-1, 1): y = cy + s * 1.06; b.box(X0, y - .05, -.22, X1, y + .05, -.10, wood)                                  # guard timbers
    y3 = 7.80 + 1.32; b.box(X0, y3 - .04, -.24, X1, y3 + .04, -.04, web); b.box(X0, y3 - .10, .02, X1, y3 + .10, .06, plain("cover", "#6a5a3c", .8)) # third rail under its cover board
    for y in (3.76, 6.62): b.box(X0 if y > 4 else 0, y - .15, -.36, X1, y + .15, -.33, yellow); b.box(X0, y - .012, -1.3, X1, y + .012, -.33, yellow); rivets(b, X0, X1, y - .11, -.33, yellow); rivets(b, X0, X1, y + .11, -.33, yellow)
    for x in np.arange(2.2, X1, 5.2): b.box(x - .16, 3.7, -1.1, x + .16, 9.4, -1.07, yellow); b.box(x - .015, 3.7, -1.9, x + .015, 9.4, -1.1, yellow); rivets_y(b, x - .12, 3.8, 9.3, -1.07, yellow); rivets_y(b, x + .12, 3.8, 9.3, -1.07, yellow)
    for y in (-.15,): b.box(0, y - .14, -.36, 40, y + .14, -.33, yellow); rivets(b, 0, 40, y - .10, -.33, yellow)
    # signal cable run between the tracks, a rail anchor or two, a forgotten glove of a thing: a paper cup
    tube([(X0 + i * 1.5, 6.86 + .05 * math.sin(i * 1.7), -.24) for i in range(32)], .022, black); tube([(X0 + i * 1.5, 6.93 + .04 * math.sin(i * 2.3 + 1), -.24) for i in range(32)], .016, plain("greycable", "#5b5d5e", .6))
def rivets_y(b, x, y0, y1, z, m):
    y = y0
    while y < y1: b.rod((x, y, z), (x, y, z + .016), .022, m, 7); y += .19

def wall_opposite(b):
    """the back of a brick walk-up, close enough to touch from a train on the far track"""
    br = brick("yardbrick", "#6e3527", "#8c4a34", axis="y"); trim = stone("trim", "#8b8478"); pane = window_glass(); y = 9.22; rr = random.Random(3); lit = [glow("room%d" % i, c, p) for i, (c, p) in enumerate((("#ffb867", 1.6), ("#ffd9a0", 1.1), ("#9fc0ea", .7)))]
    for x0, x1, m in ((-1, 15.6, br), (17.2, 34.0, brick("yardbrick2", "#5b4a3c", "#77604c", axis="y")), (35.2, 40.2, br)):
        b.box(x0, y, -7, x1, y + 6, 9, m); x = x0 + 1.4
        while x < x1 - 1.2:
            for z in (.7, 3.8, 6.8): mm = rr.choice(lit) if rr.random() < .22 else pane; b.box(x - .5, y - .02, z, x + .5, y, z + 1.7, mm); b.box(x - .62, y - .14, z - .14, x + .62, y, z, trim); b.box(x - .55, y - .05, z + 1.7, x + .55, y, z + 1.92, trim); b.box(x - .5, y - .04, z + .82, x + .5, y, z + .88, trim)
            if mm in lit: area((x, y - .15, 7.4), (x, y - 2, -.2), 1, 5, kelvin(2800))
            x += rr.uniform(2.1, 2.7)
        b.box(x0, y - .2, 8.8, x1, y + 6, 9.2, trim)

def props(b):
    """what the night shift left out, each with a reason to be there"""
    r = random.Random(8); steel = painted_steel("trolleysteel", "#3c4043", .4, False); red = painted_steel("toolred", "#8f1f16", .4, False, .35); wood = plain("slats", "#6a5238", .8); dark = plain("bincase", "#17191a", .6); chrome = plain("chrome", "#b9bcbe", .22, 1)
    for i in range(5): b.box(16.9, .32 + i * .115, .44, 19.1, .41 + i * .115, .475, wood)                                       # bench
    for x in (17.1, 18.0, 18.9): b.box(x - .03, .30, 0, x + .03, .92, .44, dark); b.box(x - .02, .26, .44, x + .02, .32, .92, dark)
    for z in (.62, .78): b.box(16.9, .24, z, 19.1, .28, z + .10, wood)
    cx, cy = 20.7, .58                                                                                                          # slatted bin
    for i in range(20): a = math.tau * i / 20; b.box(cx + math.cos(a) * .29 - .025, cy + math.sin(a) * .29 - .025, 0, cx + math.cos(a) * .29 + .025, cy + math.sin(a) * .29 + .025, .84, dark)
    b.rod((cx, cy, .0), (cx, cy, .74), .25, plain("binbag", "#0d0d0e", .35), 18); [b.rod((cx + r.uniform(-.13, .13), cy + r.uniform(-.13, .13), .74), (cx + r.uniform(-.13, .13), cy + r.uniform(-.13, .13), .80), .045, plain("cup", "#cfc9bc", .7), 10) for _ in range(4)]
    b.box(25.75, .28, 0, 26.95, 1.02, .78, painted_steel("saltbox", "#c4c3ba", .35, False)); b.box(25.70, .24, .78, 27.0, 1.08, .84, painted_steel("saltlid", "#d2d1c8", .3, True)); o = lettering("SALT", .24, plain("stencil", "#3a3a38", .8)); o.rotation_euler = (0, 0, 0); o.location = (26.35, .56, .885)
    b.beam((25.55, .30, .06), (25.52, 1.60, .10), .035, .035, wood); b.box(25.36, 1.50, .02, 25.72, 1.84, .05, steel)               # snow shovel leaning flat
    # tool trolley: open tray, spanners laid in a row, a meter with its leads, a flask, the job sheet
    x0, y0, x1, y1 = 30.5, 1.05, 31.5, 1.65; b.box(x0, y0, .12, x1, y1, .72, red); b.box(x0 + .03, y0 + .03, .72, x1 - .03, y1 - .03, .735, steel)
    for q in ((x0, y0, x1, y0 + .03), (x0, y1 - .03, x1, y1), (x0, y0, x0 + .03, y1), (x1 - .03, y0, x1, y1)): b.box(q[0], q[1], .72, q[2], q[3], .80, red)
    for i in range(7): b.beam((x0 + .10 + i * .055, y0 + .08, .75), (x0 + .11 + i * .055, y0 + .26 + i * .025, .75), .018, .010, chrome); b.rod((x0 + .11 + i * .055, y0 + .28 + i * .025, .742), (x0 + .11 + i * .055, y0 + .28 + i * .025, .756), .020, chrome, 6)
    b.box(x0 + .56, y0 + .10, .735, x0 + .72, y0 + .34, .79, plain("meter", "#c79a16", .5)); b.box(x0 + .58, y0 + .22, .79, x0 + .70, y0 + .32, .795, plain("meterlcd", "#9fae96", .3)); tube([(x0 + .60, y0 + .12, .78), (x0 + .52, y0 + .44, .77), (x0 + .75, y0 + .50, .77), (x0 + .84, y0 + .42, .78)], .007, plain("leadred", "#a01d15", .5)); tube([(x0 + .68, y0 + .12, .78), (x0 + .78, y0 + .30, .77), (x0 + .88, y0 + .20, .78)], .007, dark)
    b.rod((x0 + .88, y0 + .48, .735), (x0 + .88, y0 + .48, .98), .045, plain("flask", "#2f4a3c", .3, .5), 16); b.rod((x0 + .88, y0 + .48, .98), (x0 + .88, y0 + .48, 1.03), .036, chrome, 16)
    b.box(x0 + .20, y0 + .40, .74, x0 + .42, y0 + .55, .75, plain("sheet", "#d8d2bf", .8)); [b.box(x0 + .22, y0 + .42 + i * .022, .7505, x0 + .22 + r.uniform(.08, .17), y0 + .427 + i * .022, .751, dark) for i in range(5)]
    for sx in (x0 + .08, x1 - .08): b.rod((sx, y0 - .02, .06), (sx, y0 + .02, .06), .06, dark, 12)
    # a work lamp on the platform with its lead run back to the socket on the canopy column; a coil of new cable with the tag on; a rag
    tube([(23.0, .45, .02), (24.5, .9, .02), (27.6, 1.75, .02), (29.6, 1.95, .02), (30.4, 2.05, .02), (31.6, 2.3, .02), (32.35, 2.12, .03)], .014, plain("lead", "#b5531a", .6))
    b.box(32.25, 1.95, .02, 32.6, 2.2, .06, steel); b.rod((32.43, 2.08, .05), (32.43, 2.08, .30), .015, steel); b.box(32.27, 2.02, .28, 32.59, 2.14, .52, plain("worklamp", "#a88a12", .5)); b.box(32.29, 2.14, .30, 32.57, 2.15, .50, glow("workled", "#fff3dc", 40)); area((32.43, 2.18, .42), (32.6, 3.8, .7), .16, 26, kelvin(4300), .2)
    for k in range(5): t = [(29.55 + (.20 + .012 * k) * math.cos(a * math.tau / 24), 1.15 + (.20 + .012 * (k % 2)) * math.sin(a * math.tau / 24), .03 + .022 * k) for a in range(25)]; tube(t, .013, plain("coil", "#20262e", .5))
    b.box(29.40, 1.32, .13, 29.52, 1.40, .135, plain("tag", "#d8c36a", .8)); b.box(28.9, 2.62, .0, 29.12, 2.80, .012, plain("rag", "#5d3a34", .95), .02)
    # step ladder folded flat along the railing, two cones, a barrier board
    for y in (.30, .62): b.box(36.4, y, .02, 38.3, y + .06, .07, plain("alu", "#9a9da0", .35, .9))
    for i in range(7): b.box(36.55 + i * .28, .33, .04, 36.60 + i * .28, .65, .07, plain("alu", "#9a9da0", .35, .9))
    for x, y in ((38.55, .55),): cone(x, y)
    # boards on the railing: the station's name, seen edge on, and a timetable case
    for x in (8.0, 26.0, 37.0): b.box(x - 1.1, .06, 1.15, x + 1.1, .10, 1.55, plain("nameboard", "#20352c", .5)); b.box(x - 1.12, .055, 1.55, x + 1.12, .105, 1.57, mat("boardsnow", lambda n: n.bsdf(Base_Color="#dfe5ec", Roughness=.7)))
    snow = snow_mat("bank", .25, "#dbe2ea")                                                                                    # shovelled heaps against the railing
    for x0, x1, h in ((5.0, 7.6, .30), (24.9, 25.6, .22), (27.2, 30.1, .34), (32.6, 36.0, .30)):
        s = r.uniform(0, 50); grid("heap", frange(x0, x1, 60), frange(-.05, .55, 20), lambda x, y: -.01 + h * max(0, math.sin(math.pi * min(1, max(0, (x - x0) / (x1 - x0))))) ** .6 * max(0, 1 - ((y - .1) / .42) ** 2) * (.65 + .5 * fbm(x * 1.5 + s, y * 3, 1)), snow)
def cone(x, y):
    b = Batch("cone"); o = plain("coneorange", "#d2470f", .5); w = plain("coneband", "#cfd2d2", .4); b.box(x - .17, y - .17, 0, x + .17, y + .17, .03, plain("conebase", "#141414", .7)); n = 9
    for i in range(n): z0 = .03 + i * .06; r_ = .115 * (1 - i / (n + 1)) + .012; b.rod((x, y, z0), (x, y, z0 + .06), r_, w if i in (4, 5) else o, 18)
    b.done()

def canopy(show):
    """riveted steel roof on columns with curved brackets. show=False: it still keeps the light and the snow off, but the camera looks through it"""
    x0, x1, y0, y1 = St.CANOPY; b = Batch("canopy"); cream = painted_steel("cream", "#b5ab8d", .5, False, .5)
    def tin(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); wave = n.math("SINE", n.math("MULTIPLY", q.outputs["X"], 62)); seam = n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", q.outputs["X"], 1.9)), .012)
        c = n.mix(n.ramp(n.noise(1.7, 8, .7, n.pos()), [(.40, 0.0), (.62, .9)]), "#8d8876", "#4a2f1e"); keep = n.math("ADD", n.math("MULTIPLY", n.noise(.42, 7, .6, n.pos()), 1.6), n.math("ADD", n.math("MULTIPLY", n.noise(7, 6, .6, n.pos()), .25), n.math("MULTIPLY", wave, -.05))); s = n.ramp(keep, [(.78, 0.0), (.90, 1.0)])
        return n.bsdf(Base_Color=n.mix(s, n.mix(n.math("MULTIPLY", seam, .8), c, "#1d1916"), n.mix(n.math("MULTIPLY", n.noise(3, 6, .6, n.pos()), .35), "#dde4ec", "#7d8087")), Roughness=n.mix(s, .5, .8), Normal=n.bump(n.math("ADD", n.math("MULTIPLY", wave, n.mix(s, 1.0, .25)), n.math("ADD", n.math("MULTIPLY", s, 3.2), n.math("MULTIPLY", n.noise(8, 7, .6, n.pos()), n.math("MULTIPLY", s, 1.6)))), .75, .02))
    t = mat("tin", tin); H = 3.3; ob = [grid("tinroof", [x0, x1], [y0, .28, y1], lambda x, y: H + (.12 if abs(y - .28) > .1 else 0) + max(0, y - .28) * .10, t)]
    for x in St.COLUMNS:
        b.ibeam((x, .28, 0), (x, .28, H - .12), .20, .20, cream, .022, (0, 1, 0)); pts = [(x, .36 + 1.75 * math.sin(a), 1.55 + 1.62 * (1 - math.cos(a))) for a in [math.pi / 2 * i / 12 for i in range(13)]]
        for p, q in zip(pts, pts[1:]): b.beam(p, q, .11, .07, cream, (1, 0, 0))
        b.ibeam((x, y0 + .05, H - .10), (x, y1 - .05, H + .10), .14, .18, cream, .02); [b.rod((x + s * .045, .5 + i * .2, H + .01), (x + s * .045, .5 + i * .2, H + .03), .02, cream, 7) for i in range(9) for s in (-1, 1)]
    for y in (y0 + .06, y1 - .06): b.ibeam((x0, y, H + .02), (x1, y, H + .02), .10, .20, cream, .02)
    ob += b.done(.003)
    for o in ob: o.visible_camera = show
    if show: snow_lip = snow_mat("lip", .15); [grid("lip", frange(x0, x1, 200), frange(y1 - .13, y1 + .05, 6), lambda x, y: H + .30 + .05 * fbm(x * 2, y * 4, 5) - (.12 if y > y1 + .03 else 0), snow_lip)]
    return ob

def lights(kinds, heads, only=None, skip=()):
    """the platform lamps. heads: show the housings to the camera (they belong to the picture that goes over the player)"""
    m = painted_steel("lampbody", "#a9a18a", .45, True, .5); post = painted_steel("lamppost", "#8f8a78", .45, False)
    for i, (x, y, z, p, k, kind) in enumerate(St.LAMPS):
        if only is not None and i not in only: continue
        dark = i in skip; col = kelvin(k); on = glow("lamp%d" % k, "#ffe2b0", 14) if not dark else plain("lampdead", "#8f8b7e", .4)
        for o in lamp_box((x, y, z), m, on, col, 0 if dark else 52, p): o.visible_camera = heads and o.type != "LIGHT"
        if kind != "c":
            b = Batch("post"); b.rod((x, .16, 0), (x, .16, z - .55), .055, post, 14); b.box(x - .13, .03, 0, x + .13, .29, .03, post); pts = [(x, .16 + 1.05 * math.sin(a), z - .55 + .72 * (1 - math.cos(a)) * 1.0) for a in [math.pi / 2 * i / 10 for i in range(11)]]
            pts = [(x, .16, z - .55)] + [(x, .16 + 1.0 * (1 - math.cos(a)), z - .55 + .72 * math.sin(a)) for a in [math.pi / 2 * i / 10 for i in range(11)]] + [(x, y, z + .17)]
            for p0, p1 in zip(pts, pts[1:]): b.rod(p0, p1, .036, post, 10)
            for o in b.done(): o.visible_camera = True if not heads else True

def night(amb=.040):
    world("#41608f", "#41608f", "#37496b", amb)                                                    # sky glow
    area((20, -9, 16), (22, 6, 0), 14, 420, kelvin(9000)); area((44, 4, -4.2), (44, 4.2, 0), 3, 60, kelvin(2100))     # moonless cold side light, street light from below at the crossing

def build(wake=0, only=None, skip=(4,), cover=True, heads=False, lamps=True):
    reset(4); mask = snow_mask(); b = Batch("station"); night(.040 if only is None else 0); platform(b, mask); wall_opposite(b); train(b, wake); props(b); b.done(.004); canopy(False)
    if lamps: lights("cpf", False, only, skip)

if __name__ == "__main__":
    a = sys.argv[1:]; pv = "preview" in a; todo = [x for x in a if x != "preview"] or ["deck", "canopy", "head", "lit", "flicker"]; k = St.PPM * (1 if pv else 2); sp = 24 if pv else 110; tag = "pv_" if pv else ""
    if "deck" in todo: build(); shoot(tag + "deck", X0, X1, Y0, Y1, k, sp, St.LEAN)
    if "lit" in todo: build(wake=1); shoot(tag + "lit", X0, X1, Y0, Y1, k / 2 if not pv else k, 40 if not pv else 24, St.LEAN)
    if "flicker" in todo: build(skip=()); shoot(tag + "flicker", 24, 33.5, Y0, 5.0, k / 2 if not pv else k, 40, St.LEAN)
    if "head" in todo:                                                                    # one lamp housing, for the picture that goes over the player
        reset(4); night(); lights("p", True, only=[5]); x, y = St.LAMPS[5][:2]; [setattr(o, "visible_camera", False) for o in bpy.data.objects if o.name.startswith("post")]; shoot(tag + "head", x - .8, x + .8, y - .3, y + 1.1, k, sp, St.LEAN)
    if "canopy" in todo:
        reset(4); mask = snow_mask(); night(); canopy(True); lights("cpf", True, skip=(4,)); x0, x1, y0, y1 = St.CANOPY
        shoot(tag + "canopy", x0 - .3, x1 + .3, y0 - .2, y1 + .8, k, sp, St.LEAN)
