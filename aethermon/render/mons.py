"""The four creatures of part 1. Each is built looking along +x, z up, standing on z = 0, about one unit tall, by a function of the
moment in its idle loop (0..1). python3 mons.py rough [names] | loops [names] | pick
  Fiddlamb  nature: a stubborn ram lamb in a moss coat. Its horns are fern shoots: one still rolled up, one already open.
  Quindle   fire:   a porcupine whose quills are matches. One is lit, one is burnt out.
  Skiffin   water:  a mudskipper whose back fin is the sail of a small boat.
  Jerby     plain:  a jerboa that runs everything as a race. Its tail tuft is a chequered flag."""
from sculpt import *
from topdown import grade
from PIL import Image
import fcntl
S = lambda t, lag=0.0: math.sin(math.tau * (t - lag))
def eye(name, at, look, r, parts, squash=.35):
    """flat round pieces laid on each other like enamel: (radius share, colour, shift y, shift z, stretch y, stretch z)"""
    A = aim(look); at = V3(at)
    for i, (k, col, sy, sz, ky, kz) in enumerate(parts):
        c = at + A @ V3((r * .12 * i, sy * r, sz * r)); f = egg((0, 0, 0), (r * squash * (1 - .08 * i), r * k * ky, r * k * kz))
        b = r * k * max(ky, kz) * 1.15; mesh("%s%d" % (name, i), f, (-r, -b, -b), (r, b, b), r * .06, plain("eye" + col, col, .22), rot=A, at=c)

def skin(f, a, d):
    """where a line from a (inside f) along d comes out"""
    a, d = V3(a), V3(d) / np.linalg.norm(d); r = 0.0
    for _ in range(60): r += -float(f((a + d * r)[None])[0]) * .7
    return a + d * r
def lidded(name, H, o, c, look, w, s, white, pupil, lidcol, level, slope, shape=(.60, .85, 1.1), sink=0.0):
    """an enamel eye under a heavy lid. level = height of the lid's edge in eye radii, slope = how much it drops towards the nose, shape = pupil size, width, height"""
    A = aim(look); lid = plane((0, 0, level * w), (0, -s * slope, 1)); c = V3(c) - A[:, 0] * sink * w; B = ((-.7 * w,) + (-1.4 * w,) * 2, (.8 * w,) + (1.4 * w,) * 2)
    for i, (rr, ky, kz, col) in enumerate(((1, 1, 1, white), (shape[0], shape[1], shape[2], pupil))):
        f = both(egg((.06 * i * w, -s * .16 * i * w, -.08 * i * w), (.42 * w, w * rr * ky, w * rr * kz)), lid, .003); mesh("%s%d" % (name, i), f, *B, .0038, plain("eye" + col, col, .28), rot=H @ A, at=o + H @ (c + A @ V3((.14 * i * w, 0, 0))))
    mesh(name + "lid", both(egg((0, 0, 0), (.56 * w, w * 1.13, w * 1.2)), lambda p: -lid(p), .006), *B, .0038, plain("lid" + lidcol, lidcol, .6), rot=H @ A, at=o + H @ c)

# ------------------------------------------------------------------ Fiddlamb
def coil(c, side, r0, turns, start, w0, w1, n=60, lean=0.0, sq=1.0):
    """a fern shoot rolled up in a plane that faces sideways; ends in its middle"""
    out = []
    for u in np.linspace(0, 1, n):
        a = start + turns * math.tau * u; r = r0 * (1 - u) ** .8 + .012; x = r * math.cos(a); z = r * math.sin(a) * sq
        out.append((c[0] + x, c[1] + side * (.05 * u + lean * z), c[2] + z, w0 + (w1 - w0) * u))
    return out
def spun(P, c, deg):
    """points turned about an upright line through c"""
    M = turn("Z", deg); c = V3(c); return [(*(M @ (V3(p[:3]) - c) + c), p[3]) for p in P]
