"""Names, places and menu text for the game. Rename or rewrite things here; nothing else holds story text."""

TITLE = "COLD BLOCK"
LOGO = ("COLD", "BLOCK")               # the two lines on the destination sign
NEXT_STOP = "TAMARACK"                 # the name below them on the roll, cut off by the frame
CITY = "Port Solana"
FILE = "Cold_Block"                    # build file name

TABS = ("Story", "The City")

# main menu tiles: label, detail line, badge (None = a number read from the game state)
TILES = [
    ("NEW GAME", "Marcus Vale, end of a night shift", "Story"),
    ("CONTINUE", "Pick up where you left off", "Saved game"),
    ("COLLECTIBLES", "Danny's last roll of film", None),
    ("PROGRESS", "Story, jobs, money and time", None),
    ("SETTINGS", "Sound, brightness and motion", "6 options"),
]
NO_SAVE = ("No saved game yet", "Unavailable", "NO SAVE YET")          # detail line, badge, note on the tile

# the city page: name, short line, description, (map x, y) on the 586 x 305 map, group
DISTRICTS = [
    ("TAMARACK", "Marcus's block", "Brick three-flats with porches out back. The train goes by level with the third floor, every nine minutes. Marcus and Danny grew up over Rita's laundry, and Marcus still has the lease."),
    ("FOUNDRY FLATS", "More lots than houses", "The mills shut and the houses came down one at a time. Lot 40 started here: four friends on a corner lot, watching cars for tips. They collect from the whole street now."),
    ("SAINT ODILE", "The parish", "Bakeries, a boxing gym, and two funeral homes that don't speak to each other. The Tollmen keep a social club behind the bank. Most of them still make ten o'clock mass."),
    ("GANT YARD", "Where Marcus works", "Train sheds and repair pits. Marcus has done brakes here for eleven years, nine of them nights. His name is spelled wrong on his locker and he has stopped bringing it up."),
    ("MERIDIAN", "Downtown", "Law offices, parking garages, lake views from the twentieth floor up. It empties out at six, apart from the cleaners and whoever is paying for a room by the week."),
    ("FALLOW BEACH", "The lakefront", "The city baths close in October and open again in May. In between it is a parking lot facing a lot of ice. You can sit in a car here all afternoon and no one will ask why."),
]
OUTSIDE = [
    ("DUNMORE", "Steel town, down the shore", "One furnace still runs. The rest of the plant is rented out by the bay: trucks, boats in winter, somebody's car collection."),
    ("HOLLOWAY COUNTY", "An hour of fields", "Corn stubble under snow, two motels, a gun show every other Sunday. You can see headlights ten minutes before they get to you."),
    ("KESTREL LAKE", "Cabins", "Judges and contractors keep places here. The county plows one road in winter, and it goes to the contractors' end."),
    ("STANNARD", "The state prison", "The prison, and the town that staffs it. Visiting is Sunday, nine to three. The bus from the city runs once each way."),
]
PLACES = DISTRICTS + OUTSIDE

# the 24 frames on Danny's last roll (Collectibles). A frame's title only shows once it has been found.
FRAMES = ["Kitchen, 6 a.m.", "Marcus asleep", "Mom's chair", "The nine minutes", "Third-floor porch", "Delmar, closing",
          "Hydrant, August", "Gym, Saint Odile", "Rita's hands", "Two dogs, one coat", "Gant Yard gate", "Marcus, waving",
          "Lot 40, daylight", "The blue car", "A man I don't know", "Same man again", "Bathhouse stairs", "Ice, first day",
          "Train, no driver", "Our name in chalk", "Laundry sign", "Rooftop, all of us", "The corner", "Blank"]

# Progress page rows: label, note
STATS = [("Chapters finished", "Main story"), ("Jobs closed", "Paid work, once it starts"), ("Frames found", "Danny's last roll"),
         ("Places reached", "In and around " + CITY), ("Money", "Cash on hand"), ("Time played", "Since the first shift")]

