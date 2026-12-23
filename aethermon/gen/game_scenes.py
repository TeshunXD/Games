# Scenes and talk: carries out the screenplay in words.py, and everything that shows on top of the world while you walk about.
#
# A scene is a row of steps in the lists SOp and SA..SE. `begin step` starts the one at Pc; Stay says what it waits for ("" = nothing, go on at once).
# All walks in scenes are worked out here, while building, round everything solid, so nobody walks through a wall and every scene comes to its end.
# Md, what goes on in the adventure:  f you walk   s a scene   n the Trainer Card is filled in   c choosing   b the duel   d through a door   p the pause menu   e the end card

# ================ places the scenes need besides those of the world ================
def spot(k, n, at=None):
    """a place by its name; `at` is used when the world has no such name"""
    if not isinstance(n, str): return n
    return SPOT[k].get(n) or SPOT[k].setdefault(n, at)
for k, n, at in (("valley", "keeper", (90.6, 37.0)), ("valley", "keeper_aside", (90.6, 38.0)), ("valley", "baker", (105.5, 19.4)), ("valley", "girl", (122.4, 32.6)), ("valley", "jake_gate", (67.2, 76.2)), ("valley", "gate_boy", (65.4, 75.6)),
                 ("valley", "bridge_back", (92.2, 35.4)), ("valley", "window", (98.6, 43.9)), ("valley", "fountain", (118, 34.0)), ("valley", "cave", (111, 73.4)), ("valley", "gate_sign", (64.4, 76.2)),
                 ("kitchen", "mom_home", (7.4, 7.3)), ("kitchen", "dad_home", (9.4, 5.2)), ("kitchen", "counter", (5.6, 7.7)), ("kitchen", "stove", (11.2, 7.5)), ("kitchen", "cabinet", (1.3, 3.0)),
                 ("lab", "machine", (18.0, 11.2)), ("lab", "finds", (19.0, 2.0)), ("lab", "board", (18.0, 8.5))): spot(k, n, at)
try: import layout as La; SIGN_AT = {s[0]: (s[1], s[2]) for s in La.SIGNS}
except ImportError: SIGN_AT = {}
for n, s, at in (("sign_bridge", "bridge_east", (90.4, 38.9)), ("sign_route", "bridge_west", (73.8, 38.9)), ("sign_dig", "dig", (107.2, 66.6)), ("sign_lab", "lab", (129.9, 56.4)), ("sign_lane", "lane", (114.3, 45.2))): spot("valley", n, SIGN_AT.get(s, at))

# ================ the screenplay, step by step ================
OPS = ["say", "dark", "here", "skip", "cam", "glide", "cam to", "frame", "follow", "pause", "sound", "bed", "stand", "walk", "all", "look", "face", "mark", "lead", "mode", "card", "give", "heal", "step", "if new", "if step", "if lost", "jump", "goto", "end"]
O_ = {n: i + 1 for i, n in enumerate(OPS)}; const(**{"O_" + n.replace(" ", "_").upper(): i for n, i in O_.items()})
steps = []; SCENE_AT = {}; paX = []; paY = []; LEAD = {}
def add_path(pts): a = len(paX) + 1; [(paX.append(round(p[0], 3)), paY.append(round(p[1], 3))) for p in pts]; return a, len(paX)
START_OF = {"jake": ("valley", {"boy": "home_door"}), "lab": ("lab", {"boy": "door", "jake": "jake", "mom": "mom", "dad": "dad"}), "duel": ("lab", {"jake": "jake"}), "gifts": ("lab", {"prof": "prof"}), "bridge": ("valley", {}), "gate": ("valley", {}), "dig": ("valley", {"mom": "dig_mom", "dad": "dig_dad"})}
GIFTS = ["dex", "shard", "balls", "tonics"]; MODES_USED = set()
def compile_scene(name, lines):
    SCENE_AT[name] = len(steps) + 1; place, at = START_OF.get(name, ("bedroom", {})); at = {w: spot(place, s) for w, s in at.items()}; labels = {}; wants = []
    def step(op, *a): steps.append([O_[op], *a, *[0] * (5 - len(a))])
    for l in lines + [("end",)]:
        op, a = l[0], list(l[1:])
        if op == "label": labels[a[0]] = len(steps) + 1; continue
        if op == "say": step("say", A_.get(a[0], {"": 0, "sign": NA + 1, "note": NA + 2}.get(a[0])), a[1])
        elif op == "here": place = a[0]; step(op, P_[place])
        elif op in ("skip", "if new", "if lost", "jump"): step(op); wants.append((len(steps) - 1, 1, a[0]))
        elif op == "if step": step(op, 0, a[0], a[1]); wants.append((len(steps) - 1, 1, a[2]))
        elif op == "goto": step(op, a[0])
        elif op in ("cam", "glide", "cam to", "frame"): p = spot(place, a[0]); step(op, *p, *a[1:])
        elif op == "stand": at[a[0]] = spot(place, a[1]); step(op, A_[a[0]], P_[place], *at[a[0]], a[2])
        elif op == "walk":
            who, to, face, speed, gone = (a + [None] * 5)[:5]; to = spot(place, to); p = way(place, at[who], to) if who in at else [to]; at[who] = to; i, j = add_path(p)
            step(op, A_[who], i, j, speed or 1.9, (100 if gone else 0) + (face if face is not None else -1))
        elif op in ("look",): step(op, A_[a[0]], A_[a[1]])
        elif op == "face": step(op, A_[a[0]], a[1])
        elif op == "mark": at["boy"] = spot(place, a[0]); step(op, *at["boy"], a[1])
        elif op == "give": step(op, 0 if a[0] == "none" else GIFTS.index(a[0]) + 1)
        elif op == "lead":
            for w in ("mom", "dad"): LEAD[w] = add_path(way(place, at[w], spot(place, "lab_door"), avoid=[spot(place, "dig")]))
            step(op)
        else: step(op, *a)
    for i, j, l in wants: steps[i][j] = labels[l] if l else 0
