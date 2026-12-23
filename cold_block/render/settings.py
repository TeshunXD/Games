"""SETTINGS: Rita looking out of her own laundry at whoever just stopped across the street."""
from props import *
from human import cached, rita, move
W, H = 1004, 1220
LOOK = {"spine01": (2, 0, -6), "neck01": (4, 3, -13), "neck03": (2, 2, -13), "head": (3, 3, -20), "clavicle.L": (0, 6, 0), "clavicle.R": (0, -6, 0), "upperarm01.L": (-20, 54, 0), "upperarm01.R": (-20, -54, 0), "lowerarm01.L": (-40, 0, -30), "lowerarm01.R": (-40, 0, 30)}
STROKES = {"L": [[(0, 1), (0, 0), (.55, 0)]], "A": [[(0, 0), (.32, 1), (.64, 0)], [(.13, .36), (.51, .36)]], "U": [[(0, 1), (0, .22), (.08, .06), (.28, 0), (.48, .06), (.56, .22), (.56, 1)]], "N": [[(0, 0), (0, 1), (.56, 0), (.56, 1)]],
           "D": [[(0, 0), (0, 1), (.26, 1), (.48, .88), (.58, .5), (.48, .12), (.26, 0), (0, 0)]], "R": [[(0, 0), (0, 1), (.36, 1), (.54, .88), (.54, .60), (.36, .48), (0, .48)], [(.30, .48), (.58, 0)]], "Y": [[(0, 1), (.30, .5), (.60, 1)], [(.30, .5), (.30, 0)]]}
def neon(word, x, y, z, h, m, off=()):
    """bent glass tube, one stroke at a time, on little stand-offs; letters listed in off have died"""
    dead = plain("deadneon", "#5a3a3a", .15); post = plain("standoff", "#c9c4bb", .3)
    for i, c in enumerate(word):
        for st in STROKES[c]:
            tube([(x + px * h, y, z + pz * h) for px, pz in st], h * .042, dead if i in off else m, "neon", False)
            for px, pz in st[::2]: tube([(x + px * h, y - .012, z + pz * h), (x + px * h, y - .035, z + pz * h)], .0015, post, "post", False)
        x += h * .86
