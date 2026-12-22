# Menu logic. Exec'd by build.py after lib is loaded.
#
# Pages (one letter each): s Story, c The City, o Collectibles, p Progress, e Settings, h the intro (game_intro.py);
# while the intro is paused (game_hud.py): u the pause list, k Controls, and e again.
# One sprite, Menu, draws every page with clones; each clone has a kind K and the list Shown says on which pages it is visible.
import os
import art_hud as Hu, art_tiles as T, art_ui as U, art_pages as Pg, controls as Ct
from kit import ART
sx = lambda x: x - SCR_HW                       # screen px -> stage coordinates
sy = lambda y: SCR_HH - y
def cost(t, name, c): t.costume(name, c.data, c.cx, c.cy)
def itemnum(l, v): return B("data_itemnumoflist", {"ITEM": v}, {"LIST": LF(l)})
def sin(x): return mathop("sin", x)
def sound(n): return B("sound_play", {"SOUND_MENU": Menu("sound_sounds_menu", "SOUND_MENU", n)} if isinstance(n, str) else {"SOUND_MENU": Dyn(n, Menu("sound_sounds_menu", "SOUND_MENU", ""))})
def sound_wait(n): return B("sound_playuntildone", {"SOUND_MENU": Menu("sound_sounds_menu", "SOUND_MENU", n)})
def volume(v): return B("sound_setvolumeto", {"VOLUME": v})
def sfx(n): return [setv("SfxName", n), bcast("Sfx")]
def chain(cases, var):
    """[(value, blocks)] -> nested if/else on var"""
    v, bl = cases[0]
    return [ifelse(eq(V(var), v), bl, chain(cases[1:], var))] if len(cases) > 1 else [if_(eq(V(var), v), bl)]

# ================ state ================
# Lists the game will read and write later (see NOTES.md)
st.lst("Settings", list(Wd.SETTINGS_DEFAULT))
st.lst("Progress", [0, 0, 0, 0])                # chapters finished, jobs closed, money, minutes played
st.lst("Places", [0] * len(Wd.PLACES))          # 1 = reached
st.lst("Frames", [0] * len(Wd.FRAMES))          # 1 = found
st.var("HasSave", 0)
st.var("HasTab", 0)                             # 1 in the packaged page, which hands Tab to the game (see controls.py)
SET_MAX = [10 if o is None else len(o) for _, _, o in Wd.SETTINGS]; SET_MIN = [0 if o is None else 1 for _, _, o in Wd.SETTINGS]
NSET = len(Wd.SETTINGS)
st.lst("SetMin", SET_MIN); st.lst("SetMax", SET_MAX); st.lst("SetDefault", list(Wd.SETTINGS_DEFAULT))
MUSIC, CITYSND, SFXVOL, BRIGHT, MOTION, HILITE = range(1, 7)
full_motion = lambda: eq(item("Settings", MOTION), 1)

for n, v in (("Page", ""), ("NextPage", "s"), ("Busy", 1), ("Sel", 1), ("SelD", 1), ("Row", 1), ("BackTo", 2), ("HovTab", 0), ("HovHint", ""),
             ("Dir", 0), ("Act", 0), ("KeyT", 0), ("MX", 0), ("MY", 0), ("WasDown", 0), ("Hit", ""), ("N", 0), ("I", 0), ("Txt", ""),
             ("GW", 0), ("GX", 0), ("SfxName", ""), ("IS", "")): st.var(n, v)          # IS: the intro's scene, "" while it is not running

# ================ tables ================
KINDS = [("tile1", "s"), ("tile2", "s"), ("tile3", "s"), ("tile4", "s"), ("tile5", "se"), ("lite1", "s"), ("lite2", "s"), ("lite3", "s"), ("lite4", "s"), ("lite5", "se"),
         ("labels", "s"), ("ring", "s"), ("tabs", "sc"), ("logo", "scope"), ("head", "ope*"), ("body", "cope*"), ("spot", "c"), ("card", "c"), ("rowbar", "e")] + [("val%d" % i, "e") for i in range(1, NSET + 1)] + [("ctx", "scope*"), ("hints", "scope*")]
