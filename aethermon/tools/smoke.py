#!/usr/bin/env python3
"""Smoke bursts for the title screen: a real 3D fluid simulation, lit from inside.

    python3 tools/smoke.py                 # all four bursts, full quality (about 45 min on 2 threads)
    python3 tools/smoke.py --only red_a --scale 0.5 --out DIR     # quick look at one burst
    python3 tools/smoke.py --render-only   # new light and colour on the volumes cached in --work

Solver: incompressible flow on a staggered (MAC) grid. MacCormack advection, buoyancy from
heat, vorticity confinement, gas expansion in the hot core, exact pressure solve by sine
transform with open sides. Renderer: marches the light from lamps inside the plume through
the smoke, then marches the camera rays, with a different absorption for each colour channel,
so shaded smoke shifts in hue instead of only getting darker.

Needs: numpy, scipy, numba, Pillow. Same seed, same pictures.
"""
import argparse, json, os, tempfile, time
from pathlib import Path

THREADS = 2
os.environ.setdefault("NUMBA_NUM_THREADS", str(THREADS))
os.environ.setdefault("OMP_NUM_THREADS", str(THREADS))
import numpy as np
from numba import njit, prange
from scipy.fft import dstn, idstn
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "gen/art/smoke"

# Simulated box in stage units. The frame is x -480..480, y 0..540 (0 = bottom of the screen).
X0, X1, Y0, Y1, Z0, Z1 = -480.0, 480.0, -72.0, 552.0, -144.0, 144.0
FULL = 400                       # cells across at scale 1 (2.4 units a cell)
PW, PH = 480, 270                # stored picture, shown at 960x540


# ------------------------------------------------------------------ solver
@njit(inline="always")
def tri(a, z, y, x):
    nz, ny, nx = a.shape
    x = min(max(x, 0.0), nx - 1.001); y = min(max(y, 0.0), ny - 1.001); z = min(max(z, 0.0), nz - 1.001)
    i = int(x); j = int(y); k = int(z)
    fx = x - i; fy = y - j; fz = z - k
    c00 = a[k, j, i] * (1 - fx) + a[k, j, i + 1] * fx
    c01 = a[k, j + 1, i] * (1 - fx) + a[k, j + 1, i + 1] * fx
    c10 = a[k + 1, j, i] * (1 - fx) + a[k + 1, j, i + 1] * fx
    c11 = a[k + 1, j + 1, i] * (1 - fx) + a[k + 1, j + 1, i + 1] * fx
    return (c00 * (1 - fy) + c01 * fy) * (1 - fz) + (c10 * (1 - fy) + c11 * fy) * fz


@njit(inline="always")
def vel(u, v, w, z, y, x):
    """Velocity at a point given in cell-centre index space."""
    return tri(u, z, y, x + 0.5), tri(v, z, y + 0.5, x), tri(w, z + 0.5, y, x)


@njit(parallel=True, fastmath=True, cache=True)
def trace(a, u, v, w, dt, oz, oy, ox, out):
    """Semi-Lagrangian step (midpoint). oz/oy/ox: where the samples of `a` sit in the cell."""
    nz, ny, nx = a.shape
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                x = i - ox; y = j - oy; z = k - oz
                a1, b1, c1 = vel(u, v, w, z, y, x)
                a1, b1, c1 = vel(u, v, w, z - .5 * dt * c1, y - .5 * dt * b1, x - .5 * dt * a1)
                out[k, j, i] = tri(a, z - dt * c1 + oz, y - dt * b1 + oy, x - dt * a1 + ox)


@njit(parallel=True, fastmath=True, cache=True)
def correct(a, fwd, back, u, v, w, dt, oz, oy, ox, out):
    """MacCormack correction, limited to the values the forward step read."""
    nz, ny, nx = a.shape
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                x = i - ox; y = j - oy; z = k - oz
                a1, b1, c1 = vel(u, v, w, z, y, x)
                a1, b1, c1 = vel(u, v, w, z - .5 * dt * c1, y - .5 * dt * b1, x - .5 * dt * a1)
                px = min(max(x - dt * a1 + ox, 0.), nx - 1.001)
                py = min(max(y - dt * b1 + oy, 0.), ny - 1.001)
                pz = min(max(z - dt * c1 + oz, 0.), nz - 1.001)
                ii = int(px); jj = int(py); kk = int(pz)
                lo = 1e30; hi = -1e30
                for dk in range(2):
                    for dj in range(2):
                        for di in range(2):
                            q = a[kk + dk, jj + dj, ii + di]
                            lo = min(lo, q); hi = max(hi, q)
                out[k, j, i] = min(max(fwd[k, j, i] + .5 * (a[k, j, i] - back[k, j, i]), lo), hi)


