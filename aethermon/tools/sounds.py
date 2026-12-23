"""Synthesises the short sounds from scratch (no samples) into gen/audio/ and lists all audio in index.json.

    pip install numpy scipy && python3 tools/sounds.py

One family: small struck stones, dry and quiet, plus two stone slabs sliding apart for the loading shutters. In the adventure the stones are joined by
steps on six kinds of ground, a door, an alarm clock and the sounds of a duel. The music under the adventure is made by music.py.
They are WAV because MP3 puts up to 50 ms of silence in front, which is too late for a click."""
import json, os
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000; OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gen", "audio")
rng = np.random.default_rng(11); db = lambda d: 10 ** (d / 20)
SONG = {"theme_a": {"file": "theme_a.mp3", "seconds": 20.475, "loop": False}, "theme_b": {"file": "theme_b.mp3", "seconds": 177.276, "loop": True}}  # the owner's song, not made here

def band(n, lo, hi, order=2): return signal.sosfilt(signal.butter(order, (lo, hi), "bandpass", fs=SR, output="sos"), rng.standard_normal(n))
def low(x, fc, order=4): return signal.sosfilt(signal.butter(order, fc, fs=SR, output="sos"), x)
def stone(f, v, ring, dur, knock=1.0):
    """a struck stone: a few inharmonic modes, the high ones dying first, and the knock itself"""
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (ring * u)) for r, a, u in ((1, 1, 1), (2.71, .34, .45), (5.15, .12, .22), (.5, .30, .8)))
    x += band(n, 700, 3200) * np.exp(-t / .004) * .5 * knock; return x * np.minimum(1, t / .0012) * v
def struck(dur, *parts):
    x = np.zeros(int(dur * SR))
    for at, y in parts: i = int(at * SR); y = y[:len(x) - i]; x[i:i + len(y)] += y
    return low(x, 7000)
def slabs(dur=.80):
    """grit whose tone opens and closes with the speed of the slide"""
    n = int(dur * SR); t = np.arange(n) / SR; e = np.where(t < .26, np.sin(np.minimum(1, t / .26) * np.pi / 2) ** 2, np.exp(-np.maximum(0, t - .26) / .15))
    grit = np.interp(t, np.linspace(0, dur, 40), np.clip(rng.normal(1, .3, 40), .4, 1.6)); s = e * grit
    x = band(n, 70, 260) * s * 1.1 + band(n, 260, 800) * s ** 1.5 * .8 + band(n, 800, 2400) * s ** 2.5 * .4
    k = np.exp(-t / .025) * band(n, 80, 400) * .7; return (x + k) * np.minimum(1, t / .004)
def save(name, x, sr, peak):
    x = signal.resample_poly(x, sr, SR); x = signal.sosfilt(signal.butter(2, 50, "highpass", fs=sr, output="sos"), x)
    f = min(len(x) // 4, int(.08 * sr)); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2; x *= db(peak) / np.abs(signal.resample_poly(x, 4, 1)).max()
    wavfile.write(os.path.join(OUT, name + ".wav"), sr, np.round(x * 32767).astype("<i2")); return {"file": name + ".wav", "seconds": round(len(x) / sr, 4), "loop": False}

def tone(f, dur, tau, glide=0.0, parts=((1, 1), (2, .3), (3, .12))):
    """a soft note that may slide: f in Hz, glide in octaves over its length"""
    t = np.arange(int(dur * SR)) / SR; ph = 2 * np.pi * np.cumsum(f * 2 ** (glide * t / dur)) / SR; return sum(a * np.sin(k * ph) for k, a in parts) * np.exp(-t / tau) * np.minimum(1, t / .004)
def puff(dur, lo, hi, tau, rise=.002): t = np.arange(int(dur * SR)) / SR; return band(len(t), lo, hi) * np.exp(-t / tau) * np.minimum(1, t / rise)
def crunch(dur, lo, hi, tau, grains, spread):
    """many tiny snaps, as of blades or gravel under a shoe"""
    x = np.zeros(int(dur * SR))
    for at, a in zip(rng.uniform(0, spread, grains), rng.uniform(.3, 1, grains)): y = puff(.03, lo, hi, tau) * a; i = int(at * SR); y = y[:max(0, len(x) - i)]; x[i:i + len(y)] += y
    return x
def step(kind):
    if kind == "grass": return crunch(.16, 900, 4200, .010, 16, .075) * .5 + low(puff(.16, 90, 420, .030), 600) * .9
    if kind == "tall": return crunch(.24, 1300, 5600, .014, 34, .15) * .6 + puff(.24, 1500, 5200, .07, .04) * .35
    if kind == "earth": return crunch(.14, 500, 2600, .009, 12, .05) * .55 + low(puff(.14, 80, 380, .026), 500) * 1.2
    if kind == "brick": return puff(.13, 700, 3400, .009) * .7 + stone(rng.uniform(300, 330), .22, .010, .13, .6)[:int(.13 * SR)] + low(puff(.13, 90, 400, .022), 500) * .8
    if kind == "stone": return puff(.13, 900, 4200, .007) * .6 + stone(rng.uniform(420, 460), .20, .012, .13, .5)[:int(.13 * SR)] + low(puff(.13, 110, 420, .018), 520) * .6
    t = np.arange(int(.16 * SR)) / SR; f = rng.uniform(150, 172); return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.4 * t)) * np.exp(-t / .028) * .8 + puff(.16, 500, 2400, .010) * .5      # wood: the board rings
