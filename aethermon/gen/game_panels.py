# The boards over the world: the Trainer Card and its name, choosing the first Aethermon, the pause menu, the end of this part.

# ================ pictures ================
draw_pic("tcard", Ui.trainer_card(Wo.CARD_TITLE)); person("card_boy"); draw_pic("h_type", Ui.label(Wo.TYPE_NAME, 40, Ui.WHITE, 1)); draw_pic("t_type", Ui.label("Up to 12 letters, then press Enter", 20, "#d8d8d8", 1)); draw_pic("caret", Ui.panel(3, 28, 1.5, Ui.MINT))
for i, n in enumerate(MON_ORDER[:3]): [draw_pic("panel%d_%d" % (i + 1, on), Ui.pick_panel(Ui.TYPE_COL.get(MONS[n]["type"], Ui.TYPE_COL["plain"]), on)) for on in (0, 1)]
for n in MON_ORDER[:3]: mon_art(n + "_pick", 190, 190)
st.lst("MonP", fit([[n + "_pick"] for n in MON_ORDER[:3]], 218, 226))
draw_pic("sentence", Ui.sentence()); draw_pic("veil", Ui.veil(.74)); draw_pic("sheet", Ui.sheet(0)); draw_pic("sheet_short", Ui.sheet(1))
for n, s in zip(("p_mon", "p_bag", "p_card", "p_save", "p_menu"), ("Aethermon", "Bag", "Trainer Card", "Save", "Main menu")): two(n, Ui.PAUSE[0], s)
two("a_use", Ui.ACT, "Use a " + Wo.TONIC); two("a_save", Ui.ACT, "Save now"); two("a_leave", Ui.ACT, "Leave"); two("e_menu", Ui.END_AT[0], "Main menu"); two("e_walk", Ui.END_AT[1], "Keep walking")
draw_pic("end1", Ui.label(Wo.END[0], 58, Ui.WHITE, 1)); draw_pic("end2", Ui.label(Wo.END[1], 22, "#c4c4c4", 1))
SOFT = "#a8a8a8"
for n, s, z, c in (("w_none", "No Aethermon yet. That is about to change.", 22, SOFT), ("w_empty", "The bag is empty.", 22, SOFT), ("w_tonic", "Gives an Aethermon 10 health back.", 17, SOFT), ("w_balls", "For an Aethermon that wants to come along.", 17, SOFT), ("w_shard", "A piece of a rune stone from the old dig.", 17, SOFT),
                   ("w_save1", "Your adventure saves itself as you go.", 22, Ui.WHITE), ("w_save2", "You can also do it by hand, to be sure.", 20, SOFT), ("w_leave1", "Back to the main menu?", 22, Ui.WHITE), ("w_leave2", "It is saved first. Continue brings you back here.", 20, SOFT),
                   ("w_saved", "Saved.", 22, Ui.MINT), ("w_well", "In the best of health already.", 18, Ui.MINT), ("w_better", "That helped!", 22, Ui.MINT), ("w_attack", "Attack", 18, SOFT), ("w_defence", "Defence", 18, SOFT), ("w_speed", "Speed", 18, SOFT), ("w_hp", "Health", 18, SOFT), ("w_exp", "Experience", 18, SOFT)): draw_pic(n, Ui.label(s, z, c, 0))
PANEL_ART = (PICS["tcard"], PICS["w_exp"])

# ================ state ================
var("DelT IdNo PMsg PSel")
HITS += [("wp", b, i + 1) for i, b in enumerate(Ui.PAUSE)] + [("wp", Ui.ACT, 6), ("wp", Ui.ACT_SHORT, 7)] + [("we", b, i + 1) for i, b in enumerate(Ui.END_AT)] + [("wc", (b[0], b[1], b[2], b[3]), i + 11) for i, b in enumerate(Ui.PICKS)]
HITS += [("y1", (Ui.ASK[0], Ui.ASK[1] + 52 * i, Ui.ASK[2], 52), i + 1) for i in (0, 1)] + [("y2", (Ui.ASK[0], Ui.ASK_LOW + 52 * i, Ui.ASK[2], 52), i + 1) for i in (0, 1)] + [("wf", Ui.MENU_TAB, 1), ("wk", Ui.SKIP, 1)]
st.lst("MonS", [MONS[n]["line"] for n in MON_ORDER]); st.lst("MonU", [MONS[n]["type"].capitalize() + " type" for n in MON_ORDER])
FA = SIZES["card_boy"]; FACE = (Ui.TC_FACE[0] - FA[0] / 2 + FA[2], 276 - FA[1] + FA[3])
const(TC_X=Ui.TC[0] / 2, TC_Y=Ui.TC[1] / 2, TCN_X=Ui.TC_NAME[0], TCN_Y=Ui.TC_NAME[1], TCN_W=Ui.TC_NAME[2], FACE_X=FACE[0], FACE_Y=FACE[1], PK_X=sx(Ui.PICKS[0][0]), PK_Y=sy(Ui.PICKS[0][1]), PK_D=Ui.PICKS[1][0] - Ui.PICKS[0][0], PK_M=Ui.PICKS[0][2] / 2,
      SH_X=sx(Ui.SHEET[0]), SH_Y=sy(Ui.SHEET[1]), SH_R=sx(Ui.SHEET[0] + Ui.SHEET[2] - 34))
