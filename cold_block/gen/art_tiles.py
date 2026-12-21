"""The five main-menu pictures. Each returns a Scene authored at 4x."""
import base64, os, random
from kit import *

A_W, A_H = 284 * ART, 185 * ART          # the two large tiles
B_W, B_H = 284 * ART, 104 * ART          # the two short tiles
C_W, C_H = 251 * ART, 305 * ART          # the tall tile

def label_shade(s, h=300, a=.72):
    """darkens the lower left so the tile's label always reads"""
    return s.rect(0, s.h - h, s.w, h, s.lin([(0, "#07080c", 0), (1, "#07080c", a)]))

# ------------------------------------------------------------------ NEW GAME: Marcus on the platform at dawn
FACE = ("M14 -70C2 -50 -6 -28 -7 -12C-9 -4 -5 4 -1 12C-6 26 -17 42 -24 53C-27 59 -24 65 -16 66C-12 67 -8 68 -6 71C-8 77 -13 80 -13 85"
        "C-13 89 -9 90 -4 91C-10 93 -12 97 -10 102C-8 107 -4 108 -3 112C-8 118 -9 128 -3 136C4 143 18 145 30 142C52 137 74 126 85 106C93 88 96 70 96 50L122 -40C92 -80 40 -84 14 -70Z")
def new_game():
    s = Scene(A_W, A_H); R = random.Random(11); W, H = s.w, s.h; vx, vy = 268, 428
    a = s.add
    a(s.rect(0, 0, W, H, s.lin([(0, "#1f2a38"), (.26, "#3f4f60"), (.45, "#8b8289"), (.565, "#e8b187"), (.6, "#f3c493")])))
    for x, y, rx, ry, c, o in [(150, 120, 330, 26, "#5b6877", .8), (520, 190, 360, 20, "#77777f", .7), (60, 250, 300, 16, "#b58f86", .7), (430, 300, 330, 12, "#e0a589", .7),
                               (330, 60, 420, 30, "#33414f", .8), (240, 350, 260, 9, "#ffd9a8", .6)]:
        a(E(x, y, rx, ry, c, 'opacity="%g" %s' % (o, s.blur(16, 7))))
    # downtown, far off in the haze
    a(G(skyline(R, -10, 640, 440, 40, 120, "#93858a", 20, 50, roof=False), 'opacity=".75"'))
    for x, w, h in [(96, 30, 220), (134, 40, 268), (182, 26, 180), (330, 34, 232), (372, 46, 170), (424, 28, 205), (470, 38, 140)]:
        a('<path d="M%d 440v-%dh%dv%dz" fill="%s"/>' % (x, h, w, h, s.lin([(0, "#64697a"), (1, "#a18d8d")])))
        if h > 200: a(L("M%d %dv-44" % (x + w / 2, 440 - h), "#64697a", 2.4))
    a(s.rect(0, 330, 640, 130, s.lin([(0, "#f0bd92", 0), (1, "#f0bd92", .65)])))
    # snowy rooftops this side of downtown
    a(skyline(R, -20, 250, 520, 60, 128, "#39424f", 50, 96, ["#f7c36b", "#ffdf9a"], .10, (6, 9, 15, 20)))
    a(skyline(R, -20, 236, 560, 40, 96, "#262d39", 60, 110, ["#f7b95c"], .10, (8, 11, 18, 24)))
    for x, y, w in [(-6, 470, 70), (90, 488, 84), (196, 474, 46)]: a(P("M%d %dq%d -9 %d 0z" % (x, y, w / 2, w), "#b9c3cf", 'opacity=".75"'))
    a(E(60, 430, 34, 60, "#d9cfcb", 'opacity=".35" %s' % s.blur(14)), E(196, 420, 22, 48, "#e6d6ca", 'opacity=".35" %s' % s.blur(12)))
    # track bed running to the vanishing point
    a(poly([(vx - 14, vy), (vx + 16, vy), (520, H), (-420, H)], s.lin([(0, "#8a8284"), (.25, "#3b4048"), (1, "#14181f")])))
    ties = "";
    for i in range(24):
        t = (i / 24) ** 2.1; y = vy + 4 + t * (H - vy); k = (y - vy) / (H - vy)
        ties += "M%.0f %.0fL%.0f %.0f" % (vx - 640 * k, y, vx + 236 * k, y)
        if i % 4 == 0: pass
    a(L(ties, "#0b0e13", 9, 'opacity=".75"'))
    a(L("M%d %dL-330 %d M%d %dL-60 %d M%d %dL150 %d M%d %dL400 %d" % (vx - 8, vy, H, vx - 4, vy, H, vx + 2, vy, H, vx + 8, vy, H), "#c7b7ab", 3.4, 'opacity=".75"'))
    a(L("M%d %dL-46 %d M%d %dL166 %d" % (vx - 4, vy, H, vx + 2, vy, H), "#ffe3bd", 1.6, 'opacity=".8"'))
    # railing on the far side
    a(L("M%d %dL-240 520M%d %dL-240 592" % (vx - 12, vy - 8, vx - 12, vy), "#161b23", 5))
    # the train coming in
    a(s.glow(vx + 2, vy - 22, 190, "#fff0c8", .9), P("M%d %dh44v-50q0 -8 -8 -8h-28q-8 0 -8 8z" % (vx - 18, vy + 4), "#3a4350"),
      P("M%d %dh14v18h-14zM%d %dh14v18h-14z" % (vx - 13, vy - 42, vx + 7, vy - 42), "#151a22"), P("M%d %dh20v7h-20z" % (vx - 6, vy - 52), "#ffb347"))
    a('<circle cx="%d" cy="%d" r="5.5" fill="#fffbe8"/><circle cx="%d" cy="%d" r="5.5" fill="#fffbe8"/>' % (vx - 9, vy - 12, vx + 17, vy - 12))
    # platform: planks, warning strip, snow
    a(poly([(vx + 18, vy), (W + 60, vy + 4), (W + 60, H), (470, H)], s.lin([(0, "#8d7a72"), (.2, "#4a4443"), (1, "#1d1d22")])))
    pl = "".join("M%d %dL%.0f %d" % (vx + 18, vy, x, H) for x in range(560, 3200, 62)); a(L(pl, "#0d0f14", 2.4, 'opacity=".55"'))
    a(poly([(vx + 17, vy), (vx + 24, vy), (560, H), (452, H)], s.lin([(0, "#e8bd71"), (.4, "#c68e2f"), (1, "#8a5c17")])))
    dots = ""
    for i in range(26):
        t = (i / 26) ** 2; y = vy + 8 + t * (H - vy); k = (y - vy) / (H - vy); r = 1 + 6 * k
        for u in (.25, .5, .75): x = vx + 17 + (452 - vx - 17) * k + (7 + 101 * k) * u; dots += "M%.0f %.0fa%.1f %.1f 0 1 0 %.1f 0a%.1f %.1f 0 1 0 -%.1f 0" % (x - r, y, r, r * .5, 2 * r, r, r * .5, 2 * r)
    a(P(dots, "#5d3c0c", 'opacity=".6"'))
    a(P("M560 740Q610 650 700 640T940 655L1200 640V740Z", "#c9d2dc", 'opacity=".20" %s' % s.blur(9)))
    # canopy, posts and heat lamps
    a(poly([(vx + 60, vy - 66), (470, 0), (W, 0), (W, 250)], s.lin([(0, "#0d1118"), (1, "#2b3039")], 1, 0, 0, 1)))
    a(L("M%d %dL560 0M%d %dL760 0M%d %dL1010 0M%d %dL1136 90M%d %dL1136 180" % ((vx + 60, vy - 66) * 5), "#3b424d", 5, 'opacity=".8"'))
    for x, top, bot, w in [(392, 330, 470, 7), (446, 284, 500, 11), (548, 196, 565, 18)]:
        a(P("M%d %dh%dV%dh-%dz" % (x, top, w, bot, w), "#141920"), P("M%d %dh%gV%dh-%gz" % (x, top, w * .28, bot, w * .28), "#e0a987", 'opacity=".55"'))
    a(P("M1066 0h38V740h-38z", s.lin([(0, "#5a3a2b"), (.3, "#1d2028"), (1, "#0d1015")], 0, 0, 1, 0)))
    for x, y, r in [(566, 118, 60), (690, 74, 105)]:
        a(s.glow(x, y + 6, r * 1.6, "#ff7a2b", .75), P("M%g %gh%gl%g 14h-%gz" % (x - r * .4, y - 8, r * .8, r * .12, r * 1.04), "#1b1a1d"), P("M%g %gh%gv5h-%gz" % (x - r * .4, y + 5, r * .8, r * .8), "#ffd29a"))
    a(s.glow(985, 40, 420, "#ff7a2b", .8), P("M860 0h250l26 34h-300z", "#17161a"), P("M866 34h238v13h-238z", "#ffe0b0"), P("M866 34h238v13h-238z", "#ff9a3d", s.blur(9)))
    a(_marcus(s))
    a(G("".join(E(x, y, r, r * .55, "#fff", 'opacity="%g"' % o) for x, y, r, o in [(676, 318, 34, .32), (628, 306, 44, .24), (572, 290, 52, .16)]), s.blur(13)))
    a(flakes(R, W, H, 46, "#ffffff", 1.4, 3.6, .55), label_shade(s, 270, .66), s.grain(.16))
    return s

