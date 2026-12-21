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

HANDOFF = ("THE INTRO STARTS HERE", "The opening isn't built yet, so the game stops at this point.",
           "It picks up from the New Game picture: Marcus in the pit at Gant Yard, twenty minutes before the end of his shift, when his phone rings.")
