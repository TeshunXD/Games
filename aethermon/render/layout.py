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
         ([(117, 46), (128, 48), (134, 52), (134, 56)], 3.4), ([(101, 39.6), (101, 35)], 2.0), ([(131, 38.6), (131, 34.2)], 2.0), ([(100, 22.6), (100, 19.5)], 1.8), ([(131, 24.6), (130, 21)], 1.8), ([(96, 52.6), (98, 49), (108, 48), (116, 47)], 1.9)]
PLAZA = (118, 36, 5.6)
DIRT = [([(77, 35.6), (68, 33), (58, 27), (44, 23), (28, 23), (17, 31), (15, 43), (19, 55), (31, 60.5), (47, 61.5), (60, 63), (66, 69), (66, 80)], 3.6), ([(111, 60.5), (111, 74)], 5.0)]
TALL_GRASS = [(50, 17.5, 6, 3), (35, 16.5, 5, 3.2), (9.5, 36, 2.6, 6), (22, 41, 2.4, 5), (40, 65.6, 6, 2.4), (52, 57.6, 5, 1.8), (66, 26, 4, 3)]
HOUSES = {  # centre x, front wall y, width, depth, storeys, wall, roof, trim, seed
    "home": (101, 40, 11, 7.6, 2, "#8e2a20", "#4d5259", "#e9e2d2", 1), "jake": (131, 39, 9.6, 7, 2, "#3f6076", "#5b4336", "#efe8d8", 2), "south": (100, 23, 9, 6.6, 1, "#c9983f", "#54483f", "#f0e8d6", 3),
    "east": (131, 25, 9.4, 6.6, 1, "#5d7a55", "#6b3a2c", "#ece5d5", 4), "north": (96, 53, 8.6, 6.4, 1, "#d8cdb6", "#33505a", "#7a4632", 5)}
LAB = (134, 60, 17, 8)                       # centre x, front y, width, depth
CAVE = (111, 75.4)
TREES = [("pine", 91, 60, 0), ("maple", 92, 29, 1), ("maple", 109.5, 41, 0), ("pine", 123.5, 44, 1), ("maple", 139, 30, 2), ("pine", 141, 41, 0), ("maple", 122.5, 62, 1), ("pine", 124, 67, 1), ("maple", 109, 14, 2), ("pine", 91, 13, 0), ("pine", 121, 12, 1),
         ("maple", 137, 17, 0), ("pine", 73, 45, 1), ("maple", 74, 25, 2), ("pine", 73, 17, 0), ("maple", 58, 14, 0), ("pine", 24, 13, 1), ("maple", 11, 22, 1), ("pine", 10, 53, 0), ("maple", 25, 66, 2), ("pine", 56, 68, 1), ("maple", 73, 62, 0), ("pine", 38, 43, 0), ("maple", 52, 45, 1), ("pine", 58, 47, 1)]
