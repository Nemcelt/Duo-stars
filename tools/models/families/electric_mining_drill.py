"""Electric mining drill (3x3, 4 directions, output to the north), after the
base game's: four thick bent legs standing on a low ground frame, a painted
head carrying a gearbox and a horizontal finned motor, and a big turning auger
in the open between the legs, biting into the ore. The ore
heaped around the bit is light grey and tinted by the mined resource in
game; a chute on the north edge drops the ore.

Tiers: 1 steel and amber; 2 bronze brackets and motor bands; 3 sight port,
blue lights, outrigger jacks and a deep drill sleeve (deep deposits); 4
titanium armour, gearbox fins and a booster motor; 5 gold trim and violet
conduits up the gantry; 6 cryonite crystals and a cyan core on the motor.
"""

import math
import random

from . import kit

FRAMES = 12  # the auger turns one blade spacing (1/3 turn) in 12 frames
W = 2.7  # footprint: the collision box
DECK = 0.24  # ground frame top
TOP = 1.3  # leg tops, gearbox base
KNEE = (1.0, 0.86)  # half span and height of the leg knees
HOLE = 1.7  # pit opening
FOOT, HEAD = 1.06, 0.4  # half spans of the legs at the ground frame and at the top


def white_lamp():
    """A lamp lit white in the glow pass: tinted by the drill status in game."""
    return kit.H["material"]("fam_status_white", (0.2, 0.2, 0.2), 0.0, 0.3, glow=(1.0, 1.0, 1.0),
                             cold=(0.25, 0.27, 0.28))


def ore_material():
    return kit.H["material"]("fam_ore", (0.78, 0.77, 0.74), 0.0, 0.85, noise=0.35)


def band(m, w, d, z, mat, h=0.05, t=0.04):
    """A band around the outside of a w x d block at height z (the kit's straps
    and gold trim are full slabs, which would close the pit)."""
    for sy in (-1, 1):
        m.box((w + 2 * t, t, h), (0, sy * (d / 2 + t / 2), z), mat, 0.008)
    for sx in (-1, 1):
        m.box((t, d, h), (sx * (w / 2 + t / 2), 0, z), mat, 0.008)


def deck(m):
    """The low ground frame round the pit: beams, corner feet, no slab."""
    p = m.p
    side = (W - 0.2 - HOLE) / 2
    m.cyl(HOLE / 2 + 0.06, 0.03, (0, 0, 0.02), p["black"], vertices=48)
    m.ring(HOLE / 2 + 0.05, HOLE / 2 - 0.03, 0.02, 0.13, (0, 0, 0), p["dark_steel"], n=48)
    for k in range(4):
        rot = k * math.pi / 2
        c, s = math.cos(rot), math.sin(rot)
        r = HOLE / 2 + side / 2
        m.box((W - 0.5, side - 0.1, DECK - 0.08), (-s * r, c * r, DECK / 2), p["frame"], 0.03, rotation=(0, 0, rot))
        m.box((W - 0.8, 0.04, 0.1), (-s * (W / 2 - 0.12), c * (W / 2 - 0.12), 0.13), p["paint"], 0.01,
              rotation=(0, 0, rot))
        m.box((1.1, 0.06, 0.02), (-s * (HOLE / 2 + 0.05), c * (HOLE / 2 + 0.05), DECK - 0.03), p["hazard"], 0.005,
              rotation=(0, 0, rot))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.42, 0.42, DECK - 0.02), (sx * (W / 2 - 0.27), sy * (W / 2 - 0.27), DECK / 2), p["dark_steel"], 0.05)


def chute(m):
    """The output chute on the north edge, fed by a trough from the pit."""
    p = m.p
    y0, y1 = HOLE / 2 - 0.05, W / 2 - 0.02
    length = y1 - y0
    slope = math.atan2(0.16, length)
    mid = (y0 + y1) / 2
    m.box((0.6, length, 0.04), (0, mid, DECK + 0.1), p["steel"], 0.01, rotation=(-slope, 0, 0))
    for sx in (-1, 1):
        m.box((0.05, length, 0.14), (sx * 0.31, mid, DECK + 0.15), p["paint_dark"], 0.01, rotation=(-slope, 0, 0))
    m.box((0.72, 0.07, 0.12), (0, y1 - 0.03, DECK - 0.02), p["hazard"], 0.01)
    for x, y in ((-0.12, mid - 0.1), (0.1, mid + 0.05), (-0.04, mid + 0.18)):
        m.sphere(0.055, (x, y, DECK + 0.15 - 0.16 * (y - y0) / length), p["stone"], scale=(1, 0.9, 0.7))


