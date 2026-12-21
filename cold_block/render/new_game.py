"""NEW GAME: Gant Yard, the end of a night shift. Marcus in the inspection pit, both hands in the brakes of the 6:10."""
from props import *
from human import cached, marcus, move
W, H = 1136, 740
AT, TURN = (.21, 1.94, 0), 238                                                       # where he stands, which way he faces
SHOT = (-.44, .22, 1.40), (-.02, 2.2, 1.705), 33, 1.75, 2.4, -2
NUT = Vector((-.24, 2.14, 1.90)); HANDLE = Vector((.62, 0, -.78)).normalized()              # the union on the brake pipe, and the spanner hanging off it
LEAN = {"spine03": (-3, 0, 4), "spine01": (-4, 0, 4), "neck01": (-8, 0, 2), "neck03": (-8, 0, 4), "head": (-8, 0, 6), "clavicle.L": (0, -8, 0), "clavicle.R": (0, 12, 0), "upperleg01.R": (-10, 0, 0), "lowerleg01.R": (14, 0, 0)}
def him():
    turn = Matrix.Rotation(math.radians(-TURN), 3, "Z"); here = lambda v: turn @ (Vector(v) - Vector(AT)); way = lambda v: turn @ Vector(v)
    f = Vector((.27, .74, .22)); return marcus(LEAN, 2, True, True, (("L", 62, 74), ("R", 58, 60)), reach=(("L", here(NUT + HANDLE * .235), way(f), way(HANDLE.cross(f)), way((-.15, -.45, -.9))), ("R", here((-.232, 2.33, 1.905)), way((-.25, 0, .97)), way((-.97, 0, -.25)), way((.6, .3, -.7)))), pushed=True)[1]
def job(b):
    """the brake pipe he is working on and the spanner on its union"""
    pipe = painted_steel("brakepipe", "#3b3d3c", .75, False, .38); worn = plain("spanner", "#8d8f90", .25, 1); x, y, z = NUT
    tube([(x, -1, z), (x, 1.0, z), (x, 2.5, z), (x, 2.62, z + .02), (x - .04, 2.72, z + .16), (x - .08, 2.75, z + .5)], .019, pipe); b.rod((x, y - .035, z), (x, y + .035, z), .034, worn, 6); b.rod((x, y + .035, z), (x, y + .075, z), .028, pipe, 20)
    c = NUT + HANDLE * .02; side = Vector((HANDLE.z, 0, -HANDLE.x))
    for s in (-1, 1): b.beam(NUT + side * s * .040 - HANDLE * .035, NUT + side * s * .040 + HANDLE * .045, .016, .020, worn, (0, 1, 0))
    b.beam(NUT + HANDLE * .036, NUT + HANDLE * .072, .080, .018, worn, (0, 1, 0)); b.beam(NUT + HANDLE * .07, NUT + HANDLE * .33, .026, .012, worn, (0, 1, 0))

