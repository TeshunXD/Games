"""People. Anatomy, body shapes and rig come from MakeHuman's core assets (CC0 1.0); clothes, hair and materials are made here.

MAKEHUMAN must point at a checkout of github.com/makehumancommunity/makehuman. A Person is shaped by targets, posed with
plain forward kinematics, then dressed: garments start as a shell round the body and are simulated while the body moves
from the rest pose into the final one, so the folds are where the pose puts them."""
from kit3d import *
DATA = os.path.join(os.environ.get("MAKEHUMAN", "makehuman"), "makehuman", "data")
_base = {}
def base():
    if not _base:
        v = []; g = {}; cur = None
        for ln in open(os.path.join(DATA, "3dobjs", "base.obj")):
            p = ln.split()
            if not p: continue
            if p[0] == "v": v.append([float(x) for x in p[1:4]])
            elif p[0] == "g": cur = g.setdefault(p[1], [])
            elif p[0] == "f": cur.append(tuple(int(x.split("/")[0]) - 1 for x in p[1:]))
        rig = json.load(open(os.path.join(DATA, "rigs", "default.mhskel"))); wt = json.load(open(os.path.join(DATA, "rigs", "default_weights.mhw")))["weights"]
        _base.update(v=np.array(v), g=g, rig=rig, w={b: (np.array([i for i, _ in l], int), np.array([x for _, x in l])) for b, l in wt.items() if l})
    return _base
def target(name):
    ix = []; d = []
    for ln in open(os.path.join(DATA, "targets", name + ".target")):
        p = ln.split()
        if len(p) == 4 and p[0] != "#": ix.append(int(p[0])); d.append([float(x) for x in p[1:]])
    return np.array(ix, int), np.array(d).reshape(-1, 3)          # some shapes change nothing
to_world = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * .1          # decimetres, Y up -> metres, Z up, facing -Y

class Person:
    def __init__(s, shape, pose=None, seed=0):
        """shape: {target path: weight}; pose: {bone: (x, y, z) degrees about world axes at the bone's head, applied parent first}"""
        b = base(); v = b["v"].copy()
        for t, w in shape.items(): i, d = target(t); v[i] += d * w
        s.rest = to_world(v); s.pose = pose or {}; s.seed = seed; body = sorted({i for f in b["g"]["body"] for i in f}); s.floor = s.rest[body, 2].min(); s.rest[:, 2] -= s.floor
        J = b["rig"]["joints"]; s.joint = {k: s.rest[ix].mean(0) for k, ix in J.items()}; s.bones = b["rig"]["bones"]; s.order = []
        def visit(n):
            if n in s.order: return
            p = s.bones[n]["parent"]
            if p: visit(p)
            s.order.append(n)
        for n in s.bones: visit(n)
        s.dom = np.full(len(s.rest), -1); best = np.zeros(len(s.rest)); s.names = list(b["w"])
        for k, n in enumerate(s.names): ix, w = b["w"][n]; m = w > best[ix]; s.dom[ix[m]] = k; best[ix[m]] = w[m]
    def grip(s, side, deg, thumb=None):
        """curl the fingers of one hand: the bend axis comes from the hand itself"""
        J = lambda n, e="head": Vector(s.joint[s.bones[n]["head" if e == "head" else "tail"]]); a, b, w = J("finger2-1." + side), J("finger5-1." + side), J("wrist." + side); palm = (a - w).cross(b - w).normalized()
        for f in "2345":
            for k, q in zip("123", (.85, 1.05, .7)): n = "finger%s-%s.%s" % (f, k, side); s.pose[n] = ((J(n, "tail") - J(n)).cross(palm) * (1 if side == "R" else -1), deg * q)
        for k, q in zip("123", (.35, .6, .7)): n = "finger1-%s.%s" % (k, side); s.pose[n] = ((J(n, "tail") - J(n)).cross(palm) * (1 if side == "R" else -1), (thumb if thumb is not None else deg * .6) * q)
        return s
    def frames(s, t=1.0):
        """bone matrices for the pose; t in 0..1 goes from standing to the final pose"""
        M = {}
        for n in s.order:
            p = s.bones[n]["parent"]; P0 = M[p] if p else Matrix(); r = s.pose.get(n)
            if r: h = Vector(s.joint[s.bones[n]["head"]]); P0 = P0 @ Matrix.Translation(h) @ (Matrix.Rotation(math.radians(r[1] * t), 4, r[0]) if len(r) == 2 else Euler([math.radians(a * t) for a in r], "XYZ").to_matrix().to_4x4()) @ Matrix.Translation(-h)
            M[n] = P0
        return M
    def skinning(s, t=1.0):
        """one blended matrix per vertex of the base mesh"""
        s.M = s.frames(t); B = np.zeros((len(s.rest), 4, 4)); tot = np.zeros(len(s.rest))
        for n, (ix, w) in base()["w"].items(): B[ix] += np.array(s.M[n])[None] * w[:, None, None]; tot[ix] += w
        k = tot > 1e-6; B[k] /= tot[k, None, None]; B[~k] = np.eye(4); return B
    def posed(s, t=1.0, v=None):
        """rest vertices moved into the pose; a bent elbow gets its bony point back, which plain skinning rounds off"""
        v = s.rest if v is None else v; hv = np.concatenate([v, np.ones((len(v), 1))], 1); out = np.einsum("nij,nj->ni", s.skinning(t), hv)[:, :3]
        for sd in "LR":
            at = lambda n: np.array(s.M[n] @ Vector(s.joint[s.bones[n]["head"]])); e = at("lowerarm01." + sd); a = e - at("upperarm01." + sd); b = e - at("wrist." + sd); a /= np.linalg.norm(a); b /= np.linalg.norm(b); bend = math.acos(max(-1, min(1, -(a @ b))))
            if bend > .7: o = (a + b) / np.linalg.norm(a + b); d = np.linalg.norm(out - (e + o * .038), axis=1); out += o * (.013 * min(1, (bend - .5))) * np.exp(-(d / .026) ** 2)[:, None]
        return out
    def follow(s, pts, t):
        """carry loose points along with the nearest part of the body"""
        from mathutils.kdtree import KDTree
        if not hasattr(s, "kd"): s.kd = KDTree(13380); [s.kd.insert(q, i) for i, q in enumerate(s.rest[:13380])]; s.kd.balance()
        B = s.skinning(t); near = [s.kd.find_n(q, 6) for q in pts]; return np.array([(sum((B[i] / (d + .004) for _, i, d in nb), np.zeros((4, 4))) / sum(1 / (d + .004) for _, i, d in nb) @ np.array([*q, 1]))[:3] for q, nb in zip(pts, near)])
    def reach(s, side, grip, fingers, palm, elbow, share=.3):
        """put a hand round something. grip = centre of the fist, fingers = the way the knuckles point, palm = the way the palm faces, elbow = the way the elbow drops (all in the body's own space)"""
        J = lambda n, e="head": Vector(s.joint[s.bones[n][e]]); at = lambda n: n + "." + side; f, q = Vector(fingers).normalized(), Vector(palm).normalized(); q = (q - f * q.dot(f)).normalized()
        w0 = J(at("wrist")); k = J(at("finger3-1")); f0 = (k - w0).normalized(); q0 = f0.cross(J(at("finger5-1")) - J(at("finger2-1"))) * (-1 if side == "L" else 1); q0 = (q0 - f0 * q0.dot(f0)).normalized(); wrist = Vector(grip) - f * ((k - w0).length + .004) - q * .034
        rot = lambda M: M.to_3x3().to_quaternion(); child = lambda n: rot(s.frames()[s.bones[n]["parent"]]).inverted()
        def aim(n, a, b, d, k=1):
            r = (b - a).rotation_difference(child(n) @ Vector(d)); ax, an = r.to_axis_angle(); s.pose[n] = (ax, math.degrees(an) * k)
        A, E = J(at("upperarm01")), J(at("lowerarm01")); la, lb = (E - A).length, (w0 - E).length
        for step in range(3):                                                     # the shoulder moves as the arm goes up, so settle in a few rounds
            M = s.frames(); sh = M[at("upperarm01")] @ A; to = wrist - sh; d = min(to.length, (la + lb) * .995); u = to.normalized(); c = (la * la + d * d - lb * lb) / (2 * la * d); pole = Vector(elbow); pole = (pole - u * pole.dot(u)).normalized(); el = sh + u * la * c + pole * la * math.sqrt(max(0, 1 - c * c))
            if not step: s.pose.pop(at("upperarm01"), None); aim(at("shoulder01"), A, E, el - sh, share); continue
            aim(at("upperarm01"), A, E, el - sh); aim(at("lowerarm01"), E, w0, sh + u * d - el)
        m = lambda a, b: Matrix((a, b, a.cross(b))).transposed(); goal = m(f, q) @ m(f0, q0).transposed(); r = child(at("wrist")) @ goal.to_quaternion(); ax0 = (w0 - E).normalized(); tw = 2 * math.atan2(Vector((r.x, r.y, r.z)).dot(ax0), r.w); tw = (tw + math.pi) % math.tau - math.pi
        s.pose[at("lowerarm02")] = (ax0, math.degrees(tw) * .55); ax, an = (child(at("wrist")) @ goal.to_quaternion()).to_axis_angle(); an = (an + math.pi) % math.tau - math.pi; s.pose[at("wrist")] = (ax, math.degrees(an))
        print("reach", side, "reach %.2f of %.2f" % (to.length, la + lb), "twist %.0f" % math.degrees(tw), "wrist %.0f" % math.degrees(an)); return s
    @staticmethod
    def _cut(me, co):
        """remember where each point sat on the standing body, so shaders can find a brow, a pocket or a seam in any pose"""
        old = me.attributes.get("cut"); me.attributes.remove(old) if old else None; a = me.attributes.new("cut", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(co, np.float32).ravel())
    def where(s, *words):
        """vertices ruled by bones whose names start with one of the words"""
        ok = np.array([any(n.startswith(w) for w in words) for n in s.names] + [False]); return ok[s.dom]
    def mesh(s, group, name, m, keep=None, v=None, sub=1):
        """one group of the base mesh as an object; keep = per-vertex mask"""
        v = s.posed() if v is None else v; F = [f for f in base()["g"][group] if keep is None or all(keep[i] for i in f)]; used = sorted({i for f in F for i in f}); mp = {i: k for k, i in enumerate(used)}
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v[i]) for i in used], [], [tuple(mp[i] for i in f) for f in F]); me.shade_smooth(); s._cut(me, s.rest[used]); o = link(name, me, m)
        if sub: q = o.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = sub
        o["idx"] = used; return o

