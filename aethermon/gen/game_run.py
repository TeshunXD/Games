# The loop: keys and mouse, what they do on each screen, entering and leaving an adventure, the background sound, and the one tick a frame that runs it all.

# ================ background sound ================
# Two sprites without a picture play it (tools/music.py), so that it can be faded without touching the other sounds, and one piece can end while the next
# begins. Each piece is started again by the clock, not by its length: what still rings then rings on.
TRACKS = ["house", "town", "route", "lab", "duel"]; airs = [Target("Air 1"), Target("Air 2")]; TRACK_LEN = []
for a in airs: a.visible = False; a.sounds = []; a.costumes = []; a.costume("none", Ui.svg(2, 2, ""), 1, 1)
for n in TRACKS:
    e = index("audio").get("air_" + n, {}); TRACK_LEN.append(e.get("loop_at") or e.get("seconds") or 10)
    for a in airs: add_sound(a, "air_" + n)
missing[:] = list(dict.fromkeys(missing))
st.lst("AirN", ["air_" + n for n in TRACKS]); st.lst("AirL", TRACK_LEN); lists("AirV AirW", 0, 2); st.var("Track", 0); var("AirI AirAt AirOn")
for i, a in enumerate(airs):
    a.script([recv("air%d" % (i + 1)), B("sound_setvolumeto", {"VOLUME": item("AirV", i + 1)}), play(item("AirN", V("Track")))])
    a.script([recv("mix"), B("sound_setvolumeto", {"VOLUME": item("AirV", i + 1)})])
# which piece belongs here: the house, the town, Route 1 beyond the bridge, the lab, the duel
proc("air", "", """
    K = 1 + (Place == VALLEY) + 3 * (Place == LAB)
    if K == 2 and Step > 5 and AX[1] < 80 + 7 * (Track == 3): K = 3
    if Md == "b": K = 5
    if not K == Track:
        if Track > 0: AirW[AirI] = 0; AirW[3 - AirI] = 0
        Track = K; AirI = 3 - AirI; AirV[AirI] = 100; AirW[AirI] = 100; AirAt = Clock + .3
    if Clock + DT / 2 > AirAt:
        # its next round is played by the other sprite, so that the end of this one can ring on
        if AirL[Track] < Clock - AirOn and AirOn > 0: AirI = 3 - AirI; AirV[AirI] = 100; AirW[AirI] = 100
        AirOn = Clock; AirAt = Clock + AirL[Track]
        if AirI == 1: tell("air1")
        else: tell("air2")
    K = 0
    for I in range(1, 3):
        if AirV[I] > AirW[I]: K = 1; Q = AirV[I] - DT * 90; high(Q, 0); AirV[I] = Q
    if K == 1: tell("mix")
""")