def fiddlamb(t):
    b = S(t); by = .012 * b; hd = .010 * S(t, .12); bark, moss, deep, lime = "#4a382c", "#6d9a36", "#3f6a2a", "#c3d955"
    # ---- coat: heavy shoulders, narrow rump, moss lying in three layers like thatch
    by -= .10      # short legs: a lamb, not a cow
    core = join(.20, egg((.08, 0, .52 + by), (.31, .27 + .012 * b, .28)), egg((-.27, 0, .48 + by), (.23, .21, .21)))
    def layer(off, z0, slope, amp, n, ph):
        def hem(p): th = np.arctan2(p[:, 1] * 1.25, p[:, 0] + .08); return z0 + by + slope * (p[:, 0] + .1) + .8 * np.abs(p[:, 0] + .08) ** 3 - amp * np.abs(np.sin(n * th * .5 + ph))
        g = lambda p: (hem(p) - p[:, 2]) * .75
        flare = lambda p: core(p) - off - .035 * np.clip(1 - (p[:, 2] - hem(p)) / .16, 0, 1)
        return both(flare, g, .035)
    for i, l in enumerate([(.020, .33, .10, .085, 15, .3), (.050, .47, .13, .085, 13, 1.1), (.080, .625, .15, .080, 11, .2)]):
        mesh("coat%d" % i, layer(*l), (-.75, -.55, .05), (.62, .55, 1.1), .007, paint("moss%d" % i, (deep, "#55822f", moss)[i], (), .8))
    # ---- legs: planted, near front hoof lifted as if to paw
    lift = .015 * max(0, S(t, .1)); legs = [((.20, .16, .30), (.35, .19, .20), (.34, .21, .100 + lift)), ((.15, -.15, .30), (.17, -.17, .16), (.16, -.18, .05)), ((-.32, .13, .30), (-.37, .16, .16), (-.34, .17, .05)), ((-.27, -.13, .30), (-.30, -.16, .16), (-.25, -.17, .05))]
    for i, (a, k, q) in enumerate(legs):
        d = V3(q) - V3(k); d /= norm(d); h = V3(q) + d * .045; f = join(.03, hose([(*a, .095), (*k, .072), (*q, .062)], 10), bone(V3(q) - d * .02, h, .072, .092)); f = cut(f, plane((0, 0, .001), (0, 0, 1)), .02) if i else cut(f, plane(h + d * .02, -d), .02)
        mesh("leg%d" % i, f, V3(np.minimum.reduce([a, k, h])) - .13, V3(np.maximum.reduce([a, k, h])) + .13, .007, paint("bark", bark, ["#dcc79c"], .6), [lambda p, q=V3(q), d=d: -((p - q) @ d) + .005])
    # ---- head: large, low, pushed forward: the straight nose of a ram
    H = turn("Z", 14) @ turn("X", -8) @ turn("Y", 2 * S(t, .12)); o = V3((.37, .02, .72 + by + hd)); pl = dict(rot=H, at=o)
    skull = join(.12, egg((.06, 0, .05), (.22, .215, .20)), bone((.14, 0, .02), (.34, 0, -.16), .160, .105), egg((.36, 0, -.175), (.100, .112, .086)))
    side = lambda p: np.stack([p[:, 0], np.abs(p[:, 1]), p[:, 2]], 1)
    mouth = lambda p: hose([(.475, -.03, -.215, .007), (.465, .045, -.212, .008), (.41, .094, -.200, .008), (.34, .118, -.170, .006)], 14)(p)
    nos = lambda p: egg((.445, .040, -.128), (.024, .019, .012), turn("X", 30))(side(p))
    mesh("head", cut(cut(skull, mouth, .008), nos, .008), (-.22, -.3, -.38), (.6, .3, .32), .006, paint("face", bark, ["#dcc79c", "#24170f"], .6), [lambda p: egg((.44, 0, -.21), (.155, .20, .115), turn("Y", 14))(p), lambda p: np.minimum(mouth(p), nos(p)) - .004], **pl)
    for s in (1, -1):
        lidded("eye%d" % s, H, o, skin(skull, (.14, 0, .06), (.42, s * .9, .02)), (.62, s * .78, .02), .080, s, "#f8edcf", "#1c130d", "#382a20", .52 if s > 0 else .58, .16, (.74, 1.0, .40), -.22)
        mesh("ear%d" % s, cut(join(.04, egg((0, s * .11, 0), (.065, .13, .032)), egg((.0, s * .20, -.004), (.035, .075, .02))), egg((.02, s * .13, .035), (.04, .10, .022)), .015), (-.1, -.35, -.1), (.1, .35, .1), .006, paint("bark", bark, ["#dcc79c"], .6), [lambda p: p[:, 2] * 0 + 1], rot=H @ turn("Z", s * 30) @ turn("X", s * (-30 - 5 * S(t, .25))), at=o + H @ V3((-.05, s * .17, .01)))
    lock = join(.02, *[bone((.02 + .02 * i, y, .19), (.17 + .03 * i, y * 1.5 + .02, .235 - .05 * i), .075, .022) for i, y in enumerate((-.055, .05, .0))]); mesh("lock", lock, (-.12, -.25, .02), (.35, .25, .38), .006, plain("moss3", moss, .8), **pl)
    # ---- the horns: a rolled fern shoot on its left, an open one on its right
    u = 3 * S(t, .2); grow = lambda p: p[:, 0] * 0 + 1; c = (-.04, .24, .245)
    near = spun(coil(c, 1, .215, 2.0, math.radians(-150), .078, .034, 70), c, -32); near = [(.03, .08, .13, .066)] + near[2:]
    beads = [egg(V3(p[:3]) + (V3(p[:3]) - V3(c)) / max(.02, np.linalg.norm(V3(p[:3]) - V3(c))) * p[3] * .75, (p[3] * .55,) * 3) for p in near[6:46:4]]
    mesh("horn1", join(.02, hose(near, 110, False), *beads), (-.45, -.15, -.15), (.4, .6, .65), .006, paint("lime", lime, (), .5), rot=H @ turn("Y", -u * .5), at=o)
    st = [(.03, -.08, .13, .064), (.0, -.17, .26, .056), (-.03, -.25, .42, .046), (-.06, -.29, .58, .036)]; q = V3((.70, .71, 0)); e = V3(st[-1][:3]); ax = V3((-.71, .70, 0)); P = smooth(st, 17); f = [hose(st, 20)]
    tip = [(*(e + ax * (.085 - .085 * (1 - v) ** .8 * math.cos(v * 7.6)) + V3((0, 0, 1)) * (.085 * (1 - v) ** .8 * math.sin(v * 7.6) + .01 * v)), .036 - .016 * v) for v in np.linspace(0, .97, 40)]; f.append(hose(tip, 50, False))
    for i, (j, w) in enumerate(((5, .150), (9, .125), (12, .100), (15, .075))):
        d = V3(P[j + 1][:3] - P[j - 1][:3]); d /= norm(d); sd = np.cross(d, q); sd /= norm(sd)
        for k in (1, -1): g = sd * k + d * .45; g /= norm(g); f.append(egg(V3(P[j][:3]) + g * w * .85, (w * .80, w * .36, .020), aim(g, q)))
    mesh("horn2", join(.014, *f), (-.45, -.6, 0), (.35, .15, .85), .006, paint("lime", lime, (), .5), rot=H @ turn("Y", -u), at=o)
    mesh("tail", hose(coil((-.60, .02, .56 + by), 1, .080, 1.3, math.radians(-40), .040, .024, 30), 40, False), (-.8, -.15, .4), (-.4, .15, .8), .006, paint("lime", lime, (), .5))

