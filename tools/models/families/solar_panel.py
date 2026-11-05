"""Solar panel (3x3): nine photovoltaic plates tilted to the south sun on a
painted frame, held by a low truss; a junction box with its lamp sits on the
front edge.

Tiers: 1 steel and amber, coarse cells; 2 bronze corner brackets; 3 finer
cells and blue lamps; 4 titanium edges and cooling fins under the plates;
5 gold bus bars and violet conduits along the frame; 6 cryonite concentrator
crystals at the corners and a cyan core in the junction box.
"""

import math

from families import boiler as parts

TILT = math.radians(14)  # plates face south, the back raised


def cells(t):
    return {1: 3, 2: 3, 3: 4, 4: 4, 5: 5, 6: 5}[t]


def build(m):
    p, t = m.p, m.tier
    H = parts.kit().H
    cell = H["material"]("pw_cell", (0.035, 0.06, 0.15), 0.4, 0.12, film=420)
    m.plinth(2.86, 2.86, h=0.08)
    # truss
    for sx in (-1, 1):
        m.box((0.08, 2.6, 0.08), (sx * 1.25, 0, 0.12), p["dark_steel"], 0.01)
        for y in (-1.1, 0.0, 1.1):
            h = 0.2 + (y + 1.3) * math.tan(TILT)
            m.box((0.08, 0.08, h), (sx * 1.25, y, 0.08 + h / 2), p["frame"], 0.01)
    m.box((2.6, 0.08, 0.08), (0, 0, 0.12), p["dark_steel"], 0.01)
    # the plates: 3 x 3 panels, each a frame and a grid of cells
    size = 0.9
    n = cells(t)
    for i in range(3):
        for j in range(3):
            x, y = (i - 1) * 0.94, (j - 1) * 0.94
            z = 0.34 + (y + 1.4) * math.tan(TILT)
            plate = m.empty("plate", location=(x, y, z))
            plate.rotation_euler = (TILT, 0, 0)
            with m.under(plate):
                m.box((size, size, 0.05), (0, 0, 0), p["paint"], 0.012)
                m.box((size - 0.06, size - 0.06, 0.02), (0, 0, 0.026), cell, 0.0)
                bar = p["gold"] if t >= 5 else p["silver"]
                for k in range(1, n):
                    o = -size / 2 + 0.03 + k * (size - 0.06) / n
                    m.box((0.008, size - 0.06, 0.006), (o, 0, 0.038), bar, 0.0)
                    m.box((size - 0.06, 0.008, 0.006), (0, o, 0.038), bar, 0.0)
                if t >= 4:
                    for sx in (-1, 1):
                        m.box((0.03, size, 0.06), (sx * (size / 2 + 0.005), 0, 0.0), p["titanium"], 0.006)
                    for k in range(5):
                        m.box((size - 0.2, 0.02, 0.08), (0, -0.3 + 0.15 * k, -0.06), p["dark_steel"], 0.003)
    # junction box on the front edge, cable to the frame
    jy = -1.36
    m.box((0.5, 0.16, 0.24), (0, jy, 0.2), p["frame"], 0.02)
    m.box((0.4, 0.03, 0.12), (0, jy - 0.08, 0.2), p["paint_dark"], 0.008)
    m.status_lights([(0.15, jy - 0.09, 0.26), (-0.15, jy - 0.09, 0.26), (0.0, jy - 0.09, 0.26)], r=0.028)
    m.rod((0.25, jy, 0.2), (1.25, jy + 0.05, 0.14), 0.02, p["rubber"])
    # tier equipment on the frame corners
    m.corner_brackets(2.7, 2.7, 0.08, 0.3)
    if t >= 5:
        for sx in (-1, 1):
            m.conduits([[(sx * 1.36, -1.3, 0.12), (sx * 1.36, 1.3, 0.12)]], r=0.022)
    if t >= 6:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.crystals((sx * 1.33, sy * 1.33, 0.12), count=3, size=0.26, seed=50 + sx + 3 * sy)
        m.core((0, jy - 0.02, 0.42), r=0.08)


def render(stage, m):
    every = stage.meshes()
    parts.turn(stage, 0)
    return parts.render_parts(stage, [
        {"name": "body", "visible": lambda v: every},
        {"name": "shadow", "passes": ["shadow"], "visible": lambda v: every},
    ])


def preview(d):
    return [("shadow", "shadow", 0, "shadow"), ("body", "color", 0, "normal"), ("body", "glow", 0, "add")]


FAMILY = {"key": "solar-panel", "build": build, "render": render, "icon_view": (0, 50), "preview": preview}
