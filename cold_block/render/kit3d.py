"""Scene toolkit for the Cold Block stills: materials, geometry, lettering, snow, camera and film finishing.

Needs Blender's Python module (pip install bpy). Only used to regenerate gen/stills/*.jpg; the game build never imports it.
Units are metres, Z is up, streets run along +Y."""
import bpy, bmesh, json, math, os, random, re, sys
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "gen")]
sys.dont_write_bytecode = True
STILLS = os.path.join(HERE, "..", "gen", "stills")
CACHE = os.environ.get("CB_RENDER_CACHE", "/tmp/cold_block_render")
R = random.Random(1)

def srgb(h):
    """'#rrggbb' -> linear rgba"""
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v) + (1,)
def kelvin(t):
    """colour of a lamp by temperature, normalised to luminance 1"""
    pts = [(1900, (1, .35, .04)), (2200, (1, .44, .08)), (2700, (1, .55, .17)), (3200, (1, .64, .28)), (4000, (1, .77, .5)), (5000, (1, .89, .75)), (6500, (.98, 1, 1)), (9000, (.72, .84, 1)), (14000, (.5, .7, 1))]
    t = min(max(t, 1900), 14000)
    for (a, ca), (b, cb) in zip(pts, pts[1:]):
        if a <= t <= b: k = (t - a) / (b - a); c = np.array(ca) * (1 - k) + np.array(cb) * k; break
    return tuple(c / (c @ [.2126, .7152, .0722])) + (1,)

# ------------------------------------------------------------------ scene
def reset(seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True); R.seed(seed); _mats.clear()
def world(top="#0b1424", mid="#22344f", low="#6d6a70", strength=.5, cloud=0):
    """the sky: a vertical gradient, broken up by streaks of cloud when cloud > 0"""
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; n = Nodes(w.node_tree if w.use_nodes else (setattr(w, "use_nodes", True) or w.node_tree))
    n.t.nodes.clear(); g = n("ShaderNodeTexCoord"); s = n("ShaderNodeSeparateXYZ", Vector=g.outputs["Generated"])
    r = n.ramp(s.outputs["Z"], [(0, low), (.10, mid), (.55, top)])
    if cloud: r = n.mix(n.math("MULTIPLY", n.ramp(n.noise(2.2, 7, .6, n.stretch(1, 1, 5, g.outputs["Generated"])), [(.40, 0.0), (.66, 1.0)]), cloud), r, n.mix(.5, low, mid))
    b = n("ShaderNodeBackground", Color=r, Strength=strength)
    n("ShaderNodeOutputWorld", Surface=b.outputs[0]); return w

