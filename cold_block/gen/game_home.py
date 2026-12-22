# What happens on the way home. Exec'd by game_intro.py after game_drive.py.
# Step: 2 to the car, 3 driving home, 4 there is a noise, 5 the alley, 6 taking Ray home, 7 in front of his house, 8 up to the porch, 9 the police, 10 the paper, 11 after it.
# Scenes with people are lists of beats in world.py: who speaks (0 nobody), the line (or how many seconds), and what starts with it. ACTS below says what
# that is. A beat with a line ends when it has been read or on E; one without ends when its time is up and its movement (Anim) is over.
SCENES = {5: Wd.ALLEY, 7: Wd.ARRIVE, 9: Wd.PORCH, 11: Wd.AFTER_PAPER}
BEATS = [b for s in SCENES.values() for b in s]; first_of = {k: 1 + sum(len(s) for j, s in SCENES.items() if j < k) for k in SCENES}
reading = lambda line: round(max(1.5, .9 + .048 * len(line)), 2)
lst("BtLen", [reading(b[1]) if b[0] else b[1] for b in BEATS]); lst("BtWho", [b[0] for b in BEATS]); lst("BtAct", [b[2] for b in BEATS])
lst("RdLen", [round(max(1.35, .75 + .042 * len(r[1])), 2) for r in Wd.RIDE]); RIDE_N = len(Wd.RIDE)

# ================ on the street: from the stairs to the car, to the alley, to the porch ================
define(st, "begin street", [], code("""
    Step = 2; CarX = START_X; CarY = START_Y; CarH = START_H; CVX = 0; CVY = 0; CarW = 0; Speed = 0; Steer = 0; Vf = 0; Gas = 0; Cond = 84; Fuel = FUEL; Lit = 0; OnKerb = 0; Out = 0; Shake = 0; Slide = 0; Braking = 0
    Zm = ZOOM_FOOT; Reach = 2.2; LeadX = 0; LeadY = 0; VX = 0; VY = 0; Loading = 1; TailWord = "tail"; DoorWord = ""; GoalW = "car"; OnRd = 1; RtN = 0; GunOn = 0; CopLit = 0; CopGo = 0; Anim = ""; Skip = 0; Cut = 0; Bt = 0; Drove = 0; Honk = 0; Kind = 0; HintG = 0; WgF = 0; WgB = 0; Slim = 0; Near = 0; RoofG = 0
    RdI = 0; RdT = 5; Heard = 0; Lane = 0; Aside = 0; Walked = 0; Idle = 0; HudG = 100; Obj = 0; ObjG = 100; TurnK = 1; TurnFt = 0
    for I in range(1, 7): place_person(I, STAIR_X, STAIR_Y, 270); PGh[I] = 100; PSx[I] = 0; PSy[I] = 0
    dress_person(1, "marcus", 0); dress_person(3, "ray", 0); PGh[1] = 0; VhL[2] = 2.6; VhW[2] = 1; VhL[3] = 3.9; VhW[3] = 1.2; mark_vehicles()
    for I in range(1, CARS + 1): CLane[I] = 0; CPos[I] = 0; CWait[I] = I * 2; CV[I] = 0
    for I in range(4, VEHICLES + 1): VhL[I] = 0
    VhX[2] = COP_X; VhY[2] = COP_Y; VhH[2] = 90; VhX[3] = VAN_X; VhY[3] = VAN_Y; VhH[3] = 90; FocX = STAIR_X; FocY = STAIR_Y; FocZ = 1; street_camera(99)
""".replace("START_X", "%g" % D.CAR_START[0]).replace("START_Y", "%g" % D.CAR_START[1]).replace("START_H", "%g" % D.CAR_START[2]).replace("STAIR_X", "%g" % D.STAIRS[0]).replace("STAIR_Y", "%g" % (D.STAIRS[1] - .3))
   .replace("COP_X", "25.05").replace("COP_Y", "103.2").replace("VAN_X", "59.7").replace("VAN_Y", "103.3")))
