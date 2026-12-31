"""Assembling machine (3x3), Duo Stars signature "A - Duo": the base game's
silhouette (a low square tub with sloped walls, open on top, full of
machinery) in Duo Stars' own dress: walls painted in the tier colour, dark
corner ribs, the Duo pair (an amber and a blue stripe) across the front slope,
light strips along the side rims, and a turning crafting head with mirrored
arms around a press. The reference of the signature (tmp/PLAN-redesign.md).

Inside the selection box by design (CLAUDE.md): the game draws a point at
screen y = -(y + z), so the walls are low and lean inwards, the footing stands
in from the back edge, and only the centre rises (the head).

Tiers: 1 steel and the tier paint, two arms; 2 bronze bands on the rim and
bolts on the ribs, three arms; 3 a sight port on the front slope and blue
lamps on the front corners; 4 titanium plates on the side slopes, four arms;
5 a gold rim and violet conduits along the ribs; 6 cryonite crystals on the
front corners and a cyan core in the head.
"""

import math

from families import duo_lights, kit
from families.research import group, mat, paint

ARMS = {1: 2, 2: 3, 3: 3, 4: 4, 5: 4, 6: 4}
FRAMES = 16  # the head turns one arm spacing in 16 frames: a seamless loop
WALL = 0.35  # wall height on the 0.14 footing
TOP = 0.9  # half-size of the tub rim
FOOT = 0.14
RIM_Z = FOOT + WALL
DUO_AMBER = (0.80, 0.52, 0.10)
DUO_BLUE = (0.16, 0.36, 0.95)


def slope_point(u, side, z):
    """A point on a sloped wall: `side` "s" (front), "n", "w" or "e", `u` along
    the wall (-1..1), at height `z` above the footing."""
    t = (z - FOOT) / WALL  # 0 at the foot, 1 at the rim
    half = 1.4 + (TOP - 1.4) * t
    along = u * half
    return {"s": (along, -half, z), "n": (along, half, z), "w": (-half, along, z), "e": (half, along, z)}[side]


def tub(m):
    p, t = m.p, m.tier
    m.plinth(2.9, 2.9)
    m.box((2.8, 2.8, WALL), (0, 0, FOOT + WALL / 2), p["paint"], 0.03, taper=(2 * TOP) / 2.8)
    m.box((2 * TOP - 0.12, 2 * TOP - 0.12, 0.02), (0, 0, RIM_Z - 0.005), p["rubber"], 0.0)  # the dark well
    for sx in (-1, 1):  # corner ribs, leaning with the walls
        for sy in (-1, 1):
            a, b = (sx * 1.38, sy * 1.38, FOOT + 0.02), (sx * (TOP - 0.01), sy * (TOP - 0.01), RIM_Z)
            m.rod(a, b, 0.055, p["dark_steel"])
            if t >= 2:  # bolts on the ribs
                for k in (0.3, 0.7):
                    q = tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
                    m.sphere(0.035, q, p["bronze"])
    rim = p["gold"] if t >= 5 else p["dark_steel"]
    for (x, y, w, d) in ((0, -TOP, 2 * TOP, 0.07), (0, TOP, 2 * TOP, 0.07), (-TOP, 0, 0.07, 2 * TOP), (TOP, 0, 0.07, 2 * TOP)):
        m.box((w + 0.05, d + 0.05, 0.05), (x, y, RIM_Z + 0.02), rim, 0.012)
    if t >= 2 and t < 5:  # bronze bands on the rim
        for x in (-0.5, 0.5):
            m.box((0.08, 0.1, 0.07), (x, -TOP, RIM_Z + 0.03), p["bronze"], 0.01)
    # panel seams on every slope, vent grilles on the sides, hazard chevrons at the front foot
    tilt_side = math.atan2(1.4 - TOP, WALL)
    for side in ("s", "n", "w", "e"):
        for u in (-0.34, 0.34):
            a, b = slope_point(u, side, FOOT + 0.02), slope_point(u * TOP / 1.4, side, RIM_Z - 0.01)
            m.rod(a, b, 0.012, p["paint_dark"], 6)
    for sx in (-1, 1):
        for k in range(4):
            x, y, z = slope_point(-0.5 + k * 0.08 * 4, "e" if sx > 0 else "w", FOOT + 0.2)
            m.box((0.025, 0.12, 0.05), (x + sx * 0.01, y, z), p["dark_steel"], 0.004,
                  rotation=(0, sx * tilt_side, 0))
    for k in range(5):
        x, y, z = slope_point(-0.8 + k * 0.4, "s", FOOT + 0.04)
        m.box((0.12, 0.03, 0.06), (x, y - 0.012, z), p["hazard"], 0.003, rotation=(-tilt_side, 0.6, 0))
    # the Duo pair across the front slope: an amber and a blue stripe
    amber, blue = duo_lights.pair(kit.H["material"])
    tilt = math.atan2(1.4 - TOP, WALL)
    for k, (z, color) in enumerate(((FOOT + 0.12, amber), (FOOT + 0.2, blue))):
        x, y, _ = slope_point(0, "s", z)
        m.box((1.5 - 0.15 * k, 0.03, 0.05), (0, y - 0.012, z), color, 0.006, rotation=(-tilt, 0, 0))
    # the well: corner machines with pipes, feed rollers at the sides
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.62, sy * 0.62
            m.box((0.34, 0.34, 0.22), (x, y, RIM_Z - 0.02), p["frame"], 0.03)
            m.box((0.24, 0.24, 0.05), (x, y, RIM_Z + 0.11), p["paint"], 0.015)
            m.cyl(0.05, 0.08, (x, y, RIM_Z + 0.16), p["dark_steel"], vertices=12)
            m.rod((x - sx * 0.17, y, RIM_Z + 0.04), (x - sx * 0.17, y - sy * 0.3, RIM_Z + 0.04), 0.025, p["pipe"], 8)
    for sx in (-1, 1):
        m.cyl(0.05, 0.6, (sx * 0.75, 0, RIM_Z + 0.0), p["rubber"], axis="y", vertices=14)
        m.box((0.16, 0.66, 0.04), (sx * 0.75, 0, RIM_Z - 0.05), p["dark_steel"], 0.01)
    # light strips along the side rims
    for sx in (-1, 1):
        m.box((0.035, 1.4, 0.03), (sx * (TOP - 0.035), 0, RIM_Z + 0.055), p["light"], 0.005)
    if t >= 3:  # a sight port on the front slope, blue lamps on the front corners
        x, y, z = slope_point(0.62, "s", FOOT + 0.17)
        m.cyl(0.08, 0.04, (x, y - 0.01, z), p["window"], axis="y", vertices=20)
        for sx in (-1, 1):
            m.sphere(0.04, (sx * (TOP - 0.02), -(TOP - 0.02), RIM_Z + 0.07), p["light"])
    if t >= 4:  # titanium plates on the side slopes
        for sx in (-1, 1):
            x, y, z = slope_point(0, "e" if sx > 0 else "w", FOOT + WALL / 2)
            m.box((0.03, 1.1, 0.22), (x + sx * 0.012, 0, z), p["titanium"], 0.01, rotation=(0, sx * tilt, 0))
    if t >= 5:  # violet conduits along the front ribs
        for sx in (-1, 1):
            m.conduits([[(sx * 1.3, -1.3, FOOT + 0.06), (sx * (TOP + 0.05), -(TOP + 0.05), RIM_Z - 0.02)]], r=0.03)
    if t >= 6:  # cryonite crystals on the front corners
        for sx in (-1, 1):
            m.crystals((sx * 1.2, -1.2, FOOT + 0.05), count=3, size=0.22, seed=11 + sx)


