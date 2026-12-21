"""Names, places and menu text for the game. Rename or rewrite things here; nothing else holds story text."""

TITLE = "COLD BLOCK"
LOGO = ("COLD", "BLOCK", 2)            # two lines; index of the letter in the second line that has the lit window in it
CITY = "Port Solana"
FILE = "Cold_Block"                    # build file name

TABS = ("Story", "The City")

# main menu tiles: label, detail line, badge (None = a number read from the game state)
TILES = [
    ("NEW GAME", "Marcus Vale, end of the night shift", "Story"),
    ("CONTINUE", "Pick up where you left off", "Saved game"),
    ("COLLECTIBLES", "Danny's last roll of film", None),
    ("PROGRESS", "Story, jobs, money and time", None),
    ("SETTINGS", "Sound, brightness and motion", "6 options"),
]
NO_SAVE = ("No saved game yet", "Unavailable", "NO SAVE YET")          # detail line, badge, note on the tile

# the city page: name, short line, description, (map x, y) on the 586 x 305 map, group
DISTRICTS = [
    ("TAMARACK", "Marcus's block", "Brick three-flats and back porches, with a train past the kitchen window every nine minutes. Marcus and Danny grew up here. Everybody knows what happened on the corner. Nobody saw it."),
    ("FOUNDRY FLATS", "Half of it is empty lots", "The mills shut and the houses came down after them. Lot 40 started here as four friends keeping cars safe for tips. They have not been that for a long time."),
    ("SAINT ODILE", "The parish", "Bakeries, a boxing gym, two funeral homes. The Tollmen drink here and call it a social club. Weddings on Saturday, funerals most other days."),
    ("GANT YARD", "Night shift", "Train sheds and repair pits. Marcus has fixed brakes here for eleven years. The pay is steady and the coffee is a disciplinary matter."),
    ("MERIDIAN", "Downtown", "Towers, lawyers and lake views. People up here never say what they are paying for. They say they want it handled."),
    ("FALLOW BEACH", "The frozen lakefront", "A shut bathhouse and a mile of empty parking. No one comes from November to April, so this is where people come to talk."),
]
OUTSIDE = [
    ("DUNMORE", "Steel town down the shore", "One furnace still runs. The union hall rents by the hour, and no one asks what for."),
    ("HOLLOWAY COUNTY", "An hour of flat fields", "Grain silos, two motels and a gun show every other Sunday. You can see a car coming for ten minutes."),
    ("KESTREL LAKE", "Cabins for people with lawyers", "Judges and contractors keep places here. In winter the ice is a foot thick, and there is one plowed road."),
    ("STANNARD", "The state prison", "A prison and the town that works for it. Visiting is Sunday, nine to three. Bring quarters for the machines."),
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

HANDOFF = ("THE INTRO STARTS HERE", "This is where the opening will play. It isn't built yet, so the game stops at this point.",
           "It will pick up from this picture: Marcus on the platform after a night shift, waiting for the first train home, a few minutes before his phone rings.")
