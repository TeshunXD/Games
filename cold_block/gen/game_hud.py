# Everything that lies over the picture while the game runs: subtitles, objectives, prompts, the map, the pause screen.
# Exec'd by game_intro.py. The stage decides (procs below, called from "intro tick" and the menu's input loop), the sprites show it.
#
# Bottom centre holds two things, each in its own place: Word is a subtitle (with its speaker's name), and above it stands Obj, the objective,
# 0 none, else its number in world.OBJECTIVES. The objective is up as long as the player has something to do, whoever speaks, and changes only
# when there is a new one. In scenes that play by themselves there is none. It is on the pause screen too.
for n, v in (("Obj", 0), ("ObjG", 100), ("SayT", 0), ("HudG", 100), ("Walked", 0), ("Idle", 0), ("Goal", 0), ("GoalFt", 0), ("PRow", 1), ("CarG", 100), ("FigY", 0)): st.var(n, v)
lst("DigitW", Hu.DIGIT_W); lst("FigX", [sx(Hu.FEET_X)] * 4)                                                   # where each digit of the distance starts, and what follows them
define(st, "begin hud", [], [setv(n, v) for n, v in (("Obj", 0), ("ObjG", 100), ("SayT", 0), ("HudG", 100), ("Walked", 0), ("Idle", 0), ("Goal", 0))])
define(st, "objective", ["n"], [if_(not_(eq(V("Obj"), Arg("n"))), [setv("Obj", Arg("n")), setv("ObjG", 100), *sfx("move")])])
define(st, "say timer", [], [if_(gt(V("SayT"), 0), [chv("SayT", div(V("DT"), -30)), if_(not_(gt(V("SayT"), 0)), [if_(eq(V("Word"), "nudge"), [call("objective", 2)]), setv("Word", "")])])])
# where to go: while he searches, every place he has not looked at yet, and the way to the nearest; none of them is given away
REAR = Sn.CARS_X[0][1]
define(st, "guide", [], [setv("Goal", 0), setv("R", 999), setv("I", 1), repeat(len(Sn.SPOTS), [
    ifelse(or_(eq(V("Obj"), 3), eq(V("Obj"), 5)), [setv("Q", 0), if_(eq(V("I"), sub(Sn.FAULT, mul(Sn.FAULT - 1, eq(V("Obj"), 5)))), [setv("Q", 1)])], [setv("Q", sub(1, item("Checked", V("I")))), if_(and_(eq(V("Obj"), 2), gt(item("SpotX", V("I")), REAR)), [setv("Q", 0)])]),
    replace("Marked", V("I"), V("Q")), if_(eq(V("Q"), 1), [setv("S", sqrt(add(sq(sub(item("PX", 1), item("MarkX", V("I")))), sq(sub(item("PY", 1), sub(item("MarkY", V("I")), mul(4.02 - Sn.SPOTS[0][1], lt(V("Obj"), 5)))))))), if_(lt(V("S"), V("R")), [setv("R", V("S")), setv("Goal", V("I"))])]), chv("I", 1)]),
    call("lay digits", rround(mul(V("R"), 3.2808)), sx(Hu.FEET_X), sy(Hu.FEET_Y))])
define(st, "lay digits", ["feet", "x", "y"], [setv("GoalFt", Arg("feet")), setv("FigY", Arg("y")), replace("FigX", 1, Arg("x")), *[replace("FigX", n + 1, add(item("FigX", n), item("DigitW", add(1, letter(n, V("GoalFt")))))) for n in (1, 2, 3)]])
HELP = 5                                                                                                       # seconds of standing still before the key prompts come back
define(st, "hud", [], [
    ifelse(eq(V("Area"), 2), [call("street hud")], [ifelse(scene("w", "i"), [ease("HudG", 0, .2), call("guide")], [setv("HudG", 100)])]),
    if_(scene("w"), [chv("Walked", V("Go1")), ifelse(gt(V("Go1"), .012), [setv("Idle", 0)], [chv("Idle", div(V("DT"), 30))]),
        ifelse(or_(lt(V("Walked"), 9), gt(V("Idle"), HELP)), [setv("Hint", join("keys_move", V("HasTab")))], [setv("Hint", join("keys_walk", V("HasTab")))])]),
    setv("Q", 100), if_(and_(gt(V("Obj"), 0), scene("w", "i", "p", "v", "g")), [setv("Q", 0)]), ease("ObjG", V("Q"), .3)])
