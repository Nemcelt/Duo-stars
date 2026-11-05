"""Beacon (3x3): a stepped pedestal with the two module bays at the front,
a tapered mast with insulator rings, and an emitter head where a crown of
prongs turns around a glowing focus. Powered, energy rings climb the mast
and the focus pulses (the glow takes the module tint in game).

Tiers: 1 three prongs, steel and amber; 2 bronze brackets and straps;
3 sight ports and blue lights, four prongs; 4 titanium armour and fins;
5 gold trim, violet conduits up the mast, six prongs; 6 cryonite crystals
on the pedestal corners and a cyan core under the focus.
"""

import math

from families import kit

PRONGS = {1: 3, 2: 3, 3: 4, 4: 4, 5: 6, 6: 6}
FRAMES = 24


def build(m):
    p, t = m.p, m.tier
    W = 2.9
    m.plinth(W, W)
    # stepped pedestal
    B1, Z1 = 2.5, 0.5
    m.box((B1, B1, Z1 - 0.14), (0, 0, 0.14 + (Z1 - 0.14) / 2), p["frame"], 0.04, taper=0.94)
    m.box((B1 + 0.04, B1 + 0.04, 0.05), (0, 0, Z1), p["dark_steel"], 0.015)
    B2, Z2 = 1.5, 0.82
    m.box((B2, B2, Z2 - Z1), (0, 0, Z1 + (Z2 - Z1) / 2), p["paint"], 0.04, taper=0.85)
    m.box((B2 * 0.85 + 0.04, B2 * 0.85 + 0.04, 0.05), (0, 0, Z2), p["dark_steel"], 0.015)
    # painted faces on the lower step and a grating on its top
    for sx in (-1, 1):
        m.box((0.03, B1 - 0.5, 0.2), (sx * (B1 / 2 - 0.0), 0, 0.33), p["paint"], 0.01)
    m.box((B1 - 0.5, 0.03, 0.2), (0, B1 / 2 - 0.0, 0.33), p["paint"], 0.01)
    for k in range(-5, 6):
        m.box((0.025, B1 - 0.3, 0.015), (k * 0.22, 0, Z1 + 0.03), p["dark_steel"], 0.003)
    # the two module bays, on the front step
    for sx in (-1, 1):
        x = sx * 0.62
        m.box((0.5, 0.18, 0.28), (x, -1.12, 0.36), p["dark_steel"], 0.02)
        m.box((0.4, 0.04, 0.18), (x, -1.22, 0.36), p["black"], 0.008)
        m.box((0.36, 0.05, 0.03), (x, -1.23, 0.48), p["hazard"], 0.004)
    # vents on the sides of the pedestal
    for sx in (-1, 1):
        for k in range(4):
            m.box((0.04, 1.4, 0.03), (sx * (B1 / 2 - 0.02), 0, 0.22 + k * 0.07), p["dark_steel"], 0.004)
    # power feed boxes on the back corners
    for sx in (-1, 1):
        m.box((0.4, 0.4, 0.3), (sx * 0.95, 0.95, Z1 + 0.15), p["dark_steel"], 0.03)
        m.cyl(0.05, 0.25, (sx * 0.95, 0.95, Z1 + 0.42), ceramic_of(m), vertices=12)
        m.pipe_path([(sx * 0.95, 0.95, Z1 + 0.55), (sx * 0.5, 0.5, Z2 + 0.25), (sx * 0.2, 0.2, Z2 + 0.4)],
                    0.022, p["copper"])

    # the mast
    MZ = 2.05
    m.cone(0.32, 0.14, MZ - Z2, (0, 0, Z2 + (MZ - Z2) / 2), p["frame"], vertices=32)
    ceramic = kit.H["material"]("beacon_ceramic", (0.32, 0.17, 0.09), 0.0, 0.15)
    for k in range(4):  # insulator rings
        z = Z2 + 0.22 + k * 0.24
        r = 0.32 - (0.18 * (z - Z2) / (MZ - Z2))
        m.torus(r + 0.03, 0.035, (0, 0, z), ceramic)
    for sx in (-1, 1):  # bracing struts from the upper step to the mast
        for sy in (-1, 1):
            m.rod((sx * 0.55, sy * 0.55, Z2), (sx * 0.12, sy * 0.12, Z2 + 0.85), 0.025, p["frame"], 8)
            m.sphere(0.04, (sx * 0.55, sy * 0.55, Z2), p["trim"])
    m.cyl(0.2, 0.08, (0, 0, MZ), p["dark_steel"], vertices=32)
    # the focus: a glass orb in a cup
    m.cyl(0.24, 0.06, (0, 0, MZ + 0.06), p["trim"], vertices=32)
    focus = MZ + 0.28
    m.sphere(0.16, (0, 0, focus), p["window"])
    m.point("light", (0, 0, focus))

    # status lamps on the front step
    m.status_lights([(0, -(B2 * 0.92) / 2 - 0.02, Z1 + 0.17), (-0.4, -(B2 * 0.92) / 2 - 0.02, Z1 + 0.17),
                     (0.4, -(B2 * 0.92) / 2 - 0.02, Z1 + 0.17)], r=0.04)

    # tier equipment
    m.corner_brackets(B1, B1, 0.15, Z1)
    m.straps(B1, B1, (0.28,))
    if t >= 3:
        for sx in (-1, 1):
            m.sight_port((sx * 0.45, -(B2 * 0.92) / 2 - 0.01, Z1 + 0.18), r=0.07)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(1.2, 0.3, (sx * (B1 / 2 + 0.0), 0, 0.33), facing=(sx, 0, 0))
        m.fins(-0.6, 0.6, B2 / 2 - 0.05, Z1 + 0.03, Z2 - 0.03, count=7, facing=(0, 1, 0))
    m.gold_trim(B1, B1, Z1 - 0.02)
    if t >= 5:
        for a in (0.4, 0.4 + 2 * math.pi / 3, 0.4 + 4 * math.pi / 3):
            c, s = math.cos(a), math.sin(a)
            m.conduits([[(0.34 * c, 0.34 * s, Z2 + 0.02), (0.18 * c, 0.18 * s, MZ - 0.05)]], r=0.022)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 1.0, -1.0, Z1 + 0.02), count=3, size=0.3, seed=int(51 + sx))
        m.core((0, 0, MZ - 0.25), r=0.1)

    # the crown of prongs, turning
    n = PRONGS[t]
    crown = m.spin("crown", FRAMES, turns=1 / n, location=(0, 0, focus - 0.08))
    with m.under(crown):
        m.torus(0.34, 0.035, (0, 0, -0.04), p["frame"])
        for k in range(n):
            a = 2 * math.pi * k / n
            c, s = math.cos(a), math.sin(a)
            m.rod((0.34 * c, 0.34 * s, -0.04), (0.42 * c, 0.42 * s, 0.25), 0.03, p["steel"])
            m.rod((0.42 * c, 0.42 * s, 0.25), (0.3 * c, 0.3 * s, 0.45), 0.024, p["steel"])
            m.sphere(0.05, (0.3 * c, 0.3 * s, 0.46), p["trim"])
            m.box((0.1, 0.06, 0.14), (0.38 * c, 0.38 * s, 0.1), p["paint"], 0.015, rotation=(0, 0, a))

    # powered: energy rings climb the mast, the focus pulses
    m.anim("beam", "glow", FRAMES)
    energy = kit.emitter("beacon_energy", (1.0, 1.0, 1.0), 0.8)
    for f, g in enumerate(m.frame_groups("beam")):
        ph = f / FRAMES
        with m.under(g):
            s = 1.0 + 0.25 * math.sin(2 * math.pi * ph)
            m.sphere(0.13 * s, (0, 0, focus), energy)
            for k in range(2):
                h = (ph + k / 2) % 1
                z = Z2 + 0.1 + h * (MZ - Z2 - 0.1)
                r = 0.32 - 0.18 * (z - Z2) / (MZ - Z2)
                m.torus(r + 0.05, 0.014 * (1 - 0.5 * h), (0, 0, z), energy)


def ceramic_of(m):
    return kit.H["material"]("beacon_ceramic", (0.32, 0.17, 0.09), 0.0, 0.15)


FAMILY = {"key": "beacon", "build": build, "directions": 1, "icon_view": (0, 45)}