def simulate(person, garment, frames=46, settle=22, body_keep=None, quality=8, stiff=8, bend=1.2, mass=.35, shrink=0, thick=.006, pin=None, pin_stiff=1.0, slack=None):
    """drape a rest-pose garment while the body moves into its pose; returns the garment as a finished mesh. slack = the garment's true, longer cut, which has to buckle into folds to fit"""
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames + settle; steps = 10
    coll = person.mesh("body", "collider", None, body_keep, person.rest, 0); idx = list(coll["idx"]); coll.shape_key_add(name="b")
    for k in range(1, steps + 1):
        kb = coll.shape_key_add(name="p%d" % k); vv = person.posed(k / steps)[idx]; kb.data.foreach_set("co", vv.ravel())
        for q in range(0, steps + 2): kb.value = 1.0 if q == k else 0.0; kb.keyframe_insert("value", frame=1 + q * frames / steps)
        kb.value = 1.0 if k == steps else 0.0; kb.keyframe_insert("value", frame=frames + settle)
        for fc in _curves(coll.data.shape_keys): [setattr(p, "interpolation", "LINEAR") for p in fc.keyframe_points]
    cm = coll.modifiers.new("c", "COLLISION"); coll.collision.thickness_outer = .008; coll.collision.cloth_friction = 12
    c = garment.modifiers.new("cloth", "CLOTH"); st = c.settings; st.quality = quality; st.mass = mass; st.tension_stiffness = st.compression_stiffness = stiff; st.shear_stiffness = stiff * .5; st.bending_stiffness = bend; st.tension_damping = st.compression_damping = 8; st.air_damping = 1.5; st.shrink_min = shrink
    if pin:
        st.vertex_group_mass = pin; st.pin_stiffness = pin_stiff; co = np.empty(len(garment.data.vertices) * 3); garment.data.vertices.foreach_get("co", co); garment.shape_key_add(name="b"); gi = garment.vertex_groups[pin].index; held = [v.index for v in garment.data.vertices if any(g.group == gi for g in v.groups)]; loose = co.reshape(-1, 3).copy()
        for k in range(1, steps + 1):                                             # hems, collars and cuffs are carried by the body
            kb = garment.shape_key_add(name="p%d" % k); vv = loose.copy(); vv[held] = person.follow(loose[held], k / steps); kb.data.foreach_set("co", vv.ravel())
            for q in range(0, steps + 2): kb.value = 1.0 if q == k else 0.0; kb.keyframe_insert("value", frame=1 + q * frames / steps)
            kb.value = 1.0 if k == steps else 0.0; kb.keyframe_insert("value", frame=frames + settle)
        for fc in _curves(garment.data.shape_keys): [setattr(p, "interpolation", "LINEAR") for p in fc.keyframe_points]
        if slack is not None: kb = garment.shape_key_add(name="slack"); kb.value = 0; kb.data.foreach_set("co", np.asarray(slack, np.float32).ravel()); st.rest_shape_key = kb
    c.collision_settings.collision_quality = 3; c.collision_settings.distance_min = thick; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .004; c.point_cache.frame_start = 1; c.point_cache.frame_end = frames + settle
    for f in range(1, frames + settle + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(garment.evaluated_get(dg)); garment.modifiers.clear(); garment.shape_key_clear() if garment.data.shape_keys else None; garment.data = me; me.shade_smooth()
    bpy.data.objects.remove(coll); sc.frame_set(1); return garment
def _curves(ks):
    a = ks.animation_data.action
    try: return list(a.fcurves)
    except AttributeError: return [fc for ly in a.layers for sp in ly.strips for cb in sp.channelbags for fc in cb.fcurves]

def shell(person, keep, name, m, offset, group="helper-tights", v=None, sub=1):
    """a garment blank: the chosen part of the body suit pushed outwards. offset = metres or f(vertices) -> per-vertex metres"""
    v = person.rest if v is None else v; o = person.mesh(group, name, m, keep, v, 0); me = o.data; n = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", n); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); n = n.reshape(-1, 3); co = co.reshape(-1, 3)
    d = offset(co) if callable(offset) else np.full(len(co), offset); me.vertices.foreach_set("co", (co + n * d[:, None]).ravel()); me.update()
    if sub:
        bm = bmesh.new(); bm.from_mesh(me)
        for _ in range(sub): bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True, smooth=.6)
        bm.to_mesh(me); bm.free()
    q = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", q); Person._cut(me, q)
    return o
