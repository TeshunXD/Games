"""Everything this game draws as shapes: text as outlines, panels, buttons, SKIP. Sizes are stage units (960x540), y goes down from the top left.

A picture is (svg, width, height, anchor x, anchor y). Canvases are whole numbers wide, so a picture at a whole position is pixel exact."""
import json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = json.load(open(os.path.join(HERE, "art", "ui", "font.json"), encoding="utf-8"))
CHARS = "".join(FONT["glyphs"])
MINT, CORAL, WHITE, DARK, GREY, DIM = "#66ffcc", "#ff6666", "#ffffff", "#4d4d4d", "#808080", "#8c8c8c"
SAYS = "#e0503f"                                         # who is speaking, in the speech bubble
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
SKIP = (838, 482, 122, 58)                               # what can be clicked; it reaches into the corner
SKIP_BOX = (846, 490, 90, 34)
VERSION_AT = (928, 518)
ROWS = [154 + 46 * i for i in range(5)]
ROW_X, ROW_END, ROW_SIZE = 124, 660, 34

def card():
    b = text("Continue", 88 - CARD[0], 103 - CARD[1], 62, DARK)
    for s, y in zip(("Trainer:", "Time:", "Start:", "Badges:", "Aetherdex:"), ROWS): b += text(s, ROW_X - CARD[0], y - CARD[1], ROW_SIZE, INK_ROW)
    return panel(CARD[2], CARD[3], 45, MINT, b)
def button(s, w, h, on):
    fill, ink = (MINT, DARK) if on else (DARK, WHITE)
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
def skip_dark():
    """behind it in the flight, where the ground is bright"""
    _, _, w, h = SKIP_BOX; return svg(w, h, '<rect width="%g" height="%g" rx="11" fill="#000" opacity=".6"/>' % (w, h)), w, h, 0, 0

# ================ the adventure ================
def blades():
    """a tuft of tall grass, to be drawn in front of somebody's legs; it bends round its foot"""
    b = ""
    for i, (x, h, lean, c) in enumerate(((4, 15, -5, "#143c08"), (9, 21, -3, "#1f500d"), (14, 18, 2, "#0f3405"), (18, 25, -1, "#2f6315"), (23, 20, 3, "#174509"), (28, 23, 5, "#25560f"), (33, 16, 6, "#143c08"), (12, 13, 4, "#3a7020"), (26, 14, -4, "#316618"))):
        x += 4; b += '<path d="M%g 32 Q%g %g %g %g Q%g %g %g 32 Z" fill="%s"/>' % (x - 2, x - 2 + lean * .2, 32 - h * .6, x + lean, 32 - h, x + 1.6 + lean * .3, 32 - h * .5, x + 2, c)
    return svg(44, 34, b), 44, 34, 22, 32

# speech: a white bubble at the top, or at the bottom when the speaker stands high up in the picture, with a tail to the speaker
BUBBLE = (150, 22, 660, 146); BUBBLE_LOW = 372
TALK = 25.5; TALK_X, TALK_ROOM = 32, 596; TALK_LINES = (68, 98); NAME_LINE = 35         # three lines
ASK = (686, 176, 124, 104); ASK_LOW = 260
def bubble(): return panel(BUBBLE[2], BUBBLE[3], 24, WHITE)
def more_arrow(): return svg(24, 16, '<path d="M3 3 H21 L12 14 Z" fill="%s" stroke="%s" stroke-width="2" stroke-linejoin="round"/>' % (SAYS, SAYS)), 24, 16, 12, 8
TAILS = [60, 90, 130, 180, 240, 310, 390]                # how long; a little scaling does the rest
def tail(n):
    """its tip is the anchor and it points left, so turning it by an angle points it anywhere"""
    return svg(n + 2, 34, '<path d="M1 17 L%d 2 V32 Z" fill="%s"/>' % (n, WHITE)), n + 2, 34, 1, 17
def answer(i):
    """Yes over No, one of them chosen"""
    w, h = ASK[2:]; b = rect(0, 0, w, h, 20, DARK) + rect(3, 3, w - 6, h - 6, 17, WHITE) + rect(9, 9 + 44 * i, w - 18, 42, 13, MINT)
    for k, s in enumerate(("Yes", "No")): b += text(s, w / 2, 39 + 44 * k, 25, DARK, 1)
    return svg(w, h, b), w, h, 0, 0
def prompt(word):
    """the key to press, over whoever or whatever it is about"""
    w = even(width(word, 17)) + 52; return svg(w, 34, rect(0, 0, w, 34, 11, "#1c1c1c") + rect(6, 6, 22, 22, 6, WHITE) + text("E", 17, 23, 17, DARK, 1) + text(word, 38, 23, 17, WHITE)), w, 34, w // 2, 34
