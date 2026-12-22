"""Pictures for the intro: rendered map tiles, people and cars from map/, and the drawn parts (wires, tags, lights, words)."""
import base64, json, math, os
import station as St, world as Wd
from kit import CREAM, G, L, P, css_transforms, text, text_w
from art_ui import BASE_Y, MUTE, WHITE, context, crop, hint_layout
HERE = os.path.dirname(os.path.abspath(__file__)); MAP = os.path.join(HERE, "map")
INDEX = json.load(open(os.path.join(MAP, "index.json")))                 # picture -> width, height (stage units), centre on the map (metres)
W, H = 960, 540
def svg(w, h, body, defs=""): return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%g" height="%g" viewBox="0 0 %g %g"><defs>%s</defs>%s</svg>' % (w, h, w, h, defs, body)
def picture(name, w, h):
    """a rendered webp inside an SVG: TurboWarp scales plain bitmap costumes with hard pixels"""
    return svg(w, h, '<image width="%g" height="%g" preserveAspectRatio="none" xlink:href="data:image/webp;base64,%s"/>' % (w, h, base64.b64encode(open(os.path.join(MAP, name + ".webp"), "rb").read()).decode()))
def size_of(name):
    """pixel size of a lossy or alpha webp"""
    d = open(os.path.join(MAP, name + ".webp"), "rb").read(40)
    if d[12:16] == b"VP8X": return 1 + int.from_bytes(d[24:27], "little"), 1 + int.from_bytes(d[27:30], "little")
    return int.from_bytes(d[26:28], "little") & 0x3fff, int.from_bytes(d[28:30], "little") & 0x3fff
def radial(i, stops): return '<radialGradient id="%s">%s</radialGradient>' % (i, "".join('<stop offset="%g" stop-color="%s" stop-opacity="%g"/>' % s for s in stops))
def linear(i, x1, y1, x2, y2, stops): return '<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%g" y1="%g" x2="%g" y2="%g">%s</linearGradient>' % (i, x1, y1, x2, y2, "".join('<stop offset="%g" stop-color="%s" stop-opacity="%g"/>' % s for s in stops))
def soft(r, col, a, ry=None, core=.0):
    """a round patch of light with a long tail"""
    ry = ry or r; return svg(2 * r, 2 * ry, '<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="url(#g)"/>' % (r, ry, r, ry), radial("g", [(core, col, a), (core + (1 - core) * .22, col, a * .52), (core + (1 - core) * .5, col, a * .17), (1, col, 0)]))

# ---------------- street ----------------
PPS = St.PPM * St.FAR
def signal(col): return soft(74, col, .55, 60, .03)

# ---------------- people ----------------
def shadow(k):
    """a lamp shadow lying to the right of the feet; k = 1 (under the lamp) to 4 (far from it)"""
    ln = (34, 52, 74, 98)[k - 1]; w = ln + 60; d = linear("g", 30, 0, 30 + ln, 0, [(0, "#03050c", .62), (.45, "#03050c", .42), (1, "#03050c", 0)]) + radial("c", [(0, "#03050c", .55), (.55, "#03050c", .3), (1, "#03050c", 0)]); b = '<ellipse cx="30" cy="30" rx="27" ry="24" fill="url(#c)"/>'
    for q, op in ((1.0, .35), (.8, .45), (.6, .6)): b += '<path d="M30 %g C%g %g %g %g %g 30 C%g %g %g %g 30 %g Z" fill="url(#g)" opacity="%g"/>' % (30 - 13 * q, 30 + ln * .4, 30 - 21 * q, 30 + ln * .95, 30 - 20 * q, 30 + ln, 30 + ln * .95, 30 + 20 * q, 30 + ln * .4, 30 + 21 * q, 30 + 13 * q, op)
    return svg(w, 60, b, d), 30, 30

# ---------------- small lights and marks on the platform ----------------
def pip(near):
    """a small cream mark on the side of the train; ringed when he is close enough to look"""
    b = P("M14 9.5l4.5 4.5l-4.5 4.5l-4.5 -4.5z", CREAM) + P("M14 8.1l5.9 5.9l-5.9 5.9l-5.9 -5.9z", "none", 'stroke="#121118" stroke-opacity=".75" stroke-width="1.2"')
    if near: b += '<circle cx="14" cy="14" r="10.6" fill="none" stroke="#121118" stroke-opacity=".6" stroke-width="3"/><circle cx="14" cy="14" r="10.6" fill="none" stroke="%s" stroke-width="1.5"/>' % CREAM
    return svg(28, 28, b)
