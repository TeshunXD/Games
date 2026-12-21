"""Menu chrome: everything that is not a picture. Coordinates are screen pixels on the 960x540 stage, y down.
crop() turns a screen region into a costume whose sprite sits at (0, 0), so nothing needs positioning in the scripts."""
from kit import *
import world as Wd

W, H = 960, 540
# measured from the owner's reference (2560x1440, scaled by 0.375)
RECTS = [(54, 136, 284, 185), (356, 136, 284, 185), (54, 337, 284, 104), (356, 337, 284, 104), (665, 136, 251, 305)]
LABEL = 18.25; LTRACK = 1.05
WHITE = "#f7f6f4"; MUTE = "#9b98a3"; DIM = "#6d6a76"
BASE_Y = 494.6                       # baseline of the button hints

class Costume:
    def __init__(s, data, cx, cy): s.data, s.cx, s.cy = data, cx, cy
def crop(x, y, w, h, body, scene=None, own=False):
    """own=True: rotation centre in the middle of the region (the sprite is positioned by script)"""
    d = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%g" height="%g" viewBox="0 0 %g %g"><defs>%s</defs><g transform="translate(%g %g)">%s</g></svg>' % (
        w, h, w, h, "".join(scene.defs) if scene else "", -x, -y, body)
    return Costume(css_transforms(d), w / 2 if own else W / 2 - x, h / 2 if own else H / 2 - y)

# ---------------- background ----------------
MOODS = [("#7a4a35", "#8a4a2c", "#3a4f66"), ("#5a2430", "#8a5a2c", "#28324f"), ("#1f4a3a", "#5d5a2c", "#17332f"), ("#6a1f28", "#7a2b30", "#2c1a30"), ("#5a1c40", "#8a2f46", "#26305c")]   # top, right, bottom per tile
def backdrop():
    s = Scene(W, H)
    b = s.rect(0, 0, W, H, INK)
    b += E(120, -10, 420, 190, s.rad([(0, "#2a2422"), (1, "#2a2422", 0)])) + E(W, 60, 210, 330, s.rad([(0, "#3a3230"), (1, "#3a3230", 0)]))
    return crop(0, 0, W, H, b, s)
def glow(i):
    """soft colour behind the menu, picked up from the selected picture"""
    s = Scene(W, H); t, r, b = MOODS[i]
    g = lambda c, a: s.rad([(0, c, a), (.3, c, a * .62), (.6, c, a * .22), (.82, c, a * .05), (1, c, 0)])
    return crop(-30, -20, W + 60, H + 40, E(590, -20, 330, 200, g(t, .62)) + E(915, 78, 200, 200, g(r, .8)) + E(860, 560, 300, 130, g(b, .7)) + E(150, 590, 260, 110, g(b, .35)), s)

# ---------------- logo ----------------
def logo():
    """the title as a stop on a train's destination roll: painted cloth lit from behind, with the next name just showing"""
    x, y, w, h = 834, 45, 82, 73; pad = 8; s = Scene(110, 90); f = font("logo"); cap = f["cap"] / f["upm"]; yy = y + 8.4
    s.defs.append('<clipPath id="win"><rect x="%g" y="%g" width="%g" height="%g"/></clipPath>' % (x + 2, y + 2, w - 4, h - 4))
    lit = "#fbf1d8"; b = s.rect(x, y, w, h, "#07070a") + s.rect(x + 2, y + 2, w - 4, h - 4, s.rad([(0, "#26242a"), (1, "#101014")], .46, .44, .7)); t = ""
    for line in Wd.LOGO:
        size = (w - 2 * pad) / text_w(line, 1, "logo"); t += text(x + pad, yy + size * cap, line, size, lit, "logo"); yy += size * cap + 3.6
    size = (w - 2 * pad) / text_w(Wd.NEXT_STOP, 1, "logo"); b += G(t + text(x + pad, yy + 1.6 + size * cap, Wd.NEXT_STOP, size, lit, "logo", extra='opacity=".62"'), 'clip-path="url(#win)"')
    b += s.rect(x + 2, yy - .5, w - 4, .6, "#000", 'opacity=".55"') + s.rect(x + 2, yy + .1, w - 4, .4, "#fff", 'opacity=".10"')                      # the crease where the cloth was last folded
    b += s.rect(x + 2, y + 2, w - 4, h - 4, s.rad([(0, "#07070a", 0), (.5, "#07070a", .02), (1, "#07070a", .46)], .45, .40, .74))                         # the lamp behind it sits a little left of the middle
    b += '<rect x="%g" y="%g" width="%g" height="%g" fill="none" stroke="#3b3a40" stroke-width="1.2"/>' % (x + .6, y + .6, w - 1.2, h - 1.2) + s.rect(x + 2, y + 2, w - 4, 1.6, "#000", 'opacity=".6"')
    return crop(x - 4, y - 4, w + 8, h + 8, b, s)

