# Driving: the car, what it runs into, the traffic coming the other way, the way to the next stop, and what the driver sees of all that.
# Exec'd by game_intro.py after its own sprites. Positions in metres; the car's heading as Scratch has it, 0 north, 90 east. Speeds in metres a second.
# ================ the car ================
TOP, PULL, BRAKE, BACKWARDS = 14.2, 5.2, 8.5, 4.2                                                                # about 32 miles an hour, which is plenty on this snow
GRIP, SLIP, BASE_, LOCK = 7.8, 2.6, 2.75, 34                                                                     # sideways grip in m/s2, with the handbrake on, wheelbase, steering lock in degrees
CIRCLES = [(0, 0, .95), (1.48, 0, .95), (-1.48, 0, .95), (2.1, .6, .34), (2.1, -.6, .34), (-2.1, .6, .34), (-2.1, -.6, .34)]      # the shape of the car: along it, across it, radius
for i, n in enumerate(("CkF", "CkR", "CkQ")): lst(n, [c[i] for c in CIRCLES])
NEAR_MAX = 24
FUEL, PER_METRE = 75, .08                                                                                        # percent in the tank as he sets off, and what a metre costs
for n in ("NrX", "NrY", "NrL", "NrW", "NrS", "NrC", "NrV"): lst(n, [0] * NEAR_MAX)
define(st, "add near", ["x", "y", "l", "w", "h", "v"], code("""
    if NearN < NEAR_MAX:
        NearN += 1; NrX[NearN] = x; NrY[NearN] = y; NrL[NearN] = l; NrW[NearN] = w; NrS[NearN] = sin(h); NrC[NearN] = cos(h); NrV[NearN] = v
""", "x y l w h v"))
define(st, "look round", [], code("""
    NearN = 0; Cell = floor(CarX / CELL) + floor(CarY / CELL) * GRID_W + 1; SpI = GrAt[Cell]
    for _ in range(GrN[Cell]):
        SpL = GrI[SpI]
        if CarX > BoxX0[SpL] - REACH and CarX < BoxX1[SpL] + REACH and CarY > BoxY0[SpL] - REACH and CarY < BoxY1[SpL] + REACH:
            add_near((BoxX0[SpL] + BoxX1[SpL]) / 2, (BoxY0[SpL] + BoxY1[SpL]) / 2, (BoxY1[SpL] - BoxY0[SpL]) / 2, (BoxX1[SpL] - BoxX0[SpL]) / 2, 0, 0)
        SpI += 1
    for SpI in range(2, VEHICLES + 1):
        if VhL[SpI] > 0:
            if abs(CarX - VhX[SpI]) + abs(CarY - VhY[SpI]) < 12: add_near(VhX[SpI], VhY[SpI], VhL[SpI], VhW[SpI], VhH[SpI], SpI)
    for SpI in range(3, 7):
        if PGh[SpI] < 97 and abs(CarX - PX[SpI]) + abs(CarY - PY[SpI]) < 6: add_near(PX[SpI], PY[SpI], .4, .4, 0, 0)
"""))
# one pass over everything near: whatever a circle of the car is in pushes the whole car out and takes the speed that went into it
define(st, "push out", [], code("""
    Sn = sin(CarH); Cs = cos(CarH); Touch = 0; Laps = 1
    for _ in range(7):
        Px = CarX + Sn * CkF[Laps] + Cs * CkR[Laps]; Py = CarY + Cs * CkF[Laps] - Sn * CkR[Laps]; SpI = 1
        for _ in range(NearN):
            Nf = (Px - NrX[SpI]) * NrS[SpI] + (Py - NrY[SpI]) * NrC[SpI]; Nl = (Px - NrX[SpI]) * NrC[SpI] - (Py - NrY[SpI]) * NrS[SpI]
            Qf = Nf; low(Qf, NrL[SpI]); high(Qf, 0 - NrL[SpI]); Ql = Nl; low(Ql, NrW[SpI]); high(Ql, 0 - NrW[SpI])
            Nf -= Qf; Nl -= Ql; Far = sq(Nf) + sq(Nl)
            if Far < sq(CkQ[Laps] - Slim) - .0004:
                Far = sqrt(Far)
                if Far < .001: Touch = 9; return
                Nx = (Nf * NrS[SpI] + Nl * NrC[SpI]) / Far; Ny = (Nf * NrC[SpI] - Nl * NrS[SpI]) / Far; Far = CkQ[Laps] - Slim - Far
                CarX += Nx * Far; CarY += Ny * Far; Px += Nx * Far; Py += Ny * Far; high(Touch, Far)
                Vn = CVX * Nx + CVY * Ny
                if NrV[SpI] > 0: HitV = NrV[SpI]
                if Vn < 0:
                    if 0 - Vn > Bump: Bump = 0 - Vn
                    CVX -= 1.2 * Vn * Nx; CVY -= 1.2 * Vn * Ny; CVX = CVX * .985; CVY = CVY * .985
                    CarW += ((Px - CarX) * Ny - (Py - CarY) * Nx) * Vn * 13
            SpI += 1
        Laps += 1
"""))
define(st, "roll", ["t"], code("""
    OldX = CarX; OldY = CarY; OldH = CarH; CarX += CVX * t; CarY += CVY * t; CarH = (CarH + CarW * t) % 360
    if NearN > 0:
        push_out()
        if Touch > 0: push_out()
        if Touch > 0: push_out()
        if Touch > .02: CarW = 0; CarH = OldH; push_out()                                                         # squeezed between two things: it can slide, but not turn
        if Touch > .05: CarX = OldX; CarY = OldY; CVX = CVX * -.15; CVY = CVY * -.15
""", "t"))
on_road = " or ".join("abs(Car%s - %g) < %g" % ("Y" if a == "x" else "X", c, D.ROAD_HALF) for _, a, c, _, _ in D.ROADS)
UP, RIGHT, DOWN, LEFT, USE, BACK = Ct.UP, Ct.RIGHT, Ct.DOWN, Ct.LEFT, Ct.USE, Ct.BACK
define(st, "pedals", [], code("""
    Gas = 0; Q = 0; Hand = 0
    if held(UP): Gas = 1
    if held(DOWN): Gas = -1
    if held(RIGHT): Q = 1
    if held(LEFT): Q -= 1
    if held(HAND): Hand = 1
    if Lead == 1 and Gas == 0 and Q == 0:
        MovX = CamX + mousex() / UX - CarX; MovY = CamY + mousey() / UY - CarY
        if abs(MovX) + abs(MovY) > 3:
            heading_of(MovX, MovY); R = (630 - Q - CarH) % 360 - 180; Gas = 1
            if abs(R) > 115: Gas = -1; R = 0 - R
            Q = R / 24; low(Q, 1); high(Q, -1)
        else: Q = 0
    if Out == 1: Gas = 0; Q = 0; Hand = 1
    S = 8 * T; low(S, 1); ease(Steer, Q, S)
"""))
define(st, "drive car", [], code("""
    pedals(); Sn = sin(CarH); Cs = cos(CarH); Vf = CVX * Sn + CVY * Cs; Vr = CVX * Cs - CVY * Sn
    # along the car: engine, brake, reverse, and what rolling through snow costs
    Limit = TOP * (.55 + .45 * Cond / 100); Braking = Hand; Q = 0
    if Gas == 1:
        if Vf < -.4: Q = BRAKE; Braking = 1
        else: Q = PULL * (1 - sq(Vf / Limit))
    if Gas == -1:
        if Vf > .4: Q = 0 - BRAKE; Braking = 1
        else: Q = -3.4 * (1 + Vf / BACKWARDS)
    Vf += Q * T; R = (.5 + abs(Vf) * .06) * (1 - abs(Gas)) + Hand * 3.4 + OnKerb * abs(Vf) * .22
    R = R * T; low(R, abs(Vf))
    if Vf > 0: Vf -= R
    else: Vf += R
    # across it: the tyres kill a slide only so fast, and on snow that is not very fast
    Limit = GRIP
    if Hand == 1: Limit = SLIP
    Q = 0 - Vr * 9 * T; low(Q, Limit * T); high(Q, 0 - Limit * T); Slide = abs(Vr); Vr += Q
    # turning follows the wheels while there is grip for it
    R = LOCK * Steer / (1 + abs(Vf) / 16); Q = Vf * sin(R) / cos(R) / BASE_ * 57.3
    R = (Limit + 1) * 57.3 / (abs(Vf) + .01)
    if Hand == 1: R = R * 3.4; low(R, 135); Q = Q * 1.7
    low(Q, R); high(Q, 0 - R); S = 9 * T; low(S, 1); ease(CarW, Q, S)
    CVX = Vf * Sn + Vr * Cs; CVY = Vf * Cs - Vr * Sn; Speed = sqrt(sq(CVX) + sq(CVY))
    # move in steps short enough that nothing can be jumped over, whatever the frame rate
    look_round(); Bump = 0; HitV = 0; S = floor(Speed * T / .3) + 1; Far = 0
    if abs(CarW) * T > 12: S += 2
    S = round(S)
    roll_on(S)
    # wedged in, with both pedals tried and nothing gained: he may scrape through, a hand closer to things than otherwise
    if abs(CarX - WgX) + abs(CarY - WgY) > 1.5: WgX = CarX; WgY = CarY; WgF = 0; WgB = 0
    if Gas == 1: WgF += T
    if Gas == -1: WgB += T
    if WgF > .6 and WgB > .6 and WgF + WgB > 2.4: Slim = .22
    else:
        if Touch < .025: Slim -= .5 * T; high(Slim, 0)                                                            # back to full size once there is room for it
    Speed = sqrt(sq(CVX) + sq(CVY)); BumpT -= T
    if Bump > 1.1 and BumpT < 0:
        BumpT = .35; loud("bump")
        if Bump > 2.4: Cond -= (Bump - 2) * 2.4; high(Cond, 12)
        if full_motion(): Shake = Bump * 1.6; low(Shake, 9)
    if HitV > 3: CWait[HitV - 3] = 1.6; CV[HitV - 3] = 0
    Q = 1
    if ON_ROAD: Q = 0
    if Q != OnKerb:
        OnKerb = Q
        if Speed > 1.5: loud("thump"); Shake += Speed * .12
    Fuel -= Speed * T * PER_METRE; high(Fuel, 4)                                               # by the metre and nothing else. It stops at reserve: he cannot be stranded on this drive
""".replace("ON_ROAD", on_road)))
define(st, "roll on", ["n"], code("""
    for _ in range(n): roll(T / n)
""", "n"))
define(st, "mark vehicles", [], code("""
    VhX[1] = CarX; VhY[1] = CarY; VhH[1] = CarH; VhL[1] = CAR_L; VhW[1] = CAR_W
"""))

