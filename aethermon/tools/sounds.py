"""Synthesises the interface sounds from scratch (no samples) into gen/audio/ and lists all audio in index.json.

    pip install numpy scipy && python3 tools/sounds.py

One family: small struck stones, dry and quiet, plus two stone slabs sliding apart for the loading shutters.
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

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); G, D5, G5 = 392.0, 587.33, 783.99
    index = dict(SONG)
    index["ui_move"] = save("ui_move", struck(.11, (0, stone(D5, 1, .022, .11))), 24000, -17)
    index["ui_ok"] = save("ui_ok", struck(.34, (0, stone(D5, .7, .035, .2)), (.062, stone(G5, 1, .070, .3))), 24000, -12)
    index["ui_back"] = save("ui_back", struck(.28, (0, stone(D5, .7, .030, .2, .8)), (.058, stone(G, .9, .055, .25, .6))), 24000, -13.5)
    index["type"] = save("type", struck(.045, (0, stone(1180, 1, .006, .045, 1.6))), 24000, -21)
    index["whoosh"] = save("whoosh", slabs(), 16000, -10)
    json.dump(index, open(os.path.join(OUT, "index.json"), "w"), indent=1)
