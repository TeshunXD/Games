"""Cars and belongings of the drive home. Marcus's Brannock Warden, the police cruiser, the marshal's van, their lights, and what stands on Ray's lawn.
Run: python render/cast_cars.py marcus cop van lights props [preview]     writes gen/map/c_*.webp and their lines in gen/map/cast.json
Cars are drawn from straight above with the nose to the right; props lean like the street (district.LEAN)."""
from cast import *
import vehicles as Vh, district as Ds
CAR, PROP = 40, 46                                                     # stage units per metre: cars on the street, things at a person's feet (as the station's bench)
mul = lambda n, *q: q[0] if len(q) == 1 else n.math("MULTIPLY", q[0], mul(n, *q[1:]))
def within(n, v, a, b): return mul(n, n.math("GREATER_THAN", v, a), n.math("LESS_THAN", v, b))
def soft_in(n, v, a, b, e): return mul(n, n.ramp(n.math("MULTIPLY", n.math("SUBTRACT", v, a), .1), [(0, 0.0), (e * .1, 1.0)]), n.ramp(n.math("MULTIPLY", n.math("SUBTRACT", b, v), .1), [(0, 0.0), (e * .1, 1.0)]))

# ------------------------------------------------------------------ a three-box saloon
class Saloon:
    """numbers for one saloon: rows = body sections from tail to nose (x, half width, bottom, shoulder, middle); sill and roof outline of the cabin"""
    def __init__(s, rows, tail, back, front, cowl, ws, wr, zs, zr, door, pillar): s.rows, s.tail, s.back, s.front, s.cowl, s.ws, s.wr, s.zs, s.zr, s.door, s.pillar = rows, tail, back, front, cowl, ws, wr, zs, zr, door, pillar
    def at(s, x, k): return float(np.interp(x, [r[0] for r in s.rows], [r[k] for r in s.rows]))
WARDEN = Saloon([(-2.47, .80, .46, .80, .83), (-2.43, .87, .40, .885, .915), (-2.30, .90, .34, .915, .950), (-1.50, .915, .30, .925, .965), (-.6, .915, .28, .925, .960), (.5, .915, .28, .920, .960), (1.06, .915, .28, .915, .955), (1.80, .905, .30, .885, .925), (2.30, .89, .34, .845, .880), (2.41, .87, .40, .815, .850), (2.45, .80, .46, .74, .76)],
                -1.66, -1.10, .30, .98, .765, .600, .945, 1.40, (-.10, 1.00), -.16)
CRUISER = Saloon([(-2.52, .72, .48, .82, .88), (-2.44, .86, .40, .94, 1.01), (-2.20, .93, .34, .97, 1.05), (-1.50, .955, .30, .98, 1.06), (-.6, .945, .28, .97, 1.04), (.5, .945, .28, .955, 1.03), (1.14, .955, .28, .945, 1.02), (1.85, .945, .30, .90, .97), (2.28, .89, .34, .82, .87), (2.46, .78, .42, .72, .76), (2.52, .62, .48, .62, .64)],
                 -1.78, -1.16, .30, 1.14, .80, .625, .985, 1.47, (-.12, 1.06), -.18)
def cutter(boxes):
    b = Batch("cut"); m = plain("cutm", "#000000")
    for q in boxes: b.box(*q[:3], *q[3:], m)
    o = b.done()[0]; o.hide_render = True; return o