def _marcus(s):
    jk, jk2, jd = "#28344a", "#3c4d69", "#131a27"
    o = ""
    # far shoulder and body: navy work jacket
    o += P("M770 352C716 378 672 414 654 478C636 560 630 650 626 744H1110C1108 640 1104 540 1076 466C1052 404 990 366 912 340Z", s.lin([(0, jk2), (.35, jk), (1, jd)], 0, 0, 1, .3))
    # hi-vis vest
    vest = "M764 368C722 400 700 448 692 520C684 600 680 670 678 744H908C914 640 926 540 922 470C916 420 900 380 884 352Z"
    o += P(vest, s.lin([(0, "#f08a3a"), (.35, "#dd5a1c"), (.8, "#a83a10"), (1, "#7c280b")], 0, 0, 1, .15))
    o += L("M838 372C800 440 782 560 778 744", "#7c280b", 5) + L("M845 372C808 440 790 560 786 744", "#ffb27a", 1.8, 'opacity=".6"')
    for d, w in [("M690 610C740 622 850 624 914 606", 34), ("M886 372C878 440 880 540 872 744", 30)]:
        o += L(d, "#8d949c", w, 'stroke-linecap="butt"') + L(d, "#dfe6ea", w * .55, 'opacity=".75"') + L(d, "#f4f7d0", 3, 'opacity=".9"')
    o += P("M700 700q90 26 200 4l-2 40h-222z", "#5d1d08", 'opacity=".45" %s' % s.blur(8))
    # strap of the tool bag
    o += L("M912 372C868 480 800 610 716 760", "#0c0f16", 26, 'stroke-linecap="butt"') + L("M901 368C857 476 789 606 705 756", "#5a4d40", 3, 'opacity=".8"')
    # near arm, bent, holding a coffee
    o += P("M936 376C1010 380 1070 430 1084 520C1092 590 1070 660 1010 690C930 726 800 716 712 690L700 610C770 628 860 628 916 600C930 560 900 440 936 376Z", s.lin([(0, "#55688a"), (.3, jk), (.8, "#182133"), (1, "#0f1520")], .6, 0, .35, 1))
    o += L("M958 410C985 470 975 560 925 604M930 610C880 640 800 640 740 628M1010 420C1040 470 1046 540 1020 590M1046 640C990 676 900 690 830 684", "#0e1420", 6, 'opacity=".6" %s' % s.blur(3))
    o += L("M1020 396C1066 430 1088 480 1088 540", "#ff9a52", 7, 'opacity=".85" %s' % s.blur(2.5)) + L("M948 380C990 384 1016 394 1040 414", "#ffb273", 5, 'opacity=".9" %s' % s.blur(1.5))
    o += L("M1000 498C1040 500 1066 506 1086 514", "#c9d0d6", 22, 'stroke-linecap="butt" opacity=".75"') + L("M1000 498C1040 500 1066 506 1086 514", "#fff", 5, 'opacity=".6"')
    # paper cup, then the gloved hand around it
    o += P("M604 556h92l-12 122h-68z", s.lin([(0, "#f1e8dd"), (.45, "#c5b8ac"), (1, "#6d625f")], 0, 0, 1, 0)) + P("M598 544h104v15h-104z", "#efe9e2") + P("M650 544h52v15h-52z", "#8a7f7c", 'opacity=".55"') + P("M609 606h82l-4 38h-74z", "#7b3f22", 'opacity=".85"')
    g = s.lin([(0, "#4a4f5a"), (.6, "#262a33"), (1, "#14171d")], 0, 0, .4, 1)
    o += P("M742 612C716 602 690 604 676 612C652 606 632 608 626 616C616 622 618 632 626 635C618 640 618 652 627 655C620 661 622 671 631 674C628 682 634 690 646 691C672 696 712 698 740 694Z", g)
    o += L("M628 635C650 632 672 632 690 636M628 655C650 652 672 652 690 656M632 674C652 671 672 671 688 674", "#0c0e13", 3, 'opacity=".8"') + L("M630 616C650 610 668 612 682 616M676 612C690 606 706 606 722 610", "#8b95a5", 2.4, 'opacity=".7"')
    # neck and collar
    o += P("M806 300L800 392C836 420 890 400 910 372L900 268Z", s.lin([(0, "#7d503b"), (.5, "#50301f"), (1, "#2d1a14")], 0, 0, 1, 0))
    o += P("M784 346C800 392 850 400 924 330C944 338 950 352 946 372C916 420 836 446 790 420C770 404 768 370 784 346Z", s.lin([(0, "#5a6d8d"), (.5, "#2b3850"), (1, "#141b29")], 0, 0, 1, .2))
    o += L("M790 352C808 388 856 394 920 336", "#0c111b", 5, 'opacity=".7"') + L("M930 336C946 344 950 356 946 372", "#ff9a52", 5, 'opacity=".9" %s' % s.blur(1.5))
    return o + G(_marcus_head(s), 'transform="translate(765 212) scale(.93)"')

