"""The drive home: every measurement the renderer and the game share. Metres; x runs east, y north, z = 0 is the road.
A C-shaped route: east along Gant Avenue from the station stairs, north up Halloran Street, west along Alder Street to Ray's house.
Change a number here and both the pictures and the collision follow."""
LEAN = 18.0                              # the camera leans this many degrees south, so house fronts that face south show
PPM = 40                                 # picture units per metre at zoom 1
ZOOM_FOOT, ZOOM_CAR = 1.0, 0.58          # on foot, and at full speed in the car
WORLD = (0.0, 190.0, 0.0, 142.0)         # x0, x1, y0, y1; nothing outside is ever seen

# roads: name, axis, centre line, from, to. Two lanes, a parking lane each side, then a sidewalk
ROADS = [("GANT AVE", "x", 18.0, 0.0, 190.0), ("HALLORAN ST", "y", 162.0, 0.0, 142.0), ("ALDER ST", "x", 108.0, 0.0, 190.0)]
LANE = 1.75                              # middle of a lane, from the centre line; traffic keeps right
ROAD_HALF, WALK_W = 5.9, 3.2             # kerb from the centre line; width of the sidewalk
# where a road leaves the playable part it is closed by something real (plow bank, works barrier, parked truck): x0, y0, x1, y1
CLOSED = [(0.0, 12.1, 4.0, 23.9), (176.0, 12.1, 179.0, 23.9), (156.1, 2.0, 167.9, 5.0), (156.1, 122.0, 167.9, 125.0), (176.0, 102.1, 179.0, 113.9), (10.0, 102.1, 13.0, 113.9)]

STAIRS = (14.0, 26.0)                    # Marcus steps off the station stairs here; the station and tracks stand over the north side of Gant Avenue
CAR_START = (24.0, 13.3, 90)             # his car at the south kerb of Gant Avenue: x, y, heading (90 east, 0 north)
ALLEY = (167.9, 60.0, 184.0, 65.0)       # opens onto the east side of Halloran Street; Ray is thrown out of it
RAY_LANDS = (166.3, 62.5)
PICKUP = (163.75, 57.0)                  # where the car stops for him, heading north
HOUSE = (38.0, 126.5, 47.0, 139.0)       # Ray's two-flat, north side of Alder Street, front to the south; the yard lies between it and the sidewalk
PARK = (42.5, 112.0)                     # where the car stops in front of it, heading west
GATE = (42.5, 117.2)                     # gap in the yard fence at the sidewalk
PORCH = (40.6, 123.7, 44.4, 126.5)       # front porch, up five steps from the yard; the open front door is at its back
DOOR = (42.5, 126.5)

# filled in by the street renderer: things that block feet and cars, x0, y0, x1, y1 (true footprint, not grown)
SOLIDS = []
# street lamps, x, y, reach in metres, strength 0-1: light on cars and people follows these
LAMPS = []
