"""How the people are made: smooth toy forms (signed distance shapes turned into meshes), limbs that are rebuilt for each pose, a face, a camera.
A figure is modelled standing at 0, 0 and facing -y (south); its left is +x. Metres. Needs bpy, numpy, scipy, scikit-image."""
import os, sys
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cold_block", "render")]
from topdown import *
from skimage.measure import marching_cubes
from scipy.interpolate import PchipInterpolator
V = lambda *a: np.array(a, float)
rad = math.radians
FINE = 1.0                                                       # below 1 = finer meshes, for the large pictures

# ---------------------------------------------------------------- shapes: functions from points (n, 3) to distance
def rot(x=0, y=0, z=0): return np.array(Euler((rad(x), rad(y), rad(z))).to_matrix())
def ball(c, r, R_=None):
    c = np.array(c, float); r = np.array(r if hasattr(r, "__len__") else (r, r, r), float)
    def f(p): q = p - c; q = q @ R_ if R_ is not None else q; a = np.linalg.norm(q / r, axis=1); b = np.linalg.norm(q / r ** 2, axis=1); return a * (a - 1) / np.maximum(b, 1e-6)
    return f
def rope(pts, rs, flat=None):
    """a rounded, tapering strand through points; flat = (direction, factor) squeezes it to a ribbon"""
    P = np.array(pts, float); rs = np.array(rs if hasattr(rs, "__len__") else [rs] * len(P), float)
    def f(p):
        Q = P
        if flat: n = np.array(flat[0], float); n /= np.linalg.norm(n); k = 1 / flat[1] - 1; p = p + np.outer((p - P[0]) @ n, n) * k; Q = P + np.outer((P - P[0]) @ n, n) * k
        d = np.full(len(p), 9.0)
        for a, b, ra, rb in zip(Q, Q[1:], rs, rs[1:]):
            ab = b - a; t = np.clip((p - a) @ ab / max(ab @ ab, 1e-9), 0, 1); d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t))
        return d
    return f
def box(c, h, r, R_=None):
    c, h = np.array(c, float), np.array(h, float) - r
    def f(p): q = p - c; q = q @ R_ if R_ is not None else q; q = np.abs(q) - h; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f
def melt(k, *fs):
    """union with a soft crease of width k"""
    def f(p):
        d = fs[0](p)
        for g in fs[1:]: e = g(p); h = np.clip(.5 + .5 * (e - d) / k, 0, 1); d = e + (d - e) * h - k * h * (1 - h)
        return d
    return f
def cut(f, g, k=.004):
    """f without g, the edge rounded by k"""
    def r(p): a, b = f(p), -g(p); h = np.clip(.5 - .5 * (b - a) / k, 0, 1); return b + (a - b) * h + k * h * (1 - h)
    return r
def grow(f, a): return lambda p: f(p) - a
def plane(c, n): c, n = np.array(c, float), np.array(n, float); n = n / np.linalg.norm(n); return lambda p: (p - c) @ n
def solid(name, f, lo, hi, m, res=.007):
    """the surface of a shape as a smooth mesh"""
    res *= FINE; lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / res).astype(int) + 1; ax = [lo[i] + res * np.arange(n[i]) for i in range(3)]; d = np.empty(n, np.float32)
    for i, x in enumerate(ax[0]): g = np.stack(np.meshgrid([x], ax[1], ax[2], indexing="ij"), -1).reshape(-1, 3); d[i] = f(g).reshape(n[1], n[2])
    v, t, _, _ = marching_cubes(d, 0.0, spacing=(res,) * 3); return tomesh(name, v + lo, t[:, ::-1], m)
def tomesh(name, v, f, m):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); k = f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32)); me.update(calc_edges=True); me.validate(); me.shade_smooth(); return link(name, me, m)

