"""The drive home from above: Gant Avenue, Halloran Street, Alder Street and Ray's two-flat, built from gen/district.py.
Run: python render/district.py [preview] [part ...]   renders the parts (all of them when none is named) into the cache
     python render/district.py layout                 writes SOLIDS, LAMPS and BUILDINGS back into gen/district.py
     python render/district.py look=38,48,121,131,1.4  a close look at one spot (x0, x1, y0, y1, scale), as part "look"
render/export_district.py cuts the renders into gen/map/d_*.webp. Parts are listed in render_parts.py."""
from blocks import *
import vehicles as Ve
from render_parts import PARTS
from PIL import ImageDraw, ImageFilter
GANT, HALL, ALDER = 18.0, 162.0, 108.0; RH, SW = D.ROAD_HALF, D.WALK_W
SOLID, LAMPS, FOOT = [], [], []                                                           # collected while building
def solid(x0, y0, x1, y1): SOLID.append((round(min(x0, x1), 2), round(min(y0, y1), 2), round(max(x0, x1), 2), round(max(y0, y1), 2)))
def foot(x0, y0, x1, y1): FOOT.append((round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)))

# ------------------------------------------------------------------ where snow lies and what has worn it away, painted over the whole map
MK, MX0, MY0, MX1, MY1 = 24, -4.0, -4.0, 194.0, 146.0
def paint():
    """r: slush on the roads and bare ground beside them (1 = nothing left of the snow); g: wet; b: snow lying on the road"""
    w, h = int((MX1 - MX0) * MK), int((MY1 - MY0) * MK); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X = MX0 + (xx + .5) / MK; Y = MY1 - (yy + .5) / MK; rng = np.random.default_rng(5)
    def nz(cell, seed, o=3):
        g = np.random.default_rng(seed); a = np.zeros((h, w), np.float32); amp = 1; tot = 0
        for k in range(o):
            c = cell / 2 ** k; q = g.random((int((MY1 - MY0) / c) + 3, int((MX1 - MX0) / c) + 3)).astype(np.float32); a += amp * np.asarray(Image.fromarray(q).resize((w, h), Image.BICUBIC)); tot += amp; amp *= .5
        return a / tot - .5
    n1, n2, n3 = nz(9, 1), nz(2.2, 2), nz(.6, 3); G = lambda v, c, s: np.exp(-((v - c) / s) ** 2); wob = nz(14, 8, 2) * .55
    def road(d): d = d + wob; a = np.abs(d); t = np.abs(a - 1.75); return .34 * G(a, 0, .45) + .26 * G(t, 0, .40) + .50 * G(a, 3.6, .42) + .42 * np.clip((a - 3.5) / .5, 0, 1) + .35 * G(a, 5.7, .5) - .30 * G(t, .80, .26)
    dg, dh, da = Y - GANT, X - HALL, Y - ALDER; ig, ih, ia = np.abs(dg) < RH, np.abs(dh) < RH, np.abs(da) < RH; s = np.where(ig, road(dg), 0) * 1.0; s = np.where(ih, road(dh) + .10, s); s = np.where(ia, road(da) + .20, s)
    for d in (dg, da): m = (np.abs(d) < RH + 1) & (np.abs(dh) < RH + 1); s = np.where(m, np.minimum(road(d), road(dh)) * .7 + .06, s)
    s = s + .30 * n1 + .34 * n2 + .20 * n3
    bare = np.zeros_like(s) + .12; wet = np.clip(.5 + 1.4 * n1, 0, 1)
    im = lambda: (lambda i: (i, ImageDraw.Draw(i)))(Image.new("L", (w, h), 0)); P = lambda x, y: ((x - MX0) * MK, (MY1 - y) * MK)
    def strokes(items, soft):
        i, d = im()
        for pts, wd, v in items:
            q = [P(*p) for p in pts]; d.line(q, fill=int(255 * v), width=max(1, int(wd * MK)), joint="curve")
            if wd < .2: [d.ellipse([x - k, y - k, x + k, y + k], fill=int(255 * v)) for (x, y), k in ((q[0], wd * MK * .42), (q[-1], wd * MK * .56))]
        return np.asarray(i.filter(ImageFilter.GaussianBlur(soft * MK)), np.float32) / 255
    def boxes(items, soft):
        i, d = im()
        for x0, y0, x1, y1, v in items: a, b = P(x0, y1), P(x1, y0); d.rectangle([*a, *b], fill=int(255 * v))
        return np.asarray(i.filter(ImageFilter.GaussianBlur(soft * MK)), np.float32) / 255
    # wheels turning at the corners, cars that pulled away from the kerb, the plow's last pass
    arc = lambda cx, cy, r, a0, a1: [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 24)]; tr = []
    for r in (7.0, 8.5): tr += [(arc(HALL - RH + .1 - 2.2, GANT + RH - .1 + .7, r + .5, -90, 0), .34, .9)]
    for r in (7.2, 8.7): tr += [(arc(HALL - RH - 2.4, ALDER - RH - 1.2, r + 2, 0, 90), .32, .9)]
    tr += [([(26, 13.6), (30, 14.6), (36, 16.0), (44, 16.3)], .28, .8), ([(26, 12.6), (30, 13.4), (36, 14.7), (44, 15.0)], .28, .8), ([(52, 111.0), (47, 111.9), (42, 112.3)], .30, .8), ([(52, 109.4), (47, 110.4), (42, 110.9)], .30, .8), ([(162.9, 45), (163.0, 52), (162.95, 57), (163.0, 66)], .30, .5), ([(164.5, 45), (164.7, 52), (164.7, 57), (164.6, 66)], .30, .5)]
    s = s - .55 * strokes(tr, .10) - .75 * boxes(STOOD, .10) - .22 * boxes([(x0, y0, x1, y1, 1) for x0, y0, x1, y1 in ((147, 12.4, 172, 23.6), (156.4, 99, 167.6, 117))], 2.5)
    for x0, y0, x1, y1 in ((-4, 12.2, 1.5, 23.8), (178, 12.2, 194, 23.8), (156.2, -4, 167.8, 3), (156.2, 124, 167.8, 146), (178, 102.2, 194, 113.8), (-4, 102.2, 11, 113.8)): s = s + 1.1 * boxes([(x0, y0, x1, y1, 1)], .8)
    # beside the road: who shovelled, who did not, and everybody's footprints
    walk = boxes([(x0, y0, x1, y1, v) for x0, y0, x1, y1, v in SHOVEL], .16); dx, dy = (n2 * 1.5 + n3 * .7) * MK, (nz(2.0, 21) * 1.5 + nz(.5, 22) * .7) * MK; walk = walk[np.clip((yy + dy).astype(int), 0, h - 1), np.clip((xx + dx).astype(int), 0, w - 1)]; bare = np.maximum(bare, walk * (.62 + 1.1 * n2 + .7 * n3 + .5 * n1)); prints = []; rr = srnd("prints")
    for pts, n, size in PATHS:
        for k in range(n):
            off = (rr.uniform(-.28, .28), rr.uniform(-.28, .28)); L_ = 0; side = 1; seg = list(zip(pts, pts[1:]))
            for a, c in seg:
                l = math.dist(a, c); u = ((c[0] - a[0]) / l, (c[1] - a[1]) / l); t = rr.uniform(0, .4)
                while t < l: side = -side; x = a[0] + u[0] * t - u[1] * .13 * side + off[0]; y = a[1] + u[1] * t + u[0] * .13 * side + off[1]; prints.append((((x - u[0] * .14 * size, y - u[1] * .14 * size), (x + u[0] * .14 * size, y + u[1] * .14 * size)), .105 * size, rr.uniform(.5, .85))); t += .58
    bare = np.maximum(bare, strokes(prints, .02)); bare = np.maximum(bare, strokes([(p, .8, .55) for p, n, _ in PATHS if n > 2], .22) * (.8 + 1.8 * n2 + 1.2 * n3)); bare = np.maximum(bare, strokes(RUTS, .07) * (1 + .3 * n2 + .9 * n3))
    for x, y, r in WARM: bare = np.maximum(bare, np.exp(-((X - x) ** 2 + (Y - y) ** 2) / r ** 2) * (1.1 + n2))
    out = np.stack([np.clip(bare + .25 * n2 + .1 * n3, 0, 1), wet, np.clip(s, 0, 1)], 2); os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, "d_paint.png"); Image.fromarray((out * 255 + .5).astype(np.uint8)).save(f); return f

# ------------------------------------------------------------------ ground materials
def surface(name, kind, base, base2, rough=.85):
    """asphalt | walk | yard | lot: a base showing through snow wherever the painting says so"""
    f_ = os.path.join(CACHE, "d_paint.png")
    def f(n):
        P = n.pos(); q = n("ShaderNodeSeparateXYZ", Vector=P); x, y = q.outputs["X"], q.outputs["Y"]; mul = lambda a, b: n.math("MULTIPLY", a, b); add = lambda a, b: n.math("ADD", a, b); sub = lambda a, b: n.math("SUBTRACT", a, b); t = image_tex(n, f_, MX0, MY0, MX1 - MX0, MY1 - MY0); c3 = n("ShaderNodeSeparateColor", Color=t.outputs[0]); bare, wet, sl = c3.outputs[0], c3.outputs[1], c3.outputs[2]
        fine = n.noise(4.5, 8, .70, P); c = n.mix(n.noise(7, 7, .7, P), base, base2)
        if kind == "asphalt":
            c = n.mix(n.ramp(n.noise(.33, 3, .5, P), [(.56, 0.0), (.565, .5)]), c, "#121214"); crack = n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=n("ShaderNodeVectorMath", {"operation": "ADD"}, i0=P, i1=n("ShaderNodeVectorMath", {"operation": "SCALE"}, i0=n("ShaderNodeTexNoise", Vector=P, Scale=.9, Detail=5).outputs["Color"], Scale=1.6).outputs[0]).outputs[0], Scale=.28).outputs["Distance"]; c = n.mix(mul(n.ramp(crack, [(.003, .8), (.010, 0.0)]), n.ramp(n.noise(.12, 3, .5, P), [(.50, 0.0), (.60, 1.0)])), c, "#060607")
            k = n.ramp(add(sl, mul(sub(fine, .5), .75)), [(.34, 0.0), (.60, 1.0)]); sc = n.mix(n.ramp(add(sl, mul(sub(n.noise(2.4, 7, .7, P), .5), .9)), [(.45, 0.0), (1.05, 1.0)]), "#5c5e63", "#c3cad4"); sc = n.mix(mul(n.noise(9, 6, .7, P), .55), sc, "#34343a"); ro = n.mix(k, n.ramp(add(wet, mul(sub(n.noise(1.4, 6, .6, P), .5), .8)), [(.25, .42), (.75, .10)]), .78); return n.bsdf(Base_Color=n.mix(k, c, sc), Roughness=ro, Specular_IOR_Level=.55, Normal=n.bump(add(mul(k, 1.8), mul(n.noise(11, 7, .7, P), n.mix(k, .15, 1.5))), .7, .03))
        line = lambda v, d, w: n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", v, d)), w)
        if kind == "walk": c = n.mix(mul(n.math("MAXIMUM", line(x, 1.6, .02), line(y, 1.6, .02)), .8), c, "#131211"); c = n.mix(n.ramp(n.noise(.5, 3, .4, P), [(.55, 0.0), (.6, .35)]), c, "#26241f")
        if kind == "yard": c = n.mix(n.ramp(n.noise(26, 4, .7, n.stretch(1, .5, 1, P)), [(.5, 0.0), (.65, .8)]), c, "#6d5f3c")
        k = n.ramp(add(bare, mul(sub(fine, .5), .55)), [(.30, 1.0), (.52, 0.0)]); sc = n.mix(n.ramp(add(bare, mul(sub(n.noise(1.6, 7, .7, P), .5), .6)), [(.12, 0.0), (.55, 1.0)]), "#dbe2ec", "#777a80")
        return n.bsdf(Base_Color=n.mix(k, c, sc), Roughness=n.mix(k, rough if kind != "walk" else n.ramp(wet, [(.3, .7), (.8, .3)]), .75), Normal=n.bump(add(mul(k, 3.0), add(mul(n.noise(2.0, 6, .6, P), mul(k, 2.0)), mul(n.noise(16, 6, .7, P), .3))), .7, .05))
    return mat(name, f)
def worn(name, col, keep=.5):
    """road paint: gone where tyres and the plow took it, hidden where slush lies"""
    f_ = os.path.join(CACHE, "d_paint.png")
    def f(n):
        t = image_tex(n, f_, MX0, MY0, MX1 - MX0, MY1 - MY0); sl = n("ShaderNodeSeparateColor", Color=t.outputs[0]).outputs[2]; k = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", n.noise(1.6, 6, .65), .55), n.math("MULTIPLY", n.noise(15, 5, .7), .45)), [(keep - .06, .10), (keep + .02, .9)]), n.ramp(n.math("ADD", sl, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(4.5, 8, .70), .5), .75)), [(.40, 1.0), (.62, 0.0)]))
        return n("ShaderNodeMixShader", Fac=k, i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n.bsdf(Base_Color=col, Roughness=.55).outputs[0])
    return mat(name, f)

# ------------------------------------------------------------------ things the painting must know about: laid out here, used twice
STOOD = [(21.4, 12.35, 26.6, 14.2, 1)]                                                    # dry patches where a car stood while it snowed (filled in by CARS)
SHOVEL, PATHS, RUTS, WARM = [], [], [], []
E_, W_, N_, S_ = 0, 180, 90, 270                                                          # which way a parked car's nose points
PK = 4.75                                                                                 # parked cars stand this far from the centre line
CARS = [  # kind, colour, snow, x, y, nose
    ("suv", "#2a2d31", .9, 9.2, GANT - PK, E_), ("sedan", "#6c6f73", .5, 33.6, GANT - PK, E_), ("crossover", "#5a1f1c", .95, 39.4, GANT - PK, E_), ("sedan", "#c9c5b6", .9, 54.0, GANT - PK, E_), ("muscle", "#1c2f4d", .7, 66.0, GANT - PK, E_), ("suv", "#8b8f94", .35, 80.6, GANT - PK, E_), ("sedan", "#38402f", 1, 86.2, GANT - PK, E_), ("crossover", "#d5d6d4", .8, 109.5, GANT - PK, E_), ("sedan", "#15171b", .55, 126.6, GANT - PK, E_), ("suv", "#4d2a1a", .85, 132.4, GANT - PK, E_),
    ("crossover", "#20242a", .7, 48.6, GANT + PK, W_), ("sedan", "#7b2318", .85, 58.0, GANT + PK, W_), ("sedan", "#9a9c9e", .9, 73.5, GANT + PK, W_), ("suv", "#1d3a34", .6, 91.0, GANT + PK, W_), ("wedge", "#6d7074", .9, 99.6, GANT + PK, W_), ("sedan", "#c2a56a", .4, 113.8, GANT + PK, W_), ("crossover", "#33373d", .95, 136.0, GANT + PK, W_),
    ("sedan", "#394a63", .9, HALL + PK, 42.5, N_), ("suv", "#b9bbbc", .6, HALL + PK, 48.6, N_), ("crossover", "#4a2320", .85, HALL + PK, 74.8, N_), ("sedan", "#23272c", .7, HALL + PK, 86.6, N_), ("sedan", "#a9a28e", .95, HALL - PK, 38.6, S_), ("suv", "#26313f", .8, HALL - PK, 53.6, S_), ("muscle", "#6b1512", .85, HALL - PK, 66.8, S_), ("crossover", "#c4c8ca", .75, HALL - PK, 72.6, S_), ("sedan", "#3a3f36", 1, HALL - PK, 90.2, S_),
    ("suv", "#7a7d80", .8, 141.4, ALDER - PK, E_), ("sedan", "#2b2f45", .95, 129.8, ALDER - PK, E_), ("crossover", "#8a2f22", .7, 111.6, ALDER - PK, E_), ("sedan", "#c6c7c4", 1, 98.4, ALDER - PK, E_), ("sedan", "#1e2125", .6, 84.0, ALDER - PK, E_), ("suv", "#5a5143", .9, 66.3, ALDER - PK, E_), ("sedan", "#61707a", 1, 53.0, ALDER - PK, E_), ("crossover", "#2c2c30", .85, 30.5, ALDER - PK, E_), ("sedan", "#8d8c86", .9, 19.6, ALDER - PK, E_),
    ("sedan", "#4a1c1a", .9, 146.0, ALDER + PK, W_), ("crossover", "#3c4c5e", .6, 124.6, ALDER + PK, W_), ("suv", "#d0d1cd", .95, 105.2, ALDER + PK, W_), ("sedan", "#2f332c", .85, 91.6, ALDER + PK, W_), ("muscle", "#8c7a2e", .8, 80.2, ALDER + PK, W_), ("sedan", "#74777b", .7, 61.5, ALDER + PK, W_), ("suv", "#1b1e24", 1, 32.4, ALDER + PK, W_), ("sedan", "#5e2b20", .95, 21.4, ALDER + PK, W_)]