for n, l in Wo.SCENES.items(): compile_scene(n, l)
for s in steps:
    if s[0] == O_["goto"]: s[1] = SCENE_AT[s[1]]
for i, n in enumerate(("SOp", "SA", "SB", "SC", "SD", "SE")): st.lst(n, [s[i] for s in steps])
st.lists["PaX"] = ("l_PaX", paX); st.lists["PaY"] = ("l_PaY", paY)

# who stands where at which step of the story; the scenes people and things start; doors; scenes that start by themselves
def rows_of(names, rows): [st.lst(n, [r[i] for r in rows]) for i, n in enumerate(names.split())]
stand = [(a, b, A_[w], P_[k], *spot(k, s), h) for (a, b), w, k, s, h in Wo.STAND]; rows_of("StA StB StW StP StX StY StH", stand)
things = [(P_[k], *spot(k, s), r, SCENE_AT["see " + n]) for n, k, s, r, _, _ in Wo.THINGS]; rows_of("ThP ThX ThY ThR ThS", things)
st.lst("TaS", [0] + [SCENE_AT["talk " + a] for a in ACTORS[1:]])
doors = [(P_[k], *spot(k, s), 1 if n else -1, P_[t], *spot(t, ts), h) for k, s, n, t, ts, h in Wo.DOORS]; rows_of("DoP DoX DoY DoD DoT DoTX DoTY DoTH", doors); LAB_DOOR = [i for i, d in enumerate(Wo.DOORS) if d[3] == "lab"][0] + 1
starts = [(a, b, P_[k], *box, SCENE_AT[s]) for (a, b), k, box, s in Wo.STARTS]; rows_of("BeA BeB BeP BeL BeD BeR BeU BeS", starts)
for (a, b), w, k, s, h in Wo.STAND: assert "rows" not in WORLD[k] or fits(k, *spot(k, s), BODY - .02), ("somebody would stand in something", w, k, s, spot(k, s))
for d in Wo.DOORS: assert fits(d[0], *spot(d[0], d[1]), BODY - .02), d
const(NST=len(stand), NTH=len(things), NDO=len(doors), NBE=len(starts), LAB_DOOR=LAB_DOOR, S_WAKE=SCENE_AT["wake"], S_LOCKED=SCENE_AT["lab locked"], MOM=A_["mom"], DAD=A_["dad"], JAKE=A_["jake"], MOM_A=LEAD["mom"][0], MOM_Z=LEAD["mom"][1], DAD_A=LEAD["dad"][0], DAD_Z=LEAD["dad"][1])