def dress_up(o, thickness=.006, sub=1, wrinkle=0, scale=9):
    """after draping: fabric thickness, smoothing and fine creases too small to simulate"""
    if wrinkle: t = bpy.data.textures.new("crease", "CLOUDS"); t.noise_scale = 1 / scale; t.noise_depth = 3; d = o.modifiers.new("d", "DISPLACE"); d.texture = t; d.strength = wrinkle; d.mid_level = .5; d.texture_coords = "GLOBAL"
    q = o.modifiers.new("t", "SOLIDIFY"); q.thickness = thickness; q.offset = 1; q.use_rim = True; q = o.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = sub; o.data.shade_smooth(); return o
def folds(o, p, arm, far, end, seed=5):
    """what the simulation is too coarse for: a shoved-up sleeve creases in a fan from the crook of the elbow, pulls tight over the point and drags in long lines from the shoulder"""
    q = o.modifiers.new("s", "SUBSURF"); q.levels = q.render_levels = 2; bake(o); me = o.data; n = len(me.vertices); g = lambda a, k: (lambda b: (a(k, b), b.reshape(-1, 3))[1])(np.empty(n * 3)); co, nr = g(me.vertices.foreach_get, "co"), g(me.vertices.foreach_get, "normal"); cut = g(me.attributes["cut"].data.foreach_get, "vector"); out = np.zeros(n)
    for (e, d, _), sd in zip(arm, "LR"):
        ax = np.array(p.pose["lowerarm01." + sd][0]); e1 = np.cross(ax, d); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); r = cut - e; u = r @ d; phi = np.arctan2(r @ e2, r @ e1); u = np.where(u > -.05, -.05 + (u + .05) * (end + .05) / (far + .05), u); on = (np.sign(cut[:, 0]) == np.sign(e[0])) & (np.abs(cut[:, 0]) > .20)
        wob = np.array([fbm(a * 14 + seed, math.cos(b) * 1.3, math.sin(b) * 1.3) if k else 0 for a, b, k in zip(u, phi, on)]); inner = (.5 + .5 * np.cos(phi)); tight = lambda w: np.abs(np.sin(w)) ** .65 - .62
        crook = tight(math.pi * u / (.017 + .012 * (1 - inner)) + 1.5 * np.sin(phi) + 2.6 * wob) * (.0105 * (.42 + .58 * inner ** .8) * (1 - .8 * np.exp(-((np.abs(phi) - math.pi) / .7) ** 2))) * np.exp(-((u - .035) / .062) ** 2); drag = tight(1.7 * phi + 26 * u + 3.0 * wob) * .0075 * np.exp(-((u + .13) / .07) ** 2)
        roll = .0045 * np.exp(-((u - end + .008) / .009) ** 2); point_ = .015 * np.exp(-((u + .002) / .020) ** 2 - ((np.abs(phi) - math.pi) / .55) ** 2); out += np.where(on, crook + drag + roll + point_, 0)
    me.vertices.foreach_set("co", (co + nr * out[:, None]).ravel()); me.update(); return o
