"""Ground, canyon walls, river, grass and trees."""
import os, sys
os.environ.setdefault("CB_RENDER_CACHE", "/tmp/aethermon_render")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cold_block", "render")]
from topdown import *
from PIL import ImageDraw
from scipy import ndimage as ndi
import layout as L
Q = 10                                       # raster cells per metre
PAD = 12
GW, GH = (L.W + 2 * PAD) * Q, (L.H + 2 * PAD) * Q
def raster(draw):
    im = Image.new("L", (GW, GH), 0); draw(ImageDraw.Draw(im), lambda p: ((p[0] + PAD) * Q, (p[1] + PAD) * Q)); return np.asarray(im) > 127       # row 0 = south
def rnoise(scale, seed, octaves=4):
    r = np.random.default_rng(seed); out = np.zeros((GH, GW), np.float32); amp = 1
    for o in range(octaves):
        s = max(1, scale * Q / 2 ** o); g = r.normal(0, 1, (int(GH / s) + 4, int(GW / s) + 4)); z = ndi.zoom(g, s, order=1 if s < 3 else 3, prefilter=False)[:GH, :GW]
        out[:z.shape[0], :z.shape[1]] += z * amp; amp *= .5
    return out / out.std()
def smooth(pts, n=14):
    """a curve through points"""
    p = [pts[0], *pts, pts[-1]]; out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n):
            t = i / n; out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return out + [pts[-1]]
def line(d, f, pts, w):
    c = smooth(pts); d.line([f(p) for p in c], fill=255, width=int(w * Q))
    for p in c: x, y = f(p); r = w * Q / 2; d.ellipse((x - r, y - r, x + r, y + r), fill=255)
def signed(m): return (ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)) / Q
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def fields():
    """every map of the ground, once"""
    n1, n2, n3 = rnoise(5, 1), rnoise(1.3, 2), rnoise(14, 3)
    v = signed(raster(lambda d, f: d.polygon([f(p) for p in smooth(L.VALLEY + L.VALLEY[:1])], fill=255))); v = v + n1 * .55 + n2 * .16
    m = signed(raster(lambda d, f: d.polygon([f(p) for p in smooth(L.MESA + L.MESA[:1])], fill=255))) + n1 * .5 + n2 * .16
    r = signed(raster(lambda d, f: line(d, f, L.RIVER, L.RIVER_W))) + n1 * .22 + n2 * .1
    def bricks_(d, f):
        for pts, w in L.BRICK: line(d, f, pts, w)
        x, y = f(L.PLAZA[:2]); k = L.PLAZA[2] * Q; d.ellipse((x - k, y - k, x + k, y + k), fill=255)
    b = signed(raster(bricks_)); t = signed(raster(lambda d, f: [line(d, f, p, w) for p, w in L.DIRT])) + n1 * .28 + n2 * .14
    b = np.minimum(b, -t)                    # the bricks stop where the track begins
    # the walls go up in three ledges
    wall = lambda d: 3.1 * step(0, .7, d) + 2.6 * step(1.5, 2.1, d) + 2.8 * step(3.4, 4.1, d); up = wall(-v) ; ms = 2.3 * step(0, .6, m) + 1.6 * step(1.7, 2.2, m)
    yy, xx = np.arange(GH)[:, None] / Q - PAD, np.arange(GW)[None] / Q - PAD; g_ = step(-.9, .1, r); up = up * (1 - g_) + g_ * 7.0 * (yy > 76.2); up = np.maximum(up, 5.8 * step(5.2, 4.0, np.abs(xx - L.CAVE[0]) + n2 * .2) * step(75.1, 75.4, yy + n2 * .05))       # the gorge: the river has cut the walls right through, up to the fall
    h = np.maximum(up, ms) + n3 * .10 + n2 * .02 + (up + ms > .3) * n2 * .13
    bed = 1.15 * step(-.5, 1.1, r); h = h - bed
    flat = step(0, .4, b); h = h * (1 - flat) + flat * .02 + .07 * (step(-.02, .03, b) - step(.24, .3, b))
    return dict(v=v, m=m, r=r, b=b, t=t, h=h.astype(np.float32), n1=n1, n2=n2, up=up, ms=ms)
