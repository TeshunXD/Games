"""Pictures for the drive home: what comes from the renders (gen/map/district.json, cast.json) and what is drawn here (the district map, the turn box,
the car card, the marker over a destination, the text on the warrant)."""
import json, math
import art_intro as Ai, district as D, world as Wd
from art_hud import ACCENT, EDGE, LEFT, FLOOR, Sheet, outlined, svg_
from art_ui import MUTE, WHITE, crop
from kit import CREAM, L, P, text, text_w
TILES = json.load(open(Ai.found("district.json")))                       # d_ground_N, d_over_N: width, height at zoom 1, centre in metres
CAST = json.load(open(Ai.found("cast.json")))                            # c_*: width, height, the point the sprite turns about, from the top left corner
def tiles(kind): return [n for n in sorted(TILES, key=lambda n: int(n.rsplit("_", 1)[1])) if n.startswith("d_%s_" % kind)]
def cast(name): w, h, x, y = CAST[name]; return Ai.picture(name, w, h), x, y

# ---------------- the map of the district ----------------
CITY = Sheet(LEFT, FLOOR + 8 - 110, 208, 110, -27, 215, 64)
def frame(m): return '<rect x=".5" y=".5" width="%g" height="%g" rx="7.5" fill="none" stroke="#0a0b0f" stroke-width="1"/><rect x="1.5" y="1.5" width="%g" height="%g" rx="6.6" fill="none" stroke="#e9eef8" stroke-opacity=".28" stroke-width="1"/>' % (m.w - 1, m.h - 1, m.w - 3, m.h - 3)
def district_map():
    """roads, buildings, the tracks over Gant Avenue. North is up."""
    m = CITY; road = "#4a5162"; b = '<rect width="%g" height="%g" rx="8" fill="#1b2029"/>' % (m.w, m.h); inside = lambda x0, y0, x1, y1: m.px(x1) > 2 and m.px(x0) < m.w - 2 and m.py(y0) > 2 and m.py(y1) < m.h - 2
    for x0, y0, x1, y1 in D.BUILDINGS:
        if inside(x0, y0, x1, y1): b += m.box(x0, y0, x1, y1, "#2d3442", 'rx=".8"')
    for _, axis, c, a, z in D.ROADS:
        w = D.ROAD_HALF
        b += m.box(-99, c - w, 399, c + w, road) if axis == "x" else m.box(c - w, -99, c + w, 399, road)
    for x0, y0, x1, y1 in D.CLOSED: b += m.box(x0, y0, x1, y1, "#1b2029")                                         # where the city goes on but he cannot
    b += "".join(m.box(x, 28.2, x + .9, 33.4, "#12151c") for x in [-26 + 2.4 * i for i in range(74)] if x < 150) + m.box(D.STAIRS[0] - 6, 27.6, D.STAIRS[0] + 34, 28.8, "#b08d3c")      # the station and its tracks
    n = m.w - 24; b = '<g transform="translate(0 8)">%s</g><circle cx="%g" cy="8.5" r="7" fill="%s" stroke="#e9eef8" stroke-opacity=".5" stroke-width=".8"/>' % (b + frame(m), n, EDGE) + text(n, 11.4, "N", 8, WHITE, "body", "middle")
    return svg_(m.w, m.h + 8, b), m.w / 2, m.h / 2 + 8
BARS = [4, 8, 16, 32, 64, 128]                                                                                  # one leg of the route is two bars that overlap, one from each end
def bar(n): return svg_(n + 4, 5, "".join('<rect y="%g" width="%g" height="%g" fill="%s"/>' % (y, n + 4, h, c) for y, h, c in ((.2, 4.6, EDGE), (1, 3, ACCENT)))), n / 2 + 2, 2.5