# ---------------- tabs, headings ----------------
def keycap_tab(cx, y, c):
    return P("M%.1f %.1fh17v6.5q0 4.5 -4.5 4.5h-8q-4.5 0 -4.5 -4.5z" % (cx - 8.5, y), "#4b494c") + text(cx, y + 8.4, c, 7.6, "#17161c", "body", "middle")
def tabs(active, hover=0):
    x1, x2 = 75, 159.4; w1, w2 = text_w(Wd.TABS[0], 16, "body"), text_w(Wd.TABS[1], 16, "body")
    b = keycap_tab(92, 40, "Q") + keycap_tab(x2 + w2 / 2, 40, "E")
    for i, (x, w) in enumerate(((x1, w1), (x2, w2)), 1):
        if i == active: b += '<rect x="%.1f" y="63" width="%.1f" height="33.4" rx="16.7" fill="#ffffff"/>' % (x - 21, w + 42) + text(x, 85.4, Wd.TABS[i - 1], 16, "#101016", "body")
        else:
            if hover: b += '<rect x="%.1f" y="63.6" width="%.1f" height="32.2" rx="16.1" fill="#ffffff" fill-opacity=".08" stroke="#ffffff" stroke-opacity=".5" stroke-width="1.2"/>' % (x - 21, w + 42)
            b += text(x, 85.4, Wd.TABS[i - 1], 16, WHITE, "body")
    return crop(50, 36, 240, 64, b)
def heading(title, sub):
    return crop(50, 36, 700, 80, text(54, 84, title, 34, CREAM, "label", track=1.6) + text(54.8, 105, sub, 11.2, MUTE, "text"))

# ---------------- tiles ----------------
def labels(saved):
    b = ""
    for i, (x, y, w, h) in enumerate(RECTS):
        locked = i == 1 and not saved
        b += text(x + 15.5, y + h - 16.2, Wd.TILES[i][0], LABEL, CREAM, "label", track=LTRACK, extra='opacity=".62"' if locked else "")
        if locked:
            lx, ly = x + 15.6, y + h - 49
            b += '<rect x="%g" y="%g" width="%.1f" height="13" rx="3" fill="#0b0b11" fill-opacity=".72"/>' % (lx, ly, text_w(Wd.NO_SAVE[2], 8, "label", .7) + 21)
            b += P("M%g %gh7v5.4h-7zM%g %gv-1.6a2.1 2.1 0 0 1 4.2 0v1.6h-1.1v-1.6a1 1 0 0 0 -2 0v1.6z" % (lx + 5, ly + 5.4, lx + 6.4, ly + 5.4), CREAM) + text(lx + 15.5, ly + 9.7, Wd.NO_SAVE[2], 8, CREAM, "label", track=.7)
    return crop(54, 136, 862, 305, b)
RINGS = [(284, 185), (284, 104), (251, 305)]
def ring(shape, col):
    w, h = RINGS[shape]
    return crop(0, 0, w, h, '<rect x="1.5" y="1.5" width="%g" height="%g" fill="none" stroke="%s" stroke-width="3"/>' % (w - 3, h - 3, col), own=True)

