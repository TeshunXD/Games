"""Drawing kit for Cold Block: glyph-path text, the Scene builder and shared scenery (skylines, buildings, snow).

All text is drawn as outlines from gen/fonts/*.json, so it looks the same on every machine.
Tile art is authored at 4x (ART) and scaled down inside the SVG, which keeps the numbers readable.
"""
import json, math, os, random, re

HERE = os.path.dirname(os.path.abspath(__file__))
ART = 4                      # art units per stage unit
CREAM = "#fcefc6"            # labels, outline
INK = "#121118"              # menu background

# ---------------- text ----------------
_fonts = {}
def font(name):
    if name not in _fonts:
        _fonts[name] = json.load(open(os.path.join(HERE, "fonts", name + ".json"), encoding="utf-8"))
    return _fonts[name]

def text_w(s, size, face="label", track=0):
    f = font(face); k = size / f["upm"]; w = 0
    for i, c in enumerate(s):
        w += f["glyphs"][c][0] + (f["kern"].get(s[i:i + 2], 0))
    return w * k + track * max(0, len(s) - 1)

def text(x, y, s, size, fill, face="label", anchor="start", track=0, extra=""):
    """one line of text as paths; (x, y) is the baseline start / middle / end"""
    f = font(face); k = size / f["upm"]
    if anchor != "start":
        x -= text_w(s, size, face, track) * (0.5 if anchor == "middle" else 1)
    out = '<g fill="%s" transform="translate(%.2f %.2f) scale(%.5f)" %s>' % (fill, x, y, k, extra); cx = 0
    for i, c in enumerate(s):            # font outlines are y-up
        adv, d = f["glyphs"][c]
        if d: out += '<path transform="translate(%.1f 0) scale(1 -1)" d="%s"/>' % (cx, d)
        cx += adv + f["kern"].get(s[i:i + 2], 0) + track / k
    return out + "</g>"

def wrap(s, size, width, face="text"):
    lines = []; cur = ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if cur and text_w(t, size, face) > width: lines.append(cur); cur = w
        else: cur = t
    return lines + ([cur] if cur else [])

def para(x, y, s, size, width, fill, lead=1.45, face="text"):
    """wrapped paragraph; returns (svg, y of the line after the last)"""
    out = ""
    for ln in wrap(s, size, width, face):
        out += text(x, y, ln, size, fill, face); y += size * lead
    return out, y

# ---------------- making SVG survive the Scratch loader ----------------
# Scratch's SVG loader rewrites every transform="..." into the path data, but leaves blur radii, clip paths and user-space
# gradients at their old scale, which wrecks them. It does not look at CSS transforms, so every costume goes through here.
def _mul(m, n): a, b, c, d, e, f = m; A, B, C, D, F, H = n; return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * F + c * H + e, b * F + d * H + f)
def _matrix(t):
    m = (1, 0, 0, 1, 0, 0)
    for fn, arg in re.findall(r"(\w+)\(([^)]*)\)", t):
        v = [float(x) for x in re.split(r"[ ,]+", arg.strip())]
        if fn == "translate": n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif fn == "scale": n = (v[0], 0, 0, v[-1], 0, 0)
        elif fn == "rotate":
            r = math.radians(v[0]); c, s = math.cos(r), math.sin(r); n = (c, s, -s, c, 0, 0)
            if len(v) == 3: n = _mul(_mul((1, 0, 0, 1, v[1], v[2]), n), (1, 0, 0, 1, -v[1], -v[2]))
        else: raise ValueError(fn)
        m = _mul(m, n)
    return "transform:matrix(%s)" % ",".join("%.5g" % x if i < 4 else "%.2f" % x for i, x in enumerate(m))
def css_transforms(svg):
    def tag(m):
        t = m.group(0); tr = re.search(r'\stransform="([^"]*)"', t)
        if not tr: return t
        t = t.replace(tr.group(0), "", 1); css = _matrix(tr.group(1)); st = re.search(r'\sstyle="([^"]*)"', t)
        if st: return t.replace(st.group(0), ' style="%s;%s"' % (st.group(1), css), 1)
        return re.sub(r"(\s*/?>)$", lambda e: ' style="%s"%s' % (css, e.group(1).strip()), t)
    return re.sub(r"<[a-zA-Z][^>]*>", tag, svg)