CLEAR = [(74.6, GANT + 4.6), (103.4, GANT - 4.6), (118.8, GANT + 4.6), (HALL - 4.6, 60.2), (HALL + 4.6, 80.6), (73.5, ALDER + 4.6), (117.8, ALDER - 4.6), (43.5, ALDER - 4.6)]        # an empty dry place between parked cars, where somebody left not long ago
for x, y in CLEAR: v = abs(x - HALL) < 6; STOOD.append((x - .9, y - 2.3, x + .9, y + 2.3, .9) if v else (x - 2.3, y - .9, x + 2.3, y + .9, .9))
HYDRANTS = [(46.2, 11.5), (121.0, 11.5), (84.4, 24.5), (155.5, 47.6), (168.5, 92.0), (57.0, 101.5), (100.4, 114.5), (136.6, 114.5)]
POSTS = [  # street lamps: foot x, y, arm direction, strength
    (17.0, 11.6, 0, 1, 1.0), (38.2, 24.5, 0, -1, .95), (52.0, 24.5, 0, -1, 1.0), (71.0, 11.6, 0, 1, 1.0), (95.4, 24.5, 0, -1, .9), (116.0, 11.6, 0, 1, 1.05), (139.6, 11.6, 0, 1, .95), (152.6, 24.4, 0, -1, .8), (174.5, 24.5, 0, -1, .9),
    (155.6, 41.4, 1, 0, 1.0), (168.4, 56.0, -1, 0, 1.1), (155.6, 79.4, 1, 0, 1.0), (168.4, 98.4, -1, 0, .9), (155.6, 119.6, 1, 0, .85),
    (147.0, 101.6, 0, 1, .95), (118.6, 114.4, 0, -1, 1.0), (92.0, 101.6, 0, 1, 1.0), (69.6, 114.4, 0, -1, .95), (48.4, 101.6, 0, 1, 1.0), (24.8, 114.4, 0, -1, .9), (6.0, 101.6, 0, 1, .7)]
FENCE = 117.2                                                                             # the yards on Alder Street's north side start here
def layout_paint():
    """how each owner keeps his sidewalk, and where people walked"""
    r = srnd("shovel"); S = SHOVEL
    for a, c, v in ((0, 14, .6), (13, 29, .95), (29, 42, .45), (42, 52.6, .95), (53.4, 60, .8), (60, 67, .5), (67, 79.5, .3), (80, 88, .8), (88, 95, .28), (95.5, 104, .75), (104.5, 118, .85), (118.5, 131.5, .35), (132, 140, .8), (140, 153, .95), (171, 190, .5)): S.append((a, 24.5, c, 27.1, v))
    for a, c, v in ((0, 32, .75), (32, 45, .9), (45, 57.5, .5), (58, 69, .75), (69, 89, .35), (89, 104, .85), (104, 120.5, .25), (121, 153, .8), (171, 190, .4)): S.append((a, 8.9, c, 11.5, v))
    for a, c, v in ((27, 38, .35), (38, 50, .8), (50, 61, .45), (61, 75, .85), (75, 87, .6), (87, 99, .85)): S.append((153.0, a, 155.4, c, v))
    for a, c, v in ((27, 48, .7), (48, 60, .85), (60, 65, 1), (65, 81, .5), (81, 99, .95)): S.append((168.6, a, 171.1, c, v))
    p = lambda x0, x1, y, v, w=1.2: S.append((x0, y - w / 2, x1, y + w / 2, v))
    for x0, x1, v in ((0, 9, .75), (10, 19, .9), (19, 28, .3), (28, 37, .25), (37.6, 47.4, .7), (48, 57, .95), (57, 66.5, .7), (66.5, 77, .4), (77, 86.5, .9), (86.5, 96, .55), (96, 113, .95), (113, 122, .25), (122, 131.5, .8), (131.5, 141, .4), (141, 153, 1)): p(x0, x1, 115.6, v, 1.1 + 1.3 * v)
    for x0, x1, v in ((0, 9, .5), (9, 18, .8), (18, 35, .7), (35, 44, .9), (44, 53, .5), (53, 62, .85), (62, 71, .3), (71, 80, .8), (80, 89, .6), (89, 106, .95), (106, 115, .7), (115, 124, .45), (124, 133, .85), (133, 153, .95)): p(x0, x1, 100.3, v, 1.1 + 1.3 * v)
    # front walks of the houses
    for x in N_WALKS: S.append((x - .55, FENCE, x + .55, 122.6, r.choice((.5, .8, .95))))
    for x in S_WALKS: S.append((x - .5, 94, x + .5, 98.9, r.choice((.45, .75, .95))))
    S.append((41.85, 117, 43.15, 122.6, .55)); S.append((168, 60.3, 184, 64.7, .75)); S.append((24.2, 91.4, 29.2, 97.9, .85)); S.append((32.5, 0, 44, 9, .45)); S.append((69.5, 0, 88.5, 9, .35))
    S.append((178.2, 117, 180.0, 121, .9))
    # Ray's yard: he went in and out twice, then a lot of boots at once
    PATHS.extend([([(42.5, 114.6), (42.5, 118), (42.45, 122)], 3, 1.0), ([(45.6, 114.2), (44.4, 117.0), (42.9, 117.6), (42.4, 122)], 2, 1.0), ([(41.9, 118.4), (39.6, 119.6), (38.4, 122.6), (38.1, 125.6)], 2, 1.0), ([(43.2, 119.6), (45.4, 120.4), (46.4, 123.4)], 1, 1.0), ([(14, 26), (17, 25.6), (22, 25.4), (28, 25.9), (41, 25.4)], 3, 1.0), ([(14.2, 25.4), (15.5, 22), (19, 17), (23, 14.4)], 1, 1.0), ([(118.6, 26.6), (121, 29.6), (124.6, 31.0)], 3, 1.0), ([(20.4, 116.6), (23, 121), (27.4, 128)], 4, 1.0), ([(63, 98), (66, 93), (69, 88)], 3, 1.0), ([(104.6, 9), (110, 5), (118.6, 0)], 4, 1.0), ([(133, 117.6), (136, 121), (138.6, 127)], 2, 1.0),
        ([(167.6, 62.6), (171, 62.8), (176, 62.2), (182, 62.7)], 6, 1.0), ([(166.4, 62.0), (168.6, 61.6), (172, 61.8)], 3, 1.0), ([(154, 58), (150, 56), (144, 57)], 2, 1.0), ([(20, 98), (24, 93), (30, 91)], 3, 1.0), ([(75, 117), (72, 121), (69, 126)], 2, 1.0)])
    for a, c in (((33.6, 11.8), (33.9, 0)), ((35.3, 11.8), (35.6, 0)), ((40.4, 11.8), (41.6, 0)), ((42.0, 11.8), (43.2, 0)), ((72, 11.8), (74, 2)), ((73.6, 11.8), (75.6, 2)), ((72.6, 114.0), (72.8, 128)), ((74.2, 114.0), (74.4, 128)), ((153, 55.4), (138, 55.2)), ((153, 57), (138, 56.8)), ((171, 88), (182, 88)), ((171, 89.6), (182, 89.6)), ((171, 93), (182, 93)), ((184, 61.4), (168, 61.3)), ((184, 63.2), (168, 63.1))): RUTS.append(((a, c), .26, .50))
    WARM.extend([(174, 90.5, 6.0), (178, 90.5, 6.0), (182, 90.5, 6.0), (125.2, 31.2, 1.6), (177.0, 62.6, .9), (86, 26, .8), (161, 70, .7), (118.0, 104.0, .6), (42.5, 124.4, .5)])

# ------------------------------------------------------------------ roads, kerbs, paint, ploughed snow
def roads(b):
    asp = surface("asphalt", "asphalt", "#1f2023", "#3d3e42"); walk = surface("walk", "walk", "#56544f", "#403e3a"); kerb = stone("kerb", "#6f6d66", snow=False); b.quad([(-6, -6, 0), (196, -6, 0), (196, 148, 0), (-6, 148, 0)], asp); L_, R_, r = HALL - RH, HALL + RH, 2.6
    for x0, y0, x1, y1, c in ((-6, -6, L_, GANT - RH, "ne"), (R_, -6, 196, GANT - RH, "nw"), (-6, GANT + RH, L_, ALDER - RH, "se ne"), (R_, GANT + RH, 196, ALDER - RH, "sw nw"), (-6, ALDER + RH, L_, 148, "se"), (R_, ALDER + RH, 196, 148, "sw")):
        slab(b, x0, y0, x1, y1, 0, .145, kerb, r, c); k = .2; slab(b, x0 + (k if x0 == R_ else 0), y0 + (k if y0 > -6 else 0), x1 - (k if x1 == L_ else 0), y1 - (k if y1 < 148 else 0), .10, .15, walk, r - k, c)
    # paint: a double yellow line, parking lanes, stop lines, crosswalks, STOP on the road
    y_, w_ = worn("yellow", "#a8791f", .475), worn("white", "#a9aaa4", .49); z = .004; Q = lambda x0, y0, x1, y1, m: b.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], m)
    for c, runs in ((GANT, ((-6, 151.6), (172.4, 196))), (ALDER, ((-6, 151.6), (172.4, 196)))):
        for a, e in runs:
            for s in (-1, 1): Q(a, c + s * .13 - .055, e, c + s * .13 + .055, y_); Q(a, c + s * 3.55 - .045, e, c + s * 3.55 + .045, w_)
    for a, e in ((-6, 7.7), (28.3, 97.7), (118.3, 148)):
        for s in (-1, 1): Q(HALL + s * .13 - .055, a, HALL + s * .13 + .055, e, y_); Q(HALL + s * 3.55 - .045, a, HALL + s * 3.55 + .045, e, w_)
    for c in (GANT, ALDER):
        for s in (-1, 1):
            x = HALL + s * (RH + 1.7); [Q(x - 1.15, c - RH + .5 + i * 1.12, x + 1.15, c - RH + 1.05 + i * 1.12, w_) for i in range(10)]; y = c + s * (RH + 1.7); [Q(HALL - RH + .5 + i * 1.12, y - 1.15, HALL - RH + 1.05 + i * 1.12, y + 1.15, w_) for i in range(10)]
            x = HALL + s * (RH + 4.0); Q(x - .22, min(c, c + s * 5.6), x + .22, max(c, c + s * 5.6), w_); y = c + s * (RH + 4.0); Q(min(HALL, HALL - s * 5.6), y - .22, max(HALL, HALL - s * 5.6), y + .22, w_)
            for t, x, y, rot in (("STOP", HALL + s * (RH + 7.0), c + s * 1.85, 90 * s), ("STOP", HALL - s * 1.85, c + s * (RH + 7.0), 180 if s > 0 else 0)): o = lettering(t, 1.15, w_, "label", 0, .06); o.rotation_euler = (0, 0, math.radians(rot)); o.scale = (.92, 1.9, 1); u = 1.0; o.location = (x + (u if s > 0 and rot in (90, -90) else -u if rot in (90, -90) else 0), y + (u if rot == 180 else -u if rot == 0 else 0), .005)
    # manholes and drains
    ironm = plain("castiron", "#1d1c1b", .5, .5)
    for x, y in ((30, 16.4), (77, 19.5), (108, 16.2), (144, 19.6), (160.4, 40), (163.6, 70), (160.2, 91), (118.0, 106.2), (88, 109.6), (55, 106.2), (22, 109.5), (173, 62.5)): b.rod((x, y, 0 if y != 62.5 else .16), (x, y, .012 if y != 62.5 else .172), .36, ironm, 28); [b.box(x - .26, y - .22 + i * .11, .012, x + .26, y - .18 + i * .11, .017, plain("hole", "#030303", 1)) for i in range(5)] if y != 62.5 else None
    for x, y in ((149, 12.35), (100, 12.35), (149, 23.65), (60, 23.65), (149, 102.35), (70, 102.35), (120, 113.65), (36, 113.65)): b.box(x - .45, y - .22, .0, x + .45, y + .22, .014, ironm); [b.box(x - .38 + i * .12, y - .18, .014, x - .32 + i * .12, y + .18, .018, plain("hole", "#030303", 1)) for i in range(7)]
    # driveway aprons
    ap = surface("walk", "walk", "", "")
    for x0, y0, x1, y1 in ((32.6, 11.9, 36.8, 12.3), (39.6, 11.9, 44.0, 12.3), (70.6, 11.9, 75, 12.3), (71.2, 113.7, 75.2, 114.1), (155.9, 54.2, 156.3, 58), (167.7, 86.6, 168.1, 95), (167.7, 60, 168.1, 65)): b.box(x0, y0, .02, x1, y1, .152, ap)
def banks():
    """what the plow left along the kerbs, broken wherever something goes through"""
    m = snow_mat("plowed", .62, "#c9d0d9"); gaps = lambda along, c: sorted(g for g in GAPS if g[0] == along and g[1] == c)
    for along, c, line, a, e in (("x", "gs", GANT - 6.05, 1, 152), ("x", "gn", GANT + 6.05, 1, 152), ("x", "as", ALDER - 6.05, 13, 152), ("x", "an", ALDER + 6.05, 13, 152), ("y", "hw", HALL - 6.05, 29, 97), ("y", "he", HALL + 6.05, 29, 97)):
        rr = srnd("bank", c); p = a
        for g0, g1 in [(g[2], g[3]) for g in gaps(along, c)] + [(e, e)]:
            while p < g0 - 1.2:
                q = min(g0, p + rr.uniform(4, 13)); h = rr.uniform(.24, .52); w = rr.uniform(.42, .62)
                if q - p > 1.2: ridge(p, line - w, q, line + w, h, m, "%s%.1f" % (c, p)) if along == "x" else ridge(line - w, p, line + w, q, h, m, "%s%.1f" % (c, p))
                p = q + rr.choice((-.4, -.4, .3, 1.1))
            p = max(p, g1)
    for x, y, r_, h in ((154.0, 25.4, 1.7, 1.0), (170.4, 10.6, 1.6, .9), (153.6, 100.6, 1.5, .8), (170.6, 115.4, 1.9, 1.1), (45.6, 9.6, 1.5, .9), (76.6, 119.0, 1.4, .8)): mound(x, y, r_, h, m)
GAPS = [("x", "gs", 32.2, 37.2), ("x", "gs", 39.2, 44.4), ("x", "gs", 45.6, 46.8), ("x", "gs", 70.2, 75.4), ("x", "gs", 120.4, 121.6), ("x", "gs", 20.5, 22.5), ("x", "gn", 12, 16.6), ("x", "gn", 83.8, 85), ("x", "gn", 105, 109), ("x", "as", 56.4, 57.6), ("x", "as", 116, 119), ("x", "an", 40.6, 46.4), ("x", "an", 70.8, 75.6), ("x", "an", 99.8, 101), ("x", "an", 136, 137.2),
        ("y", "hw", 46.4, 47.6), ("y", "hw", 53.8, 58.4), ("y", "he", 59.4, 65.6), ("y", "he", 86, 95.6)]
def mound(x, y, r, h, m, sx=1.0, sy=1.0, seed=None):
    s = srnd("mound", seed or x).uniform(0, 90); n = max(14, int(r / .09)); grid("mound", frange(x - r * sx, x + r * sx, int(n * sx)), frange(y - r * sy, y + r * sy, int(n * sy)), lambda a, c: -.05 + h * max(0, 1 - ((a - x) / r / sx) ** 2 - ((c - y) / r / sy) ** 2) ** .8 * (.7 + .75 * fbm(a * .8 + s, c * .8, 4) + .3 * fbm(a * 2.6 + s, c * 2.6, 1, 3)), m)
def parked(kind, col, snow, x, y, z, a, seed):
    """a car that has stood a while: what is left of the snow on its roof has slid and shrunk at the edges"""
    o = Ve.build(kind, col, snow, seed); o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(a)); bpy.context.view_layer.update(); caps = [c for c in o.children if c.name.startswith("snowcap")]; rr = srnd("cap", seed, x); s = rr.uniform(0, 90)
    if caps:
        q = [Vector(v) for v in caps[0].bound_box]; x0, x1, y0, y1, z0 = min(v.x for v in q), max(v.x for v in q), min(v.y for v in q), max(v.y for v in q), min(v.z for v in q) + .05; [bpy.data.objects.remove(c) for c in caps]; keep = rr.uniform(.25, .9)
        if kind == "suv": x1 = x0 + (x1 - x0) * .55
        c = grid("cap", frange(x0, x1, 30), frange(y0, y1, 26), lambda u, v: z0 - .06 + .16 * min(1, max(0, 1 - ((2 * u - x0 - x1) / (x1 - x0)) ** 4 - ((2 * v - y0 - y1) / (y1 - y0)) ** 4)) ** .5 * max(0, min(1, keep + 1.6 * fbm(u * 1.5 + s, v * 1.5, 1))), snow_mat("bank", .45, "#cfd6df")); c.parent = o
    return o