def advect(a, u, v, w, dt, off):
    f = np.empty_like(a); b = np.empty_like(a); o = np.empty_like(a)
    trace(a, u, v, w, dt, *off, f)
    trace(f, u, v, w, -dt, *off, b)
    correct(a, f, b, u, v, w, dt, *off, o)
    return o


@njit(parallel=True, fastmath=True, cache=True)
def forces(u, v, w, T, D, dt, buoy, weight, conf):
    """Buoyancy plus vorticity confinement, in cell units."""
    nz, ny, nx = T.shape
    wx = np.zeros((nz, ny, nx), np.float32); wy = np.zeros_like(wx); wz = np.zeros_like(wx); m = np.zeros_like(wx)
    for k in prange(1, nz - 1):
        for j in range(1, ny - 1):
            for i in range(1, nx - 1):
                dwdy = .25 * (w[k, j+1, i] + w[k+1, j+1, i] - w[k, j-1, i] - w[k+1, j-1, i])
                dvdz = .25 * (v[k+1, j, i] + v[k+1, j+1, i] - v[k-1, j, i] - v[k-1, j+1, i])
                dudz = .25 * (u[k+1, j, i] + u[k+1, j, i+1] - u[k-1, j, i] - u[k-1, j, i+1])
                dwdx = .25 * (w[k, j, i+1] + w[k+1, j, i+1] - w[k, j, i-1] - w[k+1, j, i-1])
                dvdx = .25 * (v[k, j, i+1] + v[k, j+1, i+1] - v[k, j, i-1] - v[k, j+1, i-1])
                dudy = .25 * (u[k, j+1, i] + u[k, j+1, i+1] - u[k, j-1, i] - u[k, j-1, i+1])
                a = dwdy - dvdz; b = dudz - dwdx; c = dvdx - dudy
                wx[k, j, i] = a; wy[k, j, i] = b; wz[k, j, i] = c
                m[k, j, i] = np.sqrt(a*a + b*b + c*c)
    fx = np.zeros_like(wx); fy = np.zeros_like(wx); fz = np.zeros_like(wx)
    for k in prange(2, nz - 2):
        for j in range(2, ny - 2):
            for i in range(2, nx - 2):
                gx = m[k, j, i+1] - m[k, j, i-1]; gy = m[k, j+1, i] - m[k, j-1, i]; gz = m[k+1, j, i] - m[k-1, j, i]
                l = 1. / (np.sqrt(gx*gx + gy*gy + gz*gz) + 1e-5)
                gx *= l; gy *= l; gz *= l
                a = wx[k, j, i]; b = wy[k, j, i]; c = wz[k, j, i]
                fx[k, j, i] = conf * (gy * c - gz * b)
                fy[k, j, i] = conf * (gz * a - gx * c) + buoy * T[k, j, i] - weight * D[k, j, i]
                fz[k, j, i] = conf * (gx * b - gy * a)
    for k in prange(1, nz):
        for j in range(1, ny):
            for i in range(1, nx):
                u[k, j, i] += .5 * dt * (fx[k, j, i] + fx[k, j, i-1])
                v[k, j, i] += .5 * dt * (fy[k, j, i] + fy[k, j-1, i])
                w[k, j, i] += .5 * dt * (fz[k, j, i] + fz[k-1, j, i])


