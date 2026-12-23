# The district: what the car and the people have in common. Exec'd by game_intro.py before its own procs.
# Tables made from gen/district.py (what blocks the way, the light, which tiles can be in view), the camera, walking out of doors, people who go where a
# scene sends them, and the dark moment on the stairs in which the station makes way for the street.
#
# Nothing here searches a long list while the game runs. The district is cut into squares of CELL metres, and each square knows the few solids and the
# few tiles that can matter while the car, a person or the camera is in it.
KY = math.cos(math.radians(D.LEAN)); X1, Y1 = D.WORLD[1], D.WORLD[3]
CELL = 8; GRID_W, GRID_H = math.ceil(X1 / CELL), math.ceil(Y1 / CELL); REACH = 4.0                              # the car's far corner, and the most it can move in a frame
# what the men have carried out so far: picture, place, half its footprint
PROPS = [("couch", 54.2, 100.7, 1.1, .5), ("mattress", 60.4, 100.6, 1.1, .8), ("boxes", 39.3, 119.3, .7, .5), ("lamp", 38.2, 119.1, .3, .3), ("fridge", 45.6, 122.1, .45, .5)]
SOLIDS = D.SOLIDS + [(x - a, y - b, x + a, y + b) for _, x, y, a, b in PROPS] + [(-9, -9, X1 + 9, .5), (-9, Y1 - .5, X1 + 9, Y1 + 9), (-9, -9, .5, Y1 + 9), (X1 - .5, -9, X1 + 9, Y1 + 9)]      # and the edge of the world, in case
CARS, VEHICLES, ONCOMING = 7, 6, 3                                                                              # cars at the station; in the street: 1 Marcus's, 2 the cruiser, 3 the van, 4 to 6 the traffic
def grid(near):
    """near(cell's x0, y0, x1, y1) -> numbers; three lists: where each cell's part starts, how long it is, all parts one after the other"""
    at, n, all_ = [], [], []
    for j in range(GRID_H):
        for i in range(GRID_W): part = near(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL); at.append(len(all_) + 1); n.append(len(part)); all_ += part
    return at, n, all_