# ------------------------------------------------------------------ material graph
class Nodes:
    """n('ShaderNodeX', Input=value_or_socket) builds and links a node"""
    def __init__(s, tree): s.t = tree
    def __call__(s, kind, props=None, **inp):
        nd = s.t.nodes.new(kind)
        for k, v in (props or {}).items(): setattr(nd, k, v)
        for k, v in inp.items():
            k = k.replace("_", " "); sock = nd.inputs[int(k[1:])] if re.fullmatch(r"i\d+", k) else nd.inputs[k]
            s.put(sock, v)
        return nd
    def put(s, sock, v):
        if v is None: return
        if hasattr(v, "outputs"): v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, str): sock.default_value = srgb(v)
        elif isinstance(v, (int, float)) and hasattr(sock.default_value, "__len__"): sock.default_value = (v, v, v, 1)[:len(sock.default_value)]
        else: sock.default_value = v
    def math(s, op, a, b=0, clamp=False): return s("ShaderNodeMath", {"operation": op, "use_clamp": clamp}, i0=a, i1=b).outputs[0]
    def ramp(s, fac, stops, mode="LINEAR"):
        nd = s("ShaderNodeValToRGB"); s.put(nd.inputs[0], fac); cr = nd.color_ramp; cr.interpolation = mode
        while len(cr.elements) < len(stops): cr.elements.new(.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p; e.color = srgb(c) if isinstance(c, str) else (c, c, c, 1)
        return nd.outputs[0]
    def mix(s, fac, a, b, mode="MIX"):
        nd = s("ShaderNodeMix", {"data_type": "RGBA", "blend_type": mode}); s.put(nd.inputs[0], fac); s.put(nd.inputs[6], a); s.put(nd.inputs[7], b); return nd.outputs[2]
    def noise(s, scale, detail=6, rough=.55, vec=None, dist=0, dim="3D"): return s("ShaderNodeTexNoise", {"noise_dimensions": dim}, Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]
    def pos(s): return s("ShaderNodeNewGeometry").outputs["Position"]
    def obj(s): return s("ShaderNodeTexCoord").outputs["Object"]
    def pos_z(s): return s("ShaderNodeSeparateXYZ", Vector=s.pos()).outputs["Z"]
    def normal_z(s): return s("ShaderNodeSeparateXYZ", Vector=s("ShaderNodeNewGeometry").outputs["Normal"]).outputs["Z"]
    def bump(s, h, strength=.4, dist=.01, normal=None): return s("ShaderNodeBump", Height=h, Strength=strength, Distance=dist, Normal=normal).outputs[0]
    def stretch(s, x, y, z, vec=None): return s("ShaderNodeVectorMath", {"operation": "MULTIPLY"}, i0=vec or s.pos(), i1=(x, y, z)).outputs[0]
    def bsdf(s, **k): return s("ShaderNodeBsdfPrincipled", **k)
    def out(s, sh): return s("ShaderNodeOutputMaterial", Surface=sh)

_mats = {}
def mat(name, build=None):
    """named material, built once: build(n) returns the shader"""
    if name not in _mats:
        m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); n = Nodes(m.node_tree); n.out(build(n)); _mats[name] = m
    return _mats[name]
def plain(name, col, rough=.6, metal=0, **k): return mat(name, lambda n: n.bsdf(Base_Color=col, Roughness=rough, Metallic=metal, **k))
def glow(name, col, power): return mat(name, lambda n: n("ShaderNodeEmission", Color=col, Strength=power))

def snowed(n, base, rough, amount=.72, normal=None, metal=0, edge=.18, scale=5):
    """puts settled snow on every upward surface of a shader's colour"""
    up = n.math("ADD", n.normal_z(), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(scale), .5), .9))
    f = n.ramp(up, [(amount, 0.0), (min(.999, amount + edge), 1.0)])
    return n.bsdf(Base_Color=n.mix(f, base, "#dfe4ea"), Roughness=n.math("ADD", n.math("MULTIPLY", f, .35), rough if not isinstance(rough, (int, float)) else rough * 1.0, True), Metallic=metal, Normal=normal)
def brick(name, a, b, mortar="#4a4541", soot=.55, scale=1.0, axis="x", patches=True):
    """running-bond brick on a wall facing x or y: colour varies by brick, soot runs down, some courses were repointed"""
    def f(n):
        s = n("ShaderNodeSeparateXYZ", Vector=n.pos()); u = s.outputs["Y" if axis == "x" else "X"]; z = s.outputs["Z"]
        v = n("ShaderNodeCombineXYZ", X=u, Y=z)
        br = n("ShaderNodeTexBrick", {"offset": .5}, Vector=v, Color1=a, Color2=b, Mortar=mortar, Scale=scale, Mortar_Size=.007, Mortar_Smooth=.4, Bias=-.1, Brick_Width=.215, Row_Height=.072)
        big = n.noise(.7, 5); c = n.mix(n.ramp(big, [(.45, 0.0), (.62, .8)]), br.outputs[0], n.mix(.65, br.outputs[0], mortar)) if patches else br.outputs[0]
        streak = n.noise(1.0, 6, .6, n.stretch(3.2, 3.2, .22)); c = n.mix(n.math("MULTIPLY", n.ramp(streak, [(.38, 0.0), (.75, 1.0)]), soot), c, "#0d0b0b")
        salt = n.math("MULTIPLY", n.ramp(z, [(.0, 1.0), (.09, 0.0)]), n.ramp(n.noise(3.5), [(.42, 0.0), (.6, .75)])); c = n.mix(salt, c, "#a7a29c")
        h = n.math("ADD", n.math("MULTIPLY", br.outputs["Fac"], -1), n.math("MULTIPLY", n.noise(60, 4), .35))
        return n.bsdf(Base_Color=c, Roughness=.86, Normal=n.bump(h, .7, .012))
    return mat(name, f)