def saloon(c, paint, glass, trim_, seats, opened=(0, 0), roof=None, dent=None):
    """body with a real cabin under the glass; opened = how far the left and right front doors stand open, in degrees"""
    out = []; b = Batch("car"); black = plain("blacktrim", "#0b0b0c", .55); d0, d1 = c.door
    body = Vh._loft("body", [(x, [(w * .92, zl), (w * .99, zl + .10), (w, zl + .5 * (zs - zl)), (w, zs - .06), (w * .985, zs - .012), (w * .93, zs + .10 * (zt - zs)), (w * .5, zs + .80 * (zt - zs)), (0, zt)]) for x, w, zl, zs, zt in c.rows], paint, 3); bake(body)
    if dent: dent(body)
    holes = [(c.tail + .12, -c.ws + .05, .40, c.cowl - .06, c.ws - .05, 1.3)] + [(d0, *((.60, .36, d1, 1.2) if sg > 0 else (-1.2, .36, d1, -.60)), 1.3) for sg, op in zip((1, -1), opened) if op]
    for h in holes:
        q = cutter([h]); m = body.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = q; me = bpy.data.meshes.new_from_object(body.evaluated_get(bpy.context.evaluated_depsgraph_get())); body.modifiers.clear(); body.data = me; bpy.data.objects.remove(q)
    [setattr(p, "use_smooth", True) for p in body.data.polygons]; body.data.materials.clear(); body.data.materials.append(paint); out.append(body)
    # cabin: floor, seats, dash with its wheel, parcel shelf
    cloth_, dark, carpet = seats; b.box(c.tail + .1, -c.ws, .38, c.cowl, c.ws, .42, carpet); b.box(c.tail + .02, -c.ws + .06, .86, c.back + .28, c.ws - .06, .90, dark); b.box(c.cowl - .46, -c.ws + .06, .60, c.cowl - .04, c.ws - .06, .90, dark)
    for sg in (1, -1): b.box(-.28, sg * .10, .46, .28, sg * .62, .60, cloth_); b.beam((-.30, sg * .36, .58), (-.46, sg * .36, 1.10), .50, .13, cloth_, (1, 0, 0)); b.box(-.56, sg * .24, 1.10, -.44, sg * .48, 1.26, cloth_)
    b.box(-1.22, -.62, .46, -.68, .62, .60, cloth_); b.beam((-1.22, 0, .58), (-1.38, 0, .98), 1.24, .13, cloth_, (1, 0, 0)); b.box(-.30, -.07, .44, .55, .07, .58, dark)
    ring = [(.50 + .06 * math.sin(a), .37 + .185 * math.cos(a), .93 + .16 * math.sin(a)) for a in [math.tau * i / 28 for i in range(29)]]; out.append(tube(ring, .017, plain("wheelrim", "#7d6844", .7), "wheel")); b.beam((.50, .20, .93), (.50, .54, .93), .035, .02, black); b.rod((.50, .37, .93), (.66, .37, .84), .035, black)
    # glass and pillars
    zf = c.zr - .035; q = lambda *p, m=glass: b.quad(p, m); N_ = 8
    def pane(x0, z0, w0, x1, z1, w1, bow):                                              # windscreen and rear window, bowed in plan
        me = bpy.data.meshes.new("pane"); V = [(x0 + (x1 - x0) * t + bow * (1 - (u) ** 2) * (1 - t * .6), u * (w0 + (w1 - w0) * t), z0 + (z1 - z0) * t) for t in (0, .33, .66, 1) for u in [i / N_ * 2 - 1 for i in range(N_ + 1)]]; k = N_ + 1; me.from_pydata(V, [], [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(3) for i in range(N_)]); me.shade_smooth(); out.append(link("pane", me, glass)); return V
    pane(c.cowl, c.zs - .01, c.ws - .05, c.front, zf, c.wr - .03, .07); pane(c.tail, c.zs, c.ws - .06, c.back, zf, c.wr - .03, -.06)
    for sg, op in ((1, opened[0]), (-1, opened[1])):
        s0, s1 = c.ws * sg, c.wr * sg; bx = c.pillar; yy = lambda t: s0 + (s1 - s0) * t
        if not op: q((bx + .04, s0, c.zs), (d1 - .10, s0, c.zs), (c.front - .02, s1, zf), (bx + .02, s1, zf))
        q((c.tail + .36, s0, c.zs), (bx - .04, s0, c.zs), (bx - .06, s1, zf), (c.back + .18, s1, zf))
        b.beam((c.cowl - .02, s0 * .985, c.zs - .01), (c.front, s1 * .985, zf), .060, .045, paint, (0, sg, 1)); b.beam((bx, s0 * 1.005, c.zs - .02), (bx - .02, s1 * 1.005, zf), .085, .03, black if op == 0 else paint, (0, sg, .4))
        b._add(paint, [(c.tail + .02, s0 * .97, c.zs), (c.tail + .40, s0 * 1.005, c.zs), (c.back + .24, s1 * 1.01, zf), (c.back - .02, s1 * .97, zf)], [(0, 1, 2, 3)] if sg < 0 else [(3, 2, 1, 0)]); b.beam((c.tail + .36, s0 * 1.012, c.zs + .004), (d1 - .06, s0 * 1.012, c.zs + .004), .018, .016, trim_)      # rear pillar, bright strip along the sill
        if op:                                                                          # the door itself, swung out on its front edge
            t = math.radians(op) * sg; h = Vector((d1, sg * (c.at(d1, 1) - .03), 0)); R_ = Matrix.Rotation(-t, 3, "Z"); f = lambda x, y, z: h + R_ @ Vector((x - d1, sg * y, z)); card = plain("doorcard", "#4a4234", .85); pm = DOORPAINT.get(sg, paint)
            b.beam(f(d1 - .01, -.02, .64), f(d0 + .02, -.02, .64), .085, .56, pm); b.beam(f(d1 - .05, -.085, .62), f(d0 + .06, -.085, .62), .05, .46, card); b.beam(f(d1 - .30, -.135, .70), f(d0 + .22, -.135, .70), .06, .05, plain("armrest", "#2a2620", .7)); b.beam(f(d1 - .04, -.06, .925), f(d0 + .02, -.06, .925), .03, .02, trim_)
            b.beam(f(d1 - .10, -.075, .94), f(c.front - .02, -.20, zf), .035, .03, pm); b.beam(f(c.front - .02, -.20, zf), f(d0 + .04, -.20, zf), .035, .03, pm); b.beam(f(d0 + .02, -.06, .93), f(d0 + .04, -.20, zf), .04, .03, pm); b.quad([f(d1 - .10, -.075, .94), f(d0 + .03, -.07, .94), f(d0 + .05, -.195, zf), f(c.front - .03, -.195, zf)], glass)
            b.beam(f(d1 - .02, -.09, .50), f(d1 - .12, -.06, .50), .02, .03, black); b.box(d0 + .02, sg * .70, .36, d1 - .02, sg * .84, .42, plain("sill", "#4c4a45", .6)); b.beam(f(d1 - .16, .01, .99), f(d1 - .16, .16, .99), .11, .12, DOORPAINT.get(str(sg), pm))
    r = roof or paint; ro = Vh._loft("roof", [(x, [(w - .0, zf - .015 + dz), (w * .985, zf + .018 + dz), (w * .90, c.zr - .006 + dz), (w * .5, c.zr + .012 + dz), (0, c.zr + .018 + dz)]) for x, w, dz in ((c.back - .03, c.wr * .94, -.03), (c.back + .05, c.wr + .012, -.006), ((c.back + c.front) / 2, c.wr + .02, .004), (c.front - .05, c.wr + .012, -.006), (c.front + .03, c.wr * .95, -.03))], r, 2); out.append(ro)
    rim = plain("rim", "#5d6063", .4, .8); tyre = plain("tyre", "#0a0a0b", .9)
    for x in (1.46, -1.40): [(b.rod((x, sg * .68, .32), (x, sg * .895, .32), .32, tyre, 26), b.rod((x, sg * .88, .32), (x, sg * .905, .32), .19, rim, 18)) for sg in (1, -1)]
    return out, b
DOORPAINT = {}

# ------------------------------------------------------------------ Marcus's car
def warden_paint(name="warden", door=False):
    """dark green that went chalky where the sun gets at it, bare spots where the clear coat let go, one door from another car, rust round the arches, a wing that met a bollard"""
    c = WARDEN
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.obj()); x, y, z = [q.outputs[a] for a in "XYZ"]; ay = n.math("ABSOLUTE", y); add = lambda *v: v[0] if len(v) == 1 else n.math("ADD", v[0], add(*v[1:])); sub = lambda a, b_: n.math("SUBTRACT", a, b_)
        up = n.ramp(n.normal_z(), [(.45, 0.0), (.92, 1.0)]); fade = mul(n, up, n.ramp(n.noise(1.5, 7, .6, n.obj()), [(.30, .10), (.70, .85)])); base = n.mix(fade, "#153526", "#40614f")
        pin = mul(n, within(n, ay, .690, .703), n.math("GREATER_THAN", n.noise(4, 5, .7, n.obj()), .40), n.math("MAXIMUM", within(n, x, 1.16, 2.38), within(n, x, -2.36, -1.78))); base = n.mix(mul(n, pin, .8), base, "#b9ab80"); peel = mul(n, up, n.ramp(add(n.noise(3.1, 10, .74, n.obj()), mul(n, .055, soft_in(n, x, 1.3, 2.4, .5))), [(.600, 0.0), (.625, 1.0)])); base = n.mix(mul(n, peel, .55), base, "#66766a"); rim_ = mul(n, up, n.ramp(add(n.noise(3.1, 10, .74, n.obj()), mul(n, .055, soft_in(n, x, 1.3, 2.4, .5))), [(.580, 0.0), (.598, 1.0), (.604, 1.0), (.620, 0.0)])); base = n.mix(mul(n, rim_, .5), base, "#0f1f17")
        other = mul(n, within(n, x, *c.door), n.math("LESS_THAN", y, -.60), n.math("LESS_THAN", z, .958)) if not door else 1.0; base = n.mix(other, base, n.mix(n.ramp(n.noise(3, 6, .6, n.obj()), [(.35, 0.0), (.7, .6)]), "#8c8470", "#6a6250"))
        line = lambda v, at, w=.011: n.math("LESS_THAN", n.math("ABSOLUTE", sub(v, at)), w); bent = add(x, mul(n, y, y, .10)); gaps = [line(bent, 1.10), line(bent, -1.72), mul(n, line(ay, .775, .009), n.math("GREATER_THAN", bent, 1.10)), mul(n, line(ay, .775, .009), n.math("LESS_THAN", bent, -1.72))] + [mul(n, line(x, v), n.math("GREATER_THAN", ay, .76)) for v in (c.door[0], c.door[1], -1.06)]; gap = gaps[0]
        for g in gaps[1:]: gap = n.math("MAXIMUM", gap, g)
        base = n.mix(mul(n, gap, .9 if not door else 0.0), base, "#030504")
        arch = None
        for wx in (1.46, -1.40): d = n("ShaderNodeVectorMath", {"operation": "LENGTH"}, i0=n("ShaderNodeCombineXYZ", X=sub(x, wx), Y=mul(n, sub(.92, ay), 2.0), Z=0).outputs[0]).outputs["Value"]; a = n.ramp(add(d, mul(n, sub(n.noise(7, 8, .72, n.obj()), .5), .62)), [(.20, 1.0), (.34, 0.0)]); arch = a if arch is None else n.math("MAXIMUM", arch, a)
        spots = mul(n, n.ramp(n.noise(5.5, 9, .7, n.obj()), [(.675, 0.0), (.70, 1.0)]), n.ramp(ay, [(.55, .25), (.85, 1.0)])); wing = mul(n, n.ramp(n("ShaderNodeVectorMath", {"operation": "LENGTH"}, i0=n("ShaderNodeCombineXYZ", X=mul(n, sub(x, 1.98), .8), Y=sub(y, .84), Z=0).outputs[0]).outputs["Value"], [(.04, 1.0), (.20, 0.0)]), n.ramp(n.noise(16, 6, .7, n.obj()), [(.46, 0.0), (.54, 1.0)]))
        rust = n.math("MINIMUM", add(arch, spots, mul(n, wing, .9)), 1); base = n.mix(rust, base, n.mix(n.noise(26, 6, .7, n.obj()), "#64300f", "#24100a")); salt = mul(n, n.ramp(z, [(.35, 1.0), (.90, .0)]), .7); base = n.mix(salt, base, "#77736c"); grime = mul(n, n.ramp(n.noise(1.1, 9, .72, n.obj()), [(.46, 0.0), (.78, .55)]), 1.0); base = n.mix(grime, base, "#2a2a26")
        rough = add(.30, mul(n, fade, .30), mul(n, rust, .4), mul(n, peel, .15)); return n.bsdf(Base_Color=base, Roughness=rough, Coat_Weight=mul(n, sub(1, n.math("MINIMUM", add(rust, peel, fade), 1)), .5), Coat_Roughness=.15, Normal=n.bump(add(mul(n, rust, .7), mul(n, n.noise(40, 5), .2)), .4, .004))
    return mat(name, f)
