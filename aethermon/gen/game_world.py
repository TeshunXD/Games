# The world you walk in: places cut into tiles, people, walking and what stops you, doors, the camera.
#
# Places are measured in metres, x to the east, y to the north. UX and UY say how many screen units a metre is right now. gen/world, gen/people and
# gen/mons are read through their index.json (docs/BUILD_PART_1.md); without them there is no build. draft.py stands in for missing creatures only.
from PIL import Image, ImageDraw, ImageFilter
import draft as Dr, words as Wo
MX_, MY_ = 40, 40 * math.cos(math.radians(28))           # stage units per metre, across and north-south
PLACES = ["valley", "bedroom", "kitchen", "lab"]; P_ = {n: i + 1 for i, n in enumerate(PLACES)}
WORLD = {}
for k in PLACES:
    e = index("world")[k]; e["rows"] = open(os.path.join(HERE, "world", e["solid"])).read().split()
    assert e["cell"] == .25 and not e["x0"] and not e["y0"]; WORLD[k] = e
SPOT = {k: {n: tuple(v) for n, v in WORLD[k]["spots"].items()} for k in PLACES}

# ================ tiles ================
# A tile is a picture in an SVG that is drawn at most as large as it was rendered: the renderer never makes a costume wider than 2048, so one that is
# more than 1024 wide is only ever kept in its own size. That holds the memory down on large screens.
BIG = 1026
tiles = []; TILES_OF = {}                                # costume, west, north, width, height (metres), size in percent
def add_tile(name, t, folder):
    data = t.get("data") or open(os.path.join(folder, t["file"]), "rb").read(); w, h = t["w"] * MX_, t["h"] * MY_
    pw, ph = Image.open(io.BytesIO(data)).size; k = BIG / max(w, h) if max(pw, ph) > 640 else pw / w; W, H = max(1, round(w * k)), math.ceil(h * k * .9999)
    add_pic(name, Ui.svg(W, H, '<image width="%d" height="%d" preserveAspectRatio="none" xlink:href="data:image/%s;base64,%s"/>' % (W, H, t["file"].rsplit(".", 1)[1], base64.b64encode(data).decode())).encode(), W, H, 0, 0)
    tiles.append((len(gm.costumes), t["x"], t["y"], t["w"], t["h"], w / W * 100))
for k in PLACES:
    for layer in ("ground", "over"):
        a = len(tiles) + 1
        for i, t in enumerate(WORLD[k][layer]): add_tile("%s_%s_%d" % (k, layer, i), t, os.path.join(HERE, "world"))
        TILES_OF[k, layer] = (a, len(tiles) - a + 1)
# The three Rune Cases on the lab's table belong to its picture. When you have taken yours, an empty mat covers it: the mat's own colour where the case
# stood, and the bare table from between two mats behind that.
def empty_mat(x):
    e = WORLD["lab"]; k = 80; kY = k * MY_ / MX_; W, H = 60, 56; rx, ry = 20.5, 17.5; cx, cy = 30, 32; west, north = x - cx / k, MAT_Y + cy / kY
    def cut(x0):
        out = Image.new("RGB", (W, H))
        for t in e["ground"]:
            im = Image.open(os.path.join(HERE, "world", t["file"])).convert("RGB"); s = (round(t["w"] * k), round(t["h"] * kY)); out.paste(im.resize(s) if im.size != s else im, (round((t["x"] - x0) * k), round((north - t["y"]) * kY)))
        return out
    here, bare = cut(west), cut(west + (.525 if x < 12 else -.525)).crop((13, 0, 47, H)).resize((W, H), Image.BICUBIC); mat = here.getpixel((cx - 15, cy + 3)); big = Image.new("L", (W * 4, H * 4), 0); d = ImageDraw.Draw(big)
    d.ellipse([(cx - rx + 2.5) * 4, (cy - ry + 2) * 4, (cx + rx - 2.5) * 4, (cy + ry - 2.5) * 4], fill=255); inner = big.resize((W, H), Image.LANCZOS)
    d.ellipse([(cx - rx) * 4, (cy - ry) * 4, (cx + rx) * 4, (cy + ry) * 4], fill=255); outer = big.resize((W, H), Image.LANCZOS)
    bare.paste(Image.new("RGB", (W, H), here.getpixel((cx, round(cy + ry - 1)))), (0, 0), outer); bare.paste(Image.new("RGB", (W, H), mat), (0, 0), inner)
    edge = Image.new("L", (W, H), 0); edge.paste(255, (4, 4, W - 4, H - 3)); bare.putalpha(edge.filter(ImageFilter.GaussianBlur(1.6))); b = io.BytesIO(); bare.save(b, "PNG")
    return {"file": "mat.png", "data": b.getvalue(), "x": west, "y": north, "w": W / k, "h": H / kY}