# ================ pictures ================
draw_pic("bubble", Ui.bubble()); draw_pic("arrow", Ui.more_arrow()); draw_pic("answer1", Ui.answer(0)); draw_pic("answer2", Ui.answer(1))
for n in Ui.TAILS: draw_pic("tail%d" % n, Ui.tail(n))
st.lst("Tail", Ui.TAILS); draw_pic("e_talk", Ui.prompt("Talk")); draw_pic("e_look", Ui.prompt("Look")); [draw_pic("place_%d" % (i + 1), Ui.place_sign(*s)) for i, s in enumerate(Wo.PLACE_SIGNS)]; draw_pic("needle", Ui.needle()); draw_pic("marker", Ui.marker())
def gift(name, folder, w, h): return art(folder, name, w, h, base="")
gift("card_dex", "mons", 240, 170); gift("keepsake", "mons", 260, 260)
if "tonic" in index("mons"): gift("tonic", "mons", 120, 120)
else: draw_pic("tonic", Ui.tonic())
st.lst("GiC", [PICS[n] for n in ("card_dex", "keepsake", "ball_0", "tonic")])
SPEAKERS = [Wo.WHO[a] for a in ACTORS] + [Wo.WHO["sign"], Wo.WHO["note"]]; st.lst("WhoN", SPEAKERS)
# objectives: one picture each, found by step and place
ob = {}; ObC, ObX, ObY = [0] * 32, [0] * 32, [0] * 32
for (a, b), k, s, where in Wo.OBJECTIVES:
    if s not in ob: draw_pic("ob%d" % len(ob), Ui.objective(s)); ob[s] = len(gm.costumes)
    for q in range(a, b + 1): i = q * 4 + P_[k] - 1; ObC[i] = ob[s]; ObX[i], ObY[i] = spot(k, where)
st.lst("ObC", ObC); st.lst("ObX", ObX); st.lst("ObY", ObY); draw_pic("ob_route", Ui.objective(Wo.ROUTE))
# the way along Route 1, for the needle: from the bridge round the mesa to the gate
track = [spot("valley", "bridge_w")] + way("valley", spot("valley", "bridge_w"), spot("valley", "gate_boy"), r=.9); st.lst("RoX", [round(p[0], 1) for p in track]); st.lst("RoY", [round(p[1], 1) for p in track])
# the map in the corner: the valley's own picture, small
def small_map():
    e = WORLD["valley"]; k = 168 / e["w"]; W, H = 168, round(e["h"] * k * MY_ / MX_); im = e["map"].resize((W * 2, H * 2), Image.LANCZOS); m = Image.new("L", (W * 8, H * 8), 0)
    from PIL import ImageDraw
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W * 8 - 1, H * 8 - 1), 48, fill=255); im = im.convert("RGBA"); im.putalpha(m.resize(im.size, Image.LANCZOS)); b = io.BytesIO(); im.save(b, "WEBP", quality=88)
    add_pic("map", Ui.svg(W + 8, H + 8, Ui.rect(0, 0, W + 8, H + 8, 15, "#1c1c1c") + '<image x="4" y="4" width="%d" height="%d" xlink:href="data:image/webp;base64,%s"/>' % (W, H, base64.b64encode(b.getvalue()).decode())).encode(), W + 8, H + 8, 4, H + 4); return k
MAP_K = small_map(); draw_pic("map_arrow", Ui.map_arrow()); draw_pic("map_dot", Ui.dot(5, Ui.MINT)); [draw_pic("%s%d" % (n, on), Ui.menu_tab(on, k)) for n, k in (("esc", "Esc"), ("tab", "Tab")) for on in (0, 1)]
st.var("HasTab", 0)                                      # 1 on the packaged page, which passes Tab on (tests/package.js)
HUD_ART = (PICS["bubble"], PICS["tab1"])

# ================ state ================
for n in ("talk", "alarm", "tap", "door_open", "door_shut", "gift", "heal"): add_sound(gm, n)
var("Md Pc Op OpT Stay SkipTo Dark DarkTo DarkV CamM C0X C0Y C0Z C1X C1Y C1Z CamT CamD Say Who Line Lines LineTop TyD TyE TyS Low Ask Yes Gift GiftT CardOn CardZ Near NearD TalkA HudG Door Hurry TabH GoalX GoalY Leg Area AreaT HeadX HeadY BubY")
lists("GlC GlX GlL")
const(TALK_ROOM=Ui.TALK_ROOM, TALK_L=sx(Ui.BUBBLE[0] + Ui.TALK_X), BU_X=sx(Ui.BUBBLE[0]), BU_Y=sy(Ui.BUBBLE[1]), BU_LOW=sy(Ui.BUBBLE_LOW), BU_H=Ui.BUBBLE[3], BU_W=Ui.BUBBLE[2], LINE1=Ui.TALK_LINES[0], LINE_D=Ui.TALK_LINES[1] - Ui.TALK_LINES[0], NAME_L=Ui.NAME_LINE,
      ASK_X=sx(Ui.ASK[0]), ASK_Y=sy(Ui.ASK[1]), ASK_YL=sy(Ui.ASK_LOW), NTAIL=len(Ui.TAILS), NGIFT=len(GIFTS), MAP_K=MAP_K, MAP_KY=MAP_K * MY_ / MX_, MAP_X=sx(22), MAP_Y=sy(520), NLEG=len(track), TAB_X=sx(Ui.MENU_TAB[0]), TAB_Y=sy(Ui.MENU_TAB[1]), ROUTE_X=88.0)