# ================ into an adventure and out of it ================
var("Zo HoldT BlackT WX WY")
proc("open adventure", "", """
    Sung = 0; stop_sounds(); Track = 0; AirV[1] = 0; AirV[2] = 0; AirW[1] = 0; AirW[2] = 0
    Step = 0; Place = VALLEY; SafeX = 0; SafeY = 0; SafeH = 0; Mon = 0; Level = 5; Exp = ExpAt[5]; Health = 0; Tonics = 0; Balls = 0; Shard = 0; Money = 300; Seen = 0; Duel = 0; Secs = 0; Name = ""
    Md = "f"; Say = 0; Ask = 0; Gift = 0; CardOn = 0; SkipTo = 0; Bed = 0; CamM = 0; TalkA = 0; Near = 0; HudG = 0; HidG = 0; InGrass = 0; VelX = 0; VelY = 0; SaveT = 0; Hurry = 0; HoldT = 1; Leg = 2; Dark = 0; DarkTo = 0; DarkV = 1; TabH = 0; Bp = ""; Area = 0; AreaT = 0
    for I in range(1, NA + 1): AP[I] = 0; AV[I] = 0; AW[I] = 0; AL[I] = 0; AM[I] = 0
    for I in range(1, 5): Uses[I] = 0
    if Fresh == 0:
        read_save(Slot); Name = Part[2]; Secs = Part[3]
        if Part[1] == "AE2":
            Step = Part[9]; Place = Part[10]; SafeX = Part[11] / 100; SafeY = Part[12] / 100; SafeH = Part[13]; Mon = Part[14]; Level = Part[15]; Exp = Part[16]; Health = Part[17]
            for I in range(1, 5): Uses[I] = Part[17 + I]
            Tonics = Part[22]; Balls = Part[23]; Shard = Part[24]; Money = Part[25]; Seen = Part[26]; Duel = Part[27]
        make_id()
    if Mon > 0:
        # the numbers of an Aethermon may have changed since that save
        stats(Mon, Level); low(Health, SMax)
        for I in range(1, 5): low(Uses[I], MvU[(Mon - 1) * 4 + I])
    if Step < 4: Mon = 0; Tonics = 0; Seen = 0; SvX[Slot] = 0
    if Step == 0: begin_scene(S_WAKE)
    else:
        AP[1] = Place; AX[1] = SafeX; AY[1] = SafeY; AH[1] = SafeH; AG[1] = SafeH; settle(); lens(); make_room(); follow(1); keep_here(); warm_place()
""")
proc("leave", "", """
    write_save(); read_saves(); go_menu(.5)
""")
proc("arrive", "", """
    if To == "w": Scr = To; To = ""; open_adventure(); return
    if Scr == "w":
        # the song again, from its start
        stop_sounds(); Track = 0; Sung = 1; SongAt = Clock
    Scr = To; To = ""; arrive_menu()
""")

# ================ what a key does ================
proc("yes no", "k", """
    if k == K_LEFT or k == K_UP or k == K_W or k == K_A or k == K_RIGHT or k == K_DOWN or k == K_S or k == K_D:
        N = 1 + (k == K_RIGHT or k == K_DOWN or k == K_S or k == K_D)
        if not N == Yes: Yes = N; play("ui_move")
        return
    if TyD < TyE: press_on(); return
    if k == K_OK or k == K_SPACE or k == K_E: answered(); return
    if k == K_ESC or k == K_DEL: Yes = 2; answered()
""")
proc("world key", "k", """
    if Ask == 1: yes_no(k); return
    if Md == "n": name_key(k); return
    N = k == K_OK or k == K_SPACE or k == K_E
    if Md == "f":
        if k == K_ESC or k == K_P or k == K_TAB: open_pause(); return
        if N == 1 and Near > 0: use_near()
        return
    if Md == "s":
        if Say == 1 and N == 1: press_on(); return
        if N == 1 or k == K_ESC: skip_scene()
        return
    W = 0
    if k == K_W or k == K_UP: W = K_UP
    if k == K_S or k == K_DOWN: W = K_DOWN
    if k == K_A or k == K_LEFT: W = K_LEFT
    if k == K_D or k == K_RIGHT: W = K_RIGHT
    if Md == "p":
        if W == K_UP and Sel > 1: PMsg = 0; choose(Sel - 1)
        if W == K_DOWN and Sel < 5: PMsg = 0; choose(Sel + 1)
        if N == 1: pause_act()
        if k == K_ESC or k == K_P or k == K_TAB or k == K_DEL: close_pause()
        return
    if Md == "c":
        if W == K_LEFT and Sel > 1: pick_it(Sel - 1)
        if W == K_RIGHT and Sel < 3: pick_it(Sel + 1)
        if N == 1: ask_pick()
        return
    if Md == "b":
        if W > 0: duel_steer(W)
        if N == 1:
            if Bp == "play": duel_press()
            else: duel_use()
        if k == K_ESC or k == K_DEL: duel_back()
        return
    if Md == "e":
        if W == K_LEFT: choose(1)
        if W == K_RIGHT: choose(2)
        if N == 1: end_use()
""")
proc("end use", "", """
    play("ui_ok")
    if Sel == 1: leave()
    else: mode_done()
""")
proc("pressed", "k", """
    if Scr == "w": world_key(k); return
    if Scr == "o":
        if T < PROMPT:
            if T > SKIP_IN and k < K_DEL: skip_opening()
        else: play("ui_ok"); go_menu(.35)
        return
    if k == K_OK or k == K_SPACE: use(); return
    if k == K_ESC or k == K_DEL: back(); return
    if k == K_W or k == K_UP: steer(K_UP)
    if k == K_S or k == K_DOWN: steer(K_DOWN)
    if k == K_A or k == K_LEFT: steer(K_LEFT)
    if k == K_D or k == K_RIGHT: steer(K_RIGHT)
""")

