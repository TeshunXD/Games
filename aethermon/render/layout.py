"""The first area: the town and Route 1 as one valley. Metres, x to the east, y to the north. Everything else (render, collision, game) reads this.

The valley is closed by canyon walls, so there is no forest around the edge to hide the end of the map. Every door faces south, towards the camera.
The way through: home -> the plaza -> the dig in the north wall -> the lab on its terrace -> back over the bridge -> Route 1, round the mesa -> the gate."""
W, H = 150, 86
LEAN = 28                                   # the camera leans this far south, enough to see a front door and who stands in it
VALLEY = [(5, 14), (22, 7), (46, 10), (66, 8), (84, 5), (100, 9), (120, 7), (141, 12), (146, 28), (144, 46), (147, 62), (140, 73), (122, 72), (116, 76), (108, 76), (102, 69), (92, 72), (82, 75), (73, 73), (70, 82), (62, 82), (60, 71), (44, 69), (24, 70), (9, 62), (4, 44), (8, 28)]
MESA = [(27, 36), (40, 33), (55, 36.5), (67, 41), (74, 42.5), (82, 42.5), (84, 48), (82, 55), (74, 55.5), (66, 53), (54, 54), (38, 52), (26, 48)]          # the rock Route 1 goes round. It runs into the river, so there is no short cut along the bank
RIVER = [(80, 80), (79.5, 70), (81, 60), (84, 50), (83, 40), (81, 30), (84, 18), (83, 4), (83, -4)]; RIVER_W = 6.4
BRIDGE = (76.6, 88.4, 35.6, 3.6)            # x0, x1, y, width
BRICK = [([(88, 35.6), (100, 34.5), (112, 35.5), (118, 36)], 3.4), ([(118, 36), (125, 35), (131, 34.2)], 3.0), ([(118, 36), (117, 46), (113, 56), (111, 62)], 3.0), ([(118, 36), (118, 27), (112, 21), (100, 19.5)], 2.8), ([(118, 27), (130, 21)], 2.8),
         ([(117, 46), (128, 48), (134, 52), (134, 59.6)], 3.4), ([(101, 39.6), (101, 35)], 2.0), ([(131, 38.6), (131, 34.2)], 2.0), ([(100, 22.6), (100, 19.5)], 1.8), ([(131, 24.6), (130, 21)], 1.8), ([(96, 52.6), (98, 49), (108, 48), (116, 47)], 1.9)]
PLAZA = (118, 36, 5.6)
DIRT = [([(77, 35.6), (68, 33), (58, 27), (44, 23), (28, 23), (17, 31), (15, 43), (19, 55), (31, 60.5), (47, 61.5), (60, 63), (66, 69), (66, 80)], 3.6), ([(111, 60.5), (111, 74)], 5.0)]
TALL_GRASS = [(50, 19.5, 6, 3.6), (35, 18.5, 5, 3.4), (11.6, 38, 3.2, 6), (21, 41, 2.6, 5), (40, 64.4, 6, 3.0), (52, 58.6, 5, 2.2), (65, 27.2, 4, 3), (68.6, 71.5, 2.0, 2.6)]      # x, y, half width, half depth. They reach into the track, never right across it
POND = (62, 17.2, 4.4, 2.7)                  # x, y, half width, half depth
GATE = (66, 78, 9.2)                         # x, y, how far the wall runs across the gully
HOUSES = {  # centre x, front wall y, width, depth, storeys, wall, roof, trim, seed
    "home": (101, 40, 11, 7.6, 2, "#69506a", "#5c6148", "#eadfc4", 1), "jake": (131, 39, 9.6, 7, 2, "#3f6076", "#5b4336", "#efe8d8", 2), "south": (100, 23, 9, 6.6, 1, "#c9983f", "#54483f", "#f0e8d6", 3),
    "east": (131, 25, 9.4, 6.6, 1, "#5d7a55", "#6b3a2c", "#ece5d5", 4), "north": (96, 53, 8.6, 6.4, 1, "#d8cdb6", "#33505a", "#7a4632", 5)}
LAB = (134, 60, 17, 8)                       # centre x, front y, width, depth
CAVE = (111, 75.4)
TREES = [("pine", 91, 60, 0), ("maple", 92, 29, 1), ("maple", 109.5, 41, 0), ("pine", 123.5, 44, 1), ("maple", 139, 30, 2), ("pine", 141, 41, 0), ("maple", 122.5, 62, 1), ("pine", 124, 67, 1), ("maple", 109, 14, 2), ("pine", 91, 13, 0), ("pine", 121, 12, 1),
         ("maple", 137, 17, 0), ("pine", 73, 45, 1), ("maple", 74, 25, 2), ("pine", 73, 17, 0), ("maple", 58, 14, 0), ("pine", 24, 13, 1), ("maple", 11, 22, 1), ("pine", 10, 53, 0), ("maple", 25, 66, 2), ("pine", 56, 68, 1), ("maple", 73, 62, 0), ("pine", 38, 43, 0), ("maple", 52, 45, 1), ("pine", 58, 47, 1)]
