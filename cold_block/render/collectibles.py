"""COLLECTIBLES: Danny's last roll on a light box at the kitchen table. The camera came back in a police property envelope."""
from props import *
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
W, H = 1136, 416

def frames():
    """the pictures on the roll: crops of the other stills, so nothing on it comes from anywhere else"""
    src = [(Image.open(os.path.join(STILLS, n + ".jpg")).convert("L")) for n in ("continue", "new_game")]; out = []
    for k, (x, y, w) in ((0, (60, 60, 150)), (0, (190, 80, 180)), (0, (300, 210, 110)), (0, (400, 10, 160)), (1, (200, 60, 260)), (0, (10, 170, 200)), (1, (280, 80, 150)), (0, (330, 130, 230)), (0, (180, 225, 180)), (1, (20, 120, 260)), (0, (0, 0, 420)), (0, (420, 180, 148))):
        out.append(ImageOps.autocontrast(src[k].crop((x, y, x + w, y + w * 2 // 3)).resize((360, 240), Image.LANCZOS), 2))
    return out
def strip_image(fr, first):
    """a six-frame black-and-white negative: clear holes, clear-ish base, edge numbers"""
    s = 10; im = Image.new("L", (228 * s, 35 * s), 178); d = ImageDraw.Draw(im); f = ImageFont.load_default(22)
    for i, p in enumerate(fr): im.paste(ImageOps.invert(p).point(lambda v: 14 + int(v * .80)).resize((36 * s, 24 * s)), (int((1 + i * 38) * s), int(5.5 * s))); d.text(((3 + i * 38) * s, 1), "%d" % (first + i), 30, f); d.text(((21 + i * 38) * s, 1), "%dA" % (first + i), 30, f); d.text(((8 + i * 38) * s, 33 * s), "ORLAND SAFETY 400", 60, f)
    for k in range(48):
        for y in (2.0, 30.2): d.rounded_rectangle([int((1.2 + k * 4.75) * s), int(y * s), int((4.0 + k * 4.75) * s), int((y + 2.0) * s)], 5, 255)
    return im
def contact_sheet(fr):
    im = Image.new("RGB", (2540, 2030), (9, 9, 10)); d = ImageDraw.Draw(im); f = ImageFont.load_default(26); k = 0
    for r in range(5):
        for c in range(6):
            if k > 23: break
            p = fr[(k * 5 + r) % len(fr)]; p = ImageOps.mirror(p) if (k * 7) % 5 == 0 else p; x, y = 90 + c * 400 + r * 7, 110 + r * 375; im.paste(p.resize((370, 247)).convert("RGB") if k != 23 else Image.new("RGB", (370, 247), (24, 24, 25)), (x, y)); d.text((x + 20, y + 262), "%d" % (k + 1), (170, 168, 160), f); d.text((x + 200, y - 44), "%dA" % (k + 1), (120, 118, 112), f); k += 1
    rr = random.Random(3); o = Image.new("L", (2540, 2030), 0); q = ImageDraw.Draw(o); cx, cy = 90 + 2 * 400 + 14 + 185, 110 + 2 * 375 + 123                       # frame 15, ringed twice in grease pencil
    for a0, w in ((0, 15), (.5, 11)):
        pts = [(cx + (238 + 14 * math.sin(3 * t + a0) + 10 * a0) * math.cos(t), cy + (178 + 12 * math.sin(2 * t + 1 + a0)) * math.sin(t)) for t in [a0 + math.tau * 1.06 * i / 90 for i in range(91)]]; q.line(pts, 255, w, "curve")
    o = Image.fromarray((np.asarray(o.filter(ImageFilter.GaussianBlur(2))).astype(float) * (np.random.default_rng(1).random((2030, 2540)) * .5 + .5)).astype(np.uint8)); im.paste((196, 24, 16), (0, 0), o); return im
def tex(im, name):
    f = os.path.join(CACHE, name + ".png"); im.save(f); return bpy.data.images.load(f, check_existing=False)
def sheet(name, w, h, m, lift, n=30):
    """a flat piece of paper or film with its own curl: lift(u, v) in metres, u and v in -1..1; carries UVs"""
    o = grid(name, frange(-w / 2, w / 2, n), frange(-h / 2, h / 2, max(4, int(n * h / w))), lambda x, y: lift(2 * x / w, 2 * y / h), m); uv = o.data.uv_layers.new(name="uv"); co = o.data.vertices
    for lp in o.data.loops: c = co[lp.vertex_index].co; uv.data[lp.index].uv = (c.x / w + .5, c.y / h + .5)
    return o
def at(o, x, y, z, rot=0): o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(rot)); return o

def slr(root):
    """a worn 35mm camera, lens towards -Y"""
    made = []; b = Batch("slr"); chrome = mat("satin", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(90, 6, .7), [(.45, 0.0), (.7, 1.0)]), "#a7a9a6", "#6d655a"), Metallic=1, Roughness=n.math("ADD", .24, n.math("MULTIPLY", n.noise(160, 4), .22)))); black = plain("cambl", "#0b0b0c", .38); brass = plain("brass", "#8a6a34", .35, 1)
    hide = mat("leatherette", lambda n: n.bsdf(Base_Color="#0c0c0d", Roughness=.55, Normal=n.bump(n("ShaderNodeTexVoronoi", Vector=n.obj(), Scale=900).outputs[0], .8, .0004)))
    def lathe(y0, y1, r, m, n=72, x=0, z=.043): b.rod((x, y0, z), (x, y1, z), r, m, n)
    b.box(-.069, -.016, 0, .069, .016, .012, chrome); b.box(-.070, -.0165, .012, .070, .0165, .062, hide); b.box(-.069, -.016, .062, .069, .016, .078, chrome)
    v = [(-.030, -.020, .076), (.030, -.020, .076), (.030, .016, .076), (-.030, .016, .076), (-.017, -.018, .096), (.017, -.018, .096), (.014, .014, .094), (-.014, .014, .094)]; b._add(chrome, v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]); b.box(-.024, -.0205, .070, .024, -.0165, .084, black); b.box(-.009, -.006, .094, .009, .010, .0965, black)
    for x, r, h, m in ((-.052, .0125, .087, chrome), (.040, .0105, .086, chrome), (.058, .0085, .084, black), (.0265, .005, .085, chrome)): b.rod((x, 0, .078), (x, 0, h), r, m, 40)
    b.beam((.058, 0, .085), (.040, .016, .0855), .006, .0025, chrome); b.box(-.060, -.0015, .087, -.044, .0015, .0895, black)
    for y0, y1, r, m in ((-.0165, -.021, .0315, chrome), (-.021, -.030, .0305, black), (-.030, -.034, .0322, chrome), (-.034, -.047, .0315, black), (-.047, -.050, .0290, black), (-.050, -.053, .0305, chrome), (-.053, -.060, .0282, black)): lathe(y0, y1, r, m)
    for k in range(60): t = k * math.tau / 60; b.beam((.0316 * math.cos(t), -.036, .043 + .0316 * math.sin(t)), (.0316 * math.cos(t), -.0455, .043 + .0316 * math.sin(t)), .0011, .0016, black, (math.cos(t), 0, math.sin(t)))
    b.rod((0, -.0602, .043), (0, -.0598, .043), .0225, plain("innerbarrel", "#030303", .7), 60)
    made += b.done(.0008); bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.034, location=(0, -.0345, .043)); g = bpy.context.object; g.name = "front"; g.scale = (.62, .80, .62); g.data.materials.append(mat("coated", lambda n: n.bsdf(Base_Color="#05060c", Roughness=.015, Specular_IOR_Level=1, Coat_Weight=1, Coat_Tint="#8a7cff"))); g.data.shade_smooth(); made.append(g)
    t = lettering("ORLAND", .0085, plain("engrave", "#1a1a1a", .6), depth=.0002, track=.0008); t.location = (0, -.0208, .0725); t.data.materials[0] = plain("whitepaint", "#c9c6bc", .5); made.append(t)
    for s in (-1, 1): bpy.ops.mesh.primitive_torus_add(major_radius=.004, minor_radius=.0008, location=(s * .073, 0, .066), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.data.materials.append(chrome); made.append(o)
    for o in made: o.parent = root
    return root
def strap(pts, w, m):
    c = bpy.data.curves.new("strap", "CURVE"); c.dimensions = "3D"; c.extrude = w / 2; c.bevel_depth = .0006; sp = c.splines.new("NURBS"); sp.points.add(len(pts) - 1)
    for p, (x, y, z, t) in zip(sp.points, pts): p.co = (x, y, z, 1); p.tilt = math.radians(t)
    sp.use_endpoint_u = True; sp.order_u = 4; c.resolution_u = 24; return link("strap", c, m)

def build():
    reset(3); os.makedirs(CACHE, exist_ok=True); world("#04060a", "#04060a", "#04060a", .25); b = Batch("table"); fr = frames()
    def table(n):
        v = n.stretch(2.2, 34, 1); g = n.noise(4, 10, .6, v, 1.2); c = n.ramp(g, [(.30, "#1d100a"), (.52, "#3a2114"), (.75, "#5a3620")]); wear = n.ramp(n.noise(5, 8, .7), [(.52, 0.0), (.66, 1.0)]); ring = n("ShaderNodeVectorMath", {"operation": "DISTANCE"}, i0=n.pos(), i1=(-.315, .115, 0)).outputs["Value"]; ring = n.math("LESS_THAN", n.math("ABSOLUTE", n.math("SUBTRACT", ring, .041)), n.math("MULTIPLY", n.noise(40, 4), .0045))
        return n.bsdf(Base_Color=n.mix(n.math("MULTIPLY", ring, .55), c, "#0d0705"), Roughness=n.mix(wear, (.28, .28, .28, 1), (.62, .62, .62, 1)), Normal=n.bump(n.math("ADD", g, n.math("MULTIPLY", n.noise(300, 3), .1)), .25, .0008))
    b.quad([(-2, -1, 0), (2, -1, 0), (2, 2, 0), (-2, 2, 0)], mat("table", table))
    # ---- the light box
    root = bpy.data.objects.new("box", None); bpy.context.scene.collection.objects.link(root); bb = Batch("box"); case = painted_steel("case", "#3b3d3c", .25, False, .45); x0, x1, y0, y1, z = -.045, .31, -.115, .165, .048
    bb.box(x0 - .018, y0 - .018, 0, x1 + .018, y1 + .018, z - .002, case); bb.box(x0 - .018, y0 - .018, z - .002, x0, y1 + .018, z + .003, case); bb.box(x1, y0 - .018, z - .002, x1 + .018, y1 + .018, z + .003, case); bb.box(x0, y0 - .018, z - .002, x1, y0, z + .003, case); bb.box(x0, y1, z - .002, x1, y1 + .018, z + .003, case)
    def opal(n):
        s = n("ShaderNodeSeparateXYZ", Vector=n.pos()); f = n.math("ADD", .72, n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", s.outputs["Y"], 31))), .28)); dust = n.ramp(n.noise(120, 4, .7), [(.62, 1.0), (.72, .82)]); return n("ShaderNodeEmission", Color=n.mix(n.noise(3), "#eaf3f4", "#fbf7ea"), Strength=n.math("MULTIPLY", n.math("MULTIPLY", f, dust), .62))
    bb.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat("opal", opal)); [setattr(o, "parent", root) for o in bb.done(.0012)]; root.rotation_euler = (0, 0, math.radians(-7)); root.location = (.02, .02, 0)
    # ---- negatives, loupe, contact sheet
    def film(k): im = tex(strip_image([fr[(k * 5 + i * (1 + k % 3)) % len(fr)] for i in range(6)], 1 + 6 * k), "neg%d" % k); return mat("neg%d" % k, lambda n: n("ShaderNodeAddShader", i0=n("ShaderNodeBsdfTransparent", Color=n("ShaderNodeTexImage", {"image": im}, Vector=n("ShaderNodeUVMap").outputs[0]).outputs[0]).outputs[0], i1=n("ShaderNodeBsdfGlossy", Color=(.035, .035, .04, 1), Roughness=.16).outputs[0]))
    for k, (x, y, r, c) in enumerate(((.085, -.078, -5, .002), (.150, -.034, 4, .004), (.055, .015, -11, .002), (.03, .105, 8, .005))): at(sheet("neg", .228, .035, film(k), lambda u, v, c=c, k=k: .0004 + c * (.6 * v * v + .8 * max(0, abs(u) - .7) ** 2 * 6), 60), x, y, z + .001 + k * .0003, r)
    lp = Batch("loupe"); lx, ly = .022, -.018; lp.rod((lx, ly, z + .024), (lx, ly, z + .052), .0225, plain("loupe", "#0d0d0e", .35), 64); lp.rod((lx, ly, z + .052), (lx, ly, z + .056), .0205, plain("loupering", "#7d7f80", .25, 1), 64); lp.rod((lx, ly, z + .0561), (lx, ly, z + .0565), .017, plain("loupeglass", "#0a1016", .02), 48)
    for t in range(40): a = t * math.tau / 40; lp.beam((lx + .0226 * math.cos(a), ly + .0226 * math.sin(a), z + .030), (lx + .0226 * math.cos(a), ly + .0226 * math.sin(a), z + .046), .0012, .0014, plain("loupe", "#0d0d0e", .35), (math.cos(a), math.sin(a), 0))
    lp.done(.0006); bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.0215, depth=.024, location=(lx, ly, z + .0125), end_fill_type="NOTHING"); o = bpy.context.object; o.data.materials.append(mat("skirt", lambda n: n("ShaderNodeMixShader", Fac=.22, i1=n("ShaderNodeBsdfTransparent", Color=(.85, .88, .88, 1)).outputs[0], i2=n("ShaderNodeBsdfGlossy", Roughness=.05).outputs[0]))); o.data.shade_smooth()
    cs = tex(contact_sheet(fr), "contact"); at(sheet("contact", .254, .203, mat("contact", lambda n: n.bsdf(Base_Color=n("ShaderNodeTexImage", {"image": cs}, Vector=n("ShaderNodeUVMap").outputs[0]).outputs[0], Roughness=.22, Coat_Weight=.3)), lambda u, v: .0015 + .020 * max(0, u * .7 + v * .7 - .55) ** 2 + .012 * max(0, -u - .5) ** 2, 40), -.146, .064, .0062, 9)
    # ---- the envelope it all came back in
    man = mat("manila", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(18, 8, .7), [(.4, 0.0), (.7, 1.0)]), "#a5834f", "#7d5f35"), Roughness=.8, Normal=n.bump(n.noise(60, 6), .35, .001))); at(sheet("env", .30, .22, man, lambda u, v: .003 + .006 * (1 - u * u) * (1 - v * v) * (1 + .6 * fbm(u * 2, v * 2, 3)), 50), -.275, .285, 0, -9)
    lab = Batch("label"); ink = plain("ink", "#141210", .7); lab.box(-.052, -.030, 0, .052, .030, .0004, plain("label", "#cfc8b4", .75)); [lab.box(-.046, yy, .0004, .046, yy + .0006, .0006, ink) for yy in (.010, -.006, -.020)]; R_ = bpy.data.objects.new("lab", None); bpy.context.scene.collection.objects.link(R_); parts = lab.done()
    for tx, sz, yy in (("PROPERTY", .020, .0135), ("VALE, D.", .017, -.0035), ("1 CAMERA  1 ROLL FILM", .0105, -.0175)): t = lettering(tx, sz, ink, track=.0006); t.rotation_euler = (0, 0, 0); t.location = (0, yy, .0007); parts.append(t)
    for t in parts: t.parent = R_
    R_.location = (-.262, .262, .0118); R_.rotation_euler = (math.radians(1), 0, math.radians(-13))
    cam = bpy.data.objects.new("slr", None); bpy.context.scene.collection.objects.link(cam); slr(cam); cam.location = (.172, .078, z + .003); cam.rotation_euler = (0, 0, math.radians(-13))
    le = mat("strap", lambda n: n.bsdf(Base_Color=n.mix(n.noise(50, 6), "#2a170d", "#4a2c18"), Roughness=.5, Normal=n.bump(n.noise(200, 4), .3, .0006)))
    strap([(.101, .094, .117, 80), (.078, .108, .120, 72), (.050, .125, .090, 40), (.020, .140, .056, 80), (-.030, .150, .053, 88), (-.070, .165, .030, 60), (-.100, .185, .018, 88), (-.12, .23, .014, 90), (-.05, .27, .010, 92), (.10, .28, .010, 88)], .011, le)
    # a grease pencil, a cold coffee, the film can
    pc = Batch("odds"); red = plain("pencil", "#8d1510", .35); pc.rod((-.215, -.108, .0065), (-.092, -.140, .0065), .0048, red, 8); pc.rod((-.092, -.140, .0065), (-.079, -.1434, .0065), .0026, plain("wax", "#b3180e", .5), 10); pc.rod((.262, -.052, z), (.262, -.052, z + .047), .0155, plain("can", "#b9bbb8", .3, 1), 40); pc.rod((.262, -.052, z + .047), (.262, -.052, z + .052), .0165, plain("canlid", "#1c1c1d", .45), 40); pc.done(.0006); b.done()
    area((-.75, .55, .6), (-.2, .05, 0), .10, 8.5, kelvin(2700)); area((.75, -.25, .42), (.17, .06, .1), .16, 2.2, kelvin(7500))               # hall light through the door, street light through the blind
    return camera((-.030, -.50, .345), (.008, .040, .066), 37, (.165, .02, .10), 6.3, 1.5)

if __name__ == "__main__":
    pct = int(sys.argv[1]) if len(sys.argv) > 1 else 100; sm = int(sys.argv[2]) if len(sys.argv) > 2 else 260
    if "post" not in sys.argv: build(); render("collectibles", W, H, sm, pct, depth=False)
    print(finish("collectibles", os.path.join(STILLS, "collectibles.jpg"), 568, 208, 1.2, bloom=.06, grain=.013, shade=.6))
