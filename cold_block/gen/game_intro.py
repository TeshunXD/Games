# The intro at Gant Yard station. Exec'd by build.py after game_menu.py.
#
# One tick on the stage does all the thinking, once per frame ("intro tick", called from the menu's input loop while Page = h).
# Sprites only place pictures: map tiles, cars, people, lights and words read the stage's numbers and never decide anything.
# Positions are metres on the map (gen/station.py); a sprite turns them into screen units with the camera (CamX, CamY).
#
# Loops here have no "wait 0": that would cost a second frame each time round. They stay at one pass per frame because the stage asks
# for a redraw every frame (see the end of the input loop in game_menu.py).
# Scene IS, at the station:  t title card, d talk, w walk, i looking at something, p junction box, b the line comes back, s down the stairs
# and in the street (game_street.py, game_drive.py, game_home.py):  w walk, g getting in or out of the car, v driving, c people talk, q the paper
# x end card, z leaving, "" not running. Area says where: 1 the station, 2 the street. Walking, people, snow and what lies over the picture serve both.
# What lies over the picture (subtitles, objectives, prompts, the map, the pause screen) is in game_hud.py.
import re, station as Sn, art_intro as Ai, art_drive as Dr, district as D
from pyblocks import Coder
PX = round(Sn.PPM * Sn.ZOOM, 4); PY = round(PX * math.cos(math.radians(Sn.LEAN)), 4); PS = round(Ai.PPS * Sn.ZOOM, 4)          # stage units per metre: platform x, platform y, street
def cos(x): return mathop("cos", x)
def absv(x): return mathop("abs", x)
def sqrt(x): return mathop("sqrt", x)
def floor(x): return mathop("floor", x)
def low(v, a): return if_(gt(V(v), a), [setv(v, a)])                                 # keep v at or under a
def high(v, a): return if_(lt(V(v), a), [setv(v, a)])
def ease(v, to, k): return chv(v, mul(sub(to, V(v)), k))
def ands(*c): return c[0] if len(c) == 1 else and_(c[0], ands(*c[1:]))
def ors(*c): return c[0] if len(c) == 1 else or_(c[0], ors(*c[1:]))
def scene(*s): return ors(*[eq(V("IS"), x) for x in s])
def pan(v): return B("sound_seteffectto", {"VALUE": v}, {"EFFECT": ["PAN", None]})

Ya = Hu.YARD; on_x = lambda v: add(mul(v, Ya.across()[0]), Ya.across()[1]) if isinstance(v, B) else v * Ya.across()[0] + Ya.across()[1]; on_y = lambda v: add(mul(v, Ya.up()[0]), Ya.up()[1]) if isinstance(v, B) else v * Ya.up()[0] + Ya.up()[1]       # the platform on its map

# ================ tables and state ================
lst = lambda n, v: st.lst(n, list(v))
lst("SolX0", [s[0] for s in Sn.SOLIDS]); lst("SolY0", [s[1] for s in Sn.SOLIDS]); lst("SolX1", [s[2] for s in Sn.SOLIDS]); lst("SolY1", [s[3] for s in Sn.SOLIDS])
lst("LampX", [l[0] for l in Sn.LAMPS]); lst("LampY", [l[1] for l in Sn.LAMPS]); lst("LampS", [l[3] for l in Sn.LAMPS])
WHO = ("marcus", "walt"); lst("Name", WHO + ("ray", "", "", "")); lst("Look", [0] * 6); lst("PFix", [""] * 6)                   # whose pictures a person wears; which headings and standing frames those have (people_art); a pose that has only one picture
lst("SpotX", [s[0] for s in Sn.SPOTS]); lst("Checked", [0] * len(Sn.SPOTS)); lst("Marked", [0] * len(Sn.SPOTS)); FAILING = 5                     # the lamp that flickers
lst("TalkShrug", [t[2] for t in Wd.TALK])
# Marcus is person 1, Walt person 2; 3 to 6 are the people of the street (game_home.py)
for n, v in (("PX", (34.0, 35.55)), ("PY", (2.7, 2.62)), ("PH", (0, 180)), ("PPose", ("s1", "s1")), ("PL", (1, 1)), ("PSx", (0, 0)), ("PSy", (0, 0)), ("PGh", (0, 100)), ("PStep", (0, 0))): lst(n, v + (100 if n == "PGh" else 0,) * 4)
HOME = {"PX": (34.0, 35.55), "PY": (2.7, 2.62), "PH": (0, 180), "PPose": ("s1", "s1"), "PGh": (0, 0), "PStep": (0, 0)}
WALT_WAY = [(31.7, 2.62), (6.9, 2.28), (5.2, 1.17), (1.6, 1.17)]                                            # past the work lamp and the tool trolley, along the platform, to the top of the stairs, down
lst("WayX", [p[0] for p in WALT_WAY]); lst("WayY", [p[1] for p in WALT_WAY])
for n, v in (("IT", 0), ("DT", 1), ("Clock", 0), ("Paused", 0), ("CamX", 30), ("CamY", 3.8), ("VX", 0), ("VY", 0), ("MovX", 0), ("MovY", 0), ("Pace", 0), ("Lead", 0), ("NX", 0), ("NY", 0), ("Ok", 0), ("Go1", 0), ("Turn", 0),
             ("Line", 0), ("Near", 0), ("Found", 0), ("Quiet", 0), ("Way", 0), ("Bulb", 1), ("RoofG", 0), ("Awake", 0), ("Fixed", 0), ("LitG", 100),
             ("Word", ""), ("Hint", ""), ("Black", 0), ("Card", ""), ("Tap", 0), ("TapWas", 0), ("Q", 0), ("R", 0), ("S", 0), ("Warm", 0), ("Foot", 0),
             ("Wire", 1), ("Post", 1), ("Hold", ""), ("EndX", 0), ("EndY", 0), ("Left", 4), ("BadRow", 0), ("BadT", 0)): st.var(n, v)
for n, v in (("Area", 1), ("UX", PX), ("UY", PY), ("Zm", 1), ("ScrX", 0), ("ScrY", 0), ("Reach", 1), ("AskX", 0), ("AskY", 0)): st.var(n, v)             # UX, UY: stage units per metre right now; Scr: how far the camera has carried the picture
for n in ("Gap", "Side", "Wait", "Aside", "Aim", "Walk", "Best", "Met", "Went", "Sig", "SigT", "InBox", "Room", "Slip", "MovS"): st.var(n, 0)
lst("WireDone", [0] * 4); lst("PostOf", [1, 2, 3, 4]); lst("WireAt", [1, 2, 3, 4])
sfx3 = lambda n: [setv("SfxName", n), bcast("Station Sfx")]
to_scene = lambda s: [setv("IS", s), setv("IT", 0)]
BODY_X, BODY_Y = 1.05, 1.2                                                                                   # two people this far apart, side by side or one above the other, do not touch in the pictures
sq = lambda a: mul(a, a)
press = lambda: or_(eq(V("Act"), Ct.OK), eq(V("Act"), Ct.USE))
exec(open(os.path.join(HERE, "game_street.py"), encoding="utf-8").read())

# ================ walking ================
define(st, "free spot", ["x", "y"], [setv("Ok", 1), if_(eq(V("Area"), 2), [call("street spot", Arg("x"), Arg("y"), .38), stop_script()]),
    if_(or_(or_(lt(Arg("x"), Sn.WALK[0]), gt(Arg("x"), Sn.WALK[1])), or_(lt(Arg("y"), Sn.WALK[2]), gt(Arg("y"), Sn.WALK[3]))), [setv("Ok", 0)]),
    setv("Q", 1), repeat(len(Sn.SOLIDS), [if_(and_(and_(gt(Arg("x"), item("SolX0", V("Q"))), lt(Arg("x"), item("SolX1", V("Q")))), and_(gt(Arg("y"), item("SolY0", V("Q"))), lt(Arg("y"), item("SolY1", V("Q"))))), [setv("Ok", 0)]), chv("Q", 1)])])
define(st, "gap to", ["who", "x", "y"], [setv("Gap", add(sq(div(sub(Arg("x"), item("PX", Arg("who"))), BODY_X)), sq(div(sub(Arg("y"), item("PY", Arg("who"))), BODY_Y))))])      # under 1 = the bodies touch
define(st, "can stand", ["x", "y"], [call("free spot", Arg("x"), Arg("y")), if_(eq(V("Area"), 2), [call("clear of people", Arg("x"), Arg("y")), stop_script()]),
    if_(and_(eq(V("Ok"), 1), lt(item("PGh", 2), 97)), [                                                      # Walt is solid too, but never a trap: stepping away from him always works
        call("gap to", 2, item("PX", 1), item("PY", 1)), setv("R", V("Gap")), call("gap to", 2, Arg("x"), Arg("y")), if_(and_(lt(V("Gap"), 1), lt(V("Gap"), V("R"))), [setv("Ok", 0)])])])
SPEED = 2.7; RUN = 4.4                                                                                      # metres a second
assert all(min(x1 - x0, y1 - y0) > RUN * 3 / 30 for x0, y0, x1, y1 in Sn.SOLIDS)                             # the longest step (three frames at a run) cannot jump over anything
# Walking straight at the side of a post, he goes round it: the nearest clear line within reach to one side, at walking pace.  mx, my = the step that was blocked, sx, sy = which way is sideways
define(st, "slip", ["mx", "my", "sx", "sy", "reach"], [setv("Slip", 0), call("free spot", add(V("NX"), Arg("mx")), add(V("NY"), Arg("my"))), if_(eq(V("Ok"), 1), [stop_script()]),              # that was Walt, not a thing
    setv("I", 1), repeat(6, [setv("Gap", mul(div(floor(div(add(V("I"), 1), 2)), 3), Arg("reach"))), setv("R", sub(mul(mod(V("I"), 2), 2), 1)),
        call("free spot", add(add(V("NX"), Arg("mx")), mul(Arg("sx"), mul(V("Gap"), V("R")))), add(add(V("NY"), Arg("my")), mul(Arg("sy"), mul(V("Gap"), V("R"))))),
        if_(eq(V("Ok"), 1), [low("Gap", mul(V("Pace"), V("S"))), setv("Gap", mul(V("Gap"), V("R"))), setv("MovS", V("Gap")), call("can stand", add(V("NX"), mul(Arg("sx"), V("MovS"))), add(V("NY"), mul(Arg("sy"), V("MovS")))),
            if_(eq(V("Ok"), 1), [chv("NX", mul(Arg("sx"), V("MovS"))), chv("NY", mul(Arg("sy"), V("MovS"))), setv("Slip", 1), stop_script()])]), chv("I", 1)])])
