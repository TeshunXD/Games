"""The duel's effects and the things you are given: python3 mons_items.py samples threads fx|items [names]"""
import mons
from mons import *
bronze = lambda: mat("bronze", lambda n: n.bsdf(Base_Color=n.mix(n.ramp(n.noise(3.2, 6, .62), [(.50, 0.0), (.70, .8)]), "#b0793a", "#5f8f7c"), Roughness=.42, Metallic=.75))
slate = lambda: mat("slab", lambda n: n.bsdf(Base_Color=n.mix(n.noise(5, 6), "#4b5a5e", "#6c7b7a"), Roughness=.75, Normal=n.bump(n.noise(16, 5), .25, .01)))
def flat(col): return mat("fl" + col, lambda n: n.bsdf(Base_Color=col, Roughness=.6, Emission_Color=col, Emission_Strength=.30))
ease = lambda u: 1 - (1 - min(1, max(0, u))) ** 2.2
def bar(name, a, b, ra, rb, m, k=.012):
    lo, hi = np.minimum(a, b) - max(ra, rb) - .02, np.maximum(a, b) + max(ra, rb) + .02; return mesh(name, bone(a, b, ra, rb), lo, hi, k, m)

# ------------------------------------------------------------------ effects: the picture plane is x (right) and z (up), u runs 0..1. All of them read the same from the left and from the right
def fx_bump(u):
    """a burst: a crooked star that opens from its middle and falls apart"""
    n = 9; g = ease(u * 1.9); hole = .90 * max(0, (u - .22) / .78) ** .8; rr = [(.92, .74, .98, .70, .88, 1.0, .72, .94, .78)[i] for i in range(n)]
    def star(k):
        P = [(k * (rr[i // 2] if i % 2 == 0 else .46) * math.cos(math.pi * i / n + .2), k * (rr[i // 2] if i % 2 == 0 else .46) * math.sin(math.pi * i / n + .2)) for i in range(2 * n)]
        def f(p):
            x, z = p[:, 0], p[:, 2]; d = np.full(len(p), 9., np.float32); ins = np.zeros(len(p), bool)
            for (ax, az), (bx, bz) in zip(P, P[1:] + P[:1]):
                ex, ez = bx - ax, bz - az; t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0, 1); d = np.minimum(d, np.hypot(x - ax - t * ex, z - az - t * ez)); ins ^= ((az > z) != (bz > z)) & (x < ex * (z - az) / (ez if abs(ez) > 1e-6 else 1e-6) + ax)
            return np.where(ins, -d, d)
        return f
    def piece(k, w, y):
        f = star(k); c = lambda p: np.hypot(p[:, 0], p[:, 2]) - (hole - w); return both(both(f, lambda p: -c(p), .03) if hole > 0 else f, lambda p: np.abs(p[:, 1] - y) - .05, .03)
    mesh("outer", piece(.98 * g + .05, 0, 0), (-1.05, -.1, -1.05), (1.05, .1, 1.05), .012, flat("#e0862f")); mesh("inner", piece(.74 * g + .04 + .24 * hole, .05, -.09), (-1.05, -.2, -1.05), (1.05, .1, 1.05), .012, flat("#fff2d2"))
def leaf(name, at, d, w, m): A = aim(d, (0, 1, 0)); mesh(name, egg((w * .8, 0, 0), (w, .035, w * .42)), (-w * .4, -.06, -w * .6), (w * 2, .06, w * .6), .010, m, rot=A, at=at)
def fx_frond(u):
    a0, a1 = 2.75, 2.75 - 3.5 * ease(u * 1.25); tail = a0 + (a1 - a0) * max(0, (u - .30) / .70) ** 1.3; P = []; m = flat("#b9d048"); d2 = flat("#6d9a36")
    for i in range(15): q = i / 14; a = tail + (a1 - tail) * q; r = .62 + .10 * q; P.append((r * math.cos(a), 0, r * math.sin(a) * .80, .020 + .040 * q))
    C = np.array(P); mesh("stem", hose(P, 40), C[:, :3].min(0) - .1, C[:, :3].max(0) + .1, .010, m)
    for i in range(1, 14):
        p, q = V3(P[i][:3]), V3(P[i + 1][:3]) if i < 14 else V3(P[i][:3]); d = q - p
        if norm(d) < .015: continue
        d = d / norm(d); s = V3((-d[2], 0, d[0]))
        for k in (1, -1): leaf("l%d%d" % (i, k), p, s * k + d * .3, .05 + .10 * i / 14, m if k > 0 else d2)
def fx_root(u):
    g = ease(u * 1.5); back = max(0, (u - .7) / .3); m = plain("rootbark", "#6f4c30", .7); t = flat("#b9d048")
    for i, (x, h, c, w) in enumerate(((-.72, .98, .62, .100), (-.40, .52, .30, .080), (.30, .66, -.30, .085), (.74, .88, -.50, .095))):
        k = min(1, max(0, g * 1.25 - .08 * i)) * (1 - back)
        if k < .08: continue
        P = [(x - .12 * c * math.sin(q * 3.1) + c * q ** 2.2, .05 * math.sin(5 * q + i), -.60 + h * 1.3 * math.sin(q * 1.75), w * (1 - .80 * q / k) + .012) for q in np.linspace(0, k, 9)]; C = np.array(P); mesh("r%d" % i, hose(P, 26), C[:, :3].min(0) - .16, C[:, :3].max(0) + .16, .010, m)
        if k > .6: leaf("rl%d" % i, V3(P[-3][:3]), (c, 0, .16), .10 * k, t)
    for i in range(7): a = i * 2.1; q = ease(u) * .5; bar("s%d" % i, V3((-.55 + .18 * i, 0, -.52 + q * abs(math.sin(a)) * (1.2 - u))), V3((-.52 + .18 * i, 0, -.50 + q * abs(math.sin(a)) * (1.2 - u))), .035 * (1 - u) + .006, .03 * (1 - u) + .006, plain("soil", "#4a3526", .9))
def tongue(name, x, z, h, t, col, y=0.0):
    f = join(.05 * h, hose([(0, 0, .12 * h, .20 * h), (.05 * h * S(t), 0, .42 * h, .17 * h), (-.08 * h * S(t, .2), 0, .74 * h, .08 * h), (.10 * h * S(t, .3), 0, 1.02 * h, .012)], 14), hose([(.12 * h, 0, .16 * h, .11 * h), (.24 * h, 0, .42 * h, .055 * h), (.22 * h + .05 * h * S(t), 0, .62 * h, .01)], 8))
    mesh(name, lambda p: f(p * V3((1, 3, 1))) / 3, (-.4 * h, -.1 * h, -.1 * h), (.45 * h, .1 * h, 1.15 * h), min(.012, .02 * h), mat("fl" + col, lambda n: n("ShaderNodeEmission", Color=col, Strength=1.1)), at=(x, y, z))
def fx_match(u):
    if u < .55:
        k = ease(u / .5); a, b = V3((-.72, 0, -.42)), V3((-.72 + 1.3 * k, 0, -.42 + .75 * k)); bar("streak", a + (b - a) * max(0, k - .75), b, .015, .095, flat("#f0641c")); bar("hot", a + (b - a) * max(0, k - .5), b + V3((0, -.10, 0)), .008, .052, flat("#ffe9a8"))
        for i in range(11): t = i / 11 * k; p = a + (b - a) * t + V3((.10 * math.sin(i * 4), 0, .12 * math.cos(i * 7) - .55 * (k - t) ** 1.5)) * (.4 + 1.2 * (k - t)); bar("sp%d" % i, p, p + V3((.02, 0, .03)), .036 * (1.1 - (k - t)), .030 * (1.1 - (k - t)), flat("#ffbf3d" if i % 2 else "#f0641c"))
    else:
        k = 1 - abs(u - .78) / .30; h = 1.25 * k; tongue("f1", -.02, -.62, h, u * 2, "#f0641c"); tongue("f2", -.01, -.60, h * .58, u * 2 + .3, "#ffbf3d", -.12)
def fx_blaze(u):
    for i, (x, d, h) in enumerate(((-.52, .18, .80), (-.24, .06, 1.10), (.06, .0, 1.35), (.34, .10, 1.05), (.58, .22, .72))):
        k = min(1, max(0, (u - d) / .28)) * min(1, max(0, (1.12 - u) / .35))
        if k > .08: tongue("a%d" % i, x, -.66, h * k, u * 2 + i * .3, "#e2501c", .05 * (i % 2)); tongue("b%d" % i, x, -.64, h * k * .60, u * 2 + i * .3 + .2, "#ff9a2e", -.16); tongue("c%d" % i, x, -.62, h * k * .32, u * 2 + i * .3 + .4, "#ffe08a", -.24)
def fx_squall(u):
    R.seed(8)
    for i in range(16):
        x, d = R.uniform(-.65, .75), R.uniform(0, .45); k = (u - d) / .5
        if not 0 < k < 1: continue
        p = V3((x + .30 - .55 * k, R.uniform(-.2, .2), .85 - 1.45 * k)); bar("d%d" % i, p, p + V3((.11, 0, .30)), .052, .008, flat("#3d9fd0" if i % 3 else "#d8f0f4"))
    for i in range(5):
        k = u * 1.5 - .32 - .13 * i
        if 0 < k < 1: x = (-.5, .3, -.1, .55, .05)[i]; [bar("s%d%d" % (i, j), V3((x + .10 * j * k * 1.6, 0, -.60)), V3((x + .20 * j * k * 1.6, 0, -.60 + .26 * math.sin(math.pi * k) * (1.3 if j == 0 else 1))), .036 * (1 - k) + .008, .034, flat("#d8f0f4")) for j in (-1, 0, 1)]
def fx_mud(u):
    m = plain("mud", "#80603c", .3); k = ease(u * 1.9); fall = max(0, u - .40); w = 1 - .75 * max(0, (u - .55) / .45); f = [egg((0, 0, -.12 * fall), (.27 * k * w + .02, .10, .24 * k * w + .02))]
    for i, (a, r) in enumerate(((.15, .62), (.95, .44), (1.6, .60), (2.4, .50), (3.05, .66), (3.8, .46), (4.6, .64), (5.4, .54))):
        e = V3((r * k * math.cos(a), 0, r * k * math.sin(a) * .9 - fall * (.30 + .25 * (i % 3)))); q = w * (.8 + .3 * (i % 2)); f += [bone((0, 0, -.1 * fall), e * V3((.8, 1, .8)), .085 * q, .034 * q), egg(e, (.085 * q + .01, .08, (.085 + .10 * fall) * q + .01))]
    g = join(.09 * w, *f); mesh("splat", lambda p: g(p * V3((1, 1.6, 1))) / 1.6, (-.95, -.2, -1.0), (.95, .2, .9), .012, m)
    for i in range(7): a = i * .9 + .5; r = .35 + .6 * ease(u * 1.2); c = V3((r * math.cos(a), 0, r * math.sin(a) - .55 * u * u)); bar("dr%d" % i, c, c + .01, .055 * (1 - u) + .006, .055 * (1 - u) + .006, m)
def fx_dash(u):
    k = ease(u * 1.3); t = max(0, (u - .3) / .7)
    for i, (z, l, w) in enumerate(((.46, .7, .028), (.24, 1.15, .045), (.02, 1.45, .055), (-.20, 1.1, .042), (-.42, .75, .026))):
        x0 = -.78 + (1.5 - l) * .5; a, b = x0 + l * t, x0 + l * k
        if b - a > .03: bar("k%d" % i, V3((a, 0, z)), V3((b, 0, z)), .006, w, flat("#fff3d6" if i % 2 else "#e2a04a"))
    for j in range(3):
        for i in range(2): c = V3((-.55 + .16 * j + 1.0 * k, -.08, .07 - .14 * i + .05 * math.sin(6 * u + j))); mesh("q%d%d" % (i, j), block(c, (.062 * (1 - t * .8), .015, .062 * (1 - t * .8)), .006), c - .08, c + .08, .008, flat("#fffaf0" if (i + j) % 2 else "#2a2526"))
def chevrons(u, s, cols):
    for i in range(3):
        k = u * 1.2 - .13 * i + .10
        if not 0 < k < 1.05: continue
        z = s * (-.55 + .95 * ease(k) + .02 * i); w = .36 * min(1, k * 5) * min(1, (1.10 - k) * 4); x = (-.42, .0, .42)[(i + 1) % 3]; f = join(0, bone((x - w, 0, z - s * w * .62), (x, 0, z), .058 * w / .3, .058 * w / .3), bone((x + w, 0, z - s * w * .62), (x, 0, z), .058 * w / .3, .058 * w / .3), bone((x - w * .66, 0, z - s * (w * .41 + .22)), (x, 0, z - s * .22), .040 * w / .3, .040 * w / .3), bone((x + w * .66, 0, z - s * (w * .41 + .22)), (x, 0, z - s * .22), .040 * w / .3, .040 * w / .3))
        mesh("c%d" % i, f, (x - .42, -.1, z - .5), (x + .42, .1, z + .5), .010, flat(cols[i % 2]))
FX = {"bump": fx_bump, "frond": fx_frond, "root": fx_root, "match": fx_match, "blaze": fx_blaze, "squall": fx_squall, "mud": fx_mud, "dash": fx_dash, "up": lambda u: chevrons(u, 1, ("#f0b63c", "#ffe3a0")), "down": lambda u: chevrons(u, -1, ("#7d6fae", "#c3b8e0"))}
N, SC = 6, 1.25

# ------------------------------------------------------------------ things
def rune(p, k=1.0):
    """our mark: a diamond on a stem, one of its four sides broken loose, cut as a field of distances in x, z"""
    q = np.stack([p[:, 0], p[:, 1] * 0, p[:, 2]], 1) / k; w = .042; b = lambda *c: bone((c[0], 0, c[1]), (c[2], 0, c[3]), w, w)
    return join(0, b(0, .36, -.20, .14), b(-.20, .14, 0, -.08), b(0, .36, .20, .14), b(0, -.08, 0, -.38), b(.10, .02, .22, -.12), lambda e: norm(e - V3((-.17, 0, -.24))) - .052)(q) * k
def case(u):
    """the Rune Case: four slates in a bronze frame. The faces are alike, so a quarter turn is a whole loop"""
    Z = turn("Z", 90 * u); body = block((0, 0, 0), (.36, .36, .40), .09); cap = lambda z: block((0, 0, z), (.45, .45, .075), .035)
    posts = join(0, *[bone((sx * .36, sy * .36, -.42), (sx * .36, sy * .36, .42), .085, .085) for sx in (-1, 1) for sy in (-1, 1)]); frame = join(.03, posts, cap(-.46), cap(.46), block((0, 0, .56), (.24, .24, .06), .03))
    def marks(p): a = rune(p, .72); b = rune(np.stack([p[:, 1] * np.where(p[:, 0] > 0, 1, -1), p[:, 0], p[:, 2]], 1), .72); a = rune(np.stack([p[:, 0] * np.where(p[:, 1] < 0, 1, -1), p[:, 1], p[:, 2]], 1), .72); return np.where(np.abs(p[:, 0]) > np.abs(p[:, 1]), b, a)
    mesh("slates", cut(body, both(marks, lambda p: .335 - np.abs(p[:, :2]).max(1), 0), .008), (-.5, -.5, -.6), (.5, .5, .6), .008, paint("slates", "#55666a", ["#efdca4"], .7, .003), [lambda p: np.maximum(marks(p) - .004, np.abs(p[:, 2]) - .39)], rot=Z)
    mesh("frame", frame, (-.6, -.6, -.7), (.6, .6, .75), .008, bronze(), rot=Z); mesh("knob", join(.03, bone((0, 0, .60), (0, 0, .72), .07, .06), egg((0, 0, .78), (.12, .12, .10))), (-.25, -.25, .5), (.25, .25, .95), .006, bronze(), rot=Z)
def shard():
    """the Rune Shard: a corner of a carved stone, its bronze still in the grooves"""
    pts = [(-.62, -.30), (-.50, .42), (-.18, .56), (.10, .40), (.34, .47), (.66, .12), (.42, -.10), (.50, -.42), (.12, -.36), (-.16, -.52)]; E = list(zip(pts, pts[1:] + pts[:1]))
    def poly(p):
        x, z = p[:, 0], p[:, 2]; d = np.full(len(p), 9., np.float32); ins = np.zeros(len(p), bool)
        for (ax, az), (bx, bz) in E:
            ex, ez = bx - ax, bz - az; t = np.clip(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez), 0, 1); d = np.minimum(d, np.hypot(x - ax - t * ex, z - az - t * ez)); c = ((az > z) != (bz > z)) & (x < ex * (z - az) / (ez if abs(ez) > 1e-6 else 1e-6) + ax); ins ^= c
        return np.where(ins, -d, d)
    rough_ = lambda p: .018 * np.sin(p[:, 0] * 19 + p[:, 1] * 23) * np.sin(p[:, 2] * 17 - p[:, 1] * 31); th = lambda p: np.abs(p[:, 1]) - .13
    slab = lambda p: -melt(-(poly(p) + rough_(p) + .10 * np.clip(p[:, 1] + .02, 0, 1)), -(th(p)), .05); T = turn("Y", 12); mark = lambda p: join(0, lambda q: rune(q, 1.12), bone((.36, 0, .02), (.36, 0, .60), .046, .046), bone((-.60, 0, -.02), (-.34, 0, .22), .046, .046))((p + V3((.04, 0, -.02))) @ T * V3((1, 0, 1)))
    G = turn("Z", -24) @ turn("X", -14)
    mesh("stone", cut(slab, both(mark, lambda p: p[:, 1] + .095, 0), .012), (-.8, -.25, -.7), (.8, .25, .7), .008, slate(), rot=G, at=(0, 0, .02)); mesh("inlay", both(both(mark, slab, 0), lambda p: p[:, 1] + .100, .004), (-.8, -.2, -.7), (.8, .1, .7), .006, bronze(), rot=G, at=(0, 0, .02))
def dex():
    """the Aetherdex: a field notebook that turned into a machine. Teal enamel and bronze, a paper-coloured screen, one wheel"""
    teal = plain("tealcase", "#3c7a74", .35, 0, Coat_Weight=.3); cream = plain("paperscreen", "#efe4c6", .5); dark = plain("dexink", "#2b3436", .5); G = turn("X", -22)
    def half(s, a): return G @ turn("Z", s * a)
    for s in (-1, 1):
        Q = half(s, 13); mesh("case%d" % s, cut(block((s * .56, 0, 0), (.53, .075, .74), .055), block((s * .56, -.10, .06 if s < 0 else .20), (.42, .055, .54 if s < 0 else .36), .03), .015), (min(0, s * 1.2) - .02, -.2, -.85), (max(0, s * 1.2) + .02, .2, .85), .009, teal, rot=Q)
        mesh("trim%d" % s, both(block((s * .56, .012, 0), (.55, .050, .76), .055), lambda p: -(np.maximum(np.abs(p[:, 0] - s * .56) - .50, np.abs(p[:, 2]) - .71)), .01), (min(0, s * 1.2) - .02, -.2, -.85), (max(0, s * 1.2) + .02, .2, .85), .009, bronze(), rot=Q)
        mesh("page%d" % s, block((s * .56, -.042, .06 if s < 0 else .20), (.415, .012, .535 if s < 0 else .355), .012), (min(0, s * 1.2) - .02, -.1, -.85), (max(0, s * 1.2) + .02, .1, .85), .009, plain("dexslate", "#3b474a", .3) if s < 0 else cream, rot=Q)
        if s < 0:      # the left screen: the rune of the day, drawn large, and two lines
            mesh("mark", both(lambda p: rune(p - V3((-.56, 0, .16)), .95), lambda p: np.abs(p[:, 1] + .056) - .012, .004), (-1.1, -.1, -.4), (-.1, .0, .7), .007, plain("dexpale", "#e9d9a6", .5), rot=Q); [mesh("ln%d" % i, block((-.56 - .06 * i, -.056, -.28 - .10 * i), (.26 - .06 * i, .008, .018), .006), (-1, -.1, -.5), (-.1, 0, -.2), .007, plain("dexpale", "#e9d9a6", .5), rot=Q) for i in range(2)]
        else:          # the right screen: a rolled fern shoot, printed; below it the wheel and two keys
            mesh("print", both(join(0, lambda p: hose([(.56 + .26 * (1 - v) ** .9 * math.cos(2.2 + v * 12.5), 0, .20 + .24 * (1 - v) ** .9 * math.sin(2.2 + v * 12.5), .040 - .014 * v) for v in np.linspace(0, 1, 50)], 60, False)(p * V3((1, 0, 1))), *[egg((.56 + .335 * math.cos(a), 0, .20 + .305 * math.sin(a)), (.030, 1, .030)) for a in (2.6, 3.35, 4.1, 4.85, 5.6)]), lambda p: np.abs(p[:, 1] + .056) - .012, .004), (.1, -.1, -.15), (1.05, 0, .6), .007, plain("dexred", "#c4512e", .5), rot=Q)
            mesh("wheel", join(0, both(lambda p: np.hypot(p[:, 0] - .36, p[:, 2] + .44) - .165, lambda p: np.abs(p[:, 1] + .09) - .035, .03)), (.1, -.2, -.7), (.6, .0, -.2), .008, bronze(), rot=Q); mesh("hub", egg((.36, -.13, -.44), (.06, .03, .06)), (.2, -.2, -.6), (.5, 0, -.3), .006, dark, rot=Q)
            [mesh("key%d" % i, both(lambda p, i=i: np.hypot(p[:, 0] - .70 - .20 * i, p[:, 2] + .44) - .075, lambda p: np.abs(p[:, 1] + .085) - .03, .025), (.5, -.2, -.6), (1.1, 0, -.3), .006, (cream, plain("dexred", "#c4512e", .5))[i], rot=Q) for i in range(2)]
    [mesh("hinge%d" % i, both(lambda p: np.hypot(p[:, 0], p[:, 1] - .02) - .055, lambda p, z=z: np.abs(p[:, 2] - z) - .10, .015), (-.1, -.1, z - .15), (.1, .12, z + .15), .007, bronze(), rot=G) for i, z in enumerate((-.45, 0, .45))]
def tonic():
    """a small stoneware bottle with a cork"""
    f = join(.10, both(lambda p: np.hypot(p[:, 0], p[:, 1]) - .34, lambda p: np.abs(p[:, 2] + .14) - .42, .12), bone((0, 0, .3), (0, 0, .52), .115, .115)); mesh("bottle", join(.02, f, lambda p: np.hypot(np.hypot(p[:, 0], p[:, 1]) - .115, p[:, 2] - .55) - .035), (-.5, -.5, -.65), (.5, .5, .75), .008, paint("glaze", "#d9c9a2", ["#7a4b32", "#5f8a35"], .3, .004, .4), [lambda p: p[:, 2] + .30, lambda p: np.maximum(join(0, egg((-.03, -.34, .02), (.17, .2, .085), turn("Y", -38)), egg((.10, -.34, -.10), (.07, .2, .035), turn("Y", -38)))(p), p[:, 1])], rot=turn("X", -10))
    mesh("cork", bone((0, 0, .55), (0, 0, .70), .085, .105), (-.2, -.2, .4), (.2, .2, .85), .006, plain("cork", "#b98a55", .9), rot=turn("X", -10))
def show(name, build, w, h, ppu, samples, threads, scale, pitch=0):
    reset(); build(); a = shot("it_" + name, w, h, ppu, 0, 0, pitch, samples, shadow=False, threads=threads); im = Image.fromarray(grade(a, 1.0, 1.05, 0, 2, .003, 0))
    write(name, im, w / 2, h / 2, scale)
def sheet(out):
    """everything on one page: two moments of the duel, the choice, the things and the effects"""
    from PIL import ImageDraw, ImageFont
    d = json.load(open(os.path.join(OUT, "index.json"))); M = json.load(open(os.path.join(OUT, "mons.json")))["mons"]; pic = lambda n, k: (lambda im: im.convert("RGBa").resize((round(d[n]["w"] * k), round(d[n]["h"] * k)), Image.LANCZOS).convert("RGBA"))(Image.open(os.path.join(OUT, d[n]["file"])).convert("RGBA"))
    S_ = Image.new("RGBA", (1920, 1620), "#23282a"); font = lambda q: ImageFont.truetype("DejaVuSans-Bold.ttf", q); dr = ImageDraw.Draw(S_)
    def put(im, n, x, y, k): im.alpha_composite(pic(n, k), (round(x - d[n]["ax"] * k), round(y - d[n]["ay"] * k)))
    for i, (own, u, fx, at) in enumerate((("quindle", 2, None, 0), ("skiffin", 5, "fx_squall_2", 1))):
        L_ = pic("battle_lab", 1); b = d["battle_lab"]; put(L_, "jerby_front_%d" % (1 + 3 * i), *b["foe"], 1); put(L_, "%s_back_%d" % (own, u), *b["own"], 1)
        if fx: put(L_, fx, b["foe"][0], b["foe"][1] - 85, 1)
        S_.paste(L_.convert("RGB"), (960 * i, 0))
    for i, (n, c) in enumerate((("fiddlamb", "#79943c"), ("quindle", "#c25a34"), ("skiffin", "#3b83ad"), ("jerby", "#a3906f"))):
        dr.rectangle((480 * i, 548, 480 * i + 472, 1100), fill=c); put(S_, n + "_pick", 480 * i + 236, 1000, 1.9); dr.text((480 * i + 236, 1062), M[n]["name"], font=font(30), fill="#fff6e2", anchor="mm")
    x = 20
    for n, k in (("keepsake", 1), ("card_dex", 1), ("ball_0", 1.3), ("ball_3", 1.3), ("ball_6", 1.3), ("tonic", 1.2)): S_.alpha_composite(pic(n, k), (round(x), round(1230 - d[n]["h"] * k / 2))); x += d[n]["w"] * k + 26
    for i, n in enumerate(FX):
        for j, q in enumerate((1, 3)): put(S_, "fx_%s_%d" % (n, q), 1115 + 165 * (i % 5), 1175 + 228 * (i // 5) + 114 * j, .72)
    for i, n in enumerate(ALL): [put(S_, "%s_front_%d" % (n, q), 90 + 250 * i + 120 * j, 1580, .62) for j, q in enumerate((0, 4))]
    S_.convert("RGB").save(out, quality=88)
if __name__ == "__main__":
    smp, thr, job = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; pick = sys.argv[4:]
    if job == "sheet": sheet(os.path.join(OUT, "..", "..", "screenshots", "world", "aethermon.jpg"))
    elif job == "fx":
        for n in pick or FX:
            for i in range(N): show("fx_%s_%d" % (n, i), lambda: FX[n]((i + .6) / N), int(150 * SC) // 2 * 2, int(150 * SC) // 2 * 2, 72 * SC, smp, thr, SC)
            print(n, flush=True)
    else:
        for n in pick or ("ball", "keepsake", "card_dex", "tonic"):
            if n == "ball": [show("ball_%d" % i, lambda: case(i / 8), 240, 280, 118, smp, thr, 2, 16) for i in range(8)]
            elif n == "keepsake": show(n, shard, 640, 560, 380, smp, thr, 2, 0)
            elif n == "card_dex": show(n, dex, 560, 460, 206, smp, thr, 2, 0)
            else: show(n, tonic, 240, 300, 160, smp, thr, 2, 8)
            print(n, flush=True)