K = {n: i + 1 for i, (n, _) in enumerate(KINDS)}; SLOT = 99
st.lst("Shown", [p for _, p in KINDS]); st.lst("Held", [0] * len(Ct.KEYS))
st.lst("TileX", [sx(x + w / 2) for x, y, w, h in U.RECTS]); st.lst("TileY", [sy(y + h / 2) for x, y, w, h in U.RECTS]); RSHAPE = [1, 1, 2, 2, 3]
# up right down left for each tile; -1 = back to the tile we came from
st.lst("Nav", [0, 2, 3, 0,  0, 5, 4, 1,  1, 4, 0, 0,  2, 5, 0, 3,  0, 0, 0, -1])
st.lst("NavCity", Pg.city_nav())
# hot areas: page, box, action (t tile, b tab, d district, r settings row, v value control, k back, o select)
HITS = [("s", x, y, x + w, y + h, "t%d" % (i + 1)) for i, (x, y, w, h) in enumerate(U.RECTS)]
HITS += [(p, x0, 60, x1, 100, "b%d" % i) for p in "sc" for i, x0, x1 in U.tab_rects()]
HITS += [(p, *r) for p, its in {**U.HINTS, **Ct.PAUSE_PROMPTS[1]}.items() for r in U.hint_rects(its)] + [("u", *Hu.pause_rect(i), "m%d" % (i + 1)) for i in range(len(Wd.PAUSE_ROWS))]
HITS += [("c", *r, "d%d" % (i + 1)) for i, r in enumerate(Pg.city_rects())]
HITS += [("e", *Pg.row_rect(i), "r%d" % i) for i in range(1, NSET + 2)] + [("e", *Pg.control_rect(i), "v%d" % i) for i in range(1, NSET + 1)]
for n, f in (("HitP", lambda h: h[0]), ("HitX0", lambda h: sx(h[1])), ("HitY0", lambda h: sy(h[4])), ("HitX1", lambda h: sx(h[3])), ("HitY1", lambda h: sy(h[2])), ("HitA", lambda h: h[5])): st.lst(n, [f(h) for h in HITS])
# number glyphs: costumes g1_i (small, badge) and g2_i (large, Progress and Collectibles)
GLYPHS = "0123456789/$hm "
st.lst("Glyph", list(GLYPHS)); st.lst("Adv1", [round(U.glyph_adv(c, 1), 3) for c in GLYPHS]); st.lst("Adv2", [round(U.glyph_adv(c, 2), 3) for c in GLYPHS])
for n in ("SlotC", "SlotX", "SlotY"): st.lst(n, [])

# ================ stage: layout of everything that depends on numbers ================
cost(st, "night", U.backdrop())
define(st, "slot", ["name", "x", "y"], [addl("SlotC", Arg("name")), addl("SlotX", Arg("x")), addl("SlotY", Arg("y"))])
# write a number string: size 1 or 2, align 0 left / 1 centre / 2 right
adv = lambda: item(join("Adv", Arg("size")), 1)
define(st, "write", ["text", "x", "y", "size", "align"], [
    setv("GW", 0), setv("I", 1),
    repeat(lenstr(Arg("text")), [setv("N", itemnum("Glyph", letter(V("I"), Arg("text")))), ifelse(eq(Arg("size"), 1), [chv("GW", item("Adv1", V("N")))], [chv("GW", item("Adv2", V("N")))]), chv("I", 1)]),
    setv("GX", sub(Arg("x"), mul(V("GW"), div(Arg("align"), 2)))), setv("I", 1),
    repeat(lenstr(Arg("text")), [setv("N", itemnum("Glyph", letter(V("I"), Arg("text")))),
        call("slot", join(join("g", Arg("size")), join("_", V("N"))), V("GX"), Arg("y")),
        ifelse(eq(Arg("size"), 1), [chv("GX", item("Adv1", V("N")))], [chv("GX", item("Adv2", V("N")))]), chv("I", 1)])])
def total(lst, n):                              # sum of a list into Txt
    return [setv("Txt", 0), setv("I", 1), repeat(n, [chv("Txt", item(lst, V("I"))), chv("I", 1)])]
def clock_text():                               # minutes -> "2h 05m"
    m = lambda: item("Progress", 4)
    return [setv("Txt", mod(m(), 60)), if_(lt(V("Txt"), 10), [setv("Txt", join("0", V("Txt")))]), setv("Txt", join(join(mathop("floor", div(m(), 60)), "h "), join(V("Txt"), "m")))]
