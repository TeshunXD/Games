# Everything that lies over the picture while the game runs: subtitles, objectives, prompts, the map, the pause screen.
# Exec'd by game_intro.py. The stage decides (procs below, called from "intro tick" and the menu's input loop), the sprites show it.
#
# Bottom centre belongs to one voice at a time. Word is a subtitle (with its speaker's name) and always goes first; Obj is the objective,
# 0 none, else its number in world.OBJECTIVES. It shows for a while when it changes and after somebody has spoken, comes back when the
# player stands still, stays up at the wires, and is on the pause screen.
for n, v in (("Obj", 0), ("ObjT", 0), ("ObjG", 100), ("SayT", 0), ("HudG", 100), ("Walked", 0), ("Idle", 0), ("Goal", 0), ("GoalFt", 0), ("PRow", 1)): st.var(n, v)
lst("DigitW", Hu.DIGIT_W); lst("FigX", [sx(Hu.FEET_X)] * 4)                                                   # where each digit of the distance starts, and what follows them
define(st, "begin hud", [], [setv(n, v) for n, v in (("Obj", 0), ("ObjG", 100), ("SayT", 0), ("HudG", 100), ("Walked", 0), ("Idle", 0), ("Goal", 0))])
define(st, "objective", ["n"], [if_(not_(eq(V("Obj"), Arg("n"))), [setv("Obj", Arg("n")), setv("ObjT", 0), setv("ObjG", 100), *sfx("move")])])
define(st, "say timer", [], [if_(gt(V("SayT"), 0), [chv("SayT", div(V("DT"), -30)), if_(not_(gt(V("SayT"), 0)), [if_(eq(V("Word"), "nudge"), [call("objective", 2)]), setv("Word", ""), setv("ObjT", 0)])])])
# where to go: while he searches, every place he has not looked at yet, and the way to the nearest; none of them is given away
REAR = Sn.CARS_X[0][1]
define(st, "guide", [], [setv("Goal", 0), setv("R", 999), setv("I", 1), repeat(len(Sn.SPOTS), [
    ifelse(eq(V("Obj"), 3), [setv("Q", 0), if_(eq(V("I"), Sn.FAULT), [setv("Q", 1)])], [setv("Q", sub(1, item("Checked", V("I")))), if_(and_(eq(V("Obj"), 2), gt(item("SpotX", V("I")), REAR)), [setv("Q", 0)])]),
    replace("Marked", V("I"), V("Q")), if_(eq(V("Q"), 1), [setv("S", sqrt(add(sq(sub(item("PX", 1), item("SpotX", V("I")))), sq(sub(item("PY", 1), Sn.SPOTS[0][1]))))), if_(lt(V("S"), V("R")), [setv("R", V("S")), setv("Goal", V("I"))])]), chv("I", 1)]),
    setv("GoalFt", rround(mul(V("R"), 3.2808))), *[replace("FigX", n + 1, add(item("FigX", n), item("DigitW", add(1, letter(n, V("GoalFt")))))) for n in (1, 2, 3)]])
HELP = 5                                                                                                       # seconds of standing still before the reminders come back
define(st, "hud", [], [
    ifelse(scene("w", "i"), [ease("HudG", 0, .2), call("guide")], [setv("HudG", 100)]),
    if_(scene("w"), [chv("ObjT", div(V("DT"), 30)), chv("Walked", V("Go1")), ifelse(gt(V("Go1"), .012), [setv("Idle", 0)], [chv("Idle", div(V("DT"), 30))]), if_(gt(V("Idle"), HELP), [setv("ObjT", 8)]),
        ifelse(or_(lt(V("Walked"), 9), gt(V("Idle"), HELP)), [setv("Hint", join("keys_move", V("HasTab")))], [setv("Hint", join("keys_walk", V("HasTab")))])]),
    setv("Q", 100), if_(ands(gt(V("Obj"), 0), scene("w", "p"), or_(lt(V("ObjT"), 10), scene("p"))), [setv("Q", 0)]),
    ifelse(eq(V("Word"), ""), [ease("ObjG", V("Q"), .3)], [setv("ObjG", 100)])])
