"""Every time in the opening, in seconds from the green flag. Nothing else in the project holds a time of its own."""

# The song, in the two parts it is played in: sound name (gen/audio/<name>.mp3), when it starts, how long it is.
# The first part leads up to the title and is cut off by SKIP, the second goes on through the title and the menu and starts again whenever it ends.
# To change the song, replace the two files and these four numbers.
MUSIC = {"first": ("theme_a", 0.00, 20.475), "second": ("theme_b", 20.375, 177.28)}

LOADING = 0.00
SHUTTERS = 0.45                                          # they open and the emblem grows ...
SHUTTERS_END = 1.10                                      # ... until here; SKIP comes in
SKIP_IN = 1.10

# what is typed: words, when the first letter comes, seconds a letter, when the first letter goes, seconds a letter
TYPED = {
    "teshun":   ("Teshun",              3.20, 0.060, 6.60, 0.100),
    "presents": ("presents...",         3.90, 0.045, 7.22, 0.050),
    "assoc":    ("in association with", 6.10, 0.045, 10.30, 0.047),
    "jockstar": ("Jockstar Games",      7.70, 0.060, 11.20, 0.075),
}
LETTER_FADE = 0.12
# pictures behind the words. One line here is all a new one needs, with <name>.png in gen/art/title and its index.json:
# name: where its middle is (x, y from the middle of the screen, y up), size in percent, drift in units a second, fade in from, seconds, fade out from, seconds
PICTURES = {
    "jockstar": (-305, -63, 80, 10, 7.70, 0.45, 10.30, 0.45),
}
CREDITS_END = 12.40

HIT = 13.75                                              # the screen eases up to near-white ...
HIT_PEAK = 13.88
HIT_END = 14.05                                          # ... and back to black; the title has wiped on
SUBTITLE = 20.20
SMOKE = 22.00
SMOKE_GAP = (0.4, 2.5)                                   # black between two bursts
SMOKE_FPS = 20
SMOKE_FADE = 0.12
PROMPT = 23.90                                           # CLICK TO PLAY; SKIP leads here
PROMPT_FADE = 0.35

for w, t0, a, t1, b in TYPED.values():                   # the credits must be gone in time
    assert t0 + len(w) * a + LETTER_FADE < t1 and t1 + len(w) * b + LETTER_FADE <= CREDITS_END + 0.05, w
