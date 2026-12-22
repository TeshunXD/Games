"""The people of the drive home, made like Marcus and Walt in walkers.py: one dressed body each, bent into every pose they need.
Run: python render/cast.py who ... [preview]      who = marcus ray lot1 lot2 lot3 cop1 cop2 mover; writes gen/map/c_*.webp and their lines in gen/map/cast.json"""
from walkers import *
from PIL import ImageDraw
JSON = os.path.join(MAP, "cast.json"); WIDE = 2.3                          # metres of ground per render; every picture is cropped to the person afterwards
FEET = .12                                                              # the ground point between the feet lies this far below the middle of the render, as in walkers.py
N = "macrodetails/universal-male-young-"; H = "macrodetails/height/male-young-"
ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)

def note(name, g, ax, ay, scale=2, quality=84):
    """crop to what is there, save, and remember size and anchor (stage units from the top left corner)"""
    ys, xs = np.where(g[..., 3] > 3); a, b, c, d = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; g = np.ascontiguousarray(g[c:d, a:b]); INDEX[name] = [round((b - a) / scale, 2), round((d - c) / scale, 2), round(ax / scale - a / scale, 2), round(ay / scale - c / scale, 2)]; return save(g, name, quality=quality)
INDEX = {}
def write_index():
    """merge this run's pictures into cast.json"""
    old = json.load(open(JSON)) if os.path.exists(JSON) else {}; old.update(INDEX); json.dump(dict(sorted(old.items())), open(JSON, "w"), indent=0)

# ------------------------------------------------------------------ clothes
def cut_xyz(n): q = n("ShaderNodeSeparateXYZ", Vector=n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]); return [q.outputs[k] for k in "XYZ"]
def soft_body(name, pts, m, r=1.0):
    """a rounded lump made of overlapping balls (x, y, z, rx, ry, rz), fused into one skin"""
    bm = bmesh.new()
    for x, y, z, a, b, c in pts:
        for v in bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1)["verts"]: v.co = Vector((x + v.co.x * a, y + v.co.y * b, z + v.co.z * c))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(name, me, m); q = o.modifiers.new("r", "REMESH"); q.mode = "VOXEL"; q.voxel_size = .010; q = o.modifiers.new("s", "SMOOTH"); q.iterations = 6; q.factor = .5; return bake(o)
def scarf(p, v, m, rows=3, r=.024, spread=1.0):
    c = v[p.where("neck")][:, :3].mean(0); out = []
    for k in range(rows):
        o = tube([(c[0] + (.090 + .008 * spread) * math.cos(a) * (1 + .05 * k), c[1] + .096 * spread * math.sin(a), c[2] - .016 + .022 * k + .01 * math.sin(a * 2 + k)) for a in [math.tau * i / 20 for i in range(21)]], r, m); o.data.use_fill_caps = True
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = link("scarfm", me); bpy.data.objects.remove(o); me.shade_smooth(); out.append(q)
    return out
def quilted(name, col, seam):
    """down jacket: stitched rows with the shell pulled in at every seam, a little grime"""
    def f(n):
        w = n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", n("ShaderNodeAttribute", {"attribute_name": "row"}).outputs["Fac"], math.pi))); line = n.ramp(w, [(.0, 1.0), (.30, 0.0)]); worn = n.ramp(n.noise(7, 8, .7), [(.42, 0.0), (.74, .5)]); c = n.mix(worn, col, seam); c = n.mix(n.math("MULTIPLY", line, .82), c, seam)
        return n.bsdf(Base_Color=c, Roughness=.48, Sheen_Weight=.15, Normal=n.bump(n.math("ADD", n.noise(30, 6, .65), n.math("MULTIPLY", n.noise(90, 4), .3)), .55, .006))
    return mat(name, f)
def puff(o, p, step, amount):
    """push the rows of a down jacket out between their seams; rows run round the body and round each sleeve"""
    me = o.data; n = len(me.vertices); g = lambda a, k: (lambda b: (a(k, b), b.reshape(-1, 3))[1])(np.empty(n * 3)); co, nr = g(me.vertices.foreach_get, "co"), g(me.vertices.foreach_get, "normal"); row = (p.neck + .02 - co[:, 2]) / step
    for sd, sg in (("L", 1), ("R", -1)): a, b = p.joint["upperarm01.%s____head" % sd], p.joint["wrist.%s____head" % sd]; u = (b - a) / np.linalg.norm(b - a); along = ((co - a) @ u + p.neck + .02 - a[2]) / step; k = ramp(co[:, 0] * sg, .15, .23); row = row * (1 - k) + along * k
    at = me.attributes.new("row", "FLOAT", "POINT"); at.data.foreach_set("value", row.astype(np.float32)); me.vertices.foreach_set("co", (co + nr * (np.abs(np.sin(row * math.pi)) ** .55 * amount)[:, None]).ravel()); me.update(); return o
def cloth(name, col, dark, fold=1.0, scale=11):
    """heavy cloth with real folds in it: creases run mostly down the body and hold the dirt"""
    def f(n):
        at = n("ShaderNodeAttribute", {"attribute_name": "cut"}).outputs["Vector"]; w = n.noise(1, 4, .55, n.stretch(scale, scale, scale * .45, at), .6); crease = n.math("SUBTRACT", 1, n.math("ABSOLUTE", n.math("MULTIPLY", n.math("SUBTRACT", w, .5), 7)), True); c = n.mix(n.ramp(n.noise(6, 8, .7), [(.40, 0.0), (.74, .5)]), col, dark); c = n.mix(n.math("MULTIPLY", crease, .55 * fold), c, dark)
        return n.bsdf(Base_Color=c, Roughness=.88, Sheen_Weight=.15, Normal=n.bump(n.math("ADD", n.math("MULTIPLY", crease, -1.6), n.noise(70, 4)), .75 * fold, .012))
    return mat(name, f)
