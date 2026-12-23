"""Synthesises every sound in the game from scratch (no samples) into gen/audio/*.mp3.

Only needed when a sound changes; build.py reads the finished files.   pip install numpy lameenc; python3 sound.py"""
import os
import numpy as np
import lameenc

SR = 32000; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio"); rng = np.random.default_rng(4)
t_ = lambda s: np.arange(int(s * SR)) / SR
def hz(n): return 440 * 2 ** ((n - 69) / 12)
def lowpass(x, fc):
    """fft low-pass with a soft knee; fc may be a number of Hz"""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 6), len(x))
def band(x, lo, hi): return lowpass(x, hi) - lowpass(x, lo)
def reverb(x, sec=2.6, mix=.35, seed=1):
    r = np.random.default_rng(seed); n = int(sec * SR); ir = r.standard_normal(n) * np.exp(-t_(sec)[:n] * 5.2 / sec); ir = lowpass(ir, 3200); ir /= np.sqrt((ir ** 2).sum())
    m = len(x) + n; wet = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]; return x * (1 - mix) + wet * mix * 1.6
def put(buf, at, x, g=1.0):
    i = int(at * SR); j = min(len(buf), i + len(x)); buf[i:j] += x[:j - i] * g
def save(name, x, kbps):
    x = np.atleast_2d(x); x = x / max(1e-9, np.abs(x).max()) * .89; pcm = (x.T * 32767).astype("<i2")
    e = lameenc.Encoder(); e.set_bit_rate(kbps); e.set_in_sample_rate(SR); e.set_channels(len(x)); e.set_quality(2)
    open(os.path.join(OUT, name + ".mp3"), "wb").write(e.encode(pcm.tobytes()) + e.flush()); print(name, "%.1fs" % (x.shape[1] / SR))

# ---- instruments
def keys(n, dur, vel=1.0):
    """tired electric piano"""
    t = t_(dur); f = hz(n); v = 1 + .0016 * np.sin(2 * np.pi * 4.7 * t)
    x = np.sin(2 * np.pi * f * t * v + 1.5 * vel * np.exp(-t * 5) * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t * 1.15) + .16 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 9)
    return x * np.minimum(1, t / .006) * np.minimum(1, (dur - t) / .25) * vel
def pad(notes, dur):
    t = t_(dur); x = np.zeros_like(t)
    for n in notes:
        for d in (-.09, 0, .08):
            ph = 2 * np.pi * hz(n + d) * t + rng.uniform(0, 6); x += sum(np.sin(ph * k) / k ** 1.7 for k in range(1, 7))
    env = np.minimum(1, t / 2.2) * np.minimum(1, (dur - t) / 2.4); return lowpass(x, 900) * env
def bass(n, dur):
    t = t_(dur); f = hz(n); return (np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / .03) * np.exp(-t * .5) * np.minimum(1, (dur - t) / .3)
def music():
    """D minor, 4 s a bar, 12 bars and a tail; starts and ends in silence so the loop has no seam"""
    bar = 4.0; L_ = 12 * bar + 4; l = np.zeros(int(L_ * SR)); r = l.copy()
    chords = [(38, (57, 60, 65, 64)), (34, (58, 62, 65, 69)), (31, (58, 62, 65, 69)), (33, (57, 62, 64, 67)), (38, (57, 60, 65, 64)), (34, (57, 62, 65, 70)), (31, (55, 58, 62, 69)), (33, (57, 61, 64, 67)),
              (29, (57, 60, 64, 67)), (34, (58, 62, 65, 69)), (31, (58, 62, 64, 67)), (38, (57, 62, 65, 69))]
    tune = [(0, 1.5, 77, .5), (0, 3, 76, .4), (1, 2, 74, .55), (2, 1, 70, .45), (2, 2.5, 72, .5), (3, 2, 69, .55), (4, 1.5, 77, .5), (4, 2.5, 81, .5), (5, 2, 77, .5), (5, 3.5, 74, .4), (6, 1.5, 70, .5), (7, 1, 73, .45), (7, 3, 76, .4),
            (8, 1, 72, .5), (8, 2.5, 76, .5), (9, 1.5, 74, .55), (10, 1, 70, .5), (10, 2.5, 67, .45), (11, 1, 69, .5)]
    for i, (b, ch) in enumerate(chords):
        t0 = i * bar; p = pad(ch[:3], bar + 2); put(l, t0, p, .034); put(r, t0 + .012, p, .034)
        put(l, t0, bass(b, bar), .30); put(r, t0, bass(b, bar), .30)
        if i % 2 == 0: put(l, t0 + 2.5, bass(b + 12, 1.4), .10); put(r, t0 + 2.5, bass(b + 12, 1.4), .10)
        for k, n in enumerate(ch): x = keys(n, 3.4, .5 - .05 * k); put(l, t0 + k * .5 + (.02 if k % 2 else 0), x, .20); put(r, t0 + k * .5 + .01, x, .15)
    for b, q, n, v in tune: x = keys(n, 3.6, v); put(l, b * bar + q, x, .15); put(r, b * bar + q, x, .24)
    tick = band(rng.standard_normal(int(.05 * SR)), 2500, 7000) * np.exp(-t_(.05) * 90)
    for i in range(4, 12):                                                     # a brushed pulse once the piece has settled
        for q in (1, 3): put(l, i * bar + q, tick, .06); put(r, i * bar + q + .006, tick, .07)
    hum = band(rng.standard_normal(len(l)), 60, 2400) * .012; e = np.minimum(1, np.minimum(t_(L_)[:len(l)] / 1.5, (L_ - t_(L_)[:len(l)]) / 3))
    return np.stack([reverb(l, seed=1) + hum, reverb(r, seed=2) + hum]) * e