# ================ speech ================
# one line of speech: the names go in, then every letter gets its place, broken into lines that fit
proc("lay", "raw", """
    Line = ""
    for J in range(1, length(raw) + 1):
        Txt = letter(J, raw)
        if Txt == "^": Txt = Name
        if Txt == "&": Txt = MonN[Mon]
        if Txt == "@": Txt = MonT[Mon]
        if Txt == "$": Txt = MonN[FOE]
        Line = join(Line, Txt)
    wipe(GlC); wipe(GlX); wipe(GlL); X = 0; P = 0; W = 0; Lines = 1; Q = 1
    for J in range(1, length(Line) + 1):
        glyph(letter(J, Line))
        if letter(J, Line) == " ": X += Adv[N]; W = X; Q = len(GlC) + 1
        else:
            if P > 0: X += Kern[(P - 1) * NG + N]
            push(GlC, G0 + N); push(GlX, X); push(GlL, Lines); X += Adv[N]
            if X * TALKK > Room and W > 0:
                Lines += 1
                for K in range(Q, len(GlC) + 1): GlX[K] = GlX[K] - W; GlL[K] = Lines
                X -= W; W = 0
        P = N
""")
proc("next page", "", """
    while TyE < len(GlC) and GlL[TyE + 1] < LineTop + 3: TyE += 1
""")
proc("speak", "who text", """
    Room = TALK_ROOM; lay(text); Who = who; Say = 1; Ask = 0; TyD = 0; TyE = 0; TyS = 0; LineTop = 1; next_page(); Low = 0
    if who > 0 and who < NA + 1:
        find_head()
        if HeadY > 96 or CardOn == 1: Low = 1
""")
proc("find head", "", """
    HeadX = (AX[Who] - CamX) * UX; HeadY = (AY[Who] - CamY) * UY + AcT[Who] * Zm
""")
proc("talk on", "dt", """
    if TyD < TyE:
        TyD += dt * 44; low(TyD, TyE)
        if floor(TyD / 3) > TyS: TyS = floor(TyD / 3); play("talk")
""")
# the key that goes on: first the whole line at once, then the next one
proc("press on", "", """
    if TyD < TyE: TyD = TyE
    else:
        if TyE < len(GlC): LineTop += 3; next_page()
        else:
            if Ask == 0: Say = 0
""")
proc("write who", "s x y", """
    X = x; P = 0
    for J in range(1, length(s) + 1):
        glyph(letter(J, s))
        if P > 0: X += Kern[(P - 1) * NG + N] * GL2
        if not letter(J, s) == " ": put(N0 + N, X, y, 100, 0, 0, 0)
        X += Adv[N] * GL2; P = N
""".replace("GL2", "%g" % (GLYPH2 / 100)))
proc("tail", "x y", """
    # from the speaker's head to the bubble: x, y is where it goes into it
    P = x - HeadX; Q = y - HeadY; W = sqrt(P * P + Q * Q); K = 1
    if W > 26:
        while K < NTAIL and Tail[K] < W: K += 1
        if P == 0: X = 90 - 180 * (Q < 0)
        else: X = atan(Q / P) + 180 * (P < 0)
        put(pic("tail60") + K - 1, HeadX, HeadY, W / Tail[K] * 100, 0, 0, 0 - X)
""")
proc("draw talk", "", """
    Q = BU_Y
    if Low == 1: Q = BU_LOW
    BubY = Q
    if Who > 0 and Who < NA + 1 and Md == "s" and CardOn == 0:
        find_head(); HeadY += 5; X = HeadX * .8; high(X, BU_X + 60); low(X, BU_X + BU_W - 60)
        if Low == 1:
            HeadY = (AY[Who] - CamY) * UY - 6
            tail(X, BU_LOW - 6)
        else: tail(X, BU_Y - BU_H + 6)
    put(pic("bubble"), BU_X, BubY, 100, 0, 0, 0)
    if Who > 0:
        Txt = WhoN[Who]
        if Who == 1:
            Txt = Name
            if Name == "": Txt = "NOBODY"
        write_who(Txt, TALK_L, BubY - NAME_L)
    W = BubY - LINE1 + 13 * (Who == 0)
    if TyE > 0:
        for J in range(1, floor(TyD) + 1):
            if GlL[J] > LineTop - 1: put(GlC[J], TALK_L + GlX[J] * TALKK, W - LINE_D * (GlL[J] - LineTop), TALK_PC, 0, -66, 0)
    if TyD == TyE:
        if Ask == 0: put(pic("arrow"), BU_X + BU_W - 34, BubY - BU_H + 20, 100, 0, 0, 0)
        else:
            if TyE == len(GlC): put(pic("answer1") + Yes - 1, ASK_X, ASK_Y - (ASK_Y - ASK_YL) * Low, 100, 0, 0, 0)
""".replace("NOBODY", Wo.NOBODY))