# ================ the mouse ================
for n, f in (("HitS", lambda s, b, i: s), ("HitL", lambda s, b, i: sx(b[0])), ("HitR", lambda s, b, i: sx(b[0] + b[2])), ("HitT", lambda s, b, i: sy(b[1])), ("HitB", lambda s, b, i: sy(b[1] + b[3])), ("HitI", lambda s, b, i: i)): st.lst(n, [f(*h) for h in HITS])
const(NHITS=len(HITS))
# Zo names what can be clicked at the moment (the first entry of HITS)
proc("find hit", "", """
    Zo = Scr; Hit = 0
    if Scr == "w":
        Zo = join("w", Md)
        if Md == "s": Zo = "wk"
        if Md == "b": Zo = join("w", 1 + (Bp == "moves") + 2 * (Bp == "bag"))
        if Md == "b" and Bp == "play": Zo = ""
        if Ask == 1: Zo = join("y", 1 + Low)
    for I in range(1, NHITS + 1):
        if HitS[I] == Zo and MX > HitL[I] and MX < HitR[I] and MY < HitT[I] and MY > HitB[I]: Hit = HitI[I]
    if Scr == "m" and Hit == 2 and Count < 2: Hit = 0
    if Scr == "l" and Hit < 4 and Hit > 0:
        if SvN[Hit] == "": Hit = 0
    if Zo == "wk" and SkipTo == 0: Hit = 0
""")
# the mouse has moved: what it is on is chosen
proc("hover", "", """
    if Scr == "o": SkipH = Hit * (T < PROMPT); return
    if not Scr == "w":
        if Hit > 0: choose(Hit)
        return
    TabH = 0; SkipH = 0
    if Zo == "wk": SkipH = Hit; return
    if Hit == 0: return
    if Ask == 1:
        if not Yes == Hit: Yes = Hit; play("ui_move")
        return
    if Md == "f": TabH = 1
    if Md == "c": pick_it(Hit - 10)
    if Md == "b": pick_move(Hit)
    if Md == "e": choose(Hit)
""")
proc("clicked", "", """
    if Scr == "o":
        if T < PROMPT:
            if Hit == 1 and T > SKIP_IN: skip_opening()
        else: play("ui_ok"); go_menu(.35)
        return
    if not Scr == "w":
        if Hit > 0: Sel = Hit; use()
        return
    if Ask == 1:
        if TyD < TyE: press_on()
        else:
            if Hit > 0: Yes = Hit; answered()
        return
    if Md == "s":
        if Hit == 1: skip_scene()
        else:
            if Say == 1: press_on()
        return
    if Md == "f":
        if Hit == 1: TabH = 0; open_pause(); return
        if Near > 0:
            if Near > 100: WX = ThX[Near - 100]; WY = ThY[Near - 100]
            else: WX = AX[Near]; WY = AY[Near]
            if sq(MX - (WX - CamX) * UX) + sq(MY - (WY - CamY) * UY - 40) < 8100: use_near()
        return
    if Md == "b" and Bp == "play": duel_press(); return
    if Hit == 0: return
    if Md == "p":
        if Hit < 6: PMsg = 0; choose(Hit)
        else:
            if Hit == 6 + (Sel > 3) and not Sel == 3: pause_act()
    if Md == "c": pick_it(Hit - 10); ask_pick()
    if Md == "b": Sel = Hit; duel_use()
    if Md == "e": Sel = Hit; end_use()
""")

