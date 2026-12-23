"""Everything that is said or shown in the first part, in one place: names, scenes, signs, what people say, the objectives.

^ stands for the player's name, & for the first Aethermon's name, @ for its type. A scene is a list of lines (who, what) and directions; game_scenes.py
carries them out and says what each direction does. Places are names from the world's spots, or (x, y) in metres."""

TOWN = "Mitis Town"                                      # for now; nothing else names it
JAKE, PROF, KEEPER, BAKER, GIRL = "Jake", "Professor Quill", "Old Bram", "Odette", "Pip"
BALL, BALLS = "Rune Case", "Rune Cases"
SHARD, TONIC, DEX = "Rune Shard", "Tonic", "Aetherdex"
WHO = {"boy": "^", "jake": JAKE, "mom": "Mom", "dad": "Dad", "prof": PROF, "aide1": "Lab assistant", "aide2": "Lab assistant", "town1": KEEPER, "town2": BAKER, "town3": GIRL, "sign": "Sign", "note": "Note", "": ""}
NOBODY = "You"                                           # the player before the Trainer Card is filled in

# ---------------- what to do next: (steps, place, text, where). The word in braces has the colour. ----------------
OBJECTIVES = [
    ((1, 1), "bedroom", "Go down the {stairs}", "stairs"), ((1, 1), "kitchen", "Go out of the {front door}", "door"),
    ((2, 2), "valley", "Find {Mom and Dad} at the old dig", "dig"), ((2, 3), "bedroom", "Go down the {stairs}", "stairs"), ((2, 3), "kitchen", "Go out of the {front door}", "door"),
    ((3, 3), "valley", "Follow {Mom and Dad} to the lab", "lab_door"),
    ((4, 4), "lab", "Go to the {door}", "door"),
    ((6, 6), "lab", "Leave the {lab}", "door"), ((6, 6), "bedroom", "Go down the {stairs}", "stairs"), ((6, 6), "kitchen", "Go out of the {front door}", "door"),
    ((6, 6), "valley", "Cross the {bridge} to Route 1", "bridge_e"),
]
ROUTE = "Follow Route 1 to the {gate}"                   # beyond the bridge
PLACE_SIGNS = [(TOWN, "By the river"), ("Route 1", "Mesa Track")]      # shown for a moment when you come there

# ---------------- who stands where: (steps, who, place, spot, heading) ----------------
STAND = [
    ((0, 5), "town1", "valley", "keeper", 0), ((6, 7), "town1", "valley", "keeper_aside", 12), ((0, 7), "town2", "valley", "baker", 12), ((0, 7), "town3", "valley", "girl", 14),
    ((0, 2), "mom", "valley", "dig_mom", 4), ((0, 2), "dad", "valley", "dig_dad", 4),
    ((3, 7), "prof", "lab", "prof", 12), ((0, 7), "aide1", "lab", "aide1", 0), ((0, 7), "aide2", "lab", "aide2", 0),
    ((3, 5), "mom", "lab", "mom", 8), ((3, 5), "dad", "lab", "dad", 8), ((3, 5), "jake", "lab", "jake", 0),
    ((6, 7), "mom", "kitchen", "mom_home", 12), ((6, 7), "dad", "kitchen", "dad_home", 0), ((6, 7), "jake", "valley", "jake_gate", 12),
]

# ---------------- the scenes ----------------
def say(who, text): return ("say", who, text)
def do(*a): return a

