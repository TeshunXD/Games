"""Pictures for what lies over the game: subtitles, objectives, prompts, the small map, the pause screen."""
import math
import art_pages as Pg, controls as Ct, station as St, world as Wd
from art_ui import BASE_Y, MUTE, WHITE, W, H, caps, context, crop, heading, hint_layout, hints
from kit import CREAM, L, P, css_transforms, text, text_w
ACCENT = "#5fcdff"                       # the one colour for "go here": the key word, the map's route and dots, the marks in the world
EDGE = "#08090d"                         # thin dark outline round words that lie straight on the picture
MID = W / 2

def outlined(x, y, s, size, col, face="body", anchor="start", w=2.6):
    under = 'stroke="%s" stroke-width="%.1f" stroke-linejoin="round"' % (EDGE, w * 1000 * (2 if face == "label" else 1) / size)
    return text(x, y, s, size, EDGE, face, anchor, extra=under) + text(x, y, s, size, col, face, anchor)

# ---------------- bottom centre: a subtitle, and above it the objective, each in its own place ----------------
LEFT, RIGHT, FLOOR, ORDER = 40, 920, 500, 447        # the map starts at LEFT, prompts end at RIGHT, and both share a baseline with the subtitle; the objective stands on ORDER
def bar(): return crop(0, 380, W, 160, '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#07070b" stop-opacity="0"/><stop offset=".42" stop-color="#07070b" stop-opacity=".42"/><stop offset="1" stop-color="#07070b" stop-opacity=".8"/></linearGradient></defs><rect y="380" width="960" height="160" fill="url(#g)"/>')
def pool():
    """the dark under a subtitle while the map is up: it stops short of the map"""
    g = '<defs><radialGradient id="g">%s</radialGradient></defs>' % "".join('<stop offset="%g" stop-color="#07070b" stop-opacity="%g"/>' % q for q in ((0, .8), (.45, .62), (.75, .2), (1, 0)))
    return crop(150, 420, 660, 120, g + '<ellipse cx="480" cy="482" rx="320" ry="58" fill="url(#g)"/>')
def line(who, s, map_up=True):
    """a subtitle: the speaker's name over what is said"""
    w = text_w(s, 17, "body"); assert MID - w / 2 > (YARD.x + YARD.w + 12 if map_up else 200) and MID + w / 2 < 750, s                # clear of the map, clear of the prompts
    return crop(MID - w / 2 - 6, 456, w + 12, 50, text(MID, 473, Wd.SPEAKERS[who - 1], 13, CREAM, "label", "middle", track=.9) + outlined(MID, FLOOR - 5, s, 17, WHITE, anchor="middle", w=1.8))
def objective(s, beside):
    """a command in outlined white, its {key word} in the accent colour; beside: the prompts to the right of it"""
    a, rest = s.split("{"); b, c = rest.split("}"); z = 20; w = text_w(a + b + c, z, "body"); x = MID - w / 2; out = ""
    assert MID - w / 2 > YARD.x + YARD.w + 12 and MID + w / 2 + 24 < min(prompt_layout(n)[0][0] for n in beside), s
    for part, col, before in ((a, WHITE, ""), (b, ACCENT, a), (c, WHITE, a + b)): out += outlined(x + text_w(before, z, "body"), ORDER, part, z, col)
    return crop(x - 6, ORDER - 22, w + 12, 30, out)

# ---------------- prompts ----------------
K = 1.25                                 # prompts in the game are a little larger than the menu's
def prompt_layout(name):
    """[(x0, x1, svg, action, baseline)], leftmost first; the walking ones stand on top of each other to leave the middle free"""
    its = Ct.PROMPTS[name]; rows = [[i] for i in its] if name.startswith("move") else [its]
    return sorted((*h, y) for n, r in enumerate(rows) for y in [FLOOR - 27 * (len(rows) - 1 - n)] for h in hint_layout(r, K, outlined, RIGHT, y))
def prompts(name): q = prompt_layout(name); x, y = q[0][0] - 6, min(h[4] for h in q) - 20; return crop(x, y, RIGHT + 6 - x, FLOOR + 12 - y, "".join(h[2] for h in q))
def prompt_rects(name): return [(x0 - 8, y - 18, x1 + 8, y + 11, act) for x0, x1, _, act, y in prompt_layout(name) if act]
def ask(s):
    """the prompt over a place he can look at"""
    sv, w = caps(0, Ct.USE_CAPS, K); full = w + 7 + text_w(s, 13.5, "body"); x = MID - full / 2
    return crop(x - 4, BASE_Y - 18, full + 8, 26, caps(x, Ct.USE_CAPS, K)[0] + outlined(x + w + 7, BASE_Y, s, 13.5, WHITE), own=True)

