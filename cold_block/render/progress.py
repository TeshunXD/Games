"""PROGRESS: ten to three, engine off. Marcus watching a corner from his own car; his face is only in the mirror."""
from props import *
from human import cached, marcus, move
W, H = 1136, 416
DRIVE = {"spine05": (-6, 0, 0), "spine03": (4, 0, 0), "spine01": (6, 0, 0), "neck01": (4, 0, 0), "head": (2, 0, -5), "upperleg01.L": (-84, 0, 8), "lowerleg01.L": (62, 0, 0), "upperleg01.R": (-84, 0, -8), "lowerleg01.R": (62, 0, 0),
         "upperarm01.L": (-44, 46, 0), "lowerarm01.L": (-42, 10, -10), "wrist.L": (18, 0, 0), "upperarm01.R": (-30, -56, 0), "lowerarm01.R": (-34, -12, 8)}
IDLE = {"upperleg01.L": (-3, -3, 0), "upperleg01.R": (2, 4, 0), "spine03": (3, 0, 5), "neck01": (8, 0, 8), "upperarm01.L": (8, 62, 0), "lowerarm01.L": (-52, 26, -8), "upperarm01.R": (10, -62, 0), "lowerarm01.R": (-50, -26, 8)}

SMOKE = {"upperleg01.L": (-10, -5, 0), "lowerleg01.L": (16, 0, 0), "upperleg01.R": (3, 2, 0), "spine03": (-3, 4, 0), "spine01": (4, -4, 0), "neck01": (10, 0, -6), "upperarm01.L": (12, 66, 0), "lowerarm01.L": (-26, 14, 0), "upperarm01.R": (-34, -62, 0), "lowerarm01.R": (-104, -26, 26)}

