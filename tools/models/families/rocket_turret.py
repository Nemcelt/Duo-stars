"""Rocket turret (3x3, Gleba), after the base game's: a round fluted bunker
open on a toothed ring, hoses and a green nutrient flask on its flanks, and a
big painted dome in 64 directions, with one large red eye and two small ones
at its brow and a launcher pod of three tubes hugging each shoulder. The
mouths of the tubes are sealed by living membranes the rockets punch through.

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights, a lit
targeting eye ring and sight ports; 4 titanium armour on the pods and
radiator fins on the yoke; 5 gold trim and violet conduits along the
trunnion; 6 cryonite crystals and a cyan cell behind the yoke.
Rendered by gun_turret.render_turret.
"""

import math

from families import gun_turret as turret
from families import kit

PIVOT = 0.34  # the ring the dome sits in
SINK = 0.2
POD_X = 0.74  # pod axis
POD_Z = 0.22  # pod height above the pivot
ELEVATION = math.radians(10)


def mat(name, *args, **kw):
    return kit.H["material"](name, *args, **kw)


def membrane(m):
    return mat("fam_membrane", (0.52, 0.6, 0.26), 0.0, 0.35, noise=0.35, transmission=0.15)


def eye():
    """The red eyes: dark in colour, bright in the glow pass."""
    return mat("fam_rocket_eye", (0.4, 0.03, 0.02), 0.0, 0.1, glow=(1.0, 0.12, 0.06), cold=(0.45, 0.05, 0.04))


# ---------------------------------------------------------------- the base

def rocket_base(m):
    p, t = m.p, m.tier
    m.cyl(1.24, 0.08, (0, 0, 0.04), p["dark_steel"], vertices=64)
    m.cone(1.12, 0.92, 0.3, (0, 0, 0.21), p["frame"], vertices=64)
    # the flutes: painted staves leaning in round the wall, dark ones between
    for k in range(20):
        a = 2 * math.pi * (k + 0.5) / 20
        x, y = math.sin(a), -math.cos(a)
        m.box((0.19, 0.1, 0.36), (x * 1.06, y * 1.06, 0.21), p["paint"] if k % 2 else p["paint_dark"], 0.035,
              rotation=(-0.5, 0, a))
        m.box((0.16, 0.18, 0.07), (x * 1.2, y * 1.2, 0.06), p["dark_steel"], 0.02, rotation=(0, 0, a))
        if t >= 2:
            m.sphere(0.03, (x * 1.19, y * 1.19, 0.11), p["bronze"])
    # the toothed ring, open on a dark well
    m.ring(0.96, 0.74, 0.32, 0.42, (0, 0, 0), p["frame"], n=64)
    m.ring(0.78, 0.7, 0.3, 0.44, (0, 0, 0), p["dark_steel"], n=64)
    m.cyl(0.72, 0.02, (0, 0, 0.3), p["black"], vertices=48, bevel=0)
    for k in range(36):
        a = 2 * math.pi * k / 36
        m.box((0.035, 0.09, 0.04), (0.84 * math.sin(a), -0.84 * math.cos(a), 0.43), p["steel"], 0.006, rotation=(0, 0, a))
    if t >= 2:
        m.torus(0.97, 0.022, (0, 0, 0.4), p["trim"])
    # nutrient flask on the front right, hoses on the front left
    fluid = mat("fam_nutrient", (0.25, 0.4, 0.06), 0.0, 0.2, glow=(0.2, 0.34, 0.05), cold=(0.36, 0.5, 0.1))
    m.cyl(0.13, 0.26, (0.98, -0.78, 0.22), fluid, axis="x", vertices=28)
    for x in (0.84, 1.12):
        m.cyl(0.15, 0.06, (x, -0.78, 0.22), p["dark_steel"], axis="x", vertices=28)
    for d in (0.0, 0.14):
        m.pipe_path([(-1.0 - d * 0.5, -0.5 - d, 0.1), (-0.96 - d * 0.5, -0.55 - d, 0.34), (-0.78, -0.5 - d * 0.6, 0.42)], 0.05,
                    p["rubber"])
    m.box((0.34, 0.12, 0.2), (0, -1.14, 0.2), p["dark_steel"], 0.03)  # loading hatch
    m.box((0.3, 0.03, 0.05), (0, -1.21, 0.26), p["hazard"], 0.008)
    if t >= 3:
        m.status_lights([(sx * 0.3, -0.93, 0.42) for sx in (-1, 1)], r=0.035)
        m.sight_port((0, -1.21, 0.16), r=0.055)
    if t >= 4:
        for k in (3, 5, 14, 16):
            a = 2 * math.pi * (k + 0.5) / 20
            m.box((0.17, 0.03, 0.26), (1.11 * math.sin(a), -1.11 * math.cos(a), 0.22), p["titanium"], 0.01,
                  rotation=(-0.5, 0, a))
    if t >= 5:
        m.torus(0.76, 0.02, (0, 0, 0.445), p["gold"])
        m.conduits([[(sx * 0.5, -1.1, 0.12), (sx * 0.42, -0.86, 0.42)] for sx in (-1, 1)], r=0.028)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 1.14, -0.98 if sx < 0 else -1.05, 0.05), count=3, size=0.24, seed=int(21 + sx))


