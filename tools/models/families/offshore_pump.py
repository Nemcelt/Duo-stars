"""Offshore pump (1x1 on the shore, 4 directions, water to the north, output
pipe to the south): a concrete footing with piers on the bank (base_pictures,
drawn as a ground patch), a painted volute casing with a window on top where
the fluid swirls (fluid_animation, runtime tint; the window bars are the
glass_pictures), an intake arm reaching north over the water with a turning
drive collar, and the strainer basket under the water (underwater_pictures).

Tiers: 1 steel and amber; 2 bronze bands; 3 blue lights and a sight port;
4 titanium armour plates; 5 gold window ring and a violet conduit; 6 a
cryonite crystal cluster on the footing.
"""

import math

from . import kit
from .pump import white_fluid

FRAMES = 16
CZ = 0.5  # casing top
ARM_Z = 0.42  # intake arm height
TIP = 1.32  # intake arm end, over the water (y)


def footing(m):
    """Footing and piers: their own part (base_pictures)."""
    p = m.p
    group = m.anim("legs", "color", 1)
    with m.under(group):
        m.box((0.98, 0.8, 0.1), (0, 0.1, 0.05), p["concrete"], 0.03)
        for sx in (-1, 1):
            m.box((0.16, 0.5, 0.14), (sx * 0.3, 0.75, 0.04), p["concrete"], 0.02)  # piers into the bank
            m.box((0.18, 0.08, 0.1), (sx * 0.3, 0.98, 0.0), p["dark_steel"], 0.01)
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
    p, t = m.p, m.tier
    m.box((0.6, 0.6, 0.08), (0, 0, 0.14), p["dark_steel"], 0.02)
    m.cyl(0.27, CZ - 0.18, (0, 0, 0.18 + (CZ - 0.18) / 2), p["paint"], vertices=40)
    m.cyl(0.29, 0.06, (0, 0, 0.22), p["dark_steel"], vertices=40)
    m.ring(0.29, 0.19, CZ - 0.02, CZ + 0.04, (0, 0, 0), p["dark_steel"], n=40)
    m.cyl(0.19, 0.04, (0, 0, CZ - 0.06), p["black"], vertices=32)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.sphere(0.02, (0.24 * math.cos(a), 0.24 * math.sin(a), CZ + 0.045), p["steel"])
    # outlet pipe to the south edge, flanged
    m.cyl(0.11, 0.3, (0, -0.36, 0.26), p["pipe"], axis="y", vertices=24)
    m.cyl(0.15, 0.05, (0, -0.47, 0.26), p["trim"] if t >= 2 else p["steel"], axis="y", vertices=24)
    # intake arm: up out of the casing, north over the water, down to the strainer
    m.pipe_path([(0, 0.2, ARM_Z), (0, TIP, ARM_Z), (0, TIP, -0.02)], 0.1, p["pipe"])
    m.cyl(0.14, 0.05, (0, 0.3, ARM_Z), p["dark_steel"], axis="y", vertices=24)
    for sx in (-1, 1):  # arm braces down to the piers
        m.rod((sx * 0.3, 0.95, 0.06), (sx * 0.06, 0.8, ARM_Z - 0.06), 0.025, p["steel"])
    m.cyl(0.13, 0.08, (0, TIP, ARM_Z + 0.08), p["paint_dark"], vertices=24)  # elbow cap
    m.status_lights([(0.18, -0.27, 0.42), (-0.18, -0.27, 0.42)], r=0.028)
    if t >= 2:
        m.torus(0.275, 0.02, (0, 0, 0.36), p["trim"])
        m.cyl(0.115, 0.04, (0, 0.95, ARM_Z), p["trim"], axis="y", vertices=24)
    if t >= 3:
        m.sight_port((0.27, 0, 0.34), r=0.05, facing=(1, 0, 0))
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.3, 0.2, (sx * 0.28, -0.05, 0.34), facing=(sx, 0, 0), bolts=False)
    if t >= 5:
        m.torus(0.22, 0.02, (0, 0, CZ + 0.045), p["gold"])
        m.conduits([[(-0.42, -0.35, 0.12), (-0.42, 0.3, 0.12), (-0.1, 0.4, ARM_Z - 0.1)]], r=0.02)
    if t >= 6:
        m.crystals((0.36, -0.3, 0.1), count=3, size=0.22, seed=2)
    # turning drive collar on the arm
    collar = m.spin("rotor", FRAMES, axis="y", turns=1 / 4, location=(0, 0.62, ARM_Z))
    with m.under(collar):
        m.cyl(0.13, 0.1, (0, 0, 0), p["steel"], axis="y", vertices=24)
        for k in range(4):
            a = 2 * math.pi * k / 4
            m.box((0.05, 0.12, 0.05), (0.13 * math.cos(a), 0, 0.13 * math.sin(a)), p["paint"], 0.006)
    # fluid swirl and window bars, as on the pump
    swirl = m.spin("fluid", FRAMES, turns=1 / 4, location=(0, 0, CZ - 0.03))
    mat = white_fluid()
    with m.under(swirl):
        m.cyl(0.18, 0.02, (0, 0, -0.01), mat, vertices=32)
        for k in range(4):
            a = 2 * math.pi * k / 4
            for j in range(4):
                b = a + j * 0.3
                r = 0.05 + j * 0.035
                m.sphere(0.03, (r * math.cos(b), r * math.sin(b), 0.01), mat, scale=(1.4, 0.8, 0.4))
    glass = m.anim("glass", "color", 1)
    with m.under(glass):
        for a in (0, math.pi / 2):
            m.box((0.4, 0.03, 0.025), (0, 0, CZ + 0.05), p["dark_steel"], 0.005, rotation=(0, 0, a + math.pi / 4))
        m.cyl(0.04, 0.03, (0, 0, CZ + 0.055), p["trim"], vertices=16)


def build(m):
    footing(m)
    underwater(m)
    casing(m)


FAMILY = {"key": "offshore-pump", "build": build, "directions": 4, "icon_view": (0, 45)}
