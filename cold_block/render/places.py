"""The ten place cards on The City page, each at its own hour and in its own weather.   usage: python places.py [samples] [name ...]"""
from props import *
from human import cached, move, marcus, WALK
W, H = 1004, 488
NAMES = ("tamarack", "foundry_flats", "saint_odile", "gant_yard", "meridian", "fallow_beach", "dunmore", "holloway", "kestrel_lake", "stannard")
someone = lambda x, y, turn, k=1, z=0: move(cached("walk", lambda: marcus(WALK)[1]), (x, y, z), turn, k)
SN = lambda d=.35: snow_mat("snow%g" % d, d)
def lamp(b, x, y, h, m, power, col, arm=1.6, sg=1, r=60):
    b.rod((x, y, 0), (x, y, h), .08, m); b.beam((x, y, h), (x + sg * arm, y, h + .15), .07, .07, m); b.box(x + sg * arm - .3, y - .12, h + .03, x + sg * arm + .3, y + .12, h + .12, m); b.box(x + sg * arm - .22, y - .08, h - .01, x + sg * arm + .22, y + .08, h + .03, glow("lamp%s" % (col,), col, r)); c = srgb(col); spot((x + sg * arm, y, h - .05), (x + sg * arm, y, 0), power, c, 146, .6, .1)

def tamarack():
    """third-floor window height, looking across at the train"""
    world("#0c1a36", "#294676", "#a07a70", 1.6); b = Batch(); st = painted_steel("el", "#2b3336", .7); sn = SN(); lime = stone("lime", "#7d776c"); wood = painted_steel("deck", "#3a2f27", .1)
    for i, (x0, x1, h, c) in enumerate(((-17, -10.4, 10.4, "#5a2c22"), (-10, -3.6, 9.8, "#4a3028"), (-3.2, 3.6, 10.9, "#663a28"), (4, 10.2, 10.1, "#44302c"), (10.6, 18, 11.2, "#5a2c22"))): block(b, x0, 20, x1, 32, h, brick("tb%d" % i, c, "#2c1a16", "#5f574e", .7, axis="y"), lime, .30, 30 + i, 3, "-y", sn)
    for x in np.arange(-22, 24, 7.6): b.ibeam((x, 13, 0), (x, 13, 5.2), .4, .4, st, .04, (0, 1, 0)); b.ibeam((x, 17, 0), (x, 17, 5.2), .4, .4, st, .04, (0, 1, 0)); b.ibeam((x, 12.4, 5.4), (x, 17.6, 5.4), .4, .5, st, .04)
    for y in (12.6, 14, 16, 17.4): b.ibeam((-30, y, 6.1), (30, y, 6.1), .3, .9, st, .035)
    for k in range(120): b.box(-28 + k * .47, 12.1, 6.55, -27.78 + k * .47, 17.9, 6.72, wood)
    for y in (13.0, 14.45): b.box(-30, y, 6.72, 30, y + .07, 6.86, plain("rail", "#6a5a50", .3, .9))
    for k in range(26): b.rod((-28 + k * 2.3, 12.1, 6.6), (-28 + k * 2.3, 12.1, 7.7), .025, st, 6)
    [b.rod((-30, 12.1, z), (30, 12.1, z), .022, st, 6) for z in (7.2, 7.7)]; snow_cap(-14, 12.05, 14, 12.4, 6.72, .06, sn, .2); ground(SN(.7), -30, 30, 0, 22); lamp(b, -7.5, 10.6, 8.2, st, 3000, "#ff9a3c", 1.4, 1)
    w = painted_steel("frame", "#5d5a50", .1, False); b.box(-1.62, 1.55, 6.6, -1.50, 1.7, 9.4, w); b.box(-2.2, 1.5, 6.98, 2.4, 1.75, 7.06, w); snow_cap(-2.2, 1.62, 2.4, 1.95, 7.05, .05, sn, .05); hang((-14, 9, 9.6), (15, 8.4, 9.9), .8, .015, plain("wire", "#050506"))
    b.done(); t = Batch("train"); coach(t, -13.6, 12.7, 7.2); coach(t, 1.3, 12.7, 7.2); r_ = bpy.data.objects.new("train", None); bpy.context.scene.collection.objects.link(r_); [setattr(o, "parent", r_) for o in t.done()]
    for fr, x in ((0, -2.6), (2, 2.6)): r_.location.x = x; r_.keyframe_insert("location", frame=fr)                                                        # it is moving, so the shutter smears it
    r_.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0].keyframe_points[0].interpolation = "LINEAR"; bpy.context.scene.frame_set(1); bpy.context.scene.render.motion_blur_shutter = .5
    return camera((.9, -3.4, 7.3), (-.9, 14, 7.0), 30, 17, 2.8), 1.25, ("#2c2f3a", 55, .6), 700