# ================ in and out ================
DOOR_F, DOOR_R = .15, 1.62                                                                                       # where one stands at the driver's door: along the car, left of it
door = "CarX + sin(CarH) * DOOR_F - cos(CarH) * %s", "CarY + cos(CarH) * DOOR_F + sin(CarH) * %s"
define(st, "scene door", [], code("""
    ease(Black, 100, .1 * DT)
    if GoIn == 1:
        DoorWord = "_open"; Q = DOORX; R = DOORY; ease(PX[1], Q, .22); ease(PY[1], R, .22); turn_to(1, 0 - CarH, .3)
        if IT > .4 and PGh[1] < 50: PGh[1] = 100; loud("door")
        if IT > .4: DoorWord = ""
        if IT > .8:
            if Lit == 0: Lit = 1; loud("start")
            Near = 0; get_going(); to_scene("v")
    else:
        turn_to(1, 180 - CarH, .3)
        if IT > .45: DoorWord = ""; loud("door"); to_scene("w")
""".replace("DOORX", door[0] % "DOOR_R").replace("DOORY", door[1] % "DOOR_R")))
define(st, "get out", [], code("""
    S = DOOR_R; street_spot(DOORX, DOORY, .3)
    if Ok == 0: S = 0 - DOOR_R; street_spot(DOORX, DOORY, .3)
    Out = 0
    if Ok == 0: sfx("deny"); return
    CVX = 0; CVY = 0; CarW = 0; Speed = 0; GoIn = 0; DoorWord = "_open"; place_person(1, DOORX, DOORY, 180 - CarH); VX = 0; VY = 0; Hint = ""; loud("door"); to_scene("g")
""".replace("DOORX", door[0] % "S").replace("DOORY", door[1] % "S")))
define(st, "scene drive", [], code("""
    ease(Black, 100, .1 * DT)
    if Tap == 1 and abs(mousex() - (CarX - CamX) * UX) + abs(mousey() - (CarY - CamY) * UY) < 46: Act = USE; Lead = 0
    if Act == BACK: pause_key(); return
    if Act == USE: Out = 1
    drive_car()
    if Out == 1 and Speed < .5: get_out(); return
    on_the_way(); say_timer()
"""))