STRIDE = 1.95                                                                                                # metres per full step cycle at the station; Reach holds it
define(st, "turn to", ["who", "heading", "rate"], [                                                          # shortest way round
    setv("Turn", sub(mod(add(sub(Arg("heading"), item("PH", Arg("who"))), 540), 360), 180)), replace("PH", Arg("who"), mod(add(item("PH", Arg("who")), mul(V("Turn"), Arg("rate"))), 360))])
define(st, "stride", ["who", "metres", "sound"], [                                                           # walk frames follow the ground covered, so feet never skate
    setv("R", floor(mul(item("PStep", Arg("who")), 2))), replace("PStep", Arg("who"), mod(add(item("PStep", Arg("who")), div(Arg("metres"), V("Reach"))), 1)),
    replace("PPose", Arg("who"), join("w", add(1, mod(rround(mul(item("PStep", Arg("who")), 8)), 8)))),
    if_(and_(eq(Arg("sound"), 1), not_(eq(V("R"), floor(mul(item("PStep", Arg("who")), 2))))), [setv("Foot", add(mod(V("Foot"), 3), 1)), *sfx3(join("step", V("Foot")))])])
REACH_X = lambda: sub(mul(V("Area"), .22), -.2); REACH_Y = lambda: sub(mul(V("Area"), .44), .24)                   # how far to the side he looks for a way round: .42 and .2 at the station, .64 in the street, where a pole or a trunk is as wide as he is
define(st, "walk marcus", [], [
    setv("MovX", 0), setv("MovY", 0),
    *[if_(keyset(*Ct.KEYS[k]), [chv(v, d)]) for v, d, k in (("MovX", 1, Ct.RIGHT), ("MovX", -1, Ct.LEFT), ("MovY", 1, Ct.UP), ("MovY", -1, Ct.DOWN))], ifelse(keyset(*Ct.RUN), [setv("Pace", RUN)], [setv("Pace", SPEED)]),
    if_(ands(eq(V("MovX"), 0), eq(V("MovY"), 0), eq(V("Lead"), 1), gt(mousey(), -205)), [                    # hold the button to walk towards the pointer
        setv("MovX", sub(add(V("CamX"), div(mousex(), V("UX"))), item("PX", 1))), setv("MovY", sub(add(V("CamY"), div(mousey(), V("UY"))), item("PY", 1))),
        if_(lt(add(absv(V("MovX")), absv(V("MovY"))), .35), [setv("MovX", 0), setv("MovY", 0)])]),
    setv("R", sqrt(add(mul(V("MovX"), V("MovX")), mul(V("MovY"), V("MovY"))))), if_(gt(V("R"), 0), [setv("MovX", div(V("MovX"), V("R"))), setv("MovY", div(V("MovY"), V("R")))]),
    setv("Q", mul(.24, V("DT"))), low("Q", 1), ease("VX", mul(V("MovX"), V("Pace")), V("Q")), ease("VY", mul(V("MovY"), V("Pace")), V("Q")),       # a short lean into the first step and out of the last
    if_(eq(V("Aside"), 1), [call("step aside")]), setv("Walk", V("R")),
    setv("NX", item("PX", 1)), setv("NY", item("PY", 1)), setv("S", div(V("DT"), 30)),
    call("can stand", add(V("NX"), mul(V("VX"), V("S"))), V("NY")), ifelse(eq(V("Ok"), 1), [setv("Slip", 0), chv("NX", mul(V("VX"), V("S")))], [
        setv("Slip", 0), if_(ands(eq(V("Aside"), 0), gt(absv(V("MovX")), .5)), [setv("R", 1), if_(lt(V("MovY"), -.3), [setv("R", -1)]), call("slip", mul(V("VX"), V("S")), 0, 0, V("R"), REACH_X())]), if_(eq(V("Slip"), 0), [setv("VX", 0)])]),
    ifelse(eq(V("Slip"), 1), [setv("VY", 0)], [call("can stand", V("NX"), add(V("NY"), mul(V("VY"), V("S")))), ifelse(eq(V("Ok"), 1), [chv("NY", mul(V("VY"), V("S")))], [
        if_(ands(eq(V("Aside"), 0), lt(absv(V("MovX")), .3), gt(absv(V("MovY")), .5)), [call("slip", 0, mul(V("VY"), V("S")), 1, 0, REACH_Y())]), if_(eq(V("Slip"), 0), [setv("VY", 0)])])]),
    setv("Go1", sqrt(add(mul(sub(V("NX"), item("PX", 1)), sub(V("NX"), item("PX", 1))), mul(sub(V("NY"), item("PY", 1)), sub(V("NY"), item("PY", 1)))))), replace("PX", 1, V("NX")), replace("PY", 1, V("NY")),
    if_(gt(V("Walk"), 0), [call("heading of", V("MovX"), V("MovY")), call("turn to", 1, V("Q"), .32)]),
    ifelse(gt(V("Go1"), .012), [call("stride", 1, V("Go1"), 1)], [call("stand", 1)])])
define(st, "heading of", ["dx", "dy"], [ifelse(eq(Arg("dx"), 0), [ifelse(gt(Arg("dy"), 0), [setv("Q", 90)], [setv("Q", 270)])], [setv("Q", mathop("atan", div(Arg("dy"), Arg("dx")))), if_(lt(Arg("dx"), 0), [chv("Q", 180)])]), setv("Q", mod(V("Q"), 360))])
define(st, "stand", ["who"], [ifelse(gt(item("Look", Arg("who")), 2), [replace("PPose", Arg("who"), "s")], [ifelse(lt(mod(add(V("Clock"), mul(Arg("who"), 1.3)), 3.4), 1.6), [replace("PPose", Arg("who"), "s2")], [replace("PPose", Arg("who"), "s1")])])])
# Walt on his way out. He walks round Marcus on the side that has room. Where the two cannot pass (beside the tool trolley, at the top of the
# stairs) he stops and waits, and after a moment Marcus steps over to the train and lets him by. So whatever the player does, Walt gets home.
NARROW = lambda: ands(gt(item("PX", 1), 31.05), lt(item("PX", 1), 33.95))                                    # beside the work lamp there is no room for two, even along the edge
PATIENCE = 2.4; LET_BY = 3.36; PASS = 2.05                                                                               # seconds; where Marcus stands to let him by; the line Walt then takes, clear of Marcus and of everything along the railing
define(st, "step aside", [], [                                                                               # Marcus walks himself: north to the edge, or first away from Walt if Walt is in the way of that
    setv("MovX", 0), setv("MovY", 0), setv("S", sub(LET_BY, item("PY", 1))), if_(gt(V("S"), .02), [low("S", div(V("DT"), 15)), setv("MovY", 1), call("can stand", item("PX", 1), add(item("PY", 1), V("S"))),
        if_(eq(V("Ok"), 0), [setv("MovY", 0), ifelse(and_(lt(item("PX", 1), item("PX", 2)), gt(item("PX", 1), 4.94)), [setv("MovX", -1)], [setv("MovX", 1)]), call("can stand", add(item("PX", 1), mul(V("MovX"), V("S"))), item("PY", 1)), if_(eq(V("Ok"), 0), [setv("MovX", 0), setv("Aside", 2)])])]),
    if_(ands(le(V("S"), .02), NARROW()), [setv("S", div(V("DT"), 15)), setv("MovX", -1), call("can stand", sub(item("PX", 1), V("S")), item("PY", 1)), if_(eq(V("Ok"), 0), [setv("MovX", 0), setv("Aside", 2)])]),                    # and on along the train until the lamp is behind him
    setv("R", add(absv(V("MovX")), V("MovY"))), setv("S", mul(V("S"), div(30, V("DT")))), setv("VX", mul(V("MovX"), V("S"))), setv("VY", mul(V("MovY"), V("S"))),
    if_(eq(V("R"), 0), [call("heading of", sub(item("PX", 2), item("PX", 1)), sub(item("PY", 2), item("PY", 1))), call("turn to", 1, V("Q"), .2)])])
define(st, "walt spot", ["x", "y"], [call("free spot", Arg("x"), Arg("y")), if_(lt(Arg("y"), .8), [setv("Ok", 0)]), if_(and_(lt(Arg("x"), 5.4), lt(absv(sub(Arg("y"), 1.17)), .25)), [setv("Ok", 1)])])      # the stairs are open to him, the slot behind the trolley is not
define(st, "beside Marcus", ["k"], [setv("NX", add(item("PX", 1), mul(BODY_X + .1, cos(add(V("Aim"), mul(Arg("k"), 90)))))), setv("NY", add(item("PY", 1), mul(BODY_Y + .03, sin(add(V("Aim"), mul(Arg("k"), 90)))))),
    call("walt spot", V("NX"), V("NY")), if_(ands(eq(V("Ok"), 1), lt(V("Way"), 3), gt(item("PX", 2), add(item("PX", 1), .6))), [call("walt spot", add(V("NX"), BODY_X), V("NY"))])])      # room there, and room to get there
define(st, "pick side", [], [                                                                                # which side of Marcus has room for him: 1 left of his way, -1 right, 0 neither; the nearer one if both have
    if_(not_(eq(V("Side"), 0)), [call("beside Marcus", V("Side")), if_(eq(V("Ok"), 1), [stop_script()])]),
    setv("Side", 0), setv("Best", 99), *[a for k in (1, -1) for a in (call("beside Marcus", k),
        setv("R", add(sq(sub(V("NX"), item("PX", 2))), sq(sub(V("NY"), item("PY", 2))))), if_(and_(eq(V("Ok"), 1), lt(V("R"), V("Best"))), [setv("Best", V("R")), setv("Side", k)]))]])
