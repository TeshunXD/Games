"""Every vehicle in Port Solana, as reusable models. build(kind, colour, snow, seed, lights) returns the root object, nose towards +X, standing on z = 0.
kinds: sedan, suv, crossover, muscle, wedge, hauler. All makes are invented. Run: python render/vehicles.py [preview] to redo gen/map/car_*.webp"""
from topdown import *

# x stations from tail to nose: x, half width, bottom, shoulder height, height on the centre line
BODY = {
    "sedan": [(-2.40, .74, .42, .72, .78), (-2.30, .84, .36, .86, .96), (-1.60, .90, .30, .92, 1.00), (-.6, .91, .28, .92, .98), (.6, .91, .28, .90, .97), (1.10, .91, .28, .89, .97), (1.80, .89, .30, .83, .91), (2.26, .84, .34, .74, .80), (2.42, .74, .42, .64, .68)],
    "suv": [(-2.45, .82, .50, .86, .92), (-2.36, .92, .42, 1.02, 1.10), (-1.55, 1.00, .38, 1.10, 1.18), (-.4, .985, .36, 1.08, 1.14), (.7, .985, .36, 1.07, 1.14), (1.30, 1.00, .38, 1.05, 1.15), (1.95, .97, .42, .98, 1.08), (2.32, .90, .46, .88, .95), (2.47, .78, .50, .74, .78)],
    "crossover": [(-2.36, .74, .50, .90, 1.02), (-2.24, .87, .42, 1.02, 1.12), (-1.45, .96, .36, 1.04, 1.12), (-.3, .94, .34, 1.00, 1.08), (.7, .94, .34, .97, 1.05), (1.35, .96, .36, .93, 1.02), (1.90, .92, .38, .84, .92), (2.24, .80, .42, .72, .78), (2.36, .62, .46, .62, .66)],
    "muscle": [(-2.34, .80, .44, .74, .82), (-2.26, .89, .38, .84, .92), (-1.45, .97, .30, .92, .98), (-.55, .90, .27, .86, .94), (.40, .895, .27, .84, .93), (1.30, .95, .29, .84, .95), (1.95, .94, .33, .80, .90), (2.32, .90, .38, .74, .80), (2.42, .86, .44, .66, .70)],
    "wedge": [(-2.36, .84, .40, .72, .80), (-2.24, .98, .30, .80, .90), (-1.50, 1.05, .22, .82, .98), (-.70, 1.00, .20, .74, .94), (.30, .93, .20, .66, .84), (1.25, 1.00, .20, .62, .74), (1.85, .95, .20, .50, .58), (2.26, .60, .22, .38, .43), (2.46, .20, .24, .32, .34)],
}
# glasshouse: x, half width at the sill, sill height, roof height, half width at the roof; and the painted roof panel x range, colour (None = body colour)
HOUSE = {
    "sedan": ([(-1.62, .74, .96, .97, .56), (-1.12, .78, .95, 1.37, .62), (-.3, .80, .94, 1.42, .64), (.28, .80, .94, 1.38, .62), (1.02, .76, .95, .96, .60)], (-1.16, .26), None),
    "suv": ([(-2.32, .80, 1.10, 1.12, .66), (-2.02, .84, 1.10, 1.62, .72), (-.6, .87, 1.10, 1.72, .75), (.36, .86, 1.10, 1.66, .73), (1.14, .82, 1.12, 1.14, .68)], (-2.08, .34), None),
    "crossover": ([(-2.10, .72, 1.08, 1.10, .56), (-1.40, .80, 1.06, 1.50, .62), (-.35, .84, 1.04, 1.61, .66), (.35, .83, 1.03, 1.54, .64), (1.34, .78, 1.02, 1.03, .62)], None, None),
    "muscle": ([(-1.80, .70, .95, .96, .58), (-1.12, .74, .93, 1.24, .60), (-.62, .78, .91, 1.29, .62), (-.18, .78, .91, 1.26, .60), (.44, .76, .92, .93, .62)], (-1.36, -.18), None),
    "wedge": ([(-.95, .58, .92, .94, .44), (-.55, .70, .88, 1.09, .50), (-.10, .76, .82, 1.13, .53), (.22, .78, .78, 1.08, .54), (1.18, .74, .73, .74, .58)], (-.62, .08), None),
}
LEN = {"sedan": 4.84, "suv": 4.94, "crossover": 4.72, "muscle": 4.80, "wedge": 4.86, "hauler": 8.30}
def _loft(name, rows, m, sub=2):
    """rows of (y, z) half sections, each at its x; mirrored, skinned and smoothed"""
    V = []; F = []; n = len(rows[0][1]); k = 2 * n - 1
    for x, sec in rows: V += [(x, y, z) for y, z in sec] + [(x, -y, z) for y, z in sec[-2::-1]]
    for i in range(len(rows) - 1): F += [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for j in range(k - 1)]
    F += [tuple(range(k)), tuple(range((len(rows) - 1) * k, len(rows) * k))[::-1]]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = link(name, me, m); s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = sub; return o