def build():
    reset(12); world("#02060a", "#06131a", "#10201f", .55); b = Batch("car"); vinyl = mat("vinyl", lambda n: n.bsdf(Base_Color=n.mix(n.noise(9, 6), "#0c0d0e", "#1c1a18"), Roughness=.48, Normal=n.bump(n("ShaderNodeTexVoronoi", Vector=n.pos(), Scale=420).outputs[0], .35, .0008))); cloth = plain("liner", "#26241f", .95); metal = plain("chrome", "#9a9da0", .2, 1); black = plain("matte", "#070708", .6)
    # ---- shell of the car, forward is +Y, street level is z=0
    b.box(-.74, .56, 1.335, .74, -1.5, 1.37, cloth)
    for s in (-1, 1): b.beam((s * .74, 1.32, .96), (s * .61, .56, 1.34), .07, .055, vinyl, (1, 0, 0)); b.beam((s * .62, .56, 1.335), (s * .62, -1.2, 1.335), .09, .05, cloth); b.beam((s * .74, -.18, .9), (s * .62, -.22, 1.34), .10, .05, vinyl, (1, 0, 0)); b.box(s * .70, 1.4, .3, s * .78, -1.4, .95, vinyl); b.rod((s * .69, .15, .90), (s * .69, .75, .90), .022, vinyl)
    b.beam((-.62, .57, 1.335), (.62, .57, 1.335), .07, .035, vinyl); b.box(-.30, .44, 1.315, -.44 - .12, .56, 1.332, cloth); [b.box(x0, .30, 1.31, x0 + .40, .53, 1.328, cloth) for x0 in (-.56, .14)]       # visors
    b.box(-.74, .84, .60, .74, 1.36, .90, vinyl); b.box(-.74, .80, .885, .74, 1.38, .935, vinyl); b.box(-.58, .80, .90, -.12, .98, .985, vinyl)                                                                       # dash and cluster hood
    dial = glow("dial", "#ffa24a", 1.7); b.box(-.54, .815, .80, -.16, .83, .955, black)
    for x in (-.45, -.26): b.rod((x, .812, .88), (x, .816, .88), .055, plain("dialface", "#0b0b0b", .4), 48); [b.beam((x + .040 * math.cos(a), .811, .88 + .040 * math.sin(a)), (x + .050 * math.cos(a), .811, .88 + .050 * math.sin(a)), .003, .001, dial, (0, 1, 0)) for a in np.linspace(-.7, 3.84, 13)]; b.beam((x, .809, .88), (x - .030, .809, .85), .004, .001, glow("needle", "#ff3a14", 3), (0, 1, 0))
    b.box(-.05, .80, .72, .19, .84, .79, black); t = lettering("2:47", .040, glow("clock", "#ffb04a", 3.2), track=.002); t.location = (.03, .797, .742)
    b.box(.30, .815, .66, .66, .83, .84, vinyl)
    b.box(-.74, .02, .30, .74, .20, .93, vinyl); [b.rod((x, .015, .35), (x, .015, .925), .006, vinyl) for x in np.linspace(-.68, .68, 13)]; b.rod((-.72, .11, .925), (.72, .11, .925), .088, vinyl, 24)                      # bench seat
    for a0 in range(48): a, c = a0 * math.tau / 48, (a0 + 1) * math.tau / 48; f = lambda q: (-.36 + .195 * math.cos(q), .60 + .195 * math.sin(q) * .42, .90 + .195 * math.sin(q) * .90); b.rod(f(a), f(c), .0135, vinyl, 12)
    b.beam((-.55, .60, .90), (-.17, .60, .90), .05, .025, vinyl); b.rod((-.36, .60, .90), (-.36, .80, .82), .035, vinyl)
    # ---- mirror: angled so the back seat sees the driver's eyes
    ps = cached("driver", lambda: marcus(DRIVE, 2, False, True, (("L", 62), ("R", 40)), (9, 2))[1]); root = move(ps, (-.37, .20, -.655), 180); bpy.context.view_layer.update()
    ey = [o for o in ps if o.name.startswith("eye_")]; eye = sum(((o.matrix_world @ Vector(v.co)) for o in ey for v in o.data.vertices), Vector()) / sum(len(o.data.vertices) for o in ey); print("eyes at", [round(q, 3) for q in eye])
    cam = Vector((.20, -.62, 1.165)); mp = Vector((.05, .66, 1.225)); n_ = ((cam - mp).normalized() + (eye - mp).normalized()).normalized(); r_ = n_.cross(Vector((0, 0, 1))).normalized(); u_ = r_.cross(n_); mw, mh = .150, .036; q = lambda i, j, d=0: mp + r_ * i + u_ * j + n_ * d
    ring = [(mw * math.copysign(abs(math.cos(t)) ** .35, math.cos(t)), mh * math.copysign(abs(math.sin(t)) ** .5, math.sin(t))) for t in np.linspace(0, math.tau, 64, endpoint=False)]; b.quad([q(i, j, .002) for i, j in ring], mat("mirror", lambda n: n("ShaderNodeBsdfGlossy", Color=(.80, .84, .86, 1), Roughness=.004)))
    for (i, j), (k, l) in zip(ring, ring[1:] + ring[:1]): b.quad([q(i, j, .002), q(k, l, .002), q(k * 1.06, l * 1.20, .004), q(i * 1.06, j * 1.20, .004)], black); b.quad([q(i * 1.06, j * 1.20, .004), q(k * 1.06, l * 1.20, .004), q(k * .9, l * .9, -.03), q(i * .9, j * .9, -.03)], black)
    b.beam(q(0, 0, -.03), (.02, .70, 1.325), .02, .02, black); hang(q(.012, -.036, -.01), q(-.010, -.036, -.01), .10, .0012, plain("cord", "#7a6a4a", .8)); tg = Batch("tag"); c_ = q(0, -.165, -.01); tg.box(c_.x - .030, c_.y - .001, c_.z - .032, c_.x + .030, c_.y + .001, c_.z + .030, plain("tag", "#a3781f", .7)); tg.done(.002); t = lettering("GANT YD", .017, plain("tagink", "#15120c", .8)); t.location = (c_.x, c_.y - .0018, c_.z + .006); t = lettering("118", .030, plain("tagink", "#15120c", .8)); t.location = (c_.x, c_.y - .0018, c_.z - .022)
    # ---- windscreen: thin glass, meltwater on the outside, slush where the wipers stopped
    A, B_, C, D = Vector((-.72, 1.34, .945)), Vector((.72, 1.34, .945)), Vector((.60, .60, 1.335)), Vector((-.60, .60, 1.335)); b.quad([A, B_, C, D], clear_glass("screen")); on = lambda u, v: A.lerp(B_, u).lerp(D.lerp(C, u), v); nn = (B_ - A).cross(D - A).normalized()
    rr = random.Random(5); V = []; F = []
    def drop(p_, r, sq=1.0):
        k = len(V); d1 = (B_ - A).normalized(); d2 = nn.cross(d1); N = 10
        for j, (rad, h) in enumerate(((1, 0), (.86, .34), (.5, .56))): V.extend(tuple(p_ + (d1 * math.cos(a) + d2 * math.sin(a) * sq) * r * rad + nn * r * h * .9) for a in [i * math.tau / N for i in range(N)])
        V.append(tuple(p_ + nn * r * .55)); [F.append((k + j * N + i, k + j * N + (i + 1) % N, k + (j + 1) * N + (i + 1) % N, k + (j + 1) * N + i)) for j in range(2) for i in range(N)]; [F.append((k + 2 * N + i, k + 2 * N + (i + 1) % N, k + 3 * N)) for i in range(N)]
    for _ in range(5200):
        u, v = rr.random(), rr.random(); swept = min(math.hypot((u - .30) * 1.44, (v + .10) * .84), math.hypot((u - .78) * 1.44, (v + .10) * .84)) < .62
        if swept and rr.random() < .80: continue
        drop(on(u, v), rr.uniform(.0006, .0016) * (1 + 1.6 * rr.random() ** 6), rr.uniform(.9, 1.5))
    for _ in range(9):                                                                                                                                    # runs
        u, v = rr.random(), rr.uniform(.5, 1); L_ = rr.uniform(.15, .45)
        for k in range(26): drop(on(u + .003 * math.sin(k * .5 + u * 40), max(.01, v - L_ * k / 26)), .0008 * (1.6 - k / 40), 1.8)
    me = bpy.data.meshes.new("drops"); me.from_pydata(V, [], F); me.shade_smooth(); link("drops", me, mat("water", lambda n: n("ShaderNodeBsdfGlass", IOR=1.33, Roughness=0)))
    for u0, u1, h in ((0, .16, .16), (.84, 1, .13), (.0, 1, .045)):
        o = grid("slush", frange(0, 1, 150), frange(0, 1, 14), lambda x, y: 0, snow_mat("slush", .3)); [setattr(v_, "co", on(u0 + (u1 - u0) * v_.co.x, v_.co.y * h * (.7 + .8 * abs(fbm(v_.co.x * 3 + u0 * 7, 0, 1, 2)))) + nn * (.002 + .012 * math.sin(math.pi * v_.co.y) * (.6 + fbm(v_.co.x * 8, v_.co.y * 2, u0, 2)))) for v_ in o.data.vertices]
    b.beam((-.56, 1.36, .955), (.02, 1.26, 1.01), .012, .012, black); b.beam((.02, 1.36, .955), (.62, 1.25, 1.02), .012, .012, black)
    b.box(-.80, 1.38, .82, .80, 2.6, .90, plain("bonnet", "#12181a", .25)); snow_cap(-.78, 1.42, .78, 2.6, .90, .06, snow_mat("snow", .3))
    b.done(.004)
    # ---- the corner: a tap room with the lights on, four of the Tollmen outside it
    o = Batch("corner"); brk = brick("tapbrick", "#4a2f27", "#33201b", "#5b554d", .6, axis="y"); FY = 15.5; o.box(-14, FY, 0, 1.6, FY + .4, 9, brk); o.box(1.2, FY, 0, 1.6, 40, 9, brick("tapside", "#4a2f27", "#33201b", "#5b554d", .6)); wall = plain("tapwall", "#6a5a3c", .8)
    for x0, x1 in ((-7.6, -5.0), (-4.7, -2.9), (-1.2, .9)): o.box(x0, FY - .02, 1.0, x1, FY - .01, 2.55, mat("tapwindow", lambda n: n("ShaderNodeEmission", Color=n.mix(n.ramp(n.math("ADD", n.math("MULTIPLY", n.noise(1.1, 3), .8), n.math("MULTIPLY", n.pos_z(), -.12)), [(.02, 0.0), (.36, 1.0)]), "#ffb35a", "#2a1206"), Strength=1.0))); o.box(x0 - .08, FY - .05, .92, x1 + .08, FY - .01, 1.0, black); o.box((x0 + x1) / 2 - .03, FY - .06, 1.0, (x0 + x1) / 2 + .03, FY - .02, 2.7, black)
    o.box(-2.5, FY - .03, .1, -1.6, FY - .01, 2.4, plain("tapdoor", "#20140d", .5)); o.box(-8.2, FY - .5, 2.72, 1.4, FY, 3.45, painted_steel("fascia", "#16302a", .4)); place(lettering("STEVEDORE TAP", .60, glow("tapneon", "#7dffc8", 3.5), track=.12), (-2.6, FY - .52, 2.86))
    for x, c in ((-6.6, "#ff3a20"), (.1, "#39a0ff")): t = place(lettering("COLD BEER", .27, glow("beer" + c, c, 7), track=.02), (x, FY - .06, 2.12))
    o.quad([(-40, 2, 0), (40, 2, 0), (40, 60, 0), (-40, 60, 0)], mat("lot", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(.9, 9, .72), [(.42, 0.0), (.55, 1.0)]), "#0b0c0d", "#8d959a"), Roughness=n.ramp(n.noise(.9, 5), [(.4, .06), (.58, .6)]), Normal=n.bump(n.noise(9, 7), .4, .03)))); o.box(-14, FY - 3.2, 0, 1.6, FY, .14, stone("kerb", "#6a6a66"))
    o.box(5, 26, 0, 30, 36, 11, plain("block", "#15191b", .9)); [o.box(x, 25.98, z, x + .9, 25.99, z + 1.4, glow("flat", "#ffcf8a", 1.2)) for x, z in ((7, 5), (11, 2), (11, 8), (17, 5), (20.5, 8))]
    o.rod((3.0, 13.2, 0), (3.0, 13.2, 6.4), .07, black); o.box(1.7, 13.1, 6.3, 3.0, 13.3, 6.42, black); o.box(1.7, 13.0, 6.24, 2.4, 13.4, 6.3, glow("mercury", "#c8ffe6", 90)); spot((2.05, 13.2, 6.2), (1.6, 13.2, 0), 6500, (.62, 1, .80, 1), 150, .7, .1)
    for x, y in ((9, 18), (6.5, 40), (-1.5, 60), (4, 75)): o.rod((x, y, 5.6), (x + .3, y, 5.6), .12, glow("farlamp", "#ffb060", 160))
    o.done(); sets = [cached("idle", lambda: marcus(IDLE)[1]), cached("smoke", lambda: marcus(SMOKE)[1])]; cols = ("#1a1b1e", "#3a2a1c", "#23303a", "#401c1c")
    for k, (x, y, h, sc) in enumerate(((-4.0, 13.7, 35, 1.02), (-3.2, 13.5, -50, .96), (-1.35, 14.2, 100, 1.0), (.75, 13.9, -65, 1.04))):
        cp = []
        for m_ in sets[k in (1, 3)]:
            c = m_.copy(); bpy.context.scene.collection.objects.link(c); cp.append(c)
            if m_.name.startswith("jacket"): c.data = m_.data.copy(); c.data.materials[0] = fabric_(cols[k])
        move(cp, (x, y, .14), h, sc)
    for m_ in sets[0] + sets[1]: m_.hide_render = True
    # ---- what reaches his face: the lamp across the street through the glass, and the dash
    spot((2.6, 7.5, 3.6), tuple(eye), 3200, (.60, 1, .78, 1), 24, .5, .12); area((-.36, .78, .93), (-.36, .30, 1.2), .16, 1.1, kelvin(2100)); area((.02, .5, .75), (-.3, .3, 1.1), .1, .05, kelvin(2100))
    return camera(tuple(cam), (-.02, .66, 1.150), 25, 1.6, 3.2, -1)
def fabric_(c):
    from human import fabric
    return fabric("coat" + c, c)

if __name__ == "__main__":
    pct = int(sys.argv[1]) if len(sys.argv) > 1 else 100; sm = int(sys.argv[2]) if len(sys.argv) > 2 else 320
    if "post" not in sys.argv: build(); render("progress", W, H, sm, pct, depth=False, bounces=10)
    print(finish("progress", os.path.join(STILLS, "progress.jpg"), 568, 208, 1.9, grain=.014))