# ---------------------------------------------------------------- lofted forms
def rings(sec, n=56, k=40):
    """sections (z, half width, half depth, y of the middle, squareness) -> vertices of a closed form, bottom first"""
    s = np.array([(*q, 2.2)[:5] if len(q) == 4 else q for q in sec], float); u = np.r_[0, np.cumsum(np.hypot(*(np.diff(s[:, i]) for i in (0, 1))) + 1e-4)]; f = PchipInterpolator(u, s); q = f(np.linspace(0, u[-1], n)); a = np.arange(k) * math.tau / k; c, si = np.cos(a), np.sin(a)
    e = 2 / q[:, 4:5]; x = np.sign(c) * np.abs(c) ** e * q[:, 1:2]; y = np.sign(si) * np.abs(si) ** e * q[:, 2:3] + q[:, 3:4]; return np.stack([x, y, np.repeat(q[:, 0:1], k, 1)], -1)
def faces(n, k, caps=True):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij"); a = i * k + j; b = i * k + (j + 1) % k; return np.stack([a, b, b + k, a + k], -1).reshape(-1, 4)
def loft(name, sec, m, n=56, k=40): v = rings(sec, n, k); return tomesh(name, v.reshape(-1, 3), faces(n, k), m)

# ---------------------------------------------------------------- materials: painted vinyl and cloth
def cloth(col, dust=0.0, rough=.82, dusty="#c9ab82"):
    def f(n):
        c = n.mix(n.math("MULTIPLY", n.noise(90, 2, .5, n.obj()), .07), col, "#ffffff"); c = n.mix(n.ramp(n("ShaderNodeNewGeometry").outputs["Pointiness"], [(.36, .45), (.455, 0.0)]), c, n.mix(.62, col, "#0b0c14"))
        if dust: low = n.ramp(n.obj_z(), [(.05, 1.0), (.75, .12)]); c = n.mix(n.math("MULTIPLY", n.math("MULTIPLY", n.ramp(n.noise(7, 2, .5, n.obj()), [(.30, .45), (.70, 1.0)]), low), dust), c, dusty)
        return n.bsdf(Base_Color=c, Roughness=rough, Specular_IOR_Level=.25, Sheen_Weight=.12, Sheen_Roughness=.5)
    Nodes.obj_z = lambda s: s("ShaderNodeSeparateXYZ", Vector=s.obj()).outputs["Z"]
    return mat("cloth%s%s%s" % (col, dust, rough), f)
def paint(col, rough=.42): return mat("paint%s%s" % (col, rough), lambda n: n.bsdf(Base_Color=col, Roughness=rough, Specular_IOR_Level=.35))
def skin(col): return mat("skin" + col, lambda n: n.bsdf(Base_Color=col, Roughness=.55, Specular_IOR_Level=.28, Subsurface_Weight=.12, Subsurface_Radius=(.02, .008, .005), Subsurface_Scale=.6))
def hairy(col, low=None, amount=1.0):
    """one solid colour, darker in the creases between the locks and a little lighter on their backs"""
    def f(n): p = n("ShaderNodeNewGeometry").outputs["Pointiness"]; c = n.mix(n.ramp(p, [(.40, amount), (.50, 0.0)]), col, low or "#120d10"); return n.bsdf(Base_Color=n.mix(n.ramp(p, [(.515, 0.0), (.60, .35)]), c, n.mix(.30, col, "#ffffff")), Roughness=.58, Specular_IOR_Level=.20)
    return mat("hair" + col, f)