def city():
    """wind round a building, a train going over a few blocks away; ends crossfade into the start"""
    n = 30.0; x = np.zeros(int((n + 3) * SR)); t = t_(n + 3)
    w = band(rng.standard_normal(len(x)), 90, 520); x += w * (.5 + .3 * np.sin(2 * np.pi * t / 11) + .2 * np.sin(2 * np.pi * t / 4.3 + 1)) * .5
    x += band(rng.standard_normal(len(x)), 700, 1500) * np.clip(np.sin(2 * np.pi * t / 16.5 + 2), 0, 1) ** 3 * .16 + lowpass(rng.standard_normal(len(x)), 110) * .5
    env = np.exp(-((t - 17) / 4.2) ** 2); x += lowpass(rng.standard_normal(len(x)), 190) * env * 1.5
    k = 10.5
    while k < 24:                                                              # wheels over rail joints, in pairs
        for d in (0, .13): c = band(rng.standard_normal(int(.09 * SR)), 180, 900) * np.exp(-t_(.09) * 55); put(x, k + d, c, 1.5 * np.exp(-((k - 17) / 4.0) ** 2))
        k += .62
    f = int(3 * SR); m = int(n * SR); a = np.linspace(0, 1, f); y = x[:m].copy(); y[:f] = x[:f] * np.sqrt(a) + x[m:m + f] * np.sqrt(1 - a); return reverb(y, 1.6, .25)
def blip(f, dur, dec, noise=.0, f2=None):
    t = t_(dur); fr = np.linspace(f, f2 or f, len(t)); x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * dec)
    if noise: x += band(rng.standard_normal(len(t)), 900, 5000) * np.exp(-t * 160) * noise
    return x * np.minimum(1, t / .002) * np.minimum(1, (dur - t) / .02)
def train():
    n = 2.3; t = t_(n); e = np.exp(-((t - .85) / .55) ** 2); x = lowpass(rng.standard_normal(len(t)), 320) * e * 2.6 + band(rng.standard_normal(len(t)), 700, 3200) * e * .32
    x += np.sin(2 * np.pi * (1480 - 90 * t) * t) * e * .018
    for k in np.arange(.2, 1.7, .105): c = band(rng.standard_normal(int(.07 * SR)), 140, 1300) * np.exp(-t_(.07) * 60); put(x, k, c, 2.0 * np.exp(-((k - .85) / .55) ** 2))
    return reverb(x, 1.4, .25) * np.minimum(1, (n - t) / .4)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    save("music", music(), 96); save("city", city(), 56); save("train", train(), 64)
    save("move", blip(520, .07, 60, .5), 64); save("tick", blip(880, .05, 90, .35), 64)
    save("go", blip(196, .32, 13, .8, 185) + .5 * blip(392, .32, 18), 64); save("back", blip(247, .22, 20, .6, 165), 64)
    d = blip(110, .3, 16, .5); d[int(.11 * SR):] += .8 * blip(104, .3, 16, .4)[:len(d) - int(.11 * SR)]; save("deny", d, 64)
