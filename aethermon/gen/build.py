"""Aethermon project generator.   usage: python3 build.py [--draft] [out.sb3]   (default ../builds/Aethermon.sb3)

timeline.py holds the times, art_ui.py draws the text and the menu, words.py holds everything that is said, the game_*.py files are the game. The other pictures and the sounds come from gen/art,
gen/world, gen/people, gen/mons and gen/audio through their index.json. --draft puts a labelled stand-in where one of them is missing; without it the build stops and names them.
The block DSL is the repo's own (grand_seas/gen/lib.py, cold_block/gen/pyblocks.py)."""
import array, base64, hashlib, io, json, math, os, re, struct, sys, wave, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
sys.dont_write_bytecode = True                           # no __pycache__ in the repo
sys.path[:0] = [HERE]; sys.path += [os.path.join(ROOT, "grand_seas", "gen"), os.path.join(ROOT, "cold_block", "gen")]
import lib
from lib import *
import pyblocks as Pb, kit, timeline as Tl, art_ui as Ui

DRAFT = "--draft" in sys.argv; args = [a for a in sys.argv[1:] if a != "--draft"]
OUT = args[0] if args else os.path.join(HERE, "..", "builds", "Aethermon.sb3")
LS_URL = "https://extensions.turbowarp.org/local-storage.js"
missing = []; st = STAGE; st.sounds = []; st.rotate = False
st.costume("black", svg(SCR_W, SCR_H, '<rect width="%d" height="%d" fill="#000"/>' % (SCR_W, SCR_H)), SCR_HW, SCR_HH)

# ================ pictures ================
def index(folder):
    p = os.path.join(HERE, folder, "index.json"); return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
PICS = {}                                                # name -> number of the costume
SIZES = {}                                               # name -> (w, h, ax, ay) in stage units
def add_pic(name, data, w, h, ax, ay, fmt="svg", res=1):
    assert name not in PICS, name
    gm.costumes.append(dict(name=name, data=data, md5=hashlib.md5(data).hexdigest(), cx=ax, cy=ay, fmt=fmt, res=res)); PICS[name] = len(gm.costumes); SIZES[name] = (w, h, ax, ay)
def draw_pic(name, pic): s, w, h, ax, ay = pic; add_pic(name, s.encode(), w, h, ax, ay)
def stand_in(name, w, h):
    return Ui.svg(w, h, '<rect x="1" y="1" width="%d" height="%d" fill="none" stroke="#777" stroke-width="2"/>' % (w - 2, h - 2) + Ui.text(name.replace("logo", "AETHERMON"), w / 2, h / 2 + 8, 24, "#999", 1)), w, h, w / 2, h / 2
def png_size(data): return struct.unpack(">II", data[16:24])
def art(folder, name, w=0, h=0, base="art"):
    """a finished picture. It sits inside an SVG because TurboWarp scales plain bitmap costumes with hard pixels"""
    where = os.path.join(base, folder); e = index(where).get(name); path = e and os.path.join(HERE, where, e["file"])
    if not e or not os.path.exists(path): missing.append("gen/%s: %s" % (where, name)); return draw_pic(name, stand_in(name, w, h))
    data = open(path, "rb").read(); ext = path.rsplit(".", 1)[1].lower(); w, h = e["w"], e["h"]
    if ext == "svg": return add_pic(name, kit.css_transforms(data.decode()).encode(), w, h, e["ax"], e["ay"])
    W, H = math.ceil(w), math.ceil(h)
    add_pic(name, Ui.svg(W, H, '<image width="%g" height="%g" preserveAspectRatio="none" xlink:href="data:image/%s;base64,%s"/>' % (w, h, ext.replace("jpg", "jpeg"), base64.b64encode(data).decode())).encode(), w, h, e["ax"], e["ay"])

# ================ sounds ================
def sound_info(path):
    """rate and length in samples, from the first frame of an MP3 or the header of a WAV"""
    data = open(path, "rb").read()
    if path.endswith(".wav"): w = wave.open(io.BytesIO(data)); return data, w.getframerate(), w.getnframes()
    i = 10 + sum((data[6 + k] & 127) << (21 - 7 * k) for k in range(4)) if data[:3] == b"ID3" else 0
    while not (data[i] == 0xFF and data[i + 1] & 0xE0 == 0xE0): i += 1
    ver = data[i + 1] >> 3 & 3; rate = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}[ver][data[i + 2] >> 2 & 3]
    return data, rate, None