define(st, "find way", [], [                                                                                 # the heading nearest to Aim that is clear for the next step and two longer ones: Aim itself, then a little to either side, then more; in a tight spot the same again for his next two steps alone
    setv("I", 0), repeat(26, [setv("Walk", mul(mod(V("I"), 13), 7.5)), if_(gt(mod(V("Walk"), 15), 0), [setv("Walk", sub(-7.5, V("Walk")))]), setv("Walk", add(V("Aim"), mul(V("Walk"), V("Side")))),
        ifelse(lt(V("I"), 13), [setv("R", .4)], [setv("R", V("S"))]), setv("Best", 1), *[a for d in (lambda: V("S"), lambda: V("R"), lambda: mul(2, V("R"))) for a in (setv("NX", add(item("PX", 2), mul(d(), cos(V("Walk"))))), setv("NY", add(item("PY", 2), mul(d(), sin(V("Walk"))))), call("walt spot", V("NX"), V("NY")), call("gap to", 1, V("NX"), V("NY")), if_(or_(eq(V("Ok"), 0), lt(V("Gap"), add(1, div(V("R"), 13)))), [setv("Best", 0)]))],
        if_(eq(V("Best"), 1), [stop_script()]), chv("I", 1)]), setv("Walk", "")])
define(st, "walk walt", [], [if_(and_(gt(V("Way"), 0), le(V("Way"), len(WALT_WAY))), [
    if_(ors(ands(eq(V("Way"), 1), lt(item("PX", 2), 32.1), gt(item("PY", 2), 1.98)), ands(eq(V("Way"), 2), lt(item("PX", 2), 6.95)), ands(gt(V("Way"), 2), lt(item("PX", 2), add(item("WayX", V("Way")), .15)), lt(absv(sub(item("PY", 2), item("WayY", V("Way")))), .2))), [chv("Way", 1), if_(gt(V("Way"), len(WALT_WAY)), [replace("PGh", 2, 100), setv("Aside", 0), stop_script()])]),
    setv("MovX", sub(item("WayX", V("Way")), item("PX", 2))), if_(eq(V("Way"), 2), [setv("MovX", -1.2)]), setv("MovY", sub(item("WayY", V("Way")), item("PY", 2))), call("heading of", V("MovX"), V("MovY")), setv("Aim", V("Q")), setv("Walk", V("Aim")), setv("S", mul(1.95, div(V("DT"), 30))),
    # is Marcus in the way?  before the stairs that means close ahead; from there on, anywhere near the top of them
    call("gap to", 1, item("PX", 2), item("PY", 2)), setv("Met", 0),
    ifelse(gt(V("Way"), 2), [if_(and_(gt(item("PX", 2), 4.9), lt(V("Gap"), 7)), [setv("Met", 1)])], [if_(and_(lt(V("Gap"), 5), lt(item("PX", 1), add(item("PX", 2), .4))), [setv("Met", 1)])]),
    ifelse(eq(V("Met"), 1), [chv("Wait", div(V("DT"), 60)), call("pick side"),
            if_(and_(lt(V("Way"), 3), not_(eq(V("Side"), 0))), [call("heading of", -1.2, sub(sub(item("PY", 1), mul(V("Side"), BODY_Y + .025)), item("PY", 2))), setv("Aim", V("Q"))]),       # line up with the gap he will go through
            ifelse(ands(gt(V("Way"), 2), lt(item("PX", 1), 6.1), lt(item("PY", 1), 2.6)), [setv("Walk", "")], [call("find way"), if_(and_(lt(V("Way"), 3), not_(eq(V("Walk"), ""))), [
                ifelse(and_(not_(eq(V("Went"), "")), lt(cos(sub(V("Walk"), V("Went"))), -.7)), [setv("Walk", "")], [setv("Went", V("Walk"))])])])],      # having to turn back means there is no way: he stands and waits rather than pacing about
        [setv("Went", ""), setv("Side", 0), if_(lt(V("Way"), 3), [setv("Side", -1), call("find way"), setv("Side", 0)])]),
    if_(gt(V("Aside"), 0), [ifelse(or_(lt(item("PY", 1), LET_BY - .03), NARROW()), [setv("Walk", "")], [if_(lt(V("Way"), 3), [setv("MovY", sub(PASS, item("PY", 2))), if_(and_(gt(item("PX", 2), 31.95), lt(item("PX", 2), 33.1)), [setv("MovY", sub(2.47, item("PY", 2)))]), if_(gt(absv(V("MovY")), .02), [low("S", absv(V("MovY")))]), call("heading of", mul(-1.2, lt(absv(V("MovY")), .02)), V("MovY")), setv("Walk", V("Q"))])]), if_(eq(V("Aside"), 2), [ifelse(and_(lt(absv(sub(item("PX", 2), item("PX", 1))), .9), lt(item("PY", 2), item("PY", 1))), [setv("Walk", 270)], [setv("Walk", 0)]), setv("Aside", 1)])]),       # Marcus has no room to step aside: back off a little, the way he came, or towards the railing if he stands right behind Marcus
    if_(and_(gt(V("Wait"), PATIENCE), and_(eq(V("Aside"), 0), scene("w"))), [setv("Aside", 1)]),
    setv("Ok", 0), if_(not_(eq(V("Walk"), "")), [if_(eq(V("Way"), len(WALT_WAY)), [setv("S", mul(V("S"), .6))]),
        setv("NX", add(item("PX", 2), mul(V("S"), cos(V("Walk"))))), setv("NY", add(item("PY", 2), mul(V("S"), sin(V("Walk"))))), call("gap to", 1, item("PX", 2), item("PY", 2)), setv("R", V("Gap")), call("gap to", 1, V("NX"), V("NY")),
        call("walt spot", V("NX"), V("NY")), if_(and_(lt(V("Gap"), 1), lt(V("Gap"), V("R"))), [setv("Ok", 0)])]),
    ifelse(eq(V("Ok"), 1), [replace("PX", 2, V("NX")), replace("PY", 2, V("NY")), call("turn to", 2, V("Walk"), .16), call("stride", 2, V("S"), 0),
        if_(eq(V("Way"), len(WALT_WAY)), [replace("PGh", 2, mul(100, sub(1, div(sub(item("PX", 2), 1.6), 2.9)))), if_(lt(item("PGh", 2), 0), [replace("PGh", 2, 0)])]),
        if_(eq(V("Met"), 0), [setv("Wait", 0), call("gap to", 1, item("PX", 2), item("PY", 2)), if_(ors(gt(V("Gap"), 5), lt(item("PX", 2), sub(item("PX", 1), 1.1)), lt(item("PX", 2), 4.9)), [setv("Aside", 0)])])],      # past him: the player has his legs back
        [call("stand", 2), chv("Wait", div(V("DT"), 30))])])])
# light on a person: every lamp adds its share, and the sum of the directions away from the lamps lays the shadow
define(st, "light", ["who"], [setv("R", .55), setv("NX", 0), setv("NY", 0), setv("I", 1),
    repeat(len(Sn.LAMPS), [setv("MovX", sub(item("PX", Arg("who")), item("LampX", V("I")))), setv("MovY", sub(item("PY", Arg("who")), item("LampY", V("I")))),
        setv("S", add(mul(V("MovX"), V("MovX")), mul(V("MovY"), V("MovY")))), setv("Q", div(item("LampS", V("I")), add(1, div(V("S"), 3.4)))), if_(eq(V("I"), FAILING), [setv("Q", mul(V("Q"), V("Bulb")))]),
        chv("R", mul(V("Q"), .82)), setv("Q", div(V("Q"), sqrt(add(V("S"), .5)))), chv("NX", mul(V("MovX"), V("Q"))), chv("NY", mul(V("MovY"), V("Q"))), chv("I", 1)]),
    low("R", 1), replace("PL", Arg("who"), add(item("PL", Arg("who")), mul(sub(V("R"), item("PL", Arg("who"))), .3))), replace("PSx", Arg("who"), V("NX")), replace("PSy", Arg("who"), V("NY"))])

# ================ the camera ================
define(st, "camera", ["rate"], [setv("NX", V("CamX")), setv("NY", V("CamY")),
    setv("Q", item("PX", 1)), if_(full_motion(), [chv("Q", mul(V("VX"), .55))]), if_(scene("d"), [setv("Q", 35)]), if_(scene("b"), [setv("Q", 14.8)]),
    high("Q", Sn.CAM_X[0]), low("Q", Sn.CAM_X[1]), ease("CamX", V("Q"), Arg("rate")),
    setv("Q", add(Sn.CAM_Y[0], mul(sub(item("PY", 1), Sn.WALK[2]), (Sn.CAM_Y[1] - Sn.CAM_Y[0]) / (Sn.WALK[3] - Sn.WALK[2])))), ease("CamY", V("Q"), Arg("rate")), call("scrolled")])
define(st, "scrolled", [], [chv("ScrX", mul(sub(V("CamX"), V("NX")), V("UX"))), chv("ScrY", mul(sub(V("CamY"), V("NY")), V("UY")))])                                  # NX, NY: where the camera was