def prompt_hits(n): return [if_(and_(and_(gt(mousex(), sx(r[0])), lt(mousex(), sx(r[2]))), and_(gt(mousey(), sy(r[3])), lt(mousey(), sy(r[1])))), [call("pause key")] if r[4] == "p" else [setv("Act", Ct.OK if r[4] == "o" else Ct.BACK)]) for r in Hu.prompt_rects(n)]
define(st, "click prompt", [], [if_(eq(V("Hint"), "keys_" + n), prompt_hits(n)) for n in Ct.PROMPTS])

# ================ pause ================
# While it is paused, Page is u (the list), k (Controls) or e (the menu's own Settings page) and "intro tick" does not run. The menu's input
# loop drives the pages, so keys, hovering and clicks behave as they do in the menu.
DIM = 88                                                                                                       # how dark the picture goes, percent
define(st, "pause key", [], [ifelse(eq(V("Page"), "h"), [if_(scene("t", "d", "w", "i", "p", "b"), [
        setv("Paused", 1), setv("Page", "u"), setv("PRow", 1), setv("HovHint", ""), setv("Hit", ""), setv("WasDown", 1), setv("MX", mousex()), setv("MY", mousey()), bcast("Pause On"), *sfx("go")])],
    [call("resume")])])
define(st, "resume", [], [setv("Paused", 0), setv("Page", "h"), setv("Act", 0), setv("TapWas", 1), bcast("Pause Off"), *sfx("back")])           # the press that closes it means nothing to the game
define(st, "back from pause", [], [ifelse(eq(V("Page"), "u"), [call("resume")], [setv("Page", "u"), setv("HovHint", ""), *sfx("back")])])
define(st, "select pause row", ["n"], [if_(ands(gt(Arg("n"), 0), lt(Arg("n"), len(Wd.PAUSE_ROWS) + 1), not_(eq(V("PRow"), Arg("n")))), [setv("PRow", Arg("n")), *sfx("move")])])
define(st, "pause choice", [], chain([(1, [call("resume")]), (2, [setv("Page", "k"), setv("HovHint", ""), *sfx("go")]), (3, [setv("Page", "e"), setv("Row", 1), setv("HovHint", ""), *sfx("go")]),
    (4, [call("resume"), low("Black", 100 - DIM), call("leave intro")])], "PRow"))

# ================ the map ================
Ya = Hu.YARD; on_x = lambda v: add(mul(v, Ya.across()[0]), Ya.across()[1]); on_y = lambda v: add(mul(v, Ya.up()[0]), Ya.up()[1])
PANEL, ROUTE, SPOT, HERO, FIG, FEET = 1, 2, 3, 9, 10, 13                                                       # clones: SPOT to 8 the places, FIG to 12 the digits
goal_x = on_x(item("SpotX", V("Goal"))); GOAL_Y = Ya.up()[0] * Sn.SPOTS[0][1] + Ya.up()[1]
def map_art(t):
    [t.var(n, 0) for n in ("X", "Y")]; t.costume("yard", *Hu.yard_map()); t.costume("arrow", *Hu.arrow()); t.costume("ft", *Hu.figure("ft"))
    for b in (0, 1): t.costume("dot%d" % b, *Hu.dot(b))
    for i in range(1, Hu.STEPS + 1): t.costume("route%d" % i, *Hu.route(i))
    for c in "0123456789": t.costume("digit" + c, *Hu.figure(c))