# ================ keys and mouse, once a frame ================
# A press counts once, on the frame it is first seen, and only when nothing is changing: `go` and everything else that opens another screen sets Lock,
# so nothing else that went down in this frame counts, and nothing does while the picture is fading out.
# A quick tap can go down and up between two frames, where the blocks that ask "is it down?" never see it. The hats at the end of this file do
# hear it, and leave a note in Tap (keys) and Tapped (mouse), which counts as being down for one frame.
var("KI")
proc("read input", "", """
    Lock = 0
    for KI in range(1, NKEYS + 1):
        if key(KeyN[KI]) or Tap[KI] == 1:
            Tap[KI] = 0
            if Held[KI] == 0:
                Held[KI] = 1
                if Lock == 0 and To == "" and WmAt == 0 and len(WmQ) == 0 or Lock == 0 and To == "" and Blk < 1 and Dark < 1: pressed(KI)
        else: Held[KI] = 0
    if Scr == "w" and Md == "n" and Ask == 0 and Held[K_DEL] == 1 and Clock > DelT and not Name == "": drop_letter(); play("type"); DelT = Clock + .07
    if not (mx() == MX and my() == MY):
        MX = mx(); MY = my()
        if To == "": find_hit(); hover()
    if down() or Tapped == 1:
        Tapped = 0
        if MDown == 0:
            MDown = 1
            if Lock == 0 and To == "": find_hit(); clicked()
    else: MDown = 0
    if Held[K_OK] == 1 or Held[K_SPACE] == 1 or Held[K_E] == 1 or MDown == 1: HoldT += DT
    else: HoldT = 0
""")

# ================ the adventure, once a frame ================
proc("adventure", "", """
    # black inside the adventure; it lifts when everything that is about to be seen is ready
    if not Dark == DarkTo:
        if DarkTo == 1: Dark += DT / DarkV; low(Dark, 1)
        else:
            if len(WmQ) == 0 or Dark < 1: Dark -= DT / DarkV; high(Dark, 0)
    if Blk == 1: return
    air(); Hurry = HoldT > .45 and (Md == "s" or Md == "b"); DT = DT * (1 + 2 * Hurry)
    if not Md == "p": Secs += DT / (1 + 2 * Hurry); SaveT += DT
    if Md == "f":
        walk_on(); look_ahead()
        # the name of the town, or of the route once you are off the bridge
        AreaT -= DT; high(AreaT, 0)
        if Place == VALLEY and Dark == 0:
            K = 1 + (AX[1] < 78 + 10 * (Area == 2))
            if not K == Area: Area = K; AreaT = 3.4
        if SaveT > 10: write_save()
    if Md == "s": scene_on(DT)
    if Md == "n" or Md == "c":
        if Ask == 1: talk_on(DT)
    if Md == "b": duel_on(DT)
    if Md == "d" and Dark == 1: through()
    if Md == "f" or Md == "s" or Md == "d": walk_them(DT)
    if not Md == "p" and not Md == "b": move_camera()
    if Gift > 0: GiftT += DT
    HudG += ((Md == "f") - HudG) * clamp(DT * 10)
    if Md == "f" and HudG > .985: HudG = 1
    if Hurry == 1 and Say == 1 and Md == "s" and TyD == TyE and HoldT > .9: HoldT = .55; press_on()
""")
proc("draw adventure", "", """
    DN = 0
    if Md == "b":
        if BShown == 1: draw_duel()
        else: draw_world()
        draw_shutters()
    else:
        draw_world()
        if Md == "p": draw_pause()
        if Md == "c": draw_picks()
        if Gift > 0: draw_gift()
        if CardOn == 1: CardZ += ((1 + .25 * (Say == 0)) - CardZ) * clamp(DT * 12); put(pic("veil"), 0, 0, COVER, 25, 0, 0); draw_card(0, 336 - 272 * CardZ, CardZ)
        if Md == "n" and Ask == 0: still("h_type", 480, 40); still("t_type", 480, 522)
        if Say == 1: draw_talk()
        if Md == "e": draw_end()
        if HudG > .02: draw_hud()
    if SkipTo > 0 and Dark < 1: put(pic("skip_dark"), SK_X, SK_Y, 100, 0, 0, 0); put(pic("skip0") + SkipH, SK_X, SK_Y, 100, 0, 55, 0)
    Q = Blk; high(Q, Dark)
    if Q > 0: put(pic("black"), 0, 0, COVER, 100 - 100 * Q, 0, 0)
    if Q == 1 and len(WmQ) > 0: BlackT += DT
    else: BlackT = 0
    if BlackT > .4: put(pic("loader"), 0, 0, 100, 100 - 100 * clamp(BlackT * 3 - 1.2), -20, 150 * Clock)
    if not DN == LastN: Dirty = 1; LastN = DN
""")

