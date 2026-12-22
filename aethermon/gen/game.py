# The game. Exec'd by build.py after lib is loaded.
#
# One sprite, one loop, no clones. Every frame the tick works out what is on screen and puts it in the picture list (DC..DR, DN of them, back to
# front); when that list differs from the last one, `paint` stamps all of it with the pen. A still screen costs next to nothing.
#
# Scr says where the player is:  o the opening and the title   m the menu   e the menu without a save   l More Adventures   n the name
#                                r which one to replace   c is that sure   g the plain card after New Game and Continue
import ast
S = Tl
sx = lambda x: x - SCR_HW                                # screen units from the top left -> stage coordinates
sy = lambda y: SCR_HH - y
VERSION = "v0.1.0"

# ================ pictures ================
art("shutter", "shutter_top", SCR_W, SCR_HH); art("shutter", "shutter_bottom", SCR_W, SCR_HH)
art("title", "loader", 128, 128);
for n in S.PICTURES: art("title", n, 240, 240)
art("title", "silhouette", 360, 400); art("title", "subtitle", 660, 236)
for i in range(1, 9): art("title", "logo_cut_%d" % i, 580, 200)
art("title", "logo", 580, 200)
LAST_ART = len(gm.costumes)
# smoke: small bitmaps shown larger. bursts[i] = (first costume, how many)
# TurboWarp draws bitmaps with hard pixels, so each one is stamped twice, half a pixel of its own apart, which softens the steps for no extra memory.
# Its alpha is made thinner here, so that the two together are exactly as dense as the picture was.
THIN = [round(255 * (1 - (1 - a / 255) ** .5)) for a in range(256)]
smoke = index("art/smoke"); bursts = []
if not smoke.get("bursts"): missing.append("gen/art/smoke: bursts")
for name, frames in smoke.get("bursts", {}).items():
    bursts.append((len(gm.costumes) + 1, len(frames)))
    for f in frames:
        from PIL import Image
        e = smoke[f]; im = Image.open(os.path.join(HERE, "art", "smoke", e["file"])).convert("RGBA"); im.putalpha(im.getchannel("A").point(THIN)); b = io.BytesIO(); im.save(b, "PNG", optimize=True); data = b.getvalue()
        w, h = png_size(data); add_pic(name + ":" + f, data, w / 2, h / 2, w / 2 * e["ax"] / e["w"] * 2, h / 2 * e["ay"] / e["h"] * 2, "png", 2); SMOKE_SIZE = 100 * e["w"] / (w / 2) + .5; HALF = e["w"] / w / 4      # a little larger, so the shifted ones still reach the edges
if not bursts:
    SMOKE_SIZE = 100; HALF = 0
    for c in ("#8c1030", "#3c1478"):
        draw_pic("smoke" + c, (Ui.svg(SCR_W, SCR_H, '<ellipse cx="480" cy="540" rx="330" ry="330" fill="%s" opacity=".6"/>' % c), SCR_W, SCR_H, SCR_HW, SCR_HH)); bursts.append((len(gm.costumes), 1))

