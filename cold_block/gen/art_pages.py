"""The sub-screens: The City (map and place cards), Collectibles (contact sheet), Progress, Settings, and the hand-off text."""
import random
from kit import *
from art_ui import crop, Costume, context, heading, glyph, RECTS, CREAM, WHITE, MUTE, DIM, W, H
import world as Wd

TOP, BOT, X0, X1 = 136, 441, 54, 916
MX, MY, MW, MH = 54, 136, 586, 305              # map panel
CX, CW = 665, 251                               # right-hand column (the tall tile's place)
LINE = "#2f2e37"

# ================================================================== The City
SHORE = "M398 0C420 36 410 74 408 112C412 150 436 172 446 206C458 246 470 270 482 305"
AREAS = [  # outlines on the map, in the order of world.DISTRICTS
    [(204, 121), (330, 121), (330, 176), (204, 176)], [(178, 186), (296, 186), (296, 250), (178, 250)], [(236, 44), (326, 44), (326, 107), (236, 107)],
    [(306, 186), (424, 186), (436, 236), (306, 236)], [(340, 121), (407, 121), (412, 146), (426, 176), (340, 176)], [(336, 44), (411, 44), (408, 107), (336, 107)]]
SPOTS = [(520, 268), (70, 104), (150, 34), (84, 262)]                                  # places outside the city
def _centre(i):
    if i < len(AREAS): p = AREAS[i]; return sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)
    return SPOTS[i - len(AREAS)]
def city_rects():
    out = []
    for i in range(len(Wd.PLACES)):
        if i < len(AREAS): xs, ys = zip(*AREAS[i]); r = (min(xs), min(ys), max(xs), max(ys))
        else: x, y = SPOTS[i - len(AREAS)]; r = (x - 46, y - 22, x + 46, y + 26)
        out.append((MX + r[0], MY + r[1], MX + r[2], MY + r[3]))
    return out
def city_nav():
    """nearest place in each direction (up right down left), 0 = none"""
    pts = [_centre(i) for i in range(len(Wd.PLACES))]; out = []
    for i, (x, y) in enumerate(pts):
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            best = (1e9, 0)
            for j, (u, v) in enumerate(pts):
                along = (u - x) * dx + (v - y) * dy; side = abs((u - x) * dy) + abs((v - y) * dx)
                if j != i and along > 8 and side < along * 2.2: best = min(best, (along + side * 1.6, j + 1))
            out.append(best[1])
    return out
