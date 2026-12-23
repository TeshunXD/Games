# The duel. A round is worked out at once, when you have chosen; what happened goes into a row of events (EvO, EvA, EvB, EvT) that `duel on` then plays
# one after the other. So a creature that has fainted never acts again, whatever keys are pressed, and what is shown always ends where the numbers are.
#
# Side 1 is yours, side 2 is Jake's. BHp is the truth, BSh what the bar shows. Bp says what goes on: "in" the shutters, "play" events, "menu" the four
# stones, "moves", "bag", "team", "out" the end.

# ================ the creatures: gen/mons/mons.json ================
MJ = json.load(open(os.path.join(HERE, "mons", "mons.json"), encoding="utf-8"))
MONS = MJ["mons"]; MON_ORDER = MJ["duel"]["player"] + [MJ["duel"]["foe"]]; TYPES = list(MJ["types"]); FORM = MJ["formula"]; FOE = 4; const(FOE=FOE)
def eff(a, d): return MJ["chart"].get(a, {}).get(d, 1)
st.lst("MonN", [MONS[n]["name"] for n in MON_ORDER]); st.lst("MonT", [MONS[n]["type"] for n in MON_ORDER]); st.lst("MonK", [TYPES.index(MONS[n]["type"]) + 1 for n in MON_ORDER])
for l, k in (("Hp5", "hp"), ("Atk5", "atk"), ("Def5", "def"), ("Spd5", "spd")): st.lst(l, [MONS[n][k] for n in MON_ORDER])
FX_NAMES = []; mv_rows = []
STATS = ["atk", "def", "spd"]
# what a move does besides harm: whose number (1 its own, 2 the other's), which (1 attack, 2 defence, 3 speed), by how much
def effect(e): return (1 if e["who"] == "self" else 2, STATS.index(e["stat"]) + 1, e["by"]) if e else (0, 0, 0)
for n in MON_ORDER:
    for m in MONS[n]["moves"]:
        if m["fx"] not in FX_NAMES: FX_NAMES.append(m["fx"])
        mv_rows.append((m["name"], TYPES.index(m["type"]) + 1, m["power"], m["accuracy"], m["uses"], *effect(m["effect"]), FX_NAMES.index(m["fx"]) + 1, m["text"]))
mv_rows.append((Wo.DUEL["LAST"], (TYPES.index("plain") if "plain" in TYPES else len(TYPES) - 1) + 1, 30, 100, 1, 0, 0, 0, FX_NAMES.index(MONS[MON_ORDER[3]]["moves"][0]["fx"]) + 1, "")); LAST_MV = len(mv_rows)
for i, l in enumerate(("MvN", "MvT", "MvP", "MvA", "MvU", "MvW", "MvE", "MvB", "MvF", "MvL")): st.lst(l, [r[i] for r in mv_rows])
FLAG = [i for i, r in enumerate(mv_rows) if r[5] == 2 and 12 <= i < 16]; const(FLAG=FLAG[0] + 1 if FLAG else 0)      # the trick Jake plays at most twice
st.lst("TypN", [t.capitalize() for t in TYPES]); st.lst("Chart", [eff(a, d) for a in TYPES for d in TYPES]); st.lst("ExpAt", [0] + [round(l ** 3) for l in range(2, 102)])
const(NT=len(TYPES), LAST_MV=LAST_MV)
var("SMax SAtk SDef SSpd BarC")
proc("stats", "mon level", """
    Q = (level + 10) / 15; SMax = round(Hp5[mon] * Q); SAtk = round(Atk5[mon] * Q); SDef = round(Def5[mon] * Q); SSpd = round(Spd5[mon] * Q)
""")
proc("health colour", "share", """
    BarC = "#45b872"
    if share < .5: BarC = "#e2aa3c"
    if share < .21: BarC = "#d9503f"
""")