# ---------------------------------------------------------------- the figure
def M4(R_=None, t=(0, 0, 0)): m = np.eye(4); m[:3, :3] = np.eye(3) if R_ is None else R_; m[:3, 3] = t; return m
def about(p, R_, move=(0, 0, 0)): return M4(t=np.array(p, float) + move) @ M4(R_) @ M4(t=-np.array(p, float))
def on(m, p): return (m @ np.append(p, 1.0))[:3]
class Figure:
    """bones: hips, chest, head, footL, footR, handL, handR. Solid parts ride on one bone; limbs and skirts are rebuilt from the pose"""
    def __init__(s, hip=.62, hipw=.085, shoulder=(.19, 1.03), upper=.23, fore=.21, thigh=.29, shin=.27, ankle=.085, neck=1.09):
        s.hip, s.hipw, s.shoulder, s.upper, s.fore, s.thigh, s.shin, s.ankle, s.neck = hip, hipw, shoulder, upper, fore, thigh, shin, ankle, neck
        s.parts = []; s.tubes = []; s.skirts = []; s.root = link("root", None); s.look = 0
    def add(s, bone, *obs):
        for o in obs: o.parent = s.root; s.parts.append((o, bone))
        return obs[0]
    def limb(s, which, sd, v0, v1, radii, m, squash=1.0, n=44, k=22):
        """a sleeve or trouser leg from v0 to v1 along the limb (0 = shoulder or hip, 1 = wrist or ankle); radii = [(place 0..1, radius)]. The end is closed and set back, so it reads as thick cloth"""
        r = np.array(radii, float); u = np.linspace(0, 1, n - 3); rr = PchipInterpolator(r[:, 0], r[:, 1])(u); e = rr[-1]; v = np.r_[v0 + (v1 - v0) * u, v1, v1 - .008, v1 - .02]; rr = np.r_[rr, e * .90, e * .70, .001]
        if v0 == 0 and which == "arm": a = np.linspace(0, math.pi / 2, 9)[:-1]; l = s.upper + s.fore; v = np.r_[-rr[0] * np.cos(a) / l, v]; rr = np.r_[np.maximum(rr[0] * np.sin(a), .001), rr]; n += 8
        o = tomesh(which + sd, np.zeros((n * k, 3)), faces(n, k), m); o.parent = s.root; s.tubes.append((o, which, sd, v, rr, squash, k))
    def skirt(s, sec, m, sway=1.0, n=60, k=64, slit=None, bone="chest"):
        """a coat or dress: rings that hang from the body and are pushed by the legs. sec as in rings(), z measured standing"""
        v = rings(sec, n, k); fc = faces(n, k); o = tomesh("skirt", v.reshape(-1, 3), fc, m); o.parent = s.root; s.skirts.append((o, v, sway, bone, slit)); return o
    def bones(s, p):
        g = lambda k, d=0.0: p.get(k, d); up = np.array([0, 0, 1.0]); hipz = V(0, 0, s.hip); mv = V(*g("move", (0, 0, 0))); B = {}
        B["root"] = about(hipz, rot(*g("lay", (0, 0, 0))), mv); B["hips"] = B["root"] @ about(hipz, rot(*g("hips", (0, 0, 0)))); B["chest"] = B["root"] @ about(hipz, rot(*g("chest", (0, 0, 0)))); B["head"] = B["chest"] @ about(V(0, 0, s.neck), rot(*g("head", (0, 0, 0)))); J = {}
        for sd, sg in (("L", 1), ("R", -1)):
            H = on(B["hips"], V(sg * s.hipw, 0, s.hip)); x, y, z, pitch = g("foot" + sd, (0, 0, 0, 0)); A0 = V(sg * s.hipw, 0, s.ankle); toe = g("toe", 7) * sg
            F = M4(t=V(sg * s.hipw + x * sg, y, z)) @ M4(rot(0, 0, toe)); pv = V(0, -.075, .0) if pitch > 0 else V(0, .055, .0); F = F @ about(pv, rot(pitch, 0, 0))       # pitch above 0 = on the toes, below 0 = on the heel
            if "lay" in p: F = B["root"] @ F
            B["foot" + sd] = F; A = on(F, V(0, .015, s.ankle)); d = A - H; L = np.linalg.norm(d); t, q = s.thigh, s.shin; L2 = min(L, t + q - .002); a = (t * t - q * q + L2 * L2) / (2 * L2); h = math.sqrt(max(t * t - a * a, 0)); dn = d / L; fw = B["hips"][:3, :3] @ V(0, -1, 0) + V(sg * g("knees", .06), 0, 0); fw -= dn * (fw @ dn); fw /= np.linalg.norm(fw); J["leg" + sd] = (H, H + dn * a * (L / L2) + fw * h, A)
            sw, out, bend, turn = g("arm" + sd, (0, 8, 12, 0)); S0 = V(sg * (s.shoulder[0] - .020), .0, s.shoulder[1] - .034); Ra = rot(0, 0, 0) @ np.array(Matrix.Rotation(rad(-sg * out), 3, "Y")) @ np.array(Matrix.Rotation(rad(-sw), 3, "X")); Rf = Ra @ np.array(Matrix.Rotation(rad(-sg * turn), 3, "Z")) @ np.array(Matrix.Rotation(rad(-bend), 3, "X"))
            C = B["chest"]; E = S0 + Ra @ V(0, 0, -s.upper); W = E + Rf @ V(0, 0, -s.fore); J["arm" + sd] = (on(C, S0), on(C, E), on(C, W)); B["hand" + sd] = C @ M4(Rf, W) @ M4(np.array(Matrix.Rotation(rad(-sg * 78), 3, "Z")))
        return B, J
    def pose(s, p):
        B, J = s.bones(p); s.B, s.J = B, J
        for o, b in s.parts: o.matrix_local = Matrix(B[b].tolist())
        for o, which, sd, v, rr, sq, k in s.tubes:
            a, b, c = J[which + sd]; l1, l2 = np.linalg.norm(b - a), np.linalg.norm(c - b); t = v * (l1 + l2); r = min(l1, l2) * .55; d1, d2 = (b - a) / l1, (c - b) / l2; P = np.empty((len(v), 3)); T = np.empty((len(v), 3))
            for i, q in enumerate(t):
                x = q - l1
                if x < -r: P[i], T[i] = a + d1 * q, d1
                elif x > r: P[i], T[i] = b + d2 * x, d2
                else: w = (x + r) / (2 * r); P[i] = (1 - w) ** 2 * (b - d1 * r) + 2 * w * (1 - w) * b + w * w * (b + d2 * r); T[i] = d1 * (1 - w) + d2 * w
            T /= np.linalg.norm(T, axis=1)[:, None]; ref = (B["hips"] if which == "leg" else B["chest"])[:3, :3] @ V(1, 0, 0); X = ref - T * (T @ ref)[:, None]; X /= np.linalg.norm(X, axis=1)[:, None]; Y = np.cross(T, X); an = np.arange(k) * math.tau / k
            co = P[:, None] + rr[:, None, None] * (np.cos(an)[None, :, None] * X[:, None] * sq + np.sin(an)[None, :, None] * -Y[:, None]); o.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); o.data.update()
        for o, v, sway, bone, slit in s.skirts:
            C, H = B[bone], B["hips"]; top, bot = v[..., 2].max(), v[..., 2].min(); w = np.clip((s.hip + .06 - v[..., 2]) / .28, 0, 1)[..., None]; q = v.reshape(-1, 3) @ C[:3, :3].T + C[:3, 3]; q = q.reshape(v.shape); move = np.zeros_like(q)
            for sd, sg in (("L", 1), ("R", -1)):                      # each side follows the leg under it
                a, b, c = J["leg" + sd]; zz = np.clip((a[2] - q[..., 2]) / max(a[2] - c[2], .05), 0, 1); leg = (np.where(zz < .5, a[1] + (b[1] - a[1]) * zz * 2, b[1] + (c[1] - b[1]) * (zz - .5) * 2)); near = .5 + .5 * np.tanh(sg * v[..., 0] / .07); front = v[..., 1] - 0; push = np.where(leg < 0, np.clip(-front / .10, 0, 1), np.clip(front / .10, 0, 1)); move[..., 1] += near * leg * push * sway * 1.05
            q = q + move * w; o.data.vertices.foreach_set("co", q.astype(np.float32).ravel()); o.data.update()

