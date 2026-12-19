"""Centrifuge (3x3): an armoured bowl where a rotor with swinging sample
buckets spins fast, hung from a drive motor on a bridge across the bowl.
The buckets glow uranium green; a vacuum pump at the back, a control desk
at the front.

Tiers: 1 three buckets, steel and amber; 2 bronze brackets, straps and
bowl bands; 3 sight ports and blue lights, four buckets; 4 titanium
armour on the bowl and pump fins; 5 gold trim, violet conduits on the
bridge, five buckets; 6 cryonite crystals on the bridge feet and a cyan
core at the rotor hub, six buckets.
"""

import math

from mathutils import Vector

from families import kit

BUCKETS = {1: 3, 2: 3, 3: 4, 4: 4, 5: 5, 6: 6}
FRAMES = 16  # the rotor turns one bucket spacing in 16 frames


def build(m):
    p, t = m.p, m.tier
    W = 2.9
    m.plinth(W, W)
    # octagonal skirt
    oct8 = [(1.36 * math.cos(math.pi / 8 + k * math.pi / 4) / math.cos(math.pi / 8),
             1.36 * math.sin(math.pi / 8 + k * math.pi / 4) / math.cos(math.pi / 8)) for k in range(8)]
    oct8 = [(x * 0.97, y * 0.97) for x, y in oct8]
    kit.H["prism"](oct8, 0, 0.14, 0.34, (0, 0, 0), p["frame"], bevel=0.02)
    # the bowl: armoured wall, rim, dark inside
    R, Z0, Z1 = 1.1, 0.34, 0.95
    m.ring(R, R - 0.1, Z0, Z1, (0, 0, 0), p["paint"], n=64)
    m.ring(R + 0.05, R - 0.12, Z1 - 0.02, Z1 + 0.05, (0, 0, 0), p["dark_steel"], n=64)
    m.cyl(R - 0.08, 0.05, (0, 0, Z0 + 0.02), p["dark_steel"], vertices=56)
    for k in range(12):  # wall ribs
        a = 2 * math.pi * k / 12
        m.box((0.07, 0.06, Z1 - Z0 - 0.06), (math.cos(a) * (R + 0.02), math.sin(a) * (R + 0.02), (Z0 + Z1) / 2),
              p["frame"], 0.01, rotation=(0, 0, a + math.pi / 2))
    # spindle well
    m.cyl(0.2, 0.3, (0, 0, Z0 + 0.15), p["steel"], vertices=32)

    # the bridge with the drive motor
    BZ = 1.65
    for sx in (-1, 1):
        x = sx * (R + 0.1)
        m.box((0.24, 0.42, BZ - 0.34), (x, 0.0, 0.34 + (BZ - 0.34) / 2), p["frame"], 0.03)
        m.box((0.32, 0.5, 0.1), (x, 0.0, 0.39), p["dark_steel"], 0.02)
        m.box((0.05, 0.3, 0.6), (x - sx * 0.125, 0.0, 0.95), p["hazard"], 0.005)
    m.box((2 * R + 0.44, 0.36, 0.2), (0, 0, BZ), p["paint_dark"], 0.03)
    m.box((2 * R + 0.5, 0.4, 0.04), (0, 0, BZ + 0.11), p["dark_steel"], 0.01)
    m.cyl(0.26, 0.4, (0, 0, BZ + 0.3), p["frame"], vertices=32)  # motor
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.box((0.04, 0.05, 0.32), (math.cos(a) * 0.27, math.sin(a) * 0.27, BZ + 0.3), p["dark_steel"], 0.005,
              rotation=(0, 0, a))
    m.cyl(0.29, 0.05, (0, 0, BZ + 0.52), p["trim"], vertices=32)
    m.cyl(0.12, 0.12, (0, 0, BZ + 0.6), p["dark_steel"], vertices=20)
    m.box((0.24, 0.2, 0.16), (0.3, 0.0, BZ + 0.2), p["dark_steel"], 0.02)  # terminal box
    m.point("light", (0, 0, 1.0))

    # vacuum pump at the back and control desk at the front
    m.cyl(0.22, 0.5, (-0.75, 1.15, 0.6), p["paint"], vertices=28)
    m.sphere(0.22, (-0.75, 1.15, 0.85), p["paint"], scale=(1, 1, 0.5))
    m.pipe_path([(-0.75, 1.15, 0.7), (-0.4, 1.0, 0.9), (-0.25, 0.95, 1.0)], 0.04, p["pipe"])
    m.box((0.5, 0.26, 0.34), (0.7, 1.2, 0.51), p["dark_steel"], 0.02)
    m.box((0.7, 0.3, 0.36), (0, -1.22, 0.52), p["dark_steel"], 0.03, rotation=(math.radians(-12), 0, 0))
    m.box((0.5, 0.03, 0.16), (0, -1.39, 0.58), p["window"], 0.008, rotation=(math.radians(-12), 0, 0))
    m.status_lights([(0.28, -1.4, 0.4), (-0.28, -1.4, 0.4), (0.0, -1.4, 0.39)], r=0.035)

    # tier equipment
    m.corner_brackets(W - 0.2, W - 0.2, 0.15, 0.34)
    if t >= 2:
        for z in (Z0 + 0.12, Z1 - 0.12):
            m.torus(R + 0.03, 0.025, (0, 0, z), p["trim"])
    if t >= 3:
        for a in (-math.pi / 2 - 0.55, -math.pi / 2 + 0.55):
            m.sight_port((math.cos(a) * (R + 0.02), math.sin(a) * (R + 0.02), 0.65), r=0.08,
                         facing=(math.cos(a) * 0.3, -1, 0))
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.4, 0.9, (sx * (R + 0.23), 0.0, 1.0), facing=(sx, 0, 0))
        m.fins(-0.95, -0.55, 1.37, 0.4, 0.85, count=4, facing=(0, 1, 0))
    if t >= 5:
        m.gold_trim(2 * R + 0.44, 0.36, BZ + 0.09)
        for sx in (-1, 1):
            m.conduits([[(sx * (R + 0.23), -0.2, 0.45), (sx * (R + 0.23), -0.2, BZ - 0.05), (sx * 0.3, -0.2, BZ - 0.05)]],
                       r=0.028)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * (R + 0.1), -0.32, 0.45), count=3, size=0.28, seed=int(41 + sx))

    # the rotor: hub, arms and swinging buckets, spinning fast
    n = BUCKETS[t]
    ZR = 0.72
    rotor = m.spin("rotor", FRAMES, turns=1 / n, location=(0, 0, ZR))
    glow = m.anim("tubes", "glow", FRAMES, location=(0, 0, ZR))
    m.anims["tubes"]["set"] = lambda f: setattr(glow, "rotation_euler", (0, 0, 2 * math.pi / n * f / FRAMES))
    uranium = kit.emitter("centrifuge_uranium", (0.2, 1.0, 0.15), 0.55)
    tube = kit.H["material"]("centrifuge_tube", (0.1, 0.3, 0.08), 0.0, 0.2, emit=((0.3, 0.9, 0.25), 0.35))
    with m.under(rotor):
        m.cyl(0.24, 0.16, (0, 0, 0), p["steel"], vertices=32)
        m.cyl(0.06, BZ - ZR, (0, 0, (BZ - ZR) / 2), p["steel"], vertices=16)  # spindle up to the motor
        m.cyl(0.14, 0.05, (0, 0, 0.1), p["paint_dark"], vertices=24)
        for k in range(n):
            a = 2 * math.pi * k / n
            c, s = math.cos(a), math.sin(a)
            m.box((0.7, 0.1, 0.06), (0.45 * c, 0.45 * s, 0.03), p["frame"], 0.015, rotation=(0, 0, a))
            # bucket swung outward: an open cradle holding the sample tube
            a0, a1, d = bucket(c, s)
            m.rod(a0, a1, 0.065, tube)
            rot = d.to_track_quat("Z", "Y").to_euler()
            for e in (a0, a1):
                m.torus(0.095, 0.025, tuple(e), p["trim"] if t >= 2 else p["steel"], rotation=rot)
            m.rod(a0 + Vector((-s, c, 0)) * 0.095, a1 + Vector((-s, c, 0)) * 0.095, 0.018, p["dark_steel"])
            m.rod(a0 - Vector((-s, c, 0)) * 0.095, a1 - Vector((-s, c, 0)) * 0.095, 0.018, p["dark_steel"])
            m.rod((0.75 * c, 0.75 * s, 0.03), tuple((a0 + a1) / 2), 0.02, p["frame"])
        if t >= 6:
            m.core((0, 0, 0.25), r=0.1)
    with m.under(glow):
        for k in range(n):
            a = 2 * math.pi * k / n
            c, s = math.cos(a), math.sin(a)
            a0, a1, _ = bucket(c, s)
            m.rod(a0, a1, 0.067, uranium)


def bucket(c, s):
    """Ends and axis of the bucket at direction (c, s), swung out 55 degrees."""
    d = Vector((c * math.sin(math.radians(55)), s * math.sin(math.radians(55)), math.cos(math.radians(55))))
    centre = Vector((0.86 * c, 0.86 * s, 0.0))
    return centre - d * 0.15, centre + d * 0.15, d


FAMILY = {"key": "centrifuge", "build": build, "directions": 1, "icon_view": (0, 50), "height": 0.65}