define(st, "street walk", [], code("""
    ease(Black, 100, .1 * DT)
    if Black > 70: Card = ""
    walk_marcus(); say_timer(); Near = 0
    if Step < 8:
        if abs(PX[1] - CarX) + abs(PY[1] - CarY) < 4.1:
            Sn = sin(CarH); Cs = cos(CarH); Nf = (PX[1] - CarX) * Sn + (PY[1] - CarY) * Cs; Nl = (PX[1] - CarX) * Cs - (PY[1] - CarY) * Sn
            if abs(Nf) < 3.2 and abs(Nl) < 2.1: Near = 8; AskX = CarX; AskY = CarY
        if Step == 4 and abs(PX[1] - LAND_X) + abs(PY[1] - LAND_Y) < 8: begin_scene(5); return
    else:
        ray_follows()
        if PY[1] > 121.6 and PY[1] < 126 and abs(PX[1] - GATE_X) < 3: begin_scene(9); return
    if Near == 8 and Tap == 1: tap_on_it()
    if Near == 8 and Act == USE: GoIn = 1; VX = 0; VY = 0; Hint = ""; loud("door"); to_scene("g")
    if Act == BACK: pause_key()
"""))
define(st, "get going", [], code("""
    Idle = 0
    if Step == 2: Step = 3; Drove = 0
"""))
# where he is to go next, and the objective that says so. Looked up every frame: whatever he does, both are always right
define(st, "aim", [], code("""
    if IS == "v":
        if Step == 3: GoalX = HOME_X; GoalY = HOME_Y; GoalRd = 3; GoalW = "home"; GoalDue = 7
        if Step == 4: GoalX = PICK_X; GoalY = PICK_Y; GoalRd = 2; GoalW = "noise"; GoalDue = 8
        if Step == 6: GoalX = PARK_X; GoalY = PARK_Y; GoalRd = 3; GoalW = "home"; GoalDue = 9
        find_route(); MovX = CarX; MovY = CarY
    else:
        MovX = PX[1]; MovY = PY[1]; RtN = 0; GoalX = CarX; GoalY = CarY; GoalW = "car"; GoalDue = 11
        if Step == 2: GoalDue = 6
        if Step == 4: GoalX = LAND_X; GoalY = LAND_Y; GoalW = "noise"; GoalDue = 8
        if Step == 8: GoalX = GATE_X; GoalY = 124.6; GoalW = "door"; GoalDue = 10
    MarkFt = round(sqrt(sq(GoalX - MovX) + sq(GoalY - MovY)) * 3.2808)
    if GoalDue != Obj: objective(GoalDue)
"""))
# ---- driving: what happens where
define(st, "at the alley", [], code("""
    dress_person(3, "ray", 0); dress_person(4, "lot1", 1); dress_person(5, "lot2", 1); dress_person(6, "lot3", 1)
    place_person(3, 169.7, LAND_Y, 180); place_person(4, 170.9, LAND_Y, 180); place_person(5, 172.8, 60.85, 180); place_person(6, 173, 63.85, 180)
"""))
define(st, "on the way", [], code("""
    if Step == 3 and (OnRd == 1 and CarX > 148 or OnRd == 2 and CarY > 20 or OnRd == 3):
        Step = 4; at_the_alley()
    if Step == 4 and Heard == 0 and Word == "": Heard = 1; Word = "shout"; SayT = 2.6; loud("shout")
    if Step == 4 and Speed < 1.2 and abs(CarX - PICK_X) < 4 and abs(CarY - PICK_Y) < 6: begin_scene(5)
    if Step == 6: ride_talk()
"""))
define(st, "ride talk", [], code("""
    S = 0
    if Speed < 1.2 and abs(CarX - PARK_X) < 6 and abs(CarY - PARK_Y) < 4: S = 1
    if RdI <= RIDE_N:
        if Speed > 1 or Word != "" or S == 1: RdT -= T                                                           # they talk while the street goes by; parked at his house they still finish, because the pistol matters there
        if RdT < 0:
            RdI += 1; Word = ""
            if RdI <= RIDE_N: RdT = RdLen[RdI]; Word = join("ride", RdI)
    else:
        if S == 1: begin_scene(7)
"""))
# ---- on foot: Ray keeps a few steps behind, along the way Marcus took, and makes room when Marcus comes back
define(st, "ray follows", [], code("""
    MovX = PX[1] - PX[3]; MovY = PY[1] - PY[3]; Gap = sqrt(sq(MovX) + sq(MovY)); heading_of(MovX, MovY); Aim = Q
    if PY[1] > 113.6:                                                                                            # he waits by the car until Marcus has come round it
        I = llen("TrX")
        if I == 0 or abs(PX[1] - TrX[I]) + abs(PY[1] - TrY[I]) > .4: addl("TrX", PX[1]); addl("TrY", PY[1])
    if Gap < 1.55:                                                                                               # too close: he backs off, to one side if there is something behind him
        S = 2.4 * T; Ok = 0
        for I in range(1, 6):
            if Ok == 0: Q = Aim + BackOff[I]; NX = PX[3] + S * cos(Q); NY = PY[3] + S * sin(Q); street_spot(NX, NY, .38)
        turn_to(3, Aim, .2)
        if Ok == 1: PX[3] = NX; PY[3] = NY; stride(3, 0 - S, 0)
        else: stand(3)
        return
    if Gap > 2.3 and llen("TrX") > 0:
        MovX = TrX[1] - PX[3]; MovY = TrY[1] - PY[3]; Far = sqrt(sq(MovX) + sq(MovY)); S = (1.2 + (Gap - 1.9) * 2.2) * T; low(S, 4.6 * T)
        if Far < .4: delitem("TrX", 1); delitem("TrY", 1)
        else: heading_of(MovX, MovY); turn_to(3, Q, .3 * DT); PX[3] += MovX / Far * S; PY[3] += MovY / Far * S; stride(3, S, 0)
    else: turn_to(3, Aim, .12); stand(3)
"""))
lst("BackOff", [180, 135, 225, 90, 270])