# ---------------------------------------------------------------- head and face
class Head:
    """an egg of a head with a soft jaw; everything on the face is placed on its surface"""
    def __init__(s, fig, c, w=.165, d=.165, h=.185, jaw=.80, tone="#d9a27c", ear=.036):
        s.f, s.c, s.w, s.d, s.h = fig, V(*c), w, d, h; s.tone = tone; s.skull = ball(s.c + V(0, .006, .012), (w, d, h * .95)); s.sdf = melt(.05, s.skull, ball(s.c + V(0, -.018, -h * .36), (w * jaw, d * .80, h * .60))); m = skin(tone); ears = [ball(s.c + V(g * w * .99, .012, -.028), (ear * .50, ear * .8, ear), rot(0, g * 8, g * -18)) for g in (1, -1)] if ear else []
        nose = s.at(0, -.035); s.nose = ball(nose[0] + nose[1] * .004, (.017, .016, .014)); f = melt(.012, s.sdf, s.nose, *ears); f = melt(.03, f, rope([(0, .012, fig.neck - .07), (0, .008, s.c[2] - h * .5)], [w * .36, w * .34])); lo = s.c - V(w + .06, d + .06, h + .18); fig.add("head", solid("head", f, lo, s.c + V(w + .06, d + .05, h + .04), m))
    def at(s, az, z, off=0.0):
        """the point of the face at an angle from the middle (degrees, + = its left) and a height from the head's centre"""
        u = V(math.sin(rad(az)), -math.cos(rad(az)), 0); a, b = 0.0, .4; q = s.c + V(0, 0, z)
        for _ in range(30): t = (a + b) / 2; a, b = (t, b) if s.sdf((q + u * t)[None])[0] < 0 else (a, t)
        p = q + u * a; e = 1e-3; n = np.array([s.sdf((p + d)[None])[0] - s.sdf((p - d)[None])[0] for d in np.eye(3) * e]); n /= np.linalg.norm(n); return p + n * off, n
    def dome(s, az, el, off=0.0):
        """a point above the scalp: az as in at(), el = 90 at the crown"""
        a, e = rad(az), rad(el); u = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)); return s.c + V(0, .006, .012) + u / np.linalg.norm(u / V(s.w, s.d, s.h * .95)) + u * off
    def eyes(s, az=25, z=-.012, size=1.0, col="#1c1518", shut=False):
        for g in (1, -1):
            if shut: s.line([(g * (az + k), z - .008 - .010 * (1 - (k / 9) ** 2)) for k in (-9, -5, 0, 5, 9)], .0042, col); continue
            p, n = s.at(g * az, z); q = np.array(Vector(-n).to_track_quat("Y", "Z").to_matrix()); s.f.add("head", solid("eye", ball(p - n * .002, V(.0145, .0075, .0215) * size, q), p - .04, p + .04, paint(col, .22), .0022)); h = p + n * .0052 * size + q @ V(-.0045, 0, .0085) * size; s.f.add("head", solid("glint", ball(h, .0042 * size), h - .01, h + .01, paint("#ffffff", .4), .0014))
    def line(s, pts, r, col, off=.0005):
        P = [s.at(a, z, off)[0] for a, z in pts]; t = PchipInterpolator(range(len(P)), np.array(P))(np.linspace(0, len(P) - 1, 14)); e = r if hasattr(r, "__len__") else [r * .75] + [r] * 12 + [r * .75]; s.f.add("head", solid("line", rope(t, e), t.min(0) - .02, t.max(0) + .02, paint(col, .6), .0026))
    def brows(s, col, az=26, z=.040, wide=9, tilt=0.0, r=.0062):
        """short, high and a little raised in the middle: seen from above, low brows look cross"""
        z += .012; tilt -= .0045
        for g in (1, -1): s.line([(g * (az - wide), z - .004 - tilt), (g * az, z + .005), (g * (az + wide), z - .004 + tilt)], [r * (1.1 - .5 * i / 13) for i in range(14)], col, .002)
    def smile(s, z=-.082, wide=13, up=.012, col="#6b2f2a", r=.0042, side=0.0): s.line([(k * wide + side, z + up * k * k) for k in (-1, -.5, 0, .5, 1)], r, col)