# ================ pictures ================
def mon_art(name, w, h):
    if name in index("mons") and os.path.exists(os.path.join(HERE, "mons", index("mons")[name]["file"])): return art("mons", name, w, h, base="")
    missing.append("gen/mons: " + name); draw_pic(name, Dr.box(name, w, h, w / 2, h - 6))
# Everything about them comes from gen/mons: another creature needs no change here. The loops may have any length (the same for all), and a picture that is
# larger than its room is shown smaller.
LOOP = sum("%s_front_%d" % (MON_ORDER[0], i) in index("mons") for i in range(64)) or 8; const(LOOP=LOOP)
def fit(names, w, h): return [round(min(1, min(min(w / SIZES[k][0], h / SIZES[k][1]) for k in l)), 3) for l in names]
mon_f, mon_b = [], []
for n in MON_ORDER:
    mon_f.append(len(gm.costumes) + 1); [mon_art("%s_front_%d" % (n, i), 170, 170) for i in range(LOOP)]
    if n != MON_ORDER[3]: mon_b.append(len(gm.costumes) + 1); [mon_art("%s_back_%d" % (n, i), 230, 230) for i in range(LOOP)]
st.lst("MonF", mon_f); st.lst("MonB", mon_b)
fronts = [["%s_front_%d" % (n, i) for i in range(LOOP)] for n in MON_ORDER]; backs = [["%s_back_%d" % (n, i) for i in range(LOOP)] for n in MON_ORDER[:3]]
st.lst("MonZ", fit(fronts, 260, 250)); st.lst("MonY", fit(backs, 330, 300)); st.lst("MonW", fit(fronts, 205, 230))       # opposite, from behind, in the pause menu
if "battle_lab" in index("mons"): art("mons", "battle_lab", SCR_W, SCR_H, base="")
else: missing.append("gen/mons: battle_lab"); draw_pic("battle_lab", (Ui.svg(960, 540, '<rect width="960" height="540" fill="#aeb7ba"/><rect y="250" width="960" height="290" fill="#d9d6cf"/><ellipse cx="700" cy="335" rx="170" ry="34" fill="#7a5a94"/><ellipse cx="250" cy="500" rx="230" ry="60" fill="#7a5a94"/>'), 960, 540, 480, 270))
for n in ("duel_boy", "duel_jake"): person(n)
fx_a, fx_n = [], []
for n in FX_NAMES:
    k = sum(1 for q in index("mons") if re.fullmatch("fx_%s_\\d+" % re.escape(n), q)); fx_a.append(len(gm.costumes) + 1); fx_n.append(k or 6)
    if k: [art("mons", "fx_%s_%d" % (n, i), 160, 160, base="") for i in range(k)]
    else: missing.append("gen/mons: fx_" + n); [draw_pic("fx_%s_%d" % (n, i), Dr.fx(n, i)) for i in range(6)]
st.lst("FxA", fx_a); st.lst("FxN", fx_n)
draw_pic("plate_foe", Ui.plate(*Ui.PLATE, 0)); draw_pic("plate_own", Ui.plate(*Ui.PLATE_OWN, 1)); draw_pic("strip", Ui.strip())
for n, (x, y, c) in Ui.DUEL.items(): [draw_pic("d_%s%d" % (n, on), Ui.duel_stone({"fight": "Fight", "bag": "Bag", "mons": "Aethermon", "run": "Run"}[n], c, on)) for on in (0, 1)]
stones = len(gm.costumes) + 1
for t in TYPES: [draw_pic("t_%s%d" % (t, on), Ui.move_stone({"nature": "#557a2b", "fire": "#b04a2c", "water": "#2c6f9e", "plain": "#766c60"}.get(t, "#666"), on)) for on in (0, 1)]
[draw_pic("d_back%d" % on, Ui.back_stone(on)) for on in (0, 1)]
DUEL_ART = (PICS["battle_lab"], PICS["d_back1"])
[mon_art("ball_%d" % i, 120, 120) for i in range(8)]
for n in ("hit", "hit_hard", "hit_weak", "miss", "stat_up", "stat_down", "faint", "level", "exp", "ball", "out"): add_sound(gm, n)