def _marcus_head(s):
    s.defs.append('<clipPath id="face"><path d="%s"/></clipPath>' % FACE)
    skin = s.lin([(0, "#b98a6c"), (.22, "#996649"), (.55, "#6d4431"), (1, "#3a231b")], 0, .3, 1, .45)
    o = P("M104 -40C150 -30 164 10 156 52C150 86 130 104 112 112L90 90Z", "#1a1412")                       # cropped hair at the nape
    o += P(FACE, skin)
    inner = ""
    inner += E(66, 40, 44, 70, "#2a1712", 'opacity=".55" %s' % s.blur(16))                                 # side plane of the face
    inner += P("M-30 20C0 20 24 26 34 40C28 56 10 60 -6 62Z", "#4e2f22", 'opacity=".45" %s' % s.blur(7))
    inner += P("M-14 -34C10 -40 40 -40 66 -22L60 -6C36 -18 14 -16 -8 -8Z", "#3a221a", 'opacity=".6" %s' % s.blur(5))   # shadow under the cap
    inner += E(24, 44, 22, 11, "#cf9d7c", 'opacity=".55" transform="rotate(24 24 44)" %s' % s.blur(6))     # cheekbone
    inner += L("M-4 14C-9 28 -18 42 -24 52", "#e2bda0", 5, 'opacity=".8" %s' % s.blur(1.6))                 # bridge of the nose, lit by the sky
    inner += L("M10 -40C2 -30 -3 -20 -5 -10", "#dcb799", 6, 'opacity=".65" %s' % s.blur(2.5))
    inner += P("M-22 62C-14 70 -6 72 6 66L10 74C0 80 -10 78 -16 74Z", "#2c1812", 'opacity=".6" %s' % s.blur(3))
    # beard: dense along the jaw, thinner on the cheek
    beard = "M-18 70C-6 74 10 72 22 80C34 92 60 78 78 40L110 40L100 120L30 160L-20 146Z"
    inner += P(beard, "#1b1210", 'opacity=".80" %s' % s.blur(6)) + P("M-16 78C-4 84 -2 98 -6 112L-16 116Z", "#8c5743", 'opacity=".55" %s' % s.blur(2))
    inner += '<path d="%s" fill="#000" %s opacity=".5"/>' % (beard, s.noise(.35, .2, "#0d0807", 5, 2.3, 5))
    o += G(inner, 'clip-path="url(#face)"')
    # lips, nostril
    o += P("M-13 85C-12 80 -7 77 -3 77C4 80 12 85 18 90C10 92 2 92 -4 91C-9 90 -13 89 -13 85Z", "#5c3429") + P("M-10 100C-12 96 -9 93 -4 92C4 93 12 92 18 90C14 99 4 105 -4 105C-8 105 -9 103 -10 100Z", "#7e4a3b")
    o += L("M-5 91C4 93 12 92 20 89", "#26130f", 2.4) + P("M-9 61C-3 55 5 57 6 62C2 66 -5 65 -9 61Z", "#2a1611") + L("M3 50C11 54 12 62 7 67", "#4a2a20", 2.6, 'opacity=".8"')
    # eye: looking down the track; heavy lids, bag underneath
    o += P("M4 20C8 11 20 7 34 12C26 24 14 27 6 25Z", "#d7c5b6") + P("M5 24C3 18 5 13 11 11C16 13 17 22 13 26C10 27 7 26 5 24Z", "#231410") + '<circle cx="7.6" cy="16.5" r="1.7" fill="#fff"/>'
    o += L("M2 21C7 10 20 6 37 13", "#150b08", 4) + L("M6 7C16 0 30 1 42 9", "#3b2119", 2.4, 'opacity=".8"') + L("M7 27C16 29 26 25 32 18", "#3f241c", 2, 'opacity=".9"') + L("M8 34C18 37 28 33 36 26", "#472a20", 2.6, 'opacity=".6" %s' % s.blur(1))
    o += P("M-9 -5C4 -16 24 -18 50 -6C34 -8 16 -6 -4 4Z", "#150e0c")
    # ear
    o += P("M88 18C92 2 114 0 120 18C124 38 114 62 102 66C94 64 92 50 90 40Z", s.lin([(0, "#7d4e38"), (1, "#b06a43")], 0, 0, 1, 0)) + L("M96 22C102 10 114 14 113 28C112 42 106 50 102 56M100 30C106 34 104 44 100 46", "#3a2018", 2.8, 'opacity=".9"')
    # knit cap: crown, folded cuff, ribs
    crown = "M-6 -56C-4 -118 40 -154 92 -146C142 -138 172 -92 164 -30Q80 -76 -6 -56Z"; cuff = "M-10 -18C-14 -34 -14 -48 -10 -62C56 -84 122 -68 170 -34C172 -18 168 -2 160 10C112 -26 46 -34 -10 -18Z"
    cg = s.lin([(0, "#6a7380"), (.35, "#3a414c"), (.8, "#20242c"), (1, "#2a2322")], 0, .2, 1, .4)
    o += P(crown, cg) + P(cuff, s.lin([(0, "#7a8390"), (.35, "#434b57"), (.85, "#23272f"), (1, "#3a2a24")], 0, .2, 1, .4))
    ribs = "".join("M%.0f %.0fQ%.0f %.0f %.0f %.0f" % (x0, y0, (x0 + x1) / 2 - 3, (y0 + y1) / 2, x1, y1) for x0, y0, x1, y1 in
                   [(lerp(0, 160, t), -64 - 20 * (1 - (2 * t - .9) ** 2) + 34 * t * t, lerp(-2, 152, t), -21 - 12 * (1 - (2 * t - .9) ** 2) + 34 * t * t) for t in [i / 15 for i in range(1, 15)]])
    o += L(ribs, "#14171d", 2.2, 'opacity=".55"') + L("M20 -120C16 -100 14 -84 14 -70M54 -142C48 -118 46 -98 46 -80M92 -146C90 -120 88 -100 88 -80M126 -132C128 -108 126 -88 124 -72M150 -104C152 -86 152 -70 148 -56", "#12151b", 2.4, 'opacity=".5"')
    o += L("M-9 -20C46 -36 112 -26 158 8", "#0b0d11", 4, 'opacity=".6" %s' % s.blur(1.5))
    # heat-lamp rim along the back of the head, cap and ear
    o += L("M96 -146C142 -138 170 -96 168 -40C172 -22 168 -4 160 8", "#ff9447", 6, 'opacity=".95" %s' % s.blur(2)) + L("M60 -148C80 -152 110 -148 130 -132", "#ffc48c", 4, 'opacity=".8" %s' % s.blur(1.2))
    o += L("M118 14C124 30 118 54 106 64", "#ff9b55", 3.4, 'opacity=".95" %s' % s.blur(1)) + L("M157 14C160 44 150 80 126 104", "#ff8d42", 4, 'opacity=".8" %s' % s.blur(1.6))
    return o

class Still:
    """a rendered picture from stills/. It sits inside an SVG because TurboWarp scales plain bitmap costumes with hard pixels"""
    def __init__(s, name, w, h): s.w, s.h = w * ART, h * ART; s.data = base64.b64encode(open(os.path.join(HERE, "stills", name + ".jpg"), "rb").read()).decode()
    def svg(s): w, h = s.w / ART, s.h / ART; return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%g" height="%g" viewBox="0 0 %g %g"><image width="%g" height="%g" preserveAspectRatio="none" xlink:href="data:image/jpeg;base64,%s"/></svg>' % (w, h, w, h, w, h, s.data)
def continue_(): return Still("continue", 284, 185)

