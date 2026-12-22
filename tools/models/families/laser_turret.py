"""Laser turret (2x2), after the base game's: an open tripod of girders with a
green capacitor tube and a gearbox in it, and a long boxy painted laser pod on
a stub mast: black cooling slots on its flanks, a slimmer snout ending in
three claws round the red lens, a power cable looping from its back.

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights and a
sight port; 4 titanium armour shells and radiator fins; 5 gold trim and
violet conduits up the mast; 6 cryonite crystals and a cyan cell.
Rendered by gun_turret.render_turret.
"""

import math

from families import gun_turret as turret

PIVOT = 0.25  # top of the mast socket
POD = 0.29  # pod axis above the pivot
LENS = 0.86  # lens tip, forward of the axis


def laser_base(m):
    p, t = m.p, m.tier
    # four girder legs from the corners up to the socket collar
    for sx in (-1, 1):
        for sy in (-1, 1):
            fy = 0.78 if sy < 0 else 0.66
            foot, top = (sx * 0.78, sy * fy, 0.06), (sx * 0.2, sy * 0.2, PIVOT - 0.02)
            m.box((0.24, 0.24, 0.06), (sx * 0.78, sy * fy, 0.035), p["dark_steel"], 0.02)
            for d in (-0.075, 0.075):
                m.rod((foot[0] + sx * d, foot[1] - sy * d, foot[2]), (top[0] + sx * d, top[1] - sy * d, top[2]), 0.032,
                      p["steel"], vertices=10)
            for u in (0.3, 0.6):
                c = [a + (b - a) * u for a, b in zip(foot, top)]
                m.box((0.05, 0.2, 0.03), c, p["frame"], 0.006, rotation=(0, 0, sx * sy * -math.pi / 4))
            m.sphere(0.04, (foot[0], foot[1], 0.08), p["trim"] if t >= 2 else p["steel"])
    for y in (-0.78, 0.66):  # ties between the feet
        m.rod((-0.7, y, 0.07), (0.7, y, 0.07), 0.025, p["frame"], vertices=10)
    for sx in (-1, 1):
        m.rod((sx * 0.78, -0.7, 0.07), (sx * 0.78, 0.6, 0.07), 0.025, p["frame"], vertices=10)
    # the painted gearbox under the socket, front face with its hazard plate
    m.box((0.62, 0.56, 0.24), (0, -0.04, 0.14), p["paint"], 0.05, taper=0.8)
    m.box((0.26, 0.03, 0.12), (0, -0.315, 0.12), p["dark_steel"], 0.01)
    m.cyl(0.22, 0.06, (0, 0, PIVOT - 0.03), p["frame"], vertices=36)
    m.cyl(0.15, 0.02, (0, 0, PIVOT + 0.003), p["black"], vertices=28, bevel=0)
    m.torus(0.22, 0.02, (0, 0, PIVOT - 0.005), p["trim"] if t >= 2 else p["steel"])
    # capacitor tubes lying either side: green glass between copper caps
    tube = kit_material()("fam_laser_tube", (0.2, 0.42, 0.22), 0.1, 0.15, glow=(0.12, 0.5, 0.2), cold=(0.22, 0.42, 0.25))
    for sx in (-1, 1):
        m.cyl(0.085, 0.3, (sx * 0.46, -0.36, 0.14), tube, axis="y", vertices=24)
        for y in (-0.54, -0.18):
            m.cyl(0.1, 0.07, (sx * 0.46, y, 0.14), p["copper"], axis="y", vertices=24)
        m.pipe_path([(sx * 0.46, -0.14, 0.14), (sx * 0.46, 0.06, 0.12), (sx * 0.28, 0.1, 0.16)], 0.024, p["rubber"])
    if t >= 2:
        m.rivets((-0.22, -0.31, 0.21), (0.22, -0.31, 0.21), 5, (0, -1, 0))
    if t >= 3:
        m.status_lights([(sx * 0.2, -0.32, 0.12) for sx in (-1, 1)], r=0.03)
        m.sight_port((0, -0.33, 0.12), r=0.05)
    if t >= 4:
        for sx in (-1, 1):
            m.box((0.03, 0.3, 0.14), (sx * 0.31, 0.04, 0.13), p["titanium"], 0.01, rotation=(0, -sx * 0.2, 0))
    if t >= 5:
        m.torus(0.245, 0.016, (0, 0, PIVOT - 0.045), p["gold"])
        for sx in (-1, 1):
            m.conduits([[(sx * 0.68, -0.7, 0.12), (sx * 0.24, -0.24, PIVOT - 0.03)]], r=0.025)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 0.8, -0.5, 0.04), count=3, size=0.2, seed=int(11 + sx))


