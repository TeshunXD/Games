"""What the creatures can do: writes gen/mons/mons.json, and plays thousands of duels by the rules of the game (`act`, `foe thinks` and
`fight` in gen/game_battle.py) to see that it is fair. python3 duels.py [duels]"""
import json, math, os, random, sys
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen", "mons", "mons.json")
def move(name, type, power, accuracy, uses, fx, text, who=None, stat=None, by=0): return dict(name=name, type=type, power=power, accuracy=accuracy, uses=uses, effect=dict(who=who, stat=stat, by=by) if who else None, fx=fx, text=text)
def mon(name, type, line, hp, atk, df, spd, *moves): return {"name": name, "type": type, "line": line, "hp": hp, "atk": atk, "def": df, "spd": spd, "moves": list(moves)}
DATA = {
    "types": ["nature", "fire", "water", "plain"],
    "chart": {"nature": {"water": 1.5, "fire": .67, "nature": .67}, "fire": {"nature": 1.5, "water": .67, "fire": .67}, "water": {"fire": 1.5, "nature": .67, "water": .67}},
    "chart_note": "chart[type of the move][type of the target]; a pair that is not listed is 1",
    "mons": {
        "fiddlamb": mon("Fiddlamb", "nature", "A stubborn lamb in a coat of moss. One of its fern horns has opened. It is still waiting for the other.", 23, 11, 11, 7,
            move("Butt In", "plain", 40, 100, 30, "bump", "Lowers its head and goes straight through."),
            move("Frond Lash", "nature", 45, 95, 20, "frond", "Whips its open horn at the foe."),
            move("Dig In", "plain", 0, 100, 20, "up", "Plants all four hooves. Its defence rises.", "self", "def", 1),
            move("Root Trip", "nature", 25, 100, 15, "root", "A root at the ankle. The foe gets slower.", "foe", "spd", -1)),
        "quindle": mon("Quindle", "fire", "Its quills are matches. It always keeps one lit, and never says what happened to the burnt one.", 21, 12, 10, 11,
            move("Stick Jab", "plain", 40, 100, 30, "bump", "Pokes the foe with the blunt end."),
            move("Struck Match", "fire", 45, 95, 20, "match", "Draws a match across the foe."),
            move("Sly Look", "plain", 0, 100, 20, "down", "A look that unsettles. The foe's defence falls.", "foe", "def", -1),
            move("Whole Box", "fire", 75, 70, 5, "blaze", "Every match at once. Strong, but it often misses.")),
        "skiffin": mon("Skiffin", "water", "It hoists the sail on its back for every puddle, and gives orders to whoever is near.", 23, 11, 11, 9,
            move("Tail Slap", "plain", 40, 100, 30, "bump", "One wet slap."),
            move("Squall", "water", 45, 95, 20, "squall", "A short, hard shower from the side."),
            move("Full Sail", "plain", 0, 100, 20, "up", "Hoists everything it has. Its attack rises.", "self", "atk", 1),
            move("Mudball", "water", 25, 100, 15, "mud", "Mud in the eyes. The foe's attack falls.", "foe", "atk", -1)),
        "jerby": mon("Jerby", "plain", "A jerboa that treats every meeting as a race, and waves its own flag at the finish.", 22, 10, 11, 10,
            move("Long Kick", "plain", 40, 100, 30, "bump", "Two long legs, one short kick."),
            move("Flying Start", "plain", 25, 100, 20, "dash", "Off before the signal. Its speed rises.", "self", "spd", 1),
            move("Flag Down", "plain", 0, 100, 20, "down", "Waves its flag in the foe's face. The foe's attack falls.", "foe", "atk", -1),
            move("Last Lap", "plain", 60, 70, 8, "dash", "Everything it has left. It can miss."))},
    "duel": {"player": ["fiddlamb", "quindle", "skiffin"], "foe": "jerby", "level": 5},
    "formula": {
        "damage": "floor((floor((level * 2 / 5 + 2) * power * atk / def / 50) + 2) * chart * random(85..100) / 100 * own * lucky), at least 1",
        "own": 1.25, "own_note": "when the move's type is the attacker's type, otherwise 1", "lucky": 1.5, "lucky_chance": "1 in 16",
        "stage": "atk, def and spd count (2 + n) / 2 when they went up n times, 2 / (2 - n) when n is below 0; n stays within -4 and 4 and starts at 0 in every battle",
        "effect": "who changes (self / foe), which number, and by how many steps. On a move that also hits, only when it hits",
        "order": "the higher spd first, a tie by chance; who has fainted does not act"}}