F = fields()
def at(k, x, y): return float(F[k][min(GH - 1, max(0, int((y + PAD) * Q))), min(GW - 1, max(0, int((x + PAD) * Q)))])
def ground_mat():
    os.makedirs(CACHE, exist_ok=True); im = np.stack([step(-.02, .04, F["b"]), step(-.35, .5, F["t"]), (step(-.02, .03, F["b"]) * step(.30, .24, F["b"])), np.clip(F["n1"] * .18 + .5, 0, 1)], 2); p = os.path.join(CACHE, "mask.png"); Image.fromarray((im[::-1, :, :3] * 255).astype(np.uint8)).save(p); w = os.path.join(CACHE, "wet.png"); Image.fromarray((step(-1.3, .2, F["r"])[::-1] * 255).astype(np.uint8)).save(w)
    def f(n):
        s = n("ShaderNodeSeparateColor", Color=image_tex(n, p, -PAD, -PAD, L.W + 2 * PAD, L.H + 2 * PAD).outputs[0]); brick_, dirt, curb = s.outputs[0], s.outputs[1], s.outputs[2]; wet = image_tex(n, w, -PAD, -PAD, L.W + 2 * PAD, L.H + 2 * PAD).outputs[0]
        soil = n.mix(n.noise(.45, 5), "#5b6b35", "#43542a"); soil = n.mix(n.ramp(n.noise(1.7, 6), [(.5, 0.0), (.72, .7)]), soil, "#7c7445")
        d = n.mix(n.ramp(n.noise(.9, 9, .72), [(.38, 0.0), (.62, 1.0)]), "#b3905f", "#7d5c3a"); peb = n("ShaderNodeTexVoronoi", Vector=n.pos(), Scale=9); d = n.mix(n.math("MULTIPLY", n.ramp(peb.outputs[0], [(.12, 1.0), (.2, 0.0)]), n.ramp(n.noise(1.2), [(.48, 0.0), (.6, .8)])), d, "#cbbda6")
        br = n("ShaderNodeTexBrick", {"offset": .5}, Vector=n.stretch(1, 1, 0), Color1="#a5583c", Color2="#7d4030", Mortar="#6d5a47", Scale=1, Mortar_Size=.012, Mortar_Smooth=.3, Brick_Width=.34, Row_Height=.17)
        bc = n.mix(n.ramp(n.noise(.8, 6), [(.4, 0.0), (.7, .45)]), br.outputs[0], "#b78d6b"); bc = n.mix(n.ramp(n.noise(2.6, 7), [(.6, 0.0), (.72, .6)]), bc, "#5f6a35")
        st = n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=n.pos(), Scale=2.4); cc = n.mix(n.ramp(st.outputs[0], [(.0, 1.0), (.05, 0.0)]), n.mix(n.noise(6), "#c2bbab", "#918a7c"), "#4f4a40")
        z = n.pos_z(); q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); band = n.noise(1, 6, .6, n.stretch(.18, .18, 2.6)); rock = n.ramp(band, [(.30, "#6e3f28"), (.45, "#a1623c"), (.55, "#c08152"), (.68, "#8b5233")]); rock = n.mix(n.ramp(n.noise(1, 8, .7, n.stretch(1.5, 1.5, .35)), [(.48, 0.0), (.72, .6)]), rock, "#4a2b1e")
        c = n.mix(dirt, soil, d); c = n.mix(brick_, c, bc); c = n.mix(curb, c, cc); c = n.mix(n.math("MULTIPLY", wet, .75), c, "#5e4a33"); slope = n.ramp(n.math("ADD", n.normal_z(), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(3, 6), .5), .3)), [(.70, 1.0), (.86, 0.0)]); c = n.mix(slope, c, rock)
        hh = n.math("ADD", n.math("MULTIPLY", n.math("MULTIPLY", br.outputs["Fac"], brick_), -.9), n.math("MULTIPLY", n.noise(26, 7), .5)); hh = n.math("ADD", hh, n.math("MULTIPLY", n.math("MULTIPLY", slope, n.noise(2.4, 9, .65)), 5))
        return n.bsdf(Base_Color=c, Roughness=.9, Specular_IOR_Level=.25, Normal=n.bump(hh, .8, .03))
    return mat("ground", f)
