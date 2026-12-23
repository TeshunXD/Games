"""Things that turn up in more than one still: parked cars, street lamps, wires, shop stock."""
from kit3d import *

def car(x, y, heading, col="#20242c", snow=.8, seed=0, lights=False):
    """a tired three-box sedan with snow on it. (x, y) = middle on the ground, heading in degrees (0 = nose towards +Y)"""
    rr = random.Random(seed); root = bpy.data.objects.new("car", None); bpy.context.scene.collection.objects.link(root); made = []
    paint = mat("paint" + col, lambda n: snowed(n, n.mix(n.math("MULTIPLY", n.ramp(n.pos_z(), [(.25, 1.0), (.7, 0.0)]), .75), col, "#77726d"), .32, .8))
    glass, tyre, trim = window_glass("carglass", "#07090c"), plain("tyre", "#0b0b0c", .9), plain("trim", "#8d9298", .28, .9)
    W = .9; prof = [(-2.42, .42), (-2.44, .74), (-2.36, .93), (-1.42, .98), (1.0, .97), (2.18, .86), (2.40, .72), (2.42, .40)]           # rear to nose, side view
    def arch(cy, r=.37): return [(cy + r * math.cos(t), .30 + r * math.sin(t)) for t in [math.pi * k / 10 for k in range(11)]]
    side = prof + [(2.30, .30)] + arch(1.45) + arch(-1.38) + [(-2.30, .30)]
    def extrude(poly, half, m, taper=None, bevel=.03):
        bm = bmesh.new(); L_ = [bm.verts.new((-half(p) if callable(half) else -half, p[0], p[1])) for p in poly]; R_ = [bm.verts.new((half(p) if callable(half) else half, p[0], p[1])) for p in poly]
        bm.faces.new(L_); bm.faces.new(R_[::-1]); [bm.faces.new((L_[i], R_[i], R_[(i + 1) % len(poly)], L_[(i + 1) % len(poly)])) for i in range(len(poly))]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("body"); bm.to_mesh(me); bm.free(); o = link("body", me, m); b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"; b.angle_limit = .5; b.harden_normals = False; made.append(o); return o
    extrude(side, lambda p: W - .07 * max(0, p[1] - .7) - .05 * max(0, abs(p[0]) - 2.0), paint, bevel=.04)
    cab = [(-1.62, .95), (-1.18, 1.38), (.18, 1.40), (.98, .95)]; hw = lambda p: .80 - (.17 if p[1] > 1.2 else 0)
    extrude(cab, hw, glass, bevel=.02); roof = [(-1.22, 1.375), (-1.14, 1.42), (.12, 1.435), (.24, 1.39)]; extrude(roof, .645, paint, bevel=.02)
    b = Batch("car")
    for s in (-1, 1):
        for (y0, z0), (y1, z1) in ((cab[0], cab[1]), (cab[3], cab[2]), ((-.28, .96), (-.32, 1.39))): b.beam((s * .805, y0, z0), (s * .645, y1, z1), .05, .06, paint, (1, 0, 0))
        b.box(s * .86, .72, 1.0, s * 1.02, .84, 1.12, paint); b.box(s * .885, -2.2, .60, s * .915, 2.2, .635, trim)
        for cy in (1.45, -1.38): b.rod((s * .68, cy, .31), (s * .89, cy, .31), .31, tyre, 24); b.rod((s * .87, cy, .31), (s * .905, cy, .31), .18, trim, 18)
        b.box(s * .52, -2.475, .60, s * .86, -2.43, .78, glow("tail", "#ff1808", 9) if lights else plain("taillens", "#4a0706", .15)); b.box(s * .55, 2.38, .56, s * .84, 2.435, .70, plain("lens", "#aab0b5", .1))
    b.box(-.88, -2.53, .42, .88, -2.42, .55, trim); b.box(-.88, 2.40, .40, .88, 2.50, .53, trim); b.box(-.26, -2.50, .62, .26, -2.455, .75, plain("plate", "#a9adb0", .5))
    made += b.done(.008)
    if snow:
        k = snow; made += [snow_cap(-.60, -1.16, .60, .16, 1.415, .11 * k, over=.06), snow_cap(-.80, -2.36, .80, -1.55, .955, .10 * k, over=.05), snow_cap(-.78, 1.02, .78, 2.26, .90, .08 * k, over=.09)]
        g = lambda x_, y_: .955 + (y_ + 1.62) * (1.38 - .95) / .44 + .03 + .02 * fbm(x_ * 3, y_ * 5, seed); made.append(grid("rearsnow", frange(-.62, .62, 20), frange(-1.62, -1.3, 8), g, snow_mat()))
    for o in made: o.parent = root
    root.location = (x, y, 0); root.rotation_euler = (0, 0, math.radians(heading)); return root