# ------------------------------------------------------------------ COLLECTIBLES: Danny's camera on the pawn counter
def collectibles():
    s = Scene(B_W, B_H); R = random.Random(21); W, H = s.w, s.h; a = s.add
    a(s.rect(0, 0, W, H, s.rad([(0, "#3f7a5c"), (.35, "#25503f"), (.7, "#10261f"), (1, "#060d0c")], 690, 170, 640, True)))
    a('<rect width="%d" height="%d" fill="#000" %s opacity=".35"/>' % (W, H, s.noise(.9, .9, "#03110b", 3, 1.2, 4)))
    sh = lambda body, dx=16, dy=20, b=12, o=.6: G(body, 'transform="translate(%g %g)" opacity="%g" %s' % (dx, dy, o, s.blur(b)))
    def item(x, y, rot, body, shadow, k=1.0): a(G(sh(shadow) + body, 'transform="translate(%g %g) rotate(%g) scale(%g)"' % (x, y, rot, k)))
    # brass edge of the case and its wooden frame
    a(P("M0 0H1136V18L0 46z", s.lin([(0, "#4a2d17"), (1, "#24140b")])), P("M0 46L1136 18V26L0 56z", s.lin([(0, "#6d5122"), (.6, "#f0c878"), (1, "#8a6527")], 0, 0, 1, 0)))
    # prints: white-bordered photographs Danny took
    def print_(img): return '<rect x="-92" y="-68" width="184" height="136" rx="2" fill="%s"/>' % s.lin([(0, "#f3efe2"), (1, "#a9a699")], 1, 0, 0, 1) + '<svg x="-82" y="-58" width="164" height="110" viewBox="0 0 164 110">%s</svg>' % img
    bw1 = s.rect(0, 0, 164, 110, s.lin([(0, "#8b8d8c"), (1, "#d9d6cc")])) + P("M0 0H164V26L96 58H70L0 34z", "#26282a") + P("M22 30h7v80h-7zM132 24h8v86h-8zM60 52h4v40h-4zM100 52h4v40h-4z", "#1c1e20") + P("M0 110L72 78H94L164 110z", "#77797a") + P("M78 92c-4 -14 -2 -20 4 -21c-4 -5 -2 -11 3 -11s7 6 3 11c6 1 8 8 5 21z", "#0e0f10")
    bw2 = s.rect(0, 0, 164, 110, s.lin([(0, "#3b3d3e"), (1, "#7d7c77")], 0, 0, 1, 0)) + P("M34 110C36 84 52 78 66 74C56 60 56 34 80 32C104 34 104 60 94 74C110 78 124 86 126 110z", "#c9c4b6") + P("M56 50C54 28 66 20 82 20C98 20 108 30 104 52C98 42 66 40 56 50z", "#17181a") + P("M80 32C104 34 104 60 94 74C110 78 124 86 126 110H86z", "#55534e", 'opacity=".6"')
    rc = '<rect x="-92" y="-68" width="184" height="136"/>'
    item(908, 316, 9, print_(bw1), rc, 1.18); item(1040, 180, -15, print_(bw2), rc, 1.05)
    # the strip of negatives
    strip = '<rect x="-300" y="-38" width="600" height="76" rx="3" fill="#1d0f0a" opacity=".96"/>'
    for i in range(7):
        x = -294 + i * 85; strip += '<rect x="%d" y="-23" width="78" height="46" fill="%s"/>' % (x, s.lin([(0, "#e08a3f"), (.6, "#8d4520"), (1, "#4c2110")], 0, 0, 1, .6)) + P("M%d 23v-%dh14v-10h10v18h16v-12h12v%dz" % (x + 10, 12 + i % 3 * 6, 4 + 12 + i % 3 * 6), "#ffd08a", 'opacity=".55"')
    strip += P("".join("M%d -34h7v6h-7zM%d 28h7v6h-7z" % (x, x) for x in range(-294, 296, 15)), "#a5a58c", 'opacity=".75"')
    item(420, 120, 13, strip, '<rect x="-300" y="-38" width="600" height="76"/>', .92)
    # wristwatch, stopped
    lea = s.lin([(0, "#6d4325"), (1, "#2b180d")], 0, 0, 1, 0)
    watch = P("M-20 -40L-15 -150H15L20 -40zM-20 40L-15 160H15L20 40z", lea) + L("M-13 -146L-17 -44M13 -146L17 -44M-17 44L-13 156M17 44L13 156", "#c99a62", 1.6, 'stroke-dasharray="6 5" opacity=".7"')
    watch += '<circle r="48" fill="%s"/><circle r="39" fill="%s"/>' % (s.lin([(0, "#fbe3a4"), (.5, "#b98a3b"), (1, "#5c3e14")], 0, 0, 1, 1), s.rad([(0, "#fbf6e6"), (1, "#cfc4a6")])) + '<rect x="46" y="-5" width="10" height="10" rx="2" fill="#b98a3b"/>'
    watch += L("".join("M%.1f %.1fL%.1f %.1f" % (31 * math.cos(t), 31 * math.sin(t), 36 * math.cos(t), 36 * math.sin(t)) for t in [i * math.pi / 6 for i in range(12)]), "#3a2c1a", 2.4) + L("M0 0L-13 -17M0 0L23 -14", "#241a10", 3) + P("M-39 0A39 39 0 0 1 10 -37L-20 33A39 39 0 0 1 -39 0z", "#fff", 'opacity=".30"')
    item(222, 238, 34, watch, '<circle r="50"/><path d="M-20 -150h40v310h-40z"/>', .86)
    # ring and a harmonica
    item(1034, 356, -10, '<ellipse rx="24" ry="22" fill="none" stroke="%s" stroke-width="8"/><path d="M-9 -30h18l5 8l-14 12l-14 -12z" fill="#cfe6f2"/><path d="M-9 -30h18l-9 8z" fill="#fff"/>' % s.lin([(0, "#ffe9ae"), (1, "#8a6124")]), '<ellipse rx="26" ry="24"/>', .9)
    harm = '<rect x="-92" y="-24" width="184" height="48" rx="8" fill="%s"/><rect x="-84" y="-5" width="168" height="10" fill="#2b1a10"/>' % s.lin([(0, "#f2f4f2"), (.45, "#9aa3a3"), (.55, "#d5dada"), (1, "#5b6363")]) + L("".join("M%d -5v10" % x for x in range(-68, 84, 17)), "#c9cfce", 2.4) + text(0, -11, "LAKE CITY REED CO", 9, "#4a5252", "label", "middle", 1.6)
    item(520, 344, -7, harm, '<rect x="-92" y="-24" width="184" height="48" rx="8"/>', .95)
    # the camera, on its back, lens up
    met = s.lin([(0, "#f4f6f3"), (.35, "#b4bbb8"), (.75, "#6f7876"), (1, "#3d4443")])
    cam = P("M-186 -78C-260 -120 -300 -60 -330 -20C-352 10 -330 60 -296 64", "none", 'stroke="#17100c" stroke-width="17"') + P("M-186 -78C-260 -120 -300 -60 -330 -20C-352 10 -330 60 -296 64", "none", 'stroke="#6b452a" stroke-width="3"')
    cam += '<rect x="-190" y="-104" width="380" height="206" rx="22" fill="%s"/>' % met + '<rect x="-190" y="-58" width="380" height="126" fill="#15171a"/><rect x="-190" y="-58" width="380" height="126" fill="#000" %s/>' % s.noise(.5, .5, "#5a6266", 3.4, 1.7, 9)
    cam += P("M-66 -98L-46 -146Q-42 -152 -34 -152H34Q42 -152 46 -146L66 -98z", met) + P("M-30 -146H30L36 -132H-36z", "#2a2f30") + text(0, -110, "ORLAND", 19, "#23292a", "label", "middle", 2.6)
    cam += '<rect x="-168" y="-122" width="54" height="22" rx="4" fill="%s"/><rect x="92" y="-120" width="60" height="20" rx="4" fill="%s"/><rect x="160" y="-116" width="20" height="14" rx="6" fill="#d9dedb"/>' % (met, met) + L("M-162 -122v20M-154 -122v20M-146 -122v20M-138 -122v20M-130 -122v20M-122 -122v20M98 -120v18M106 -120v18M114 -120v18M122 -120v18M130 -120v18M138 -120v18M146 -120v18", "#59625f", 1.8)
    cam += '<rect x="-160" y="-92" width="42" height="24" rx="4" fill="#0e1012"/><rect x="-156" y="-88" width="34" height="16" rx="2" fill="#5b7480"/><circle cx="146" cy="-20" r="9" fill="#8a1f1b"/>'
    for r, f in ((104, s.lin([(0, "#cfd5d2"), (.5, "#7c8583"), (1, "#2f3534")], 0, 0, 1, 1)), (96, "#101214"), (86, "#24282b"), (72, "#0b0c0e"), (62, "#2f3437"), (57, "#08090b")): cam += '<circle r="%d" fill="%s"/>' % (r, f)
    cam += L("".join("M%.1f %.1fL%.1f %.1f" % (88 * math.cos(t), 88 * math.sin(t), 95 * math.cos(t), 95 * math.sin(t)) for t in [i * math.pi / 30 for i in range(60)]), "#5e6668", 2.2)
    cam += '<circle r="52" fill="%s"/>' % s.rad([(0, "#0a0d18"), (.5, "#1c2350"), (.8, "#4b2a63"), (1, "#120d1c")]) + E(-17, -20, 24, 15, "#8fc7e6", 'opacity=".75" transform="rotate(-38 -17 -20)" %s' % s.blur(3)) + E(18, 24, 14, 7, "#e39a5a", 'opacity=".6" transform="rotate(-40 18 24)" %s' % s.blur(3)) + E(-20, -24, 9, 5, "#fff", 'transform="rotate(-38 -20 -24)"')
    # the broker's tag
    cam += L("M172 -86C214 -104 236 -70 244 -34", "#d8cdb0", 2.6) + G(P("M58 -31H-38L-58 0L-38 31H58z", s.lin([(0, "#f6e5b8"), (1, "#b9985a")], 0, 0, 1, 1)) + '<circle cx="-42" r="6" fill="#4a3517"/>' + text(12, -6, "No. 318", 19, "#6a2217", "label", "middle", 1) + text(12, 21, "$ 40", 26, "#3a2412", "label", "middle"), 'transform="translate(282 -18) rotate(24)"')
    a(G(sh('<rect x="-190" y="-104" width="380" height="206" rx="22"/><path d="M-66 -98L-46 -150H46L66 -98z"/>', 24, 30, 16, .75) + cam, 'transform="translate(690 206) rotate(-9) scale(1.02)"'))
    # lamp pool, then the glass over everything: a tube light reflected across it
    a(s.rect(0, 0, W, H, s.rad([(0, "#ffe6b0", .22), (.4, "#ffe6b0", .05), (.75, "#020504", .5), (1, "#020504", .82)], 700, 170, 640, True)))
    a(P("M250 0H330L170 416H90zM352 0H372L212 416H192z", "#dff5ea", 'opacity=".07"'), P("M930 0H1060L900 416H770z", "#dff5ea", 'opacity=".05"'))
    a(label_shade(s, 220, .55), s.grain(.16))
    return s

