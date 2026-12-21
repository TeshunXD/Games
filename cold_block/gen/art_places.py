"""Small pictures for the ten place cards on The City page (502 x 246 art units, 2x)."""
import random
from kit import *
SW, SH = 502, 246
def _sky(s, top, mid, low, y=.8): return s.rect(0, 0, SW, SH, s.lin([(0, top), (y * .6, mid), (y, low), (1, low)]))
def scene(i):
    s = Scene(SW, SH); R = random.Random(40 + i); a = s.add; g = 206
    SKIES = [("#141b2e", "#2b3350", "#8a5f52"), ("#2a2a33", "#5b4b4c", "#c08a5e"), ("#1a2338", "#4a5570", "#c79a8a"), ("#0c1220", "#1c2a3c", "#3f5b62"), ("#0e1630", "#25365e", "#6f6f92"), ("#5d6f82", "#93a3b0", "#d5cfc8"),
             ("#1a1216", "#4a2420", "#c25a2a"), ("#33405a", "#8a7f86", "#e8b27c"), ("#0f1a30", "#234063", "#6d90a8"), ("#3a424c", "#69717a", "#a9a59c")]
    a(_sky(s, *SKIES[i])); [f for f in (_tamarack, _foundry, _odile, _gant, _meridian, _beach, _dunmore, _holloway, _kestrel, _stannard)][i](s, R, a, g)
    a(s.grain(.14)); return s
def _snow(s, a, g, c="#c3cede", lo="#55617a"): a(P("M0 %d Q120 %d 250 %d T502 %dV246H0z" % (g, g - 7, g + 1, g - 3), s.lin([(0, c), (1, lo)])))
def _flat(s, R, x, g, w, h, wall, lit, trim="#b9c4d4"):
    """a brick three-flat seen from the front"""
    o = s.rect(x, g - h, w, h, wall) + s.rect(x - 3, g - h - 7, w + 6, 9, trim) + L("".join("M%g %gh%g" % (x, g - h + k, w) for k in range(8, int(h), 9)), "#000", .7, 'opacity=".22"')
    for r in range(3):
        for c in range(3):
            on = R.random() < lit; o += s.rect(x + w * (.1 + .3 * c), g - h + 14 + r * h / 3.1, w * .2, h * .19, "#ffc873" if on else "#141927") + s.rect(x + w * (.08 + .3 * c), g - h + 14 + r * h / 3.1 + h * .19, w * .24, 3, trim)
    return o + s.rect(x + w * .4, g - 24, w * .2, 24, "#20151a")
def _tamarack(s, R, a, g):
    a(skyline(R, 0, 502, 180, 20, 70, "#2a3048", 24, 50, ["#ffc873"], .12, (4, 5, 10, 12)), _flat(s, R, 14, g, 104, 142, "#4a2c2a", .4), _flat(s, R, 128, g, 96, 128, "#3d2a30", .3), _flat(s, R, 398, g, 110, 146, "#47302c", .4))
    a(s.rect(0, 92, 502, 13, "#0f131d"), s.rect(0, 90, 502, 3, "#8390a8"))
    for x in (238, 372): a(s.rect(x, 104, 9, g - 100, "#141926"), L("M%d 128l-26 -24M%d 128l26 -24" % (x + 4, x + 4), "#141926", 5))
    a(s.rect(150, 44, 262, 46, s.lin([(0, "#98a2b2"), (1, "#4d5668")])), s.rect(150, 78, 262, 4, "#c2412f")); [a(s.rect(160 + k * 25, 53, 19, 18, "#ffe3a4")) for k in range(10)]
    a(s.glow(290, 62, 190, "#ffd38a", .4, 80)); _snow(s, a, g); a(flakes(R, 502, 246, 70, op=.8))
def _foundry(s, R, a, g):
    a(E(330, 40, 160, 22, "#8a7470", 'opacity=".5" %s' % s.blur(12)), P("M300 %dV96l34 -22v22l34 -22v22l34 -22v22l34 -22V%dz" % (g, g), "#241f27"), s.rect(452, 40, 15, g - 40, "#2a232a"), s.rect(478, 60, 12, g - 60, "#2a232a"), E(446, 30, 40, 12, "#b89c90", 'opacity=".5" %s' % s.blur(8)))
    for k in range(4): a(s.rect(312 + k * 34, 128, 20, 26, "#3e3339"))
    a(_flat(s, R, 40, g, 88, 126, "#4d2f2a", .15)); _snow(s, a, g, "#c9b9ae", "#6d6068")
    a(L("".join("M%d %dv-44" % (x, g + 8) for x in range(146, 300, 30)) + "M146 %dH296M146 %dH296" % (g - 34, g - 4), "#17151c", 2.4), L("".join("M%d %dl16 -40M%d %dl-16 -40" % (x, g + 4, x + 16, g + 4) for x in range(146, 290, 16)), "#17151c", .7, 'opacity=".8"'), L("M180 %dq4 -16 12 -22M196 %dq-2 -12 6 -20M330 %dq2 -14 10 -18" % (g + 14, g + 16, g + 20), "#3b2f2c", 2))