def eyes(p, v, gaze=(0, 0), iris="#2a1409", veins=.25):
    """eyeballs from the base mesh with iris, pupil and a wet surface; gaze in degrees (his left, up)"""
    out = []
    for sd, g in (("l", "helper-l-eye"), ("r", "helper-r-eye")):
        ix = sorted({i for f in base()["g"][g] for i in f}); c = p.rest[ix].mean(0); r = np.linalg.norm(p.rest[ix] - c, axis=1).max(); d = Euler((math.radians(-gaze[1]), 0, math.radians(gaze[0]))).to_matrix() @ Vector((0, -1, 0))
        def f(n, c=c, d=d):
            at = n("ShaderNodeVectorMath", {"operation": "NORMALIZE"}, i0=n("ShaderNodeVectorMath", {"operation": "SUBTRACT"}, i0=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"], i1=tuple(c)).outputs[0]).outputs[0]; k = n("ShaderNodeVectorMath", {"operation": "DOT_PRODUCT"}, i0=at, i1=tuple(d)).outputs["Value"]
            white = n.mix(n.math("MULTIPLY", n.ramp(n.noise(300, 5, .7), [(.45, 0.0), (.7, 1.0)]), veins), "#d5cac2", "#9a5a50"); col = n.ramp(k, [(.0, "#000000"), (.868, "#0a0504"), (.885, iris), (.955, iris), (.968, "#020101"), (1, "#010101")]); m = n.ramp(k, [(.850, 0.0), (.872, 1.0)]); return n.bsdf(Base_Color=n.mix(m, white, col), Roughness=.06, Specular_IOR_Level=.7, Coat_Weight=.6, Coat_Roughness=.02, Subsurface_Weight=.1, Subsurface_Radius=(.004, .002, .001))
        out.append(p.mesh(g, "eye_" + sd, mat("eye_%s_%g_%g" % (sd, *gaze), f), None, v, 2))
    return out
def on_skin(p, pts):
    """drops standing-body points onto the face from the front, then carries them into the pose with the head"""
    from mathutils.bvhtree import BVHTree
    if not hasattr(p, "tree"): F = [f for f in base()["g"]["body"] if p.where("head", "jaw", "neck", "o", "l", "r", "t")[f[0]]]; p.tree = BVHTree.FromPolygons([tuple(q) for q in p.rest], F)
    out = []
    for q in pts: h = p.tree.ray_cast(Vector((q[0], -1, q[2])), Vector((0, 1, 0))); out.append((h[0], h[1]) if h[0] else (Vector(q), Vector((0, -1, 0))))
    return out
def strands(name, lines, r, m, steps=2):
    """hair as thin tapered curves"""
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 1; c.resolution_u = steps
    for ln in lines:
        sp = c.splines.new("POLY"); sp.points.add(len(ln) - 1); n = len(ln) - 1
        for i, (q, pt) in enumerate(zip(sp.points, ln)): q.co = (*pt, 1); q.radius = 1 - .75 * (i / n) ** 2
    return link(name, c, m)
def brows(p, m, seed=2, n=300, thick=.0056, r=.00021, wild=.25):
    """eyebrows, hair by hair, along the ridge of the brow"""
    rr = random.Random(seed); out = []; e = p.joint["eye.L____head"]; M = p.M["head"]
    for sd in (1, -1):
        for _ in range(n):
            t = rr.random() ** .85; x = .012 + .046 * t; z = .0205 + .0035 * math.sin(math.pi * min(1, t * .95) ** 1.1) - .012 * max(0, t - .62); w = thick * (.75 + .6 * t) * (1 - .8 * t ** 2.4); x += rr.uniform(-.001, .001); z += rr.uniform(-.5, .5) * w; q = np.array([sd * (x + (abs(e[0]) - .032)), e[1], e[2] + z]); ln = rr.uniform(.006, .0095); up = (1 - t) * rr.uniform(.2, 1.5) - .35 * t + rr.uniform(-wild, wild); d = Vector((sd * 1.0, 0, up)).normalized(); pts = [q + np.array(d) * ln * k / 3 for k in range(4)]
            hs = on_skin(p, pts); out.append([M @ (h + nr * (.0002 + .0009 * k / 3)) for k, (h, nr) in enumerate(hs)])
    return strands("brows", out, r, m)
def boots(p, m, v, top=.20):
    """work boots: a hull round each foot and ankle, fused and softened, on a flat sole"""
    out = []; r = p.rest
    for sd in "LR":
        me = bpy.data.meshes.new("boot"); bm = bmesh.new()
        for k in ((p.where("foot." + sd, "toe") & ((r[:, 0] > 0) == (sd == "L"))), p.where("lowerleg02." + sd, "foot." + sd) & (r[:, 2] < top) & (r[:, 2] > .05)):
            pts = v[[i for i in np.nonzero(k)[0] if i < 13380]]; c = pts.mean(0); vs = [bm.verts.new(tuple(c + (q - c) * 1.13)) for q in pts]; h = bmesh.ops.convex_hull(bm, input=vs)
            bmesh.ops.delete(bm, geom=list({g for g in h["geom_interior"] + h["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        bm.to_mesh(me); bm.free(); o = link("boot", me, m); q = o.modifiers.new("r", "REMESH"); q.mode = "VOXEL"; q.voxel_size = .009; q = o.modifiers.new("s", "SMOOTH"); q.iterations = 12; q.factor = .6; me.shade_smooth(); out.append(bake(o))
    return out
def bake(o):
    if o.type != "MESH": return o
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; me.shade_smooth(); return o
def cached(key, fn):
    """draping takes a minute, so finished people are kept in the render cache; delete the file to redo one"""
    f = os.path.join(CACHE, "person_%s.blend" % key); os.makedirs(CACHE, exist_ok=True)
    if not os.path.exists(f):
        for o in (parts := fn()): bake(o)
        bpy.data.libraries.write(f, set(parts), fake_user=True)
        for o in parts: bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f) as (src, dst): dst.objects = src.objects
    for o in dst.objects: bpy.context.scene.collection.objects.link(o)
    return list(dst.objects)
def move(objs, loc, heading=0, scale=1):
    r = bpy.data.objects.new("person", None); bpy.context.scene.collection.objects.link(r)
    for o in objs: o.parent = r
    r.location = loc; r.rotation_euler = (0, 0, math.radians(heading)); r.scale = (scale,) * 3; return r

# ------------------------------------------------------------------ materials
def fabric(name, col, rough=.85, weave=900, fuzz=.25, wear=.35, dark="#0b0c0f", bump=.25):
    def f(n):
        c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(6, 8, .7), [(.4, 0.0), (.75, 1.0)]), wear), col, dark); w = n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", n("ShaderNodeSeparateXYZ", Vector=n.obj()).outputs["X"], weave)), n.math("SINE", n.math("MULTIPLY", n("ShaderNodeSeparateXYZ", Vector=n.obj()).outputs["Z"], weave)))
        h = n.math("ADD", n.math("MULTIPLY", w, .3), n.math("MULTIPLY", n.noise(45, 5), 1.2)); return n.bsdf(Base_Color=c, Roughness=rough, Sheen_Weight=fuzz, Sheen_Roughness=.5, Normal=n.bump(h, bump, .003))
    return mat(name, f)
def knit(name, col, brow, back):
    """ribbed wool cap with a turned-up cuff, ribs running up to the crown"""
    def f(n):
        at = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]); x, y, z = [at.outputs[k] for k in "XYZ"]; ang = n.math("ARCTAN2", x, n.math("SUBTRACT", y, back)); up = n.math("ADD", z, n.math("MULTIPLY", n.math("SUBTRACT", y, back), .38))
        cuff = n.ramp(n.math("SUBTRACT", up, brow - .04), [(.030, 1.0), (.034, 0.0)]); rib = n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", ang, 44))); h = n.math("ADD", n.math("ADD", n.math("MULTIPLY", rib, 1.0), n.math("MULTIPLY", cuff, 2.2)), n.math("MULTIPLY", n.noise(260, 4), .5))
        return n.bsdf(Base_Color=n.mix(n.math("MULTIPLY", rib, .7), "#0d0e11", col), Roughness=.95, Sheen_Weight=.35, Normal=n.bump(h, .9, .004))
    return mat(name, f)
def skin(name, col="#6b412d", deep="#3a1a12", rough=.42, beard=None):
    """beard = (chin height, mouth height, ear line): shaved-down stubble below the cheekbones"""
    def f(n):
        t = n.noise(7, 8, .65); c = n.mix(n.ramp(t, [(.35, 0.0), (.72, .7)]), col, deep); pores = n.noise(420, 3, .6); h = n.math("ADD", n.math("MULTIPLY", pores, .6), n.math("MULTIPLY", n.noise(60, 6, .6), .8))
        if beard:
            at = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]); x, y, z = [at.outputs[k] for k in "XYZ"]; ax = n.math("ABSOLUTE", x); line = n.math("ADD", beard[1] + .004, n.math("MULTIPLY", n.math("MAXIMUM", n.math("SUBTRACT", ax, .03), 0), .85))
            low = n.ramp(n.math("ADD", n.math("SUBTRACT", line, z), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(90, 5), .5), .02)), [(.0, 0.0), (.018, 1.0)]); front = n.ramp(n.math("SUBTRACT", beard[2], y), [(.0, 0.0), (.02, 1.0)]); lip = n.math("LESS_THAN", n("ShaderNodeVectorMath", {"operation": "LENGTH"}, i0=n("ShaderNodeCombineXYZ", X=n.math("MULTIPLY", x, .62), Y=0, Z=n.math("MULTIPLY", n.math("SUBTRACT", z, beard[1]), 1.7)).outputs[0]).outputs["Value"], .0175)
            k = n.math("MULTIPLY", n.math("MULTIPLY", low, front), n.math("SUBTRACT", 1, lip)); dots = n.ramp(n("ShaderNodeTexVoronoi", Vector=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"], Scale=620).outputs[0], [(.25, 1.0), (.55, .35)]); c = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", k, dots), .85), c, "#0a0605")
        return n.bsdf(Base_Color=c, Roughness=n.math("ADD", n.math("MULTIPLY", n.noise(30, 4), .25), rough - .1), Subsurface_Weight=.35, Subsurface_Radius=(.012, .005, .003), Specular_IOR_Level=.5, Normal=n.bump(h, .35, .0012))
    return mat(name, f)