# ================ the street: cars follow lanes, keep their distance and stop at the light ================
# start x, y, direction, heading, length, where a nose stops (just behind the painted line), where a tail has left the crossing. All start and end out of sight, headlights included
LANE = [(-15.5, -5.05, 1, 0, 90, 70.5, 51.2, 62.2), (61.5, -2.3, -1, 0, 270, 71, 10.6, 21.7), (45.1, -19, 0, 1, 0, 34, 9, 18.3), (41.4, 21.5, 0, -1, 180, 34.5, 19, 28.2)]
for i, n in enumerate(("LnX", "LnY", "LnDX", "LnDY", "LnH", "LnEnd", "LnStop", "LnClear")): lst(n, [l[i] for l in LANE])
assert [(l[0] if l[2] == 0 else l[1], l[4]) for l in LANE] == Sn.LANES
for l, line in zip(LANE, Sn.STOP): assert .3 < (line - (l[0] + l[2] * l[6] if l[2] else l[1] + l[3] * l[6])) * (l[2] + l[3]) - .2 < .7     # noses stop just short of the paint
MODELS = ["suv", "crossover", "sedan", "sedan2", "hauler", "muscle", "wedge"]; LEN_ = [4.94, 4.72, 4.84, 4.84, 8.30, 4.80, 4.86]
MIX = [1] * 8 + [2] * 7 + [3] * 5 + [4] * 5 + [5] * 2 + [6] * 2 + [7]                                        # SUV and crossover common, the supercar rare
lst("Mix", MIX); lst("ModelLen", LEN_); lst("ModelKind", [1, 2, 3, 3, 4, 5, 6]); lst("LnLast", [0] * 4); lst("LnGone", [0] * 4); lst("ModelV", [10.5, 10.5, 9.5, 9, 8, 12, 13.5])
for n in ("CLane", "CPos", "CV", "CWant", "CModel", "CBrake", "CWait"): lst(n, [0] * CARS)
# Sig: 1 avenue green, 2 avenue yellow, 3 all red, 4 cross street green, 5 cross street yellow, 6 all red. The cars, the lamps and their glow all read this one number.
lst("SigLen", [10, 2.4, 1.2, 7, 2.4, 1.2])
define(st, "signals", [], [
    setv("InBox", 0), setv("I", 1), repeat(CARS, [if_(gt(item("CLane", V("I")), 0), [setv("Q", div(item("ModelLen", item("CModel", V("I"))), 2)),
        if_(and_(gt(add(item("CPos", V("I")), V("Q")), add(item("LnStop", item("CLane", V("I"))), .05)), lt(sub(item("CPos", V("I")), V("Q")), item("LnClear", item("CLane", V("I"))))), [chv("InBox", 1)])]), chv("I", 1)]),
    chv("SigT", div(V("DT"), 30)), if_(and_(gt(V("SigT"), item("SigLen", V("Sig"))), or_(gt(mod(V("Sig"), 3), 0), eq(V("InBox"), 0))), [setv("Sig", add(mod(V("Sig"), 6), 1)), setv("SigT", 0)])])      # all red lasts until the crossing is empty
my = lambda l: item(l, Arg("i"))
define(st, "drive", ["i"], [
    ifelse(eq(my("CLane"), 0), [
        replace("CWait", Arg("i"), sub(my("CWait"), div(V("DT"), 30))),
        # the next car: never the kind that went before it in this lane, nor one that is coming the other way or was the last to do so. So nobody beside the road sees the same model pass twice in a row
        if_(lt(my("CWait"), 0), [setv("Q", item("Mix", rnd(1, len(MIX)))), setv("R", add(1, mod(rnd(0, 5), 4))), setv("S", item("ModelKind", V("Q"))), setv("Ok", 1), setv("I", 1),
            setv("Walk", add(sub(V("R"), 1), mul(2, mod(V("R"), 2)))), if_(or_(eq(item("LnLast", V("R")), V("S")), eq(item("LnGone", V("Walk")), V("S"))), [setv("Ok", 0)]),
            repeat(CARS, [if_(gt(item("CLane", V("I")), 0), [if_(and_(eq(item("CLane", V("I")), V("R")), lt(item("CPos", V("I")), 15)), [setv("Ok", 0)]),
                if_(and_(eq(item("ModelKind", item("CModel", V("I"))), V("S")), or_(gt(V("S"), 3), eq(item("CLane", V("I")), V("Walk")))), [setv("Ok", 0)])]), chv("I", 1)]),
            ifelse(eq(V("Ok"), 1), [replace("LnLast", V("R"), V("S")), replace("CLane", Arg("i"), V("R")), replace("CPos", Arg("i"), 0), replace("CModel", Arg("i"), V("Q")), replace("CWant", Arg("i"), mul(item("ModelV", V("Q")), div(rnd(85, 115), 100))), replace("CV", Arg("i"), my("CWant"))], [replace("CWait", Arg("i"), .2)])])],
    [   setv("R", 99), setv("I", 1), setv("Q", div(item("ModelLen", my("CModel")), 2)),
        repeat(CARS, [if_(and_(eq(item("CLane", V("I")), my("CLane")), gt(item("CPos", V("I")), my("CPos"))), [
            setv("S", sub(sub(sub(item("CPos", V("I")), my("CPos")), V("Q")), div(item("ModelLen", item("CModel", V("I"))), 2))), if_(lt(V("S"), V("R")), [setv("R", V("S"))])]), chv("I", 1)]),
        setv("Room", sub(V("R"), .8)), setv("R", mul(sub(V("R"), 1.6), .75)), low("R", my("CWant")), high("R", 0),
        # the light: red holds everybody who has not crossed the line, yellow everybody who can still stop
        setv("S", sub(sub(item("LnStop", my("CLane")), my("CPos")), V("Q"))), setv("I", V("Sig")), if_(gt(my("CLane"), 2), [setv("I", add(mod(add(V("Sig"), 2), 6), 1))]),
        if_(and_(gt(V("S"), -.05), or_(gt(V("I"), 2), and_(eq(V("I"), 2), lt(mul(my("CV"), my("CV")), mul(10, V("S")))))), [
            high("S", 0), low("Room", V("S")), low("R", mul(V("S"), 2.2)), low("R", sqrt(mul(V("S"), 8)))]),
        setv("S", sub(V("R"), my("CV"))), setv("Q", div(V("DT"), 30)),
        ifelse(lt(V("S"), -.6), [replace("CBrake", Arg("i"), 1)], [if_(gt(V("S"), -.05), [ifelse(lt(my("CV"), .3), [replace("CBrake", Arg("i"), 1)], [replace("CBrake", Arg("i"), 0)])])]),
        low("S", mul(2.6, V("Q"))), high("S", mul(-9, V("Q"))), replace("CV", Arg("i"), add(my("CV"), V("S"))),
        setv("S", mul(my("CV"), V("Q"))), low("S", V("Room")), high("S", 0), replace("CPos", Arg("i"), add(my("CPos"), V("S"))),                               # whatever the speed says, never through a bumper or over the line
        if_(gt(my("CPos"), item("LnEnd", my("CLane"))), [replace("LnGone", my("CLane"), item("ModelKind", my("CModel"))), replace("CLane", Arg("i"), 0), replace("CModel", Arg("i"), 0), replace("CWait", Arg("i"), div(rnd(1, 15), 10))])])])

# ================ what each scene does with the keys, the pointer and time ================
done_talking = [setv("Way", 1), setv("Word", ""), setv("Quiet", 0), call("objective", 1), *to_scene("w")]
define(st, "scene title", [], [
    setv("Q", sub(1, div(V("IT"), 1.6))), high("Q", 0), volume(mul(mul(item("Settings", MUSIC), 7), V("Q"))),                # the menu's music makes way for the street
    # the whole map passes behind the closed title card once, so nothing has to load later in view
    ifelse(lt(V("Warm"), 40), [chv("Warm", 1), setv("CamX", add(10.7, mul(floor(div(V("Warm"), 8)), 6.2))), if_(eq(V("Warm"), 40), [setv("CamX", 35), setv("Hint", "keys_title")])],
        [if_(or_(press(), or_(eq(V("Act"), 6), gt(V("IT"), 6))), [*to_scene("d"), setv("Hint", ""), setv("Line", 0), volume(0)])])])
define(st, "scene talk", [], [
    ease("Black", 100, .10), call("stand", 1), call("stand", 2),
    if_(gt(V("Black"), 70), [setv("Card", "")]),
    ifelse(eq(V("Line"), 0), [if_(gt(V("IT"), 1.3), [setv("Line", 1), setv("Hint", "keys_talk")])],
        [if_(press(), [chv("Line", 1)])]), if_(eq(V("Act"), 6), [setv("Line", len(Wd.TALK) + 1)]),
    ifelse(gt(V("Line"), len(Wd.TALK)), done_talking, [if_(gt(V("Line"), 0), [setv("Word", join("talk", V("Line"))), if_(eq(item("TalkShrug", V("Line")), 1), [replace("PPose", 2, "g1")])])])])
STAIRS = (4.95, 1.17)                                                                                       # where he stands to go down
define(st, "find near", [], [setv("Near", 0),
    if_(eq(V("Fixed"), 1), [if_(ands(gt(item("PGh", 2), 97), lt(add(absv(sub(item("PX", 1), STAIRS[0])), absv(sub(item("PY", 1), STAIRS[1]))), 1.5)), [setv("Near", 7), setv("AskX", STAIRS[0]), setv("AskY", STAIRS[1])]), stop_script()]),      # nothing is left to look at; Walt goes down first
    setv("AskY", 4.02), setv("R", 1.15), setv("I", 1), repeat(len(Sn.SPOTS), [setv("S", add(absv(sub(item("PX", 1), item("SpotX", V("I")))), mul(.6, sub(3.38, item("PY", 1))))), if_(lt(V("S"), V("R")), [setv("R", V("S")), setv("Near", V("I")), setv("AskX", item("SpotX", V("I")))]), chv("I", 1)])])
define(st, "scene walk", [], [if_(eq(V("Area"), 2), [call("street walk"), stop_script()]),
    ease("Black", 100, .10), call("walk marcus"), call("find near"), chv("Quiet", div(V("DT"), 30)),
    call("say timer"), if_(ands(gt(V("Quiet"), 45), lt(V("Obj"), 3), eq(V("Near"), 0)), [setv("Quiet", 0), setv("Word", "nudge"), setv("SayT", 4.5)]),
    # a click on the mark itself, or on the prompt over it, looks; a click anywhere else is walking
    if_(and_(gt(V("Near"), 0), eq(V("Tap"), 1)), [call("tap on it")]),
    if_(ands(eq(V("Near"), 7), eq(V("Act"), Ct.USE)), [setv("Hint", ""), *to_scene("s"), stop_script()]),
    if_(and_(gt(V("Near"), 0), eq(V("Act"), Ct.USE)), [setv("VX", 0), setv("VY", 0), setv("Quiet", 0), setv("Found", V("Near")), setv("Word", ""), setv("SayT", 0), setv("Hint", ""), *sfx3("latch"), *to_scene("i")]),
    if_(eq(V("Act"), Ct.BACK), [call("pause key")])])