def shelf(b, x0, y0, z0, x1, y1, z1, rows, seed=0, axis="y", face=1):
    """grocery shelving stocked unevenly, with gaps"""
    rr = random.Random(seed); fr = plain("shelf", "#8a857c", .5); cols = ["#9c2f22", "#c8b27a", "#2f5a4c", "#d7d0bd", "#3a4a7a", "#b86a22", "#6d2f4a", "#7f8f4a", "#c9c4b8", "#1f3f5a", "#a8902f"]
    ms = [plain("stock%d" % i, c, .45) for i, c in enumerate(cols)]
    for r in range(rows + 1): z = z0 + (z1 - z0) * r / rows; b.box(x0, y0, z - .02, x1, y1, z, fr)
    for r in range(rows):
        z = z0 + (z1 - z0) * r / rows; hh = (z1 - z0) / rows; p, end = (y0, y1) if axis == "y" else (x0, x1)
        while p < end - .1:
            w = rr.uniform(.06, .2); n = rr.randint(1, 5); m = rr.choice(ms); h = rr.uniform(.4, .85) * hh
            for _ in range(n):
                if p > end - w: break
                if rr.random() > .1:
                    if axis == "y": b.box(x0 + .05 + rr.uniform(0, .06), p, z, x1 - .03, p + w * .92, z + h, m)
                    else: b.box(p, y0 + .03, z, p + w * .92, y1 - .05 - rr.uniform(0, .06), z + h, m)
                p += w
            p += rr.choice((0, .02, .15))

def coach(b, x0, y0, z0, L_=14.6, lit=True, riders=6):
    """one stainless rapid-transit car along X, its near side facing -Y; z0 = floor sill"""
    dark = plain("dark", "#0a0b0d", .8); g = clear_glass() if lit else window_glass(); lamp = lambda nm, c, p_: glow(nm, c, p_) if lit else plain("coachoff", "#1a1c1e", .7)
    y1, z1 = y0 + 2.6, z0 + 2.85; ss = mat("stainless", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(1.5, 6), [(.4, 0.0), (.8, .7)]), "#6b6f73", "#38302a"), Metallic=.85, Roughness=.38, Normal=n.bump(n.math("SINE", n.math("MULTIPLY", n.pos_z(), 190)), .15, .004)))
    b.box(x0, y0, z0, x0 + L_, y1, z0 + .9, ss); b.box(x0, y0, z1 - .55, x0 + L_, y1, z1 - .1, ss); b.box(x0 + .1, y0 + .25, z1 - .1, x0 + L_ - .1, y1 - .25, z1 + .08, painted_steel("roof", "#2a2c2e", .2)); b.box(x0 + .4, y0 + .3, z0 - .55, x0 + L_ - .4, y1 - .3, z0, dark); b.box(x0, y0 - .01, z0 + .52, x0 + L_, y0, z0 + .66, plain("stripe", "#7a1c14", .5))
    for t in (x0, x0 + L_ - .12): b.box(t, y0, z0, t + .12, y1, z1 - .1, ss)
    doors = (x0 + 3.2, x0 + 10.2); p = x0 + .5
    for d in doors: b.box(d, y0 - .015, z0 + .05, d + 1.2, y0 + .04, z0 + .95, ss); b.box(d + .58, y0 - .02, z0 + .05, d + .62, y0 + .05, z1 - .5, dark)
    while p < x0 + L_ - .4: b.box(p - .06, y0, z0 + .9, p + .06, y0 + .1, z1 - .55, ss); b.box(p - .06, y1 - .1, z0 + .9, p + .06, y1, z1 - .55, ss); p += 1.36
    b.quad([(x0, y0 + .05, z0 + .9), (x0 + L_, y0 + .05, z0 + .9), (x0 + L_, y0 + .05, z1 - .55), (x0, y0 + .05, z1 - .55)], g); b.box(x0, y0 + .1, z1 - .56, x0 + L_, y1, z1 - .5, lamp("coachceil", "#ffe6b8", 1.15)); b.box(x0, y0 + .75, z1 - .60, x0 + L_, y0 + .95, z1 - .57, lamp("coachlight", "#fff0cf", 5)); b.box(x0, y0 + 1.75, z1 - .60, x0 + L_, y0 + 1.95, z1 - .57, lamp("coachlight", "#fff0cf", 5)); b.box(x0, y1 - .12, z0 + .9, x0 + L_, y1 - .1, z1 - .55, lamp("coachwall", "#e8c794", .55)); b.box(x0, y1 - .5, z0 + .5, x0 + L_, y1 - .2, z0 + 1.15, plain("seat", "#27424f", .6))
    cloth = [plain("rider%d" % i, c, .9) for i, c in enumerate(("#15171c", "#2c2620", "#232c39", "#3a2020"))]; skin = plain("riderskin", "#4a2f24", .6)
    for _ in range(riders): q = x0 + R.uniform(.9, L_ - .9); yy = y0 + R.uniform(.35, 2.0); zz = z0 + (1.0 if R.random() < .6 else 1.35); m_ = R.choice(cloth); b.rod((q, yy, zz - .5), (q + R.uniform(-.04, .04), yy, zz + .30), .21, m_); b.rod((q, yy, zz + .3), (q, yy, zz + .42), .13, m_); b.rod((q, yy, zz + .42), (q + R.uniform(-.03, .03), yy, zz + .66), .095, skin)