def workwear(neck, hem):
    """hi-vis vest over a canvas jacket, painted by where the cloth sat before draping: panel edge, reflective tape, zip, eleven years of brake dust"""
    def f(n):
        at = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]); x, y, z = [at.outputs[k] for k in "XYZ"]; ax = n.math("ABSOLUTE", x); inside = lambda v, a, b: n.math("MULTIPLY", n.math("GREATER_THAN", v, a), n.math("LESS_THAN", v, b))
        arm = n.math("ADD", .185, n.math("MULTIPLY", n.math("MAXIMUM", n.math("SUBTRACT", neck - .20, z), 0), .25)); panel = n.math("MULTIPLY", n.math("LESS_THAN", ax, arm), n.math("GREATER_THAN", z, hem + .03)); panel = n.math("MULTIPLY", panel, n.math("LESS_THAN", z, neck - .015))
        tape = n.math("MAXIMUM", inside(z, hem + .15, hem + .205), inside(ax, .095, .145)); tape = n.math("MULTIPLY", tape, panel); edge = n.math("MULTIPLY", panel, n.math("GREATER_THAN", ax, n.math("SUBTRACT", arm, .012)))
        dust = n.ramp(n.noise(5, 9, .72), [(.36, 0.0), (.72, .85)]); canvas = n.mix(dust, "#2b3646", "#14161a"); hv = n.mix(dust, "#e2500f", "#4a1c0a"); tp = n.mix(dust, "#c9ced0", "#5a5852"); c = n.mix(panel, canvas, n.mix(tape, n.mix(edge, hv, "#8a7a20"), tp))
        h = n.math("ADD", n.math("MULTIPLY", n.noise(60, 5), 1.0), n.math("ADD", n.math("MULTIPLY", panel, 1.5), n.math("MULTIPLY", tape, .8))); return n.bsdf(Base_Color=c, Roughness=n.math("SUBTRACT", .85, n.math("MULTIPLY", tape, .45)), Metallic=n.math("MULTIPLY", tape, .35), Sheen_Weight=.15, Normal=n.bump(h, .5, .004))
    return mat("workwear", f)
MARCUS = {"macrodetails/universal-male-young-averagemuscle-averageweight": 1, "macrodetails/african-male-young": .8, "macrodetails/african-male-old": .2, "macrodetails/height/male-young-averagemuscle-averageweight-maxheight": .25}

def marcus(pose, detail=1, vest=False, gloves=False, grips=(), gaze=(0, 0), reach=(), pushed=False):
    """Marcus in his work clothes: canvas jacket with a ribbed hem, dark trousers, knit cap, boots. pushed = sleeves shoved up to the elbows"""
    p = Person(MARCUS, dict(pose)); [p.reach(*g) for g in reach]; [p.grip(*g) for g in grips]; r = p.rest; parts = []; crotch = p.joint["upperleg01.L____head"][2] - .02; neck = p.joint["neck01____head"][2]; wrist = abs(p.joint["wrist.L____head"][0]); v = p.posed(); ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
    tr = shell(p, (r[:, 2] < crotch + .11) & (r[:, 2] > .06), "trousers", fabric("trousers", "#23262c", .9), lambda c: .006 + .008 * ramp(c[:, 2], crotch + .10, crotch) + .020 * ramp(c[:, 2], .6, .15))
    simulate(p, tr, bend=.8, stiff=12, pin=_pin(tr, lambda c: c[2] > crotch + .06)); parts.append(dress_up(tr, .004, 1, .010))
    hem = crotch - .03; band = lambda c: 1 - ramp(c[:, 2], hem, hem + .07); cuff = lambda c: ramp(np.abs(c[:, 0]), wrist - .06, wrist - .01) * (c[:, 2] > hem + .15)
    sleeve = lambda c: ramp(np.abs(c[:, 0]), .17, .24) * (c[:, 2] > hem + .15); arm = []
    for sd in "LR": e, w_ = p.joint["lowerarm01.%s____head" % sd], p.joint["wrist.%s____head" % sd]; arm.append((e, (w_ - e) / np.linalg.norm(w_ - e), np.linalg.norm(w_ - e)))
    along = lambda c: np.where(c[:, 0] > 0, (c - arm[0][0]) @ arm[0][1], (c - arm[1][0]) @ arm[1][1]); LEN = arm[0][2]; far, end = (LEN * .64 if pushed else wrist), .122
    jk = shell(p, (r[:, 2] > hem) & (r[:, 2] < neck + .06) & ((along(r) < far) | (np.abs(r[:, 0]) < .22) if pushed else np.abs(r[:, 0]) < wrist + .015), "jacket", workwear(neck, hem) if vest else fabric("canvas", "#2c3a4e", .82, 700), lambda c: (.030 + .012 * ramp(c[:, 2], 1.35, 1.0)) * (1 - .55 * band(c)) * (1 - (0 if pushed else .6) * cuff(c)) * (1 - .42 * sleeve(c)) + .012 * ramp(c[:, 2], neck, neck + .05))
    held = lambda c: c[2] > neck + .02 or c[2] < hem + .03; slack = None
    if pushed:                                                                    # the lower half of the sleeve is squeezed up against the elbow and has to fold
        co = np.array([v.co[:] for v in jk.data.vertices]); u = along(co); on = (np.abs(co[:, 0]) > .22) & (u > -.05); slack = co.copy(); nu = np.where(on, -.05 + (u + .05) * (end + .05) / (far + .05), u); d = np.where(co[:, :1] > 0, arm[0][1][None], arm[1][1][None]); co = co + d * (nu - u)[:, None]; jk.data.vertices.foreach_set("co", co.ravel()); jk.data.update(); held = lambda c, f=held: f(c) or (abs(c[0]) > .22 and along(np.array([c[:]]))[0] > .088)
    simulate(p, jk, bend=3.0 if not pushed else .7, stiff=16, mass=.5, thick=.010 if not pushed else .006, pin=_pin(jk, held), slack=slack); parts.append(dress_up(folds(jk, p, arm, far, end), .004, 0, .007) if pushed else dress_up(jk, .012, 1 + (detail > 1), .008))
    parts.append(p.mesh("body", "body", skin("marcus", beard=(0, p.joint["jaw____tail"][2] + .036, p.joint["head____head"][1] + .012)), None, v, 1 + (detail > 1)))
    if detail > 1: parts += eyes(p, v, gaze) + [brows(p, plain("browhair", "#0b0705", .6))]
    if gloves: g = shell(p, p.where("finger", "metacarpal", "wrist") | (p.where("lowerarm02") & (np.abs(r[:, 0]) > wrist - .05)), "gloves", fabric("glove", "#3a3630", .9, 500, .2, .8), .004, "body", v, 1); parts.append(dress_up(g, .003, 1, .006))
    parts += boots(p, plain("boot", "#15110f", .5), v)
    brow = p.joint["eye.L____head"][2] + .042; back = p.joint["head____head"][1]; hd = p.where("head", "temporalis", "oculi", "levator") & (r[:, 2] + (r[:, 1] - back) * .38 > brow + (-.10 * .38)) & (r[:, 2] > brow - .055)
    cap = shell(p, hd, "cap", knit("knit", "#30343b", brow, back), lambda c: .011 + .013 * ramp(c[:, 2], brow, brow + .1), "body", v, 1); parts.append(dress_up(cap, .008, 1, .004))
    return p, parts