# ================ scenes ================
proc("begin scene", "n", """
    Md = "s"; Pc = n; Stay = ""; VelX = 0; VelY = 0; AW[1] = 0; Say = 0; Hurry = 0
""")
proc("walk along", "i first last speed", """
    AI[i] = first; AZ[i] = last; AV[i] = speed; AL[i] = 0; AE[i] = 0; AF[i] = -1
""")
proc("glide to", "x y zoom secs", """
    C0X = CamX; C0Y = CamY; C0Z = Zm; C1X = x; C1Y = y; C1Z = zoom; CamT = 0; CamD = secs; CamM = 1
""")
# everybody to where the story has them now; the player stays
proc("settle", "", """
    for I in range(2, NA + 1): AP[I] = 0; AV[I] = 0; AW[I] = 0; AL[I] = 0
    for I in range(1, NST + 1):
        if Step > StA[I] - 1 and Step < StB[I] + 1:
            K = StW[I]; AP[K] = StP[I]; AX[K] = StX[I]; AY[K] = StY[I]; AH[K] = StH[I]; AG[K] = StH[I]; AB[K] = StH[I]
    if Step == 3 and Place == VALLEY: lead_on()
""")
# they lead the way to the lab, starting from the point of their way that is nearest to you
proc("lead on", "", """
    K = MOM_A; W = 99999
    for I in range(MOM_A, MOM_Z + 1):
        P = sq(PaX[I] - AX[1]) + sq(PaY[I] - AY[1])
        if P < W: W = P; K = I
    walk_along(MOM, K + 1, MOM_Z, 2.6); walk_along(DAD, DAD_A, DAD_Z, 2.6)
    if K < MOM_Z:
        AP[MOM] = VALLEY; AX[MOM] = PaX[K]; AY[MOM] = PaY[K]; AP[DAD] = VALLEY; AI[DAD] = 0
        W = 99999
        for I in range(DAD_A, DAD_Z):
            P = sq(PaX[I] - AX[MOM]) + sq(PaY[I] - AY[MOM])
            if P < W and I > DAD_A: W = P; K = I
        AX[DAD] = PaX[K - 1] ; AY[DAD] = PaY[K - 1]; AI[DAD] = K
        AL[MOM] = 1; AL[DAD] = 1; AE[MOM] = 1; AE[DAD] = 1
    else: AP[MOM] = 0; AP[DAD] = 0; AV[MOM] = 0; AV[DAD] = 0
""")
# health and all uses back to full
proc("heal", "", """
    stats(Mon, Level); Health = SMax
    for K in range(1, 5): Uses[K] = MvU[(Mon - 1) * 4 + K]
""")
proc("next step", "", 'Stay = ""; Pc += 1')
proc("begin step", "", """
    Op = SOp[Pc]; OpT = 0; I = SA[Pc]
    if Op == O_SAY: speak(I, SB[Pc]); Stay = "say"; return
    if Op == O_LOOK: heading_to(AX[SB[Pc]] - AX[I], AY[SB[Pc]] - AY[I]); AG[I] = P; next_step(); return
    if Op == O_WALK:
        walk_along(I, SB[Pc], SC[Pc], SD[Pc]); AE[I] = SE[Pc] > 50; AF[I] = SE[Pc] - 100 * AE[I]; next_step(); return
    if Op == O_ALL: Stay = "all"; return
    if Op == O_PAUSE: Stay = "pause"; return
    if Op == O_IF_STEP:
        next_step()
        if Step > SB[Pc - 1] - 1 and Step < SC[Pc - 1] + 1: Pc = I
        return
    if Op == O_IF_LOST:
        next_step()
        if Duel == 2: Pc = I
        return
    if Op == O_IF_NEW:
        next_step()
        if not Name == "": Pc = I
        return
    if Op == O_JUMP or Op == O_GOTO: Pc = I; return
    if Op == O_FACE: AG[I] = SB[Pc]; next_step(); return
    if Op == O_STAND: AP[I] = SB[Pc]; AX[I] = SC[Pc]; AY[I] = SD[Pc]; AH[I] = SE[Pc]; AG[I] = SE[Pc]; AV[I] = 0; AW[I] = 0; next_step(); return
    if Op == O_MARK: Stay = "mark"; return
    if Op == O_SOUND: play(I); next_step(); return
    if Op == O_DARK:
        DarkTo = I; DarkV = SB[Pc]
        if DarkV == 0: Dark = I
        Stay = "dark"; return
    if Op == O_HERE:
        Place = I; Zm = PlZ[Place]; lens(); InGrass = 0; warm_place()
        if Step == 0: AP[1] = 0
        settle(); next_step(); return
    if Op == O_SKIP: SkipTo = I; SkipH = 0; next_step(); return
    if Op == O_CAM: warm_view(I, SB[Pc]); warm_view(SA[Pc + 2], SB[Pc + 2]); CamX = I; CamY = SB[Pc]; Zm = SC[Pc]; lens(); hold_camera(); glide_to(CamX, CamY, Zm, 1); next_step(); return
    if Op == O_GLIDE: glide_to(I, SB[Pc], SC[Pc], SD[Pc]); Stay = "glide"; return
    if Op == O_CAM_TO: glide_to(I, SB[Pc], Zm, SC[Pc]); next_step(); return
    if Op == O_FRAME: glide_to(I, SB[Pc], SC[Pc], SD[Pc]); CamM = 2; next_step(); return
    if Op == O_FOLLOW: CamM = 0; follow(1); next_step(); return
    if Op == O_BED: Bed = I; next_step(); return
    if Op == O_LEAD:
        AI[MOM] = MOM_A; walk_along(MOM, MOM_A, MOM_Z, 2.6); walk_along(DAD, DAD_A, DAD_Z, 2.6); AL[MOM] = 1; AL[DAD] = 1; AE[MOM] = 1; AE[DAD] = 1; next_step(); return
    if Op == O_MODE: Md = I; Stay = "mode"; Say = 0; begin_mode(); return
    if Op == O_CARD: CardOn = I; CardZ = 1.25; next_step(); return
    if Op == O_HEAL: heal(); next_step(); return
    if Op == O_STEP: Step = I; keep_here(); write_save(); next_step(); return
    if Op == O_GIVE:
        Gift = I; GiftT = 0; Say = 0
        if I > 0: play("gift")
        if I == 1: high(Seen, 7)
        if I == 2: Shard = 1
        if I == 3: Balls = 5
        if I == 4: Tonics = 2
        SvX[Slot] = 1; next_step(); return
    # the end of the scene
    Md = "f"; CamM = 0; SkipTo = 0; Gift = 0; CardOn = 0
    if TalkA > 0 and AV[TalkA] == 0: AG[TalkA] = AB[TalkA]
    TalkA = 0
""")
# the step that is on: is it over?
proc("scene on", "dt", """
    OpT += dt
    if Stay == "say":
        talk_on(dt)
        if Say == 0: next_step()
    if Stay == "pause" and OpT > SA[Pc]: next_step()
    if Stay == "glide" and CamT == CamD: next_step()
    if Stay == "dark" and Dark == DarkTo: next_step()
    if Stay == "mark": to_mark(dt)
    if Stay == "all":
        K = 0
        for J in range(1, NA + 1): K += AV[J] > 0 and AL[J] == 0 and AP[J] == Place
        if K == 0: next_step()
    K = 0
    while Stay == "" and Md == "s" and K < 40: begin_step(); K += 1
""")
# the player goes to where a scene needs him, the ordinary way, and is put there if that takes too long
proc("to mark", "dt", """
    MvX = SA[Pc] - AX[1]; MvY = SB[Pc] - AY[1]; Q = sqrt(MvX * MvX + MvY * MvY); W = WALKS * dt
    if Q < W + .02 or OpT > 2.2:
        AX[1] = SA[Pc]; AY[1] = SB[Pc]; AW[1] = 0; AG[1] = SC[Pc]; next_step()
    else: heading_to(MvX, MvY); AG[1] = P; walk_me(MvX / Q * W, MvY / Q * W)
""")
proc("keep here", "", """
    SafeP = Place; SafeX = AX[1]; SafeY = AY[1]; SafeH = floor(AH[1])
""")
proc("move camera", "", """
    if CamM == 0: follow(clamp(DT * 6))
    else:
        CamT += DT; low(CamT, CamD); Q = CamT / CamD; Q = Q * Q * (3 - 2 * Q)
        CamX = C0X + (C1X - C0X) * Q; CamY = C0Y + (C1Y - C0Y) * Q; Zm = C0Z + (C1Z - C0Z) * Q; lens()
        if CamM == 1: hold_camera()
""")
# what is about to be seen, drawn once in the dark: the pictures round a point, everybody who is here
proc("warm view", "x y", """
    for I in range(GrA[Place], GrA[Place] + GrN[Place]): warm_tile(I, x, y, 1.2)
    for I in range(OvA[Place], OvA[Place] + OvN[Place]): warm_tile(I, x, y, 1.2)
""")
proc("warm tile", "i x y more", """
    if TiX[i] < x + HX + more and TiX[i] + TiW[i] > x - HX - more and TiY[i] > y - HY - more and TiY[i] - TiH[i] < y + HY + more and Warm[TiC[i]] == 0: warm_up(TiC[i], TiC[i])
""")
proc("warm place", "", """
    Zm = PlZ[Place]; lens(); X = AX[1]; Y = AY[1]
    if PlW[Place] < 2 * HX: X = PlW[Place] / 2
    if PlH[Place] < 2 * HY: Y = PlH[Place] / 2
    warm_view(X, Y)
    for J in range(1, NA + 1):
        if J == 1 or AP[J] == Place or Place == VALLEY and J < 5: warm_up(AcC[J], AcC[J] + AcH[J] * AcN[J] - 1)
""")
# while you walk: the pictures a little ahead, one of them a frame at the most
proc("look ahead", "", """
    if LookI < 1 or LookI > GrN[Place] + OvN[Place]: LookI = 1
    for _ in range(1, 5):
        if LookI < GrN[Place] + 1: warm_tile(GrA[Place] + LookI - 1, CamX, CamY, 5)
        else:
            if LookI < GrN[Place] + OvN[Place] + 1: warm_tile(OvA[Place] + LookI - GrN[Place] - 1, CamX, CamY, 5)
        LookI += 1
"""); var("LookI Y")
proc("skip scene", "", """
    if SkipTo > 0 and Dark < 1: Pc = SkipTo; SkipTo = 0; Stay = ""; Dark = 1; DarkTo = 1; play("ui_ok"); Lock = 1
""")