def alarm():
    """a small bell clock: two bursts of a hammer between two bells"""
    parts = []
    for b in (0, .62):
        for i in range(11): parts.append((b + i * .036, stone((1480, 1660)[i % 2], .5, .075, .35, .3)))
    return struck(1.45, *parts)
def door(shut):
    t = np.arange(int(.42 * SR)) / SR; click = puff(.05, 900, 4200, .006); knock = np.sin(2 * np.pi * 96 * t) * np.exp(-t / .045) + low(band(len(t), 90, 900), 900) * np.exp(-t / .035) * .6
    if shut: return struck(.36, (0, knock[:int(.3 * SR)]), (.045, click * .5))
    s = band(len(t), 260, 1300) * np.sin(np.pi * np.clip(t / .34, 0, 1)) ** 2 * .16; return struck(.42, (0, click * .7), (.06, click * .4), (.05, s))
def arp(notes, gap, ring, last=1.6): return struck(gap * len(notes) + ring * 5, *[(i * gap, stone(f, .55 + .45 * i / len(notes), ring * (last if i == len(notes) - 1 else 1), min(1.4, ring * 5), .4)) for i, f in enumerate(notes)])

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); G, D5, G5 = 392.0, 587.33, 783.99
    old = json.load(open(os.path.join(OUT, "index.json"))) if os.path.exists(os.path.join(OUT, "index.json")) else {}; index = {**SONG, **{k: v for k, v in old.items() if k.startswith("air_")}}
    index["ui_move"] = save("ui_move", struck(.11, (0, stone(D5, 1, .022, .11))), 24000, -17)
    index["ui_ok"] = save("ui_ok", struck(.34, (0, stone(D5, .7, .035, .2)), (.062, stone(G5, 1, .070, .3))), 24000, -12)
    index["ui_back"] = save("ui_back", struck(.28, (0, stone(D5, .7, .030, .2, .8)), (.058, stone(G, .9, .055, .25, .6))), 24000, -13.5)
    index["type"] = save("type", struck(.045, (0, stone(1180, 1, .006, .045, 1.6))), 24000, -21)
    index["whoosh"] = save("whoosh", slabs(), 16000, -10)
    B4, E5, A5, B5, D6, G6 = 493.88, 659.26, 880.0, 987.77, 1174.66, 1567.98; hz = 24000
    for kind, peak in (("grass", -25), ("earth", -24), ("brick", -24), ("stone", -24.5), ("wood", -22), ("tall", -23)):
        for i in (1, 2): index["step_%s%d" % (kind, i)] = save("step_%s%d" % (kind, i), step(kind), hz, peak - (i == 2))
    index["talk"] = save("talk", struck(.05, (0, stone(880, 1, .007, .05, .9))), hz, -27)
    index["alarm"] = save("alarm", alarm(), hz, -13); index["tap"] = save("tap", struck(.16, (0, puff(.1, 300, 1800, .012)), (0, stone(1480, .3, .03, .15, .2))), hz, -17)
    index["door_open"] = save("door_open", door(0), hz, -17); index["door_shut"] = save("door_shut", door(1), hz, -16)
    index["gift"] = save("gift", arp((G, B4, D5, G5, B5), .095, .16), hz, -12); index["level"] = save("level", arp((D5, G5, B5, D6, G6), .075, .15), hz, -12)
    index["heal"] = save("heal", struck(.8, *[(i * .11, tone(f, .5, .16, .04)) for i, f in enumerate((G5, B5, D6))]), hz, -16)
    thud = lambda f, d: tone(f, d, d / 4, -1.1, ((1, 1), (2, .2)))
    index["hit"] = save("hit", struck(.26, (0, thud(190, .24)), (0, puff(.12, 500, 4200, .022) * .9)), hz, -10)
    index["hit_hard"] = save("hit_hard", struck(.42, (0, thud(150, .4) * 1.2), (0, puff(.2, 400, 5200, .040) * 1.1), (.045, puff(.12, 900, 5000, .02) * .7)), hz, -7.5)
    index["hit_weak"] = save("hit_weak", struck(.18, (0, thud(240, .16) * .7), (0, puff(.08, 400, 2400, .012) * .6)), hz, -15)
    index["miss"] = save("miss", struck(.32, (0, puff(.3, 700, 2800, .10, .07))), hz, -17)
    index["stat_up"] = save("stat_up", struck(.5, *[(i * .07, tone(f, .22, .06, .22)) for i, f in enumerate((D5, G5, B5))]), hz, -15)
    index["stat_down"] = save("stat_down", struck(.5, *[(i * .08, tone(f, .24, .06, -.28)) for i, f in enumerate((B4 * 1.2, G, D5 / 2))]), hz, -15)
    index["faint"] = save("faint", struck(.75, (0, tone(392, .55, .22, -1.4)), (.42, thud(110, .28))), hz, -12)
    index["exp"] = save("exp", tone(G, .55, .4, .9, ((1, 1), (2, .2))) * np.minimum(1, (np.arange(int(.55 * SR)) / SR) / .05), hz, -20)
    index["ball"] = save("ball", struck(.5, (0, puff(.42, 500, 2600, .16, .12) * .8), (.40, stone(D5, .5, .02, .1))), hz, -16)
    index["out"] = save("out", struck(.42, (0, puff(.3, 600, 5200, .06, .02) * .7), (.02, tone(G5, .35, .09, .3) * .6)), hz, -15)
    json.dump(index, open(os.path.join(OUT, "index.json"), "w"), indent=1)
