"""The duel's stage: the field lab's own hall (rooms.py), seen from eye height across the slate ring. python3 mons_lab.py samples threads [scale]"""
import sys
from rooms import *
from rooms import build
from topdown import grade
import mons
def hall(samples, threads, scale=1.5):
    build("lab"); H = L.WALL; r = L.ROOMS["lab"]; y1, W = r["y1"], r["w"]; b = Batch("upper"); wd, dk = wood("#8a6440"), wood("#6d4d32")
    # the wall goes on above the cut: a band of plaster with a row of high windows, tie beams and boards
    b.box(0, y1, H, W, y1 + .25, 5.2, mat("walllab")); b.box(0, y1 - .07, H - .12, W, y1, H + .06, wd)
    for x in (3.4, 7.2, 11.0, 14.8, 18.6): nwin(b, y1, x, H + .42, 1.9, .95, "#e4dcc6", None, True)
    for x in (1.5, 5.3, 9.1, 12.9, 16.7, 20.5): b.box(x - .11, y1 - .16, 0 if x in (1.5,) else H, x + .11, y1, 5.0, wd); b.beam((x, y1 - .1, 4.05), (x, 2.0, 4.05), .22, .26, wd); b.beam((x, y1 - .1, 3.35), (x, y1 - .85, 4.0), .12, .12, dk)
    # and the east wall, which the map view leaves out
    x1 = r["x1"]; b.box(x1, 0, 0, x1 + .2, y1, 5.2, mat("walllab")); b.box(x1 - .03, 0, 0, x1, y1, .95, mat("dadolab")); b.box(x1 - .06, 0, .95, x1, y1, 1.01, paint_("#e4dcc6")); b.box(x1 - .07, 0, H - .12, x1, y1, H + .06, wd); [b.box(x1 - .16, y - .11, 0, x1, y + .11, 5.0, wd) for y in (2.2, 9.8)]
    b.done()
    for o in list(bpy.data.objects):
        if o.name.startswith("shade") or "section" in o.name or (o.type == "LIGHT" and o.data.type == "AREA" and o.location.z > H): bpy.data.objects.remove(o)
    for nd in mat("slate").node_tree.nodes:         # a little chalk dust, so that dark creatures stand out from the floor
        if nd.bl_idname == "ShaderNodeMix":
            for q in (6, 7):
                if not nd.inputs[q].is_linked: nd.inputs[q].default_value = [min(1, v * 1.75 + .02) for v in nd.inputs[q].default_value[:3]] + [1]
    area((9.5, 3.0, 4.6), (11, 6, 0), 7, 620, kelvin(5400), 5); area((5, 1.0, 4.2), (11, 7, .5), 3, 260, kelvin(4800), 3); area((11, 11.5, 4.4), (11, 9.5, 0), 9, 420, kelvin(5600), 2)
    sc = bpy.context.scene; cam = camera(EYE, tuple(Vector(EYE) + Vector((math.sin(YAW) * math.cos(PIT), math.cos(YAW) * math.cos(PIT), -math.sin(PIT)))), 35, None); cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 6.6; cam.data.dof.aperture_fstop = 1.1
    w, h = int(960 * scale), int(540 * scale); sc.render.engine = "CYCLES"; rd = sc.render; rd.threads_mode = "FIXED"; rd.threads = threads; rd.resolution_x, rd.resolution_y, rd.resolution_percentage = w, h, 100; rd.film_transparent = False
    k = sc.cycles; k.device = "CPU"; k.samples = samples; k.use_adaptive_sampling = True; k.adaptive_threshold = .03; k.use_denoising = True; k.denoiser = "OPENIMAGEDENOISE"; k.max_bounces = 5; k.sample_clamp_indirect = 4; k.caustics_reflective = k.caustics_refractive = False
    s = rd.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGBA"; s.color_depth = "32"; sc.view_settings.view_transform = "Raw"; rd.filepath = os.path.join(CACHE, "battle_lab.exr")
    from bpy_extras.object_utils import world_to_camera_view as see
    bpy.context.view_layer.update(); at = lambda p: [round(v, 1) for v in (lambda q: (q[0] * 960, (1 - q[1]) * 540))(see(sc, cam, Vector(p)))]
    print("own", at(OWN), "foe", at(FOE)); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(rd.filepath, check_existing=False); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1].copy(), at(OWN), at(FOE)
OWN, FOE = (8.55, 5.2, 0), (13.45, 5.2, 0); EYE, YAW, PIT = (5.96, 1.58, 1.6), .89, .12
if __name__ == "__main__":
    sc = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5; a, own, foe = hall(int(sys.argv[1]), int(sys.argv[2]), sc); g = grade(a, .62, .92, .02, sc, .003, 0); im = Image.fromarray(g[..., :3]); im.save(os.path.join(CACHE, "battle_lab.png"))
    if sc == 1.5: im.save(os.path.join(mons.OUT, "battle_lab.webp"), "WEBP", quality=86, method=6); mons.keep({"battle_lab": {"file": "battle_lab.webp", "w": 960, "h": 540, "ax": 480, "ay": 270, "own": own, "foe": foe}})