# where everything stands, in stage units: the ground under each creature and each trainer
_e = index("mons").get("battle_lab", {}); OWN = _e.get("own", [236, 508]); THEIRS = _e.get("foe", [700, 342])
const(BX1=sx(OWN[0]), BY1=sy(OWN[1]), BX2=sx(THEIRS[0]), BY2=sy(THEIRS[1]), PF_X=sx(Ui.FOE_AT[0]), PF_Y=sy(Ui.FOE_AT[1]), PO_X=sx(Ui.OWN_AT[0]), PO_Y=sy(Ui.OWN_AT[1]), BAR_ROOM=Ui.BAR_ROOM, STONES=stones, D_X=sx(Ui.DUEL["fight"][0]), D_Y=sy(Ui.DUEL["fight"][1]), BACK_X=sx(Ui.BACK[0]), BACK_Y=sy(Ui.BACK[1]))
st.lst("StoX", [sx(Ui.DUEL[n][0]) for n in ("fight", "bag", "mons", "run")]); st.lst("StoY", [sy(Ui.DUEL[n][1]) for n in ("fight", "bag", "mons", "run")]); st.lst("StoC", [PICS["d_%s0" % n] for n in ("fight", "bag", "mons", "run")])
st.lst("MoX", [sx(x) for x, y in Ui.MOVES]); st.lst("MoY", [sy(y) for x, y in Ui.MOVES])
box = lambda at, size: (at[0] - size[0] / 2, at[1] - size[1] / 2, *size)
HITS += [("w1", box(Ui.DUEL[n], Ui.STONE), i + 1) for i, n in enumerate(("fight", "bag", "mons", "run"))] + [("w2", box(p, Ui.MOVE), i + 1) for i, p in enumerate(Ui.MOVES)] + [("w2", box(Ui.BACK, Ui.BACK_BOX), 5), ("w3", box(Ui.MOVES[0], Ui.MOVE), 1), ("w3", box(Ui.BACK, Ui.BACK_BOX), 5)]

# ================ state ================
var("Bp Bt QI QT BShown ExSh LvSh MxSh FoeMv Shake"); lists("EvO EvA EvB EvT"); lists("BMon BLv BHp BMax BSh BSeen BTr BHit BUp", 0, 2); lists("BUse", 0, 4); lists("BSt", 0, 6)
E_ = ["msg", "fx", "hp", "stat", "faint", "exp", "level", "send", "away", "back", "choose", "over"]; const(**{"E_" + n.upper(): i + 1 for i, n in enumerate(E_)})
W_ = Wo.DUEL; const(**{"T_" + k: v for k, v in W_.items() if isinstance(v, str)}); COINS = 120; const(COINS=COINS, T_PAYS=W_["COINS"].format(COINS))
st.lst("StatN", list(W_["STATS"]))
proc("ev", "op a b text", "push(EvO, op); push(EvA, a); push(EvB, b); push(EvT, text)")
proc("msg", "text", "ev(E_MSG, 0, 0, text)")
proc("rows", "", "wipe(EvO); wipe(EvA); wipe(EvB); wipe(EvT); QI = 0; QT = 0; Bp = \"play\"")

proc("begin duel", "", """
    Bp = "in"; Bt = 0; BShown = 0; Duel = 0; Shake = 0; play("whoosh")
    BMon[1] = Mon; BMon[2] = FOE; BLv[1] = Level; BLv[2] = 5; BHp[1] = Health
    for I in range(1, 3):
        stats(BMon[I], BLv[I]); BMax[I] = SMax; BSeen[I] = 0; BTr[I] = 0; BHit[I] = 0; BUp[I] = 0
    BHp[2] = BMax[2]; BSh[1] = BHp[1]; BSh[2] = BHp[2]; ExSh = Exp; LvSh = Level; MxSh = BMax[1]
    for I in range(1, 7): BSt[I] = 0
    Flags = 0
    for I in range(1, 5): BUse[I] = MvU[(FOE - 1) * 4 + I]
""")
proc("first events", "", """
    rows(); msg(T_WANTS); msg(T_JAKE_SENDS); ev(E_AWAY, 2, 0, ""); ev(E_SEND, 2, 0, ""); msg(T_GO); ev(E_AWAY, 1, 0, ""); ev(E_SEND, 1, 0, ""); ev(E_CHOOSE, 0, 0, "")
""")