# Settings: label, help line, option names (None = a 0-10 bar)
SETTINGS = [
    ("Music", "The score behind the menu.", None),
    ("City sound", "Wind, trains and the street outside.", None),
    ("Menu sounds", "Clicks when you move and choose.", None),
    ("Brightness", "Lightens or darkens the whole picture.", ("Darkest", "Darker", "Normal", "Lighter", "Lightest")),
    ("Motion", "Reduced turns off flicker, drift and the train.", ("Full", "Reduced")),
    ("Highlight", "Color of the outline around your choice.", ("Cream", "Amber", "Blue")),
]
SETTINGS_HEAD = ("SETTINGS", "Changes apply right away.")
SETTINGS_DEFAULT = [7, 6, 7, 3, 1, 1]
HIGHLIGHTS = ("#fff6cb", "#ffb14a", "#8cc7ff")

# ---------------- the intro ----------------
INTRO_TITLE = ("1:32 AM", "December 23", "Gant Yard station, Port Solana")
# who is speaking (1 Marcus, 2 Walt), the line, and 1 where Walt shrugs
TALK = [
    (2, "That's it. Doors, brakes, heat. Sheet's signed.", 0),
    (1, "Did you call the back car from the cab?", 0),
    (2, "I called it. It crackles. It's a sixty-year-old train.", 0),
    (1, "It didn't crackle. It cut out.", 0),
    (2, "It cut back in.", 1),
    (1, "And the call lamps are dark on 127.", 0),
    (2, "Then it's bulbs. Marcus, it's one thirty in the morning.", 1),
    (1, "It goes out at six with people on it, Walt.", 0),
    (2, "And it'll run. It passed. I was standing right there.", 0),
    (1, "I want to look at the line once more.", 0),
    (2, "Then look. My feet are gone. I'm clocking out.", 1),
    (1, "Go on home. I'll lock up.", 0),
    (2, "See you after Christmas. Tell Danny he still owes me a thermos.", 0),
    (1, "I'll tell him. Drive slow.", 0),
]
SPEAKERS = ("MARCUS", "WALT", "RAY", "CURTIS", "OFFICER DUNN", "OFFICER PRATT", "VOICE IN THE ALLEY")
# the places to look, in the order of station.SPOTS: what the prompt says, what Marcus says about it
FINDS = [
    ("Call the train from the cab", "Car 113 answers loud and clear. Nothing from 127."),
    ("Check the fuses", "All six are good. There's power on the line."),
    ("Try the door", "Opens, closes, seals. Walt was right about the doors."),
    ("Check the plug between the cars", "Clean pins, seated tight. The line is good this far."),
    ("Open the junction box", "There it is. Four wires, all shaken loose."),
    ("Listen at the speaker", "Dead quiet, not even a hiss. The break is ahead of it."),
]
# objectives: a short order with its {key word}. 1 searching, 2 after a while without finding it, 3 the cover is found, 4 at the wires, 5 the line is fixed,
# 6 on the avenue, 7 driving, 8 the noise, 9 Ray is in the car, 10 his door is open, 11 whenever he has left the car on the way
OBJECTIVES = ["Check the {train} for the fault", "Follow the {crackling} along car 127", "Fix the {call line}", "Match each {wire} to its tag", "Take the {stairs} down to the street",
              "Get in your {car}", "Drive {home}", "See what's going on in the {alley}", "Take {Ray} home", "Get to the {porch}", "Get back in your {car}"]
NUDGE = (1, "Something's crackling, back along 127.")                   # Marcus, when the search takes long
CAR_NO = ("127", "113")                                                 # rear car, front car, as on the map
WIRES = [("TALK", "#b5392c", "plain"), ("CALL", "#d9a63a", "bands"), ("BELL", "#3f74b8", "line"), ("LAMP", "#d8d2c0", "dots")]        # tag, colour, pattern
AFTER = (1, "There you are.")
CLOCK_OUT, GET_IN = "Clock out and go down", "Get in"              # prompts at the top of the stairs and at the car door