for i, y in enumerate(Ui.TC_ROWS): const(**{"TCR%d" % (i + 1): y})

# ================ the Trainer Card ================
# the number on it comes from the name and the first day, so it is always the same
proc("make id", "", """
    IdNo = SvY[Slot] * 372 + SvM[Slot] * 31 + SvD[Slot]
    for J in range(1, length(Name) + 1): IdNo = (IdNo * 41 + where(Chars, letter(J, Name))) % 89999999
    IdNo += 10000000
""")
proc("draw card", "cx cy z", """
    put(pic("tcard"), cx, cy, 100 * z, 0, 0, 0); put(pic("card_boy"), cx + (FACE_X - TC_X) * z, cy + (TC_Y - FACE_Y) * z, 100 * z, 0, 0, 0)
    X = cx + (TCN_X - TC_X) * z
    if not Name == "": write(Name, X, cy + (TC_Y - TCN_Y) * z, 28 * z, 1, 0, TCN_W * z)
    if Md == "n" and Ask == 0 and floor((Clock - CaretT) * 1.8) % 2 == 0: put(pic("caret"), X + 4, cy + (TC_Y - TCN_Y + 25) * z, 100 * z, 0, 0, 0)
    X = cx + (288 - TC_X) * z
    if Step > 0:
        write(IdNo, X, cy + (TC_Y - TCR1 + 1) * z, 19 * z, 2, -66, 180 * z); time_text(Secs); write(Txt, cx + (288 - TC_X) * z, cy + (TC_Y - TCR3 + 1) * z, 19 * z, 2, -66, 200 * z)
        write(Money, cx + (288 - TC_X) * z, cy + (TC_Y - TCR2 + 1) * z, 19 * z, 2, -66, 180 * z); write(SvX[Slot], cx + (288 - TC_X) * z, cy + (TC_Y - TCR4 + 1) * z, 19 * z, 2, -66, 100 * z)
""")
proc("drop letter", "", """
    Txt = Name; Name = ""; CaretT = Clock
    for J in range(1, length(Txt)): Name = join(Name, letter(J, Txt))
""")
# one character into the name: a capital at the start of a word or with Shift held
proc("type letter", "ch", """
    if length(Name) < NAME_MAX:
        Txt = ch
        if key("shift") or Name == "" or letter(length(Name), Name) == " ":
            if where(Chars, ch) < 27: Txt = letter(where(Chars, ch), "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        if not (ch == " " and (Name == "" or letter(length(Name), Name) == " ")): Name = join(Name, Txt); CaretT = Clock; play("type")
""")
proc("name key", "k", """
    if k == K_SPACE: type_letter(" "); return
    if k > K_RIGHT and k < K_TAB: type_letter(KeyN[k]); return
    if k == K_DEL and not Name == "": drop_letter(); play("type"); DelT = Clock + .45; return
    if k == K_OK and not Name == "":
        if letter(length(Name), Name) == " ": drop_letter()
        play("ui_ok"); speak(1, "“^” ... Did I write that correctly?"); Low = 1; Ask = 1; Yes = 1
""")
# the adventure exists from here on
proc("name it", "", """
    SvN[Slot] = Name; SvY[Slot] = today("YEAR"); SvM[Slot] = today("MONTH"); SvD[Slot] = today("DATE"); SvB[Slot] = 0; SvX[Slot] = 0; make_id()
""")