# ================ scenes: the beats, and what starts with them ================
cam = lambda x, y, z: [setv("FocX", x), setv("FocY", y), setv("FocZ", z)]
at = lambda who, x, y, h: [call("place person", who, x, y, h)]
dress = lambda who, name, look: [call("dress person", who, name, look)]
fix = lambda who, pose: [replace("PFix", who, pose)]
anim = lambda n: [setv("Anim", n), setv("AnT", 0)]
gone = lambda *who: [replace("PGh", w, 100) for w in who]
face = lambda who, h: [replace("TgH", who, h)]
chg = lambda l, who, d: replace(l, who, add(item(l, who), d))
COP1, COP2, RAY_BACK, RAY_UP = (41.3, 125.1), (43.8, 125.1), (43.9, 120), (44.05, 122.2)                        # on the porch, and Ray behind Marcus, then beside the steps
WHEEL = (PICK_X - 1.75, PICK_Y + .2); SEAT = (PICK_X + 1.75, PICK_Y + .1)                                         # beside the two front doors at the alley
ACTS = {
    # ---- the alley
    "shove": [*anim("shove"), *cam(166.6, 60.8, .98)],
    "gather": [*walk(4, [(169.3, LAND_Y)], 1.2, 180), *walk(5, [(172.1, 60.85)], 1.3, 180), *walk(6, [(172.4, 63.85)], 1.3, 180)],
    "point": fix(4, "point"),
    "leave": [*walk(6, [(173, 63.15), (183.3, 63.1)], 1.75), *walk(5, [(183.3, 60.8)], 1.75), *fix(4, "")],                    # past the bins to the far end, out of the picture; there "street tick" takes them away. Curtis goes last, with room between them
    "Marcus gets out": [*walk(4, [(181, 62)], 1.75), setv("DoorWord", "_open"), *sfx3("door"), *at(1, *WHEEL, 90), *walk(1, [(161.95, 60.6), (162.5, 61.6)], 2.1, 15)],
    "get up": anim("get up"),
    "laugh": anim("laugh"),
    "to the car": [setv("Anim", ""), setv("DoorWord", "_open2"), *walk(3, [(165.7, 60.4), SEAT], 2.3, 180), *walk(1, [(161.9, 60.4), WHEEL], 2.2, 0)],
    "get in": [*anim("get in"), *cam(PICK_X, PICK_Y + 1, .9)],
    # ---- in front of the house
    "look at the house": cam(GATE_X, 121.2, .84),
    "glove box": sfx3("rack"),
    "get out": [setv("DoorWord", "_open2"), *sfx3("door"), *dress(1, "marcusgun", 3), *at(1, PARK_X - .15, PARK_Y - 1.95, 270), *at(3, PARK_X - .1, PARK_Y + 1.75, 90), *cam(PARK_X, 114.4, .95)],
    "shut the doors": [setv("DoorWord", ""), *sfx3("door")],
    # ---- the porch
    "up to the steps": [*anim("steps"), *walk(1, [(GATE_X, 121.5), (GATE_X, 122.4)], 2.2, 90), *cam(GATE_X - .4, 123.8, .98),
        ifelse(lt(item("PX", 3), 40.4), walk(3, [(40.6, 120.8), (43.6, 119.7), RAY_BACK], 2.4, 90), [*walk(3, [(GATE_X, 116.2), (GATE_X, 118.2), (43.6, 119.7), RAY_BACK], 2.4, 90),       # round the boxes, or in by the gate if he is still outside
            ifelse(gt(item("PY", 3), 117.8), [chg("TgI", 3, 2)], [if_(lt(absv(sub(item("PX", 3), GATE_X)), .5), [chg("TgI", 3, 1)])])])],
    "aim": [*dress(1, "marcus", 0), *fix(1, "aim_4")],
    "police": [*anim("police"), *dress(5, "cop1", 2), *dress(6, "cop2", 2), *at(5, 42.4, 127, 270), *at(6, 42.5, 128.6, 270), *walk(5, [(42.2, 126.4), COP1], 3.2, 270), *walk(6, [(42.7, 126.4), COP2], 3.2, 270), call("cruiser comes"), *sfx3("whoop"), *cam(GATE_X - 1.2, 118.9, .72)],      # one behind the other out of the hall
    "put it down": anim("put down"),
    "step back": [*cam(GATE_X - .2, 124, 1), *fix(1, ""), *walk(1, [(41.1, 121)], -1.1, 90)],
    "take the gun": [*anim("take"), *fix(6, ""), *walk(6, [(42.8, 124.75), (42.8, 123.5)], 1.8, 270)],
    "walk off": [*walk(6, [(42.8, 124.75), COP2], 1.5, 270), *sfx3("radio")],
    "Ray steps up": walk(3, [RAY_UP], 1.7, 100),
    "hold it up": [*fix(5, "paper"), *sfx3("paper")],
    # ---- after the paper
    "lower the paper": [*fix(5, ""), *walk(5, [(41.1, 125)], 1, 270), *walk(6, [(43.9, 125)], 1, 270), *walk(1, [(40.75, 120.9)], 1.1, 90), *walk(3, [(44.3, 121.8)], 1.1, 100),                    # room for what is carried between them
        *cam(GATE_X - .2, 122.8, .94)],
    "carry": [*dress(4, "movertv", 4), *at(4, 42.5, 127, 270), *walk(4, [(42.55, 123), (42.5, 117.2), (43, 114.7), (47.6, 114.6), (50.5, 107), (54.2, 104.6)], 1.7), 
        *dress(2, "moverbox", 4), *at(2, 42.5, 128.4, 270), *walk(2, [(42.55, 123), (42.5, 117.2), (43, 114.7), (47.6, 114.6), (50.5, 107)], 1.7), *sfx3("shuffle")],
    "look at Ray": [*face(1, 10), *face(3, 190)],
}
assert {b[2] for b in BEATS} - {""} == set(ACTS), {b[2] for b in BEATS} ^ set(ACTS)
define(st, "cruiser comes", [], [if_(eq(V("CopGo"), 0), [setv("CopLit", 1), setv("CopGo", 1), replace("VhX", 2, 27), replace("VhY", 2, 106.3), replace("VhH", 2, 66)])])                # out of its parking place while nobody is looking
define(st, "act", [], [if_(eq(item("BtAct", V("Bt")), n), a) for n, a in ACTS.items()])
lst("PathX", WAY_X); lst("PathY", WAY_Y)
# what each scene starts from (who stands where; the car rolls the last bit to its mark) ...
define(st, "begin scene", ["step"], code("""
    Step = step; Skip = 0; Anim = ""; Word = ""; SayT = 0; Hint = ""; VX = 0; VY = 0; Out = 0; StX = PICK_X; StY = PICK_Y; StH = 0; Cut = 0
    if step > 5: StX = PARK_X; StY = PARK_Y; StH = 270
    if step < 9:                                                                                                 # a car left at an odd angle, or further off, is put right in the dark
        if abs(CarX - StX) + abs(CarY - StY) > 3 or cos(CarH - StH) < .94 or PGh[1] < 97: Cut = 1
    if Cut == 0: set_scene()
    to_scene("c")
""", "step"))
define(st, "set scene", [], [setv("CVX", 0), setv("CVY", 0), setv("CarW", 0), setv("Speed", 0), setv("Steer", 0), if_(eq(V("Cut"), 1), [setv("CarX", V("StX")), setv("CarY", V("StY")), setv("CarH", V("StH"))]), setv("BtT", 0), setv("Hint", "keys_talk"),
    *chain([
        (5, [setv("Bt", first_of[5]), setv("BtEnd", first_of[5] + len(Wd.ALLEY)), *gone(1), call("at the alley"), *cam(166.6, 60.8, .98)]),
        (7, [setv("Bt", first_of[7]), setv("BtEnd", first_of[7] + len(Wd.ARRIVE)), *cam(PARK_X, PARK_Y + 1.5, .92)]),
        (9, [setv("Bt", first_of[9]), setv("BtEnd", first_of[9] + len(Wd.PORCH))]),
        (11, [setv("Bt", first_of[11]), setv("BtEnd", first_of[11] + len(Wd.AFTER_PAPER))])], "Step"),
    call("say beat"), call("act")])