# ================ the cars that come the other way ================
# One path, from Ray's end of Alder Street round both corners to the station, on the right-hand side all along. A point every metre, so finding a place on it is one look.
def oncoming():
    (_, _, gant, _, _), (_, _, hall, _, _), (_, _, ald, _, _) = D.ROADS; l, r = D.LANE, 6.5; pts = []; y1, x2, y3 = ald - l, hall - l, gant + l
    legs = [("l", 17, y1, 90, x2 - r - 17), ("a", x2 - r, y1 - r, 90), ("l", x2, y1 - r, 180, y1 - y3 - 2 * r), ("a", x2 - r, y3 + r, 180), ("l", x2 - r, y3, 270, x2 - r - 9)]; s, at, out = 0, [], []
    for g in legs:
        n = g[4] if g[0] == "l" else r * math.pi / 2; at.append(s); u = math.ceil(s) - s
        while u < n:
            if g[0] == "l": h = math.radians(g[3]); out.append((g[1] + u * math.sin(h), g[2] + u * math.cos(h), g[3], 10))
            else: a = g[3] + u / r * 180 / math.pi; h = math.radians(a); out.append((g[1] - r * math.cos(h), g[2] + r * math.sin(h), a, 5.2))
            u += 1
        s += n
    # all-way stops: they roll up to the line and go on. Lines 9.9 m from the middle of a crossing, noses just behind them
    for i, (x, y, h, _) in enumerate(out):
        if 0 < (hall - 9.9 - 2.5) - x < 2.2 and y < y1 + .1 or 0 < y - (gant + 9.9 + 2.5) < 2.2 and x > x2 - .1: out[i] = (x, y, h, 1.3)
    # along each road, how far down the path the car is: sign and constant
    return out, [(-1, at[4] + x2 - r), (-1, at[2] + y1 - r), (1, -17)]