define(st, "tap on it", [], [setv("R", sub(add(V("CamY"), div(mousey(), V("UY"))), V("AskY"))), if_(ands(lt(absv(sub(add(V("CamX"), div(mousex(), V("UX"))), V("AskX"))), 1.4), gt(V("R"), -.62), lt(V("R"), 1.3)), [setv("Act", Ct.USE)])])
define(st, "scene look", [], [
    call("turn to", 1, 90, .3), ifelse(lt(mod(V("IT"), .7), .35), [replace("PPose", 1, "r1")], [replace("PPose", 1, "r2")]),
    if_(gt(V("IT"), .8), [ifelse(eq(V("Found"), Sn.FAULT), [if_(eq(item("Checked", Sn.FAULT), 0), [setv("Word", join("find", Sn.FAULT)), setv("SayT", 3.2)]), replace("Checked", Sn.FAULT, 1), call("objective", 4), bcast("Open Box"), *to_scene("p")],
        [if_(eq(item("Checked", V("Found")), 0), [replace("Checked", V("Found"), 1), *[if_(eq(V("Found"), i), sfx3(n)) for i, n in ((1, "carrier"), (2, "relay"), (3, "relay"), (4, "lift"))]]),
         replace("PPose", 1, "s2"), setv("Word", join("find", V("Found"))), setv("Hint", "keys_find"), if_(or_(press(), eq(V("Act"), 6)), [setv("Word", ""), setv("ObjT", 0), *to_scene("w")])])])])

# ---- the junction box
ROWY = [sy(r) for r in Sn.BOX_ROWS]
lst("RowY", ROWY); lst("LooseX", [sx(l[0]) for l in Ai.LOOSE]); lst("LooseY", [sy(r + l[1]) for r, l in zip(Sn.BOX_ROWS, Ai.LOOSE)])
AX_, BX_ = sx(Ai.START), sx(Ai.END)
define(st, "next loose", ["step"], [repeat(4, [setv("Wire", add(mod(add(sub(V("Wire"), 1), Arg("step")), 4), 1)), if_(eq(item("WireDone", V("Wire")), 0), [stop_script()])])])
define(st, "connect", ["row"], [ifelse(eq(item("PostOf", V("Wire")), Arg("row")),
    [replace("WireDone", V("Wire"), 1), setv("Hold", ""), chv("Left", -1), *sfx3("clip"), ifelse(eq(V("Left"), 0), [setv("IT", 0), setv("Hint", ""), setv("Obj", 0)], [call("next loose", 1)])],
    [setv("BadRow", Arg("row")), setv("BadT", 14), setv("Hold", "b"), *sfx3("fizz")])])                       # wrong post: its lamp blinks red, the wire springs back, nothing is lost
define(st, "scene box", [], [
    if_(gt(V("BadT"), 0), [chv("BadT", mul(-1, V("DT")))]), if_(not_(eq(V("Hold"), "")), [setv("SayT", 0), setv("Word", "")]), call("say timer"),
    if_(eq(V("Left"), 0), [if_(gt(V("IT"), .5), [if_(eq(V("Fixed"), 0), [setv("Fixed", 1), *sfx3("relay")])]), if_(gt(V("IT"), 1.5), [bcast("Close Box"), setv("Word", ""), *to_scene("b")]), stop_script()]),
    if_(eq(V("Word"), ""), [setv("Hint", "keys_box")]),                                                       # once he has said his piece there is room for the prompts
    if_(eq(V("Hold"), "b"), [ease("EndX", item("LooseX", V("Wire")), .34), ease("EndY", item("LooseY", V("Wire")), .34), if_(lt(add(absv(sub(V("EndX"), item("LooseX", V("Wire")))), absv(sub(V("EndY"), item("LooseY", V("Wire"))))), 3), [setv("Hold", "")])]),
    # pointer: take hold anywhere along a loose wire, let go near a post
    if_(and_(eq(V("Tap"), 1), eq(V("Hold"), "")), [setv("I", 1), repeat(4, [
        if_(ands(eq(item("WireDone", V("I")), 0), gt(mousex(), AX_ - 30), lt(mousex(), add(item("LooseX", V("I")), 34)), lt(absv(sub(mousey(), sub(item("RowY", V("I")), 15))), 36)), [setv("Wire", V("I")), setv("Hold", "m"), setv("EndX", mousex()), setv("EndY", mousey()), *sfx3("lift")]), chv("I", 1)])]),
    if_(eq(V("Hold"), "m"), [ease("EndX", mousex(), .7), ease("EndY", mousey(), .7), high("EndX", AX_ + 40), low("EndX", BX_ + 6), high("EndY", sy(436)), low("EndY", sy(92)),
        if_(not_(mousedown()), [ifelse(gt(V("EndX"), BX_ - 58), [setv("I", 1), setv("Q", 0), repeat(4, [if_(lt(absv(sub(V("EndY"), item("RowY", V("I")))), 37), [setv("Q", V("I"))]), chv("I", 1)]), ifelse(gt(V("Q"), 0), [call("connect", V("Q"))], [setv("Hold", "b")])], [setv("Hold", "b"), *sfx3("lift")])])]),
    # keys: up and down choose, Enter picks up and connects, Esc puts back or leaves
    if_(eq(V("Hold"), ""), [if_(or_(eq(V("Act"), 1), eq(V("Act"), 3)), [call("next loose", sub(V("Act"), 2)), *sfx3("lift")]),
        if_(press(), [setv("Hold", "k"), setv("Post", V("Wire")), setv("EndX", item("LooseX", V("Wire"))), setv("EndY", item("LooseY", V("Wire"))), setv("Act", 0), *sfx3("lift")]),
        if_(eq(V("Act"), 6), [bcast("Close Box"), setv("Word", ""), setv("SayT", 0), call("objective", 3), *to_scene("w")])]),
    if_(eq(V("Hold"), "k"), [if_(eq(V("Act"), 1), [setv("Post", add(mod(add(V("Post"), 2), 4), 1))]), if_(eq(V("Act"), 3), [setv("Post", add(mod(V("Post"), 4), 1))]),
        ease("EndX", BX_ - 46, .35), ease("EndY", sub(item("RowY", V("Post")), 6), .35), if_(press(), [call("connect", V("Post"))]), if_(eq(V("Act"), 6), [setv("Hold", "b")])])])

# ---- the line comes back: a relay, the dark call lamps one by one, the car's own lights, a chime out of the old speakers
define(st, "scene back", [], [
    call("stand", 1), if_(gt(V("IT"), .5), [call("turn to", 1, 100, .06)]),
    *[if_(and_(gt(V("IT"), t), eq(V("Awake"), k)), [setv("Awake", k + 1), *sfx3(n)]) for k, (t, n) in enumerate(((1.1, "relay"), (1.6, "relay"), (2.1, "relay"), (3.0, "latch"), (4.4, "carrier"), (5.4, "chime")))],
    if_(gt(V("Awake"), 3), [ifelse(lt(V("IT"), 3.35), [setv("LitG", item("LitStep", floor(mul(sub(V("IT"), 2.95), 20))))], [ease("LitG", 0, .12)])]),
    if_(and_(gt(V("IT"), 7.6), lt(V("IT"), 10.6)), [setv("Word", "after")]), if_(gt(V("IT"), 10.6), [setv("Word", "")]),
    if_(gt(V("IT"), 11.2), [replace("MarkX", 1, STAIRS[0]), replace("MarkY", 1, STAIRS[1]), replace("DotX", 1, on_x(STAIRS[0])), replace("DotY", 1, on_y(STAIRS[1])), call("objective", 5), *to_scene("w")])])
define(st, "scene end", [], [if_(or_(press(), eq(V("Act"), 6)), [call("leave intro")])])
define(st, "leave intro", [], [*sfx("back"), setv("Paused", 0), setv("Card", ""), setv("Hint", ""), setv("Word", ""), *to_scene("z")])
define(st, "scene leave", [], [ease("Black", 0, .3), if_(gt(V("IT"), .45), [setv("Black", 0), setv("IS", ""), *go("s")])])
define(st, "intro tick", [], [if_(not_(eq(V("IS"), "")), [
    setv("DT", mul(30, sub(timer(), V("NowT")))), setv("NowT", timer()), high("DT", .5), low("DT", 3), setv("T", div(V("DT"), 30)),         # frames of 1/30 s since the last one: a slow machine drops frames, not speed
    ifelse(mousedown(), [setv("Tap", sub(1, V("TapWas"))), setv("TapWas", 1)], [setv("Tap", 0), setv("TapWas", 0)]),
    if_(eq(V("Tap"), 1), [call("click prompt"), if_(ands(scene("d", "i", "t", "c", "q"), eq(V("Act"), 0)), [setv("Act", Ct.OK)])]),
    ifelse(eq(V("TapWas"), 0), [setv("Lead", 0)], [if_(ands(eq(V("Tap"), 1), scene("w", "v"), eq(V("Paused"), 0)), [setv("Lead", 1)])]),       # only a press that began while walking leads him, and not one on the Pause prompt
    *([
        chv("IT", div(V("DT"), 30)), chv("Clock", div(V("DT"), 30)),
        *chain([(s, [call("scene " + n)]) for s, n in (("t", "title"), ("d", "talk"), ("w", "walk"), ("i", "look"), ("p", "box"), ("b", "back"), ("s", "stairs"), ("v", "drive"), ("g", "door"), ("c", "talk it out"), ("q", "paper"), ("x", "end"), ("z", "leave"))], "IS"),
        if_(eq(V("Area"), 2), [call("street tick"), stop_script()]),
        if_(not_(scene("t", "z")), [call("camera", .085)]), if_(scene("w", "i", "b", "s"), [call("walk walt")]), call("hud"),
        # the failing lamp: long steady stretches, then a stutter
        ifelse(full_motion(), [ifelse(lt(mod(V("Clock"), 7.3), .9), [if_(eq(rnd(1, 3), 1), [setv("Bulb", item("BulbStep", rnd(1, 4)))])], [setv("Bulb", 1)])], [setv("Bulb", 1)]),
        setv("Q", 0), if_(and_(gt(item("PX", 1), Sn.CANOPY[0] - 1.6), lt(item("PX", 1), Sn.CANOPY[1] + 2.2)), [setv("Q", 88)]), if_(scene("b"), [setv("Q", 88)]), ease("RoofG", V("Q"), .14),
        call("light", 1), call("light", 2), call("signals"), setv("Turn", 1), repeat(CARS, [call("drive", V("Turn")), chv("Turn", 1)])])])])
