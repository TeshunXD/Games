"""Writes and plays the background music of the adventure into gen/audio/air_*.mp3: five short pieces of our own, no samples.

    pip install numpy scipy && python3 tools/music.py            (needs ffmpeg with libmp3lame)

Each is a melody in bars, a chord for every bar and a way to accompany it. They run in a circle: what still rings at the end goes on under the
beginning (gen/game_run.py starts the next round at loop_at). Everything is checked before it is written: every bar is full, every long note
belongs to its chord, nothing is louder than it should be."""
import json, os, re, subprocess, tempfile
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 32000; OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gen", "audio"); rng = np.random.default_rng(5)
STEP = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(n): m = re.fullmatch(r"([A-G])(#|b)?(\d)", n); return 12 * (int(m[3]) + 1) + STEP[m[1]] + {"#": 1, "b": -1, None: 0}[m[2]]
def hz(m): return 440 * 2 ** ((m - 69) / 12)
CHORD = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "M7": (0, 4, 7, 11)}
def chord(c): m = re.fullmatch(r"([A-G]#?)(m7|M7|m|7)?", c); return STEP[m[1][0]] + (len(m[1]) > 1), CHORD[m[2] or ""]

# ---------------- instruments: (note, seconds) -> samples; they ring on after the note ----------------
def t_(d): return np.arange(int(d * SR)) / SR
def kalimba(m, d):
    """a plucked tine: a pure tone, a short glassy overtone, the thumb"""
    f, t = hz(m), t_(1.9); x = np.sin(2 * np.pi * f * t) * np.exp(-t / (.62 * (440 / f) ** .4)) + .30 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / .30) + .12 * np.sin(2 * np.pi * f * 3 * t) * np.exp(-t / .16) + .10 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / .05)
    return x * np.minimum(1, t / .003)
def marimba(m, d):
    f, t = hz(m), t_(.9); return (np.sin(2 * np.pi * f * t) * np.exp(-t / .20) + .22 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t / .05)) * np.minimum(1, t / .003)
def flute(m, d):
    """soft and a little breathy; the vibrato comes in late"""
    f, t = hz(m), t_(d + .12); v = .0045 * np.clip((t - .25) / .4, 0, 1) * np.sin(2 * np.pi * 5.1 * t); ph = 2 * np.pi * f * (t + np.cumsum(v) / SR); e = np.minimum(1, t / .05) * np.clip((d + .10 - t) / .10, 0, 1)
    air = signal.sosfilt(signal.butter(2, (min(f * 1.5, 6000), min(f * 4, 12000)), "bandpass", fs=SR, output="sos"), rng.standard_normal(len(t))) * .035
    return (np.sin(ph) + .24 * np.sin(2 * ph) + .07 * np.sin(3 * ph) + air) * e ** 1.5 * .8
def lead(m, d):
    """a round reed for the duel"""
    f, t = hz(m), t_(d + .08); e = np.minimum(1, t / .012) * np.clip((d + .06 - t) / .06, 0, 1) * (.72 + .28 * np.exp(-t / .12)); ph = 2 * np.pi * f * (t + .0022 * np.sin(2 * np.pi * 5.6 * t) * np.clip((t - .18) / .2, 0, 1) / 5.6)
    return sum(np.sin(k * ph) * a for k, a in ((1, 1), (2, .12), (3, .34), (5, .14), (7, .06))) * e * .62
def pad(m, d):
    f, t = hz(m), t_(d + 1.1); e = np.clip(t / .5, 0, 1) ** 1.5 * np.clip((d + 1.1 - t) / 1.1, 0, 1) ** 1.5; x = 0
    for c in (-4, 0, 5): g = f * 2 ** (c / 1200); p = rng.uniform(0, 6); x = x + sum(np.sin(2 * np.pi * g * k * t + p * k) / k ** 2.1 for k in range(1, 6) if g * k < 5000)
    return x * e * .30
def bass(m, d):
    f, t = hz(m), t_(d + .1); return (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t) * np.exp(-t / .3) + .1 * np.sin(6 * np.pi * f * t) * np.exp(-t / .1)) * np.minimum(1, t / .008) * np.exp(-t / 1.1) * np.clip((d + .1 - t) / .1, 0, 1)
