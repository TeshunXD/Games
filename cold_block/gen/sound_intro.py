"""Synthesises the intro's sounds from scratch into gen/audio/ (no samples).   Only needed when a sound changes: python3 sound_intro.py"""
from sound import *
R2 = np.random.default_rng(11)
def nz(d): return R2.standard_normal(int(d * SR))
def hit(d, f, dec, noise=.4, lo=200, hi=2500, nd=70): t = t_(d); return np.sin(2 * np.pi * f * t * (1 + .25 * np.exp(-t * 60))) * np.exp(-t * dec) + band(nz(d), lo, hi)[:len(t)] * np.exp(-t * nd) * noise * 4
def step(k):
    """boot on frozen boards: heel, toe, a crunch of snow, the hollow deck underneath"""
    d = .30; x = np.zeros(int(d * SR)); put(x, 0, hit(.2, 92 + 9 * k, 34, .22, 120, 900), .9); put(x, .075 + .008 * k, hit(.15, 128 - 7 * k, 46, .3, 200, 1500), .5); g = band(nz(.2), 1700, 6500) * np.exp(-t_(.2) * 24) * (R2.random(len(t_(.2))) > .55); put(x, .015, g, .42 + .1 * k); return x * np.minimum(1, (d - t_(d)) / .05)
def passing():
    """a car going by underneath on wet asphalt"""
    d = 3.4; t = t_(d); e = np.exp(-((t - 1.5) / .62) ** 2); x = band(nz(d), 500, 4200) * e * .55 + lowpass(nz(d), 240) * e * 2.0; f = 78 - 14 * np.tanh((t - 1.5) * 2.2); x += np.sin(2 * np.pi * np.cumsum(f) / SR) * e * .22; return x * np.minimum(1, t / .3) * np.minimum(1, (d - t) / .5)
def static():
    """a loose joint arcing now and then; loops"""
    d = 2.4; x = np.zeros(int(d * SR))
    for at, n in ((.1, 5), (.72, 3), (1.1, 9), (1.9, 4)):
        for k in range(n): c = band(nz(.012), 1200, 9000) * np.exp(-t_(.012) * 260); put(x, at + k * .022 + R2.random() * .02, c, .4 + .8 * R2.random())
    t = t_(d); return x + (np.sign(np.sin(2 * np.pi * 120 * t)) * band(nz(d), 1500, 5000) * .05) * (np.sin(2 * np.pi * t / d * 2) > .2)
def speaker(x):
    """what an old cone behind a pressed tin grille does to a sound"""
    y = band(x, 420, 3100); y = np.tanh(y / max(1e-6, np.abs(y).max()) * 2.6); return y
def chime(): d = 1.9; x = np.zeros(int(d * SR)); [put(x, a, np.sin(2 * np.pi * f * t_(1.4)) * np.exp(-t_(1.4) * 3.4) + .35 * np.sin(2 * np.pi * f * 2.76 * t_(1.4)) * np.exp(-t_(1.4) * 8)) for a, f in ((.10, 659), (.52, 523))]; return reverb(speaker(x), 1.3, .3) * np.minimum(1, (d - t_(d)) / .3)
def carrier(): d = .9; t = t_(d); x = band(nz(d), 700, 2800) * .5 * np.minimum(1, t / .01) * np.exp(-t * 1.4); put(x, 0, hit(.06, 300, 90, .8), 1.4); put(x, .78, hit(.06, 240, 90, .8), 1.0); return speaker(x) * np.minimum(1, (d - t) / .06)
def hum():
    """the cars awake: lighting transformers and the air pump somewhere under the floor; loops"""
    d = 6.0; t = t_(d); x = sum(np.sin(2 * np.pi * f * t + p) * a for f, a, p in ((60, .5, 0), (120, .8, 1), (180, .25, 2), (240, .35, .4), (360, .12, 1.1))) * .3; n = np.fft.rfft(R2.standard_normal(len(t))); f = np.fft.rfftfreq(len(t), 1 / SR); n = np.fft.irfft(n / np.sqrt(1 + (f / 260) ** 4), len(t)); return x + n * .7 * (.7 + .3 * np.sin(2 * np.pi * 4 * t))
def make():
    for k in range(3): save("step%d" % (k + 1), step(k), 64)
    save("passing", passing(), 64); save("static", static(), 64); save("chime", chime(), 64); save("carrier", carrier(), 64); save("hum", hum(), 64)
    save("clip", hit(.10, 1350, 70, .9, 1500, 7000, 120) + .5 * hit(.10, 210, 60, .3), 64); save("lift", hit(.09, 760, 80, .5, 900, 4000, 90) * .8, 64)
    t = t_(.34); save("fizz", (np.sign(np.sin(2 * np.pi * 100 * t)) * .5 + band(nz(.34), 900, 7000) * 1.2) * np.exp(-t * 9) * (np.sin(2 * np.pi * 21 * t) > -.4), 64)
    save("relay", np.concatenate([hit(.05, 420, 80, 1.0, 600, 5000, 120), hit(.22, 170, 26, .5, 300, 2400)]), 64); save("latch", np.concatenate([hit(.09, 330, 50, .9, 500, 4000, 80), hit(.25, 140, 24, .7, 200, 1800)]), 64)
if __name__ == "__main__": make()