def foundry_flats():
    """a grey morning; one house left standing"""
    world("#7f8a94", "#a9b0b4", "#c4c0b8", .75); b = Batch(); sn = SN(.45); lime = stone("lime", "#8a8478"); m = painted_steel("mill", "#4a4643", .8); wd = painted_steel("pole", "#4a3d33", .05); ground(sn, -45, 45, 1, 70, .5, .25, 200, lambda x, y: .8 * math.exp(-((x - 2 - .08 * y) / 1.6) ** 2))
    block(b, -9.5, 19, -3.6, 29, 9.8, brick("fb", "#6a4032", "#4a2f28", "#7a736a", .7, axis="y"), lime, .10, 3, 3, "-y +x", sn)
    b.box(-3.6, 21, 0, -3.4, 29, 9.2, brick("party", "#5a4a42", "#6d5a4c", "#8a8074", .8))                                                                       # the wall where the next house was
    for k in range(5): x = 12 + k * 7; b.box(x, 72, 0, x + 6.6, 100, 13, m); b.quad([(x, 71.9, 13), (x + 6.6, 71.9, 13), (x + 6.6, 71.9, 17.5)], m); b.quad([(x, 72, 13), (x + 6.6, 72, 17.5), (x + 6.6, 100, 17.5), (x, 100, 13)], m); b.box(x + 1, 71.8, 6, x + 5.6, 71.9, 10, window_glass())
    for x, h in ((3, 38), (8.5, 32)): b.rod((x, 90, 0), (x, 90, h), 1.5, m, 24)
    ps = [pole(b, 6.5 + k * 1.2, 11 + k * 15, 9.5, wd) for k in range(4)]; wire = plain("wire", "#0a0a0b"); [hang(p, q, .9, .02, wire) for A, B_ in zip(ps, ps[1:]) for p, q in zip(A, B_)]; [hang(p, (p[0] - 1.5, -8, p[2] + .2), .6, .02, wire) for p in ps[0]]
    fence(b, (-1.6, 8, .1), (13, 9.6, .1), 1.9, plain("link", "#4a4d50", .5, .8)); rr = random.Random(2)
    for _ in range(160): x, y = rr.uniform(-14, 14), rr.uniform(5, 26); h = rr.uniform(.3, .9); tube([(x, y, 0), (x + rr.uniform(-.1, .1), y, h * .6), (x + rr.uniform(-.3, .3), y, h)], .006, plain("weed", "#6a5a42"))
    b.done(); car(3.3, 21, 4, "#5a2a24", 1.4, 4); return camera((-.6, 0, 1.7), (.4, 22, 4.4), 30, 20, 4), .95, ("#b9bcbc", 90, .75), 0
def saint_odile():
    """early evening mass"""
    world("#16264a", "#4a5f8e", "#b98a86", 1.5); b = Batch(); sn = SN(); br = brick("church", "#7d4a34", "#5a3628", "#7a7064", .30, axis="y"); lime = stone("lime", "#9a9484"); Y = 20
    b.box(-6, Y, 0, 6, Y + 26, 10, br); b.quad([(-6, Y, 10), (6, Y, 10), (0, Y, 16.4)], br); slate = snow_mat("roofsnow", .2)
    for s in (-1, 1): b.quad([(0, Y - .3, 16.7), (s * 6.6, Y - .3, 9.8), (s * 6.6, Y + 26, 9.8), (0, Y + 26, 16.7)], slate); b.beam((s * 6.4, Y - .2, 9.9), (0, Y - .2, 16.6), .5, .35, lime)
    b.box(6, Y - 1, 0, 10.4, Y + 3.6, 21, br); b.box(5.8, Y - 1.2, 13.2, 10.6, Y + 3.8, 13.6, lime); b.box(5.8, Y - 1.2, 20.8, 10.6, Y + 3.8, 21.3, lime); ap = Vector((8.2, Y + 1.3, 29)); c_ = [(5.9, Y - 1.1, 21.3), (10.5, Y - 1.1, 21.3), (10.5, Y + 3.7, 21.3), (5.9, Y + 3.7, 21.3)]; [b.quad([c_[i], c_[(i + 1) % 4], ap], painted_steel("copper", "#3f6a5c", .2)) for i in range(4)]; b.rod(ap, ap + Vector((0, 0, 1.6)), .06, lime); b.beam(ap + Vector((-.5, 0, 1.1)), ap + Vector((.5, 0, 1.1)), .08, .08, lime)
    for z in (15.2, 17.6): [b.box(7.1 + k, Y - 1.05, z, 7.6 + k, Y - .98, z + 1.7, plain("louvre", "#15171a")) for k in (0, 1.6)]
    warmg = mat("stained2", lambda n: n("ShaderNodeEmission", Color=n.mix(.62, n("ShaderNodeTexVoronoi", Vector=n.pos(), Scale=2.4).outputs["Color"], "#ff9a3a"), Strength=.62))
    b.rod((0, Y - .06, 10.6), (0, Y + .02, 10.6), 1.75, lime, 40); b.rod((0, Y - .08, 10.6), (0, Y - .02, 10.6), 1.45, warmg, 40); [b.beam((0, Y - .12, 10.6), (1.5 * math.cos(a), Y - .12, 10.6 + 1.5 * math.sin(a)), .09, .09, lime) for a in np.arange(0, 6.28, .785)]
    for x in (-3.9, 3.9): b.box(x - .55, Y - .05, 3.4, x + .55, Y, 7.4, warmg); b.rod((x, Y - .05, 7.4), (x, Y, 7.4), .55, warmg, 24); b.box(x - .75, Y - .12, 3.2, x + .75, Y, 3.4, lime)
    b.box(-1.5, Y - .3, .9, 1.5, Y, 4.4, lime); b.box(-1.15, Y - .33, .9, 1.15, Y - .28, 3.9, glow("nave", "#ffa850", .75)); b.box(-1.15, Y - .36, .9, -.35, Y - .30, 3.9, plain("door", "#3a1d12")); [b.box(-2.4 - k * .4, Y - .9 - k * .5, 0, 2.4 + k * .4, Y - .4, .9 - k * .3, lime) for k in range(3)]; area((0, Y - .6, 2.6), (0, Y - 6, .2), 1.6, 320, kelvin(2500))
    block(b, -17, Y + 1, -7.4, Y + 16, 8.6, brick("rect", "#59453c", "#463630", "#6d655a", .6, axis="y"), lime, .4, 6, 3, "-y", sn); block(b, 11.5, Y - 1, 24, Y + 14, 9.4, brick("rect2", "#4b332a", "#33231e", "#55504a", .7, axis="y"), lime, .35, 8, 3, "-y", sn); ground(SN(.6), -30, 30, 2, Y, .22, .5, 140, lambda x, y: math.exp(-(x / 1.4) ** 2)); st = painted_steel("lampst", "#23282a", .3); lamp(b, -7.6, 13.5, 6.4, st, 5200, "#ff9a3c", 1.4, 1); someone(-.55, 12.6, 168); someone(.25, 13.3, 184, .94); someone(3.7, 15.2, 64, .97)
    b.done(); car(-10.5, 9.5, 92, "#1b2a34", 1.2, 9); car(7.8, 9.2, 88, "#3a3a3c", 1.2, 5); return camera((-1.6, -5.2, 1.6), (1.6, Y, 7.4), 25, 20, 5), 1.15, ("#4a4a5c", 90, .6), 500