BADGE = (sx(54.5 + U.NUM_BADGE / 2), sy(504.6))
SX, SY = Pg.STAT_X, Pg.STAT_Y
define(st, "layout", [], [
    clearl("SlotC"), clearl("SlotX"), clearl("SlotY"),
    if_(eq(V("Page"), "s"), [
        if_(eq(V("Sel"), 3), total("Frames", len(Wd.FRAMES)) + [call("write", join(V("Txt"), " / %d" % len(Wd.FRAMES)), *BADGE, 1, 1)]),
        if_(eq(V("Sel"), 4), clock_text() + [call("write", V("Txt"), *BADGE, 1, 1)])]),
    if_(eq(V("Page"), "c"), [call("slot", join("seen", item("Places", V("SelD"))), 0, 0)]),
    if_(eq(V("Page"), "o"), total("Frames", len(Wd.FRAMES)) + [call("write", join(V("Txt"), " / %d" % len(Wd.FRAMES)), sx(Pg.COUNT_X), sy(Pg.COUNT_Y), 2, 0), setv("GX", 1),
        repeat(len(Wd.FRAMES), [if_(eq(item("Frames", V("GX")), 1), [call("slot", join("frame", V("GX")), 0, 0)]), chv("GX", 1)])]),
    if_(eq(V("Page"), "p"), [call("write", item("Progress", 1), sx(SX), sy(SY(0)), 2, 2), call("write", item("Progress", 2), sx(SX), sy(SY(1)), 2, 2)]
        + total("Frames", len(Wd.FRAMES)) + [call("write", join(V("Txt"), " / %d" % len(Wd.FRAMES)), sx(SX), sy(SY(2)), 2, 2)]
        + total("Places", len(Wd.PLACES)) + [call("write", join(V("Txt"), " / %d" % len(Wd.PLACES)), sx(SX), sy(SY(3)), 2, 2), call("write", join("$", item("Progress", 3)), sx(SX), sy(SY(4)), 2, 2)]
        + clock_text() + [call("write", V("Txt"), sx(SX), sy(SY(5)), 2, 2), setv("GX", 1),
        repeat(len(Wd.PLACES), [if_(eq(item("Places", V("GX")), 1), [call("slot", "tick", sx(Pg.TICK_X), sub(sy(Pg.TICK_Y), mul(Pg.TICK_DY, sub(V("GX"), 1))))]), chv("GX", 1)])]),
    bcast("Slots")])

# ================ stage: moving around ================
define(st, "refresh menu", [], [if_(eq(V("IS"), ""), [call("layout"), bcast("Refresh")])])               # the pause screen redraws itself
refresh = lambda: [call("refresh menu")]
def go(p): return [setv("NextPage", p), setv("Busy", 1), bcast("Go")]
st.script([recv("Go"), setv("HovTab", 0), setv("HovHint", ""),
    if_(and_(eq(V("NextPage"), "h"), full_motion()), [bcast("Train"), repeat(12, [wait(0)])]),
    bwait("Page Out"), setv("Page", V("NextPage")), call("layout"), bcast("Page In"),
    if_(eq(V("Page"), "h"), [bcast("Start Intro")]), wait(0.2), setv("Busy", 0)])

define(st, "select tile", ["n"], [if_(not_(eq(V("Sel"), Arg("n"))), [
    if_(eq(Arg("n"), 5), [if_(or_(eq(V("Sel"), 2), eq(V("Sel"), 4)), [setv("BackTo", V("Sel"))])]), setv("Sel", Arg("n")), *sfx("move"), *refresh()])])
define(st, "select place", ["n"], [if_(not_(eq(V("SelD"), Arg("n"))), [setv("SelD", Arg("n")), *sfx("move"), *refresh()])])
define(st, "select row", ["n"], [if_(not_(eq(V("Row"), Arg("n"))), [setv("Row", Arg("n")), *sfx("move"), *refresh()])])
define(st, "set value", ["row", "value"], [
    setv("N", Arg("value")), if_(lt(V("N"), item("SetMin", Arg("row"))), [setv("N", item("SetMin", Arg("row")))]), if_(gt(V("N"), item("SetMax", Arg("row"))), [setv("N", item("SetMax", Arg("row")))]),
    if_(not_(eq(V("N"), item("Settings", Arg("row")))), [replace("Settings", Arg("row"), V("N")), bcast("Apply Settings"), *sfx("tick"), *refresh()])])