# ---------------- the drive home ----------------
STREET_TITLE = ("2:05 AM", "Clocked out", "Gant Avenue, Port Solana")
CAR = ("BRANNOCK", "MARCUS'S '89 WARDEN")                                  # make, whose car and model
TURNS = ("Turn left", "Turn right", "Turn around", "Pull over")
# what is said. Who speaks (their number in SPEAKERS; 0 nobody, and then how many seconds pass), the line, and what happens as it starts (game_home.py)
SHOUT = (7, "Get him up. Get him up!")
ALLEY = [
    (0, 1.9, "shove"),
    (4, "You said the first, Ray. Then you said the fifteenth.", "gather"),
    (3, "I'm good for it.", ""),
    (4, "Your mom's porch light is out. You know that?", ""),
    (4, "She goes down those steps at five, in the dark.", ""),
    (4, "New Year's. Or one of us goes by and changes that bulb.", "point"),
    (0, 1.7, "leave"),
    (1, "Ray?", "Marcus gets out"),
    (0, 1.2, "get up"),
    (3, "Marcus! Hey. You're up late.", "laugh"),
    (1, "Who the hell was that?", ""),
    (3, "Curtis? We were in choir.", "laugh"),
    (1, "He threw you out of an alley.", ""),
    (3, "He was like that in choir.", ""),
    (1, "Get in the car, Ray.", "to the car"),
    (0, 1.0, "get in"),
    (3, "You got napkins in here?", ""),
    (1, "Glove box. No, wait.", ""),
    (3, "There's a gun in your glove box.", ""),
]
# on the way: a blank between two exchanges. Arriving early ends the talk at the next one
RIDE = [
    (1, "They cut the guard at the yard. I walk out at two."), (3, "You ever use it?"), (1, "I've used the napkins."), None,
    (1, "How much do you owe them?"), (3, "You see the game?"), (1, "I was under a train. How much?"), (3, "It's handled."), None,
    (1, "Your mailbox won't shut, Ray."), (3, "It's coupons."), (1, "Coupons don't come certified."), None,
    (3, "This the car you taught me in?"), (1, "You hit a church."), (3, "Slowly."),
]
ARRIVE = [
    (3, "Thanks for this. I mean it.", ""),
    (1, "You'd do it for me.", ""),
    (3, "I don't have a car.", ""),
    (0, 1.6, "look at the house"),
    (3, "My door's open.", ""),
    (1, "You leave it like that?", ""),
    (3, "No.", ""),
    (1, "Stay in the car.", "glove box"),
    (3, "It's my house.", ""),
    (1, "Then stay behind me.", "get out"),
    (0, .6, "shut the doors"),
]
PORCH = [
    (0, .3, "up to the steps"),
    (1, "Whoever's in there, walk out.", "aim"),
    (5, "Police! Put it down! Put it down!", "police"),
    (1, "Okay. It's going down.", "put it down"),
    (5, "Now step away from it.", "step back"),
    (0, .5, "take the gun"),
    (6, "Loaded.", ""),
    (1, "It's registered. I work nights.", ""),
    (6, "Then you'll get it back. With a receipt.", "walk off"),
    (3, "Hey. This is my house. You don't have a w...", "Ray steps up"),
    (5, "Warrant.", "hold it up"),
    (0, .8, ""),
]
# then the paper, which stays up until the player puts it away
# what the paper says: heading, the lines under it, who and where, what is owed, the total, what they take, the foot
WARRANT = {"court": "CIRCUIT COURT, PORT SOLANA", "title": "WARRANT OF EXECUTION", "sub": "Seizure of goods to satisfy judgment",
    "who": ("Against", "Raymond A. Vale"), "where": ("At", "118 Alder Street, first floor"),
    "owed": [("Mortgage, 14 months", "16,380"), ("Auto loan, vehicle taken Sept 9", "4,212"), ("Electric, shut off Nov 3", "1,146"), ("Gas", "893"), ("Water and sewer", "411"), ("Court costs", "275")],
    "total": ("TOTAL OWED", "$23,317"), "take": ["Television", "Couch", "Bed and mattress", "Refrigerator", "Washer, dryer", "Lamps (3)", "Boxed goods (9)", "Piano, upright"],
    "foot": "Notice mailed six times. No reply on file.", "heads": ("OWED", "TO BE TAKEN")}
AFTER_PAPER = [
    (5, "We came by in the daytime, Mr. Vale. Six times.", "lower the paper"),
    (0, 3.2, "carry"),
    (0, 1.6, "look at Ray"),
    (1, "Coupons.", ""),
    (3, "Some of it was coupons.", ""),
    (0, 1.8, ""),
]
THE_END = ("END OF CHAPTER ONE", "That's as far as it goes for now. The next part starts on Ray's lawn.")
PAUSED = ("PAUSED", CITY)
PAUSE_ROWS = [("RESUME", "Back to the game"), ("CONTROLS", "Every key, and what the mouse does"), ("SETTINGS", "Sound, brightness and motion"), ("QUIT TO MENU", "The night starts over next time")]