def gant_yard():
    """half past four in the morning"""
    world("#050c14", "#0c1c22", "#2a3a36", .9); b = Batch(); sn = SN(.75); st = painted_steel("yard", "#2b2f30", .7); rail = plain("rail", "#a09a92", .25, 1); tie = painted_steel("tie", "#2f261f", .1)
    ground(sn, -26, 40, 1, 80, .10, .6, 200)
    for k, x in enumerate((-12.5, -8.2, -3.9, .4, 4.7, 9.0)):
        for s in (-.72, .72): b.box(x + s - .035, 0, .08, x + s + .035, 90, .20, rail)
        for y in np.arange(1, 40, .75): b.box(x - 1.25, y, .02, x + 1.25, y + .24, .10, tie)
    b.done(); done = []
    for k, (x, y0, n, lit) in enumerate(((-12.5, 9, 3, 0), (-8.2, 14, 3, 0), (4.7, 8, 3, 1), (9.0, 17, 2, 0))):
        for j in range(n):
            t = Batch("t"); coach(t, 0, -1.3, 1.05, lit=bool(lit and j < 2), riders=0); [t.box(-.02, -1.05 + q * 1.45, 1.95, 0, -.45 + q * 1.45, 3.25, window_glass()) for q in (0, .52, 1.04)]; t.box(-.03, -.3, 3.35, 0, .3, 3.6, glow("dest", "#ffb347", 3) if lit else plain("dark", "#0a0b0d")); [t.rod((-.05, s * .95, 1.35), (0, s * .95, 1.35), .09, glow("tailr", "#ff2010", 10) if lit else plain("deadlamp", "#3a1010")) for s in (-1, 1)]
            for q in (1.8, 4.0, 10.6, 12.8): [t.rod((q, s * .72, .42), (q, s * .82, .42), .36, st, 24) for s in (-1, 1)]
            r_ = bpy.data.objects.new("car", None); bpy.context.scene.collection.objects.link(r_); [setattr(o, "parent", r_) for o in t.done()]; r_.location = (x, y0 + j * 14.9, 0); r_.rotation_euler = (0, 0, math.pi / 2); snow_cap(x - 1.15, y0 + j * 14.9 + .1, x + 1.15, y0 + j * 14.9 + 14.4, 3.97, .08, SN(.2), .25)
    c = Batch("masts")
    for x, y, h in ((1.9, 24, 17), (-15.5, 40, 17), (12, 52, 17)): c.rod((x, y, 0), (x, y, h), .16, st); c.box(x - 1.3, y - .2, h, x + 1.3, y + .2, h + .5, st); [c.box(x - 1.2 + q * .65, y - .24, h + .05, x - .75 + q * .65, y - .2, h + .45, glow("flood", "#dcfff0", 55)) for q in range(4)]; spot((x, y - .4, h), (x - 1, y - 14, 0), 15000, (.80, 1, .92, 1), 120, .6, .3)
    c.box(-24, 78, 0, 30, 90, 10, painted_steel("shed", "#3b4442", .4)); [c.box(-20 + q * 6.5, 77.9, .2, -16 + q * 6.5, 78, 5.5, glow("sheddoor", "#ffd9a0", 1.6 if q in (2, 3, 6) else .08)) for q in range(7)]; c.rod((2.55, 7.6, 0), (2.55, 7.6, 1.1), .05, st); c.box(2.38, 7.5, 1.1, 2.72, 7.68, 1.5, st); c.rod((2.55, 7.48, 1.3), (2.55, 7.5, 1.3), .09, glow("dwarf", "#ffb020", 26)); hang((-14, 22, 9), (14, 24, 9.4), 1.0, .02, plain("wire", "#050506")); c.done()
    return camera((.9, -1.6, 2.7), (-1.3, 30, 4.7), 27, 16, 4), 1.2, ("#2b3a38", 60, .8), 900