define(st, "say beat", [], [ifelse(gt(item("BtWho", V("Bt")), 0), [setv("Word", join("say", V("Bt")))], [setv("Word", "")])])
# ... and what it leaves behind, the same whether it was watched or skipped. Whoever is still walking when it was only hurried along finishes that by himself
define(st, "finish scene", [], [setv("Word", ""), setv("Hint", ""), setv("Anim", ""), setv("CarX", V("StX")), setv("CarY", V("StY")), setv("CarH", V("StH")), setv("DoorWord", ""), *chain([
    (5, [setv("Step", 6), *gone(1, 3), if_(eq(V("Skip"), 1), gone(4, 5, 6)), setv("RdI", 0), setv("RdT", 3), *to_scene("v")]),
    (7, [setv("Step", 8), *dress(1, "marcusgun", 3), *at(1, PARK_X - .15, PARK_Y - 1.95, 200), *at(3, PARK_X - .1, PARK_Y + 1.75, 90), clearl("TrX"), clearl("TrY"), setv("Lit", 0), setv("Walked", 0), setv("Idle", 0), *to_scene("w")]),
    (9, [setv("Step", 10), if_(eq(V("Skip"), 1), [setv("GunOn", 0), call("cruiser comes"), *dress(1, "marcus", 0), *at(1, 41.1, 121, 90), *at(3, *RAY_UP, 100), *dress(5, "cop1", 2), *dress(6, "cop2", 2), *at(5, *COP1, 270), *at(6, *COP2, 270), *fix(5, "paper")]), *to_scene("q")]),
    (11, [setv("CopLit", 0), setv("Card", "card_end"), *to_scene("x")])], "Step")])