# in the street: the map stays up on foot and at the wheel; the car card and the turn box come and go with the car
define(st, "street hud", [], code("""
    if IS == "v" or IS == "w" or IS == "g": ease(HudG, 0, .2)
    else: ease(HudG, 100, .3)
    if IS == "v":
        ease(CarG, 0, .2); lay_digits(TurnFt, TURN_X, TURN_Y); Idle += T
        if Speed > .6: Idle = 0; Drove += T
        # every key for his first seconds at the wheel and whenever he sits there at a loss; standing still, how to get out; on the move, nothing
        if Drove < 7 or Idle > HELP: Hint = join("keys_movecar", HasTab); ease(HintG, 0, .3)
        else:
            if Idle > .8: Hint = join("keys_car", HasTab); ease(HintG, 0, .3)
            else:
                ease(HintG, 100, .12)
                if HintG > 97: Hint = ""
    else: ease(CarG, 100, .3)
    if IS == "w": lay_digits(MarkFt, FEET_X, FEET_Y)
""".replace("TURN_X", "%g" % sx(Dr.TURN_FEET[0])).replace("TURN_Y", "%g" % sy(Dr.TURN_FEET[1])).replace("FEET_X", "%g" % sx(Hu.FEET_X)).replace("FEET_Y", "%g" % sy(Hu.FEET_Y + Dr.CITY.y - Hu.YARD.y))))
def prompt_hits(n): return [if_(and_(and_(gt(mousex(), sx(r[0])), lt(mousex(), sx(r[2]))), and_(gt(mousey(), sy(r[3])), lt(mousey(), sy(r[1])))), [call("pause key")] if r[4] == "p" else [setv("Act", Ct.OK if r[4] == "o" else Ct.BACK)]) for r in Hu.prompt_rects(n)]
define(st, "click prompt", [], [if_(eq(V("Hint"), "keys_" + n), prompt_hits(n)) for n in Ct.PROMPTS])

# ================ pause ================
# While it is paused, Page is u (the list), k (Controls) or e (the menu's own Settings page) and "intro tick" does not run. The menu's input
# loop drives the pages, so keys, hovering and clicks behave as they do in the menu.
DIM = 88                                                                                                       # how dark the picture goes, percent
define(st, "pause key", [], [ifelse(eq(V("Page"), "h"), [if_(not_(scene("x", "z", "")), [
        setv("Paused", 1), setv("Page", "u"), setv("PRow", 1), setv("HovHint", ""), setv("Hit", ""), setv("WasDown", 1), setv("MX", mousex()), setv("MY", mousey()), bcast("Pause On"), *sfx("go")])],
    [call("resume")])])
define(st, "resume", [], [setv("Paused", 0), setv("Page", "h"), setv("Act", 0), setv("TapWas", 1), bcast("Pause Off"), *sfx("back")])           # the press that closes it means nothing to the game
define(st, "back from pause", [], [ifelse(eq(V("Page"), "u"), [call("resume")], [setv("Page", "u"), setv("HovHint", ""), *sfx("back")])])
define(st, "select pause row", ["n"], [if_(ands(gt(Arg("n"), 0), lt(Arg("n"), len(Wd.PAUSE_ROWS) + 1), not_(eq(V("PRow"), Arg("n")))), [setv("PRow", Arg("n")), *sfx("move")])])
define(st, "pause choice", [], chain([(1, [call("resume")]), (2, [setv("Page", "k"), setv("HovHint", ""), *sfx("go")]), (3, [setv("Page", "e"), setv("Row", 1), setv("HovHint", ""), *sfx("go")]),
    (4, [call("resume"), low("Black", 100 - DIM), call("leave intro")])], "PRow"))

