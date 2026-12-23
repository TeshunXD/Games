# What every part of the game stands on: the block words, the picture list, text, fades. Exec'd by build.py after lib is loaded.
#
# One sprite draws everything, in one loop, without clones. Every frame the tick works out what is on screen and puts it in the picture list
# (DC..DR, DN of them, back to front); when that list differs from the last one, `paint` stamps all of it with the pen. A still screen costs next to nothing.
#
# Scr says where the player is:  o the opening and the title   m the menu   e the menu without a save   l More Adventures   r which one to replace
#                                c is that sure   w the adventure, where Md says what goes on (game_world.py)
import ast
S = Tl
sx = lambda x: x - SCR_HW                                # screen units from the top left -> stage coordinates
sy = lambda y: SCR_HH - y
VERSION = "v0.2.0"
def var(names): [gm.var(n, 0) for n in names.split()]
def lists(names, fill=0, n=0): [st.lst(k, [fill] * n) for k in names.split()]

# ================ pictures every part uses ================
# solid colours for the flash and the fades: tiny, shown large
def solid(name, col): draw_pic(name, (Ui.svg(SCR_W // 60, SCR_H // 60, '<rect width="%d" height="%d" fill="%s"/>' % (SCR_W // 60, SCR_H // 60, col)), SCR_W // 60, SCR_H // 60, SCR_W // 120, SCR_H / 120))
solid("white", "#fff"); solid("black", "#000"); COVER = 6100
draw_pic("skip0", Ui.skip(0)); draw_pic("skip1", Ui.skip(1)); draw_pic("skip_dark", Ui.skip_dark())
def two(name, box, *a): [draw_pic(name + str(i), Ui.button(a[0], box[2], box[3], i)) for i in (0, 1)]
# the letters of names, numbers and speech: white, one size, tinted and scaled where they are used. The second set is for who is speaking.
GLYPH, GLYPH2 = 34, 21
for c in Ui.CHARS: draw_pic("g_" + c, Ui.letter(c, GLYPH, Ui.WHITE) if c != " " else (Ui.svg(2, 2, ""), 2, 2, 1, 1))
G0 = PICS["g_" + Ui.CHARS[0]] - 1; NG = len(Ui.CHARS)
for c in Ui.CHARS: draw_pic("n_" + c, Ui.letter(c, GLYPH2, Ui.SAYS) if c != " " else (Ui.svg(2, 2, ""), 2, 2, 1, 1))
N0 = PICS["n_" + Ui.CHARS[0]] - 1

# ================ blocks for pyblocks ================
def key_down(k): return key(k) if isinstance(k, str) else B("sensing_keypressed", {"KEY_OPTION": Dyn(k, Menu("sensing_keyoptions", "KEY_OPTION", "space"))}, boolean=True)
def clamp01(x): return add(mul(x, and_(gt(x, 0), lt(x, 1))), not_(lt(x, 1)))
def play(n): return B("sound_play", {"SOUND_MENU": Menu("sound_sounds_menu", "SOUND_MENU", n) if isinstance(n, str) else Dyn(n, Menu("sound_sounds_menu", "SOUND_MENU", "ui_ok"))})
def still(name, x, y, bright=0): return call("put", PICS[name], sx(x), sy(y), 100, 0, bright, 0)
def pick(name, n, box): b = getattr(Ui, box); return call("put", add(PICS[name + "0"], eq(V("Sel"), n)), sx(b[0]), sy(b[1]), 100, 0, 0, 0)      # a button, mint while item n is the chosen one
TOOLS = {
    "timer": timer, "key": key_down, "down": mousedown, "mx": mousex, "my": mousey, "rnd": rnd, "letter": letter, "length": lenstr, "play": play, "len": llen,
    "ramp": lambda a, d: clamp01(div(sub(V("T"), a), d)), "clamp": clamp01, "pic": lambda n: PICS[n], "wipe": clearl, "push": addl, "has": contains,
    "stop_sounds": lambda: B("sound_stopallsounds"), "volume": lambda v: B("sound_setvolumeto", {"VOLUME": v}), "tell": bcast,
    "number": lambda: B("looks_costumenumbername", fields={"NUMBER_NAME": ["number", None]}), "wear": costume,
    "store": lambda k, v: B("localstorage_set", {"KEY": k, "VALUE": v}), "stored": lambda k: B("localstorage_get", {"KEY": k}),
    "today": lambda w: B("sensing_current", fields={"CURRENTMENU": [w, None]}), "where": lambda l, v: B("data_itemnumoflist", {"ITEM": v}, {"LIST": LF(l)}),
    "stamp": lambda: B("pen_stamp"), "wash": lambda: B("pen_clear"), "size": setsize, "turn": point, "at": gotoxy, "fx": seteff, "still": still, "pick": pick,
    "ink": lambda c: B("pen_setPenColorToColor", {"COLOR": c}), "nib": lambda n: B("pen_setPenSizeTo", {"SIZE": n}), "pen_on": lambda: B("pen_penDown"), "pen_off": lambda: B("pen_penUp"),
    "clock": lambda: mul(B("sensing_dayssince2000"), 86400),       # runs on during a frame, which the timer does not
    "date": lambda i: join(join(item("Month", item("SvM", i)), " "), join(item("SvD", i), join(", ", item("SvY", i))))}
env = dict(MINT=Ui.MINT)
used = set()                                             # every name the code reads or writes, to be checked at the end of the build
class Coder(Pb.Coder):
    """pyblocks, plus lists by name for the few tools that take one"""
    LISTS = ("wipe", "push", "where", "len")
    def x(s, n):
        if isinstance(n, ast.Name) and n.id not in s.args and not (n.id.isupper() and n.id in s.env): used.add(n.id)
        if isinstance(n, ast.Call) and n.func.id in s.LISTS: return TOOLS[n.func.id](n.args[0].id, *[s.x(a) for a in n.args[1:]])
        return super().x(n)
    def stmt(s, n):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and n.value.func.id in s.LISTS: return [s.x(n.value)]
        return super().stmt(n)
code = Coder(env, TOOLS)
def proc(name, args, body): define(gm, name, args.split(), code(body, args))
def const(**kw):
    """numbers and names for the code below; a table of costumes or places must not change its meaning halfway"""
    for k, v in kw.items(): assert env.get(k, v) == v, k; env[k] = v
const(COVER=COVER, G0=G0, N0=N0, NG=NG, SCR_HW=SCR_HW, SCR_HH=SCR_HH)

# ================ what every part shares ================
# Scr, To, Fd, Blk: the screen, the one it is fading to, how long that takes, how black it is.  Lock: the screen changed in this frame.
# Now, DT: the timer and the seconds since the last frame.  Clock: seconds since the green flag.  The single letters and Txt are scratch paper.
var("WmAt Scr To Fd Blk Lock DT Now Clock Dirty DN LastN Sel I J K N P Q W X Txt CaretT")
# keys and mouse: Held, one for each key, Tap a tap too short to be seen as held (game_run.py)
KEYNAMES = ["enter", "space", "escape", "backspace", "up arrow", "down arrow", "left arrow", "right arrow", *"abcdefghijklmnopqrstuvwxyz0123456789-_.'", "\t"]
k_of = lambda c: KEYNAMES.index(c) + 1; const(**{"K_" + n: i + 1 for i, n in enumerate("OK SPACE ESC DEL UP DOWN LEFT RIGHT".split())}); const(**{"K_" + c.upper(): k_of(c) for c in "wasdep"}, K_TAB=k_of("\t"), NKEYS=len(KEYNAMES))
NKEYS = len(KEYNAMES); st.lst("KeyN", KEYNAMES); st.lst("Held", [1] * NKEYS); st.lst("Tap", [0] * NKEYS); st.var("Tapped", 0)
CAPACITY = 520
lists("WmQ"); lists("DC DX DY DS DG DB DR", 0, CAPACITY)
const(CAPACITY=CAPACITY)
const(TALKK=Ui.TALK / 100, TALK_PC=100 * Ui.TALK / GLYPH)
st.lst("Adv", [round(Ui.advance(c, 0) * 100, 3) for c in Ui.CHARS]); st.lst("Kern", [round(Ui.FONT["kern"].get(a + b, 0) / Ui.FONT["upm"] * 100, 2) for a in Ui.CHARS for b in Ui.CHARS])

# ================ the picture list ================
proc("put", "c x y s g b r", """
    DN += 1
    if not (DC[DN] == c and DX[DN] == x and DY[DN] == y and DS[DN] == s and DG[DN] == g and DB[DN] == b and DR[DN] == r):
        DC[DN] = c; DX[DN] = x; DY[DN] = y; DS[DN] = s; DG[DN] = g; DB[DN] = b; DR[DN] = r; Dirty = 1
""")
# a bar with round ends that can be any length: the pen draws it. In the list its costume is 0, then where it starts, its length, its thickness, its colour.
proc("bar", "x y long thick col", "put(0, x, y, long, thick, col, 0)")
proc("paint", "", """
    wash()
    for I in range(1, DN + 1):
        if DC[I] > 0: wear(DC[I]); size(DS[I]); turn(90 + DR[I]); at(DX[I], DY[I]); fx("GHOST", DG[I]); fx("BRIGHTNESS", DB[I]); stamp()
        else: ink(DB[I]); nib(DG[I]); at(DX[I], DY[I]); pen_on(); at(DX[I] + DS[I], DY[I]); pen_off()
""")
# The first time a picture is drawn it has to be unpacked and sent to the graphics card, which takes longer than a frame may. So pictures are drawn
# once while the screen is black: warm_up(first, last) puts costumes in line, and `warm` works through the line before the next picture is painted.
proc("warm up", "first last", "push(WmQ, first); push(WmQ, last)")
proc("warm", "budget", """
    if WmAt < len(WmQ):
        W = clock(); K = 0; at(0, 0); size(100); turn(90); fx("GHOST", 0); fx("BRIGHTNESS", 0); Dirty = 1
        while WmAt < len(WmQ) and K < 30 and clock() - W < budget:
            I = WmQ[WmAt + 1]
            if I > WmQ[WmAt + 2]:
                WmAt += 2
                if WmAt == len(WmQ): wipe(WmQ); WmAt = 0
            else:
                WmQ[WmAt + 1] = I + 1
                if Warm[I] == 0: Warm[I] = 1; wear(I); stamp(); K += 1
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

# ================ from one screen to the next ================
proc("go", "to time", """
    To = to; Fd = time; Lock = 1
""")
proc("choose", "n", """
    if not Sel == n: Sel = n; play("ui_move")
""")