# ------------------------------------------------------------------ Quindle
def flame(at, h, t):
    """a paper-cut flame: one orange piece, one yellow piece showing through on both sides"""
    sw = .10 * S(t) + .05 * S(2 * t, .2)
    for k, col, w, dp in ((1, "#f0641c", 1, .30), (.60, "#ffbf3d", .60, .75)):
        P = [(0, 0, .16 * k * h, .24 * h * w), (sw * .1 * h, 0, .40 * k * h, .20 * h * w), (sw * .5 * h, 0, .70 * k * h, .10 * h * w), (sw * 1.0 * h, 0, (1.0 + .05 * S(2 * t)) * k * h, .012 * h)]
        f = join(.04 * h, hose(P, 14), hose([(.10 * h * w, 0, .2 * k * h, .13 * h * w), (.22 * h * w, 0, .45 * k * h, .07 * h * w), ((.19 + sw) * h * w, 0, .68 * k * h, .01 * h)], 8))
        mesh("flame" + col, lambda p, f=f, dp=dp: f(p * V3((1, 1 / dp, 1))) * dp, (-.5 * h, -.4 * h, -.15 * h), (.5 * h, .4 * h, 1.25 * h), .005, mat("fl" + col, lambda n, col=col: n("ShaderNodeEmission", Color=col, Strength=1.15)), at=V3(at), rot=turn("Z", 133))