WAY, PROGRESS = oncoming(); WAY_END = len(WAY) - 1
for i, n in enumerate(("WpX", "WpY", "WpH", "WpV")): lst(n, [round(w[i], 3) for w in WAY])
lst("ProK", [p[0] for p in PROGRESS]); lst("ProC", [round(p[1], 3) for p in PROGRESS]); lst("RdAxis", [1 if r[1] == "x" else 2 for r in D.ROADS]); lst("RdC", [r[2] for r in D.ROADS])
STOPS = [next(i for i, w in enumerate(WAY) if w[3] == 1.3 and abs(w[1] - y) < 20) for y in (D.ROADS[2][2], D.ROADS[0][2])]                 # Alder Street first, then Gant Avenue
CITY_MIX = [i + 1 for i, m in enumerate(MODELS) if m in ("suv", "crossover", "sedan", "muscle")]; lst("StreetMix", CITY_MIX)
define(st, "next kind", [], code("""
    for _ in range(MIXED):                                                                                        # four kinds and three cars: never two of a kind on the street at once
        Kind = Kind % MIXED + 1; Ok = 1
        for I in range(1, ONCOMING + 1):
            if CLane[I] > 0 and CModel[I] == StreetMix[Kind]: Ok = 0
        if Ok == 1: return
""".replace("MIXED", str(len(CITY_MIX)))))
define(st, "come along", ["i"], code("""
    if CLane[i] == 0:
        CWait[i] -= T
        # one more, out of sight up the road, if he is on the way and there is room. Never near Ray's house: nothing drives through the last scene
        if CWait[i] < 0 and IS == "v" and Step < 7 and Lane > 62 and Lane < WAY_END - 40:
            S = Lane - rnd(34, 62); high(S, 1); Ok = 1
            if abs(WpX[floor(S)] - CamX) < 27 and abs(WpY[floor(S)] - CamY) < 18: Ok = 0
            for I in range(1, ONCOMING + 1):
                if CLane[I] > 0 and abs(CPos[I] - S) < 16: Ok = 0
            CWait[i] = 1
            if Ok == 1: next_kind(); CLane[i] = 1; CPos[i] = S; CModel[i] = StreetMix[Kind]; CWant[i] = rnd(74, 96) / 10; CV[i] = CWant[i]; CWait[i] = 0; put_on_way(i)
    else:
        # room ahead: the end of the street, the car in front, Marcus or his car
        S = ModelLen[CModel[i]] / 2; AheadS = WAY_END - CPos[i] - S
        for I in range(1, ONCOMING + 1):
            if CLane[I] > 0 and CPos[I] > CPos[i]: low(AheadS, CPos[I] - CPos[i] - S - ModelLen[CModel[I]] / 2 - 1.4)
        Sn = sin(CH[i]); Cs = cos(CH[i]); MovX = CarX - CX[i]; MovY = CarY - CY[i]; Nf = MovX * Sn + MovY * Cs; Nl = MovX * Cs - MovY * Sn; Q = CarH - CH[i]
        if Nf > 0 and abs(Nl) < 1.35 + CAR_L * abs(sin(Q)) + CAR_W * abs(cos(Q)): low(AheadS, Nf - S - .4 - CAR_L * abs(cos(Q)) - CAR_W * abs(sin(Q)))
        # at the stop line they let him clear the crossing first, unless he sits there
        if Idle < 3 and abs(CarX - HALL) < 10:
            if abs(CPos[i] - STOP1) < 1.8 and abs(CarY - ALDER) < 10: AheadS = 0
            if abs(CPos[i] - STOP2) < 1.8 and abs(CarY - GANT) < 10: AheadS = 0
        if PGh[1] < 97:
            MovX = PX[1] - CX[i]; MovY = PY[1] - CY[i]; Nf = MovX * Sn + MovY * Cs
            if Nf > 0 and abs(MovX * Cs - MovY * Sn) < 2.2: low(AheadS, Nf - S - 1.6)
        R = (AheadS - 1.2) * .8; low(R, CWant[i]); low(R, WpV[floor(CPos[i]) + 7]); high(R, 0)
        if CWait[i] > 0: CWait[i] -= T; R = 0                                                                     # he has just been hit
        S = R - CV[i]; CBrake[i] = 0
        if S < -.5 or CV[i] < .3: CBrake[i] = 1
        low(S, 2.4 * T); high(S, -10 * T); CV[i] += S; S = CV[i] * T; low(S, AheadS); high(S, 0); CPos[i] += S; put_on_way(i)
        if CV[i] < .2 and AheadS < 3 and Speed < 1 and abs(CarX - CX[i]) + abs(CarY - CY[i]) < 9:
            Honk += T
            if Honk > 3: Honk = -9; loud("horn")
        if CPos[i] > Lane + 14 or IS != "v" and IS != "g" and IS != "w":
            if abs(CX[i] - CamX) > 28 or abs(CY[i] - CamY) > 19: CLane[i] = 0; CWait[i] = rnd(10, 45) / 10; VhL[i + 3] = 0
""".replace("MIXED", str(len(CITY_MIX))).replace("STOP1", str(STOPS[0])).replace("STOP2", str(STOPS[1])).replace("HALL", "%g" % D.ROADS[1][2]).replace("ALDER", "%g" % D.ROADS[2][2]).replace("GANT", "%g" % D.ROADS[0][2]), "i"))
define(st, "put on way", ["i"], code("""
    Px = floor(CPos[i]); Py = CPos[i] - Px; Px += 1
    CX[i] = WpX[Px] + (WpX[Px + 1] - WpX[Px]) * Py; CY[i] = WpY[Px] + (WpY[Px + 1] - WpY[Px]) * Py; CH[i] = WpH[Px] + (WpH[Px + 1] - WpH[Px]) * Py
    VhX[i + 3] = CX[i]; VhY[i + 3] = CY[i]; VhH[i + 3] = CH[i]; VhL[i + 3] = ModelLen[CModel[i]] / 2; VhW[i + 3] = 1
""", "i"))