SCENES = {}
SCENES["wake"] = [
    do("dark", 1, 0), do("here", "valley"), do("skip", "awake"),
    do("cam", (44, 21.5), 1.0), do("dark", 0, .9), do("glide", (62, 25), 1.0, 5.2), do("dark", 1, .5),
    do("cam", (111, 58), 1.0), do("dark", 0, .6), do("glide", (111, 70), 1.0, 4.4), do("dark", 1, .5),
    do("cam", (122, 51), 1.0), do("dark", 0, .6), do("glide", (133.5, 58.5), 1.0, 4.2), do("dark", 1, .5),
    do("cam", (103.5, 37), 1.0), do("dark", 0, .6), do("glide", (101, 40), 1.0, 1.8), do("glide", "window", 1.8, 3.0), do("dark", 1, .7),
    do("label", "awake"), do("skip", None), do("dark", 1, .25), do("here", "bedroom"), do("bed", 1), do("follow"), do("pause", .5), do("dark", 0, 1.0), do("pause", 1.3),
    do("sound", "alarm"), do("pause", 1.5), do("bed", 2), do("pause", .9), do("sound", "tap"), do("pause", .7),
    do("bed", 0), do("stand", "boy", "stand", 12), do("pause", .5),
    say("boy", "I'm up, I'm up! Today of all days."),
    say("boy", "This is the day I get to choose my very first Aethermon."),
    say("boy", "Somewhere out there are creatures nobody has ever written down. Imagine meeting one of those!"),
    say("boy", "One thing at a time, though. My Trainer Card is still lying here."),
    do("if new", "named"), say("boy", "It only needs a name."), do("mode", "n"), do("label", "named"),
    do("card", 1), do("pause", .5), say("boy", "There. That makes me a real trainer. Well, nearly."), do("card", 0), do("step", 1),
]
SCENES["jake"] = [
    do("stand", "jake", (110.5, 35.4), 8), do("walk", "boy", (100.5, 36.5), 14), do("walk", "jake", (101.7, 35.7), 6, 4.6), do("all"), do("look", "jake", "boy"), do("look", "boy", "jake"),
    say("jake", "^! There you are! I thought you'd sleep right through it."),
    say("jake", "I hardly shut my eyes. We've been talking about this morning since we were six."),
    say("jake", "Your mom and dad want to see you first, though. They're up at the old dig, north of the plaza."),
    say("jake", "Go on, go and find them! I'll be at the lab, trying not to press my nose against the glass."),
    do("walk", "jake", (112.5, 36.6), 0, 4.6, "gone"), do("pause", .8), do("step", 2),
]
SCENES["dig"] = [
    do("mark", "dig", 4), do("cam to", (111, 71.6), .8),
    say("dad", "That should hold. Nobody gets past those boards by accident."),
    say("mom", "Nor on purpose, I hope. You saw it as well as I did. The marks on the wall were glowing."),
    say("dad", "Stone doesn't glow."),
    say("mom", "That one did. We should tell the professor before we dig any further."),
    do("look", "dad", "boy"), do("pause", .3), say("dad", "Oh! ^! How long have you been standing there?"),
    do("look", "mom", "boy"), do("pause", .2), say("mom", "And today of all days! We meant to be home before you woke up."),
    say("dad", "We broke through into an old chamber last night. Runes from the floor to the ceiling, and every one of them cracked."),
    say("mom", "It has waited a thousand years. It can wait one more morning."),
    say("mom", "Come along! " + PROF + " has three Aethermon who would like to meet you, and one of them can be yours."),
    do("step", 3), do("lead"),
]
SCENES["lab"] = [
    do("walk", "boy", (11, 8.3), 4, 2.4), do("frame", (11, 11.6), 1.2, 1.6), do("all"), do("look", "jake", "boy"), do("look", "mom", "boy"), do("look", "dad", "boy"),
    say("prof", "Come in, come in! You must be ^. I'm " + PROF + "."),
    say("prof", "I study Aethermon. How they live, how they grow, and why they put up with us at all."),
    do("face", "jake", 2), say("jake", "Could we skip to the part where we choose? Please?"),
    say("prof", "Patience, Jake. A partner isn't something you own. It's someone who walks beside you."),
    say("prof", "The more the two of you go through together, the stronger you both become."),
    say("prof", "These three grew up here in the lab. Take your time and have a good look at each of them."),
    do("mode", "c"),
    say("prof", "&! A fine choice. And look, it has already made up its mind about you."),
    say("dad", "That one has spirit. You'll get along."),
    do("look", "jake", "boy"), say("jake", "Good, because mine picked me an hour ago. You'll see!"),
    do("look", "jake", "prof"), say("prof", "You'll want this as well. It's an " + DEX + "."),
    do("give", "dex"), say("", "^ received the " + DEX + "!"), do("give", "none"),
    say("prof", "It writes down every Aethermon you meet, and it's right far more often than I am."),
    say("prof", "And here are two " + TONIC + "s. A tired Aethermon feels a good deal better after one."),
    do("give", "tonics"), say("", "^ received two " + TONIC + "s."),
    say("mom", "Go on, you two, get to know each other! We'll stay a moment and tell the professor about the chamber."),
    do("step", 4),
]
SCENES["duel"] = [
    do("look", "jake", "boy"), say("jake", "^! Wait up!"), do("mark", "battle_boy", 0), do("walk", "jake", "battle_jake", 8, 4.6), do("all"), do("look", "jake", "boy"), do("look", "boy", "jake"),
    say("jake", "You didn't think I'd let you walk out of here without a duel, did you?"),
    say("jake", "My $ against your &. Right here. They've even pushed the desks aside for us."),
    do("mode", "b"), do("step", 5), do("goto", "gifts"),
]
SCENES["gifts"] = [
    do("stand", "boy", "battle_boy", 0), do("stand", "jake", "battle_jake", 8), do("stand", "mom", "mom", 12), do("stand", "dad", "dad", 12), do("dark", 0, .5),
    do("if lost", "lost"),
    say("jake", "Wow. You two only met this morning, and already you fight like that!"), do("jump", "both"),
    do("label", "lost"), say("jake", "Ha! That was close. One more round and it might have been yours."),
    do("label", "both"),
    do("walk", "mom", (10.2, 6.6), 10), do("walk", "dad", (12.0, 6.9), 10), do("all"), do("look", "mom", "boy"), do("look", "dad", "boy"), do("look", "boy", "mom"),
    do("if lost", "kind"), say("mom", "We saw all of it, ^. That was wonderful!"), do("jump", "proud"),
    do("label", "kind"), say("mom", "You kept your head, ^, and & trusted you the whole way. That's what counts."),
    do("label", "proud"),
    do("heal"), do("walk", "prof", (13.4, 7.9), 10, 2.4), do("all"), do("look", "boy", "prof"), say("prof", "I've had a look at both of them. A little rest, and they're as good as new."), do("look", "boy", "dad"),
    say("dad", "We're proud of you. And we want you to have something for the road."),
    do("give", "shard"), say("", "^ received the " + SHARD + "!"), do("give", "none"),
    say("dad", "I found it the week you were born. It's a piece of a rune stone, and nobody has ever been able to read it."),
    say("mom", "Maybe you will, one day. Keep it safe."),
    say("mom", "Now we're going home to sleep for a week. Come by whenever you like!"),
    do("walk", "mom", "door", 12, 2.2, "gone"), do("walk", "dad", "door", 12, 2.2, "gone"), do("pause", .6), do("look", "jake", "boy"), do("look", "boy", "jake"),
    say("jake", "Your parents are something else. I've got something for you too."),
    do("give", "balls"), say("", "^ received five " + BALLS + "!"), do("give", "none"),
    say("jake", "I bought ten, so half of them are yours. You hold one out to an Aethermon that wants to come along."),
    say("jake", "I'm going ahead to look at Route 1. Old Bram lets you over the bridge now. See you at the gate!"),
    do("walk", "jake", "door", 12, 4.6, "gone"), do("walk", "prof", "prof", 12, 2.2), do("all"), do("step", 6),
]
SCENES["bridge"] = [
    do("look", "town1", "boy"), do("look", "boy", "town1"),
    say("town1", "Hold on there, young one. Nobody crosses my bridge without an Aethermon of their own."),
    say("town1", "That was the rule when I was a boy, and it's a good rule. Come back when there are two of you."),
    do("walk", "boy", "bridge_back", 0, 2.4), do("all"),
]
SCENES["gate"] = [
    do("mark", "gate_boy", 0), do("look", "jake", "boy"), do("look", "boy", "jake"),
    say("jake", "There you are! I've got bad news. It's shut."),
    say("jake", "There's been a rockfall further up. They'll open the gate when the road is clear, it says."),
    say("jake", "So this is as far as we get for now. But look at us! One morning, and we've both got a partner."),
    do("step", 7), do("pause", .3), do("mode", "e"),
]