# ================ walking about ================
# what E would do here: Near = 1 to NA somebody to talk to, 100 and more something to look at
proc("look around", "", """
    Near = 0; NearD = 99
    for I in range(2, NA + 1):
        if AP[I] == Place:
            P = sqrt(sq(AX[I] - AX[1]) + sq(AY[I] - AY[1]))
            if P < 1.7 and P - .5 < NearD: NearD = P - .5; Near = I
    for I in range(1, NTH + 1):
        if ThP[I] == Place:
            P = sqrt(sq(ThX[I] - AX[1]) + sq(ThY[I] - AY[1]))
            if P < ThR[I] and P < NearD: NearD = P; Near = 100 + I
""")
proc("use near", "", """
    if Near > 100: heading_to(ThX[Near - 100] - AX[1], ThY[Near - 100] - AY[1]); play("ui_move"); begin_scene(ThS[Near - 100])
    else:
        TalkA = Near; heading_to(AX[1] - AX[Near], AY[1] - AY[Near]); AG[Near] = P; AW[Near] = 0
        heading_to(AX[Near] - AX[1], AY[Near] - AY[1]); play("ui_move"); begin_scene(TaS[Near])
    AG[1] = P; keep_here()
""")
proc("use door", "i", """
    if i == LAB_DOOR and Step < 3: begin_scene(S_LOCKED); return
    Md = "d"; Door = i; DarkTo = 1; DarkV = .28; play("door_open"); AW[1] = 0
""")
proc("through", "", """
    Place = DoT[Door]; AP[1] = Place; AX[1] = DoTX[Door]; AY[1] = DoTY[Door]; AH[1] = DoTH[Door]; AG[1] = AH[1]; VelX = 0; VelY = 0; Door = 0; Md = "f"; InGrass = 0; HidG = 0
    Fresh = 1; Rest = 0; settle(); follow(1); keep_here(); write_save(); warm_place(); play("door_shut"); DarkTo = 0; DarkV = .28
""")
proc("walk on", "", """
    free_walk(); look_around(); keep_here(); J = 0
    for I in range(1, NDO + 1):
        if DoP[I] == Place and abs(DoX[I] - AX[1]) < 1.5 and abs(DoY[I] - AY[1]) < 1.2:
            J = 1
            if abs(DoX[I] - AX[1]) < .62 and abs(DoY[I] - AY[1]) < .5 and MvD == DoD[I] and Md == "f": use_door(I)
    if J == 0: Fresh = 0
    for I in range(1, NBE + 1):
        if BeP[I] == Place and Step > BeA[I] - 1 and Step < BeB[I] + 1 and AX[1] > BeL[I] and AX[1] < BeR[I] and AY[1] > BeD[I] and AY[1] < BeU[I] and Md == "f": begin_scene(BeS[I])
""")

