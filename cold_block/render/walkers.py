"""Marcus and Walt from above: one dressed body each, bent into every frame of a walk and turned to sixteen headings.
Run: python render/walkers.py marcus|walt [preview]      writes gen/map/<who>_<pose>_<heading>.webp"""
from topdown import *
from human import *
import station as St
from mathutils.kdtree import KDTree
from PIL import ImageFilter
PX = 78                                 # stage units per metre for people: larger than the map, so they read at a glance
SIDE = 1.46                             # metres of ground per picture
STAND = {"upperleg01.L": (0, 5, 0), "upperleg01.R": (0, -4, 0), "foot.L": (0, 0, 8), "foot.R": (0, 0, -8), "upperarm01.L": (24, 38, 0), "lowerarm01.L": (-4, 0, 0), "upperarm01.R": (24, -38, 0), "lowerarm01.R": (-4, 0, 0), "neck01": (6, 0, 0)}

class Doll:
    """a finished person whose every part follows the skeleton, so a new pose needs no new cloth simulation"""
    def __init__(s, person, parts):
        s.p = person; s.parts = []; s.base = s._mats(); hand = person.where("finger", "metacarpal", "wrist"); arm = hand | person.where("lowerarm"); tree = lambda v, keep=None: (lambda k: ([k.insert(q, i) for i, q in enumerate(v[:13380]) if keep is None or keep[i]], k.balance(), k)[2])(KDTree(13380)); now, bare, fore, rest = tree(person.posed()), tree(person.posed(), ~hand), tree(person.posed(), arm), tree(person.rest)
        for o in parts:
            bake(o) if o.modifiers else None; n = len(o.data.vertices); co = np.empty(n * 3); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            cut = o.data.attributes.get("cut"); at = co                   # clothes are tied to the body as it stood with its arms out, so a sleeve never grabs the vest
            if cut: at = np.empty(n * 3, np.float32); cut.data.foreach_get("vector", at); at = at.reshape(-1, 3)
            draped = cut and (o.get("worn") or np.abs(at - co).mean() > .02); at = at if draped else co; own = o.name.startswith("body"); near = [(rest if draped else now if own else fore if o.name.startswith("gloves") else bare).find_n(q, 1 if own else 5) for q in at]; ix = np.array([[i for _, i, _ in nb] for nb in near]); w = np.array([[1 / (d + .006) ** 2 for _, _, d in nb] for nb in near]); s.parts.append((o, co, ix, w / w.sum(1, keepdims=True)))
        s.inv = np.linalg.inv(s.base)
    def _mats(s): return s.p.skinning(1.0).copy()
    def pose(s, pose):
        old = s.p.pose; s.p.pose = dict(pose); M = s.p.skinning(1.0) @ s.inv; s.p.pose = old
        for o, co, ix, w in s.parts:
            B = (M[ix] * w[:, :, None, None]).sum(1); o.data.vertices.foreach_set("co", np.einsum("nij,nj->ni", B, np.concatenate([co, np.ones((len(co), 1))], 1))[:, :3].ravel()); o.data.update()

def walk(t, swing=1.0, stoop=0):
    """t = 0..1 through one whole stride; hips, knees and ankles from a plain gait curve, arms opposite the legs"""
    p = {}; s = math.sin; tau = math.tau
    for sd, ph, sg in (("L", 0, 1), ("R", .5, -1)):
        a = (t + ph) % 1; hip = 17 * math.cos(tau * a) + 3; knee = 6 + 44 * max(0, s(tau * (a - .52))) ** 1.4 * (1 if a > .5 else 0) + 10 * max(0, s(tau * a * 1.0)) * (1 if a < .3 else 0)
        p["upperleg01." + sd] = (-hip, 5.5 * sg, 0); p["lowerleg01." + sd] = (knee, 0, 0); p["foot." + sd] = (12 * math.cos(tau * a) * -.8 + (18 if .42 < a < .62 else 0), 0, 0)
        arm = 24 * swing * math.cos(tau * a); p["upperarm01." + sd] = (arm + 24, sg * 39, 0); p["lowerarm01." + sd] = (-4 - 22 * swing * max(0, -math.cos(tau * a)), sg * 2, 0)
    p["spine03"] = (4 + stoop, 0, 5 * math.cos(tau * t)); p["spine01"] = (3 + stoop, 0, 5 * math.cos(tau * t)); p["neck01"] = (6, 0, -8 * math.cos(tau * t)); return p