st.var("NowT", 0); lst("LitStep", [30, 85, 95, 40, 20, 80, 60, 30]); lst("BulbStep", [0, .35, 1, .7])
define(st, "shuffle posts", [], [setv("Q", 0), until(not_(eq(V("Q"), 0)), [                                  # any order except the one that is already straight across
    setv("I", 4), repeat(3, [setv("R", rnd(1, V("I"))), setv("S", item("WireAt", V("I"))), replace("WireAt", V("I"), item("WireAt", V("R"))), replace("WireAt", V("R"), V("S")), chv("I", -1)]),
    setv("I", 1), setv("S", 0), repeat(4, [replace("PostOf", item("WireAt", V("I")), V("I")), if_(eq(item("WireAt", V("I")), V("I")), [chv("S", 1)]), chv("I", 1)]), if_(lt(V("S"), 2), [setv("Q", 1)])])])
define(st, "begin intro", [], [
    *[setv(n, v) for n, v in (("IT", 0), ("Clock", 0), ("Paused", 0), ("VX", 0), ("VY", 0), ("Line", 0), ("Near", 0), ("Found", 0), ("Quiet", 0), ("Way", 0), ("Bulb", 1), ("RoofG", 0), ("Awake", 0), ("Fixed", 0), ("LitG", 100), ("Warm", 0),
        ("CamX", 10.7), ("CamY", 1.3), ("Word", ""), ("Hint", ""), ("Black", 0), ("Card", "title"), ("Hold", ""), ("Left", 4), ("BadT", 0), ("Wire", 1), ("TapWas", 1), ("Area", 1), ("UX", PX), ("UY", PY), ("Zm", 1), ("Reach", STRIDE))],
    replace("MarkX", 1, Sn.SPOTS[0][0]), replace("MarkY", 1, 4.02), replace("DotX", 1, on_x(Sn.SPOTS[0][0])), replace("DotY", 1, on_y(Sn.SPOTS[0][1])), *[a for i, n in enumerate(WHO[:2], 1) for a in (replace("Name", i, n), replace("Look", i, 0))],
    *[replace(l, i + 1, v) for l, vs in HOME.items() for i, v in enumerate(vs)], setv("I", 1), repeat(len(Sn.SPOTS), [replace("Checked", V("I"), 0), chv("I", 1)]), setv("I", 1), repeat(4, [replace("WireDone", V("I"), 0), chv("I", 1)]), call("shuffle posts"),
    setv("I", 1), repeat(CARS, [replace("CLane", V("I"), 0), replace("CModel", V("I"), 0), replace("CWait", V("I"), mul(V("I"), .8)), chv("I", 1)]),
    *[a for i, (lane, pos, model, v) in enumerate(((4, 16.53, 1, 0), (1, 32, 2, 9)), 1) for a in (replace("CLane", i, lane), replace("CPos", i, pos), replace("CModel", i, model), replace("CWant", i, 9), replace("CV", i, v))],         # one waiting at the light, one driving up
    *[replace(l, i, v) for l, vs in (("LnGone", (0, 0, 0, 0)), ("LnLast", (2, 0, 0, 1))) for i, v in enumerate(vs, 1)], *[setv(n, v) for n, v in (("Sig", 1), ("SigT", 0), ("Side", 0), ("Wait", 0), ("Aside", 0), ("Went", ""))],
    call("begin hud"), setv("NowT", timer()), setv("IS", "t")])
st.script([recv("Start Intro"), call("begin intro")])
st.script([recv("Page In"), if_(eq(V("Page"), "s"), [bcast("Apply Settings")])])                             # brings the menu music back up

# ================ sprites ================
def actor_sprite(name, n, make, loop, extra=(), start="Start Intro", station=False):
    """a sprite whose clones live only while the game runs: made on Start Intro (Start Street for what only the street has), removed when the page
    changes; station=True: also when he goes down the stairs"""
    t = sprite(name); t.var("K", 0); t.rotate = True; make(t)
    define(t, "make " + name.lower(), [], [setv("K", 1), repeat(n, [clone(), chv("K", 1)]), setv("K", 0)])
    t.script([flag(), hide(), setv("K", 0)])
    t.script([recv(start), call("make " + name.lower())])
    for m in ("Page Out", *(["Leave Station"] if station else [])): t.script([recv(m), if_(gt(V("K"), 0), [delclone()])])
    t.script([clone_start(), *extra, forever(loop)]); return t
def place(name): w, h, x, y = Ai.INDEX[name]; return name, w, h, x, y
def tile_costumes(t, names):
    for n in names: w, h = Ai.INDEX[n][:2]; t.costume(n, Ai.picture(n, w, h), w / 2, h / 2)
    lst(t.name + "X", [Ai.INDEX[n][2] for n in names]); lst(t.name + "Y", [Ai.INDEX[n][3] for n in names]); lst(t.name + "W", [Ai.INDEX[n][0] / 2 * Sn.ZOOM + SCR_HW for n in names])
def put_tile(name, kx, ky, more=()):
    """show the tile where the camera sees it, hide it when it is off the side"""
    return [setv("X", mul(sub(item(name + "X", V("K")), V("CamX")), kx)), ifelse(lt(absv(V("X")), item(name + "W", V("K"))), [gotoxy(V("X"), mul(sub(item(name + "Y", V("K")), V("CamY")), ky)), *more, show()], [hide()])]
ZM = Sn.ZOOM * 100
numbered = lambda p: ["%s_%d" % (p, i) for i in range(1, 40) if "%s_%d" % (p, i) in Ai.INDEX]

# ---- street below, scrolling at 80 percent
ST_ = numbered("street"); s_ = actor_sprite("Street", len(ST_), lambda t: (t.var("X", 0), tile_costumes(t, ST_)), put_tile("Street", PS, PS), [costume(V("K")), setsize(ZM)], station=True)

# ---- cars: 1-7 what each throws on the road, 8-14 the car itself, 15 the signal mast over the crossing
def car_art(t):
    [t.var(n, 0) for n in ("X", "Y", "C", "L", "D")]
    for i, m in enumerate(MODELS, 1): w, h = (v / 2 for v in Ai.size_of("car_" + m)); t.costume("car%d" % i, Ai.picture("car_" + m, w, h), w / 2, h / 2)
    for n in ("beam00", "beam01", "beam10", "beam11"): w, h, cx, cy = Ai.INDEX[n]; t.costume(n, Ai.picture(n, w, h), cx, cy)                 # hauler or not, braking or not
    for i in range(1, 6): w, h = Ai.INDEX["signal%d" % i][:2]; t.costume("signal%d" % i, Ai.picture("signal%d" % i, w, h), w / 2, h / 2)       # each picture holds the lamps, the lit ones and their glow
    define(t, "light car", [], lit_by_street)                                      # a loop, so it has to run inside one frame
lst("SLampX", [l[0] for l in Sn.STREET_LAMPS]); lst("SLampY", [l[1] + (2.6 if l[1] < 3 else -1.6) for l in Sn.STREET_LAMPS]); lst("ModelBig", [1 if l > 6 else 0 for l in LEN_])
SIGNAL = CARS * 2 + 1
is_body = lambda: gt(V("K"), CARS)
CAR_SIZE = 100 * D.PPM / Ai.PPS                                                                                # the same cars drive in the street, where a metre is drawn a little smaller
place_car = [ifelse(eq(V("Area"), 2), [gotoxy(mul(sub(item("CX", V("C")), V("CamX")), V("UX")), mul(sub(item("CY", V("C")), V("CamY")), V("UY"))), point(item("CH", V("C"))), setsize(mul(CAR_SIZE, V("Zm")))], [setv("X", add(item("LnX", V("L")), mul(item("LnDX", V("L")), item("CPos", V("C"))))), setv("Y", add(item("LnY", V("L")), mul(item("LnDY", V("L")), item("CPos", V("C"))))), gotoxy(mul(sub(V("X"), V("CamX")), PS), mul(sub(V("Y"), V("CamY")), PS)), point(item("LnH", V("L")))])]
lit_by_street = [if_(eq(V("Area"), 2), [seteff("BRIGHTNESS", sub(mul(lux(item("CX", V("C")), item("CY", V("C"))), 34), 34)), stop_script()]), setv("D", 0), setv("L", 1), repeat(len(Sn.STREET_LAMPS), [chv("D", div(1, add(1, div(add(sq(sub(V("X"), item("SLampX", V("L")))), sq(sub(V("Y"), item("SLampY", V("L"))))), 14)))), chv("L", 1)]), if_(gt(V("D"), 1), [setv("D", 1)]), seteff("BRIGHTNESS", sub(mul(V("D"), 34), 34))]
actor_sprite("Traffic", SIGNAL, car_art, [ifelse(eq(V("K"), SIGNAL),
    [if_(eq(V("Area"), 2), [hide()]), ifelse(eq(V("Sig"), 6), [costume("signal3")], [costume(join("signal", V("Sig")))]), gotoxy(mul(sub(Ai.INDEX["signal1"][2], V("CamX")), PS), mul(sub(Ai.INDEX["signal1"][3], V("CamY")), PS))],
    [setv("L", item("CLane", V("C"))), ifelse(eq(V("L"), 0), [hide()], [*place_car,
        ifelse(is_body(), [costume(join("car", item("CModel", V("C")))), call("light car")], [costume(join("beam", join(item("ModelBig", item("CModel", V("C"))), item("CBrake", V("C")))))]), show()])])],
    [setsize(ZM), ifelse(is_body(), [setv("C", sub(V("K"), CARS))], [setv("C", V("K"))]), if_(eq(V("K"), SIGNAL), [show()])])