# ================ the map ================
PANEL, ROUTE, SPOT, HERO, FIG, FEET = 1, 2, 3, 9, 10, 13                                                       # clones: SPOT to 8 the places, FIG to 12 the digits
lst("DotX", [on_x(s[0]) for s in Sn.SPOTS]); lst("DotY", [on_y(s[1]) for s in Sn.SPOTS]); goal_x, goal_y = item("DotX", V("Goal")), item("DotY", V("Goal"))        # the places on the map; when the line is fixed the first of them becomes the stairs
# ---- at the wheel: 1 the car card, 2 the turn box, 3 and 4 the rings of the engine and the fuel, 9 to 12 how much is left of them, two arcs each; then over the place itself: 5 a ring with a picture, 6 to 8 the feet
def drive_art(t):
    [t.var(n, 0) for n in ("X", "Y", "N1", "W1")]; cost(t, "card", Dr.card()); [cost(t, "turn%d" % i, Dr.turn(i)) for i in range(1, 5)]
    for c in range(3): [t.costume("%s%d" % (k, c), *Dr.ring(k, c)) for k in ("engine", "fuel")]; [t.costume("arc%d%d" % (i, c), *Dr.arc(a, c)) for i, a in enumerate(Dr.ARCS, 1)]
    for k in Dr.MARKS: t.costume("mark_" + k, *Dr.mark(k))
    for c in [*"0123456789", "ft"]: t.costume("digit" + c, *Hu.figure(c))
    define(t, "mark part", [], code("""
        X = (GoalX - CamX) * UX; Y = (GoalY - CamY) * UY + LIFT; W1 = length(MarkFt)
        if IS != "v" and IS != "w" or MarkFt > 99 or abs(X) > SCR_HW - 24 or abs(Y) > SCR_HH - 30 or Near == 8: hide(); return
        if K == 5: costume(join("mark_", GoalW)); gotoxy(X, Y); show(); return
        N1 = DigitW[letter(1, MarkFt) + 1]; Y -= 37
        if W1 == 2: N1 += DigitW[letter(2, MarkFt) + 1]
        X -= (N1 + FT_W) / 2
        if K == 8: costume("digitft"); gotoxy(X + N1 + 3.5, Y); show(); return
        if K - 5 > W1: hide(); return
        costume(join("digit", letter(K - 5, MarkFt)))
        if K == 7: X += DigitW[letter(1, MarkFt) + 1]
        gotoxy(X, Y); show()
    """))
    define(t, "ring part", [], code("""
        X = Cond; Y = 0
        if K == 4 or K > 10: X = Fuel
        if X < 33.3: Y = 1
        if X < 16.7: Y = 2
        if K < 5:
            if K == 3: costume(join("engine", Y))
            else: costume(join("fuel", Y))
        else:
            W1 = SHORTEST; N1 = 1
            for _ in range(LONGER):
                if W1 * 2 <= X: W1 = W1 * 2; N1 += 1
            costume(join("arc", N1, Y))
            if K % 2 == 0: point(90 + (X - W1) * 3.6)
    """.replace("SHORTEST", str(Dr.ARCS[0])).replace("LONGER", str(len(Dr.ARCS) - 1))))
LIFT, FT_W = 34, round(Hu.text_w("ft", Hu.DIGIT, "body") + 3.5, 2)
actor_sprite("Drive Hud", 12, drive_art, code("""
    if Paused == 1: hide()
    else:
        if K > 4 and K < 9: mark_part()
        else:
            if CarG > 97: hide()
            else:
                ghost(CarG); show()
                if K == 2: costume(join("turn", TurnK))
                if K > 2: ring_part()
"""), [gotoxy(0, 0), costume("card"), *[if_(ors(eq(V("K"), 3 + i), eq(V("K"), 9 + 2 * i), eq(V("K"), 10 + 2 * i)), [gotoxy(sx(Dr.RING_X[i]), sy(Dr.RING_Y))]) for i in (0, 1)]], start="Start Street")
def map_art(t):
    [t.var(n, 0) for n in ("X", "Y", "N1", "L1", "F1", "S1", "Q1")]; t.costume("map1", *Hu.yard_map()); t.costume("map2", *Dr.district_map()); [t.costume("bar%d" % i, *Dr.bar(b)) for i, b in enumerate(Dr.BARS, 1)]; t.costume("arrow", *Hu.arrow()); t.costume("ft", *Hu.figure("ft"))
    for b in (0, 1): t.costume("dot%d" % b, *Hu.dot(b))
    for i in range(1, Hu.STEPS + 1): t.costume("route%d" % i, *Hu.route(i))
    for c in "0123456789": t.costume("digit" + c, *Hu.figure(c))
