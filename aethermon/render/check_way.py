"""Is Route 1 one way through? Floods the walkable ground from the bridge, with and without the far west bend closed."""
from nature import *
yy, xx = np.arange(GH)[:, None] / Q - PAD, np.arange(GW)[None] / Q - PAD
x0, x1, by, w = L.BRIDGE; deck = (xx > x0 - .3) & (xx < x1 + .3) & (abs(yy - by) < w / 2 - .2)
def reach(close):
    ok = ((F["v"] > .35) & (F["m"] < -.35) & (F["r"] < -.25)) | deck
    ok &= ~((xx < 32) & (abs(yy - 42) < 1)) if close else True
    lab, _ = ndi.label(ok); c = lambda x, y: lab[int((y + PAD) * Q), int((x + PAD) * Q)]; return c(100, 35) > 0 and c(100, 35) == c(66, 74)
a, b = reach(False), reach(True); print("town to gate:", a, "| with the west bend closed:", b); sys.exit(0 if a and not b else 1)