def quindle(t):
    b = S(t); br = 1 + .016 * b; coal, cream, wood, red, ash = "#4e3c45", "#f0d5a2", "#e6be7c", "#d23a22", "#1f1a1c"; hd = .012 * S(t, .1)
    # ---- body: short and broad, weight on its right hip
    body = join(.14, egg((-.04, -.01, .25), (.27 * br, .28 * br, .245)), egg((.02, .01, .44), (.205, .215 * br, .18)))
    thigh = join(.05, egg((.09, .20, .15), (.17, .105, .14), turn("Y", 20)), egg((.10, -.21, .15), (.17, .105, .14), turn("Y", 20)))
    mesh("body", cut(join(.045, body, thigh), plane((0, 0, .004), (0, 0, 1)), .01), (-.45, -.45, -.02), (.45, .45, .75), .007, paint("coal", coal, [cream], .7), [lambda p: egg((.23, 0, .30), (.14, .165, .20))(p)])
    foot = join(.02, *[g for s, a in ((1, 22), (-1, -10)) for g in ([egg((.24, s * .22, .05), (.13, .075, .055), turn("Z", a))] + [egg(V3((.24, s * .22, .045)) + turn("Z", a) @ V3((.115, .05 * (i - 1), 0)), (.045, .030, .038)) for i in range(3)])])
    mesh("feet", cut(foot, plane((0, 0, .003), (0, 0, 1)), .005), (-.1, -.45, -.03), (.5, .45, .15), .006, plain("ash", ash, .7))
    # ---- head: big blunt nose, sly eyes, small ears set wide
    H = turn("Z", 6) @ turn("X", 8) @ turn("Y", 2.0 * S(t, .1)); o = V3((.10, 0, .67 + hd)); pl = dict(rot=H, at=o)
    head = join(.10, egg((-.01, 0, .035), (.225, .235, .195)), egg((.185, 0, -.045), (.150, .165, .125)), egg((.265, 0, .01), (.075, .085, .08)))
    grin = lambda p: hose([(.335, -.115, -.07, .005), (.345, -.04, -.105, .008), (.335, .05, -.105, .009), (.27, .135, -.075, .010), (.20, .175, -.02, .007)], 22)(p)
    mask = lambda p: join(.05, egg((.27, 0, -.075), (.20, .235, .11)), egg((.20, 0, -.13), (.16, .20, .10)))(p)
    mesh("head", cut(head, grin, .010), (-.3, -.32, -.25), (.46, .32, .3), .006, paint("coalhead", coal, [cream, ash], .65), [mask, lambda p: grin(p) - .005], **pl)
    mesh("nose", join(.04, egg((.335, 0, .040), (.050, .082, .048)), egg((.32, 0, .01), (.04, .045, .045))), (.2, -.15, -.1), (.45, .15, .15), .005, plain("nose", ash, .3), **pl)
    mesh("teeth", join(0, block((.322, .022, -.142), (.012, .0185, .036), .007), block((.324, -.019, -.142), (.012, .0185, .036), .007)), (.25, -.05, -.2), (.37, .06, -.08), .004, plain("teeth", "#fff4d8", .35), **pl)
    for s in (1, -1):
        lidded("eye%d" % s, H, o, skin(head, (.05, 0, .05), (.62, s * .80, .20)), (.78, s * .62, .10), .068, s, "#ffd87a", ash, "#2c2327", .44 if s > 0 else .26, .26)
        mesh("ear%d" % s, cut(egg((0, 0, 0), (.035, .062, .062)), egg((.035, 0, 0), (.028, .040, .040)), .015), (-.1, -.1, -.1), (.1, .1, .1), .005, plain("ash", ash, .7), rot=H @ turn("Z", s * 40), at=o + H @ V3((-.02, s * .215, .115)))
    # ---- the matches: a neat crest in three rows. One lit, one burnt out, one being drawn like an arrow
    grab = V3((-.10, .34, .80)); gd = V3((-.42, .52, .78)); gd /= norm(gd); M = []
    for row, (x, z, cnt, sp, tilt, ln) in enumerate([(-.03, .84, 3, 27, 8, .42), (-.19, .66, 4, 27, 34, .54), (-.25, .46, 5, 27, 60, .47)]):
        for i in range(cnt):
            k = i - (cnt - 1) / 2; a = math.radians(tilt + 2.2 * S(t, .18 + .05 * row)); r = math.radians(k * sp); d = V3((-math.sin(a) * math.cos(r * .8), math.sin(r), math.cos(a) * math.cos(r) + .12 * row * abs(k) * .3)); d /= norm(d)
            p0 = V3((x + .02 * k * k, k * .085, z - .012 * k * k + hd)) - d * .05 if row == 0 else skin(body, (-.04, 0, z - .19), V3((d[0], d[1], .10 + .04 * abs(k)))) - d * .035; kind = {(0, 1): "lit", (0, 2): "burnt"}.get((row, i), "new")
            if (row, i) == (1, 3): d = gd; p0 = grab - gd * .20 + V3((0, 0, .012 * S(t, .1)))
            M.append((p0, d, ln * (1.18 if kind == "lit" else 1 - .04 * abs(k)), kind))
    for n, (p0, d, l, kind) in enumerate(M):
        A = aim(d, (0, 1, 0)); put = dict(rot=A, at=p0); q = .027
        if kind == "burnt":
            mesh("m%d" % n, block((l * .27, 0, 0), (l * .27, q, q), .005), (-.02, -.05, -.05), (l, .05, .05), .005, paint("stick", wood, [ash], .6), [lambda p, l=l: l * .40 + .012 * np.sin(p[:, 1] * 160) - p[:, 0]], **put); e = p0 + d * l * .5
            C = [(*e, .026), (*(e + d * l * .24 + V3((0, 0, .01))), .023), (*(e + d * l * .44 + V3((-.03, .05, .02))), .020), (*(e + d * l * .50 + V3((-.09, .12, .02))), .033)]; C_ = np.array(C); mesh("mb", hose(C, 14), C_.min(0)[:3] - .06, C_.max(0)[:3] + .06, .005, plain("ash", ash, .7)); continue
        lit = kind == "lit"; mesh("m%d" % n, block((l / 2, 0, 0), (l / 2, q, q), .005), (-.02, -.05, -.05), (l + .03, .05, .05), .006, paint("stick", wood, [ash], .6), [lambda p, l=l, e=.86 if lit else 9: l * e - p[:, 0]], **put)
        mesh("h%d" % n, join(.02, egg((l + .015, 0, 0), (.064, .052, .052)), egg((l - .02, 0, 0), (.034, .040, .040))), (l - .08, -.08, -.08), (l + .1, .08, .08), .005, plain("ash", ash, .7) if lit else plain("red", red, .6), **put)
        if lit: flame(p0 + d * l, .34, t)
    # ---- arms: left hand over the shoulder on a match, right hand on the hip
    up = V3((0, 0, .012 * S(t, .1))); g = grab + up
    P = [(.06, .17, .47, .066), (.14, .34, .52, .056), (.06, .43, .70, .050), (*(g + V3((.045, .03, -.02))), .044)]; mesh("armL", join(.03, hose(P, 14), egg(g + V3((.01, .012, 0)), (.062, .060, .055)), *[bone(g + gd * (.03 * i - .03) + V3((.03, .045, 0)), g + gd * (.03 * i - .03) + V3((-.052, .012, 0)), .023, .019) for i in range(3)]), (-.3, .05, .3), (.35, .6, 1.0), .006, paint("arm", coal, [ash], .7), [lambda p: norm(p - g) - .105])
    P = [(.05, -.18, .47, .066), (-.02, -.37, .40, .054), (.13, -.315, .27, .048)]; mesh("armR", join(.03, hose(P, 12), egg((.15, -.30, .265), (.06, .045, .045))), (-.2, -.5, .1), (.35, 0, .65), .006, paint("arm", coal, [ash], .7), [lambda p: p[:, 2] - .255])