def crumple(o):
    """the left front wing took a hit: pushed in, with two creases running back from it"""
    me = o.data; n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); d = np.hypot((co[:, 0] - 2.02) * .75, co[:, 1] - .92); k = np.exp(-(d / .17) ** 2) * (co[:, 1] > 0); co[:, 1] -= .060 * k; co[:, 2] -= .050 * k; r = np.abs(((co[:, 1] - .86) + .35 * (co[:, 0] - 1.98))); s = np.exp(-(r / .018) ** 2) * np.exp(-((co[:, 0] - 1.75) / .24) ** 2) * (co[:, 1] > .5) * (co[:, 2] > .7); co[:, 2] -= .030 * s
    d2 = np.hypot(co[:, 0] + 2.05, co[:, 1] + .60); co[:, 2] -= .018 * np.exp(-(d2 / .16) ** 2) * (co[:, 2] > .8); me.vertices.foreach_set("co", co.ravel()); me.update()
def snow_patch(x0, x1, y0, y1, z, thick, f, cell=.018):
    """snow that has lain, slumped and been knocked about: lies where f(x, y) > 0, on the height z(x, y)"""
    m = mat("carsnow", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(3.5, 9, .72), [(.46, 0.0), (.78, .5)]), "#ccd5de", "#85888e"), Roughness=.7, Normal=n.bump(n.math("ADD", n.noise(6, 8, .65), n.math("MULTIPLY", n.noise(26, 5, .7), .5)), .7, .05)))
    xs, ys = frange(x0, x1, int((x1 - x0) / cell)), frange(y0, y1, int((y1 - y0) / cell)); D = [[f(x, y) for x in xs] for y in ys]; w = len(xs); V = [(x, y, z(x, y) - .012 + thick * math.sqrt(max(0, min(1, D[j][i] * 3))) * (.85 + .5 * fbm(x * 4, y * 4, 3, 3))) for j, y in enumerate(ys) for i, x in enumerate(xs)]
    F = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(len(ys) - 1) for i in range(w - 1) if max(D[j][i], D[j][i + 1], D[j + 1][i], D[j + 1][i + 1]) > 0]; me = bpy.data.meshes.new("snow"); me.from_pydata(V, [], F); me.shade_smooth(); return link("snow", me, m)
def EDGE(x, y, x0, x1, y0, y1, s): e = min(1, min(x - x0, x1 - x, y - y0, y1 - y) / s); return e if e > 0 else e * 8
def old_snow(c):
    """what is left after he cleared the windows with his sleeve: a slab on the roof that has slid back, crumbs on the boot lid and against the windscreen"""
    lid = lambda x, y: float(np.interp(x, [r[0] for r in c.rows], [r[4] for r in c.rows])) - .035 * abs(y / .9) ** 2; roof = lambda x, y: c.zr + .012 - .03 * abs(y / c.wr) ** 3
    return [snow_patch(c.back - .02, c.front + .02, -c.wr, c.wr, roof, .060, lambda x, y: EDGE(x, y, c.back + .05 + .14 * fbm(y * 4, 8.1, 3), c.front - .36 + .26 * fbm(y * 3, 1.7, 3), -c.wr + .08 + .08 * fbm(x * 4, 3, 3), c.wr - .12 + .10 * fbm(x * 3, 6, 3), .16) * .50 + .75 * fbm(x * 2.6 + 3, y * 2.6, 0, 6)),
            snow_patch(-2.36, c.tail - .02, -.80, .80, lid, .035, lambda x, y: EDGE(x, y, -2.30, c.tail - .06, -.74, .74, .16) * .35 + 1.05 * fbm(x * 2.2 + 7, y * 2.2, 4, 6) - .34), snow_patch(1.02, 1.34, -.76, .76, lid, .030, lambda x, y: EDGE(x, y, 1.03, 1.27 + .10 * fbm(y * 3, 5, 5), -.70, .70, .10) * .4 + .9 * fbm(x * 3 + 2, y * 3, 9, 6) - .24)]