# solid colours for the flash and the fades: tiny, shown large
def solid(name, col): draw_pic(name, (Ui.svg(SCR_W // 60, SCR_H // 60, '<rect width="%d" height="%d" fill="%s"/>' % (SCR_W // 60, SCR_H // 60, col)), SCR_W // 60, SCR_H // 60, SCR_W // 120, SCR_H / 120))
solid("white", "#fff"); solid("black", "#000"); COVER = 6100

draw_pic("now", Ui.label("NOW", 42, "#5c5c5c", 2)); draw_pic("loading", Ui.label("LOADING", 42, "#5c5c5c"))
draw_pic("skip0", Ui.skip(0)); draw_pic("skip1", Ui.skip(1))
draw_pic("prompt", Ui.label("CLICK TO PLAY", 25, Ui.WHITE, 1))
draw_pic("card", Ui.card())
def two(name, box, *a): [draw_pic(name + str(i), Ui.button(a[0], box[2], box[3], i)) for i in (0, 1)]
two("new", Ui.NEW, "New Game"); two("back", Ui.NEW, "Back"); two("start", Ui.NEW, "Start"); two("keep", Ui.NEW, "Keep it"); two("replace", Ui.NEW, "Replace")
draw_pic("start_off", Ui.button("Start", *Ui.NEW[2:], 0, True))
draw_pic("more0", Ui.more(0)); draw_pic("more1", Ui.more(1))
for i in range(3): draw_pic("slot%d" % i, Ui.slot(i))
draw_pic("field", Ui.panel(*Ui.FIELD[2:], 26, Ui.DARK)); draw_pic("caret", Ui.panel(4, 44, 2, Ui.MINT))
draw_pic("version", Ui.label(VERSION, 22, Ui.WHITE, 2))
for name, s, size, col, anchor in (("h_list", "More Adventures", 40, Ui.WHITE, 0), ("h_full", "All three places are taken. Replace which one?", 30, Ui.WHITE, 0), ("h_name", "What is your name?", 44, Ui.WHITE, 0),
        ("t_name", "Up to 12 letters. Type it, then press Enter.", 22, "#9a9a9a", 0), ("t_sure", "That adventure will be gone for good.", 24, "#9a9a9a", 0),
        ("t_new", "Your adventure is saved. The first town is the next part.", 24, "#9a9a9a", 1), ("t_again", "The first town is the next part.", 24, "#9a9a9a", 1), ("t_key", "Press any key", 22, "#9a9a9a", 1)):
    draw_pic(name, Ui.label(s, size, col, anchor))

# the typed letters: one costume for each letter, size and colour; a letter's place, when it comes and when it goes
LINES = {"teshun": (-155, 167, 75, Ui.CORAL), "presents": (-113, 238, 54, Ui.WHITE), "assoc": (-113, 305, 54, Ui.WHITE), "jockstar": (-155, 384, 72, Ui.MINT)}      # x from the middle, baseline, size, colour
letters = []
for key_, (words, t0, a, t1, b) in S.TYPED.items():
    x, y, size, col = LINES[key_]
    for i, (c, dx) in enumerate(zip(words, Ui.spots(words, size))):
        if c == " ": continue
        n = "%s%d%s" % (col, size, c)
        if n not in PICS: draw_pic(n, Ui.letter(c, size, col))
        letters.append((PICS[n], round((x + dx) * 2) / 2, sy(y), t0 + i * a, t1 + i * b))
letters.sort(key=lambda l: l[3])
# the letters of names and numbers: white, one size, tinted and scaled where they are used
GLYPH = 34
for c in Ui.CHARS:
    if c != " ": draw_pic("g_" + c, Ui.letter(c, GLYPH, Ui.WHITE))
    else: draw_pic("g_ ", (Ui.svg(2, 2, ""), 2, 2, 1, 1))
G0 = PICS["g_" + Ui.CHARS[0]] - 1; NG = len(Ui.CHARS)

# ================ sounds ================
SONG1, SONG2 = S.MUSIC["first"], S.MUSIC["second"]
add_sound(gm, SONG1[0], SONG1[2]); add_sound(gm, SONG2[0], SONG2[2])
for n in ("ui_move", "ui_ok", "ui_back", "whoosh"): add_sound(gm, n)
add_sound(gm, "type", gain=2.3)                        # made very quiet; the song would cover it

# ================ blocks for pyblocks ================
def key_down(k): return key(k) if isinstance(k, str) else B("sensing_keypressed", {"KEY_OPTION": Dyn(k, Menu("sensing_keyoptions", "KEY_OPTION", "space"))}, boolean=True)
def clamp01(x): return add(mul(x, and_(gt(x, 0), lt(x, 1))), not_(lt(x, 1)))
def play(n): return B("sound_play", {"SOUND_MENU": Menu("sound_sounds_menu", "SOUND_MENU", n)})
def still(name, x, y, bright=0): return call("put", PICS[name], sx(x), sy(y), 100, 0, bright, 0)
def pick(name, n, box): b = getattr(Ui, box); return call("put", add(PICS[name + "0"], eq(V("Sel"), n)), sx(b[0]), sy(b[1]), 100, 0, 0, 0)      # a button, mint while item n is the chosen one
TOOLS = {
    "timer": timer, "key": key_down, "down": mousedown, "mx": mousex, "my": mousey, "rnd": rnd, "letter": letter, "length": lenstr, "play": play, "len": llen,
    "ramp": lambda a, d: clamp01(div(sub(V("T"), a), d)), "clamp": clamp01, "pic": lambda n: PICS[n], "wipe": clearl, "push": addl, "has": contains,
    "stop_sounds": lambda: B("sound_stopallsounds"), "number": lambda: B("looks_costumenumbername", fields={"NUMBER_NAME": ["number", None]}), "wear": costume,
    "store": lambda k, v: B("localstorage_set", {"KEY": k, "VALUE": v}), "stored": lambda k: B("localstorage_get", {"KEY": k}),
    "today": lambda w: B("sensing_current", fields={"CURRENTMENU": [w, None]}), "where": lambda l, v: B("data_itemnumoflist", {"ITEM": v}, {"LIST": LF(l)}),
    "stamp": lambda: B("pen_stamp"), "wash": lambda: B("pen_clear"), "size": setsize, "turn": point, "at": gotoxy, "fx": seteff, "still": still, "pick": pick,
    "date": lambda i: join(join(item("Month", item("SvM", i)), " "), join(item("SvD", i), join(", ", item("SvY", i))))}

# ================ state ================
for n in ("Scr", "To", "Fd", "Blk", "Lock", "T", "DT", "Now", "Clock", "SongAt", "SongOn", "Dirty", "DN", "LastN", "Sig", "NewSig", "Warm", "I", "J", "K", "N", "P", "Q", "W", "X", "Txt", "KI",
          "Hit", "MX", "MY", "MDown", "Sel", "SkipH", "TyN", "SmOn", "SmT", "SmAt", "SmLast", "Cur", "Slot", "Count", "Fresh", "Name", "Str", "Sum", "SaveT", "DelT", "CaretT"): gm.var(n, 0)
CAPACITY = 140
for n in ("DC", "DX", "DY", "DS", "DG", "DB", "DR"): st.lst(n, [0] * CAPACITY)
KEYNAMES = ["enter", "space", "escape", "backspace", "up arrow", "down arrow", "left arrow", "right arrow", *"abcdefghijklmnopqrstuvwxyz0123456789-_.'"]
K_OK, K_SPACE, K_ESC, K_DEL, K_UP, K_DOWN, K_LEFT, K_RIGHT = range(1, 9); K_CHAR = 9
k_of = lambda c: KEYNAMES.index(c) + 1; K_W, K_A, K_S, K_D = map(k_of, "wasd")
NKEYS = len(KEYNAMES); st.lst("KeyN", KEYNAMES); st.lst("Held", [1] * NKEYS); st.lst("Tap", [0] * NKEYS); st.var("Tapped", 0)
for n, i in (("LC", 0), ("LX", 1), ("LY", 2), ("LIn", 3), ("LOut", 4)): st.lst(n, [round(l[i], 4) for l in letters])
NL = len(letters)
st.lst("Adv", [round(Ui.advance(c, 0) * 100, 3) for c in Ui.CHARS]); st.lst("Kern", [round(Ui.FONT["kern"].get(a + b, 0) / Ui.FONT["upm"] * 100, 2) for a in Ui.CHARS for b in Ui.CHARS])
st.lst("BuA", [b[0] for b in bursts]); st.lst("BuN", [b[1] for b in bursts]); NB = len(bursts)
WARM = [i for i in range(1, LAST_ART + 1) if gm.costumes[i - 1]["name"] not in ("shutter_top", "shutter_bottom", "loader")] + [PICS["card"], PICS["more0"], PICS["more1"], PICS["skip0"], PICS["skip1"]]      # drawn once in the dark, so nothing stutters later
st.lst("WarmC", WARM); NW = len(WARM)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]; st.lst("Month", MONTHS); st.lst("MonthLen", [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
# the three saves: name ("" = empty), seconds played, year, month, day, badges, aetherdex
for n in ("SvN", "SvT", "SvY", "SvM", "SvD", "SvB", "SvX"): st.lst(n, ["", "", ""])
st.lst("Part", []); st.lst("Chars", list("abcdefghijklmnopqrstuvwxyz0123456789 -_.'")); NCHARS = 41; NAME_MAX = 12
# what can be clicked: screen, box, item
HITS = [("o", Ui.SKIP, 1), ("m", Ui.CARD, 1), ("m", Ui.MORE, 2), ("m", Ui.NEW, 3), ("e", Ui.NEW_ALONE, 3), ("n", Ui.SECOND, 1), ("n", Ui.NEW, 2), ("c", Ui.SECOND, 2), ("c", Ui.NEW, 1)]
HITS += [(p, b, i + 1) for p in "lr" for i, b in enumerate(Ui.SLOTS)] + [(p, Ui.NEW, 4) for p in "lr"]; NHITS = len(HITS)
for n, f in (("HitS", lambda s, b, i: s), ("HitL", lambda s, b, i: sx(b[0])), ("HitR", lambda s, b, i: sx(b[0] + b[2])), ("HitT", lambda s, b, i: sy(b[1])), ("HitB", lambda s, b, i: sy(b[1] + b[3])), ("HitI", lambda s, b, i: i)): st.lst(n, [f(*h) for h in HITS])

env = dict(globals())
env.update({n: getattr(S, n) for n in ("SHUTTERS", "SHUTTERS_END", "SKIP_IN", "LETTER_FADE", "CREDITS_END", "HIT", "HIT_PEAK", "HIT_END", "SUBTITLE", "SMOKE", "SMOKE_FPS", "SMOKE_FADE", "PROMPT", "PROMPT_FADE")})
env.update(CREDITS=min(v[1] for v in S.TYPED.values()), GAP_A=S.SMOKE_GAP[0], GAP_B=S.SMOKE_GAP[1], SONG_B=SONG2[1], SONG_LEN=SONG2[2])
for i, r in enumerate(Ui.ROWS): env["ROW_Y%d" % (i + 1)] = sy(r)
class Coder(Pb.Coder):
    """pyblocks, plus lists by name for the few tools that take one"""
    LISTS = ("wipe", "push", "where", "len")
    def x(s, n):
        if isinstance(n, ast.Call) and n.func.id in s.LISTS: return TOOLS[n.func.id](n.args[0].id, *[s.x(a) for a in n.args[1:]])
        return super().x(n)
    def stmt(s, n):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and n.value.func.id in s.LISTS: return [s.x(n.value)]
        return super().stmt(n)
code = Coder(env, TOOLS)
def proc(name, args, body): define(gm, name, args.split(), code(body, args))

# ================ the picture list ================
proc("put", "c x y s g b r", """
    DN += 1
    if not (DC[DN] == c and DX[DN] == x and DY[DN] == y and DS[DN] == s and DG[DN] == g and DB[DN] == b and DR[DN] == r):
        DC[DN] = c; DX[DN] = x; DY[DN] = y; DS[DN] = s; DG[DN] = g; DB[DN] = b; DR[DN] = r; Dirty = 1
""")
proc("paint", "", """
    if Warm > 0 and Warm < NW + 1: wear(WarmC[Warm]); at(0, 0); size(100); stamp(); Warm += 1
    wash()
    for I in range(1, DN + 1):
        wear(DC[I]); size(DS[I]); turn(90 + DR[I]); at(DX[I], DY[I]); fx("GHOST", DG[I]); fx("BRIGHTNESS", DB[I]); stamp()
""")
# a line of text from the letter costumes: baseline at x, y; align 0 left, 1 middle, 2 right; narrowed to fit into `room`. A letter is found by
# putting its costume on and reading its number, because lists and = do not tell capitals from small letters.
proc("glyph", "ch", """
    wear("g_ "); wear(join("g_", ch)); N = number() - G0
""")
proc("write", "s x y size align bright room", """
    W = 0; P = 0; K = 1
    for J in range(1, length(s) + 1):
        glyph(letter(J, s))
        if P > 0: W += Kern[(P - 1) * NG + N]
        W += Adv[N]; P = N
    K = size / 100
    if W * K > room: K = room / W
    X = x - W * K * align / 2; P = 0
    for J in range(1, length(s) + 1):
        glyph(letter(J, s))
        if P > 0: X += Kern[(P - 1) * NG + N] * K
        if not letter(J, s) == " ": put(G0 + N, round(X * 2) / 2, y, K * GLYPH_PCT, 0, bright, 0)
        X += Adv[N] * K; P = N
""".replace("GLYPH_PCT", "%g" % (10000 / GLYPH)))

# ================ the opening ================
# Everything is worked out from T, the seconds since the green flag, so it keeps step with the song at any frame rate.
half = lambda n: SIZES[n][1] / 2
LOGO_Y, SUB_Y, SIL_Y = 148, -85, -100
env.update(TOP_X=sx(SIZES["shutter_top"][2]), TOP_Y=sy(SIZES["shutter_top"][3]), BOT_X=sx(SIZES["shutter_bottom"][2]), BOT_Y=-SIZES["shutter_bottom"][3], LOGO_Y=LOGO_Y, SUB_Y=SUB_Y, SIL_Y=SIL_Y, PROMPT_Y=sy(504), SK_X=sx(Ui.SKIP_BOX[0]), SK_Y=sy(Ui.SKIP_BOX[1]),
           FIRST_CUT=PICS["logo_cut_1"])
proc("draw loading", "", """
    if T > SHUTTERS:
        Q = ramp(SHUTTERS + .05, SHUTTERS_END - SHUTTERS - .05); Q = Q * Q * (3 - 2 * Q) * 272; W = 100 - 100 * ramp(SHUTTERS, .08)
        put(pic("shutter_top"), TOP_X, TOP_Y + Q, 100, W, 0, 0); put(pic("shutter_bottom"), BOT_X, BOT_Y - Q, 100, W, 0, 0)
    Q = 100 * ramp(SHUTTERS, .2)
    if Q < 100: put(pic("now"), -80, -15, 100, Q, 0, 0); put(pic("loading"), 80, -15, 100, Q, 0, 0)
    Q = ramp(SHUTTERS, SHUTTERS_END - SHUTTERS)
    put(pic("loader"), 0, 0, 100 + 420 * Q * Q, 100 * Q, -20, 150 * T + 120 * Q)
""")
proc("draw credits", "", "".join(f"""
    if T > {a} and T < {b + fb}: put(pic("{n}"), {x} + {v} * (T - {a}), {y}, {z}, 100 - 100 * ramp({a}, {fa}) * (1 - ramp({b}, {fb})), 0, 0)""" for n, (x, y, z, v, a, fa, b, fb) in S.PICTURES.items()) + """
    for I in range(1, NL + 1):
        if T > LIn[I] and T < LOut[I] + LETTER_FADE: put(LC[I], LX[I], LY[I], 100, 100 - 100 * ramp(LIn[I], LETTER_FADE) * (1 - ramp(LOut[I], LETTER_FADE)), 0, 0)
    if TyN < NL + 1 and T > LIn[TyN]:
        play("type")
        while TyN < NL + 1 and T > LIn[TyN]: TyN += 1
""")
proc("draw smoke", "", """
    if SmOn == 0 and T > SmAt:
        if SmLast == 0: N = rnd(1, NB)
        else:
            N = rnd(1, NB - 1)
            if N > SmLast - 1: N += 1
        SmOn = N; SmLast = N; SmT = T
    if SmOn > 0:
        Q = floor((T - SmT) * SMOKE_FPS); W = BuN[SmOn] / SMOKE_FPS
        if T - SmT > W: SmOn = 0; SmAt = T + rnd(GAP_A * 100, GAP_B * 100) / 100
        else:
            W = 100 - 100 * clamp((T - SmT + .02) / SMOKE_FADE) * clamp((SmT + W - T) / SMOKE_FADE); Q += BuA[SmOn]
            put(Q, 0 - HALF, HALF, SMOKE_SIZE, W, 0, 0); put(Q, HALF, 0 - HALF, SMOKE_SIZE, W, 0, 0)
""")
proc("draw title", "", """
    if T < HIT_END:
        Q = ramp(HIT, HIT_PEAK - HIT); W = 1 - ramp(HIT_PEAK, HIT_END - HIT_PEAK); Q = Q * Q * (3 - 2 * Q) * W * W * (3 - 2 * W)
        put(pic("white"), 0, 0, COVER, 100 - 96 * Q, 0, 0); put(pic("silhouette"), 12, SIL_Y, 82, 86, 0, 0)
        put(FIRST_CUT + floor((T - HIT) / (HIT_END - HIT) * 8), 0, LOGO_Y, 100, 0, 0, 0)
    else:
        if T > SMOKE: draw_smoke()
        if T > SUBTITLE: put(pic("subtitle"), 0, SUB_Y, 100, 0, 0, 0)
        put(pic("logo"), 0, LOGO_Y, 100, 0, 0, 0)
    if T > PROMPT: put(pic("prompt"), 0, PROMPT_Y, 100, 100 - 100 * ramp(PROMPT, PROMPT_FADE), 0, 0)
""")
proc("draw opening", "", """
    if T < SHUTTERS_END: draw_loading()
    if T > CREDITS and T < CREDITS_END + .1: draw_credits()
    if T > HIT: draw_title()
    if T > SKIP_IN and T < PROMPT + .2: put(pic("skip0") + SkipH, SK_X, SK_Y, 100, 100 - 100 * ramp(SKIP_IN, .3) * (1 - ramp(PROMPT, .2)), 0, 0)
""")

# ================ the other screens ================
# One rule for the chosen thing: it is mint, everything else is dark grey. The card is always mint, a shade darker while something else is chosen.
C, SL = Ui.CARD, Ui.SLOTS[0]
env.update(CARD_X=C[0], CARD_Y=C[1], ROW_R=sx(Ui.ROW_END), ROW_S=Ui.ROW_SIZE, INK=-56, PALE=-30, VER_X=Ui.VERSION_AT[0], VER_Y=Ui.VERSION_AT[1], ROOM_NAME=round(Ui.ROW_END - Ui.ROW_X - Ui.width("Trainer:", Ui.ROW_SIZE) - 24),
           SL_X=sx(SL[0]), SL_Y=sy(SL[1]), SL_L=sx(SL[0] + 34), SL_R=sx(SL[0] + SL[2] - 34), SL_BASE=sy(SL[1] + SL[3] / 2 + 34 * Ui.CAP / 2), SL_UP=sy(SL[1] + 39), SL_LOW=sy(SL[1] + 69),
           FIELD_X=Ui.FIELD[0], FIELD_Y=Ui.FIELD[1], FI_X=Ui.FIELD[0] + 34, FI_L=sx(Ui.FIELD[0] + 34), FI_BASE=sy(Ui.FIELD[1] + 46 + 46 * Ui.CAP / 2), CARET_Y=sy(Ui.FIELD[1] + 24),
           START_X=Ui.NEW[0], START_Y=Ui.NEW[1], SURE_Y=sy(232), HELLO_Y=sy(250))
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
proc("draw name", "", """
    still("h_name", 66, 176); still("field", FIELD_X, FIELD_Y); still("t_name", 66, 342)
    X = FI_L
    if not Name == "": write(Name, FI_L, FI_BASE, 46, 0, 0, 640)
    if floor((Clock - CaretT) * 1.8) % 2 == 0: put(pic("caret"), X + 5, CARET_Y, 100, 0, 0, 0)
    pick("back", 1, "SECOND")
    if Name == "": still("start_off", START_X, START_Y)
    else: pick("start", 2, "NEW")
""")
proc("draw sure", "", """
    write(join("Replace ", SvN[Slot], "?"), FI_L, SURE_Y, 46, 0, 0, 828); still("t_sure", 66, 282)
    pick("replace", 2, "SECOND"); pick("keep", 1, "NEW")
""")
proc("draw adventure", "", """
    if Fresh == 1: write(join("Welcome, ", SvN[Slot], "."), 0, HELLO_Y, 46, 1, 0, 860); still("t_new", 480, 296)
    else: write(join("Welcome back, ", SvN[Slot], "."), 0, HELLO_Y, 46, 1, 0, 860); still("t_again", 480, 296)
    still("t_key", 480, 508)
""")
# only the opening moves; everywhere else the list is made again only when something it shows has changed
proc("draw", "", """
    NewSig = join(Scr, Sel, "/", Blk, "/", Name, "/", floor((Clock - CaretT) * 1.8) % 2 * (Scr == "n"))
    if Scr == "o" or not NewSig == Sig:
        Sig = NewSig; DN = 0
        if Scr == "o": draw_opening()
        if Scr == "m" or Scr == "e": draw_menu()
        if Scr == "l" or Scr == "r": draw_list()
        if Scr == "n": draw_name()
        if Scr == "c": draw_sure()
        if Scr == "g": draw_adventure()
        if Blk > 0: put(pic("black"), 0, 0, COVER, 100 - 100 * Blk, 0, 0)
        if not DN == LastN: Dirty = 1; LastN = DN
""")

# ================ saves ================
# Three texts in the Local Storage extension:  AE1|name|seconds|year|month|day|badges|aetherdex|check
# A text that is not exactly that, or whose check is wrong, counts as an empty place.
proc("check sum", "", """
    Sum = 7; K = 0
    for J in range(1, length(Str) + 1):
        if letter(J, Str) == "|": K += 1
        if K < 8: Sum = (Sum * 31 + where(Chars, letter(J, Str)) + 1) % 999983
""")
proc("whole", "i least most", """
    if not Part[i] == floor(Part[i]) or Part[i] < least or Part[i] > most: Q = 0
""")
proc("read save", "i", """
    Str = stored(join("save", i)); SvN[i] = ""; Q = 0
    if length(Str) > 20 and length(Str) < 90:
        check_sum(); wipe(Part); Txt = ""; Q = 1
        for J in range(1, length(Str) + 1):
            if letter(J, Str) == "|": push(Part, Txt); Txt = ""
            else:
                Txt = join(Txt, letter(J, Str))
                if where(Chars, letter(J, Str)) == 0: Q = 0
        push(Part, Txt)
        if not len(Part) == 9 or not Part[1] == "AE1" or not Part[9] == Sum or length(Part[2]) < 1 or length(Part[2]) > NAME_MAX or letter(1, Part[2]) == " ": Q = 0
        whole(3, 0, 3000000000); whole(4, 2000, 9999); whole(5, 1, 12); whole(6, 1, MonthLen[Part[5]]); whole(7, 0, 8); whole(8, 0, 999)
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
proc("write save", "i", """
    Str = join("AE1|", SvN[i], "|", floor(SvT[i]), "|", SvY[i], "|", SvM[i], "|", SvD[i], "|", SvB[i], "|", SvX[i], "|")
    check_sum(); store(join("save", i), join(Str, Sum)); SaveT = 0
""")

# ================ moving around ================
proc("go", "to time", """
    To = to; Fd = time; Lock = 1
""")
proc("go menu", "time", """
    if Count > 0: go("m", time)
    else: go("e", time)
""")
proc("arrive", "", """
    Scr = To; To = ""; Sel = 1; Sig = "?"; CaretT = Clock
    if Scr == "e": Sel = 3
    if Scr == "l": Sel = Cur
    if Scr == "n": Sel = 2
""")
proc("skip opening", "", """
    T = PROMPT; SkipH = 0; SmOn = 0; SmAt = T
    if SongOn == 0: stop_sounds(); play("SONG_2"); SongOn = 1; SongAt = Clock + SONG_LEN
    play("ui_ok"); Lock = 1
""".replace("SONG_2", SONG2[0]))
proc("begin", "", """
    SvN[Slot] = Name; SvT[Slot] = 0; SvY[Slot] = today("YEAR"); SvM[Slot] = today("MONTH"); SvD[Slot] = today("DATE"); SvB[Slot] = 0; SvX[Slot] = 0
    write_save(Slot); store("last", Slot); Fresh = 1; go("g", .3)
""")
proc("back", "", """
    if Scr == "l" or Scr == "n": play("ui_back"); go_menu(.1)
    if Scr == "r": play("ui_back"); go("n", .1)
    if Scr == "c": play("ui_back"); go("r", .1)
""")
proc("use", "", """
    if Scr == "m" or Scr == "e":
        play("ui_ok")
        if Sel == 1: Slot = Cur; store("last", Slot); Fresh = 0; SaveT = 0; go("g", .3)
        if Sel == 2: go("l", .1)
        if Sel == 3: Name = ""; go("n", .1)
        return
    if Scr == "l":
        if Sel == 4: back()
        else: Cur = Sel; store("last", Cur); play("ui_ok"); go("m", .1)
        return
    if Scr == "r":
        if Sel == 4: back()
        else: Slot = Sel; play("ui_ok"); go("c", .1)
        return
    if Scr == "c":
        if Sel == 1: back()
        else: play("ui_ok"); begin()
        return
    if Sel == 1: back(); return
    # Start: a name may not end in a space; then the first free place, or the question which one to give up
    if Name == "": play("ui_back"); return
    if letter(length(Name), Name) == " ": drop_letter()
    play("ui_ok"); Slot = 0
    for I in range(1, 4):
        if Slot == 0 and SvN[I] == "": Slot = I
    if Slot == 0: go("r", .1)
    else: begin()
""")
proc("drop letter", "", """
    Txt = Name; Name = ""; CaretT = Clock
    for J in range(1, length(Txt)): Name = join(Name, letter(J, Txt))
""")
proc("choose", "n", """
    if not Sel == n: Sel = n; play("ui_move")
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
    if Scr == "n":
        if way == K_LEFT: choose(1)
        if way == K_RIGHT: choose(2)
    if Scr == "c":
        if way == K_LEFT: choose(2)
        if way == K_RIGHT: choose(1)
""")
# one character into the name: a capital at the start of a word or with Shift held
proc("type letter", "ch", """
    if length(Name) < NAME_MAX:
        Txt = ch
        if key("shift") or Name == "" or letter(length(Name), Name) == " ":
            if where(Chars, ch) < 27: Txt = letter(where(Chars, ch), "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        if not (ch == " " and (Name == "" or letter(length(Name), Name) == " ")): Name = join(Name, Txt); CaretT = Clock; play("type")
""")
proc("pressed", "k", """
    if Scr == "o":
        if T < PROMPT:
            if T > SKIP_IN and k < K_DEL: skip_opening()
        else: play("ui_ok"); go_menu(.35)
        return
    if Scr == "g": leave_adventure(); return
    if Scr == "n":
        if k == K_SPACE: type_letter(" "); return
        if k > K_RIGHT: type_letter(KeyN[k]); return
        if k == K_DEL:
            if not Name == "": drop_letter(); play("type"); DelT = Clock + .45
            return
    if k == K_OK or k == K_SPACE: use(); return
    if k == K_ESC or k == K_DEL: back(); return
    if k == K_W or k == K_UP: steer(K_UP)
    if k == K_S or k == K_DOWN: steer(K_DOWN)
    if k == K_A or k == K_LEFT: steer(K_LEFT)
    if k == K_D or k == K_RIGHT: steer(K_RIGHT)
""")
proc("leave adventure", "", """
    write_save(Slot); Cur = Slot; play("ui_ok"); read_saves(); go_menu(.3)
""")

# ================ keys and mouse ================
proc("find hit", "", """
    Hit = 0
    for I in range(1, NHITS + 1):
        if HitS[I] == Scr and MX > HitL[I] and MX < HitR[I] and MY < HitT[I] and MY > HitB[I]: Hit = HitI[I]
    if Scr == "m" and Hit == 2 and Count < 2: Hit = 0
    if Scr == "l" and Hit < 4 and Hit > 0:
        if SvN[Hit] == "": Hit = 0
""")
proc("clicked", "", """
    if Scr == "g": leave_adventure(); return
    if Scr == "o":
        if T < PROMPT:
            if Hit == 1 and T > SKIP_IN: skip_opening()
        else: play("ui_ok"); go_menu(.35)
        return
    if Hit > 0: Sel = Hit; use()
""")
# a key counts when it goes down and not again until it has come up, whatever the screens did meanwhile. Lock: the screen has just changed,
# so nothing else that went down in this frame counts, and nothing does while the picture is fading out.
# A quick tap can go down and up between two frames, where the blocks that ask "is it down?" never see it. The hats at the end of this file do
# hear it, and leave a note in Tap (keys) and Tapped (mouse), which counts as being down for one frame.
proc("read input", "", """
    Lock = 0
    for KI in range(1, NKEYS + 1):
        if key(KeyN[KI]) or Tap[KI] == 1:
            Tap[KI] = 0
            if Held[KI] == 0:
                Held[KI] = 1
                if Lock == 0 and To == "": pressed(KI)
        else: Held[KI] = 0
    if Scr == "n" and Held[K_DEL] == 1 and To == "" and Clock > DelT and not Name == "": drop_letter(); play("type"); DelT = Clock + .07
    if not (mx() == MX and my() == MY):
        MX = mx(); MY = my()
        if To == "":
            find_hit()
            if Scr == "o": SkipH = Hit * (T < PROMPT)
            else:
                if Hit > 0: choose(Hit)
    if down() or Tapped == 1:
        Tapped = 0
        if MDown == 0:
            MDown = 1
            if Lock == 0 and To == "": find_hit(); clicked()
    else: MDown = 0
""")

# ================ the tick ================
proc("tick", "", """
    DT = timer() - Now; Now = timer(); high(DT, 0); Clock += DT
    if Scr == "o":
        if T < SHUTTERS and T + DT > SHUTTERS: play("whoosh")
        T += DT
    if Clock + DT / 2 > SongAt:
        SongOn = 1; play("SONG_2"); SongAt += SONG_LEN
        if SongAt < Clock: SongAt = Clock + SONG_LEN
    low(DT, 1); read_input()
    if Scr == "g": SvT[Slot] = SvT[Slot] + DT; SaveT += DT
    if SaveT > 10 and Scr == "g": write_save(Slot)
    low(DT, .1)
    if not To == "":
        Blk += DT / Fd
        if Blk > 1: Blk = 1; arrive()
    else:
        if Blk > 0: Blk -= DT / Fd; high(Blk, 0)
    draw()
    if Scr == "o" and T > SHUTTERS_END and T < CREDITS and Warm < NW + 1:
        Dirty = 1
        if Warm == 0: Warm = 1
""".replace("SONG_2", SONG2[0]))
gm.script([flag(), hide(), B("localstorage_setProjectId", {"ID": "aethermon"}), *code("""
    Scr = "o"; To = ""; T = 0; Clock = 0; Blk = 0; Fd = 1; DN = 0; LastN = 0; Sig = ""; Warm = 0; TyN = 1; SmOn = 0; SmLast = 0; SmAt = SMOKE; SongOn = 0; SongAt = SONG_B; SkipH = 0; Sel = 0; Name = ""; MDown = 1; Tapped = 0; MX = mx(); MY = my()
    for KI in range(1, NKEYS + 1): Held[KI] = 1; Tap[KI] = 0
    read_saves(); Now = timer(); play("SONG_1")
""".replace("SONG_1", SONG1[0])),
    # one round a frame: stamping asks for a new frame by itself, and when nothing was drawn wait(0) does
    forever([call("tick"), ifelse(eq(V("Dirty"), 1), [setv("Dirty", 0), call("paint")], [wait(0)])])])
for i, k in enumerate(KEYNAMES): gm.script([B("event_whenkeypressed", fields={"KEY_OPTION": [k, None]}), replace("Tap", i + 1, 1)])
st.script([B("event_whenstageclicked"), setv("Tapped", 1)])