# ------------------------------------------------------------------ PROGRESS: a parked car, a corner, and his eyes in the mirror
def progress():
    s = Scene(B_W, B_H); R = random.Random(8); W, H = s.w, s.h; a = s.add
    a(s.rect(0, 0, W, H, s.lin([(0, "#150d18"), (.5, "#2c1420"), (.72, "#47202a"), (1, "#0d0a10")])))
    # the corner across the street, out of focus
    far = s.rect(-10, -10, 420, 250, "#241320") + s.rect(410, -10, 220, 262, "#1a1220") + s.rect(630, 40, 520, 220, "#1f1524")
    far += s.rect(60, 96, 300, 118, s.lin([(0, "#ffb35e"), (1, "#a14c24")])) + "".join(s.rect(x, 96, 9, 118, "#2a1318") for x in (130, 206, 282)) + s.rect(50, 58, 320, 34, "#8e1822") + s.rect(76, 66, 268, 17, "#ff5b52")
    far += "".join(s.rect(x, y, 26, 36, c) for x, y, c in [(440, 60, "#e09a4e"), (500, 60, "#251a2a"), (560, 60, "#251a2a"), (440, 130, "#251a2a"), (560, 130, "#c67a3c"), (690, 80, "#3a2836"), (1010, 84, "#e0a050"), (1070, 84, "#3a2836")])
    far += s.rect(-10, 224, W + 20, 70, s.lin([(0, "#a45c4c"), (.4, "#5b3340"), (1, "#22151f")]))
    a(G(far, s.blur(5)), s.glow(205, 90, 330, "#ff3d3d", .55, 200))
    # three of the crew under the sign
    for x, y, k, f in ((430, 238, .92, "#0c0810"), (478, 242, 1.0, "#0a070e"), (562, 240, .96, "#0d0911")):
        a(G(P("M-15 0L-17 -52L-20 -60C-28 -66 -26 -100 -16 -112L-6 -118C-13 -128 -11 -144 0 -145C11 -144 13 -128 6 -118L16 -112C26 -100 27 -66 20 -58L17 -52L15 0H4L1 -44L-4 0z", f) + L("M-24 -98C-29 -80 -27 -68 -20 -58M-16 -112L-8 -118", "#ff6a55", 3, 'opacity=".8"'), 'transform="translate(%d %d) scale(%g)" %s' % (x, y, k * .98, s.blur(1.8))))
    # light through wet glass: bokeh discs
    for x, y, r, c, o in [(640, 120, 30, "#ff3b30", .55), (704, 150, 24, "#ff3b30", .5), (836, 214, 26, "#ffb14a", .5), (944, 206, 34, "#ff9a3a", .45), (1040, 196, 22, "#ffd9a0", .45), (1092, 236, 40, "#ff4336", .5),
                          (760, 236, 20, "#ffcf87", .55), (30, 210, 28, "#ffb14a", .4), (884, 250, 16, "#6fb4d9", .5), (990, 254, 18, "#ff5a48", .5), (610, 222, 14, "#ffd9a0", .55)]:
        a('<circle cx="%d" cy="%d" r="%d" fill="%s" opacity="%g"/><circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-width="2" opacity="%g"/>' % (x, y, r, c, o * .8, x, y, r - 1, c, o))
    # snow melting on the windscreen outside the wiper arc
    d = ""; d2 = ""
    for _ in range(420):
        x, y = R.uniform(0, W), R.uniform(0, 300); dd = math.hypot(x - 470, (y - 330) * 1.25)
        if dd < 330 and R.random() < .93: continue
        r = R.uniform(1.4, 5); d += "M%.0f %.0fa%.1f %.1f 0 1 0 %.1f 0a%.1f %.1f 0 1 0 -%.1f 0" % (x, y, r, r * 1.1, 2 * r, r, r * 1.1, 2 * r); d2 += "M%.0f %.0fh%.1f" % (x + r * .5, y - r * .5, r * .5)
    a(P(d, "#f3c9bd", 'opacity=".26"'), L(d2, "#fff", 1.6, 'opacity=".6"'))
    for i in range(9): x = R.uniform(700, 1130); a(L("M%.0f %.0fq%.0f 40 2 %.0f" % (x, R.uniform(0, 80), R.uniform(-5, 5), R.uniform(60, 130)), "#f7d3c6", 2, 'opacity=".25"'))
    a(L("M470 330L770 176", "#07060a", 9), L("M480 322L764 176", "#5a2a2c", 1.6))
    # frame, headliner, dashboard
    a(P("M0 0H1136V30C900 8 300 8 0 34z", "#08070b"), P("M1136 0V416H1080C1104 280 1110 140 1070 0z", "#08070b"), L("M1076 14C1110 150 1104 280 1084 400", "#6b2b2b", 2.6, 'opacity=".7"'))
    a(P("M0 300C240 256 760 252 1136 306V416H0z", s.lin([(0, "#2a151b"), (.25, "#120b11"), (1, "#060508")])), L("M0 300C240 256 760 252 1136 306", "#c25143", 3, 'opacity=".55" %s' % s.blur(1)))
    # vents, radio
    a('<rect x="610" y="322" width="196" height="62" rx="7" fill="#0a090d" stroke="#2b1a20" stroke-width="3"/><rect x="630" y="334" width="112" height="22" rx="2" fill="#0f2b2c"/>', text(686, 352, "2:47 AM", 19, "#7ff0dc", "label", "middle", 1.5), s.glow(686, 345, 90, "#3fd6c0", .35),
      "".join('<circle cx="%d" cy="%d" r="8" fill="#1d1a20" stroke="#4c3338" stroke-width="2"/>' % (x, 370) for x in (640, 668, 696, 724)), '<circle cx="774" cy="352" r="17" fill="#15131a" stroke="#5a3a3d" stroke-width="3"/>', L("M774 352L784 341", "#d9b7a7", 3))
    a("".join('<rect x="%d" y="%d" width="118" height="8" rx="4" fill="#1a1419"/>' % (850, 330 + i * 15) for i in range(4)))
    # instrument glow and the wheel, a gloved hand resting on top
    a(P("M170 330C200 286 420 286 452 330L470 416H150z", "#0b0a0e"), s.glow(310, 352, 170, "#35c7b2", .30, 70), "".join('<circle cx="%d" cy="362" r="34" fill="#081213" stroke="#2f8f84" stroke-width="2.4"/>' % x for x in (262, 358)),
      L("M262 362L244 384M358 362L340 386", "#ff6a4a", 3.4), L("M238 346A30 30 0 0 1 286 346M334 346A30 30 0 0 1 382 346", "#7fe9d8", 2.4, 'stroke-dasharray="2 6"'))
    a(L("M96 470C96 230 526 230 526 470", "#09080b", 30), L("M90 462C94 220 528 220 534 462", "#7d3532", 3, 'opacity=".75"'), P("M250 470L286 398H336L372 470z", "#0b0a0d"))
    gl = s.lin([(0, "#7a4a44"), (.35, "#3a272b"), (1, "#0d0b10")], 0, 0, .3, 1)
    a(P("M436 384L530 366L566 416H446z", s.lin([(0, "#3a4866"), (1, "#111725")])), L("M452 386l10 30M474 382l12 34M496 378l14 38M516 374l16 42", "#0b0f19", 3))
    a(P("M400 312C380 304 356 310 348 322C344 334 356 342 370 336C384 330 398 332 410 340z", s.lin([(0, "#6d423e"), (1, "#1c1418")])))
    a(P("M386 296C382 272 392 256 409 259C416 246 434 246 441 259C452 250 469 254 473 269C487 264 501 275 501 291C514 322 522 346 528 368L440 388C436 364 426 348 410 340C396 332 388 316 386 296z", gl))
    a(L("M410 262C408 282 412 304 422 322M441 262C440 282 445 304 454 320M473 272C473 288 478 306 486 320", "#120d11", 3, 'opacity=".9"'), L("M438 372C462 362 496 356 522 352", "#120d11", 2.6, 'opacity=".8"'))
    a(L("M389 288C387 270 396 260 408 262M414 258C420 249 432 250 438 260M446 260C454 254 466 258 470 268M478 271C488 268 497 277 498 290C506 310 514 330 520 350", "#ff8a72", 2.8, 'opacity=".9"'))
    a(_mirror(s))
    a(label_shade(s, 190, .5), s.grain(.16))
    return s