def louder(data, gain):
    """a 16-bit WAV with every sample multiplied; Scratch itself can only turn a sound down"""
    w = wave.open(io.BytesIO(data)); a = array.array("h", w.readframes(w.getnframes())); out = io.BytesIO(); o = wave.open(out, "wb"); o.setparams(w.getparams())
    assert max(map(abs, a)) * gain < 32767; o.writeframes(array.array("h", [round(v * gain) for v in a]).tobytes()); o.close(); return out.getvalue()
def add_sound(t, name, seconds=None, gain=1):
    e = index("audio").get(name, {}); path = os.path.join(HERE, "audio", e.get("file", name + ".mp3")); seconds = seconds or e.get("seconds")
    if not seconds or not os.path.exists(path):
        missing.append("gen/audio: " + name); data = io.BytesIO(); w = wave.open(data, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 80); w.close(); data, rate, n, path = data.getvalue(), 8000, 80, ".wav"
    else: data, rate, n = sound_info(path)
    if gain != 1: data = louder(data, gain)
    t.sounds.append((name, data, rate, n or round(seconds * rate), path.rsplit(".", 1)[1]))

gm = Target("Game"); gm.visible = False; gm.sounds = []; gm.rotate = True
PARTS_OF_GAME = ["core", "opening", "menu", "world", "battle", "scenes", "panels", "run"]      # in this order: a name must be there before it is used
for f in PARTS_OF_GAME: exec(compile(open(os.path.join(HERE, "game_%s.py" % f), encoding="utf-8").read(), "game_%s.py" % f, "exec"))

if missing and not DRAFT: sys.exit("The build stops: %d things are missing (use --draft for stand-ins)\n  " % len(missing) + "\n  ".join(missing))

# TurboWarp reads the stage size, frame rate and pen quality from this comment
cfg = {"framerate": 60, "runtimeOptions": {"maxClones": 0, "miscLimits": False, "fencing": False}, "interpolation": False, "hq": True, "width": SCR_W, "height": SCR_H}
st.comments["twcfg"] = {"blockId": None, "x": 0, "y": 0, "width": 350, "height": 170, "minimized": False,
    "text": "Configuration for https://turbowarp.org/\nYou can move, resize, and minimize this comment, but don't edit it by hand. This comment can be deleted to remove the stored settings.\n" + json.dumps(cfg, separators=(",", ":")) + " // _twconfig_"}

flush_procs()
assets = {}
def target_json(t, layer):
    cs = []; ss = []
    for c in t.costumes:
        fmt = c.get("fmt", "svg"); f = c["md5"] + "." + fmt; assets[f] = c["data"]
        cs.append({"name": c["name"], "bitmapResolution": c.get("res", 1), "dataFormat": fmt, "assetId": c["md5"], "md5ext": f, "rotationCenterX": c["cx"], "rotationCenterY": c["cy"]})
    for name, data, rate, n, ext in t.sounds:
        md5 = hashlib.md5(data).hexdigest(); assets[md5 + "." + ext] = data
        ss.append({"name": name, "assetId": md5, "dataFormat": ext, "format": "", "rate": rate, "sampleCount": n, "md5ext": md5 + "." + ext})
    j = {"isStage": t.stage, "name": t.name, "variables": {vid: [n, v] for n, (vid, v) in t.vars.items()}, "lists": {lid: [n, v] for n, (lid, v) in t.lists.items()},
         "broadcasts": {}, "blocks": t.blocks, "comments": t.comments, "currentCostume": 0, "costumes": cs, "sounds": ss, "volume": 100, "layerOrder": layer}
    if t.stage: j.update({"tempo": 60, "videoTransparency": 50, "videoState": "off", "textToSpeechLanguage": None})
    else: j.update({"visible": t.visible, "x": 0, "y": 0, "size": 100, "direction": 90, "draggable": False, "rotationStyle": "all around"})
    return j
proj = {"targets": [target_json(t, i) for i, t in enumerate([st, gm, *airs])], "monitors": [], "extensions": ["pen", "localstorage"], "extensionURLs": {"localstorage": LS_URL}, "meta": {"semver": "3.0.0", "vm": "0.2.0", "agent": "Aethermon generator"}}
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("project.json", json.dumps(proj))
    for k, v in assets.items(): z.writestr(k, v)
decoded = sum(png_size(c["data"])[0] * png_size(c["data"])[1] * 4 if c.get("fmt") == "png" else SIZES[c["name"]][0] * SIZES[c["name"]][1] * 4 for c in gm.costumes) / 1e6
print("ok", len(assets), "assets", sum(len(t.blocks) for t in [st, gm, *airs]), "blocks", "%.0f KB" % (os.path.getsize(OUT) / 1024), "pictures decoded at 960x540: %.1f MB" % decoded)
if missing: print("DRAFT, stand-ins for:", ", ".join(missing))