def warden(opened=(0, 0)):
    c = WARDEN; p = warden_paint(); DOORPAINT.clear(); DOORPAINT.update({"-1": plain("silver tape", "#9ea2a4", .4, .4), 1: warden_paint("warden door L"), -1: warden_paint("warden door R", True)}); chrome = plain("chrome", "#a4a8ab", .25, 1); black = plain("blacktrim", "#0b0b0c", .55); glass = tint_glass("oldglass", .10); seats = (cloth("bench", "#93795a", "#4a3a28", .4, 9), plain("dash", "#4a3d2e", .8), plain("carpet", "#2b2620", .95)); out, b = saloon(c, p, glass, chrome, seats, opened, None, crumple)
    # bumpers: chrome with a rubber strip, the front one hanging a little on the side that was hit
    b.box(-2.60, -.88, .44, -2.45, .88, .60, chrome); b.box(-2.625, -.84, .49, -2.59, .84, .55, black); b.beam((2.50, -.88, .52), (2.44, .86, .50), .14, .15, chrome); b.beam((2.575, -.84, .52), (2.515, .80, .50), .03, .06, black); [b.box(2.565, y - .035, .43, 2.615, y + .035, .62, black) for y in (-.42, .40)]
    # lamps: square ones in front, wide ones behind; the left rear lens is cracked and patched with red tape
    lens = plain("headoff", "#8f979d", .12); amber = plain("amberlens", "#a85a10", .3); red = plain("taillens", "#6a0a08", .2)
    b.beam((2.44, -.70, .69), (2.44, -.38, .69), .05, .16, lens, (1, 0, 0)); b.beam((2.40, .38, .69), (2.36, .68, .69), .05, .16, lens, (1, 0, 0)); b.box(2.36, -.88, .62, 2.455, -.73, .76, amber); b.box(2.445, -.35, .60, 2.475, .33, .78, plain("grille", "#1a1b1c", .4, .5)); [b.box(2.455, y - .008, .61, 2.485, y + .008, .775, chrome) for y in frange(-.32, .30, 14)]
    b.box(-2.485, -.86, .62, -2.42, -.44, .80, red); b.box(-2.485, .58, .62, -2.42, .86, .80, red); b.box(-2.47, .44, .62, -2.42, .58, .80, plain("bare bulb", "#c8bfae", .4)); b.beam((-2.492, .60, .70), (-2.492, .72, .79), .012, .02, plain("crack", "#d8cfc4", .5)); b.beam((-2.455, .50, .815), (-2.455, .74, .815), .085, .006, plain("redtape", "#b3261c", .45)); b.box(-2.475, -.26, .60, -2.44, .26, .76, plain("plate", "#cfd2cd", .6))
    # wipers left where they stopped, bent wire for an aerial, a taped mirror
    b.beam((1.045, .52, .975), (.62, .10, 1.225), .016, .012, black); b.beam((1.045, -.08, .975), (.66, -.46, 1.20), .016, .012, black); b.box(1.02, -.62, .955, 1.075, .62, .968, black); out.append(tube([(1.30, -.80, .93), (1.24, -.82, 1.20), (1.05, -.79, 1.42), (.92, -.83, 1.62)], .008, chrome, "aerial"))
    for sg in (1, -1):
        m_ = p if sg > 0 else plain("silver tape", "#9ea2a4", .4, .4)
        if not opened[0 if sg > 0 else 1]: b.box(.80, sg * .88, .93, .93, sg * 1.055, 1.05, m_); b.box(.795, sg * .90, .945, .802, sg * 1.04, 1.035, plain("mirror", "#c9d2da", .05, 1))
    b.beam((1.18, 0, .966), (2.38, 0, .872), .022, .012, chrome); b.box(2.40, -.012, .86, 2.43, .012, .93, chrome); b.box(-2.03, .905, .72, -1.90, .92, .84, black); b.rod((-2.30, 0, .945), (-2.30, 0, .957), .022, chrome, 14)
    b.box(-1.44, -.40, .90, -1.28, -.22, .99, plain("thermos box", "#1f4a5a", .5)); b.rod((.88, -.20, .90), (.88, -.20, 1.0), .035, plain("cup", "#d8d2c2", .6), 14); b.box(.66, -.55, .90, .80, -.34, .906, plain("envelope", "#cfc6ae", .8))
    out += b.done(.007); out += old_snow(c)
    if any(opened): [point((.05, sg * .50, 1.22), 14, kelvin(2900), .08) for sg, op in zip((1, -1), opened) if op]                               # the courtesy light still works
    return out
def tint_glass(name, tint):
    """dark enough to be a window at night, clear enough to see that somebody's things are in there"""
    def f(n): g = n("ShaderNodeMixShader", Fac=n.math("ADD", tint, n.math("MULTIPLY", n("ShaderNodeFresnel", IOR=1.5).outputs[0], .55), True), i1=n("ShaderNodeBsdfTransparent", Color=(.80, .84, .82, 1)).outputs[0], i2=n("ShaderNodeBsdfGlossy", Color=(.75, .82, .9, 1), Roughness=.16).outputs[0]); return n("ShaderNodeMixShader", Fac=n.ramp(n.noise(5, 8, .7), [(.45, .01), (.8, .12)]), i1=g.outputs[0], i2=n("ShaderNodeBsdfDiffuse", Color=(.30, .31, .31, 1)).outputs[0])
    return mat(name, f)

# ------------------------------------------------------------------ the cruiser
def flat_text(s, size, m, x, y, z, turn=0, track=0):
    o = lettering(s, size, m, "label", 0, track); o.rotation_euler = (0, 0, math.radians(turn)); o.location = (x, y, z); return o
def cruiser_paint():
    """Port Solana police: white, with a deep blue bonnet and boot that run down into the flanks"""
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.obj()); x, y, z = [q.outputs[a] for a in "XYZ"]; ay = n.math("ABSOLUTE", y); sweep = n.math("ADD", x, n.math("MULTIPLY", ay, -.55)); blue = n.math("MAXIMUM", n.math("GREATER_THAN", sweep, .70), n.math("LESS_THAN", n.math("ADD", x, n.math("MULTIPLY", ay, .55)), -1.36)); stripe = n.math("MAXIMUM", within(n, sweep, .62, .665), within(n, n.math("ADD", x, n.math("MULTIPLY", ay, .55)), -1.325, -1.28)); line = lambda v, at, w=.010: n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", v, at)), w)
        c = n.mix(blue, "#c9cdd1", "#0e1a3c"); c = n.mix(stripe, c, "#b98a1c"); bent = n.math("ADD", x, mul(n, y, y, .12)); gap = n.math("MAXIMUM", n.math("MAXIMUM", line(bent, 1.26), line(bent, -1.84)), mul(n, line(ay, .80), n.math("GREATER_THAN", bent, 1.26)))
        for v in (-.12, 1.06, -1.12): gap = n.math("MAXIMUM", gap, mul(n, line(x, v), n.math("GREATER_THAN", ay, .80)))
        dirt = mul(n, n.ramp(z, [(.35, 1.0), (.95, .10)]), n.ramp(n.noise(3, 8, .7, n.obj()), [(.25, .2), (.7, 1.0)])); c = n.mix(mul(n, dirt, .7), c, "#6d6964"); c = n.mix(mul(n, n.ramp(n.noise(1.3, 9, .72, n.obj()), [(.48, 0.0), (.78, .4)]), 1.0), c, "#54534f"); c = n.mix(mul(n, gap, .85), c, "#050505"); return n.bsdf(Base_Color=c, Roughness=.28, Coat_Weight=.6, Coat_Roughness=.08)
    return mat("psp", f)