# ================ a round ================
# BSt: how often each of the three numbers of a side has gone up or down. What that makes of it comes back in P.
proc("staged", "side which", """
    P = BSt[(side - 1) * 3 + which]
    if P < 0: P = 2 / (2 - P)
    else: P = (2 + P) / 2
""")
const(T_UP=W_["RISES"][5:], T_DOWN=W_["FALLS"][5:])
proc("change", "side which by", """
    if side == 1: Txt = MonN[Mon]
    else: Txt = join(T_OF_JAKE, MonN[FOE])
    Q = BSt[(side - 1) * 3 + which] + by
    if abs(Q) > 4: msg(T_NO_MORE)
    else:
        BSt[(side - 1) * 3 + which] = Q; ev(E_STAT, side, by, "")
        if by > 0: msg(join(Txt, "'s ", StatN[which], T_UP))
        else: msg(join(Txt, "'s ", StatN[which], T_DOWN))
""")
var("Who1 Dm Ef At Df Flags")
const(OWN_TYPE=FORM["own"], LUCKY=FORM["lucky"])
proc("act", "side mv", """
    if BHp[side] == 0 or BHp[3 - side] == 0: return
    if side == 1: msg(join(MonN[Mon], T_USED, MvN[mv], "!"))
    else: msg(join(T_OF_JAKE, MonN[FOE], T_USED, MvN[mv], "!"))
    if rnd(1, 100) > MvA[mv]: ev(E_FX, side, 0, ""); msg(T_MISSED); return
    if MvP[mv] > 0:
        stats(BMon[side], BLv[side]); staged(side, 1); At = SAtk * P; stats(BMon[3 - side], BLv[3 - side]); staged(3 - side, 2); Df = SDef * P
        Ef = Chart[(MvT[mv] - 1) * NT + MonK[BMon[3 - side]]]; K = rnd(1, 16) == 1
        Dm = (floor((BLv[side] * 2 / 5 + 2) * MvP[mv] * At / Df / 50) + 2) * Ef * rnd(85, 100) / 100
        if MvT[mv] == MonK[BMon[side]]: Dm = Dm * OWN_TYPE
        if K == 1: Dm = Dm * LUCKY
        Dm = floor(Dm); high(Dm, 1); Q = BHp[3 - side] - Dm; high(Q, 0); BHp[3 - side] = Q; ev(E_FX, side, mv, Ef); ev(E_HP, 3 - side, Q, "")
        if K == 1: msg(T_LUCKY)
        if Ef > 1: msg(T_STRONG)
        if Ef < 1: msg(T_WEAK)
        if mv == LAST_MV: Q = BHp[side] - floor(BMax[side] / 5); high(Q, 1); BHp[side] = Q; ev(E_HP, side, Q, "")
    else: ev(E_FX, side, mv, 1)
    if MvE[mv] == 0 or BHp[3 - side] == 0: return
    X = side
    if MvW[mv] == 2: X = 3 - side
    change(X, MvE[mv], MvB[mv])
""")
# what Jake's creature does: a little more often than not its best hit, otherwise anything
proc("foe thinks", "", """
    FoeMv = 0; Q = 0
    for I in range(1, 5):
        K = (FOE - 1) * 4 + I
        if BUse[I] > 0 and not (K == FLAG and Flags > 1): P = MvP[K] * MvA[K] * Chart[(MvT[K] - 1) * NT + MonK[Mon]] + 1; N = rnd(1, 100000)
        else: P = 0; N = 0
        if Best == 0: P = P and N
        if P > Q: Q = P; FoeMv = K; X = I
    if FoeMv == 0: FoeMv = LAST_MV
    else:
        BUse[X] = BUse[X] - 1; Flags += FoeMv == FLAG
""".replace("P = P and N", "P = N")); var("Best")
# n: 1 to 4 a move, 5 the last way out when nothing has uses left, 0 a Tonic
proc("fight", "n", """
    rows(); Best = rnd(1, 100) < 56; foe_thinks()
    if n == 0:
        Tonics -= 1; Q = BHp[1] + 10; low(Q, BMax[1]); BHp[1] = Q; msg(T_TONIC_USED); ev(E_HP, 1, Q, ""); act(2, FoeMv)
    else:
        if n == 5: Who1 = LAST_MV; msg(T_OUT_OF_USES)
        else: Who1 = (Mon - 1) * 4 + n; Uses[n] = Uses[n] - 1
        stats(Mon, BLv[1]); staged(1, 3); At = SSpd * P; stats(FOE, BLv[2]); staged(2, 3); Df = SSpd * P
        if At > Df or At == Df and rnd(1, 2) == 1: act(1, Who1); act(2, FoeMv)
        else: act(2, FoeMv); act(1, Who1)
    if BHp[2] == 0:
        Duel = 1; ev(E_FAINT, 2, 0, ""); msg(join(T_OF_JAKE, MonN[FOE], T_FAINTS)); Q = ExpAt[7] - ExpAt[5]; Q = floor(Q * .62); Exp += Q; msg(join(T_EXP_A, Q, T_EXP_B)); 
        while Exp > ExpAt[Level + 1] - 1:
            Level += 1; stats(Mon, Level); BHp[1] = BHp[1] + SMax - BMax[1]; BMax[1] = SMax; ev(E_EXP, ExpAt[Level], 0, ""); ev(E_LEVEL, Level, SMax, BHp[1]); msg(join(T_LEVEL_A, Level, T_LEVEL_B))
        ev(E_EXP, Exp, 0, ""); ev(E_BACK, 2, 0, ""); msg(T_JAKE_LOST); Money += COINS; msg(T_PAYS); msg(T_WON); ev(E_OVER, 0, 0, "")
    else:
        if BHp[1] == 0: Duel = 2; ev(E_FAINT, 1, 0, ""); msg(join(MonN[Mon], T_FAINTS)); ev(E_BACK, 2, 0, ""); msg(T_JAKE_WON); msg(T_LOST); ev(E_OVER, 0, 0, "")
        else: ev(E_CHOOSE, 0, 0, "")
    Health = BHp[1]
""")