def meridian():
    """downtown, too early for anyone but the cleaners"""
    world("#5d7894", "#9db1c0", "#d9c2ae", .85); b = Batch()
    def tower(nm, col, glass_, lit, fw=1.5, fh=3.6):
        def f(n):
            p = n("ShaderNodeSeparateXYZ", Vector=n.pos()); u = n.math("DIVIDE", n.math("ADD", p.outputs["X"], p.outputs["Y"]), fw); v = n.math("DIVIDE", p.outputs["Z"], fh); fr = lambda q, k: n.math("GREATER_THAN", n.math("FRACT", q), k); win = n.math("MULTIPLY", fr(u, .16), fr(v, .30)); cell = n("ShaderNodeCombineXYZ", X=n.math("FLOOR", u), Y=n.math("FLOOR", v)); rnd = n("ShaderNodeTexWhiteNoise", Vector=cell).outputs[0]; on = n.math("MULTIPLY", win, n.math("LESS_THAN", rnd, lit))
            return n.bsdf(Base_Color=n.mix(win, col, glass_), Roughness=n.math("SUBTRACT", .7, n.math("MULTIPLY", win, .62)), Metallic=n.math("MULTIPLY", win, .5), Emission_Color="#ffd9a0", Emission_Strength=n.math("MULTIPLY", on, 1.1))
        return mat(nm, f)
    pane = window_glass(); awn = painted_steel("awning", "#2c3f38", .1); shop = mat("shop", lambda n: n("ShaderNodeEmission", Color=n.mix(n.noise(1.6, 5), "#ffca82", "#4a3420"), Strength=n.math("MULTIPLY", n.ramp(n.pos_z(), [(.12, .15), (.8, 1.0)]), .75)))
    A = tower("ta", "#6d665c", "#2c3a48", .07); C = tower("tb", "#2a2e33", "#3f5870", .05, 1.3, 3.4); D = tower("tc", "#8a8276", "#25303a", .10, 2.0, 3.9); lime = stone("lime", "#8d8678")
    for x0, y0, w, d, h, m in ((-26, 14, 17, 26, 74, A), (-28, 46, 19, 24, 118, C), (-24, 80, 15, 24, 88, D), (9, 10, 19, 24, 96, C), (9, 40, 15, 26, 62, D), (10, 74, 22, 24, 132, A), (-12, 150, 26, 24, 142, C), (-24, 118, 12, 20, 70, A), (12, 112, 14, 24, 84, D)): b.box(x0, y0, 0, x0 + w, y0 + d, h, m); b.box(x0 - .4, y0 - .4, 0, x0 + w + .4, y0 + d + .4, 5.2, lime); b.box(x0 + w * .2, y0 + d * .2, h, x0 + w * .7, y0 + d * .7, h + 5, m); [b.box(xx, y0 - .45, .3, xx + 2.4, y0 - .41, 4.4, pane) for xx in np.arange(x0 + .8, x0 + w - 2.5, 3.4)]
    for s, xf in ((-1, -9), (1, 9)): [(b.box(xf - s * .41, y, .5, xf - s * .45, y + 3, 4.2, shop if k in (1, 2, 5, 6, 7, 11, 14) else pane), b.box(xf - s * .3, y + 3.2, 0, xf - s * .75, y + 4.0, 5.2, lime), k in (2, 6, 13) and b.quad([(xf - s * .5, y - .2, 4.3), (xf - s * 2.0, y - .2, 3.5), (xf - s * 2.0, y + 3.2, 3.5), (xf - s * .5, y + 3.2, 4.3)], awn)) for k, y in enumerate(np.arange(12, 120, 4.2))]
    b.rod((0, 162, 142), (0, 162, 172), .5, lime); road = mat("wetroad", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(.7, 8, .7), [(.5, 0.0), (.62, 1.0)]), "#14171a", "#8f979d"), Roughness=n.ramp(n.noise(.8, 5), [(.4, .08), (.6, .5)]), Normal=n.bump(n.noise(20, 5), .2, .01))); b.quad([(-9, -5, 0), (9, -5, 0), (9, 220, 0), (-9, 220, 0)], road); st = painted_steel("sig", "#23282a", .2)
    for x, y, sg in ((-6.6, 18, 1), (6.6, 36, -1), (-6.6, 56, 1), (6.6, 80, -1)): lamp(b, x, y, 8, st, 500, "#ffc27a", 1.6, sg, 26)
    for k in range(3): b.box(5.4, 8.6, 5.0 - k * .42, 5.75, 8.9, 5.36 - k * .42, st); b.rod((5.57, 8.55, 5.18 - k * .42), (5.57, 8.6, 5.18 - k * .42), .13, glow("sigred", "#ff2a14", 20) if k == 0 else plain("sigoff", "#101410"))
    b.rod((6.2, 8.8, 0), (6.2, 8.8, 5.5), .08, st); b.beam((6.2, 8.8, 5.3), (5.3, 8.8, 5.3), .08, .08, st); b.done(); car(3.1, 14, 0, "#b88a1c", .2, 3, True); car(-3.2, 30, 180, "#22262b", .2, 2); car(2.8, 44, 0, "#15181c", .2, 6, True); return camera((-1.2, -4, 1.5), (.5, 60, 19), 23, 20, 6), .82, ("#a9b3bb", 190, .92), 0
