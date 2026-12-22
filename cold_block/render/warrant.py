"""The warrant, held up in Marcus's gloves: a full-screen close-up. The paper and hands are rendered; the print is laid out as vectors and pressed on
flat afterwards at the final size, so it stays sharp. Run: python render/warrant.py [preview]     (CHROME = path of a Chromium, used to draw the print)
Writes gen/map/c_warrant.webp, 600 x 540 stage units at 2.5 times that size."""
import subprocess
from cast import *
from kit import L, P, text, text_w
W, H, K = 600, 540, 2.5                                                 # stage units, pixels per unit
PX0, PY0, PW, PH = 114, 14, 372, 484                                    # the sheet in the picture
M = .2159 / PW                                                          # metres per stage unit
INK, NAVY, RED = "#24242a", "#1d2645", "#a02a1e"
OWED = [("House payments", 7, 890.00), ("Car loan", 5, 229.00), ("Electric", 6, None, 612.40), ("Gas", 6, None, 748.15), ("Water", 9, None, 387.20), ("Court and marshal's fees", 0, None, 265.00)]
rows = [(n, m, a[-1] if len(a) > 1 else a[0] * m) for n, m, *a in OWED]; TOTAL = sum(r[2] for r in rows); assert abs(TOTAL - 9387.75) < .005
money = lambda v: "${:,.2f}".format(v)

def seal(cx, cy, r, col):
    """Port Solana: a lamp on the breakwater over three waves and a rail"""
    c = lambda q, w: '<circle cx="%g" cy="%g" r="%g" fill="none" stroke="%s" stroke-width="%g"/>' % (cx, cy, q, col, w); b = c(r, 1.5) + c(r - 3.2, .6)
    g = P("M-3.1 7.4L-1.9 -5.2H1.9L3.1 7.4Z", col) + P("M-2.7 -6.2H2.7V-7.4H-2.7ZM-1.7 -8.1H1.7V-11.4H-1.7ZM-2.4 -12L0 -14.6L2.4 -12Z", col) + "".join(L("M%g %gL%g %g" % (s * 3.4, -9.8 + d * .25, s * 12.6, -9.8 + d), col, .95) for s in (-1, 1) for d in (-4, 0, 4)) + P("M-2.3 -1.2H2.3L2.5 1.2H-2.5Z", "#efe9da")
    for i, y in enumerate((9.4, 12.6, 15.8)): x = 15.5 - i * 2.6; n = 5 - i; b_ = "M%g %g" % (-x, y) + "".join("q%g -2.3 %g 0t%g 0" % (x / n / 2, x / n, x / n) for _ in range(n)); g += L(b_, col, 1.05)
    return b + '<g transform="translate(%g %g) scale(%g)">%s</g>' % (cx, cy - .4, r / 24, g)
def printed():
    """everything on the sheet, in sheet units"""
    x0, x1 = 27, PW - 27; mid = PW / 2; b = seal(x0 + 23, 49, 23, NAVY); t = lambda *a, **k: text(*a, **k); rule = lambda y, w=.9, a=x0, c=x1: '<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (a, y, c - a, w, INK)
    b += t(x0 + 57, 42, "PORT SOLANA MUNICIPAL COURT", 20.5, NAVY, "label", track=.5) + t(x0 + 57, 57.5, "Civil Division, Enforcement of Judgments", 11.6, INK, "text") + t(x0 + 57, 72, "Case CV-31177", 11.6, INK, "text") + t(x1, 72, "December 23", 11.6, INK, "body", "end") + rule(83, 1.6) + rule(86, .6)
    b += t(mid, 117, "WARRANT OF SEIZURE", 33, INK, "label", "middle", track=1.6) + t(mid, 135, "against Raymond Vale", 14.5, INK, "body", "middle") + t(mid, 150.5, "1126 Alder Street, Port Solana", 12, INK, "text", "middle")
    cm = x0 + 205; y = 174; b += t(x0, y, "OWED FOR", 12.5, NAVY, "label", track=.8) + t(cm, y, "OVERDUE", 12.5, NAVY, "label", "middle", track=.8) + t(x1, y, "AMOUNT", 12.5, NAVY, "label", "end", track=.8) + rule(y + 5, .9)
    for n, m, a in rows: y += 18; b += t(x0, y + 2, n, 13, INK, "text") + (t(cm, y + 2, "%d months" % m, 13, INK, "text", "middle") if m else "") + t(x1, y + 2, money(a), 13, INK, "body", "end")
    y += 9; b += rule(y, 1.4); y += 18; b += t(x0, y, "TOTAL OWED", 18, INK, "label", track=.8) + t(x1, y + .5, money(TOTAL), 17, INK, "body", "end"); y += 24
    b += t(x0, y, "TO BE TAKEN AND SOLD", 12.5, NAVY, "label", track=.8) + rule(y + 5, .9); y += 20
    for s in ("Couch, television, floor lamp, refrigerator, mattress,", "armchair, rug, four boxes of household goods.", "One car, towed December 19."): b += t(x0, y, s, 12.6, INK, "text"); y += 16
    y += 7; b += t(mid, y, "Three notices sent. None answered.", 12.6, INK, "body", "middle") + t(mid, y + 15.5, "Entry allowed from 12:01 AM, December 23.", 12.6, INK, "body", "middle"); y = 449
    b += L("M110 %g" % (y - 2) + "c5 -19 12 -26 13 -15c1 9 -8 18 -4 18c7 0 10 -14 14 -13c3 1 -3 11 2 11c5 0 6 -10 10 -10c3 0 -2 9 3 9c6 1 5 -20 12 -23c5 -1 -2 14 -4 23c5 -9 10 -12 11 -7c0 5 5 4 13 1c9 -3 17 -2 27 -4", "#20305e", 1.35) + rule(y + 3, .7, 100, 216) + t(158, y + 15.5, "Judge Lenore Hask", 11.4, INK, "text", "middle")
    b += '<g transform="translate(274 449) rotate(-7)" opacity=".86"><rect x="-39" y="-17" width="78" height="33" rx="2.5" fill="none" stroke="%s" stroke-width="2"/><rect x="-36" y="-14" width="72" height="27" rx="1.4" fill="none" stroke="%s" stroke-width=".7"/>%s%s</g>' % (RED, RED, text(0, -.6, "GRANTED", 15, RED, "label", "middle", track=1.4), text(0, 10.4, "DEC 23", 10.5, RED, "label", "middle", track=1.2)); return b