# ---------------- context block and button hints ----------------
def context(head, detail, badge=None, badge_w=None):
    b = text(54.6, 474.4, head, 11.25, CREAM, "label", track=.75) + text(54.8, 489.4, detail, 11.2, WHITE, "body")
    if badge or badge_w:
        w = badge_w or text_w(badge, 7, "body") + 7.6
        b += '<rect x="54.5" y="494.6" width="%.1f" height="15" rx="2.2" fill="none" stroke="#a5a3a8" stroke-width=".7"/>' % w
        if badge: b += text(58.3, 504.6, badge, 7, WHITE, "body")
    return crop(50, 460, 480, 54, b)
def keycap(x, label):
    """cream cap with a dark legend; returns (svg, width)"""
    if label == "move":
        return '<circle cx="%.2f" cy="491.4" r="6.75" fill="%s"/>' % (x + 6.75, CREAM) + G("".join(P("M0 -4.9l2 2.3h-4z", "#15141a", 'transform="rotate(%d)"' % a) for a in (0, 90, 180, 270)), 'transform="translate(%.2f 491.4)"' % (x + 6.75)), 13.5
    w = max(13.5, text_w(label, 7.6, "body") + 9)
    return '<rect x="%.2f" y="484.65" width="%.2f" height="13.5" rx="%g" fill="%s"/>' % (x, w, 6.75 if w < 14 else 4.2, CREAM) + text(x + w / 2, 494.1, label, 7.6, "#15141a", "body", "middle"), w
def hint_layout(items):
    """items: (label, [keys], action). Right-aligned to 894.4 like the reference; returns [(x0, x1, svg, action)]"""
    x = 894.4; out = []
    for lab, keys, act in reversed(items):
        body = ""; x1 = x
        for k in reversed(keys):
            sv, w = keycap(0, k); x -= w; body += keycap(x, k)[0]; x -= 3
        x -= 5.5; tw = text_w(lab, 10.2, "body"); x -= tw
        body += text(x, BASE_Y, lab, 10.2, CREAM, "body"); out.append((x, x1, body, act)); x -= 11.5
    return out[::-1]
HINTS = {"s": [("Move", ["move"], ""), ("Select", ["Enter"], "o")], "c": [("Browse", ["move"], ""), ("Back", ["Esc"], "k")],
         "o": [("Back", ["Esc"], "k")], "p": [("Back", ["Esc"], "k")], "e": [("Change", ["move"], ""), ("Back", ["Esc"], "k")], "h": [("Back to menu", ["Esc"], "k")]}
def hints(page, hover=""):
    b = '<rect x="706" y="468.2" width="182" height="1.1" fill="#3f3e43"/>'
    for x0, x1, sv, act in hint_layout(HINTS[page]):
        if act and act == hover: b += '<rect x="%.1f" y="480.4" width="%.1f" height="22" rx="7" fill="#fff" fill-opacity=".12"/>' % (x0 - 6, x1 - x0 + 12)
        b += sv
    return crop(700, 464, 206, 42, b)
def hint_rects(page): return [(x0 - 6, 479, x1 + 6, 504, act) for x0, x1, _, act in hint_layout(HINTS[page]) if act]

# ---------------- numbers ----------------
NUM_BADGE = 38                       # width of the badge that holds a number
GSIZE = {1: (7, "body", WHITE, 0), 2: (24, "label", CREAM, .9)}
def glyph_adv(c, size):
    z, face, _, tr = GSIZE[size]; return text_w(c, z, face) + tr
def glyph(c, size):
    z, face, col, _ = GSIZE[size]; w = glyph_adv(c, size)
    return Costume(crop(-1, -z, w + 2, z * 1.3, text(0, 0, c, z, col, face) if c != " " else "").data, 1, z)
def tab_rects():
    w1, w2 = text_w(Wd.TABS[0], 16, "body"), text_w(Wd.TABS[1], 16, "body")
    return [(1, 54, 75 + w1 + 21), (2, 159.4 - 21, 159.4 + w2 + 21)]
