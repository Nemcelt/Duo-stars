"""Agricultural tower (3x3): a glazed seedling house on a steel skirt, its
seedlings swaying under grow lamps (recipe tint: the plants primary, the
lamps secondary), a ventilation fan turning on its roof, nutrient tanks and
hoses round it. A lattice mast rises at the back to the crane's turning hub:
its top is exactly where the crane origin draws (model (0.5, 0.55), height
2.5: the crane's 4.6 at Factorio's 0.54 height factor).

The crane parts (hub, arms, grappler) keep the vanilla sprites: their
rotated sprites carry per-orientation perspective that needs testing in game.

Standard render (kit.render_building), one direction:
  fan     colour: the roof fan
  plants  colour, recipe tint (primary), always drawn: the seedlings
  grow    glow, recipe tint (secondary): the grow lamps, flickering

Tiers: 1 only (no line); the tier equipment follows m.tier.
"""

import math
import random

from families import biochamber as organic
from families import kit

FRAMES = 16
SKIRT = 0.22
HX, HY = -0.2, -0.15  # the seedling house's centre
HR = 0.78  # house radius
MAST = (0.5, 0.55)
MAST_TOP = 2.5


def house_profile():
    return [(HR, SKIRT + 0.12), (HR, 0.55), (HR * 0.93, 0.78), (HR * 0.75, 0.97), (HR * 0.45, 1.1), (0.1, 1.14)]