def fallow_beach():
    """the lake in January, nobody about"""
    world("#7d889c", "#bdb4b4", "#e6bf9c", .55, .7); b = Batch(); con = concrete("bath", "#b5ab98", "#5d5547", 1.4, 2.35); ice = mat("ice", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(.35, 9, .7), [(.42, 0.0), (.58, 1.0)]), "#3f545e", "#d5dce0"), Roughness=n.ramp(n.noise(.35, 7), [(.4, .12), (.6, .6)]), Normal=n.bump(n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=n.pos(), Scale=.35).outputs[0], .5, .05)))
    b.quad([(-200, 18, 0), (200, 18, 0), (200, 600, 0), (-200, 600, 0)], ice); ground(SN(.3), -40, 40, 1, 20, .55, .22, 160); rr = random.Random(7)
    for _ in range(230): x, y = rr.uniform(-45, 45), 19 + abs(rr.gauss(0, 3.4)); s = rr.uniform(.3, 1.5); q = Batch("slab"); q.box(-s, -s * .7, -.06, s, s * .7, .10 * s + .05, mat("slab", lambda n: n.bsdf(Base_Color=n.mix(n.noise(2), "#b9cad2", "#e8eef0"), Roughness=.3, Subsurface_Weight=.3, Subsurface_Radius=(.1, .2, .25)))); o = q.done(.02)[0]; o.location = (x, y, .1); o.rotation_euler = (rr.gauss(0, .5), rr.gauss(0, .5), rr.uniform(0, 3))
    X0, Yb = -19, 13; b.box(X0, Yb, 0, X0 + 14, Yb + 5, 4.3, con); b.box(X0 + 4.6, Yb - .5, 0, X0 + 9.4, Yb + 5.5, 6.2, con); b.box(X0 - .3, Yb - .3, 4.3, X0 + 14.3, Yb + 5.3, 4.6, con); snow_cap(X0, Yb, X0 + 14, Yb + 5, 4.6, .3, SN(.2), .3); ply = plain("ply", "#7d6443", .9); green = painted_steel("shut", "#3d5a50", .5)
    for k in range(6): x = X0 + .7 + k * 2.3; b.box(x, Yb - .52 if 4 < x - X0 < 9 else Yb - .05, .9, x + 1.5, Yb - .55 if 4 < x - X0 < 9 else Yb, 3.3, ply if k in (1, 4) else green)
    b.box(X0 + 14, Yb + .6, .9, X0 + 14.05, Yb + 4.2, 3.2, green); place(lettering("MUNICIPAL BATHS", .62, plain("incised", "#4a443a"), track=.12), (X0 + 7, Yb - .53, 5.2)); st = painted_steel("prom", "#5b6a66", .5)
    for x, y in ((-2.5, 14.5), (5.5, 14.8), (13.5, 15.2), (21.5, 15.4)): b.rod((x, y, 0), (x, y, 5.6), .07, st); b.rod((x, y, 5.6), (x, y, 5.72), .13, st, 16); globe(x, y, 5.92, .23, plain("globe", "#d6d1c4", .25))
    b.rod((1.5, 13, .2), (1.5, 13, 3.4), .05, st); b.box(.9, 12.95, 2.5, 2.1, 13.0, 3.5, plain("board", "#b5a98f")); t = lettering("CLOSED", .26, plain("red", "#8a1c14")); place(t, (1.5, 12.93, 3.08)); place(lettering("UNTIL MAY", .17, plain("ink", "#2a2620")), (1.5, 12.93, 2.78)); b.done(); car(7.6, 10.6, 62, "#2a2f36", 1.3, 7); area((60, 30, 6), (0, 14, 1), 16, 26000, (1, .62, .40, 1)); return camera((3.2, -1.4, 1.75), (-1.8, 16, 2.9), 27, 14, 5), .92, ("#cdbfb4", 160, .85), 0
