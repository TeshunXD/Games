"""The street under Gant Yard station, seen from the platform: wet asphalt, slush, lamplight, the legs of the structure.
Run: python render/gant_street.py [preview]"""
from topdown import *
import station as St
X0, X1, Y0, Y1 = St.STREET
def asphalt(n):
    q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); x, y = q.outputs["X"], q.outputs["Y"]; P = n.pos(); gauss = lambda v, c, w: n.math("EXPONENT", n.math("MULTIPLY", n.math("POWER", n.math("DIVIDE", n.math("SUBTRACT", v, c), w), 2), -1)); M = lambda a, b: n.math("MAXIMUM", a, b); mul = lambda a, b: n.math("MULTIPLY", a, b)
    edge = lambda v, a, b, w: n.ramp(n.math("ADD", n.math("DIVIDE", n.math("SUBTRACT", v, a), w), .5), [(0, 0.0), (1, 1.0)]); cross = mul(edge(x, 39.2, 0, 1.6), n.math("SUBTRACT", 1, edge(x, 47.3, 0, 1.6)))
    add = lambda *v: v[0] if len(v) == 1 else n.math("ADD", v[0], add(*v[1:])); sub = lambda a, b: n.math("SUBTRACT", a, b); wander = mul(sub(n.noise(.25, 3, .5, P), .5), .5); y2, x2 = add(y, wander), add(x, wander)
    # slush lies between the wheel tracks and against the kerbs; the structure overhead keeps the middle of the road wet but bare
    lanes = add(mul(gauss(y2, -2.35, .36), .30), mul(gauss(y2, -4.95, .36), .30), mul(gauss(y2, -6.75, .55), .55), mul(gauss(y2, -3.65, .30), .22), mul(gauss(y2, -.7, .5), .28), mul(gauss(y2, 7.75, .5), .26))
    across = add(mul(gauss(x2, 41.6, .42), .28), mul(gauss(x2, 44.9, .42), .28), mul(gauss(x2, 43.25, .5), .34)); cover = add(mul(lanes, sub(1, mul(cross, .9))), mul(across, cross))
    r = add(cover, .14, mul(sub(n.noise(1.3, 9, .70, P), .5), 1.15)); s = n.ramp(r, [(.36, 0.0), (.60, 1.0)]); wetn = n.noise(.8, 7, .6, P)
    road = n.mix(n.noise(9, 7, .7, P), "#101113", "#26272a"); patch = n.ramp(n.noise(.35, 3, .5, P), [(.60, 0.0), (.61, .5)]); road = n.mix(patch, road, "#0a0a0b")
    dash = lambda c, w: mul(n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", y, c)), w), n.ramp(n.noise(4, 7, .7, P), [(.42, 0.0), (.6, .8)])); road = n.mix(mul(M(dash(-3.76, .045), dash(-3.54, .045)), n.math("SUBTRACT", 1, cross)), road, "#8a6d2c")
    zeb = mul(mul(n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", y, 1.15)), .5), n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", x, 38.2)), 1.1)), n.ramp(n.noise(3, 7, .7, P), [(.40, 0.0), (.6, .75)])); road = n.mix(zeb, road, "#66665f")
    slush = n.mix(n.noise(3, 8, .7, P), "#73757a", "#37373a"); c = n.mix(s, road, slush); return n.bsdf(Base_Color=c, Roughness=n.mix(s, n.ramp(wetn, [(.38, .13), (.66, .38)]), .7), Specular_IOR_Level=.55, Normal=n.bump(n.math("ADD", mul(s, 2.0), mul(n.noise(12, 7, .7, P), n.mix(s, .15, 1.5))), .7, .03))
def build():
    reset(6); world("#3d5a88", "#3d5a88", "#34456a", .20); b = Batch("street"); sn = snow_mat("bank", .85, "#6f757e"); walk = mat("walk", lambda n: snowed(n, "#5d5b57", .8, .55, n.bump(n.noise(9, 7), .4, .02)))
    b.quad([(X0 - 2, Y0 - 3, 0), (X1 + 2, Y0 - 3, 0), (X1 + 2, Y1 + 3, 0), (X0 - 2, Y1 + 3, 0)], mat("asphalt", asphalt)); steel = painted_steel("leg", "#9c8a4a", .55, True); conc = stone("footing", "#3d3b37")
    for x0, x1 in ((X0 - 2, 38.8), (47.8, X1 + 2)): b.box(x0, Y0 - 3, 0, x1, -7.4, .15, walk); b.box(x0, 11.35, 0, x1, Y1 + 3, .15, walk)
    for x in np.arange(3.5, 38, 7.6):                                                      # the structure's legs stand in the middle of the road
        for y in (1.0, 6.4): b.box(x - .45, y - .45, 0, x + .45, y + .45, .35, conc); b.ibeam((x, y, .3), (x, y, 5.6), .36, .36, steel, .03, (0, 1, 0)); snow_cap(x - .44, y - .44, x + .44, y + .44, .34, .10, sn)
    r = random.Random(4)
    for y, sg in ((-7.0, 1), (10.95, -1)):                                                # ploughed ridges along both kerbs
        for a, c in ((X0 - 1, 38.4), (48, X1 + 1)): sd = r.uniform(0, 90); grid("ridge", frange(a, c, int((c - a) * 7)), frange(y - .5, y + .55, 12), lambda x, yy: -.02 + .42 * max(0, 1 - ((yy - y) / .5) ** 2) * (.55 + .7 * fbm(x * .9 + sd, yy * 2, 2)), sn)
    for x, y in St.STREET_LAMPS:                                                           # only their light: the heads hang above the cars, so they cannot be part of the ground
        col = [a * .55 + b * .45 for a, b in zip(kelvin(2700), (1, 1, 1))]; q = y + (.6 if y < 3 else -1.6); aim = -3.4 if y < 3 else q; matte = area((x, q, 7.5), (x, aim, 0), .6, 420, col, None, math.radians(150)); matte.visible_glossy = False; area((x, q, 7.4), (x, aim, 0), 1.6, 12, col, None, math.radians(120))
    for x, y, w, p, k in ((9.5, 11.6, 4.5, 80, 5200), (27.0, 11.6, 3.0, 50, 3000)): area((x, y, 1.9), (x, y - 4, 0), w, p, kelvin(k), 1.2)                                         # shop fronts that stay lit all night
    b.done(.004)
if __name__ == "__main__":
    pv = "preview" in sys.argv; build(); shoot(("pv_" if pv else "") + "street", X0, X1, Y0, Y1, St.PPM * St.FAR * (1 if pv else 1.4), 24 if pv else 80, 0, clear=False, top=40)