def spark(k):
    rays = [((0, -13), (4, 6), (-9, 5)), ((9, -9), (-12, -3), (3, 11)), ((-7, -11), (12, 2), (-3, 9))][k - 1]; b = '<circle cx="34" cy="34" r="34" fill="url(#g)"/>'
    for x, y in rays: b += L("M34 34l%g %gl%g %g" % (x * .45 + 1.5, y * .45 - 1, x * .55 - 1.5, y * .55 + 1), "#eef6ff", 1.1)
    return svg(68, 68, b + '<circle cx="34" cy="34" r="2.2" fill="#fff"/>', radial("g", [(0, "#cfe4ff", .8), (.2, "#9cc4ff", .34), (.55, "#7fb0ff", .09), (1, "#7fb0ff", 0)]))
def flake(k): r = (1.5, 2.1, 3.0)[k - 1]; return soft(r * 1.5, "#e9eef8", .95, None, .35)

# ---------------- the junction box ----------------
WIRE_W = 10
def _stroke(d, i, w=WIRE_W, cap=""):
    """one wire: jacket, lit side, and a pattern that reads without its colour"""
    _, col, pat = Wd.WIRES[i]; b = L(d, "#0d0c0e", w + 2.4, cap) + L(d, col, w, cap) + L(d, "#000", w, 'opacity=".22"' + cap) + L(d, col, w * .66, cap)
    if pat == "bands": b += L(d, "#1b1712", w, 'stroke-linecap="butt" stroke-dasharray="6 15"')
    if pat == "line": b += L(d, "#eef0ee", 2.8, cap)
    if pat == "dots": b += L(d, "#26241f", 3.6, 'stroke-dasharray="0.1 11"')
    return b + L(d, "#fff", w * .22, 'opacity=".26" transform="translate(-.6 -2.3)"' + cap)
def _ferrule(x, y): return '<rect x="%g" y="%g" width="17" height="9" rx="1.6" fill="#0d0c0e"/><rect x="%g" y="%g" width="15" height="7" rx="1" fill="#b08a48"/><rect x="%g" y="%g" width="15" height="2.2" fill="#ecd39a" opacity=".8"/>' % (x - 1, y - 4.5, x, y - 3.5, x, y - 2.8)
def _swatch(x, y, i):
    """the wire's colour and pattern on a tag"""
    _, col, pat = Wd.WIRES[i]; b = '<rect x="%g" y="%g" width="20" height="8" rx="1.4" fill="%s" stroke="#15120d" stroke-width="1"/>' % (x, y, col)
    if pat == "bands": b += "".join('<rect x="%g" y="%g" width="3.4" height="8" fill="#1b1712"/>' % (x + q, y) for q in (4, 12))
    if pat == "line": b += '<rect x="%g" y="%g" width="20" height="2.4" fill="#eef0ee"/>' % (x, y + 2.8)
    if pat == "dots": b += "".join('<circle cx="%g" cy="%g" r="1.5" fill="#26241f"/>' % (x + q, y + 4) for q in (4, 10, 16))
    return b
START = St.BOX_L + 27                                    # where a wire leaves its clamp
END = St.BOX_R - 26                                      # where it goes in on the right
LOOSE = [(414, 34), (436, 30), (402, 36), (428, 26)]     # where each loose end hangs: x, how far below its own row
def loose(i):
    x, dy = LOOSE[i]; y = St.BOX_ROWS[i]; return crop(START - 8, y - 14, x - START + 34, dy + 34, _stroke("M%g %gC%g %g %g %g %g %g" % (START, y, START + 42, y - 2, x - 46, y + dy, x, y + dy), i) + _ferrule(x, y + dy))
def joined(i, j):
    y0, y1 = St.BOX_ROWS[i], St.BOX_ROWS[j]; top, bot = min(y0, y1), max(y0, y1)
    return crop(START - 8, top - 16, END - START + 30, bot - top + 60, _ferrule(END - 2, y1) + _stroke("M%g %gC%g %g %g %g %g %g" % (START, y0, START + 130, y0 + 26, END - 130, y1 + 26, END, y1), i))