# ---------------- what people say when you talk to them ----------------
SCENES["talk jake"] = [
    do("if step", 6, 7, "gate"), do("if step", 4, 4, "ready"), say("jake", "I can't wait. I honestly can't."), do("end"),
    do("label", "ready"), say("jake", "Off you go, then. I'll be right behind you."), do("end"),
    do("label", "gate"), say("jake", "Maybe if we stare at it for long enough. No? No."), say("jake", "I'll wait here a while. $ likes the view."),
]
SCENES["talk mom"] = [
    do("if step", 6, 7, "home"), do("if step", 3, 3, "lead"), say("mom", "We'll be along in a minute, love. The professor has a lot of questions."), do("end"),
    do("label", "lead"), say("mom", "This way, ^! The lab is just past the big maple."), do("end"),
    do("label", "home"), say("mom", "Back already? Let me have a look at the two of you."), do("heal"), do("sound", "heal"), say("", "& feels as good as new."), say("mom", "There. Out you go again!"),
]
SCENES["talk dad"] = [
    do("if step", 6, 7, "home"), do("if step", 3, 3, "lead"), say("dad", "Cracked, all of them. As if something had wanted to get out. Or in."), do("end"),
    do("label", "lead"), say("dad", "After you, trainer! Well, after us."), do("end"),
    do("label", "home"), say("dad", "I keep seeing those runes when I close my eyes. Have you still got the shard? Good."),
]
SCENES["talk prof"] = [
    do("if step", 6, 7, "later"), say("prof", "Off you go! The best way to learn about & is to spend the day with it."), do("end"),
    do("label", "later"), say("prof", "Your parents told me about the chamber. Glowing stone! I've already packed my lamp."),
    say("prof", "The " + DEX + " knows more than it did this morning, by the way. Have a look at your Trainer Card."),
]
SCENES["talk aide1"] = [
    do("if step", 3, 3, "early"), do("if lost", "lost"), do("if step", 6, 7, "won"), say("aide1", "Three plants moved closer to & while nobody was looking. I'm writing that down."), do("end"),
    do("label", "early"), say("aide1", "Please don't lean on the plants. They remember."), do("end"),
    do("label", "won"), say("aide1", "What a duel! I dropped my clipboard. Twice."), do("end"),
    do("label", "lost"), say("aide1", "That was a good duel. Losing one teaches you more than winning three."),
]
SCENES["talk aide2"] = [
    do("if step", 6, 7, "later"), say("aide2", "The big machine measures how strong a bond is. Right now it says 'new'."), do("end"),
    do("label", "later"), say("aide2", "I had the machine running during your duel. The needle went right round."),
]
SCENES["talk town1"] = [
    do("if step", 6, 7, "later"), say("town1", "Forty years I've looked after this bridge. It has only ever fallen down twice."), do("end"),
    do("label", "later"), say("town1", "Ah, that's more like it! There are two of you now. Over you go, and mind the third plank."),
]
SCENES["talk town2"] = [
    do("if step", 6, 7, "later"), do("if step", 3, 5, "lab"), say("town2", "Morning, ^! Your parents came by before dawn, covered in dust and whispering."), say("town2", "They bought six rolls. You don't buy six rolls unless you're planning to stay at that dig."), do("end"),
    do("label", "lab"), say("town2", "Off to the lab? How exciting! I still remember the day I met mine."), do("end"),
    do("label", "later"), say("town2", "So this is &! What a sweetheart. Does it like bread? They all like bread."),
]
SCENES["talk town3"] = [
    do("if step", 6, 7, "later"), say("town3", "My windmill goes faster when I run. Do you want to see? You're not even looking!"), do("end"),
    do("label", "later"), say("town3", "You've got a real one! When I'm ten I'll get one too. That's only three more years."),
]