# ---------------- scene builder ----------------
class Scene:
    def __init__(s, w, h):
        s.w, s.h = w, h; s.defs = []; s.body = []; s.n = 0; s._cache = {}
    def _def(s, key, mk):
        if key not in s._cache:
            s.n += 1; i = "i%d" % s.n; s._cache[key] = i; s.defs.append(mk(i))
        return "url(#%s)" % s._cache[key]
    @staticmethod
    def _stops(stops):
        return "".join('<stop offset="%g" stop-color="%s"%s/>' % (p[0], p[1], ' stop-opacity="%g"' % p[2] if len(p) > 2 else "") for p in stops)
    def lin(s, stops, x1=0, y1=0, x2=0, y2=1, user=False):
        """stops: [(offset, colour, opacity=1)]"""
        st = s._stops(stops)
        return s._def(("l", st, x1, y1, x2, y2, user), lambda i: '<linearGradient id="%s" x1="%g" y1="%g" x2="%g" y2="%g"%s>%s</linearGradient>' % (
            i, x1, y1, x2, y2, ' gradientUnits="userSpaceOnUse"' if user else "", st))
    def rad(s, stops, cx=.5, cy=.5, r=.5, user=False):
        st = s._stops(stops)
        return s._def(("r", st, cx, cy, r, user), lambda i: '<radialGradient id="%s" cx="%g" cy="%g" r="%g"%s>%s</radialGradient>' % (
            i, cx, cy, r, ' gradientUnits="userSpaceOnUse"' if user else "", st))
    def blur(s, d, dy=None):
        v = "%g" % d if dy is None else "%g %g" % (d, dy)
        return 'filter="%s"' % s._def(("b", v), lambda i: '<filter id="%s" x="-60%%" y="-60%%" width="220%%" height="220%%"><feGaussianBlur stdDeviation="%s"/></filter>' % (i, v))
    def ripple(s, fx, fy, amount, seed=1, blur=""):
        """displacement filter: turns a mirrored copy of the scenery into a reflection on wet asphalt"""
        return 'filter="%s"' % s._def(("rp", fx, fy, amount, seed, blur), lambda i:
            '<filter id="%s" x="0" y="0" width="100%%" height="100%%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="%g %g" numOctaves="2" seed="%d" result="n"/>'
            '<feDisplacementMap in="SourceGraphic" in2="n" scale="%g" xChannelSelector="R" yChannelSelector="G"/>%s</filter>' % (
                i, fx, fy, seed, amount, '<feGaussianBlur stdDeviation="%s"/>' % blur if blur else ""))
    def add(s, *parts):
        s.body.extend(parts); return s
    def rect(s, x, y, w, h, fill, extra=""): return '<rect x="%g" y="%g" width="%g" height="%g" fill="%s" %s/>' % (x, y, w, h, fill, extra)
    def glow(s, x, y, r, col, a=1.0, ry=None):
        """soft light: a radial gradient, no filter"""
        g = s.rad([(0, col, a), (.25, col, a * .55), (.55, col, a * .16), (1, col, 0)])
        return '<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s"/>' % (x, y, r, ry or r, g)
    def noise(s, fx, fy, col, gain, cut, seed=3, octaves=3):
        """a filter that fills its shape's box with blotches of one colour (grime, snow texture, wool)"""
        r, g, b = [int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return 'filter="%s"' % s._def(("n", fx, fy, col, gain, cut, seed), lambda i: '<filter id="%s" x="0" y="0" width="100%%" height="100%%" color-interpolation-filters="sRGB"><feTurbulence type="fractalNoise" baseFrequency="%g %g" numOctaves="%d" seed="%d"/>'
            '<feColorMatrix type="matrix" values="0 0 0 0 %.3f  0 0 0 0 %.3f  0 0 0 0 %.3f  0 %g 0 0 %g" result="c"/><feComposite in="c" in2="SourceAlpha" operator="in"/></filter>' % (i, fx, fy, octaves, seed, r, g, b, gain, -cut))
    def grain(s, amount=.10):
        """fine film grain over the whole picture"""
        return '<rect width="%g" height="%g" fill="#000" %s opacity="%g" style="mix-blend-mode:overlay"/>' % (s.w, s.h, s.noise(.42, .42, "#ffffff", 1.6, .62, 7, 2), amount)
    def svg(s, w=None, h=None):
        """the finished costume, scaled to w x h stage units"""
        w = w or s.w / ART; h = h or s.h / ART
        return css_transforms('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%g" height="%g" viewBox="0 0 %g %g"><defs>%s</defs><g transform="scale(%g)">%s</g></svg>'
                              % (w, h, w, h, "".join(s.defs), w / s.w, "".join(s.body)))

def P(d, fill, extra=""): return '<path d="%s" fill="%s" %s/>' % (d, fill, extra)
def L(d, col, w, extra=""):
    """a stroked line; round caps unless extra sets stroke-linecap"""
    return '<path d="%s" fill="none" stroke="%s" stroke-width="%g"%s stroke-linejoin="round" %s/>' % (d, col, w, "" if "linecap" in extra else ' stroke-linecap="round"', extra)
def G(body, extra=""): return "<g %s>%s</g>" % (extra, body)
def E(cx, cy, rx, ry, fill, extra=""): return '<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="%s" %s/>' % (cx, cy, rx, ry, fill, extra)

# ---------------- shared scenery ----------------
def skyline(rng, x0, x1, base, hmin, hmax, col, wmin=26, wmax=80, lit=None, density=.12, win=(5, 7, 12, 15), roof=True):
    """a row of buildings standing on y=base; lit = window colours"""
    out = '<g fill="%s">' % col; wins = {}; x = x0
    while x < x1:
        w = rng.uniform(wmin, wmax); h = rng.uniform(hmin, hmax); top = base - h
        out += '<path d="M%.0f %.0fV%.0fh%.0fV%.0fz"/>' % (x, base, top, w + 1, base)
        if roof:
            r = rng.random()
            if r < .28:      # water tank
                tx = x + w * rng.uniform(.2, .6)
                out += '<path d="M%.0f %.0fv-12h18v12zM%.0f %.0fl9 -7l9 7z"/><path d="M%.0f %.0fv8h2v-8zm14 0v8h2v-8z"/>' % (tx, top - 7, tx, top - 19, tx + 1, top - 8)
            elif r < .5:     # stair bulkhead
                out += '<path d="M%.0f %.0fv-9h%.0fv9z"/>' % (x + w * .15, top + 1, w * .3)
            elif r < .7:     # aerial
                a = rng.uniform(16, 40); out += '<path d="M%.0f %.0fv-%.0fh1.6v%.0fz"/>' % (x + w * .6, top, a, a)
        if lit:
            ww, wh, sx, sy = win
            yy = top + sy * .7
            while yy < base - wh:
                xx = x + sx * .5
                while xx < x + w - ww - 2:
                    if rng.random() < density: wins.setdefault(rng.choice(lit), []).append("M%.0f %.0fh%gv%gh-%gz" % (xx, yy, ww, wh, ww))
                    xx += sx
                yy += sy
        x += w
    out += "</g>"
    for c, ds in wins.items(): out += '<path d="%s" fill="%s"/>' % ("".join(ds), c)
    return out

def flakes(rng, w, h, n, col="#ffffff", rmin=1.2, rmax=3.2, op=.7, y0=0):
    """falling snow, one path"""
    d = ""
    for _ in range(n):
        r = rng.uniform(rmin, rmax); d += "M%.0f %.0fa%.1f %.1f 0 1 0 %.1f 0a%.1f %.1f 0 1 0 -%.1f 0" % (rng.uniform(0, w), rng.uniform(y0, h), r, r, 2 * r, r, r, 2 * r)
    return P(d, col, 'opacity="%g"' % op)

def poly(pts, fill, extra=""): return P("M" + "L".join("%.1f %.1f" % p for p in pts) + "z", fill, extra)
def lerp(a, b, t): return a + (b - a) * t