# ---------------------------------------------------------------- hands and shoes
def hands(fig, tone, size=1.0, cuff=0, pose="soft"):
    """a rounded mitten of a hand with a thumb and three soft grooves; built hanging down from the wrist, palm inwards"""
    for sd, g in (("L", 1), ("R", -1)):
        k = size; fingers = [rope([(x * k, -.002 * k, -.052 * k), (x * k * 1.02, -.012 * k, -.082 * k), (x * k * .95, -.028 * k, (-.100 + abs(x + .003) * .35) * k)], [.0145 * k, .0142 * k, .0125 * k]) for x in (-.027, -.009, .009, .027)]
        f = melt(.010, ball((0, 0, -.036 * k), (.037 * k, .022 * k, .042 * k)), rope([(0, 0, .03), (0, 0, -.02 * k)], [.021 * k, .023 * k]), *fingers); f = melt(.012, f, rope([(g * .024 * k, -.004 * k, -.022 * k), (g * .044 * k, -.016 * k, -.044 * k), (g * .042 * k, -.026 * k, -.062 * k)], [.016 * k, .0145 * k, .013 * k]))
        fig.add("hand" + sd, solid("hand", f, V(-.08, -.07, -.14) * k, V(.08, .05, .04) + V(0, 0, 0), skin(tone) if tone[0] == "#" else mat(tone), .0045))