def ground(x0, x1, y0, y1, k=1):
    i0, i1, j0, j1 = [int(max(0, min(m, (a + PAD) * Q))) for a, m in ((x0, GW - 1), (x1, GW - 1), (y0, GH - 1), (y1, GH - 1))]; h = F["h"][j0:j1:k, i0:i1:k]; ny, nx = h.shape; X, Y = np.meshgrid(np.arange(i0, i1, k) / Q - PAD, np.arange(j0, j1, k) / Q - PAD)
    n2 = F["n2"][j0:j1:k, i0:i1:k]; gy, gx = np.gradient(h, k / Q); s = np.clip(np.hypot(gx, gy) / 3, 0, 1); co = np.stack([X + s * n2 * .10, Y + s * n2 * .10, h], 2).astype(np.float32)
    a = np.arange(nx * ny).reshape(ny, nx); f = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], 2).reshape(-1, 4); me = bpy.data.meshes.new("ground"); me.vertices.add(nx * ny); me.vertices.foreach_set("co", co.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); link("ground", me, ground_mat())
def water():
    def f(n):
        flow = n.noise(1, 5, .6, n.stretch(1.5, .5, 1), 1.0); c = n.mix(n.ramp(flow, [(.35, 0.0), (.7, 1.0)]), "#1b5a68", "#3f98a0"); foam = n.ramp(n.noise(1, 8, .7, n.stretch(2.4, .7, 1), 1.6), [(.60, 0.0), (.68, .75)]); return n.bsdf(Base_Color=n.mix(foam, c, "#e4f1f0"), Roughness=.12, Alpha=.86, Specular_IOR_Level=.6, Normal=n.bump(flow, .5, .08))
    m = mat("water", f); link("water", _plane(72, 92, -PAD, 76.5, -.42), m)
    def g(n): k = n.noise(1, 7, .65, n.stretch(5, .3, .3)); return n.bsdf(Base_Color=n.mix(n.ramp(k, [(.36, 0.0), (.6, 1.0)]), "#6fb3c0", "#f6fbfb"), Roughness=.35, Normal=n.bump(k, .6, .1))
    xs = frange(76.7, 83.1, 46); prof = [(84, 7.75), (77.2, 7.6), (76.2, 7.3), (75.75, 6.2), (75.45, 4.0), (75.25, 1.5), (75.1, -.4)]; v = [(x, y + .35 * fbm(x * 1.7, z, 0, 3), z + .12 * fbm(x * 2, y, 2, 3)) for y, z in prof for x in xs]; k = len(xs); me = bpy.data.meshes.new("fall"); me.from_pydata(v, [], [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(len(prof) - 1) for i in range(k - 1)]); me.shade_smooth(); link("fall", me, mat("fall", g))
    def foam(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); near = n("ShaderNodeMapRange", Value=q.outputs["Y"], i1=71.6, i2=75.2, i3=0, i4=1).outputs[0]; a = n.math("ADD", n.noise(1, 9, .72, n.stretch(1.5, .9, 1), 1.8), n.math("MULTIPLY", n.math("SUBTRACT", near, .55), .75)); return n.bsdf(Base_Color="#f1f8f8", Roughness=.7, Alpha=n.ramp(a, [(.50, 0.0), (.62, .95)]))
    link("foam", _plane(76.4, 83.4, 71.4, 75.9, -.36), mat("foam", foam))