nth = lambda first: sub(V("K"), first - 1)
place_route = [setv("X", add(.001, sub(on_x(item("PX", 1)), goal_x))), setv("Y", sub(on_y(item("PY", 1)), goal_y)), gotoxy(goal_x, goal_y),
    point(sub(90, mathop("atan", div(V("Y"), V("X"))))), if_(lt(V("X"), 0), [point(sub(270, mathop("atan", div(V("Y"), V("X")))))]),
    setv("X", floor(div(sub(sqrt(add(sq(V("X")), sq(V("Y")))), Hu.FROM + 4), Hu.DASH + Hu.GAP))), ifelse(gt(V("X"), 0), [costume(join("route", V("X"))), show()], [hide()])]
# the district's map, drawn by the same clones: 2 to 7 the way there, each leg as two bars that start at its ends and overlap; 8 where to; 9 Marcus or his car
C_ACROSS, C_UP = Dr.CITY.across(), Dr.CITY.up(); C_KX, C_CX, C_KY, C_CY = *C_ACROSS, *C_UP; GOAL_K = 8
define_city = lambda t: define(t, "city part", [], code("""
    if K == HERO:
        if IS == "v" or PGh[1] > 97: gotoxy(CarX * C_KX + C_CX, CarY * C_KY + C_CY); point(CarH)
        else: gotoxy(PX[1] * C_KX + C_CX, PY[1] * C_KY + C_CY); point(90 - PH[1])
        show(); return
    if K == GOAL_K:
        costume("dot1"); gotoxy(GoalX * C_KX + C_CX, GoalY * C_KY + C_CY); show(); return
    if K > HERO: digit(); return
    N1 = floor(K / 2); F1 = K % 2
    if N1 >= RtN or IS != "v": hide(); return
    X = (RtX[N1 + 1] - RtX[N1]) * C_KX; Y = (RtY[N1 + 1] - RtY[N1]) * C_KY; L1 = abs(X) + abs(Y)
    if L1 < 5: hide(); return
    S1 = 1; Q1 = 4
    for _ in range(5):
        if Q1 * 2 <= L1: Q1 = Q1 * 2; S1 += 1
    costume(join("bar", S1)); Q1 = Q1 / 2 / L1
    if F1 == 1: Q1 = 1 - Q1
    gotoxy(RtX[N1] * C_KX + C_CX + X * Q1, RtY[N1] * C_KY + C_CY + Y * Q1)
    if abs(X) > abs(Y): point(90)
    else: point(0)
    show()
"""))
place_digit = lambda: [ifelse(eq(V("K"), FEET), [gotoxy(add(item("FigX", add(1, lenstr(V("GoalFt")))), 3.5), V("FigY")), show()], [ifelse(gt(nth(FIG), lenstr(V("GoalFt"))), [hide()], [costume(join("digit", letter(nth(FIG), V("GoalFt")))), gotoxy(item("FigX", nth(FIG)), V("FigY")), show()])])]
actor_sprite("Map", FEET, lambda t: (map_art(t), define(t, "digit", [], place_digit()), define_city(t)), [ifelse(or_(gt(V("HudG"), 97), eq(V("Paused"), 1)), [hide()], [seteff("GHOST", V("HudG")),
    ifelse(eq(V("K"), PANEL), [costume(join("map", V("Area"))), show()], [ifelse(eq(V("Area"), 2), [call("city part")], [ifelse(eq(V("K"), HERO), [gotoxy(on_x(item("PX", 1)), on_y(item("PY", 1))), point(sub(90, item("PH", 1))), show()], [
        ifelse(eq(V("Goal"), 0), [hide()], [
            if_(eq(V("K"), ROUTE), place_route),
            if_(and_(gt(V("K"), SPOT - 1), lt(V("K"), HERO)), [ifelse(eq(item("Marked", nth(SPOT)), 1), [ifelse(eq(V("Goal"), nth(SPOT)), [costume("dot1")], [costume("dot0")]), gotoxy(item("DotX", nth(SPOT)), item("DotY", nth(SPOT))), show()], [hide()])]),
            if_(gt(V("K"), HERO), [call("digit")])])])])])])],
    [gotoxy(sx(Ya.x + Ya.w / 2), sy(Ya.y + Ya.h / 2)), if_(eq(V("K"), HERO), [costume("arrow")]), if_(eq(V("K"), FEET), [costume("ft")])])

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