def furniture(b):
    for x, y in HYDRANTS: hydrant(b, x, y); solid(x - .18, y - .18, x + .18, y + .18)
    for x, y, ax, ay, p in POSTS:
        street_lamp(x, y, ax, ay, 720 * p); solid(x - .18, y - .18, x + .18, y + .18); LAMPS.append((round(x + ax * 2.7, 1), round(y + ay * 2.7, 1), 13.0, round(p / 1.1, 2)))
    red, back = plain("stopred", "#a01a12", .4), galv()
    for x, y, nx, ny in ((151.2, 11.6, -1, 0), (172.8, 24.4, 1, 0), (168.6, 8.0, 0, -1), (155.4, 28.4, 0, 1), (151.2, 101.6, -1, 0), (172.8, 114.4, 1, 0), (168.6, 97.0, 0, -1), (155.4, 118.4, 0, 1)):
        b.rod((x, y, .15), (x, y, 2.9), .035, back, 8); t = Vector((-ny, nx, 0)); o = Vector((x + nx * .05, y + ny * .05, 2.45)); f = Vector((nx, ny, .45)).normalized(); u = t.cross(f).normalized(); 
        for r_, k, m in ((.42, 0, white()), (.37, .015, red)): b._add(m, [tuple(o + (t * math.cos(math.radians(22.5 + 45 * i)) + u * math.sin(math.radians(22.5 + 45 * i))) * r_ + f * k) for i in range(8)], [tuple(range(8))])
        solid(x - .1, y - .1, x + .1, y + .1)
    for i, (kind, col, sn, x, y, a) in enumerate(CARS):
        rr = srnd("park", i); parked(kind, col, round(.12 + .5 * max(0, sn - .3) * rr.uniform(.5, 1.15), 2), x + rr.uniform(-.2, .2), y + rr.uniform(-.12, .12), 0, a + rr.uniform(-2.2, 2.2), i); hx, hy = (2.42, .98) if a in (0, 180) else (.98, 2.42); solid(x - hx, y - hy, x + hx, y + hy); STOOD.append((x - hx + .1, y - hy + .1, x + hx - .1, y + hy - .1, .7))
    # boxes, bins, a shelter
    blue = painted_steel("mailbox", "#1d3a6e", .2, True); mt = galv()
    for x, y in ((150.4, 24.6), (156.0, 100.0)): b.box(x - .3, y - .28, .15, x + .3, y + .28, 1.1, blue); b.rod((x - .3, y, 1.1), (x + .3, y, 1.1), .28, blue, 20); solid(x - .3, y - .28, x + .3, y + .28)
    for k, x in enumerate((84.8, 85.4, 86.0)): c = ("#a33a1c", "#c9a227", "#27563a")[k]; m = painted_steel("newsbox" + c, c, .2, True); b.box(x - .24, 24.4, .15, x + .24, 24.85, 1.2, m)
    solid(84.5, 24.4, 86.3, 24.85)
    for x, y, n, c in ((97.0, 25.0, 1, "#22303c"), (143.0, 116.4, 2, "#2c4a34"), (121.6, 116.4, 1, "#22303c"), (60.2, 116.5, 2, "#22303c")): [bin_(b, x + i * .7, y, .15, c) for i in range(n)]; solid(x - .3, y - .35, x + (n - 1) * .7 + .3, y + .35)
    # bus stop by the station
    gl = mat("shelterglass", lambda n: n("ShaderNodeMixShader", Fac=.25, i1=n("ShaderNodeBsdfTransparent", Color=(.75, .85, .85, 1)).outputs[0], i2=n("ShaderNodeBsdfGlossy", Roughness=.1).outputs[0])); fr = plain("shelter", "#2b2f33", .4, .4); x0, x1, y0, y1 = 31.0, 35.0, 24.9, 26.4
    b.box(x0 - .1, y0 - .1, 2.45, x1 + .1, y1 + .1, 2.55, gl); [b.beam((x, y0 - .1, 2.57), (x, y1 + .1, 2.57), .06, .06, fr) for x in (x0 - .07, (x0 + x1) / 2, x1 + .07)]; [b.beam((x0 - .1, y, 2.57), (x1 + .1, y, 2.57), .06, .06, fr) for y in (y0 - .08, y1 + .08)]; [b.rod((x, y, .15), (x, y, 2.5), .035, fr, 8) for x in (x0, x1) for y in (y0, y1)]; b.box(x0, y1 - .03, .5, x1, y1, 2.2, gl); b.box(x0 + .5, y1 - .55, .55, x1 - .8, y1 - .12, .62, oldwood()); area(((x0 + x1) / 2, (y0 + y1) / 2, 2.4), ((x0 + x1) / 2, (y0 + y1) / 2, 0), 2.6, 22, kelvin(5200), .3); snow_cap(x0 - .05, y1 - .7, x1 - .9, y1 + .1, 2.57, .07, sn_()); solid(x0 - .1, 26.0, x1 + .1, 26.45)

# ------------------------------------------------------------------ the elevated line, over the north side of Gant Avenue
Z = 6.5; OX, OY = 6.5, 27.3; PL = 39.9                                                               # station.py's platform stands here
def deck_picture():
    """the platform as the intro shows it, lit, laid on its real place: what he just walked down from"""
    f = os.path.join(CACHE, "d_deck.png"); I = json.load(open(os.path.join(MAP, "index.json"))); im = Image.new("RGBA", (2 * 2392, 1080), (0, 0, 0, 255)); c = math.cos(math.radians(8.5)); k = 2392 * 2 / 46 / 1.0; vs = 1080 / 10.5
    for pre, n in (("deck", 10), ("canopy", 2)):
        for i in range(1, n + 1):
            w, h, x, y = I["%s_%d" % (pre, i)]; t = Image.open(os.path.join(MAP, "%s_%d.webp" % (pre, i))).convert("RGBA")
            if pre == "canopy": q = np.asarray(t, np.float32).copy(); g = q[..., :3].mean(2, keepdims=True); q[..., :3] = (q[..., :3] * .45 + g * .55) * np.array([.60, .64, .72]); t = Image.fromarray(q.astype(np.uint8), "RGBA")      # out here only the sky lights the roof
            W_, H_ = round(w / 52 * k), round(h / 52 / c * vs); im.alpha_composite(t.resize((W_, H_), Image.LANCZOS), (max(0, round(x * k - W_ / 2)), max(0, round((9.9 - y) * vs - H_ / 2 - (3.3 * .149 * vs if pre == "canopy" else 0)))))
    im.convert("RGB").save(f); return f
def elevated(b):
    st = painted_steel("elgirder", "#7f6f42", .55, True, .55); dk = painted_steel("elunder", "#5a5136", .7, False, .6); tie = mat("tie", lambda n: snowed(n, n.mix(n.noise(1, 6, .7, n.stretch(9, 1.2, 9)), "#54463a", "#2a221c"), .9, .74, None, 0, .3, 2.2)); tie2 = mat("tie2", lambda n: snowed(n, n.mix(n.noise(1, 6, .7, n.stretch(9, 1.2, 9)), "#5d4a38", "#30251c"), .9, .86, None, 0, .3, 2.2)); snt = snow_mat("tracksnow", .45, "#b9c1cc"); rail = plain("railhead", "#8d8a86", .3, .9); T0, T1 = OY + 3.84, OY + 6.48; far = (OY + 7.5, OY + 10.1); before = set(bpy.data.objects)
    def span(x0, x1, over):
        q = Batch("el_over" if over else "el"); tracks = [far] if x1 <= OX + PL + .01 and x0 >= 6.4 else [(T0, T1), far]
        for a, c in tracks:
            m = (a + c) / 2; x = x0
            while x < x1 - .05:
                t = srnd("tie", round(x, 1), round(a)); j = t.uniform(-.10, .10); q.box(x, m - 1.35 + j + (.25 if t.random() < .06 else 0), Z - .35, x + t.uniform(.20, .26), m + 1.35 + j, Z - .17, tie if t.random() < .7 else tie2); x += t.uniform(.48, .56)
                if t.random() < .10: ln = t.uniform(.8, 3.2); u = m + t.choice((-1.02, 0, 1.02)); grid("tracksnow", frange(x, min(x1, x + ln), int(ln * 7) + 3), frange(u - .34, u + .34, 7), lambda p, c, x=x, u=u, ln=ln: Z - .19 + .20 * max(0, 1 - ((c - u) / .34) ** 2) * max(0, 1 - (2 * (p - x) / ln - 1) ** 4) * (.5 + .8 * fbm(p * 1.3, c * 2, 3)), snt)["over"] = 1 if over else 0
            for s in (-1, 1): q.ibeam((x0, m + s * .74, Z - .09), (x1, m + s * .74, Z - .09), .11, .16, rail, .03); q.beam((x0, m + s * 1.22, Z - .10), (x1, m + s * 1.22, Z - .10), .16, .14, tie)
            for s in (-1, 1): q.box(x0, m + s * .78 - .10, Z - 1.45, x1, m + s * .78 + .10, Z - .36, dk)
        y0 = tracks[0][0] - .75
        if tracks[0][0] == T0: q.box(x0, y0, Z - 1.35, x1, y0 + .06, Z - .25, st); q.box(x0, y0 - .14, Z - .28, x1, y0 + .20, Z - .22, st); q.box(x0, y0 - .14, Z - 1.38, x1, y0 + .20, Z - 1.32, st); [q.box(x, y0 - .05, Z - 1.32, x + .05, y0, Z - .26, st) for x in np.arange(x0 + .4, x1 - .1, 1.3)]; posts(q, (x0, y0 + .02), (x1, y0 + .02), galv(), 1.0, 1.3, Z - .2, .05, .02); q.box(x0, T0 - .55, Z - .24, x1, T0 - .12, Z - .19, tie)
        q.box(x0, T1 + .32, Z - .24, x1, far[0] - .32, Z - .18, oldwood())
        for o in q.done():
            if over: o["over"] = 1
    a, c = HALL - 9.6, HALL + 9.6; span(-4, 6.5, False); span(6.5, OX + PL, False); span(OX + PL, a, False); span(a, c, True); span(c, 196, False)
    # columns in pairs with lattice cross girders
    foot_ = stone("footing", "#4a4843"); 
    for x in list(np.arange(2.2, 150, 11.4)) + [HALL - 8.4, HALL + 8.4, 183]:
        y0 = OY + .5 if 6 < x < 47 else T0 - .6
        for y in (y0, far[1] - .4): b.box(x - .4, y - .4, 0, x + .4, y + .4, .5, foot_); b.ibeam((x, y, .4), (x, y, Z - 1.4), .38, .36, st, .035, (0, 1, 0))
        b.ibeam((x, y0 - .4, Z - 1.75), (x, far[1], Z - 1.75), .34, .7, st, .035)
        if not 13 < x < 29: [b.rod((x + s * .15, y0 + .1, Z - 2.8), (x + s * 1.3, y0 + .1, Z - 1.5), .06, st, 6) for s in (-1, 1)]
    # the platform itself: the picture from the intro on a slab, its girder, brackets and underside lamps
    f = deck_picture()
    def pic(n):
        t = image_tex(n, f, OX, OY - .6, 46, 10.5, True); e = n("ShaderNodeVectorMath", {"operation": "MULTIPLY"}, i0=t.outputs[0], i1=(1.25, 1.25, 1.25)).outputs[0]; return n("ShaderNodeEmission", Color=e, Strength=1.0)
    m = mat("deckpicture", pic); m.cycles.emission_sampling = "NONE"; o = Batch("platform"); o.quad([(OX, OY - .6, Z), (OX + PL, OY - .6, Z), (OX + PL, OY + 7.0, Z), (OX, OY + 7.0, Z)], m); o.done(); b.box(OX, OY - .3, Z - .25, OX + PL, OY + 3.7, Z - .02, dk); y = OY - .45
    b.box(OX, y, Z - 1.15, OX + PL, y + .07, Z - .05, st); b.box(OX, y - .12, Z - 1.18, OX + PL, y + .18, Z - 1.10, st); b.box(OX, y - .12, Z - .10, OX + PL, y + .18, Z - .02, st); [b.box(x, y - .05, Z - 1.1, x + .06, y, Z - .1, st) for x in np.arange(OX + .5, OX + PL, 1.15)]
    sg = plain("stationsign", "#12324a", .4); b.box(18.2, y - .16, Z - 1.12, 25.4, y - .10, Z - .08, sg); sign("GANT YARD", 21.8, y - .18, Z - .98, .95, glow("signwhite", "#dff0ff", 1.7), 90, "label", .06)
def station_stairs(b):
    """down from the platform: a hidden flight, a landing, then the flight he comes off, foot at STAIRS"""
    st, wd, ir = painted_steel("elgirder", "#7f6f42", .55, True, .55), mat("tread", lambda n: snowed(n, n.mix(n.noise(1, 5, .6, n.stretch(2, 9, 9)), "#54483a", "#2d261f"), .8, .86)), painted_steel("stairrail", "#8f8a6a", .4, True, .5); fx, fy = D.STAIRS; x1, x0, y0, y1, zt = fx - .7, 7.6, fy - .75, fy + .75, 3.35; n = 19
    for i in range(n): a = x1 - (x1 - x0) * (i + 1) / n; b.box(a, y0, .15 + (zt - .15) * (i + 1) / n - .06, a + (x1 - x0) / n + .03, y1, .15 + (zt - .15) * (i + 1) / n, wd); b.box(a + (x1 - x0) / n - .02, y0, .15 + (zt - .15) * (i + 1) / n - .055, a + (x1 - x0) / n + .035, y1, .15 + (zt - .15) * (i + 1) / n + .012, plain("nosing", "#a07f22", .6))
    for y in (y0, y1): b.beam((x1, y, .15), (x0, y, zt - .1), .07, .28, st); posts(b, (x1, y, .15), (x0, y, zt), ir, .98, .30, 0, .07, .014); b.rod((x1 + .05, y, .15), (x1 + .05, y, 1.3), .06, ir, 10)
    b.box(x0 - 1.7, y0, zt - .15, x0, y1 + 1.9, zt, wd); [b.ibeam((x, y, .15), (x, y, zt - .1), .2, .2, st) for x in (x0 - 1.5, x0 - .2) for y in (y0 + .1, y1 + 1.6)]; posts(b, (x0 - 1.7, y0), (x0, y0), ir, 1.0, .3, zt, .07, .014); posts(b, (x0 - 1.7, y0), (x0 - 1.7, y1 + 1.9), ir, 1.0, .3, zt, .07, .014)
    solid(x0 - 1.8, y0 - .1, x1 + .1, y1 + .12); m = glow("stairlamp", "#ffd9a0", 10); b.box(x1 - .3, y1 + .2, 2.7, x1 + .1, y1 + .36, 2.85, m); b.rod((x1 - .1, y1 + .28, .15), (x1 - .1, y1 + .28, 2.7), .04, ir, 8); area((x1 - .1, y1 + .1, 2.65), (x1 + .6, fy - .4, 0), .5, 95, kelvin(3000)); solid(x1 - .3, y1 + .12, x1 + .1, y1 + .4)