def denim(name, col, pale): return mat(name, lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(6, 7, .65), [(.38, 0.0), (.70, .8)]), col, pale), Roughness=.9, Normal=n.bump(n.noise(80, 4), .4, .003)))
def fleece(name, col, dark): return mat(name, lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(55, 4, .7), [(.40, 0.0), (.66, 1.0)]), dark, col), Roughness=1, Sheen_Weight=.5, Normal=n.bump(n.noise(60, 5, .7), 1.0, .012)))
def beanie(name, col, dark, p, ribs=30, roll=None):
    """knit cap with ribs running up to the crown and, seen from above, a paler rolled cuff round it"""
    back = p.joint["head____head"][1]; top = p.rest[:13380, 2].max()
    def f(n):
        x, y, z = cut_xyz(n); rib = n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", n.math("ARCTAN2", x, n.math("SUBTRACT", y, back + .02)), ribs / 2))); c = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", 1, rib), .75), col, dark)
        if roll: c = n.mix(n.math("MULTIPLY", n.ramp(n.math("SUBTRACT", top - .062, z), [(.0, 0.0), (.008, 1.0)]), n.math("ADD", .35, n.math("MULTIPLY", rib, .65))), c, roll)
        return n.bsdf(Base_Color=c, Roughness=.95, Sheen_Weight=.3, Normal=n.bump(rib, .8, .006))
    return mat(name, f)
def on_head(p, v, name, m, low=.045, thick=.011, more=.013):
    brow = p.joint["eye.L____head"][2] + low; r = p.rest; hd = p.where("head", "temporalis", "oculi", "levator") & (r[:, 2] > brow - .012); return dress_up(shell(p, hd, name, m, lambda c: thick + more * ramp(c[:, 2], brow, brow + .08), "body", v, 1), .008, 1, .003), v[hd], brow
def peak(h, m, wide=.088, long=.062, name="peak"):
    fy, cz, cx = h[:, 1].min(), h[:, 2].min() + .02, h[:, 0].mean(); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=12, radius=1); me = bpy.data.meshes.new(name)
    for q in bm.verts: q.co = Vector((cx + q.co.x * wide, fy + .004 + q.co.y * long, cz + .012 + q.co.z * .009 + min(0, q.co.y) * .016))
    bm.to_mesh(me); bm.free(); me.shade_smooth(); return link(name, me, m)

class Cast(Person):
    """a body with the measures every outfit needs"""
    def __init__(s, shape, pose=STAND):
        super().__init__(shape, dict(pose)); s.v = s.posed(); s.crotch = s.joint["upperleg01.L____head"][2] - .02; s.neck = s.joint["neck01____head"][2]; s.wrist = abs(s.joint["wrist.L____head"][0]); s.parts = []
    def wear(s, o):
        """a garment cut on the body with its arms out follows it down to STAND, so a sleeve never sticks to the chest"""
        me = o.data; n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); Person._cut(me, co)
        if not hasattr(s, "tree_"): s.tree_ = KDTree(13380); [s.tree_.insert(q, i) for i, q in enumerate(s.rest[:13380])]; s.tree_.balance(); s.B = s.skinning(1.0).copy()
        near = [s.tree_.find_n(q, 5) for q in co]; w = np.array([[1 / (d + .006) ** 2 for _, _, d in nb] for nb in near]); w /= w.sum(1, keepdims=True); B = (s.B[np.array([[i for _, i, _ in nb] for nb in near])] * w[:, :, None, None]).sum(1); me.vertices.foreach_set("co", np.einsum("nij,nj->ni", B, np.concatenate([co, np.ones((n, 1))], 1))[:, :3].ravel()); me.update(); o["worn"] = 1; return o
    def legs(s, m, bag=.012, hem=.018): r = s.rest; s.parts.append(dress_up(s.wear(shell(s, (r[:, 2] < s.crotch + .11) & (r[:, 2] > .06), "trousers", m, lambda c: bag + hem * ramp(c[:, 2], .6, .15))), .004, 1, .014))
    def coat(s, m, thick=.036, hem=-.03, arms=1.0, wrinkle=.012, name="coat", collar=.05, rows=None, flare=.012, up=0, wide=0):
        r = s.rest; keep = (r[:, 2] > s.crotch + hem) & (r[:, 2] < s.neck + collar) & (np.abs(r[:, 0]) < (wide or s.wrist * arms + .01)); o = shell(s, keep, name, m, lambda c: thick + flare * ramp(c[:, 2], 1.3, .9) - .25 * thick * ramp(np.abs(c[:, 0]), .2, .3) + up * ramp(c[:, 2], s.neck - .06, s.neck + .02), sub=2 if rows else 1)
        if rows: puff(o, s, *rows)
        s.parts.append(dress_up(s.wear(o), .010, 1, wrinkle)); return o
    def skin(s, m): s.parts.append(s.mesh("body", "body", m, None, s.v, 1))
    def gloves(s, m): r = s.rest; s.parts.append(dress_up(shell(s, s.where("finger", "metacarpal", "wrist") | (s.where("lowerarm02") & (np.abs(r[:, 0]) > s.wrist - .05)), "gloves", m, .005, "body", s.v, 1), .003, 1))
    def shoes(s, m): s.parts += boots(s, m, s.v)
    def at_neck(s): return s.v[s.where("neck")][:, :3].mean(0)

# ------------------------------------------------------------------ who they are
def ray():
    """Ray Vale, thirty-one: maroon down jacket with a slack seam or two, grey hood out over the collar, dark beanie, washed jeans, white trainers"""
    p = Cast({N + "averagemuscle-minweight": .75, N + "averagemuscle-averageweight": .25, "macrodetails/african-male-young": 1, H + "averagemuscle-averageweight-maxheight": .1})
    p.legs(denim("jeans", "#3d5472", "#6f87a4"), .010, .012); p.coat(quilted("puffer", "#520f1b", "#170306"), .034, .045, rows=(.082, .020), wrinkle=.006); c = p.at_neck(); g = fabric("hoodie", "#74787e", .95, 300, .3, .35, "#3c3f45")
    p.parts.append(soft_body("hood", [(c[0] + .100 * math.sin(a), c[1] + .018 + .088 * math.cos(a), c[2] - .012 + .018 * math.cos(a), .044 + .016 * math.cos(a / 2), .042 + .020 * math.cos(a / 2), .034) for a in [math.radians(d) for d in range(-126, 127, 18)]] + [(c[0], c[1] + .128, c[2] - .030, .072, .046, .036)], g))
    p.skin(skin("ray", "#7a4c35")); p.parts.append(on_head(p, p.v, "cap", beanie("raycap", "#14161d", "#040406", p, 34, "#232735"), .040, .010, .016)[0]); p.shoes(plain("trainer", "#d9d8d2", .5)); return p