def city_map():
    s = Scene(MW, MH); R = random.Random(3)
    city = "M168 36L402 36C420 60 410 84 408 112C412 150 436 172 446 206L456 262L168 262z"
    b = s.rect(0, 0, MW, MH, s.lin([(0, "#1a1b23"), (1, "#14151c")]))
    # fields: section roads and a few shades
    for _ in range(26): b += s.rect(R.randrange(0, 11) * 38 - 8, R.randrange(0, 8) * 38 + 2, 38, 38, R.choice(["#1f2029", "#191a21", "#20201f", "#1c1f26"]), 'opacity=".8"')
    b += L("".join("M%d 0V%d" % (x, MH) for x in range(30, 480, 38)) + "".join("M0 %dH480" % y for y in range(2, MH, 38)), "#262731", .7)
    # the city: blocks with buildings, a few windows still lit
    s.defs.append('<clipPath id="cy"><path d="%s"/></clipPath>' % city)
    g = P(city, "#1e1f29"); bl = {"#2b2c39": "", "#333546": "", "#262733": ""}; win = ""
    for x in range(168, 460, 13):
        for y in range(36, 264, 10):
            down = 336 < x < 430 and 118 < y < 178; flats = x < 300 and y > 184
            if flats and R.random() < .5: continue
            bl[R.choice(["#2b2c39", "#262733"]) if not down else R.choice(["#333546", "#2b2c39"])] += "M%.1f %.1fh%.1fv%.1fh-%.1fz" % (x + 1.4, y + 1.4, R.uniform(4, 10), R.uniform(3.5, 7.4), 7)
            if R.random() < (.42 if down else .13): win += "M%.1f %.1fh1.5v1.5h-1.5z" % (x + R.uniform(2, 9), y + R.uniform(2, 7))
    g += "".join(P(d, c) for c, d in bl.items()) + P(win, "#ffc36a", 'opacity=".9"') + L("".join("M%d 36V264" % x for x in range(168, 460, 39)) + "".join("M168 %dH460" % y for y in range(36, 264, 30)), "#3b3c4a", 1.3)
    b += G(g, 'clip-path="url(#cy)"')
    # river, lake
    b += L("M410 113C370 116 350 112 330 114C290 116 240 110 196 116C150 124 120 150 96 200C80 236 40 250 -6 246", "#0e141e", 8) + L("M410 113C370 116 350 112 330 114C290 116 240 110 196 116C150 124 120 150 96 200C80 236 40 250 -6 246", "#273446", 1, 'opacity=".9"')
    b += P(SHORE + "H%dV0z" % MW, s.lin([(0, "#152032"), (1, "#0b101a")], 0, 0, 1, .2))
    for k in range(1, 7): b += L(SHORE, "#4a6a8c", .8, 'opacity="%.2f" transform="translate(%g 0)"' % (.5 - k * .07, k * k * 2.2 + 4 * k))
    b += L(SHORE, "#6f8193", 1.6, 'opacity=".8"') + P("M411 40C418 60 412 84 409 108L424 104C428 82 430 62 420 36z", "#c8d8e6", 'opacity=".20"')
    # expressway, highways, the elevated line
    road = "M-6 88C60 96 120 112 176 150C206 176 250 180 300 181C380 181 430 196 470 232C500 258 520 272 560 312"
    for d in (road, "M150 -4V34C156 90 170 110 178 150", "M176 150C150 200 110 240 60 268L-6 300"): b += L(d, "#0f1016", 5) + L(d, "#6a6570", 2.6) + L(d, "#1a1a22", .7)
    el = "M188 150H330M330 129H396V168H330zM330 150V129M362 168V214H330M281 150V60H362"
    b += L(el, "#111218", 4.6) + L(el, "#e8a24a", 1.7) + "".join('<circle cx="%g" cy="%g" r="2.5" fill="#15161d" stroke="#ffd08a" stroke-width="1.2"/>' % p for p in [(208, 150), (246, 150), (281, 150), (281, 92), (281, 60), (330, 150), (362, 129), (396, 150), (362, 190), (330, 214), (330, 60), (362, 60)])
    # names
    for i, (n, *_r) in enumerate(Wd.DISTRICTS):
        p = AREAS[i]; b += L("M" + "L".join("%g %g" % q for q in p) + "z", "#8d8a96", .8, 'opacity=".45" stroke-dasharray="2 2.4"'); x, y = p[0]
        b += '<rect x="%g" y="%g" width="%.1f" height="12.4" fill="#111218" fill-opacity=".86"/>' % (x + 4, y + 4, text_w(n, 9, "label", .7) + 7) + text(x + 7.5, y + 13.4, n, 9, CREAM, "label", track=.7)
    for (x, y), (n, *_r) in zip(SPOTS, Wd.OUTSIDE): b += '<circle cx="%g" cy="%g" r="4" fill="#15161d" stroke="%s" stroke-width="1.5"/><circle cx="%g" cy="%g" r="1.4" fill="%s"/>' % (x, y, CREAM, x, y, CREAM) + text(x, y + 17, n, 9, CREAM, "label", "middle", .7)
    b += text(532, 66, "LAKE", 11, "#7f9ab4", "label", "middle", 3) + text(532, 80, "SOLANA", 11, "#7f9ab4", "label", "middle", 3)
    b += text(MW - 12, 20, Wd.CITY.upper(), 15, WHITE, "label", "end", 1.4)
    b += s.rect(0, 0, MW, MH, s.rad([(0, "#000", 0), (.75, "#000", 0), (1, "#05060a", .55)], .5, .5, .75))
    return crop(MX, MY, MW, MH, G(b, 'transform="translate(%d %d)"' % (MX, MY)), s)