def gant_north(b):
    y = 27.1; cream = ("#8f8468", "#756b52")
    # station house under the platform
    shopfront(b, 14.6, 28.4, y, 4.3, 1, "", cream, None, "open", 8, door="l", snow=.1, glasscol="#ffe2b4", power=.8); [b.box(x - .9, y - .06, .15, x - .1, y - .02, 2.9, plain("stationdoor", "#2f4a42", .4)) for x in (19.2, 22.4)]; tl = plain("stationtile", "#a39a80", .4); b.box(14.8, y - .05, 3.4, 28.2, y, 4.2, tl); [b.box(x - .12, y - .10, 0, x + .12, y, 4.3, tl) for x in (14.9, 18.2, 21.5, 24.8, 28.1)]
    m = painted_steel("gatebars", "#3b4348", .3, False); [b.box(16.2 + i * .16, y - .09, .15, 16.24 + i * .16, y - .05, 2.6, m) for i in range(20)]; solid(14.4, y, 28.6, 38); foot(14.6, y, 28.4, 35)
    lot = surface("lot", "lot", "#24221f", "#17161a"); G = lambda x0, x1, y0, y1, m_=lot: b.quad([(x0, y0, .156), (x1, y0, .156), (x1, y1, .156), (x0, y1, .156)], m_); G(-6, 14.6, y, 40); chain(b, [(-2, y + .1), (4.8, y + .1)], 1.8, barbed=True); chain(b, [(4.8, y + 1.2), (14.5, y + 1.2)], 1.8); dumpster(b, 11.8, y + 2.6, 0, "#28323d"); solid(-4, y, 14.6, 38)
    G(28.4, 42, y, 40); chain(b, [(28.5, y + .15), (41.9, y + .15)], 1.8, barbed=True); solid(28.4, y, 42, 38); [tyres(b, 30.4 + i * .8, y + 1.2 + (i % 2) * .5, .15, 3 + i % 2) for i in range(3)]; parked("suv", "#50565c", .3, 37.4, y + 2.6, .15, 172, 77)
    # the row of shops
    foot(42.2, y, 152.9, 38); solid(42, y, 152.9, 38)
    shopfront(b, 42.2, 52.5, y, 4.2, 2, "NORTHLIGHT DINER", ("#4a5257", "#3a4146"), None, "open", 9, .74, "#ff5a3c", "r", .35, glasscol="#ffd29a", board_sign="#101a22"); xmas(42.6, y - .12, 52.1, 3.35, "mix", 5); b2 = b
    shopfront(b, 53.0, 60.0, y, 3.9, 3, "COIN LAUNDRY", ("#6a3a26", "#4e2a1c"), None, "lit", 9, .66, "#9fe0ff", "l", .6, glasscol="#d6ecff", board_sign="#0f2a3a", power=1.0)
    shopfront(b, 60.2, 66.8, y, 4.1, 4, "GANT LIQUORS", ("#5b2e20", "#3f2118"), None, "gate", 9, .62, "#c8a23a", "r", .7, board_sign="#3a1512")
    G(66.8, 79.6, y, 40); chain(b, [(66.9, y + .12), (79.5, y + .12)], 1.8, barbed=True); parked("sedan", "#7f7b6c", .9, 70.6, y + 2.8, .15, 8, 78); parked("crossover", "#3e4a33", .9, 76.4, y + 3.0, .15, 188, 79); sgn = plain("signwood", "#c9c2a6", .7); b.box(71.8, y + .04, .9, 74.6, y + .08, 1.75, sgn); sign("NO DUMPING", 73.2, y + .02, 1.1, .42, plain("blackpaint", "#15100c", .7))
    shopfront(b, 79.8, 88.0, y, 4.4, 5, "OSTROW PAWN", ("#87652e", "#6a4e24"), None, "lit", 9, .74, "#ffd04a", "r", .5, glasscol="#ffcf8a", board_sign="#20160c", power=.8)
    shopfront(b, 88.2, 95.0, y, 3.8, 6, "FOR LEASE", ("#4b4038", "#383029"), None, "board", 9, .6, "#8d3a2a", "l", .85, board_sign="#a59c84")
    shopfront(b, 95.4, 104.2, y, 4.0, 7, "VALDEZ SHOE REPAIR", ("#5b2e20", "#3f2118"), ("#1f3b2d", None), "dark", 9, .60, "#d8c79a", "r", .6)
    m = shopfront(b, 104.6, 118.4, y, 4.6, 8, "SOLANA CAB CO.", ("#6e6a62", "#57534c"), None, "gate", 9, .74, "#e0b22c", "r", .4, board_sign="#141414"); gl = curtain("garage_in", "#ffc67a", 1.6, .6); b.box(105.4, y - .03, .15, 108.8, y + .03, 3.4, gl); area((107.1, y - .3, 2.4), (107.1, y - 4, 0), 3.2, 130, kelvin(3000), 1.4); b.box(108.9, y - .06, .1, 109.1, y + .02, 3.6, stone("trim#8d8778", "#8d8778"))
    G(118.4, 131.8, y, 40); ch = plain("char", "#1a100b", .9); b.rod((125.2, 30.6, .15), (125.2, 30.6, 1.0), .30, painted_steel("drum", "#4a2f22", .9, False), 20); b.rod((125.2, 30.6, 1.0), (125.2, 30.6, 1.03), .27, glow("fire", "#ff7a1c", 16), 16); point((125.2, 30.6, 1.6), 150, srgb("#ff8a2a"), .25); chain(b, [(118.5, y + .12), (122.4, y + .12)], 1.6); chain(b, [(127.6, y + .12), (131.7, y + .12)], 1.6)
    crate = oldwood(); [b.box(x, yy, .15, x + .5, yy + .45, .6, crate) for x, yy in ((123.7, 30.2), (126.3, 31.2), (124.8, 32.0))]; b.box(128.2, 30.2, .15, 130.6, 31.4, .55, plain("mattress", "#6b6658", .95)); t = mat("tentblue", lambda n: snowed(n, "#24486a", .6, .95)); b._add(t, [(119.4, 29.8, .15), (122.2, 29.8, .15), (122.2, 32.0, .15), (119.4, 32.0, .15), (119.4, 30.9, 1.5), (122.2, 30.9, 1.5)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)])
    shopfront(b, 132.0, 140.2, y, 4.0, 9, "MIRA'S WIGS", ("#7a4030", "#5a2c20"), ("#5c1a42", None), "dark", 9, .74, "#f3dfe8", "l", .55)
    shopfront(b, 140.5, 152.6, y, 4.5, 10, "KOWAL HARDWARE", ("#7c3a22", "#5a2818"), None, "lit", 9, .86, "#ffe0a0", "r", .5, glasscol="#ffca86", board_sign="#5e1a12", power=.7)
    G(171.1, 196, y, 40); chain(b, [(171.2, y + .15), (190, y + .15)], 1.8, barbed=True); solid(171.1, y, 190, 38); salt = snow_mat("saltpile", .2, "#b9b3a4"); mound(180.5, 30.4, 3.2, 2.4, salt, 1.3, .9); [jersey(b, 173.4 + i * 3.2, 29.0, 175.9 + i * 3.2, 29.0) for i in range(3)]
