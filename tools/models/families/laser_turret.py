"""Laser turret (2x2): a square stepped base with four capacitor towers, and
a mast that rises out of it carrying the emitter pod high (the beam leaves
the red lens 1.31 tiles up and 0.86 out, as the prototype's source offsets).

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights and a
sight port; 4 titanium armour shells and radiator fins; 5 gold trim and
violet conduits from the capacitors; 6 cryonite crystals and a cyan cell.
Rendered by gun_turret.render_turret.
"""

import math

from families import gun_turret as turret

PIVOT = 0.46  # top of the base socket
POD = 0.85  # emitter axis above the pivot: 1.31 tiles up
LENS = 0.86  # lens tip, forward of the axis


def laser_base(m):
    p, t = m.p, m.tier
    m.box((1.78, 1.78, 0.08), (0, 0, 0.04), p["dark_steel"], 0.03)
    m.box((1.5, 1.5, 0.3), (0, 0, 0.23), p["frame"], 0.05, taper=0.78)
    slope = math.atan2(0.75 - 0.585, 0.3)
    for k in range(4):  # painted plates on the four slopes
        a = -k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        y = 0.67
        m.box((0.78, 0.03, 0.27), (-s * y, c * y, 0.23), p["paint"], 0.01, rotation=(slope, 0, a))
    m.box((1.2, 1.2, 0.05), (0, 0, 0.39), p["dark_steel"], 0.02)
    # socket the mast slides in
    m.cyl(0.3, 0.08, (0, 0, 0.42), p["frame"], vertices=40)
    m.cyl(0.2, 0.02, (0, 0, 0.465), p["black"], vertices=32, bevel=0)
    m.torus(0.3, 0.022, (0, 0, 0.455), p["trim"] if t >= 2 else p["steel"])
    # capacitor towers on the corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.68, sy * 0.68
            m.cyl(0.15, 0.5, (x, y, 0.33), p["dark_steel"], vertices=24)
            m.cyl(0.155, 0.1, (x, y, 0.4), p["paint"], vertices=24)
            m.cyl(0.12, 0.05, (x, y, 0.605), p["frame"], vertices=24)
            m.cyl(0.05, 0.06, (x, y, 0.65), p["copper"], vertices=12)
            if t >= 2:
                m.torus(0.155, 0.016, (x, y, 0.2), p["trim"])
                m.torus(0.155, 0.016, (x, y, 0.47), p["trim"])
            if t < 5:  # power cables to the socket (conduits from tier 5)
                m.pipe_path([(x * 0.8, y * 0.8, 0.12), (x * 0.4, y * 0.4, 0.42)], 0.025, p["rubber"])
    # tier equipment
    if t >= 2:
        for sx in (-1, 1):
            m.rivets((sx * 0.3, -0.86, 0.085), (sx * 0.5, -0.86, 0.085), 3, (0, 0, 1))
    if t >= 3:
        spots = [(sx * 0.68, -0.68 - 0.15, 0.3) for sx in (-1, 1)]
        m.status_lights(spots + [(0, -0.62, 0.32)], r=0.035)
        m.sight_port((0, -0.64, 0.2), r=0.06)
    if t >= 4:
        for k in range(4):
            a = -k * math.pi / 2
            c, s = math.cos(a), math.sin(a)
            m.box((0.5, 0.04, 0.12), (-s * 0.705, c * 0.705, 0.2), p["titanium"], 0.01, rotation=(slope, 0, a))
    if t >= 5:
        m.box((1.24, 1.24, 0.03), (0, 0, 0.415), p["gold"], 0.008)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.conduits([[(sx * 0.6, sy * 0.6, 0.45), (sx * 0.28, sy * 0.28, 0.45)]], r=0.028)
    if t >= 6:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.crystals((sx * 0.68, sy * 0.68, 0.66), count=3, size=0.2, seed=int(11 + sx + 3 * sy))


