"""Offshore pump (1x1 on the shore, 4 directions, water to the north, output
pipe to the south), after the base game's: a concrete footing with piers on the
bank (base_pictures, drawn as a ground patch), a bell flange to the south, a
twin cylinder block with a long window on each cylinder where the fluid runs
(fluid_animation, runtime tint; the window bars are the glass_pictures), and
two ribbed copper hoses arching north over the water into a painted intake
hood; the strainer basket hangs under it (underwater_pictures). A drive gear
turns on the side (rotor).

Tiers: 1 steel and amber; 2 bronze clamps; 3 blue lights; 4 titanium armour
plates; 5 gold window rims and violet conduits; 6 a cryonite crystal cluster
on the footing.
"""

import math

from .duo import group
from .pump import CYL_X, bell, cylinders, hose

FRAMES = 16
CZ = 0.32  # cylinder block top
TIP = 0.8  # intake, over the water (y)


def footing(m):
    """Footing and piers: their own part (base_pictures)."""
    p = m.p
    group = m.anim("legs", "color", 1)
    with m.under(group):
        m.box((0.98, 0.8, 0.1), (0, 0.1, 0.05), p["concrete"], 0.03)
        for sx in (-1, 1):
            m.box((0.16, 0.5, 0.14), (sx * 0.3, 0.55, 0.04), p["concrete"], 0.02)  # piers into the bank
            m.box((0.18, 0.08, 0.1), (sx * 0.3, 0.8, 0.0), p["dark_steel"], 0.01)
        m.box((0.9, 0.05, 0.03), (0, -0.28, 0.1), p["hazard"], 0.005)


def underwater(m):
    """The strainer basket at the end of the intake: drawn under the water."""
    p = m.p
    group = m.anim("under", "color", 1)
    with m.under(group):
        m.cyl(0.15, 0.3, (0, TIP, -0.18), p["dark_steel"], vertices=24)
        for k in range(4):
            m.torus(0.155, 0.015, (0, TIP, -0.3 + k * 0.08), p["steel"])
        m.cyl(0.17, 0.03, (0, TIP, -0.34), p["steel"], vertices=24)


def casing(m):
    """Bell, block and hoses: kept low, so little of them rises past the 1.2
    tile wide box when the pump faces east or west."""
    p, t = m.p, m.tier
    bell(m, -0.48, -1, r=0.2)
    with group(m, (0, 0, 0), scale=(0.8, 1, 1)) as g:
        g["duo_fit"] = 1  # the fluid and glass parts made inside follow this group (kit Model.empty)
        for sx in (-1, 1):  # short hoses from the bell into the block
            hose(m, [(sx * 0.1, -0.24, 0.24), (sx * 0.15, -0.28, 0.3), (sx * 0.16, -0.2, 0.33), (sx * CYL_X, -0.08, 0.26)],
                 0.09, p["copper"])
            # the great hoses over the water
            hose(m, [(sx * CYL_X, 0.4, 0.26), (sx * 0.17, 0.48, 0.29), (sx * 0.17, 0.6, 0.24), (sx * 0.15, 0.7, 0.1),
                     (sx * 0.14, 0.74, 0.0)], 0.09, p["copper"])
        cylinders(m, -0.12, 0.42, CZ)
    for sx in (-1, 1):  # arms to the hood
        m.rod((sx * 0.32, 0.3, 0.12), (sx * 0.32, 0.72, 0.12), 0.03, p["steel"])
    # the intake hood round the hoses' ends
    m.box((0.62, 0.08, 0.16), (0, 0.88, -0.03), p["paint"], 0.03)
    for sx in (-1, 1):
        m.box((0.09, 0.26, 0.16), (sx * 0.29, 0.79, -0.03), p["paint"], 0.03)
    m.box((0.54, 0.24, 0.04), (0, 0.77, -0.08), p["dark_steel"], 0.015)
    m.status_lights([(0.16, -0.13, 0.22), (-0.16, -0.13, 0.22)], r=0.024)
    # the drive gear on the east side
    m.box((0.08, 0.26, 0.1), (0.29, 0.14, 0.15), p["dark_steel"], 0.02)
    rotor = m.spin("rotor", FRAMES, axis="x", turns=1 / 4, location=(0.35, 0.14, 0.13))
    with m.under(rotor):
        m.gear(12, 0.1, 0.04, (0, 0, 0), p["steel"], rotation=(0, math.pi / 2, 0))
        m.cyl(0.035, 0.06, (0, 0, 0), p["paint"], axis="x", vertices=16)
    if t >= 2:
        m.box((0.63, 0.09, 0.025), (0, 0.88, 0.05), p["trim"], 0.008)
    if t >= 3:
        for sx in (-1, 1):
            m.sphere(0.024, (sx * 0.29, 0.76, 0.11), p["light"])
    if t >= 4:
        for sx in (-1, 1):
            m.box((0.02, 0.32, 0.1), (sx * 0.255, 0.15, CZ - 0.09), p["titanium"], 0.008)
    if t >= 5:
        m.conduits([[(-0.4, -0.25, 0.12), (-0.4, 0.4, 0.12), (-0.32, 0.72, 0.16)]], r=0.02)
    if t >= 6:
        m.crystals((0.36, -0.22, 0.09), count=3, size=0.12, seed=2)


def build(m):
    footing(m)
    underwater(m)
    casing(m)


FAMILY = {"key": "offshore-pump", "build": build, "directions": 4, "icon_view": (0, 45)}