MAT_Y = 10.575; TAKEN = len(tiles) + 1; const(TAKEN=TAKEN)
for i in range(3): add_tile("mat_%d" % (i + 1), empty_mat(9.95 + 1.05 * i), "")
for i, n in enumerate(("TiC", "TiX", "TiY", "TiW", "TiH", "TiS")): st.lst(n, [round(t[i], 5) for t in tiles])
st.lst("GrA", [TILES_OF[k, "ground"][0] for k in PLACES]); st.lst("GrN", [TILES_OF[k, "ground"][1] for k in PLACES]); st.lst("OvA", [TILES_OF[k, "over"][0] for k in PLACES]); st.lst("OvN", [TILES_OF[k, "over"][1] for k in PLACES])
TILE_ART = {k: [tiles[a - 1 + i][0] for a, n in (TILES_OF[k, "ground"], TILES_OF[k, "over"]) for i in range(n)] for k in PLACES}

# ================ the ground ================
# Solid: every place's rows one after another, first row = south, four cells a metre: 0 free, 1 solid, 2 tall grass, 3 bridge. PlS = rows before a place's first.
# Floor, in the same way but two cells a metre, is worked out from the pictures: what the ground is made of (g grass, d earth,
# b brick, s stone, w wood), or 1 to 5 for the same five where something overhead hides who stands there.
STUFF = "gdbsw"; rows = []; starts = []; floors = []; floor_starts = []
def look(k):
    """what the pictures show, shrunk to 8 pixels a metre: (colour of the ground, how solid the upper layer is)"""
    e = WORLD[k]; W, H = round(e["w"] * 8), round(e["h"] * 8); g, o = Image.new("RGB", (W, H)), Image.new("L", (W, H))
    for t in e["ground"] + e["over"]:
        im = Image.open(os.path.join(HERE, "world", t["file"])).convert("RGBA").resize((max(1, round(t["w"] * 8)), max(1, round(t["h"] * 8))), Image.BOX); at_ = (round(t["x"] * 8), round((e["h"] - t["y"]) * 8))
        if t in e["ground"]: g.paste(im.convert("RGB"), at_)
        else: o.paste(im.getchannel("A"), at_)
    return g, o
def stuff(k, x, y, c):
    if k != "valley": return {"bedroom": "w", "kitchen": "s", "lab": "s"}[k]
    if cell(k, x, y) == "3": return "w"
    r, g, b = c; return "b" if r > 90 and r > 1.5 * g else "d" if r > 110 and r > 1.12 * g else "s" if abs(r - g) < 20 and abs(g - b) < 40 and g > 90 else "g"