def stone(name, col, dirt="#1c1a1a", snow=True):
    def f(n):
        c = n.mix(n.ramp(n.noise(1.6, 8, .65), [(.35, 0.0), (.7, .75)]), col, dirt); c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(1, 5, .6, n.stretch(4, 4, .3)), [(.45, 0.0), (.7, 1.0)]), .5), c, dirt); nm = n.bump(n.noise(35, 6), .35, .01)
        return snowed(n, c, .85, .62, nm) if snow else n.bsdf(Base_Color=c, Roughness=.85, Normal=nm)
    return mat(name, f)
def concrete(name, col, dirt="#2a2723", lift=1.2, panel=3.1):
    """poured wall facing y: blotches, the line left by each pour and each shutter, water stains under the coping"""
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n.pos()); line = lambda v, d, w: n.math("LESS_THAN", n.math("FRACT", n.math("DIVIDE", v, d)), w); seam = n.math("MAXIMUM", line(q.outputs["Z"], lift, .014), line(q.outputs["X"], panel, .006))
        c = n.mix(n.ramp(n.noise(.55, 9, .62), [(.36, 0.0), (.68, .55)]), col, dirt); c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(1, 7, .7, n.stretch(1.7, 1.7, .10)), [(.56, 0.0), (.70, 1.0)]), .5), c, dirt); c = n.mix(n.math("MULTIPLY", seam, .6), c, dirt)
        return snowed(n, c, .88, .62, n.bump(n.math("SUBTRACT", n.noise(14, 7), n.math("MULTIPLY", seam, .8)), .3, .012))
    return mat(name, f)
def painted_steel(name, col, rust=.5, snow=True, rough=.5):
    def f(n):
        k = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", n.noise(2.3, 9, .68), .7), n.math("MULTIPLY", n.noise(1.2, 6, .6, n.stretch(6, 6, .4)), .3)), [(.5, 0.0), (.6, 1.0)]), rust)
        c = n.mix(k, n.mix(n.noise(5), col, n.mix(.5, col, "#0c0d10")), n.mix(n.noise(18), "#4a2412", "#1d0f0a")); nm = n.bump(n.math("ADD", n.noise(24, 5), n.math("MULTIPLY", k, .5)), .3, .008)
        return snowed(n, c, rough, .7, nm) if snow else n.bsdf(Base_Color=c, Roughness=n.math("ADD", n.math("MULTIPLY", k, .4), rough), Normal=nm)
    return mat(name, f)
def snow_mat(name="snow", dirt=.35, col="#e3e8ee"):
    def f(n):
        c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(2.2, 8, .7), [(.42, 0.0), (.68, 1.0)]), dirt), col, "#57514c")
        h = n.math("ADD", n.noise(9, 8, .62), n.math("MULTIPLY", n.noise(70, 4), .25))
        return n.bsdf(Base_Color=c, Roughness=.62, Normal=n.bump(h, .55, .05), Subsurface_Weight=.12, Subsurface_Radius=(.03, .04, .06), Specular_IOR_Level=.3)
    return mat(name, f)
def window_glass(name="pane", tint="#0a0d12"):
    """a dark pane seen from outside: old float glass, slightly wavy, dusty"""
    return mat(name, lambda n: n.bsdf(Base_Color=tint, Roughness=n.ramp(n.noise(3, 6), [(.3, .03), (.8, .22)]), Specular_IOR_Level=.8, Normal=n.bump(n.noise(1.7, 2), .06, .05)))