# ---------------- the map ----------------
class Sheet:
    """one map panel: its place on the screen and the piece of world it covers. Another part of the city is another Sheet with its own picture."""
    def __init__(s, x, y, w, h, wx0, wx1, wy_mid): s.x, s.y, s.w, s.h, s.s = x, y, w, h, w / (wx1 - wx0); s.x0 = wx0; s.y1 = wy_mid + h / s.s / 2
    def px(s, wx): return (wx - s.x0) * s.s
    def py(s, wy): return (s.y1 - wy) * s.s
    def box(s, x0, y0, x1, y1, col, extra=""):
        a, b, c, d = max(0, s.px(x0)), max(0, s.py(y1)), min(s.w, s.px(x1)), min(s.h, s.py(y0)); return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s" %s/>' % (a, b, c - a, d - b, col, extra)
    # stage position of a place in the world: k * metres + c
    def across(s): return s.s, s.x - s.x0 * s.s - W / 2
    def up(s): return s.s, H / 2 - s.y - s.y1 * s.s
YARD = Sheet(LEFT, FLOOR + 8 - 110, 208, 110, -3, 49, 2)
def yard_map():
    """Gant Yard station from above: the avenue under the tracks, the cross street, the platform, its stairs and the train. North is up."""
    m = YARD; big = 99; road = "#363c4a"
    b = '<rect width="%g" height="%g" rx="8" fill="#1f2430"/>' % (m.w, m.h)                                       # no clipping in TurboWarp: nothing else reaches the round corners
    b += m.box(-big, -7.4, big, 11.35, road) + m.box(39.2, -big, 47.3, big, road)
    b += "".join(L("M%.1f %.1fH%.1f" % (m.px(x0), m.py(-3.65), m.px(x1)), "#8d7b45", .7) for x0, x1 in ((-3, 38),))                                    # centre lines
    b += "".join(L("M%.1f %.1fV%.1f" % (m.px(43.25), a, c), "#8d7b45", .7) for a, c in ((0, m.py(12.2)), (m.py(-8.4), m.h)))
    # the structure: track bed with its sleepers, two pairs of rails, the platform
    b += m.box(-big, 3.7, big, 9.9, "#12141a") + "".join(m.box(x, 3.95, x + .45, 9.6, "#242833") for x in [-2.6 + 1.3 * i for i in range(40)])
    b += m.box(0, 0, 40, 3.7, "#7d766a") + m.box(0, 3.3, 40, 3.7, "#b08d3c")
    x0, y0, x1, y1 = St.STAIR; b += m.box(x0, y0, x1, y1, "#22252d") + "".join(m.box(x0 + .35 + .8 * i, y0 + .1, x0 + .75 + .8 * i, y1 - .1, "#a39b8c") for i in range(4))
    for (x0, x1), n in zip(St.CARS_X, Wd.CAR_NO):
        b += m.box(x0, St.TRAIN_Y[0] + .1, x1, St.TRAIN_Y[1] + .3, "#97a3b5", 'rx="1.6"') + text(m.px((x0 + x1) / 2), m.py(St.TRAIN_Y[0]) - 2.6, n, 7.6, "#161922", "label", "middle", track=.5)
    b += '<rect x=".5" y=".5" width="%g" height="%g" rx="7.5" fill="none" stroke="#0a0b0f" stroke-width="1"/><rect x="1.5" y="1.5" width="%g" height="%g" rx="6.6" fill="none" stroke="#e9eef8" stroke-opacity=".28" stroke-width="1"/>' % (m.w - 1, m.h - 1, m.w - 3, m.h - 3)
    n = m.w - 24; b = '<g transform="translate(0 8)">%s</g><circle cx="%g" cy="8.5" r="7" fill="%s" stroke="#e9eef8" stroke-opacity=".5" stroke-width=".8"/>' % (b, n, EDGE) + text(n, 11.4, "N", 8, WHITE, "body", "middle")
    return svg_(m.w, m.h + 8, b), m.w / 2, m.h / 2 + 8