def dunmore():
    """the one furnace, tapping"""
    world("#080a10", "#1a1416", "#4a2a1c", .8); b = Batch(); m = painted_steel("steelw", "#2a2624", .9, False); y = 60
    b.rod((-4, y, 0), (-4, y, 26), 4.2, m, 32); b.rod((-4, y, 26), (-4, y, 32), 2.6, m, 32); b.rod((-4, y, 9), (-4, y, 11), 5.2, m, 32); [b.rod((6 + k * 5, y + 3, 0), (6 + k * 5, y + 3, 21), 1.9, m, 24) for k in range(3)]; [b.rod((6 + k * 5, y + 3, 21), (6 + k * 5, y + 3, 23), 1.2, m, 24) for k in range(3)]
    b.beam((-4, y, 34), (12, y + 3, 24), 1.4, 1.4, m); b.beam((-30, y - 6, 1), (-5, y - 2, 31), 1.8, 1.6, m); [b.beam((-30 + k * 3, y - 6 + k * .45, 0), (-30 + k * 3, y - 6 + k * .45, 1 + k * 3.5), .4, .4, m) for k in range(9)]; b.box(-24, y - 4, 0, -9, y + 14, 9, m); b.box(-3, y - 8, 0, 22, y - 5, 7, m); [b.rod((x, y + 14, 0), (x, y + 14, h), 1.1, m, 20) for x, h in ((24, 44), (30, 38), (-34, 46))]; [b.box(26, y - 2, 0, 46, y + 16, 12, m)]
    for z in (12, 16, 20, 24): b.rod((-4, y, z), (-4, y, z + .15), 5.0, m, 24); [b.rod((-4 + 5 * math.cos(a), y + 5 * math.sin(a), z), (-4 + 5 * math.cos(a), y + 5 * math.sin(a), z + 1.1), .05, m, 5) for a in np.linspace(3.2, 6.2, 12)]
    b.box(-7.4, y - 5.35, .4, -1.4, y - 5.2, 4.6, glow("tap", "#ff6a14", 9)); b.box(-20, y - 4.1, 2, -11, y - 4.02, 5, glow("cast", "#ff5a10", 1.6)); b.rod((24, y + 14, 44), (24, y + 14, 45.4), .7, glow("flare", "#ff9a3a", 60)); [b.rod((x, y - 8.2, z), (x, y - 8.1, z), .16, glow("bulk", "#ffd08a", 40)) for x, z in ((2, 6), (9, 6), (16, 6), (30, 11), (40, 11), (-22, 8), (-4, 20), (8, 19), (18, 19))]
    area((-4, y - 7, 6), (-4, 20, 0), 8, 60000, (1, .32, .07, 1)); point((-4, y - 5, 36), 26000, (1, .38, .10, 1), 2); sn = SN(.9); ground(sn, -50, 50, 2, 58, .7, .12, 160); wire = plain("wire", "#050506"); wd = plain("p", "#0c0a09")
    ps = [pole(b, 7.5 - k * 2.2, 8 + k * 13, 8.8, wd) for k in range(4)]; [hang(p, q, 1, .025, wire) for A, B_ in zip(ps, ps[1:]) for p, q in zip(A, B_)]; [hang(p, (p[0] + 3, -8, p[2]), .6, .02, wire) for p in ps[0]]; fence(b, (-12, 7.5, .3), (5.5, 8.6, .3), 2.2, plain("link", "#2a2b2c", .5, .8)); b.done(); return camera((-1.5, -1, 2.2), (-.5, y, 16.5), 29, 40, 8), 1.0, ("#3a1f14", 85, .72), 300
def holloway():
    """January, four in the afternoon"""
    world("#6f8aa6", "#c4c6be", "#f0d6a8", .75, .6); b = Batch(); sn = SN(.3)
    def h(x, y): r = abs(x - 1.5); return (.34 * (.5 + .5 * math.sin(x * 2.6)) ** 2 + .08 * fbm(x, y * .2)) * min(1, max(0, (r - 3.4) / 1.5)) + (.5 * math.exp(-((r - 4.0) / .7) ** 2) * (.7 + .5 * fbm(x, y * .4)))
    grid("field", frange(-60, 60, 420), frange(1, 260, 150, 2.2), h, sn); b.quad([(-1.6, 0, .05), (4.6, 0, .05), (3.0, 400, .05), (0, 400, .05)], mat("croad", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(1, 7, .7, n.stretch(1.6, .12, 1)), [(.42, 0.0), (.56, 1.0)]), "#24262a", "#c9ccd0"), Roughness=.35))); galv = mat("galv", lambda n: n.bsdf(Base_Color="#a7aba8", Metallic=.8, Roughness=.42, Normal=n.bump(n.math("SINE", n.math("MULTIPLY", n.pos_z(), 24)), .4, .03)))
    for x, y, r, ht in ((-19, 62, 3.3, 11), (-12.2, 63, 3.3, 11), (-5.6, 66, 2.6, 8.6)): b.rod((x, y, 0), (x, y, ht), r, galv, 40); [b.quad([(x, y, ht + r * .62), (x + r * 1.03 * math.cos(a), y + r * 1.03 * math.sin(a), ht), (x + r * 1.03 * math.cos(a + .21), y + r * 1.03 * math.sin(a + .21), ht)], galv) for a in np.arange(0, 6.3, .21)]
    b.beam((-23.5, 62, 0), (-15.4, 62.5, 17.5), .5, .5, galv); b.beam((-15.4, 62.5, 17.5), (-6, 65, 11), .35, .35, galv); b.rod((-15.4, 62.5, 0), (-15.4, 62.5, 17.5), .2, galv); barn = painted_steel("barn", "#6a2a20", .3); b.box(-34, 66, 0, -25, 80, 5, barn); b.quad([(-34, 65.9, 5), (-25, 65.9, 5), (-29.5, 65.9, 8.6)], barn); [b.quad([(-29.5, 65.5, 8.8), (x, 65.5, 4.9), (x, 80.4, 4.9), (-29.5, 80.4, 8.8)], sn) for x in (-34.4, -24.6)]
    wd = plain("pw", "#3a2f27"); wire = plain("wire", "#101010"); ps = [pole(b, 8.2 - k * .55, 9 + k * 26, 9, wd) for k in range(7)]; [hang(p, q, 1.1, .022, wire) for A, B_ in zip(ps, ps[1:]) for p, q in zip(A, B_)]; [hang(p, (p[0] + .5, -14, p[2]), .9, .022, wire) for p in ps[0]]
    for x in (-.45, .45): b.rod((2.6 + x, 150, .7), (2.6 + x, 149.9, .7), .20, glow("head", "#fff4d8", 260), 12)
    b.box(1.5, 150.2, .3, 3.6, 154, 1.5, plain("farcar", "#1a1b1e")); rr = random.Random(5); st_ = plain("tree", "#241d18"); 
    for _ in range(170): x = rr.choice((-120, -70, 60, 95, 150)) + rr.gauss(0, 22); hh = rr.uniform(3, 9); b.rod((x, 262, 0), (x, 262, hh), .22, st_, 5); [b.beam((x, 262, hh * rr.uniform(.4, .8)), (x + rr.uniform(-3, 3), 262, hh * rr.uniform(.9, 1.3)), .1, .1, st_) for _ in range(7)]
    b.done(); s = bpy.data.lights.new("sun", "SUN"); s.energy = 3.2; s.color = (1, .72, .42); s.angle = .02; o = link("sun", s); o.rotation_euler = Euler((math.radians(78), 0, math.radians(68))); return camera((-.6, -1, 2.0), (-2.4, 60, 4.8), 34, 40, 8), .78, ("#ddc9a4", 260, .85), 0