def noise(d, lo, hi, tau): t = t_(d); return signal.sosfilt(signal.butter(2, (lo, hi), "bandpass", fs=SR, output="sos"), rng.standard_normal(len(t))) * np.exp(-t / tau) * np.minimum(1, t / .002)
def kick(): t = t_(.3); return np.sin(2 * np.pi * (52 * t + 9 * (1 - np.exp(-t / .03)))) * np.exp(-t / .10)
def snare(): return noise(.2, 900, 7000, .055) * .8 + np.sin(2 * np.pi * 190 * t_(.2)) * np.exp(-t_(.2) / .04) * .5

# ---------------- the pieces ----------------
def bars(text): return [[(n, float(l)) for n, l in (q.split(":") for q in b.split())] for b in text.split("|")]
TOWN_A = "B4:1 D5:1 G5:1.5 E5:.5 | D5:1.5 B4:.5 G4:1 B4:1 | C5:1 E5:1 D5:.5 C5:.5 A4:1 | A4:2 r:1 D5:.5 E5:.5 | G5:1 D5:1 B4:1.5 A4:.5 | G4:1 B4:1 E5:1.5 D5:.5 | C5:1 A4:1 C5:.5 D5:.5 E5:1 | D5:3 r:1"
TOWN_B = "E5:1.5 G5:.5 E5:1 C5:1 | D5:1.5 F#5:.5 D5:1 A4:1 | B4:1 D5:1 F#5:1 D5:1 | E5:3 r:1 | G5:1 E5:1 C5:1 E5:1 | D5:1.5 B4:.5 G4:2 | A4:1 C5:1 E5:1 D5:.5 C5:.5 | A4:2 F#4:1 A4:1"
ROUTE_A = "D5:1.5 E5:.5 F#5:1 A5:1 | E5:2 C#5:1 A4:1 | D5:1.5 C#5:.5 B4:1 D5:1 | G4:1 B4:1 D5:2 | F#5:1.5 G5:.5 A5:1 F#5:1 | E5:2 C#5:.5 D5:.5 E5:1 | D5:1 B4:1 G5:1 F#5:.5 E5:.5 | E5:3 r:1"
ROUTE_B = "B4:.5 D5:.5 G5:2 F#5:1 | E5:1 C#5:1 E5:2 | C#5:.5 F#5:.5 A5:2 F#5:1 | D5:1 B4:1 D5:2 | G5:1.5 F#5:.5 D5:1 B4:1 | F#5:2 A4:1 D5:1 | E5:1 G5:1 F#5:.5 E5:.5 B4:1 | E5:1.5 D5:.5 C#5:2"
LAB = "r:1 B4:.5 C5:.5 E5:2 | D5:1 A4:1 F#4:2 | r:1 G4:.5 B4:.5 D5:2 | B4:3 r:1 | r:1 E5:.5 D5:.5 B4:2 | A4:1 D5:1 F#5:2 | E5:1.5 D5:.5 B4:2 | r:4"
DUEL_A = "A4:.75 C5:.75 E5:.5 D5:.5 C5:.5 B4:.5 C5:.5 | A4:1.5 E4:.5 A4:1 C5:1 | C5:.75 F5:.75 E5:.5 D5:.5 C5:.5 A4:1 | B4:1.5 D5:.5 G4:2 | A4:.75 C5:.75 E5:.5 D5:.5 E5:.5 C5:1 | A5:1.5 G5:.5 E5:2 | F5:1 E5:.5 D5:.5 C5:1 A4:1 | B4:1 E5:1 G#4:2"
DUEL_B = "E5:1.5 G5:.5 E5:1 C5:1 | D5:1.5 G5:.5 D5:1 B4:1 | F5:1.5 E5:.5 D5:1 F5:1 | E5:3 C5:1 | A4:.5 C5:.5 F5:1 E5:.5 D5:.5 C5:1 | B4:.5 D5:.5 G5:1 F5:.5 E5:.5 D5:1 | E5:1 B4:1 G#4:1 B4:1 | E5:2 D5:.5 C5:.5 B4:1"
T_A, T_B = "G Em C D G Em Am D".split(), "C D Bm Em C G Am D".split(); R_A, R_B = "D A Bm G D A G A".split(), "G A F#m Bm G D Em A".split(); L_ = "CM7 D Em7 Bm CM7 D Em7 Bm".split(); D_A, D_B = "Am Am F G Am Am F E".split(), "C G Dm Am F G E E".split()
PIECES = {  # beats a minute, melody, chords, who plays the melody in which part, the way it is accompanied
    "house": dict(bpm=69, tune=bars(TOWN_A) + bars(TOWN_B), chords=T_A + T_B, voice=[(kalimba, 1.0, 0)] * 2, how="still"),
    "town": dict(bpm=96, tune=bars(TOWN_A) + bars(TOWN_B) + bars(TOWN_A), chords=T_A + T_B + T_A, voice=[(kalimba, 1.0, 0), (flute, .62, 0), (kalimba, 1.0, 0)], how="stroll"),
    "route": dict(bpm=110, tune=bars(ROUTE_A) + bars(ROUTE_B) + bars(ROUTE_A), chords=R_A + R_B + R_A, voice=[(flute, .66, 0), (kalimba, 1.0, 0), (flute, .66, 0)], how="walk"),
    "lab": dict(bpm=92, tune=bars(LAB) + bars(LAB), chords=L_ + L_, voice=[(kalimba, .85, 0), (flute, .42, 0)], how="tick"),
    "duel": dict(bpm=136, tune=bars(DUEL_A) + bars(DUEL_B) + bars(DUEL_A), chords=D_A + D_B + D_A, voice=[(lead, .88, 0), (lead, .82, 0), (lead, .88, 0)], how="drive")}