def _mirror(s):
    """rear-view mirror: only his eyes, lit by the sign"""
    s.defs.append('<clipPath id="mir"><path d="M-172 -50Q-170 -62 -156 -62H156Q170 -62 172 -50L166 48Q164 60 150 60H-150Q-164 60 -166 48z"/></clipPath>')
    o = L("M8 -60L4 -110", "#060508", 16) + P("M-184 -54Q-182 -74 -160 -74H160Q182 -74 184 -54L177 54Q175 72 154 72H-154Q-175 72 -177 54z", s.lin([(0, "#3b2226"), (.2, "#0b090d"), (1, "#050407")])) + L("M-170 -72H160", "#c9584a", 2.6, 'opacity=".6"')
    f = s.rect(-180, -70, 360, 150, s.lin([(0, "#120a0e"), (1, "#1c0f14")], 0, 0, 1, 0))
    f += P("M-128 -70C-134 -20 -126 40 -104 84H112C134 40 140 -10 132 -70z", s.lin([(0, "#e0795a"), (.18, "#b9583f"), (.42, "#7d3b2d"), (.7, "#3f201d"), (1, "#1c1013")], 0, 0, 1, 0))
    f += P("M-140 -72H146V-44C70 -30 -70 -30 -138 -42z", s.lin([(0, "#4a3034"), (.5, "#241b22"), (1, "#0f0d13")], 0, 0, 1, 0)) + L("M-138 -42C-70 -30 70 -30 146 -44", "#0a0709", 6, 'opacity=".7" %s' % s.blur(3))
    # sockets, nose bridge
    f += E(-60, 6, 54, 26, "#4a1f1a", 'opacity=".75" %s' % s.blur(8)) + E(62, 6, 54, 28, "#120a0c", 'opacity=".8" %s' % s.blur(9))
    f += P("M-14 -26C-10 10 -20 50 -30 84H20C16 50 8 10 14 -26z", s.lin([(0, "#d1694c"), (.4, "#c56247"), (.55, "#4a241f"), (1, "#2a1614")], 0, 0, 1, 0), 'opacity=".9" %s' % s.blur(4))
    for sx, lit in ((-1, True), (1, False)):
        e = P("M-40 4C-28 -14 6 -20 38 0C24 14 -14 18 -40 4z", "#e6c0ab" if lit else "#7a5550") + '<circle cx="-4" cy="-2" r="14.5" fill="%s"/><circle cx="-4" cy="-2" r="6.6" fill="#050304"/>' % s.rad([(0, "#5a2f1b"), (.7, "#2f1710"), (1, "#0d0605")])
        e += '<circle cx="%d" cy="-7" r="3.2" fill="#ffd9c6"/>' % (-10) + P("M-42 5C-30 -16 6 -24 42 0C24 -8 -16 -12 -42 5z", "#1a0b0a") + L("M-40 5C-14 18 22 15 38 1", "#5c2a22", 2.4) + L("M-40 -10C-26 -28 14 -34 44 -10", "#3a1a16", 3, 'opacity=".9"') + L("M-34 20C-12 32 16 32 34 18M-26 31C-8 39 12 38 26 30", "#4b2019", 2.6, 'opacity=".7" %s' % s.blur(1))
        f += G(e, 'transform="translate(%d 12) scale(%g 1.04)"' % (62 * sx, 1.04 * (1 if sx < 0 else -1)))
        f += P("M%d -6C%d -28 %d -34 %d -24C%d -24 %d -20 %d -6z" % ((-20, -40, -80, -112, -80, -50, -22) if sx < 0 else (20, 40, 80, 112, 80, 50, 22)), "#120807")
    f += L("M-12 -18C-10 -10 -10 -4 -12 2M10 -18C8 -10 8 -4 10 2", "#4f211a", 3, 'opacity=".8" %s' % s.blur(1.2))
    f += E(-104, 22, 16, 34, "#ff9a72", 'opacity=".45" %s' % s.blur(8)) + P("M60 -70L128 -70L20 70L-48 70z", "#ffd2bf", 'opacity=".07"')
    return G(o + G(f, 'clip-path="url(#mir)"'), 'transform="translate(866 120) rotate(-3) scale(1.06)"')