YELLOW = lambda: fabric("lot yellow", "#b07d10", .95, 260, .4, .3, "#4f3605")   # the one thing the men of Lot 40 share: a scarf in parking-lot paint yellow
def lot1():
    """the big one: black down parka to the thigh, tan fur on the hood, black beanie"""
    p = Cast({N + "maxmuscle-maxweight": .85, N + "averagemuscle-maxweight": .15, "macrodetails/african-male-young": .5, "macrodetails/caucasian-male-young": .5, H + "maxmuscle-maxweight-maxheight": .35}); p.legs(cloth("track", "#222328", "#08080a", .8), .014, .016)
    p.coat(quilted("parka", "#2b2d34", "#060709"), .046, -.10, rows=(.125, .020), wrinkle=.008, flare=.020); c = p.at_neck(); fur = fleece("fur", "#b08c5c", "#4c3820")
    p.parts.append(soft_body("hood", [(c[0], c[1] + .150, c[2] - .030, .115, .062, .045), (c[0] - .07, c[1] + .120, c[2] - .02, .062, .055, .04), (c[0] + .07, c[1] + .120, c[2] - .02, .062, .055, .04)], bpy.data.materials["parka"])); p.parts.append(soft_body("fur", [(c[0] + .148 * math.sin(a), c[1] + .080 + .122 * math.cos(a), c[2] + .006, .030, .030, .026) for a in [math.radians(d) for d in range(-122, 123, 11)]], fur))
    p.parts += scarf(p, p.v, YELLOW(), 3, .026); p.skin(skin("lot1", "#8a5a3e")); p.parts.append(on_head(p, p.v, "cap", beanie("lot1cap", "#17181c", "#050506", p, 26), .042, .010, .012)[0]); p.shoes(plain("boot", "#1b1712", .5)); return p
def lot2():
    """tall and thin: olive down waistcoat over a grey sweatshirt, hood pulled up"""
    p = Cast({N + "averagemuscle-minweight": .6, N + "minmuscle-averageweight": .4, "macrodetails/caucasian-male-young": 1, H + "averagemuscle-minweight-maxheight": .8}); p.legs(cloth("black jeans", "#25272d", "#0c0d10", .8), .008, .010); grey = cloth("sweat", "#54565a", "#1d1e22", .9, 13); p.coat(grey, .022, .02, wrinkle=.014, collar=.03, name="sweatshirt"); r = p.rest; p.coat(quilted("gilet", "#3c3f22", "#0e0f07"), .040, .03, arms=.0, rows=(.105, .020), wrinkle=.006, collar=.045, wide=.205)
    e = p.joint["eye.L____head"]; front = r[:13380][p.where("head")[:13380]][:, 1].min(); hood = p.where("head", "temporalis", "neck", "oculi", "levator") & (r[:, 1] > front + .030 + .35 * np.maximum(0, e[2] + .05 - r[:, 2])) & (r[:, 2] > p.neck + .015)
    p.parts.append(dress_up(shell(p, hood, "hoodup", cloth("hoodup", "#54565a", "#26272b", .35, 9), lambda c: .020 + .024 * ramp(c[:, 1], front + .02, front + .16) - .005 * np.exp(-(c[:, 0] / .010) ** 2) + .012 * ramp(c[:, 1], front + .07, front + .03), "body", p.v, 1), .012, 1, .007)); p.parts += scarf(p, p.v, YELLOW(), 3, .025, 1.12); p.skin(skin("lot2", "#c39a80", "#8a4f3f")); p.shoes(plain("sneaker", "#3a3b40", .5)); return p
def lot3():
    """short and wide: washed denim jacket with a sheepskin collar, shaved head"""
    p = Cast({N + "maxmuscle-averageweight": .7, N + "averagemuscle-maxweight": .3, "macrodetails/african-male-young": .8, "macrodetails/caucasian-male-young": .2, H + "maxmuscle-averageweight-minheight": .55}); p.legs(cloth("khaki", "#53482f", "#1d180e", .8), .014, .012); p.coat(denim("trucker", "#2c3a4a", "#67788a"), .034, .06, wrinkle=.014); c = p.at_neck(); wool = fleece("sheepskin", "#b3a686", "#5f5439")
    p.parts.append(soft_body("collar", [(c[0] + .135 * math.sin(a), c[1] + .012 + .108 * math.cos(a), c[2] - .028 + .020 * math.cos(a), .046, .044, .026) for a in [math.radians(d) for d in range(-150, 151, 15)]], wool)); p.parts += scarf(p, p.v, YELLOW(), 2, .022, .96); brow = p.joint["eye.L____head"][2] + .052; back = p.joint["head____head"][1]
    def scalp(n):
        x, y, z = cut_xyz(n); hair = n.ramp(n.math("ADD", n.math("SUBTRACT", z, brow), n.math("MULTIPLY", n.math("SUBTRACT", n.noise(40, 4), .5), .012)), [(.0, 0.0), (.016, 1.0)]); return n.bsdf(Base_Color=n.mix(n.math("MULTIPLY", hair, n.math("ADD", .62, n.math("MULTIPLY", n.noise(420, 3), .3))), n.mix(n.noise(7, 8), "#6e4530", "#4a2a1c"), "#140d0b"), Roughness=.42)
    p.skin(mat("lot3", scalp)); p.shoes(plain("boot", "#2a1d12", .5)); return p
