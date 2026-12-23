"""Turns a font file into gen/art/ui/font.json: outlines, advance widths and kerning of the characters the game draws.

Only needed to change the typeface.   pip install fonttools brotli uharfbuzz; python3 make_font.py nunito-sans-800.ttf"""
import io, json, os, sys
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -_.':,?!/%+()\u201c\u201d\u2026"
font = TTFont(sys.argv[1]); font.flavor = None
raw = io.BytesIO(); font.save(raw)
shaper = hb.Font(hb.Face(raw.getvalue())); glyphs = font.getGlyphSet(); cmap = font.getBestCmap()

def width(text):
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties()
    hb.shape(shaper, b, {"kern": True, "liga": False}); return sum(p.x_advance for p in b.glyph_positions)
out = {"name": font["name"].getDebugName(4), "upm": font["head"].unitsPerEm, "glyphs": {}, "kern": {}}
for c in CHARS:
    pen = SVGPathPen(glyphs, ntos=lambda v: "%g" % round(v, 1)); glyphs[cmap[ord(c)]].draw(pen); out["glyphs"][c] = [width(c), pen.getCommands()]
for a in CHARS:
    for b in CHARS:
        k = width(a + b) - width(a) - width(b)
        if k: out["kern"][a + b] = k
json.dump(out, open(os.path.join(HERE, "art", "ui", "font.json"), "w"), separators=(",", ":"))
print(out["name"], len(out["glyphs"]), "characters", len(out["kern"]), "pairs", "cap", font["OS/2"].sCapHeight, "x", font["OS/2"].sxHeight, "upm", out["upm"])