def _odile(s, R, a, g):
    a(skyline(R, 0, 502, g, 30, 78, "#3a3f56", 34, 70, ["#ffc873"], .14, (5, 7, 13, 16)))
    a(P("M196 %dV96L214 20L232 96V%dz" % (g, g), "#262a3c"), P("M288 %dV96L306 20L324 96V%dz" % (g, g), "#262a3c"), P("M224 %dV110L260 74L296 110V%dz" % (g, g), "#2f344a"), L("M214 20V6M209 11h10M306 20V6M301 11h10", "#c9b48a", 2.4))
    a('<circle cx="260" cy="122" r="17" fill="#ffc873"/>', L("M260 105v34M243 122h34M248 110l24 24M272 110l-24 24", "#2a2f44", 2.2), P("M246 %dv-34q14 -16 28 0v34z" % g, "#160f16"), P("M207 128v-14q7 -9 14 0v14zM299 128v-14q7 -9 14 0v14z", "#ffb65c"), s.glow(260, 130, 120, "#ffb65c", .45))
    a(_flat(s, R, 20, g, 92, 100, "#4b2f30", .5), _flat(s, R, 402, g, 96, 92, "#40303a", .5)); _snow(s, a, g); a(flakes(R, 502, 246, 40, op=.6))
def _gant(s, R, a, g):
    a(skyline(R, 0, 502, 150, 16, 50, "#1a2634", 30, 60, roof=False), P("M0 %dV88Q60 60 130 88V%dzM130 %dV88Q190 60 260 88V%dz" % (g, g, g, g), "#111a26"))
    for x in (22, 152): a(s.rect(x, 116, 86, g - 116, s.lin([(0, "#ffe9b0"), (1, "#c98f45")])), s.rect(x + 12, 132, 62, g - 132, "#2d3644"), s.rect(x + 20, 142, 18, 20, "#ffdf98"), s.rect(x + 48, 142, 18, 20, "#ffdf98"), '<circle cx="%d" cy="184" r="4" fill="#fff"/><circle cx="%d" cy="184" r="4" fill="#fff"/>' % (x + 22, x + 64), s.glow(x + 43, 170, 110, "#ffd38a", .5))
    a(P("M0 %dH502V246H0z" % g, s.lin([(0, "#4a5a68"), (1, "#1a222d")])), L("".join("M%d %dL%d 246" % (300 + (x - 300) * .35, g, x) for x in range(-300, 1000, 62)), "#8c9aa6", 1.8, 'opacity=".8"'))
    for x in (330, 446): a(L("M%d %dV62" % (x, g), "#0d141d", 5), P("M%d 62h40v8h-40z" % (x - 20), "#0d141d"), P("M%d 70h32L%d %dh-90z" % (x - 16, x + 45, g), s.lin([(0, "#cfe9e6", .4), (1, "#cfe9e6", 0)])), s.glow(x, 72, 60, "#dff6f0", .9))
def _meridian(s, R, a, g):
    a(skyline(R, 0, 502, g, 50, 100, "#2c3a60", 28, 50, ["#cfe0ff", "#ffe0a0"], .3, (4, 6, 9, 11), False))
    for x, w, h in ((60, 48, 150), (120, 38, 186), (172, 58, 128), (244, 40, 200), (298, 62, 160), (372, 44, 178), (430, 54, 120)):
        a(s.rect(x, g - h, w, h, s.lin([(0, "#18234a"), (1, "#2e3c68")], 0, 0, 1, 0)))
        for yy in range(int(g - h + 8), g - 6, 9): a("".join(s.rect(xx, yy, 4.4, 5, R.choice(["#ffe3a8", "#ffe3a8", "#bcd3ff", "#ffc873"])) for xx in range(x + 5, x + w - 6, 8) if R.random() < .46))
        if h > 170: a(L("M%d %dv-22" % (x + w / 2, g - h), "#8fa2d0", 2), '<circle cx="%d" cy="%d" r="2.4" fill="#ff5a4a"/>' % (x + w / 2, g - h - 22))
    a(s.rect(0, g, 502, 40, s.lin([(0, "#4a5a86"), (1, "#141c34")])), G("".join(s.rect(R.uniform(40, 480), g + 2, R.uniform(3, 9), R.uniform(12, 36), R.choice(["#ffd890", "#b9d0ff"]), 'opacity=".4"') for _ in range(34)), s.blur(1.2, 3)))
