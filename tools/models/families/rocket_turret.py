"""Rocket turret (3x3, Gleba): an octagonal magazine bunker with loading
hatches, a blast deflector at the back and two spore-filter pods in steel
cages, and a head in 64 directions: a sensor yoke on a trunnion carrying two
launcher pods of three tubes each, raised a little. The tubes sit at the
prototype's projectile offsets (x 0.84, 0.97, 1.06 on each side); their
mouths are sealed by living membranes the rockets punch through.

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights, a lit
targeting eye ring and sight ports; 4 titanium armour on the pods and
radiator fins on the yoke; 5 gold trim and violet conduits along the
trunnion; 6 cryonite crystals and a cyan cell behind the yoke.
Rendered by gun_turret.render_turret.
"""

import math

from families import gun_turret as turret
from families import kit

PIVOT = 0.52  # top of the turntable ring
SINK = 0.34
POD_X = 0.95  # pod axis (tubes at 0.84, 0.95, 1.06)
POD_Z = 0.32  # trunnion height above the pivot
ELEVATION = math.radians(12)


def mat(name, *args, **kw):
    return kit.H["material"](name, *args, **kw)


def membrane(m):
    return mat("fam_membrane", (0.52, 0.6, 0.26), 0.0, 0.35, noise=0.35, transmission=0.15)


def octagon(r, depth, z, material, taper=None):
    rot = (0, 0, math.pi / 8)
    if taper:
        return kit.H["cone"](r, r * taper, depth, (0, 0, z), material, rot, 8)
    return kit.H["cylinder"](r, depth, (0, 0, z), material, rotation=rot, vertices=8, bevel=0.02)


def face(m, k, size, apothem, z, material, slope=0.0, offset=0.0):
    """A plate on face k of the octagon (0 front, counter-clockwise by 45 degrees)."""
    a = k * math.pi / 4
    c, s = math.cos(a), math.sin(a)
    # face 0 looks south (-y); face k is turned by a about z
    x, y = -(-s) * apothem, -c * apothem
    x, y = x + c * offset, y + s * offset
    m.box(size, (x, y, z), material, 0.01, rotation=(-slope, 0, a))


# ---------------------------------------------------------------- the base

