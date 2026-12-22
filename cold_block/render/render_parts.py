"""Which parts of the district are rendered and how each is cut into ground tiles; shared by district.py and export_district.py."""
# name, x0, x1, y0, y1 in metres, pixels per picture unit at zoom 1 (finer where Marcus walks)
PARTS = [("gant1", 0, 48, 0, 38, 1.4), ("gant2", 48, 96, 0, 38, 1.15), ("gant3", 96, 132, 0, 38, 1.15), ("corner_s", 132, 190, 0, 38, 1.15), ("hall", 132, 190, 38, 87, 1.25),
         ("corner_n", 132, 190, 87, 137, 1.15), ("alder3", 96, 132, 87, 129, 1.15), ("alder2", 60, 96, 87, 129, 1.15), ("alder1", 0, 24, 87, 129, 1.15), ("house", 24, 60, 87, 137, 1.45)]
def grid(x0, x1, y0, y1, nx, ny): return [(x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny) for j in range(ny)[::-1] for i in range(nx)]
ROWS = {"gant1": grid(0, 48, 0, 38, 2, 2), "gant2": grid(48, 96, 0, 38, 2, 2), "gant3": grid(96, 132, 0, 38, 2, 2), "corner_s": grid(132, 190, 0, 38, 3, 2), "hall": grid(132, 190, 38, 87, 3, 2), "corner_n": grid(132, 190, 87, 137, 3, 2),
        "alder3": grid(96, 132, 87, 129, 2, 2), "alder2": grid(60, 96, 87, 129, 2, 2), "alder1": grid(0, 24, 87, 129, 1, 2), "house": grid(24, 60, 87, 137, 2, 2)}