# ================ the way there ================
# The streets are a graph: roads that cross at nodes. Hop says, for the road he is on and the road the goal is on, which node to make for and which road he is on after that.
NODES = [(x[2], y[2], i, j) for i, y in enumerate(D.ROADS) if y[1] == "x" for j, x in enumerate(D.ROADS) if x[1] == "y"]
def hops():
    at, to = [], []
    for r in range(len(D.ROADS)):
        for g in range(len(D.ROADS)):
            first = {r: (0, 0)}; todo = [r]
            while todo:
                a = todo.pop(0)
                for k, n in enumerate(NODES, 1):
                    if a in n[2:]:
                        b = n[3] if a == n[2] else n[2]
                        if b not in first: first[b] = (k, b + 1) if a == r else first[a]; todo.append(b)
            at.append(first[g][0]); to.append(first[g][1])
    return at, to
HOP_AT, HOP_TO = hops(); ROADS_N = len(D.ROADS); LEGS = 3
lst("HopAt", HOP_AT); lst("HopTo", HOP_TO); lst("NdX", [n[0] for n in NODES]); lst("NdY", [n[1] for n in NODES]); lst("RtX", [0] * (LEGS + 2)); lst("RtY", [0] * (LEGS + 2))
define(st, "onto road", ["i", "x", "y", "road"], code("""
    if RdAxis[road] == 1: RtX[i] = x; RtY[i] = RdC[road]
    else: RtX[i] = RdC[road]; RtY[i] = y
""", "i x y road"))
define(st, "off road", ["road", "x", "y"], code("""
    if RdAxis[road] == 1: Far = abs(y - RdC[road])
    else: Far = abs(x - RdC[road])
""", "road x y"))
define(st, "find route", [], code("""
    off_road(OnRd, CarX, CarY)                                                                                    # he is on the road he was on until he has clearly left it
    if Far > 7.2:
        R = Far
        for I in range(1, ROADS_N + 1):
            off_road(I, CarX, CarY)
            if Far < R: R = Far; OnRd = I
    Lane = ProC[OnRd]
    if RdAxis[OnRd] == 1: Lane += ProK[OnRd] * CarX
    else: Lane += ProK[OnRd] * CarY
    RtN = 1; onto_road(1, CarX, CarY, OnRd); R = OnRd
    while R != GoalRd:
        Hop = (R - 1) * ROADS_N + GoalRd; RtN += 1; RtX[RtN] = NdX[HopAt[Hop]]; RtY[RtN] = NdY[HopAt[Hop]]; R = HopTo[Hop]
    RtN += 1; onto_road(RtN, GoalX, GoalY, GoalRd)
    # the next thing to do: turn at the first crossing, or stop where the way ends. Pointing away from it means turning round first
    MovX = RtX[2] - RtX[1]; MovY = RtY[2] - RtY[1]; Far = abs(MovX) + abs(MovY); TurnFt = Far * 3.2808; Q = MovX * sin(CarH) + MovY * cos(CarH)
    TurnK = 4
    if RtN > 2:
        if Far < 9: MovX = sin(CarH); MovY = cos(CarH)
        TurnK = 1
        if MovX * (RtY[3] - RtY[2]) < MovY * (RtX[3] - RtX[2]): TurnK = 2
    if Q < Far * -.35 and Far > 9: TurnK = 3
    round_feet()
"""))
define(st, "round feet", [], code("""
    if TurnFt > 100: TurnFt = round(TurnFt / 10) * 10
    else: TurnFt = round(TurnFt / 5) * 5
"""))

