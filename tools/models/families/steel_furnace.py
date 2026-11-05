"""Steel furnace (2x2, no tiers): a riveted steel shell lined with fire
brick, Duo amber panels, a fire door with a glowing grille where the fire
burns while it works, a charging hopper on top and a chimney at the back
right (where the smoke comes out).
"""

import math

from families.oil_refinery import flame

FRAMES = 16


def build(m):
    p = m.p
    S = 1.36
    m.box((S + 0.04, S + 0.04, 0.1), (0, 0, 0.05), p["dark_steel"], 0.03)
    # the shell, slightly tapered, with a chamfered shoulder
    H1 = 0.85
    m.box((S - 0.06, S - 0.06, H1 - 0.1), (0, 0, 0.1 + (H1 - 0.1) / 2), p["steel"], 0.05, taper=0.96)
    m.box((S - 0.16, S - 0.16, 0.14), (0, 0, H1 + 0.06), p["paint"], 0.04, taper=0.8)
    for sx in (-1, 1):  # lifting lugs and rivets on the shoulder
        m.box((0.05, 0.16, 0.12), (sx * 0.5, -0.2, H1 + 0.12), p["dark_steel"], 0.015)
        m.rivets((sx * 0.55, -0.5, H1 + 0.03), (sx * 0.55, 0.5, H1 + 0.03), 5, (0, 0, 1), p["steel"], r=0.018)
    m.box((S - 0.04, S - 0.04, 0.05), (0, 0, H1 - 0.02), p["dark_steel"], 0.015)
    m.box((S - 0.02, S - 0.02, 0.06), (0, 0, 0.2), p["dark_steel"], 0.015)
    # amber panels on the sides
    for sx in (-1, 1):
        m.box((0.03, S - 0.36, 0.44), (sx * (S / 2 - 0.035), 0, 0.5), p["paint"], 0.012)
        m.rivets((sx * (S / 2 - 0.02), -0.48, 0.76), (sx * (S / 2 - 0.02), 0.48, 0.76), 5, (sx, 0, 0), p["steel"], r=0.02)
    m.box((S - 0.36, 0.03, 0.44), (0, S / 2 - 0.035, 0.5), p["paint"], 0.012)
    m.box((S - 0.36, 0.03, 0.1), (0, -(S / 2 - 0.035), 0.78), p["paint"], 0.01)
    # corner posts
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.12, 0.12, H1 - 0.1), (sx * (S / 2 - 0.05), sy * (S / 2 - 0.05), 0.1 + (H1 - 0.1) / 2),
                  p["dark_steel"], 0.02)
    # the fire door: a frame round the open grille, the firebox behind it
    y = -(S / 2 - 0.01)
    for bx, bz, bw, bh in ((0, 0.65, 0.7, 0.1), (0, 0.205, 0.7, 0.09), (-0.3, 0.43, 0.1, 0.36), (0.3, 0.43, 0.1, 0.36)):
        m.box((bw, 0.08, bh), (bx, y - 0.01, bz), p["dark_steel"], 0.02)
    m.box((0.5, 0.02, 0.36), (0, y + 0.015, 0.43), p["black"], 0.004)
    m.box((0.48, 0.05, 0.05), (0, y - 0.01, 0.27), p["fire"], 0.01)  # glowing bed
    for k in range(5):
        m.box((0.022, 0.03, 0.36), (-0.2 + k * 0.1, y - 0.035, 0.43), p["steel"], 0.004)
    m.box((0.6, 0.05, 0.1), (0, y - 0.03, 0.62), p["paint"], 0.01)
    m.box((0.62, 0.06, 0.04), (0, y - 0.03, 0.18), p["hazard"], 0.005)
    m.rod((0.28, y - 0.07, 0.48), (0.28, y - 0.07, 0.6), 0.016, p["steel"])
    m.rivets((-0.3, y - 0.035, 0.7), (0.3, y - 0.035, 0.7), 6, (0, -1, 0), p["steel"], r=0.018)
    m.point("light", (0, y - 0.05, 0.4))
    # charging hopper on top
    m.cone(0.3, 0.16, 0.2, (-0.12, -0.05, H1 + 0.23), p["dark_steel"], vertices=4,
           rotation=(0, 0, math.pi / 4))
    m.box((0.36, 0.36, 0.04), (-0.12, -0.05, H1 + 0.34), p["steel"], 0.01)
    m.cyl(0.12, 0.02, (-0.12, -0.05, H1 + 0.36), p["black"], vertices=20)
    # chimney at the back right
    cx, cy = 0.42, 0.38
    m.cyl(0.13, 1.0, (cx, cy, H1 + 0.45), p["dark_steel"], vertices=24)
    m.cyl(0.16, 0.08, (cx, cy, H1 + 0.1), p["steel"], vertices=24)
    m.cyl(0.155, 0.08, (cx, cy, H1 + 0.95), p["steel"], vertices=24)
    m.cyl(0.14, 0.06, (cx, cy, H1 + 0.6), p["paint"], vertices=24)
    m.point("smoke", (cx, cy, H1 + 1.0))
    flame(m, "fire", (0, y - 0.012, 0.28), size=0.36, frames=FRAMES, lean=0.0, seed=9)


FAMILY = {"key": "steel-furnace", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 45)}