def chrome(svg, w, h, k, out):
    """draw a vector picture as a png with a clear background"""
    exe = os.environ.get("CHROME", "/opt/pw-browsers/headless_shell_as_downloaded"); d = os.path.join(CACHE, "print"); os.makedirs(d, exist_ok=True); f = os.path.join(d, "p.html"); open(f, "w").write('<!doctype html><style>*{margin:0}svg{display:block}</style>' + svg)
    exe = next((os.path.join(r_, n) for r_, _, fs in os.walk(exe) for n in fs if n in ("headless_shell", "chrome-headless-shell", "chrome")), exe) if os.path.isdir(exe) else exe
    subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--default-background-color=00000000", "--force-device-scale-factor=%g" % k, "--window-size=%d,%d" % (w, h), "--screenshot=" + out, "file://" + f], check=True, capture_output=True); return Image.open(out).convert("RGBA")

SX = lambda u: (u - W / 2) * M                                          # picture units -> metres on the plane of the sheet; the camera looks along +Y
SZ = lambda v: (H / 2 - v) * M
def sheet():
    """a letter that has been folded in three, opened again and held a little bent"""
    def f(n): return n.bsdf(Base_Color=n.mix(n.ramp(n.noise(26, 8, .7), [(.40, 0.0), (.80, .30)]), "#e4decd", "#c0b59a"), Roughness=.85, Normal=n.bump(n.noise(260, 6, .6), .10, .0006))
    nx, nz = 90, 120; V = []
    for j in range(nz + 1):
        for i in range(nx + 1): u, v = i / nx, j / nz; y = .006 * math.sin(math.pi * u) - .0075 * abs(math.sin(math.pi * 3 * v)) * (-1 if int(v * 3) % 2 else 1) + .0016 * fbm(u * 3, v * 4, 2) + .010 * max(0, v - .72) ** 2 * (1 - abs(2 * u - 1)) * 4; V.append((SX(PX0 + u * PW), y, SZ(PY0 + v * PH)))
    me = bpy.data.meshes.new("sheet"); me.from_pydata(V, [], [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]); me.shade_smooth(); return link("sheet", me, mat("sheet", f))
def hand(p, side, wrist, fingers, palm, curl):
    """one gloved hand with its cuff, moved from the body to where it holds the paper"""
    p.pose = {}; p.grip(side, *curl[:2]); sg = 1 if side == "L" else -1; J = lambda n, e="head": Vector(p.joint[p.bones[n + "." + side][e]]); w0 = J("wrist"); f0 = (J("finger3-1") - w0).normalized(); q0 = f0.cross(J("finger5-1") - J("finger2-1")) * -sg; q0 = (q0 - f0 * q0.dot(f0)).normalized()
    p.pose["finger1-1." + side] = (tuple(f0), curl[2] * sg)                                    # swings the thumb across in front of the fingers
    v = p.posed(); r = p.rest; arm = p.where("finger", "metacarpal", "wrist", "lowerarm") & (r[:, 0] * sg > 0); x = np.abs(r[:, 0]); xw = abs(w0.x)
    leather = mat("work glove", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(90, 8, .7), [(.38, 0.0), (.72, .8)]), "#4a4135", "#1c1813"), Roughness=.8, Sheen_Weight=.2, Normal=n.bump(n.math("ADD", n.noise(420, 5), n.math("MULTIPLY", n.noise(60, 5), 1.6)), .8, .002))); shirt = cloth("work shirt", "#29406a", "#121a2b", .9, 60)
    g = dress_up(shell(p, arm & (x < 9) & (p.where("finger", "metacarpal", "wrist") | (x > xw - .045)), "glove", leather, .0035, "body", v, 1), .0022, 2, .0022, 60); c = dress_up(shell(p, p.where("lowerarm") & (r[:, 0] * sg > 0) & (x < xw - .012), "cuff", shirt, lambda c_: .013 + .004 * np.sin(c_[:, 0] * 90), "body", v, 1), .004, 2, .010, 24)
    f, q = Vector(fingers).normalized(), Vector(palm).normalized(); q = (q - f * q.dot(f)).normalized(); m = lambda a, b: Matrix((a, b, a.cross(b))).transposed(); R3 = (m(f, q) @ m(f0, q0).transposed()).to_4x4(); T = Matrix.Translation(Vector(wrist)) @ R3 @ Matrix.Translation(-w0)
    for o in (g, c): o.matrix_world = T
    for n in ("finger1-3", "finger2-3", "finger5-3"): e = T @ p.frames()[n + "." + side] @ J(n, "tail"); print(side, n, "at %.0f %.0f, %.0f mm in front" % (e.x / M + W / 2, H / 2 - e.z / M, -e.y * 1000))
    return [g, c]