RUINS = (32.5, 13.4)                          # a ring of old carved stones south of the track
CAMP = (13.2, 49.5)                          # last night's camp inside the west bend
CART = (30, 57.2)                            # the cart that lost a wheel
LOOKOUT = (50.5, 66.4)                       # the surveyors at work under the north wall
SIGNS = [("bridge_east", 90.4, 38.9, ["MESA TRACK"], "<"), ("bridge_west", 73.8, 38.9, ["MESA TRACK", "MIND THE TALL GRASS"], ""), ("dig", 107.2, 66.6, ["OLD DIG", "KEEP OUT"], ""), ("lab", 129.9, 56.4, ["FIELD LAB"], ">"), ("lane", 120.4, 49.3, ["DIG", "LAB"], "^>")]

# ------------------------------------------------------------------ rooms: metres from the south west corner of each picture. "at" lists what stands on the floor as x0, y0, x1, y1
WALL = 2.6                                   # height of a room's north wall
ROOMS = {
    "bedroom": dict(w=11, h=9, x0=.3, x1=10.7, y0=.3, y1=7.4, door=None, at=dict(bed=(.55, 4.75, 2.15, 7.2), night=(2.4, 6.55, 3.05, 7.2), telescope=(4.25, 6.35, 4.85, 6.95), books=(5.35, 6.9, 7.05, 7.4), desk=(7.45, 6.55, 9.15, 7.4), chair=(8.0, 5.85, 8.55, 6.35),
        wardrobe=(.3, 2.0, .95, 3.5), trunk=(.5, .55, 1.7, 1.25), basket=(2.2, .5, 2.85, 1.1), stairs=(9.25, 1.4, 10.7, 4.6), rail=(9.05, 1.3, 9.25, 4.5))),
    "kitchen": dict(w=14, h=10.5, x0=.3, x1=13.7, y0=.3, y1=8.8, door=(6.4, 7.7), at=dict(stairs=(.3, 5.4, 1.8, 8.8), counter=(3.0, 8.1, 8.3, 8.8), fridge=(8.4, 7.95, 9.25, 8.8), table=(4.0, 4.7, 6.4, 5.9), stool1=(4.35, 6.05, 4.8, 6.45), stool2=(5.6, 6.05, 6.05, 6.45), stool3=(4.35, 4.15, 4.8, 4.55), stool4=(5.6, 4.15, 6.05, 4.55),
        stove=(10.5, 7.95, 12.0, 8.8), sofa=(12.55, 3.1, 13.6, 5.7), low=(10.7, 3.8, 11.7, 5.0), armchair=(10.0, 1.5, 11.0, 2.5), cabinet=(.3, 1.9, .85, 4.1), boots=(8.1, .35, 9.4, .75), crates=(12.4, .5, 13.6, 1.5))),
    "lab": dict(w=22, h=15.25, x0=.3, x1=21.7, y0=.3, y1=13.7, door=(10.0, 12.0), at=dict(shelves=(.5, 13.1, 5.6, 13.7), sink=(5.9, 12.95, 7.4, 13.7), desk=(12.3, 12.6, 14.9, 13.7), machine=(16.2, 11.6, 19.8, 13.7), cabinet=(20.7, 10.4, 21.7, 13.0), table=(9.2, 9.7, 12.8, 10.6), plants=(.4, 2.2, 1.5, 8.6), plants2=(3.0, 3.0, 4.0, 7.4),
        bench=(20.5, 3.0, 21.7, 8.4), stool=(19.75, 5.4, 20.25, 5.9), finds=(17.6, .5, 20.6, 1.6), pots=(5.2, .4, 6.4, 1.2), board=(17.2, 8.9, 18.9, 9.5))),
}
SPOTS = {
    "valley": dict(home_door=(101, 39.2), jake_door=(131, 38.2), south_door=(100, 22.2), east_door=(131, 24.2), north_door=(96, 52.2), lab_door=(134, 58.8), dig=(111, 71.2), dig_mom=(109.9, 72.6), dig_dad=(112.2, 72.7), plaza=(118, 32.8), lane=(113.6, 54.5), jake_meet=(103.6, 35.2),
        bridge_w=(75.4, 35.6), bridge_e=(89.4, 35.6), ruins=(32.5, 15.2), pond=(62, 21.2), camp=(16.2, 49.0), cart=(30, 59.6), lookout=(50.5, 63.6), gate=(66, 76.4)),
    "bedroom": dict(bed=(1.35, 5.75), stand=(3.0, 5.4), stairs=(9.95, 4.95), desk=(8.9, 6.15), map=(7.2, 6.15), books=(6.2, 6.4), clock=(2.75, 6.0)),
    "kitchen": dict(stairs=(1.05, 5.0), door=(7.05, .9), table=(7.0, 5.3), sofa=(12.1, 4.4)),
    "lab": dict(door=(11, .9), prof=(11, 11.1), table=(11, 9.2), mom=(14.0, 9.6), dad=(15.0, 8.8), jake=(8.0, 9.2), battle=(11, 5.2), battle_boy=(8.6, 4.8), battle_jake=(13.6, 5.6), aide1=(2.3, 5.4), aide2=(19.2, 6.6)),
}