def project(u, v, w, grow):
    """Make the flow divergence-free except for `grow` (gas expansion). Open box: p = 0 outside."""
    rhs = (u[:, :, 1:] - u[:, :, :-1]) + (v[:, 1:] - v[:, :-1]) + (w[1:] - w[:-1]) - grow
    nz, ny, nx = rhs.shape
    lam = [2 * np.cos(np.pi * np.arange(1, n + 1, dtype=np.float32) / n) - 2 for n in (nz, ny, nx)]
    h = dstn(rhs, type=2, workers=THREADS, overwrite_x=True)
    h /= lam[0][:, None, None] + lam[1][None, :, None] + lam[2][None, None, :]
    p = idstn(h, type=2, workers=THREADS, overwrite_x=True)
    u[:, :, 1:-1] -= p[:, :, 1:] - p[:, :, :-1]
    v[:, 1:-1] -= p[:, 1:] - p[:, :-1]
    w[1:-1] -= p[1:] - p[:-1]
    u[:, :, 0] -= 2 * p[:, :, 0]; u[:, :, -1] += 2 * p[:, :, -1]
    v[:, 0] -= 2 * p[:, 0]; v[:, -1] += 2 * p[:, -1]
    w[0] -= 2 * p[0]; w[-1] += 2 * p[-1]


@njit(inline="always")
def lattice(tab, z, y, x):
    n = tab.shape[0]
    i = int(np.floor(x)); j = int(np.floor(y)); k = int(np.floor(z))
    fx = x - i; fy = y - j; fz = z - k
    fx = fx*fx*(3-2*fx); fy = fy*fy*(3-2*fy); fz = fz*fz*(3-2*fz)
    i %= n; j %= n; k %= n
    i1 = (i+1) % n; j1 = (j+1) % n; k1 = (k+1) % n
    a = (tab[k,j,i]*(1-fx)+tab[k,j,i1]*fx)*(1-fy)+(tab[k,j1,i]*(1-fx)+tab[k,j1,i1]*fx)*fy
    b = (tab[k1,j,i]*(1-fx)+tab[k1,j,i1]*fx)*(1-fy)+(tab[k1,j1,i]*(1-fx)+tab[k1,j1,i1]*fx)*fy
    return a*(1-fz)+b*fz


@njit(parallel=True, fastmath=True, cache=True)
def inject(u, v, w, T, D, G, tab, h, x0, y0, z0, jet, power, t):
    """Blow one ragged jet of hot smoke into the box. jet: x y z  dx dy dz  radius speed heat smoke growth."""
    nz, ny, nx = T.shape
    jx, jy, jz, dx, dy, dz, r, sp, heat, smoke, growth = jet
    for k in prange(1, nz - 1):
        z = z0 + (k + .5) * h
        if abs(z - jz) > 1.6 * r: continue
        for j in range(1, ny - 1):
            y = y0 + (j + .5) * h
            if abs(y - jy) > 1.6 * r: continue
            for i in range(1, nx - 1):
                x = x0 + (i + .5) * h
                n = .65 * lattice(tab, z / (r*.55) + 7*t, y / (r*.55), x / (r*.55) - 3*t) + .35 * lattice(tab, z / (r*.2), y / (r*.2) - 9*t, x / (r*.2) + 11.)
                d = np.sqrt((x-jx)**2 + (y-jy)**2*1.7 + (z-jz)**2) / r + .75 * n
                if d >= 1.: continue
                s = min(1., (1. - d) * 3.) * power
                kick = 1. + .9 * n
                sx = lattice(tab, z / (r*.4) + 5., y / (r*.4) - 23*t, x / (r*.4) + 17.) * .8
                sz = lattice(tab, z / (r*.4) + 9., y / (r*.4) - 19*t, x / (r*.4) + 3.) * .8
                u[k, j, i] += ((dx * kick + sx) * sp - u[k, j, i]) * .5 * s
                v[k, j, i] += (dy * kick * sp - v[k, j, i]) * .5 * s
                w[k, j, i] += ((dz * kick + sz) * sp - w[k, j, i]) * .5 * s
                T[k, j, i] += (heat * max(.15, .8 + 1.1 * n) - T[k, j, i]) * .6 * s
                D[k, j, i] += (smoke * max(.08, .85 - 1.5 * n) - D[k, j, i]) * .6 * s
                G[k, j, i] = max(G[k, j, i], growth * s)


