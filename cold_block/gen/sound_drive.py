"""Synthesises the sounds of the drive home into gen/audio/ (no samples).   Only needed when a sound changes: python3 sound_drive.py"""
from sound_intro import *
R3 = np.random.default_rng(23)
def nz(d): return R3.standard_normal(int(d * SR))
def swell(x):
    """a loop that is played twice at once, half a length apart: each fades in and out so that the two always add up to the same loudness, and no seam is heard"""
    n = len(x); return x * np.sin(np.pi * np.arange(n) / n)
def engine():
    """an old V6 a little out of tune: firing pulses, a rough half order, air"""
    d = 4.0; t = t_(d); f = 46 * (1 + .006 * np.sin(2 * np.pi * .7 * t) + .004 * np.sin(2 * np.pi * 1.9 * t)); ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(a * np.sin(k * ph + p) for k, a, p in ((.5, .30, .4), (1, .9, 0), (1.5, .28, 1.3), (2, .62, .7), (3, .34, 2.1), (4, .20, .2), (5, .11, 1.0), (6, .07, 2.6)))
    x = np.tanh(x * 1.1); return swell(lowpass(x, 700) + band(nz(d), 90, 700) * .16 * (1 + .6 * np.sin(ph)))
def skid(): d = 2.4; x = band(nz(d), 900, 4200) * .7 + band(nz(d), 200, 700) * .9; return swell(x * (1 + .25 * np.sin(2 * np.pi * 7 * t_(d))))             # packed snow under a locked tyre
def murmur():
    """men's voices round a corner: three throats, no words"""
    d = 6.0; t = t_(d); x = np.zeros(len(t))
    for f0, seed, g in ((118, 1, 1.0), (96, 2, .8), (138, 3, .7)):
        r = np.random.default_rng(seed); at = r.random() * .8
        while at < d - .5:
            n = .12 + r.random() * .17; tt = t_(n); f = f0 * (1.25 - .35 * tt / n + r.random() * .2); v = np.sign(np.sin(2 * np.pi * np.cumsum(f * np.ones(len(tt))) / SR)) * .5; a, b = [(620, 1100), (420, 1500), (520, 900), (330, 800)][r.integers(4)]
            v = band(v, a * .8, a * 1.2) + .6 * band(v, b * .85, b * 1.15); put(x, at, v * np.sin(np.pi * tt / n) ** .6, g); at += n + r.random() * (.9 if r.random() < .25 else .08)
    return swell(reverb(lowpass(x, 1500), 1.2, .5))
def shout():
    """one of them, louder: three hard syllables twice"""
    d = 1.9; x = np.zeros(int(d * SR))
    for at, f0, n, (a, b) in ((.02, 190, .13, (560, 1500)), (.20, 205, .12, (560, 1100)), (.36, 225, .24, (740, 1200)), (.88, 205, .13, (560, 1500)), (1.06, 220, .12, (560, 1100)), (1.22, 245, .30, (760, 1250))):
        tt = t_(n); v = np.sign(np.sin(2 * np.pi * np.cumsum(f0 * (1.1 - .3 * tt / n)) / SR)) + band(R3.standard_normal(len(tt)), 600, 3000) * .5; v = band(v, a * .75, a * 1.25) + .7 * band(v, b * .85, b * 1.2); put(x, at, np.tanh(v * 2) * np.sin(np.pi * tt / n) ** .5)
    return reverb(lowpass(x, 1900), 1.6, .45)