def head(m):
    """The crafting head turning in the well: a press table, a ram crowned with
    a gear, and the arms (mirrored pairs) with grippers and welding tips."""
    p, t = m.p, m.tier
    arms = ARMS[t]
    h = m.spin("head", FRAMES, turns=1 / arms, location=(0, 0, RIM_Z - 0.06))
    with m.under(h):
        m.cyl(0.44, 0.1, (0, 0, 0.05), p["dark_steel"], vertices=48)  # turntable
        m.gear(20, 0.38, 0.05, (0, 0, 0.12), p["steel"])
        for k in range(8):  # bolts round the table
            a = 2 * math.pi * k / 8
            m.cyl(0.025, 0.03, (0.34 * math.cos(a), 0.34 * math.sin(a), 0.16), p["trim"], vertices=10)
        m.cyl(0.17, 0.32, (0, 0, 0.3), p["frame"], vertices=24)  # the press ram
        m.cyl(0.19, 0.06, (0, 0, 0.24), p["paint"], vertices=24)
        m.gear(12, 0.24, 0.05, (0, 0, 0.48), p["paint"])  # the crown
        for k in range(arms):
            a = 2 * math.pi * k / arms
            c, s = math.cos(a), math.sin(a)
            shoulder, elbow, wrist = (0.2 * c, 0.2 * s, 0.3), (0.5 * c, 0.5 * s, 0.38), (0.62 * c, 0.62 * s, 0.14)
            m.box((0.14, 0.14, 0.12), shoulder, p["paint"], 0.02, rotation=(0, 0, a))
            m.rod(shoulder, elbow, 0.045, p["steel"])
            m.rod(elbow, wrist, 0.04, p["steel"])
            m.sphere(0.06, elbow, p["dark_steel"])
            if k % 2 == 0:  # gripper
                for side in (-1, 1):
                    m.box((0.03, 0.03, 0.09), (wrist[0] - side * 0.04 * s, wrist[1] + side * 0.04 * c, wrist[2] - 0.05),
                          p["trim"], 0.005)
            else:  # welding tip
                m.cone(0.05, 0.012, 0.1, (wrist[0], wrist[1], wrist[2] - 0.06), p["trim"])
        if t >= 5:
            m.torus(0.36, 0.025, (0, 0, 0.12), p["conduit"])
        if t >= 6:
            m.core((0, 0, 0.62), r=0.11)


def build(m):
    # forward and a little shallower: even the 0.14 footing must stand in
    # from the box's back edge (y + z <= 1.45 everywhere)
    with group(m, (0, -0.08, 0), scale=(1, 0.94, 1)):
        tub(m)
        head(m)
        m.point("light", (0, 0, RIM_Z + 0.4))


FAMILY = {"key": "assembling-machine", "build": build, "directions": 1, "icon_view": (0, 70)}