def _beach(s, R, a, g):
    a(s.rect(0, 140, 502, 106, s.lin([(0, "#b3c0c9"), (1, "#8797a4")])), L("M0 140H502", "#e6ebee", 2), L("M40 158l60 -5l30 8l70 -6M260 150l50 5l80 -7l60 6M120 176l80 -6l60 9", "#eef3f5", 2, 'opacity=".8"'))
    a(P("M0 188Q140 172 280 190T502 184V246H0z", s.lin([(0, "#eef1f3"), (1, "#a9b1ba")])), P("M284 186V108h148v78z", "#8a7f78"), P("M274 108h168l-20 -22h-128z", "#5d5651"), P("M274 108q84 -9 168 0v-5l-20 -17h-128l-20 17z", "#eef2f5"), P("M336 186v-46q22 -22 44 0v46z", "#3c3a3d"), P("M296 124h24v30h-24zM396 124h24v30h-24z", "#6b625d"), L("M296 124l24 30M320 124l-24 30M396 124l24 30M420 124l-24 30", "#a1968d", 3))
    a(P("M96 206c-2 -20 0 -30 4 -36h-3c-2 -8 0 -13 5 -13s7 5 5 13h-3c8 4 9 16 8 36z", "#23252d"), P("M124 207c-2 -18 0 -28 4 -34h-3c-2 -8 0 -13 5 -13s7 5 5 13h-3c8 4 9 16 7 34z", "#2c2a30"), E(114, 208, 36, 4, "#5d6a78", 'opacity=".5"'), P("M176 208l6 -18h44l8 18z", "#2c3240"), P("M182 190q4 -10 12 -10h20q8 0 12 10z", "#eef2f5"))
def _dunmore(s, R, a, g):
    a(E(150, 60, 170, 26, "#7a3a28", 'opacity=".7" %s' % s.blur(16)), skyline(R, 0, 502, g, 20, 46, "#22161a", 40, 90, ["#ffb050"], .16, (5, 5, 12, 14)))
    a(P("M150 %dL164 78h44L222 %dz" % (g, g), "#120d11"), P("M164 78l8 -30h28l8 30z", "#1b1216"), s.rect(236, 96, 120, g - 96, "#160f13"), L("M222 180L300 74M236 184L306 84", "#120d11", 6))
    for x, h in ((262, 170), (300, 186), (338, 160), (400, 140)): a(s.rect(x, g - h, 13, h, "#120d11"))
    a(P("M174 48q-10 -26 8 -44q0 16 10 20q12 8 4 24z", "#ffb14a"), s.glow(188, 40, 170, "#ff7a2a", .85), s.glow(290, 190, 160, "#ff6a22", .5, 60), E(306, 14, 50, 14, "#b06a4c", 'opacity=".5" %s' % s.blur(9)))
    a(s.rect(0, g, 502, 40, s.lin([(0, "#6d3a28"), (1, "#1a0f12")])), s.rect(150, g + 2, 80, 30, "#ff9a4a", 'opacity=".45" %s' % s.blur(8)))