def simulate(b, scale, work):
    nx = int(round(FULL * scale / 8)) * 8
    h = (X1 - X0) / nx
    ny = int(round((Y1 - Y0) / h)); nz = int(round((Z1 - Z0) / h))
    rng = np.random.default_rng(b["seed"])
    tab = rng.uniform(-1, 1, (32, 32, 32)).astype(np.float32)
    f = lambda *s: np.zeros(s, np.float32)
    u, v, w = f(nz, ny, nx + 1), f(nz, ny + 1, nx), f(nz + 1, ny, nx)
    T, D = f(nz, ny, nx), f(nz, ny, nx)
    # still air is never quite still: a faint random stir, made divergence-free, breaks the symmetry
    from scipy.ndimage import gaussian_filter
    for q in (u, v, w):
        g = np.zeros(q.shape, np.float32)
        for size, amp in ((110, 1.0), (45, .8), (20, .5)):
            c = rng.standard_normal([max(2, int(np.ceil(s * h / size)) + 3) for s in q.shape]).astype(np.float32)
            zz, yy, xx = [np.arange(s, dtype=np.float32) * h / size for s in q.shape]
            g += amp * up(c, zz, yy, xx)
        q += b["stir"] / h * g
    # fade everything out before it touches the sides or the top of the frame
    ax = lambda n, a: a + (np.arange(n) + .5) * h
    ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    wx = ss((480 - np.abs(ax(nx, X0))) / 110); wy = ss((552 - ax(ny, Y0)) / 90); wz = ss((144 - np.abs(ax(nz, Z0))) / 30)
    keep = (1 - .10 * (1 - wz[:, None, None] * wy[None, :, None] * wx[None, None, :])).astype(np.float32)
    dt = b["dt"]
    step = 0; t0 = time.time()
    for pic, n in enumerate(b["steps"]):
        for _ in range(n):
            G = np.zeros_like(T)
            tt = step * dt
            for start, stop, *jet in b["jets"]:
                if start <= step < stop:
                    power = min(1., (step - start + 1) / 3.) * min(1., (stop - step) / 6.)
                    j = np.array(jet, np.float64)
                    j[3:6] /= np.linalg.norm(j[3:6]); j[7] /= h
                    inject(u, v, w, T, D, G, tab, h, X0, Y0, Z0, tuple(j), power, tt)
            forces(u, v, w, T, D, dt, b["buoy"] / h, b["weight"] / h, b["conf"])
            project(u, v, w, G)
            un = advect(u, u, v, w, dt, (0., 0., .5))
            vn = advect(v, u, v, w, dt, (0., .5, 0.))
            wn = advect(w, u, v, w, dt, (.5, 0., 0.))
            T = advect(T, u, v, w, dt, (0., 0., 0.)); D = advect(D, u, v, w, dt, (0., 0., 0.))
            drag = b["drag"] ** dt
            u, v, w = un * drag, vn * drag, wn * drag
            T *= keep * b["cool"] ** dt; D *= keep * b["thin"] ** dt
            np.maximum(D - b["tear"] * dt * min(1., step / 30), 0, out=D)      # thin smoke evaporates first: ragged edges, wisps
            step += 1
        np.save(work / f"{b['name']}_{pic:02d}.npy", np.stack([D, T]).astype(np.float16))
        cfl = dt * max(np.abs(u).max(), np.abs(v).max())
        print(f"  {b['name']} picture {pic + 1}/{len(b['steps'])}  step {step}  cfl {cfl:.1f}  {time.time() - t0:.0f}s", flush=True)


@njit(cache=True)
def up(c, zz, yy, xx):
    o = np.empty((len(zz), len(yy), len(xx)), np.float32)
    for k in range(len(zz)):
        for j in range(len(yy)):
            for i in range(len(xx)):
                o[k, j, i] = lattice2(c, zz[k], yy[j], xx[i])
    return o


@njit(inline="always")
def lattice2(c, z, y, x):
    i = int(x); j = int(y); k = int(z)
    fx = x - i; fy = y - j; fz = z - k
    fx = fx*fx*(3-2*fx); fy = fy*fy*(3-2*fy); fz = fz*fz*(3-2*fz)
    return tri(c, k + fz, j + fy, i + fx)