define(st, "reset settings", [], [setv("I", 1), repeat(NSET, [replace("Settings", V("I"), item("SetDefault", V("I"))), chv("I", 1)]), bcast("Apply Settings"), *sfx("go"), *refresh()])
define(st, "confirm", [], [
    if_(eq(V("Page"), "s"), [
        ifelse(and_(eq(V("Sel"), 2), eq(V("HasSave"), 0)), [*sfx("deny"), bcast("Deny")],
               [*sfx("go"), *chain([(1, go("h")), (2, go("h")), (3, go("o")), (4, go("p")), (5, go("e"))], "Sel")])]),
    if_(eq(V("Page"), "e"), [ifelse(gt(V("Row"), NSET), [call("reset settings")],
        [if_(eq(item("SetMin", V("Row")), 1), [call("set value", V("Row"), add(mod(item("Settings", V("Row")), item("SetMax", V("Row"))), 1))])])]),
    if_(eq(V("Page"), "u"), [call("pause choice")])])                                                        # last: it changes the page
back_out = lambda: [ifelse(eq(V("IS"), ""), [if_(not_(eq(V("Page"), "s")), [*sfx("back"), *go("s")])], [call("back from pause")])]
define(st, "key action", [], [
    if_(eq(V("Act"), 5), [call("confirm")]),
    if_(eq(V("Act"), 6), back_out()),
    if_(and_(eq(V("Act"), 7), eq(V("Page"), "c")), [*sfx("go"), *go("s")]),
    if_(and_(eq(V("Act"), 8), eq(V("Page"), "s")), [*sfx("go"), *go("c")]),
    if_(lt(V("Act"), 5), [
        if_(eq(V("Page"), "s"), [setv("N", item("Nav", add(mul(sub(V("Sel"), 1), 4), V("Act")))), if_(eq(V("N"), -1), [setv("N", V("BackTo"))]), if_(gt(V("N"), 0), [call("select tile", V("N"))])]),
        if_(eq(V("Page"), "c"), [setv("N", item("NavCity", add(mul(sub(V("SelD"), 1), 4), V("Act")))), if_(gt(V("N"), 0), [call("select place", V("N"))])]),
        if_(eq(V("Page"), "e"), [
            if_(and_(eq(V("Act"), 1), gt(V("Row"), 1)), [call("select row", sub(V("Row"), 1))]),
            if_(and_(eq(V("Act"), 3), lt(V("Row"), NSET + 1)), [call("select row", add(V("Row"), 1))]),
            if_(and_(lt(V("Row"), NSET + 1), eq(mod(V("Act"), 2), 0)), [call("set value", V("Row"), add(item("Settings", V("Row")), sub(3, V("Act"))))])]),
        if_(and_(eq(V("Page"), "u"), eq(mod(V("Act"), 2), 1)), [call("select pause row", add(V("PRow"), sub(V("Act"), 2)))])])])

# ================ stage: input, once per frame ================
hitnum = lambda: letter(2, V("Hit"))
kind = lambda c: eq(letter(1, V("Hit")), c)
place_no = lambda: join(letter(2, V("Hit")), letter(3, V("Hit")))
hover = [
    if_(kind("t"), [call("select tile", hitnum())]), if_(kind("d"), [call("select place", place_no())]), if_(or_(kind("r"), kind("v")), [call("select row", hitnum())]), if_(kind("m"), [call("select pause row", hitnum())]),
    setv("Txt", join(V("HovTab"), V("HovHint"))),
    ifelse(kind("b"), [setv("HovTab", hitnum())], [setv("HovTab", 0)]), ifelse(or_(kind("k"), kind("o")), [setv("HovHint", V("Hit"))], [setv("HovHint", "")]),
    if_(and_(eq(V("IS"), ""), not_(eq(V("Txt"), join(V("HovTab"), V("HovHint"))))), [bcast("Refresh")])]
CX0, CW_ = Pg.BAR_X0, Pg.BAR_W
click = [
    if_(or_(or_(kind("t"), kind("m")), kind("o")), [call("confirm")]), if_(kind("k"), back_out()),
    if_(kind("b"), [if_(and_(eq(hitnum(), 1), eq(V("Page"), "c")), [*sfx("go"), *go("s")]), if_(and_(eq(hitnum(), 2), eq(V("Page"), "s")), [*sfx("go"), *go("c")])]),
    if_(and_(kind("r"), gt(V("Row"), NSET)), [call("reset settings")])]
