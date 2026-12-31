"""Steel furnace (2x2, no tiers), after the base game's: a riveted steel block
with a wide fire mouth low on its front where the fire burns while it works, a
fat bulbous chimney standing on the right (where the smoke comes out), and
bright pipes bending over the roof and down the left side. The block is
forward and low, so its back stays inside its box (CLAUDE.md).
"""

import math

from families import duo_lights, kit
from families.oil_refinery import flame

FRAMES = 16
FY, BY, H = -0.74, 0.22, 0.62  # block: front, back, height
MX = -0.2  # fire mouth centre


def build(m):
    p = m.p
    cy, d = (FY + BY) / 2, BY - FY
    m.box((1.42, 1.4, 0.08), (0, -0.08, 0.04), p["dark_steel"], 0.03)
    # the block: steel shell, a painted roof plate, corner posts, straps
    m.box((1.32, d, H - 0.08), (0, cy, 0.08 + (H - 0.08) / 2), p["steel"], 0.05)
    m.box((1.36, d + 0.04, 0.06), (0, cy, H), p["dark_steel"], 0.02)
    m.box((0.86, d - 0.16, 0.05), (-0.2, cy + 0.02, H + 0.04), p["paint"], 0.02)
    m.box((1.35, d + 0.03, 0.05), (0, cy, 0.14), p["dark_steel"], 0.015)
    for x in (-0.62, 0.62):
        m.box((0.12, 0.12, H - 0.06), (x, FY + 0.03, H / 2 + 0.03), p["dark_steel"], 0.025)
    m.box((0.03, d - 0.24, 0.3), (-0.665, cy, 0.38), p["paint"], 0.01)
    m.rivets((-0.56, FY - 0.005, H - 0.06), (0.56, FY - 0.005, H - 0.06), 10, (0, -1, 0), p["silver"], r=0.018)
    # low annex behind the block: the air box
    m.box((1.1, 0.34, 0.22), (0, 0.42, 0.17), p["paint_dark"], 0.04)
    for k in range(6):
        m.box((0.05, 0.3, 0.02), (-0.4 + 0.16 * k, 0.42, 0.29), p["dark_steel"], 0.004)
    # the wide fire mouth: a thick frame round the firebox
    y = FY - 0.02
    for bx, bz, bw, bh in ((0, 0.47, 0.78, 0.08), (0, 0.15, 0.78, 0.07), (-0.35, 0.31, 0.08, 0.36), (0.35, 0.31, 0.08, 0.36)):
        m.box((bw, 0.1, bh), (MX + bx, y - 0.01, bz), p["frame"], 0.03)
    m.box((0.64, 0.02, 0.28), (MX, y + 0.02, 0.31), p["black"], 0.004)
    m.box((0.6, 0.06, 0.05), (MX, y - 0.005, 0.205), p["fire"], 0.01)  # glowing bed
    for k in range(4):
        m.box((0.02, 0.03, 0.26), (MX - 0.225 + k * 0.15, y - 0.045, 0.31), p["dark_steel"], 0.004)
    m.box((0.8, 0.06, 0.04), (MX, y - 0.03, 0.1), p["hazard"], 0.005)
    for k, mat in enumerate(duo_lights.pair(kit.H["material"])):  # the Duo pair on the lintel, lit at work
        m.box((0.74 - 0.08 * k, 0.03, 0.035), (MX, y - 0.065, 0.45 + 0.05 * k), mat, 0.005)
    m.point("light", (MX, y - 0.05, 0.32))
    # the chimney on the right: a bulb, a neck, a flared stack
    cx, sy = 0.45, -0.46
    m.cyl(0.27, 0.12, (cx, sy, H + 0.04), p["dark_steel"], vertices=32)
    m.lathe([(0.25, H + 0.08), (0.27, H + 0.18), (0.24, H + 0.3), (0.16, H + 0.38), (0.145, H + 0.48), (0.12, H + 0.66)],
            (cx, sy, 0), p["dark_steel"], n=36)
    m.cyl(0.175, 0.05, (cx, sy, H + 0.4), p["paint"], vertices=32)
    m.cyl(0.145, 0.06, (cx, sy, H + 0.65), p["steel"], vertices=32)
    m.cyl(0.1, 0.02, (cx, sy, H + 0.685), p["black"], vertices=24)
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.sphere(0.017, (cx + 0.272 * math.cos(a), sy + 0.272 * math.sin(a), H + 0.16), p["silver"])
    m.point("smoke", (cx, sy, H + 0.72))
    # bright pipes: over the roof into the chimney, a coil, one down the left side
    m.pipe_path([(-0.5, -0.1, H + 0.02), (-0.5, -0.1, H + 0.3), (-0.2, -0.2, H + 0.4), (0.3, -0.42, H + 0.42)], 0.055,
                p["silver"])
    m.cyl(0.1, 0.08, (-0.5, -0.1, H + 0.09), p["bronze"], vertices=24)
    m.pipe_path([(0.24, -0.5, H + 0.16), (-0.12, -0.5, H + 0.16), (-0.12, -0.3, H + 0.16), (-0.32, -0.3, H + 0.16),
                 (-0.32, -0.56, H + 0.16), (-0.6, -0.56, H + 0.12), (-0.7, -0.56, H - 0.02), (-0.7, -0.56, 0.12)], 0.05,
                p["silver"])
    for z in (0.22, 0.48):
        m.cyl(0.07, 0.05, (-0.7, -0.56, z), p["bronze"], vertices=20)
    for x in (-0.05, 0.12):
        m.cyl(0.07, 0.04, (x, -0.5, H + 0.16), p["bronze"], axis="x", vertices=20)
    flame(m, "fire", (MX, y - 0.02, 0.2), size=0.34, frames=FRAMES, lean=0.0, seed=9)


FAMILY = {"key": "steel-furnace", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 50)}