def _plane(x0, x1, y0, y1, z): me = bpy.data.meshes.new("p"); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); return me
_ico = {}
def ball(x, y, z, r, m, sz=1, rough=0, seed=0):
    k = (m.name, rough, seed % 5)
    if k not in _ico:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3 if rough else 2, radius=1)
        if rough:
            for v in bm.verts: v.co *= 1 + rough * fbm(*(v.co * 1.3 + Vector((seed % 5 * 7, 0, 0))), 3)
        me = bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free(); me.shade_smooth() if not rough else None; me.materials.append(m); _ico[k] = me
    o = bpy.data.objects.new("ball", _ico[k]); bpy.context.scene.collection.objects.link(o); o.location = (x, y, z); o.scale = (r, r, r * sz); o.rotation_euler = (0, 0, seed * 1.7); return o

# ------------------------------------------------------------------ leaves: thousands of small quads in one mesh, shared by every copy
def cards(name, c, d, up, ln, wd, m):
    """quads at c along d; everything is an array"""
    d = d / np.linalg.norm(d, axis=1, keepdims=True); s = np.cross(d, up); s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-4); a, b = d * ln[:, None], s * wd[:, None]; v = np.stack([c - b * .35, c + a * .5 - b, c + a, c + a * .5 + b, c + b * .35], 1).reshape(-1, 3).astype(np.float32); n = len(c); me = bpy.data.meshes.new(name)
    me.vertices.add(n * 5); me.vertices.foreach_set("co", v.ravel()); me.loops.add(n * 5); me.loops.foreach_set("vertex_index", np.arange(n * 5, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 5, 5, dtype=np.int32)); me.update(calc_edges=True); q = me.attributes.new("tone", "FLOAT", "FACE"); q.data.foreach_set("value", np.random.default_rng(n).random(n).astype(np.float32)); me.materials.append(m); return me
def leafy(name, stops, trans=.35):
    def f(n):
        a = n("ShaderNodeAttribute", {"attribute_name": "tone"}).outputs["Fac"]; o = n("ShaderNodeObjectInfo").outputs["Random"]; c = n.ramp(n.math("ADD", n.math("MULTIPLY", a, .75), n.math("MULTIPLY", o, .25)), stops); return n("ShaderNodeMixShader", Fac=trans, i1=n.bsdf(Base_Color=c, Roughness=.6, Specular_IOR_Level=.3).outputs[0], i2=n("ShaderNodeBsdfTranslucent", Color=c).outputs[0])
    return mat(name, f)
