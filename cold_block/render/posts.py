"""Cuts the lamp posts and their arms out of the finished deck picture, so the game can lay them over a person who walks behind them.
Run: python render/posts.py   (needs only Pillow and numpy; run it again whenever export_map.py has written new deck pictures)"""
import json, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "gen"))
import station as St
MAP = os.path.join(HERE, "..", "gen", "map"); C = math.cos(math.radians(St.LEAN)); P = 2 * St.PPM; Q = P * C                     # picture pixels per metre, across and up
FOOT, TOP, THICK = 0.06, 1.84, 0.60                              # metres up the picture: the foot, a place under the lamp head, where the post ends and the thinner arm begins
index = json.load(open(os.path.join(MAP, "index.json")))
def deck():
    x0, x1, y0, y1 = St.DECK; im = Image.new("RGB", (round((x1 - x0) * P), round((y1 - y0) * Q)))
    for n in [k for k in index if k.startswith("deck_")]:
        w, h, x, y = index[n]; t = Image.open(os.path.join(MAP, n + ".webp")).convert("RGB"); im.paste(t, (round((x - x0) * P - w), round((y1 - y) * Q - h)))
    return im
im = deck(); x0, _, _, y1 = St.DECK
for i, x in enumerate([l[0] for l in St.LAMPS if l[5] != "c"], 1):
    a, b = math.floor((x - .09 - x0) * P), math.ceil((x + .09 - x0) * P); c, d = round((y1 - TOP) * Q), round((y1 - FOOT) * Q); part = np.asarray(im.crop((a, c, b, d))).astype(np.uint8)
    yy, xx = np.mgrid[0:d - c, 0:b - a]; off = np.abs((xx + .5 + a) / P + x0 - x) * P; up = y1 - (yy + .5 + c) / Q
    alpha = np.clip(np.where(up < THICK, .053, .035) * P - off + .5, 0, 1)
    name = "post_%d" % i; Image.fromarray(np.dstack([part, (alpha * 255).astype(np.uint8)]), "RGBA").save(os.path.join(MAP, name + ".webp"), "WEBP", quality=90, method=6)
    index[name] = [(b - a) / 2, (d - c) / 2, round(x0 + (a + b) / 2 / P, 4), round(y1 - (c + d) / 2 / Q, 4)]; print(name, index[name])
json.dump(index, open(os.path.join(MAP, "index.json"), "w"), indent=0)