touches = lambda a, b, m=0, my=None: a[0] < b[2] + m and a[2] > b[0] - m and a[1] < b[3] + (m if my is None else my) and a[3] > b[1] - (m if my is None else my)
for n, v in zip(("GrAt", "GrN", "GrI"), grid(lambda *c: [i for i, s in enumerate(SOLIDS, 1) if touches(s, c, REACH)])): lst(n, v)
for i, n in enumerate(("BoxX0", "BoxY0", "BoxX1", "BoxY1")): lst(n, [round(s[i], 3) for s in SOLIDS])
# light: how bright the ground is every 2 metres, 0 to 1
LUX = 2; LUX_W = math.ceil(X1 / LUX)
lst("Lux", [round(min(1, .06 + sum(l[3] / (1 + ((x - l[0]) ** 2 + (y - l[1]) ** 2) / (.16 * l[2] ** 2)) for l in D.LAMPS)), 2) for y in range(LUX // 2, math.ceil(Y1), LUX) for x in range(LUX // 2, math.ceil(X1), LUX)])
lux = lambda x, y: item("Lux", add(add(floor(div(x, LUX)), mul(floor(div(y, LUX)), LUX_W)), 1))
code = Coder(globals(), {"sfx": sfx, "say": lambda n: call("say line", n), "loud": lambda n: sfx3(n), "to_scene": lambda s: to_scene(s), "broadcast": bcast, "rnd": rnd, "lux": lux, "mousex": mousex, "mousey": mousey, "timer": timer,
    "held": lambda k: keyset(*(Ct.KEYS[k] if k in Ct.KEYS else Ct.HAND)), "full_motion": full_motion, "pressed": lambda: press(), "letter": letter, "length": lenstr, "llen": llen, "addl": addl, "delitem": delitem})
HAND = 99                                                                                                       # held(HAND): the handbrake
def names(s, v=0): [st.var(n, v) for n in s.split()]
names("Step Speed CarX CarY CarH CVX CVY CarW Steer Cond Fuel SpI SpF SpL Cell TCell Loading LeadX LeadY FocX FocY FocZ Shake T")
names("Gas Hand Vf Vr Sn Cs NearN Px Py Nf Nl Qf Ql Far Nx Ny Vn Touch Bump HitV Laps OldX OldY OldH OnKerb Out GoIn Lit BumpT Slide Braking Limit")
names("OnRd Hop RtN GoalX GoalY GoalRd TurnK TurnFt  MarkFt Lane AheadS Honk Kind HintG WgX WgY WgF WgB Slim")
names("Who1 Bt BtEnd BtT AnT Skip Cut RdI RdT Heard StX StY StH GunOn CopLit CopGo Drove GoalDue")
for n in ("Anim", "TailWord", "DoorWord", "GoalW"): st.var(n, "")
lst("CopGh", [100, 100]); lst("TrX", []); lst("TrY", [])
HOME_X, HOME_Y = D.MARCUS_STOP                                                                                  # in front of his own house: where "home" is until he hears something
PICK_X, PICK_Y = D.PICKUP; PARK_X, PARK_Y = D.PARK; LAND_X, LAND_Y = D.RAY_LANDS; GATE_X, GATE_Y = D.GATE; ALLEY_X = D.ALLEY[0]
for n, v in (("VhX", 0), ("VhY", 0), ("VhH", 0), ("VhL", 0), ("VhW", 0)): lst(n, [v] * VEHICLES)
for n in ("TgI", "TgE", "TgV", "TgH"): lst(n, [0] * 6)
for n in ("CX", "CY", "CH"): lst(n, [0] * CARS)                                                            # where each of the traffic is; at the station a car's lane says that
C_PX, C_UY, CAR_L, CAR_W = D.PPM, D.PPM * KY, 2.45, .95

# ================ room to stand ================
define(st, "street spot", ["x", "y", "grow"], code("""
    Ok = 1
    if x < 1 or x > X1 - 1 or y < 1 or y > Y1 - 1: Ok = 0; return
    Cell = floor(x / CELL) + floor(y / CELL) * GRID_W + 1; SpI = GrAt[Cell]
    for _ in range(GrN[Cell]):
        SpL = GrI[SpI]
        if x > BoxX0[SpL] - grow and x < BoxX1[SpL] + grow and y > BoxY0[SpL] - grow and y < BoxY1[SpL] + grow: Ok = 0; return
        SpI += 1
    for SpI in range(1, VEHICLES + 1):
        if VhL[SpI] > 0:
            if abs(x - VhX[SpI]) + abs(y - VhY[SpI]) < 9:
                SpF = (x - VhX[SpI]) * sin(VhH[SpI]) + (y - VhY[SpI]) * cos(VhH[SpI]); SpL = (x - VhX[SpI]) * cos(VhH[SpI]) - (y - VhY[SpI]) * sin(VhH[SpI])
                if abs(SpF) < VhL[SpI] + grow and abs(SpL) < VhW[SpI] + grow: Ok = 0; return
""", "x y grow"))
OUT_X, OUT_Y = round(BODY_X * PX / C_PX, 3), round(BODY_Y * PY / C_UY, 3)                                       # the pictures of people are as large here as at the station, the metres a little smaller
apart = lambda who, x, y: add(sq(div(sub(x, item("PX", who)), OUT_X)), sq(div(sub(y, item("PY", who)), OUT_Y)))
define(st, "clear of people", ["x", "y"], [if_(eq(V("Ok"), 1), [setv("SpI", 3), repeat(4, [if_(lt(item("PGh", V("SpI")), 97), [                                          # Marcus against everybody else; moving away always works
    setv("SpF", apart(V("SpI"), Arg("x"), Arg("y"))), if_(and_(lt(V("SpF"), 1), lt(V("SpF"), apart(V("SpI"), item("PX", 1), item("PY", 1)))), [setv("Ok", 0)])]), chv("SpI", 1)])])])

# ================ people who go where a scene sends them ================
define(st, "place person", ["who", "x", "y", "heading"], code("""
    PX[who] = x; PY[who] = y; PH[who] = heading; PGh[who] = 0; TgV[who] = 0; TgH[who] = heading; PFix[who] = ""; stand(who)
""", "who x y heading"))
WAY_X, WAY_Y = [], []                                                                                           # every path a scene uses, one after the other
def walk(who, points, speed, heading=0):                                                                          # a speed under 0 steps backwards
    """blocks that send a person along the points; he ends up facing the heading (degrees from east)"""
    first = len(WAY_X) + 1; WAY_X.extend(p[0] for p in points); WAY_Y.extend(p[1] for p in points)
    return [replace("TgI", who, first), replace("TgE", who, len(WAY_X)), replace("TgV", who, speed), replace("TgH", who, heading), replace("PFix", who, "")]
define(st, "dress person", ["who", "name", "look"], code("Name[who] = name; Look[who] = look; PFix[who] = ''", "who name look"))
# may he take the step to NX, NY? He waits for whoever is still walking across his way and has a higher number, so two never wait for each other. While the
# player has the controls, he waits for the car and for Marcus as well
define(st, "way free", ["who"], code("""
    Ok = 1
    if IS == "v": street_spot(NX, NY, .38)
    for SpI in range(1, 7):
        if SpI != who and PGh[SpI] < 97 and (SpI > who and TgV[SpI] != 0 or SpI == 1 and IS != "c"):
            SpF = sq((NX - PX[SpI]) / OUT_X) + sq((NY - PY[SpI]) / OUT_Y)
            if SpF < 1.02 and SpF < sq((PX[who] - PX[SpI]) / OUT_X) + sq((PY[who] - PY[SpI]) / OUT_Y): Ok = 0
""", "who"))
define(st, "move person", ["who"], code("""
    if TgV[who] != 0:
        I = TgI[who]; MovX = PathX[I] - PX[who]; MovY = PathY[I] - PY[who]; R = sqrt(sq(MovX) + sq(MovY)); S = abs(TgV[who]) * T
        if R > S:
            NX = PX[who] + MovX / R * S; NY = PY[who] + MovY / R * S; way_free(who)
            if Ok == 0: stand(who); return
            heading_of(MovX, MovY); PX[who] += MovX / R * S; PY[who] += MovY / R * S
            if TgV[who] > 0: turn_to(who, Q, .3 * DT); stride(who, S, 0)
            else: turn_to(who, TgH[who], .2); stride(who, 0 - S, 0)                                             # stepping back
        else:
            PX[who] = PathX[I]; PY[who] = PathY[I]
            if I == TgE[who]: TgV[who] = 0
            else: TgI[who] += 1
    else:
        turn_to(who, TgH[who], .16 * DT)
        if PFix[who] == "": stand(who)
""", "who"))
define(st, "street light", ["who"], code("""
    I = floor(PX[who] / LUX) + floor(PY[who] / LUX) * LUX_W + 1; R = .5 + .62 * Lux[I]; low(R, 1); ease(PL[who], R, .2)
    ease(PSx[who], (Lux[I - 1] - Lux[I + 1]) * .5, .15); ease(PSy[who], (Lux[I - LUX_W] - Lux[I + LUX_W]) * .5, .15)
""", "who"))

# ================ the camera: ahead of the car, further up the faster it goes ================
ZOOM_FOOT, ZOOM_CAR = D.ZOOM_FOOT, D.ZOOM_CAR
CAR_NEAR, LEAD, FAST = .84, .55, 11                                                                             # zoom in a standing car; seconds it looks ahead; speed at which it is all the way up
define(st, "street camera", ["rate"], code("""
    NX = CamX; NY = CamY; Q = 0; R = 0
    if IS == "v":
        FocX = CarX; FocY = CarY; S = Speed / FAST; low(S, 1); FocZ = CAR_NEAR - (CAR_NEAR - ZOOM_CAR) * S
        if full_motion(): Q = CVX * LEAD; R = CVY * LEAD * .8
    if IS == "w":
        FocX = PX[1]; FocY = PY[1]; FocZ = ZOOM_FOOT
        if full_motion(): Q = VX * .5; R = VY * .4
    S = rate * DT; low(S, 1); ease(LeadX, Q, S * .17); ease(LeadY, R, S * .17); ease(Zm, FocZ, S * .15)
    UX = C_PX * Zm; UY = C_UY * Zm
    Q = FocX + LeadX; high(Q, SCR_HW / UX); low(Q, X1 - SCR_HW / UX); ease(CamX, Q, S)
    R = FocY + LeadY; high(R, SCR_HH / UY); low(R, Y1 - SCR_HH / UY); ease(CamY, R, S)
    if Shake > .02: Shake = Shake * .8; CamX += (rnd(1, 100) - 50) * Shake / UX * .12; CamY += (rnd(1, 100) - 50) * Shake / UX * .12
    scrolled(); TCell = floor(CamX / CELL) + floor(CamY / CELL) * GRID_W
""", "rate"))

# ================ which tiles are in view ================
# A clone does not belong to a tile but to a slot: two tiles that can be in view together never share one. So a dozen clones show the whole district.
VIEW_X, VIEW_Y = SCR_HW / (C_PX * ZOOM_CAR) + .4, SCR_HH / (C_UY * ZOOM_CAR) + .4
def slots(kind):
    ns = Dr.tiles(kind); half = {n: (Dr.TILES[n][0] / 2 / C_PX, Dr.TILES[n][1] / 2 / C_UY) for n in ns}; box = {n: (Dr.TILES[n][2] - h[0], Dr.TILES[n][3] - h[1], Dr.TILES[n][2] + h[0], Dr.TILES[n][3] + h[1]) for n, h in half.items()}
    cells = [[n for n in ns if touches(box[n], (i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL), VIEW_X, VIEW_Y)] for j in range(GRID_H) for i in range(GRID_W)]
    slot = {}; near = {n: set() for n in ns}
    for c in cells:
        for n in c: near[n].update(c)
    for n in ns: slot[n] = next(k for k in range(99) if k not in {slot[m] for m in near[n] if m in slot})
    count = max(slot.values()) + 1; at = [0] * (count * len(cells))
    for i, c in enumerate(cells):
        for n in c: at[i * count + slot[n]] = ns.index(n) + 1
    return ns, count, at
GROUND, GROUND_N, ground_at = slots("ground"); OVER, OVER_N, over_at = slots("over"); lst("GroundAt", ground_at); lst("OverAt", over_at)
LOADS = math.ceil(max(len(GROUND) / GROUND_N, len(OVER) / OVER_N)) + 3                                           # frames in which every tile is drawn once

# ================ down the stairs ================
# He walks down, the picture goes black, and behind a card the station's clones make way for the street's and every tile is drawn once.
define(st, "scene stairs", [], code("""
    if Area == 1:
        S = .045 * DT; MovX = 0; MovY = 1.17 - PY[1]                                                               # first level with the gap in the railing, then through it and down
        if abs(MovY) < .1 or PX[1] < 4.9: MovX = -1
        elif PX[1] > 5.4: MovX = 5.2 - PX[1]
        if PX[1] > 1.7: R = sqrt(sq(MovX) + sq(MovY)); heading_of(MovX, MovY); turn_to(1, Q, .3); PX[1] += MovX / R * S; PY[1] += MovY / R * S; stride(1, S, 1)
        if PX[1] < 4.4: PGh[1] = 100 * (4.4 - PX[1]) / 2.7
        low(PGh[1], 100)
        if PX[1] < 3.7: ease(Black, 0, .2)
        if PX[1] < 1.8 or IT > 12: Black = 0; Card = "title2"; loud("relay"); broadcast("Leave Station"); Area = 2; begin_street(); broadcast("Start Street")
    else:
        if Loading > 0:
            Loading += 1
            if Loading > LOADS + 1: Loading = 0
        if IT > 5 or IT > 3.6 and pressed(): to_scene("w"); objective(6)
"""))