def svg_(w, h, b): return css_transforms('<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" viewBox="0 0 %g %g">%s</svg>' % (w, h, w, h, b))
def dot(big): r = 5 if big else 2.9; return svg_(16, 16, '<circle cx="8" cy="8" r="%g" fill="%s" stroke="%s" stroke-width="1.6"/>' % (r, ACCENT, EDGE)), 8, 8
def arrow(): return svg_(18, 18, '<circle cx="9" cy="9" r="7.6" fill="%s" stroke="#f7f6f4" stroke-opacity=".55" stroke-width=".8"/>' % EDGE + P("M14.2 9L5.6 13.4L7.3 9L5.6 4.6Z", WHITE)), 9, 9
DASH, GAP, FROM = 5, 3, 8                # the dashed route starts this far from the middle of the dot
STEPS = int(YARD.w / (DASH + GAP)) + 1
def route(n):
    """n dashes, laid out to the right of the target"""
    w = FROM + n * (DASH + GAP) + 2; d = "".join("M%g 3h%g" % (FROM + i * (DASH + GAP), DASH) for i in range(n))
    return svg_(w, 6, L(d, EDGE, 4.4, 'stroke-linecap="butt"') + L(d, ACCENT, 2.8, 'stroke-linecap="butt"')), 0, 3
DIGIT = 12.5; DIGIT_W = [round(text_w(c, DIGIT, "body"), 2) for c in "0123456789"]; FEET_X, FEET_Y = YARD.x + 9, YARD.y + 17
def figure(s): return svg_(text_w(s, DIGIT, "body") + 6, 20, outlined(3, 15, s, DIGIT, WHITE, w=2.2)), 3, 15

# ---------------- the pause screen ----------------
ROW_X, ROW_Y, ROW_W, ROW_DY = 54, 150, 300, 42
def pause_rect(i): return ROW_X, ROW_Y + ROW_DY * i, ROW_X + ROW_W, ROW_Y + ROW_DY * (i + 1)
def pause_rows(): return crop(ROW_X, ROW_Y, ROW_W, ROW_DY * len(Wd.PAUSE_ROWS), "".join(text(ROW_X + 15.5, ROW_Y + ROW_DY * i + 29, n, 21, CREAM, "label", track=1.1) for i, (n, _) in enumerate(Wd.PAUSE_ROWS)))
def pause_bar(col): return crop(0, 0, ROW_W, ROW_DY - 3, '<rect width="%g" height="%g" fill="#fff" fill-opacity=".07"/><rect x="1" y="1" width="%g" height="%g" fill="none" stroke="%s" stroke-width="2"/>' % (ROW_W, ROW_DY - 3, ROW_W - 2, ROW_DY - 5, col), own=True)
def controls_page(tab):
    y, dy, k = 118, 24.7, 1.35; b = "".join(text(x, y + 13, s, 11.2, MUTE, "text") for x, s in ((262, "Keyboard"), (610, "Mouse")))
    for group, rows in Ct.page(tab):
        b += text(54.8, y + 13, group.upper(), 11.5, CREAM, "label", track=.9); y += 18
        for what, keys, note, mouse in rows:
            base = y + dy / 2 + 4.6; sv, w = caps(262, keys, k, base)
            b += '<rect x="54" y="%g" width="852" height=".9" fill="#3b3a44"/>' % y + text(54.8, base, what, 13, WHITE, "body") + sv + text(262 + w + 12, base, note, 11.6, "#c9c6d0", "body") + text(610, base, mouse, 11.6, "#c9c6d0", "body"); y += dy
        y += 4
    b += text(54.8, 500, Ct.NO_TAB, 10.6, MUTE, "text") if not tab else ""
    return crop(50, 116, 860, 390, b)
def pause_costumes(add):
    """everything the pause screen switches between; the Settings page is the menu's own"""
    add("head_u", heading(*Wd.PAUSED)); add("head_k", heading("CONTROLS", "Keyboard and mouse.")); add("head_e", heading(*Wd.SETTINGS_HEAD)); add("page_u", pause_rows()); add("page_e", Pg.settings_page())
    for i, (n, note) in enumerate(Wd.PAUSE_ROWS, 1): add("ctx_u%d" % i, context(n, note))
    for c, col in enumerate(Wd.HIGHLIGHTS, 1): add("rowbar_u%d" % c, pause_bar(col))
    for t in (0, 1):
        add("page_k%d" % t, controls_page(t))
        for p, its in Ct.PAUSE_PROMPTS[t].items():
            for act in ("", *(a for _, _, a in its if a)): add("hint_%s%s%d" % (p, act, t), hints(its, act))
    Pg.settings_costumes(add)