def badge_text(words, w, h, name):
    """white on black, from the game's own letters, as a mask for the reflective patch on a back"""
    f = json.load(open(os.path.join(HERE, "..", "gen", "fonts", "label.json"), encoding="utf-8")); K = 4; im = Image.new("L", (w * K, h * K), 0); d = ImageDraw.Draw(im); cap = 700 / 1000 * f["upm"]; adv = sum(f["glyphs"][c][0] for c in words) + (len(words) - 1) * 40; k = min(w * K * .94 / adv, h * K * .86 / cap); x = (w * K - adv * k) / 2; y = h * K / 2 + cap * k / 2
    for c in words:
        polys = []
        for ct in _contours(f["glyphs"][c][1]):
            pts = []
            for (a, b) in zip(ct, ct[1:] + ct[:1]):
                for t in range(8): t /= 8; pts.append(tuple(sum(q * w_ for q, w_ in zip(z_, ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3))) for z_ in zip(a[1], a[2], b[0], b[1])))
            polys.append([(x + u * k, y - v * k) for u, v in pts])
        for q in polys: m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon(q, fill=255); im = Image.fromarray(np.asarray(im) ^ np.asarray(m))
        x += (f["glyphs"][c][0] + 40) * k
    path = os.path.join(CACHE, name + ".png"); im.resize((w, h), Image.LANCZOS).save(path); return path