def _paint(kind, col, snow):
    """lacquer with panel gaps, salt spray low down and behind the wheels, a crust of old snow when it has been parked"""
    lines = {"sedan": (1.04, -1.62), "suv": (1.18, -2.30), "crossover": (1.38, -2.12), "muscle": (.46, -1.82), "wedge": (1.24, -1.02)}.get(kind, ())
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.obj()); x, y, z = [q.outputs[a] for a in "XYZ"]; ay = n.math("ABSOLUTE", y); gap = None
        for v in lines: g = n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", n.math("ADD", x, n.math("MULTIPLY", n.math("MULTIPLY", y, y), .16)), v)), .011); gap = g if gap is None else n.math("MAXIMUM", gap, g)
        if kind not in ("hauler", "bed"): side = n.math("MULTIPLY", n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", ay, .74)), .009), n.math("GREATER_THAN", x, lines[0])); gap = n.math("MAXIMUM", gap, side)
        dirt = n.math("ADD", n.math("MULTIPLY", n.ramp(z, [(.35, 1.0), (.95, .10)]), n.ramp(n.noise(3, 8, .7, n.obj()), [(.25, .2), (.7, 1.0)])), n.math("MULTIPLY", n.ramp(n.noise(1.4, 8, .7, n.obj()), [(.45, 0.0), (.75, .35)]), 1.0)); c = n.mix(n.math("MULTIPLY", dirt, .75, True), col, "#6d6964")
        if gap is not None: c = n.mix(n.math("MULTIPLY", gap, .85), c, "#050505")
        if snow: return snowed(n, c, .34, 1.32 - .72 * snow, None, 0, .16, 4)
        return n.bsdf(Base_Color=c, Roughness=n.math("ADD", .22, n.math("MULTIPLY", dirt, .5)), Coat_Weight=.5, Coat_Roughness=.12)
    return mat("lacquer_%s_%s_%g" % (kind, col, snow), f)
def _wheels(b, xs, w, r=.34, wd=.24):
    ty, rim = plain("tyre", "#0a0a0b", .9), plain("rim", "#6e7175", .35, .9)
    for x in xs:
        for s in (-1, 1): b.rod((x, s * (w - wd), r), (x, s * w, r), r, ty, 26); b.rod((x, s * (w - .02), r), (x, s * (w + .006), r), r * .62, rim, 18)

def build(kind, col="#8a8d90", snow=0, seed=0, lights=False):
    rr = random.Random(seed); root = bpy.data.objects.new(kind, None); bpy.context.scene.collection.objects.link(root); made = []; before = set(bpy.data.objects)
    glass = mat("autoglass%g" % snow, lambda n: snowed(n, "#06080b", .10, 1.30 - .74 * snow, None, 0, .16, 4) if snow else n.bsdf(Base_Color="#06080b", Roughness=n.ramp(n.noise(4, 6, .6, n.obj()), [(.3, .06), (.8, .22)]), Specular_IOR_Level=.7))
    black, trim = plain("blacktrim", "#0b0b0c", .55), plain("brightwork", "#a9adb1", .22, 1); head = glow("headlens", "#fff1d2", 14) if lights else plain("headoff", "#9aa0a5", .15); tail = glow("taillens_on", "#ff1a0a", 7) if lights else plain("taillens", "#4a0706", .2); amber = plain("amberlens", "#a85a10", .3)
    b = Batch(kind)
    if kind == "hauler": _hauler(b, col, snow, black, trim, head, tail, glass, lights)
    else:
        p = _paint(kind, col, snow); L_ = LEN[kind] / 2; rows = BODY[kind]
        _loft("body", [(x, [(w * .90, zl), (w * .985, zl + .10), (w, zl + .55 * (zs - zl)), (w * .985, zs - .03), (w * .86, zs + .42 * (zt - zs)), (w * .45, zt), (0, zt)]) for x, w, zl, zs, zt in rows], p)
        hs, panel, _ = HOUSE[kind]
        _loft("glasshouse", [(x, [(w, zs - .12), (w, zs), (w * .5 + wr * .5, zs * .5 + zr * .5), (wr, zr - .05 * (zr - zs > .1)), (wr * .8, zr), (0, zr + .012)]) for x, w, zs, zr, wr in hs], glass)
        at = lambda x, k: float(np.interp(x, [h[0] for h in hs], [h[k] for h in hs]))
        if panel: _loft("roof", [(x, [(at(x, 4) * k + .015, at(x, 3) - .035 + dz), (at(x, 4) * k * .93, at(x, 3) + .010 + dz), (at(x, 4) * k * .5, at(x, 3) + .026 + dz), (0, at(x, 3) + .030 + dz)]) for x, k, dz in [(panel[0], .96, -.02), (panel[0] + .10, 1.0, 0), ((panel[0] + panel[1]) / 2, 1.0, .004), (panel[1] - .10, 1.0, 0), (panel[1], .96, -.02)]], p, 1)
        for s in (-1, 1):                                                                 # pillars, mirrors, sills
            f, f2, r2, r1 = hs[-1], hs[-2], hs[1], hs[0]
            b.beam((f[0] - .04, s * f[1] * .98, f[2] + .02), (f2[0], s * f2[4] * .99, f2[3] - .01), .055, .05, p, (1, 0, 0)); b.beam((r1[0] + .04, s * r1[1] * .97, r1[2] + .02), (r2[0], s * r2[4] * .99, r2[3] - .01), .09 if kind != "muscle" else .20, .05, p, (1, 0, 0))
            mx = f2[0] + (f[0] - f2[0]) * .42; mw = at(mx, 1); b.box(mx - .07, s * (mw + .10), f[2] - .02, mx + .03, s * (mw + .23), f[2] + .11, p); b.beam((mx, s * (mw - .02), f[2] + .02), (mx, s * (mw + .14), f[2] + .04), .05, .04, black)
        w = lambda x: float(np.interp(x, [q[0] for q in rows], [q[1] for q in rows])); zt = lambda x: float(np.interp(x, [q[0] for q in rows], [q[4] for q in rows]))
        _wheels(b, (1.45, -1.42) if kind != "wedge" else (1.42, -1.40), max(q[1] for q in rows) - .02, .36 if kind == "suv" else .33)
        for s in (-1, 1):
            if kind == "wedge": b.beam((2.08, s * .56, .47), (1.62, s * .86, .56), .13, .04, head); b.beam((-2.33, s * .30, .74), (-2.28, s * .88, .74), .06, .06, tail)
            elif kind == "muscle": b.rod((2.37, s * .70, .60), (2.435, s * .70, .60), .10, head, 18); b.box(-2.37, s * .30, .62, -2.30, s * .78, .74, tail)
            else: b.beam((2.40 if kind != "crossover" else 2.22, s * .52, .72), (2.10 if kind != "crossover" else 1.92, s * (.88 if kind != "crossover" else .86), .80), .13, .07, head); b.beam((-2.42 if kind != "crossover" else -2.33, s * .42, .82), (-2.24, s * .86, .90), .09, .09, tail)
        if kind == "sedan": b.box(2.40, -.80, .42, 2.50, .80, .54, trim); b.box(-2.50, -.80, .44, -2.40, .80, .57, trim); [b.beam((1.10, s * .34, .985), (2.2, s * .30, .825), .025, .012, p) for s in (-1, 1)]
        if kind == "suv":
            for s in (-1, 1): b.beam((-1.95, s * .70, 1.70), (.22, s * .70, 1.72), .035, .04, trim); b.beam((1.22, s * .42, 1.155), (2.30, s * .30, .965), .05, .012, p)
            b.box(-1.15, -.44, 1.735, .10, .44, 1.755, plain("sunroof", "#07080a", .08)); b.box(-2.42, -.62, 1.50, -2.05, .62, 1.56, p); b.box(2.42, -.42, .50, 2.50, .42, .84, black); [b.box(2.44, -.40 + i * .10, .52, 2.51, -.36 + i * .10, .82, trim) for i in range(9)]
        if kind == "crossover": b.beam((-2.02, -.66, 1.15), (-2.02, .66, 1.15), .16, .03, p); b.beam((-1.0, 0, 1.585), (.3, 0, 1.60), .05, .02, black)
        if kind == "muscle":                                                             # shaker scoop with its cut-out, blackout stripes, chrome blades fore and aft
            b.box(.72, -.34, .945, 1.58, .34, .965, black); _loft("scoop", [(x, [(w_, .95), (w_ * .97, h), (0, h + .02)]) for x, w_, h in ((.80, .20, 1.00), (.95, .25, 1.07), (1.42, .24, 1.08), (1.50, .22, 1.05))], plain("scoop", "#b9bcbf", .3, .8), 1); b.box(1.50, -.18, .97, 1.53, .18, 1.05, black)
            for s in (-1, 1): b.beam((-2.20, s * .60, .945), (-1.86, s * .60, .985), .34, .012, black); b.beam((1.70, s * .52, .915), (2.28, s * .52, .815), .10, .012, black)
            b.box(2.42, -.88, .46, 2.52, .88, .58, trim); b.box(-2.44, -.86, .48, -2.33, .86, .60, trim); b.beam((-2.26, -.80, .955), (-2.26, .80, .955), .16, .035, p)
        if kind == "wedge":                                                              # engine slats, side intakes, fin and wing
            for i in range(6): b.box(-1.86 + i * .15, -.40 + i * .008, .965 + i * .004, -1.78 + i * .15, .40 - i * .008, .985 + i * .010, black)
            for s in (-1, 1):
                b._add(black, [(-.30, s * .90, .80), (-1.02, s * .97, .83), (-1.18, s * .72, .955), (-.52, s * .70, .90)], [(0, 1, 2, 3)]); b._add(black, [(1.96, s * .22, .530), (1.55, s * .30, .632), (1.62, s * .60, .605), (1.98, s * .48, .500)], [(0, 1, 2, 3)])
                b.box(-2.22, s * .56 - .02, .78, -2.02, s * .56 + .02, 1.10, black); b.box(-2.36, s * .93, 1.05, -2.02, s * .955, 1.18, black)
            b.beam((-2.20, -.94, 1.11), (-2.20, .94, 1.11), .30, .025, black); b.box(-2.46, -.70, .24, -2.34, .70, .34, black); b.beam((1.0, 0, .765), (2.38, 0, .36), .02, .012, black)
        if snow: s_ = snow_mat("bank", .45, "#cfd6df"); z0 = at(-.4, 3); made.append(snow_cap(-1.15 if kind != "suv" else -1.95, -.60, .22, .60, z0 - .02, .12 * snow, s_, .08, .07))
    b.done(.006)
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o is not root: o.parent = root
    return root
def _hauler(b, col, snow, black, trim, head, tail, glass, lights):
    """cab-over flatbed of Dunmore Auto Transport, usually with somebody's crossover on it"""
    white = _paint("hauler", "#c9ccce", snow); blue = _paint("bed", col, 0); steel = painted_steel("beddeck", "#4a4e52", .4, False); x0, x1 = 2.25, 4.08
    _loft("cab", [(x, [(w, .55), (w, 1.35), (w * .985, zt - .25), (w * .90, zt), (0, zt + .03)]) for x, w, zt in ((x0, 1.00, 2.30), (x0 + .12, 1.03, 2.40), (x0 + .9, 1.04, 2.44), (x1 - .32, 1.03, 2.36), (x1 - .05, 1.01, 1.55), (x1, .98, 1.30))], white, 1)
    b._add(glass, [(x1 - .33, -.92, 2.375), (x1 - .33, .92, 2.375), (x1 - .02, .95, 1.52), (x1 - .02, -.95, 1.52)], [(0, 1, 2, 3)]); b.box(x1 - .02, -.98, .48, x1 + .10, .98, .86, trim)
    for s in (-1, 1):
        b.box(x1 - .02, s * .62, .78, x1 + .07, s * .93, .98, head); b.box(x1 - .42, s * 1.12, 1.55, x1 - .26, s * 1.34, 2.05, black); b.beam((x1 - .34, s * 1.0, 2.1), (x1 - .34, s * 1.24, 2.02), .03, .03, black); b.box(-4.14, s * .70, .80, -4.06, s * 1.10, .94, tail)
        b.box(-3.9, s * 1.02, .82, 1.95, s * 1.18, 1.02, blue); b.box(-1.9, s * .92, .35, 1.6, s * 1.16, .80, blue); b.beam((2.12, s * .98, 1.5), (.70, s * 1.10, 1.02), .16, .50, blue, (0, 0, 1))
    b.box(-4.10, -1.04, .92, 2.05, 1.04, 1.0, steel); [b.box(-3.9 + i * .42, -1.0, 1.0, -3.86 + i * .42, 1.0, 1.012, black) for i in range(14)]; b.box(1.95, -1.16, .9, 2.14, 1.16, 1.95, blue); b.box(1.90, -1.16, 1.90, 2.16, 1.16, 1.97, white)
    b.box(x0 + .35, -.62, 2.44, x0 + .55, .62, 2.56, plain("beaconbase", "#141414", .5)); [b.box(x0 + .36, y - .16, 2.46, x0 + .54, y + .16, 2.60, plain("beacon", "#c2690f", .25)) for y in (-.42, .42)]
    o = lettering("DUNMORE", .40, plain("fleetblue", col, .5), "label", 0, .02); o.rotation_euler = (0, 0, math.pi / 2); o.location = (x0 + 1.12, 0, 2.475)
    _wheels(b, (3.25,), 1.02, .40, .28); _wheels(b, (-2.55,), 1.08, .40, .46)
    b.beam((4.0, -.9, 2.40), (4.0, .9, 2.40), .02, .02, black); c = build("crossover", "#16264a", 0, 3); c.location = (-1.25, 0, 1.0)
    for x in (.05, -2.75): [b.beam((x, s * .98, 1.25), (x + .25, s * 1.04, 1.03), .05, .012, plain("strap", "#b8892a", .7)) for s in (-1, 1)]

# the cars that drive past: name, kind, colour, crust of snow on the roof
TRAFFIC = [("suv", "suv", "#c3c6c8", 0), ("crossover", "crossover", "#1a2c55", 0), ("sedan", "sedan", "#4a4740", .55), ("sedan2", "sedan", "#5a1f1c", 0), ("muscle", "muscle", "#b3160f", 0), ("wedge", "wedge", "#a9afb6", 0), ("hauler", "hauler", "#1c4f93", 0)]
def studio():
    """even light from above, a little stronger from the street lamps' side, so a car can turn any way on the map"""
    world("#7f8ba0", "#5a6476", "#2a2d33", .55); key = area((0, 0, 9), (0, 0, 0), 7, 430, kelvin(4600)); key.visible_glossy = False; area((3.2, 1.6, 6), (0, 0, .8), .8, 34, kelvin(3000)); area((-6, 0, 5), (0, 0, .6), 3, 120, kelvin(6500)); area((6, 0, 5), (0, 0, .6), 3, 120, kelvin(6500))
if __name__ == "__main__":
    k = 52 * .8 * 2; out = []
    for name, kind, col, sn in TRAFFIC:
        reset(2); studio(); build(kind, col, sn, 1, True); L_ = LEN[kind] + .5; a = shoot("car_" + name, -L_ / 2, L_ / 2, -1.45, 1.45, k, 64, 0, bounces=4)
        g = grade(a, 1.0, 1.0, .06, 1, .006); out.append(Image.fromarray(g, "RGBA")); print(name, g.shape[1], g.shape[0], save(g, "car_" + name, quality=86) // 1024, "KB")
    s = Image.new("RGB", (760, sum(i.height for i in out) + 10), (52, 52, 56)); y = 4
    for i in out: s.paste(i, (10, y), i); y += i.height
    s.save(os.path.join(CACHE, "cars.png"))