def rocket_base(m):
    p, t = m.p, m.tier
    octagon(1.28, 0.08, 0.04, p["dark_steel"])
    octagon(1.18, 0.36, 0.26, p["frame"], taper=0.86)
    octagon(1.04, 0.06, 0.47, p["dark_steel"])
    r_mid = (1.18 + 1.18 * 0.86) / 2
    apothem = r_mid * math.cos(math.pi / 8)
    slope = math.atan2(1.18 * 0.14 * math.cos(math.pi / 8), 0.36)
    for k in (1, 2, 6, 7):  # painted plates on the side and diagonal faces
        face(m, k, (0.62, 0.03, 0.24), apothem + 0.005, 0.26, p["paint"], slope)
    # front: two loading hatches, a hazard band over them
    for sx in (-1, 1):
        face(m, 0, (0.3, 0.04, 0.22), apothem + 0.01, 0.25, p["paint_dark"], slope, offset=sx * 0.2)
        face(m, 0, (0.18, 0.05, 0.03), apothem + 0.03, 0.25, p["steel"], slope, offset=sx * 0.2)
    face(m, 0, (0.74, 0.04, 0.04), apothem + 0.0, 0.4, p["hazard"], slope)
    # rear: the blast deflector, slats leaning back
    for k in range(5):
        m.box((0.8, 0.03, 0.14), (0, 1.04 + 0.0, 0.14 + 0.06 * k), p["dark_steel"], 0.004,
              rotation=(math.radians(-40), 0, 0))
    for k in (3, 5):
        face(m, k, (0.5, 0.03, 0.22), apothem + 0.005, 0.26, p["paint_dark"], slope)
    # spore-filter pods in steel cages on the rear corners
    skin = membrane(m)
    for sx in (-1, 1):
        x, y = sx * 0.6, 0.6
        m.cyl(0.2, 0.05, (x, y, 0.52), p["frame"], vertices=24)
        m.sphere(0.16, (x, y, 0.69), skin, scale=(1, 1, 1.15))
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            m.rod((x + 0.18 * math.cos(a), y + 0.18 * math.sin(a), 0.52),
                  (x + 0.17 * math.cos(a), y + 0.17 * math.sin(a), 0.86), 0.014, p["steel"], vertices=8)
        m.torus(0.18, 0.016, (x, y, 0.7), p["trim"] if t >= 2 else p["steel"])
        m.torus(0.17, 0.02, (x, y, 0.86), p["frame"])
        m.cyl(0.05, 0.05, (x, y, 0.875), p["frame"], vertices=12)
        m.rod((x, y - 0.1, 0.55), (x * 0.5, y * 0.3, 0.5), 0.022, p["rubber"], vertices=10)  # feed hose
    # nutrient sight tube on the front right of the deck
    fluid = mat("fam_nutrient", (0.25, 0.4, 0.06), 0.0, 0.2, glow=(0.75, 1.0, 0.25), cold=(0.36, 0.5, 0.1))
    m.cyl(0.07, 0.06, (0.62, -0.62, 0.52), p["frame"], vertices=16)
    m.cyl(0.045, 0.24, (0.62, -0.62, 0.66), fluid, vertices=16)
    m.cyl(0.06, 0.03, (0.62, -0.62, 0.79), p["frame"], vertices=16)
    # the ring the head turns on
    m.cyl(0.52, 0.06, (0, 0, PIVOT - 0.03), p["dark_steel"], vertices=48)
    m.torus(0.52, 0.022, (0, 0, PIVOT), p["trim"] if t >= 2 else p["steel"])
    # tier equipment
    if t >= 2:
        for z in (0.14, 0.39):
            for k in range(8):
                r = 1.18 - 0.168 * (z - 0.08) / 0.36
                face(m, k, (2 * r * math.sin(math.pi / 8) + 0.02, 0.03, 0.035), r * math.cos(math.pi / 8) + 0.012,
                     z, p["trim"], slope)
        for sx in (-1, 1):
            m.rivets((sx * 0.3, -1.2, 0.085), (sx * 0.6, -1.2, 0.085), 3, (0, 0, 1))
    if t >= 3:
        m.status_lights([(0, -0.95, 0.5), (-0.55, -0.88, 0.5), (0.4, -0.88, 0.5)], r=0.03)
    if t >= 4:
        for k in (1, 7):
            face(m, k, (0.42, 0.04, 0.14), apothem + 0.03, 0.26, p["titanium"], slope)
        m.fins(-0.3, 0.3, 0.95, 0.5, 0.62, count=5, facing=(0, 1, 0))
    if t >= 5:
        octagon(1.06, 0.03, 0.505, p["gold"])
        m.conduits([[(sx * 0.6, 0.45, 0.53), (sx * 0.38, 0.3, 0.53)] for sx in (-1, 1)], r=0.025)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 0.85, -0.85, 0.1), count=3, size=0.22, seed=int(21 + sx))


# ---------------------------------------------------------------- the head

def pod(m, sx):
    """A launcher pod of three tubes on the side sx, pitched up."""
    p, t = m.p, m.tier
    group = m.empty(f"pod{sx}", m.turret["head"], location=(sx * POD_X, 0.0, POD_Z))
    group.rotation_euler = (ELEVATION, 0, 0)
    skin = membrane(m)
    with m.under(group):
        # an open bundle of three tubes held by painted bulkheads
        m.box((0.36, 0.9, 0.05), (0, 0.02, -0.15), p["dark_steel"], 0.015)  # keel
        for y, material in ((-0.38, p["paint"]), (0.04, p["frame"]), (0.42, p["paint"])):
            m.box((0.42, 0.09, 0.32), (0, y, 0), material, 0.025)
        m.box((0.03, 0.86, 0.14), (sx * 0.2, 0.02, -0.06), p["paint"], 0.008)  # outer flank plate
        for k, dx in enumerate((-0.11, 0.0, 0.11)):
            x = sx * dx
            m.cyl(0.056, 0.92, (x, 0.02, 0.02), p["steel"], axis="y", vertices=20)
            m.cyl(0.06, 0.03, (x, 0.49, 0.02), p["trim"] if t >= 2 else p["dark_steel"], axis="y", vertices=20)
            m.cyl(0.05, 0.02, (x, 0.5, 0.02), skin, axis="y", vertices=20, bevel=0)
            m.cone(0.045, 0.06, 0.08, (x, -0.48, 0.02), p["dark_steel"], rotation=(math.pi / 2, 0, 0), vertices=16)
        m.box((0.16, 0.24, 0.05), (0, -0.16, 0.12), p["dark_steel"], 0.01)  # loading lid on top
        if t >= 2:
            for y in (-0.38, 0.42):
                m.box((0.44, 0.03, 0.34), (0, y, 0), p["trim"], 0.008)
            m.rivets((sx * 0.22, -0.3, -0.06), (sx * 0.22, 0.36, -0.06), 4, (sx, 0, 0))
        if t >= 4:
            m.box((0.03, 0.62, 0.2), (sx * 0.225, 0.02, 0.0), p["titanium"], 0.01)
        if t >= 5:
            m.box((0.44, 0.03, 0.05), (0, 0.42, 0.17), p["gold"], 0.006)