def cruiser():
    c = CRUISER; p = cruiser_paint(); black = plain("blacktrim", "#0b0b0c", .55); white = plain("roofwhite", "#c4c8cc", .35); seats = (plain("vinyl", "#23252a", .6), plain("dash", "#101114", .8), plain("carpet", "#0c0c0d", .95)); out, b = saloon(c, p, tint_glass("copglass", .16), black, seats, (0, 0), white); z = c.zr
    b.box(-2.60, -.80, .42, -2.48, .80, .60, black); b.box(2.46, -.74, .42, 2.56, .74, .58, black); lens = plain("headoff", "#8f979d", .12); red = plain("taillens", "#6a0a08", .2)
    for sg in (1, -1): b.beam((2.47, sg * .50, .70), (2.24, sg * .86, .78), .13, .07, lens); b.beam((-2.52, sg * .46, .86), (-2.38, sg * .86, .93), .09, .10, red); b.box(.86, sg * .92, .98, 1.00, sg * 1.13, 1.12, p); b.rod((1.16, sg * .84, .98), (1.16, sg * .84, 1.10), .055, plain("spotlamp", "#a8adb1", .25, 1), 16)
    b.beam((2.60, -.46, .62), (2.60, .46, .62), .05, .05, black); b.beam((2.60, -.46, .48), (2.60, .46, .48), .05, .05, black); [b.beam((2.50, y, .56), (2.62, y, .56), .06, .24, black) for y in (-.40, .40)]
    # light bar across the roof: red on the right, blue on the left, clear lamps in the middle
    x = -.14; b.box(x - .16, -.60, z + .012, x + .16, .60, z + .05, black); cl = lambda nm, col: mat(nm, lambda n: n.bsdf(Base_Color=col, Roughness=.12, Specular_IOR_Level=.8, Coat_Weight=.8)); rl, bl, wl = cl("bar red", "#640c0a"), cl("bar blue", "#0c2268"), cl("bar clear", "#a9b0b6")
    for i in range(4): y0 = .115 + i * .122; b.box(x - .145, y0, z + .05, x + .145, y0 + .112, z + .13, bl); b.box(x - .145, -y0, z + .05, x + .145, -y0 - .112, z + .13, rl)
    b.box(x - .145, -.10, z + .05, x + .145, .10, z + .12, wl); b.box(.10, -.05, z + .01, .19, .05, z + .05, black)
    out += b.done(.006); navy = plain("roofnavy", "#101f47", .4); wt = plain("letterwhite", "#d3d7da", .4); out.append(flat_text("1147", .46, navy, -.72, 0, z + .030, 90)); out.append(flat_text("POLICE", .30, wt, 1.98, 0, .985, 90, .02)); t = flat_text("PSPD", .26, wt, -2.02, 0, 1.075, 90, .02); out.append(t)
    for sg in (1, -1): out.append(tube([(-1.55 - .1, sg * .3, 1.06), (-1.62, sg * .3, 1.30), (-1.72, sg * .3, 1.52)], .008, black, "aerial"))
    return out

# ------------------------------------------------------------------ the marshal's van
def van():
    """box van of the city marshal, tail towards the left with both doors folded back and the lift down, loaded with Ray's things"""
    out = []; b = Batch("van"); black = plain("blacktrim", "#0b0b0c", .55); trim_ = plain("brightwork", "#a9adb1", .3, .9); glass = tint_glass("vanglass", .2); steel = painted_steel("liftdeck", "#4d5256", .35, False)
    def shellpaint(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.obj()); x, y = q.outputs["X"], q.outputs["Y"]; rib = n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", x, .42)), .05); c = n.mix(n.ramp(n.noise(1.1, 9, .7, n.obj()), [(.42, 0.0), (.74, .6)]), "#b9bcba", "#6e6d68"); c = n.mix(mul(n, n.ramp(n.noise(1, 6, .6, n.stretch(.7, 6, 1, n.obj())), [(.55, 0.0), (.70, .5)]), 1.0), c, "#54504a"); return n.bsdf(Base_Color=n.mix(mul(n, rib, .5), c, "#3b3d40"), Roughness=.5)
    box, green = mat("vanbox", shellpaint), plain("vancab", "#1d3b34", .35, 0, Coat_Weight=.4)
    # cab
    Lf = lambda rows, m, k=2: out.append(Vh._loft("cab", rows, m, k)); Lf([(x, [(w, .50), (w, 1.05), (w * .99, zt - .12), (w * .92, zt), (0, zt + .03)]) for x, w, zt in ((1.20, .96, 1.98), (1.32, .985, 2.04), (1.95, .985, 2.03), (2.12, .97, 1.96))], green, 2); Lf([(x, [(w, .45), (w, .9), (w * .985, zt - .06), (w * .9, zt), (0, zt + .03)]) for x, w, zt in ((2.05, .97, 1.22), (2.75, .97, 1.18), (3.05, .95, 1.06), (3.18, .88, .92), (3.22, .72, .80))], green, 2)
    b._add(glass, [(2.12, -.86, 1.93), (2.12, .86, 1.93), (2.70, .90, 1.23), (2.70, -.90, 1.23)], [(0, 1, 2, 3)]); [b.beam((2.12, sg * .89, 1.93), (2.72, sg * .93, 1.22), .07, .05, green) for sg in (1, -1)]; b.box(3.16, -.92, .42, 3.30, .92, .62, black); [(b.box(3.10, sg * .60, .72, 3.22, sg * .86, .90, plain("headoff", "#8f979d", .12)), b.box(2.18, sg * 1.02, 1.30, 2.36, sg * 1.26, 1.62, black), b.beam((2.30, sg * .95, 1.34), (2.28, sg * 1.06, 1.42), .04, .04, black)) for sg in (1, -1)]; b.beam((2.66, .66, 1.27), (2.36, .10, 1.62), .018, .014, black); b.beam((2.66, -.10, 1.27), (2.36, -.62, 1.62), .018, .014, black)
    # box: open at the tail, so the last bit of the load shows under the edge of the roof
    b.box(-2.40, -1.08, .62, 1.12, 1.08, .74, steel); b.box(1.06, -1.08, .74, 1.14, 1.08, 2.62, box); [b.box(-2.40, sg * 1.04, .74, 1.14, sg * 1.10, 2.62, box) for sg in (1, -1)]; b.box(-2.06, -1.10, 2.60, 1.16, 1.10, 2.66, box); [b.beam((-2.40, sg * 1.09, 2.655), (1.16, sg * 1.09, 2.655), .045, .03, trim_) for sg in (1, -1)]; b.beam((-2.06, -1.10, 2.66), (-2.06, 1.10, 2.66), .05, .04, trim_)
    for sg in (1, -1):                                                                 # doors folded right back along the sides
        b.beam((-2.40, sg * 1.13, 1.66), (-1.36, sg * 1.21, 1.66), .05, 1.80, box); b.beam((-1.42, sg * 1.235, 1.7), (-1.42, sg * 1.245, 1.7), .03, 1.4, trim_); b.box(-2.46, sg * .82, .56, -2.40, sg * 1.06, .72, plain("taillens", "#6a0a08", .2))
    b.box(-3.62, -.94, .16, -2.52, .94, .22, steel); [b.box(-3.56 + i * .13, -.90, .22, -3.53 + i * .13, .90, .226, plain("tread", "#7d8285", .4, .7)) for i in range(8)]; [b.beam((-2.42, sg * .80, .60), (-3.0, sg * .80, .24), .06, .06, black) for sg in (1, -1)]; b.box(-3.66, -.94, .15, -3.61, .94, .24, plain("hazard", "#b8862a", .6))
    # Ray's things: a rolled rug, chair, boxes and a guitar case on the lift and just inside
    card, tape_, wood, clothy = plain("cardboard", "#5b452d", .85), plain("tape", "#a08a5c", .5), plain("chairwood", "#4a2c16", .5), cloth("armchair", "#7a3a2a", "#3a1a12", .5, 9)
    b.box(-3.42, .22, .226, -2.86, .78, .64, card); b.box(-3.42, .47, .64, -2.86, .53, .646, tape_); b.box(-3.34, .30, .646, -2.96, .70, .92, card); b.box(-3.17, .30, .92, -3.12, .70, .926, tape_); b.box(-2.34, -.96, .74, -2.08, -.10, 1.5, clothy); b.box(-2.38, .06, .74, -2.08, .94, 1.35, card); b.box(-2.38, .47, 1.35, -2.08, .53, 1.356, tape_)
    b.box(-3.48, -.74, .226, -2.90, -.20, .66, clothy); b.box(-3.02, -.74, .66, -2.88, -.20, 1.06, clothy); [b.box(-3.48, y, .66, -2.90, y + .10, .84, clothy) for y in (-.78, -.24)]; b.box(-2.80, -.80, .226, -2.66, .80, .36, wood); b.rod((-2.62, -.86, .34), (-2.62, .84, .34), .10, cloth("rug", "#6b2f2a", "#c09a5a", .4, 22), 18)
    for x in (2.45, -1.45): [b.rod((x, sg * .74, .36), (x, sg * 1.0, .36), .36, plain("tyre", "#0a0a0b", .9), 26) for sg in (1, -1)]
    out += b.done(.008); ink = plain("vanink", "#1d3b34", .5); out.append(flat_text("CITY MARSHAL", .40, ink, -.52, .42, 2.672, 0, .03)); out.append(flat_text("PORT SOLANA", .24, ink, -.52, -.02, 2.672, 0, .05)); out.append(flat_text("UNIT 6", .24, ink, -.52, -.52, 2.672, 0, .05))
    out.append(snow_patch(-2.02, 1.12, -1.05, 1.05, lambda x, y: 2.665, .045, lambda x, y: (.6 - .9 * min(1, (1.10 - x) / .55) if x < 1.08 + .1 * fbm(y * 4, 2, 2) else -1) + .9 * fbm(x * 1.7 + 4, y * 1.7, 6, 6) + .14 * max(0, (abs(y) - .75) / .25) - .16 * (abs(y) < .72 and x < .5) - 3 * max(0, min(1, (1.0 - abs(x + .52)) / .1, (.62 - abs(y - .02)) / .1)))); return out