# ---------------- over the map while he drives: the car card, then the turn box ----------------
BOX_W, TURN_H, CARD_H, SPACE = CITY.w, 40, 46, 6
TURN_Y = CITY.y - 10 - TURN_H; CARD_Y = TURN_Y - SPACE - CARD_H; TURN_FEET = (LEFT + 13, TURN_Y + 32)
def panel(y, h, more): return '<rect x="%g" y="%g" width="%g" height="%g" rx="8" fill="#14171f" fill-opacity=".93"/>' % (LEFT, y, BOX_W, h) + more + '<rect x="%g" y="%g" width="%g" height="%g" rx="7.2" fill="none" stroke="#e9eef8" stroke-opacity=".24" stroke-width="1"/>' % (LEFT + .8, y + .8, BOX_W - 1.6, h - 1.6)
def turn(i):
    """1 left, 2 right, 3 round, 4 stop here; the feet under the words are separate digits"""
    x = LEFT + BOX_W - 41; y = TURN_Y; ink = "#0b1219"
    if i == 1: d = '<g transform="translate(%g %g)">%s</g>' % (x + 4, y + 3, L("M26 28V18q0 -4 -4 -4H9M14.6 7.4L8 14L14.6 20.6", ink, 3.6))
    if i == 2: d = '<g transform="translate(%g %g)">%s</g>' % (x + 4, y + 3, L("M8 28V18q0 -4 4 -4H25M19.4 7.4L26 14L19.4 20.6", ink, 3.6))
    if i == 3: d = '<g transform="translate(%g %g)">%s</g>' % (x + 4, y + 3, L("M24 28V13q0 -6 -6.5 -6t-6.5 6v12M5 19.4L11 25.6L17 19.4", ink, 3.6))
    if i == 4: d = '<g transform="translate(%g %g)">%s</g>' % (x + 4, y + 3, P("M17 4a9.4 9.4 0 0 1 9.4 9.4c0 6.4 -9.4 16 -9.4 16s-9.4 -9.6 -9.4 -16a9.4 9.4 0 0 1 9.4 -9.4z", ink) + '<circle cx="17" cy="13.4" r="3.7" fill="%s"/>' % ACCENT)
    plate = P("M%g %gh33a8 8 0 0 1 8 8v%ga8 8 0 0 1 -8 8h-33z" % (x, y, TURN_H - 16), ACCENT)
    return crop(LEFT - 1, y - 1, BOX_W + 2, TURN_H + 2, panel(y, TURN_H, plate) + d + text(LEFT + 13, y + 17.5, Wd.TURNS[i - 1], 14.5, WHITE, "body"))
def card():
    y = CARD_Y; make, name = Wd.CAR; return crop(LEFT - 1, y - 1, BOX_W + 2, CARD_H + 2, panel(y, CARD_H, "") + text(LEFT + 13, y + 18, make, 10.5, MUTE, "label", track=1.6) + text(LEFT + 13, y + 35.5, name, 14.5, CREAM, "label", track=.6))
RING, STEPS = 11.5, 24                   # radius of a ring, and in how many steps it empties
RING_X = (LEFT + BOX_W - 58, LEFT + BOX_W - 24); RING_Y = CARD_Y + CARD_H / 2
ICONS = {"engine": "M-6.4 -1.2h1.8v-1.8h1.6l1.4 -1.6h4.4l1.4 1.6h1v1.6h1.2v-1.2h1.4v5.6h-1.4v-1.2h-1.2l-1.8 2.4h-6l-1.6 -1.8h-1v2h-1.2z", "fuel": "M-4.6 5V-4.2q0 -1.2 1.2 -1.2h4q1.2 0 1.2 1.2V5zM-3.2 -3.8v2.8h3.6v-2.8zM2.6 -4.8l2.4 2.2v5.4q0 1.3 -1.2 1.3t-1.2 -1.3v-1.6h-.4v-1.2h1.4v2.6q0 .4 .3 .4t.3 -.4v-3.4l-1.7 -.5z"}
def ring(kind, n):
    """n of STEPS left: light, amber under a third, red under a sixth"""
    col = "#ff5d49" if n <= STEPS / 6 else "#ffb14a" if n <= STEPS / 3 else "#e9eef8"; c = 17; a = 2 * math.pi * n / STEPS - .001
    b = '<circle cx="%d" cy="%d" r="%g" fill="none" stroke="#39404f" stroke-width="2.6"/>' % (c, c, RING)
    if n: b += L("M%d %gA%g %g 0 %d 1 %.2f %.2f" % (c, c - RING, RING, RING, a > math.pi, c + RING * math.sin(a), c - RING * math.cos(a)), col, 2.6)
    return svg_(34, 34, b + '<g transform="translate(17 17)">%s</g>' % P(ICONS[kind], col, 'fill-rule="evenodd"')), c, c