define(st, "scene talk it out", [], code("""
    S = .1 * DT; ease(CarX, StX, S); ease(CarY, StY, S); ease(CarH, CarH + (StH - CarH + 540) % 360 - 180, S)
    if Skip == 1 or Cut == 1:                                                                                    # through black: to the start of the scene, or past it
        ease(Black, 0, .25 * DT); Hint = ""
        if Black < 3:
            Black = 0
            if Cut == 1: set_scene(); Cut = 0
            else: finish_scene()
        return
    ease(Black, 100, .12 * DT); BtT += T; move_things()
    if Act == BACK: Skip = 1; Word = ""; return
    S = 0
    if BtWho[Bt] > 0 and pressed(): S = 1
    if BtT > BtLen[Bt] and (BtWho[Bt] > 0 or Anim == ""): S = 1
    if S == 1:
        Bt += 1; BtT = 0
        if Bt < BtEnd: say_beat(); act(); return
        if Step == 11: Bt -= 1; Skip = 1; Word = ""
        else: finish_scene()
"""))
define(st, "move things", [], code("""
    AnT += T
    if Anim == "shove":
        PFix[4] = "shove_1"; PFix[3] = "fall_1"
        if AnT > .3:
            PFix[4] = "shove_2"; S = (AnT - .3) / .75; low(S, 1); PX[3] = 169.7 - (169.7 - LAND_X) * S * (2 - S); PFix[3] = join("fall_", floor(S * 4.99) + 2)
            if S == 1: Anim = ""; loud("fall")
    if Anim == "get up":
        S = floor(AnT / .42) + 1
        if S > 3: Anim = ""; PFix[3] = ""
        else: PFix[3] = join("up_", S)
    if Anim == "laugh":
        if AnT > 1.5: Anim = ""; PFix[3] = ""; TgH[3] = 195
        else: PFix[3] = join("laugh_", floor(AnT / .19) % 2 + 1)
    if Anim == "get in" and TgV[1] == 0 and TgV[3] == 0: Anim = ""; PGh[1] = 100; PGh[3] = 100; DoorWord = ""; loud("door")
    if Anim == "steps" and TgV[1] == 0: Anim = ""
    if Anim == "police" and TgV[5] == 0 and TgV[6] == 0: Anim = ""; PFix[5] = "stop"; PFix[6] = "stop"
    if Anim == "put down" and AnT > .25: PFix[1] = "low_4"
    if Anim == "put down" and AnT > .8: Anim = ""; GunOn = 1; loud("latch")
    if Anim == "take" and TgV[6] == 0: Anim = ""; GunOn = 0; loud("rack")
"""))
PAPER_IN = .7                                                                                                    # seconds before the paper can be put away
define(st, "scene paper", [], code("""
    ease(Black, 34, .12 * DT); Word = ""
    if IT > PAPER_IN: Hint = "keys_paper"
    if IT > PAPER_IN and (pressed() or Act == BACK): loud("paper"); begin_scene(11)
"""))

