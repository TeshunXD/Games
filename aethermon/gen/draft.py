"""Stand-ins for `build.py --draft`: creatures and move effects that are not in gen/mons yet. A finished build uses nothing from here."""
import math
import art_ui as Ui

def box(name, w, h, ax, ay): return Ui.svg(w, h, '<rect x="1" y="1" width="%d" height="%d" rx="12" fill="#5a6a72" stroke="#ddd" stroke-width="2"/>' % (w - 2, h - 2) + Ui.text(name.replace("_", " "), w / 2, h / 2 + 5, min(16, w / 9), "#fff", 1)), w, h, ax, ay
FX = {"hit": "#fff", "nature": "#8fcf4a", "fire": "#ff8a3a", "water": "#5ab4f0", "up": "#ffd35a", "down": "#8a7ad0"}
def fx(name, i): c = FX.get(name, "#fff"); r = 14 + i * 9; return Ui.svg(140, 140, "".join('<circle cx="%.0f" cy="%.0f" r="%.1f" fill="%s" opacity="%.2f"/>' % (70 + r * math.cos(a * 1.0472), 70 + r * math.sin(a * 1.0472), 11 - i * 1.4, c, 1 - i * .13) for a in range(6))), 140, 140, 70, 70
