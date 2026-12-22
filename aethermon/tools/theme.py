"""Cuts the owner's song into gen/audio/theme_a.mp3 and theme_b.mp3 (mono, 64 kbps).

    python3 tools/theme.py song.mp3

The song is not in the repository, because its rights are not ours and the repository is public.
Needs ffmpeg and numpy. TRIM puts the song in step with the reference video; CUT is the second big hit.
"""
import os, subprocess, sys
import numpy as np
R = 44100; TRIM = 0.2601; CUT = 20.6555 - 0.02; GAIN = 10 ** (-3.5 / 20)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gen', 'audio')
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-f', 'f32le', '-ar', str(R), '-ac', '2', '-'], check=True, capture_output=True).stdout
x = np.frombuffer(raw, '<f4').reshape(-1, 2).mean(1) * GAIN
fade = int(.1 * R); a = x[int(TRIM * R):int(CUT * R) + fade].copy(); a[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade))
b = x[int(CUT * R):].copy(); n = int(.004 * R); b[:n] *= np.linspace(0, 1, n)
b = b[:np.nonzero(abs(b) > .0008)[0][-1] + int(.3 * R)]
for name, v in (('theme_a', a), ('theme_b', b)):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-map_metadata', '-1', '-c:a', 'libmp3lame',
                    '-b:a', '64k', '-compression_level', '0', os.path.join(OUT, name + '.mp3')], input=v.astype('<f4').tobytes(), check=True)
    print(name, round(len(v) / R, 3), 's')