# ================ the tick ================
st.lst("Warm", [0] * len(gm.costumes))
WARM_TITLE = "warm_up(%d, %d)" % TITLE_ART
proc("draw", "", """
    if Scr == "w": draw_adventure(); return
    if Scr == "o": DN = 0; draw_opening()
    else: draw_menus()
    if Blk > 0: put(pic("black"), 0, 0, COVER, 100 - 100 * Blk, 0, 0)
    if not DN == LastN: Dirty = 1; LastN = DN
""")
proc("tick", "", """
    DT = timer() - Now; Now = timer(); high(DT, 0); Clock += DT
    if Scr == "o":
        if T < SHUTTERS and T + DT > SHUTTERS: play("whoosh")
        if T < SHUTTERS_END and T + DT > SHUTTERS_END: WARM_TITLE
        T += DT
    keep_song(); low(DT, 1); read_input(); low(DT, .1)
    if not To == "":
        Blk += DT / Fd
        if Blk > 1: Blk = 1; arrive()
    else:
        if Blk > 0 and (Blk < 1 or len(WmQ) == 0): Blk -= DT / Fd; high(Blk, 0)
    if Scr == "w": adventure()
    draw()
    if len(WmQ) > 0:
        if Scr == "w" and Blk < 1 and Dark < 1: warm(.001)
        else: warm(.012 + .02 * (Scr == "w"))
""".replace("WARM_TITLE", WARM_TITLE))
gm.script([flag(), hide(), B("localstorage_setProjectId", {"ID": "aethermon"}), *code("""
    Scr = "o"; To = ""; T = 0; Clock = 0; Blk = 0; Fd = 1; DN = 0; LastN = 0; Sig = ""; WmAt = 0; TyN = 1; SmOn = 0; SmLast = 0; SmAt = SMOKE; SongOn = 0; SongAt = SONG_B; Sung = 1; SkipH = 0; Sel = 0; MDown = 1; Tapped = 0; MX = mx(); MY = my(); Track = 0; AirI = 1; Dark = 0; HoldT = 0; Md = ""
    wipe(WmQ)
    for KI in range(1, NKEYS + 1): Held[KI] = 1; Tap[KI] = 0
    for I in range(1, NCOST + 1): Warm[I] = 0
    read_saves(); Now = timer(); play("SONG_1")
""".replace("SONG_1", SONG1[0]).replace("NCOST", str(len(gm.costumes)))),
    # one round a frame: stamping asks for a new frame by itself, and when nothing was drawn wait(0) does
    forever([call("tick"), ifelse(eq(V("Dirty"), 1), [setv("Dirty", 0), call("paint")], [wait(0)])])])
for i, k in enumerate(KEYNAMES): gm.script([B("event_whenkeypressed", fields={"KEY_OPTION": [k, None]}), replace("Tap", i + 1, 1)])
st.script([B("event_whenstageclicked"), setv("Tapped", 1)])
unknown = {n for n in used if n not in gm.vars and n not in st.vars and n not in gm.lists and n not in st.lists}
assert not unknown, unknown