def shoot_front(name, w, samples, k):
    sc = bpy.context.scene; c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.sensor_fit = "HORIZONTAL"; c.ortho_scale = W * M; o = link("c", c); o.location = (0, -2, 0); o.rotation_euler = (math.pi / 2, 0, 0); sc.camera = o; r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = round(W * k), round(H * k), 100; r.film_transparent = True
    q = sc.cycles; q.device = "CPU"; q.samples = samples; q.use_denoising = True; q.max_bounces = 4; q.sample_clamp_indirect = 4; s = r.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGBA"; s.color_depth = "32"; sc.view_settings.view_transform = "Raw"; r.filepath = os.path.join(CACHE, name + ".exr"); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath, check_existing=False); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
def main(pv):
    k = 1.25 if pv else K; reset(5); limit(); world("#5a6a86", "#46536b", "#2b2f38", .35); area((-.5, -.9, .75), (0, 0, .02), .45, 13, kelvin(4400)); area((0, -.9, -.45), (0, 0, -.12), .4, 3.0, kelvin(3600)); area((.75, -.35, -.05), (.1, 0, -.05), .30, 2.6, (.25, .42, 1, 1)); area((-.75, -.35, -.10), (-.1, 0, -.05), .30, 2.0, (1, .20, .12, 1)); paper_ = sheet(); p = Person(MARCUS, {})
    hands_ = hand(p, "L", (SX(77), .056, SZ(620)), (.62, .12, .78), (.05, -1, .15), (7, 14, 15)) + hand(p, "R", (SX(W - 78), .058, SZ(630)), (-.58, .14, .80), (-.05, -1, .15), (7, 12, 16)); a = shoot_front("war", W, 24 if pv else 160, k); paper_.is_holdout = True; b = shoot_front("warh", W, 4 if pv else 32, k)[..., 3:4]
    g = grade(a, 1.0, .95, 0, 2, .006).astype(np.float32) / 255; svg = '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"><g transform="translate(%g %g)">%s</g></svg>' % (W, H, W, H, PX0, PY0, printed()); im = chrome(svg, W, H, k, os.path.join(CACHE, "print.png")); q = np.asarray(im.resize((g.shape[1], g.shape[0]), Image.LANCZOS) if im.size != (g.shape[1], g.shape[0]) else im, np.float32) / 255
    Y, X = np.mgrid[0:g.shape[0], 0:g.shape[1]].astype(np.float32) / k; v = (Y - PY0) / PH * 3 + .010 * np.sin(X / 47); on = ((X > PX0) & (X < PX0 + PW) & (Y > PY0) & (Y < PY0 + PH))[..., None] * (1 - np.clip(b, 0, 1))              # the two folds: each third catches the light a little differently
    d = [(v - i) * PH / 3 for i in (1, 2)]; fold = 1 + .045 * (np.sin(math.pi * v) * np.where(np.floor(v) % 2 == 0, 1, -1)) + sum(.10 * np.exp(-((e - 1.0) / .8) ** 2) - .17 * np.exp(-((e + .5) / .9) ** 2) - .05 * np.exp(-np.abs(e + 1) / 9) * (e < 0) for e in d); g[..., :3] *= 1 + (fold[..., None] - 1) * on
    al = q[..., 3:4] * (1 - np.clip(b, 0, 1)); ink = q[..., :3] * (.35 + .65 * g[..., :3] / .86); g[..., :3] = g[..., :3] * (1 - al) + ink * al; g = (g.clip(0, 1) * 255 + .5).astype(np.uint8)
    if pv: bg = Image.new("RGBA", (g.shape[1], g.shape[0]), (18, 19, 24, 255)); bg.alpha_composite(Image.fromarray(g, "RGBA")); bg.save(os.path.join(CACHE, "pv_warrant.png")); return
    INDEX["c_warrant"] = [W, H, W / 2, H / 2]; print("c_warrant", save(g, "c_warrant", quality=88) // 1024, "KB"); write_index()
if __name__ == "__main__": main("preview" in sys.argv)
