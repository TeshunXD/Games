"""Turns the cached station and street renders into the pictures the game loads (gen/map/). Run: python render/export_map.py [preview]
Every picture's size and place is written to gen/map/index.json, so the game never repeats a number."""
from topdown import *
import json, station as St
from PIL import ImageFilter
pv = "preview" in sys.argv; tag = "pv_" if pv else ""; C = math.cos(math.radians(St.LEAN)); INDEX = {}; BLEED = 1.0          # stage units each tile reaches over its neighbour, so no seam shows
def put(rgba, name, w, h, x, y, scale, quality=82, alpha=True):
    """w, h in stage units; x, y = the picture's centre on the map in metres"""
    INDEX[name] = [round(w, 2), round(h, 2), round(x, 4), round(y, 4)]; return save(rgba, name, max(2, round(w * scale)), max(2, round(h * scale)), quality, alpha)
def cut(rgba, name, nx, ny, x0, x1, y0, y1, ppm, vs, scale, quality=82, alpha=True, empty=6):
    """nx x ny tiles; tiles with nothing in them are left out"""
    H, W = rgba.shape[:2]; tw, th = (x1 - x0) * ppm / nx, (y1 - y0) * vs / ny; kx, ky = W / (nx * tw), H / (ny * th); tot = n = 0
    for j in range(ny):
        for i in range(nx):
            a, b = max(0, i * tw - BLEED), min(nx * tw, (i + 1) * tw + BLEED); c, d = max(0, j * th - BLEED), min(ny * th, (j + 1) * th + BLEED); part = rgba[round(c * ky):round(d * ky), round(a * kx):round(b * kx)]
            if alpha and part[..., 3].max() < empty: continue
            if name == "lit":                                                # overlays: only the part that has light in it
                ys, xs = np.where(part[..., 3] > empty); m = 6; r0, r1, q0, q1 = max(0, ys.min() - m), min(part.shape[0], ys.max() + m), max(0, xs.min() - m), min(part.shape[1], xs.max() + m); part = part[r0:r1, q0:q1]; a, b = a + q0 / kx, a + q1 / kx; c, d = c + r0 / ky, c + r1 / ky
            n += 1; tot += put(np.ascontiguousarray(part), "%s_%d" % (name, n), b - a, d - c, x0 + (a + b) / 2 / ppm, y1 - (c + d) / 2 / vs, scale, quality, alpha)
    print(name, n, "tiles", tot // 1024, "KB"); return n
def quiet(g, lo=14, hi=44):
    """an overlay keeps only light that is really there: specks where two renders merely differ in noise go"""
    m = np.asarray(Image.fromarray(g[..., 3]).filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.GaussianBlur(5)), np.float32); g = g.copy(); g[..., 3] = (g[..., 3] * np.clip((m - lo) / (hi - lo), 0, 1)).astype(np.uint8); g[..., 3] = np.where(g[..., 3] < 6, 0, g[..., 3]); return g
x0, x1, y0, y1 = St.DECK; s = 1 if pv else 2; shrink = lambda a, w, h: np.asarray([np.asarray(Image.fromarray(a[..., k]).resize((w, h), Image.BOX)) for k in range(4)]).transpose(1, 2, 0)
deck = load(tag + "deck"); LOOK = dict(sat=.94, bloom=.12)
cut(grade(deck, 1.0, scale=s, **LOOK), "deck", 5, 2, x0, x1, y0, y1, St.PPM, St.PPM * C, 2, 80)
f = lambda n: os.path.exists(os.path.join(CACHE, tag + n + ".npy"))
if f("lit"):
    on = load(tag + "lit"); off = shrink(deck, on.shape[1], on.shape[0]); g = quiet(light_only(on, off, 1.0, gain=1.5)); cut(g, "lit", 5, 1, x0, x1, y0, y1, St.PPM, St.PPM * C, 1, 80)