# ------------------------------------------------------------------ SETTINGS: Renata, lit by the laundry sign
def settings():
    s = Scene(C_W, C_H); R = random.Random(14); W, H = s.w, s.h; a = s.add
    a(s.rect(0, 0, W, H, s.lin([(0, "#0c0a18"), (.5, "#1a0d22"), (1, "#0a0710")])))
    a(s.glow(900, 330, 820, "#ff2f63", .62), s.glow(60, 260, 420, "#274a9a", .45))
    # window behind: frame, machines, the sign out of focus
    a(G("".join('<circle cx="%d" cy="%d" r="84" fill="none" stroke="#5d7fc0" stroke-width="16" opacity=".34"/><circle cx="%d" cy="%d" r="58" fill="#16264d" opacity=".5"/>' % (x, y, x, y) for x, y in ((66, 560), (66, 800), (262, 560))), s.blur(9)))
    a(G(s.rect(0, 0, 26, H, "#05040a") + s.rect(0, 402, 330, 16, "#05040a"), s.blur(5)))
    sign = "".join(text(912, 150 + i * 186, c, 226, "#ff2d62", "label", "middle") for i, c in enumerate("LAUNDRY"))
    a(G(sign, s.blur(26) + ' opacity=".95"'), G("".join(text(912, 150 + i * 186, c, 226, "#ff9db5", "label", "middle") for i, c in enumerate("LAUNDRY")), s.blur(5)))
    for x, y, r, c, o in [(120, 170, 34, "#ff4a78", .35), (230, 90, 22, "#6f9be8", .4), (330, 240, 16, "#ff9fb5", .4), (720, 90, 26, "#ff6f92", .45), (60, 330, 20, "#ffb2c2", .3), (700, 250, 14, "#ffc3cf", .45)]:
        a('<circle cx="%d" cy="%d" r="%d" fill="%s" opacity="%g"/>' % (x, y, r, c, o))
    a(G(_renata(s, R), 'transform="translate(478 520) rotate(-5) scale(1.28)"'))
    a(flakes(R, W, H, 40, "#ffd6e0", 2.5, 6, .5), G(flakes(R, W, H, 14, "#ffc3d2", 9, 20, .32), s.blur(4)))
    a(label_shade(s, 420, .8), s.grain(.16))
    return s

