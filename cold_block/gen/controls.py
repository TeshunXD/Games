"""Every control in the game. The code that reads the keys, the prompts on screen and the Controls page all come from here."""
# Tab: the TurboWarp player drops the key ("Tab" is not a name it knows), but it does pass on any single character. The packaged page
# catches Tab and hands it over as the tab character (tests/package.js). On turbowarp.org nothing can, so P pauses as well, everywhere.
TAB = "\t"
# number the game sees in Act, and the keys that send it. 1 to 4 repeat while they are held, the rest fire once per press.
UP, RIGHT, DOWN, LEFT, OK, BACK, PREV, USE, PAUSE = range(1, 10)
KEYS = {UP: ("up arrow", "w"), RIGHT: ("right arrow", "d"), DOWN: ("down arrow", "s"), LEFT: ("left arrow", "a"),
        OK: ("enter", "space"), BACK: ("escape", "backspace"), PREV: ("q",), USE: ("e",), PAUSE: (TAB, "p")}
# in the car UP is gas, DOWN the brake and then reverse, LEFT and RIGHT steer, USE gets out
RUN, HAND = ("shift",), ("space",)       # held, not pressed: running, and the handbrake
# what is printed on the caps in a prompt
WALK_CAPS, RUN_CAPS, USE_CAPS, OK_CAPS, BACK_CAPS, HAND_CAPS = ["W", "A", "S", "D"], ["Shift"], ["E"], ["Enter"], ["Esc"], ["Space"]
ROW_CAPS, SIDE_CAPS = ["W", "S"], ["A", "D"]
PAUSE_CAPS = (["P"], ["Tab"])            # without Tab, with Tab (the variable HasTab)

# prompts at the bottom right: label, caps, what a click on it does (o go on, k back, p pause, "" only a reminder)
def with_pause(name, *items): return {name + str(t): [*items, ("Pause", PAUSE_CAPS[t], "p")] for t in (0, 1)}
PROMPTS = {"title": [("Start", OK_CAPS, "o")], "talk": [("Skip", BACK_CAPS, "k"), ("Next", USE_CAPS, "o")], "find": [("Next", USE_CAPS, "o")],
           **with_pause("move", ("Walk", WALK_CAPS, ""), ("Run", RUN_CAPS, "")), **with_pause("walk"),
           **with_pause("movecar", ("Gas, brake", ROW_CAPS, ""), ("Steer", SIDE_CAPS, ""), ("Handbrake", HAND_CAPS, ""), ("Get out", USE_CAPS, "o")), **with_pause("car", ("Get out", USE_CAPS, "o")),
           "paper": [("Put it away", USE_CAPS, "o")],
           "box": [("Choose", ROW_CAPS, ""), ("Connect", USE_CAPS, "o"), ("Leave", BACK_CAPS, "k")], "end": [("Back to menu", OK_CAPS, "o")]}
# the same for the pages of the pause screen: u the list, k Controls, e Settings
PAUSE_PROMPTS = {t: {"u": [("Select", OK_CAPS, "o"), ("Resume", PAUSE_CAPS[t], "k")], "k": [("Back", BACK_CAPS, "k")], "e": [("Change", SIDE_CAPS, ""), ("Back", BACK_CAPS, "k")]} for t in (0, 1)}

# the Controls page in its groups: what it does, caps, words after the caps, the mouse
def page(t):
    return [("On foot", [("Walk", WALK_CAPS, "or the arrow keys", "Hold the button to walk to the pointer"), ("Run", RUN_CAPS, "held while you walk", ""), ("Look, use, get in", USE_CAPS, "", "Click the marker")]),
            ("Driving", [("Gas, then brake and reverse", ROW_CAPS, "or up and down", "Hold the button to drive to the pointer"), ("Steer", SIDE_CAPS, "or left and right", ""), ("Handbrake", HAND_CAPS, "held", ""), ("Get out", USE_CAPS, "once you have stopped", "Click the car")]),
            ("Any time", [("Next line", USE_CAPS, "Enter or Space", "Click anywhere"), ("Skip, back", BACK_CAPS, "", "Click the prompt"), ("Wires", [*ROW_CAPS, *USE_CAPS], "choose, connect", "Drag a wire to its post"), ("Pause", PAUSE_CAPS[t], "", "Click the prompt")])]
NO_TAB = "Pause is Tab in the packaged game. TurboWarp's page keeps that key for itself, so here it is P. If the keys stop after Tab, click the game."
