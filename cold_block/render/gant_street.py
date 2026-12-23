"""The street under Gant Yard station, seen from the platform: wet asphalt, slush, lamplight, the legs of the structure.
and the signal mast that hangs over the crossing, one picture for each phase. Run: python render/gant_street.py [street] [signals] [preview]"""
from topdown import *
import station as St
X0, X1, Y0, Y1 = St.STREET; L1, L2, L3, L4 = [l[0] for l in St.LANES]; I0, I1, J0, J1 = St.ISLAND
def asphalt(n):
    q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); x, y = q.outputs["X"], q.outputs["Y"]; P = n.pos(); gauss = lambda v, c, w: n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", n.math("DIVIDE", n.math("SUBTRACT", v, c), w), 2), -1)); M = lambda a, b: n.math("MAXIMUM", a, b); mul = lambda a, b: n.math("MULTIPLY", a, b)
    edge = lambda v, a, b, w: n.ramp(n.math("ADD", n.math("DIVIDE", n.math("SUBTRACT", v, a), w), .5), [(0, 0.0), (1, 1.0)]); cross = mul(edge(x, 39.2, 0, 1.6), n.math("SUBTRACT", 1, edge(x, 47.3, 0, 1.6)))
    add = lambda *v: v[0] if len(v) == 1 else n.math("ADD", v[0], add(*v[1:])); sub = lambda a, b: n.math("SUBTRACT", a, b); wander = mul(sub(n.noise(.25, 3, .5, P), .5), .5); y2, x2 = add(y, wander), add(x, wander)
    # slush lies between the wheel tracks and against the kerbs; the structure overhead keeps the middle of the road wet but bare
    lanes = add(mul(gauss(y2, L1, .36), .30), mul(gauss(y2, L2, .36), .30), mul(gauss(y2, -6.75, .55), .55), mul(gauss(y2, -3.65, .30), .22), mul(gauss(y2, -.7, .5), .28), mul(gauss(y2, 7.75, .5), .26))
    across = add(mul(gauss(x2, L3, .42), .28), mul(gauss(x2, L4, .42), .28), mul(gauss(x2, 43.25, .5), .34)); cover = add(mul(lanes, sub(1, mul(cross, .9))), mul(across, cross))
    r = add(cover, .14, mul(sub(n.noise(1.3, 9, .70, P), .5), 1.15)); s = n.ramp(r, [(.36, 0.0), (.60, 1.0)]); wetn = n.noise(.8, 7, .6, P)
    road = n.mix(n.noise(9, 7, .7, P), "#101113", "#26272a"); patch = n.ramp(n.noise(.35, 3, .5, P), [(.60, 0.0), (.61, .5)]); road = n.mix(patch, road, "#0a0a0b")
    dash = lambda c, w: mul(n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", y, c)), w), n.ramp(n.noise(4, 7, .7, P), [(.42, 0.0), (.6, .8)])); road = n.mix(mul(M(dash(-3.76, .045), dash(-3.54, .045)), n.math("SUBTRACT", 1, cross)), road, "#8a6d2c")
    # crosswalk bars and stop lines: worn paint, all of it placed by station.py so the cars stop where it says
    near = lambda v, c, w: n.math("LESS_THAN", n.math("ABSOLUTE", sub(v, c)), w); worn = n.ramp(n.noise(3, 7, .7, P), [(.40, 0.0), (.6, .75)]); bars = lambda v: n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", v, 1.15)), .5); on_street = mul(near(x, 43.25, 3.9), 1.0)
    zeb = 0
    for c, w, ax in St.CROSSWALKS: zeb = M(zeb, mul(bars(y), near(x, c, w)) if ax == "x" else mul(mul(bars(add(x, .35)), near(y, c, w)), on_street))
    zeb = M(zeb, M(mul(near(x, St.STOP[0], .2), near(y, L1, 1.2)), M(mul(near(x, St.STOP[1], .2), near(y, L2, 1.2)), mul(near(y, St.STOP[3], .2), near(x, (39.4 + I0) / 2, (I0 - 39.4) / 2 - .1))))); road = n.mix(mul(zeb, worn), road, "#66665f")
    slush = n.mix(n.noise(3, 8, .7, P), "#73757a", "#37373a"); c = n.mix(s, road, slush); return n.bsdf(Base_Color=c, Roughness=n.mix(s, n.ramp(wetn, [(.38, .13), (.66, .38)]), .7), Specular_IOR_Level=.55, Normal=n.bump(n.math("ADD", mul(s, 2.0), mul(n.noise(12, 7, .7, P), n.mix(s, .15, 1.5))), .7, .03))
def build():
    reset(6); world("#3d5a88", "#3d5a88", "#34456a", .20); b = Batch("street"); sn = snow_mat("bank", .85, "#6f757e"); walk = mat("walk", lambda n: snowed(n, "#5d5b57", .8, .55, n.bump(n.noise(9, 7), .4, .02)))
    b.quad([(X0 - 2, Y0 - 3, 0), (X1 + 2, Y0 - 3, 0), (X1 + 2, Y1 + 3, 0), (X0 - 2, Y1 + 3, 0)], mat("asphalt", asphalt)); steel = painted_steel("leg", "#9c8a4a", .55, True); conc = stone("footing", "#3d3b37")
    for x0, x1 in ((X0 - 2, 38.8), (47.8, X1 + 2)): b.box(x0, Y0 - 3, 0, x1, -7.4, .15, walk); b.box(x0, 11.35, 0, x1, Y1 + 3, .15, walk)
    for x in np.arange(3.5, 38, 7.6):                                                      # the structure's legs stand in the middle of the road
        for y in (1.0, 6.4): b.box(x - .45, y - .45, 0, x + .45, y + .45, .35, conc); b.ibeam((x, y, .3), (x, y, 5.6), .36, .36, steel, .03, (0, 1, 0)); snow_cap(x - .44, y - .44, x + .44, y + .44, .34, .10, sn)
    # the island between the cross street's lanes: granite kerb, trodden snow in patches, a striped nose at the mast's foot
    kerb = stone("kerb", "#7d7a72", snow=False); mid = (I0 + I1) / 2; b.box(I0, J0 + .3, 0, I1, J1, .15, kerb); b.rod((mid, J0 + .3, 0), (mid, J0 + .3, .15), (I1 - I0) / 2, kerb, 24); b.box(I0 + .09, J0 + .4, .15, I1 - .09, J1, .16, stone("island top", "#2f2e2c", snow=False))
    yy = J0 + 1.0; ri = random.Random(9)
    while yy < J1 - .5: ln = ri.uniform(.5, 1.5); grid("trodden", frange(I0 + .05, I1 - .05, 14), frange(yy, yy + ln, int(ln * 22)), lambda x, y, y0=yy, ln=ln: .13 + .16 * min(1, 4 * (x - I0) , 4 * (I1 - x)) * max(0, 1 - (2 * abs(y - y0 - ln / 2) / ln) ** 4) * (.4 + 1.1 * fbm(x * 3 + y0, y * 1.7, 5)), sn); yy += ln + ri.uniform(.05, .5)
    b.box(42.8, 5.95, 0, 43.7, 6.85, .35, conc); b.ibeam((43.25, 6.4, .3), (43.25, 6.4, 5.6), .36, .36, steel, .03, (0, 1, 0))
    before = set(bpy.data.objects); mast()                                                # here only for the shadow it throws: the mast itself is a picture of its own, above the cars
    for o in set(bpy.data.objects) - before: o.visible_camera = o.visible_diffuse = o.visible_glossy = False
    r = random.Random(4)
    for y, sg in ((-7.0, 1), (10.95, -1)):                                                # ploughed ridges along both kerbs
        for a, c in ((X0 - 1, 38.4), (48, X1 + 1)): sd = r.uniform(0, 90); grid("ridge", frange(a, c, int((c - a) * 7)), frange(y - .5, y + .55, 12), lambda x, yy: -.02 + .42 * max(0, 1 - ((yy - y) / .5) ** 2) * (.55 + .7 * fbm(x * .9 + sd, yy * 2, 2)), sn)
    for x, y in St.STREET_LAMPS:                                                           # only their light: the heads hang above the cars, so they cannot be part of the ground
        col = [a * .55 + b * .45 for a, b in zip(kelvin(2700), (1, 1, 1))]; q = y + (.6 if y < 3 else -1.6); aim = -3.4 if y < 3 else q; matte = area((x, q, 7.5), (x, aim, 0), .6, 420, col, None, math.radians(150)); matte.visible_glossy = False; area((x, q, 7.4), (x, aim, 0), 1.6, 12, col, None, math.radians(120))
    for x, y, w, p, k in ((9.5, 11.6, 4.5, 80, 5200), (27.0, 11.6, 3.0, 50, 3000)): area((x, y, 1.9), (x, y - 4, 0), w, p, kelvin(k), 1.2)                                         # shop fronts that stay lit all night
    b.done(.004)

# ------------------------------------------------------------------ the signal mast
ARM = 4.3                                                                                 # height of the arms
RISE = ARM * math.tan(math.radians(St.LEAN))                                              # how far north of its foot the lean draws them
SPAN = (St.MAST[0] - 3.4, St.MAST[1] + RISE - 8.1, St.MAST[0] + 3.4, 4.1)                             # x0, y0, x1, y1 of the pictures, on the street
# where each signal hangs, and which way its traffic goes: east and west over the avenue, north and south beside the mast
OUT = .58                                                                                 # the arm's two signals hang this far out from it
HEADS = [((St.MAST[0] - OUT, L1 - RISE, ARM - .1), (1, 0, 0)), ((St.MAST[0] + OUT, L2 - RISE, ARM - .1), (-1, 0, 0)), ((St.MAST[0] + .72, St.MAST[1] - .1, ARM - .1), (0, 1, 0)), ((St.MAST[0] - .72, St.MAST[1] + .1, ARM - .1), (0, -1, 0))]
LENS = (-.31, -.81, -1.31)                                                                # red, yellow, green along the housing
def frame(to): d = Vector(to); a = math.radians(24 if d.y >= 0 else 10); return d * math.cos(a) + Vector((0, 0, math.sin(a))), Vector((0, 0, math.cos(a))) - d * math.sin(a)
def head(b, at, to, lit):
    """one three-lamp signal, tipped back so its face reads from above: red farthest from the driver it faces. at = where it hangs, to = the way its traffic goes"""
    d = Vector(to); u, n_ = frame(to); v = u.cross(n_); o = Vector(at); q = lambda i, j, k: o + u * i + v * j + n_ * k
    shell_, face, rim = painted_steel("housing", "#b8871b", .10, False, .42), plain("face", "#0b0b0c", .5), plain("visor", "#0d0d0e", .45); L_, w = 1.62, .60
    b.beam(q(-L_, 0, 0), q(0, 0, 0), w, .24, shell_, n_); b.beam(q(-L_ + .04, 0, .125), q(-.04, 0, .125), w - .09, .02, face, n_); b.beam(q(-.1, 0, -.12), q(OUT + .12 if d.x else .34, 0, .02), .10, .08, rim, n_)
    for k, (name, off, on) in enumerate((("red", "#2e0705", "#ff2312"), ("yellow", "#33220a", "#ff7206"), ("green", "#05281a", "#18ff70"))):
        c = LENS[k]; m = glow("lens_%s_on" % name, on, 2.4) if lit == k else plain("lens_" + name, off, .18, 0, Coat_Weight=.6); b.rod(q(c, 0, .12), q(c, 0, .165), .195, m, 28)
        for t in range(12):                                                               # the visor: half a tube round the side the snow falls from
            g0, g1 = [math.radians(-84 + 168 * (t + e) / 12) for e in (0, 1)]; p0, p1 = [(c + .222 * math.cos(g), .222 * math.sin(g)) for g in (g0, g1)]; b._add(rim, [tuple(q(*p0, .12)), tuple(q(*p1, .12)), tuple(q(p1[0] + .03, p1[1], .34)), tuple(q(p0[0] + .03, p0[1], .34))], [(0, 1, 2, 3)])
    s = snow_mat("signal snow"); e = q(-.02, 0, .13); hx, hy = (.10, w / 2) if abs(d.x) > .5 else (w / 2, .10); snow_cap(e.x - hx, e.y - hy, e.x + hx, e.y + hy, e.z, .10, s, .03, .05)
def mast(avenue=None, street=None):
    """avenue, street = the lamp that is lit for each road: 0 red, 1 yellow, 2 green"""
    x, y = St.MAST; b = Batch("mast"); steel = painted_steel("mast green", "#46564c", .35, False, .45); conc = stone("mast foot", "#8a867c"); sn = snow_mat("signal snow", .45, "#b9c0c9"); yl = plain("hazard", "#b8871b", .6)
    b.rod((x, y, .1), (x, y, .62), .40, conc, 28); [b.rod((x, y, z), (x, y, z + .10), .407, yl, 28) for z in (.22, .44)]; b.rod((x, y, .62), (x, y, .68), .24, steel, 20); b.rod((x, y, .6), (x, y, ARM + .25), .115, steel, 20); b.rod((x, y, ARM + .25), (x, y, ARM + .33), .16, steel, 20)
    end = min(L1, L2) - RISE - .55                                                                 # the long arm over the avenue: two tubes with lacing, so the mast shows between them
    for s in (-1, 1): b.rod((x + s * .19, y + .12, ARM), (x + s * .19, end, ARM), .045, steel, 12)
    k = 0; yy = y - .30
    while yy > end: b.rod((x - .19, yy, ARM), (x + .19, yy, ARM), .028, steel, 8); b.rod((x - .19 * (1 - 2 * (k % 2)), yy, ARM), (x + .19 * (1 - 2 * (k % 2)), max(end, yy - .62), ARM), .022, steel, 8); yy -= .62; k += 1
    b.rod((x - .23, end, ARM), (x + .23, end, ARM), .05, steel, 10); b.beam((x - .95, y, ARM), (x + .95, y, ARM), .11, .11, steel)
    for s in (-1, 1):                                                                     # snow that has half fallen off the tubes
        for q in range(3): y0 = y - .2 - (q + R.uniform(0, .6)) * (y - end) / 3.3; ln = R.uniform(.2, .95); tube([(x + s * .19, y0 - ln * i / 6, ARM + .012 + .040 * math.sin(math.pi * i / 6) ** .5) for i in range(7)], .030, sn, "armsnow")
    snow_cap(x - .17, y - .17, x + .17, y + .17, ARM + .33, .13, sn, .03, .04); snow_cap(x - .24, y - .20, x + .30, y + .30, .60, .07, sn, .05, .04)
    for i, (at, to) in enumerate(HEADS): head(b, at, to, avenue if i < 2 else street)
    b.done(.008)
PHASES = [(2, 0), (1, 0), (0, 0), (0, 2), (0, 1)]                                         # avenue, cross street: the order in game_intro.py
def lit_at(i):
    """where the lit lamps of phase i are drawn, and their colour"""
    for q, (at, to) in enumerate(HEADS): k = PHASES[i - 1][q // 2]; u, n_ = frame(to); p = Vector(at) + u * LENS[k] + n_ * .165; yield p.x, p.y + p.z * math.tan(math.radians(St.LEAN)), ((1, .16, .07), (1, .62, .10), (.14, 1, .48))[k]
def signals(k):
    for i, (a, s) in enumerate(PHASES, 1):
        reset(6); world("#5a6c90", "#44526e", "#20242e", .5); mast(a, s); area((46.2, -5.5, 9), (43.2, -2.5, 4), 1.2, 520, kelvin(3000)); area((38, 6, 9), (43.2, -1, 4), 2.0, 160, kelvin(6500)); shoot("signal%d" % i, SPAN[0], SPAN[2], SPAN[1], SPAN[3], St.PPM * St.FAR * 2, k, St.LEAN, 0, bounces=4)
if __name__ == "__main__":
    pv = "preview" in sys.argv
    if "signals" in sys.argv: signals(24 if pv else 128)
    if "signals" not in sys.argv or "street" in sys.argv: build(); shoot(("pv_" if pv else "") + "street", X0, X1, Y0, Y1, St.PPM * St.FAR * (1 if pv else 1.4), 24 if pv else 80, 0, clear=False, top=40)