def build():
    reset(6); world("#05070c", "#0a0f16", "#1a1512", .35); b = Batch("laundry"); ps = cached("rita", lambda: rita(LOOK, (16, 2))[1]); move(ps, (0, 0, 0), 20); bpy.context.view_layer.update()
    ey = [o for o in ps if o.name.startswith("eye_")]; E_ = sum(((o.matrix_world @ Vector(v.co)) for o in ey for v in o.data.vertices), Vector()) / sum(len(o.data.vertices) for o in ey); X, Y, Z = E_; print("eyes at", [round(q, 3) for q in E_]); G = Y - .40
    # ---- the window: old plate glass, breath and dryer damp on the inside, grime in the corners
    def pane(n):
        s = n("ShaderNodeSeparateXYZ", Vector=n.pos()); up = n.math("SUBTRACT", s.outputs["Z"], Z - .33); fog = n.math("MULTIPLY", n.ramp(n.math("SUBTRACT", n.math("MULTIPLY", n.noise(5, 6, .6), .20), up), [(.0, 0.0), (.16, 1.0)]), n.ramp(n.noise(1, 7, .7, n.stretch(16, 1, 2.0)), [(.30, .25), (.62, 1.0)])); smear = n.math("MULTIPLY", n.ramp(n.noise(1, 8, .7, n.stretch(7, 1, 2.5)), [(.50, 0.0), (.85, 1.0)]), .10)
        damp = n("ShaderNodeMixShader", Fac=.5, i1=n("ShaderNodeBsdfTranslucent", Color=(.55, .60, .60, 1)).outputs[0], i2=n("ShaderNodeBsdfDiffuse", Color=(.30, .33, .34, 1)).outputs[0]).outputs[0]; clear = n("ShaderNodeMixShader", Fac=n.math("MULTIPLY", n("ShaderNodeFresnel", IOR=1.5).outputs[0], 1.6), i1=n("ShaderNodeBsdfTransparent").outputs[0], i2=n("ShaderNodeBsdfGlossy", Roughness=.01).outputs[0]).outputs[0]
        return n("ShaderNodeMixShader", Fac=n.math("ADD", n.math("MULTIPLY", fog, .55), smear), i1=clear, i2=damp).outputs[0]
    b.quad([(X - 2, G, Z - 1), (X + 2, G, Z - 1), (X + 2, G, Z + 1), (X - 2, G, Z + 1)], mat("shopglass", pane)); fr = painted_steel("mullion", "#1f2a28", .4, False)
    b.box(X - .52, G - .05, Z - 1, X - .435, G + .05, Z + 1, fr)
    neon("LAUNDRY", X - .145, G + .05, Z + .070, .066, glow("neon", "#ff2436", 8), (5,)); tube([(X - .30, G + .06, Z + .064), (X - .1, G + .07, Z + .058), (X + .1, G + .07, Z + .061), (X + .4, G + .07, Z + .055)], .0022, plain("neonwire", "#17120f", .6))
    area((X + .16, G + .06, Z + .24), (X, Y, Z - .02), .45, 1.15, (1, .40, .33, 1), .08)
    # ---- the room: dryers, one still turning, tiled wall, tubes, somebody's bag
    tile_ = mat("walltile", lambda n: (lambda br: n.bsdf(Base_Color=br.outputs[0], Roughness=.25, Normal=n.bump(br.outputs["Fac"], -.3, .003)))(n("ShaderNodeTexBrick", {"offset": 0}, Vector=n("ShaderNodeCombineXYZ", X=n("ShaderNodeSeparateXYZ", Vector=n.pos()).outputs["X"], Y=n.pos_z()), Color1="#8fa79a", Color2="#7b9488", Mortar="#39423d", Scale=1.0, Mortar_Size=.004, Brick_Width=.15, Row_Height=.15))); by = Y + 2.7
    b.box(X - 5, by + .75, 0, X + 5, by + .8, 3, tile_); b.box(X - 5, Y - .3, 2.75, X + 5, by + 1, 2.8, plain("ceil", "#6a6d66", .9)); steel = plain("dryer", "#a9aca8", .30, .8); dark = plain("drum", "#0a0b0c", .3)
    for i in range(-4, 5):
        x = X + .14 + i * .80; b.box(x - .385, by, .05, x + .385, by + .7, 2.05, steel)
        for z in (.62, 1.52): b.rod((x, by - .03, z), (x, by, z), .29, plain("ringd", "#d0d2ce", .2, 1), 48); b.rod((x, by - .035, z), (x, by - .028, z), .235, mat("drumlit", lambda n: n("ShaderNodeEmission", Color=n.mix(n.ramp(n.noise(5.5, 4, .6, dist=1.5), [(.40, 0.0), (.56, 1.0)]), "#2a120a", n.mix(n.noise(3), "#ffb45c", "#c9b8a0")), Strength=.22)) if (i, z) == (-1, 1.52) else dark, 48); b.box(x + .20, by - .015, z + .33, x + .34, by, z + .38, glow("dryled", "#ff5a2a", 3) if (i + int(z)) % 3 == 0 else dark)
    for x, y in ((X - 1.5, Y + 1.3), (X + .9, Y + 1.7), (X - .4, Y + 2.3)): b.box(x - .6, y - .05, 2.66, x + .6, y + .05, 2.71, glow("tubes", "#e6ffe9", 24))
    # ---- the street behind the camera, only there to be reflected
    for x, z, r, c, p_ in ((-2.6, 2.5, .10, "#ffa040", 60), (1.9, 2.9, .10, "#ffa040", 60), (-.9, 1.5, .05, "#ff2a1a", 25), (3.4, 1.7, .22, "#bfe6ff", 9), (-4.2, 1.3, .3, "#ffd79a", 6)): b.rod((X + x, Y - 7, z), (X + x, Y - 7.02, z), r, glow("st%s%g" % (c, x), c, p_), 20)
    b.done()
    # ---- tubes on her hair from behind, the street on the near side of her face
    area((X - .75, Y + .55, Z + .55), (X, Y, Z), .35, 9, (.74, 1, .84, 1)); area((X - .66, G - .5, Z + .10), (X - .02, Y, Z - .03), .26, 7.5, kelvin(4500)); area((X - 1.0, Y - 1.18, Z - .28), (X, Y, Z), .14, 3.4, kelvin(5600), .22)          # the last is the car that stopped; it is what her eyes catch
    return camera((X + .10, Y - 1.05, Z - .025), (X + .022, Y, Z - .052), 86, (X, Y - .01, Z), 2.6, 1.5)

if __name__ == "__main__":
    pct = int(sys.argv[1]) if len(sys.argv) > 1 else 100; sm = int(sys.argv[2]) if len(sys.argv) > 2 else 320
    if "post" not in sys.argv: build(); render("settings", W, H, sm, pct, depth=False, bounces=8)
    print(finish("settings", os.path.join(STILLS, "settings.jpg"), 502, 610, 1.02, grain=.013, vignette=.55, shade=.6, sat=.9))