# ------------------------------------------------------------------ Skiffin
def skiffin(t):
    b = S(t); blue, cream, sail, deep = "#2c7fae", "#f0e2bf", "#f0ac2e", "#1c5478"; up = .014 * b
    wag = lambda u: .05 * S(t, .15 + .25 * u) * u
    # ---- body: big head propped up on its fins, tail curling round to its left
    sp = [(.34, 0, .36 + up, .215), (.10, -.01, .30 + up * .7, .205), (-.16, -.03, .20, .165), (-.42, .02 + wag(.5), .125, .115), (-.62, .15 + wag(.8), .09, .075), (-.72, .32 + wag(1), .085, .045)]
    trunk = hose(sp, 70); H = turn("Z", 14) @ turn("Y", -4 + 1.5 * S(t, .08)); o = V3((.36, 0, .38 + up * 1.2)); pl = dict(rot=H, at=o)
    face = join(.08, egg((.05, 0, .0), (.27, .275, .215)), egg((.17, 0, -.065), (.19, .255, .125)))
    jaw = lambda p: hose([(.09, .31, -.055, .010), (.24, .245, -.030, .013), (.36, .09, -.050, .013), (.37, -.08, -.055, .013), (.28, -.22, -.060, .012), (.14, -.29, -.085, .009)], 26)(p)
    whole = join(.10, trunk, moved(lambda p: face(p @ H), o)); lip = moved(lambda p: jaw(p @ H), o)
    whole = cut(cut(whole, lip, .014), plane((0, 0, .012), (0, 0, 1)), .02)
    line = lambda p: p[:, 2] - (.20 + .16 * np.clip((p[:, 0] - .05) / .5, 0, 1)) + .30 * np.clip(-p[:, 0] - .1, 0, 1) ** 1.2 - .02
    bel = lambda p: np.maximum(line(p), -(p[:, 0] + .62)); spots = lambda p: np.minimum.reduce([np.hypot(p[:, 0] - x, (p[:, 1] - .3 * np.clip(-p[:, 0] - .3, 0, 1)) * 1.0 - y) - r for x, y, r in SPOTS])
    mesh("body", whole, (-.85, -.45, -.02), (.75, .60, .75), .008, paint("skiff", blue, [cream, deep, "#12384f"], .42), [bel, lambda p: np.maximum(spots(p), .05 - bel(p)), lambda p: lip(p) - .006])
    # ---- eyes on top, half shut
    for s in (1, -1):
        c = V3((.10, s * .105, .215)); mesh("bulb%d" % s, join(.05, egg(c, (.088, .088, .088)), egg(c - V3((0, 0, .07)), (.09, .085, .07))), (-.1, -.3, 0), (.3, .3, .4), .006, paint("lid", blue, [deep], .42), [lambda p: p[:, 0] * 0 + 1], **pl)
        lk = H @ V3((.88, s * .42, -.04)); e = o + H @ (c + V3((.05, s * .022, -.006))); eye("eye%d" % s, e, lk, .066, [(1, "#fbf3dc", 0, 0, 1, 1), (.72, "#132430", -.10 * s, .0, 1, 1.0)], .8)
        lid = both(fat(egg(c, (.088, .088, .088)), .010), plane(c + V3((.03, 0, .004 if s > 0 else .022)), (.30, 0, -1)), .008); mesh("lid%d" % s, lid, (-.05, -.3, .1), (.3, .3, .4), .005, paint("lid2", deep, (), .42), **pl)
    # ---- arms: fins used as elbows
    for s in (1, -1):
        r = V3((.22, s * .20, .24)); k = V3((.26, s * .37, .17 + up * .5)); w = V3((.36, s * .43, .035)); mesh("arm%d" % s, hose([(*r, .085), (*k, .066), (*w, .045)], 12), (0, -.6, -.02), (.6, .6, .5), .007, paint("arm", blue, (), .42))
        pts = []
        for j in range(5):
            row = []
            for i in range(15): a = math.radians(-62 + 124 * i / 14) + math.atan2(s * .32, 1); rr = (.05 + .19 * j / 4) * (1 + (.09 * abs(math.sin(i * math.pi / 14 * 3.5)) if j == 4 else 0)); row.append((w[0] - .03 + rr * math.cos(a), w[1] + rr * math.sin(a), .034 - .022 * j / 4 + .006 * math.cos(i * math.pi)))
            pts.append(row)
        sheet("fin%d" % s, pts, paint("sail", sail, [deep], .5), .016, [lambda u, v: 1])
    # ---- the sail: five spars, a triangular skin, one patch
    wind = lambda u, v: (.075 + .030 * S(t, .1 + .3 * v)) * math.sin(math.pi * min(1, u * 1.02)) ** .8 * v
    root = [(.14, .50), (.02, .455), (-.12, .385), (-.27, .29), (-.43, .20)]; tips = [(.02, 1.13), (-.20, 1.10), (-.41, .93), (-.58, .70), (-.69, .45)]
    q = lambda P, u: smooth([(*a, 0) for a in P], 41)[int(round(u * 40))]; G = []
    for j in range(17):
        v = j / 16; row = []
        for i in range(41):
            u = i / 40; a, c = q(root, u), q(tips, u); sc = 1 - .10 * abs(math.sin(u * 4 * math.pi)) * v ** 3; x = a[0] + (c[0] - a[0]) * v * sc; z = a[1] - .04 + (c[1] - a[1] + .04) * v * sc + up * .6; row.append((x, -.02 + wind(u, v) + (.03 * u if u > .5 else 0), z))
        G.append(row)
    sheet("sail", G, paint("sailcloth", sail, [cream, deep], .6), .012, [lambda u, v: abs(v - .60) - .085, lambda u, v: .955 - v])
    for i in range(5):
        k = i * 10; col = plain("spar", deep, .45); P = [Vector(G[j][k]) for j in range(0, 17, 2)] + [Vector(G[16][k]) + (Vector(G[16][k]) - Vector(G[14][k])) * .35]; r = .017 if i else .024
        mesh("spar%d" % i, hose([(*p, r * (1 - .4 * j / 9)) for j, p in enumerate(P)], 16), np.min(P, 0) - .04, np.max(P, 0) + .04, .006, paint("lid2", deep, (), .42))
    # ---- tail fin
    e = V3(sp[-1][:3]); d = V3((-.30, 1, .1)); d /= norm(d); T = []
    for j in range(7): T.append([tuple(e - d * .03 + (d * math.cos(a) * .27 + V3((0, 0, 1)) * math.sin(a) * .30 + V3((-1, 0, 0)) * .03 * math.sin(3 * a)) * (j / 6) * (1 + .05 * abs(math.sin((a + .5) * 5)) * (j == 6))) for a in np.linspace(-.38, 1.35, 25)])
    sheet("tailfin", T, paint("tailcloth", sail, [deep], .5, .02), .014, [lambda u, v: .90 - v if v < .99 else -1])