from kit3d import _contours
def uniform(p, woman):
    """Port Solana police winter jacket: navy, PSPD across the shoulders in reflective letters, a reflective band round chest and arms"""
    path = badge_text("PSPD", 512, 170, "pspd"); back = p.v[p.where("spine01", "spine02")][:, 1].max(); zt = p.neck + (-.006 if woman else .012); tape_z = p.crotch + .30
    def f(n):
        x, y, z = cut_xyz(n); inside = lambda v, a, b: n.math("MULTIPLY", n.math("GREATER_THAN", v, a), n.math("LESS_THAN", v, b)); behind = n.math("GREATER_THAN", y, p.joint["neck01____head"][1] + .005)
        im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = "Non-Color"; d = n.math("ADD", n.math("SUBTRACT", zt, z), 0); uv = n("ShaderNodeCombineXYZ", X=n.math("SUBTRACT", .5, n.math("DIVIDE", x, .36)), Y=n.math("SUBTRACT", 1, n.math("DIVIDE", d, .108)))          # letters run down the back from the collar
        t = n("ShaderNodeTexImage", {"image": im, "extension": "CLIP"}, Vector=uv).outputs[0]; text_ = n.math("MULTIPLY", t, behind); band = inside(z, tape_z, tape_z + .045); shine = n.math("MAXIMUM", text_, band); c = n.mix(n.ramp(n.noise(6, 8, .7), [(.4, 0.0), (.75, .5)]), "#1c2743", "#0a0d17")
        return n.bsdf(Base_Color=n.mix(shine, c, "#eef3f7"), Roughness=.7, Emission_Color=n.mix(shine, "#000000", "#dfe8f2"), Emission_Strength=n.math("MULTIPLY", shine, .22), Normal=n.bump(n.math("ADD", n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SUBTRACT", n.noise(1, 4, .55, n.stretch(11, 11, 5)), .5)), 9), n.noise(50, 5)), .6, .009))
    return mat("uniform", f)
def cop(woman):
    """winter jacket, belt with its pouches, eight-point cap; the sergeant is a woman with her hair pinned up under the cap, her partner a heavy man"""
    f = "macrodetails/universal-female-young-"; p = Cast({f + "averagemuscle-averageweight": 1, "macrodetails/african-female-young": .7, "macrodetails/caucasian-female-young": .3} if woman else {N + "averagemuscle-maxweight": .55, N + "maxmuscle-averageweight": .45, "macrodetails/caucasian-male-young": 1, H + "averagemuscle-maxweight-maxheight": .2}); navy = plain("cap band", "#0b0c11", .6)
    p.legs(cloth("uniform trousers", "#171d2d", "#07090f", .8), .010, .010); p.coat(uniform(p, woman), .036, .045, wrinkle=.012, collar=.04); c = p.at_neck(); wst = p.crotch + .10; bx = np.abs(p.v[(np.abs(p.v[:, 2] - wst) < .03) & (np.abs(p.v[:, 0]) < .26)][:, 0]).max() + .03
    p.parts.append(soft_body("collar", [(c[0] + .092 * math.sin(a), c[1] + .006 + .092 * math.cos(a), c[2] - .012 + .012 * math.cos(a), .030, .030, .030) for a in [math.radians(d) for d in range(-150, 151, 15)]], fleece("cop collar", "#3a3f4c", "#14161c")))
    b = Batch("kit"); blk = plain("kit black", "#0e0e10", .4); b.box(-bx - .026, -.05, wst - .12, -bx + .02, .07, wst + .05, blk); b.box(bx - .02, -.07, wst - .06, bx + .022, .05, wst + .04, blk); kit = [bake(o) for o in b.done(.006)]; [p.wear(o) for o in kit]; p.parts += kit
    p.skin(skin("cop%d" % woman, "#7d523a" if woman else "#c69c84", "#4d2a1e" if woman else "#94543f")); r = p.rest; brow = p.joint["eye.L____head"][2] + .045; cap, h, _ = on_head(p, p.v, "cap", navy, .045, .012, .004); p.parts.append(cap); m = h.mean(0); top = h[:, 2].max(); s = (h[:, 0].max() - h[:, 0].min()) / 2; bm = bmesh.new(); K = 48; rings = []
    for k, (q, z) in enumerate(((1.06, -.030), (1.30, .004), (1.34, .018), (1.26, .030), (.65, .036))):                                             # the crown: a flat disc with eight soft corners
        rings.append([bm.verts.new((m[0] + s * q * (1 + (.045 if k else 0) * abs(math.cos(4 * a)) ** 1.5) * math.cos(a), m[1] + s * 1.14 * q * (1 + (.045 if k else 0) * abs(math.cos(4 * a)) ** 1.5) * math.sin(a), top + z + .012 * max(0, -math.sin(a)))) for a in [math.tau * i / K for i in range(K)]])
    for a, b_ in zip(rings, rings[1:]): [bm.faces.new((a[i], a[(i + 1) % K], b_[(i + 1) % K], b_[i])) for i in range(K)]
    bm.faces.new(rings[-1]); me = bpy.data.meshes.new("crown"); bm.to_mesh(me); bm.free(); me.shade_smooth(); p.parts.append(link("crown", me, cloth("cap top", "#1c2741", "#0a0e19", .5, 14))); p.parts.append(peak(h, plain("patent", "#08080b", .10), .098, .130)); b = Batch("badge"); fy = m[1] - s * 1.14 * 1.24; b.box(m[0] - .020, fy - .012, top + .012, m[0] + .020, fy + .020, top + .046, plain("badge", "#d9d3b4", .25, .9)); p.parts += b.done(.004)
    if woman: hx = h[:, 1].max(); p.parts.append(soft_body("bun", [(m[0], hx + .046, brow - .006, .050, .042, .044)], fabric("hair", "#1b1210", .6, 300, .3)))
    p.gloves(fabric("black glove", "#141416", .8, 500, .2)); p.shoes(plain("duty boot", "#0f0e0e", .35)); return p
def mover():
    """one of the marshal's men: canvas coverall with a pale yoke, ball cap, leather gloves"""
    p = Cast({N + "maxmuscle-averageweight": .5, N + "averagemuscle-averageweight": .5, "macrodetails/caucasian-male-young": .6, "macrodetails/asian-male-young": .4}); p.legs(cloth("coverall", "#46503f", "#171b14"), .016, .016)
    def f(n): x, y, z = cut_xyz(n); yoke = n.math("GREATER_THAN", z, p.neck - .085); c = n.mix(n.ramp(n.noise(6, 8, .7), [(.40, 0.0), (.74, .6)]), n.mix(yoke, "#46503f", "#8d8a78"), "#1d2119"); w = n.math("ABSOLUTE", n.math("SUBTRACT", n.noise(1, 4, .55, n.stretch(11, 11, 5)), .5)); return n.bsdf(Base_Color=c, Roughness=.9, Normal=n.bump(n.math("ADD", n.math("MULTIPLY", w, 9), n.noise(45, 5)), .7, .010))
    p.coat(mat("coverall top", f), .030, .0, wrinkle=.014, collar=.045); p.skin(skin("mover", "#bd9074", "#8a4f3f")); m = fabric("ballcap", "#28394a", .9, 400, .2, .4, "#0f161d"); o, h, _ = on_head(p, p.v, "cap", m, .045, .010, .006); p.parts += [o, peak(h, m, .078, .078)]; p.gloves(fabric("hide glove", "#8a6430", .8, 400, .2, .5)); p.shoes(plain("boot", "#2a1d12", .5)); return p

# ------------------------------------------------------------------ poses
class Actor(Doll):
    """a Doll that can also lay its hands somewhere and lie, kneel or tip over"""
    def __init__(s, p, parts=None): super().__init__(p, parts or p.parts); s.fingers = {k: v for k, v in p.pose.items() if "finger" in k}; s.start = {**STAND, **s.fingers}; p.pose = dict(s.start); s.props = []
    def solve(s, pose, hands=(), curl=()):
        """hands: arguments for Person.reach, places given on the ground and not on the body; curl: (side, degrees, thumb)"""
        p = s.p; keep = p.pose; p.pose = {**pose, **s.fingers}
        for c in curl: p.grip(*c)
        for side, at, fingers, palm, elbow in hands: M = p.frames()["root"]; back = M.inverted(); R3 = back.to_3x3(); [p.pose.pop(k + "." + side, None) for k in ("shoulder01", "lowerarm01", "lowerarm02", "wrist")]; s.quiet(p.reach, side, back @ Vector(at), R3 @ Vector(fingers), R3 @ Vector(palm), R3 @ Vector(elbow))
        out = p.pose; p.pose = keep; return out
    @staticmethod
    def quiet(f, *a):
        out = sys.stdout; sys.stdout = open(os.devnull, "w")
        try: return f(*a)
        finally: sys.stdout.close(); sys.stdout = out
def legs_of(t): return {k: v for k, v in walk(t).items() if "arm" not in k}
DOWN = lambda x: {"upperarm01.L": (24, 38 - x, 0), "lowerarm01.L": (-6, 0, 0), "upperarm01.R": (24, -38 + x, 0), "lowerarm01.R": (-6, 0, 0)}

def pistol(root, at, aim, up=(0, 0, 1)):
    """service-size pistol, drawn a little larger than life so it reads from this height; at = where the hands close round it"""
    b = Batch("pistol"); a = Vector(aim).normalized(); u = Vector(up); r = a.cross(u).normalized(); u = r.cross(a); q = Vector(at); k = 1.2; steel, dark, edge = plain("slide", "#24272c", .55, .2), plain("frame", "#121316", .5), plain("muzzle", "#050506", .3)
    b.beam(q + u * .055 * k - a * .030 * k, q + u * .055 * k + a * .135 * k, .036 * k, .030 * k, steel, u); b.beam(q + u * .055 * k + a * .135 * k, q + u * .055 * k + a * .146 * k, .020 * k, .020 * k, edge, u); b.beam(q + u * .032 * k - a * .02 * k, q + u * .032 * k + a * .12 * k, .024 * k, .020 * k, dark, u); b.beam(q + u * .03 * k, q - u * .055 * k - a * .02 * k, .028 * k, .045 * k, dark, a)
    b.beam(q + u * .073 * k + a * .112 * k, q + u * .073 * k + a * .126 * k, .008 * k, .010 * k, plain("sight", "#e8e6da", .4), u); return b.done(.003)
def paper(root, at, tilt=25):
    b = Batch("paper"); q = Vector(at); t = math.radians(tilt); f = Vector((0, -math.cos(t), -math.sin(t))); n = Vector((0, -math.sin(t), math.cos(t))); x = Vector((1, 0, 0)); w, h = .125, .165; pts = lambda k, a, b_, c, d: [q + x * u + f * v + n * k for u, v in ((a, c), (b_, c), (b_, d), (a, d))]; pw, ink, red = plain("sheet", "#f4f1e6", .7, Emission_Color="#f4f1e6", Emission_Strength=.12), plain("ink", "#3c3d44", .8), plain("stamp", "#9c2b22", .7)
    b.quad(pts(0, -w, w, -h, h), pw); b.quad(pts(.002, -.05, .05, .105, .128), ink)
    for i in range(6): b.quad(pts(.002, -.095, .095 - .03 * (i % 3), .070 - i * .030, .080 - i * .030), ink)
    b.quad(pts(.002, .045, .092, -.150, -.105), red); return b.done()
def load(kind, y=-.40):
    """what the marshal's man carries in both arms"""
    b = Batch("load"); blk, scr, rim = plain("tvshell", "#1b1c20", .45), plain("tvscreen", "#0a0d14", .08), plain("tvrim", "#50545c", .4, .5); card, tape, dark = plain("cardboard", "#5b452d", .85), plain("tape", "#a08a5c", .5), plain("slot", "#2a1c0f", .9)
    if kind == "tv":                                                                  # a flat screen tipped back against his chest, so its dark face shows from above
        t = math.radians(38); up_, out_ = Vector((0, math.sin(t + .35) , math.cos(t + .35))) , Vector((0, -math.cos(t + .35), math.sin(t + .35))); c = Vector((0, y - .07, 1.10)); X = Vector((1, 0, 0)); h = .29
        b.beam(c - X * .47, c + X * .47, .055, h * 2, blk, up_); b.beam(c - X * .45 - out_ * -.030 + up_ * .008, c + X * .45 + out_ * .030 + up_ * .008, .004, h * 2 - .045, scr, up_); b.beam(c - X * .06 + out_ * .031 - up_ * (h - .012), c + X * .06 + out_ * .031 - up_ * (h - .012), .004, .008, rim, up_); b.beam(c + X * .30 + out_ * .033 + up_ * (h - .09), c + X * .42 + out_ * .033 + up_ * (h - .09), .002, .075, plain("tag", "#e9e2cf", .8), up_)
    else:
        y -= .05; b.box(-.27, y - .20, .88, .27, y + .20, 1.24, card); b.box(-.27, y - .035, 1.238, .27, y + .035, 1.246, tape); b.box(-.272, y - .204, 1.10, .272, y + .204, 1.112, dark); [b.box(s * .273, y - .05, 1.13, s * .266, y + .05, 1.17, dark) for s in (-1, 1)]; b.box(.10, y - .14, 1.24, .22, y - .06, 1.247, plain("tag", "#e9e2cf", .8))
    return b.done(.006)
CARRY = {"tv": [("L", (.47, -.44, 1.06), (-.35, -1, .1), (-1, 0, .2), (.5, .5, -1)), ("R", (-.47, -.44, 1.06), (.35, -1, .1), (1, 0, .2), (-.5, .5, -1))], "box": [("L", (.26, -.42, .95), (-.3, -1, 0), (-.8, 0, .6), (.6, .5, -1)), ("R", (-.26, -.42, .95), (.3, -1, 0), (.8, 0, .6), (-.6, .5, -1))]}

def gun_hands(at, aim):
    """both hands round the grip: the left folds over the right"""
    a = Vector(aim).normalized(); q = Vector(at); return [("R", q + Vector((-.012, .0, -.012)), a + Vector((.30, 0, 0)), (1, .15, 0), (-.7, .35, -1)), ("L", q + Vector((.026, -.018, -.030)), a + Vector((-.55, 0, 0)), (-1, .15, 0), (.7, .35, -1))]
LOW, READY = ((0, -.40, .98), (.0, -1, -.75)), ((0, -.60, 1.40), (0, -1, .0))
def poses(who, d):
    """[(name, headings, pose, prop maker or None)]"""
    out = []; S = d.solve; fist = [("L", 70, 40), ("R", 70, 40)]; easy = [("L", 25, 20), ("R", 25, 20)]; open_ = [("L", 8, 5), ("R", 8, 5)]; relaxed = lambda q: S(q, (), easy)
    def people(name, heads, stand, w_heads=None, swing=1.0, stoop=0):
        for i in range(8): out.append((name + "_%d_w" + str(i + 1), w_heads or heads, relaxed(walk(i / 8, swing, stoop)), None))
        for i, k in enumerate((0, 1)): out.append((name + "_%d_s" + str(i + 1), stand, relaxed(idle(k, stoop)), None))
    if who == "marcus":
        gun = lambda k: (lambda root: pistol(root, *k))
        for i in range(8): q = legs_of(i / 8); q["spine03"] = (9, 0, 3 * math.cos(math.tau * i / 8)); q["spine01"] = (7, 0, 0); q["neck01"] = (2, 0, 0); q["head"] = (-4, 0, 0); out.append(("c_marcus_gun_%d_w" + str(i + 1), range(16), S({**DOWN(0), **q}, gun_hands(*LOW), fist), gun(LOW)))
        brace = {**STAND, "upperleg01.L": (-16, 6, 0), "lowerleg01.L": (16, 0, 0), "upperleg01.R": (12, -5, 0), "lowerleg01.R": (10, 0, 0), "spine03": (8, 0, 0), "spine01": (6, 0, 0), "neck01": (2, 0, 0)}; out.append(("c_marcus_gun_%d_s", range(16), S(brace, gun_hands(*LOW), fist), gun(LOW))); out.append(("c_marcus_aim_%d", range(2, 7), S({**brace, "spine03": (11, 0, 0), "head": (4, 0, 0)}, gun_hands(*READY), fist), gun(READY)))
        down = ((-.33, -.16, .80), (-.15, -.55, -1)); out.append(("c_marcus_low_%d", range(2, 7), S({**idle(0), "head": (-6, 0, 0), "spine03": (-2, 0, 0)}, [("R", down[0], down[1], (1, 0, 0), (-1, .6, 0)), ("L", (.50, -.34, 1.10), (.45, -1, .25), (0, -.35, 1), (.9, .4, -1))], [("R", 70, 40), ("L", 8, 5)]), gun(down)))
    if who == "ray":
        people("c_ray", range(16), range(16), swing=1.05); w = lambda i, **k: {**walk(i / 8, 0), **k}
        g = lambda *a: S(*a); flat = lambda x, y, sx, z=.47: (sx, (x, y, z), (.15 * (1 if sx == "L" else -1), -1, 0), (0, 0, -1), ((.8 if sx == "L" else -.8), .4, .3))
        fall = [({**w(1), "root": (24, 0, 8), "spine03": (6, 0, 0), "neck01": (-10, 0, 0), "head": (-8, 0, 0)}, [("L", (.55, .22, 1.30), (.8, .3, .3), (0, -1, 0), (.4, 1, 0)), ("R", (-.55, .30, 1.20), (-.8, .3, .2), (0, -1, 0), (-.4, 1, 0))], open_),
                ({**w(5), "root": (38, 0, -8), "spine03": (10, 0, 0), "neck01": (-12, 0, 0), "head": (-10, 0, 0), "upperleg01.L": (-62, 6, 0), "lowerleg01.L": (40, 0, 0), "upperleg01.R": (6, -6, 0), "lowerleg01.R": (30, 0, 0)}, [("L", (.50, -.55, 1.15), (.5, -1, -.1), (0, -.3, -1), (.8, .5, 0)), ("R", (-.58, -.20, 1.25), (-.9, -.4, 0), (0, -.3, -1), (-.4, 1, 0))], open_),
                ({"root": (60, 0, -4), "spine03": (8, 0, 0), "neck01": (-16, 0, 0), "head": (-14, 0, 0), "upperleg01.L": (-70, 6, 0), "lowerleg01.L": (74, 0, 0), "upperleg01.R": (-20, -6, 0), "lowerleg01.R": (46, 0, 0), "foot.R": (30, 0, 0)}, [("L", (.30, -.92, .55), (.1, -1, -.5), (0, -.5, -1), (.8, .3, .3)), ("R", (-.26, -.86, .50), (-.1, -1, -.5), (0, -.5, -1), (-.8, .3, .3))], open_),
                ({"root": (80, 0, 5), "spine03": (4, 0, 0), "neck01": (-8, 0, 0), "head": (6, 0, 0), "upperleg01.L": (-62, 8, 0), "lowerleg01.L": (70, 0, 0), "upperleg01.R": (-34, -8, 0), "lowerleg01.R": (44, 0, 0), "foot.R": (34, 0, 0), "foot.L": (30, 0, 0)}, [flat(.30, -.74, "L", .52), flat(-.24, -.82, "R", .52)], open_),
                ({"root": (86, 0, 3), "spine03": (6, 0, 0), "neck01": (18, 0, 0), "head": (16, 0, 0), "upperleg01.L": (-88, 7, 0), "lowerleg01.L": (88, 0, 0), "upperleg01.R": (-74, -7, 0), "lowerleg01.R": (80, 0, 0), "foot.R": (34, 0, 0), "foot.L": (34, 0, 0)}, [flat(.27, -.50, "L"), flat(-.29, -.60, "R")], open_),
                ({"root": (78, 0, 0), "spine03": (4, 0, 0), "neck01": (-14, 0, -8), "head": (-10, 0, -10), "upperleg01.L": (-80, 7, 0), "lowerleg01.L": (88, 0, 0), "upperleg01.R": (-76, -7, 0), "lowerleg01.R": (86, 0, 0), "foot.R": (34, 0, 0), "foot.L": (34, 0, 0)}, [flat(.24, -.46, "L"), flat(-.24, -.50, "R")], open_)]
        up = [({"root": (42, 0, 6), "spine03": (8, 0, 0), "neck01": (-6, 0, 0), "upperleg01.L": (-112, 8, 0), "lowerleg01.L": (76, 0, 0), "upperleg01.R": (-44, -6, 0), "lowerleg01.R": (88, 0, 0), "foot.R": (34, 0, 0)}, [("L", (.17, -.42, .52), (-.2, -1, -.1), (0, 0, -1), (1, .3, 0)), flat(-.26, -.52, "R", .42)], open_),
              ({"root": (30, 0, 0), "spine03": (14, 0, 0), "spine01": (10, 0, 0), "neck01": (0, 0, 0), "upperleg01.L": (-64, 7, 0), "lowerleg01.L": (56, 0, 0), "upperleg01.R": (-34, -6, 0), "lowerleg01.R": (40, 0, 0)}, [("L", (.17, -.36, .60), (-.3, -1, -.3), (0, .2, -1), (1, .4, 0)), ("R", (-.18, -.30, .62), (.3, -1, -.3), (0, .2, -1), (-1, .4, 0))], easy),
              ({"root": (8, 0, 0), "spine03": (10, 0, 6), "spine01": (8, 0, 4), "neck01": (16, 0, 0), "head": (10, 0, 0), "upperleg01.L": (-14, 6, 0), "lowerleg01.L": (12, 0, 0), "upperleg01.R": (0, -5, 0)}, [("L", (.12, -.26, 1.02), (-1, -.2, -.2), (0, 1, 0), (1, .2, -.5)), ("R", (-.20, -.24, .92), (.8, -.3, -.4), (0, 1, 0), (-1, .3, -.4))], easy)]
        out += [("c_ray_fall_%d" % (i + 1), (8,), g(*q), None) for i, q in enumerate(fall)] + [("c_ray_up_%d" % (i + 1), (8,), g(*q), None) for i, q in enumerate(up)]
        for i, (lift_, back) in enumerate(((0, -6), (.07, -12))): out.append(("c_ray_laugh_%d" % (i + 1), (8,), g({**idle(0), "spine03": (back, 0, 0), "spine01": (back / 2, 0, 0), "neck01": (-8, 0, 0), "head": (-12, 0, 8 - 14 * i), "clavicle.L": (0, -6 * i, 0), "clavicle.R": (0, 6 * i, 0)}, [("L", (.52, -.32, 1.02 + lift_), (.75, -1, .1), (0, -.2, 1), (.5, .8, -.6)), ("R", (-.52, -.32, 1.02 + lift_), (-.75, -1, .1), (0, -.2, 1), (-.5, .8, -.6))], open_), None))
    if who in ("lot1", "lot2", "lot3"):
        people("c_" + who, (0, 8), (8,), swing=.8 if who == "lot1" else 1.0, stoop=2 if who == "lot2" else 0); side, k = ("R", -1) if who != "lot2" else ("L", 1); q = S({**idle(0), "spine03": (5, 0, -8 * k), "neck01": (4, 0, 0)}, [(side, (.16 * k, -.66, 1.36 if who != "lot3" else 1.24), (.05 * k, -1, .0), (-k, 0, -.3), (k, .4, -.7))], [("L" if side == "R" else "R", 70, 40)]); hand = S(q, (), [(side, 80, 50)]); [hand.pop("finger2-%d.%s" % (i, side), None) for i in (1, 2, 3)]; out.append(("c_%s_point" % who, (8,), hand, None))
        if who == "lot1": lean = {**STAND, "upperleg01.L": (-26, 6, 0), "lowerleg01.L": (22, 0, 0), "upperleg01.R": (20, -5, 0), "lowerleg01.R": (6, 0, 0)}; out.append(("c_lot1_shove_1", (8,), S({**STAND, "spine03": (-2, 0, 0)}, [("L", (.20, -.34, 1.26), (0, -.4, 1), (0, -1, .2), (1, .5, -.6)), ("R", (-.20, -.34, 1.26), (0, -.4, 1), (0, -1, .2), (-1, .5, -.6))], open_), None)); out.append(("c_lot1_shove_2", (8,), S({**lean, "root": (8, 0, 0), "spine03": (10, 0, 0)}, [("L", (.18, -.86, 1.30), (0, -.5, 1), (0, -1, .1), (1, .4, -.4)), ("R", (-.18, -.86, 1.30), (0, -.5, 1), (0, -1, .1), (-1, .4, -.4))], open_), None))
    if who in ("cop1", "cop2"):
        people("c_" + who, (4, 12), (4, 12), swing=.85); k = 1 if who == "cop1" else -1; hi = 1.32 if who == "cop1" else 1.42; other = ("R", (-.30, -.10, .93), (.2, -1, -.5), (.6, .5, -.4), (-1, .6, 0)) if k == 1 else ("L", (.34, -.10, .97), (-.2, -1, -.5), (-.6, .5, -.4), (1, .6, 0))
        out.append(("c_%s_stop" % who, (12,), S({**idle(0), "spine03": (3, 0, -7 * k)}, [("L" if k == 1 else "R", (.20 * k, -.60, hi), (.08 * k, -.25, 1), (0, -1, -.1), (k, .3, -.8)), other], open_), None))
        if k == 1: at = (-.06, -.64, 1.14); out.append(("c_cop1_paper", (12,), S({**idle(0), "spine03": (7, 0, 4)}, [("R", (-.12, -.50, 1.10), (.25, -1, -.1), (.2, 0, 1), (-1, .5, -.7)), ("L", (.30, -.08, .92), (-.2, -1, -.5), (-.6, .5, -.4), (1, .6, 0))], [("R", 40, 45), ("L", 25, 20)]), lambda root: paper(root, at)))
    if who == "mover":
        for q in ("tv", "box"):
            for i in range(8): out.append(("c_mover_%s_%%d_w%d" % (q, i + 1), (4, 12), S({**DOWN(0), **legs_of(i / 8), "spine03": (-4, 0, 2 * math.cos(math.tau * i / 8)), "spine01": (-2, 0, 0)}, CARRY[q], easy), lambda root, q=q: load(q)))
            out.append(("c_mover_%s_%%d_s" % q, (4, 12), S({**STAND, "spine03": (-4, 0, 0)}, CARRY[q], easy), lambda root, q=q: load(q)))
    return out
def dressed(who):
    if who == "marcus":
        p = Person(MARCUS, dict(STAND)); parts = cached("intro_marcus", lambda: marcus(dict(STAND), 1, True, True, (("L", 34, 30), ("R", 34, 30)))[1]); p.grip("L", 34, 30); p.grip("R", 34, 30); neck, hem = p.joint["neck01____head"][2], p.joint["upperleg01.L____head"][2] - .05
        for sl in [sl for o in parts for sl in o.material_slots if sl.material]: sl.material = striped_cap(p) if sl.material.name.startswith("knit") else bright_vest(neck, hem) if sl.material.name.startswith("workwear") else sl.material
        a = Actor(p, parts); a.fingers = {k: v for k, v in p.pose.items() if "finger" in k}; return a
    p = {"ray": ray, "lot1": lot1, "lot2": lot2, "lot3": lot3, "cop1": lambda: cop(1), "cop2": lambda: cop(0), "mover": mover}[who](); return Actor(p, p.parts)
def limit(): r = bpy.context.scene.render; r.threads_mode = "FIXED"; r.threads = int(os.environ.get("CB_THREADS", 2))
def people(who, only=None, samples=40, dry=False):
    reset(3); d = dressed(who); scene(); limit(); root = move([o for o, *_ in d.parts], (0, 0, 0)); out = {}; tot = 0
    for name, heads, pose, prop in poses(who, d):
        if only and not re.search(only, name): continue
        d.pose(pose); extra = prop(root) if prop else []
        for o in extra: o.parent = root
        for h in (heads if not only else list(heads)[::4]):
            root.rotation_euler = (0, 0, math.radians(90 + 22.5 * h)); a = shoot("p", -WIDE / 2, WIDE / 2, -WIDE / 2 + FEET, WIDE / 2 + FEET, PX * 2, samples, St.LEAN, bounces=3, top=8); g = lift(grade(a, 1.15, 1.08, 0, 2, .004)); n = name % h if "%d" in name else name; out[n] = g
            if not dry: tot += note(n, g, g.shape[1] / 2, g.shape[0] / 2 + FEET * PX * 2)
        for o in extra: bpy.data.objects.remove(o)
    print(who, len(out), "pictures", tot // 1024, "KB", flush=True); return out
if __name__ == "__main__":
    pv = "preview" in sys.argv; only = next((a[5:] for a in sys.argv if a.startswith("only=")), None); smp = next((int(a[8:]) for a in sys.argv if a.startswith("samples=")), 40)
    for who in [w for w in sys.argv[1:] if w in ("marcus", "ray", "lot1", "lot2", "lot3", "cop1", "cop2", "mover")]:
        o = people(who, only or ("w1|w3|s1|_s$|aim|low|point|shove|fall|up_|laugh|stop|paper" if pv else None), smp, pv)
        if pv:
            c = [Image.fromarray(g, "RGBA") for g in o.values()]; w, h = c[0].size; k = 8; s = Image.new("RGB", (w * k, h * -(-len(c) // k)), (52, 53, 58)); [s.paste(i, (j % k * w, j // k * h), i) for j, i in enumerate(c)]; s.save(os.path.join(CACHE, "pv_%s.png" % who)); print(list(o))
        else: write_index()