def _pin(o, f):
    g = o.vertex_groups.new(name="pin"); g.add([v.index for v in o.data.vertices if f(v.co)], 1, "REPLACE"); return "pin"
WALK = {"upperleg01.L": (-22, 0, 0), "lowerleg01.L": (12, 0, 0), "foot.L": (8, 0, 0), "upperleg01.R": (18, 0, 0), "lowerleg01.R": (22, 0, 0), "foot.R": (16, 0, 0), "spine03": (6, 0, 0), "spine01": (5, 0, 3), "neck01": (14, 0, 0), "head": (12, 0, 0),
        "upperarm01.L": (16, 60, 0), "lowerarm01.L": (-34, 14, -6), "wrist.L": (0, 10, 0), "upperarm01.R": (12, -60, 0), "lowerarm01.R": (-38, -14, 6), "wrist.R": (0, -10, 0)}

# ------------------------------------------------------------------ Rita, who runs the laundry
RITA = {"macrodetails/universal-female-old-averagemuscle-averageweight": .75, "macrodetails/universal-female-old-minmuscle-averageweight": .25, "macrodetails/caucasian-female-old": .62, "macrodetails/asian-female-old": .14, "macrodetails/african-female-old": .24, "head/head-age-incr": .35, "asym/asym-eye-2-l": .5, "asym/asym-mouth-1-r": .5, "asym/asym-nose-2-l": .4,
        "nose/nose-hump-incr": .45, "mouth/mouth-angles-down": .30, "eyes/l-eye-bag-incr": .5, "eyes/r-eye-bag-incr": .6, "chin/chin-width-incr": .25, "neck/neck-double-incr": .25}
def old_skin(name, p, col, deep, lip):
    e = p.joint["eye.L____head"]; m = p.rest[sorted({i for f in base()["g"]["joint-mouth"] for i in f})].mean(0); ex = abs(e[0]); front = p.rest[:13380][p.where("head", "jaw", "o", "l", "r", "t")[:13380]][:, 1].min()
    def f(n):
        cut = n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]; at = n("ShaderNodeSeparateXYZ", Vector=cut); x, y, z = [at.outputs[k] for k in "XYZ"]; ax = n.math("ABSOLUTE", x); mul = lambda *q: q[0] if len(q) == 1 else n.math("MULTIPLY", q[0], mul(*q[1:])); add = lambda *q: q[0] if len(q) == 1 else n.math("ADD", q[0], add(*q[1:])); sub = lambda q, w: n.math("SUBTRACT", q, w)
        near = lambda cx, cz, rx, rz: n("ShaderNodeVectorMath", {"operation": "LENGTH"}, i0=n("ShaderNodeCombineXYZ", X=n.math("DIVIDE", sub(ax, cx), rx), Y=0, Z=n.math("DIVIDE", sub(z, cz), rz)).outputs[0]).outputs["Value"]
        soft = lambda d, a=.6, b=1.1: n.ramp(n.math("MULTIPLY", d, .5), [(a / 2, 1.0), (b / 2, 0.0)]); spread = lambda sc, lo, hi, k=1.0, d=6, r=.62: mul(n.ramp(n.noise(sc, d, r, cut), [(lo, 0.0), (hi, 1.0)]), k); ridge = lambda v: n.math("POWER", sub(1, n.math("ABSOLUTE", sub(mul(v, 2), 1))), 3.2)
        # colour: sallow forehead, broken veins on nose and cheeks, brown patches at the temples, two sizes of age spot, thin blue skin under the eyes
        c = n.mix(spread(17, .36, .66, .62), col, deep); c = n.mix(spread(95, .40, .72, .34), c, "#c79a7e"); c = n.mix(mul(soft(near(0, e[2] + .055, .060, .034), .2, 1.3), .30), c, "#c2996f")
        c = n.mix(mul(soft(near(0, e[2] - .036, .017, .026), .2, 1.2), add(.28, spread(230, .42, .62, .35))), c, "#9c4636"); c = n.mix(mul(soft(near(.046, e[2] - .038, .028, .024), .1, 1.25), add(.16, spread(260, .44, .60, .42))), c, "#99463a")
        c = n.mix(mul(soft(near(.064, e[2] + .012, .024, .040), .1, 1.2), spread(60, .44, .60, .65)), c, "#6a4230"); c = n.mix(spread(120, .675, .73, .45, 2), c, "#6b4231"); c = n.mix(spread(330, .72, .77, .40, 2), c, "#5c3a2a")
        c = n.mix(mul(soft(near(ex - .002, e[2] - .013, .024, .013), .2, 1.2), .50), c, "#6b4744"); c = n.mix(mul(soft(near(0, m[2], .026, .0085), .70, 1.05), add(.45, spread(300, .40, .65, .25))), c, lip)
        scalp = n.ramp(add(sub(z, add(e[2] + .062, mul(n.math("MAXIMUM", sub(y, front + .022), 0), -.62))), mul(sub(n.noise(120, 5, .7, cut), .5), .03)), [(.0, 0.0), (.030, 1.0)]); c = n.mix(mul(scalp, .72), c, "#4b3b33")
        # relief: a net of fine lines over everything, then the lines a face earns
        net = add(mul(n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=cut, Scale=620).outputs[0], 1.1), mul(n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=cut, Scale=1250).outputs[0], .7), mul(n.noise(900, 3, .7, cut), .5))
        wob = mul(n.noise(22, 5, .6, cut), .022); rows = mul(ridge(n.math("FRACT", mul(add(z, wob), 105))), soft(near(0, e[2] + .050, .052, .026), .5, 1.2), spread(34, .30, .60)); frown = mul(ridge(n.math("FRACT", add(.5, mul(add(ax, mul(wob, .3)), 95)))), soft(near(.008, e[2] + .026, .008, .012), .3, 1.1))
        fan = n.math("ARCTAN2", sub(z, e[2] - .002), n.math("MAXIMUM", sub(ax, ex + .004), .0002)); crow = mul(ridge(n.math("FRACT", add(mul(fan, 2.7), mul(n.noise(60, 3, .5, cut), .9)))), soft(near(ex + .027, e[2] - .004, .013, .018), .2, 1.2)); bag = mul(ridge(n.math("FRACT", add(mul(z, 210), mul(ax, 60), mul(wob, 90)))), soft(near(ex, e[2] - .016, .020, .009), .4, 1.2))
        purse = mul(ridge(n.math("FRACT", add(mul(x, 260), mul(wob, 60)))), soft(near(0, m[2] + .002, .026, .016), .5, 1.15)); cheek = mul(ridge(n.noise(1, 4, .6, n.stretch(95, 40, 34, n("ShaderNodeVectorRotate", {"rotation_type": "Y_AXIS"}, Vector=cut, Angle=.5).outputs[0]))), soft(near(.050, m[2] + .010, .032, .046), .3, 1.2)); neck_ = mul(ridge(n.math("FRACT", add(mul(z, 62), mul(wob, 26)))), n.ramp(sub(m[2] - .045, z), [(.0, 0.0), (.02, 1.0)]))
        h = add(mul(net, .30), mul(n.noise(140, 6, .65, cut), .55), mul(rows, -.85), mul(frown, -.75), mul(crow, -.66), mul(bag, -.60), mul(purse, -.50), mul(cheek, -.78), mul(neck_, -.75)); c = n.mix(mul(n.math("MINIMUM", add(rows, crow, cheek, neck_), 1), .20), c, n.mix(.5, deep, "#3a1c14"))
        oil = mul(add(soft(near(0, e[2] + .040, .036, .030), .1, 1.3), soft(near(0, e[2] - .030, .012, .026), .2, 1.2)), .13)
        return n.bsdf(Base_Color=c, Roughness=sub(add(.50, spread(70, .3, .7, .14), spread(800, .3, .7, .10, 2)), oil), Specular_IOR_Level=.42, Subsurface_Weight=.14, Subsurface_Radius=(.006, .0026, .0016), Normal=n.bump(h, .62, .0014))
    return mat(name, f)