# a bar takes the value under the pointer; a choice steps left or right of its middle
set_from_mouse = [ifelse(eq(item("SetMin", V("Row")), 0), [call("set value", V("Row"), rround(mul(10, div(sub(V("MX"), sx(CX0)), CW_))))],
    [if_(eq(V("WasDown"), 0), [ifelse(lt(V("MX"), sx(CX0 + CW_ / 2)), [call("set value", V("Row"), sub(item("Settings", V("Row")), 1))], [call("set value", V("Row"), add(item("Settings", V("Row")), 1))])])])]
keyset = lambda *ks: key(ks[0]) if len(ks) == 1 else or_(key(ks[0]), keyset(*ks[1:]))
define(st, "find hit", [], [setv("Hit", ""), setv("I", 1), repeat(len(HITS), [
    if_(eq(item("HitP", V("I")), V("Page")), [if_(and_(and_(gt(V("MX"), item("HitX0", V("I"))), lt(V("MX"), item("HitX1", V("I")))), and_(gt(V("MY"), item("HitY0", V("I"))), lt(V("MY"), item("HitY1", V("I"))))), [setv("Hit", item("HitA", V("I")))])]), chv("I", 1)])])
# Act is the key that went down in this frame (numbers in controls.py), 0 if none. Each key remembers whether it is still held, so a held
# key, or letting go of one of two, never counts as a second press. Only the four directions repeat.
define(st, "read keys", [], [setv("Act", 0),
    *[ifelse(keyset(*ks), [if_(eq(item("Held", c), 0), [replace("Held", c, 1), setv("Act", c), *([setv("Dir", c), setv("KeyT", add(timer(), 0.4))] if c < 5 else [])])], [replace("Held", c, 0)]) for c, ks in Ct.KEYS.items()],
    if_(and_(and_(eq(V("Act"), 0), gt(V("Dir"), 0)), gt(timer(), V("KeyT"))), [ifelse(eq(item("Held", V("Dir")), 1), [setv("Act", V("Dir")), setv("KeyT", add(timer(), 0.11))], [setv("Dir", 0)])])])
define(st, "read input", [], [
    call("read keys"),
    if_(and_(and_(eq(V("Act"), Ct.PAUSE), eq(V("Busy"), 0)), not_(eq(V("IS"), ""))), [call("pause key")]),
    if_(and_(and_(gt(V("Act"), 0), eq(V("Busy"), 0)), not_(eq(V("Page"), "h"))), [call("key action")]),
    if_(eq(V("Page"), "h"), [call("intro tick"), stop_script()]),
    # the pointer only takes over when it moves or clicks, so a resting mouse never fights the keys
    ifelse(mousedown(), [setv("N", 1)], [setv("N", 0)]),
    if_(and_(eq(V("Busy"), 0), or_(not_(and_(eq(V("MX"), mousex()), eq(V("MY"), mousey()))), gt(V("N"), V("WasDown")))), [
        setv("MX", mousex()), setv("MY", mousey()), call("find hit"), call("hover")]),
    if_(and_(eq(V("Busy"), 0), mousedown()), [if_(eq(V("WasDown"), 0), [call("click")]), if_(kind("v"), set_from_mouse)]),
    ifelse(mousedown(), [setv("WasDown", 1)], [setv("WasDown", 0)])])
define(st, "hover", [], hover); define(st, "click", [], click)

st.script([flag(), setv("Page", ""), setv("NextPage", "s"), setv("Busy", 1), ifelse(eq(V("HasSave"), 1), [setv("Sel", 2)], [setv("Sel", 1)]),
    setv("SelD", 1), setv("Row", 1), setv("BackTo", 2), setv("IS", ""), setv("WasDown", 1), setv("MX", mousex()), setv("MY", mousey()),
    bcast("Apply Settings"), bcast("Boot"), wait(0.1), bcast("Go"), forever([call("read input"), ifelse(or_(eq(V("Page"), "h"), not_(eq(V("IS"), ""))), [seteff("GHOST", 0)], [wait(0)])])])