SPOTS = [(.30, .17, .030), (.16, -.19, .040), (.05, .17, .044), (-.08, -.155, .046), (-.17, .115, .036), (-.29, -.105, .034), (-.37, .06, .028), (-.03, -.07, .030), (-.46, -.02, .024), (.22, -.10, .026)]

# ------------------------------------------------------------------ Jerby
def jerby(t):
    b = S(t); sand, cream, ink = "#d8953f", "#f8ecd2", "#2a2526"; up = .020 * b; bob = V3((-.02, 0, up)); hy = turn("Y", 2.0 * S(t, .1))
    # ---- head and body are one egg, tipped into the start; two racing stripes run from the nose over the back
    B = turn("Y", -14) @ turn("Z", 0); o = V3((0, 0, .80)) + bob; pl = dict(rot=turn("Z", 6) @ turn("X", 5) @ B @ hy, at=o); H = pl["rot"]
    drop = join(.10, egg((.02, 0, .0), (.30, .225, .215 + .003 * b)), egg((-.17, 0, -.05), (.19, .175, .165)), bone((.22, 0, -.02), (.37, 0, -.045), .115, .048))
    lip = lambda p: hose([(.385, .012, -.088, .006), (.33, .072, -.098, .008), (.255, .125, -.075, .008), (.20, .165, -.03, .005)], 16)(p)
    stripe = lambda p: np.maximum(np.abs(np.abs(p[:, 1]) - .044) - .021, np.maximum(-.02 - p[:, 2], p[:, 0] - .335))
    mesh("body", cut(drop, lip, .008), (-.45, -.3, -.3), (.5, .3, .3), .006, paint("sand", sand, [cream, cream, ink], .6), [lambda p: p[:, 2] + .045 - .10 * np.clip(p[:, 0], -.1, 1) - .16 * np.clip(-p[:, 0] - .1, 0, 1), stripe, lambda p: lip(p) - .003], **pl)
    mesh("nose", egg((.415, 0, -.036), (.030, .042, .030)), (.3, -.1, -.1), (.5, .1, .1), .004, plain("nose", ink, .3), **pl)
    for s in (1, -1):
        lidded("eye%d" % s, H, o, skin(drop, (.12, 0, .03), (.45, s * .88, .10)), (.62, s * .78, .06), .068, s, "#fffaf0", ink, "#bd7a2b", .46 if s > 0 else .34, .26)
        a = 5 * S(t, .22 + .06 * s); f = cut(join(.03, egg((0, 0, .25), (.032, .092, .235)), egg((0, 0, .04), (.045, .05, .08))), egg((.036, 0, .26), (.028, .064, .185)), .012)
        mesh("ear%d" % s, f, (-.1, -.12, -.05), (.1, .12, .52), .006, paint("earsand", sand, [cream], .65), [lambda p: np.maximum(egg((.03, 0, .26), (.036, .067, .19))(p), .004 - p[:, 0])], rot=H @ turn("Y", (-20 if s > 0 else -50) + a) @ turn("X", s * -20) @ turn("Z", s * 38), at=o + H @ V3((.01, s * .115, .165)))
        P = [(.14, s * .13, -.14, .034), (.22, s * .20, -.21, .027), (.30, s * .16, -.215 + .012 * s * S(t), .026)]; mesh("hand%d" % s, join(.02, hose(P, 10), egg(P[-1][:3], (.036, .034, .036))), (.05, -.3, -.3), (.5, .3, 0), .005, plain("cream", cream, .6), **pl)
    # ---- stilts: the right one planted, the left one drawn up for the first stride
    k = .02 * S(t, .1)
    L = {1: [(-.05, .12, .68, .120), (.17, .18, .56 + k, .075), (.03, .205, .34 + k, .036), (.0, .21, .255 + k, .034), (.13, .21, .25 + k, .042), (.30, .21, .30 + k, .038)], -1: [(-.10, -.12, .68, .120), (.05, -.17, .50, .070), (-.19, -.17, .28, .034), (-.20, -.17, .10, .033), (-.12, -.17, .040, .040), (.14, -.17, .038, .040)]}
    for s, P in L.items():
        P = [(p[0], p[1], p[2] + (up if i < 1 else up * .5 if i < 2 else 0), p[3]) for i, p in enumerate(P)]; e, w = V3(P[-1][:3]), V3(P[-2][:3]); d = (e - w) / norm(e - w); q = V3(P[2][:3])
        g = [hose(P, 110)] + [bone(e - d * .02, e + d * .065 + V3((0, .042 * i, 0)), .031, .020) for i in (-1, 0, 1)]
        mesh("leg%d" % s, cut(join(.02, *g), plane((0, 0, .004), (0, 0, 1)), .005), (-.4, -.35, -.02), (.5, .35, .85), .006, paint("legs", sand, [cream], .6), [lambda p, q=q: p[:, 2] - q[2] - .03])
    # ---- tail: a mast with a chequered flag streaming from its top
    w = lambda u: .9 * u * u * S(t, .12 + .2 * u); T = [(-.26, 0, .68 + up, .036), (-.46, 0, .55, .028), (-.66, .05 * w(.4), .56, .025), (-.76, .06 * w(.6), .74, .023), (-.78, .07 * w(.8), .95, .021), (-.75, .08 * w(.9), 1.13, .020), (-.71, .09 * w(1), 1.29, .019)]
    mesh("tail", join(.0, hose(T, 60), egg(T[-1][:3], (.030, .030, .030))), (-.9, -.2, .35), (-.1, .3, 1.4), .006, plain("sandtail", sand, .6)); C = smooth(T, 121); G = []
    for j in range(21):
        v = j / 20; p = V3(C[int(round(80 + 39 * v))][:3]); row = []
        for i in range(41): u = i / 40; row.append(tuple(p + V3((-.40 * u, .055 * math.sin(6.5 * u - math.tau * t) * u ** .7 + .10 * u, -.05 * u + .03 * math.sin(5 * u - math.tau * t) * u))))
        G.append(row)
    sheet("flag", G, paint("flag", "#fffaf0", [ink], .7, .02), .016, [lambda u, v: math.sin(u * 4 * math.pi) * math.sin(v * 3 * math.pi) + 1e-6])