LEAF = {0: [(0, "#8e3020"), (.5, "#b9502c"), (1, "#d6853f")], 1: [(0, "#b9791d"), (.5, "#dba12c"), (1, "#efc655")], 2: [(0, "#4b6a26"), (.55, "#7c8f34"), (1, "#c09a37")]}
PINE = {0: [(0, "#1c3b2b"), (.6, "#2f5a3b"), (1, "#5a8250")], 1: [(0, "#23402a"), (.6, "#466b38"), (1, "#7b9049")]}
_tree = {}
def bark(): return mat("bark2", lambda n: n.bsdf(Base_Color=n.mix(n.noise(1, 7, .7, n.stretch(9, 9, 1.5)), "#6e5138", "#33241a"), Roughness=.95, Normal=n.bump(n.noise(1, 6, .7, n.stretch(14, 14, 2)), .7, .03)))
def leaves(kind, k):
    if (kind, k) in _tree: return _tree[kind, k]
    r = np.random.default_rng(40 + k + 10 * (kind == "pine")); wood = bpy.data.meshes.new("wood"); b = Batch("w"); C, D, U, LN, WD = [], [], [], [], []
    def sprig(c, d, ln, wd, up): C.append(c); D.append(d); LN.append(ln); WD.append(wd); U.append(up)
    if kind == "maple":
        h = 5.6; tips = []
        for i in range(17):
            a = i * 2.4 + r.uniform(-.3, .3); z = 2.2 + 3.4 * (i / 16) ** .8; R0 = 2.15 * math.sqrt(max(.08, 1 - ((z - 3.0) / 3.1) ** 2)) * r.uniform(.72, 1.05); p = (math.cos(a) * R0, math.sin(a) * R0, z); tips.append(p); b.rod((0, 0, 1.2 + i * .13), p, .045, bark(), 5)
        b.rod((0, 0, -.3), (.08, 0, 2.2), .21, bark(), 9); b.rod((.08, 0, 2.2), (0, 0, 4.8), .11, bark(), 7)
        for p in tips + [(0, 0, 4.9), (.5, .3, 4.0)]:
            n = 2600; d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); rad = r.uniform(.72, 1.05) * (r.random(n) ** .3); c = np.array(p) + d * rad[:, None] * np.array([1.05, 1.05, .62]); sprig(c, d * .7 + r.normal(0, .55, (n, 3)) + [0, 0, -.15], r.uniform(.10, .18, n), r.uniform(.032, .058, n), r.normal(0, 1, (n, 3)) + [0, 0, 1.2])
        m = leafy("maple%d" % k, LEAF[k])
    else:
        h = 8.0 + k; b.rod((0, 0, -.3), (0, 0, h * .96), .19, bark(), 9)
        for t in range(17):
            z = 1.1 + (h - 1.3) * t / 16; rad = 2.25 * (1 - t / 17.5) ** .85 + .12; nb = max(5, int(15 * (1 - t / 22)))
            for j in range(nb):
                a = math.tau * (j + r.uniform(-.3, .3)) / nb + t; ln = rad * r.uniform(.78, 1.1); n = int(170 * ln / 2 + 40); u = r.random(n) ** .75; side = r.normal(0, .15, n) * (1.25 - u) * ln * .6; ca, sa = math.cos(a), math.sin(a); x = u * ln; c = np.stack([ca * x - sa * side, sa * x + ca * side, z - .30 * x - .10 * x * x + r.normal(0, .035, n)], 1); sg = np.sign(side)[:, None]
                sprig(c, np.array([ca, sa, -.35]) + sg * np.array([-sa, ca, 0]) * .8 + r.normal(0, .2, (n, 3)), r.uniform(.14, .26, n), r.uniform(.018, .034, n), np.tile([0, 0, 1.0], (n, 1)) + r.normal(0, .3, (n, 3)))
        m = leafy("pine%d" % k, PINE[k], .15)
    me = cards(kind + str(k), *[np.concatenate(q) for q in (C, D, U, LN, WD)], m); w = b.done()[0]; wm = w.data; bpy.data.objects.remove(w); _tree[kind, k] = (me, wm); return me, wm