def kestrel_lake():
    """one cabin with its lights on"""
    world("#0b1a30", "#2f5272", "#8aa3ae", 1.25); b = Batch(); sn = SN(.1); log = mat("log", lambda n: n.bsdf(Base_Color=n.mix(n.noise(3, 8, .7, n.stretch(.4, 1, 6)), "#3d2415", "#6b452a"), Roughness=.75, Normal=n.bump(n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", n.pos_z(), 11))), .9, .06))); g = SN(.15); fir = plain("fir", "#0f1f1a", .9); tr = plain("trunk", "#1a120d", .9)
    b.quad([(-80, 0, .0), (80, 0, .0), (80, 26, .0), (-80, 26, .0)], mat("lakeice", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(.5, 8, .7), [(.42, 0.0), (.60, 1.0)]), "#1c2f3a", "#c4d0d6"), Roughness=n.ramp(n.noise(.5, 6), [(.42, .06), (.6, .55)])))); grid("shore", frange(-50, 50, 160), frange(23, 80, 90), lambda x, y: -.2 + 1.5 * (1 - math.exp(-(y - 23) / 5)) + .35 * fbm(x * .2, y * .2) + .05 * (y - 23), g); cx, cy, cz = -4.5, 33, 1.5
    b.box(cx - 5, cy, cz - .5, cx + 5, cy + 7, cz + 2.9, log); b.quad([(cx - 5, cy, cz + 2.9), (cx + 5, cy, cz + 2.9), (cx, cy, cz + 6.2)], log); [b.quad([(cx, cy - 1.2, cz + 6.5), (cx + s * 5.9, cy - 1.2, cz + 2.65), (cx + s * 5.9, cy + 7.6, cz + 2.65), (cx, cy + 7.6, cz + 6.5)], sn) for s in (-1, 1)]; [b.quad([(cx, cy - 1.25, cz + 6.5), (cx + s * 5.9, cy - 1.25, cz + 2.65), (cx + s * 5.9, cy - 1.25, cz + 3.0), (cx, cy - 1.25, cz + 6.9)], sn) for s in (-1, 1)]
    wn = mat("cabin", lambda n: n("ShaderNodeEmission", Color=n.mix(n.noise(1.1, 4), "#ffb45c", "#7a3c14"), Strength=1.5)); [b.box(cx + x0, cy - .03, cz + z0, cx + x1, cy, cz + z1, wn) for x0, x1, z0, z1 in ((-3.9, -1.7, .5, 2.2), (1.4, 3.8, .5, 2.2), (-1.0, 1.0, 3.2, 4.6))]; [b.box(cx + x - .04, cy - .06, cz + .5, cx + x + .04, cy, cz + 2.2, log) for x in (-3.2, -2.4, 2.2, 3.0)]; b.box(cx - .7, cy - .04, cz, cx + .5, cy, cz + 2.1, plain("cdoor", "#241109")); b.box(cx + 3.4, cy + 3, cz + 3, cx + 4.4, cy + 4, cz + 7.2, stone("chim", "#5b564f")); area((cx, cy - .5, cz + 1.4), (cx, 14, 0), 5, 420, (1, .55, .2, 1), 1.2)
    b.box(cx - 5.4, cy - 2.6, cz - .3, cx + 5.4, cy, cz - .1, log); [b.rod((cx + x, cy - 2.5, cz - 1.6), (cx + x, cy - 2.5, cz + .8), .07, log, 8) for x in (-5.2, -2.6, 0, 2.6, 5.2)]; b.box(cx - 5.3, cy - 2.55, cz + .72, cx + 5.3, cy - 2.45, cz + .82, log); rr = random.Random(6)
    for k in range(95): x = rr.uniform(-42, 42); y = rr.uniform(35, 74); (abs(x - cx) < 7 and y < 42) or pine(b, x, y, rr.uniform(6, 15) * (1 if y < 50 else 1.25), fir, tr, sn, k)
    for k, x in enumerate((-13.5, 5.5, 11.5, 16)): pine(b, x, 29 + k, rr.uniform(8, 12), fir, tr, sn, 200 + k)
    b.done(); return camera((2.2, 0, 1.5), (-.6, 33, 4.6), 33, 30, 6), 1.0, ("#4a6272", 130, .8), 700