def shoes(fig, upper, sole, length=.235, wide=.047, boot=0.0, toe=None, lace=None):
    L = length; w = wide
    for sd in "LR":
        a = fig.ankle; f = melt(.045, ball((0, -L * .36, .040), (w, L * .26, .040)), ball((0, L * .02, .048), (w * .88, L * .24, .046)), rope([(0, .012, .05), (0, .015, a + .012 + boot)], [w * .78, w * .84 if boot else w * .74])); f = cut(f, plane((0, 0, .020), (0, 0, 1)), .004); lo, hi = V(-w - .03, -L * .72, -.01), V(w + .03, L * .38, a + boot + .09); f = cut(f, grow(ball((0, .014, a + boot + .058), (w * .72, w * .74, .05)), 0), .008); fig.add("foot" + sd, solid("shoe", f, lo, hi, upper, .005))
        base = melt(.05, ball((0, -L * .36, 0), (w * 1.10, L * .285, .2)), ball((0, L * .03, 0), (w * .98, L * .255, .2))); slab = lambda p: np.maximum(np.maximum(base(p), p[:, 2] - .026), -p[:, 2]); fig.add("foot" + sd, solid("sole", grow(slab, .002), lo - .01, V(w + .04, L * .42, .04), sole, .005))
        if toe: fig.add("foot" + sd, solid("toe", cut(grow(ball((0, -L * .37, .040), (w, L * .26, .040)), .003), plane((0, -L * .44, .03), (0, -1, -.3)), .004), lo, hi, toe, .005))
        if lace:
            for i in range(3): y = -L * (.22 - .075 * i); z = .078 + .010 * i; fig.add("foot" + sd, solid("lace", rope([(-w * .5, y, z - .010), (0, y - .004, z + .003), (w * .5, y, z - .010)], .0055), (-w, y - .03, z - .04), (w, y + .03, z + .03), lace, .004))

# ---------------------------------------------------------------- camera
def frame(fig, turn, elev, extra=.0):
    """the picture plane's axes for a camera at a height angle (90 = straight above), and the figure's box in it"""
    e = rad(elev); right, up, back = V(1, 0, 0), V(0, math.sin(e), math.cos(e)), V(0, -math.cos(e), math.sin(e)); fig.root.rotation_euler = (0, 0, rad(turn)); bpy.context.view_layer.update(); lo, hi = V(9, 9), V(-9, -9)
    for o in fig.root.children_recursive:
        if o.type != "MESH" or o.hide_render: continue
        n = len(o.data.vertices); q = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", q); q = q.reshape(-1, 3); m = np.array(o.matrix_world); q = q @ m[:3, :3].T + m[:3, 3]; a = np.stack([q @ right, q @ up], 1); lo, hi = np.minimum(lo, a.min(0)), np.maximum(hi, a.max(0))
    return right, up, back, lo - extra, hi + extra