M = DATA["mons"]
staged = lambda n: 2 / (2 - n) if n < 0 else (2 + n) / 2
class Side:
    def __init__(s, k): s.m = M[k]; s.hp = s.m["hp"]; s.st = {"atk": 0, "def": 0, "spd": 0}; s.left = [v["uses"] for v in s.m["moves"]]; s.did = [0] * 4
    def of(s, k): return s.m[k] * staged(s.st[k])
def harm(a, b, v, luck, own=1.25): return math.floor((math.floor(4 * v["power"] * a.of("atk") / b.of("def") / 50) + 2) * DATA["chart"].get(v["type"], {}).get(b.m["type"], 1) * luck * (own if v["type"] == a.m["type"] else 1))
def act(a, b, i, rnd):
    v = a.m["moves"][i]; a.left[i] -= 1; a.did[i] += 1; e = v["effect"]
    if rnd.randint(1, 100) > v["accuracy"]: return
    if v["power"]: b.hp = max(0, b.hp - max(1, harm(a, b, v, rnd.randint(85, 100) / 100 * (1.5 if rnd.randint(1, 16) == 1 else 1))))
    if e and b.hp > 0: w = a if e["who"] == "self" else b; w.st[e["stat"]] = max(-4, min(4, w.st[e["stat"]] + e["by"]))
def value(a, b, i): v = a.m["moves"][i]; return harm(a, b, v, .925) * v["accuracy"] / 100 + v["power"] / 1000 if a.left[i] and v["power"] else -1
def strongest(a, b, rnd): return max(range(4), key=lambda i: value(a, b, i))
def anyone(a, b, rnd): return rnd.choice([i for i in range(4) if a.left[i]])
def sensible(a, b, rnd):
    """a player who reads the moves: one stat move in the first round, then the best hit, and a sure hit to finish"""
    mv = a.m["moves"]; sure = [i for i in range(4) if a.left[i] and mv[i]["power"] and harm(a, b, mv[i], .85) >= b.hp]
    if sure: return max(sure, key=lambda i: mv[i]["accuracy"])
    for i, v in enumerate(mv):
        if v["effect"] and not v["power"] and not sum(a.did): return i
    return strongest(a, b, rnd)
def jake(a, b, rnd):
    """the same choice as "foe thinks" in gen/game_battle.py: 55 in 100 the best hit, otherwise anything; Flag Down twice at most"""
    mv = a.m["moves"]; can = [i for i in range(4) if a.left[i] and not (mv[i]["name"] == "Flag Down" and a.did[i] > 1)]
    if rnd.randint(1, 100) < 56: return max(can, key=lambda i: mv[i]["power"] * mv[i]["accuracy"] * DATA["chart"].get(mv[i]["type"], {}).get(b.m["type"], 1))
    return rnd.choice(can)
def duel(k, pick, rnd):
    a, b = Side(k), Side("jerby"); n = 0
    while True:
        n += 1; i, j = pick(a, b, rnd), jake(b, a, rnd); s = a.of("spd") - b.of("spd"); first = s > 0 or s == 0 and rnd.random() < .5
        for x, y, q in ([(a, b, i), (b, a, j)] if first else [(b, a, j), (a, b, i)]):
            act(x, y, q, rnd)
            if y.hp == 0: return x is a, n
if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 5000; rnd = random.Random(5)
    for k in DATA["duel"]["player"]:
        for nm, pick in (("sensible", sensible), ("random", anyone), ("only the strongest hit", strongest)):
            g = [duel(k, pick, rnd) for _ in range(N)]; t = sorted(x[1] for x in g); print("%-9s %-23s wins %4.1f%%   turns: middle %d, 80%% within %d-%d" % (k, nm, 100 * sum(x[0] for x in g) / N, t[N // 2], t[N // 10], t[-N // 10]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(DATA, open(OUT, "w"), indent=1)
