"""The five main-menu pictures (rendered stills from stills/, see ../render), the light that moves on them, and the train wipe."""
import random
from kit import *

A_W, A_H = 284 * ART, 185 * ART          # the two large tiles
B_W, B_H = 284 * ART, 104 * ART          # the two short tiles
C_W, C_H = 251 * ART, 305 * ART          # the tall tile
def picture(name, w, h): return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%g" height="%g" viewBox="0 0 %g %g">%s</svg>' % (w, h, w, h, still(name, 0, 0, w, h))
TILES = [(picture(n, w, h), w, h) for n, w, h in (("new_game", 284, 185), ("continue", 284, 185), ("collectibles", 284, 104), ("progress", 284, 104), ("settings", 251, 305))]

# ------------------------------------------------------------------ moving light: a soft overlay per picture whose strength the menu varies
def _lite(w, h, *spots):
    def mk():
        s = Scene(w, h)
        for x, y, r, c, a, ry in spots: s.add(s.glow(x, y, r, c, a, ry))
        return s
    return mk
LIGHTS = [_lite(A_W, A_H, (392, 356, 190, "#fff0cf", .5, 210)),
          _lite(A_W, A_H, (246, 240, 210, "#ffdca0", .5, 200), (866, 60, 120, "#ffa04a", .5, 90)),
          _lite(B_W, B_H, (640, 200, 420, "#eaf2ff", .35, 260)),
          _lite(B_W, B_H, (560, 110, 330, "#5fd0a0", .30, 110), (1074, 140, 70, "#ffc06a", .5, 70)),
          _lite(C_W, C_H, (400, 40, 520, "#ff3f58", .42, 150))]

# ------------------------------------------------------------------ the train that crosses the screen when a new game starts
def train_car(w, h):
    """one car, wider than the screen, blurred along its direction of travel"""
    from art_ui import Costume
    s = Scene(w, h); R = random.Random(6); a = s.add
    a(s.rect(0, 0, w, h, "#07080c"), s.rect(0, 26, w, 420, s.lin([(0, "#2a303c"), (.12, "#8b94a3"), (.2, "#5c6575"), (.7, "#3b4352"), (1, "#171b24")])))
    b = ""
    for i in range(8):
        x = 24 + i * 121
        door = i in (2, 5)
        b += s.rect(x, 104, 106, 156 if not door else 270, s.lin([(0, "#fff4d0"), (.6, "#ffdf9e"), (1, "#c98d4a")]) if not door else "#4b5464")
        if door: b += s.rect(x + 8, 116, 42, 150, "#ffe9b8") + s.rect(x + 56, 116, 42, 150, "#ffe9b8")
        elif R.random() < .8:
            px = x + R.uniform(26, 74); b += P("M%.0f 260c-2 -40 8 -52 22 -56c-14 -12 -14 -40 6 -40s20 28 6 40c14 4 24 16 22 56z" % (px - 28), "#2b2430")
    b += s.rect(0, 300, w, 13, "#c2412f") + s.rect(0, 318, w, 4, "#d9dee4", 'opacity=".6"')
    a(G(b, s.blur(9, 0)), s.rect(0, 60, w, 280, s.lin([(0, "#ffe2a4", 0), (.4, "#ffe2a4", .2), (1, "#ffe2a4", 0)])))
    a(s.rect(0, 446, w, 94, "#06070a"), G("".join('<circle cx="%d" cy="470" r="38" fill="#1c2029"/><circle cx="%d" cy="470" r="14" fill="#4a5160"/>' % (x, x) for x in (120, 230, 770, 880)), s.blur(7, 0)), s.rect(0, 500, w, 5, "#8f98a6", 'opacity=".8"'))
    a(s.rect(0, 0, 12, h, "#050609"), s.rect(w - 12, 0, 12, h, "#050609"))
    return Costume(s.svg(w, h), w / 2, h / 2)