def idle(k, stoop=0): return {**STAND, "spine03": (2 + stoop + k * 1.2, 0, 0), "spine01": (2 + stoop, 0, 2 * k), "neck01": (8 + stoop, 0, -4 * k), "upperarm01.L": (2 * k + 24, 38 - 1.2 * k, 0), "upperarm01.R": (-2 * k + 24, -38 + 1.2 * k, 0)}
def work(k): return {**STAND, "spine03": (12, 0, 4 * k), "spine01": (10, 0, 4 * k), "neck01": (14, 0, 0), "upperarm01.L": (-34 - 5 * k, 44, 0), "lowerarm01.L": (-30, 6, -8), "upperarm01.R": (-40 + 6 * k, -44, 0), "lowerarm01.R": (-26, -6, 8), "upperleg01.L": (-12, 0, 0), "lowerleg01.L": (14, 0, 0), "upperleg01.R": (6, 0, 0)}
def shrug(k): return {**idle(0, 3), "upperarm01.L": (12, 32, 0), "lowerarm01.L": (-34, 0, 26 * k), "upperarm01.R": (12, -32, 0), "lowerarm01.R": (-34, 0, -26 * k), "clavicle.L": (0, -9 * k, 0), "clavicle.R": (0, 9 * k, 0), "head": (0, 0, 10)}
POSES = {"marcus": [("w%d" % (i + 1), walk(i / 8)) for i in range(8)] + [("s1", idle(0)), ("s2", idle(1)), ("r1", work(-1)), ("r2", work(1))],
         "walt": [("w%d" % (i + 1), walk(i / 8, .7, 5)) for i in range(8)] + [("s1", idle(0, 5)), ("s2", idle(1, 5)), ("g1", shrug(1))]}
WALT = {"macrodetails/universal-male-old-averagemuscle-averageweight": .4, "macrodetails/universal-male-old-averagemuscle-maxweight": .6, "macrodetails/caucasian-male-old": 1, "macrodetails/height/male-old-averagemuscle-averageweight-minheight": .2}

