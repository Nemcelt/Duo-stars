"""The green, red and blue circuits: one model drawn after the base game's icons,
look 5 chosen by the owner on 2026-12-30 (only the colour tells them apart)."""

import math

from . import P, mat, picture, group, prism, light, rim


def traces(m, z, material, pattern):
    for (x0, y0, x1, y1) in pattern:
        length = math.hypot(x1 - x0, y1 - y0)
        a = math.atan2(y1 - y0, x1 - x0)
        m.box((length, 0.018, 0.006), ((x0 + x1) / 2, (y0 + y1) / 2, z), material, 0, rotation=(0, 0, a))


COLORS = {"green": (0.012, 0.30, 0.006), "red": (0.50, 0.004, 0.008), "blue": (0.006, 0.075, 0.72)}
OUTLINE = [(0.5, 0.36), (0.5, -0.36), (-0.33, -0.36), (-0.33, -0.13), (-0.5, -0.13), (-0.5, 0.36)]
TOP = 0.15  # height of the board's upper face
VIEW = (0, 64)  # almost from above, as the base game's icons


def circuit(m, color):
    """The three circuits: one model after the base game's (notched board, three
    pads, stepped tracks and rings) on a black base, only the colour changes."""
    p = P(m)
    gold = mat("circuit_gold", (1.0, 0.62, 0.18), 0.6, 0.27)
    board = mat("circuit_" + color, COLORS[color], 0.0, 0.3)
    groove = mat("circuit_groove_" + color, tuple(0.35 * v for v in COLORS[color]), 0.0, 0.5)
    prism([(1.045 * x, 1.145 * y) for x, y in OUTLINE], -0.05, 0.045, (0, 0, 0), p["plastic_black"], bevel=0.012)
    prism([(x, 1.08 * y) for x, y in OUTLINE], 0, TOP, (0, 0, 0), board, bevel=0.022)
    z = TOP + 0.02
    for path in (((-0.3, 0.308), (0.13, 0.308), (0.13, 0.124), (0.3, 0.124)),
                 ((-0.3, 0.151), (-0.005, 0.151), (-0.005, -0.049), (0.3, -0.049)),
                 ((-0.3, -0.011), (-0.14, -0.011), (-0.14, -0.162), (-0.08, -0.227), (0.3, -0.227))):
        m.box((0.185, 0.127, 0.1), (-0.375, path[0][1], z), gold, 0.018)
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            with group(m, ((x0 + x1) / 2, (y0 + y1) / 2, z), (0, 0, math.atan2(y1 - y0, x1 - x0))):
                m.cyl(0.03, math.hypot(x1 - x0, y1 - y0), (0, 0, 0), gold, axis="x", vertices=20, bevel=0)
        for x, y in path[1:-1]:
            m.sphere(0.03, (x, y, z), gold)
        m.torus(0.052, 0.027, (0.352, path[-1][1], z), gold)
        m.cyl(0.03, 0.01, (0.352, path[-1][1], TOP + 0.006), p["plastic_black"], vertices=20, bevel=0)
    for x, y, w in ((0.02, 0.243, 0.16), (-0.1, 0.081, 0.13), (0.1, -0.138, 0.3), (0.12, 0.038, 0.24), (0.08, -0.324, 0.46)):
        m.box((w, 0.014, 0.006), (x, y, TOP), groove, 0)
    m.box((0.2, 0.14, 0.05), (0.335, 0.283, z), p["plastic_black"], 0.012)  # the small chip
    for k in range(3):
        m.box((0.024, 0.092, 0.02), (0.285 + 0.05 * k, 0.283, TOP + 0.045), gold, 0.004)
    for x, y in ((-0.275, -0.329), (0.45, -0.335)):  # screws
        m.cyl(0.026, 0.03, (x, y, TOP + 0.01), p["silver"], vertices=16, bevel=0.005)
    for k in range(6):  # contacts on the right edge
        m.box((0.07, 0.038, 0.05), (0.535, -0.184 + 0.067 * k, 0.075), gold, 0.006)
    light(m, "AREA", (-1.7, -2.0, 2.6), 26, (1, 0.98, 0.94), 0.7)
    rim(m, 45)


@picture("item-electronic-circuit", VIEW)
def electronic_circuit(m):
    circuit(m, "green")


@picture("item-advanced-circuit", VIEW)
def advanced_circuit(m):
    circuit(m, "red")


@picture("item-processing-unit", VIEW)
def processing_unit(m):
    circuit(m, "blue")
