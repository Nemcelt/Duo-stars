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
    """Signature A - Duo (tmp/PLAN-redesign.md), from the base game's silhouette:
    a square frame full of copper coils and cables, a thin antenna spire with
    radiating feet at its centre. Duo dress: the frame in the tier paint, the
    Duo pair on its front, light strips on the rims. The spire is short and
    central: inside its box by design."""
    from families.duo import Tub, on_its_tiles, tier_marks
    p, t = m.p, m.tier
    with on_its_tiles(m, 3):
        tub = Tub(m, 2.9, 2.9, 0.26, 0.24)
        tub.ribs(p["dark_steel"])
        tub.rim(p["gold"] if t >= 5 else p["dark_steel"], inner=p["rubber"])
        tub.dress()
        tub.lights()
        tier_marks(m, tub)
        z0 = tub.rim_z
        # the coils: copper spirals filling the frame, cables between them
        for (x, y, r) in ((-0.62, -0.62, 0.3), (0.62, -0.62, 0.3), (-0.62, 0.55, 0.26), (0.62, 0.55, 0.26),
                          (0, -0.75, 0.2), (-0.8, 0, 0.2), (0.8, 0, 0.2)):
            for k in range(4):
                m.torus(r - 0.03 * k, 0.04, (x, y, z0 + 0.02 + k * 0.045), p["copper"])
        cable = {"red": kit.H["material"]("beacon_cable_red", (0.5, 0.08, 0.06), 0.0, 0.5),
                 "blue": kit.H["material"]("beacon_cable_blue", (0.08, 0.15, 0.45), 0.0, 0.5)}
        for (a, b, c) in (((-0.62, -0.62), (0, -0.1), "red"), ((0.62, -0.62), (0, -0.1), "blue"),
                          ((-0.62, 0.55), (0, -0.1), "blue"), ((0.62, 0.55), (0, -0.1), "red")):
            m.pipe_path([(a[0], a[1], z0 + 0.12), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z0 + 0.04), (b[0], b[1], z0 + 0.12)],
                        0.03, cable[c])
        # the spire: radiating feet, a thin mast, ceramic collars, the focus
        sx0, sy0 = 0.0, -0.1
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.5
            m.rod((sx0 + 0.42 * math.cos(a), sy0 + 0.42 * math.sin(a), z0 + 0.02), (sx0, sy0, z0 + 0.3), 0.02, p["steel"], 8)
        Z2 = z0 + 0.25
        MZ = z0 + 0.78
        m.cyl(0.035, MZ - Z2, (sx0, sy0, (Z2 + MZ) / 2), p["steel"], vertices=12)
        ceramic = ceramic_of(m)
        for k in range(3):
            m.cyl(0.08 - 0.015 * k, 0.04, (sx0, sy0, Z2 + 0.1 + k * 0.13), ceramic, vertices=16)
        focus = MZ + 0.05
        m.sphere(0.06, (sx0, sy0, focus), p["steel"])
        if t >= 6:
            m.core((sx0, sy0, focus + 0.16), r=0.05)
        m.point("light", (sx0, sy0, focus))
        n = 3 if t < 4 else 4
        crown = m.spin("crown", FRAMES, turns=1 / n, location=(sx0, sy0, focus - 0.12))
        with m.under(crown):
            m.torus(0.14, 0.018, (0, 0, 0), p["frame"])
            for k in range(n):
                a = 2 * math.pi * k / n
                m.rod((0.14 * math.cos(a), 0.14 * math.sin(a), 0), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.1), 0.014,
                      p["steel"], 6)
                m.sphere(0.025, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.11), p["trim"])
        # powered: energy rings climb the spire, the focus pulses
        m.anim("beam", "glow", FRAMES)
        energy = kit.emitter("beacon_energy", (1.0, 1.0, 1.0), 0.8)
        for f, g in enumerate(m.frame_groups("beam")):
            ph = f / FRAMES
            with m.under(g):
                sc = 1.0 + 0.25 * math.sin(2 * math.pi * ph)
                m.sphere(0.07 * sc, (sx0, sy0, focus), energy)
                for k in range(2):
                    h = (ph + k / 2) % 1
                    m.torus(0.12 - 0.06 * h, 0.01, (sx0, sy0, Z2 + h * (MZ - Z2)), energy)


def ceramic_of(m):
    return kit.H["material"]("beacon_ceramic", (0.32, 0.17, 0.09), 0.0, 0.15)


FAMILY = {"key": "beacon", "build": build, "directions": 1, "icon_view": (0, 70)}
