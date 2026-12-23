"""Cold Block project generator.   usage: python3 build.py [out.sb3]   (default ../builds/<FILE>.sb3)

Reuses the block DSL from the repo's gen/lib.py. Menu logic lives in game_menu.py, pictures in art_tiles.py,
chrome in art_ui.py, sub-screens in art_pages.py, all wording in world.py. The intro is game_intro.py + art_intro.py + station.py."""
import json, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True                       # no __pycache__ in the repo
sys.path[:0] = [*filter(None, os.environ.get("CB_ART", "").split(os.pathsep)), HERE, os.path.join(HERE, "..", "..", "grand_seas", "gen")]
import lib
from lib import *
import world as Wd

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "builds", Wd.FILE + ".sb3")
st = STAGE
sprites = []
def sprite(name, visible=False):
    t = Target(name); t.visible = visible; t.sounds = []; t.rotate = False; sprites.append(t); return t
st.sounds = []

exec(open(os.path.join(HERE, "game_menu.py"), encoding="utf-8").read())

# TurboWarp reads the stage size, frame rate and interpolation from this comment
cfg = {"framerate": 30, "runtimeOptions": {"maxClones": 240, "fencing": False}, "interpolation": True, "hq": True, "width": SCR_W, "height": SCR_H}
st.comments["twcfg"] = {"blockId": None, "x": -700, "y": 0, "width": 350, "height": 170, "minimized": False,
    "text": "Configuration for https://turbowarp.org/\nYou can move, resize, and minimize this comment, but don't edit it by hand. This comment can be deleted to remove the stored settings.\n" + json.dumps(cfg, separators=(",", ":")) + " // _twconfig_"}

flush_procs()
assets = {}
def target_json(t, layer):
    cs = []; ss = []
    for c in t.costumes:
        assets[c["md5"] + ".svg"] = c["data"]
        cs.append({"name": c["name"], "bitmapResolution": 1, "dataFormat": "svg", "assetId": c["md5"], "md5ext": c["md5"] + ".svg", "rotationCenterX": c["cx"], "rotationCenterY": c["cy"]})
    for name, data, rate, count in t.sounds:
        md5 = hashlib.md5(data).hexdigest(); assets[md5 + ".mp3"] = data
        ss.append({"name": name, "assetId": md5, "dataFormat": "mp3", "format": "", "rate": rate, "sampleCount": count, "md5ext": md5 + ".mp3"})
    j = {"isStage": t.stage, "name": t.name, "variables": {vid: [n, v] for n, (vid, v) in t.vars.items()}, "lists": {lid: [n, v] for n, (lid, v) in t.lists.items()},
         "broadcasts": {}, "blocks": t.blocks, "comments": t.comments, "currentCostume": 0, "costumes": cs, "sounds": ss, "volume": 100, "layerOrder": layer}
    if t.stage: j.update({"tempo": 60, "videoTransparency": 50, "videoState": "off", "textToSpeechLanguage": None})
    else: j.update({"visible": t.visible, "x": 0, "y": 0, "size": 100, "direction": 90, "draggable": False, "rotationStyle": "all around" if t.rotate else "don't rotate"})
    return j
targets = [target_json(st, 0)] + [target_json(t, i + 1) for i, t in enumerate(sprites)]
targets[0]["broadcasts"] = {"b_" + m.replace(" ", "_"): m for m in sorted(BROADCASTS)}
proj = {"targets": targets, "monitors": [], "extensions": [], "meta": {"semver": "3.0.0", "vm": "0.2.0", "agent": "Cold Block generator"}}
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("project.json", json.dumps(proj))
    for k, v in assets.items(): z.writestr(k, v)
print("ok", len(assets), "assets", sum(len(t.blocks) for t in [st] + sprites), "blocks", "%.0f KB" % (os.path.getsize(OUT) / 1024))