# ---------------- things to look at: scene, place, spot, how near ----------------
THINGS = [
    ("map", "bedroom", "map", 1.1, "boy", ["The whole region on one sheet. " + TOWN + " is that tiny dot by the river."]),
    ("books", "bedroom", "books", .9, "boy", ["Forty books about Aethermon, and one about good manners. That one still looks new."]),
    ("desk", "bedroom", "desk", 1.0, "boy", ["My drawings. An Aethermon with six legs, an Aethermon with no legs, and Jake as an Aethermon."]),
    ("clock", "bedroom", "clock", .8, "boy", ["All right, alarm clock. You win today."]),
    ("counter", "kitchen", "counter", 1.2, "note", ["Gone to the dig early. There's porridge on the stove. Come and find us! Mom and Dad"]),
    ("stove", "kitchen", "stove", 1.1, "boy", ["Porridge. Cold porridge, by now."]),
    ("cabinet", "kitchen", "cabinet", 1.1, "boy", ["Pots from the dig. Dad glued each of them back together himself. You can tell."]),
    ("machine", "lab", "machine", 1.5, "boy", ["It hums when I come closer. Best not to touch anything."]),
    ("finds", "lab", "finds", 1.3, "boy", ["Finds from the dig, all with little numbers on them. Mom's handwriting."]),
    ("board", "lab", "board", 1.2, "boy", ["Sketches of cracked runes. Somebody has drawn a big question mark next to every one."]),
    ("fountain", "valley", "fountain", 1.5, "boy", ["The fountain is older than the town. The carvings on the rim are nearly gone."]),
    ("jake_door", "valley", "jake_door", 1.0, "boy", ["Jake's house. Nobody's in."]),
    ("south_door", "valley", "south_door", 1.0, "boy", ["The bakery smells wonderful, but it's closed until this afternoon."]),
    ("east_door", "valley", "east_door", 1.0, "boy", ["Pip lives here. The door has a drawing of a windmill on it."]),
    ("north_door", "valley", "north_door", 1.0, "boy", ["Old Bram's house. He's never in. He's always at the bridge."]),
    ("sign_bridge", "valley", "sign_bridge", 1.3, "sign", ["Route 1, the Mesa Track. This way, over the bridge."]),
    ("sign_route", "valley", "sign_route", 1.3, "sign", ["Route 1, the Mesa Track. Mind the tall grass."]),
    ("sign_dig", "valley", "sign_dig", 1.3, "sign", ["Old dig. Keep out! Yes, you too."]),
    ("sign_lab", "valley", "sign_lab", 1.3, "sign", ["Field lab of " + PROF + ". Please knock. Then please wait."]),
    ("sign_lane", "valley", "sign_lane", 1.3, "sign", ["Up the lane: the old dig. To the right: the lab."]),
    ("ruins", "valley", "ruins", 2.6, "boy", ["Carved stones in a ring. The marks look just like the one on my shard."]),
    ("pond", "valley", "pond", 1.6, "boy", ["The water is so clear that the stones at the bottom look close enough to pick up."]),
    ("camp", "valley", "camp", 1.8, "boy", ["The ashes are still warm. Somebody slept here last night."]),
    ("cart", "valley", "cart", 1.8, "boy", ["One wheel short. Whoever left it here had a long walk home."]),
    ("lookout", "valley", "lookout", 1.8, "boy", ["Somebody has been measuring the valley. The notes say 'moved again' three times."]),
    ("cave", "valley", "cave", 1.5, "boy", ["The boards are nailed shut. It's very quiet behind them."]),
    ("gate_sign", "valley", "gate_sign", 1.5, "sign", ["Gate closed. Rockfall on the road ahead. It opens again when the way is clear."]),
]
for key, place, spot, near, who, lines in THINGS: SCENES["see " + key] = [say(who, t) for t in lines]
SCENES["see gate_sign"].append(do("mode", "e"))