# ================ choosing ================
proc("draw picks", "", """
    for I in range(1, 4):
        put(pic("panel1_0") + (I - 1) * 2 + (Sel == I), PK_X + PK_D * (I - 1), PK_Y, 100, 0, 0, 0)
        put(PICKS_AT + I, PK_X + PK_D * (I - 1) + PK_M, PK_Y - 236, 100 * MonP[I], 0, -34 * (not Sel == I), 0)
        write(MonN[I], PK_X + PK_D * (I - 1) + PK_M, PK_Y - 284, 27, 1, -30 * (not Sel == I), 220); write(MonU[I], PK_X + PK_D * (I - 1) + PK_M, PK_Y - 310, 17, 1, -30 * (not Sel == I), 220)
    if Ask == 0:
        put(pic("sentence"), 0, -180, 100, 0, 0, 0)
        for J in range(1, len(GlC) + 1): put(GlC[J], GlX[J] * TALKK - 362, -167 - 33 * (GlL[J] - 1) - 16 * (Lines == 1), TALK_PC, 0, 0, 0)
""".replace("PICKS_AT", str(PICS[MON_ORDER[0] + "_pick"] - 1)))
proc("pick it", "n", """
    if not Sel == n: Sel = n; play("ui_move"); Room = 700; lay(MonS[Sel])
""")
proc("ask pick", "", """
    Mon = Sel; play("ui_ok"); speak(5, "So you would like &, the @ type?"); Low = 1; Ask = 1; Yes = 1
""")
# Yes or No has been said
proc("answered", "", """
    Ask = 0; Say = 0; play("ui_ok")
    if Md == "n":
        if Yes == 1: name_it(); mode_done()
        else: CaretT = Clock
    if Md == "c":
        if Yes == 1: Level = 5; Exp = ExpAt[5]; heal(); mode_done()
        else: Mon = 0; Room = 700; lay(MonS[Sel])
""")