# ------------------------------------------------------------------ export
def car_shot(name, L_, W_, samples, pv, exposure=1.0):
    a = shoot("cc", -L_ / 2, L_ / 2, -W_ / 2, W_ / 2, CAR * 2, samples, 0, bounces=5); g = grade(a, exposure, 1.0, .05, 1, .006); print(name, g.shape[:2], "" if pv else note(name, g, g.shape[1] / 2, g.shape[0] / 2, quality=88) // 1024, flush=True); return g
def light_studio():
    """the same light as the other cars get in vehicles.studio, with less glare on the glass"""
    world("#7f8ba0", "#5a6476", "#2a2d33", .55); key = area((0, 0, 9), (0, 0, 0), 7, 430, kelvin(4600)); key.visible_glossy = False; area((3.2, 1.6, 6), (0, 0, .8), .8, 28, kelvin(3000)).visible_glossy = False; area((2.7, 1.35, 5.2), (0, 0, .8), .9, 5, kelvin(3400)); [setattr(area((sx * 6, 0, 5), (0, 0, .6), 3, 88, kelvin(6500)), "visible_glossy", False) for sx in (1, -1)]; [setattr(area((sx * 6, .5, 5), (0, 0, .6), 2.4, 9, kelvin(6500)), "visible_diffuse", False) for sx in (1, -1)]; limit()
def lights():
    """glow of the light bar (over everything) and what Marcus's lamps throw on the street (under the car)"""
    U = 230; k = .5; Y, X = np.mgrid[0:int(2 * U * k), 0:int(2 * U * k)] / k - U + 1; Y = -Y
    for nm, col, hot, sg in (("c_cop_red", (255, 34, 26), (255, 170, 150), -1), ("c_cop_blue", (36, 84, 255), (170, 200, 255), 1)):
        x0, y0 = -.14 * CAR, sg * .36 * CAR; d = np.hypot(X - x0, Y - y0); an = np.arctan2(Y - y0, X - x0); lobe = .62 + .38 * np.cos(an - sg * math.pi / 2) ; ring = .72 + .28 * np.abs(np.cos(1.5 * an)); far = np.clip(1 - d / (U - 16), 0, 1) ** 1.7 * np.exp(-d / 150) * lobe * ring; edge = np.clip((U - np.maximum(np.abs(X), np.abs(Y))) / 30, 0, 1); shade = 1 - .55 * ((np.abs(X) < 100) & (np.abs(Y) < 37)) * np.clip((d - 16) / 14, 0, 1); shade = blur(shade[..., None].astype(np.float32), 3)[..., 0]
        lens = np.exp(-((X - x0) / 7.5) ** 4 - ((Y - y0) / 12) ** 4); a = np.clip(.80 * far * edge * shade + .5 * np.exp(-(d / 17) ** 2) + .55 * lens, 0, .95); w = np.clip(lens * .95 + .4 * np.exp(-(d / 13) ** 2), 0, 1)[..., None]; c = np.array(col) * (1 - w) + np.array(hot) * w
        note(nm, np.concatenate([c, a[..., None] * 255], 2).clip(0, 255).astype(np.uint8), U * k, U * k, k, 82)
    n0 = 2.47 * CAR; w, h, x0 = 720, 330, 205; X, Y = np.meshgrid(np.arange(w) + .5 - x0, h / 2 - np.arange(h) - .5)
    def out(nm, val, col):
        a = np.clip(val, 0, .86); note(nm, np.concatenate([np.broadcast_to(np.array(col, np.float32), a.shape + (3,)), a[..., None] * 255], 2).astype(np.uint8), x0, h / 2, 1, 82)
    white = np.zeros_like(X)
    for sg, k in ((-1, 1.0), (1, .52)):                                                  # the left lamp is the tired one, and it looks a little off to the side since the wing was hit
        d = X - n0; v = Y - sg * 21 - np.maximum(d, 0) * (.02 if sg < 0 else .075); s = 7 + np.maximum(d, 0) * (.165 if sg < 0 else .185); white += k * (np.where(d > -2, np.exp(-(v / s) ** 2) * np.exp(-np.maximum(d, 0) / 125) * np.clip((d + 2) / 7, 0, 1) * np.clip((400 - d) / 200, 0, 1), 0) * .62 + .34 * np.exp(-((d - 22) / 30) ** 2 - (v / 17) ** 2) * (d > -2))
    out("c_beam_head", white, (255, 229, 188)); t = -X - n0
    def rear(l, r, reach, wide): return sum(k * np.exp(-(np.maximum(t, 0) / reach) ** 1.4 - ((Y - sg * 27) / wide) ** 2) for sg, k in ((1, l), (-1, r))) * np.clip((t + 5) / 6, 0, 1) * np.clip((100 - t) / 40, 0, 1)
    out("c_beam_tail", rear(.26, .44, 24, 15), (255, 40, 20)); out("c_beam_brake", rear(.62, .95, 36, 17), (255, 46, 24)); out("c_beam_rev", rear(.50, .50, 46, 17), (240, 238, 226))
def props(samples, pv):
    card, tape_, tag, red = "#5b452d", "#a08a5c", "#e9e2cf", "#a3281d"; done = []
    def sticker(b, x, y, z, s=.07): b.box(x - s, y - s * .6, z, x + s, y + s * .6, z + .004, plain("tag", tag, .8)); b.box(x - s, y + s * .25, z + .002, x + s, y + s * .6, z + .006, plain("tagred", red, .7))
    def couch(b):
        c, dk = cloth("couch", "#4c5a3c", "#1f2618", .7, 7), plain("couchwood", "#23160d", .6); b.box(-1.02, -.42, .10, 1.02, .42, .40, c); b.box(-1.02, .22, .40, 1.02, .46, .84, c); [b.box(s * .84, -.42, .40, s * 1.06, .44, .62, c) for s in (1, -1)]; out = b.done(.05); b1 = Batch("cushions")
        for i, dz, t in ((0, 0, 1.5), (1, .012, -1), (2, -.006, 2)): x = -.565 + i * .565; R_ = Matrix.Rotation(math.radians(t), 3, "Z"); q = Vector((x, -.13 + .012 * i, .46 + dz)); b1.beam(q - R_ @ Vector((.272, 0, 0)), q + R_ @ Vector((.272, 0, 0)), .54, .17, c); q = Vector((x, .17, .70 + dz)); b1.beam(q - R_ @ Vector((.268, 0, 0)), q + R_ @ Vector((.268, 0, 0)), .20, .36, c)
        out += b1.done(.055); b1 = Batch("pillow"); b1.beam((.44, -.10, .60), (.84, .06, .62), .34, .12, cloth("pillow", "#7a3f28", "#3a1a0e", .5, 12)); out += b1.done(.055); b2 = Batch("t"); sticker(b2, -.95, -.10, .625); return out + b2.done()
    def tv(b): bl = plain("tvshell", "#17181b", .4); b.box(-.52, -.02, .14, .52, .05, .78, bl); b.box(-.50, -.028, .165, .50, -.018, .76, mat("tvface", lambda n: n.bsdf(Base_Color="#07090d", Roughness=.08, Specular_IOR_Level=.8))); b.quad([(.10, -.0285, .75), (.34, -.0285, .75), (-.02, -.0285, .175), (-.26, -.0285, .175)], plain("glare", "#141b27", .3)); b.quad([(.38, -.0285, .75), (.43, -.0285, .75), (.07, -.0285, .175), (.02, -.0285, .175)], plain("glare", "#141b27", .3)); b.box(-.24, -.14, .10, .24, .16, .125, bl); b.box(-.05, 0, .12, .05, .06, .20, bl); b.box(-.30, .05, .25, .30, .12, .62, bl); sticker(b, .38, .015, .782, .06); q = b.done(.006); [setattr(o, "rotation_euler", (math.radians(-40), 0, .10)) for o in q]; w = tube([(.1, .12, .3), (.3, .22, .04), (.55, .10, .02), (.62, -.12, .02), (.45, -.2, .02)], .008, bl, "lead"); return q + [w]
    def lamp(b):
        br = plain("lampbrass", "#5a4a30", .5, .6); b.rod((0, 0, .02), (0, 0, .05), .16, br, 28); b.rod((0, 0, .05), (.02, .01, 1.28), .014, br, 10); m = mat("shade", lambda n: n.bsdf(Base_Color="#b9a883", Roughness=.9, Emission_Color="#b9a883", Emission_Strength=.05)); bm = bmesh.new(); K = 40; R0 = [bm.verts.new((.02 + .24 * math.cos(a), .01 + .24 * math.sin(a), 1.16)) for a in [math.tau * i / K for i in range(K)]]; R1 = [bm.verts.new((.02 + .13 * math.cos(a), .01 + .13 * math.sin(a), 1.44)) for a in [math.tau * i / K for i in range(K)]]
        for i in range(K): bm.faces.new((R0[i], R0[(i + 1) % K], R1[(i + 1) % K], R1[i]))
        me = bpy.data.meshes.new("shade"); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = link("shade", me, m); b.beam((-.10, .01, 1.42), (.14, .01, 1.42), .012, .008, br); b.beam((.02, -.11, 1.42), (.02, .13, 1.42), .012, .008, br); b.rod((.02, .01, 1.30), (.02, .01, 1.42), .035, plain("bulb", "#cfcabb", .3), 14); return b.done(.003) + [o, tube([(0, .14, .03), (.2, .3, .02), (.38, .16, .02), (.30, -.05, .02)], .007, plain("flex", "#1b1512", .6), "flex")]
    def boxes(b):
        c, t = mat("card", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(5, 7, .7), [(.4, 0.0), (.75, .5)]), card, "#3b2b1a"), Roughness=.9)), plain("tape", tape_, .5)
        def bx(x, y, z, w, d, h, a, open_=0):
            R_ = Matrix.Rotation(math.radians(a), 3, "Z"); f = lambda u, v, k: Vector((x, y, z)) + R_ @ Vector((u, v, k))
            if not open_: b.beam(f(-w / 2, 0, h / 2), f(w / 2, 0, h / 2), d, h, c); b.beam(f(-w / 2, 0, h + .002), f(w / 2, 0, h + .002), .05, .004, t); b.beam(f(-w / 2 - .002, 0, h * .8), f(-w / 2 + .002, 0, h * .8), .05, h * .4, t); return
            b.beam(f(-w / 2, 0, .02), f(w / 2, 0, .02), d, .04, c); [b.beam(f(-w / 2, s * d / 2, h / 2), f(w / 2, s * d / 2, h / 2), .012, h, c) for s in (1, -1)]; [b.beam(f(s * w / 2, -d / 2, h / 2), f(s * w / 2, d / 2, h / 2), .012, h, c) for s in (1, -1)]; [b.beam(f(-w / 2, s * (d / 2 + .07), h + .03 * s), f(w / 2, s * (d / 2 + .07), h + .03 * s), .15, .008, c) for s in (1, -1)]; [b.beam(f(s * (w / 2 + .06), -d / 2 + .02, h - .03), f(s * (w / 2 + .06), d / 2 - .02, h - .03), .13, .008, c) for s in (1, -1)]
        bx(-.36, .16, 0, .58, .46, .42, 6); bx(.28, .20, 0, .52, .44, .40, -9); bx(-.30, .16, .42, .46, .38, .32, -14); bx(.14, -.34, 0, .56, .42, .34, 12, 1); stuff = [soft_body("clothes", [(.05 + .1 * i, -.36 + .06 * (i % 2), .30, .11, .10, .07) for i in range(3)], cloth("shirts", "#8a2f2a", "#451512", .6, 14)), soft_body("clothes2", [(.26, -.26, .32, .10, .09, .06)], cloth("shirt2", "#c0b89f", "#6e664f", .6, 14))]; q = b.done(.004); b3 = Batch("t"); sticker(b3, -.42, .24, .745, .06); b3.box(-.03, -.47, .30, .13, -.36, .345, plain("frame", "#1a1512", .5)); b3.box(-.015, -.455, .345, .115, -.375, .347, plain("photo", "#8d9aa3", .3)); return q + stuff + b3.done()
    def fridge(b):
        w = mat("enamel", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(3, 8, .7), [(.45, 0.0), (.75, .4)]), "#b9b8ae", "#6f6a5c"), Roughness=.3)); b.box(-.36, -.30, .03, .36, .34, 1.62, w); b.box(-.36, -.36, .06, .36, -.305, 1.08, w); b.box(-.36, -.36, 1.10, .36, -.305, 1.62, w); h = plain("handle", "#8f9294", .3, .9); b.box(.24, -.41, .62, .28, -.36, 1.02, h); b.box(.24, -.41, 1.16, .28, -.36, 1.40, h)
        for x, z, c, s in ((-.20, 1.36, "#b5392c", .035), (-.06, 1.44, "#3f74b8", .03), (-.24, .92, "#d9a63a", .03), (.02, .84, "#4d7a3a", .035)): b.box(x - s, -.366, z - s, x + s, -.36, z + s, plain("magnet" + c, c, .5))
        b.box(-.12, -.364, 1.20, .06, -.36, 1.40, plain("drawing", "#e8e2d0", .8)); b.box(-.365, -.365, .95, .365, -.0, .99, plain("strap", "#c98a20", .7)); b.box(-.10, -.10, 1.62, .16, .12, 1.70, plain("cereal", "#7a4a22", .7)); sticker(b, -.24, .20, 1.622); return b.done(.02)
    def mattress(b):
        def f(n): q = n("ShaderNodeSeparateXYZ", Vector=n.obj()); x, y = q.outputs["X"], q.outputs["Y"]; sn = lambda v, k: n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", v, k))); d = n.math("MULTIPLY", sn(n.math("ADD", x, y), 15), sn(n.math("SUBTRACT", x, y), 15)); st = n.math("LESS_THAN", n.math("FRACT", n.math("MULTIPLY", y, 5.2)), .10); c = n.mix(st, "#a9a698", "#5c728c"); c = n.mix(n.ramp(n.noise(1.7, 6, .6, n.obj()), [(.56, 0.0), (.66, .45)]), c, "#8a7447"); return n.bsdf(Base_Color=n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1, d), .25), c, "#55534a"), Roughness=.95, Normal=n.bump(d, .8, .03))
        b.box(-1.0, -.68, .02, 1.0, .68, .24, mat("ticking", f)); o = b.done(.06); b2 = Batch("t"); sticker(b2, .84, -.52, .245, .08); b2.box(-1.002, -.692, .215, 1.002, -.682, .235, plain("piping", "#4a5f78", .8)); o[0].rotation_euler = (0, 0, 0); return o + b2.done()
    for nm, fn, W_, H_ in (("couch", couch, 2.5, 1.7), ("tv", tv, 1.7, 1.3), ("lamp", lamp, 1.3, 1.6), ("boxes", boxes, 1.9, 2.1), ("fridge", fridge, 1.3, 2.0), ("mattress", mattress, 2.5, 2.2)):
        reset(4); scene(); area((-1.0, -4.5, 3.2), (0, 0, .7), 2.4, 85, kelvin(5200)); limit(); fn(Batch(nm)); up_ = .30 if nm in ("lamp", "fridge") else .12; a = shoot("pr", -W_ / 2, W_ / 2, up_ - H_ / 2, up_ + H_ / 2, PROP * 2, samples, Ds.LEAN, bounces=3, top=8); g = grade(a, 1.0, .96, 0, 2, .006); C_ = math.cos(math.radians(Ds.LEAN)); ay = g.shape[0] / 2 + up_ * PROP * 2 * C_
        al = Image.fromarray(g[..., 3]); sh = np.asarray(al.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255; sh = np.roll(np.roll(sh, 5, 0), 3, 1)[..., None] * .75; al = g[..., 3:4].astype(np.float32) / 255; o = al + sh * (1 - al); c = (g[..., :3] * al + np.array([5, 7, 12]) * sh * (1 - al)) / np.maximum(o, 1e-3); g = np.concatenate([c, o * 255], 2).clip(0, 255).astype(np.uint8); done.append(g)
        if not pv: note("c_prop_" + nm, g, g.shape[1] / 2, ay, quality=86)
        print(nm, flush=True)
    return done
def contact(pics, name, k=1):
    w = max(p.shape[1] for p in pics) + 20; s = Image.new("RGB", (w * k, sum(max(p.shape[0] for p in pics[i:i + k]) + 14 for i in range(0, len(pics), k))), (47, 48, 53)); y = 6
    for i in range(0, len(pics), k):
        for j, p in enumerate(pics[i:i + k]): im = Image.fromarray(p, "RGBA"); s.paste(im, (10 + j * w, y), im)
        y += max(p.shape[0] for p in pics[i:i + k]) + 14
    s.save(os.path.join(CACHE, name)); print(name, s.size)
if __name__ == "__main__":
    pv = "preview" in sys.argv; smp = next((int(a[8:]) for a in sys.argv if a.startswith("samples=")), 24 if pv else 128); W_ = sys.argv[1:]
    if "marcus" in W_:
        r = []
        for nm, op in (("c_car_marcus", (0, 0)), ("c_car_marcus_open", (64, 0)), ("c_car_marcus_open2", (64, 60))): reset(2); light_studio(); warden(op); r.append(car_shot(nm, 5.5, 4.6 if any(op) else 2.5, smp, pv))
        contact(r, "pv_warden.png")
    if "cop" in W_: reset(2); light_studio(); cruiser(); contact([car_shot("c_car_cop", 5.6, 2.6, smp, pv)], "pv_cop.png")
    if "van" in W_: reset(2); light_studio(); van(); contact([car_shot("c_van", 7.6, 2.8, smp, pv)], "pv_van.png")
    if "lights" in W_ and not pv: lights()
    if "props" in W_: contact(props(smp, pv), "pv_props.png", 3)
    if not pv: write_index()
