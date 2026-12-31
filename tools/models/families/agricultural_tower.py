"""Agricultural tower (3x3), after the base game's: a big glazed seedling dome on
a steel skirt, its seedlings swaying under grow lamps (recipe tint: the plants
primary, the lamps secondary), beside a square painted column braced by
buttresses; fat orange ribbed hoses run from the column over the skirt; a fan
turns at the front right. The column rises at the back to the crane's hub:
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
from families import duo_lights, kit

FRAMES = 16
SKIRT = 0.22
HX, HY = -0.2, -0.2  # the seedling house's centre
HR = 0.93  # house radius
MAST = (0.5, 0.55)
MAST_TOP = 2.5


def house_profile():
    return [(HR, SKIRT + 0.12), (HR, 0.55), (HR * 0.95, 0.82), (HR * 0.78, 1.08), (HR * 0.47, 1.26), (0.1, 1.32)]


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
    m.cyl(0.16, 0.06, (HX, HY, 1.33), p["dark_steel"], vertices=24)
    # grow lamps hanging under the dome (their light is the "grow" part)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        x, y = HX + 0.35 * math.cos(a), HY + 0.35 * math.sin(a)
        m.rod((x, y, 1.18), (x, y, 0.88), 0.008, p["steel"])
        m.cone(0.08, 0.03, 0.06, (x, y, 0.86), p["dark_steel"], rotation=(math.pi, 0, 0), vertices=16)
    # the roof fan housing on the front right
    fx, fy = 0.9, -0.88
    m.box((0.52, 0.52, 0.3), (fx, fy, SKIRT + 0.15), p["paint"], 0.03)
    m.box((0.55, 0.55, 0.04), (fx, fy, SKIRT + 0.31), p["dark_steel"], 0.01)
    m.ring(0.25, 0.21, SKIRT + 0.3, SKIRT + 0.36, (fx, fy, 0), p["frame"], n=32)
    fan = m.spin("fan", FRAMES, turns=1 / 3, location=(fx, fy, SKIRT + 0.33))
    with m.under(fan):
        for k in range(5):
            a = 2 * math.pi * k / 5
            m.box((0.18, 0.06, 0.01), (0.1 * math.cos(a), 0.1 * math.sin(a), 0), p["steel"], 0.003,
                  rotation=(0.35, 0, a))
        m.cyl(0.04, 0.03, (0, 0, 0.01), p["trim"], vertices=12)
    m.box((0.5, 0.04, 0.04), (fx, fy - 0.27, SKIRT + 0.05), p["hazard"], 0.004)
    # the Duo pair on the skirt's front edge, lit at work
    duo_lights.footing(m.box, duo_lights.pair(kit.H["material"]), 1.115, SKIRT + 0.02, ((0, -0.72, 0.66),), gap=0.08)
    m.status_lights([(fx - 0.15, fy - 0.27, SKIRT + 0.2), (fx + 0.15, fy - 0.27, SKIRT + 0.2),
                     (fx, fy - 0.27, SKIRT + 0.2)], r=0.03)
    # nutrient tanks on the left, hoses into the bed
    for k, (x, y) in enumerate(((-0.98, 0.92), (-0.5, 1.0))):
        m.cyl(0.18, 0.5, (x, y, SKIRT + 0.25), p["paint_dark"], vertices=24)
        m.cyl(0.19, 0.04, (x, y, SKIRT + 0.42), p["frame"], vertices=24)
        organic.pod(m, x, y, SKIRT + 0.5, r=0.12, seed=170 + k)
        m.pipe_path([(x + 0.15, y - 0.1, SKIRT + 0.15), (HX - 0.4, HY + 0.6, SKIRT + 0.12)], 0.025, p["rubber"])
    # the square column at the back, up to the crane hub: painted plates, dark collars, buttresses
    mx, my = MAST
    top = MAST_TOP - 0.26
    m.box((0.78, 0.78, 0.22), (mx, my, SKIRT + 0.1), p["dark_steel"], 0.03)
    m.box((0.44, 0.44, top - SKIRT), (mx, my, (SKIRT + top) / 2), p["dark_steel"], 0.02)
    for k in range(4):
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for z0, z1 in ((SKIRT + 0.3, 1.0), (1.12, 1.7), (1.82, top - 0.02)):
            m.box((0.05, 0.36, z1 - z0), (mx + 0.23 * c, my + 0.23 * s, (z0 + z1) / 2), p["paint"], 0.012, rotation=(0, 0, a))
        d = a + math.pi / 4  # buttresses
        m.rod((mx + 0.5 * math.cos(d), my + 0.5 * math.sin(d), SKIRT + 0.15),
              (mx + 0.25 * math.cos(d), my + 0.25 * math.sin(d), 1.5), 0.05, p["paint"], vertices=12)
    for z in (1.06, 1.76):
        m.box((0.56, 0.56, 0.08), (mx, my, z), p["frame"], 0.015)
    m.cyl(0.24, 0.12, (mx, my, MAST_TOP - 0.2), p["frame"], vertices=8)
    m.cyl(0.18, 0.12, (mx, my, MAST_TOP - 0.08), p["dark_steel"], vertices=24)
    m.cyl(0.08, 0.04, (mx, my, MAST_TOP), p["steel"], vertices=16)
    # the fat ribbed hoses
    hose = H["material"]("agri_hose", (0.80, 0.36, 0.08), 0.0, 0.5, noise=0.15)

    def ribbed(points, r):
        m.pipe_path(points, r * 0.8, hose)
        for a, b in zip(points, points[1:]):
            n = max(2, int(math.dist(a, b) / 0.075))
            for i in range(n):
                q0 = tuple(u + (v - u) * (i + 0.2) / n for u, v in zip(a, b))
                q1 = tuple(u + (v - u) * (i + 0.7) / n for u, v in zip(a, b))
                m.rod(q0, q1, r, hose, vertices=14)
    ribbed([(0.78, 0.4, 1.0), (0.95, 0.15, 0.8), (0.92, -0.3, 0.5), (0.55, -0.85, 0.42), (0.2, -1.12, 0.34),
            (-0.15, -1.17, 0.26)], 0.1)
    ribbed([(0.5, 0.3, 1.5), (0.35, 0.1, 1.42), (0.1, 0.0, 1.34)], 0.065)
    ribbed([(0.8, 0.65, 1.25), (1.02, 0.6, 0.9), (1.1, 0.35, 0.35)], 0.07)
    for x, y in ((-0.75, -1.05), (-1.08, -0.7), (0.45, -1.1)):
        ribbed([(x * 0.86, y * 0.86 - 0.02, 0.5), (x, y, 0.42), (x * 1.04, y * 1.04, 0.24)], 0.06)
    m.cyl(0.17, 0.1, (-0.2, -1.17, 0.26), p["frame"], axis="y", vertices=24)
    m.point("light", (HX, HY, 0.7))
    m.point("hub", (mx, my, MAST_TOP))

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