def place_sign(name, sub):
    """where you have just come: the name, and under it what else it is called"""
    w = even(max(width(name, 34), width(sub, 18))) + 76; return svg(w, 84, rect(0, 0, w, 84, 20, "#1c1c1c", ).replace("/>", ' opacity=".82"/>') + text(name, w / 2, 42, 34, WHITE, 1) + text(sub, w / 2, 67, 18, MINT, 1)), w, 84, w // 2, 0
def objective(s):
    """one line, the word in braces in mint"""
    a, k, b = re.match(r"(.*?)\{(.*?)\}(.*)", s).groups(); full = a + k + b; z = 22; w = even(width(full, z)) + 76; at = spots(full, z)
    def part(p, i, col): return "".join('<path fill="%s" d="%s"/>' % (col, glyph(c, 50 + at[i + j], 27.5, z)) for j, c in enumerate(p) if c != " ")
    return svg(w, 40, '<rect width="%d" height="40" rx="20" fill="#000" opacity=".66"/>' % w + part(a, 0, WHITE) + part(k, len(a), MINT) + part(b, len(a + k), WHITE)), w, 40, w // 2, 20
def needle():
    """points the way, beside the objective"""
    return svg(24, 24, '<path d="M21 12 L5 3.5 L8.5 12 L5 20.5 Z" fill="%s"/>' % MINT), 24, 24, 12, 12
def marker(): return svg(26, 22, '<path d="M4 4 H22 L13 17 Z" fill="%s" stroke="#1c1c1c" stroke-width="3" stroke-linejoin="round" paint-order="stroke"/>' % MINT), 26, 22, 13, 19
def menu_tab(on, key="Esc"): return svg(94, 30, '<rect width="94" height="30" rx="10" fill="%s" opacity="%s"/>' % (MINT if on else "#000", 1 if on else .6) + rect(6, 5, 34, 20, 6, DARK if on else WHITE) + text(key, 23, 19.5, 13.5, WHITE if on else DARK, 1) + text("Menu", 48, 20.5, 15, DARK if on else WHITE)), 94, 30, 0, 0
MENU_TAB = (16, 14, 94, 30)
def dot(r, col, ring="#1c1c1c"): n = 2 * r + 4; return svg(n, n, '<circle cx="%g" cy="%g" r="%g" fill="%s" stroke="%s" stroke-width="2"/>' % (n / 2, n / 2, r, col, ring)), n, n, n / 2, n / 2
def map_arrow(): return svg(16, 16, '<path d="M14.5 8 L3 2.4 L5.6 8 L3 13.6 Z" fill="#fff" stroke="#1c1c1c" stroke-width="1.6" stroke-linejoin="round"/>'), 16, 16, 8, 8

# the Trainer Card. The name, the numbers and the picture are put on it by the game.
TC = (560, 344); TC_NAME = (404, 74, 280); TC_ROWS = [150, 186, 222, 258]; TC_FACE = (430, 268)
def trainer_card(title):
    w, h = TC; b = rect(0, 0, w, h, 26, WHITE) + rect(0, 30, w, 64, 0, DARK) + text(title, 26, 72, 28, MINT)
    for s, y in zip(("ID", "Money", "Time", "Aetherdex"), TC_ROWS): b += rect(26, y - 23, 274, 31, 8, "#ececec") + text(s, 38, y - 1, 18, GREY)
    b += rect(322, 112, 212, 164, 12, "#dfe7e4") + text("Badges", 26, 316, 18, GREY)
    for i in range(8): b += '<rect x="%g" y="295" width="30" height="30" rx="7" fill="none" stroke="#c6c6c6" stroke-width="2"/>' % (110 + i * 54)
    return svg(w, h, b), w, h, w // 2, h // 2

# choosing one of three
PICKS = [(84 + i * 272, 46, 248, 330) for i in range(3)]
TYPE_COL = {"nature": "#7da343", "fire": "#d65f3a", "water": "#3f8cc0", "plain": "#8d8478"}
def pick_panel(col, on):
    w, h = PICKS[0][2:]; f = re.sub("[^0-9a-f]", "", col); dark = "#" + "".join("%02x" % int(int(f[i:i + 2], 16) * (.86 if on else .42)) for i in (0, 2, 4)); lit = col if on else "#" + "".join("%02x" % int(int(f[i:i + 2], 16) * .52) for i in (0, 2, 4))
    b = rect(0, 0, w, h, 22, WHITE if on else "#1c1c1c") + rect(5, 5, w - 10, h - 10, 17, lit) + '<path d="M5 252 H%d V%d Q%d %d %d %d H22 Q5 %d 5 %d Z" fill="%s"/>' % (w - 5, h - 22, w - 5, h - 5, w - 22, h - 5, h - 5, h - 22, dark)
    return svg(w, h, b), w, h, 0, 0
