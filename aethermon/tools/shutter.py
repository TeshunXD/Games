#!/usr/bin/env python3
"""Loading shutters: one sheet of folded slate, cut in two along the middle of the screen.

    python3 tools/shutter.py [--out DIR]

The sheet is modelled as a height field (an uneven herringbone fold, worn creases, the grain of the
stone, a flat rail along the cut) and then lit: a wide lamp from the upper left with traced soft
shadows, sky light with traced occlusion, and a faint light in the gap that picks out both rails. Needs numpy, numba, Pillow. Same seed, same pictures.
"""
import argparse, json, os
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np
from numba import njit, prange
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "gen/art/shutter"
SEED = 20
W, H, K = 960, 540, 2            # stage units, and pixels per unit


def steps(rng, lo, hi, first, last):
    """Uneven fold lines between first and last."""
    e = [first]
    while e[-1] < last: e.append(e[-1] + rng.uniform(lo, hi))
    return np.array(e)


def zigzag(e, t):
    """0 at even fold lines, 1 at odd ones, straight in between."""
    return np.interp(t, e, np.arange(len(e)) % 2)


def wall(rng):
    """Height of the wall in units, plus a tone for each facet."""
    pad = 40
    x = (np.arange((W + 2 * pad) * K) + .5) / K - pad
    y = (np.arange((H + 2 * pad) * K) + .5) / K - pad
    X, Y = np.meshgrid(x, y)
    # a sheet folded in a herringbone: long folds that zigzag from column to column
    cols = steps(rng, 78, 150, -140, W + 200)
    rows = steps(rng, 44, 96, -190, H + 200)
    lean = X + .10 * Y
    U = Y + 46 * zigzag(cols, lean)
    V = X
    h = 13.0 * zigzag(rows, U)
    ci = np.searchsorted(cols, lean.ravel()).reshape(X.shape); ri = np.searchsorted(rows, U.ravel()).reshape(X.shape)
    tone = rng.uniform(.93, 1.07, (len(rows) + 2, len(cols) + 2))[ri, ci]
    # every facet is split a little off its neighbours, as slate does along the bed
    h += rng.uniform(-.4, .4, (len(rows) + 2, len(cols) + 2))[ri, ci]
    # worn folds
    for _ in range(3):
        for ax in (0, 1):
            h = (np.roll(h, 1, ax) + 2 * h + np.roll(h, -1, ax)) / 4
    # the grain of the stone: long, faint, along the bed
    for sx, sy, amp in ((60, 9, .09), (18, 3.4, .06), (5, 1.8, .03)):
        gy, gx = int((H + 200) / sy) + 4, int((W + 200) / sx) + 4
        n = rng.standard_normal((gy, gx))
        a = (U + 190) / sy % (gy - 1); b = (X + pad) / sx
        j, i = a.astype(int), b.astype(int); fy, fx = a - j, b - i
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        h += amp * ((n[j, i] * (1 - fx) + n[j, i + 1] * fx) * (1 - fy) + (n[j + 1, i] * (1 - fx) + n[j + 1, i + 1] * fx) * fy)
    # the cut across the middle: flat, with a clean chamfer on both sides
    e = np.abs(Y - H / 2)
    lip = np.clip(1 - e / 3.5, 0, 1)
    h = np.where(e < 7, h * np.clip((e - 5.8) / 1.2, 0, 1), h) + 9.5 * (e < 7) * np.clip((7 - e) / 1.2, 0, 1) - 2.5 * lip
    return h.astype(np.float32), tone.astype(np.float32), pad * K


@njit(parallel=True, fastmath=True, cache=True)
def trace(h, K, dirs, steps, out):
    """Share of the given directions (dx, dy, rise) that each point sees past the relief."""
    H, W = h.shape
    for y in prange(H):
        for x in range(W):
            s = 0.
            for q in range(dirs.shape[0]):
                dx, dy, up, w = dirs[q]
                z0 = h[y, x] + .05
                hit = 0.; d = 1.2
                for _ in range(steps):
                    i = int(x + dx * d + .5); j = int(y + dy * d + .5)
                    if i < 0 or j < 0 or i >= W or j >= H: break
                    over = h[j, i] - (z0 + up * d / K)
                    if over > 0: hit = 1.; break
                    d *= 1.16
                s += w * (1. - hit)
            out[y, x] = s


def render():
    rng = np.random.default_rng(SEED)
    h, tone, pad = wall(rng)
    gy, gx = np.gradient(h, 1 / K)
    n = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    N = (-gx * n, -gy * n, n)
    dot = lambda a: np.clip(N[0] * a[0] + N[1] * a[1] + N[2] * a[2], 0, None)
    # wide lamp, upper left, low over the wall
    lit = np.zeros_like(h); a0, e0 = np.radians(-122), np.radians(24)
    ds = []
    for _ in range(20):
        a, e = a0 + rng.normal(0, .16), e0 + rng.normal(0, .07)
        ds.append((np.cos(a), np.sin(a), np.tan(max(e, .15)), 1 / 20))
    trace(h, K, np.array(ds, np.float32), 34, lit)
    key = lit * dot((np.cos(a0) * np.cos(e0), np.sin(a0) * np.cos(e0), np.sin(e0)))
    sky = np.zeros_like(h)
    ds = [(np.cos(a), np.sin(a), np.tan(e), 1 / 32) for i in range(16) for a in [i * np.pi / 8 + .1] for e in (.12, .5)]
    trace(h, K, np.array(ds, np.float32), 26, sky)
    # stone: diffuse, with a very dull sheen
    hv = np.array((np.cos(a0) * np.cos(e0), np.sin(a0) * np.cos(e0), np.sin(e0) + 1)); hv /= np.linalg.norm(hv)
    L = tone * (.0085 * sky ** 1.6 * (.6 + .4 * N[2]) + .0215 * key) + .006 * lit * dot(hv) ** 24
    # light in the gap: only the two chamfers face it
    y = (np.arange(h.shape[0]) + .5 - pad) / K - H / 2
    edge = np.clip(1 - np.abs(y) / 3.5, 0, 1)[:, None] ** .6
    L = L * (1 - .85 * edge) + .029 * edge
    L = L[pad:-pad, pad:-pad]
    v = np.clip(L, 0, 1) ** (1 / 2.2)
    rgb = v[..., None] * np.array([1.0, 1.0, 1.045])        # charcoal, a breath of blue
    return np.clip(rgb * 255 + rng.uniform(-.5, .5, v.shape)[..., None] + .5, 0, 255).astype(np.uint8)


def main():
    p = argparse.ArgumentParser(); p.add_argument("--out", type=Path, default=OUT)
    out = p.parse_args().out; out.mkdir(parents=True, exist_ok=True)
    im = render()
    print("average brightness %.1f%%" % (im.mean() / 2.55))
    index = {}
    for name, part in (("shutter_top", im[:H * K // 2]), ("shutter_bottom", im[H * K // 2:])):
        Image.fromarray(part, "RGB").save(out / f"{name}.png", optimize=True)
        index[name] = {"file": f"{name}.png", "w": W, "h": H // 2, "ax": W // 2, "ay": H // 4}
    (out / "index.json").write_text(json.dumps(index, indent=1) + "\n")


if __name__ == "__main__":
    main()
