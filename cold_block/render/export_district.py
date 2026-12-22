"""Cuts the renders of render/district.py into the pictures the game loads: gen/map/d_ground_N.webp under everything, d_over_N.webp above cars and people.
Run: python render/export_district.py [preview]. A part that has only been rendered as a preview is used as it is. Sizes and places go to gen/map/district.json: name -> w, h in stage units at zoom 1, x, y of the middle in metres."""
from topdown import *
import district as D
from PIL import ImageFilter
from render_parts import PARTS, ROWS
pv = "preview" in sys.argv; C = math.cos(math.radians(D.LEAN)); U = D.PPM; V = D.PPM * C; BLEED = 1.0; M = .5; INDEX = {}
def look(a, exposure, k):
    """the station's look: hot lamplight held back, blue in the shadows"""
    x = a.copy(); q = x[..., :3].max(2, keepdims=True); x[..., :3] *= exposure / (1 + q / .55); return grade(x, 1.0, sat=.96, bloom=.10, scale=k, grain=.004, cool=.07, tint=(.97, .99, 1.05))
def grow(a, r): return np.asarray(Image.fromarray(a.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0
def islands(a):
    """bounding boxes of the separate blobs in a mask, those whose boxes overlap joined"""
    left = a.copy(); out = []
    while left.any():
        r, c = np.argwhere(left)[0]; q = [(r, c)]; left[r, c] = False; r0 = r1 = r; c0 = c1 = c
        while q:
            r, c = q.pop(); r0, r1, c0, c1 = min(r0, r), max(r1, r), min(c0, c), max(c1, c)
            for i, j in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= i < a.shape[0] and 0 <= j < a.shape[1] and left[i, j]: left[i, j] = False; q.append((i, j))
        out.append([r0, r1, c0, c1])
    k = 0
    while k < len(out):
        hit = next((j for j in range(len(out)) if j != k and out[j][0] <= out[k][1] and out[k][0] <= out[j][1] and out[j][2] <= out[k][3] and out[k][2] <= out[j][3]), None)
        if hit is None: k += 1
        else: b = out.pop(hit); k = k - (hit < k); o = out[k]; out[k] = [min(o[0], b[0]), max(o[1], b[1]), min(o[2], b[2]), max(o[3], b[3])]; k = 0
    return out
def put(px, name, x0, x1, y0, y1, fine, q, alpha):
    w, h = (x1 - x0) * U + 2 * BLEED, (y1 - y0) * V + 2 * BLEED; INDEX[name] = [round(w, 2), round(h, 2), round((x0 + x1) / 2, 4), round((y0 + y1) / 2, 4)]; W, H = round(w * fine), round(h * fine); return save(np.ascontiguousarray(px), name, W, H, q, alpha), W * H
OLD = {}
def over_name(a0, a1, b0, b1):
    """a picture that is still in the same spot keeps its number, so what uses it stays right; a new one takes the next free number"""
    here = lambda v: abs(v[2] - (a0 + a1) / 2) < .3 and abs(v[3] - (b0 + b1) / 2) < .3; same = next((k for k, v in OLD.items() if k.startswith("d_over_") and k not in INDEX and here(v)), None)
    return same or "d_over_%d" % next(i for i in range(1, 999) if "d_over_%d" % i not in OLD and "d_over_%d" % i not in INDEX)
if __name__ == "__main__":
    f_ = os.path.join(MAP, "district.json"); OLD.update(json.load(open(f_)) if os.path.exists(f_) else {})
    [os.remove(os.path.join(MAP, f)) for f in os.listdir(MAP) if f.startswith("d_") and f.endswith(".webp")]; EXP = 2.9; tot = pix = n = no = opix = otot = 0
    for p in PARTS:
        name, x0, x1, y0, y1, fine = p; rough = pv or not os.path.exists(os.path.join(CACHE, "d_over_%s.npy" % name)); tag = "pv_" if rough else ""; a = load(tag + "d_" + name); ground = look(a, EXP, fine); H, W = a.shape[:2]; kx, ky = W / (x1 - x0 + 2 * M), H / (y1 - y0 + 2 * M); f = fine * (.45 if rough else 1); cutout = lambda px, a0, a1, b0, b1: px[max(0, round((y1 + M - b1 - BLEED / V) * ky)):round((y1 + M - b0 + BLEED / V) * ky), max(0, round((a0 + M - x0 - BLEED / U) * kx)):round((a1 + M - x0 + BLEED / U) * kx)]
        for a0, a1, b0, b1 in ROWS[name]: n += 1; s, k = put(cutout(ground, a0, a1, b0, b1), "d_ground_%d" % n, a0, a1, b0, b1, f, 80, False); tot += s; pix += k
        o = load(tag + "d_over_" + name); g = look(o, EXP, fine); al = g[..., 3]; im = Image.fromarray(np.where(al > 10, 255, 0).astype(np.uint8)); small = np.asarray(im.resize((max(1, W // 8), max(1, H // 8)), Image.BOX)) > 2; todo = grow(small, round(.6 * kx / 8))
        for r0, r1, c0, c1 in islands(todo):
            sub = al[r0 * 8:r1 * 8 + 8, c0 * 8:c1 * 8 + 8] > 10; ys, xs = np.where(sub)
            if len(ys) < 60: continue
            X0, X1 = x0 - M + (c0 * 8 + xs.min()) / kx - .05, x0 - M + (c0 * 8 + xs.max() + 1) / kx + .05; Y1, Y0 = y1 + M - (r0 * 8 + ys.min()) / ky + .05, y1 + M - (r0 * 8 + ys.max() + 1) / ky - .05; X0, X1, Y0, Y1 = max(x0, X0), min(x1, X1), max(y0, Y0), min(y1, Y1)
            if X1 - X0 < .3 or Y1 - Y0 < .3: continue
            nx, ny = max(1, math.ceil((X1 - X0) * U / 960)), max(1, math.ceil((Y1 - Y0) * V / 960))
            for i in range(nx):
                for j in range(ny): a0, a1, b0, b1 = X0 + (X1 - X0) * i / nx, X0 + (X1 - X0) * (i + 1) / nx, Y0 + (Y1 - Y0) * j / ny, Y0 + (Y1 - Y0) * (j + 1) / ny; no += 1; s, k = put(cutout(g, a0, a1, b0, b1), over_name(a0, a1, b0, b1), a0, a1, b0, b1, f, 80, True); otot += s; opix += k
    INDEX = dict(sorted(INDEX.items(), key=lambda q: (q[0].startswith("d_over"), int(q[0].split("_")[-1])))); json.dump(INDEX, open(os.path.join(MAP, "district.json"), "w"), indent=0); print(n, "ground tiles", tot // 1024, "KB", pix * 4 // 2 ** 20, "MB as textures;", no, "over tiles", otot // 1024, "KB", opix * 4 // 2 ** 20, "MB")