# ---- the platform, tracks and train; then the failing lamp's light and the light of the rear car once it wakes
DECK_, LIT_ = numbered("deck"), numbered("lit"); FLK = len(DECK_) + 1
actor_sprite("Deck", len(DECK_) + 1 + len(LIT_), lambda t: (t.var("X", 0), t.var("G", 0), tile_costumes(t, DECK_ + ["flicker"] + LIT_)), [
    if_(gt(V("K"), len(DECK_)), [ifelse(eq(V("K"), FLK), [setv("G", mul(100, sub(1, V("Bulb"))))], [setv("G", V("LitG"))]), if_(scene("t"), [setv("G", 0)]), seteff("GHOST", V("G"))]),
    ifelse(gt(V("G"), 99), [hide()], put_tile("Deck", PX, PY))], [costume(V("K")), setsize(ZM)], station=True)

# ---- people: 1-3 Marcus, 4-6 Walt, then the people of the street; each is a shadow, the figure, and the same figure in black laid over it as thick as the dark
# Costumes are name_frame_heading. Look: 0 all 16 headings, 1 only east and west, 2 only north and south, 3 all of them with one standing frame, 4 north and south with one standing frame
def people_art(t):
    [t.var(n, 0) for n in ("W", "P", "H", "G")]; t.costume("shadow", *Ai.shadow(3))
    for f in sorted(os.listdir(Ai.MAP)):
        n = f[:-5]
        if n.split("_")[0] in WHO: w, h = (v / 2 for v in Ai.size_of(n)); t.costume(n, Ai.picture(n, w, h), w / 2, h / 2 + .12 * 78)
    for n in sorted(Dr.CAST):
        m = re.fullmatch(r"c_(ray|lot\d|cop\d|mover_tv|mover_box|marcus_gun)_(\d+)_(w\d|s\d?)", n)
        if m: t.costume("%s_%s_%s" % (m[1].replace("_", ""), m[3], m[2]), *Dr.cast(n))
        elif re.match("c_(ray|lot|cop\\d|marcus)", n): t.costume(n[2:], *Dr.cast(n))
who = lambda l: item(l, V("W"))
at_feet = [gotoxy(mul(sub(who("PX"), V("CamX")), V("UX")), sub(mul(sub(who("PY"), V("CamY")), V("UY")), mul(who("PGh"), .12)))]
define_people = lambda t: define(t, "pick costume", [], [setv("H", rround(div(who("PH"), 22.5))),
    if_(and_(eq(V("W"), 2), eq(V("Area"), 1)), [ifelse(eq(letter(1, who("PPose")), "w"), [if_(lt(V("H"), 5), [setv("H", 5)]), if_(gt(V("H"), 13), [setv("H", 13)])], [ifelse(lt(V("H"), 8), [setv("H", 7)], [setv("H", 8)])])]),
    if_(eq(who("Look"), 1), [ifelse(lt(cos(who("PH")), 0), [setv("H", 8)], [setv("H", mul(16, gt(who("PH"), 180)))])]), if_(or_(eq(who("Look"), 2), eq(who("Look"), 4)), [ifelse(lt(sin(who("PH")), 0), [setv("H", 12)], [setv("H", 4)])]),
    ifelse(eq(who("PFix"), ""), [costume(join(who("Name"), join("_", join(who("PPose"), join("_", mod(V("H"), 16)))))), point(sub(90, sub(who("PH"), mul(V("H"), 22.5))))], [costume(join(who("Name"), join("_", who("PFix")))), point(90)])])
actor_sprite("People", 18, lambda t: (people_art(t), define_people(t)), [ifelse(gt(who("PGh"), 97), [hide()], [*at_feet,
    ifelse(eq(V("P"), 1), [
        setv("H", 0), if_(not_(eq(who("PSx"), 0)), [setv("H", mathop("atan", div(who("PSy"), who("PSx"))))]), if_(lt(who("PSx"), 0), [chv("H", 180)]), point(sub(90, V("H"))),
        setsize(mul(add(78, mul(sub(1, who("PL")), 105)), V("Zm"))), setv("G", mul(230, sqrt(add(sq(who("PSx")), sq(who("PSy")))))), if_(gt(V("G"), 92), [setv("G", 92)]), if_(lt(V("G"), 45), [setv("G", 45)]), seteff("GHOST", sub(100, mul(V("G"), sub(1, div(who("PGh"), 100)))))],
    [   call("pick costume"), setsize(mul(100, V("Zm"))),
        ifelse(eq(V("P"), 2), [seteff("GHOST", who("PGh"))], [seteff("GHOST", sub(100, mul(sub(1, who("PL")), sub(100, who("PGh")))))])]), show()])],
    [setv("W", add(1, floor(div(sub(V("K"), 1), 3)))), setv("P", add(1, mod(sub(V("K"), 1), 3))), if_(eq(V("P"), 1), [costume("shadow")]), if_(eq(V("P"), 3), [seteff("BRIGHTNESS", -100)])])

# ---- marks and small lights along the train: 1-6 places to look, 7 the arcing wire, 8-10 the rear car's call lamps
CALLS = Sn.CALL_LAMPS[2::-1]                                                                                 # nearest the front first
lst("MarkX", [s[0] for s in Sn.SPOTS] + [Sn.SPOTS[Sn.FAULT - 1][0] + .25] + CALLS); lst("MarkY", [4.02] * 10)
def mark_art(t):
    [t.var(n, 0) for n in ("Aim", "Gh")]; [t.costume("pip%d" % n, Ai.pip(n), 14, 14) for n in (0, 1)]; [t.costume("spark%d" % n, Ai.spark(n), 34, 34) for n in (1, 2, 3)]; t.costume("call", Ai.soft(34, "#ffc46b", .95, None, .05), 34, 34)
actor_sprite("Marks", 10, mark_art, [
    gotoxy(mul(sub(item("MarkX", V("K")), V("CamX")), PX), mul(sub(item("MarkY", V("K")), V("CamY")), PY)),
    ifelse(lt(V("K"), 7), [
        setv("Aim", 100), if_(and_(scene("w"), or_(eq(item("Marked", V("K")), 1), eq(V("Near"), V("K")))), [setv("Aim", sub(mul(absv(sub(item("PX", 1), item("MarkX", V("K")))), 14), 22)), if_(lt(V("Aim"), 0), [setv("Aim", 0)])]),
        chv("Gh", mul(sub(V("Aim"), V("Gh")), .25)), seteff("GHOST", V("Gh")), ifelse(or_(eq(V("Near"), V("K")), and_(eq(V("Near"), 7), eq(V("K"), 1))), [costume("pip1")], [costume("pip0")]), ifelse(gt(V("Gh"), 97), [hide()], [show()])],
    [ifelse(eq(V("K"), 7), [hide(), if_(ands(eq(V("Fixed"), 0), scene("d", "w", "i"), eq(V("Paused"), 0), full_motion(), eq(rnd(1, 7), 1)), [costume(join("spark", rnd(1, 3))), seteff("GHOST", rnd(0, 45)), show()])],
        [ifelse(gt(V("Awake"), sub(V("K"), 8)), [show()], [hide()])])])],
    [setv("Gh", 100), if_(gt(V("K"), 7), [costume("call")])], station=True)

# ---- the canopy, which fades while he is under it, the lamp posts with their arms, and the lamp heads on them. All of it over the people: whoever is on the platform is behind a post or under its arm
CAN_ = numbered("canopy"); ROOFS = CAN_ + numbered("post"); POSTS = [(i + 1, l) for i, l in enumerate(Sn.LAMPS) if l[5] != "c"]; lst("HeadX", [l[0] for _, l in POSTS]); lst("HeadN", [i for i, _ in POSTS])
def roof_art(t): t.var("X", 0); tile_costumes(t, ROOFS); w, h = Ai.INDEX["head"][:2]; t.costume("head", Ai.picture("head", w, h), w / 2, h / 2)
actor_sprite("Canopy", len(ROOFS) + len(POSTS), roof_art, [ifelse(gt(V("K"), len(ROOFS)),
    [gotoxy(mul(sub(item("HeadX", sub(V("K"), len(ROOFS))), V("CamX")), PX), mul(sub(1.5 + Ai.INDEX["head"][3], V("CamY")), PY)), if_(eq(item("HeadN", sub(V("K"), len(ROOFS))), FAILING), [seteff("BRIGHTNESS", mul(-55, sub(1, V("Bulb"))))]), show()],
    put_tile("Canopy", PX, PY, [ifelse(or_(scene("t"), gt(V("K"), len(CAN_))), [seteff("GHOST", 0)], [seteff("GHOST", V("RoofG"))])]))],
    [costume(V("K")), setsize(ZM), if_(gt(V("K"), len(ROOFS)), [costume("head")])], station=True)

# ---- the air: snow between the camera and the ground, and breath
FLAKES = 22
def air_art(t):
    [t.var(n, 0) for n in ("BX", "BY", "Z", "W", "T")]; [t.costume("flake%d" % n, Ai.flake(n), *(2 * [(1.5, 2.1, 3.0)[n - 1] * 1.5])) for n in (1, 2, 3)]; t.costume("breath", Ai.soft(20, "#dfe8f5", .5), 20, 20)