# ================ playing the events ================
proc("next event", "", """
    QI += 1; QT = 0; Op = EvO[QI]; I = EvA[QI]
    if Op == E_MSG: Room = 860; lay(EvT[QI]); TyD = 0; TyE = 0; TyS = 0; LineTop = 1; next_page()
    if Op == E_FX:
        if EvB[QI] == 0: play("miss")
        else:
            if MvP[EvB[QI]] == 0: play("out")
    if Op == E_STAT:
        BUp[I] = .7
        if EvB[QI] > 0: play("stat_up")
        else: play("stat_down")
    if Op == E_FAINT: play("faint")
    if Op == E_EXP: play("exp")
    if Op == E_LEVEL: LvSh = I; MxSh = EvB[QI]; BSh[1] = EvT[QI]; ExSh = ExpAt[I]; play("level")
    if Op == E_SEND: play("ball")
    if Op == E_HP and EvB[QI] > BSh[I]: play("heal")
    if Op == E_CHOOSE: Bp = "menu"; Sel = 1; Lock = 1; Room = 200; lay(T_ASK)
    if Op == E_OVER: Bp = "out"; DarkTo = 1; DarkV = .5
"""); var("Room")
proc("duel on", "dt", """
    Bt += dt; Shake -= dt * 4; high(Shake, 0)
    for I in range(1, 3): Q = BHit[I] - dt; high(Q, 0); BHit[I] = Q; Q = BUp[I] - dt; high(Q, 0); BUp[I] = Q
    if Bp == "in":
        if BShown == 0 and Bt > .5: BShown = 1; warm_duel(); follow(1)
        if BShown == 1 and len(WmQ) > 0: Bt = .85
        if Bt > 1.4: first_events()
    if Bp == "play":
        QT += dt; Q = 0
        if QI == 0: Q = 1
        if Op == E_MSG:
            if TyD < TyE: talk_on(dt); QT = 0
            Q = QT > .95
        if Op == E_FX:
            if EvB[QI] > 0 and QT > .3 and QT - dt < .31 and MvP[EvB[QI]] > 0:
                BHit[3 - EvA[QI]] = .45; Shake = 1
                if EvT[QI] > 1: play("hit_hard")
                else:
                    if EvT[QI] < 1: play("hit_weak")
                    else: play("hit")
            Q = QT > .75
        if Op == E_HP:
            I = EvA[QI]; P = EvB[QI] - BSh[I]; W = dt * BMax[I] * .8
            if abs(P) > W: BSh[I] = BSh[I] + P / abs(P) * W; QT = 0
            else: BSh[I] = EvB[QI]
            Q = QT > .3
        if Op == E_EXP:
            W = dt * (ExpAt[LvSh + 1] - ExpAt[LvSh]) * .9; ExSh += W; low(ExSh, EvA[QI])
            if ExSh < EvA[QI]: QT = 0
            Q = QT > .25
        if Op == E_STAT or Op == E_FAINT or Op == E_SEND: Q = QT > .7
        if Op == E_SEND and QT > .45 and BSeen[EvA[QI]] == 0: BSeen[EvA[QI]] = 1; play("out")
        if Op == E_LEVEL: Q = QT > .4
        if Op == E_AWAY: BTr[EvA[QI]] = clamp(QT * 3); Q = QT > .34
        if Op == E_BACK: BTr[EvA[QI]] = 1 - clamp(QT * 3); BSeen[EvA[QI]] = 0; Q = QT > .4
        if Q == 1:
            if Op == E_FAINT: BSeen[EvA[QI]] = 0
            next_event()
    if Bp == "out" and Dark == 1: mode_done()
""")
# E, or a click anywhere: the message is read
proc("duel press", "", """
    if Bp == "play" and Op == E_MSG:
        if TyD < TyE: TyD = TyE
        else: QT = 9
""")
proc("pick move", "n", """
    if not Sel == n:
        Sel = n
        if Bp == "moves" and n < 5: Room = 390; lay(MvL[(Mon - 1) * 4 + n])
""")
proc("refuse", "text", """
    rows(); msg(text); ev(E_CHOOSE, 0, 0, ""); play("ui_back")
""")
proc("duel use", "", """
    if Bp == "menu":
        if Sel == 1:
            K = 0
            for I in range(1, 5): K += Uses[I]
            if K == 0: fight(5)
            else: Bp = "moves"; Sel = 0; pick_move(1); play("ui_ok")
            return
        if Sel == 2:
            if Tonics == 0: refuse(T_NO_BAG)
            else: Bp = "bag"; Sel = 1; play("ui_ok")
            return
        if Sel == 3: refuse(T_TEAM); return
        refuse(T_NO_RUN); return
    if Sel == 5: duel_back(); return
    if Bp == "moves":
        if Uses[Sel] > 0: play("ui_ok"); fight(Sel)
        else: refuse(T_NO_USES)
        return
    if Bp == "bag":
        if BHp[1] == BMax[1]: refuse(T_WELL)
        else: play("ui_ok"); fight(0)
""")
proc("duel back", "", """
    if Bp == "moves" or Bp == "bag": Sel = 1 + (Bp == "bag"); Bp = "menu"; play("ui_back"); Room = 200; lay(T_ASK)
""")
proc("duel steer", "way", """
    if Bp == "menu":
        if way == K_LEFT: choose(2)
        if way == K_RIGHT: choose(3)
        if way == K_UP: choose(1)
        if way == K_DOWN: choose(4)
    if Bp == "moves":
        if way == K_LEFT:
            if Sel == 5: pick_move(2)
            else: pick_move(Sel - (Sel % 2 == 0))
        if way == K_RIGHT:
            if Sel % 2 == 0: pick_move(5)
            else: pick_move(Sel + (Sel < 5))
        if way == K_UP and Sel > 2 and Sel < 5: pick_move(Sel - 2)
        if way == K_DOWN and Sel < 3: pick_move(Sel + 2)
    if Bp == "bag":
        if way == K_LEFT: choose(1)
        if way == K_RIGHT: choose(5)
""")

