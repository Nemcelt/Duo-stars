"""Electric furnace (3x3), Duo Stars signature (tmp/PLAN-redesign.md), from the
base game's silhouette: a square heater block with the big grilled heater
mouth on its front, two round propeller housings on top, ventilation boxes
and pipes running round it. Duo dress: the block in the tier paint with dark
frames, the Duo pair (amber and blue) over the mouth, light strips on the
edges.

Inside its box by design (screen y = -(y + z)): the block is tall at the front
and stops short of the back, where only low pipes and the footing run.

Working: the heater rods and the mouth glow, pulsing (heat).

Tiers: 2 bronze bands on the pipes; 3 blue lamps on the front corners;
4 titanium plates on the sides; 5 a gold frame and violet conduits;
6 cryonite crystals on the back pipes and a cyan core between the fans.
"""

import math

from families import kit
from families.duo import DUO_AMBER, DUO_BLUE, on_its_tiles
from families.research import paint

FRAMES = 16
FRONT, BACK = -1.36, 0.62  # the block's front and back faces (model y)
H = 0.62  # block height above the footing
Z0 = 0.1


def fan(m, x, y, z, r):
    p = m.p
    m.cyl(r + 0.06, 0.12, (x, y, z + 0.06), p["dark_steel"], vertices=40)
    m.cyl(r, 0.02, (x, y, z + 0.125), p["rubber"], vertices=40, bevel=0)
    for k in range(4):
        a = k * math.pi / 2 + 0.3
        m.box((r * 0.95, 0.09, 0.015), (x + math.cos(a) * r * 0.45, y + math.sin(a) * r * 0.45, z + 0.14),
              p["steel"], 0.004, rotation=(0.35, 0, a))
    m.cyl(0.06, 0.05, (x, y, z + 0.16), p["paint"], vertices=16)
    for k in range(8):  # guard grille
        a = k * math.pi / 8
        m.box((2 * r, 0.012, 0.01), (x, y, z + 0.17), p["dark_steel"], 0, rotation=(0, 0, a))