def stannard():
    """the wall, from the bus stop"""
    world("#0a0e12", "#1c2222", "#4a463a", .9); b = Batch(); con = concrete("prison", "#8d887b", "#38342d", 1.8, 6.2); st = painted_steel("pr", "#33383a", .5); Y = 34
    b.box(-60, Y, 0, 60, Y + .8, 7.2, con); [b.box(x, Y - .25, 0, x + .7, Y, 7.4, con) for x in np.arange(-58, 60, 6.2)]; b.box(-60, Y - .15, 7.2, 60, Y + .95, 7.5, con); b.box(-60, Y + 22, 0, 60, Y + 34, 15, con); [b.box(x, Y + 21.9, z, x + .5, Y + 22, z + 1.5, glow("cell", "#ffdf9c", .5) if (int(x * 7.3 + z * 3) % 5) in (0, 3) else window_glass()) for x in np.arange(-56, 58, 2.4) for z in (8.6, 11.6)]
    tx = 7.5; b.box(tx, Y - .8, 0, tx + 3.6, Y + 2.8, 10.4, con); b.box(tx - .8, Y - 1.6, 10.4, tx + 4.4, Y + 3.6, 10.7, con); b.box(tx, Y - .8, 10.7, tx + 3.6, Y + 2.8, 11.5, con); b.box(tx + .1, Y - .7, 11.5, tx + 3.5, Y + 2.7, 13.0, glow("tower", "#d9ffe8", .7)); [b.box(tx + q * .87, Y - .82, 11.5, tx + q * .87 + .1, Y - .74, 13.0, st) for q in range(5)]; b.box(tx - .6, Y - 1.4, 13.0, tx + 4.2, Y + 3.4, 13.4, st); snow_cap(tx - .6, Y - 1.4, tx + 4.2, Y + 3.4, 13.4, .25, SN(), .3)
    coil = [(-34 + k * .055, Y + .4 + .42 * math.sin(k * .34), 7.95 + .42 * math.cos(k * .34)) for k in range(1240)]; tube(coil, .012, plain("razor", "#b9bdbf", .25, 1), "razor", False)
    for x in (-21, -7.5, 21): c = srgb("#ffb45c"); b.rod((x, Y - 3, 0), (x, Y - 3, 11), .11, st); b.box(x - .8, Y - 3.2, 11, x + .8, Y - 2.8, 11.3, st); b.box(x - .7, Y - 3.15, 10.94, x + .7, Y - 2.85, 11, glow("sodp", "#ffb45c", 70)); spot((x, Y - 3.1, 10.9), (x, Y - 2.2, 0), 9000, c, 130, .7, .2)
    spot((tx + 1.8, Y - 1.8, 12.6), (-4, 13, 0), 16000, (.86, 1, .94, 1), 26, .25, .12); b.box(tx + 1.6, Y - 1.9, 12.4, tx + 2.0, Y - 1.5, 12.8, glow("search", "#eafff4", 120)); ground(SN(.6), -50, 50, 1, Y, .22, .4, 180, lambda x, y: .9 * math.exp(-((y - 15) / 2.6) ** 2)); gl = clear_glass()
    bx = -7.4; [b.beam((bx + i, 9 + j, 0), (bx + i, 9 + j, 2.4), .07, .07, st) for i in (0, 3.4) for j in (0, 1.4)]; b.box(bx - .2, 8.8, 2.4, bx + 3.6, 10.6, 2.5, st); snow_cap(bx - .2, 8.8, bx + 3.6, 10.6, 2.5, .2, SN()); b.quad([(bx, 10.4, .3), (bx + 3.4, 10.4, .3), (bx + 3.4, 10.4, 2.3), (bx, 10.4, 2.3)], gl); b.box(bx + .4, 9.9, .45, bx + 3, 10.3, .52, st); b.box(bx + .5, 9.0, 2.34, bx + 2.9, 9.15, 2.4, glow("stopl", "#f0ffe8", 5)); someone(bx + 5.9, 10.4, 172)
    b.rod((bx + 4.6, 8.7, 0), (bx + 4.6, 8.7, 2.9), .04, st); b.box(bx + 4.3, 8.66, 2.2, bx + 4.9, 8.7, 2.9, plain("bus", "#2a4a7a")); t = lettering("BUS", .24, plain("busw", "#d9d9d2")); place(t, (bx + 4.6, 8.64, 2.45)); b.done(); return camera((-1.4, -2, 1.7), (-.4, Y, 6.4), 29, 22, 5), 1.05, ("#3a3a32", 80, .75), 700

if __name__ == "__main__":
    sm = int(sys.argv[1]) if len(sys.argv) > 1 else 160; os.makedirs(os.path.join(STILLS, "places"), exist_ok=True)
    for i, nm in enumerate(NAMES):
        if len(sys.argv) > 2 and nm not in sys.argv[2:]: continue
        reset(60 + i); cam, ex, haze, fl = globals()[nm](); bpy.context.view_layer.update()
        if fl: falling_snow(cam, fl, 1.8, 20, plain("flake", "#dfe6f0", .6), (.005, .014), seed=i)
        render("place_" + nm, W, H, sm, 50 if sm < 40 else 100); print(nm, finish("place_" + nm, os.path.join(STILLS, "places", nm + ".jpg"), 502, 244, ex, haze, grain=.012, shade=0, quality=84))
