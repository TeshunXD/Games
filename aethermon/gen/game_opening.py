# The opening: loading, credits, logo, title, and the song under it. Everything is worked out from T, the seconds since the green flag, so it
# keeps step with the song at any frame rate. The times are in timeline.py.
from PIL import Image

# ================ pictures ================
art("shutter", "shutter_top", SCR_W, SCR_HH); art("shutter", "shutter_bottom", SCR_W, SCR_HH)
art("title", "loader", 128, 128)
for n in S.PICTURES: art("title", n, 240, 240)
art("title", "silhouette", 360, 400); art("title", "subtitle", 660, 236)
for i in range(1, 9): art("title", "logo_cut_%d" % i, 580, 200)
art("title", "logo", 580, 200)
TITLE_ART = (PICS["loader"] + 1, len(gm.costumes))         # drawn once in the dark after the shutters, so nothing stutters later
# smoke: small bitmaps shown larger. bursts[i] = (first costume, how many)
# TurboWarp draws bitmaps with hard pixels, so each one is stamped twice, half a pixel of its own apart, which softens the steps for no extra memory.
# Its alpha is made thinner here, so that the two together are exactly as dense as the picture was.
THIN = [round(255 * (1 - (1 - a / 255) ** .5)) for a in range(256)]
smoke = index("art/smoke"); bursts = []
if not smoke.get("bursts"): missing.append("gen/art/smoke: bursts")
for name, frames in smoke.get("bursts", {}).items():
    bursts.append((len(gm.costumes) + 1, len(frames)))
    for f in frames:
        e = smoke[f]; im = Image.open(os.path.join(HERE, "art", "smoke", e["file"])).convert("RGBA"); im.putalpha(im.getchannel("A").point(THIN)); b = io.BytesIO(); im.save(b, "PNG", optimize=True); data = b.getvalue()
        w, h = png_size(data); add_pic(name + ":" + f, data, w / 2, h / 2, w / 2 * e["ax"] / e["w"] * 2, h / 2 * e["ay"] / e["h"] * 2, "png", 2); SMOKE_SIZE = 100 * e["w"] / (w / 2) + .5; HALF = e["w"] / w / 4      # a little larger, so the shifted ones still reach the edges
if not bursts:
    SMOKE_SIZE = 100; HALF = 0
    for c in ("#8c1030", "#3c1478"):
        draw_pic("smoke" + c, (Ui.svg(SCR_W, SCR_H, '<ellipse cx="480" cy="540" rx="330" ry="330" fill="%s" opacity=".6"/>' % c), SCR_W, SCR_H, SCR_HW, SCR_HH)); bursts.append((len(gm.costumes), 1))
draw_pic("now", Ui.label("NOW", 42, "#5c5c5c", 2)); draw_pic("loading", Ui.label("LOADING", 42, "#5c5c5c"))
draw_pic("prompt", Ui.label("CLICK TO PLAY", 25, Ui.WHITE, 1))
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

# ================ sounds and state ================
SONG1, SONG2 = S.MUSIC["first"], S.MUSIC["second"]
add_sound(gm, SONG1[0], SONG1[2]); add_sound(gm, SONG2[0], SONG2[2]); add_sound(gm, "whoosh")
add_sound(gm, "type", gain=2.3)                        # made very quiet; the song would cover it
var("T SkipH TyN SmOn SmT SmAt SmLast SongAt SongOn Sung")
for n, i in (("LC", 0), ("LX", 1), ("LY", 2), ("LIn", 3), ("LOut", 4)): st.lst(n, [round(l[i], 4) for l in letters])
NL = len(letters)
st.lst("BuA", [b[0] for b in bursts]); st.lst("BuN", [b[1] for b in bursts]); NB = len(bursts)
const(**{n: getattr(S, n) for n in ("SHUTTERS", "SHUTTERS_END", "SKIP_IN", "LETTER_FADE", "CREDITS_END", "HIT", "HIT_PEAK", "HIT_END", "SUBTITLE", "SMOKE", "SMOKE_FPS", "SMOKE_FADE", "PROMPT", "PROMPT_FADE")})
const(CREDITS=min(v[1] for v in S.TYPED.values()), GAP_A=S.SMOKE_GAP[0], GAP_B=S.SMOKE_GAP[1], SONG_B=SONG2[1], SONG_LEN=SONG2[2], NL=NL, NB=NB, SMOKE_SIZE=SMOKE_SIZE, HALF=HALF)

# ================ drawing ================
half = lambda n: SIZES[n][1] / 2
LOGO_Y, SUB_Y, SIL_Y = 148, -85, -100
const(TOP_X=sx(SIZES["shutter_top"][2]), TOP_Y=sy(SIZES["shutter_top"][3]), BOT_X=sx(SIZES["shutter_bottom"][2]), BOT_Y=-SIZES["shutter_bottom"][3], LOGO_Y=LOGO_Y, SUB_Y=SUB_Y, SIL_Y=SIL_Y, PROMPT_Y=sy(504), SK_X=sx(Ui.SKIP_BOX[0]), SK_Y=sy(Ui.SKIP_BOX[1]),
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

proc("skip opening", "", """
    T = PROMPT; SkipH = 0; SmOn = 0; SmAt = T
    if SongOn == 0: stop_sounds(); play("SONG_2"); SongOn = 1; SongAt = Clock + SONG_LEN
    play("ui_ok"); Lock = 1
""".replace("SONG_2", SONG2[0]))
# the song: its second part begins on the frame nearest to its time and again whenever it ends. Sung 0: an adventure is open, no song.
proc("keep song", "", """
    if Sung == 1 and Clock + DT / 2 > SongAt:
        SongOn = 1; play("SONG_2"); SongAt += SONG_LEN
        if SongAt < Clock: SongAt = Clock + SONG_LEN
""".replace("SONG_2", SONG2[0]))