def clear_glass(name="clear"):
    """lets light straight through and only adds reflections, so rooms behind it stay cheap to render"""
    def f(n): return n("ShaderNodeMixShader", Fac=n.math("MULTIPLY", n("ShaderNodeFresnel", IOR=1.45).outputs[0], .8), i1=n("ShaderNodeBsdfTransparent", Color=(.93, .95, .94, 1)).outputs[0], i2=n("ShaderNodeBsdfGlossy", Roughness=.02).outputs[0])
    return mat(name, f)

# ------------------------------------------------------------------ geometry
def link(name, data, m=None, parent=None):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    if m: (data.materials.append(m) if hasattr(data, "materials") else None)
    return o
class Batch:
    """collects boxes, prisms and quads per material and makes one mesh for each, so a street is a few dozen objects"""
    def __init__(s, name="batch"): s.name = name; s.g = {}
    def _add(s, m, v, f):
        V, F = s.g.setdefault(m.name, ([], [])); k = len(V); V.extend(v); F.extend([tuple(i + k for i in q) for q in f])
    def box(s, x0, y0, z0, x1, y1, z1, m, jit=0):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        if jit: v = [tuple(c + R.uniform(-jit, jit) for c in p) for p in v]
        s._add(m, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); return s
    def beam(s, a, b, w, h, m, up=(0, 0, 1)):
        """a rectangular bar from a to b"""
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = Vector(up); r = d.cross(u); r = r.normalized() if r.length > 1e-4 else Vector((1, 0, 0)); u = r.cross(d)
        v = [tuple(p + r * i * w / 2 + u * j * h / 2) for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        s._add(m, v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]); return s
    def ibeam(s, a, b, w, h, m, t=.03, up=(0, 0, 1)):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = Vector(up); r = d.cross(u); r = r.normalized() if r.length > 1e-4 else Vector((1, 0, 0)); u = r.cross(d); o = u * (h / 2 - t / 2)
        s.beam(a + o, b + o, w, t, m, up); s.beam(a - o, b - o, w, t, m, up); return s.beam(a, b, t, h - 2 * t, m, up)
    def rod(s, a, b, r, m, n=10):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); x = d.orthogonal().normalized(); y = d.cross(x)
        v = [tuple(p + (x * math.cos(k * math.tau / n) + y * math.sin(k * math.tau / n)) * r) for p in (a, b) for k in range(n)]
        s._add(m, v, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]); return s
    def quad(s, pts, m): s._add(m, [tuple(p) for p in pts], [tuple(range(len(pts)))]); return s
    def done(s, bevel=0):
        out = []
        for mn, (v, f) in s.g.items():
            me = bpy.data.meshes.new(s.name + "_" + mn); me.from_pydata(v, [], f); me.update(); o = link(me.name, me, _mats[mn]); out.append(o)
            if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 2; b.limit_method = "ANGLE"
        s.g = {}; return out
def grid(name, xs, ys, h, m, attrs=None):
    """height field: h(x, y) -> z (or None for no face); attrs: {name: f(x, y)} stored per vertex"""
    v = [(x, y, h(x, y)) for y in ys for x in xs]; nx = len(xs); f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(ys) - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    for an, fn in (attrs or {}).items():
        a = me.attributes.new(an, "FLOAT", "POINT"); a.data.foreach_set("value", [fn(x, y) for y in ys for x in xs])
    me.shade_smooth(); return link(name, me, m)
def frange(a, b, n, p=1): return [a + (b - a) * (i / n) ** p for i in range(n + 1)]
def fbm(x, y, z=0, o=4): return noise.fractal(Vector((x, y, z)), 1.0, 2.0, o)
def snow_cap(x0, y0, x1, y1, z, thick=.09, m=None, cell=.07, over=.04):
    """a cushion of snow lying on a ledge or roof: rounded edges, uneven depth, sags over the rim"""
    m = m or snow_mat(); nx = max(4, min(90, int((x1 - x0) / cell))); ny = max(4, min(90, int((y1 - y0) / cell))); s = R.uniform(0, 99)
    def h(x, y):
        e = min(x - x0, x1 - x, y - y0, y1 - y) / max(.001, min(.16, (x1 - x0) / 2, (y1 - y0) / 2)); e = min(1, max(0, e))
        return z - over * (1 - e) ** 4 + thick * math.sqrt(1 - (1 - e) ** 2) * (.75 + .6 * fbm(x * 1.6 + s, y * 1.6, 0, 3))
    return grid("snowcap", frange(x0, x1, nx), frange(y0, y1, ny), h, m)