def build():
    reset(9); world("#050607", "#050607", "#050607", .2); b = Batch("pit"); grease = painted_steel("grease", "#17181a", .55, False, .32); steel = painted_steel("under", "#2a2c2d", .8, False, .42); bright = plain("wornsteel", "#80807c", .22, 1); rubber = plain("rubber", "#0c0c0d", .5)
    PW, RZ = .72, 1.50                                                       # half width of the pit, rail height above its floor
    def wall(n):
        z = n.pos_z(); streak = n.noise(1, 7, .65, n.stretch(5, 2.2, .35)); oil = n.math("MULTIPLY", n.ramp(streak, [(.40, 0.0), (.72, 1.0)]), n.ramp(z, [(.0, 1.0), (.95, .35)])); paint = n.math("GREATER_THAN", z, .62)
        c = n.mix(n.math("MULTIPLY", paint, n.ramp(n.noise(3.4, 8, .7), [(.50, 1.0), (.56, 0.0)])), "#6b675f", "#7f8f7c"); c = n.mix(oil, c, "#14110e"); return n.bsdf(Base_Color=c, Roughness=n.ramp(streak, [(.3, .75), (.7, .35)]), Normal=n.bump(n.noise(22, 8, .65), .5, .01))
    def floor_(n):
        wet = n.ramp(n.noise(1.6, 6), [(.42, .04), (.6, .55)]); return n.bsdf(Base_Color=n.mix(n.noise(4, 8, .7), "#0d0d0d", "#3a3631"), Roughness=wet, Normal=n.bump(n.noise(30, 6), .15, .004))
    w = mat("pitwall", wall); b.quad([(-PW, -1, 0), (PW, -1, 0), (PW, 30, 0), (-PW, 30, 0)], mat("pitfloor", floor_))
    # walls with recesses for the lamps; two are dead, one is on its way
    for s in (-1, 1):
        k = 0; y = -1.0
        for y0 in [.15 + 2.05 * i for i in range(14)]:
            b.box(s * PW, y, 0, s * (PW + .3), y0, RZ - .16, w); b.box(s * PW, y0, 0, s * (PW + .3), y0 + 1.1, .72, w); b.box(s * PW, y0, 1.02, s * (PW + .3), y0 + 1.1, RZ - .16, w); b.box(s * (PW + .2), y0, .72, s * (PW + .3), y0 + 1.1, 1.02, w); y = y0 + 1.1
            dead = (s, k) in ((-1, 2), (1, 1), (1, 5)); dim = (s, k) == (-1, 4)
            b.rod((s * (PW + .12), y0 + .06, .87), (s * (PW + .12), y0 + 1.04, .87), .019, glow("tube", "#e9ffdc", 26) if not (dead or dim) else plain("deadtube", "#9a9a90", .3) if dead else glow("dimtube", "#ffcf9a", 5), 12)
            for q in range(6): b.rod((s * (PW + .02), y0 + .08 + q * .19, .72), (s * (PW + .02), y0 + .08 + q * .19, 1.02), .005, steel, 6)
            for z in (.80, .94): b.rod((s * (PW + .02), y0, z), (s * (PW + .02), y0 + 1.1, z), .004, steel, 6)
            k += 1
        b.box(s * PW, y, 0, s * (PW + .3), 30, RZ - .16, w)
        b.box(s * (PW - .02), -1, RZ - .16, s * (PW + .5), 30, RZ - .13, steel); b.ibeam((s * (PW + .035), -1, RZ - .065), (s * (PW + .035), 30, RZ - .065), .13, .13, steel, .02); b.box(s * (PW + .003), -1, RZ - .012, s * (PW + .067), 30, RZ, bright)
        b.rod((s * (PW - .05), -1, 1.17), (s * (PW - .05), 30, 1.17), .022, plain("conduit", "#6d6f6a", .5, .6)); b.rod((s * (PW - .04), -1, 1.24), (s * (PW - .04), 30, 1.24), .012, rubber)
    # ---- underneath a train: two axles with motors, brake gear, pipework, equipment boxes, all hung a little differently
    FL = RZ + 1.02
    b.box(-1.6, -1, FL, 1.6, 30, FL + .04, steel)
    for i in range(34): b.beam((-1.6, -.8 + i * .9, FL - .05), (1.6, -.8 + i * .9, FL - .05), .06, .10, steel)
    for x in (-.55, .55): b.ibeam((x, -1, FL - .16), (x, 30, FL - .16), .12, .2, steel, .015)
    def axle(y, motor):
        z = RZ + .36; b.rod((-.95, y, z), (.95, y, z), .075, grease, 24)
        for s in (-1, 1):
            b.rod((s * .705, y, z), (s * .83, y, z), .36, steel, 48); b.rod((s * .69, y, z), (s * .715, y, z), .385, bright, 48); b.rod((s * .62, y, z), (s * .70, y, z), .14, grease, 24); b.rod((s * .40, y, z), (s * .44, y, z), .27, plain("disc", "#5b544c", .35, .9), 40)      # wheel, flange, hub, brake disc
            b.box(s * .36, y - .33, z - .10, s * .48, y - .20, z + .12, grease); b.beam((s * .42, y - .27, z + .1), (s * .42, y - .62, z + .22), .05, .07, steel)                                   # calliper and its arm
        if motor: b.rod((-.27, y + .40, z + .03), (.27, y + .40, z + .03), .235, grease, 32); b.box(-.16, y + .02, z - .16, .02, y + .45, z + .17, grease); [b.rod((-.27 + q * .06, y + .40, z + .03), (-.255 + q * .06, y + .40, z + .03), .248, grease, 32) for q in range(10)]
        else: b.box(-.24, y + .14, z - .12, .26, y + .5, z + .2, steel)
    for y in (3.05, 5.15, 13.4, 15.5, 23): axle(y, y != 5.15)
    for y in (4.1, 14.4): b.box(-1.0, y - .16, RZ + .42, 1.0, y + .16, RZ + .62, steel); [b.rod((s * .3, y, RZ + .62), (s * .3, y, FL), .09, rubber, 20) for s in (-1, 1)]
    rr = random.Random(4); y = 6.6
    while y < 12.4: L_ = rr.uniform(.6, 1.5); x0 = rr.choice((-.62, -.3, .05)); b.box(x0, y, FL - rr.uniform(.3, .62), x0 + rr.uniform(.45, .7), y + L_, FL - .1, rr.choice((steel, grease))); y += L_ + rr.uniform(.05, .5)
    for x, z, r, m in ((-.36, FL - .30, .024, steel), (-.29, FL - .31, .017, grease), (.31, FL - .33, .03, steel), (.22, FL - .28, .014, rubber), (.40, FL - .27, .016, rubber)): tube([(x + rr.uniform(-.02, .02), q * 1.4 - 1, z + rr.uniform(-.025, .025)) for q in range(22)], r, m)
    for x0, y0, x1, y1, sg in ((-.5, 2.2, -.40, 3.0, .16), (.48, 2.5, .3, 3.5, .22), (-.1, 1.4, .25, 2.7, .14), (.1, 3.6, -.35, 5.0, .2), (-.45, .7, -.2, 1.9, .15)): hang((x0, y0, FL - .22), (x1, y1, FL - .30), sg, rr.uniform(.011, .021), rubber)
    # near the lens: a brake hose, out of focus
    tube([(.62, .52, 2.6), (.60, .55, 2.05), (.46, .60, 1.74), (.37, .66, 1.78), (.35, .72, 2.1)], .024, rubber)
    # the work light hooked on the brake arm, its cable, the spanner, a rag, a trolley further down
    lx, ly, lz = -.34, 2.60, RZ + .40; b.box(lx - .035, ly - .02, lz - .22, lx + .035, ly + .025, lz + .02, plain("lampbody", "#a08a12", .5)); b.box(lx - .026, ly + .0, lz - .20, lx + .026, ly - .024, lz - .01, glow("led", "#fff3dc", 45)); area((lx, ly - .03, lz - .1), (.12, 1.75, 1.52), .06, 42, kelvin(4000), .18); hang((lx, ly, lz - .22), (-.66, 3.4, .5), .3, .006, rubber)
    b.box(-.5, 6.2, 0, .05, 6.9, .55, plain("trolley", "#5a1712", .45)); b.box(-.48, 6.22, .55, .03, 6.88, .60, steel); b.box(.32, 1.5, 0, .62, 2.3, .012, plain("card", "#6a5338", .9))
    # the shed either side, seen under the car: floor, columns, a second train, lamps over the far road
    shed = stone("shedwall", "#6a675c", snow=False); fl = stone("shedfloor", "#54514a", snow=False)
    for s in (-1, 1):
        b.quad([(s * (PW + .3), -1, RZ - .17), (s * 14, -1, RZ - .17), (s * 14, 40, RZ - .17), (s * (PW + .3), 40, RZ - .17)], fl); b.box(s * 12, -1, 0, s * 12.4, 40, 8, shed)
        for y in np.arange(1.5, 40, 5.2): b.ibeam((s * 2.6, y, 1), (s * 2.6, y, 7), .25, .25, painted_steel("column", "#8a7a1e", .5, False), .025, (0, 1, 0))
        for y in np.arange(.5, 36, 3.4): b.box(s * 6.2 - .06, y, 5.2, s * 6.2 + .06, y + 1.5, 5.26, glow("shedtube", "#fff2cc", 30))
    b.box(-7.6, 2, RZ + .55, -4.8, 30, RZ + 3.6, painted_steel("othertrain", "#8a8d8c", .3, False)); [b.rod((-5.6, y, RZ + .36), (-5.4, y, RZ + .36), .38, steel, 30) for y in (4, 6.1, 14, 16.1)]
    area((1.5, 2.2, RZ + .3), (.72, 3.0, RZ + .4), .3, 9, kelvin(3400)); area((-1.4, 2.6, RZ + .25), (-.2, 3.4, RZ + .7), .3, 8, kelvin(5200)); area((5.5, 4, 5), (0, 3, 1.9), 3, 700, kelvin(3400)); area((-4.5, 7, 4.8), (0, 4, 2), 3, 260, kelvin(5200))
    job(b); b.done(.004)
    move(cached("pit", him), AT, TURN)
    area((0, 9, 1.4), (0, 3, 1.2), .5, 14, kelvin(5000)); area((1.0, 1.2, RZ + .25), (.1, 2, 1.5), .5, 5, kelvin(6500), .2)          # what comes under the train from the shed floor
    return camera(*SHOT)

if __name__ == "__main__":
    pct = int(sys.argv[1]) if len(sys.argv) > 1 else 100; sm = int(sys.argv[2]) if len(sys.argv) > 2 else 260
    if "post" not in sys.argv: build(); render("new_game", W, H, sm, pct, bounces=8)
    print(finish("new_game", os.path.join(STILLS, "new_game.jpg"), 568, 370, 1.75, ("#1c211c", 16, .5), grain=.014, vignette=.3, shade=.62))