nth = lambda first: sub(V("K"), first - 1)
place_route = [setv("X", add(.001, sub(on_x(item("PX", 1)), goal_x))), setv("Y", sub(on_y(item("PY", 1)), GOAL_Y)), gotoxy(goal_x, GOAL_Y),
    point(sub(90, mathop("atan", div(V("Y"), V("X"))))), if_(lt(V("X"), 0), [point(sub(270, mathop("atan", div(V("Y"), V("X")))))]),
    setv("X", floor(div(sub(sqrt(add(sq(V("X")), sq(V("Y")))), Hu.FROM + 4), Hu.DASH + Hu.GAP))), ifelse(gt(V("X"), 0), [costume(join("route", V("X"))), show()], [hide()])]
actor_sprite("Map", FEET, map_art, [ifelse(or_(gt(V("HudG"), 97), eq(V("Paused"), 1)), [hide()], [seteff("GHOST", V("HudG")),
    ifelse(eq(V("K"), PANEL), [show()], [ifelse(eq(V("K"), HERO), [gotoxy(on_x(item("PX", 1)), on_y(item("PY", 1))), point(sub(90, item("PH", 1))), show()], [
        ifelse(eq(V("Goal"), 0), [hide()], [
            if_(eq(V("K"), ROUTE), place_route),
            if_(and_(gt(V("K"), SPOT - 1), lt(V("K"), HERO)), [ifelse(eq(item("Marked", nth(SPOT)), 1), [ifelse(eq(V("Goal"), nth(SPOT)), [costume("dot1")], [costume("dot0")]), show()], [hide()])]),
            if_(and_(gt(V("K"), FIG - 1), lt(V("K"), FEET)), [ifelse(gt(nth(FIG), lenstr(V("GoalFt"))), [hide()], [costume(join("digit", letter(nth(FIG), V("GoalFt")))), gotoxy(item("FigX", nth(FIG)), sy(Hu.FEET_Y)), show()])]),
            if_(eq(V("K"), FEET), [gotoxy(add(item("FigX", add(1, lenstr(V("GoalFt")))), 3.5), sy(Hu.FEET_Y)), show()])])])])])],
    [gotoxy(sx(Ya.x + Ya.w / 2), sy(Ya.y + Ya.h / 2)), if_(eq(V("K"), HERO), [costume("arrow")]), if_(eq(V("K"), FEET), [costume("ft")]),
     if_(and_(gt(V("K"), SPOT - 1), lt(V("K"), HERO)), [gotoxy(on_x(item("SpotX", nth(SPOT))), GOAL_Y)])])

# ================ the pause screen, only there while it is paused: 1 the dark sheet, 2 heading, 3 the page, 4 the row bar, 5 the note, 6 prompts, 7 and on the values in Settings ================
ps = sprite("Pause"); ps.var("K", 0); ps.costume("sheet", Ai.sheet(), SCR_HW + 4, SCR_HH + 4); Hu.pause_costumes(lambda n, c: cost(ps, n, c))
define(ps, "make pause", [], [setv("K", 1), repeat(6 + NSET, [clone(), chv("K", 1)]), setv("K", 0)])
ps.script([flag(), hide(), setv("K", 0)]); ps.script([recv("Pause On"), call("make pause")]); ps.script([recv("Pause Off"), if_(gt(V("K"), 0), [delclone()])])
on = lambda p: eq(V("Page"), p)
define(ps, "pause part", [], [*chain([
    (2, [costume(join("head_", V("Page")))]),
    (3, [ifelse(on("k"), [costume(join("page_k", V("HasTab")))], [costume(join("page_", V("Page")))])]),
    (4, [ifelse(on("k"), [hide()], [ifelse(on("u"), [costume(join("rowbar_u", item("Settings", HILITE))), gotoxy(sx(Hu.ROW_X + Hu.ROW_W / 2), sub(sy(Hu.ROW_Y - Hu.ROW_DY / 2), mul(Hu.ROW_DY, V("PRow"))))],
        [costume(join("rowbar", item("Settings", HILITE))), gotoxy(sx(Pg.ROW_CX), sub(sy(Pg.ROW_CY - Pg.ROW_DY), mul(Pg.ROW_DY, V("Row"))))]), show()])]),
    (5, [ifelse(on("k"), [hide()], [ifelse(on("u"), [costume(join("ctx_u", V("PRow")))], [costume(join("ctx_e", V("Row")))]), show()])]),
    (6, [costume(join("hint_", join(V("Page"), join(V("HovHint"), V("HasTab")))))])], "K"),
    if_(gt(V("K"), 6), [ifelse(on("e"), [costume(join("val", join(sub(V("K"), 6), join("_", item("Settings", sub(V("K"), 6)))))), show()], [hide()])])])