# ================ what the driver and the walker are shown ================
def actor_at(t, n, below=None, above=None):
    """put sprite t in the drawing order: just below or just above another one"""
    sprites.remove(t); i = next(i for i, q in enumerate(sprites) if q.name == (below or above)); sprites.insert(i if below else i + 1, t)
def district_tiles(name, slots_n, ns, table, more=""):
    def art(t):
        [t.var(n, 0) for n in ("X", "Y", "N1")]
        for n in ns: w, h = Dr.TILES[n][:2]; t.costume(n, Ai.picture(n, w, h), w / 2, h / 2)
        lst(name + "X", [Dr.TILES[n][2] for n in ns]); lst(name + "Y", [Dr.TILES[n][3] for n in ns]); lst(name + "W", [Dr.TILES[n][0] / 2 for n in ns]); lst(name + "H", [Dr.TILES[n][1] / 2 for n in ns])
    return actor_sprite(name, slots_n, art, code("""
        if Loading > 0:
            N1 = (Loading - 1) * SLOTS + K
            if N1 > COUNT: hide()
            else: costume(N1); gotoxy(0, 0); show()
        else:
            N1 = TABLE[TCell * SLOTS + K]
            if N1 == 0: hide()
            else:
                X = (LISTX[N1] - CamX) * UX; Y = (LISTY[N1] - CamY) * UY
                if abs(X) < LISTW[N1] * Zm + SCR_HW and abs(Y) < LISTH[N1] * Zm + SCR_HH: costume(N1); setsize(100 * Zm); gotoxy(X, Y); MORE show()
                else: hide()
    """.replace("MORE ", more).replace("SLOTS", str(slots_n)).replace("COUNT", str(len(ns))).replace("TABLE", table).replace("LIST", name)), start="Start Street")
