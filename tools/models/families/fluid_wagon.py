"""Fluid wagon: an insulated cylindrical tank on saddles, on the shared
chassis and bogies (tools/models/families/trains). The tank shell and its
domed ends carry the runtime tint (the fluid colour); steel bands, a top
walkway with handrails, a manway dome with an amber valve wheel and end
ladders dress it.

Parts: r* rotated (128 directions, back equals front), s* sloped (2 facings
x 40 slopes), each with mask and shadow.
"""

import math

from families import trains
from families.trains import bogies, chassis, duo_badge, handrails, render_wagon

R = 0.72
LENGTH = 4.9
ZC = 1.2


def build(m):
    p = trains.materials(m)
    deck = chassis(m, length=5.8)
    L = LENGTH
    m.cyl(R, L, (0, 0, ZC), p["tint"], axis="y", vertices=56, bevel=0)
    for sy in (-1, 1):  # domed ends
        m.sphere(R, (0, sy * L / 2, ZC), p["tint"], scale=(1, 0.32, 1))
        m.torus(R - 0.005, 0.025, (0, sy * (L / 2 - 0.01), ZC), p["frame"], rotation=(math.pi / 2, 0, 0))
        m.cyl(0.08, 0.05, (0, sy * (L / 2 + 0.22), ZC - 0.1), p["dark_steel"], axis="y", vertices=16)
    for y in (-1.9, -0.95, 0.95, 1.9):  # bands
        m.torus(R + 0.012, 0.022, (0, y, ZC), p["frame"], rotation=(math.pi / 2, 0, 0))
    m.torus(R + 0.014, 0.05, (0, 0, ZC), p["amber"], rotation=(math.pi / 2, 0, 0))  # Duo band
    for y in (-1.45, 1.45):  # saddles
        m.box((1.4, 0.3, 0.32), (0, y, deck + 0.14), p["dark_steel"], 0.03)
    for sx in (-1, 1):
        duo_badge(m, (sx * (R + 0.0), 0.5, ZC + 0.05), sx, r=0.07)
        m.box((0.02, 0.5, 0.16), (sx * (R - 0.01), -0.55, ZC + 0.05), p["dark_steel"], 0.006)  # data plate
        m.box((0.025, 0.4, 0.05), (sx * (R + 0.002), -0.55, ZC + 0.08), p["white"], 0.004)
    # top walkway, handrails and the manway dome
    top = ZC + R
    m.box((0.42, L - 0.4, 0.03), (0, 0, top + 0.03), p["deck"], 0.006)
    for sx in (-1, 1):
        handrails(m, sx * 0.24, -L / 2 + 0.4, L / 2 - 0.4, top + 0.04, top + 0.3, posts=6)
    m.cyl(0.26, 0.14, (0, 0, top + 0.04), p["frame"], vertices=32)
    m.cyl(0.2, 0.05, (0, 0, top + 0.13), p["steel"], vertices=32)
    m.torus(0.12, 0.018, (0, 0, top + 0.2), p["amber"])
    m.rod((0, 0, top + 0.13), (0, 0, top + 0.2), 0.018, p["dark_steel"], vertices=8)
    for y in (-1.3, 1.3):  # safety valves
        m.cyl(0.06, 0.14, (0.0, y, top + 0.08), p["steel"], vertices=12)
        m.cyl(0.08, 0.03, (0.0, y, top + 0.16), p["dark_steel"], vertices=12)
    # bottom outlet valves and piping, end ladders
    for sx in (-1, 1):
        m.cyl(0.05, 0.4, (sx * 0.55, 0, deck + 0.04), p["pipe"], axis="x", vertices=12)
        m.cyl(0.08, 0.04, (sx * 0.77, 0, deck + 0.04), p["amber"], axis="x", vertices=16)
    for sy in (-1, 1):
        y = sy * (L / 2 + 0.24)
        for x in (-0.18, 0.18):
            m.rod((x, y, deck + 0.05), (x, y - sy * 0.12, top + 0.05), 0.012, p["yellow"], vertices=6)
        for k in range(6):
            t = (k + 0.5) / 6
            m.box((0.36, 0.02, 0.02), (0, y - sy * 0.12 * t, deck + 0.05 + (top - deck) * t), p["yellow"], 0.004)
    bogies(m)


def render(stage, m):
    return render_wagon(stage, m, half=True)


FAMILY = {"key": "fluid-wagon", "build": build, "render": render, "tiers": [1], "icon_view": (-40, 40)}