def _holloway(s, R, a, g):
    a(E(360, 158, 190, 20, "#ffd9a0", 'opacity=".7" %s' % s.blur(14)), P("M0 176H502V246H0z", s.lin([(0, "#cfc3bb"), (1, "#6f6a78")])), L("".join("M%d 176L%d 246" % (250 + (x - 250) * .2, x) for x in range(-500, 1100, 44)), "#8b7a6a", 1.6, 'opacity=".6"'))
    for x, h in ((60, 88), (88, 96), (116, 88)): a(s.rect(x, 180 - h, 25, h, s.lin([(0, "#6f6c78"), (.4, "#b3aeb2"), (1, "#494754")], 0, 0, 1, 0)), P("M%d %dq12.5 -20 25 0z" % (x, 181 - h), "#5a5865"))
    a(P("M154 180V136l24 -20l24 20v44z", "#5a2c28"), P("M154 136l24 -20l24 20l-2 -8l-22 -18l-22 18z", "#e8e2e0"), P("M150 246L244 176h8L330 246z", "#2c2c38"), L("M240 246L248 178", "#d9b45a", 2, 'stroke-dasharray="10 7"'), L("M380 176V96M430 176V112M470 176V122M360 104H400M416 118h28M460 127h20", "#33303c", 3), L("M380 104Q406 122 430 118T470 127T502 128", "#33303c", 1.2), '<circle cx="272" cy="182" r="2.6" fill="#fff7da"/><circle cx="279" cy="182" r="2.6" fill="#fff7da"/>', s.glow(276, 182, 34, "#ffedb4", .8))
def _kestrel(s, R, a, g):
    a(P("M0 150L70 118L150 146L240 104L330 142L410 112L502 146V170H0z", "#2c4a66"), P("M0 168H502V246H0z", s.lin([(0, "#8fb0c4"), (1, "#30506e")])), L("M30 200l90 -10l60 14M300 190l80 10l90 -12M200 226l70 -8", "#cfe3ee", 1.6, 'opacity=".7"'))
    def pine(x, y, h, c): return "".join(P("M%g %gl%g %gh%gz" % (x, y - h * t, -h * w, h * .34, 2 * h * w), c) for t, w in ((1, .13), (.8, .18), (.6, .23), (.42, .27)))
    a("".join(pine(x, 172 + R.uniform(-3, 5), R.uniform(46, 86), R.choice(["#0e1c2c", "#132538", "#0b1724"])) for x in [4, 30, 52, 82, 318, 350, 372, 400, 432, 462, 490]))
    a(P("M170 178V138h112v40z", "#2a1d1c"), P("M158 140L226 102L294 140z", "#1b1416"), P("M158 140L226 102L294 140l4 -4L226 92l-72 44z", "#dfeaf2"), s.rect(186, 146, 24, 20, "#ffc873"), s.rect(242, 146, 24, 20, "#ffc873"), s.rect(218, 144, 15, 34, "#4d3024"), s.glow(226, 158, 120, "#ffb65c", .5, 70), s.rect(262, 92, 12, 24, "#2a1d1c"), E(270, 74, 14, 20, "#b8cad8", 'opacity=".5" %s' % s.blur(6)), s.rect(184, 184, 88, 24, "#ffc873", 'opacity=".35" %s' % s.blur(6)))
    a("".join('<circle cx="%.0f" cy="%.0f" r="%.1f" fill="#fff" opacity=".8"/>' % (R.uniform(0, 502), R.uniform(0, 80), R.uniform(.6, 1.5)) for _ in range(40)))
def _stannard(s, R, a, g):
    a(E(250, 60, 260, 24, "#8a9096", 'opacity=".5" %s' % s.blur(14)), s.rect(70, 96, 300, g - 96, s.lin([(0, "#6d6a66"), (1, "#4c4a4a")])), s.rect(70, 92, 300, 6, "#d9dcde"))
    for r in range(3):
        for c in range(17): a(s.rect(82 + c * 17, 110 + r * 30, 7, 16, "#d8c58a" if R.random() < .12 else "#23252b"))
    for x in (40, 420): a(P("M%d %dL%d 84h28L%d %dz" % (x, g, x + 6, x + 40, g), "#3b3b40"), P("M%d 84h44v-26h-44z" % (x - 2), "#2a2b31"), s.rect(x + 2, 62, 36, 14, "#ffe9b0"), P("M%d 58l25 -14l25 14z" % (x - 5), "#dfe3e6"), s.glow(x + 20, 69, 60, "#ffedbe", .7))
    a(P("M62 71L-40 200H40z", "#ffedbe", 'opacity=".16" %s' % s.blur(4))); _snow(s, a, g, "#d9dadb", "#7c7f86")
    a(L("".join("M%d %dV150" % (x, g + 10) for x in range(6, 502, 44)), "#24262c", 3), L("".join("M%d %dl52 -52M%d 162l52 52" % (x, 214, x) for x in range(-30, 502, 13)), "#24262c", .6, 'opacity=".6"'), "".join('<circle cx="%g" cy="150" r="7" fill="none" stroke="#1d1f25" stroke-width="1.4"/>' % x for x in range(0, 510, 9)))