# ---------------- doors: place, spot, 1 = you walk north into it, 0 = south, where it leads ----------------
DOORS = [
    ("bedroom", "stairs", 0, "kitchen", "stairs", 12), ("kitchen", "stairs", 1, "bedroom", "stairs", 4), ("kitchen", "door", 0, "valley", "home_door", 12), ("valley", "home_door", 1, "kitchen", "door", 4),
    ("valley", "lab_door", 1, "lab", "door", 4), ("lab", "door", 0, "valley", "lab_door", 12)]
SCENES["lab locked"] = [say("boy", "I promised to find Mom and Dad first. They're at the dig, north of the plaza.")]

# ---------------- scenes that begin by themselves: steps, place, where (x0, y0, x1, y1) ----------------
STARTS = [
    ((1, 1), "valley", (0, 0, 150, 86), "jake"), ((2, 2), "valley", (106.5, 68.6, 115.5, 80), "dig"), ((3, 3), "lab", (0, 0, 30, 30), "lab"), ((4, 4), "lab", (0, 0, 30, 6.3), "duel"),
    ((5, 5), "lab", (0, 0, 30, 30), "gifts"), ((2, 5), "valley", (70, 30, 89.2, 42), "bridge"), ((6, 6), "valley", (60, 74.6, 72, 84), "gate")]

# ---------------- the end of this part, and other words on the screen ----------------
END = ("To be continued", "This is where the first part ends. Your adventure is saved.")
CARD_TITLE = "Trainer Card"
TYPE_NAME = "Type your name"

# ---------------- the duel ----------------
DUEL = dict(
    WANTS="Jake wants to duel!", JAKE_SENDS="Jake sends out $!", GO="Go, &!", ASK="What will & do?", USED=" used ", OF_JAKE="Jake's ", MISSED="It missed!", STRONG="That hits especially hard!", WEAK="That hardly does a thing ...", LUCKY="Right where it counts!",
    LAST="Headlong Charge", OUT_OF_USES="& has nothing left to use!", RISES="'s {} goes up!", FALLS="'s {} goes down!", NO_MORE="Nothing happens. It won't go any further.", STATS=("attack", "defence", "speed"),
    FAINTS=" can't go on!", WON="You won the duel against Jake!", LOST="You have no Aethermon left that can fight.", COINS="Jake pays up: {} coins.", EXP_A="& gains ", EXP_B=" experience!", LEVEL_A="& is now level ", LEVEL_B="!",
    TONIC_USED="^ gives & a " + TONIC + ".", WELL="& is in the best of health already.", NO_BAG="There is nothing in the bag.", TEAM="& is already out there!", NO_RUN="Run away from Jake? You would never hear the end of it!", NO_USES="No uses left for that one.",
    JAKE_WON="Jake: We did it, $! Did you see that?", JAKE_LOST="Jake: No way! And I had practised that!")
