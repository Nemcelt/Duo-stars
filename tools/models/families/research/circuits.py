"""Circuits: three silhouettes (a small square board, a stacked double board,
a processor package), so they never read as the Duo tier boards."""

import math

from . import P, mat, lit, picture, group, slab, glow_light, rim


def chip(m, w, d, location, pins=6):
    p = P(m)
    x, y, z = location
    m.box((w, d, 0.06), (x, y, z + 0.03), p["plastic_black"], 0.01)
    for k in range(pins):
        t = -w / 2 + w * (k + 0.5) / pins
        for s in (-1, 1):
            m.box((0.025, 0.07, 0.02), (x + t, y + s * (d / 2 + 0.02), z + 0.012), p["solder"], 0.003)
    m.cyl(0.015, 0.005, (x - w / 2 + 0.04, y - d / 2 + 0.04, z + 0.061), p["steel"], vertices=12, bevel=0)


def traces(m, z, material, pattern):
    for (x0, y0, x1, y1) in pattern:
        length = math.hypot(x1 - x0, y1 - y0)
        a = math.atan2(y1 - y0, x1 - x0)
        m.box((length, 0.018, 0.006), ((x0 + x1) / 2, (y0 + y1) / 2, z), material, 0, rotation=(0, 0, a))


@picture("item-electronic-circuit", (10, 55))
def electronic_circuit(m):
    p = P(m)
    board = mat("pcb_green", (0.05, 0.32, 0.08), 0.0, 0.45)
    slab(m, 0.85, 0.85, 0.05, (0, 0, 0), board, r=0.05)
    traces(m, 0.052, p["copper"], [(-0.38, y, -0.18, y) for y in (-0.1, 0.0, 0.1)] +
           [(0.18, y, 0.38, y) for y in (-0.1, 0.0, 0.1)] + [(-0.3, -0.3, 0.3, -0.3), (-0.3, 0.32, 0.3, 0.32)])
    chip(m, 0.34, 0.3, (0, 0, 0.05))
    for x in (-0.28, 0.28):  # copper coils
        m.torus(0.06, 0.025, (x, 0.26, 0.09), p["copper"], rotation=(math.pi / 2, 0, 0))
    m.cyl(0.05, 0.12, (0.3, -0.27, 0.11), mat("capacitor_blue", (0.12, 0.2, 0.55), 0.3, 0.4), vertices=20)
    m.sphere(0.03, (-0.3, -0.28, 0.07), lit("led_amber", (1.0, 0.6, 0.15), 3))
    rim(m, 40)


@picture("item-advanced-circuit", (10, 50))
def advanced_circuit(m):
    p = P(m)
    board = mat("pcb_red", (0.42, 0.05, 0.04), 0.0, 0.45)
    for level, z in enumerate((0.0, 0.2)):
        slab(m, 0.88, 0.82, 0.045, (0, 0, z), board, r=0.04)
        traces(m, z + 0.047, p["copper"], [(-0.4, y, 0.4, y) for y in (-0.3, 0.3)] + [(x, -0.3, x, 0.3) for x in (-0.38, 0.38)])
    for x in (-0.38, 0.38):  # brass spacers
        for y in (-0.34, 0.34):
            m.cyl(0.03, 0.2, (x, y, 0.12), p["brass"], vertices=12)
    chip(m, 0.28, 0.24, (-0.17, 0.02, 0.245), pins=5)
    chip(m, 0.2, 0.18, (0.2, 0.12, 0.245), pins=4)
    m.box((0.18, 0.1, 0.04), (0.2, -0.2, 0.265), p["gold"], 0.01)
    chip(m, 0.24, 0.2, (0.05, -0.05, 0.045), pins=4)  # under the top board
    m.sphere(0.03, (-0.33, -0.3, 0.27), lit("led_red", (1.0, 0.25, 0.15), 3))
    rim(m, 40)


@picture("item-processing-unit", (10, 55))
def processing_unit(m):
    p = P(m)
    ceramic = mat("cpu_ceramic", (0.07, 0.12, 0.32), 0.1, 0.4)
    slab(m, 0.88, 0.88, 0.07, (0, 0, 0), ceramic, r=0.04)
    for k in range(9):  # gold pads on the four edges
        t = -0.36 + 0.09 * k
        for s in (-1, 1):
            m.box((0.04, 0.06, 0.012), (t, s * 0.4, 0.072), p["gold"], 0.002)
            m.box((0.06, 0.04, 0.012), (s * 0.4, t, 0.072), p["gold"], 0.002)
    slab(m, 0.56, 0.56, 0.07, (0, 0, 0.07), p["silver"], r=0.05)
    core = lit("cpu_core", (0.25, 0.6, 1.0), 2.0)
    m.box((0.36, 0.05, 0.02), (0, 0, 0.145), core, 0.005)
    m.box((0.05, 0.36, 0.02), (0, 0, 0.145), core, 0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.06, 0.06, 0.02), (sx * 0.12, sy * 0.12, 0.145), core, 0.005)
    m.cone(0.05, 0.0, 0.01, (-0.36, -0.36, 0.075), p["gold"], vertices=3)
    glow_light(m, (0, -0.2, 0.4), (0.25, 0.6, 1.0), 6)
    rim(m, 40)