def bump(): d = .5; t = t_(d); return np.sin(2 * np.pi * 62 * t * (1 + .5 * np.exp(-t * 40))) * np.exp(-t * 14) * 1.4 + band(nz(d), 250, 2600) * np.exp(-t * 30) * 2.2 + sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 22) for f in (410, 733, 1190)) * .16
def thump(): d = .3; t = t_(d); return np.sin(2 * np.pi * 70 * t) * np.exp(-t * 20) + band(nz(d), 90, 500) * np.exp(-t * 26) * 1.4
def door(): x = np.zeros(int(.5 * SR)); put(x, 0, hit(.1, 520, 60, .8, 700, 4500, 100), .45); put(x, .13, hit(.35, 84, 20, .8, 90, 900, 34), 1.2); return x
def start():
    d = 1.7; t = t_(d); crank = np.sin(2 * np.pi * 9 * t) * .5 + .6; x = band(nz(d), 160, 1500) * crank * .7 * (t < .85) + np.sign(np.sin(2 * np.pi * 118 * t)) * crank * .14 * (t < .85)
    f = 46 + 44 * np.exp(-((t - 1.02) / .16) ** 2); ph = 2 * np.pi * np.cumsum(f) / SR; run = np.tanh(np.sin(ph) + .7 * np.sin(2 * ph) + .3 * np.sin(3 * ph)); return x + lowpass(run, 700) * np.clip((t - .8) / .1, 0, 1) * np.minimum(1, (d - t) / .5) * 1.3
def horn(): d = .75; t = t_(d); return lowpass(np.sign(np.sin(2 * np.pi * 415 * t)) + np.sign(np.sin(2 * np.pi * 349 * t)), 2300) * np.minimum(1, t / .01) * np.minimum(1, (d - t) / .06)
def fall(): x = np.zeros(int(.7 * SR)); put(x, 0, hit(.3, 74, 18, .7, 100, 900, 26), 1.2); put(x, .12, hit(.25, 96, 26, .5, 150, 1200, 30), .6); put(x, .1, band(nz(.55), 900, 5200) * np.exp(-t_(.55) * 7), .22); return x
def radio():
    """a police radio: squelch, a clipped voice with nothing to make out, squelch"""
    d = 2.1; t = t_(d); x = band(nz(d), 600, 3400) * .10
    for k in range(9): n = .09 + .05 * (k % 3); tt = t_(n); f = (150, 170, 140, 160)[k % 4]; v = np.sign(np.sin(2 * np.pi * f * tt)); put(x, .22 + k * .17, (band(v, 480, 900) + band(v, 1300, 2100)) * np.sin(np.pi * tt / n), .8)
    put(x, 0, band(nz(.08), 800, 5000), .8); put(x, 1.9, band(nz(.12), 800, 5000) * np.exp(-t_(.12) * 20), .9); return speaker(x)
def whoop(): d = 1.0; t = t_(d); f = 560 + 760 * np.sin(np.pi * np.minimum(1, t / .85)); return reverb(lowpass(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 2600) * np.minimum(1, t / .03) * np.minimum(1, (d - t) / .15), 1.4, .35)
def paper(): x = np.zeros(int(.55 * SR)); [put(x, a, band(nz(n), 1800, 9000) * np.sin(np.pi * t_(n) / n) ** 2 * (R3.random(len(t_(n))) > .35), g) for a, n, g in ((0, .16, .8), (.12, .2, 1), (.33, .14, .5))]; return x
def rack(): x = np.zeros(int(.42 * SR)); put(x, 0, hit(.1, 900, 70, .8, 1500, 7000, 90), .8); put(x, .2, hit(.14, 640, 50, .9, 1100, 6000, 70), 1.0); put(x, .21, hit(.12, 190, 50, .3), .5); return x
def shuffle():
    """two men with something heavy: boots, a grunt of wood"""
    d = 2.6; x = np.zeros(int(d * SR)); [put(x, .1 + k * .33, step(k % 3), .8) for k in range(7)]; put(x, .5, band(nz(.4), 200, 900) * np.sin(np.pi * t_(.4) / .4) ** 2, .7); return x
def make():
    for n, f, k in (("engine", engine, 80), ("skid", skid, 64), ("murmur", murmur, 64), ("shout", shout, 64), ("bump", bump, 64), ("thump", thump, 64), ("door", door, 64), ("start", start, 64), ("horn", horn, 64), ("fall", fall, 64), ("radio", radio, 64), ("whoop", whoop, 64), ("paper", paper, 64), ("rack", rack, 64), ("shuffle", shuffle, 64)): save(n, f(), k)
if __name__ == "__main__": make()
