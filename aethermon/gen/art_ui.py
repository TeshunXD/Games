"""Everything this game draws as shapes: text as outlines, panels, buttons, SKIP. Sizes are stage units (960x540), y goes down from the top left.

A picture is (svg, width, height, anchor x, anchor y). Canvases are whole numbers wide, so a picture at a whole position is pixel exact."""
import json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = json.load(open(os.path.join(HERE, "art", "ui", "font.json"), encoding="utf-8"))
CHARS = "".join(FONT["glyphs"])
MINT, CORAL, WHITE, DARK, GREY, DIM = "#66ffcc", "#ff6666", "#ffffff", "#4d4d4d", "#808080", "#8c8c8c"
INK_ROW = "#707070"                                      # white at brightness -56, which is how the game tints the values
CAP = 0.705                                              # height of a capital, of the type size
TRACK, SPACE = 0.012, 0.07                               # the reference sets its type slightly open, with wide word spaces (both of the type size, on top of the font's own)

# ---------------- text ----------------
def advance(s, i):
    """from letter i to the next, in type sizes"""
    return (FONT["glyphs"][s[i]][0] + FONT["kern"].get(s[i:i + 2], 0)) / FONT["upm"] + TRACK + (SPACE if s[i] == " " else 0)
def width(s, size): return (sum(advance(s, i) for i in range(len(s))) - TRACK) * size
def spots(s, size):
    """where each letter starts"""
    x, out = 0, []
    for i in range(len(s)): out.append(x * size); x += advance(s, i)
    return out
def glyph(c, x, y, size):
    """outline of one character with its origin at x, y"""
    k = size / FONT["upm"]; out = []
    for cmd, nums in re.findall(r"([A-Za-z])([^A-Za-z]*)", FONT["glyphs"][c][1]):
        v = [float(n) for n in re.findall(r"-?\d*\.?\d+", nums)]
        if cmd == "H": v = [x + n * k for n in v]
        elif cmd == "V": v = [y - n * k for n in v]
        else: v = [x + n * k if j % 2 == 0 else y - n * k for j, n in enumerate(v)]
        out.append(cmd + " ".join("%.2f" % n for n in v))
    return "".join(out)
def text(s, x, y, size, fill, anchor=0):
    """baseline at y; anchor 0 starts at x, 1 centres on it, 2 ends there"""
    x -= width(s, size) * anchor / 2
    return '<path fill="%s" d="%s"/>' % (fill, "".join(glyph(c, x + dx, y, size) for c, dx in zip(s, spots(s, size))))

def svg(w, h, body): return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (w, h, w, h, body)
def even(n): return 2 * math.ceil(n / 2)
def label(s, size, fill, anchor=0):
    """a line of text; its place is the baseline, at the start, middle or end of the line"""
    pad = 4; w = even(width(s, size)) + 2 * pad; up, down = math.ceil(size * 0.8) + pad, math.ceil(size * 0.26) + pad
    x = pad + (w - 2 * pad) * anchor // 2
    return svg(w, up + down, text(s, x, up, size, fill, anchor)), w, up + down, x, up
def letter(c, size, fill):
    """one character, placed by its origin on the baseline"""
    pad = 4; w = math.ceil(FONT["glyphs"][c][0] / FONT["upm"] * size) + 2 * pad; up, down = math.ceil(size * 0.8) + pad, math.ceil(size * 0.26) + pad
    return svg(w, up + down, '<path fill="%s" d="%s"/>' % (fill, glyph(c, pad, up, size))), w, up + down, pad, up

# ---------------- panels ----------------
def rect(x, y, w, h, r, fill): return '<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s"/>' % (x, y, w, h, r, fill)
def chevron(x, y, half, col, w=3): return '<path d="M%g %g L%g %g L%g %g" fill="none" stroke="%s" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"/>' % (x - half, y, x, y + half * 0.52, x + half, y, col, w)
def panel(w, h, r, fill, body=""): return svg(w, h, rect(0, 0, w, h, r, fill) + body), w, h, 0, 0

# places, screen units from the top left
CARD = (32, 28, 720, 348)
MORE = (212, 412, 360, 68)
NEW = (664, 434, 264, 46)
NEW_ALONE = (348, 247, 264, 46)
SECOND = (384, 434, 264, 46)                             # left of NEW: Back beside Start, Replace beside Keep
SLOTS = [(32, 100 + 108 * i, 720, 92) for i in range(3)]
FIELD = (32, 214, 720, 92)
SKIP = (838, 482, 122, 58)                               # what can be clicked; it reaches into the corner
SKIP_BOX = (846, 490, 90, 34)
VERSION_AT = (928, 518)
ROWS = [154 + 46 * i for i in range(5)]
ROW_X, ROW_END, ROW_SIZE = 124, 660, 34

def card():
    b = text("Continue", 88 - CARD[0], 103 - CARD[1], 62, DARK)
    for s, y in zip(("Trainer:", "Time:", "Start:", "Badges:", "Aetherdex:"), ROWS): b += text(s, ROW_X - CARD[0], y - CARD[1], ROW_SIZE, INK_ROW)
    return panel(CARD[2], CARD[3], 45, MINT, b)
def button(s, w, h, on, off=False):
    fill, ink = (MINT, DARK) if on else (DARK, WHITE)
    if off: fill, ink = "#262626", "#6b6b6b"
    return panel(w, h, 14, fill, text(s, w / 2, h / 2 + 25 * CAP / 2, 25, ink, 1))
def more(on):
    fill, ink = (MINT, DARK) if on else (DARK, WHITE); w, h = MORE[2:]
    return panel(w, h, 16, fill, text("More Adventures", w / 2, 33, 25, ink, 1) + chevron(w / 2, 47, 16, ink))
def slot(kind):
    """0 a save, 1 the chosen one, 2 an empty place: an outline, because there is nothing to choose"""
    w, h = SLOTS[0][2:]
    if kind == 2: return svg(w, h, '<rect x="1" y="1" width="%d" height="%d" rx="25" fill="none" stroke="#333" stroke-width="2"/>' % (w - 2, h - 2) + text("Empty", 34, h / 2 + 34 * CAP / 2, 34, "#5c5c5c")), w, h, 0, 0
    return panel(w, h, 26, MINT if kind else DARK)
def skip(hover):
    _, _, w, h = SKIP_BOX; ink = WHITE if hover else DIM; s = "SKIP"; tw = width(s, 18) + 14
    x = (w - tw) / 2; y = h / 2 + 18 * CAP / 2
    b = (rect(0, 0, w, h, 11, DARK) if hover else "") + text(s, x, y, 18, ink) + '<path d="M%g %g l4.6 5.2 l-4.6 5.2" fill="none" stroke="%s" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>' % (x + tw - 5.6, h / 2 - 5.2, ink)
    return svg(w, h, b), w, h, 0, 0