# ================ what is drawn on top ================
proc("find goal", "", """
    K = Step * 4 + Place; N = ObC[K]; GoalX = ObX[K]; GoalY = ObY[K]
    if Step == 6 and Place == VALLEY and AX[1] < ROUTE_X:
        # beyond the bridge: the next bend of the track
        N = pic("ob_route"); W = 99999
        for I in range(1, NLEG):
            P = clamp(((AX[1] - RoX[I]) * (RoX[I + 1] - RoX[I]) + (AY[1] - RoY[I]) * (RoY[I + 1] - RoY[I])) / (sq(RoX[I + 1] - RoX[I]) + sq(RoY[I + 1] - RoY[I])))
            Q = sq(RoX[I] + (RoX[I + 1] - RoX[I]) * P - AX[1]) + sq(RoY[I] + (RoY[I + 1] - RoY[I]) * P - AY[1])
            if Q < W: W = Q; Leg = I + 1 + (P > .93 and I < NLEG - 1)
        GoalX = RoX[Leg]; GoalY = RoY[Leg]
""")
proc("draw hud", "", """
    find_goal(); Q = 100 - 100 * HudG
    if N > 0:
        put(N, 0, -236, 100, Q, 0, 0); P = GoalX - AX[1]; K = (GoalY - AY[1]) * .883
        if P == 0: W = 90 - 180 * (K < 0)
        else: W = atan(K / P) + 180 * (P < 0)
        put(pic("needle"), 26 - ObW[where(ObK, N)], -236, 100, Q, 0, 0 - W)
        if abs(GoalX - CamX) < HX - .5 and GoalY < CamY + HY - 3 and GoalY > CamY - HY + 2 and not (Step == 6 and Place == VALLEY and Leg < NLEG and AX[1] < ROUTE_X) and P * P + K * K > 1.5: put(pic("marker"), (GoalX - CamX) * UX, (GoalY - CamY) * UY + 76 + 3 * sin(Clock * 300), 100, Q, 0, 0)
    if Place == VALLEY:
        put(pic("map"), MAP_X, MAP_Y, 100, Q, 0, 0)
        if N > 0: put(pic("map_dot"), MAP_X + GoalX * MAP_K, MAP_Y + GoalY * MAP_KY, 100, Q, 0, 0)
        put(pic("map_arrow"), MAP_X + AX[1] * MAP_K, MAP_Y + AY[1] * MAP_KY, 100, Q, 0, 0 - AH[1] * 22.5)
    put(pic("esc0") + TabH + 2 * HasTab, TAB_X, TAB_Y, 100, Q, 0, 0)
    if AreaT > 0: K = clamp(AreaT * 3) * clamp((3.4 - AreaT) * 6); put(pic("place_1") + Area - 1, 0, 270 - 22 * K, 100, 100 - 100 * K, 0, 0)
    if Near > 0:
        # over them, or under their feet if you stand where it would be
        if Near > 100: P = ThX[Near - 100]; W = ThY[Near - 100]; K = 58; N = pic("e_look")
        else: P = AX[Near]; W = AY[Near]; K = AcT[Near] + 6; N = pic("e_talk")
        if AY[1] > W + .2 and abs(AX[1] - P) < 1.6: K = -46
        put(N, (P - CamX) * UX, (W - CamY) * UY + K * Zm, 100, Q, 0, 0)
""")
obs = sorted(set(ob.values()) | {PICS["ob_route"]}); st.lst("ObK", obs); st.lst("ObW", [SIZES[gm.costumes[c - 1]["name"]][2] for c in obs])
proc("draw gift", "", """
    Q = clamp(GiftT * 4); Q = Q * (2 - Q); W = GiC[Gift]
    if Gift == 3: W += floor(GiftT * 9) % 8
    put(W, 0, -20, 50 + 50 * Q, 100 - 100 * Q, 0, 0)
""")
