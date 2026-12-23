"""Straight-down night renders for the playable maps: one orthographic camera, transparent where nothing is built, and the
grade that turns linear light into the pictures in gen/map/. Units are metres; the map's own numbers are in gen/station.py."""
from kit3d import *
from PIL import Image
MAP = os.path.join(HERE, "..", "gen", "map")

def shoot(name, x0, x1, y0, y1, ppm, samples=96, lean=0.0, z=0.0, clear=True, bounces=5, top=30, thr=.02):
    """render the rectangle seen from above at height z. lean = degrees the camera tips south. Saved as linear rgba in the cache"""
    sc = bpy.context.scene; t = math.radians(lean); w, h = round((x1 - x0) * ppm), round((y1 - y0) * ppm * math.cos(t))
    c = bpy.data.cameras.new("top"); c.type = "ORTHO"; c.sensor_fit = "HORIZONTAL"; c.ortho_scale = x1 - x0; c.clip_end = 200; o = link("top", c)
    d = Vector((0, math.sin(t), -math.cos(t))); o.location = Vector(((x0 + x1) / 2, (y0 + y1) / 2, z)) - d * top; o.rotation_euler = (t, 0, 0); sc.camera = o
    r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.film_transparent = clear; r.use_motion_blur = False
    k = sc.cycles; k.device = "CPU"; k.samples = samples; k.use_adaptive_sampling = True; k.adaptive_threshold = thr; k.use_denoising = True; k.denoiser = "OPENIMAGEDENOISE"; k.sample_clamp_indirect = 4; k.sample_clamp_direct = 40
    k.max_bounces = bounces; k.transparent_max_bounces = 8; k.caustics_reflective = k.caustics_refractive = False; k.seed = 3
    s = r.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGBA"; s.color_depth = "32"; sc.view_settings.view_transform = "Raw"
    os.makedirs(CACHE, exist_ok=True); r.filepath = os.path.join(CACHE, name + ".exr"); bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)
    im = bpy.data.images.load(r.filepath, check_existing=False); W_, H_ = im.size; a = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    a = a.reshape(H_, W_, 4)[::-1].copy(); np.save(os.path.join(CACHE, name + ".npy"), a); return a
def load(name): return np.load(os.path.join(CACHE, name + ".npy"))

def grade(a, exposure=1.0, sat=.94, bloom=.0, scale=2.0, grain=.010, cool=.06, seed=4, tint=None):
    """premultiplied linear rgba -> straight 8-bit rgba, filmic, blacks lifted slightly towards blue"""
    al = np.clip(a[..., 3:4], 0, 1); x = a[..., :3] * exposure
    if bloom: hot = np.minimum(np.maximum(x - .7, 0), 8); x = x + bloom * (.6 * blur(hot, 4 * scale) + .5 * blur(hot, 14 * scale) * np.array([1, .86, .72], np.float32)) * (al > 0)
    x = x / np.maximum(al, 1e-3)
    y = film(x); y = np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-6) ** (1 / 2.4) - .055); l = (y @ np.array([.2126, .7152, .0722], np.float32))[..., None]; y = l + (y - l) * sat
    y = y + np.array([.004, .010, .024]) * (cool / .06) * (1 - l) ** 6
    if tint is not None: y = y * np.array(tint)
    y = y + np.random.default_rng(seed).normal(0, 1, y.shape[:2] + (1,)) * grain * (.3 + 2.4 * l * (1 - l)); return (np.clip(np.concatenate([y, al], 2), 0, 1) * 255 + .5).astype(np.uint8)
def save(rgba, name, w=None, h=None, quality=82, alpha=True):
    """write a map picture; w, h = final pixel size"""
    os.makedirs(MAP, exist_ok=True); im = Image.fromarray(rgba, "RGBA")
    if w and (w, h) != im.size: im = im.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")
    if not alpha: im = im.convert("RGB")
    f = os.path.join(MAP, name + ".webp"); im.save(f, "WEBP", quality=quality, method=6, alpha_quality=90); return os.path.getsize(f)
def tiles(rgba, name, nx, ny, w, h, quality=82, alpha=True):
    """cut a picture into nx x ny tiles of w x h pixels, row by row from the top left"""
    im = Image.fromarray(rgba, "RGBA").convert("RGBa").resize((nx * w, ny * h), Image.LANCZOS).convert("RGBA"); a = np.asarray(im); tot = 0
    for j in range(ny):
        for i in range(nx): tot += save(a[j * h:(j + 1) * h, i * w:(i + 1) * w], "%s_%d" % (name, j * nx + i + 1), quality=quality, alpha=alpha)
    print(name, nx * ny, "tiles", tot // 1024, "KB"); return tot
def light_only(on, off, exposure, a_max=.92, gain=1.0):
    """the difference between two renders as a sprite: laid over the darker picture it gives back (nearly) the brighter one"""
    tone = lambda a: (lambda y: np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-6) ** (1 / 2.4) - .055))(film(a[..., :3] / np.maximum(a[..., 3:4], 1e-3) * exposure))
    A, B = tone(on), tone(off); d = np.clip(A - B, 0, 1) * gain; al = np.clip(d.max(2, keepdims=True) / np.clip(1 - B.min(2, keepdims=True) * .6, .2, 1), 0, a_max)
    col = np.clip(B + d / np.maximum(al, 1e-3), 0, 1); al = al * np.clip(on[..., 3:4], 0, 1); al[al < .008] = 0; return (np.concatenate([col, al], 2) * 255 + .5).astype(np.uint8)
def image_tex(n, path, x0, y0, w, h, colour=False):
    """read a painted mask by position on the map"""
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = "sRGB" if colour else "Non-Color"; v = n("ShaderNodeVectorMath", {"operation": "MULTIPLY_ADD"}, i0=n.pos(), i1=(1 / w, 1 / h, 0), i2=(-x0 / w, -y0 / h, 0)).outputs[0]
    return n("ShaderNodeTexImage", {"image": im, "extension": "EXTEND", "interpolation": "Cubic"}, Vector=v)