# ================ the pause menu ================
proc("open pause", "", """
    Md = "p"; Sel = 1; PMsg = 0; play("ui_ok"); VelX = 0; VelY = 0; AW[1] = 0; write_save()
""")
proc("close pause", "", """
    Md = "f"; play("ui_back")
""")
proc("pause act", "", """
    if Sel == 2 and Tonics > 0 and Mon > 0:
        stats(Mon, Level)
        if Health < SMax: Tonics -= 1; Health += 10; low(Health, SMax); PMsg = pic("w_better"); play("heal"); write_save()
        else: PMsg = pic("w_well"); play("ui_back")
    if Sel == 4: write_save(); PMsg = pic("w_saved"); play("ui_ok")
    if Sel == 5: play("ui_ok"); leave()
""")
proc("row", "name x y", "put(name, SH_X + x, SH_Y - y, 100, 0, 0, 0)")
proc("draw mon page", "", """
    if Mon == 0: row(pic("w_none"), 40, 80); return
    stats(Mon, Level); put(MonF[Mon] + floor(Clock * 8) % LOOP, SH_X + 140, SH_Y - 268, 104 * MonW[Mon], 0, 0, 0)
    write(MonN[Mon], SH_X + 280, SH_Y - 66, 32, 0, 0, 200); write(join("Level ", Level), SH_R, SH_Y - 66, 22, 2, -20, 120); write(MonU[Mon], SH_X + 280, SH_Y - 92, 17, 0, -34, 200)
    row(pic("w_hp"), 280, 134); write(join(Health, " / ", SMax), SH_R, SH_Y - 134, 18, 2, 0, 120); bar(SH_X + 284, SH_Y - 150, 302, 8, "#4a4a4a"); health_colour(Health / SMax)
    if Health > 0: bar(SH_X + 284, SH_Y - 150, 302 * Health / SMax, 8, BarC)
    row(pic("w_exp"), 280, 184); write(join(ExpAt[Level + 1] - Exp, " to level ", Level + 1), SH_R, SH_Y - 184, 18, 2, 0, 200); bar(SH_X + 284, SH_Y - 200, 302, 5, "#4a4a4a"); Q = (Exp - ExpAt[Level]) / (ExpAt[Level + 1] - ExpAt[Level])
    if Q > 0: bar(SH_X + 284, SH_Y - 200, 302 * Q, 5, "#6fb7e8")
    row(pic("w_attack"), 280, 238); write(SAtk, SH_X + 372, SH_Y - 238, 18, 2, 0, 60); row(pic("w_defence"), 390, 238); write(SDef, SH_X + 490, SH_Y - 238, 18, 2, 0, 60); row(pic("w_speed"), 508, 238); write(SSpd, SH_R, SH_Y - 238, 18, 2, 0, 60)
    for I in range(1, 5): Q = (Mon - 1) * 4 + I; write(MvN[Q], SH_X + 280, SH_Y - 254 - 32 * I, 20, 0, 0, 220); write(join(Uses[I], " / ", MvU[Q]), SH_R, SH_Y - 254 - 32 * I, 18, 2, -20, 100)
""")
proc("draw bag page", "", """
    Q = 0
    if Tonics > 0: Q += 1; bag_row(pic("tonic"), 44, "TONIC", Tonics, pic("w_tonic"), Q)
    if Balls > 0: Q += 1; bag_row(pic("ball_0"), 44, "BALL", Balls, pic("w_balls"), Q)
    if Shard > 0: Q += 1; bag_row(pic("keepsake"), SHARD_PC, "SHARD", 1, pic("w_shard"), Q)
    if Q == 0: row(pic("w_empty"), 40, 80)
""".replace("TONIC", Wo.TONIC).replace("BALL", Wo.BALL).replace("SHARD_PC", "%g" % (5400 / SIZES["keepsake"][1])).replace("SHARD", Wo.SHARD))
proc("bag row", "icon size name count what n", """
    put(icon, SH_X + 66, SH_Y - 96 * n + 28, size, 0, 0, 0); write(name, SH_X + 116, SH_Y - 96 * n + 34, 25, 0, 0, 300); row(what, 116, 96 * n - 8); write(count, SH_R, SH_Y - 96 * n + 24, 27, 2, 0, 80)
""")
const(PA_X=sx(Ui.PAUSE[0][0]), PA_Y=sy(Ui.PAUSE[0][1]), SHS_Y=sy(Ui.SHORT[1]), ACTS_Y=Ui.ACT_SHORT[1], ACT_X=Ui.ACT[0], ACT_Y=Ui.ACT[1], CARD_CX=sx(Ui.SHEET[0] + Ui.SHEET[2] / 2), CARD_CY=sy(Ui.SHEET[1] + Ui.SHEET[3] / 2))
proc("draw pause", "", """
    put(pic("veil"), 0, 0, COVER, 0, 0, 0); PSel = Sel
    for I in range(1, 6): put(pic("p_mon0") + (I - 1) * 2 + (Sel == I), PA_X, PA_Y - 62 * (I - 1), 100, 0, 0, 0)
    if Sel == 3: draw_card(CARD_CX, CARD_CY, 1); return
    if Sel < 3: put(pic("sheet"), SH_X, SH_Y, 100, 0, 0, 0)
    else: put(pic("sheet_short"), SH_X, SHS_Y, 100, 0, 0, 0)
    if Sel == 1: draw_mon_page()
    if Sel == 2: draw_bag_page()
    if Sel == 4: row(pic("w_save1"), 40, 84); row(pic("w_save2"), 40, 116); still("a_save1", ACT_X, ACTS_Y)
    if Sel == 5: row(pic("w_leave1"), 40, 84); row(pic("w_leave2"), 40, 116); still("a_leave1", ACT_X, ACTS_Y)
    if Sel == 2 and Tonics > 0 and Mon > 0: still("a_use1", ACT_X, ACT_Y)
    if PMsg > 0: row(PMsg, 40, 382 - 200 * (Sel == 4))
""")

# ================ the end of this part ================
const(EN_X=sx(Ui.END_AT[0][0]), EN_Y=sy(Ui.END_AT[0][1]), EN_D=Ui.END_AT[1][0] - Ui.END_AT[0][0])
proc("draw end", "", """
    put(pic("veil"), 0, 0, COVER, 0, 0, 0); still("end1", 480, 236); still("end2", 480, 282)
    put(pic("e_menu0") + (Sel == 1), EN_X, EN_Y, 100, 0, 0, 0); put(pic("e_walk0") + (Sel == 2), EN_X + EN_D, EN_Y, 100, 0, 0, 0)
""")

# ================ the modes a scene can open, and the way back into it ================
proc("begin mode", "", """
    if Md == "n": Name = ""; CardOn = 1; CardZ = 1.25; CaretT = Clock
    if Md == "c": Sel = 1; Room = 700; lay(MonS[1])
    if Md == "b": begin_duel()
    if Md == "e": Sel = 2; keep_here(); write_save()
""")
proc("mode done", "", """
    Md = "s"; next_step(); Lock = 1
""")