wrap = lambda v, span: sub(mod(v, span), span / 2)
actor_sprite("Air", FLAKES + 2, air_art, [ifelse(gt(V("K"), FLAKES), [setv("W", sub(V("K"), FLAKES)), if_(eq(V("Area"), 2), [setv("W", sub(mul(2, V("W")), 1))]),      # Marcus and Walt, then Marcus and Ray
        setv("T", div(mod(add(V("Clock"), mul(V("W"), 1.7)), 3.4), 1.3)), ifelse(or_(or_(gt(V("T"), 1), gt(who("PGh"), 5)), scene("p")), [hide()], [
            setv("BX", add(.24, mul(.42, V("T")))), gotoxy(mul(sub(add(who("PX"), mul(V("BX"), cos(who("PH")))), V("CamX")), V("UX")), add(mul(sub(add(who("PY"), mul(V("BX"), sin(who("PH")))), V("CamY")), V("UY")), 18)),
            setsize(add(45, mul(95, V("T")))), seteff("GHOST", add(48, mul(52, V("T")))), show()])],
    [ifelse(or_(not_(full_motion()), scene("p")), [hide()], [
        gotoxy(wrap(add(V("BX"), mul(V("Z"), sub(add(mul(V("Clock"), 26), mul(14, sin(mul(add(V("Clock"), V("BY")), 40)))), V("ScrX")))), 1000), wrap(sub(V("BY"), mul(V("Z"), add(mul(V("Clock"), 34), V("ScrY")))), 580)), show()])])],
    [ifelse(gt(V("K"), FLAKES), [costume("breath")], [setv("BX", rnd(0, 1000)), setv("BY", rnd(0, 580)), costume(join("flake", add(1, mod(V("K"), 3)))), setv("Z", add(1.02, mul(.13, mod(V("K"), 3)))), seteff("GHOST", rnd(15, 60))])])

# ---- the junction box, only there while it is open: 1 the box, 2-5 wires, 6-9 their tags, 10-13 post tags, 14-17 lamps, 18-35 the wire in hand, 36 its end, 37 the outline
SEGS = 18; B_SEG = 17; B_END = B_SEG + SEGS + 1; NBOX = B_END + 1
bx = sprite("Box"); bx.rotate = True
for n in ("K", "N1", "S1", "T", "X", "Y"): bx.var(n, 0)
bx.costume("box", Ai.picture("box", SCR_W, SCR_H), SCR_HW, SCR_HH)
for i in range(4):
    cost(bx, "loose%d" % (i + 1), Ai.loose(i)); bx.costume("seg%d" % (i + 1), *Ai.segment(i)); bx.costume("tag%d" % (i + 1), *Ai.tag(i, "w"))
    for j in range(4): cost(bx, "join%d%d" % (i + 1, j + 1), Ai.joined(i, j))
bx.costume("end", *Ai.ferrule())
for n in (0, 1, 2): bx.costume("jewel%d" % n, Ai.jewel(n), 17, 17)
for c, col in enumerate(Wd.HIGHLIGHTS, 1): bx.costume("pick%d" % c, Ai.pick_ring(col), 38, 30)
define(bx, "make box", [], [setv("K", 1), repeat(NBOX, [clone(), chv("K", 1)]), setv("K", 0)])
bx.script([flag(), hide(), setv("K", 0)])
bx.script([recv("Start Intro"), costume("box"), gotoxy(0, 0), show(), wait(.3), hide()])                     # loaded once behind the title card
bx.script([recv("Open Box"), call("make box")]); bx.script([recv("Close Box"), if_(gt(V("K"), 0), [delclone()])]); bx.script([recv("Page Out"), if_(gt(V("K"), 0), [delclone()])])
held = lambda: not_(eq(V("Hold"), ""))
row = lambda i: item("RowY", i)
# the wire in hand hangs on a curve from its clamp to the hand; each piece sits at its own place along it
u = lambda: sub(1, V("T"))
bez = lambda a, b, c, d: add(add(mul(mul(sq(u()), u()), a), mul(mul(3, mul(sq(u()), V("T"))), b)), add(mul(mul(3, mul(u(), sq(V("T")))), c), mul(mul(sq(V("T")), V("T")), d)))
bend = lambda: add(34, mul(.3, sub(V("EndX"), AX_)))
curve = [setv("X", bez(AX_, add(AX_, bend()), sub(V("EndX"), bend()), V("EndX"))), setv("Y", bez(row(V("Wire")), sub(row(V("Wire")), 24), sub(V("EndY"), 24), V("EndY")))]
define(bx, "place part", [], [
    if_(and_(gt(V("K"), 1), lt(V("K"), 6)), [setv("N1", sub(V("K"), 1)), ifelse(eq(item("WireDone", V("N1")), 1), [costume(join("join", join(V("N1"), item("PostOf", V("N1"))))), show()],
        [costume(join("loose", V("N1"))), ifelse(and_(eq(V("Wire"), V("N1")), held()), [hide()], [show()])])]),
    if_(and_(gt(V("K"), 13), lt(V("K"), B_SEG + 1)), [setv("N1", sub(V("K"), 13)), ifelse(eq(item("WireDone", item("WireAt", V("N1"))), 1), [costume("jewel1")], [ifelse(ands(eq(V("BadRow"), V("N1")), gt(V("BadT"), 0), lt(mod(V("BadT"), 5), 3)), [costume("jewel2")], [costume("jewel0")])])]),
    if_(and_(gt(V("K"), B_SEG), lt(V("K"), B_END)), [ifelse(held(), [costume(join("seg", V("Wire"))),
        setv("T", div(sub(V("K"), B_SEG - .3), SEGS + .6)), *curve, gotoxy(V("X"), V("Y")), setv("N1", V("X")), setv("T", add(V("T"), .02)), setv("S1", V("Y")), *curve, if_(gt(absv(sub(V("X"), V("N1"))), .01), [point(sub(90, mathop("atan", div(sub(V("Y"), V("S1")), sub(V("X"), V("N1"))))))]), show()], [hide()])]),
    if_(eq(V("K"), B_END), [ifelse(held(), [gotoxy(V("EndX"), V("EndY")), show()], [hide()])]),
    if_(eq(V("K"), B_END + 1), [costume(join("pick", item("Settings", HILITE))), ifelse(or_(eq(V("Left"), 0), eq(V("Hold"), "m")), [hide()], [ifelse(eq(V("Hold"), "k"), [gotoxy(sx(Sn.BOX_R), row(V("Post")))], [gotoxy(sx(Sn.BOX_L), row(V("Wire")))]), show()])])])
bx.script([clone_start(), rotstyle("all around"), gotoxy(0, 0),
    if_(eq(V("K"), 1), [costume("box")]),
    if_(and_(gt(V("K"), 5), lt(V("K"), 10)), [costume(join("tag", sub(V("K"), 5))), gotoxy(AX_ + 4, add(row(sub(V("K"), 5)), 25))]),
    if_(and_(gt(V("K"), 9), lt(V("K"), 14)), [costume(join("tag", item("WireAt", sub(V("K"), 9)))), gotoxy(BX_ - 78, add(row(sub(V("K"), 9)), 25))]),
    if_(and_(gt(V("K"), 13), lt(V("K"), B_SEG + 1)), [gotoxy(BX_ - 94, add(row(sub(V("K"), 13)), 25))]),
    if_(eq(V("K"), B_END), [costume("end")]),
    seteff("GHOST", 100), call("place part"), if_(lt(V("K"), B_SEG + 1), [show()]), repeat(5, [cheff("GHOST", -20)]), forever([call("place part")])])

# ---- the car and the drive, then what happens on the way
for f in ("game_drive.py", "game_home.py"): exec(open(os.path.join(HERE, f), encoding="utf-8").read())

# ---- words, prompts, the map and the pause screen
exec(open(os.path.join(HERE, "game_hud.py"), encoding="utf-8").read())

# ---- sound: one-shots from the sprite itself; clones keep the loops, each at its own distance (1 the loose wire, 2 the train awake, 3 a car going under)
def sound_art(t):
    t.costume("empty", EMPTY, 1, 1); t.var("Vol", 0); t.var("N1", 0); t.var("Last", 0)
    for n in ("step1", "step2", "step3", "latch", "relay", "lift", "clip", "fizz", "carrier", "chime", "static", "hum", "passing", "shout", "bump", "thump", "door", "start", "horn", "fall", "radio", "whoop", "paper", "rack", "shuffle"): audio(t, n)
ss = actor_sprite("Station Sound", 3, sound_art, chain([
    (1, [setv("Vol", 0), if_(ands(eq(V("Fixed"), 0), scene("d", "w", "i", "p"), eq(V("Paused"), 0)), [setv("Vol", sub(1, div(absv(sub(item("PX", 1), Sn.SPOTS[Sn.FAULT - 1][0])), 13))), if_(lt(V("Vol"), 0), [setv("Vol", 0)])]), volume(mul(mul(sq(V("Vol")), 7), item("Settings", SFXVOL)))]),
    (2, [setv("Vol", 0), if_(eq(V("Area"), 1), [setv("Vol", mul(sub(1, div(V("LitG"), 100)), div(V("Black"), 100)))]), volume(mul(mul(V("Vol"), 5), item("Settings", CITYSND)))]),
    (3, [setv("N1", 1), repeat(CARS, [if_(and_(and_(gt(item("CLane", V("N1")), 0), lt(item("CLane", V("N1")), 3)), gt(item("CV", V("N1")), 5)), [
            setv("Vol", div(mul(item("LnDX", item("CLane", V("N1"))), sub(V("CamX"), add(item("LnX", item("CLane", V("N1"))), mul(item("LnDX", item("CLane", V("N1"))), item("CPos", V("N1")))))), item("CV", V("N1")))),          # seconds until it is underneath
            if_(ands(gt(V("Vol"), 1.2), lt(V("Vol"), 1.6), scene("d", "w", "i", "b"), gt(sub(V("Clock"), V("Last")), 2.4)), [setv("Last", V("Clock")), volume(mul(8, item("Settings", CITYSND))), pan(mul(-35, item("LnDX", item("CLane", V("N1"))))), sound("passing")])]), chv("N1", 1)])])], "K"))
ss.script([clone_start(), volume(0), if_(eq(V("K"), 1), [forever([sound_wait("static")])]), if_(eq(V("K"), 2), [forever([sound_wait("hum")])])])
ss.script([recv("Station Sfx"), if_(eq(V("K"), 0), [volume(mul(item("Settings", SFXVOL), 10)), sound(V("SfxName"))])])