# ---------------------------------------------------------------- the head

def pod(m, sx):
    """A launcher pod of three tubes on the shoulder sx, pitched up a little."""
    p, t = m.p, m.tier
    group = m.empty(f"pod{sx}", m.turret["head"], location=(sx * POD_X, 0.0, POD_Z))
    group.rotation_euler = (ELEVATION, 0, 0)
    skin = membrane(m)
    with m.under(group):
        m.box((0.3, 0.56, 0.3), (0, 0.0, 0), p["frame"], 0.07)
        m.box((0.32, 0.2, 0.32), (0, -0.06, 0.0), p["paint"], 0.07)
        m.box((0.28, 0.06, 0.26), (0, -0.3, 0), p["dark_steel"], 0.03)
        for x, z in ((-0.07, -0.07), (0.07, -0.07), (0.0, 0.07)):
            m.cyl(0.072, 0.14, (x, 0.3, z), p["dark_steel"], axis="y", vertices=22)
            m.cyl(0.078, 0.03, (x, 0.36, z), p["trim"] if t >= 2 else p["bronze"], axis="y", vertices=22)
            m.cyl(0.055, 0.02, (x, 0.375, z), skin, axis="y", vertices=20, bevel=0)
        if t >= 4:
            m.box((0.03, 0.36, 0.16), (sx * 0.155, 0.0, 0.0), p["titanium"], 0.01)
        if t >= 5:
            m.box((0.31, 0.03, 0.31), (0, 0.2, 0), p["gold"], 0.05)


def rocket_head(m, head):
    p, t = m.p, m.tier
    red = eye()
    with m.under(head):
        m.cyl(0.66, 0.08, (0, 0, 0.03), p["dark_steel"], vertices=48)  # turntable
        m.cyl(0.6, 0.07, (0, 0, 0.09), p["frame"], vertices=48)
        # the dome: painted, a dark brow band in front, seams over the top
        m.sphere(0.62, (0, -0.02, 0.12), p["paint"], scale=(1, 1, 0.82))
        for k in range(3):
            a = math.pi / 2 + (k - 1) * 0.62
            m.pipe_path([(0.625 * math.cos(e) * math.cos(a), -0.02 + 0.625 * math.cos(e) * math.sin(a), 0.12 + 0.515 * math.sin(e))
                         for e in [i * 0.3 for i in range(1, 10)]], 0.014, p["paint_dark"])
        m.torus(0.625, 0.035, (0, -0.02, 0.15), p["trim"] if t >= 2 else p["dark_steel"])
        # the face: a dark muzzle with the big eye, a small eye each side
        m.box((0.6, 0.22, 0.2), (0, 0.52, 0.17), p["dark_steel"], 0.07)
        m.cyl(0.13, 0.12, (0, 0.62, 0.19), p["frame"], axis="y", vertices=28)
        m.sphere(0.105, (0, 0.67, 0.19), red, scale=(1, 0.7, 1))
        for sx in (-1, 1):
            m.cyl(0.07, 0.1, (sx * 0.23, 0.6, 0.16), p["frame"], axis="y", vertices=20)
            m.sphere(0.055, (sx * 0.23, 0.65, 0.16), red, scale=(1, 0.7, 1))
            # shoulders the pods sit on, cable from the back
            m.cyl(0.1, 0.24, (sx * 0.5, 0.0, 0.26), p["dark_steel"], axis="x", vertices=20)
            m.pipe_path([(sx * 0.2, -0.5, 0.2), (sx * 0.42, -0.5, 0.18), (sx * 0.62, -0.32, 0.24)], 0.03, p["rubber"])
        m.box((0.3, 0.14, 0.2), (0, -0.58, 0.18), p["frame"], 0.04)
        m.cyl(0.13, 0.05, (0, -0.04, 0.63), p["frame"], vertices=24)  # crown hatch
        if t >= 3:
            m.status_lights([(sx * 0.08, -0.66, 0.22) for sx in (-1, 1)], r=0.03)
            m.cyl(0.07, 0.03, (0, -0.04, 0.66), p["window"], vertices=20)
        if t >= 4:
            for k in range(4):
                m.box((0.24, 0.02, 0.16), (0, -0.64 - 0.02 * k, 0.17), p["titanium"], 0.004)
        if t >= 5:
            m.torus(0.135, 0.018, (0, -0.04, 0.65), p["gold"])
            m.conduits([[(sx * 0.33, -0.38, 0.47), (sx * 0.37, 0.0, 0.55), (sx * 0.33, 0.34, 0.48)] for sx in (-1, 1)], r=0.02)
        if t >= 6:
            m.core((0, -0.04, 0.67), r=0.08)
    for sx in (-1, 1):
        pod(m, sx)


def build(m):
    base, head = turret.turret_groups(m, pivot=PIVOT, sink=SINK)
    with m.under(base):
        rocket_base(m)
    rocket_head(m, head)
    turret.aim_icon(m)


def render(stage, m):
    from families import radar
    if radar.FEW:  # quick look while iterating
        turret.DIRECTIONS, turret.RAISING = 8, 2
    return turret.render_turret(stage, m)


FAMILY = {"key": "rocket-turret", "build": build, "render": render, "icon_view": (0, 45)}