def build(m):
    p, t = m.p, m.tier
    with on_its_tiles(m, 3):
        m.plinth(2.9, 2.9, h=Z0)
        cy, d = (FRONT + BACK) / 2, BACK - FRONT
        top = Z0 + H
        # the heater block: painted panels in a dark frame
        m.box((2.7, d, H), (0, cy, Z0 + H / 2), p["paint"], 0.04)
        m.box((2.76, d + 0.04, 0.06), (0, cy, top), p["gold"] if t >= 5 else p["dark_steel"], 0.015)
        for sx in (-1, 1):  # corner posts
            for yy in (FRONT, BACK):
                m.box((0.1, 0.1, H + 0.04), (sx * 1.33, yy, Z0 + H / 2), p["dark_steel"], 0.015)
        m.box((2.6, d - 0.2, 0.04), (0, cy, top + 0.02), p["paint"], 0.01)  # the top deck, painted panels
        for xx in (-0.9, 0.0, 0.9):
            m.box((0.03, d - 0.2, 0.012), (xx, cy, top + 0.045), p["paint_dark"], 0)
        # a pipe main looping round the fans, ventilation boxes at the front corners, a duct on the side
        m.pipe_path([(-1.15, cy - 0.55, top + 0.1), (-1.15, cy + 0.65, top + 0.1), (1.15, cy + 0.65, top + 0.1),
                     (1.15, cy - 0.55, top + 0.1)], 0.055, p["pipe"])
        for sx in (-1, 1):
            m.cyl(0.07, 0.1, (sx * 1.15, cy - 0.55, top + 0.08), p["dark_steel"], vertices=16)
            m.box((0.42, 0.34, 0.18), (sx * 0.95, FRONT + 0.32, top + 0.11), p["frame"], 0.025)
            for k in range(4):
                m.box((0.36, 0.025, 0.02), (sx * 0.95, FRONT + 0.2 + k * 0.08, top + 0.21), p["dark_steel"], 0.003)
        m.box((0.2, 0.9, 0.22), (1.3, cy - 0.1, Z0 + 0.42), p["frame"], 0.03)
        m.cyl(0.08, 0.06, (1.3, cy - 0.1, Z0 + 0.56), p["dark_steel"], vertices=18)
        # the heater mouth on the front: a rounded frame, its grille of rods
        mz = Z0 + 0.3
        m.box((1.3, 0.1, 0.46), (0, FRONT - 0.02, mz), p["dark_steel"], 0.06)
        m.box((1.1, 0.06, 0.32), (0, FRONT - 0.05, mz), p["rubber"], 0.04)
        for k in range(6):
            m.cyl(0.03, 0.3, (-0.42 + k * 0.17, FRONT - 0.07, mz), p["steel"], vertices=10)
        for k, color in enumerate((paint("duo_amber", DUO_AMBER), paint("duo_blue", DUO_BLUE))):  # the Duo pair
            m.box((1.3 - 0.2 * k, 0.03, 0.04), (0, FRONT - 0.03, mz + 0.29 + k * 0.06), color, 0.006)
        for sx in (-1, 1):  # light strips on the front edges
            m.box((0.03, 0.03, H - 0.1), (sx * 1.27, FRONT - 0.03, Z0 + H / 2), p["light"], 0.004)
        # on top: the two propeller housings, side by side, a ventilation box between them
        for sx in (-1, 1):
            fan(m, sx * 0.62, cy + 0.08, top + 0.03, 0.34)
        m.box((0.36, 0.5, 0.2), (0, cy + 0.08, top + 0.13), p["dark_steel"], 0.03)
        for k in range(4):
            m.box((0.3, 0.03, 0.02), (0, cy - 0.12 + k * 0.13, top + 0.24), p["steel"], 0.004)
        if t >= 6:
            m.core((0, cy + 0.08, top + 0.4), r=0.08)
        # pipes: round the block's sides at mid height, and low behind it
        pipe = p["pipe"]
        for sx in (-1, 1):
            m.pipe_path([(sx * 1.4, FRONT + 0.25, Z0 + 0.25), (sx * 1.4, BACK - 0.1, Z0 + 0.25), (sx * 1.4, BACK + 0.3, Z0 + 0.1),
                         (sx * 0.5, BACK + 0.3, Z0 + 0.1)], 0.06, pipe)
            m.box((0.24, 0.3, 0.22), (sx * 1.0, BACK + 0.35, Z0 + 0.11), p["frame"], 0.02)  # low junction boxes
            if t >= 2:
                for yy in (FRONT + 0.6, BACK - 0.3):
                    m.cyl(0.075, 0.05, (sx * 1.4, yy, Z0 + 0.25), p["bronze"], axis="y", vertices=16)
            if t >= 3:
                m.sphere(0.04, (sx * 1.27, FRONT - 0.04, top - 0.06), p["light"])
            if t >= 4:
                m.box((0.03, d * 0.6, H * 0.5), (sx * 1.355, cy, Z0 + H * 0.55), p["titanium"], 0.01)
            if t >= 5:
                m.conduits([[(sx * 1.2, FRONT + 0.1, top + 0.03), (sx * 0.62, cy - 0.3, top + 0.1)]], r=0.025)
            if t >= 6:
                m.crystals((sx * 1.0, BACK + 0.4, Z0 + 0.22), count=2, size=0.16, seed=int(5 + sx))
        m.point("light", (0, cy, top + 0.3))

        # working: the heater rods and the mouth glow
        m.anim("heat", "glow", FRAMES)
        for f, g in enumerate(m.frame_groups("heat")):
            level = 0.6 + 0.4 * math.sin(2 * math.pi * f / FRAMES) ** 2
            glow = kit.emitter(f"efurnace_heat_{f}", (1.0, 0.45, 0.12), 1.5 * level)
            with m.under(g):
                m.box((1.06, 0.02, 0.28), (0, FRONT - 0.04, mz), glow, 0.03)
                for k in range(6):
                    m.cyl(0.032, 0.3, (-0.42 + k * 0.17, FRONT - 0.075, mz), glow, vertices=10)


FAMILY = {"key": "electric-furnace", "build": build, "directions": 1, "icon_view": (0, 70)}