def play(p):
    beat = 60 / p["bpm"]; bar = 4 * beat; n = len(p["tune"]); total = n * bar; dry, wet = np.zeros(int((total + 4) * SR)), np.zeros(int((total + 4) * SR))
    def add(x, at, v, room=.3): i = max(0, int(at * SR)); dry[i:i + len(x)] += x * v; wet[i:i + len(x)] += x * v * room
    how = p["how"]
    for b, (notes, c) in enumerate(zip(p["tune"], p["chords"])):
        at = b * bar; root, tones = chord(c); assert abs(sum(l for _, l in notes) - 4) < 1e-6, (b, notes); ins, vol, up = p["voice"][b // 8]; x = 0; pc = {(root + q) % 12 for q in tones}
        for k, (note, l) in enumerate(notes):
            if note != "r":
                m = midi(note); assert l < 1.5 or m % 12 in pc or (l < 2 and (m - root) % 12 in ((2, 9, 10) if 3 in tones else (2, 9))), ("not in the chord", b, note, c)
                add(ins(m + 12 * up, l * beat * .94), at + x * beat + rng.normal(0, .003), vol * (.30 if x % 2 == 0 else .26), .42)
            x += l
        low = root + 36 + (12 if root < 4 else 0); mid = [root + 48 + q for q in tones]; mid = [m if m >= 55 else m + 12 for m in mid]
        if how != "drive": [add(pad(m, bar * .98), at - .05, .062 if how != "still" else .075, .6) for m in mid]
        if how == "still":
            add(bass(low, bar * .7), at, .15, .1); [add(kalimba(m, 1), at + (1 + i) * beat, .055, .5) for i, m in enumerate(sorted(mid)[:3])]
        if how == "stroll":
            add(bass(low, beat * 1.7), at, .17, .08); add(bass(low + 7, beat * 1.5), at + 2 * beat, .13, .08); order = [0, 2, 1, 2, 0, 2, 1, 2]; s = sorted(mid)
            [add(marimba(s[q % len(s)], 1), at + i * beat / 2, .075 if i % 2 else .10, .35) for i, q in enumerate(order)]; [add(noise(.06, 5000, 11000, .018), at + (i + .5) * beat, .035, .2) for i in range(4)]
        if how == "walk":
            for i, (o, q) in enumerate(((0, 0), (1.5, 0), (2, 7), (3, 12))): add(bass(low + q if low + q < 55 else low, beat * .8), at + o * beat, .17 if i == 0 else .13, .08)
            s = sorted(mid); [add(marimba(s[q], 1), at + o * beat, .10, .35) for o, q in ((.5, 1), (1, 2), (2.5, 1), (3, 2), (3.5, 0))]; [add(noise(.05, 5500, 12000, .016), at + i * beat / 2, .042 if i % 2 else .022, .2) for i in range(8)]; add(kick(), at, .20, .05); add(kick(), at + 2 * beat, .16, .05)
        if how == "tick":
            s = sorted(mid); add(bass(low, bar * .8), at, .17, .1); [add(marimba(s[q % len(s)] + 12 * (i in (3, 6)), 1), at + i * beat / 2, .07 if i % 2 else .095, .45) for i, q in enumerate((0, 1, 2, 0, 1, 2, 1, 2))]
        if how == "drive":
            [add(bass(low + (12 if i in (3, 6) else 0), beat * .42), at + i * beat / 2, .19 if i % 2 == 0 else .14, .04) for i in range(8)]; s = sorted(mid); [add(marimba(s[q] + 12, 1), at + i * beat / 2, .075, .3) for i, q in enumerate((0, 1, 2, 1, 0, 1, 2, 1))]
            [add(kick(), at + o * beat, .26, .04) for o in (0, 1.5, 2)]; [add(snare(), at + o * beat, .16, .25) for o in (1, 3)]; [add(noise(.05, 6000, 13000, .014), at + i * beat / 2, .05 if i % 2 else .03, .15) for i in range(8)]; [add(pad(m, bar * .95), at, .035, .4) for m in mid]
    t = t_(1.6); ir = signal.sosfilt(signal.butter(2, (250, 5500), "bandpass", fs=SR, output="sos"), rng.standard_normal(len(t))) * np.exp(-t / .38); ir /= np.sqrt((ir ** 2).sum()); x = dry + signal.fftconvolve(wet, ir)[:len(dry)] * .55
    x = signal.sosfilt(signal.butter(2, 45, "highpass", fs=SR, output="sos"), x); return x, total
def level(x):
    """loudness as the ear weighs it, roughly (BS.1770 without the gate)"""
    y = signal.sosfilt(signal.butter(2, 60, "highpass", fs=SR, output="sos"), x); y = y + .58 * signal.sosfilt(signal.butter(1, 1500, "highpass", fs=SR, output="sos"), y); return -.7 + 10 * np.log10((y ** 2).mean())
if __name__ == "__main__":
    index = json.load(open(os.path.join(OUT, "index.json")))
    for name, p in PIECES.items():
        x, total = play(p); tail = int((total + 1.6) * SR); x = x[:tail]; f = int(.5 * SR); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2; body = x[:int(total * SR)]
        want = {"duel": -23.5}.get(name, -26.5); x *= 10 ** ((want - level(body)) / 20); peak = np.abs(signal.resample_poly(x, 4, 1)).max(); assert peak < .8, (name, peak)
        with tempfile.TemporaryDirectory() as d:
            wavfile.write(d + "/a.wav", SR, np.round(x * 32767).astype("<i2")); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", d + "/a.wav", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "56k", "-write_xing", "0", os.path.join(OUT, "air_%s.mp3" % name)], check=True)
        index["air_" + name] = {"file": "air_%s.mp3" % name, "seconds": round(len(x) / SR, 3), "loop_at": round(total, 4), "loop": True}
        sp = np.abs(np.fft.rfft(body)) ** 2; fr = np.fft.rfftfreq(len(body), 1 / SR); share = lambda a, b: sp[(fr >= a) & (fr < b)].sum() / sp.sum()
        print("%-6s %5.1f s  %6.1f LUFS  peak %.2f  energy <200 Hz %.0f%%, 200-1000 %.0f%%, 1-4 kHz %.0f%%, above %.1f%%  %d KB" % (name, total, level(x[:int(total * SR)]), peak, 100 * share(0, 200), 100 * share(200, 1000), 100 * share(1000, 4000), 100 * share(4000, 20000), os.path.getsize(os.path.join(OUT, "air_%s.mp3" % name)) // 1024))
    json.dump(index, open(os.path.join(OUT, "index.json"), "w"), indent=1)