def tube(pts, r, m, name="wire", smooth=True):
    """a wire, hose or handrail through points"""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 3; sp = c.splines.new("NURBS" if smooth else "POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    if smooth: sp.use_endpoint_u = True; sp.order_u = 3
    return link(name, c, m)
def hang(a, b, sag, r, m, n=9):
    a, b = Vector(a), Vector(b); return tube([a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)], r, m)

# ------------------------------------------------------------------ lettering from the game's own font outlines
_font = {}
def _contours(d):
    """font outline -> closed contours of [left handle, point, right handle]"""
    out = []; cur = (0, 0)
    for cmd, arg in re.findall(r"([MLHVQC])([^MLHVQCZ]*)", d):
        v = [float(t) for t in re.findall(r"-?\d*\.?\d+", arg)]; size = dict(M=2, L=2, H=1, V=1, Q=4, C=6)[cmd]
        for i in range(0, len(v), size):
            p = v[i:i + size]
            if cmd == "M" and i == 0: cur = (p[0], p[1]); out.append([[cur, cur, cur]]); continue
            end = (p[0], cur[1]) if cmd == "H" else (cur[0], p[0]) if cmd == "V" else (p[-2], p[-1]); third = lambda a, b, k: (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            if cmd == "C": h1, h2 = (p[0], p[1]), (p[2], p[3])
            elif cmd == "Q": h1, h2 = third(cur, p, 2 / 3), third(end, p, 2 / 3)
            else: h1, h2 = third(cur, end, 1 / 3), third(end, cur, 1 / 3)
            out[-1][-1][2] = h1; out[-1].append([h2, end, end]); cur = end
    for c in out:
        if len(c) > 1 and math.dist(c[0][1], c[-1][1]) < 1: c[0][0] = c[-1][0]; c.pop()
    return out
def lettering(s, size, m, face="label", depth=0, track=0):
    """flat or raised letters standing in the XZ plane, centred, baseline at z=0; size = em height in metres"""
    if face not in _font: _font[face] = json.load(open(os.path.join(HERE, "..", "gen", "fonts", face + ".json"), encoding="utf-8"))
    f = _font[face]; k = size / f["upm"]; c = bpy.data.curves.new("txt_" + s, "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = depth; cx = 0; adv = []
    for i, ch in enumerate(s): adv.append(cx); cx += f["glyphs"][ch][0] + f["kern"].get(s[i:i + 2], 0) + track / k
    half = (cx - track / k) / 2
    for ch, x0 in zip(s, adv):
        for pts in _contours(f["glyphs"][ch][1]):
            sp = c.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1); sp.use_cyclic_u = True
            for bp, three in zip(sp.bezier_points, pts):
                bp.handle_left_type = bp.handle_right_type = "FREE"; bp.handle_left, bp.co, bp.handle_right = [((x + x0 - half) * k, y * k, 0) for x, y in three]
    o = link("txt_" + s, c, m); o.rotation_euler = (math.pi / 2, 0, 0); return o
def place(o, loc, face="-y", tilt=0):
    """stand lettering so it reads from the given side: -y (towards the camera), +x, -x"""
    o.rotation_euler = Euler((math.pi / 2, tilt, {"-y": 0, "+x": math.pi / 2, "-x": -math.pi / 2, "+y": math.pi}[face])); o.location = loc; return o

# ------------------------------------------------------------------ lights and camera
def area(loc, target, size, power, col=(1, 1, 1, 1), size_y=None, spread=None, cam=False):
    d = bpy.data.lights.new("area", "AREA"); d.energy = power; d.color = col[:3]; d.size = size; d.shape = "RECTANGLE" if size_y else "DISK"
    if size_y: d.size_y = size_y
    if spread: d.spread = spread
    o = link("area", d); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = cam; return o
def spot(loc, target, power, col=(1, 1, 1, 1), angle=60, blend=.5, r=.05):
    d = bpy.data.lights.new("spot", "SPOT"); d.energy = power; d.color = col[:3]; d.spot_size = math.radians(angle); d.spot_blend = blend; d.shadow_soft_size = r
    o = link("spot", d); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
def point(loc, power, col=(1, 1, 1, 1), r=.05):
    d = bpy.data.lights.new("point", "POINT"); d.energy = power; d.color = col[:3]; d.shadow_soft_size = r; o = link("point", d); o.location = loc; return o
def camera(loc, target, lens, focus=None, fstop=2.8, roll=0):
    c = bpy.data.cameras.new("cam"); c.lens = lens; c.sensor_width = 36; o = link("cam", c); o.location = loc; q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y"); o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
    if focus: c.dof.use_dof = True; c.dof.focus_distance = focus if isinstance(focus, (int, float)) else (Vector(focus) - Vector(loc)).length; c.dof.aperture_fstop = fstop; c.dof.aperture_blades = 7
    bpy.context.scene.camera = o; return o
def falling_snow(cam, n, near, far, m, size=(.004, .011), wind=(.5, .2), seed=3, view=1.2):
    """flakes scattered through the view volume and streaked along their fall; they only show where a lamp reaches them"""
    rr = random.Random(seed); c = cam.data; ax = math.atan(c.sensor_width / 2 / c.lens); mw = cam.matrix_world if cam.matrix_world.translation.length else Matrix.LocRotScale(cam.location, cam.rotation_euler, None); V = []; F = []
    base = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; fc = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    for _ in range(n):
        d = (near ** 3 + rr.random() * (far ** 3 - near ** 3)) ** (1 / 3); w = d * math.tan(ax) * view; p = mw @ Vector((rr.uniform(-w, w), rr.uniform(-w, w), -d))
        if p.z < .05: continue
        r = rr.uniform(*size) * (.6 + rr.random() ** 3); st = rr.uniform(1.5, 5) * r; dv = Vector((wind[0] * rr.uniform(.4, 1.3), wind[1], -1)).normalized(); k = len(V)
        for b in base: q = Vector(b) * r; V.append(tuple(p + q + dv * (st * (b[2] if b[2] else 0) * -1)))
        F += [tuple(i + k for i in t) for t in fc]
    me = bpy.data.meshes.new("flakes"); me.from_pydata(V, [], F); me.shade_smooth(); return link("flakes", me, m)

# ------------------------------------------------------------------ render and finishing
def _exr(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3]
def render(name, w, h, samples=200, pct=100, depth=True, clamp=8, bounces=6):
    """path-trace the scene to a linear image plus a depth map; both are cached outside the repo"""
    os.makedirs(CACHE, exist_ok=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.sample_clamp_indirect = clamp; c.max_bounces = bounces; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.seed = 7
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, pct; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_depth = "32"; r.use_persistent_data = False; r.use_motion_blur = any(o.animation_data for o in sc.objects)
    sc.view_settings.view_transform = "Raw" if "Raw" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else sc.view_settings.view_transform
    r.filepath = os.path.join(CACHE, name + ".exr"); bpy.ops.render.render(write_still=True); img = _exr(r.filepath); z = None
    if depth:
        m = bpy.data.materials.new("depth"); m.use_nodes = True; m.node_tree.nodes.clear(); n = Nodes(m.node_tree); n.out(n("ShaderNodeEmission", Color=(1, 1, 1, 1), Strength=n("ShaderNodeCameraData").outputs["View Distance"]).outputs[0])
        vl = bpy.context.view_layer; vl.material_override = m; w0 = sc.world; sc.world = None; hid = [o for o in sc.objects if o.name.startswith("flakes")]
        for o in hid: o.hide_render = True
        cam = sc.camera.data; dof = cam.dof.use_dof; cam.dof.use_dof = False; c.samples = 8; c.use_denoising = False; r.filepath = os.path.join(CACHE, name + "_z.exr"); bpy.ops.render.render(write_still=True); z = _exr(r.filepath)[:, :, 0].copy(); z[z <= 0] = 1e4
        vl.material_override = None; sc.world = w0; cam.dof.use_dof = dof
        for o in hid: o.hide_render = False
    np.savez(os.path.join(CACHE, name + ".npz"), img=img, z=z if z is not None else np.zeros(1)); return img, z

def blur(a, s):
    """gaussian blur of an h x w x c image by FFT-free box passes"""
    if s < .3: return a
    out = a.astype(np.float32)
    for _ in range(3):
        k = max(1, int(round(s * .9))); 
        for ax in (0, 1):
            p = np.concatenate([np.repeat(out.take([0], ax), k, ax), out, np.repeat(out.take([-1], ax), k, ax)], ax); cs = np.cumsum(p, ax, dtype=np.float64); z = np.zeros_like(cs.take([0], ax)); cs = np.concatenate([z, cs], ax); n = out.shape[ax]
            out = ((cs.take(range(2 * k + 1, 2 * k + 1 + n), ax) - cs.take(range(0, n), ax)) / (2 * k + 1)).astype(np.float32)
    return out
def film(x):
    """filmic curve (Hable-style shoulder and toe), per channel with a little desaturation in the highlights"""
    f = lambda v: (v * (2.51 * v + .03)) / (v * (2.43 * v + .59) + .14); l = x @ np.array([.2126, .7152, .0722], np.float32); hot = np.clip((l - 1.2) / 6, 0, 1)[..., None] * .55; x = x * (1 - hot) + l[..., None] * hot
    return np.clip(f(np.maximum(x * .8, 0)), 0, 1)
def finish(name, out, w, h, exposure=1.0, haze=None, bloom=.10, vignette=.35, grain=.018, tint=((1, 1, 1), (1, 1, 1)), sat=1.0, lift=.0, quality=88, shade=.35, tag=""):
    """linear render -> graded JPEG: haze by distance, halation, vignette, grain that is stronger in the midtones"""
    from PIL import Image
    d = np.load(os.path.join(CACHE, name + ".npz")); x = d["img"].astype(np.float32) * exposure; z = d["z"]; H, W = x.shape[:2]
    if haze and z.ndim == 2: col, dist, mx = haze; k = (mx * (1 - np.exp(-(z / dist) ** 1.5)))[..., None].astype(np.float32); x = x * (1 - k) + np.array(srgb(col)[:3], np.float32) * k
    hot = np.minimum(np.maximum(x - .8, 0), 12); s = W / 1136
    x = x + bloom * (.55 * blur(hot, 5 * s) + .5 * blur(hot, 18 * s) * np.array([1, .9, .85], np.float32) + .7 * blur(hot, 60 * s) * np.array([1, .8, .7], np.float32))
    yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot((xx / W - .5) * 1.1, yy / H - .5) / .72; x *= (1 - vignette * np.clip(r, 0, 1.3) ** 2.4)[..., None]
    if shade: k = np.clip((yy / H - .55) / .45, 0, 1) * np.clip(1 - xx / W * 1.15, 0, 1) ** .7; x *= (1 - shade * k)[..., None].astype(np.float32)      # keeps the label corner quiet
    y = film(x); y = np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-6) ** (1 / 2.4) - .055)
    l = (y @ np.array([.2126, .7152, .0722], np.float32))[..., None]; y = l + (y - l) * sat; y = y * (np.array(tint[0]) * (1 - l) + np.array(tint[1]) * l) + lift * (1 - l)
    im = Image.fromarray((np.clip(y, 0, 1) * 255 + .5).astype(np.uint8)).resize((w, h), Image.LANCZOS); a = np.asarray(im).astype(np.float32) / 255; rng = np.random.default_rng(4); l = a.mean(2, keepdims=True)
    a = a + rng.normal(0, 1, a.shape[:2] + (1,)) * grain * (.35 + 2.6 * l * (1 - l)); im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); im.save(out, quality=quality, subsampling=0, optimize=True); return os.path.getsize(out)
