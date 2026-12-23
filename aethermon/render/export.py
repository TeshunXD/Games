"""Everything the game reads about the world: gen/world/index.json, the *_solid.txt maps, the pictures.

    python3 export.py data                     footprints, spots and index from the geometry alone
    python3 export.py look valley 24 2         render all of a place in linear light at 24 pixels per metre with 2 samples, then cut it
    python3 export.py cut valley               only cut again from the last render
A place is rendered in blocks that overlap and are blended, then cut, so no tile border can show. The upper layer is the same picture where
the thing seen is higher than 2 m, so the two layers laid over each other are the full picture by construction."""
import json, os, sys, math, time
HERE_ = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE_, "..", "gen", "world")
import numpy as np
sys.path[:0] = [os.path.join(HERE_, "..", "..", "cold_block", "render")]
import layout as L, solids as S
C = math.cos(math.radians(L.LEAN)); TAN = math.tan(math.radians(L.LEAN)); BLEED = 2                       # pixels each picture reaches past its edge
PLACES = {"valley": dict(w=L.W, h=L.H, ppm=60, nx=10, ny=5, over=7.5), **{k: dict(w=v["w"], h=v["h"], ppm=80, nx=math.ceil(v["w"] * 80 / 1000), ny=math.ceil(v["h"] * 80 * C / 1000), over=4) for k, v in L.ROOMS.items()}}
def size(k): p = PLACES[k]; return round(p["w"] * p["ppm"]), round(p["h"] * p["ppm"] * C)
def build(k, dense=1.0):
    if k == "valley": import town; town.build(dense=dense); return
    import rooms; rooms.build(k)
def solid(k, dense=0):
    """builds the place and returns the game's grid"""
    build(k, dense); w, h = PLACES[k]["w"], PLACES[k]["h"]; x, y = (np.arange(round(w / S.FINE)) + .5) * S.FINE, (np.arange(round(h / S.FINE)) + .5) * S.FINE; extra = None
    if k == "valley":
        from nature import F, PAD, Q, tall_mask; i, j = ((x + PAD) * Q).astype(int), ((y + PAD) * Q).astype(int); f = lambda n: F[n][np.ix_(j, i)]; x0, x1, by, bw = L.BRIDGE; deck = (x[None] > x0 - .2) & (x[None] < x1 + .2) & (abs(y[:, None] - by) < bw / 2)
        extra = ((f("up") + f("ms") > .30) | (f("r") > -.15)) & ~deck
    else: r = L.ROOMS[k]; extra = ~((x[None] > r["x0"]) & (x[None] < r["x1"]) & (y[:, None] > r["y0"]) & (y[:, None] < r["y1"]))
    g = S.cells(w, h, extra).astype(int)
    if k == "valley":
        c = S.CELL; ny, nx = g.shape
        for a in range(ny):
            for d in range(nx):
                px, py = (d + .5) * c, (a + .5) * c
                if g[a, d] == 0: g[a, d] = 3 if x0 < px < x1 and abs(py - by) < bw / 2 else 2 if tall_mask(px, py) else 0
    return g
def data(only=None):
    os.makedirs(OUT, exist_ok=True); f = os.path.join(OUT, "index.json"); idx = json.load(open(f)) if os.path.exists(f) else {}
    for k in PLACES:
        if only and k not in only: continue
        S.write(os.path.join(OUT, k + "_solid.txt"), solid(k)); p = PLACES[k]; old = idx.get(k, {}); idx[k] = {"w": p["w"], "h": p["h"], "x0": 0, "y0": 0, "ground": old.get("ground", []), "over": old.get("over", []), "cell": S.CELL, "solid": k + "_solid.txt", "spots": {a: list(b) for a, b in L.SPOTS[k].items()}}
    save(idx)
def save(idx): open(os.path.join(OUT, "index.json"), "w").write(json.dumps(idx).replace('}], "over', '}],\n  "over').replace('"valley"', '\n"valley"').replace('"bedroom"', '\n"bedroom"').replace('"kitchen"', '\n"kitchen"').replace('"lab": {', '\n"lab": {').replace('{"file"', '\n   {"file"').replace('"spots"', '\n  "spots"') + "\n")
def frame(path, x0, x1, y0, y1, w, h, samples, clear, bounces, mask=False):
    """one picture from the leaning camera, linear, w x h pixels"""
    import bpy; from mathutils import Vector
    sc = bpy.context.scene; t = math.radians(L.LEAN); c = bpy.data.cameras.new("top"); c.type = "ORTHO"; c.sensor_fit = "HORIZONTAL"; c.ortho_scale = x1 - x0; c.clip_end = 200; o = bpy.data.objects.new("top", c); sc.collection.objects.link(o); d = Vector((0, math.sin(t), -math.cos(t))); o.location = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0)) - d * 60; o.rotation_euler = (t, 0, 0); sc.camera = o
    r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.film_transparent = clear; r.use_persistent_data = True; r.threads_mode = "FIXED"; r.threads = int(os.environ.get("THREADS", 2)); k = sc.cycles; k.device = "CPU"; k.samples = samples; k.use_adaptive_sampling = not mask; k.adaptive_threshold = .03; k.adaptive_min_samples = min(samples, 12); k.use_denoising = not mask and samples > 1; k.denoiser = "OPENIMAGEDENOISE"; k.sample_clamp_indirect = 4; k.sample_clamp_direct = 40; k.max_bounces = bounces; k.transparent_max_bounces = 8; k.caustics_reflective = k.caustics_refractive = False; k.seed = 3; k.pixel_filter_type = "BLACKMAN_HARRIS"; k.filter_width = 1.5
    m = r.image_settings; m.file_format = "OPEN_EXR"; m.color_mode = "RGBA"; m.color_depth = "32"; sc.view_settings.view_transform = "Raw"; r.filepath = path; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)
    im = bpy.data.images.load(path, check_existing=False); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(path); return a.reshape(h, w, 4)[::-1]