def laser_head(m, head):
    p, t = m.p, m.tier
    lens = m.p["lens"] = m.p.get("lens") or turret_lens(m)
    z = POD
    with m.under(head):
        # stub mast and the cradle the pod rests in
        m.cyl(0.17, 0.05, (0, 0, 0.02), p["frame"], vertices=32)
        m.cyl(0.1, 0.24, (0, 0, 0.12), p["steel"], vertices=24)
        m.box((0.3, 0.2, 0.05), (0, 0.02, z - 0.19), p["dark_steel"], 0.015)
        for sx in (-1, 1):
            m.rod((sx * 0.1, -0.02, 0.06), (sx * 0.12, 0.2, z - 0.12), 0.026, p["silver"], vertices=10)  # tilt rams
        # the pod: a long painted box with cut edges, slimmer in front
        m.box((0.34, 0.5, 0.28), (0, -0.06, z), p["paint"], 0.07)
        m.box((0.3, 0.12, 0.25), (0, 0.24, z), p["frame"], 0.04)
        m.box((0.32, 0.2, 0.26), (0, 0.38, z), p["paint"], 0.06)
        for sx in (-1, 1):  # black cooling slots, slanted
            for k in range(4):
                m.box((0.02, 0.05, 0.19), (sx * 0.168, -0.22 + k * 0.105, z), p["black"], 0.004, rotation=(0.3, 0, 0))
        for k in range(4):
            m.box((0.2, 0.045, 0.02), (0, -0.22 + k * 0.105, z + 0.135), p["black"], 0.004)
        m.box((0.24, 0.05, 0.2), (0, -0.32, z), p["dark_steel"], 0.02)  # back plate
        # the snout: a cone, the red lens between three claws
        m.cone(0.13, 0.09, 0.16, (0, 0.55, z), p["frame"], rotation=(-math.pi / 2, 0, 0), vertices=28)
        m.cyl(0.1, 0.04, (0, 0.64, z), p["dark_steel"], axis="y", vertices=24)
        m.cyl(0.07, 0.03, (0, 0.665, z), lens, axis="y", vertices=24, bevel=0)
        for k in range(3):
            a = math.pi / 2 + 2 * math.pi * k / 3
            c, s = math.cos(a), math.sin(a)
            m.rod((0.105 * c, 0.6, z + 0.105 * s), (0.1 * c, 0.76, z + 0.1 * s), 0.025, p["steel"], vertices=10)
            m.rod((0.1 * c, 0.76, z + 0.1 * s), (0.045 * c, LENS, z + 0.045 * s), 0.02, p["steel"], vertices=10)
        # power cable looping from the back of the pod to the mast
        m.pipe_path([(0.1, -0.33, z + 0.02), (0.2, -0.4, z - 0.08), (0.2, -0.32, 0.12), (0.08, -0.12, 0.05)], 0.028, p["rubber"])
        if t >= 2:
            for y in (-0.29, 0.17):
                m.box((0.355, 0.03, 0.295), (0, y, z), p["trim"], 0.03)
        if t >= 3:
            m.status_lights([(x, -0.35, z + 0.04) for x in (-0.06, 0.06)], r=0.022)
            m.cyl(0.05, 0.02, (0, 0.38, z + 0.135), p["trim"], vertices=16)
            m.cyl(0.038, 0.03, (0, 0.38, z + 0.14), p["window"], vertices=16)
        if t >= 4:
            for sx in (-1, 1):
                m.box((0.02, 0.16, 0.16), (sx * 0.165, 0.38, z), p["titanium"], 0.008)
        if t >= 5:
            m.cyl(0.135, 0.02, (0, 0.485, z), p["gold"], axis="y", vertices=28)
            m.conduits([[(sx * 0.13, -0.28, z + 0.12), (sx * 0.13, 0.14, z + 0.12)] for sx in (-1, 1)], r=0.017)
        if t >= 6:
            m.core((0, 0.24, z + 0.07), r=0.055)


def turret_lens(m):
    """The red laser lens: dark in colour, bright in the glow pass."""
    return kit_material()("fam_laser_lens", (0.3, 0.03, 0.03), 0.0, 0.1, glow=(1.0, 0.18, 0.12),
                          cold=(0.32, 0.05, 0.04))


def kit_material():
    return turret.kit.H["material"]


def build(m):
    base, head = turret.turret_groups(m, pivot=PIVOT, sink=0.18)
    with m.under(base):
        laser_base(m)
    laser_head(m, head)
    turret.aim_icon(m)


FAMILY = {"key": "laser-turret", "build": build, "render": turret.render_turret, "icon_view": (0, 45)}