code.tools.update(hide=hide, show=show, costume=costume, gotoxy=gotoxy, setsize=setsize, point=point, bright=lambda v: seteff("BRIGHTNESS", v), ghost=lambda v: seteff("GHOST", v))
actor_at(district_tiles("Ground", GROUND_N, GROUND, "GroundAt"), 0, below="Street")
actor_at(district_tiles("Over", OVER_N, OVER, "OverAt", "ghost(RoofG); "), 0, above="People")

# Marcus's car and the two that wait at Ray's: 1 headlights, 2 tail or brake lights, 3 reversing lights, 4 the car, 5 the van, 6 the cruiser, 7 its red, 8 its blue light
def car2_art(t):
    [t.var(n, 0) for n in ("X", "Y", "N1", "S1")]
    for n in ("c_beam_head", "c_beam_tail", "c_beam_brake", "c_beam_rev", "c_car_marcus", "c_car_marcus_open", "c_car_marcus_open2", "c_van", "c_car_cop", "c_cop_red", "c_cop_blue"): t.costume(n, *Dr.cast(n))
actor_at(actor_sprite("Street Cars", 8, car2_art, code("""
    N1 = 1
    if K == 5: N1 = 3
    if K > 5: N1 = 2
    X = (VhX[N1] - CamX) * UX; Y = (VhY[N1] - CamY) * UY; S1 = 1
    if K < 4: S1 = Lit
    if K == 2: costume(join("c_beam_", TailWord))
    if K == 3 and (Vf > -.3 or Gas != -1): S1 = 0
    if K == 4: costume(join("c_car_marcus", DoorWord))
    if K > 6: S1 = CopLit; ghost(CopGh[K - 6])
    if VhL[N1] == 0 or S1 == 0 or abs(X) > SCR_HW + 330 * Zm or abs(Y) > SCR_HH + 330 * Zm: hide()
    else:
        gotoxy(X, Y); point(VhH[N1]); setsize(100 * Zm)
        if K > 3 and K < 7: bright(lux(VhX[N1], VhY[N1]) * 22 - 8)
        show()
"""), [*[if_(eq(V("K"), k), [costume(c)]) for k, c in ((1, "c_beam_head"), (3, "c_beam_rev"), (5, "c_van"), (6, "c_car_cop"), (7, "c_cop_red"), (8, "c_cop_blue"))]], start="Start Street"), 0, above="Traffic")