def walt(pose):
    """Walt, sixty-one: brown car coat, flat cap, grey scarf; the vest is already in his locker"""
    p = Person(WALT, dict(pose)); r = p.rest; v = p.posed(); parts = []; crotch = p.joint["upperleg01.L____head"][2] - .02; neck = p.joint["neck01____head"][2]; wrist = abs(p.joint["wrist.L____head"][0]); ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
    parts.append(dress_up(shell(p, (r[:, 2] < crotch + .11) & (r[:, 2] > .06), "trousers", fabric("grey trousers", "#33343a", .9), lambda c: .010 + .018 * ramp(c[:, 2], .6, .15), v=v), .004, 1, .012))
    hem = crotch - .20; coat = shell(p, (r[:, 2] > crotch - .03) & (r[:, 2] < neck + .05) & (np.abs(r[:, 0]) < wrist + .01), "coat", fabric("carcoat", "#7a5836", .9, 500, .3, .4), lambda c: .040 + .012 * ramp(c[:, 2], 1.3, .9) - .010 * ramp(np.abs(c[:, 0]), .2, .3), v=v); parts.append(dress_up(coat, .012, 1, .014))
    c = v[p.where("neck")][:, :3].mean(0); scarf = []
    for k in range(3): scarf.append(tube([(c[0] + .088 * math.cos(a) * (1 + .05 * k), c[1] + .092 * math.sin(a), c[2] - .012 + .022 * k + .01 * math.sin(a * 2 + k)) for a in [math.tau * i / 20 for i in range(21)]], .024, fabric("scarf", "#7d7a74", .95, 300, .5)))
    for o in scarf: o.data.use_fill_caps = True; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = link("scarfm", me); bpy.data.objects.remove(o); me.shade_smooth(); parts.append(q)
    parts.append(p.mesh("body", "body", skin("walt", "#b98a72", "#8a4f3f"), None, v, 1)); parts.append(dress_up(shell(p, p.where("finger", "metacarpal", "wrist") | (p.where("lowerarm02") & (np.abs(r[:, 0]) > wrist - .05)), "gloves", fabric("wool glove", "#1f1f22", .9, 500, .3), .005, "body", v, 1), .003, 1))
    parts += boots(p, plain("shoe", "#17120f", .45), v); brow = p.joint["eye.L____head"][2] + .045; back = p.joint["head____head"][1]; hd = p.where("head", "temporalis", "oculi", "levator") & (r[:, 2] > brow - .01)
    parts.append(dress_up(shell(p, hd, "cap", fabric("tweed", "#5c564b", .95, 420, .4, .5), lambda c: .016 + .012 * ramp(c[:, 2], brow, brow + .06), "body", v, 1), .008, 1, .003)); m = bpy.data.materials["tweed"]; h = v[hd]; fy, cz = h[:, 1].min(), h[:, 2].min() + .02; cx = h[:, 0].mean()
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=12, radius=1); me = bpy.data.meshes.new("peak"); [setattr(q, "co", Vector((cx + q.co.x * .088, fy + .004 + q.co.y * .062, cz + .012 + q.co.z * .009 + min(0, q.co.y) * .016))) for q in bm.verts]; bm.to_mesh(me); bm.free(); me.shade_smooth(); parts.append(link("peak", me, m)); return p, parts

def striped_cap(who):
    """Marcus's grey knit cap with its darker bands, which from above run round the crown"""
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]); z = n.math("ADD", q.outputs["Z"], n.math("MULTIPLY", q.outputs["Y"], .25)); band = n.math("GREATER_THAN", n.math("SINE", n.math("MULTIPLY", z, 340)), .1); rib = n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", n.math("ARCTAN2", q.outputs["X"], n.math("SUBTRACT", q.outputs["Y"], who.joint["head____head"][1])), 26)))
        return n.bsdf(Base_Color=n.mix(n.math("MULTIPLY", rib, .4), n.mix(band, "#5d6167", "#24272c"), "#14161a"), Roughness=.95, Normal=n.bump(rib, .8, .006))
    return mat("striped cap", f)
def bright_vest(neck, hem):
    """the vest for this distance: cut wider over the shoulders and cleaner than the one in the menu picture, with tape round the chest and over both shoulders"""
    def f(n):
        q = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]); x, y, z = [q.outputs[k] for k in "XYZ"]; ax = n.math("ABSOLUTE", x); inside = lambda v, a, b: n.math("MULTIPLY", n.math("GREATER_THAN", v, a), n.math("LESS_THAN", v, b))
        panel = n.math("MULTIPLY", n.math("LESS_THAN", ax, .232), inside(z, hem + .03, neck + .03)); tape = n.math("MULTIPLY", n.math("MAXIMUM", inside(z, hem + .15, hem + .21), inside(ax, .118, .160)), panel); dust = n.ramp(n.noise(5, 9, .72), [(.44, 0.0), (.78, .55)])
        c = n.mix(panel, n.mix(dust, "#29406a", "#1a2231"), n.mix(tape, n.mix(dust, "#ff5a0c", "#8a3208"), n.mix(dust, "#eef2f2", "#9a988e"))); return n.bsdf(Base_Color=c, Roughness=.8, Emission_Color=n.mix(panel, "#000000", "#ff4a08"), Emission_Strength=n.math("MULTIPLY", n.math("SUBTRACT", panel, tape), .10), Normal=n.bump(n.math("ADD", n.noise(60, 5), n.math("MULTIPLY", panel, 1.5)), .5, .004))
    return mat("bright vest", f)