def snap(fig, name, turn, elev, ppm, samples=48, over=2, pad=.05, crop=None):
    """photograph the figure, cropped to it. Gives linear rgba at ppm * over pixels per metre and where 0, 0, 0 is (from the top left, in metres)"""
    *axes, lo, hi = frame(fig, turn, elev, pad); lo, hi = (np.array(crop[0]), np.array(crop[1])) if crop else (lo, hi); return shot(name, axes, elev, lo, hi, ppm, samples, over)
def snap_row(fig, name, views, elev, ppm, samples=48, over=2, gap=1.5, box_=((-.72, -.66), (.72, 1.42))):
    """one pose seen from many sides in a single render: views = [(pose, turn)], where the poses differ only in the head. The meshes are shared, so this costs little more than one picture"""
    fig.root.rotation_euler = (0, 0, 0); made = []; fig.pose(views[0][0]); solo = [o for o, *_ in fig.tubes] + [o for o, *_ in fig.skirts]; mine = [o for o, _ in fig.parts] + solo
    for i, (p, turn) in enumerate(views):
        B, _ = fig.bones(p); put = M4(rot(0, 0, turn), (i * gap, 0, 0))
        for o, m in [(o, put @ B[b]) for o, b in fig.parts] + [(o, put) for o in solo]: c = bpy.data.objects.new("copy", o.data); bpy.context.scene.collection.objects.link(c); c.matrix_world = Matrix(m.tolist()); c.visible_shadow = o.visible_shadow; made.append(c)
    for o in mine: o.hide_render = True
    lo, hi = V(*box_[0]), V(*box_[1]); a, at = shot(name, frame(fig, 0, elev)[:3], elev, lo, V(hi[0] + gap * (len(views) - 1), hi[1]), ppm, samples, over); q = ppm * over; w = int(round((hi[0] - lo[0]) * q / 4)) * 4
    for o in made: bpy.data.objects.remove(o)
    for o in mine: o.hide_render = False
    return [a[:, int(round(i * gap * q)):int(round(i * gap * q)) + w] for i in range(len(views))], at
def shot(name, axes, elev, lo, hi, ppm, samples, over, bounces=3):
    sc = bpy.context.scene; right, up, back = axes; q = ppm * over; w, h = [int(math.ceil((hi - lo)[i] * ppm / 2) * 2) * over for i in (0, 1)]; hi = V(lo[0] + w / q, hi[1]); lo = V(lo[0], hi[1] - h / q); mid = (lo + hi) / 2
    c = bpy.data.cameras.new("cam"); c.type = "ORTHO"; c.sensor_fit = "HORIZONTAL"; c.ortho_scale = w / q; c.clip_end = 60; o = link("cam", c); o.location = Vector(right * mid[0] + up * mid[1] + back * 12); o.rotation_euler = (rad(90 - elev), 0, 0); sc.camera = o
    r = sc.render; r.engine = "CYCLES"; r.threads_mode = "FIXED"; r.threads = int(os.environ.get("THREADS", 2)); r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.film_transparent = True; r.use_persistent_data = True; k = sc.cycles; k.device = "CPU"; k.samples = samples; k.use_adaptive_sampling = True; k.adaptive_threshold = .02
    k.use_denoising = True; k.denoiser = "OPENIMAGEDENOISE"; k.sample_clamp_indirect = 4; k.max_bounces = bounces; k.transparent_max_bounces = 6; k.caustics_reflective = k.caustics_refractive = False; k.seed = 3; s = r.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGBA"; s.color_depth = "32"; sc.view_settings.view_transform = "Raw"
    os.makedirs(CACHE, exist_ok=True); r.filepath = os.path.join(CACHE, name + ".exr"); bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o); bpy.data.cameras.remove(c); im = bpy.data.images.load(r.filepath, check_existing=False); W_, H_ = im.size; a = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(H_, W_, 4)[::-1].copy(), (-lo[0], hi[1])