def rocket_head(m, head):
    p, t = m.p, m.tier
    with m.under(head):
        m.cyl(0.46, 0.07, (0, 0, 0.035), p["dark_steel"], vertices=40)  # turntable
        # the yoke: painted block, a frame plate on top, the trunnion through it
        m.box((0.6, 0.68, 0.36), (0, -0.04, 0.24), p["paint"], 0.08)
        m.box((0.46, 0.5, 0.04), (0, -0.06, 0.43), p["frame"], 0.015)
        m.cyl(0.075, 2 * POD_X - 0.3, (0, 0, POD_Z), p["dark_steel"], axis="x", vertices=20)
        for sx in (-1, 1):
            m.cyl(0.11, 0.06, (sx * 0.33, 0, POD_Z), p["frame"], axis="x", vertices=24)
            m.cyl(0.09, 0.05, (sx * (POD_X - 0.23), 0, POD_Z), p["trim"] if t >= 2 else p["steel"], axis="x",
                  vertices=20)
        # targeting head: a dome with the eye, an antenna
        m.sphere(0.14, (0, 0.2, 0.47), p["dark_steel"], scale=(1, 1, 0.8))
        m.cyl(0.06, 0.04, (0, 0.33, 0.48), p["light"], axis="y", vertices=20)
        m.rod((0.14, -0.28, 0.42), (0.14, -0.32, 0.72), 0.012, p["steel"], vertices=8)
        m.sphere(0.025, (0.14, -0.32, 0.73), p["light"])
        # cable loops to the pods
        for sx in (-1, 1):
            m.pipe_path([(sx * 0.22, -0.28, 0.3), (sx * 0.5, -0.36, 0.26), (sx * (POD_X - 0.12), -0.3, POD_Z - 0.05)],
                        0.022, p["rubber"])
        if t >= 2:
            m.box((0.62, 0.7, 0.035), (0, -0.04, 0.14), p["trim"], 0.01)
            m.rivets((-0.2, 0.31, 0.34), (0.2, 0.31, 0.34), 3, (0, 1, 0))
        if t >= 3:
            m.torus(0.07, 0.012, (0, 0.35, 0.48), p["trim"], rotation=(math.pi / 2, 0, 0))
            m.status_lights([(sx * 0.15, -0.39, 0.3) for sx in (-1, 1)], r=0.028)
            m.sight_port((0.31, -0.1, 0.25), r=0.045, facing=(1, 0, 0))
        if t >= 4:
            for k in range(4):
                m.box((0.4, 0.02, 0.2), (0, -0.4 - 0.04 * k, 0.24), p["frame"], 0.004)
        if t >= 5:
            m.box((0.62, 0.04, 0.035), (0, 0.3, 0.4), p["gold"], 0.008)
            m.conduits([[(sx * 0.32, 0.0, POD_Z + 0.08), (sx * (POD_X - 0.25), 0.0, POD_Z + 0.08)] for sx in (-1, 1)],
                       r=0.02)
        if t >= 6:
            m.core((0, -0.46, 0.44), r=0.07)
            m.crystals((0, -0.12, 0.43), count=3, size=0.14, seed=4)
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