# ================ drawing ================
proc("draw side", "i first size x y toward", """
    # the trainer, on the way in or out
    if i == 2: K = pic("duel_jake")
    else: K = pic("duel_boy")
    if BTr[i] < 1: put(K, x - toward * 330 * BTr[i] * BTr[i], y, 100, 100 * BTr[i], 0, 0)
    P = 0; Q = 0; W = 0; X = 0
    if Bp == "play" and EvA[QI] == i:
        if Op == E_FX: P = toward * 42 * sin(clamp(QT / .5) * 180)
        if Op == E_FAINT: Q = 0 - 60 * clamp(QT * 1.6); W = 100 * clamp(QT * 1.6)
        if Op == E_SEND and QT < .5: K = clamp(QT / .45); put(pic("ball_0") + floor(QT * 16) % 8, x - toward * 260 * (1 - K), y + 30 + 420 * K * (1 - K) + 90 * (1 - K), 44, 0, 0, 0)
        if Op == E_SEND and BSeen[i] == 1: X = 90 * (1 - clamp((QT - .45) * 5))
    if BSeen[i] == 1:
        if BHit[i] > 0: W = 60 * (floor(BHit[i] * 14) % 2); P -= toward * 9 * BHit[i] * sin(Clock * 3000)
        if BUp[i] > 0: X = 34 * sin(BUp[i] / .7 * 180)
        put(first + floor(Clock * 8) % LOOP, x + P, y + Q, 100 * size, W, X, 0)
""")
proc("draw plate", "i x y", """
    write(MonN[BMon[i]], x + 44 - 20 * (i == 1), y - 32, 24, 0, 0, 190); Q = BSh[i] / BMax[i]
    if i == 1: K = LvSh; Q = BSh[1] / MxSh
    else: K = BLv[2]
    write(join("Lv ", K), x + 300 - 16 * (i == 1), y - 32, 19, 2, -20, 90); health_colour(Q)
    if Q > .004: bar(x + 78 - 20 * (i == 1), y - 50, BAR_ROOM * Q, 9, BarC)
""")
FXO = _e.get("fx", [0, 80])
const(GLYPH_=GLYPH, FX_OX=FXO[0], FX_OY=FXO[1], DTX=round(3000 / GLYPH, 3), TONIC_W=Wo.TONIC)
proc("draw duel", "", """
    X = Shake * 5 * sin(Clock * 4000); put(pic("battle_lab"), X, 0, 100 + Shake, 0, 0, 0)
    draw_side(2, MonF[FOE], MonZ[FOE], BX2 + X, BY2, -1); draw_side(1, MonB[Mon], MonY[Mon], BX1 + X, BY1, 1)
    if Bp == "play" and Op == E_FX and EvB[QI] > 0 and QT > .22:
        K = MvF[EvB[QI]]; I = 3 - EvA[QI]
        if MvW[EvB[QI]] == 1: I = 3 - I
        W = floor((QT - .22) / .5 * FxN[K])
        if W < FxN[K]:
            if I == 1: put(FxA[K] + W, BX1 + FX_OX, BY1 + FX_OY * 1.3, 135, 0, 0, 0)
            else: put(FxA[K] + W, BX2 + FX_OX, BY2 + FX_OY, 100, 0, 0, 0)
    if BSeen[2] == 1: put(pic("plate_foe"), PF_X, PF_Y, 100, 0, 0, 0); draw_plate(2, PF_X, PF_Y)
    if BSeen[1] == 1:
        put(pic("plate_own"), PO_X, PO_Y, 100, 0, 0, 0); draw_plate(1, PO_X, PO_Y); write(join(floor(BSh[1] + .5), " / ", MxSh), PO_X + 288, PO_Y - 75, 16, 2, 0, 120)
        Q = clamp((ExSh - ExpAt[LvSh]) / (ExpAt[LvSh + 1] - ExpAt[LvSh]))
        if Q > .004: bar(PO_X + 58, PO_Y - 88, BAR_ROOM * Q, 4, "#6fb7e8")
    if Bp == "in" or Bp == "out": return
    put(pic("strip"), 0, -218, 100, 0, 0, 0)
    if Bp == "play":
        if Op == E_MSG:
            for J in range(1, floor(TyD) + 1): put(GlC[J], GlX[J] * .3 - 424, -214 - 38 * (GlL[J] - 1) + 14 * (Lines > 1), DTX, 0, 0, 0)
        return
    if Bp == "menu":
        for J in range(1, len(GlC) + 1): put(GlC[J], GlX[J] * TALKK - 440, -212 - 34 * (GlL[J] - 1) + 14 * (Lines > 1), TALK_PC, 0, 0, 0)
        for I in range(1, 5): put(StoC[I] + (Sel == I), StoX[I], StoY[I], 100, 0, 0, 0)
        return
    put(pic("d_back0") + (Sel == 5), BACK_X, BACK_Y, 100, 0, 0, 0)
    if Bp == "moves":
        for J in range(1, len(GlC) + 1): put(GlC[J], GlX[J] * .2 - 452, -196 - 25 * (GlL[J] - 1), 2000 / GLYPH_, 0, -12, 0)
        for I in range(1, 5):
            Q = (Mon - 1) * 4 + I; put(STONES + (MvT[Q] - 1) * 2 + (Sel == I), MoX[I], MoY[I], 100, 45 * (Uses[I] == 0), 0, 0)
            write(MvN[Q], MoX[I], MoY[I], 22, 1, 0, 196); write(join(TypN[MvT[Q]], "   ", Uses[I], " / ", MvU[Q]), MoX[I], MoY[I] - 19, 14, 1, -14, 196)
    if Bp == "bag": put(pic("t_plain0") + (Sel == 1), MoX[1], MoY[1], 100, 0, 0, 0); write(join(TONIC_W, "   x", Tonics), MoX[1], MoY[1], 22, 1, 0, 196); write("10 health", MoX[1], MoY[1] - 19, 14, 1, -14, 196)
"""); # the shutters over it, closing and opening
proc("draw shutters", "", """
    Q = clamp(Bt / .4)
    if BShown == 1: Q = 1 - clamp((Bt - .9) / .45)
    Q = Q * Q * (3 - 2 * Q)
    if Q > 0: put(pic("shutter_top"), TOP_X, TOP_Y + 272 - 272 * Q, 100, 0, 0, 0); put(pic("shutter_bottom"), BOT_X, BOT_Y - 272 + 272 * Q, 100, 0, 0, 0)
""")
proc("warm duel", "", """
    warm_up(pic("battle_lab"), pic("d_back1")); warm_up(MonF[FOE], MonF[FOE] + LOOP - 1); warm_up(MonB[Mon], MonB[Mon] + LOOP - 1); warm_up(pic("ball_0"), pic("ball_0") + 7)
""")