def spot(i, col):
    if i < len(AREAS): xs, ys = zip(*AREAS[i]); d = "M" + "L".join("%g %g" % q for q in AREAS[i]) + "z"; x0, y0, x1, y1 = min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4; b = P(d, col, 'fill-opacity=".14"') + L(d, col, 2.4)
    else: x, y = SPOTS[i - len(AREAS)]; x0, y0, x1, y1 = x - 14, y - 14, x + 14, y + 14; b = '<circle cx="%g" cy="%g" r="10" fill="%s" fill-opacity=".16" stroke="%s" stroke-width="2.4"/>' % (x, y, col, col)
    return crop(MX + x0, MY + y0, x1 - x0, y1 - y0, G(b, 'transform="translate(%d %d)"' % (MX, MY)))

VH = 122                                        # height of the picture on a place card
def card(i):
    import art_places as Pl
    s = Pl.scene(i); name, short, desc = Wd.PLACES[i]
    b = '<rect x="%d" y="%d" width="%d" height="%d" fill="#1a1922"/>' % (CX, TOP, CW, BOT - TOP) + G("".join(s.body), 'transform="translate(%d %d) scale(%g)"' % (CX, TOP, CW / s.w))
    b += '<rect x="%d" y="%d" width="%d" height="%d" fill="#1a1922"/>' % (CX, TOP + VH, CW, BOT - TOP - VH)
    b += text(CX + 16, TOP + VH + 27, name, 19, CREAM, "label", track=1.05) + text(CX + 16, TOP + VH + 42, short, 9.6, WHITE, "body")
    b += para(CX + 16, TOP + VH + 62, desc, 9.8, CW - 32, "#bdbac4", 1.5)[0]
    return crop(CX, TOP, CW, BOT - TOP, b, s)
def seen(v):
    t = "Visited" if v else "Not visited yet"; w = text_w(t, 7, "body") + 8
    return crop(CX + 14, BOT - 30, w + 4, 18, '<rect x="%g" y="%g" width="%.1f" height="15" rx="2.2" fill="%s" stroke="#a5a3a8" stroke-width=".7"/>' % (CX + 16, BOT - 29, w, "#3a3627" if v else "none") + text(CX + 20, BOT - 19, t, 7, CREAM if v else MUTE, "body"))