ps.script([clone_start(), gotoxy(0, 0), ifelse(eq(V("K"), 1), [costume("sheet"), ifelse(gt(V("Black"), 100 - DIM), [seteff("GHOST", 100 - DIM)], [seteff("GHOST", V("Black"))]), show()],
    [call("pause part"), if_(lt(V("K"), 7), [show()]), forever([call("pause part")])])])

# ================ words: 1 the dark strip under a subtitle, 2 the subtitle, 3 the objective, 4 the prompt over a place, 5 the black sheet, 6 cards, 7 prompts ================
def word_art(t):
    t.var("Was", ""); t.var("Want", ""); cost(t, "bar", Hu.bar()); cost(t, "pool", Hu.pool()); t.costume("sheet", Ai.sheet(), SCR_HW + 4, SCR_HH + 4)
    for i, (w, l, _) in enumerate(Wd.TALK, 1): cost(t, "talk%d" % i, Hu.line(w, l, False))
    for i, (ask_, l) in enumerate(Wd.FINDS, 1): cost(t, "ask%d" % i, Hu.ask(ask_)); cost(t, "find%d" % i, Hu.line(1, l))
    for i, o in enumerate(Wd.OBJECTIVES, 1): cost(t, "obj%d" % i, Hu.objective(o, ("box",) if i == 4 else ("move0", "move1", "walk0", "walk1")))
    cost(t, "nudge", Hu.line(*Wd.NUDGE)); cost(t, "after", Hu.line(*Wd.AFTER)); cost(t, "title", Ai.title()); cost(t, "card_end", Ai.card(Wd.INTRO_END))
    for n in Ct.PROMPTS: cost(t, "keys_" + n, Hu.prompts(n))
paused = lambda: eq(V("Paused"), 1)
def shows(want): return [ifelse(paused(), [setv("Want", "")], [setv("Want", want)]), ifelse(eq(V("Want"), ""), [hide()], [if_(not_(eq(V("Want"), V("Was"))), [costume(V("Want"))]), show()]), setv("Was", V("Want"))]
actor_sprite("Words", 7, word_art, chain([
    (1, [ifelse(ors(eq(V("Word"), ""), eq(V("Black"), 0), paused()), [hide()], [ifelse(scene("w", "i"), [costume("pool")], [costume("bar")]), show()])]),
    (2, shows(V("Word"))),
    (3, [if_(gt(V("Obj"), 0), [costume(join("obj", V("Obj")))]), ifelse(paused(), [seteff("GHOST", 0), ifelse(and_(gt(V("Obj"), 0), eq(V("Page"), "u")), [show()], [hide()])], [seteff("GHOST", V("ObjG")), ifelse(gt(V("ObjG"), 97), [hide()], [show()])])]),
    (4, [ifelse(ors(eq(V("Near"), 0), not_(scene("w")), paused()), [hide()], [costume(join("ask", V("Near"))), gotoxy(mul(sub(item("MarkX", V("Near")), V("CamX")), PX), add(mul(sub(4.02, V("CamY")), PY), 32)), show()])]),
    (5, [ifelse(or_(paused(), gt(V("Black"), 98)), [hide()], [seteff("GHOST", V("Black")), show()])]),
    (6, [*shows(V("Card")), seteff("GHOST", V("Black"))]),
    (7, shows(V("Hint")))], "K"),
    [gotoxy(0, 0), if_(eq(V("K"), 5), [costume("sheet")])])