# the cruiser's lights on the front of the house and on whoever is there, red then blue
def wash_art(t): [t.costume(n, Ai.soft(240, c, .62, 190, .1), 240, 190) for n, c in (("red", "#ff2436"), ("blue", "#2f6bff"))]
actor_at(actor_sprite("Police Light", 2, wash_art, code("""
    if CopLit == 0: hide()
    else: gotoxy((GATE_X - .8 - CamX) * UX, (122.6 - CamY) * UY); setsize(150 * Zm); ghost(25 + CopGh[K] * .75); show()
"""), [costume(V("K"))], start="Start Street"), 0, above="Over")

# things standing about: the gun once it is on the ground, then what has been carried out of the house
GUN = (42.75, 123.1)
def prop_art(t): t.costume("gun", *Dr.gun()); [t.costume(p[0], *Dr.cast("c_prop_" + p[0])) for p in PROPS]
lst("PropX", [GUN[0]] + [p[1] for p in PROPS]); lst("PropY", [GUN[1]] + [p[2] for p in PROPS])
actor_at(actor_sprite("Props", 1 + len(PROPS), prop_art, code("""
    if abs(PropX[K] - CamX) * UX > SCR_HW + 60 or abs(PropY[K] - CamY) * UY > SCR_HH + 60 or K == 1 and GunOn == 0: hide()
    else: gotoxy((PropX[K] - CamX) * UX, (PropY[K] - CamY) * UY); setsize(100 * Zm); show()
"""), [costume(V("K"))], start="Start Street"), 0, below="People")

# what is heard all along: each loop is two clones half a length apart (sound_drive.py), 1 and 2 the engine, 3 and 4 the tyres, 5 and 6 voices in the alley
def loops_art(t):
    t.costume("empty", EMPTY, 1, 1); [t.var(n, 0) for n in ("Vol", "Rev", "N1")]
    for n in ("engine", "skid", "murmur"): audio(t, n)
code.tools.update(volume=volume, pitch=lambda v: B("sound_seteffectto", {"VALUE": v}, {"EFFECT": ["PITCH", None]}))
lst("HalfLoop", [2, 1.2, 3]); lst("LoopName", ["engine", "skid", "murmur"])
ds = actor_sprite("Drive Sound", 6, loops_art, code("""
    Vol = 0
    if Paused == 0:
        if N1 == 1 and Lit == 1 and IS != "x" and IS != "z":
            if Speed < 4.5: Rev += (Speed / 4.5 - Rev) * .2
            else:
                if Speed < 9: Rev += (.42 + (Speed - 4.5) / 8 - Rev) * .2
                else: Rev += (.5 + (Speed - 9) / 10 - Rev) * .2
            Vol = 1.6 + 1.5 * abs(Gas) + 1.6 * Speed / TOP; pitch(150 * Rev + 25 * abs(Gas))
            if Word != "": Vol = Vol * .7
        if N1 == 2 and IS == "v" and Speed > 1:
            Vol = Slide * .7 - .8 + Hand * 2; low(Vol, 3.5); pitch(Speed * 5 - 30)
        if N1 == 3 and Step == 4: Vol = 4.6 - (abs(CamX - LAND_X) + abs(CamY - LAND_Y)) / 14
    volume(Vol * Settings[SFXVOL])
"""), [setv("N1", floor(div(add(V("K"), 1), 2)))], start="Start Street")
ds.script([clone_start(), volume(0), if_(eq(mod(V("K"), 2), 0), [wait(item("HalfLoop", div(V("K"), 2)))]), forever([sound_wait(item("LoopName", floor(div(add(V("K"), 1), 2))))])])