def gantry(m):
    """Four bent legs: a dark shin up to the knee, a thick painted arm to the head."""
    p = m.p
    kr, kz = KNEE
    for sx in (-1, 1):
        for sy in (-1, 1):
            foot, knee, top = (sx * FOOT, sy * FOOT, DECK), (sx * kr, sy * kr, kz), (sx * HEAD, sy * HEAD, TOP + 0.04)
            m.cone(0.2, 0.13, 0.14, (foot[0], foot[1], DECK + 0.05), p["dark_steel"], vertices=20)
            m.rod(foot, knee, 0.1, p["frame"], vertices=16)
            m.rod((sx * (FOOT - 0.16), sy * (FOOT - 0.02), DECK), (sx * (kr - 0.2), sy * (kr - 0.1), kz), 0.035,
                  p["silver"], vertices=12)  # hydraulic ram along the shin
            m.sphere(0.17, knee, p["dark_steel"])
            m.rod(knee, top, 0.14, p["paint"], vertices=20)
            mid = tuple((a + b) / 2 for a, b in zip(knee, top))
            m.sphere(0.155, mid, p["trim"], scale=(1, 1, 0.5))
    m.cyl(0.62, 0.14, (0, 0, TOP - 0.03), p["paint"], vertices=8)  # the head the arms meet in
    m.cyl(0.66, 0.05, (0, 0, TOP - 0.1), p["dark_steel"], vertices=8)
    m.torus(0.2, 0.04, (0, 0, TOP - 0.13), p["trim"])


def motor(m):
    p, t = m.p, m.tier
    z0 = TOP
    gh = 0.34
    # gearbox
    m.box((0.86, 0.66, gh), (0, 0, z0 + gh / 2), p["frame"], 0.04)
    m.box((0.9, 0.7, 0.05), (0, 0, z0 + 0.06), p["dark_steel"], 0.015)
    m.box((0.5, 0.04, 0.16), (0, -0.34, z0 + gh / 2), p["paint_dark"], 0.01)
    m.rivets((-0.2, -0.355, z0 + 0.26), (0.2, -0.355, z0 + 0.26), 4, (0, -1, 0), p["steel"], r=0.018)
    # horizontal motor on the gearbox, axis east-west
    r, length = 0.24, 0.92
    zc = z0 + gh + r - 0.02
    m.cyl(r, length, (0, 0.04, zc), p["paint"], axis="x", vertices=32)
    for x in (-length / 2, length / 2):
        m.cyl(r + 0.03, 0.08, (x, 0.04, zc), p["dark_steel"], axis="x", vertices=32)
    for k in range(7):  # cooling ribs
        x = -0.32 + k * 0.107
        m.cyl(r + 0.025, 0.025, (x, 0.04, zc), p["steel"], axis="x", vertices=32)
    # fan cover on the east end
    m.cyl(r - 0.03, 0.06, (length / 2 + 0.06, 0.04, zc), p["black"], axis="x", vertices=24)
    for k in range(4):
        m.box((0.02, 2 * r - 0.08, 0.02), (length / 2 + 0.09, 0.04, zc), p["steel"], 0.0,
              rotation=(k * math.pi / 4, 0, 0))
    # feet of the motor
    for x in (-0.3, 0.3):
        m.box((0.12, 0.46, 0.08), (x, 0.04, z0 + gh + 0.02), p["dark_steel"], 0.01)
    # terminal box and the power cable down a back leg
    if t < 6:
        m.box((0.2, 0.16, 0.12), (-0.12, 0.04, zc + r + 0.04), p["dark_steel"], 0.02)
    m.pipe_path([(-0.2, 0.12, zc + r), (-0.5, 0.5, zc), (-HEAD - 0.12, HEAD + 0.12, z0 - 0.15),
                 (-FOOT - 0.12, FOOT + 0.1, DECK + 0.1)], 0.028, p["rubber"])
    if t >= 2:  # bronze bands
        for x in (-0.38, 0.38):
            m.cyl(r + 0.035, 0.04, (x, 0.04, zc), p["trim"], axis="x", vertices=32)
    if t >= 3:
        m.sight_port((0.22, -0.34, z0 + gh / 2), r=0.07)
        m.status_lights([(-0.3, -0.35, z0 + gh / 2 + 0.04)], r=0.035)
    if t >= 4:  # gearbox fins and a booster motor on the back
        m.fins(-0.4, 0.4, 0.34, z0 + 0.06, z0 + gh - 0.04, count=8, facing=(0, 1, 0))
        m.cyl(0.14, 0.4, (0, 0.5, z0 + 0.16), p["paint_dark"], axis="x", vertices=24)
        m.cyl(0.16, 0.05, (0.2, 0.5, z0 + 0.16), p["trim"], axis="x", vertices=24)
        m.cyl(0.16, 0.05, (-0.2, 0.5, z0 + 0.16), p["trim"], axis="x", vertices=24)
    if t >= 5:
        m.cyl(r + 0.03, 0.03, (0, 0.04, zc), p["gold"], axis="x", vertices=32)
    if t >= 6:
        m.core((-0.12, 0.04, zc + r + 0.14), r=0.11, pulse=12)


