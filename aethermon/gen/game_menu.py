# The menu: Continue, More Adventures, New Game, and the three saves they are about.

# ================ pictures ================
draw_pic("card", Ui.card())
two("new", Ui.NEW, "New Game"); two("back", Ui.NEW, "Back"); two("keep", Ui.NEW, "Keep it"); two("replace", Ui.NEW, "Replace")
draw_pic("more0", Ui.more(0)); draw_pic("more1", Ui.more(1))
for i in range(3): draw_pic("slot%d" % i, Ui.slot(i))
draw_pic("version", Ui.label(VERSION, 22, Ui.WHITE, 2))
for name, s, size, col in (("h_list", "More Adventures", 40, Ui.WHITE), ("h_full", "All three places are taken. Replace which one?", 30, Ui.WHITE), ("t_sure", "That adventure will be gone for good once the new one has a name.", 24, "#9a9a9a")): draw_pic(name, Ui.label(s, size, col, 0))
MENU_ART = [(PICS["card"], PICS["version"])]
for n in ("ui_move", "ui_ok", "ui_back"): add_sound(gm, n)

# ================ state ================
var("Hit MX MY MDown Cur Slot Count Str Sum SaveT Sig NewSig")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]; st.lst("Month", MONTHS); st.lst("MonthLen", [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
# what the menu shows of the three saves: name ("" = empty), seconds played, year, month, day, badges, aetherdex
lists("SvN SvT SvY SvM SvD SvB SvX", "", 3)
NAME_CHARS = "abcdefghijklmnopqrstuvwxyz0123456789 -_.'"; NAME_MAX = 12
st.lst("Part", []); st.lst("Chars", list(NAME_CHARS)); const(NAME_MAX=NAME_MAX)
# what can be clicked: screen, box, item
HITS = [("o", Ui.SKIP, 1), ("m", Ui.CARD, 1), ("m", Ui.MORE, 2), ("m", Ui.NEW, 3), ("e", Ui.NEW_ALONE, 3), ("c", Ui.SECOND, 2), ("c", Ui.NEW, 1)]
HITS += [(p, b, i + 1) for p in "lr" for i, b in enumerate(Ui.SLOTS)] + [(p, Ui.NEW, 4) for p in "lr"]

# ================ drawing ================
# One rule for the chosen thing: it is mint, everything else is dark grey. The card is always mint, a shade darker while something else is chosen.
C, SL = Ui.CARD, Ui.SLOTS[0]
const(CARD_X=C[0], CARD_Y=C[1], ROW_R=sx(Ui.ROW_END), ROW_S=Ui.ROW_SIZE, INK=-56, PALE=-30, VER_X=Ui.VERSION_AT[0], VER_Y=Ui.VERSION_AT[1], ROOM_NAME=round(Ui.ROW_END - Ui.ROW_X - Ui.width("Trainer:", Ui.ROW_SIZE) - 24),
      SL_X=sx(SL[0]), SL_Y=sy(SL[1]), SL_L=sx(SL[0] + 34), SL_R=sx(SL[0] + SL[2] - 34), SL_BASE=sy(SL[1] + SL[3] / 2 + 34 * Ui.CAP / 2), SL_UP=sy(SL[1] + 39), SL_LOW=sy(SL[1] + 69), SURE_X=sx(66), SURE_Y=sy(232))
for i, r in enumerate(Ui.ROWS): const(**{"ROW_Y%d" % (i + 1): sy(r)})
proc("time text", "secs", """
    N = floor(secs); Txt = join(floor(N / 60) % 60, "m:", N % 60, "s")
    if N < 60: Txt = join(N, "s")
    if N > 3599: Txt = join(floor(N / 3600) % 24, "h:", Txt)
    if N > 86399: Txt = join(floor(N / 86400), "d:", Txt)
""")
proc("draw menu", "", """
    if Scr == "m":
        Q = -14 * (not Sel == 1); still("card", CARD_X, CARD_Y, Q); Q += INK
        write(SvN[Cur], ROW_R, ROW_Y1, ROW_S, 2, Q, ROOM_NAME)
        time_text(SvT[Cur]); write(Txt, ROW_R, ROW_Y2, ROW_S, 2, Q, 420)
        write(date(Cur), ROW_R, ROW_Y3, ROW_S, 2, Q, 420)
        write(SvB[Cur], ROW_R, ROW_Y4, ROW_S, 2, Q, 400); write(SvX[Cur], ROW_R, ROW_Y5, ROW_S, 2, Q, 320)
        if Count > 1: pick("more", 2, "MORE")
        pick("new", 3, "NEW")
    else: pick("new", 3, "NEW_ALONE")
    still("version", VER_X, VER_Y)
""")
proc("draw list", "", """
    if Scr == "l": still("h_list", 66, 70)
    else: still("h_full", 66, 66)
    for I in range(1, 4):
        Q = Sel == I
        if SvN[I] == "": put(pic("slot2"), SL_X, SL_Y - 108 * (I - 1), 100, 0, 0, 0)
        else:
            put(pic("slot0") + Q, SL_X, SL_Y - 108 * (I - 1), 100, 0, 0, 0)
            write(SvN[I], SL_L, SL_BASE - 108 * (I - 1), 34, 0, Q * -70, 370)
            time_text(SvT[I]); write(Txt, SL_R, SL_UP - 108 * (I - 1), 22, 2, PALE + (INK - PALE) * Q, 260)
            write(date(I), SL_R, SL_LOW - 108 * (I - 1), 22, 2, PALE + (INK - PALE) * Q, 260)
    pick("back", 4, "NEW")
""")
proc("draw sure", "", """
    write(join("Replace ", SvN[Slot], "?"), SURE_X, SURE_Y, 46, 0, 0, 828); still("t_sure", 66, 282)
    pick("replace", 2, "SECOND"); pick("keep", 1, "NEW")
""")
# the list is made again only when something it shows has changed
proc("draw menus", "", """
    NewSig = join(Scr, Sel, "/", Blk)
    if NewSig == Sig: return
    Sig = NewSig; DN = 0
    if Scr == "m" or Scr == "e": draw_menu()
    if Scr == "l" or Scr == "r": draw_list()
    if Scr == "c": draw_sure()
""")

# where a direction leads from the chosen item; nothing happens where there is nothing
proc("steer", "way", """
    if Scr == "m":
        if Sel == 1:
            if way == K_RIGHT: choose(3)
            if way == K_DOWN: choose(3 - (Count > 1))
        else:
            if way == K_UP: choose(1)
            if way == K_RIGHT: choose(3)
            if way == K_LEFT: choose(1 + (Count > 1 and Sel == 3))
    if Scr == "l" or Scr == "r":
        if way == K_UP or way == K_DOWN:
            N = Sel; Q = 1 - 2 * (way == K_UP); K = 0
            while K == 0:
                N += Q
                if N < 1 or N > 4: K = 1
                else:
                    if N == 4 or not SvN[N] == "": K = 1; choose(N)
        if way == K_RIGHT: choose(4)
    if Scr == "c":
        if way == K_LEFT: choose(2)
        if way == K_RIGHT: choose(1)
""")
proc("go menu", "time", """
    if Count > 0: go("m", time)
    else: go("e", time)
""")
proc("arrive menu", "", """
    Sel = 1; Sig = "?"
    if Scr == "e": Sel = 3
    if Scr == "l": Sel = Cur
""")
proc("back", "", """
    if Scr == "l" or Scr == "r": play("ui_back"); go_menu(.1)
    if Scr == "c": play("ui_back"); go("r", .1)
""")
# New Game takes the first free place, or asks which adventure to give up. Nothing is written before the new one has a name.
proc("use", "", """
    if Scr == "m" or Scr == "e":
        play("ui_ok")
        if Sel == 1: Slot = Cur; Fresh = 0; go("w", .6)
        if Sel == 2: go("l", .1)
        if Sel == 3:
            Fresh = 1; Slot = 0
            for I in range(1, 4):
                if Slot == 0 and SvN[I] == "": Slot = I
            if Slot == 0: go("r", .1)
            else: go("w", .6)
        return
    if Scr == "l":
        if Sel == 4: back()
        else: Cur = Sel; store("last", Cur); play("ui_ok"); go("m", .1)
        return
    if Scr == "r":
        if Sel == 4: back()
        else: Slot = Sel; play("ui_ok"); go("c", .1)
        return
    if Sel == 1: back()
    else: play("ui_ok"); go("w", .6)
""")

# ================ saves ================
# Three texts in the Local Storage extension, save1 to save3, with bars between the parts. PARTS says what they are and what is allowed.
# The older AE1 had only the first eight. A text that is not exactly that, or whose check is wrong, counts as an empty place.
PARTS = [("kind", None, None), ("name", None, None), ("SvT", 0, 3e9), ("SvY", 2000, 9999), ("SvM", 1, 12), ("SvD", 1, 31), ("SvB", 0, 8), ("SvX", 0, 999),
         ("Step", 0, 7), ("Place", 1, 4), ("x in cm", 0, 20000), ("y in cm", 0, 20000), ("heading", 0, 15), ("Mon", 0, 3), ("Level", 1, 100), ("Exp", 0, 1000000), ("Health", 0, 999),
         ("use 1", 0, 99), ("use 2", 0, 99), ("use 3", 0, 99), ("use 4", 0, 99), ("Tonics", 0, 99), ("Balls", 0, 99), ("Shard", 0, 1), ("Money", 0, 999999), ("Seen", 0, 15), ("Duel", 0, 2)]
st.lst("PaLo", [p[1] or 0 for p in PARTS]); st.lst("PaHi", [p[2] or 0 for p in PARTS])
var("Fresh Secs Name Step Mon Level Exp Health Tonics Balls Shard Money Seen Duel"); lists("Uses", 0, 4)
const(NPARTS=len(PARTS))
proc("check sum", "bars", """
    Sum = 7; K = 0
    for J in range(1, length(Str) + 1):
        if letter(J, Str) == "|": K += 1
        if K < bars: Sum = (Sum * 31 + where(Chars, letter(J, Str)) + 1) % 999983
""")
proc("read save", "i", """
    Str = stored(join("save", i)); SvN[i] = ""; Q = 0; wipe(Part)
    if length(Str) > 20 and length(Str) < 220:
        Txt = ""; Q = 1
        for J in range(1, length(Str) + 1):
            if letter(J, Str) == "|": push(Part, Txt); Txt = ""
            else:
                Txt = join(Txt, letter(J, Str))
                if where(Chars, letter(J, Str)) == 0: Q = 0
        push(Part, Txt); N = len(Part)
        if not (Part[1] == "AE1" and N == 9 or Part[1] == "AE2" and N == NPARTS + 1) or length(Part[2]) < 1 or length(Part[2]) > NAME_MAX or letter(1, Part[2]) == " ": Q = 0
        if Q == 1:
            check_sum(N - 1)
            if not Part[N] == Sum: Q = 0
            for J in range(3, N):
                if not Part[J] == floor(Part[J]) or Part[J] < PaLo[J] or Part[J] > PaHi[J]: Q = 0
            if Part[6] > MonthLen[Part[5]]: Q = 0
    if Q == 1: SvN[i] = Part[2]; SvT[i] = Part[3]; SvY[i] = Part[4]; SvM[i] = Part[5]; SvD[i] = Part[6]; SvB[i] = Part[7]; SvX[i] = Part[8]
""")
proc("read saves", "", """
    Count = 0; Cur = stored("last"); Slot = 0
    for I in range(1, 4):
        read_save(I)
        if not SvN[I] == "":
            Count += 1
            if Slot == 0 or Cur == I: Slot = I
    Cur = Slot
""")
# SafeP, SafeX, SafeY, SafeH: where the adventure goes on. While a scene runs they stay where it began, so it is seen again from its beginning.
proc("write save", "", """
    Str = join("AE2|", SvN[Slot], "|", floor(Secs), "|", SvY[Slot], "|", SvM[Slot], "|", SvD[Slot], "|", SvB[Slot], "|", SvX[Slot], "|")
    Str = join(Str, Step, "|", SafeP, "|", round(SafeX * 100), "|", round(SafeY * 100), "|", SafeH, "|", Mon, "|", Level, "|", Exp, "|", Health, "|")
    Str = join(Str, Uses[1], "|", Uses[2], "|", Uses[3], "|", Uses[4], "|", Tonics, "|", Balls, "|", Shard, "|", Money, "|", Seen, "|", Duel, "|")
    check_sum(NPARTS); store(join("save", Slot), join(Str, Sum)); store("last", Slot); SaveT = 0
""")