def sentence(): return svg(792, 92, '<rect width="792" height="92" rx="22" fill="#000" opacity=".78"/>'), 792, 92, 396, 46

# the duel: four long stones to choose from, plates with the names, a strip for what happens
def stone(w, h, col, on, body=""):
    """a long flat stone with pointed ends: the shape of everything you can choose in a duel"""
    k = h * .42; p = lambda i: "M%g %g L%g %g H%g L%g %g L%g %g H%g Z" % (i, h / 2, k + i * .4, i, w - k - i * .4, w - i, h / 2, w - k - i * .4, h - i, k + i * .4)
    return svg(w, h, '<path d="%s" fill="%s"/><path d="%s" fill="%s"/>' % (p(0), WHITE if on else "#1c1c1c", p(4 if on else 3), col) + body), w, h, w // 2, h // 2
DUEL = {"fight": (640, 424, "#c9503f"), "bag": (440, 459, "#b98a2e"), "mons": (840, 459, "#3f8f63"), "run": (640, 494, "#3f7fae")}
STONE = (222, 62)
def duel_stone(word, col, on): return stone(*STONE, col, on, text(word, STONE[0] / 2, STONE[1] / 2 + 24 * CAP / 2, 24, WHITE, 1))
MOVES = [(478, 426), (738, 426), (478, 494), (738, 494)]; MOVE = (252, 62); BACK = (900, 460); BACK_BOX = (92, 62)
def move_stone(col, on): return stone(*MOVE, col, on)
def back_stone(on): return stone(*BACK_BOX, "#5a5a5a", on, text("Back", BACK_BOX[0] / 2, BACK_BOX[1] / 2 + 18 * CAP / 2, 18, WHITE, 1))
PLATE = (330, 72); PLATE_OWN = (340, 104); FOE_AT = (604, 40); OWN_AT = (26, 116); BAR_ROOM = 230
def plate(w, h, flip):
    p = "M%g 0 H%g L%g %g H%g Z" % ((0, w - 26, w, h, 0) if flip else (0, w, w, h, 26)); b = '<path d="%s" fill="#1c1c1c" opacity=".86"/>' % p
    x = 26 if flip else 46; b += text("HP", x, 55, 14, "#b9b9b9") + '<path d="M%g 50 H%g" stroke="#4a4a4a" stroke-width="13" stroke-linecap="round"/>' % (x + 32, x + 32 + BAR_ROOM)
    if flip: b += text("EXP", x, 92, 11, "#9a9a9a") + '<path d="M%g 88 H%g" stroke="#4a4a4a" stroke-width="6" stroke-linecap="round"/>' % (x + 32, x + 32 + BAR_ROOM)
    return svg(w, h, b), w, h, 0, 0
def strip(): return svg(960, 104, '<rect width="960" height="104" fill="#000" opacity=".7"/>'), 960, 104, 480, 52

def tonic():
    """a small round bottle with a cork"""
    b = '<rect x="50" y="14" width="20" height="18" rx="4" fill="#b98352"/><path d="M48 30 H72 V46 Q98 58 98 82 Q98 110 60 110 Q22 110 22 82 Q22 58 48 46 Z" fill="#dff0ea"/><path d="M28 78 H92 Q94 104 60 104 Q26 104 28 78 Z" fill="#4fb794"/><path d="M34 66 Q38 56 50 51" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round"/><path d="M48 30 H72 V46 Q98 58 98 82 Q98 110 60 110 Q22 110 22 82 Q22 58 48 46 Z" fill="none" stroke="#2b3a36" stroke-width="4" stroke-linejoin="round"/>'
    return svg(120, 124, b), 120, 124, 60, 66

# the pause menu, and the end of the part
PAUSE = [(40, 96 + 62 * i, 226, 48) for i in range(5)]; SHEET = (296, 60, 624, 420); ACT = (640, 412, 250, 46); SHORT = (296, 90, 624, 196); ACT_SHORT = (640, 212, 250, 46)
def sheet(short): return panel(*(SHORT if short else SHEET)[2:], 26, "#262626")
END_AT = [(232, 392, 232, 48), (496, 392, 232, 48)]
def veil(k): return svg(16, 9, '<rect width="16" height="9" fill="#000" opacity="%g"/>' % k), 16, 9, 8, 4.5