# ------------------------------------------------------------------ pictures
ALL = {"fiddlamb": fiddlamb, "quindle": quindle, "skiffin": skiffin, "jerby": jerby}
def studio():
    world("#a9bccb", "#c9d2d6", "#a08f7c", .60); area((-2.2, -3.4, 5.6), (0, 0, .5), 2.6, 330, kelvin(5200)); area((3.5, 3.6, 4.0), (0, 0, .6), 1.6, 300, kelvin(6500)); area((4.0, -3.5, 1.2), (0, 0, .5), 3.0, 35, kelvin(4000))
def shot(name, w, h, ppu, heading, zc=.55, pitch=12, samples=48, xc=0.0, shadow=True, threads=2):
    """one picture of what stands in the scene, turned to a heading (degrees, 0 = to the right, 270 = to the viewer); the ground point is at the middle"""
    sc = bpy.context.scene
    for o in [o for o in sc.objects if o.type in ("LIGHT", "CAMERA") or o.name.startswith("floor")]: bpy.data.objects.remove(o)       # left from the shot before, when the same moment is seen from another side
    piv = sc.objects.get("piv") or link("piv", None)
    for o in list(sc.objects):
        if o.type in ("MESH", "CURVE") and o.name != "floor" and not o.parent: o.parent = piv
    piv.rotation_euler = (0, 0, math.radians(heading)); studio()
    if shadow: f = link("floor", bpy.data.meshes.new("floor")); f.data.from_pydata([(-.95, -.95, 0), (.95, -.95, 0), (.95, .95, 0), (-.95, .95, 0)], [], [(0, 1, 2, 3)]); f.data.materials.append(plain("floorm", "#b9b2a6", .9)); f.is_shadow_catcher = True
    a = math.radians(pitch); c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.sensor_fit = "HORIZONTAL"; c.ortho_scale = w / ppu; o = link("c", c); o.location = (xc, -10 * math.cos(a), zc + 10 * math.sin(a)); o.rotation_euler = (math.pi / 2 - a, 0, 0); sc.camera = o
    r = sc.render; r.engine = "CYCLES"; r.threads_mode = "FIXED"; r.threads = threads; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.film_transparent = True
    k = sc.cycles; k.device = "CPU"; k.samples = samples; k.use_adaptive_sampling = True; k.adaptive_threshold = .03; k.use_denoising = True; k.denoiser = "OPENIMAGEDENOISE"; k.max_bounces = 2; k.transparent_max_bounces = 6; k.caustics_reflective = k.caustics_refractive = False; k.seed = 3
    s = r.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGBA"; s.color_depth = "32"; sc.view_settings.view_transform = "Raw"
    os.makedirs(CACHE, exist_ok=True); r.filepath = os.path.join(CACHE, name + ".exr"); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath, check_existing=False); W_, H_ = im.size; b = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(b); bpy.data.images.remove(im); return b.reshape(H_, W_, 4)[::-1].copy()