def block(b, x0, y0, x1, y1, h, m, trim, lit=.2, seed=0, floors=3, faces="-y", sn=None, base=0):
    """a plain walk-up seen from a distance: sash windows with sills on the chosen faces, a few of them lit, snow on the roof"""
    rr = random.Random(seed); b.box(x0, y0, base, x1, y1, base + h, m); fh = (h - .8) / floors; pane = window_glass(); on = [glow("flat%d" % i, c, p_) for i, (c, p_) in enumerate((("#ffb060", .62), ("#ffcf96", .40), ("#a9c4e8", .24)))]
    for f in faces.split():
        ax, lo, hi = ("x", x0, x1) if f[1] == "y" else ("y", y0, y1); at_ = {"-y": y0, "+y": y1, "-x": x0, "+x": x1}[f]; sg = -1 if f[0] == "-" else 1; n = max(1, int((hi - lo - .8) / 2.2)); gap = (hi - lo) / n
        for r in range(floors):
            for k in range(n):
                c = lo + gap * (k + .5) + rr.uniform(-.06, .06); z = base + .9 + r * fh; w = .52; m_ = rr.choice(on) if rr.random() < lit else pane; q = lambda a0, a1, z0, z1, d, mm: b.box(a0, at_, z0, a1, at_ + sg * d, z1, mm) if ax == "x" else b.box(at_, a0, z0, at_ + sg * d, a1, z1, mm)
                q(c - w, c + w, z, z + 1.65, .02, m_); q(c - w - .12, c + w + .12, z - .12, z, .12, trim); q(c - w - .1, c + w + .1, z + 1.65, z + 1.85, .06, trim); q(c - w, c + w, z + .80, z + .86, .05, trim)
    b.box(x0 - .15, y0 - .15, base + h, x1 + .15, y1 + .15, base + h + .25, trim)
    if sn: snow_cap(x0, y0, x1, y1, base + h + .25, .18, sn, .3)
def ground(m, x0, x1, y0, y1, h=.12, f=.35, n=160, flat=None):
    """open snow, drifted; flat(x, y) in 0..1 presses it down where people and cars go"""
    return grid("ground", frange(x0, x1, n), frange(y0, y1, n, 1.7), lambda x, y: h * (.5 + fbm(x * f, y * f, 2)) * (1 - (flat(x, y) if flat else 0)), m)
def pole(b, x, y, h, m, arm=1.1):
    b.rod((x, y, 0), (x + R.uniform(-.1, .1), y, h), .12, m); b.beam((x - arm, y, h - .6), (x + arm, y, h - .55), .09, .1, m); return [(x + k, y, h - .5) for k in (-arm * .9, -arm * .3, arm * .9)]
def fence(b, a, c, h, m, step=2.6):
    """chain link, sagging between posts"""
    a, c = Vector(a), Vector(c); L_ = (c - a).length; n = max(1, int(L_ / step)); d = (c - a) / L_; up = Vector((0, 0, 1))
    for i in range(n + 1): q = a.lerp(c, i / n); b.rod(q, q + up * (h + .08), .03, m, 6)
    b.rod(a + up * h, c + up * h, .018, m, 6); k = 0
    while k < L_:
        for s in (1, -1):
            p0 = a + d * k + up * (0 if s > 0 else h); p1 = a + d * min(L_, k + h) + up * (h if s > 0 else 0); b.beam(p0, p1, .006, .006, m)
        k += .13
def pine(b, x, y, h, m, trunk, sn, seed=0):
    """a fir built from drooping branches, with snow on the tops of some of them"""
    rr = random.Random(seed); b.rod((x, y, 0), (x, y, h), .10, trunk, 6); z = h * .12
    while z < h * .98:
        r = (h - z) * .27 * rr.uniform(.75, 1.15)
        for k in range(11): a = rr.uniform(0, 6.28); d = Vector((math.cos(a), math.sin(a), 0)); s_ = d.cross(Vector((0, 0, 1))) * r * .22; o = Vector((x, y, z)); e = o + d * r - Vector((0, 0, r * rr.uniform(.25, .6))); mid = o + d * r * .5 + Vector((0, 0, .02)); b.quad([o, mid + s_, e, mid - s_], sn if rr.random() < .33 else m)
        z += h * .035
def globe(x, y, z, r, m):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r); me = bpy.data.meshes.new("globe"); bm.to_mesh(me); bm.free(); me.shade_smooth(); o = link("globe", me, m); o.location = (x, y, z); return o