def _hair(name, lines, tone, r0, r1, m):
    """strands as render curves: lines = equal-length point lists, tone = one value per strand for the shader"""
    k = len(lines[0]); hc = bpy.data.hair_curves.new(name); hc.add_curves([k] * len(lines)); hc.attributes["position"].data.foreach_set("vector", np.array([q for ln in lines for q in ln], np.float32).ravel()); ra = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.tile(np.linspace(r0, r1, k, dtype=np.float32), len(lines))); g = hc.attributes.new("grey", "FLOAT", "CURVE"); g.data.foreach_set("value", np.array(tone, np.float32)); return link(name, hc, m)
def hair_back(p, n=24000, seed=4):
    """thinning grey hair pinned up without a mirror: strands gather in locks on their way to the knot, the hairline is sparse, and some of it has come loose"""
    from mathutils.bvhtree import BVHTree
    rr = random.Random(seed); M = p.M["head"]; e = p.joint["eye.L____head"]; F = [f for f in base()["g"]["body"] if all(p.rest[i][2] > e[2] - .14 for i in f)]; tree = BVHTree.FromPolygons([tuple(q) for q in p.rest], F); V = p.rest[[i for f in F for i in f]]; front, back = V[:, 1].min(), V[:, 1].max()
    C = Vector((0, (front + back) / 2 + .012, e[2] + .030)); knot = Vector((.12, .80, .10)).normalized(); yf = front + .022
    def surf(d): h = tree.ray_cast(C + d * .30, -d); return (h[0] - C).length if h[0] else .1
    line = lambda q: q.z - (e[2] + .064 - .60 * max(0, q.y - yf) + .012 * fbm(q.x * 30, q.y * 30, 5) + .010 * fbm(q.x * 90, q.y * 90, 2)); K = 14; puff = lambda d: .5 + .5 * fbm(d.x * 2.2, d.y * 2.2, d.z * 2.2 + 3); part = Vector((.35, -.2, .9)).normalized()
    def path(d, lift, wave, end=1):
        a = math.acos(max(-1, min(1, d.dot(knot)))); ax = d.cross(knot).normalized() if a > .02 else Vector((1, 0, 0)); side = .30 * fbm(d.x * 2.6, d.y * 2.6, d.z * 2.6) + (.16 if (d - part).x > 0 else -.16) * max(0, 1 - 2 * abs(d.x - .3)); out = []
        for k in range(K + 1): s = end * k / K; dd = Matrix.Rotation(a * s, 3, ax) @ d; dd = (Matrix.Rotation((side + wave) * math.sin(math.pi * s), 3, knot) @ dd).normalized(); out.append(C + dd * (surf(dd) + lift * min(1, 4 * s) * (1 - .45 * s) + .012 * s * s))
        return out
    root = lambda: Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized(); locks = []; lines = []; tone = []; wisps = []; wt = []
    while len(locks) < 420:
        d = root(); (line(C + d * surf(d)) > .004) and locks.append((d, path(d, .004 + .017 * puff(d), rr.uniform(-.06, .06)), rr.random()))
    from mathutils.kdtree import KDTree
    kd = KDTree(len(locks)); [kd.insert(l[0], i) for i, l in enumerate(locks)]; kd.balance()
    while len(lines) < n:
        d = root(); q = C + d * surf(d); hl = line(q)
        if hl < 0 or rr.random() > .12 + .88 * min(1, hl / .022) ** 1.3: continue
        i = kd.find(d)[1]; own = path(d, rr.uniform(.001, .004) + .017 * puff(d) * rr.uniform(.5, 1.05), rr.gauss(0, .035)); lk = locks[i][1]; pull = rr.uniform(.45, .92); fl = rr.uniform(-1, 1); j = Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))) * .0016
        lines.append([M @ (own[k].lerp(lk[k] + j, pull * min(1, 2.2 * k / K) ** 1.5) + Vector((.0009 * math.sin(k * .9 + fl * 40), 0, .0008 * math.cos(k * 1.1 + fl * 30)))) for k in range(K + 1)]); temple = min(1, abs(q.x) / .07) * (1 if q.y < yf + .07 else .4); tone.append(min(1, max(0, .20 + .38 * temple + .28 * locks[i][2] + rr.gauss(0, .16))))
    kc = C + knot * (surf(knot) + .020)
    for _ in range(n // 5): t0, ph, r = rr.uniform(0, 6.3), rr.uniform(0, 6.3), .031 * rr.uniform(.6, 1.12); lines.append([M @ (kc + Vector((r * math.cos(t0 + k * .42) * (1 + .2 * math.sin(ph + k)), .6 * r * math.sin(ph * .5 + k * .15), r * math.sin(t0 + k * .42)))) for k in range(K + 1)]); tone.append(rr.uniform(.2, .8))
    def loose(count, ok, length, down, curl):                                      # strands that have escaped: they leave the scalp, then hang
        c = 0
        while c < count:
            d = root(); q = C + d * surf(d)
            if not ok(q, line(q)): continue
            c += 1; L_ = rr.uniform(*length); v = (d * rr.uniform(.5, 1.0) + (knot - d * d.dot(knot)) * rr.uniform(.2, .9) + root() * .35).normalized(); at = q.copy(); out = [M @ at]; ph = rr.uniform(0, 6.3); cu = rr.uniform(*curl); sd = root()
            for k in range(K): v = (v + Vector((0, 0, -down * rr.uniform(.7, 1.2))) + sd * cu * math.sin(ph + k * .55)).normalized(); at = at + v * L_ / K; o = at - C; r = surf(o.normalized()) + .0012; at = C + o.normalized() * r if o.length < r else at; out.append(M @ at)
            wisps.append(out); wt.append(rr.uniform(.25, 1))
    loose(620, lambda q, h: -.006 < h < .012, (.006, .026), .05, (.02, .10)); loose(300, lambda q, h: h > .02, (.02, .07), .02, (.05, .22)); loose(46, lambda q, h: -.002 < h < .020 and abs(q.x) > .055 and q.y < yf + .10, (.06, .15), .30, (.05, .20)); loose(60, lambda q, h: h > -.01 and q.y > back - .06, (.03, .09), .16, (.05, .2))
    def f(n_):
        v = n_("ShaderNodeAttribute", {"attribute_name": "grey"}).outputs["Fac"]; return n_("ShaderNodeBsdfHairPrincipled", {"parametrization": "COLOR"}, Color=n_.ramp(v, [(0, "#1c130e"), (.30, "#3a2c23"), (.52, "#77695d"), (.78, "#a59b90"), (1, "#c4bcb1")]), Roughness=.42, Radial_Roughness=.55, Random_Roughness=.4)
    m = mat("oldhair", f); return [_hair("hair", lines, tone, .000052, .000026, m), _hair("wisps", wisps, wt, .000040, .000014, m)]
def down(p, n=9000, seed=8):
    """the pale fuzz on cheeks, lip and jaw that only shows against the light"""
    rr = random.Random(seed); M = p.M["head"]; e = p.joint["eye.L____head"]; out = []; pts = []
    while len(pts) < n: pts.append((rr.uniform(-.085, .085), 0, e[2] + rr.uniform(-.125, -.018)))
    for h, nr in on_skin(p, pts):
        if h.y == 0: continue
        t = Vector((0, .35, -1)); t = (t - nr * t.dot(nr)).normalized(); L_ = rr.uniform(.0012, .0032); out.append([M @ (h + t * L_ * k / 3 + nr * (.0007 * k / 3 + .0001)) for k in range(4)])
    return _hair("down", out, [.9] * len(out), .000014, .000005, plain("fuzz", "#d8c4b4", .5))
def lashes(p, v, m, n=70, seed=1):
    """short sparse lashes along the lid edge, taken from the base mesh's lash strip"""
    rr = random.Random(seed); out = []
    for g in ("helper-l-eyelashes-1", "helper-r-eyelashes-1", "helper-l-eyelashes-2", "helper-r-eyelashes-2"):
        for f in base()["g"][g]:
            for _ in range(3): a, b, c, d = [Vector(v[i]) for i in (f if len(f) == 4 else f + f[-1:])]; t = rr.random(); q0, q1 = a.lerp(b, t), d.lerp(c, t); k = rr.uniform(.35, .7); out.append([q0, q0.lerp(q1, k * .5), q0.lerp(q1, k)])
    return strands("lashes", out, .00013, m)
def rita(pose, gaze=(0, 0)):
    """a close-fitting jumper needs no draping, only creases"""
    p = Person(RITA, dict(pose)); r = p.rest; v0 = p.posed(); parts = []; neck = p.joint["neck01____head"][2]; ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
    def wool_(n):
        """ribbed jumper under a faded bib apron"""
        at = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]); x, y, z = [at.outputs[k] for k in "XYZ"]; ax = n.math("ABSOLUTE", x); lt, gt, mul = (lambda a, b_: n.math("LESS_THAN", a, b_)), (lambda a, b_: n.math("GREATER_THAN", a, b_)), (lambda a, b_: n.math("MULTIPLY", a, b_)); mid = n.math("ADD", .066, mul(n.math("SUBTRACT", neck, z), .16)); off = n.math("ABSOLUTE", n.math("SUBTRACT", ax, mid))
        bib = mul(lt(z, neck - .165), lt(ax, .118)); ap = n.math("MAXIMUM", mul(lt(off, .0165), lt(z, neck + .03)), bib); hem_ = mul(ap, n.math("MAXIMUM", mul(gt(off, .0125), lt(off, .0145)), mul(gt(z, neck - .180), lt(z, neck - .178)))); worn = n.ramp(n.noise(14, 8, .7), [(.35, 0.0), (.7, 1.0)]); rib = n.math("ABSOLUTE", n.math("SINE", mul(x, 900)))
        h = n.math("ADD", n.math("ADD", mul(mul(rib, n.math("SUBTRACT", 1, ap)), .8), n.noise(200, 4)), n.math("SUBTRACT", mul(ap, 2.2), mul(hem_, 1.6)))
        return n.bsdf(Base_Color=n.mix(ap, n.mix(n.noise(160, 5), "#1b3a3c", "#2f5a5a"), n.mix(worn, "#2d343b", "#4a4f50")), Roughness=.95, Sheen_Weight=.35, Normal=n.bump(h, .6, .002))
    wool = mat("jumper", wool_)
    jr = shell(p, (r[:, 2] > neck - .55) & (r[:, 2] < neck + .075), "jumper", wool, lambda c: .009 + .011 * ramp(c[:, 2], neck + 0, neck + .05), v=v0, sub=1); parts.append(dress_up(jr, .009, 2, .016, 11))
    parts.append(p.mesh("body", "body", old_skin("rita", p, "#b07c60", "#7f4d3b", "#84463f"), (r[:, 2] > neck - .15) & (np.abs(r[:, 0]) < .15), v0, 3)); parts += eyes(p, v0, gaze, "#4a2c18", .55) + [brows(p, plain("ritabrow", "#6d5c50", .6), 5, 210, .0070, .000044, .8), brows(p, plain("ritabrow2", "#3b2b23", .6), 6, 60, .0062, .000046, .7), lashes(p, v0, plain("lash", "#0a0706", .5)), down(p)] + hair_back(p)
    return p, parts