# ---------------- over a place in the street: a ring with a picture, and the feet under it ----------------
MARKS = {"car": "M-7.4 1.4l1 -1.2 1.6 -4q.5 -1.2 1.8 -1.2h6q1.3 0 1.8 1.2l1.6 4 1 1.2v4.4h-2v-1.4h-10.8v1.4h-2zM-4.6 -.4h9.2l-1.2 -2.8h-6.8zM-5.4 2.8h2v-1.4h-2zM3.4 2.8h2v-1.4h-2z", "home": "M-7.2 -.2L0 -6.8L7.2 -.2L6 1L5 .1V6H1.6V1.6h-3.2V6H-5V.1L-6 1z",
         "noise": "M-6.6 -2h2.8l4 -3.6v11.2l-4 -3.6h-2.8zM2.2 -2.8q1.8 2.8 0 5.6l-1 -.8q1.2 -2 0 -4zM4.4 -5q3.2 5 0 10l-1.1 -.8q2.6 -4.2 0 -8.4z", "door": "M-4.4 6.4V-6.4H4.4V6.4zM2.4 -.2a1 1 0 1 0 0 1.2z"}
def mark(kind):
    c = 21; arcs = "".join(L("M%.2f %.2fA17 17 0 0 1 %.2f %.2f" % (c + 17 * math.cos(q - .52), c + 17 * math.sin(q - .52), c + 17 * math.cos(q + .52), c + 17 * math.sin(q + .52)), col, w) for col, w in ((EDGE, 5), (ACCENT, 2.6)) for q in (0, math.pi / 2, math.pi, 1.5 * math.pi))
    return svg_(42, 42, arcs + '<circle cx="21" cy="21" r="12.4" fill="%s" stroke="%s" stroke-width="1.6"/><g transform="translate(21 21)">%s</g>' % (EDGE, WHITE, P(MARKS[kind], WHITE, 'fill-rule="evenodd"'))), c, c

# ---------------- small things of the last scene ----------------
def gun(): return svg_(26, 18, '<g transform="translate(13 9) rotate(-24)"><ellipse cx="0" cy="2" rx="11" ry="4.6" fill="#03050c" opacity=".35"/>%s%s</g>' % (P("M-9 -3.6H8.6V.2H1.4L.4 2.2H-2.2L-3.2 6.4H-7.6L-6 .2H-9z", "#15161b", 'stroke="#05060a" stroke-width=".8"'), P("M-8.4 -3H8V-1.8H-8.4z", "#4b505c"))), 13, 9

def warrant():
    """the paper: text over the rendered sheet (440 x 500, middle of the screen)"""
    d = Wd.WARRANT; w, h, cx, cy = CAST["c_warrant"]; ink, soft_ = "#1d1b1a", "#4b4643"; x0, x1, xm = 262, 698, 480; l, r_ = 290, 670
    pic = Ai.picture("c_warrant", w, h); body = '<g transform="translate(%g %g)">%s</g>' % (xm - cx, 270 - cy, pic[pic.index("</defs>") + 7:-6])
    t = lambda x, y, s, z, col=ink, face="body", a="start", **k: text(x, y, s, z, col, face, a, **k)
    rule = lambda y, q=1: '<rect x="%g" y="%g" width="%g" height="%g" fill="%s" opacity=".7"/>' % (l, y, r_ - l, q, ink)
    b = t(xm, 60, d["court"], 11, soft_, "label", "middle", track=1.4) + t(xm, 90, d["title"], 27, ink, "label", "middle", track=1) + t(xm, 107, d["sub"], 11, soft_, "text", "middle") + rule(118, 1.4)
    for (k, v), y in ((d["who"], 138), (d["where"], 157)): b += t(l, y, k, 11, soft_, "text") + t(l + 58, y, v, 14, ink)
    b += rule(170) + t(l, 189, d["heads"][0], 12, ink, "label", track=1.2); y = 207
    for k, v in d["owed"]: b += t(l, y, k, 12.2) + t(r_, y, v, 12.2, ink, "body", "end"); y += 17.6
    b += rule(y - 10) + t(l, y + 9, d["total"][0], 14, ink, "label", track=1) + t(r_, y + 9, d["total"][1], 17, "#8c1f1a", "label", "end", track=.6); y += 24
    b += rule(y - 4) + t(l, y + 15, d["heads"][1], 12, ink, "label", track=1.2); y += 33; n = len(d["take"]) // 2
    for i, s in enumerate(d["take"]):
        x, q = l + (i // n) * 190, y + (i % n) * 17.4; b += '<rect x="%g" y="%g" width="8" height="8" fill="none" stroke="%s" stroke-width=".9"/>' % (x, q - 8.4, soft_) + t(x + 14, q, s, 12.2)
        if i in (1, 5, 6): b += L("M%g %gl2.6 3l5 -7.4" % (x + 1.2, q - 4.6), "#274a8a", 1.5)                       # the three that are already outside
    return crop(xm - w / 2, 270 - h / 2, w, h, body + b + t(l, 497, d["foot"], 10.6, soft_, "text"))