FRONT, BACK, PICK = 232, 42, 248
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen", "mons")
SIZE = {"fiddlamb": (252, 341, 272), "quindle": (222, 304, 239), "skiffin": (252, 319, 272), "jerby": (236, 344, 270)}     # pixels per unit in the file: front, back, pick
def tidy(a, w, h, ppu, zc, pitch=12):
    """keeps the shadow close under the body and light, so the figure stands on any floor"""
    H, W = a.shape[:2]; y, x = np.mgrid[0:H, 0:W]; lum = a[..., :3].max(-1); al = a[..., 3]; sh = np.clip(1 - lum / np.maximum(al * .004, 1e-6), 0, 1) * (al < .97)
    cy = H / 2 + zc * math.cos(math.radians(pitch)) * ppu; r = np.hypot((x - W / 2) / (.60 * ppu), (y - cy + .03 * ppu) / (.20 * ppu)); f = np.clip((1 - r) / .6, 0, 1); f = f * f * (3 - 2 * f); k = 1 - sh * (1 - f * .85); a = a.copy(); a[..., 3] *= k; return a
def keep(entries):
    lock = open(os.path.join(CACHE, "index.lock"), "w"); fcntl.flock(lock, fcntl.LOCK_EX); p = os.path.join(OUT, "index.json"); d = json.load(open(p)) if os.path.exists(p) else {}; d.update(entries); json.dump(dict(sorted(d.items())), open(p, "w"), indent=1)
def write(name, im, ax, ay, scale=2.0, quality=88):
    """crop an rgba picture to what is in it and note it in the index; ax, ay = the anchor in its pixels"""
    os.makedirs(OUT, exist_ok=True); b = im.getchannel("A").point(lambda v: 255 if v > 2 else 0).getbbox(); im = im.crop(b); im.save(os.path.join(OUT, name + ".webp"), "WEBP", quality=quality, method=6, alpha_quality=92)
    r = lambda v: round(v / scale, 2); keep({name: {"file": name + ".webp", "w": r(im.width), "h": r(im.height), "ax": r(ax - b[0]), "ay": r(ay - b[1])}})
def take(name, tag, heading, ppu, samples, threads, zc=.66, scale=2.0):
    ppu *= scale / 2; w, h = int(ppu * 2.2) // 2 * 2, int(ppu * 2.04) // 2 * 2; a = tidy(shot("%s_%s" % (name, tag), w, h, ppu, heading, zc, samples=samples, threads=threads), w, h, ppu, zc)
    write("%s_%s" % (name, tag), Image.fromarray(grade(a, 1.0, 1.05, 0, 2, .003, 0)), w / 2, h / 2 + zc * math.cos(math.radians(12)) * ppu, scale)
if __name__ == "__main__":
    job = sys.argv[1]; smp = int(sys.argv[2]); thr = int(sys.argv[3]); names = sys.argv[4:] or list(ALL)
    for nm in names:
        f, b, p = SIZE[nm]
        if job == "rough":
            row = []
            for hd in (FRONT, BACK, 270): reset(); ALL[nm](.1); row.append(Image.fromarray(grade(tidy(shot("rough", 560, 560, 330, hd, .66, samples=smp, threads=thr), 560, 560, 330, .66), 1.0, 1.05, 0, 2, 0, 0)))
            im = Image.new("RGBA", (560 * 3 + 280, 560), "#8d8a80")
            for i, q in enumerate(row):
                im.alpha_composite(q, (560 * i, 0))
                if i < 2: a = np.asarray(q.resize((280, 280)))[..., 3]; k = np.zeros((280, 280, 4), np.uint8); k[..., 3] = (a > 200) * 255; im.alpha_composite(Image.fromarray(k), (1680, 280 * i))
            im.convert("RGB").save(os.path.join(CACHE, "rough_%s.png" % nm)); print(nm)
        else:
            reset(); ALL[nm](.25); take(nm, "pick", PICK, p, smp, thr)
            still = nm == "jerby"          # Jake's own is never seen from behind in part 1, so one picture serves all eight names
            for i in range(8):
                reset(); ALL[nm](i / 8); take(nm, "front_%d" % i, FRONT, f, smp, thr)
                if i == 0 or not still: take(nm, "back_%d" % i, BACK, b, smp, thr, scale=1.5)
                else: d = json.load(open(os.path.join(OUT, "index.json"))); keep({"%s_back_%d" % (nm, i): d[nm + "_back_0"]})
                print(nm, i, flush=True)