def equipment(m):
    p, t = m.p, m.tier
    # status lamp (tinted by the drill status) on the front right corner block
    spot = (W / 2 - 0.2, -(W / 2 - 0.2), DECK + 0.2)
    m.cyl(0.05, 0.16, (spot[0], spot[1], DECK + 0.1), p["dark_steel"], vertices=16)
    lamp = m.anim("status", "glow", 1)
    with m.under(lamp):
        m.sphere(0.065, spot, white_lamp())
    m.point("status", spot)
    m.point("light", (0, 0, TOP + 0.9))
    # tier lamps along the front skirt
    m.status_lights([(-0.75, -(W / 2 - 0.09), 0.14), (-0.5, -(W / 2 - 0.09), 0.14), (-0.25, -(W / 2 - 0.09), 0.14)],
                    r=0.035)
    # fluid inlets (west, east, south): flanged stubs
    for (x, y, axis) in ((-W / 2 + 0.04, 0, "x"), (W / 2 - 0.04, 0, "x"), (0, -W / 2 + 0.04, "y")):
        m.cyl(0.12, 0.1, (x, y, 0.2), p["pipe"], axis=axis, vertices=20)
        m.cyl(0.15, 0.03, (x, y, 0.2), p["trim"], axis=axis, vertices=20)
    m.corner_brackets(W - 0.2, W - 0.2, 0.15, DECK)
    if t >= 2:
        band(m, W - 0.2, W - 0.2, DECK - 0.05, p["trim"])
    if t >= 3:  # outrigger jacks on the corners (deep deposits)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (W / 2 - 0.2), sy * (W / 2 - 0.2)
                if sx > 0 and sy < 0:
                    continue  # the status lamp corner
                m.cyl(0.09, 0.4, (x, y, DECK + 0.18), p["steel"], vertices=16)
                m.cyl(0.11, 0.2, (x, y, DECK + 0.38), p["paint_dark"], vertices=16)
                m.cyl(0.12, 0.04, (x, y, DECK + 0.49), p["trim"], vertices=16)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(1.1, 0.13, (sx * (W / 2 - 0.09), 0, 0.14), facing=(sx, 0, 0))
        m.armour(0.7, 0.13, (0.45, -(W / 2 - 0.09), 0.14))
    if t >= 5:
        band(m, W - 0.2, W - 0.2, DECK - 0.11, p["gold"], h=0.035)
    if t >= 5:
        for sx in (-1, 1):
            m.conduits([[(sx * (FOOT + 0.1), -FOOT, DECK + 0.05), (sx * (HEAD + 0.1), -HEAD - 0.02, TOP - 0.1),
                         (sx * 0.3, -0.33, TOP + 0.05)]], r=0.028)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 1.1, 0.35, DECK), count=3, size=0.3, seed=int(7 + sx))


def auger(m):
    """The turning auger: shaft, three helical blades and the cutting head."""
    p, t = m.p, m.tier
    group = m.spin("head", FRAMES, turns=1 / 3)
    with m.under(group):
        m.cyl(0.12, TOP - 0.1, (0, 0, (TOP - 0.1) / 2 + 0.1), p["steel"], vertices=16)
        steps = 30
        z0, z1 = 0.14, TOP - 0.42
        for blade in range(3):
            for k in range(steps):
                z = z0 + k * (z1 - z0) / steps
                ang = 2 * math.pi * (blade / 3 + k / steps * 0.9)
                rr = 0.56 - 0.2 * (k / steps)
                m.box((rr, 0.1, 0.03), (rr / 2 * math.cos(ang), rr / 2 * math.sin(ang), z), p["silver"], 0.004,
                      rotation=(0.4, 0, ang))
        # cutting head with carbide teeth
        m.cone(0.42, 0.12, 0.16, (0, 0, 0.14), p["dark_steel"], vertices=24)
        for k in range(6):
            ang = 2 * math.pi * k / 6
            m.cone(0.05, 0.0, 0.1, (0.38 * math.cos(ang), 0.38 * math.sin(ang), 0.1), p["trim"],
                   rotation=(math.pi, 0, 0), vertices=8)
        # a painted drive collar under the gearbox, so the turning reads
        m.cyl(0.19, 0.12, (0, 0, TOP - 0.22), p["paint"], vertices=20)
        m.box((0.44, 0.06, 0.09), (0, 0, TOP - 0.22), p["dark_steel"], 0.01)
    if t >= 3:  # deep drill sleeve: a heavier casing around the upper shaft
        m.cyl(0.19, 0.22, (0, 0, TOP - 0.38), p["frame"], vertices=24)
        m.torus(0.19, 0.025, (0, 0, TOP - 0.5), p["trim"])


def ore(m):
    """Broken ore heaped in the pit around the bit: tinted by the resource in game."""
    group = m.anim("ore", "color", 1)
    mat = ore_material()
    rnd = random.Random(3)
    with m.under(group):
        for k in range(44):
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(0.5, 0.78)
            s = rnd.uniform(0.05, 0.085)
            m.sphere(s, (r * math.cos(a), r * math.sin(a), 0.12 + s * 0.4), mat,
                     scale=(1, rnd.uniform(0.7, 1.1), 0.7))


def build(m):
    deck(m)
    chute(m)
    gantry(m)
    motor(m)
    equipment(m)
    ore(m)
    auger(m)


FAMILY = {"key": "electric-mining-drill", "build": build, "directions": 4, "icon_view": (0, 45)}