# ================ background light ================
gl = sprite("Glow"); gl.var("Mood", 0); gl.var("Gh", 100); gl.var("Want", 0)
for i in range(5): cost(gl, "glow%d" % (i + 1), U.glow(i))
mood = [ifelse(eq(V("Page"), "s"), [setv("Want", V("Sel"))], chain([("h", [setv("Want", 0)]), ("c", [setv("Want", 2)]), ("o", [setv("Want", 3)]), ("p", [setv("Want", 4)]), ("e", [setv("Want", 5)])], "Page"))]
ease_glow = [if_(gt(V("Mood"), 0), [*mood, show(), repeat(14, [ifelse(eq(V("Want"), V("Mood")), [chv("Gh", mul(V("Gh"), -0.25))], [chv("Gh", mul(sub(100, V("Gh")), 0.25))]), seteff("GHOST", V("Gh"))]), if_(gt(V("Gh"), 90), [hide()])])]
gl.script([flag(), hide(), setv("Mood", 0), setv("Gh", 100)])
# clones are made in "run without screen refresh" blocks: a plain loop would make one per frame
define(gl, "make lights", [], [repeat(5, [chv("Mood", 1), clone()]), setv("Mood", 0)])
gl.script([recv("Boot"), call("make lights")])
gl.script([clone_start(), seteff("GHOST", 100), costume(join("glow", V("Mood"))), gotoxy(0, 0),
    forever([if_(and_(lt(V("Gh"), 90), full_motion()), [gotoxy(mul(18, sin(mul(timer(), 11))), mul(9, sin(mul(timer(), 17))))]), wait(0.06)])])
gl.script([recv("Refresh"), *ease_glow]); gl.script([recv("Page In"), *ease_glow])

# ================ the menu ================
mn = sprite("Menu"); mn.var("K", 0); mn.var("On", 0); mn.var("Dim", 0); mn.var("Aim", 0); mn.var("Fd", 0); mn.var("I2", 0)
for i, (pic, w, h) in enumerate(T.TILES, 1):
    mn.costume("tile%d" % i, pic, w / 2, h / 2)
    s = T.LIGHTS[i - 1](); mn.costume("lite%d" % i, s.svg(), s.w / ART / 2, s.h / ART / 2)
cost(mn, "labels1", U.labels(True)); cost(mn, "labels0", U.labels(False)); cost(mn, "logo", U.logo())
for shape in range(3):
    for c, col in enumerate(Wd.HIGHLIGHTS, 1): cost(mn, "ring%d_%d" % (shape + 1, c), U.ring(shape, col))
for p, a in (("s", 1), ("c", 2)):
    cost(mn, "tabs_%s0" % p, U.tabs(a)); cost(mn, "tabs_%s%d" % (p, 3 - a), U.tabs(a, 1))
for p, its in U.HINTS.items():
    cost(mn, "hint_" + p, U.hints(its))
    for _, _, act in its:
        if act: cost(mn, "hint_" + p + act, U.hints(its, act))
for i, (lab, det, bad) in enumerate(Wd.TILES, 1):
    cost(mn, "ctx_s%d" % i, U.context(lab, det, bad, None if bad else U.NUM_BADGE))
cost(mn, "ctx_s2n", U.context(Wd.TILES[1][0], Wd.NO_SAVE[0], Wd.NO_SAVE[1]))
Pg.costumes(lambda n, c: cost(mn, n, c), GLYPHS)

