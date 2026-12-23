"""CONTINUE: the block after midnight. A corner store still open, the elevated line crossing the street, last train going over."""
from props import *
from human import cached, marcus, move, WALK
W, H = 1136, 740

def build():
    reset(5); world("#0b1a38", "#24457a", "#8a7078", 1.7)
    b = Batch("street"); steel = painted_steel("elsteel", "#2b3336", .75); dark = plain("dark", "#0a0b0d", .8); wood = painted_steel("ties", "#3a2f27", .1); sn = snow_mat("snow", .45); dirty = snow_mat("banksnow", .85, "#b9bcc2")
    # ---- road: wet ruts between ridges of slush
    ruts = [(-2.75, .30), (-1.15, .34), (1.05, .34), (2.55, .28)]
    def cover(x, y):
        w = .20 * fbm(y * .3, x * .2, 3) + .05 * fbm(y * 2.5, x, 6); d = min(abs(x + w - c) / r for c, r in ruts); k = min(1, max(0, (d - .45) / 1.0)); k = k * k * (3 - 2 * k); return max(.16 + .30 * fbm(x * 3.5, y * 1.8, 5), k * (.42 + .50 * min(1, max(0, .5 + fbm(x * .8, y * .6, 8))))) * (1 - .8 * math.exp(-((y - 24.5) / 3.2) ** 2)) + (.25 if abs(x) > 3.7 else 0)
    def road(n):
        c = n.math("ADD", n("ShaderNodeAttribute", {"attribute_name": "cover"}).outputs["Fac"], n.math("MULTIPLY", n.math("SUBTRACT", n.noise(5, 10, .74), .5), 1.15)); f = n.ramp(c, [(.24, 0.0), (.34, .55), (.55, 1.0)])
        wet = n.ramp(n.noise(.8, 6), [(.36, .05), (.66, .5)]); asph = n.mix(n.noise(140, 3), "#07080a", "#1d1e20"); slush = n.mix(n.ramp(n.noise(3.2, 7, .7), [(.35, 0.0), (.7, 1.0)]), "#8b8e95", "#4a4744")
        h = n.math("ADD", n.math("MULTIPLY", f, .8), n.math("MULTIPLY", n.noise(26, 6, .65), n.math("ADD", n.math("MULTIPLY", f, .5), .05)))
        return n.bsdf(Base_Color=n.mix(f, asph, slush), Roughness=n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", 1, f), wet), n.math("MULTIPLY", f, .5)), Normal=n.bump(h, .7, .022), Specular_IOR_Level=.6)
    ys = frange(1, 26, 260, 1.4) + frange(26, 95, 60)[1:]
    grid("road", frange(-4.7, 4.7, 130), ys, lambda x, y: .028 * cover(x, y) - .02 * abs(x) / 4.7, mat("road", road), {"cover": cover}); b.quad([(-40, 23.4, -.03), (40, 23.4, -.03), (40, 30, -.03), (-40, 30, -.03)], mat("road", road))
    # ---- kerbs, pavements, ploughed banks
    con = stone("pavement", "#5b5853")
    for s in (-1, 1):
        for y0, y1 in ((1, 23), (30.5, 95)): b.box(s * 4.7, y0, -.05, s * 8.05, y1, .14, con)
        def bank(x, y, s=s): u = (abs(x) - 4.15) / 1.35; e = math.sin(math.pi * min(1, max(0, u))) if 0 < u < 1 else 0; g = min(1, max(0, (22.4 - y) / 1.2)) if y < 26 else min(1, max(0, (y - 31) / 1)); return .02 + g * e ** .8 * (.40 + .30 * fbm(x * 1.1, y * .55, s * 9) + .10 * fbm(x * 5, y * 5, 2)) - .06 * (1 - e)
        grid("bank", sorted(s * v for v in frange(4.1, 5.55, 26)), frange(2, 23, 260, 1.3), bank, dirty); grid("bank2", sorted(s * v for v in frange(4.1, 5.55, 8)), frange(30.5, 80, 60), bank, dirty)
        def walk(x, y, s=s): return .15 + .05 * max(0, .4 + fbm(x * 1.6, y * 1.2, 4 + s)) * (.25 + .75 * min(1, abs(abs(x) - 6.7) / .7))
        grid("walk", sorted(s * v for v in frange(5.3, 8.05, 24)), frange(2, 23, 160), walk, mat("walk", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(2.6, 8, .7), [(.40, 0.0), (.55, 1.0)]), "#c3c8d0", "#4c4946"), Roughness=n.ramp(n.noise(1.4), [(.4, .2), (.6, .75)]), Normal=n.bump(n.noise(18, 7), .5, .02))))
    # ---- the store, left: brick over a lit shopfront
    X = -8.0; Y0, Y1 = 10.4, 22.6; brk = brick("brickA", "#5a2c22", "#3a1c18", "#6a625a", .7); lime = stone("lime", "#7d776c"); pane = window_glass(); frame = plain("frame", "#23211f", .6)
    def wall_with_windows(x, y0, y1, z0, z1, wins, m, depth=.22, inward=-1):
        """a wall facing the street, cut into strips round its windows so the reveals are real"""
        edges = sorted({y0, y1, *[v for w in wins for v in w[:2]]})
        for a, c in zip(edges, edges[1:]):
            hole = sorted([w for w in wins if w[0] <= a + 1e-6 and w[1] >= c - 1e-6], key=lambda w: w[2]); z = z0
            for w in hole: b.box(x, a, z, x + inward * depth, c, w[2], m); z = w[3]
            b.box(x, a, z, x + inward * depth, c, z1, m)
    warm = [glow("room1", "#ffb566", 1.5), glow("room2", "#ffcf96", .8), glow("room3", "#8fb0e0", .5)]
    def sash(x, y0, y1, z0, z1, lit, seed, inward=-1):
        rr = random.Random(seed); xi = x + inward * .14; e = .06
        for a, c, d, g in ((y0, y0 + e, z0, z1), (y1 - e, y1, z0, z1), (y0, y1, z0, z0 + e), (y0, y1, z1 - e, z1), (y0, y1, (z0 + z1) / 2 - .03, (z0 + z1) / 2 + .04)): b.box(xi - .03, a, d, xi + .03, c, g, frame)
        b.box(x + inward * -.10, y0 - .1, z0 - .12, x + inward * .16, y1 + .1, z0, lime); b.box(x + inward * -.05, y0 - .12, z1, x + inward * .1, y1 + .12, z1 + .20, lime)
        snow_cap(min(x + inward * -.12, x + inward * .12), y0 - .08, max(x + inward * -.12, x + inward * .12), y1 + .08, z0 - .01, .07, sn)
        if lit is None: b.quad([(xi, y0, z0), (xi, y1, z0), (xi, y1, z1), (xi, y0, z1)], pane); drop = rr.choice((0, .35, .6, .9)); b.box(xi + inward * .03, y0 + .05, z1 - (z1 - z0) * drop * .5, xi + inward * .04, y1 - .05, z1, plain("blind", "#5a564d", .8))
        else:
            b.quad([(xi, y0, z0), (xi, y1, z0), (xi, y1, z1), (xi, y0, z1)], clear_glass()); xr = xi + inward * 1.6; b.quad([(xr, y0 - 1.5, z0 - .9), (xr, y1 + 1.5, z0 - .9), (xr, y1 + 1.5, z1 + .6), (xr, y0 - 1.5, z1 + .6)], lit)
            cu = plain("curtain", "#6d4a30", .9); w = (y1 - y0) * rr.uniform(.16, .34)
            for a, c in ((y0, y0 + w), (y1 - w * rr.uniform(.5, 1.2), y1)):
                n = 7
                for i in range(n): p, q = a + (c - a) * i / n, a + (c - a) * (i + 1) / n; b.quad([(xi + inward * (.08 + .04 * (i % 2)), p, z0), (xi + inward * (.08 + .04 * ((i + 1) % 2)), q, z0), (xi + inward * (.08 + .04 * ((i + 1) % 2)), q, z1), (xi + inward * (.08 + .04 * (i % 2)), p, z1)], cu)
    wins = [(y, y + 1.05, z, z + 1.75) for z in (4.9, 8.2) for y in (11.4, 13.7, 16.6, 18.0, 20.6)]
    wall_with_windows(X, Y0, Y1, 3.55, 11.0, wins, brk)
    for i, w in enumerate(wins): sash(X, *w, warm[1] if i == 3 else warm[0] if i == 7 else None, i)
    b.box(X, Y0, 10.9, X + .28, Y1, 11.15, lime); b.box(X, Y0, 11.15, X + .42, Y1, 11.35, lime); b.box(X - 12, Y0 - .02, 0, X - .23, Y0 + .3, 11.2, brk); snow_cap(X - .2, Y0, X + .44, Y1, 11.35, .14, sn)
    b.box(X - .05, 16.8, 5.0, X + .42, 17.45, 5.42, plain("ac", "#9a968c", .6)); b.box(X - .03, 16.65, 4.94, X + .3, 17.6, 5.0, steel)      # window unit nobody took in for winter
    # shopfront: sill, glass, a room with stock, a door, taped signs
    tile_ = brick("tilefront", "#2f4a3e", "#28443a", "#8a867c", .5); b.box(X, Y0, 0, X - .2, 16.0, .75, tile_); b.box(X, 17.35, 0, X - .2, Y1, .75, tile_)
    for y in (Y0, 13.2, 15.95, 17.3, 20.0, Y1 - .12): b.box(X - .02, y, 0, X - .2, y + .12, 3.0, frame)
    b.box(X - .02, Y0, 2.95, X - .22, Y1, 3.12, frame); g = clear_glass()
    for y0, y1, z0 in ((Y0, 16, .75), (17.35, Y1, .75), (16, 17.35, .1)): b.quad([(X - .1, y0, z0), (X - .1, y1, z0), (X - .1, y1, 2.95), (X - .1, y0, 2.95)], g)
    XB = X - 6.5; lino = plain("lino", "#8b8371", .35); wal = plain("shopwall", "#b8ae92", .8); b.box(XB, Y0, .08, X - .1, Y1, .14, lino); b.box(XB, Y0, .1, XB - .1, Y1, 3.4, wal); b.box(XB, Y1, .1, X - .2, Y1 + .1, 3.4, wal); b.box(XB, Y0, .1, X - .2, Y0 + .05, 3.4, wal); b.box(XB, Y0, 3.4, X - .2, Y1, 3.5, plain("shopceil", "#99937f", .9))
    for i, x in enumerate((X - 1.2, X - 3.0, X - 4.9)):
        for j, y in enumerate((11.4, 14.3, 17.4, 20.3)):
            if (i, j) != (0, 2): b.box(x - .1, y, 3.3, x + .1, y + 1.5, 3.36, glow("tubes", "#f4ffe2", 26))                      # one tube is out
    shelf(b, X - 1.25, 10.9, .2, X - .75, 15.4, 1.75, 4, 1); shelf(b, X - 3.2, 11, .2, X - 2.6, 20, 2.0, 5, 2); shelf(b, X - 1.3, 18.0, .2, X - .8, 22, 1.55, 4, 3); shelf(b, XB, 11, .2, XB + .5, 22, 2.4, 6, 4)
    paper = [plain("paper%d" % i, c, .8) for i, c in enumerate(("#d8d2c0", "#c9a23a", "#b33a2a", "#cfd6d8", "#d9b9b0"))]
    for y, z, w, h, k in ((10.75, 1.9, .55, .75, 0), (11.35, 2.15, .4, .5, 1), (12.0, 1.75, .62, .45, 2), (12.45, 2.35, .3, .42, 3), (13.5, 2.0, .7, .9, 4), (14.6, 2.3, .45, .45, 1), (17.7, 1.9, .5, .7, 0), (18.4, 2.2, .7, .5, 2), (20.5, 1.9, .8, .6, 3), (16.2, 1.5, .3, .4, 0)):
        t = R.uniform(-.05, .05); b.quad([(X - .085, y, z + t), (X - .085, y + w, z - t), (X - .085, y + w, z + h - t), (X - .085, y, z + h + t)], paper[k])
    # awning: torn canvas on a steel frame, snow in its belly
    aw = mat("awning", lambda n: snowed(n, n.mix(n.ramp(n.noise(1, 5, .6, n.stretch(.6, 4, .6)), [(.4, 0.0), (.7, .8)]), "#4a1512", "#1b0b0a"), .8, .80, scale=2.4))
    grid("awn", frange(X, X + 1.35, 14), frange(Y0 + .1, 16.4, 60), lambda x, y: 3.5 - (x - X) * .62 - .10 * math.sin(math.pi * (x - X) / 1.35) * (1 + .6 * fbm(y * .7, 1)) - .03 * abs(math.sin(y * 2.2)), aw); b.box(X + 1.33, Y0 + .1, 2.44, X + 1.37, 16.4, 2.66, aw, .0); snow_cap(X + .02, Y0 + .3, X + .7, 16.2, 3.16, .10, sn)
    # projecting sign: a steel box with a yellowed plastic face, one tube dying behind it
    SY, sx0, sx1, sz0, sz1 = 12.6, X + .35, X + 3.05, 4.05, 7.15; b.box(sx0, SY, sz0, sx1, SY + .42, sz1, painted_steel("signbox", "#3b1512", .7))
    def face(n):
        z = n.pos_z(); x = n("ShaderNodeSeparateXYZ", Vector=n.pos()).outputs["X"]; tubes = n.math("ADD", .62, n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", x, 5.2))), .38)); dead = n.ramp(n.math("SUBTRACT", x, sx0), [(.10, .45), (.45, 1.0)])
        grime = n.math("SUBTRACT", 1, n.math("MULTIPLY", n.ramp(n.noise(1, 6, .65, n.stretch(5, 5, 1.0)), [(.45, 0.0), (.75, 1.0)]), .55)); return n("ShaderNodeEmission", Color=n.mix(n.noise(1.2), "#ffe2a6", "#ffcf78"), Strength=n.math("MULTIPLY", n.math("MULTIPLY", tubes, dead), n.math("MULTIPLY", grime, 1.7)))
    red, navy = glow("signred", "#b3130a", .9), glow("signnavy", "#120b10", .5); mid = (sx0 + sx1) / 2; f1 = SY - .012
    b.quad([(sx0 + .1, SY - .004, sz0 + .98), (sx1 - .1, SY - .004, sz0 + .98), (sx1 - .1, SY - .004, sz1 - .1), (sx0 + .1, SY - .004, sz1 - .1)], mat("signface", face)); b.quad([(sx0 + .1, SY - .004, sz0 + .1), (sx1 - .1, SY - .004, sz0 + .1), (sx1 - .1, SY - .004, sz0 + .92), (sx0 + .1, SY - .004, sz0 + .92)], mat("signfoot", lambda n: n("ShaderNodeEmission", Color="#8f130b", Strength=.9)))
    place(lettering("DELMAR", .88, red, track=.02), (mid, f1, sz0 + 2.02)); place(lettering("FOODS", .70, navy, track=.10), (mid, f1, sz0 + 1.22)); place(lettering("LIQUOR  MILK  LOTTO", .30, glow("signcream", "#ffe9c4", 1.6), track=.02), (mid, f1, sz0 + .40))
    for z in (4.6, 6.6): b.beam((X, SY + .2, z), (sx0, SY + .2, z), .06, .06, steel)
    b.beam((X, SY + .2, 8.3), (sx1 - .3, SY + .2, sz1), .025, .025, steel); snow_cap(sx0 - .02, SY - .03, sx1 + .02, SY + .45, sz1, .16, sn)
    # ---- right: a stone three-flat with a fire escape, mostly in shadow
    X2 = 8.0; st2 = stone("greystone", "#4b4a4c"); w2 = [(y, y + 1.1, z, z + 1.9) for z in (1.9, 5.2, 8.5) for y in (9.0, 11.6, 15.5, 18.2, 20.9)]; wall_with_windows(X2, 7.6, 22.8, 0, 12, w2, st2, inward=1)
    for i, w in enumerate(w2): sash(X2, *w, warm[0] if i == 6 else warm[2] if i == 13 else warm[1] if i == 8 else None, 40 + i, 1)
    b.box(X2 - .45, 7.6, 11.6, X2, 22.8, 12.0, lime); snow_cap(X2 - .46, 7.6, X2 + .3, 22.8, 12.0, .16, sn); b.box(X2, 7.6, 0, X2 + 12, 7.9, 12, st2)
    for z in (4.75, 8.05):
        for k in range(9): b.box(X2 - 1.15 + k * .12, 14.6, z, X2 - 1.09 + k * .12, 19.6, z + .03, steel)
        for y in (14.6, 19.6): b.beam((X2 - 1.15, y, z), (X2, y, z), .05, .06, steel); b.beam((X2 - 1.15, y, z), (X2, y, z - .9), .04, .04, steel); b.rod((X2 - 1.15, y, z), (X2 - 1.15, y, z + 1.0), .02, steel)
        for h in (.5, 1.0): b.rod((X2 - 1.15, 14.6, z + h), (X2 - 1.15, 19.6, z + h), .016, steel)
        for k in range(26): b.rod((X2 - 1.15, 14.6 + k * .2, z), (X2 - 1.15, 14.6 + k * .2, z + 1), .008, steel, 5)
    for s in (0, .5): b.beam((X2 - .95 + s, 15.0, 4.8), (X2 - .95 + s, 18.8, 8.05), .04, .14, steel)
    for k in range(13): b.box(X2 - .95, 15.05 + k * .29, 4.95 + k * .245, X2 - .45, 15.25 + k * .29, 4.97 + k * .245, steel)
    # ---- the elevated line over the cross street, with the last train on it
    EY0, EY1, base = 24.6, 28.8, 5.35
    for x in (-13, -5.35, 5.35, 13):
        for y in (EY0 + .3, EY1 - .3): b.ibeam((x, y, 0), (x, y, base), .42, .42, steel, .04, (0, 1, 0)); b.box(x - .4, y - .4, 0, x + .4, y + .4, .35, con)
        b.ibeam((x, EY0 - .3, base + .28), (x, EY1 + .3, base + .28), .4, .56, steel, .04); b.beam((x, EY0 + .3, 3.9), (x, EY0 + 1.6, base), .1, .1, steel); b.beam((x + (.3 if x < 0 else -.3), EY0 + .3, 4.0), (x + (1.6 if x < 0 else -1.6), EY0 + .3, base + .5), .12, .12, steel)
    for y in (EY0, EY0 + 1.5, EY1 - 1.5, EY1):
        b.ibeam((-40, y, base + .95), (40, y, base + .95), .36, .9, steel, .035)
        if y == EY0: [b.box(-24 + k * .92, y - .17, base + .53, -24 + k * .92 + .05, y - .02, base + 1.38, steel) for k in range(52)]
    for k in range(110): t = -25 + k * .46 + R.uniform(-.03, .03); b.box(t, EY0 - .55 + R.uniform(-.06, .06), base + 1.4, t + .22, EY1 + .55, base + 1.58, wood)
    for y in (EY0 + .8, EY0 + 2.25): b.box(-40, y, base + 1.58, 40, y + .07, base + 1.72, plain("rail", "#6a5a50", .3, .9))
    b.box(-40, EY0 - .62, base + 1.58, 40, EY0 - .2, base + 1.63, wood)
    for k in range(22): b.rod((-25 + k * 2.4, EY0 - .6, base + 1.5), (-25 + k * 2.4, EY0 - .6, base + 2.6), .025, steel, 6)
    for h in (2.05, 2.6): b.rod((-40, EY0 - .6, base + h), (40, EY0 - .6, base + h), .022, steel, 6)
    snow_cap(-14, EY0 - .6, 14, EY0 - .22, base + 1.63, .05, sn, .2)
    for k in (-2, -1, 0, 1): coach(b, 1.2 + k * 14.95, EY0 + .35, base + 2.05)
    # ---- the street beyond the tracks
    far = [brick("brickB", "#4b332a", "#33231e", "#55504a", .8), stone("farstone", "#45444a"), brick("brickC", "#5b3b2c", "#432a20", "#5a534c", .7)]; lit = glow("farwin", "#ffc27a", 1.6); lit2 = glow("farwin2", "#cfe0ff", .9)
    for s in (-1, 1):
        y = 31.5
        while y < 92:
            L_ = R.uniform(6, 11); hh = R.uniform(6.5, 13); x = s * (8 + R.choice((0, 0, .8, 2.5))); m = R.choice(far); b.box(x, y, 0, x + s * 10, y + L_ - R.choice((.1, .1, 1.6)), hh, m); snow_cap(min(x, x + s * 3), y, max(x, x + s * 3), y + L_ - .2, hh, .15, sn, .5)
            for z in np.arange(1.6, hh - 1.6, 3.1):
                for q in np.arange(y + .8, y + L_ - 1.6, 2.1):
                    r = R.random(); b.box(x - s * .01, q, z, x - s * .02, q + .95, z + 1.5, lit if r < .16 else lit2 if r < .20 else pane); b.box(x - s * .1, q - .1, z - .12, x, q + 1.05, z, lime)
            y += L_
    tower = mat("tower", lambda n: n("ShaderNodeEmission", Color=n.mix(n.math("GREATER_THAN", n("ShaderNodeTexWhiteNoise", Vector=n("ShaderNodeVectorMath", {"operation": "FLOOR"}, i0=n.stretch(.55, .55, .32)).outputs[0]).outputs[0], .80), "#10151f", "#d9a866"), Strength=.55))
    for x, y, w, h in ((-38, 210, 16, 60), (-12, 240, 13, 84), (4, 230, 15, 66), (21, 260, 20, 104), (47, 240, 15, 58)): b.box(x, y, 0, x + w, y + 10, h, tower)
    b.rod((31, 262, 104), (31, 262, 128), .5, dark); b.box(30.4, 261, 127, 31.6, 263, 128.4, glow("beacon", "#ff2010", 60))
    # ---- street furniture: lamps, signal, pole and its wires, meter, bins
    def lamp(x, y, sgn, power, temp=2050):
        b.rod((x, y, .1), (x, y, 7.4), .075, steel, 12); b.rod((x, y, .1), (x, y, .9), .13, steel, 12); tube([(x, y, 7.3), (x, y, 7.9), (x + sgn * .8, y, 8.15), (x + sgn * 1.9, y, 8.2)], .045, steel); b.box(x + sgn * 1.8, y - .13, 8.1, x + sgn * 2.45, y + .13, 8.27, steel); b.box(x + sgn * 1.88, y - .09, 8.06, x + sgn * 2.35, y + .09, 8.1, glow("sodium", "#ff9a3c", 60)); spot((x + sgn * 2.1, y, 8.03), (x + sgn * 2.1, y, 0), power, kelvin(temp), 142, .6, .12)
    lamp(5.0, 13.2, -1, 5200); lamp(-5.0, 40, 1, 5200); lamp(5.0, 58, -1, 5200); lamp(-5.0, 77, 1, 5200)
    b.box(-1.9, 26.2, base - .06, -1.1, 26.5, base + .02, glow("worklamp", "#ffb869", 25)); spot((-1.5, 26.35, base - .1), (-1.5, 26.35, 0), 1400, kelvin(2300), 150, .7, .1); b.rod((4.95, 22.4, .1), (4.95, 22.4, 4.3), .06, steel); b.box(4.78, 22.05, 3.3, 5.12, 22.4, 4.35, painted_steel("signal", "#5a4a14", .3)); b.rod((4.95, 22.0, 4.14), (4.95, 22.06, 4.14), .11, glow("red", "#ff1c0c", 42), 18); point((4.95, 21.8, 4.14), 22, (1, .06, .02, 1), .1)
    for z in (3.82, 3.5): b.rod((4.95, 22.0, z), (4.95, 22.06, z), .11, plain("deadlens", "#0f1210", .2), 18)
    pw = painted_steel("pole", "#3c3027", .05); b.rod((-5.05, 20.9, 0), (-5.12, 20.9, 11.6), .15, pw, 14); b.beam((-6.3, 20.9, 10.6), (-3.9, 20.9, 10.7), .1, .12, pw); b.beam((-6.0, 20.9, 9.7), (-4.2, 20.9, 9.62), .09, .1, pw); b.rod((-4.75, 20.7, 8.2), (-4.75, 20.7, 9.3), .24, steel, 16); wire = plain("wire", "#050506", .7)
    for x0, z0, x1, y1, z1, sag, r in ((-6.2, 10.7, -7.0, 2, 10.9, .7, .012), (-5.5, 10.72, -5.6, 2, 10.6, .9, .012), (-4.0, 10.75, -4.1, 2, 10.9, .6, .012), (-5.8, 9.75, -5.2, 2, 9.5, 1.1, .02), (-4.3, 9.66, 8, 13.8, 9.2, .5, .012), (-4.2, 9.66, 8, 17.2, 10.3, .8, .010), (-5.1, 8.9, -8, 17.4, 8.0, .3, .014), (-5.1, 8.8, -8, 13.9, 7.6, .55, .012), (-5.0, 10.6, -3.9, 60, 10.2, 1.4, .012), (-5.0, 9.6, -5.4, 60, 9.4, 1.8, .02), (-4.1, 9.6, 5.0, 13.2, 7.5, .7, .011)): hang((x0, 20.9, z0), (x1, y1, z1), sag, r, wire)
    for x, y in ((-5.35, 9.3), (-5.35, 16.2), (5.4, 11.0)): b.rod((x, y, .1), (x, y, 1.15), .03, steel); b.box(x - .09, y - .06, 1.12, x + .09, y + .06, 1.45, plain("meter", "#4d5358", .4, .6)); snow_cap(x - .1, y - .07, x + .1, y + .07, 1.45, .05, sn)
    # bags waiting for the Tuesday truck, a news box
    for x, y, r in ((-6.0, 17.9, .38), (-5.7, 18.5, .34), (-6.25, 18.6, .30), (-5.95, 18.2, .25)):
        grid("bag", frange(x - r, x + r, 14), frange(y - r, y + r, 14), lambda u, v, x=x, y=y, r=r: .12 + r * 1.5 * math.sqrt(max(0, 1 - ((u - x) ** 2 + (v - y) ** 2) / r ** 2)) * (.8 + .35 * fbm(u * 6, v * 6, x)), plain("binbag", "#0a0a0c", .28))
    b.box(-5.95, 14.1, .15, -5.5, 14.55, 1.1, painted_steel("newsbox", "#1f3f6a", .5)); snow_cap(-5.97, 14.08, -5.48, 14.57, 1.1, .12, sn)
    b.done(); 
    # ---- cars left out since the last plough
    car(-3.55, 9.9, 1.5, "#22303f", 1.0, 1); car(-3.5, 16.0, -1, "#3a1a18", .7, 2); car(3.95, 5.2, 0, "#2b2d30", 1.25, 3); car(3.55, 17.7, 2, "#1c2620", 1.0, 5); car(3.6, 36, 0, "#2a2d33", 1, 6); car(-1.9, 47, 180, "#15181d", 0, 7); car(1.9, 41, 0, "#15181d", 0, 8, True)
    move(cached("walk", lambda: marcus(WALK)[1]), (.15, 12.4, .02), 176)                                # Marcus, going home
    return camera((1.75, .2, 1.62), (-2.05, 16, 4.3), 30, 15, 4.0)

if __name__ == "__main__":
    pct = int(sys.argv[1]) if len(sys.argv) > 1 else 100; sm = int(sys.argv[2]) if len(sys.argv) > 2 else 220
    cam = build(); bpy.context.view_layer.update(); falling_snow(cam, 2600, 1.6, 24, plain("flake", "#dfe6f0", .6))
    if "blend" in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CACHE, "continue.blend"))
    if "post" not in sys.argv: render("continue", W, H, sm, pct)
    print(finish("continue", os.path.join(STILLS, "continue.jpg"), 568, 370, 1.5, ("#241f24", 75, .75), grain=.014))