if f("flicker"):
    on = load(tag + "flicker"); off = shrink(deck, round(deck.shape[1] * (on.shape[1] / (9.5 * St.PPM)) / (deck.shape[1] / (46 * St.PPM))), round(deck.shape[0] * on.shape[0] / (deck.shape[0] * (5.0 - y0) / (y1 - y0)))); k = off.shape[1] / 46; q = round(24 * k); off = off[off.shape[0] - on.shape[0]:, q:q + on.shape[1]]
    g = quiet(light_only(on, off, 1.0)); ys, xs = np.where(g[..., 3] > 8); r0, r1, q0, q1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; ky = on.shape[0] / (5.0 - y0); kx = on.shape[1] / 9.5
    print("flicker", put(np.ascontiguousarray(g[r0:r1, q0:q1]), "flicker", (q1 - q0) / kx * St.PPM, (r1 - r0) / ky * St.PPM * C, 24 + (q0 + q1) / 2 / kx, 5.0 - (r0 + r1) / 2 / ky, 1) // 1024, "KB")
if f("canopy"): X0, X1, Y0, Y1 = St.CANOPY; cut(grade(load(tag + "canopy"), 1.0, scale=s, **LOOK), "canopy", 2, 1, X0 - .3, X1 + .3, Y0 - .2, Y1 + .8, St.PPM, St.PPM * C, 2, 80)
if f("head"): h = load(tag + "head"); put(grade(h, .62, .5, .12, s), "head", 1.6 * St.PPM, 1.4 * St.PPM * C, 0, .4, 2)
if f("street"): X0, X1, Y0, Y1 = St.STREET; p = St.PPM * St.FAR; a = load(tag + "street").copy(); q = a[..., :3].max(2, keepdims=True); a[..., :3] *= 2.2 / (1 + q / .16); cut(grade(a, 1.0, sat=.80, bloom=.0, scale=s, tint=(.88, .96, 1.10)), "street", 5, 2, X0, X1, Y0, Y1, p, p, 1.4, 74, False)
# the signal mast, one picture for each phase, with the lit lamps' glow already round them
if f("signal1"):
    import gant_street as Gs
    x0, y0, x1, y1 = Gs.SPAN; w, h = (x1 - x0) * St.PPM * St.FAR, (y1 - y0) * St.PPM * St.FAR
    for i in range(1, 6):
        g = grade(load("signal%d" % i), 1.0, 1.0, .10, 2, .006).astype(np.float32) / 255; Y, X = np.mgrid[0:g.shape[0], 0:g.shape[1]].astype(np.float32); lum = np.zeros(g.shape[:2] + (3,), np.float32)
        for px, py, col in Gs.lit_at(i):
            d = np.hypot(X - (px - x0) / (x1 - x0) * g.shape[1], Y - (y1 - py) / (y1 - y0) * g.shape[0]) / (St.PPM * St.FAR * 2); lum += np.array(col, np.float32) * ((.34 * np.exp(-(d / .34) ** 2) + .20 * np.exp(-(d / .85) ** 2)) * np.clip((1.9 - d) / .8, 0, 1))[..., None]
        la = np.clip(lum.max(2, keepdims=True), 0, 1); lc = lum / np.maximum(la, 1e-4); a = g[..., 3:4]; c = np.clip(g[..., :3] + lum * .55, 0, 1); al = a + la * (1 - a); out = (c * a + lc * la * (1 - a)) / np.maximum(al, 1e-4)
        put((np.concatenate([out, al], 2) * 255 + .5).astype(np.uint8), "signal%d" % i, w, h, (x0 + x1) / 2, (y0 + y1) / 2, 2, 86)
# what a car throws on wet asphalt, drawn from its middle with the nose to the right: two overlapping cones, their glare on the road, the red behind
for kind, ln in ((0, 4.85), (1, 8.30)):
    for brake in (0, 1):
        n = ln / 2 * St.PPM * St.FAR; w, h = 2 * n + 420, 220; X, Y = np.meshgrid(np.arange(w) + .5 - (n + 70), np.arange(h) + .5 - h / 2); white = np.zeros_like(X); red = np.zeros_like(X)
        for q in (-1, 1):
            d = X - n; v = Y - q * 25 - q * np.maximum(d, 0) * .02; spread = 7 + np.maximum(d, 0) * .16; white += np.where(d > -2, np.exp(-(v / spread) ** 2) * np.exp(-np.maximum(d, 0) / 105) * np.clip((d + 2) / 7, 0, 1) * np.clip((340 - d) / 170, 0, 1), 0) * .60 + .32 * np.exp(-((d - 22) / 30) ** 2 - (v / 17) ** 2) * (d > -2)
            t = -X - n; red += (.95 if brake else .42) * np.exp(-(np.maximum(t, 0) / (34 if brake else 24)) ** 1.4 - ((Y - q * 26) / 15) ** 2) * np.clip((t + 4) / 6, 0, 1)
        al = np.clip(white + red, 0, .86); k = (white / np.maximum(white + red, 1e-4))[..., None]; col = np.array([255, 232, 196]) * k + np.array([255, 40, 20]) * (1 - k); INDEX["beam%d%d" % (kind, brake)] = [round(w), h, round(n + 70, 2), h / 2]; save(np.concatenate([col, al[..., None] * 255], 2).astype(np.uint8), "beam%d%d" % (kind, brake), quality=80)
json.dump(INDEX, open(os.path.join(MAP, "index.json"), "w"), indent=0)