# ================================================================== Collectibles: a contact sheet
FCOL, FROW = 8, 3; FW, FH, FP = 100, 66.5, 107.75; SH = 92; SP = 106.5
COUNT_X, COUNT_Y = 54 + text_w("COLLECTIBLES", 34, "label", 1.6) + 18, 84
def _frame_xy(i): return X0 + 4 + (i % FCOL) * FP, TOP + (i // FCOL) * SP + (SH - FH) / 2
def collect_page():
    s = Scene(W, H); b = ""; R = random.Random(2)
    for r in range(FROW):
        y = TOP + r * SP
        b += s.rect(X0, y, X1 - X0, SH, s.lin([(0, "#241a15"), (.5, "#1b1412"), (1, "#241a15")]))
        b += P("".join("M%.1f %.1fh6v4.6h-6zM%.1f %.1fh6v4.6h-6z" % (x, y + 3.2, x, y + SH - 7.8) for x in [X0 + 5 + k * 11.98 for k in range(72)]), INK)
        for c in range(FCOL):
            i = r * FCOL + c; x, fy = _frame_xy(i)
            b += s.rect(x, fy, FW, FH, s.lin([(0, "#0b0a0c"), (1, "#121013")], 0, 0, 1, 1)) + '<rect x="%.2f" y="%.2f" width="%g" height="%g" fill="none" stroke="#3a2a20" stroke-width=".8"/>' % (x, fy, FW, FH)
            b += text(x + FW / 2, fy + FH / 2 + 5.5, str(i + 1), 16, "#3b332f", "label", "middle")
            b += text(x + FW - 2, y + 11.6, "%d" % (i + 1), 5.4, "#d98d3c", "label", "end") + (text(x + 2, y + 11.6, "SAFETY FILM  400", 5.4, "#d98d3c", "label", track=.5) if c % 3 == 0 else P("M%.1f %.1fl4 -2v4z" % (x + 2, y + 9.7), "#d98d3c"))
    return crop(X0, TOP, X1 - X0, BOT - TOP, b, s)
def frame(i):
    """a frame once it has been found: developed, with Danny's title for it"""
    s = Scene(W, H); x, y = _frame_xy(i); R = random.Random(100 + i)
    b = s.rect(x, y, FW, FH, s.lin([(0, "#c9c6bd"), (.55, "#8b8982"), (1, "#3c3b39")], R.random(), 0, R.random(), 1)) + E(x + R.uniform(20, 80), y + R.uniform(10, 34), 26, 18, s.rad([(0, "#fff", .55), (1, "#fff", 0)]))
    b += s.rect(x, y + FH - 15, FW, 15, "#141316", 'opacity=".82"') + text(x + 5, y + FH - 5, Wd.FRAMES[i], 7, WHITE, "body")
    return crop(x, y, FW, FH, b, s)

# ================================================================== Progress
STAT_X = 624
ROW_P = (BOT - TOP) / len(Wd.STATS)
def STAT_Y(i): return TOP + ROW_P * i + ROW_P / 2 + 9.4
TICK_X, TICK_DY = CX + 24, 24.6; TICK_Y = TOP + 56
def progress_page():
    s = Scene(W, H); b = ""
    for i, (n, note) in enumerate(Wd.STATS):
        y = TOP + ROW_P * i
        b += s.rect(X0, y, 586, .9, LINE) + text(X0 + 15.5, y + ROW_P / 2 + .5, n, 13, WHITE, "body") + text(X0 + 15.5, y + ROW_P / 2 + 14.5, note, 9.4, MUTE, "text")
    b += s.rect(X0, BOT - .9, 586, .9, LINE)
    b += s.rect(CX, TOP, CW, BOT - TOP, "#1a1922") + text(CX + 16, TOP + 30, "PLACES", LABEL_S, CREAM, "label", track=1.05)
    for i, (n, *_r) in enumerate(Wd.PLACES):
        y = TICK_Y + i * TICK_DY
        b += '<circle cx="%g" cy="%g" r="4.6" fill="none" stroke="%s" stroke-width="1.1"/>' % (TICK_X, y, DIM) + text(TICK_X + 14, y + 3.8, n.title(), 10.6, "#c9c6d0", "body")
        b += text(CX + CW - 16, y + 3.6, "City" if i < len(Wd.DISTRICTS) else "Outside", 8.6, DIM, "text", "end")
    return crop(X0, TOP, X1 - X0, BOT - TOP, b, s)
LABEL_S = 16
def tick():
    return Costume('<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 14 14"><circle cx="7" cy="7" r="5.6" fill="%s"/><path d="M4.4 7.2l1.9 1.9l3.4 -3.9" fill="none" stroke="#17161c" stroke-width="1.5"/></svg>' % CREAM, 7, 7)

# ================================================================== Settings
NS = len(Wd.SETTINGS); ROW_DY = (BOT - TOP) / (NS + 1); ROW_H = ROW_DY - 3; ROW_CX = X0 + 293; ROW_CY = TOP + ROW_DY / 2
BAR_X0, BAR_W = 400, 196
def _ry(i): return ROW_CY + ROW_DY * (i - 1)
def row_rect(i): return (X0, _ry(i) - ROW_DY / 2, X0 + 586, _ry(i) + ROW_DY / 2)
def control_rect(i): return (BAR_X0 - 12, _ry(i) - ROW_DY / 2, BAR_X0 + BAR_W + 34, _ry(i) + ROW_DY / 2)
def settings_page():
    s = Scene(W, H); b = ""
    for i, (n, *_r) in enumerate(Wd.SETTINGS, 1):
        b += text(X0 + 15.5, _ry(i) + 4.6, n, 13, WHITE, "body")
    b += text(X0 + 15.5, _ry(NS + 1) + 4.6, "Reset to defaults", 13, WHITE, "body")
    return crop(X0, TOP, 586, BOT - TOP, b, s)
def rowbar(col): return crop(0, 0, 586, ROW_H, '<rect width="586" height="%g" fill="#fff" fill-opacity=".07"/><rect x="1" y="1" width="584" height="%g" fill="none" stroke="%s" stroke-width="2"/>' % (ROW_H, ROW_H - 2, col), own=True)
def value(i, v):
    y = _ry(i); opts = Wd.SETTINGS[i - 1][2]; b = ""
    if opts is None:
        sw = BAR_W / 10
        for k in range(10): b += '<rect x="%.2f" y="%.2f" width="%.2f" height="9" fill="%s"/>' % (BAR_X0 + k * sw + 1, y - 4.5, sw - 2, CREAM if k < v else "#34333d")
        b += text(BAR_X0 + BAR_W + 26, y + 4.6, str(v), 13, WHITE, "body", "end")
    else:
        mid = BAR_X0 + BAR_W / 2; n = len(opts)
        b += text(mid, y + 2, opts[v - 1], 13, WHITE, "body", "middle") + P("M%g %gl-7 5l7 5z" % (BAR_X0 + 8, y - 5), CREAM, 'opacity="%g"' % (1 if v > 1 else .25)) + P("M%g %gl7 5l-7 5z" % (BAR_X0 + BAR_W - 8, y - 5), CREAM, 'opacity="%g"' % (1 if v < n else .25))
        for k in range(n): b += '<rect x="%.2f" y="%.2f" width="11" height="2.4" fill="%s"/>' % (mid - n * 7 + k * 14 + 1.5, y + 9, CREAM if k == v - 1 else "#45434f")
    return crop(BAR_X0 - 6, y - ROW_DY / 2 + 2, BAR_W + 40, ROW_DY - 4, b)

# ================================================================== hand-off to the intro
def handoff():
    x = 380; head, l1, l2 = Wd.HANDOFF; w = text_w("Hand-off point", 7, "body") + 8
    b = '<rect x="%d" y="139" width="%.1f" height="15" rx="2.2" fill="none" stroke="#a5a3a8" stroke-width=".7"/>' % (x, w) + text(x + 4, 149, "Hand-off point", 7, WHITE, "body")
    b += text(x, 192, head, 34, CREAM, "label", track=1.6)
    p, y = para(x, 220, l1, 13, 430, WHITE, 1.5, "body"); b += p
    p, y = para(x, y + 8, l2, 13, 430, "#bdbac4", 1.5); b += p
    return crop(x - 4, 134, 500, 200, b)

def costumes(add, glyphs):
    """add every sub-screen costume the menu switches to"""
    n = len(Wd.PLACES)
    add("page_c", city_map()); add("page_o", collect_page()); add("page_p", progress_page()); add("page_e", settings_page())
    add("head_o", heading("COLLECTIBLES", "Danny shot one last roll. The camera was pawned and the prints went everywhere.")); add("head_p", heading("PROGRESS", "What the game is keeping track of.")); add("head_e", heading("SETTINGS", "Changes apply right away."))
    add("ctx_o", context("DANNY'S LAST ROLL", "Frames show up here as you find them")); add("ctx_p", context("PROGRESS", "Counts go up as you play"))
    for i, (name, short, _d) in enumerate(Wd.PLACES, 1):
        add("card%d" % i, card(i - 1)); add("ctx_c%d" % i, context(name, "District of " + Wd.CITY if i <= len(Wd.DISTRICTS) else "Outside the city"))
        for c, col in enumerate(Wd.HIGHLIGHTS, 1): add("spot%d_%d" % (i, c), spot(i - 1, col))
    add("seen0", seen(0)); add("seen1", seen(1)); add("tick", tick())
    for i in range(len(Wd.FRAMES)): add("frame%d" % (i + 1), frame(i))
    for c, col in enumerate(Wd.HIGHLIGHTS, 1): add("rowbar%d" % c, rowbar(col))
    for i, (name, help_, opts) in enumerate(Wd.SETTINGS, 1):
        add("ctx_e%d" % i, context(name.upper(), help_))
        for v in range(11) if opts is None else range(1, len(opts) + 1): add("val%d_%d" % (i, v), value(i, v))
    add("ctx_e%d" % (NS + 1), context("RESET", "Puts all %d settings back to where they started." % NS))
    for size in (1, 2):
        for k, ch in enumerate(glyphs, 1):
            if (size, ch) != (1, "$"): add("g%d_%d" % (size, k), glyph(ch, size))