# which costume, where
define(mn, "dress", [], [
    if_(lt(V("K"), 6), [costume(join("tile", V("K"))), gotoxy(item("TileX", V("K")), item("TileY", V("K")))]),
    if_(and_(gt(V("K"), 5), lt(V("K"), 11)), [costume(join("lite", sub(V("K"), 5))), gotoxy(item("TileX", sub(V("K"), 5)), item("TileY", sub(V("K"), 5)))]),
    if_(gt(V("K"), 10), [if_(not_(eq(V("K"), K["ring"])), [gotoxy(0, 0)]),
        *chain([(K["labels"], [costume(join("labels", V("HasSave")))]),
            (K["ring"], [costume(join("ring", join(item("RingShape", V("Sel")), join("_", item("Settings", HILITE))))), gotoxy(item("TileX", V("Sel")), item("TileY", V("Sel")))]),
            (K["tabs"], [setv("Aim", 0), if_(gt(V("HovTab"), 0), [if_(not_(eq(eq(V("Page"), "s"), eq(V("HovTab"), 1))), [setv("Aim", V("HovTab"))])]), costume(join("tabs_", join(V("Page"), V("Aim"))))]),
            (K["logo"], [costume("logo")]),
            (K["head"], [costume(join("head_", V("Page")))]),
            (K["body"], [costume(join("page_", V("Page")))]),
            (K["spot"], [costume(join("spot", join(V("SelD"), join("_", item("Settings", HILITE)))))]),
            (K["card"], [costume(join("card", V("SelD")))]),
            (K["rowbar"], [costume(join("rowbar", item("Settings", HILITE))), gotoxy(sx(Pg.ROW_CX), sub(sy(Pg.ROW_CY), mul(Pg.ROW_DY, sub(V("Row"), 1))))]),
            (K["ctx"], [ifelse(and_(and_(eq(V("Page"), "s"), eq(V("Sel"), 2)), eq(V("HasSave"), 0)), [costume("ctx_s2n")],
                chain([("s", [costume(join("ctx_s", V("Sel")))]), ("c", [costume(join("ctx_c", V("SelD")))]), ("e", [costume(join("ctx_e", V("Row")))]), ("o", [costume("ctx_o")]), ("p", [costume("ctx_p")])], "Page"))]),
            (K["hints"], [costume(join("hint_", join(V("Page"), V("HovHint"))))])], "K"),
        if_(and_(gt(V("K"), K["rowbar"]), lt(V("K"), K["ctx"])), [costume(join("val", join(sub(V("K"), K["rowbar"]), join("_", item("Settings", sub(V("K"), K["rowbar"]))))))])])])
st.lst("RingShape", RSHAPE)
shown = lambda: item("Shown", V("K"))
is_tile = lambda: lt(V("K"), 6)
is_lite = lambda: and_(gt(V("K"), 5), lt(V("K"), 11))
# the selected picture is at full light, the others a touch darker; Continue stays dark without a save
find_dim = [setv("Aim", 0), if_(is_tile(), [
    if_(and_(eq(V("Page"), "s"), not_(eq(V("Sel"), V("K")))), [setv("Aim", 12)]),
    if_(and_(eq(V("K"), 2), eq(V("HasSave"), 0)), [chv("Aim", 12)])]), setv("Dim", V("Aim"))]
mn.script([flag(), hide(), setv("K", 0), setv("On", 0)])
define(mn, "make parts", [], [setv("K", 1), repeat(len(KINDS), [clone(), chv("K", 1)]), setv("K", 0)])
define(mn, "make slots", [], [setv("K", SLOT), setv("I2", 1), repeat(llen("SlotC"), [clone(), chv("I2", 1)]), setv("K", 0)])
mn.script([recv("Boot"), call("make parts")])
mn.script([clone_start(), seteff("GHOST", 100), if_(eq(V("K"), SLOT), [
    costume(item("SlotC", V("I2"))), gotoxy(item("SlotX", V("I2")), item("SlotY", V("I2"))), show(), ifelse(eq(V("Busy"), 1), [repeat(5, [cheff("GHOST", -20)])], [seteff("GHOST", 0)])])])
mn.script([recv("Slots"), ifelse(eq(V("K"), SLOT), [delclone()], [if_(eq(V("K"), 0), [call("make slots")])])])
mn.script([recv("Page Out"), if_(or_(eq(V("K"), SLOT), and_(eq(V("On"), 1), or_(not_(contains(shown(), V("NextPage"))), contains(shown(), "*")))), [
    setv("On", 0), if_(not_(is_lite()), [repeat(4, [cheff("GHOST", 25)])]), hide()])])
# picture lights: each breathes at its own pace, the laundry sign also drops out now and then
FLICK = [(38, 16, 47), (30, 14, 61), (34, 22, 33), (30, 30, 75), (22, 18, 53)]          # base ghost, depth, speed
st.lst("LiteBase", [f[0] for f in FLICK]); st.lst("LiteDepth", [f[1] for f in FLICK]); st.lst("LiteSpeed", [f[2] for f in FLICK])
lk = lambda l: item(l, sub(V("K"), 5))
mn.script([recv("Page In"), if_(and_(and_(eq(V("On"), 1), gt(V("K"), 10)), lt(V("K"), SLOT)), [call("dress")]), if_(and_(gt(V("K"), 0), and_(lt(V("K"), SLOT), and_(eq(V("On"), 0), contains(shown(), V("Page"))))), [
    setv("On", 1), call("dress"), *find_dim,
    ifelse(is_lite(), [setv("Fd", 0), show(), until(eq(V("On"), 0), [
            if_(lt(V("Fd"), 1), [chv("Fd", 0.1)]),
            setv("Aim", lk("LiteBase")), if_(full_motion(), [chv("Aim", mul(lk("LiteDepth"), mul(sin(mul(timer(), lk("LiteSpeed"))), sin(mul(timer(), mul(2.7, lk("LiteSpeed")))))), ), if_(and_(or_(eq(V("K"), 7), eq(V("K"), 10)), eq(rnd(1, 70), 1)), [setv("Aim", 82)])]),
            seteff("GHOST", sub(100, mul(V("Fd"), sub(100, V("Aim"))))), wait(0.06)])],
        [seteff("GHOST", 100), show(), repeat(5, [cheff("GHOST", div(sub(V("Dim"), 100), 5))])])])])
