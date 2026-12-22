"""Small signs for the drive: where to, who to pick up, the car's state, the next turn. One drawing each on a 24 x 24 grid, solid shapes with cut-outs, no gradients.
icon(name, size) gives a whole SVG; mark(name, x, y, size) gives a group to put inside another picture. Signs that say "go here" use the game's one
accent colour, signs about the car are cream; pass col to change that (red when the engine is failing, for instance)."""
from art_hud import ACCENT, EDGE
from kit import CREAM
GO, CAR = ACCENT, CREAM
ICONS = {                                # name: (colour, outline); shapes overlap nowhere, holes come from the even-odd rule
    "house": (GO, "M12 2.9L2.2 11.4L3.9 13.3L5.4 12V20.8H10V15.2H14V20.8H18.6V12L20.1 13.3L21.8 11.4L18.4 8.4V4.2H15.6V6Z"),
    "pickup": (GO, "M10.3 2.4A2.9 2.9 0 1 1 10.29 2.4ZM5.8 21.6V13.4C5.8 11 7.3 9.5 9.6 9.5H12.6L17.4 3.5L19.8 5.4L14.8 11.8V21.6H11.6V16.6H9V21.6Z"),
    "car": (CAR, "M1.8 16.6V13.4C1.8 12.6 2.2 12.1 3 11.9L5.6 11.2L8.2 7.3C8.5 6.9 8.9 6.7 9.4 6.7H14.6C15.1 6.7 15.5 6.9 15.8 7.3L18.7 11L21 11.6C21.8 11.8 22.2 12.3 22.2 13.1V16.6H20.6A2.9 2.9 0 0 0 14.8 16.6H9.2A2.9 2.9 0 0 0 3.4 16.6ZM9.5 8.4L7.6 11.2H11.2V8.4ZM12.7 8.4V11.2H16.6L14.4 8.4ZM6.3 14.7A1.9 1.9 0 1 1 6.29 14.7ZM17.7 14.7A1.9 1.9 0 1 1 17.69 14.7Z"),
    "fuel": (CAR, "M4.6 21.2V4.6C4.6 3.5 5.3 2.8 6.4 2.8H12C13.1 2.8 13.8 3.5 13.8 4.6V12H14.6C16.1 12 17 12.9 17 14.4V17.3C17 17.9 17.3 18.2 17.8 18.2C18.3 18.2 18.6 17.9 18.6 17.3V10.4L16.2 7.9V5.2L17.5 3.9L21 7.5V17.3C21 19.2 19.7 20.5 17.8 20.5C15.9 20.5 14.6 19.2 14.6 17.3V14.4H13.8V21.2ZM6.8 5.2V9.6H11.6V5.2Z"),
    "engine": (CAR, "M7.6 4.6H14.4V6.8H12.2V8.4H15L17.2 10.6H18.6V9H21.8V18H18.6V16.4H17.4L15.2 19.4H7.8L5.6 17.2V14.6H4.2V17H1.8V9.8H4.2V12.2H5.6V8.4H9.8V6.8H7.6ZM12.6 10.2L8.6 14.6H11L10 17.4L14.2 12.9H11.8Z"),
    "left": (GO, "M14.4 21.2V13.4C14.4 9.9 12.4 8 9 8H8.4V4.1L2 9.8L8.4 15.5V11.6H9C10.1 11.6 10.7 12.2 10.7 13.4V21.2Z"),
    "right": (GO, "M9.6 21.2V13.4C9.6 9.9 11.6 8 15 8H15.6V4.1L22 9.8L15.6 15.5V11.6H15C13.9 11.6 13.3 12.2 13.3 13.4V21.2Z"),
    "straight": (GO, "M10.1 21.2V10.8H5.6L12 2.6L18.4 10.8H13.9V21.2Z"),
    "arrive": (GO, "M4.6 2.6H7.2V3.9H20.4L17.3 8.4L20.4 12.9H7.2V21.4H4.6Z"),
}
def _draw(name, col, outline):
    c, d = ICONS[name]; under = '<path d="%s" fill="%s" stroke="%s" stroke-width="2.6" stroke-linejoin="round"/>' % (d, EDGE, EDGE) if outline else ""
    return under + '<path d="%s" fill="%s" fill-rule="evenodd"/>' % (d, col or c)
def icon(name, size=24, col=None, outline=True):
    """the sign on its own, with room for its dark outline; centre = size / 2 + 1.5 units of the grid"""
    k = size / 24; w = size + 3 * k; return '<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" viewBox="-1.5 -1.5 27 27">%s</svg>' % (w, w, _draw(name, col, outline))
def mark(name, x, y, size=24, col=None, outline=True):
    """the sign inside another picture; x, y = its top left corner"""
    return '<g transform="translate(%g %g) scale(%g)">%s</g>' % (x, y, size / 24, _draw(name, col, outline))
