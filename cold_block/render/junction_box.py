"""The communication box on car 127 with its cover off: the backdrop of the wiring puzzle. Run: python render/junction_box.py [preview]"""
from topdown import *
import station as St
K = .80 / 960; px = lambda x: (x - 480) * K; py = lambda y: (270 - y) * K          # screen pixels -> metres, looking straight at the box
def build():
    reset(11); world("#5a6f96", "#5a6f96", "#39445a", .10); b = Batch("box"); r = random.Random(4)
    def paintwork(n):
        P = n.pos(); chip = n.ramp(n.noise(26, 9, .74, P), [(.60, 0.0), (.615, 1.0)]); c = n.mix(n.noise(9, 7, .6, P), "#6a3a22", "#482614"); c = n.mix(chip, c, n.mix(n.noise(60, 4, .6, P), "#33241c", "#7b6a58")); run = n.ramp(n.noise(1, 6, .6, n.stretch(26, 2.2, 1)), [(.50, 0.0), (.75, .7)]); c = n.mix(run, c, "#160f0b")
        return n.bsdf(Base_Color=c, Roughness=n.mix(run, .42, .22), Normal=n.bump(n.math("ADD", n.noise(120, 5, .6, P), n.math("MULTIPLY", chip, -2.0)), .35, .002))
    def enamel(n):
        P = n.pos(); stain = n.ramp(n.noise(12, 9, .72, P), [(.46, 0.0), (.70, 1.0)]); c = n.mix(n.noise(5, 6, .6, P), "#8d967f", "#737c69"); c = n.mix(n.math("MULTIPLY", stain, .8), c, "#4a3a26"); run = n.ramp(n.noise(1, 7, .65, n.stretch(42, 2.6, 1)), [(.52, 0.0), (.72, .75)]); c = n.mix(run, c, "#5b371c")
        return n.bsdf(Base_Color=c, Roughness=n.ramp(n.noise(18, 6, .6, P), [(.35, .22), (.65, .55)]), Normal=n.bump(n.noise(70, 6, .6, P), .25, .002))
    side, back = mat("side", paintwork), mat("enamel", enamel); steel = painted_steel("rim", "#6d706c", .7, False, .38); bake_ = mat("bakelite", lambda n: n.bsdf(Base_Color=n.mix(n.noise(30, 6, .6, n.pos()), "#1b120e", "#33221a"), Roughness=.32, Normal=n.bump(n.noise(140, 4, .6, n.pos()), .2, .001))); brass = mat("brass", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(60, 6, .7, n.pos()), [(.36, 0.0), (.62, .95)]), "#8f7440", "#2e2618"), Metallic=1, Roughness=.34)); rub = plain("rub", "#101011", .45)
    x0, x1, y0, y1 = px(176), px(784), py(452), py(62); D = -.075
    for a in ((-1, -1, x0, 1), (x1, -1, 1, 1), (x0, -1, x1, y0), (x0, y1, x1, 1)): b.box(a[0], a[1], -.09, a[2], a[3], 0, side)
    b.box(x0, y0, D - .01, x1, y1, D, back); t = .013
    for a in ((x0, y0, x0 + t, y1), (x1 - t, y0, x1, y1), (x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1)): b.box(a[0], a[1], D, a[2], a[3], .012, steel)
    for x, y in ((x0 - .012, y0 - .010), (x1 + .012, y0 - .010), (x0 - .012, y1 + .010), (x1 + .012, y1 + .010), ((x0 + x1) / 2, y1 + .010)): b.rod((x, y, 0), (x, y, .006), .008, steel, 18)
    for i in range(9):                                                       # rivets in the car's side
        for y in (py(26), py(506)): b.rod((px(20 + i * 115), y, 0), (px(20 + i * 115), y, .004), .0075, side, 16)
    for cx, seam in ((St.BOX_L, -1), (St.BOX_R, 1)):                         # two terminal boards with worn screws
        x = px(cx); w = .030; b.box(x - w, py(St.BOX_ROWS[-1] + 36), D, x + w, py(St.BOX_ROWS[0] - 36), D + .020, bake_)
        for y_ in St.BOX_ROWS:
            y = py(y_); b.box(x - w + .004, y - .021, D + .020, x + w - .004, y + .021, D + .0235, brass); b.rod((x, y, D + .0235), (x, y, D + .028), .0145, brass, 26); b.rod((x, y, D + .028), (x, y, D + .034), .0095, brass, 6); a = r.uniform(0, 3.1); b.beam((x - .006 * math.cos(a), y - .006 * math.sin(a), D + .0344), (x + .006 * math.cos(a), y + .006 * math.sin(a), D + .0344), .0016, .0012, rub)
            y -= .0; [b.box(x + s * (w - .004) - .002, y + .026, D + .02, x + s * (w - .004) + .002, y + .036, D + .032, bake_) for s in (-1, 1)]
        for y in (py(St.BOX_ROWS[0] - 30), py(St.BOX_ROWS[-1] + 30)): b.rod((x, y, D + .020), (x, y, D + .023), .005, steel, 14)
    # the loom: old cloth-covered cable in from the floor on the left, out through the roof on the right
    gx = px(212); b.rod((gx, y0 + .002, D + .03), (gx, y0 + .022, D + .03), .020, brass, 6); b.rod((px(748), y1 - .022, D + .03), (px(748), y1 - .002, D + .03), .020, brass, 6)
    for i, y_ in enumerate(St.BOX_ROWS):
        y = py(y_); tube([(gx + (i - 1.5) * .006, y0 + .015, D + .03), (gx + (i - 1.5) * .006, y0 + .06, D + .034), (px(214) + i * .005, (y + y0) / 2, D + .030 + i * .002), (px(228), y - .012, D + .030), (px(St.BOX_L) - .038, y, D + .030), (px(St.BOX_L) - .010, y, D + .030)], .0052, plain("loom%d" % i, "#1d1b19", .8))
        tube([(px(St.BOX_R) + .010, y, D + .030), (px(St.BOX_R) + .036, y, D + .030), (px(732), y + .012, D + .030), (px(746) - i * .004, (y + y1) / 2, D + .032), (px(748) + (i - 1.5) * .006, y1 - .05, D + .034), (px(748) + (i - 1.5) * .006, y1 - .015, D + .03)], .0052, plain("loom%d" % i, "#1d1b19", .8))
    for y in (py(420), py(330)): b.box(gx - .018, y - .003, D + .03, gx + .018, y + .003, D + .042, rub)
    # maker's plate, a pencilled date, the wing nuts the cover should be hanging from
    b.box(px(408), py(116), D, px(552), py(92), D + .002, plain("plate", "#a89c78", .4, .6)); o = lettering("COMM LINE  127", .0145, plain("platetext", "#1c1712", .7), "label", 0, .0004); o.rotation_euler = (0, 0, 0); o.location = (px(480), py(110), D + .0024)
    for x in (px(300), px(660)): b.rod((x, y0 + .006, .012), (x, y0 + .006, .020), .004, brass, 10); b.beam((x - .010, y0 + .006, .018), (x + .010, y0 + .006, .018), .006, .004, brass)
    sn = snow_mat("bank", .5, "#c3cad3")                                       # snow has blown in through the open cover and half melted along the bottom
    lie = lambda x: max(0, .62 * math.exp(-((x - px(300)) / .075) ** 2) + .9 * math.exp(-((x - px(730)) / .060) ** 2) + .35 * math.exp(-((x - px(520)) / .03) ** 2) + .25 * fbm(x * 30, 2, 2) - .06)
    grid("drift", frange(x0 + t, x1 - t, 220), frange(y0 + t - .002, py(385), 40), lambda x, y: D - .006 + .034 * max(0, lie(x) - max(0, (y - y0 - t) / .036) ** 1.3 + .30 * fbm(x * 40, y * 40, 1)) ** .7, sn)
    drop = mat("drop", lambda n: n("ShaderNodeMixShader", Fac=n.math("ADD", .10, n("ShaderNodeFresnel", IOR=1.5).outputs[0]), i1=n("ShaderNodeBsdfTransparent", Color=(.78, .80, .80, 1)).outputs[0], i2=n("ShaderNodeBsdfGlossy", Roughness=.05).outputs[0]))
    for _ in range(130):
        x, y = r.uniform(x0 + .02, x1 - .02), r.uniform(y0 + .02, y1 - .02); q = r.uniform(.0008, .0028) * (1 if r.random() < .85 else 1.7)
        if abs(x - px(St.BOX_L)) < .035 or abs(x - px(St.BOX_R)) < .035: continue
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=q); me = bpy.data.meshes.new("drop"); bm.to_mesh(me); bm.free(); me.shade_smooth(); d = link("drop", me, drop); d.location = (x, y, D + q * .25); d.scale = (1, r.uniform(1, 1.6), .55)
    b.done(.0012)
    spot((-.16, .22, .62), (.0, .015, D), 15, kelvin(4600), 50, .55, .018); area((.5, -.4, .7), (0, 0, 0), .35, .8, kelvin(9000)); area((-.7, .1, .5), (0, 0, 0), .3, .7, kelvin(2600))          # his torch, the platform lamp behind him, the cold
if __name__ == "__main__":
    pv = "preview" in sys.argv; build(); a = shoot("box", -.40, .40, -.225, .225, 960 / .80 * (1 if pv else 1.75), 48 if pv else 160, 0, clear=False, bounces=6, top=2)
    g = grade(a, 1.0, .95, .10, 1.75, .012); Image.fromarray(g[..., :3]).save(os.path.join(CACHE, "box.png")); print(g.shape, save(g, "box", quality=84, alpha=False) // 1024, "KB")