def laser_head(m, head):
    p, t = m.p, m.tier
    lens = m.p["lens"] = m.p.get("lens") or turret_lens(m)
    z = POD
    with m.under(head):
        m.cyl(0.24, 0.05, (0, 0, 0.025), p["frame"], vertices=32)
        # telescopic mast
        m.cyl(0.085, 0.76, (0, 0, 0.38), p["steel"], vertices=24)
        for zz in (0.28, 0.52):
            m.cyl(0.11, 0.05, (0, 0, zz), p["dark_steel"], vertices=24)
        # yoke holding the pod
        m.box((0.56, 0.14, 0.06), (0, -0.02, 0.68), p["dark_steel"], 0.02)
        for sx in (-1, 1):
            m.box((0.05, 0.14, 0.24), (sx * 0.27, -0.02, 0.8), p["frame"], 0.015)
            m.cyl(0.05, 0.04, (sx * 0.29, -0.02, z), p["trim"] if t >= 2 else p["steel"], axis="x", vertices=16)
        # the pod: painted body, rounded back
        m.cyl(0.2, 0.66, (0, 0.04, z), p["paint"], axis="y", vertices=32)
        m.sphere(0.2, (0, -0.29, z), p["paint"], scale=(1, 0.55, 1))
        m.box((0.12, 0.44, 0.05), (0, 0.0, z + 0.2), p["frame"], 0.015)  # spine
        # focusing tube, cooling rings and the lens
        m.cyl(0.1, 0.24, (0, 0.46, z), p["frame"], axis="y", vertices=24)
        for y in (0.4, 0.5):
            m.cyl(0.125, 0.025, (0, y, z), p["dark_steel"], axis="y", vertices=24)
        m.cone(0.1, 0.14, 0.16, (0, 0.66, z), p["dark_steel"], rotation=(-math.pi / 2, 0, 0), vertices=24)
        m.cyl(0.11, 0.03, (0, 0.74, z), p["frame"], axis="y", vertices=24)
        m.cyl(0.095, 0.03, (0, 0.755, z), lens, axis="y", vertices=24, bevel=0)
        # side radiators
        fins = 3 if t < 4 else 5
        for sx in (-1, 1):
            for k in range(fins):
                y = -0.16 + k * 0.32 / (fins - 1)
                m.box((0.08, 0.03, 0.28), (sx * 0.22, y, z), p["frame"], 0.008)
        # tier equipment
        if t >= 2:
            for y in (-0.2, 0.3):
                m.cyl(0.208, 0.03, (0, y, z), p["trim"], axis="y", vertices=32)
        if t >= 3:
            m.status_lights([(x, -0.38, z + 0.02) for x in (-0.08, 0.08)], r=0.025)
            m.cyl(0.055, 0.02, (0.0, 0.18, z + 0.22), p["trim"], vertices=16)  # top sight port
            m.cyl(0.042, 0.03, (0.0, 0.18, z + 0.23), p["window"], vertices=16)
        if t >= 4:
            for sx in (-1, 1):
                m.box((0.03, 0.36, 0.22), (sx * 0.27, 0.06, z), p["titanium"], 0.01)
        if t >= 5:
            m.cyl(0.13, 0.02, (0, 0.6, z), p["gold"], axis="y", vertices=24)
            m.conduits([[(sx * 0.07, -0.3, z + 0.16), (sx * 0.07, 0.3, z + 0.16)] for sx in (-1, 1)], r=0.018)
            m.conduits([[(0, 0, 0.1), (0, 0, 0.62)]], r=0.02)
        if t >= 6:
            m.core((0, -0.37, z), r=0.08)
            m.crystals((0, -0.12, z + 0.22), count=3, size=0.14, seed=5)


def turret_lens(m):
    """The red laser lens: dark in colour, bright in the glow pass."""
    return kit_material()("fam_laser_lens", (0.3, 0.03, 0.03), 0.0, 0.1, glow=(1.0, 0.18, 0.12),
                          cold=(0.32, 0.05, 0.04))


def kit_material():
    return turret.kit.H["material"]


def build(m):
    base, head = turret.turret_groups(m, pivot=PIVOT, sink=0.5)
    with m.under(base):
        laser_base(m)
    laser_head(m, head)
    turret.aim_icon(m)


FAMILY = {"key": "laser-turret", "build": build, "render": turret.render_turret, "icon_view": (0, 45)}