# ------------------------------------------------------------------ light and camera
@njit(parallel=True, fastmath=True, cache=True)
def light(D, h, lamps, ext, out):
    """Optical depth from each lamp to each cell of a half-size grid -> colour of the light that arrives."""
    nz, ny, nx, _ = out.shape
    for k in prange(nz):
        for j in range(ny):
            for i in range(nx):
                r = 0.; g = 0.; b = 0.
                x = 2. * i + .5; y = 2. * j + .5; z = 2. * k + .5
                for q in range(lamps.shape[0]):
                    lx, ly, lz, cr, cg, cb, size = lamps[q]
                    ex = lx - x; ey = ly - y; ez = lz - z
                    L = np.sqrt(ex*ex + ey*ey + ez*ez) + 1e-3
                    n = max(4, int(L / 3.)); ds = L / n
                    tau = 0.
                    for s in range(n):
                        f = (s + .5) / n
                        tau += tri(D, z + ez*f, y + ey*f, x + ex*f)
                    tau *= ds * h
                    fall = 1. / (1. + (L * h / size) ** 2)
                    # single scattering plus two softer orders for the light that wanders through the smoke
                    r += cr * fall * (np.exp(-ext[0]*tau) + .16*np.exp(-.35*ext[0]*tau) + .05*np.exp(-.10*ext[0]*tau))
                    g += cg * fall * (np.exp(-ext[1]*tau) + .16*np.exp(-.35*ext[1]*tau) + .05*np.exp(-.10*ext[1]*tau))
                    b += cb * fall * (np.exp(-ext[2]*tau) + .16*np.exp(-.35*ext[2]*tau) + .05*np.exp(-.10*ext[2]*tau))
                out[k, j, i, 0] = r; out[k, j, i, 1] = g; out[k, j, i, 2] = b


@njit(parallel=True, fastmath=True, cache=True)
def camera(D, T, L0, L1, L2, h, x0, y0, z0, W, H, glow, view, dist, ss, out):
    """Perspective camera in front of the screen plane (z = 0), looking slightly up."""
    nz, ny, nx = D.shape
    zmax = nz * h / 2.
    n = nz
    for py in prange(H):
        for px in range(W):
            ar = 0.; ag = 0.; ab = 0.
            for sy in range(ss):
                for sx in range(ss):
                    X = (px + (sx + .5) / ss) * 960. / W - 480.
                    Y = 540. - (py + (sy + .5) / ss) * 540. / H
                    tr = 1.; tg = 1.; tb = 1.; r = 0.; g = 0.; b = 0.
                    for s in range(n):
                        z = zmax - (s + .5) * h
                        f = (dist - z) / dist
                        x = X * f; y = 170. + (Y - 170.) * f
                        gx = (x - x0) / h - .5; gy = (y - y0) / h - .5; gz = (z - z0) / h - .5
                        if gx < 0. or gx > nx - 1 or gy < 0. or gy > ny - 1: continue
                        d = tri(D, gz, gy, gx)
                        if d < 1e-3: continue
                        t = tri(T, gz, gy, gx)
                        e = d * h
                        q = max(0., t) ** 3
                        lx = (gx - .5) * .5; ly = (gy - .5) * .5; lz = (gz - .5) * .5
                        r += tr * e * (tri(L0, lz, ly, lx) + glow[0] * q)
                        g += tg * e * (tri(L1, lz, ly, lx) + glow[1] * q)
                        b += tb * e * (tri(L2, lz, ly, lx) + glow[2] * q)
                        tr *= np.exp(-view[0] * e); tg *= np.exp(-view[1] * e); tb *= np.exp(-view[2] * e)
                    ar += r; ag += g; ab += b
            out[py, px, 0] = ar / ss**2; out[py, px, 1] = ag / ss**2; out[py, px, 2] = ab / ss**2