# ================ every frame in the street, after the scene has done its part ================
define(st, "street tick", [], code("""
    if IS == "v" or IS == "w": aim()
    street_camera(.13)
    for Who1 in range(2, 7):
        if PGh[Who1] < 97 or TgV[Who1] != 0:                                                                     # 1 is Marcus, who walks himself
            if IS != "w" or Who1 != 3 or Step != 8: move_person(Who1)
            if PX[Who1] > 178 and (abs(PX[Who1] - CamX) * UX > SCR_HW + 50 or abs(PY[Who1] - CamY) * UY > SCR_HH + 60): PGh[Who1] = 100; TgV[Who1] = 0        # the far end of the alley, once it is out of the picture
            if Step > 8 and Who1 != 3: PGh[Who1] = (PY[Who1] > 126.5) * 100                                       # still in the hall behind Ray's door
            street_light(Who1)
    if IS == "c" or IS == "q": move_person(1)
    street_light(1); mark_vehicles()
    for Who1 in range(1, ONCOMING + 1): come_along(Who1)
    TailWord = "tail"
    if Hand == 1 or Gas == -1 and Vf > .3 or IS != "v": TailWord = "brake"
    if CopGo == 1: VhX[2] += (36.2 - VhX[2]) * .045 * DT; VhY[2] += (110.3 - VhY[2]) * .045 * DT
    if CopLit == 1:
        CopGh[1] = 100 - 90 * (Clock * 2.1 % 1 < .5); CopGh[2] = 110 - CopGh[1]
        if not full_motion(): CopGh[1] = 45; CopGh[2] = 45
    S = 0
    if Step > 7 and PY[1] > 118.6: S = 84                                                                        # the porch roof, while he is about to stand under it
    if abs(CamX - 162) < 11 and abs(PY[1] - 34.6) < 7: S = 62                                                    # and the tracks over Halloran Street
    ease(RoofG, S, .12); hud()
"""))