def lift(g):
    """for the game: a light edge where the figure meets the ground, so it stands off dark boards, and a dark line outside it, so it stands off snow"""
    al = Image.fromarray(g[..., 3]); a = g[..., 3:4].astype(np.float32) / 255; inner = np.asarray(al.filter(ImageFilter.GaussianBlur(2.6)), np.float32)[..., None] / 255; rim = np.clip((1 - inner) * 2.0, 0, 1) * a; c = g[..., :3].astype(np.float32) / 255; c = np.clip(1 - (1 - c) ** 1.22, 0, 1); c = c + (np.array([.98, .93, .84]) - c) * rim * .42
    halo = np.clip(np.asarray(al.filter(ImageFilter.GaussianBlur(3.2)), np.float32)[..., None] / 255 * 1.5, 0, .72) * (1 - a); out = a + halo; c = (c * a + np.array([.02, .025, .04]) * halo) / np.maximum(out, 1e-3); return (np.concatenate([c, out], 2) * 255 + .5).astype(np.uint8)
def scene():
    """a soft overhead lamp with a cooler sky, the same whichever way a person turns"""
    world("#7f93b5", "#5a6a86", "#2b2f38", .55); k = area((.5, 1.0, 4.2), (0, 0, 1.2), 1.6, 105, kelvin(4300)); area((-2.0, -2.2, 2.6), (0, 0, 1.2), 1.4, 16, kelvin(8000)); return k
def sprites(who, pv=False):
    f = os.path.join(CACHE, "doll_%s.blend" % who); reset(3); start = dict(STAND)
    if who == "marcus": p = Person(MARCUS, dict(start)); parts = cached("intro_marcus", lambda: marcus(start, 1, True, True, (("L", 34, 30), ("R", 34, 30)))[1]); p.grip("L", 34, 30); p.grip("R", 34, 30)
    else: p = Person(WALT, dict(start)); parts = cached("intro_walt", lambda: walt(start)[1])
    if who == "marcus": [setattr(sl, "material", striped_cap(p)) for o in parts for sl in o.material_slots if sl.material and sl.material.name.startswith("knit")]; neck, hem = p.joint["neck01____head"][2], p.joint["upperleg01.L____head"][2] - .05; [setattr(sl, "material", bright_vest(neck, hem)) for o in parts for sl in o.material_slots if sl.material and sl.material.name.startswith("workwear")]
    d = Doll(p, parts); d.p.pose = {**start, **{k: v for k, v in p.pose.items() if "finger" in k}}; fingers = {k: v for k, v in p.pose.items() if "finger" in k}; scene(); root = move([o for o, *_ in d.parts], (0, 0, 0)); out = {}
    poses = POSES[who][::4] if pv else POSES[who]; turns = lambda n: range(0, 16, 5) if pv else range(16) if who == "marcus" else range(5, 14) if n[0] == "w" else (7, 8)        # Walt only ever faces west or walks that way
    for name, pose in poses:
        d.pose({**pose, **fingers})
        for h in turns(name):
            root.rotation_euler = (0, 0, math.radians(90 + 22.5 * h)); a = shoot("p", -SIDE / 2, SIDE / 2, -SIDE / 2 + .12, SIDE / 2 + .12, PX * 2, 40, St.LEAN, bounces=3, top=8); out[name, h] = lift(grade(a, 1.15, 1.08, 0, 2, .004))
    return out
if __name__ == "__main__":
    pv = "preview" in sys.argv
    for who in [w for w in sys.argv[1:] if w in POSES]:
        o = sprites(who, pv); tot = 0; names = sorted({n for n, _ in o}); w = next(iter(o.values())).shape[0]; s = Image.new("RGB", (w * 16, w * len(names)), (70, 72, 78))
        for (n, h), g in o.items():
            im = Image.fromarray(g, "RGBA"); s.paste(im, (h * w, names.index(n) * w), im)
            if not pv: tot += save(g, "%s_%s_%d" % (who, n, h), quality=84)
        s.save(os.path.join(CACHE, who + "_sheet.png")); print(who, len(o), "pictures of", w, "px", tot // 1024, "KB")