def shade(b, pic, work, W=PW, H=PH, ss=2):
    D, T = np.load(work / f"{b['name']}_{pic:02d}.npy").astype(np.float32)
    D **= 1.7                                   # thin smoke lets more light through: wisps, not cut-outs
    nz, ny, nx = D.shape
    h = (X1 - X0) / nx
    # a lamp is a glowing volume, not a point: spread it over six points inside an ellipsoid
    spread = ((-.9, -.1, .3), (.8, .35, -.2), (-.3, .8, -.5), (.35, -.6, .6), (-.45, -.55, -.7), (.15, .2, .1))
    lamps = np.array([[(x + i * s * .7 - X0) / h - .5, (y + j * s * .45 - Y0) / h - .5, (z + k * s * .3 - Z0) / h - .5, *(q / 6 for q in c), s]
                      for x, y, z, c, s in b["lamps"] for i, j, k in spread], np.float32)
    ext = np.array(b["ext"], np.float32) * b["thick"]
    L = np.empty((nz // 2, ny // 2, nx // 2, 3), np.float32)
    light(D, h, lamps, ext, L)
    img = np.empty((H, W, 3), np.float32)
    L0, L1, L2 = (np.ascontiguousarray(L[..., c]) for c in range(3))
    camera(D * b["thick"], T, L0, L1, L2, h, X0, Y0, Z0, W, H,
           np.array(b["glow"], np.float32), np.array(b["view"], np.float32), 1100., ss, img)
    img *= b["gain"] * b["fade"][pic]
    # filmic shoulder on the brightness, so the core keeps its hue and its shape
    m = img.max(2, keepdims=True) + 1e-6
    img *= (1 - np.exp(-m)) / m
    # sides and top of the frame stay black
    x = (np.arange(W) + .5) / W * 960; y = (np.arange(H) + .5) / H * 540
    s = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    return img * (s(np.minimum(x, 960 - x) / 70)[None, :, None] * s(y / 50)[:, None, None])


def encode(img, path, rng):
    """Light on black -> colour with alpha. alpha = brightest channel, colour = the rest, so that
    colour x alpha gives back exactly the picture on black and no dark fringe can appear."""
    g = np.clip(img, 0, 1) ** (1 / 2.2)
    a = g.max(2)
    a8 = np.floor(a * 255 + rng.uniform(0, 1, a.shape)).clip(0, 255)
    a8[a < 1.2 / 255] = 0
    rgb = g / np.maximum(a, 1e-4)[..., None]
    rgb = np.round(rgb * 255 / 5) * 5
    rgb[a8 == 0] = 0
    Image.fromarray(np.dstack([rgb, a8]).astype(np.uint8), "RGBA").save(path, optimize=True)


# ------------------------------------------------------------------ the four bursts
RED = dict(ext=(1.4, 3.0, 1.8), view=(.6, 1.0, .75), glow=(.85, .018, .10), gain=4.1, thick=.22)
VIOLET = dict(ext=(2.1, 2.7, 1.25), view=(.8, .95, .65), glow=(.30, .014, .42), gain=3.7, thick=.22)
SIM = dict(dt=.012, buoy=700., weight=60., conf=16., drag=.25, cool=.25, thin=.55, tear=.12, stir=170.)
STEPS = [22, 18, 15, 7, 5, 4, 4, 3, 3, 3, 3, 3, 3, 3]
FADE = [.015, .42, 1., 1., .92, .82, .71, .58, .45, .33, .22, .125, .055, .006]
R1, R2, R3 = (1., .03, .11), (.65, .008, .08), (.32, .004, .09)
V1, V2, V3 = (.42, .022, .47), (.17, .012, .55), (.08, .010, .42)

# jets: first step, last step,  x y z,  direction,  radius, speed, heat, smoke, expansion
BURSTS = [
    # a leaning column with a low roll at the left
    dict(name="red_a", seed=11, steps=STEPS, fade=FADE, **SIM, **RED,
         lamps=[(10, 45, 85, R1, 95), (100, 130, -10, R2, 75), (-150, 80, 10, R2, 70), (60, 290, 0, R3, 90)],
         jets=[(0, 40, -30, -50, 0, .16, 1, 0, 52, 2200, 1., 1., .04),
               (4, 44, 60, -50, 30, .30, 1, -.3, 40, 2100, .9, .9, .03),
               (0, 36, -110, -50, 10, -1.1, .8, .3, 44, 1700, .8, .9, .04),
               (8, 40, 130, -50, -30, .95, .9, .2, 34, 1500, .7, .8, .03),
               (14, 46, 90, -50, 60, -.8, 1, -.5, 28, 2100, .6, .8, .02),
               (24, 110, 0, -60, 10, .1, 1, 0, 90, 620, .8, .8, .02),
               (24, 100, -150, -60, 0, -.3, 1, .2, 60, 420, .55, .7, .02)]),
    # two jets that cross: wide, forked, the right arm taller
    dict(name="red_b", seed=29, steps=STEPS, fade=FADE, **SIM, **RED,
         lamps=[(20, 35, 85, R1, 90), (-140, 100, 0, R2, 58), (180, 130, 10, R3, 60), (60, 300, -30, R3, 62)],
         jets=[(0, 40, -140, -50, 25, .85, 1, -.2, 46, 2500, 1., 1., .04),
               (2, 42, 150, -50, -25, -.95, 1, .2, 44, 2100, .9, .9, .04),
               (6, 40, 10, -50, 40, .05, 1, -.4, 36, 1500, .8, .9, .03),
               (10, 40, 190, -50, 0, .7, .7, 0, 30, 1500, .7, .8, .02),
               (12, 40, -200, -50, 0, -.6, .8, .1, 30, 1300, .7, .8, .02),
               (24, 110, 30, -60, 0, 0, 1, 0, 100, 600, .8, .8, .02),
               (24, 100, 170, -60, 0, .3, 1, 0, 50, 420, .5, .7, .02)]),
    # a wave: thrown up from the right, breaking over to the left
    dict(name="violet_a", seed=47, steps=STEPS, fade=FADE, **SIM, **VIOLET,
         lamps=[(40, 45, 85, V1, 95), (-60, 190, 10, V2, 85), (150, 110, 0, V2, 75), (-210, 300, 0, V3, 90)],
         jets=[(0, 42, 170, -50, 20, -.80, 1, -.2, 50, 2500, 1., 1., .04),
               (2, 46, 60, -50, -20, -.62, 1, .3, 48, 2300, 1., 1., .04),
               (6, 40, 230, -50, 10, .12, 1, -.2, 42, 1500, .8, .9, .03),
               (4, 40, -90, -50, 0, -.35, 1, .1, 46, 1300, .8, .9, .03),
               (12, 44, 110, -50, 50, -.15, 1, -.6, 34, 2300, .7, .8, .02),
               (0, 34, -190, -50, 10, -.7, .8, 0, 38, 1000, .7, .8, .03),
               (24, 110, 50, -60, 10, -.1, 1, 0, 95, 640, .8, .8, .02),
               (24, 100, -130, -60, 0, -.3, 1, 0, 65, 420, .5, .7, .02)]),
    # a broad bank that rolls outward with three ragged fingers
    dict(name="violet_b", seed=83, steps=STEPS, fade=FADE, **SIM, **VIOLET,
         lamps=[(-30, 45, 85, V1, 95), (150, 90, 10, V2, 75), (-190, 100, 10, V2, 75), (60, 210, 0, V3, 90)],
         jets=[(0, 36, -60, -50, 0, -.35, 1, .2, 50, 1900, 1., 1., .04),
               (3, 40, 90, -50, 10, .45, 1, -.2, 46, 2200, .9, 1., .04),
               (0, 38, -170, -50, 0, -1.0, .9, .1, 40, 1700, .8, .9, .04),
               (5, 38, 190, -50, 0, 1.1, .6, 0, 36, 1500, .7, .9, .04),
               (12, 44, 10, -50, 50, .1, 1, -.6, 30, 2300, .7, .8, .02),
               (24, 110, -40, -60, 0, 0, 1, 0, 110, 560, .8, .8, .02),
               (24, 100, 150, -60, 0, .2, 1, 0, 60, 420, .5, .7, .02)]),
]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--only"); p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--work", type=Path, default=Path(tempfile.gettempdir()) / "aethermon_smoke",
                   help="where the simulated volumes go (about 3 GB)")
    p.add_argument("--render-only", action="store_true")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True); a.work.mkdir(parents=True, exist_ok=True)
    index = {"bursts": {}}
    for b in BURSTS:
        if a.only and b["name"] not in a.only.split(","): continue
        if not a.render_only: simulate(b, a.scale, a.work)
        colour = b["name"].split("_")[0]
        first = sum(len(q["steps"]) for q in BURSTS[:BURSTS.index(b)] if q["name"].startswith(colour))
        rng = np.random.default_rng(b["seed"] + 1000)
        names = []
        for k in range(len(b["steps"])):
            n = f"{colour}_{first + k + 1:02d}"
            encode(shade(b, k, a.work), a.out / f"{n}.png", rng)
            index[n] = {"file": f"{n}.png", "w": 960, "h": 540, "ax": 480, "ay": 270}
            names.append(n)
        index["bursts"][b["name"]] = names
        print(b["name"], names[0], "-", names[-1], flush=True)
    (a.out / "index.json").write_text(json.dumps(index, indent=1) + "\n")


if __name__ == "__main__":
    main()
