"""Gant Yard station: every measurement the renderer and the game share. Metres; x runs east along the platform, y north
towards the train, z = 0 is the platform floor. Change a number here and both the pictures and the collision follow."""
PPM = 52                                 # picture units per metre on the platform
ZOOM = 0.87                              # the pictures are shown at this size, which leaves room for the street beside the platform
DECK = (0.0, 46.0, -0.6, 9.9)            # x0, x1, y0, y1 covered by the platform pictures
DROP = 6.5                               # the street lies this far below the platform
FAR = 0.8                                # so it is drawn at 80 percent, and scrolls at 80 percent of the camera's speed
STREET = (-2.8, 48.8, -6.6, 9.0)         # street covered by pictures, in street metres
LEAN = 8.5                               # the camera leans this many degrees south of straight down, so walls show a sliver of their south face
CAM_X = (10.62, 35.38); CAM_Y = (1.2, 1.4)          # how far the camera may go

EDGE = 3.7                               # north edge of the platform, where the gap to the train begins
WALK = (0.45, 39.55, 0.45, 3.38)         # where feet may go
STAIR = (1.3, 0.45, 4.7, 1.75)
CANOPY = (8.8, 24.6, -0.45, 2.45)        # roof over the back of the platform: x0, x1, y0, y1
COLUMNS = [10.2, 14.4, 18.6, 22.8]       # canopy columns, all on y = 0.28
# platform lamps: x, y, height, strength, colour temperature, kind (c under the canopy, p on a post, f on a post and failing)
LAMPS = [(12.3, 1.45, 2.75, 1.0, 3400, "c"), (16.5, 1.45, 2.75, 0.85, 3200, "c"), (20.7, 1.45, 2.75, 1.0, 3400, "c"),
         (6.3, 1.5, 3.3, 0.9, 3500, "p"), (28.6, 1.5, 3.3, 0.8, 3500, "f"), (34.2, 1.5, 3.3, 1.15, 3500, "p"), (39.0, 1.5, 3.3, 0.8, 3300, "p")]
# things you walk round: x0, y0, x1, y1 (ground footprint, already grown by the width of a person)
# Upright things come first. A lamp post stands at the railing (y 0.16) and its arm hangs above head height, so only its foot is solid
SOLIDS = [(l[0] - 0.38, 0.0, l[0] + 0.38, 0.72) for l in LAMPS if l[5] != "c"] + [(x - 0.4, 0.0, x + 0.4, 0.72) for x in COLUMNS] + [
    (4.45, 0.3, 4.93, 0.75), (4.45, 1.45, 4.93, 2.05),               # the two posts at the open end of the stair railing; the way down lies between them
    (25.1, 0.0, 26.0, 2.02),             # snow shovel standing out from the salt box
    (32.02, 1.72, 32.83, 2.42),          # work lamp on its stand
    (15.08, 3.0, 15.98, 3.7),            # lid of the junction box, open across the edge
    (0.0, 0.3, 4.55, 2.05),              # stairwell and its railing; its open end faces east
    (16.55, 0.0, 19.45, 1.25),           # bench
    (20.15, 0.0, 21.25, 1.15),           # bin
    (25.4, 0.0, 27.3, 1.45),             # salt box
    (30.15, 0.75, 31.85, 1.95),          # tool trolley
    (36.1, 0.0, 38.7, 0.95), (38.1, 0.0, 39.0, 0.99),                # ladder and barrier along the railing, and the cone beside them
]
CARS_X = [(7.0, 21.2), (22.1, 36.3)]     # the train: rear car, front car (the front faces east)
TRAIN_Y = (3.84, 6.48)
CALL_LAMPS = [8.6, 13.0, 17.4, 23.7, 28.1, 32.5]                 # the small lamps along the side that show which cars can hear the cab
# places to look: x, y to stand at, key
SPOTS = [(35.4, 3.2, "cab"), (30.6, 3.2, "fuse"), (26.2, 3.2, "door"), (21.65, 3.2, "plug"), (15.0, 3.2, "box"), (9.2, 3.2, "speaker")]
FAULT = 5                                # number of the spot that holds the fault
# street traffic keeps to the right, in street metres: lane axis position, direction (90 east, 270 west, 0 north, 180 south)
LANES = [(-5.05, 90), (-2.3, 270), (45.1, 0), (41.4, 180)]        # the widest vehicle is 2.68 m from mirror to mirror; two lanes side by side need at least that
STOP = [36.3, 50.3, -9.4, 1.9]           # middle of the painted stop line on each lane, along its axis
CROSSWALKS = [(38.2, 1.1, "x"), (48.3, 0.9, "x"), (-0.25, 0.65, "y")]              # middle, half width, axis; the one south of the avenue is outside the picture
ISLAND = (42.95, 43.55, 0.6, 9.4)        # raised strip between the cross street's lanes; the signal mast stands on its south end
MAST = (43.25, 0.95)                     # one mast carries the signals of all four directions
STREET_LAMPS = [(2, -6.9), (13, -6.9), (24, -6.9), (35, -6.9), (47.6, -6.9), (9.5, 11.0), (24, 11.0), (37.6, 11.0)]

# the junction box close-up, in screen pixels (960 x 540, y down)
BOX_ROWS = (142, 216, 290, 364)          # one wire per row
BOX_L, BOX_R = 292, 668                  # x of the clamps the wires come out of, and of the posts they belong on