# ================ words: 1 the dark strip under a subtitle, 2 the subtitle, 3 the objective, 4 the prompt over a place, 5 the black sheet, 6 cards, 7 prompts, 8 the paper ================
def word_art(t):
    t.var("Was", ""); t.var("Want", ""); t.var("Slip", 0); cost(t, "bar", Hu.bar()); cost(t, "pool", Hu.pool()); t.costume("sheet", Ai.sheet(), SCR_HW + 4, SCR_HH + 4)
    for i, (w, l, _) in enumerate(Wd.TALK, 1): cost(t, "talk%d" % i, Hu.line(w, l, False))
    for i, (ask_, l) in enumerate(Wd.FINDS, 1): cost(t, "ask%d" % i, Hu.ask(ask_)); cost(t, "find%d" % i, Hu.line(1, l))
    for i, o in enumerate(Wd.OBJECTIVES, 1): cost(t, "obj%d" % i, Hu.objective(o, ("box",) if i == 4 else ("movecar0", "movecar1") if i in (7, 8, 9) else ("move0", "move1")))
    cost(t, "nudge", Hu.line(*Wd.NUDGE)); cost(t, "after", Hu.line(*Wd.AFTER)); cost(t, "title", Ai.title(Wd.INTRO_TITLE)); cost(t, "title2", Ai.title(Wd.STREET_TITLE)); cost(t, "card_end", Ai.card(Wd.THE_END)); t.costume("paper", *Dr.cast("c_warrant"))
    cost(t, "ask7", Hu.ask(Wd.CLOCK_OUT)); cost(t, "ask8", Hu.ask(Wd.GET_IN)); cost(t, "shout", Hu.line(*Wd.SHOUT))
    [cost(t, "say%d" % i, Hu.line(w, l, False)) for i, (w, l, _) in enumerate(BEATS, 1) if w]; [cost(t, "ride%d" % i, Hu.line(*l)) for i, l in enumerate(Wd.RIDE, 1) if l]
    for n in Ct.PROMPTS: cost(t, "keys_" + n, Hu.prompts(n))
paused = lambda: eq(V("Paused"), 1)
def shows(want): return [ifelse(paused(), [setv("Want", "")], [setv("Want", want)]), ifelse(eq(V("Want"), ""), [hide()], [if_(not_(eq(V("Want"), V("Was"))), [costume(V("Want"))]), show()]), setv("Was", V("Want"))]
actor_sprite("Words", 8, word_art, chain([
    (1, [ifelse(ors(eq(V("Word"), ""), eq(V("Black"), 0), paused()), [hide()], [ifelse(scene("w", "i", "v"), [costume("pool")], [costume("bar")]), show()])]),
    (2, shows(V("Word"))),
    (3, [if_(gt(V("Obj"), 0), [costume(join("obj", V("Obj")))]), ifelse(paused(), [seteff("GHOST", 0), ifelse(and_(gt(V("Obj"), 0), eq(V("Page"), "u")), [show()], [hide()])], [seteff("GHOST", V("ObjG")), ifelse(gt(V("ObjG"), 97), [hide()], [show()])])]),
    (4, [ifelse(ors(eq(V("Near"), 0), not_(scene("w")), paused()), [hide()], [costume(join("ask", V("Near"))), gotoxy(mul(sub(V("AskX"), V("CamX")), V("UX")), add(mul(sub(V("AskY"), V("CamY")), V("UY")), 32)), show()])]),
    (5, [ifelse(or_(paused(), gt(V("Black"), 98)), [hide()], [seteff("GHOST", V("Black")), show()])]),
    (6, [*shows(V("Card")), seteff("GHOST", V("Black"))]),
    (7, [*shows(V("Hint")), ifelse(scene("v"), [seteff("GHOST", V("HintG"))], [seteff("GHOST", 0)])]),
    (8, [ifelse(and_(scene("q"), not_(paused())), [setv("Slip", sub(1, div(V("IT"), .32))), if_(lt(V("Slip"), 0), [setv("Slip", 0)]), gotoxy(0, mul(-540, sq(V("Slip")))), show()], [hide()])])], "K"),
    [gotoxy(0, 0), if_(eq(V("K"), 5), [costume("sheet")]), if_(eq(V("K"), 8), [costume("paper")])])