mn.script([recv("Refresh"), if_(and_(eq(V("On"), 1), and_(gt(V("K"), 0), not_(is_lite()))), [call("dress"), *find_dim, seteff("GHOST", V("Dim"))])])
mn.script([recv("Deny"), if_(eq(V("K"), K["ring"]), [repeat(2, [seteff("GHOST", 75), wait(0.07), seteff("GHOST", 0), wait(0.07)])])])

# ================ sound ================
# Music plays on the stage; the city and the menu clicks have their own sprites, so each has its own volume.
EMPTY = svg(2, 2, "")                           # Scratch needs every sprite to have a costume, even one that is only heard
def audio(t, name):
    data = open(os.path.join(HERE, "audio", name + ".mp3"), "rb").read(); secs = {"music": 52, "city": 30, "train": 2.3, "move": .07, "tick": .05, "go": .32, "back": .22, "deny": .3}.get(name, len(data) / 8000)
    t.sounds.append((name, data, 32000, int(secs * 32000)))
audio(st, "music")
st.script([recv("Apply Settings"), if_(eq(V("IS"), ""), [volume(mul(item("Settings", MUSIC), 7))])])         # the menu music stays out of the intro
st.script([recv("Boot"), forever([sound_wait("music")])])
amb = sprite("City Sound"); amb.costume("empty", EMPTY, 1, 1); audio(amb, "city")
amb.script([flag(), hide()])
amb.script([recv("Apply Settings"), volume(mul(item("Settings", CITYSND), 5))])
amb.script([recv("Boot"), forever([sound_wait("city")])])
fxs = sprite("Clicks"); fxs.costume("empty", EMPTY, 1, 1)
for n in ("move", "tick", "go", "back", "deny", "train"): audio(fxs, n)
fxs.script([flag(), hide()])
fxs.script([recv("Apply Settings"), volume(mul(item("Settings", SFXVOL), 8))])
fxs.script([recv("Sfx"), sound(V("SfxName"))])

# ================ the intro ================
exec(open(os.path.join(HERE, "game_intro.py"), encoding="utf-8").read())

# ================ the train that wipes from the menu to the intro ================
CAR = 1000
tr = sprite("Train"); tr.var("Car", 0); cost(tr, "car", T.train_car(CAR, SCR_H))
tr.script([flag(), hide(), setv("Car", 0)])
define(tr, "make cars", [], [setv("Car", 1), repeat(3, [clone(), chv("Car", 1)]), setv("Car", 0)])
tr.script([recv("Train"), if_(eq(V("Car"), 0), [*sfx("train"), call("make cars")])])
tr.script([clone_start(), gotoxy(add(SCR_HW + CAR / 2 - CAR, mul(CAR, V("Car"))), 0), show(), until(lt(xpos(), -(SCR_HW + CAR / 2)), [changex(-104)]), delclone()])

# ================ brightness: a sheet of black or white over everything ================
sd = sprite("Shade")
for n, c in (("dark", "#000"), ("light", "#fff")): sd.costume(n, svg(SCR_W + 8, SCR_H + 8, '<rect width="%d" height="%d" fill="%s"/>' % (SCR_W + 8, SCR_H + 8, c)), SCR_HW + 4, SCR_HH + 4)
SHADE = [("dark", 48), ("dark", 74), None, ("light", 94), ("light", 88)]
sd.script([flag(), hide(), gotoxy(0, 0)])
sd.script([recv("Apply Settings"), *[if_(eq(item("Settings", BRIGHT), i), [hide()] if x is None else [costume(x[0]), seteff("GHOST", x[1]), show()]) for i, x in enumerate(SHADE, 1)]])