RFACE = "M0 -212C92 -212 150 -150 156 -52C160 20 152 88 130 146C112 194 70 240 34 254C14 262 -14 262 -34 254C-70 240 -112 194 -130 146C-152 88 -160 20 -156 -52C-150 -150 -92 -212 0 -212z"
def _renata(s, R):
    s.defs.append('<clipPath id="rf"><path d="%s"/></clipPath>' % RFACE)
    hair_d, hot = "#0d0710", "#ff7f9f"
    # hair behind, neck, coat
    o = P("M-10 -302C-130 -306 -206 -226 -214 -100C-222 20 -214 120 -232 230C-240 300 -220 380 -170 420H190C236 380 246 300 234 220C218 110 224 20 212 -96C200 -222 110 -300 -10 -302z", s.lin([(0, "#0a0814"), (.5, "#140911"), (.85, "#4e162a"), (1, "#8f2c4b")], 0, 0, 1, 0))
    o += P("M-86 150C-84 260 -96 330 -140 380L170 400C110 340 92 260 92 150z", s.lin([(0, "#0c060c"), (.45, "#2c0f1a"), (.75, "#a23a52"), (1, "#7a2540")], 0, 0, 1, 0)) + P("M-90 190C-30 268 50 262 96 186V250C50 320 -40 330 -92 260z", "#0b050a", 'opacity=".75" %s' % s.blur(12))
    coat = P("M-150 330C-300 380 -400 460 -420 640H440C430 470 330 392 170 336C120 400 -60 420 -150 330z", s.lin([(0, "#0b0a14"), (.5, "#1c111f"), (.8, "#5a1b34"), (1, "#8f2c4b")], 0, 0, 1, 0))
    # knit scarf
    for y, w in ((366, 60), (322, 56)):
        coat += L("M-168 %dC-90 %d 90 %d 178 %d" % (y - 10, y + 62, y + 66, y - 14), s.lin([(0, "#0e0a16"), (.5, "#43182b"), (.8, "#b23a5c"), (1, "#7d2743")], -170, 0, 180, 0, True), w)
        coat += L("".join("M%.0f %.0fl%d %d" % (-160 + k * 22, y - 28 + 56 * (1 - ((k - 7.5) / 7.5) ** 2) * .92, 9, 44) for k in range(16)), "#0c0610", 3, 'opacity=".5"')
    coat += L("M-150 338C-190 400 -210 500 -214 640M176 344C214 400 236 500 240 640", "#07050b", 7, 'opacity=".7"') + L("M184 350C236 366 330 400 384 470", hot, 5, 'opacity=".75" %s' % s.blur(3))
    # ---- face: one light from the right
    o += P(RFACE, s.lin([(0, "#0d0710"), (.26, "#1c0c16"), (.45, "#4d1a2a"), (.6, "#a04052"), (.8, "#e0707c"), (1, "#f58f98")], 0, .12, 1, 0))
    f = P("M-160 -220H-6C-14 -120 -26 -70 -20 -30L-44 86L-22 116L-30 262H-160z", "#0b0610", 'opacity=".62" %s' % s.blur(14))
    f += E(74, -132, 66, 54, "#ff9fa6", 'opacity=".55" %s' % s.blur(20)) + E(98, 62, 44, 30, "#ffa3a6", 'opacity=".75" transform="rotate(-24 98 62)" %s' % s.blur(12)) + P("M150 60C130 120 104 160 70 200L150 200z", "#7a2438", 'opacity=".55" %s' % s.blur(14)) + P("M44 78C62 96 74 126 70 160C60 140 50 122 34 112z", "#7f2a3b", 'opacity=".5" %s' % s.blur(7))
    # sockets
    f += E(68, -8, 56, 30, "#6e2236", 'opacity=".75" %s' % s.blur(10)) + E(-66, -6, 58, 34, "#07040a", 'opacity=".8" %s' % s.blur(10))
    # nose: lit ridge on the right, cast shadow on the left
    f += P("M-6 -40C-14 10 -26 56 -34 88C-24 108 -4 110 6 108L8 -40z", "#1a0a12", 'opacity=".72" %s' % s.blur(5)) + P("M4 -48C10 0 14 50 24 82C34 96 28 108 10 110C2 80 -2 10 -4 -46z", "#f38a92", 'opacity=".8" %s' % s.blur(5)) + E(9, 84, 11, 9, "#ffd0cf", 'opacity=".85" %s' % s.blur(4))
    f += P("M-34 108C-14 120 18 122 40 106C32 130 6 142 -10 146L-40 136z", "#3a1220", 'opacity=".75" %s' % s.blur(6))
    f += P("M-60 262C-20 226 40 226 74 236L60 280H-60z", "#2a0d18", 'opacity=".55" %s' % s.blur(10)) + E(26, 222, 26, 16, "#f58c92", 'opacity=".7" %s' % s.blur(8)) + E(8, 194, 36, 8, "#5a1a2a", 'opacity=".7" %s' % s.blur(5))
    f += L("M40 104C58 116 66 134 66 152", "#6b2032", 5, 'opacity=".65" %s' % s.blur(2.5)) + L("M96 -30C110 -24 118 -16 122 -6M98 6C110 8 118 8 126 6M30 -96C60 -102 90 -100 114 -90M26 -118C60 -126 92 -122 118 -112", "#8e3044", 2.6, 'opacity=".45" %s' % s.blur(1))
    o += G(f, 'clip-path="url(#rf)"')
    # nostrils, mouth
    o += P("M10 106C18 98 30 98 34 104C30 110 18 112 10 106z", "#2a0c15") + P("M-24 106C-18 100 -8 100 -4 106C-10 111 -18 111 -24 106z", "#0a0408") + L("M34 78C44 86 46 100 38 108", "#7a2638", 3.4, 'opacity=".8"')
    o += P("M-50 164C-34 154 -14 148 0 153C16 147 40 154 58 163C38 168 18 169 2 168C-16 169 -34 168 -50 164z", s.lin([(0, "#1c0911"), (.5, "#6a1f30"), (1, "#a83c4e")], 0, 0, 1, 0)) + P("M-46 165C-20 170 24 171 56 164C44 182 24 190 4 190C-18 190 -36 180 -46 165z", s.lin([(0, "#270c16"), (.5, "#9a3346"), (.8, "#e06a78"), (1, "#9a3346")], 0, 0, 1, 0))
    o += L("M-52 164C-24 170 0 166 6 168C24 170 44 167 60 162", "#19060d", 3.4) + E(26, 178, 15, 4.5, "#ffb9bd", 'opacity=".75" %s' % s.blur(2))
    # eyes: heavy lids, looking at whoever just walked in
    for sx, lit in ((1, True), (-1, False)):
        e = P("M-38 4C-24 -14 10 -20 40 -2C26 14 -14 18 -38 4z", "#f0b9b8" if lit else "#2a1c28") + '<circle cx="2" cy="-2" r="15" fill="%s"/><circle cx="2" cy="-2" r="7" fill="#050205"/>' % (s.rad([(0, "#7a3b34"), (.65, "#4a1f22"), (1, "#14070b")]) if lit else "#160a10")
        e += ('<circle cx="8" cy="-8" r="4" fill="#fff"/>' if lit else '<circle cx="-4" cy="-8" r="2.6" fill="#ff9db0"/>') + P("M-42 6C-28 -18 10 -26 46 -4C28 -12 -14 -14 -42 6z", "#100509") + P("M-40 -4C-26 -26 12 -34 46 -8C30 -16 -14 -20 -40 -4z", "#8a2f42" if lit else "#160a12") + L("M-38 -8C-24 -30 12 -38 48 -12", "#3a0f1c" if lit else "#050308", 3)
        e += L("M-38 5C-12 18 24 15 40 -1", "#6b2032" if lit else "#0a050a", 2.6) + L("M-30 24C-8 34 20 32 36 20", "#7a2a3c", 3, 'opacity="%g" %s' % (.7 if lit else 0, s.blur(1.6)))
        o += G(e, 'transform="translate(%d 0) scale(%g 1.05)"' % (68 * sx, 1.06 * sx))
    o += P("M22 -44C44 -62 90 -68 122 -40C96 -50 56 -50 26 -34z", "#1a0a10") + P("M-22 -44C-44 -62 -90 -68 -122 -40C-96 -50 -56 -50 -26 -34z", "#050307")
    # front hair: parted left of centre, falling past the jaw into the scarf; strands carry two bands of shine
    left = "M-36 -234C-104 -216 -146 -146 -155 -46C-162 30 -150 90 -158 170C-166 250 -170 330 -150 392H-250C-246 300 -226 200 -224 90C-222 -20 -230 -130 -180 -220C-140 -286 -70 -312 -12 -306z"
    right = "M-36 -234C70 -214 138 -150 153 -46C164 30 146 96 156 170C166 250 168 330 150 392H246C250 300 236 210 230 100C224 -10 236 -140 180 -226C136 -290 60 -314 -14 -306z"
    o += P(left, s.lin([(0, "#0b0a18"), (1, "#07060d")], 0, 0, 1, 0)) + P(right, s.lin([(0, "#1a0912"), (.6, "#3a1021"), (1, "#6d1f3a")], 0, 0, 1, 0))
    hotg = s.lin([(0, "#7a2440"), (.12, "#ffc0d0"), (.24, "#c23a60"), (.42, "#5a1830"), (.6, "#e0698a"), (.74, "#7a2440"), (1, "#2a0c18")], 0, -300, 0, 390, True)
    midg = s.lin([(0, "#3f1224"), (.14, "#d25577"), (.3, "#6a1c36"), (.62, "#8f2c4b"), (1, "#1c0810")], 0, -300, 0, 390, True)
    blueg = s.lin([(0, "#10162f"), (.16, "#3d5796"), (.32, "#141c38"), (.6, "#22315f"), (1, "#080a14")], 0, -300, 0, 390, True)
    st = {}
    for i in range(210):
        t = R.random(); r = R.random() < .66; k = 1 if r else -1; wob = R.uniform(-5, 5)
        x0 = -24 + 10 * R.random(); y0 = -304 + 66 * t; e = 72 * (1 - t) + R.uniform(-3, 3)        # t: outer strands start higher
        d = "M%.0f %.0fC%.0f %.0f %.0f %.0f %.0f %.0fS%.0f %.0f %.0f %.0f" % (x0, y0, k * (92 + e * .7), y0 + 6 + 30 * t, k * (152 + e), -140 - 8 * t, k * (158 + e + wob * .4), -20, k * (150 + e + wob), 190, k * (166 + e * .9 + wob * 2), R.uniform(330, 392))
        st.setdefault((hotg if R.random() < .4 else midg, R.choice([1.4, 2.2, 3])) if r else (blueg, R.choice([1.2, 1.8])), []).append(d)
    o += "".join(L("".join(v), c, w, 'opacity=".62"') for (c, w), v in st.items())
    o += L("M-16 -300C96 -286 178 -196 190 -60C196 40 178 110 190 200C196 260 200 320 192 372M-18 -290C84 -272 164 -186 174 -56C180 40 164 110 172 196", "#ffe1e8", 3, 'opacity=".6"')      # the grey streak
    ring_ = '<circle cx="160" cy="118" r="15" fill="none" stroke="#ffc2cb" stroke-width="4"/>'
    # ear ring, edge light
    o += ring_ + L("M186 -218C232 -140 222 -10 230 100C234 210 250 300 246 380", "#ff5f8a", 7, 'opacity=".9" %s' % s.blur(4)) + L("M-186 -210C-230 -130 -222 -20 -224 90C-226 200 -246 300 -250 380", "#4b78d8", 6, 'opacity=".55" %s' % s.blur(5)) + L("M-150 40C-146 100 -122 170 -70 226", "#3b62b8", 4, 'opacity=".45" %s' % s.blur(3))
    return o + coat

# ------------------------------------------------------------------ moving light: a soft overlay per picture whose strength the menu varies
def _lite(w, h, *spots):
    def mk():
        s = Scene(w, h)
        for x, y, r, c, a, ry in spots: s.add(s.glow(x, y, r, c, a, ry))
        return s
    return mk
LIGHTS = [_lite(A_W, A_H, (985, 40, 420, "#ff8a3a", .8, 340), (690, 78, 170, "#ff8a3a", .7, 150), (270, 406, 210, "#fff0c8", .8, 150)),
          _lite(A_W, A_H, (246, 240, 210, "#ffdca0", .5, 200), (866, 60, 120, "#ffa04a", .5, 90)),
          _lite(B_W, B_H, (690, 190, 460, "#ffe6b0", .5, 300), (668, 184, 70, "#bfe2ff", .5, 60)),
          _lite(B_W, B_H, (205, 90, 330, "#ff3d3d", .7, 210), (800, 130, 190, "#ff7a55", .6, 120)),
          _lite(C_W, C_H, (930, 420, 560, "#ff3f70", .75, 760), (640, 560, 330, "#ff6f8f", .45, 420))]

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