def build(m):
    p, t = m.p, m.tier
    H = kit.H
    W = 2.4
    m.plinth(W, W)
    m.box((W - 0.1, W - 0.1, SKIRT - 0.14), (0, 0, 0.14 + (SKIRT - 0.14) / 2), p["frame"], 0.03)
    soil = H["material"]("agri_soil", (0.26, 0.18, 0.11), 0.0, 0.95, noise=0.4)
    # the house: a soil bed, a ring wall and a glazed dome on ribs
    m.cyl(HR + 0.08, 0.12, (HX, HY, SKIRT + 0.06), p["paint"], vertices=48)
    m.cyl(HR - 0.04, 0.04, (HX, HY, SKIRT + 0.13), soil, vertices=48)
    for k in range(8):  # dome ribs
        a = 2 * math.pi * k / 8 + math.pi / 8
        organic.strand(m, [(HX + (r + 0.02) * math.cos(a), HY + (r + 0.02) * math.sin(a), z)
                           for r, z in house_profile()], 0.022, p["frame"])
    m.torus(HR + 0.02, 0.025, (HX, HY, 0.55), p["frame"])
    m.cyl(0.16, 0.06, (HX, HY, 1.15), p["dark_steel"], vertices=24)
    # grow lamps hanging under the dome (their light is the "grow" part)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        x, y = HX + 0.35 * math.cos(a), HY + 0.35 * math.sin(a)
        m.rod((x, y, 1.02), (x, y, 0.88), 0.008, p["steel"])
        m.cone(0.08, 0.03, 0.06, (x, y, 0.86), p["dark_steel"], rotation=(math.pi, 0, 0), vertices=16)
    # the roof fan housing on the front right
    fx, fy = 0.72, -0.62
    m.box((0.6, 0.6, 0.3), (fx, fy, SKIRT + 0.15), p["paint"], 0.03)
    m.box((0.62, 0.62, 0.04), (fx, fy, SKIRT + 0.31), p["dark_steel"], 0.01)
    m.ring(0.25, 0.21, SKIRT + 0.3, SKIRT + 0.36, (fx, fy, 0), p["frame"], n=32)
    fan = m.spin("fan", FRAMES, turns=1 / 3, location=(fx, fy, SKIRT + 0.33))
    with m.under(fan):
        for k in range(5):
            a = 2 * math.pi * k / 5
            m.box((0.18, 0.06, 0.01), (0.1 * math.cos(a), 0.1 * math.sin(a), 0), p["steel"], 0.003,
                  rotation=(0.35, 0, a))
        m.cyl(0.04, 0.03, (0, 0, 0.01), p["trim"], vertices=12)
    m.box((0.5, 0.04, 0.04), (fx, fy - 0.31, SKIRT + 0.05), p["hazard"], 0.004)
    m.status_lights([(fx - 0.15, fy - 0.31, SKIRT + 0.2), (fx + 0.15, fy - 0.31, SKIRT + 0.2),
                     (fx, fy - 0.31, SKIRT + 0.2)], r=0.03)
    # nutrient tanks on the left, hoses into the bed
    for k, (x, y) in enumerate(((-0.95, 0.75), (-0.95, 0.25))):
        m.cyl(0.18, 0.5, (x, y, SKIRT + 0.25), p["paint_dark"], vertices=24)
        m.cyl(0.19, 0.04, (x, y, SKIRT + 0.42), p["frame"], vertices=24)
        organic.pod(m, x, y, SKIRT + 0.5, r=0.12, seed=170 + k)
        m.pipe_path([(x + 0.15, y - 0.1, SKIRT + 0.15), (HX - 0.4, HY + 0.6, SKIRT + 0.12)], 0.025, p["rubber"])
    # the lattice mast at the back, up to the crane hub
    mx, my = MAST
    m.box((0.6, 0.6, 0.2), (mx, my, SKIRT + 0.1), p["dark_steel"], 0.02)
    legs = [(mx + sx * 0.22, my + sy * 0.22) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for x, y in legs:
        m.rod((x, y, SKIRT + 0.2), (mx + (x - mx) * 0.6, my + (y - my) * 0.6, MAST_TOP - 0.25), 0.042, p["paint"])
    m.cyl(0.09, MAST_TOP - SKIRT - 0.4, (mx, my, (SKIRT + MAST_TOP) / 2 - 0.1), p["pipe"], vertices=20)
    for z in (0.9, 1.6):  # collars on the column
        m.cyl(0.12, 0.06, (mx, my, z), p["dark_steel"], vertices=20)
    z = SKIRT + 0.35
    while z < MAST_TOP - 0.4:  # cross braces
        f0 = 1 - 0.4 * (z - SKIRT - 0.2) / (MAST_TOP - SKIRT - 0.45)
        f1 = 1 - 0.4 * (z + 0.3 - SKIRT - 0.2) / (MAST_TOP - SKIRT - 0.45)
        for (x0, y0), (x1, y1) in zip(legs, legs[1:] + legs[:1]):
            m.rod((mx + (x0 - mx) * f0, my + (y0 - my) * f0, z), (mx + (x1 - mx) * f1, my + (y1 - my) * f1, z + 0.3),
                  0.016, p["frame"])
        z += 0.3
    m.cyl(0.2, 0.12, (mx, my, MAST_TOP - 0.2), p["frame"], vertices=24)
    m.cyl(0.15, 0.12, (mx, my, MAST_TOP - 0.08), p["dark_steel"], vertices=24)
    m.cyl(0.08, 0.04, (mx, my, MAST_TOP), p["trim"] if t >= 2 else p["steel"], vertices=16)
    m.pipe_path([(mx - 0.2, my - 0.2, SKIRT + 0.25), (HX + 0.5, HY + 0.5, SKIRT + 0.2)], 0.03, p["pipe"])
    m.point("light", (HX, HY, 0.7))
    m.point("hub", (mx, my, MAST_TOP))

    # tier equipment
    if t >= 2:
        m.torus(HR + 0.09, 0.022, (HX, HY, SKIRT + 0.1), p["trim"])
    if t >= 3:
        m.sphere(0.03, (mx, my - 0.15, MAST_TOP - 0.3), p["light"])
    if t >= 4:
        m.armour(0.5, 0.2, (fx, fy - 0.31, SKIRT + 0.12))
    if t >= 5:
        m.gold_trim(W - 0.1, W - 0.1, SKIRT - 0.02)
    if t >= 6:
        m.crystals((0.9, 0.85, SKIRT), count=3, size=0.22, seed=180)

    # the seedlings (colour, tinted) and the grow lamps' glow
    rnd = random.Random(7)
    sprouts = []
    for k in range(22):
        r = HR * 0.82 * math.sqrt(rnd.random())
        a = rnd.uniform(0, 2 * math.pi)
        sprouts.append((HX + r * math.cos(a), HY + r * math.sin(a), rnd.uniform(0.12, 0.24), rnd.uniform(0, 6.3)))
    leaf = H["material"]("agri_leaf", (0.78, 0.8, 0.7), 0.0, 0.5)
    m.anim("plants", "color", FRAMES)
    for f, g in enumerate(m.frame_groups("plants")):
        with m.under(g):
            for x, y, h, ph in sprouts:
                sway = 0.025 * math.sin(2 * math.pi * f / FRAMES + ph)
                z0 = SKIRT + 0.15
                organic.strand(m, [(x, y, z0), (x + sway * 0.5, y, z0 + h * 0.5), (x + sway, y, z0 + h)], 0.012,
                               leaf)
                organic.ball(m, 0.045, (x + sway, y, z0 + h), leaf, segments=8)
                organic.ball(m, 0.03, (x + sway * 0.7 + 0.03, y - 0.02, z0 + h * 0.7), leaf, segments=8)
            # the glazing in front of them
            m.lathe(house_profile(), (HX, HY, 0), organic.glass(), n=48, cap_bottom=False)
    m.anim("grow", "glow", FRAMES)
    for f, g in enumerate(m.frame_groups("grow")):
        k = 0.85 + 0.15 * math.sin(2 * math.pi * f / FRAMES * 3)
        lamp = H["material"](f"agri_lamp_{f}", (0.5, 0.5, 0.45), 0.0, 0.3, glow=(k, k * 0.95, k * 0.85),
                             cold=(0.5, 0.5, 0.45))
        with m.under(g):
            for j in range(3):
                a = 2 * math.pi * j / 3 + 0.3
                x, y = HX + 0.35 * math.cos(a), HY + 0.35 * math.sin(a)
                m.cyl(0.06, 0.02, (x, y, 0.83), lamp, vertices=16)


FAMILY = {"key": "agricultural-tower", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 45)}