def high(on):
    """paint everything by height: white above 2 m, black below"""
    import bpy; from kit3d import Nodes
    vl = bpy.context.view_layer; sc = bpy.context.scene
    if not on: vl.material_override = None; sc.world = high.world; return
    m = bpy.data.materials.new("high"); m.use_nodes = True; m.node_tree.nodes.clear(); n = Nodes(m.node_tree); z = n.math("GREATER_THAN", n.pos_z(), 2.0); n.out(n("ShaderNodeEmission", Color=(1, 1, 1, 1), Strength=z).outputs[0]); vl.material_override = m; high.world = sc.world; sc.world = None
    for o in sc.objects: o.hide_render = o.hide_render or o.name.startswith(("copy", "spots", "petal", "stem"))       # the grass is low and slow
def look(k, ppm, samples, dense=1.0, block=900):
    """the whole place in overlapping blocks, graded and blended into one picture and one height mask, kept in the cache"""
    from topdown import CACHE, grade
    if k == "valley": build(k, dense)
    else: build(k)
    p = PLACES[k]; W, H = round(p["w"] * ppm), round(p["h"] * ppm * C); M = 48; room = k != "valley"; acc = np.zeros((H, W, 3), np.float32); wt = np.zeros((H, W, 1), np.float32); t0 = time.time(); nx, ny = max(1, round(W / block)), max(1, round(H / block)); bx = [round(W * i / nx) for i in range(nx + 1)]; by = [round(H * j / ny) for j in range(ny + 1)]; path = os.path.join(CACHE, "blk_%s.exr" % k); jobs = [(bx[i] - M, bx[i + 1] + M, by[j] - M, by[j + 1] + M) for j in range(ny) for i in range(nx)]
    f = ppm * C; met = lambda q: (q[0] / ppm, q[1] / ppm, (H - q[3]) / f, (H - q[2]) / f)                  # rows count from the top, metres from the south
    for n, q in enumerate(jobs):
        keep = os.path.join(CACHE, "part_%s_%d.npy" % (k, n)); done_ = os.path.exists(keep) and os.environ.get("RESUME")            # a stopped render goes on where it was; delete a part to have it made again
        if not done_: a = frame(path, *met(q), q[1] - q[0], q[3] - q[2], samples, room, 6 if room else 3); a = np.concatenate([a[..., :3], np.ones_like(a[..., :1])], 2); g = grade(a, *((1.0, 1.04, .05) if room else (1.0, 1.06, .03)), ppm / 40, 0, 0)[..., :3]; np.save(keep, g)
        g = np.load(keep).astype(np.float32); h, w = g.shape[:2]; ramp_ = lambda s_, lo, hi: np.clip(np.minimum(np.arange(s_) + .5 if lo else np.full(s_, 1e9), np.arange(s_)[::-1] + .5 if hi else np.full(s_, 1e9)) / (2 * M), .0005, 1); u = (ramp_(h, q[2] > 0, q[3] < H)[:, None] * ramp_(w, q[0] > 0, q[1] < W)[None])[..., None]
        r0, r1, c0, c1 = max(0, q[2]), min(H, q[3]), max(0, q[0]), min(W, q[1]); cut_ = (slice(r0 - q[2], r1 - q[2]), slice(c0 - q[0], c1 - q[0])); acc[r0:r1, c0:c1] += g[cut_] * u[cut_]; wt[r0:r1, c0:c1] += u[cut_]; print(k, "block", n + 1, "of", len(jobs), "%.0f s" % (time.time() - t0), flush=True)
    np.save(os.path.join(CACHE, "full_%s.npy" % k), np.clip(acc / wt + .5, 0, 255).astype(np.uint8)); high(True)
    v = min(ppm, 24 if k == "valley" else 40) / ppm; w, h = round(W * v), round(H * v); nx = math.ceil(w / 1200); msk = np.concatenate([frame(path, w * i // nx / w * p["w"], w * (i + 1) // nx / w * p["w"], 0, H / f, w * (i + 1) // nx - w * i // nx, h, 8, False, 0, True)[..., 0] for i in range(nx)], 1)      # soft edges are enough: the two layers show the same picture
    high(False); np.save(os.path.join(CACHE, "high_%s.npy" % k), (np.clip(msk, 0, 1) * 255 + .5).astype(np.uint8)); print(k, "done %.0f s" % (time.time() - t0), flush=True)
def near(k, W, H):
    """the part of the picture where a person can be drawn: only there does the upper layer matter"""
    ok = S.standing(S.read(os.path.join(OUT, k + "_solid.txt"))); a = S.reach(ok, *L.SPOTS[k][{"valley": "home_door", "bedroom": "stand", "kitchen": "stairs", "lab": "door"}[k]]); f = S.FINE; hi, lo, side = round(2.3 * TAN / f), round(.4 / f), round(.8 / f); a = _spread(a, lo, hi, side); im = _img(a[::-1]).resize((W, H), 0); return np.asarray(im) > 0
def _img(a):
    from PIL import Image; return Image.fromarray(a.astype(np.uint8) * 255)
def _spread(a, lo, hi, side):
    """a person at (x, y) covers x +- side and from lo below to hi above, in cells"""
    c = np.cumsum(np.pad(a.astype(np.int32), ((hi + 1, lo), (0, 0))), 0); v = c[lo + hi + 1:] - c[:-(lo + hi + 1)]; v = v > 0; c = np.cumsum(np.pad(v.astype(np.int32), ((0, 0), (side + 1, side))), 1); return (c[:, 2 * side + 1:] - c[:, :-(2 * side + 1)]) > 0
def cut(k, quality=None):
    from PIL import Image; from topdown import CACHE
    quality = quality or (80 if k == "valley" else 92); p = PLACES[k]; W, H = size(k); im = Image.fromarray(np.load(os.path.join(CACHE, "full_%s.npy" % k))); hi = Image.fromarray(np.load(os.path.join(CACHE, "high_%s.npy" % k)))
    im = im if im.size == (W, H) else im.resize((W, H), Image.BICUBIC); hi = hi.resize((W, H), Image.BICUBIC)
    a = np.asarray(im); m = np.asarray(hi).copy(); m[~near(k, W, H)] = 0; m[m < 6] = 0; ux, uy = p["ppm"], p["ppm"] * C; idx = json.load(open(os.path.join(OUT, "index.json"))); [os.remove(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.startswith((k + "_g_", k + "_o_"))]; out = {"ground": [], "over": []}; tot = {"ground": [0, 0], "over": [0, 0]}
    def put(kind, name, r0, r1, c0, c1):
        r0, r1, c0, c1 = max(0, r0 - BLEED), min(H, r1 + BLEED), max(0, c0 - BLEED), min(W, c1 + BLEED); q = a[r0:r1, c0:c1]; assert r1 - r0 <= 1024 and c1 - c0 <= 1024; f = os.path.join(OUT, name + ".webp")
        (Image.fromarray(q) if kind == "ground" else Image.fromarray(np.dstack([q, m[r0:r1, c0:c1]]), "RGBA")).save(f, "WEBP", quality=quality, method=6, alpha_quality=95); out[kind].append({"file": name + ".webp", "x": round(c0 / ux, 4), "y": round((H - r0) / uy, 4), "w": round((c1 - c0) / ux, 4), "h": round((r1 - r0) / uy, 4)}); tot[kind][0] += os.path.getsize(f); tot[kind][1] += (r1 - r0) * (c1 - c0) * 4
    X, Y = [round(W * i / p["nx"]) for i in range(p["nx"] + 1)], [round(H * i / p["ny"]) for i in range(p["ny"] + 1)]
    for j in range(p["ny"]):
        for i in range(p["nx"]): put("ground", "%s_g_%d" % (k, j * p["nx"] + i), Y[j], Y[j + 1], X[i], X[i + 1])
    nx, ny = math.ceil(p["w"] / p["over"]), math.ceil(p["h"] / p["over"]); X, Y = [round(W * i / nx) for i in range(nx + 1)], [round(H * i / ny) for i in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            q = np.argwhere(m[Y[j]:Y[j + 1], X[i]:X[i + 1]] > 0)
            if len(q) > 40: (r0, c0), (r1, c1) = q.min(0), q.max(0) + 1; put("over", "%s_o_%d" % (k, j * nx + i), Y[j] + r0, Y[j] + r1, X[i] + c0, X[i] + c1)
    idx[k].update(out); save(idx); print(k, "|".join(" %s: %d pictures, %.2f MB on disk, %.1f MB decoded " % (n, len(out[n]), b / 2 ** 20, d / 2 ** 20) for n, (b, d) in tot.items()))
if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "data": data(sys.argv[2:])
    if cmd == "look": look(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else 1.0); cut(sys.argv[2])
    if cmd == "cut": [cut(k) for k in sys.argv[2:] or PLACES]