def gant_south(b):
    """fronts face away: what shows is roofs, yards and what is parked in them. Every roof edge is drawn at the sidewalk"""
    lot = surface("lot", "lot", "", ""); G = lambda x0, x1, y0, y1: b.quad([(x0, y0, .156), (x1, y0, .156), (x1, y1, .156), (x0, y1, .156)], lot); e = 8.9
    flatroof(b, -4, 31.4, -8, e - 7 * TAN, 7, 101, ("#6e6a62", "#57534c"), "#8d8778", .38, "#23262a", "sheet", .5, 0); L_ = plain("roofletters", "#b9bec4", .7); o = sign("BOREAL ICE", 13.6, 1.2, 7.12, 4.2, mat("roofpaint", lambda n: n("ShaderNodeMixShader", Fac=n.ramp(n.noise(1.1, 8, .7), [(.36, 0.0), (.50, .95)]), i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n.bsdf(Base_Color="#d8492a", Roughness=.7).outputs[0])), 0, "label", .3)
    for i, x in enumerate((2.0, 26.6)): rtu(b, x, 5.0 - i, 7.05, 3.4, 2.2, 1.5, 2, i); b.box(x - .4, 2.2 - i, 7.05, x + .4, 4.2 - i, 7.6, galv())
    pipe(b, 23.2, 5.2, 7.05, 1.4, .22, True); solid(-4, -4, 31.6, e); foot(0, 0, 31.4, 7)
    G(31.6, 44.8, -6, e); dk = plain("trailerside", "#a9adb0", .5)
    for x, y0, c in ((34.8, -3.2, "#b9bcbd"), (41.6, -5.0, "#8f3324")): m = mat("box" + c, lambda n, c=c: snowed(n, n.mix(n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", n("ShaderNodeSeparateXYZ", Vector=n.pos()).outputs["Y"], .6)), .06), c, "#2a2a2a"), .5, .80)); b.box(x - 1.25, y0, 1.2, x + 1.25, y0 + 9.4, 3.9, m); [b.rod((x + s * .95, y0 + 1.4, .55), (x + s * 1.2, y0 + 1.4, .55), .5, plain("tyre", "#0a0a0b", .9), 18) for s in (-1, 1)]; b.box(x - 1.2, y0 + 9.38, 1.25, x + 1.2, y0 + 9.44, 3.8, dk)
    chain(b, [(31.8, e - .1), (32.8, e - .1)], 1.8); chain(b, [(36.8, e - .1), (39.4, e - .1)], 1.8); chain(b, [(44.0, e - .1), (44.8, e - .1)], 1.8); chain(b, [(33.0, e - .1), (36.6, e + -2.8)], 1.8); solid(31.6, 5, 44.8, e)
    m = flatroof(b, 45.2, 57.4, -6, e - 5.4 * TAN, 5.4, 102, ("#5b2e20", "#3f2118"), "#a59b86", .62, "#17171a", "tar", .7, 7); solid(45, -4, 57.6, e); foot(45.2, 0, 57.4, 7.1); skylight(b, 51.2, 3.2, 5.45, 4.2, 1.9, True, 7)
    flatroof(b, 57.8, 69.0, -6, e - 8.4 * TAN, 8.4, 103, ("#7a6034", "#5e4826"), "#8d8778", .5, "#202024", "tar", .9, 6); tank(b, 65.6, .8, 8.45); solid(57.6, -4, 69.2, e); foot(57.8, 0, 69, 6.2)
    G(69.2, 89, -6, e); hut = plain("hut", "#7d2f22", .6); b.box(84.2, 2.2, .15, 87.8, 5.2, 2.7, hut); b.quad([(83.9, 1.9, 2.72), (88.1, 1.9, 2.72), (88.1, 5.5, 2.72), (83.9, 5.5, 2.72)], roofing("hutroof", "#2a2a2c", .8, .8)); area((86, 6.2, 2.4), (85.4, 8, 0), 1, 60, kelvin(4000))
    for i, (k, c, x, y, a) in enumerate((("sedan", "#9b9a92", 77.6, 6.0, 92), ("suv", "#702018", 80.2, 5.7, 88), ("crossover", "#233a5a", 82.4, 0.6, 180), ("sedan", "#c4a13a", 71.4, 1.2, 84), ("muscle", "#2e2e30", 77.2, .4, 94))): parked(k, c, .38, x, y, .15, a, 200 + i)
    [tyres(b, 87 + (i % 3) * .75, 7.2 - (i // 3) * .75, .15, 2 + (i * 7) % 4) for i in range(7)]; chain(b, [(69.4, e - .1), (70.6, e - .1)], 1.8, barbed=True); chain(b, [(75.2, e - .1), (88.8, e - .1)], 1.8, barbed=True); chain(b, [(70.7, e - .1), (75.1, e - .1)], 1.8, barbed=True); solid(69.2, e - .3, 89, e); mound(75.2, 7.0, 1.3, .9, snow_mat("plowed", .62, "#c9d0d9"))
    for i in range(9): x = 70 + i * 2.2; b.rod((x, e - .4, 4.2), (x + 2.2, e - .4, 4.2 - .0), .012, iron(), 4); b.box(x - .06, e - .46, 4.0, x + .06, e - .34, 4.18, glow("yardbulb", "#ffd694", 5))
    flatroof(b, 89.3, 103.8, -6, e - 4.8 * TAN, 4.8, 104, ("#4b4038", "#383029"), "#8d8778", .55, "#1b1b1e", "tar", .6, 5); b.rod((97.2, 4.8, 4.8), (97.2, 4.8, 6.6), .34, galv(), 18); rtu(b, 93.4, 3.4, 4.85, 2.6, 1.7, 1.2, 1, 3); sign("OSKAR'S TAP", 97.0, 6.3, 6.45, 1.25, glow("tapneon", "#ff4a2a", 3.0), 40, "label", .05); [b.rod((x, 6.4, 4.8), (x, 6.4, 6.4), .04, iron(), 6) for x in (92.4, 94.8, 97.2, 99.6, 101.8)]; solid(89, -4, 104, e); foot(89.3, 0, 103.8, 7.3)
    G(104, 120.8, -6, e); chain(b, [(108.5, e - .1), (120.7, e - .1)], 1.2); fnd = stone("oldfoundation", "#6a665d"); [b.box(*q, fnd) for q in ((111.4, .8, .1, 118.6, 1.2, .6), (111.4, .8, .1, 111.8, 6.6, .5), (118.2, 2.4, .1, 118.6, 6.6, .7), (113.6, 6.2, .1, 118.6, 6.6, .45))]; b.box(105.0, 1.6, .15, 107.4, 3.0, .5, plain("sofa", "#5a3a34", .95)); b.box(105.0, 2.7, .15, 107.4, 3.1, .95, plain("sofa", "#5a3a34", .95)); tree(109.2, 3.2, 8, 41, 1.0); solid(104, e - .3, 120.8, e)
    flatroof(b, 121.2, 134.6, -6, e - 4.6 * TAN, 4.6, 105, ("#6e6a62", "#57534c"), "#8d8778", .48, "#22262a", "sheet", .5, 0); pipe(b, 122.2, 5.6, 4.65, .8, .1, True); pipe(b, 133.6, 1.2, 4.65, .6, .07); [skylight(b, 124.4 + i * 3.6, 2.6, 4.65, 2.2, 2.6, i == 1, 4) for i in range(3)]; solid(121, -4, 134.8, e); foot(121.2, 0, 134.6, 7.4)
    flatroof(b, 135.0, 152.9, -6, e - 10.6 * TAN, 10.6, 106, ("#6a3524", "#4a2418"), "#b0a690", .52, "#18181b", "tar", 1.0, 9); b.box(141.6, -6, 10.7, 146.2, .2, 10.8, plain("hole", "#030303", 1)); parapet(b, 141.4, -6, 146.4, .4, 10.65, .55, bricks("blk_#6a3524#4a2418", "#6a3524", "#4a2418"), stone("trim#b0a690", "#b0a690"), .28); solid(134.8, -4, 152.9, e); foot(135, 0, 152.9, 5.5)
    G(171.1, 196, -6, e); flatroof(b, 173.6, 188, -6, e - 1.4 - 4.2 * TAN, 4.2, 107, ("#9a9484", "#7d7768"), "#c9c5b8", .5, "#24272b", "sheet", .5, 4); sign("CAR WASH", 180.8, 4.6, 4.7, 1.5, glow("washletters", "#58b4dc", .55), 35, "label", .08); solid(171.1, -4, 190, e); foot(173.6, 0, 188, 6.1); chain(b, [(171.3, e - .1), (190, e - .1)], 1.2)
def barrel(b, x0, x1, y0, y1, h, rise, seed, wall, snow=.5):
    """bowstring-truss hall: a curved roof between two parapet walls"""
    m = bricks("blk_%s%s" % wall, *wall); b.box(x0, y0, 0, x1, y1, h, m); n = 18; cx, hw = (x0 + x1) / 2, (x1 - x0) / 2 - .3; r = roofing("barrel%d" % seed, "#1f2024", snow, .4, "tar", ofs=seed); p = [(cx + hw * math.sin(a), h + rise * (math.cos(a) - math.cos(1.1)) / (1 - math.cos(1.1))) for a in [-1.1 + 2.2 * i / n for i in range(n + 1)]]; s = hw / (hw * math.sin(1.1)); p = [(cx + (x - cx) * s, z) for x, z in p]
    b._add(r, [(x, y, z) for y in (y0 + .3, y1 - .3) for x, z in p], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]); st = stone("trim#8d8778", "#8d8778")
    for y in (y0, y1 - .3):
        prism_xz(b, [(x0, h), (x1, h), (x1, h + .5), (cx + hw * .62, h + rise * .8 + .35), (cx + hw * .3, h + rise + .5), (cx - hw * .3, h + rise + .5), (cx - hw * .62, h + rise * .8 + .35), (x0, h + .5)], y, y + .3, m)
        for a, c in zip([(x0, h + .5), (cx - hw * .62, h + rise * .8 + .35), (cx - hw * .3, h + rise + .5), (cx + hw * .3, h + rise + .5), (cx + hw * .62, h + rise * .8 + .35)], [(cx - hw * .62, h + rise * .8 + .35), (cx - hw * .3, h + rise + .5), (cx + hw * .3, h + rise + .5), (cx + hw * .62, h + rise * .8 + .35), (x1, h + .5)]): b.beam((a[0], y + .15, a[1] + .04), (c[0], y + .15, c[1] + .04), .42, .10, st)
def prism_xz(b, pts, y0, y1, m): n = len(pts); b._add(m, [(x, y, z) for y in (y0, y1) for x, z in pts], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)])
def southwall(b, x0, x1, y, z0, h, seed, cols, floors, lit=.3, boarded=.1, w=1.05):
    """rows of windows on the south side of a walk-up"""
    rr = srnd("south", seed); st = stone("trim#8d8778", "#8d8778"); wh = white(); fh = (h - z0) / floors
    for f in range(floors):
        for c in range(cols): window(b, x0 + (x1 - x0) * (c + .5) / cols, z0 + f * fh + .75, w, 1.6, y, board() if rr.random() < boarded else glasses(rr, lit), st, wh)
def mural(b, x0, x1, y, z0, z1):
    """a painted wall: the lake at dawn with a train on the horizon, flaking off the brick"""
    W_, H_ = 900, 420; i = Image.new("RGB", (W_, H_)); d = ImageDraw.Draw(i)
    for r in range(H_): t = r / H_; c = [int(a + (e - a) * min(1, t * 1.5)) for a, e in zip((22, 40, 84), (232, 120, 60))] if t < .62 else [int(a + (e - a) * (t - .62) / .38) for a, e in zip((196, 92, 58), (18, 44, 70))]; d.line([(0, r), (W_, r)], fill=tuple(c))
    d.ellipse([560, 130, 740, 310], fill=(250, 196, 92)); d.rectangle([0, 262, W_, 420], fill=(24, 58, 84)); [d.polygon([(560 + k * 9, 270 + k * 17), (740 - k * 9, 270 + k * 17), (725 - k * 9, 277 + k * 17), (575 + k * 9, 277 + k * 17)], fill=(240, 170, 84)) for k in range(9)]; rr = srnd("mural")
    x = 0
    while x < W_: w = rr.randint(26, 60); h = rr.randint(30, 120) if x < 420 else rr.randint(10, 40); d.rectangle([x, 262 - h, x + w, 262], fill=(20, 24, 44)); [d.rectangle([x + 5 + a * 9, 262 - h + 8 + c * 14, x + 9 + a * 9, 262 - h + 14 + c * 14], fill=(250, 210, 120)) for a in range((w - 8) // 9) for c in range(max(0, (h - 10) // 14)) if rr.random() < .5]; x += w
    d.polygon([(60, 420), (150, 210), (250, 150), (340, 180), (400, 300), (420, 420)], fill=(120, 58, 40)); d.ellipse([190, 110, 320, 260], fill=(142, 72, 50)); d.pieslice([170, 90, 340, 260], 180, 370, fill=(26, 34, 40)); d.ellipse([228, 176, 250, 188], fill=(20, 12, 10)); d.ellipse([276, 180, 296, 192], fill=(20, 12, 10)); [d.line([(420 + k * 22, 300 + 12 * math.sin(k)), (450 + k * 22, 300 + 12 * math.sin(k + 1))], fill=(236, 226, 200), width=5) for k in range(20)]
    f = os.path.join(CACHE, "d_mural.png"); i.filter(ImageFilter.GaussianBlur(1.2)).save(f)
    def g(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); u = n.math("DIVIDE", n.math("SUBTRACT", q.outputs["X"], x0), x1 - x0); v = n.math("DIVIDE", n.math("SUBTRACT", q.outputs["Z"], z0), z1 - z0); t = n("ShaderNodeTexImage", {"image": bpy.data.images.load(f, check_existing=True), "extension": "EXTEND"}, Vector=n("ShaderNodeCombineXYZ", X=u, Y=v).outputs[0]); return n.bsdf(Base_Color=n.mix(n.ramp(n.noise(2.2, 8, .72), [(.55, 0.0), (.60, .85)]), t.outputs[0], "#3a2018"), Roughness=.8)
    b.quad([(x0, y - .02, z0), (x1, y - .02, z0), (x1, y - .02, z1), (x0, y - .02, z1)], mat("mural", g))
def halloran(b):
    lot = surface("lot", "lot", "", ""); G = lambda x0, x1, y0, y1: b.quad([(x0, y0, .156), (x1, y0, .156), (x1, y1, .156), (x0, y1, .156)], lot)
    # west side
    barrel(b, 128, 152.9, 39.2, 50.6, 5.2, 2.6, 120, ("#6a4a34", "#4e3626"), .5); solid(128, 38, 152.9, 52.4); foot(128, 39, 152.9, 50.6); [turbine(b, 140.4, 42 + i * 3.4, 7.7) for i in range(3)]; [b.box(134 + i * .9, 39.12, .6, 134.7 + i * .9, 39.2, 3.6, plain("rolldoor", "#4f565b", .6)) for i in range(6)]
    G(124, 152.9, 52, 62); chain(b, [(152.8, 52.4), (152.8, 53.6)], 1.6); chain(b, [(152.8, 58.6), (152.8, 61.2)], 1.6); chain(b, [(152.8, 53.7), (149.4, 53.9)], 1.6); solid(150.5, 52.4, 152.9, 61.4); hut = plain("kiosk", "#3f5a4e", .6); b.box(149.6, 58.8, .15, 151.6, 60.6, 2.5, hut); b.box(149.7, 58.76, 1.2, 151.5, 58.8, 2.1, window_glass("pane", "#10141c")); b.quad([(149.3, 58.5, 2.52), (151.9, 58.5, 2.52), (151.9, 60.9, 2.52), (149.3, 60.9, 2.52)], roofing("hutroof", "#2a2a2c", .8, .8))
    for i, (k, c, x, y, a) in enumerate((("sedan", "#5d6b78", 146.0, 59.4, 92), ("crossover", "#8c2d1f", 142.6, 59.2, 88), ("suv", "#2a2c30", 139.0, 59.3, 91), ("sedan", "#d2cdbb", 141.0, 53.4, 270))): parked(k, c, .42, x, y, .15, a, 220 + i)
    w1 = ("#6a3524", "#4a2418"); flatroof(b, 134.2, 152.9, 62.0, 71.6, 9.6, 121, w1, "#a89f8c", .5, "#18181b", "tar", .9, 9); mural(b, 142.4, 152.3, 62.0, .8, 8.6); southwall(b, 134.4, 142, 62.0, .9, 9.6, 121, 3, 3, .45); solid(134, 61.4, 152.9, 75); foot(134.2, 62, 152.9, 71.6)
    flatroof(b, 137.6, 152.9, 75.8, 83.2, 6.4, 122, ("#7a6034", "#5e4826"), "#a89f8c", .6, "#1c1c1f", "tar", .8, 7); southwall(b, 138, 152.6, 75.8, .9, 6.4, 122, 5, 2, .5); solid(134, 75, 152.9, 85.4); foot(137.6, 75.8, 152.9, 83.2); boards(b, 132, 137.4, 76.2, 1.8, oldwood())
    e = 98.9; barrel(b, 133.4, 152.9, 86.6, e - 7.9 * TAN, 5.4, 2.6, 123, ("#4b3226", "#2f211b"), .42); solid(133.2, 85.4, 152.9, e); foot(133.4, 86.6, 152.9, 96.3); nl = glow("laneneon", "#ff5a2a", 3.2); nl2 = glow("laneneon2", "#8fe0ff", 2.2); fr = iron(); sign("HALLORAN", 143.2, 91.8, 8.15, 1.9, nl, 32, "label", .1); sign("LANES", 143.2, 89.0, 8.0, 2.2, nl2, 32, "label", .22); [b.beam((x, 91.9, 7.2), (x, 91.9, 8.5), .06, .06, fr) for x in np.arange(138, 149, 1.7)]; area((143.2, 90, 9.6), (143.2, 90.6, 0), 8, 60, srgb("#ff8a5a"), 2)
    # east side: a tow yard, a walk-up, the alley, another walk-up, the gas station
    G(171.1, 196, 38, 47); chain(b, [(171.2, 38.2), (171.2, 46.2)], 1.9, barbed=True); solid(171.1, 38, 190, 60)
    for i, (k, c, x, y, a) in enumerate((("sedan", "#7a4a2a", 174.0, 41.2, 3), ("suv", "#9da0a2", 179.6, 41.0, 176), ("sedan", "#2b3a52", 185.4, 41.3, 2), ("crossover", "#6b6a63", 175.2, 44.0, 181), ("muscle", "#7a1d16", 181.0, 43.9, 4))): parked(k, c, .5, x, y, .15, a, 240 + i)
    w2 = ("#5b2e20", "#3f2118"); flatroof(b, 171.4, 190, 47.6, 60 - 9.0 * TAN, 9.0, 124, w2, "#a89f8c", .55, "#1b1b1e", "tar", .9, 8); southwall(b, 171.8, 189, 47.6, .9, 9.0, 124, 7, 3, .4); foot(171.4, 47.6, 190, 57)
    alley(b)
    flatroof(b, 171.4, 190, 65.3, 76.6, 9.6, 125, ("#7a3f26", "#58291a"), "#b0a690", .5, "#18181b", "tar", .9, 10); southwall(b, 176.6, 189.4, 65.3, 3.3, 9.6, 125, 5, 2, .35, .15); solid(171.1, 65.2, 190, 81); foot(171.4, 65.3, 190, 76.6); gs = mat("ghostsign", lambda n: n("ShaderNodeMixShader", Fac=n.ramp(n.noise(1.6, 8, .75), [(.33, .15), (.52, .85)]), i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n.bsdf(Base_Color="#b9ad92", Roughness=.9).outputs[0])); sign("SOLANA", 174.0, 65.26, 6.4, 1.5, gs, 90, "label", .06, .9); sign("COLD", 174.0, 65.26, 4.4, 1.9, gs, 90, "label", .06, .9); sign("BEER", 174.0, 65.26, 2.3, 1.9, gs, 90, "label", .06, .9); fire_escape(b, 177.6, 182.0, 65.3, (3.9, 6.9))
    boards(b, 171.4, 190, 81.0, 1.9, oldwood()); gas(b)
def alley(b):
    x0, y0, x1, y1 = D.ALLEY; m = surface("asphalt_alley", "lot", "#17181a", "#26272a"); b.quad([(168.0, y0 + .05, .157), (x1 + .4, y0 + .05, .157), (x1 + .4, y1 + .3, .157), (168.0, y1 + .3, .157)], m); b.box(x0 + .3, y0 + 2.46, .15, x1, y0 + 2.62, .1605, plain("drain", "#232426", .5)); lampm = glow("alleylamp", "#ffcf90", 9); rail = plain("alleydoor", "#2f4a3c", .5)
    for x, y, r in ((172.6, 61.6, .62), (178.4, 63.4, .42), (181.4, 61.5, .55)):
        g = srnd("puddle", x); w = [(g.uniform(.05, .20), g.uniform(0, 6.28)) for _ in range(5)]; k = lambda t: 1 + sum(a * math.sin((i + 2) * t + p) for i, (a, p) in enumerate(w)); b._add(plain("puddle", "#14161a", .10), [(x + 1.7 * r * k(t) * math.cos(t), y + r * k(t) * math.sin(t), .163) for t in [math.tau * i / 60 for i in range(60)]], [tuple(range(60))])
    dumpster(b, 174.6, y1 - .55, 0, "#1e3b2c", .15, True); solid(173.6, y1 - 1.15, 175.6, y1 + .2); dumpster(b, 180.6, y1 - .55, 0, "#23384f"); solid(179.6, y1 - 1.15, 181.6, y1 + .2); [bin_(b, 182.5 + i * .7, y1 - .4) for i in range(2)]; solid(182.1, y1 - .85, 183.6, y1 + .2)
    b.box(177.4, y1 + .20, .15, 178.5, y1 + .28, 2.35, rail); b.box(177.7, y1 + .02, 2.75, 178.2, y1 + .28, 2.95, lampm); area((177.95, y1 - .1, 2.7), (177.6, y1 - 2.2, 0), .5, 130, kelvin(2600)); area((171.9, y1 + .1, 5.2), (171.2, y1 - 3, 0), .4, 120, kelvin(3200)); b.box(171.75, y1 - .1, 5.2, 172.05, y1 + .3, 5.32, lampm)
    [b.box(*q, plain("carton", "#8a6a44", .85), .03) for q in ((176.0, y1 - .5, .15, 176.6, y1, .55), (176.5, y1 - .85, .15, 177.0, y1 - .35, .5), (171.8, y1 - .3, .15, 172.4, y1 + .2, .6))]; [b.box(172.9 + i * .28, y1 - .5 - (i % 2) * .2, .15, 173.3 + i * .28, y1 - .1, .55, plain("bag0", "#0c0c0e", .3), .06) for i in range(2)]
    # the far end: a garage door in a brick wall, wires overhead kept off it
    b.box(x1, y0 - .5, 0, x1 + 8, y1 + .4, 3.2, bricks("side_0", "#4b3226", "#2f211b", "#3a332e", .7)); b.quad([(x1, y0 - .5, 3.22), (x1 + 8, y0 - .5, 3.22), (x1 + 8, y1 + .4, 3.22), (x1, y1 + .4, 3.22)], roofing("garageroof", "#1d1d20", .75, .5)); parapet(b, x1, y0 - .5, x1 + 8, y1 + .4, 3.2, .3, bricks("side_0", "", ""), stone("trim#8d8778", "#8d8778"), .22, "w"); solid(x1, y0, 190, y1 + .3); b.box(x1 - .25, y0 + .4, .15, x1, y0 + .9, 3.0, galv())
def gas(b):
    lot = surface("forecourt", "lot", "#3a3a39", "#2a2a2b"); y0, y1 = 81.2, 98.9; b.quad([(171.1, y0, .156), (196, y0, .156), (196, y1, .156), (171.1, y1, .156)], lot); wh = plain("canopywhite", "#cfd3d6", .4); rd = plain("canopyband", "#1f6a58", .4); cx0, cx1, cy0, cy1, z = 173.2, 183.4, 86.2, 93.2, 4.9
    b.box(cx0, cy0, z, cx1, cy1, z + .7, wh); b.box(cx0 - .03, cy0 - .04, z + .1, cx1 + .03, cy0, z + .5, glow("gasband", "#3fe0b0", 1.5)); b.quad([(cx0 + .15, cy0 + .15, z + .72), (cx1 - .15, cy0 + .15, z + .72), (cx1 - .15, cy1 - .15, z + .72), (cx0 + .15, cy1 - .15, z + .72)], roofing("canopyroof", "#3a3d40", .55, .5, "sheet")); [b.box(*q, wh) for q in ((cx0, cy0, z + .7, cx1, cy0 + .15, z + .9), (cx0, cy1 - .15, z + .7, cx1, cy1, z + .9), (cx0, cy0, z + .7, cx0 + .15, cy1, z + .9), (cx1 - .15, cy0, z + .7, cx1, cy1, z + .9))]; sign("HERON", (cx0 + cx1) / 2, 88.4, z + .76, 2.3, glow("heron", "#54d8b2", .42), 0, "label", .12)
    for x in (cx0 + 2.4, cx1 - 2.4):
        b.box(x - .55, 87.0, .15, x + .55, 92.4, .30, stone("kerb", "#6f6d66", snow=False)); solid(x - .55, 87.0, x + .55, 92.4)
        for y in (88.0, 91.2): b.box(x - .3, y - .45, .3, x + .3, y + .45, 1.75, plain("pump", "#c9ccce", .35)); b.box(x - .31, y - .3, 1.2, x + .31, y + .3, 1.6, glow("pumpface", "#d9f2ff", 1.6))
    for x in (cx0 + 2.6, cx1 - 2.6):
        for y in (cy0 + 1.6, cy1 - 1.6): area((x, y, z - .05), (x, y, 0), 1.3, 210, kelvin(6000), .6)
    area((178.4, 85.2, 5.0), (178.4, 80.6, 0), 8, 70, kelvin(6000), .5); flatroof(b, 185.2, 196, 84, 95, 4.0, 126, ("#9a9484", "#7d7768"), "#c9c5b8", .5, "#24272b", "tar", .5, 4); solid(185, 81, 190, 97.4); solid(183.4, 97.2, 190, 98.9); solid(171.1, 80.9, 190, 81.3); foot(173.2, 86.2, 183.4, 93.2); foot(185.2, 84, 190, 95)
    pl = plain("pylon", "#1f6a58", .4); b.box(171.8, 96.4, .15, 172.2, 98.2, 4.2, pl); solid(171.7, 96.3, 172.3, 98.3); b.rod((184.2, 97.6, .15), (184.2, 97.6, .8), .3, plain("airbox", "#a3261a", .5), 12)
    parked("suv", "#c8cacb", .1, 178.3, 88.6, .15, 90, 260); solid(177.3, 86.2, 179.3, 91.1); bar_ = plain("bollard", "#c9a227", .5); [b.rod((184.6, 84.6 + i * 1.8, .15), (184.6, 84.6 + i * 1.8, 1.1), .09, bar_, 12) for i in range(6)]

# ------------------------------------------------------------------ Alder Street
N_WALKS = [6.7, 14.2, 34.6, 54.8, 64.0, 79.6, 93.4, 104.6, 119.6, 124.8]                 # front walks, north side; Ray's is at GATE
S_WALKS = [4.6, 13.6, 39.8, 48.4, 57.2, 75.6, 84.6, 97.6, 110.6, 128.4]
def alder_north(b):
    yard = surface("yard", "yard", "#2c2519", "#1d1812"); b.quad([(-6, FENCE, .156), (152.9, FENCE, .156), (152.9, 148, .156), (-6, 148, .156)], yard); sn = snow_mat("yardsnow", .2, "#d3dbe6")
    pave = surface("walk", "walk", "", ""); [b.quad([(x - .55, FENCE - .05, .159), (x + .55, FENCE - .05, .159), (x + .55, 123.2, .159), (x - .55, 123.2, .159)], pave) for x in N_WALKS]
    F = lambda x0, x1, y0, h, seed, **k: (foot(x0, y0, x1, 139), two_flat(b, x0, x1, y0, 139.5, h, seed, **k))[1]
    F(.2, 8.6, 126.0, 7.7, 11, wall=("#b28a48", "#93703a"), cap="#b8b09c", bay="l", porch="roof", lit=.5, roof_snow=.6); F(10.0, 18.6, 126.6, 7.9, 12, wall=("#7c2f1e", "#5c2015"), cap="#a89f8c", bay="r", bay_cap=True, porch="roof", lit=.55, roof_snow=.5, lights="mix")
    tin = ("#b9bcb8", "#7a1f1a"); awning(b, 15.0, 17.9, 125.6, 6.3, *tin, .8, .45); [b.rod((x, 118.6, .15), (x, 118.6, .75), .28, stone("planter", "#a9a698"), 16) for x in (11.4, 17.2)]
    # vacant: the house came down, the tree stayed
    tree(24.2, 122.8, 9.5, 21, 1.1, trunk=.30, white_=True); fnd = stone("oldfoundation", "#6a665d"); [b.box(*q, fnd) for q in ((20.2, 127.0, .1, 27.2, 127.4, .55), (20.2, 127.0, .1, 20.6, 136, .4), (26.8, 127.0, .1, 27.2, 133, .6))]; b.box(20.4, 119.4, .15, 22.4, 120.4, .4, plain("mattress", "#6b6658", .95)); tyres(b, 27.0, 119.6, .15, 2)
    # the one with the red X
    F(28.8, 36.8, 126.2, 7.8, 14, wall=("#4a2a22", "#331c17"), cap="#aaa189", bay="l", porch="balcony", boarded=.92, lit=0, roof_snow=.7); b.box(29.7, 125.06, 5.05, 31.3, 125.10, 6.35, plain("xplate", "#c4c0b4", .6)); xr = plain("xred", "#b3221a", .5); [b.beam((30.5 - .62, 125.03, 5.7 - s * .5), (30.5 + .62, 125.03, 5.7 + s * .5), .03, .15, xr, (0, 0, 1)) for s in (-1, 1)]
    ray(b)
    foot(48.8, 126.8, 56.6, 139); cottage(b, 48.8, 56.6, 126.8, 139, 4.5, 2.8, 16, "#5c7a76", "#d8d3c2", "#2a2524", .62, .8, lights="mix"); xm = plain("spruce", "#13291b", .9); [prism(b, [(50.0 + r * math.cos(math.tau * k / 9), 120.4 + r * math.sin(math.tau * k / 9)) for k in range(9)], z, z + .35, xm) for z, r in ((.2, .85), (.55, .70), (.9, .54), (1.25, .38), (1.6, .2))]; rr = srnd("lawn tree"); cs = ("#ff2a12", "#18d04a", "#2a6bff", "#ffb21c"); [b.box(px - .04, py - .04, pz, px + .04, py + .04, pz + .08, glow("bulb" + c, c, 9)) for c, px, py, pz in [(cs[i % 4], 50.0 + (1 - i / 34) * .9 * math.cos(i * 2.4), 120.4 + (1 - i / 34) * .9 * math.sin(i * 2.4), .55 + i / 34 * 1.4) for i in range(34)]]; point((50.0, 119.2, 1.4), 20, srgb("#ffa860"), .3)
    F(57.9, 66.2, 126.4, 7.8, 17, wall=("#8a4026", "#682c1a"), cap="#b3aa95", bay="l", porch="balcony", lit=.5, roof_snow=.45, lights="warm")
    # side lot with a car under a cover
    parked("sedan", "#8a8d90", .2, 69.4, 122.4, .15, 94, 270); cv = mat("carcover", lambda n: snowed(n, n.mix(n.noise(2, 6), "#5b6470", "#3b424c"), .7, .82, n.bump(n.noise(3, 6), .8, .06))); grid("cover", frange(68.3, 70.5, 24), frange(119.7, 125.1, 50), lambda x, y: .16 + (1.0 + .5 * math.exp(-((y - 122.1) / 1.15) ** 4)) * max(0, 1 - abs((x - 69.4) / 1.06) ** 6) ** .5 * max(0, 1 - abs((y - 122.4) / 2.66) ** 10) ** .5 + .03 * fbm(x * 3, y * 3), cv); G_ = surface("lot", "lot", "", ""); b.quad([(70.9, FENCE, .158), (77.2, FENCE, .158), (77.2, 140, .158), (70.9, 140, .158)], G_); b.box(70.6, 130.6, 0, 77.2, 137, 2.9, bricks("side_1", "#4b3226", "#2f211b", "#3a332e", .7)); b.box(71.4, 130.52, .15, 75.6, 130.6, 2.4, plain("rolldoor", "#4f565b", .6)); b.quad([(70.3, 130.3, 2.95), (77.4, 130.3, 2.95), (77.4, 137, 2.95), (70.3, 137, 2.95)], roofing("garageroof", "#1d1d20", .75, .5)); foot(70.6, 130.6, 77.2, 137)
    F(77.8, 86.4, 126.0, 7.6, 19, wall=("#b98f4e", "#9a7540"), cap="#c2baa6", bay="r", bay_cap=True, porch="roof", lit=.45, roof_snow=.65); F(87.4, 95.8, 126.6, 8.0, 20, wall=("#54302a", "#3c211d"), cap="#a89f8c", bay="l", porch="balcony", lit=.35, boarded=.2, roof_snow=.5)
    courtyard(b); foot(113.9, 126.4, 121.6, 139); cottage(b, 113.9, 121.6, 126.4, 139, 4.7, 2.9, 22, "#6d675c", "#8f8b80", "#231f1e", .5, 0, .85, tarp=True); F(122.8, 131.2, 125.8, 7.8, 23, wall=("#9a5a2c", "#7a4420"), cap="#b8b09c", bay="r", porch="balcony", lit=.6, roof_snow=.6, lights="red")
    # the neighbours' garden plot
    wb = oldwood()
    for i in range(3):
        for j in range(2): x, y = 132.8 + i * 2.7, 121.2 + j * 3.4; b.box(x, y, .1, x + 2.0, y + 2.2, .55, wb); snow_cap(x + .08, y + .08, x + 1.92, y + 2.12, .5, .16, sn)
    b.box(136.6, 128.6, .15, 139.6, 131, 2.3, plain("shed", "#5a6a4a", .8)); b.quad([(136.3, 128.3, 2.32), (139.9, 128.3, 2.32), (139.9, 131.2, 2.5), (136.3, 131.2, 2.5)], roofing("hutroof", "#2a2a2c", .8, .8)); [b.rod((134 + i * 1.1, 128, .15), (134.4 + i * 1.1, 128, 1.9), .025, wb, 5) for i in range(3)]; b.quad([(132.0, 127.2, .16), (136.0, 127.2, .16), (136.0, 127.25, 1.1), (132.0, 127.25, 1.1)], mesh_mat())
    # corner shop with flats above
    y = FENCE + .05; x0, x1, h = 141.6, 152.9, 8.2; shopfront(b, x0, x1, y, 4.0, 24, "DELMAR FOODS", ("#7c3a22", "#5a2818"), ("#7a1f16", None), "lit", 14, .86, "#fff0d0", "r", .5, glasscol="#ffdc9c", power=1.2); wl = ("#7c3a22", "#5a2818"); flatroof(b, x0, x1, y + .08, 133, h, 24, wl, "#b3aa95", .5, "#1a1a1d", "tar", .9, 7); southwall(b, x0 + .3, x1 - .3, y + .08, 4.1, h, 24, 4, 1, .7, 0, 1.2); solid(141.2, FENCE - .05, 152.9, 137); foot(x0, y, x1, 133)
    # fences along the sidewalk; the only open gate is Ray's
    gx = D.GATE[0]
    for a, c, kind in ((.0, 9.2, "c"), (9.4, 19.0, "i"), (19.2, 28.4, "x"), (28.5, 37.4, "c"), (47.6, 57.2, "w"), (57.4, 66.6, "i2"), (66.8, 77.4, "c2"), (77.5, 86.8, "c"), (87.0, 96.2, "x"), (113.4, 122.2, "x"), (122.4, 131.4, "w2"), (131.6, 141.2, "c")):
        if kind[0] == "c": chain(b, [(a, FENCE), (c, FENCE)], 1.2 if kind == "c" else 1.9, barbed=kind == "c2")
        elif kind[0] == "i": ironfence(b, (a + .3, FENCE, 0), (c - .3, FENCE, 0), 1.35, .15, 3.1, bricks("br_%d" % (12 if kind == "i" else 17), "#7c2f1e", "#5c2015"))
        elif kind[0] == "w": posts(b, (a, FENCE), (c, FENCE), white() if kind == "w" else painted_steel("greenfence", "#24503c", .3), .95, .15, .15, .07, .035)
        else: chain(b, [(a, FENCE), (a + (c - a) * .38, FENCE)], 1.2); chain(b, [(a + (c - a) * .62, FENCE), (c, FENCE)], 1.2)
    solid(-2, FENCE - .1, gx - 5.2, FENCE + .5); solid(gx + 5.2, FENCE - .1, 96.6, FENCE + .5); solid(112.6, FENCE - .1, 141.4, FENCE + .5)
    for x in (9.3, 19.1, 28.4, 57.3, 66.7, 77.4, 86.9, 122.3, 131.5): chain(b, [(x, FENCE), (x, 126)], 1.2, 2.9)
    for x0, y0, x1, y1, h, s in ((1, 118, 5.6, 125, .16, 1), (11, 119, 13.4, 124.6, .18, 2), (19.6, 118, 28, 134, .20, 3), (29.2, 118, 33.6, 125, .22, 4), (47.9, 118, 53.6, 124, .15, 5), (58, 118, 63, 125, .16, 6), (81, 118, 86.4, 125, .18, 7), (87.6, 118, 92.4, 125, .20, 8), (114, 118, 118.6, 124, .24, 9), (126, 118, 131, 124.6, .16, 10)): drift(x0, y0, x1, y1, .13, h, sn, s, .22, lambda x, y, q=(x0, y0, x1, y1): min(1, (x - q[0]) / .5, (q[2] - x) / .5, (y - q[1]) / .5, (q[3] - y) / .5))
def courtyard(b):
    """three storeys round a garden court"""
    w, cap = ("#6e3a2a", "#50281d"), "#b8b09c"; h = 10.2; st = stone("trim" + cap, cap)
    for i, (x0, x1, y0) in enumerate(((96.8, 102.2, 119.6), (107.2, 112.6, 119.6), (102.2, 107.2, 130.2))): flatroof(b, x0, x1, y0, 142, h, 130 + i, w, cap, .52, "#19191c", "tar", .9, 5, sides="nsew" if i < 2 else "s"); southwall(b, x0 + .3, x1 - .3, y0, .9, h, 130 + i, 2, 3, .55, 0, 1.25); [b.box(x0 - .05, y0 - .07, z, x1 + .05, y0 + .02, z + .22, st) for z in (.9, 3.9, 9.4)]; b.box(x0, y0 - .05, 0, x1, y0, .9, stone("base#8f897c", "#8f897c", snow=False)); foot(x0, y0, x1, 139)
    walk = surface("walk", "walk", "", ""); b.quad([(104.0, FENCE, .16), (105.4, FENCE, .16), (105.4, 130.2, .16), (104.0, 130.2, .16)], walk); hedge = mat("hedge", lambda n: snowed(n, n.mix(n.noise(14, 5), "#1d2415", "#0d110a"), .9, .6)); [b.box(x - .35, 118.4, .15, x + .35, 128.6, .85, hedge, .05) for x in (103.3, 106.1)]; b.box(103.7, 130.10, .9, 105.7, 130.2, 3.3, white()); b.box(104.0, 130.06, .9, 105.4, 130.12, 3.0, curtain("win_cream", "#ffd9a0", 1.0)); area((104.7, 129.8, 3.6), (104.7, 126, 0), .8, 60, kelvin(2800)); [b.box(103.7, 129.2 + i * .3 - .0, 0, 105.7, 130.2, .3 + i * .3, stone("base#8f897c", "#8f897c")) for i in range(3)]
    ironfence(b, (96.8, FENCE, 0), (112.6, FENCE, 0), 1.6, .15, 3.95, bricks("br_courtp", "#6e3a2a", "#50281d")); tree(105.0, 124.6, 5.0, 33, .8, trunk=.12); solid(96.6, FENCE - .3, 112.8, FENCE + .4); [b.rod((x, FENCE, 1.8), (x, FENCE, 2.05), .16, glow("gatelamp", "#ffe0a8", 6), 14) for x in (100.75, 108.65)]
def ray(b):
    """Ray's two-flat. The front door stands open with the hall light on; everything else about the house is dark"""
    x0, y0, x1, y1 = D.HOUSE; px0, py0, px1, py1 = D.PORCH; dx = D.DOOR[0]; h, z1 = 7.9, .9; f = 3.2; H = h + .8; w = ("#a8622f", "#874a22"); m = bricks("br_ray", *w); side = bricks("side_2", "#4b3226", "#2f211b", "#3a332e", .7); st = stone("trim#c2b9a4", "#c2b9a4"); wh = white(); bs = stone("base#9a9486", "#9a9486", snow=False); foot(x0, y0, x1, y1); y1 = 139.5; dw, dh = 1.15, 2.2; hx0, hx1 = dx - 1.0, dx + 1.0
    # walls round a real doorway and hall
    b.box(x0, y0, 0, x1, y1, z1 - .02, bs); b.box(x0, y0 - .05, 0, dx - 1.0, y0, z1, bs); b.box(dx + 1.0, y0 - .05, 0, x1, y0, z1, bs)
    for a, c, za, zb in ((x0, dx - dw / 2, z1, h), (dx + dw / 2, x1, z1, h), (dx - dw / 2, dx + dw / 2, z1 + dh, h)): b.box(a, y0, za, c, y0 + .34, zb, m)
    b.box(x0, y0 + .34, z1, hx0, y1, h, side); b.box(hx1, y0 + .34, z1, x1, y1, h, side); b.box(hx0, y0 + 6, z1, hx1, y1, h, side); b.box(hx0, y0 + .34, z1 + 2.9, hx1, y0 + 6, h, side); hall = plain("hallwall", "#c9a878", .8); b.box(hx0, y0 + .34, z1, hx0 + .03, y0 + 6, z1 + 2.9, hall); b.box(hx1 - .03, y0 + .34, z1, hx1, y0 + 6, z1 + 2.9, hall); b.box(hx0, y0 + .05, z1 - .02, hx1, y0 + 6, z1 + .01, plain("hallfloor", "#7a4a28", .35)); b.box(dx - .45, y0 + .5, z1 + .01, dx + .45, y0 + 4, z1 + .025, plain("runner", "#6e1c1a", .9))
    fr = plain("doorframe", "#d9d3c2", .5); [b.box(*q, fr) for q in ((dx - dw / 2 - .14, y0 - .06, z1, dx - dw / 2, y0 + .3, z1 + dh + .14), (dx + dw / 2, y0 - .06, z1, dx + dw / 2 + .14, y0 + .3, z1 + dh + .14), (dx - dw / 2 - .14, y0 - .06, z1 + dh, dx + dw / 2 + .14, y0 + .3, z1 + dh + .14))]
    leaf = plain("raydoor", "#7a1712", .45); a = math.radians(108); hinge = Vector((dx - dw / 2 + .02, y0 - .05, 0)); d = Vector((math.cos(math.radians(180 + 38)), math.sin(math.radians(180 + 38)), 0)); e = hinge + d * dw; b.beam((hinge.x, hinge.y, z1 + dh / 2), (e.x, e.y, z1 + dh / 2), .06, dh - .04, leaf); q = hinge + d * dw * .5; b.beam((q.x - d.x * .3, q.y - d.y * .3 - .04, z1 + 1.5), (q.x + d.x * .3, q.y + d.y * .3 - .04, z1 + 1.5), .03, .7, window_glass("pane", "#10141c"))
    # two narrow bays, one each side of the porch, up to the parapet
    dark = window_glass("pane", "#10141c"); amb = curtain("ray_up", "#ffa24a", .7)
    for s, (a0, a1) in ((-1, (x0 + .10, px0 - .12)), (1, (px1 + .12, x1 - .10))):
        o = .85; k = .55; ft = lambda g: [(a0 - g, y0 + .1), (a0 + k - g * .5, y0 - o - g), (a1 - k + g * .5, y0 - o - g), (a1 + g, y0 + .1)]; prism(b, ft(0), z1, H, m); prism(b, ft(.05), 0, z1, bs); [prism(b, ft(.09), z, z + .22, st) for z in (z1, z1 + f - .32, h - .55)]; prism(b, ft(.12), H, H + .13, st); cx = (a0 + a1) / 2
        for r in (0, 1): window(b, cx, z1 + r * f + .72, 1.05, 1.75, y0 - o, dark if (r, s) != (1, 1) else amb, st, wh)
        snow_cap(a0 + .3, y0 - o - .08, a1 - .3, y0 - .1, H + .12, .08, sn_(), .08)
    window(b, dx, z1 + f + .72, 1.5, 1.75, y0, dark, st, wh); b.box(px0 - .1, y0 - .06, h - .55, px1 + .1, y0 + .02, h - .33, st); b.box(px0 - .1, y0 - .06, z1 + f - .32, px1 + .1, y0 + .02, z1 + f - .10, st); g = px0
    while g < px1 - .1: b.box(g, y0 - .14, h - .02, g + .16, y0 + .02, h + .2, m); g += .34
    b.box(x0, y0, h, x1, y0 + .33, H + .15, m); b.box(dx - 1.5, y0, H, dx + 1.5, y0 + .33, H + .55, m); b.box(dx - 1.6, y0 - .08, H + .55, dx + 1.6, y0 + .42, H + .67, st); b.box(x0 - .05, y0 - .08, H + .15, x1 + .05, y0 + .40, H + .26, st); [(b.box(x - .34, y0 - .10, H, x + .34, y0 + .55, H + .55, m), b.box(x - .43, y0 - .19, H + .55, x + .43, y0 + .64, H + .68, st)) for x in (x0 + .34, x1 - .34)]
    parapet(b, x0, y0 + .2, x1, y1, h, .55, side, st, .25, "new"); b.quad([(x0, y0, h + .06), (x1, y0, h + .06), (x1, y1, h + .06), (x0, y1, h + .06)], roofing("roofray", "#1a1a1d", .55, .4, "tar", ofs=66)); chimney(b, 45.4, 131.6, h, 1.2, side, .9, .6, 2); dish(b, 39.4, 129.4, h + .06, 2.4); antenna(b, 41.0, 133.6, h, 2.2, .5); hatch(b, 43.0, 130.0, h + .06); pipe(b, 40.6, 131, h, .8, .09, True); pipe(b, 44.0, 134, h, .7, .07)
    # the porch: planks, two brick piers with stone caps, white rails, five steps. No roof over it, so the door shows
    fl = mat("porchplank", lambda n: snowed(n, n.mix(n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", n("ShaderNodeSeparateXYZ", Vector=n.pos()).outputs["X"], .14)), .07), n.mix(n.noise(1, 6, .7, n.stretch(9, 1.4, 9)), "#6a6660", "#46423d"), "#0c0b0a"), .7, .90)); b.box(px0, py0, z1 - .14, px1, py1, z1, fl); b.box(px0 + .05, py0 + .08, 0, px1 - .05, py0 + .16, z1 - .14, mat("lattice", lambda n: n.bsdf(Base_Color="#191512", Roughness=.9))); sw = 1.0; sy = py0 - 1.5
    for i in range(5): b.box(dx - sw, sy + i * .3, 0, dx + sw, py0 + .02, (i + 1) * z1 / 5 - .012, fl)
    for s in (-1, 1):
        x = dx + s * (sw + .04); xp = (px0 + .24) if s < 0 else (px1 - .24); b.box(xp - .24, py0, 0, xp + .24, py0 + .48, z1 + 1.15, m); b.box(xp - .31, py0 - .07, z1 + 1.15, xp + .31, py0 + .55, z1 + 1.27, st); b.rod((xp, py0 + .24, z1 + 1.27), (xp, py0 + .24, z1 + 1.33), .2, st, 16); posts(b, (min(x, xp - s * .24), py0 + .1), (max(x, xp - s * .24), py0 + .1), wh, .9, .15, z1); posts(b, (xp + s * .18, py0 + .5), (xp + s * .18, py1 - .02), wh, .9, .16, z1)
        b.beam((x, sy + .1, z1 * .15 + .92), (x, py0 + .02, z1 + .90), .08, .07, wh); [b.beam((x, sy + .1 + 1.4 * t, z1 * t + .08), (x, sy + .1 + 1.4 * t, z1 * t + .92), .045, .045, wh, (0, 1, 0)) for t in [k / 8 for k in range(9)]]; b.box(x - .08, sy, 0, x + .08, sy + .16, 1.18, wh); solid(x - .06, sy, x + .06, py0 + .1); solid(*sorted((x, px0 if s < 0 else px1)), py0 + .2) if False else solid(min(x, px0 if s < 0 else px1), py0, max(x, px0 if s < 0 else px1), py0 + .45); solid((px0 if s < 0 else px1 - .1), py0, (px0 + .1 if s < 0 else px1), py1)
    b.box(dx - .42, y0 - .75, z1, dx + .42, y0 - .2, z1 + .02, plain("doormat", "#2b2118", .95)); b.box(px1 - 1.25, py1 - .75, z1, px1 - .65, py1 - .2, z1 + .42, plain("chairgreen", "#2f5a44", .5)); b.box(px1 - 1.25, py1 - .25, z1, px1 - .65, py1 - .18, z1 + .85, plain("chairgreen", "#2f5a44", .5)); b.box(px0 + .5, py1 - .5, z1, px0 + .95, py1 - .1, z1 + .35, plain("milkcrate", "#8a2f22", .6))
    # light out of the hall, down the steps and over the snow
    warm = kelvin(2900); area((dx, y0 + 2.4, z1 + 2.5), (dx, y0 - 1.0, z1), .5, 250, warm); area((dx, y0 + 3.0, z1 + 1.6), (dx, y0 - 6, 0), .8, 230, warm, None, math.radians(70)); b.box(dx - .12, y0 + 2.0, z1 + 2.7, dx + .12, y0 + 2.3, z1 + 2.88, glow("hallbulb", "#ffd9a0", 10)); b.box(dx + 1.02, y0 - .16, z1 + 1.95, dx + 1.18, y0, z1 + 2.25, glow("porchlamp", "#ffcf90", 11)); area((dx + 1.1, y0 - .2, z1 + 1.9), (dx + .6, y0 - 1.8, z1), .25, 55, warm)
    # yard: gate hanging open, fence, what the snow has not covered
    gx = D.GATE[0]; chain(b, [(37.5, FENCE), (gx - .85, FENCE)], 1.2, 2.1); chain(b, [(gx + .85, FENCE), (47.5, FENCE)], 1.2, 2.1); chain(b, [(37.5, FENCE), (37.5, y0)], 1.2, 2.3); chain(b, [(47.5, FENCE), (47.5, y0)], 1.2, 2.3); g_ = galv(); [b.rod((gx + s * .85, FENCE, .1), (gx + s * .85, FENCE, 1.55), .05, g_, 10) for s in (-1, 1)]; chain(b, [(gx - .82, FENCE + .04), (gx - 1.25, FENCE + 1.35)], 1.1, 1.4, .2)
    solid(37.3, FENCE - .1, gx - .85, FENCE + .1); solid(gx + .85, FENCE - .1, 47.7, FENCE + .1); solid(37.3, FENCE, 37.6, y0); solid(47.4, FENCE, 47.7, y0); solid(37.3, y0 - .85, px0 - .02, 139.5); solid(px1 + .02, y0 - .85, 47.7, 139.5); solid(px0 - .1, y0, px1 + .1, 139.5); walk = surface("walk", "walk", "", ""); b.quad([(gx - .68, FENCE - .05, .160), (gx + .68, FENCE - .05, .160), (gx + .68, sy, .160), (gx - .68, sy, .160)], walk); sn = snow_mat("yardsnow", .2, "#d3dbe6")
    for q, s in (((37.8, 118.0, 41.5, 125.2), 31), ((43.6, 119.4, 47.2, 125.2), 32)): drift(*q, .12, .15, sn, s, .2, lambda x, y, q=q: min(1, max(0, min((x - q[0]) / .6, (q[2] - x) / .6, (y - q[1]) / .6, (q[3] - y) / .6))) * (.35 if math.hypot(x - 39.4, y - 120.4) < .9 else 1))
    [bin_(b, 46.6, 119.0 + i * .8, .15, c) for i, c in enumerate(("#22303c", "#2f5a8a"))]; solid(46.2, 118.6, 47.4, 120.3); bl = plain("wheelbike", "#0c0c0d", .8); [tube([(x + .33 * math.cos(t), 121.6 + .10 * math.sin(t) , .5 + .33 * math.sin(t)) for t in np.linspace(0, math.tau, 18)], .022, bl, "bike", False) for x in (38.5, 39.5)]; tube([(38.5, 121.6, .5), (38.9, 121.6, .95), (39.35, 121.6, .9), (39.5, 121.6, .5), (39.0, 121.6, .5), (38.9, 121.6, .95)], .02, plain("bikered", "#a02a1c", .5), "bike", False)
def alder_south(b):
    yard = surface("yard", "yard", "", ""); y1 = 98.9; b.quad([(-6, 80, .156), (152.9, 80, .156), (152.9, y1, .156), (-6, y1, .156)], yard); sn = snow_mat("yardsnow", .2, "#d3dbe6"); wd = oldwood(); wh = white()
    def back(x0, x1, n, h, seed, wall, snow, cx, cap="#a89f8c", kind="roof"):
        flatroof(b, x0, x1, 78, n, h, seed, wall, cap, snow, "#1b1b1e", "tar", .8, 8); foot(x0, 82, x1, n); z = .9; d = 2.3; b.box(cx - 1.7, n, .7, cx + 1.7, n + d, .9, wd)
        m = bricks("blk_%s%s" % wall, *wall); zr = 3.7; [(b.box(x - .22, n + d - .44, 0, x + .22, n + d, zr, m)) for x in (cx - 1.5, cx + 1.5)]; b.box(cx - 1.85, n, zr - .25, cx + 1.85, n + d + .1, zr, wh); b.quad([(cx - 1.85, n, zr + .01), (cx + 1.85, n, zr + .01), (cx + 1.85, n + d + .1, zr + .01), (cx - 1.85, n + d + .1, zr + .01)], roofing("porchroof%d" % (seed % 3), "#24262a", .7, .8))
        if kind == "balcony": posts(b, (cx - 1.7, n + d), (cx + 1.7, n + d), wh, .95, .17, zr); [posts(b, (x, n + .1), (x, n + d), wh, .95, .2, zr) for x in (cx - 1.75, cx + 1.75)]
        [b.box(cx - .8, n + d, 0, cx + .8, n + d + (4 - i) * .3, .9 * (i + 1) / 5, wd) for i in range(4)]; area((cx, n + d - .3, 3.3), (cx, n + d + 2.5, 0), .4, 26, kelvin(2700))
    back(-.4, 8.2, 91.4, 7.8, 141, ("#5b2e20", "#3f2118"), .6, 4.6); foot(9.4, 82, 17.6, 91.6); cottage(b, 9.4, 17.6, 80, 91.6, 4.5, 2.7, 142, "#7a5a48", roof="#2b2320", snow=.5, front="n")
    # ball court
    ct = surface("court", "lot", "#3b4a45", "#2c3733"); b.quad([(18.6, 80, .158), (34.6, 80, .158), (34.6, 98.7, .158), (18.6, 98.7, .158)], ct); wp = worn("white", "", 0); ln = lambda x0, y0, x1, y1_: b.quad([(x0, y0, .162), (x1, y0, .162), (x1, y1_, .162), (x0, y1_, .162)], mat("courtline", lambda n: n("ShaderNodeMixShader", Fac=n.ramp(n.noise(1.4, 7, .7), [(.42, 0.0), (.54, .8)]), i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n.bsdf(Base_Color="#b9bab2", Roughness=.6).outputs[0]))); [ln(*q) for q in ((19.6, 81, 19.68, 97.6), (33.5, 81, 33.58, 97.6), (19.6, 97.52, 33.58, 97.6), (24.6, 92.0, 24.68, 97.6), (28.5, 92.0, 28.58, 97.6), (24.6, 92.0, 28.58, 92.08))]
    pl = galv(); b.rod((26.6, 98.0, .15), (26.6, 98.0, 3.4), .08, pl, 10); b.beam((26.6, 98.0, 3.4), (26.6, 97.0, 3.6), .07, .07, pl); b.box(25.7, 96.95, 3.1, 27.5, 97.0, 4.2, plain("backboard", "#c4c7c8", .5)); [b.rod((26.6 + .23 * math.cos(math.tau * i / 14), 96.68 + .23 * math.sin(math.tau * i / 14), 3.3), (26.6 + .23 * math.cos(math.tau * (i + 1) / 14), 96.68 + .23 * math.sin(math.tau * (i + 1) / 14), 3.3), .015, plain("hoop", "#c2481a", .5), 6) for i in range(14)]; chain(b, [(18.6, 98.8), (34.6, 98.8)], 2.6, 2.7); chain(b, [(18.6, 80), (18.6, 98.8)], 2.6, 2.7); chain(b, [(34.6, 80), (34.6, 98.8)], 2.6, 2.7)
    back(36.0, 43.8, 91.8, 7.6, 143, ("#8a4026", "#682c1a"), .5, 39.8, kind="balcony"); back(44.8, 52.4, 91.2, 7.8, 144, ("#54302a", "#3c211d"), .65, 48.4); foot(53.6, 82, 61.0, 92); cottage(b, 53.6, 61.0, 80, 92.0, 4.4, 2.6, 145, "#8c8a7c", roof="#25272c", snow=.7, front="n", lights=None); tree(66.4, 93.4, 9, 45, 1.15, trunk=.28); tyres(b, 63.4, 95.6, .15, 3)
    back(71.6, 79.8, 91.6, 7.9, 146, ("#b28a48", "#93703a"), .55, 75.6, "#c2baa6"); foot(80.8, 82, 88.6, 91.4); cottage(b, 80.8, 88.6, 80, 91.4, 4.6, 2.8, 147, "#56616e", roof="#2a2020", snow=.45, front="n"); flatroof(b, 89.8, 105.6, 78, 98.4 - 10.4 * TAN, 10.4, 148, ("#6e3a2a", "#50281d"), "#b8b09c", .5, "#18181b", "tar", 1.0, 11); foot(89.8, 82, 105.6, 95); back(106.8, 114.6, 91.4, 7.7, 149, ("#7c2f1e", "#5c2015"), .6, 110.6, kind="balcony")
    G_ = surface("lot", "lot", "", ""); b.quad([(115.2, 80, .158), (124.0, 80, .158), (124.0, 98.8, .158), (115.2, 98.8, .158)], G_)
    for i, (k, c, x, y, a) in enumerate((("sedan", "#4c5a4a", 117.2, 95.2, 91), ("suv", "#a4a6a8", 120.0, 95.4, 89), ("sedan", "#7a2a1e", 122.6, 95.0, 90), ("crossover", "#30343c", 118.4, 88.6, 2))): parked(k, c, .42, x, y, .15, a, 280 + i)
    back(124.6, 132.6, 91.6, 7.8, 150, ("#a8622f", "#874a22"), .5, 128.4)
    for a, c, kind in ((-2, 9.0, "c"), (9.2, 18.4, "w"), (35.0, 44.2, "c"), (44.4, 52.8, "i"), (53.0, 61.4, "w2"), (61.6, 71.2, "x"), (71.4, 80.2, "c"), (80.4, 89.2, "c"), (106.2, 114.8, "i"), (115.0, 124.2, "c"), (124.4, 133.0, "w")):
        if kind == "c": chain(b, [(a, y1), (c, y1)], 1.2)
        elif kind == "i": ironfence(b, (a + .3, y1, 0), (c - .3, y1, 0), 1.3, .15, 2.9, bricks("br_%d" % (12 if a < 60 else 17), "#7c2f1e", "#5c2015"))
        elif kind == "x": chain(b, [(a, y1), (a + 2.6, y1)], 1.2); boards(b, a + 6.0, c, y1, 1.3, wd)
        else: posts(b, (a, y1), (c, y1), wh if kind == "w" else painted_steel("greenfence", "#24503c", .3), .95, .15, .15, .07, .035)
    for x in (9.1, 35, 44.3, 52.9, 61.5, 71.3, 80.3, 89.4, 106, 114.9, 124.3): chain(b, [(x, 91), (x, y1)], 1.2, 2.6)
    solid(-2, y1 - .5, 152.9, y1 + .1); walk = surface("walk", "walk", "", ""); [b.quad([(x - .55, 94, .159), (x + .55, 94, .159), (x + .55, y1, .159), (x - .55, y1, .159)], walk) for x in S_WALKS]
    for x0, x1, s in ((-1, 3.6, 1), (9.6, 12.8, 2), (36, 39, 3), (49.4, 52.6, 4), (54, 56.4, 5), (62, 70.8, 6), (72, 74.8, 7), (81, 83.8, 8), (107, 109.8, 9), (129.4, 132.6, 10)): drift(x0, 94.4 if s != 6 else 86, x1, y1 - .2, .13, .17, sn, 50 + s, .22, lambda x, y, q=(x0, x1): min(1, (x - q[0]) / .5, (q[1] - x) / .5, (y1 - .2 - y) / .4))
def church(b):
    """the corner of Alder and Halloran nobody drives into: a small brick church"""
    y0 = 121.0; m = bricks("br_church", "#6a3a2c", "#4c271e"); st = stone("trim#c2b9a4", "#c2b9a4"); x0, x1, h, rise = 173.6, 184.6, 6.2, 4.6; cx = (x0 + x1) / 2; b.box(x0, y0, 0, x1, 142, h, m); prism_xz(b, [(x0, h), (x1, h), (cx, h + rise)], y0, y0 + .4, m); R_ = roofing("churchroof", "#26282c", .7, .4, "shingle", ofs=90)
    for s in (-1, 1): b._add(R_, [(cx + s * (cx - x0 + .3), y0 + .3, h - .2), (cx + s * (cx - x0 + .3), 142, h - .2), (cx, 142, h + rise + .05), (cx, y0 + .3, h + rise + .05)], [(0, 1, 2, 3)]); b.beam((cx + s * (cx - x0 + .1), y0 + .2, h + .05), (cx, y0 + .2, h + rise + .2), .5, .14, st, (0, 0, 1))
    q, zt = y0 + 2.6, h + rise + 2.2; b.box(cx - 1.1, q - 1.1, h + rise - 1.4, cx + 1.1, q + 1.1, zt, m); b.box(cx - 1.25, q - 1.25, zt, cx + 1.25, q + 1.25, zt + .16, st); b.box(cx - .55, q - 1.13, zt - 1.7, cx + .55, q - 1.10, zt - .3, plain("belfry", "#08080a", .9)); b._add(R_, [(cx + a * 1.2, q + c * 1.2, zt + .16) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(cx, q, zt + 2.6)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
    gold = plain("gilt", "#c79a3a", .3, .8); b.beam((cx, q, zt + 2.5), (cx, q, zt + 4.0), .12, .12, gold, (0, 1, 0)); b.beam((cx - .45, q, zt + 3.45), (cx + .45, q, zt + 3.45), .12, .12, gold); sg = curtain("stained", "#5a7bff", .9, .8); rs = curtain("stained2", "#ff8a4a", 1.1, .8)
    for x in (cx - 3.4, cx + 3.4): window(b, x, 2.2, 1.0, 2.6, y0, sg, st, st, True, False)
    b.rod((cx, y0 + .02, 7.4), (cx, y0 - .06, 7.4), 1.15, st, 30); b.rod((cx, y0 - .05, 7.4), (cx, y0 - .08, 7.4), .98, rs, 30); [b.beam((cx - .95 * math.cos(a), y0 - .1, 7.4 - .95 * math.sin(a)), (cx + .95 * math.cos(a), y0 - .1, 7.4 + .95 * math.sin(a)), .05, .05, st, (0, 1, 0)) for a in (0, .785, 1.57, 2.356)]; b.box(cx - 1.1, y0 - .1, .6, cx + 1.1, y0, 3.6, st); b.box(cx - .85, y0 - .14, .6, cx + .85, y0 - .05, 3.2, plain("churchdoor", "#5a1712", .5)); [b.box(cx - 1.6 - i * .3, y0 - .5 - i * .4, 0, cx + 1.6 + i * .3, y0, .6 - i * .2, st) for i in range(3)]; area((cx, y0 - .4, 4.2), (cx, y0 - 3, 0), .6, 70, kelvin(2800))
    yard = surface("yard", "yard", "", ""); b.quad([(171.1, FENCE, .156), (196, FENCE, .156), (196, 148, .156), (171.1, 148, .156)], yard); walk = surface("walk", "walk", "", ""); b.quad([(cx - .9, FENCE, .16), (cx + .9, FENCE, .16), (cx + .9, y0, .16), (cx - .9, y0, .16)], walk); ironfence(b, (171.4, FENCE, 0), (cx - 1.2, FENCE, 0), 1.2, .15, 3.2, m); ironfence(b, (cx + 1.2, FENCE, 0), (190, FENCE, 0), 1.2, .15, 3.4, m); solid(171.1, FENCE - .3, 190, 142); foot(x0, y0, x1, 142); drift(171.6, 118, 177.6, 126, .13, .2, snow_mat("yardsnow", .2, "#d3dbe6"), 77, .22); drift(180.6, 118, 189, 126, .13, .2, snow_mat("yardsnow", .2, "#d3dbe6"), 78, .22); bd = plain("noticeboard", "#1b1d1c", .5); b.beam((172.6, 118.4, 1.2), (175.0, 118.4, 1.2), .08, 1.1, bd, (0, .6, 1)); sign("ALL WELCOME", 173.8, 118.34, 1.24, .34, plain("chalk", "#d9d6cc", .8), 60)
    b.quad([(130, 137, .155), (152.9, 137, .155), (152.9, 148, .155), (130, 148, .155)], yard)
def closures(b):
    """what stops the car at each end of the route"""
    snm = snow_mat("plowed", .62, "#c9d0d9"); from gant_station import cone
    # Gant west: the street is dug up for a water main
    b.box(-2, 12.6, 0, 2.6, 23.4, .02, plain("trenchdirt", "#241b13", .95)); b.box(-3, 15.0, .02, 1.6, 20.4, .03, plain("hole", "#030303", 1)); mound(1.2, 21.8, 1.5, 1.2, mat("dirtpile", lambda n: snowed(n, n.mix(n.noise(5, 7), "#3a2b1d", "#1f160f"), .95, .8)), 1.1, 1.0); st = painted_steel("plate", "#4a4d50", .7, True); b.box(.4, 13.0, .02, 3.0, 15.4, .06, st); [jersey(b, 3.6, y, 3.6, y + 2.3) for y in (12.3, 14.65, 17.0, 19.35, 21.5)]; [sawhorse(b, 4.5, y, 90) for y in (14.2, 18.0, 21.8)]; ye = painted_steel("digger", "#c08a18", .35, True); b.box(-1.8, 16.6, .5, .6, 18.8, 1.5, ye); b.box(-1.5, 16.8, 1.5, -.1, 18.4, 2.7, ye); b.beam((.4, 17.7, 1.6), (2.2, 17.7, 2.9), .3, .4, ye); b.beam((2.2, 17.7, 2.9), (2.9, 17.7, .9), .24, .3, ye)
    solid(0, 12.1, 4.7, 23.9); solid(0, 8.9, 3.2, 12.1); solid(0, 23.9, 4.6, 27.1); chain(b, [(3.2, 8.9), (3.2, 12.0)], 1.6, barbed=False); chain(b, [(4.6, 24.0), (4.6, 27.1)], 1.8)
    # Gant east: nobody has plowed past the last cross street
    for i, (x, y, r_, h) in enumerate(((177.8, 13.8, 2.4, 1.3), (178.3, 17.4, 3.0, 1.8), (177.7, 21.4, 2.7, 1.5), (181.5, 15.5, 3.2, 1.0), (182, 20.6, 3.4, 1.2))): mound(x, y, r_, h, snm, .9, 1.15, 300 + i)
    [jersey(b, 175.4, y, 175.4, y + 2.3) for y in (12.3, 14.7, 17.1, 19.5, 21.5)]; bd = plain("closedboard", "#c9c7bd", .5); b.quad([(174.2, 14.2, .75), (174.2, 21.8, .75), (175.1, 21.8, 1.25), (175.1, 14.2, 1.25)][::-1], bd); o = lettering("ROAD CLOSED", .92, plain("blackpaint", "#15100c", .7), "label", 0, .06); o.matrix_world = Matrix(((0, .874, -.485, 174.38), (-1, 0, 0, 18), (0, .485, .874, .875), (0, 0, 0, 1))); sawhorse(b, 174.4, 13.2, 90); sawhorse(b, 174.4, 22.8, 90); solid(174.2, 12.1, 179, 23.9); solid(173.8, 8.9, 179, 12.1); solid(174.2, 23.9, 179, 27.1); mound(175.6, 25.6, 1.7, 1.0, snm); mound(175.6, 10.4, 1.7, 1.0, snm)
    # Halloran south: the plow gave up here and left everything it had pushed
    for i, (x, y, r_, h) in enumerate(((157.8, 3.6, 2.5, 1.5), (160.8, 3.2, 3.1, 2.1), (164.0, 3.4, 3.0, 1.9), (166.8, 3.8, 2.3, 1.4), (162.4, .4, 3.4, 1.6), (154.6, 3.6, 1.9, 1.1), (169.6, 3.6, 1.9, 1.1))): mound(x, y, r_, h, snm, 1.1, .85, 320 + i)
    [sawhorse(b, x, 6.6, 0) for x in (158.6, 162.0, 165.4)]; [cone(x, 7.0) for x in (157.0, 160.3, 163.7, 167.0)]; solid(152.9, 1.6, 171.1, 6.9)
    # Halloran north: a flatbed parked across the street behind barrels
    o = Ve.build("hauler", "#7a5a1c", .3, 5); o.location = (162.4, 123.6, 0); o.rotation_euler = (0, 0, math.radians(3)); br = plain("barrel", "#d8500e", .5); bw = plain("barwhite", "#d5d5d0", .5)
    for x in (157.2, 159.6, 164.4, 166.8): [b.rod((x, 121.4, k * .22), (x, 121.4, k * .22 + .22), .27 - .012 * k, bw if k % 2 else br, 18) for k in range(5)]; b.rod((x, 121.4, 1.1), (x, 121.4, 1.28), .08, glow("amber_on", "#ff8a12", 9), 12)
    point((162, 121.2, 1.7), 40, srgb("#ff8a12"), .2); solid(156.1, 121.0, 167.9, 125.2); solid(152.9, 121.2, 156.1, 125); solid(167.9, 121.2, 171.1, 125); chain(b, [(152.9, 121.8), (156.0, 121.8)], 1.4); chain(b, [(168, 121.8), (171.1, 121.8)], 1.4); [mound(x, 127.6, 2.4, 1.0, snm, 1.2, .8, 340 + int(x)) for x in (158, 162, 166)]
    # Alder east: a burst pipe froze the street over
    ice = mat("ice", lambda n: n.bsdf(Base_Color=n.mix(n.noise(1.4, 7, .6), "#9fb4c4", "#5f7486"), Roughness=n.ramp(n.noise(2, 5), [(.35, .06), (.7, .4)]), Specular_IOR_Level=.8, Normal=n.bump(n.noise(2.5, 6), .5, .05))); grid("icesheet", frange(177.2, 194, 70), frange(102.6, 113.4, 50), lambda x, y: .012 + .10 * max(0, .4 + fbm(x * .5, y * .5, 7)) * min(1, (x - 177.2) / 1.5), ice); [sawhorse(b, 176.6, y, 90) for y in (103.6, 106.4, 109.6, 112.4)]; [cone(175.6, y) for y in (104.8, 108, 111.2)]; [jersey(b, 177.8, y, 177.8, y + 2.3) for y in (102.4, 104.9, 108.8, 111.2)]; solid(175.4, 102.1, 179, 113.9); solid(175.4, 98.9, 179, 102.1); solid(175.4, 113.9, 179, 117.1); mound(177.2, 100.5, 1.6, .9, snm); mound(177.2, 115.5, 1.6, .9, snm)
    # Alder west: a block nobody has cleared, with a car still in it
    for i, (x, y, r_, h) in enumerate(((11.6, 103.8, 2.4, 1.2), (11.2, 107.0, 2.7, 1.6), (11.7, 110.4, 2.6, 1.5), (11.4, 113.0, 2.0, 1.1), (7.6, 111.6, 3.0, 1.0), (11.6, 115.5, 1.5, .8), (11.6, 100.5, 1.5, .8))): mound(x, y, r_, h, snm, .9, 1.1, 360 + i)
    parked("sedan", "#5b6a58", .9, 6.2, 106.0, 0, 14, 290); sawhorse(b, 14.0, 105.6, 90); sawhorse(b, 14.0, 110.6, 90); solid(10, 102.1, 14.3, 113.9); solid(10, 98.9, 13, 102.1); solid(10, 113.9, 13, 117.1)
def wires(b):
    """service drops from pole to pole across the streets; somebody threw his shoes over one"""
    w = plain("cable", "#0a0a0b", .6)
    for (xa, ya), (xb, yb), shoes in (((60.6, 11.3), (61.4, 24.9), 0), ((72.4, 101.4), (71.0, 114.7), 1), ((155.4, 70.4), (168.7, 71.6), 0), ((119.4, 11.3), (118.9, 24.9), 0)):
        ends = []
        for x, y in ((xa, ya), (xb, yb)):
            q = Batch("pole"); tips = pole(q, x, y, 8.6); [o.__setitem__("over", 1) for o in q.done()]; ends.append(tips); solid(x - .2, y - .2, x + .2, y + .2)
        pick = (0, 1, 3) if abs(xb - xa) < 5 else (0, 2)
        for i in pick: o = hang(ends[0][i], ends[1][i], .45 + .14 * i, .017, w); o["over"] = 1
        if shoes:
            p = Vector(ends[0][1]).lerp(Vector(ends[1][1]), .42) - Vector((0, 0, .45)); q = Batch("shoes"); wh, rd = plain("shoewhite", "#d8d6cf", .6), plain("shoered", "#b0231a", .6)
            for s_, dz in ((-1, .45), (1, .58)): e = p + Vector((.10 * s_, 0, -dz)); q.rod(p, e, .008, wh, 4); q.beam(e + Vector((-.05, -.14, 0)), e + Vector((-.05, .16, -.02)), .10, .09, rd if s_ > 0 else wh); q.beam(e + Vector((-.05, -.15, -.05)), e + Vector((-.05, .17, -.07)), .11, .035, wh)
            [o.__setitem__("over", 1) for o in q.done()]
def scraps(b):
    for q in ((19.6, 118, 28, 125.6, 16), (67, 117.6, 70.6, 126, 8), (104.6, 0, 120, 8.6, 26), (62, 86, 70.8, 98.4, 22), (114, 117.6, 121.8, 118.4, 8), (28.8, 117.5, 36.6, 118.6, 10), (171.6, 81.4, 184, 82.4, 9), (138, 52.6, 150, 53.6, 7), (118.8, 27.6, 131.4, 33, 12), (66.9, 27.4, 79.4, 28.6, 10), (28.6, 27.4, 41.8, 28.6, 9), (131.8, 117.6, 141, 119.6, 8), (171.4, 27.6, 190, 28.4, 8), (0, 27.4, 14, 29, 9), (69.6, 7.4, 88.6, 8.6, 8)): weeds(b, *q[:4], q[4], q[4])
    for q in ((19.4, 117.4, 28.2, 118.6, 9), (104.2, 6.6, 120.6, 8.6, 12), (62, 96.4, 71, 98.6, 9), (118.6, 27.4, 131.6, 33, 16), (28.6, 27.3, 41.8, 28.4, 7), (66.9, 27.3, 79.5, 28.2, 8), (171.6, 60.4, 183, 61.2, 8), (171.6, 63.0, 173.4, 64.6, 5), (38, 118, 41, 119.2, 3), (28.8, 118, 36, 121, 5), (154, 28, 155.6, 98, 12), (168.6, 28, 170.8, 58, 7), (56, 114.5, 151, 116.8, 14), (12, 98.99, 150, 101.5, 14), (30, 24.4, 150, 26.8, 14), (30, 9.2, 150, 11.6, 12), (171.2, 38.4, 190, 39.4, 6)): litter(b, *q[:4], q[4], q[4])
TREES = [(30.4, 114.9, 6.6, 51), (55.6, 114.9, 7.0, 52), (83.6, 114.9, 6.8, 53), (110.2, 114.9, 7.2, 54), (12.0, 101.2, 6.4, 56), (35.6, 101.2, 6.8, 57), (78.6, 101.2, 6.8, 58), (106.4, 101.2, 6.6, 59), (155.4, 65.4, 6.8, 60), (155.4, 92.6, 6.6, 61), (168.7, 77.0, 6.8, 62)]
def trees():
    for x, y, h, s in TREES: tree(x, y, h, s, .95, trunk=.17, over=True); solid(x - .22, y - .22, x + .22, y + .22)

def build():
    reset(9); world("#4a5a73", "#445269", "#2f3744", .20); layout_paint()
    for a in (SOLID, LAMPS, FOOT): a.clear()
    d = bpy.data.lights.new("moon", "SUN"); d.energy = .125; d.color = (.70, .82, 1.0); d.angle = math.radians(9); o = link("moon", d); o.rotation_euler = Euler((math.radians(38), 0, math.radians(-35)))
    for k, c, sn, x, y, a in CARS: hx, hy = (2.3, .85) if a in (0, 180) else (.85, 2.3); STOOD.append((x - hx, y - hy, x + hx, y + hy, .6))
    paint(); b = Batch("d"); roads(b); banks(); furniture(b); elevated(b); station_stairs(b); gant_north(b); gant_south(b); halloran(b); alder_north(b); alder_south(b); church(b); closures(b); trees(); wires(b); scraps(b); b.done()
def shoot_part(part, pv, over=False):
    """one part of the map; lamps too far away to matter are switched off"""
    name, x0, x1, y0, y1, fine = part; k = D.PPM * fine * (.45 if pv else 1); objs = bpy.context.scene.objects; m = .5
    for o in objs:
        if o.type == "LIGHT" and o.data.type != "SUN": o.hide_render = not (x0 - 22 < o.location.x < x1 + 22 and y0 - 22 < o.location.y < y1 + 22)
        elif o.type != "LIGHT": o.visible_camera = bool(o.get("over")) == over
    c = m if x0 > 0 else 0; return shoot(("pv_" if pv else "") + ("d_over_" if over else "d_") + name, x0 - m, x1 + m, y0 - m, y1 + m, k, (12 if pv else 36) if not over else (8 if pv else 32), D.LEAN, 0, over, bounces=3 if pv else 4, top=60, thr=.08 if pv else .045)
def write_layout():
    """SOLIDS, LAMPS and BUILDINGS in gen/district.py, from what was built"""
    f = os.path.join(HERE, "..", "gen", "district.py"); s = open(f, encoding="utf-8").read(); s = s[:s.index("# filled in by render/district.py")] if "# filled in by render/district.py" in s else s[:s.index("# filled in by the street renderer")]
    clip = lambda a: sorted({(max(0, x0), max(0, y0), min(190, x1), min(142, y1)) for x0, y0, x1, y1 in a if x1 > 0 and x0 < 190 and y1 > 0 and y0 < 142}, key=lambda r: (r[1], r[0])); fmt = lambda a, n: ",\n    ".join(", ".join("(%s)" % ", ".join("%g" % v for v in r) for r in a[i:i + n]) for i in range(0, len(a), n))
    s += "# filled in by render/district.py layout; do not edit by hand\n# what blocks feet and cars: x0, y0, x1, y1 on the ground, not grown by anybody's width\nSOLIDS = [\n    %s]\n# street lamps: x, y under the lamp, reach in metres, strength 0-1: light on cars and people follows these\nLAMPS = [\n    %s]\n# footprints for the map in the corner: x0, y0, x1, y1\nBUILDINGS = [\n    %s]\n" % (fmt(clip(SOLID), 6), fmt(LAMPS, 6), fmt(clip(FOOT), 6)); open(f, "w", encoding="utf-8").write(s); print(len(clip(SOLID)), "solids", len(LAMPS), "lamps", len(clip(FOOT)), "buildings")
if __name__ == "__main__":
    import time
    a = sys.argv[1:]; pv = "preview" in a; todo = [("look", *map(float, v.split("=")[1].split(","))) for v in a if v.startswith("look=")] or [p for p in PARTS if p[0] in a] or PARTS; bpy.context.scene.render.threads_mode = "FIXED"; t0 = time.time(); build(); print("built", round(time.time() - t0), "s", len(bpy.context.scene.objects), "objects", flush=True)
    if "layout" in a: write_layout(); sys.exit()
    r = bpy.context.scene.render; r.threads_mode = "FIXED"; r.threads = int(os.environ.get("CB_THREADS", 3)); r.use_persistent_data = True
    for p in todo:
        for over in (False, True):
            if over and "ground" in a: continue
            t = time.time(); shoot_part(p, pv, over); print(p[0], "over" if over else "ground", round(time.time() - t), "s", flush=True)
