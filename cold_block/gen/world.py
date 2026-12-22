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
SPEAKERS = ("MARCUS", "WALT")
# the places to look, in the order of station.SPOTS: name, what the prompt says, what he finds
FINDS = [
    ("CAB INTERCOM", "Call the train from the cab", "Car 113 answers loud and clear. Nothing from 127."),
    ("FUSE PANEL", "Check the fuses", "All six are good. There's power on the line."),
    ("DOOR", "Try the door", "Opens, closes, seals. Walt was right about the doors."),
    ("PLUG BETWEEN THE CARS", "Check the plug", "Clean pins, seated tight. The line is good this far."),
    ("LOOSE COVER", "Open the junction box", ""),
    ("REAR SPEAKER", "Listen at the speaker", "Dead quiet, not even a hiss. The break is ahead of it."),
]
GOAL = ("LOOK OVER THE TRAIN", "The front car can hear the cab. The back car can't.")
NUDGE = ("LOOK OVER THE TRAIN", "Something is crackling along the side of car 127.")
BOX_HELP = ("CAR 127, CALL LINE", "Four wires have shaken loose. Match each one to the post with its tag.")
WIRES = [("TALK", "#b5392c", "plain"), ("CALL", "#d9a63a", "bands"), ("BELL", "#3f74b8", "line"), ("LAMP", "#d8d2c0", "dots")]        # tag, colour, pattern
AFTER = (1, "There you are.")
INTRO_END = ("END OF THE INTRO", "The line holds. The next scene starts here once it's built.")
PAUSED = ("PAUSED", "Leaving takes you back to the menu. The intro starts over next time.")