def put(me, x, y, z, s=1, a=0): o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); o.location = (x, y, z); o.scale = (s, s, s); o.rotation_euler = (0, 0, a); return o
def tree_(kind, x, y, k, i=0): z = at("h", x, y); s = .88 + .26 * ((i * 37 % 11) / 10); [put(m, x, y, z, s, i * 1.3) for m in leaves(kind, k)]
def grass(x0, x1, y0, y1, dense=1.0, seed=5):
    """tufts of real blades, thinner where people walk; flowers; and the tall grass Aethermon hide in"""
    r = np.random.default_rng(seed); m = blade(); mt = leafy("tall", [(0, "#2f6a35"), (.5, "#4b8f41"), (1, "#8cb857")], .3); T = []
    for v in range(6):
        n = 95; c = np.concatenate([r.uniform(-.24, .24, (n, 2)), np.zeros((n, 1)) - .02], 1); T.append(cards("tuft", c, r.normal(0, .42, (n, 3)) * [1, 1, 0] + [0, 0, 1], r.normal(0, 1, (n, 3)), r.uniform(.06, .15, n), r.uniform(.007, .013, n), m))
    G = []
    for v in range(4): n = 85; c = np.concatenate([r.normal(0, .10, (n, 2)), np.zeros((n, 1))], 1); G.append(cards("tall", c, c * [3.4, 3.4, 0] + r.normal(0, .12, (n, 3)) + [0, 0, 1], r.normal(0, 1, (n, 3)), r.uniform(.45, .95, n), r.uniform(.016, .030, n), mt))
    N = int((x1 - x0) * (y1 - y0) * 11 * dense); gy, gx = np.gradient(F["h"], 1 / Q); steep = np.hypot(gx, gy)
    for x, y in zip(r.uniform(x0, x1, N), r.uniform(y0, y1, N)):
        i, j = min(GW - 1, max(0, int((x + PAD) * Q))), min(GH - 1, max(0, int((y + PAD) * Q)))
        if F["b"][j, i] > -.08 or F["t"][j, i] > r.uniform(-.7, .05) or F["r"][j, i] > -.4 or steep[j, i] > .8 or L_solid(x, y): continue
        put(T[r.integers(6)], x, y, F["h"][j, i], r.uniform(.7, 1.25) * (1 + .12 * F["n1"][j, i]), r.uniform(0, 6))
    for gx_, gy_, a, b in L.TALL_GRASS:
        if gx_ + a < x0 or gx_ - a > x1 or gy_ + b < y0 or gy_ - b > y1: continue
        for _ in range(int(a * b * 34)):
            t = r.uniform(0, math.tau); q = math.sqrt(r.random()) * (1 + .20 * math.sin(3 * t + gx_) + .13 * math.sin(5 * t + gy_)); x, y = gx_ + a * q * math.cos(t), gy_ + b * q * math.sin(t)
            if at("t", x, y) < -.3 and at("v", x, y) > .5 and at("m", x, y) < -.4: put(G[r.integers(4)], x, y, at("h", x, y), r.uniform(.75, 1.2), t * 9)
def blade(): return leafy("blade", [(0, "#46632a"), (.5, "#66823a"), (1, "#98a058")], .3)
def L_solid(x, y):
    for hx, fy, w, d, *_ in L.HOUSES.values():
        if abs(x - hx) < w / 2 and fy < y < fy + d: return True
    return abs(x - L.LAB[0]) < L.LAB[2] / 2 and L.LAB[1] < y < L.LAB[1] + L.LAB[3] or -5.4 < x - L.LAB[0] < 1.4 and L.LAB[1] - 3.7 < y <= L.LAB[1]
def rocks(x0, x1, y0, y1, seed=9):
    """fallen stones at the foot of the walls and along the river"""
    r = random.Random(seed); m = mat("boulder", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(1.5, 8, .65), [(.35, 0.0), (.7, 1.0)]), "#a9714a", "#6a4029"), Roughness=.92, Normal=n.bump(n.noise(5, 8), .6, .05))); g = mat("riverstone", lambda n: n.bsdf(Base_Color=n.mix(n.noise(2, 7), "#a39a8b", "#5c564e"), Roughness=.8, Normal=n.bump(n.noise(6, 7), .4, .03)))
    for _ in range(int((x1 - x0) * (y1 - y0) * 5)):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1); v, k, w = at("v", x, y), at("m", x, y), at("r", x, y)
        if at("b", x, y) > -.5 or at("t", x, y) > -.1: continue
        if (0 < v < 1.1 or -1.1 < k < 0) and r.random() < .55: s = .08 + .5 * r.random() ** 4; ball(x, y, at("h", x, y) + s * .2, s, m, .75, .45, r.randrange(99))
        elif -.7 < w < .35 and r.random() < .6: s = .07 + .3 * r.random() ** 3; ball(x, y, at("h", x, y) + s * .3, s, g, .65, .3, r.randrange(99))