SEG = 30
def segment(i): return svg(SEG + 14, 16, _stroke("M7 8H%g" % (SEG + 7), i, cap=' stroke-linecap="butt"')), (SEG + 14) / 2, 8
def ferrule(): return svg(20, 12, _ferrule(2, 6)), 2, 6
def tag(i, where):
    """a stamped tag: 'w' tied to the loose wire's clamp, 'p' above a post, with its own small lamp"""
    s = Wd.WIRES[i][0]; w = 64; b = '<rect x="1.6" y="2.4" width="%g" height="17" rx="2" fill="#000" opacity=".45"/><rect x="1" y="1" width="%g" height="17" rx="2" fill="#cfc4a3" stroke="#2a2318" stroke-width="1"/>' % (w, w) + _swatch(5, 5.5, i) + text(30, 13.8, s, 11.5, "#1d1812", "label", track=.6)
    return svg(w + 4, 22, b), 1, 9.5
def jewel(on): return (soft(17, "#8effa8", .95, None, .12) if on == 1 else soft(17, "#ff5a3a", .95, None, .12) if on == 2 else svg(34, 34, '<circle cx="17" cy="17" r="5" fill="#0f1210"/><circle cx="17" cy="17" r="3.6" fill="#2b3a2e"/><circle cx="15.8" cy="15.6" r="1" fill="#8ba08f" opacity=".7"/>'))
def pick_ring(col): return svg(76, 60, '<rect x="2" y="2" width="72" height="56" rx="7" fill="none" stroke="#0d0c0e" stroke-opacity=".7" stroke-width="4"/><rect x="2" y="2" width="72" height="56" rx="7" fill="none" stroke="%s" stroke-width="2"/>' % col)

# ---------------- words ----------------
HINTS = {"talk": [("Skip", ["Esc"], "k"), ("Next", ["Enter"], "o")], "walk": [("Walk", ["move"], ""), ("Pause", ["Esc"], "k")], "look": [("Look", ["E"], "o"), ("Pause", ["Esc"], "k")], "find": [("Next", ["Enter"], "o")],
         "box": [("Choose", ["move"], ""), ("Connect", ["Enter"], ""), ("Leave", ["Esc"], "k")], "title": [("Start", ["Enter"], "o")], "end": [("Back to menu", ["Enter"], "o")], "pause": [("Resume", ["Esc"], "k"), ("Back to menu", ["Enter"], "o")]}
def bar(): return svg(W, 160, '<rect width="960" height="160" fill="url(#g)"/>', linear("g", 0, 0, 0, 160, [(0, "#07070b", 0), (.42, "#07070b", .42), (1, "#07070b", .80)])), W / 2, H / 2 - 380
def line(who, s): return crop(50, 440, 700, 56, text(54.6, 459, Wd.SPEAKERS[who - 1], 13, CREAM, "label", track=.9) + text(54.6, 482, s, 17, WHITE, "body"))
def found(head, s): return crop(50, 440, 700, 56, text(54.6, 459, head, 13, CREAM, "label", track=.9) + text(54.6, 482, s, 17, WHITE, "body"))
def hints(name):
    b = "".join(sv for _, _, sv, _ in hint_layout(HINTS[name])); x = min(h[0] for h in hint_layout(HINTS[name])); return crop(x - 6, 478, 906 - x, 28, b)
def hint_rects(name): return [(x0 - 8, 474, x1 + 8, 508, act) for x0, x1, _, act in hint_layout(HINTS[name]) if act]
def title(): a, b, c = Wd.INTRO_TITLE; return crop(80, 190, 800, 160, text(480, 262, a, 58, CREAM, "label", "middle", track=2) + text(480, 296, b, 17, WHITE, "body", "middle") + text(480, 320, c, 14, MUTE, "body", "middle"))
def card(words): return crop(80, 200, 800, 130, text(480, 262, words[0], 40, CREAM, "label", "middle", track=1.6) + text(480, 294, words[1], 14.5, WHITE, "body", "middle"))
def sheet(): return svg(W + 8, H + 8, '<rect width="%d" height="%d" fill="#050508"/>' % (W + 8, H + 8))