def cell(k, x, y): r = WORLD[k]["rows"]; i, j = int(x * 4), int(y * 4); return r[j][i] if 0 <= j < len(r) and 0 <= i < len(r[j]) else "1"
for k in PLACES:
    e = WORLD[k]; starts.append(len(rows)); floor_starts.append(len(floors)); rows += e["rows"]; g, o = look(k); e["map"] = g; W, H = int(e["w"] * 2), int(e["h"] * 2); g, o = g.resize((W, H), Image.BOX), o.resize((W, H), Image.BOX); e["look"] = g
    for j in range(H): line_ = "".join(stuff(k, (i + .5) / 2, (j + .5) / 2, g.getpixel((i, H - 1 - j))) for i in range(W)); floors.append("".join(str(STUFF.index(c) + 1) if o.getpixel((i, H - 1 - j)) > 120 else c for i, c in enumerate(line_)))
# where the sun reaches the ground outdoors, two cells a metre: people there have a long shadow, in the shade of a house or a tree only the soft one
_g = WORLD["valley"]["look"]; W, H = _g.size
sun_ = Image.new("L", (W, H)); sun_.putdata([255 * (cell("valley", (i % W + .5) / 2, (H - 1 - i // W + .5) / 2) == "2" or .3 * r + .59 * g + .11 * b > (62 if r > 1.5 * g else 44)) for i, (r, g, b) in enumerate(zip(*[iter(_g.convert("RGB").tobytes())] * 3))])
sun_ = sun_.filter(ImageFilter.MedianFilter(3)); st.lst("Sun", ["".join("1" if sun_.getpixel((i, H - 1 - j)) else "0" for i in range(W)) for j in range(H)])
st.lst("Solid", rows); st.lst("PlS", starts); st.lst("Floor", floors); st.lst("PlF", floor_starts); st.lst("PlW", [WORLD[k]["w"] for k in PLACES]); st.lst("PlH", [WORLD[k]["h"] for k in PLACES])
st.lst("PlZ", [round(max(1, min(1.5, SCR_W / (WORLD[k]["w"] * MX_), (SCR_H - 6) / (WORLD[k]["h"] * MY_))), 3) for k in PLACES])       # rooms are shown as large as they fit

# ================ finding a way, while building ================
BODY = .28
def fits(k, x, y, r=BODY + .02):
    for j in range(int((y - r) * 4), int((y + r) * 4) + 1):
        for i in range(int((x - r) * 4), int((x + r) * 4) + 1):
            if cell(k, (i + .5) / 4, (j + .5) / 4) == "1" and max(abs(x * 4 - i - .5) - .5, 0) ** 2 + max(abs(y * 4 - j - .5) - .5, 0) ** 2 < (r * 4) ** 2: return False
    return True
def clear_line(k, a, b, r=BODY + .02, avoid=()):
    n = max(1, int(math.dist(a, b) / .12))
    for i in range(n + 1):
        p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
        if not fits(k, *p, r) or any(math.dist(p, q) < .7 for q in avoid): return False
    return True
def way(k, a, b, avoid=(), r=.42):
    """a walk from a to b round everything solid, as few straight pieces as will do; it keeps its distance where there is room"""
    import heapq
    if clear_line(k, a, b, r, avoid): return [b]
    free = {}
    def ok(c):
        if c not in free: p = (c[0] / 4, c[1] / 4); free[c] = (fits(k, *p, r) or (min(math.dist(p, a), math.dist(p, b)) < 1 and fits(k, *p, BODY))) and all(math.dist(p, q) > .75 for q in avoid)
        return free[c]
    s, g = [(round(p[0] * 4), round(p[1] * 4)) for p in (a, b)]; heap = [(0, s)]; cost = {s: 0}; come = {}; free[s] = free[g] = True
    while heap:
        _, c = heapq.heappop(heap)
        if c == g: break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            n = (c[0] + dx, c[1] + dy)
            if not ok(n) or (dx and dy and not (ok((c[0] + dx, c[1])) and ok((c[0], c[1] + dy)))): continue
            v = cost[c] + math.hypot(dx, dy)
            if v < cost.get(n, 1e9): cost[n] = v; come[n] = c; heapq.heappush(heap, (v + math.dist(n, g), n))
    if g not in come: raise SystemExit("no way in %s from %s to %s" % (k, a, b))
    path = [g]
    while path[-1] != s: path.append(come[path[-1]])
    path = [a] + [(c[0] / 4, c[1] / 4) for c in path[-2:0:-1]] + [b]; out = []; i = 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1 and not clear_line(k, path[i], path[j], r, avoid): j -= 1
        out.append(path[j]); i = j
    return out

# ================ people ================
PEOPLE = index("people"); WALK = PEOPLE.get("_walk", {}); STRIDE = 8 * WALK.get("metres_per_frame", .1375)
ACTORS = ["boy", "jake", "mom", "dad", "prof", "aide1", "aide2", "town1", "town2", "town3"]; A_ = {n: i + 1 for i, n in enumerate(ACTORS)}
def person(name):
    art("people", name, base="")
first, heads, poses = [], [], []
for a in ACTORS:
    hs = range(16) if a == "boy" else range(0, 16, 2); ps = ["s"] + (["w%d" % i for i in range(8)] if a in ("boy", "jake", "mom", "dad", "prof") else [])
    first.append(len(gm.costumes) + 1); heads.append(len(hs)); poses.append(len(ps))
    for h in hs:
        for p in ps: person("%s_%s_%d" % (a, p, h))
for n in ("boy_sleep", "boy_sit"): person(n)
person("shadow"); person("shadow_sun")
st.lst("AcC", first); st.lst("AcH", heads); st.lst("AcN", poses); NA = len(ACTORS)
st.lst("AcT", [round(SIZES["%s_s_12" % a][3]) for a in ACTORS])          # how tall the picture is above the ground
PEOPLE_ART = {a: (first[i], first[i] + heads[i] * poses[i] - 1) for i, a in enumerate(ACTORS)}
# where everybody is: place (0 = nowhere), x, y, heading (0 to 16) and the one they turn to, metres walked, whether they are walking; the walk they are on:
# next and last point of it, metres a second, 1 = they lead the way and wait for you, 1 = gone at the end, where they look then (-1 = as they came).
# AB is where they look when nobody talks to them.
lists("AP AX AY AH AG AM AW AI AZ AV AL AE AF AB AN", 0, NA)        # AN how much of the sun is on them
var("Place UX UY HX HY Zm CamX CamY VelX VelY Fit MvX MvY MvD Fresh Rest FromX FromY SafeP SafeX SafeY SafeH Foot InGrass HidG Bed")
lists("PaX PaY Ord")
bed = [PEOPLE.get("_bed", {}).get(n, SPOT["bedroom"]["bed"]) for n in ("boy_sleep", "boy_sit")]       # where the two bed pictures lie
const(BED_X=bed[0][0], BED_Y=bed[0][1], SIT_X=bed[1][0] - bed[0][0], SIT_Y=bed[1][1] - bed[0][1], NA=NA, STRIDE=STRIDE, MX_U=MX_, MY_U=MY_, BODY4=(BODY - .005) * 4, WALKS=2.7, RUNS=4.8, FIRST_BOY=first[0], VALLEY=P_["valley"], BEDROOM=P_["bedroom"], KITCHEN=P_["kitchen"], LAB=P_["lab"])

# ================ walking ================
# may the player's middle be at x, y?  Cells are squares, a person is a circle; other people are circles too, but walking away from one is always allowed
proc("fits", "x y", """
    Fit = 0
    if x < .3 or y < .3 or x > PlW[Place] - .3 or y > PlH[Place] - .3: return
    Fit = 1
    for J in range(floor(y * 4 - BODY4), floor(y * 4 + BODY4) + 1):
        Txt = Solid[PlS[Place] + J + 1]
        for K in range(floor(x * 4 - BODY4) + 1, floor(x * 4 + BODY4) + 2):
            if letter(K, Txt) == 1:
                P = abs(x * 4 - K + .5) - .5; Q = abs(y * 4 - J - .5) - .5; high(P, 0); high(Q, 0)
                if P * P + Q * Q < BODY4 * BODY4: Fit = 0
    if Fit == 1:
        for J in range(2, NA + 1):
            if AP[J] == Place:
                P = sq(x - AX[J]) + sq(y - AY[J])
                if P < .3 and P < sq(AX[1] - AX[J]) + sq(AY[1] - AY[J]): Fit = 0
""")
# walking straight at the end or the corner of something: go round it if there is room beside it
proc("slip", "dx dy side", """
    fits(AX[1] + dx * 2 + dy * side * .4 / STEP, AY[1] + dy * 2 + dx * side * .4 / STEP)
    if Fit == 1:
        fits(AX[1] + dy * side, AY[1] + dx * side)
        if Fit == 1: AX[1] = AX[1] + dy * side; AY[1] = AY[1] + dx * side
""".replace("/ STEP", "/ (abs(dx) + abs(dy))"))
# one axis at a time, so you slide along things; in short steps, so a slow frame cannot jump a wall
proc("walk me", "dx dy", """
    N = floor(sqrt(dx * dx + dy * dy) / .12) + 1; MvX = dx / N; MvY = dy / N; FromX = AX[1]; FromY = AY[1]
    for I in range(1, N + 1):
        if not MvX == 0:
            fits(AX[1] + MvX, AY[1])
            if Fit == 1: AX[1] = AX[1] + MvX
            else:
                if abs(MvY) < abs(MvX) * .1:
                    slip(MvX, 0, 1)
                    if Fit == 0: slip(MvX, 0, -1)
        if not MvY == 0:
            fits(AX[1], AY[1] + MvY)
            if Fit == 1: AY[1] = AY[1] + MvY
            else:
                if abs(MvX) < abs(MvY) * .1:
                    slip(0, MvY, 1)
                    if Fit == 0: slip(0, MvY, -1)
    MvX = sqrt(sq(AX[1] - FromX) + sq(AY[1] - FromY)); AM[1] = AM[1] + MvX; AW[1] = MvX > .3 * sqrt(dx * dx + dy * dy)
    footsteps()
""")
# the nearest free place, for a saved place that is not free any more
proc("make room", "", """
    fits(AX[1], AY[1]); N = 0
    while Fit == 0 and N < 400:
        N += 1; FromX = AX[1] + N * .03 * cos(N * 40); FromY = AY[1] + N * .03 * sin(N * 40); fits(FromX, FromY)
        if Fit == 1: AX[1] = FromX; AY[1] = FromY
""")
st.lst("DirH", [10, 12, 14, 8, 0, 0, 6, 4, 2])           # heading for (south, still, north) x (west, still, east)
proc("free walk", "", """
    MvX = (Held[K_RIGHT] == 1 or Held[K_D] == 1) - (Held[K_LEFT] == 1 or Held[K_A] == 1); MvY = (Held[K_UP] == 1 or Held[K_W] == 1) - (Held[K_DOWN] == 1 or Held[K_S] == 1)
    MvD = MvY
    if Fresh == 1:       # still in the doorway you came through: only a fresh press straight at it takes you back, not walking off at a slant
        if MvX == 0 and MvY == 0: Rest = 1
        elif not MvX == 0: Rest = 0
        if Rest == 0: MvD = 0
    if MvX == 0 and MvY == 0: P = 0
    else:
        AG[1] = DirH[MvY * 3 + MvX + 5]; P = (WALKS + (RUNS - WALKS) * key("shift")) / sqrt(MvX * MvX + MvY * MvY)
    Q = clamp(DT * 16); VelX += (MvX * P - VelX) * Q; VelY += (MvY * P - VelY) * Q
    if P == 0 and abs(VelX) + abs(VelY) < .4: VelX = 0; VelY = 0
    if VelX == 0 and VelY == 0: AW[1] = 0
    else: walk_me(VelX * DT, VelY * DT)
""")
# what is under the feet
for n in ("grass", "earth", "brick", "stone", "wood", "tall"): [add_sound(gm, "step_%s%d" % (n, i)) for i in (1, 2)]
st.lst("StepN", list(STUFF + "12345")); st.lst("StepS", ["step_grass", "step_earth", "step_brick", "step_stone", "step_wood"])
proc("footsteps", "", """
    InGrass = letter(floor(AX[1] * 4) + 1, Solid[PlS[Place] + floor(AY[1] * 4) + 1]) == 2
    if not Foot == floor(AM[1] / STRIDE * 2 + .4):
        Foot = floor(AM[1] / STRIDE * 2 + .4)
        if InGrass == 1: play(join("step_tall", Foot % 2 + 1))
        else: play(join(StepS[(where(StepN, letter(floor(AX[1] * 2) + 1, Floor[PlF[Place] + floor(AY[1] * 2) + 1])) - 1) % 5 + 1], Foot % 2 + 1))
""")
proc("turn to", "i rate", """
    P = (AG[i] - AH[i] + 24) % 16 - 8
    if abs(P) > rate: P = P / abs(P) * rate
    AH[i] = (AH[i] + P) % 16
""")
proc("heading to", "x y", """
    if y == 0: P = 90 - 180 * (x < 0)
    else: P = atan(x / y) + 180 * (y < 0)
    P = (4 - P / 22.5) % 16
""")
# everybody who is on a walk. Those who lead wait when you fall behind and stop when you are in their way.
proc("walk them", "dt", """
    for I in range(1, NA + 1):
        if AV[I] > 0 and AP[I] == Place:
            MvX = PaX[AI[I]] - AX[I]; MvY = PaY[AI[I]] - AY[I]; Q = sqrt(MvX * MvX + MvY * MvY); W = AV[I] * dt
            if AL[I] == 1: leader()
            if W > 0:
                AW[I] = 1; AM[I] = AM[I] + W
                if Q > .02: heading_to(MvX, MvY); AG[I] = P
                if Q > W: AX[I] = AX[I] + MvX / Q * W; AY[I] = AY[I] + MvY / Q * W
                else:
                    AX[I] = PaX[AI[I]]; AY[I] = PaY[AI[I]]
                    if AI[I] < AZ[I]: AI[I] = AI[I] + 1
                    else:
                        AV[I] = 0; AW[I] = 0
                        if AE[I] == 1: AP[I] = 0
                        if AF[I] > -1: AG[I] = AF[I]
        turn_to(I, 30 * dt)
""")
proc("leader", "", """
    P = sq(AX[1] - AX[I]) + sq(AY[1] - AY[I]); K = 0
    if P > 42: K = 1
    for J in range(1, NA + 1):
        if not J == I and AP[J] == Place:
            X = (AX[J] - AX[I]) * MvX + (AY[J] - AY[I]) * MvY
            if X > 0 and sq(AX[J] - AX[I]) + sq(AY[J] - AY[I]) < .75: K = 1
    if K == 1:
        W = 0; AW[I] = 0
        if P < 90: heading_to(AX[1] - AX[I], AY[1] - AY[I]); AG[I] = P
""")

# ================ the camera ================
proc("lens", "", """
    UX = MX_U * Zm; UY = MY_U * Zm; HX = SCR_HW / UX; HY = SCR_HH / UY
""")
# a place smaller than the screen stays in the middle, a larger one ends at the edge of the screen
proc("hold camera", "", """
    if PlW[Place] < HX * 2: CamX = PlW[Place] / 2
    else: high(CamX, HX); low(CamX, PlW[Place] - HX)
    if PlH[Place] < HY * 2: CamY = PlH[Place] / 2
    else: high(CamY, HY); low(CamY, PlH[Place] - HY)
""")
proc("follow", "share", """
    Zm += (PlZ[Place] - Zm) * share
    if abs(PlZ[Place] - Zm) < .002: Zm = PlZ[Place]
    lens(); P = CamX; Q = CamY; CamX = AX[1]; CamY = AY[1] + .7; hold_camera(); CamX = P + (CamX - P) * share; CamY = Q + (CamY - Q) * share
""")

# ================ drawing it ================
proc("draw tiles", "a n", """
    for I in range(a, a + n):
        if TiX[I] < CamX + HX and TiX[I] + TiW[I] > CamX - HX and TiY[I] > CamY - HY and TiY[I] - TiH[I] < CamY + HY: put(TiC[I], (TiX[I] - CamX) * UX, (TiY[I] - CamY) * UY, TiS[I] * Zm, 0, 0, 0)
""")
proc("draw person", "i ghost", """
    N = AcC[i] + round(AH[i] * AcH[i] / 16) % AcH[i] * AcN[i]
    if AW[i] == 1 and AcN[i] > 1: N += 1 + floor(AM[i] / STRIDE * 8) % 8
    put(N, (AX[i] - CamX) * UX, (AY[i] - CamY) * UY, 100 * Zm, ghost, 0, 0)
""")
# in order of their feet, the northernmost first
proc("draw people", "", """
    wipe(Ord)
    for I in range(1, NA + 1):
        if AP[I] == Place and abs(AX[I] - CamX) < HX + 1 and AY[I] > CamY - HY - 2.2 and AY[I] < CamY + HY + 1:
            push(Ord, I); J = len(Ord)
            while J > 1 and AY[Ord[J]] > AY[Ord[J - 1]]: K = Ord[J]; Ord[J] = Ord[J - 1]; Ord[J - 1] = K; J -= 1
    for J in range(1, len(Ord) + 1):
        K = Ord[J]; Q = 0
        if Place == VALLEY: Q = letter(floor(AX[K] * 2) + 1, Sun[floor(AY[K] * 2) + 1])
        AN[K] = AN[K] + (Q - AN[K]) * clamp(DT * 9)
        if AN[K] > .98: AN[K] = 1
        if AN[K] < .02: AN[K] = 0
        if AN[K] < 1: put(pic("shadow"), (AX[K] - CamX) * UX, (AY[K] - CamY) * UY, 100 * Zm, 0, 0, 0)
        if AN[K] > 0: put(pic("shadow_sun"), (AX[K] - CamX) * UX, (AY[K] - CamY) * UY, 100 * Zm, 100 - 100 * AN[K], 0, 0)
        draw_person(K, 0)
        if K == 1 and InGrass == 1: draw_grass()
""")
# standing in tall grass: blades in front of the legs, bending as you go through
draw_pic("blades", Ui.blades())
proc("draw grass", "", """
    Q = AM[1] / STRIDE * 360; put(pic("blades"), (AX[1] - CamX) * UX - 7, (AY[1] - CamY) * UY - 5, 100, 0, 0, 7 * sin(Q)); put(pic("blades"), (AX[1] - CamX) * UX + 7, (AY[1] - CamY) * UY - 6, 100, 0, 0, 7 * cos(Q))
""")
proc("draw world", "", """
    draw_tiles(GrA[Place], GrN[Place])
    if Place == LAB and Mon > 0: draw_tiles(TAKEN + Mon - 1, 1)
    if Bed > 0: put(pic("boy_sleep") + Bed - 1, (BED_X + SIT_X * (Bed == 2) - CamX) * UX, (BED_Y + SIT_Y * (Bed == 2) - CamY) * UY, 100 * Zm, 0, 0, 0)
    draw_people(); draw_tiles(OvA[Place], OvN[Place])
    # hidden under a roof or a crown: still to be made out
    K = 0
    if AP[1] == Place:
        for J in range(1, 4): K += where(StepN, letter(floor(AX[1] * 2) + 1, Floor[PlF[Place] + floor((AY[1] + J * .45) * 2) + 1])) > 5
    HidG += ((K > 1) - HidG) * clamp(DT * 9)
    if HidG > .03: draw_person(1, 100 - 45 * HidG)
""")
