"""Big mining drill (5x5, 4 directions, output to the north; no tiers): a
heavy basalt-and-steel deck over a wide pit, a four-legged derrick carrying
the drive house and its twin motors, and a drill string driving a huge
cutter head. Working, the head turns and hammers down into the glowing hot
rock (Vulcanus tungsten). The ore heaped in the pit is tinted by the mined
resource; a conveyor chute on the north edge drops it out.
"""

import math
import random

from mathutils import Vector

from families import kit
from families.chemical_plant import nozzle
from families.electric_mining_drill import band, ore_material, white_lamp
from families.foundry import planet

FRAMES = 16
W = 4.7  # collision box
DECK = 0.5
HOLE = 1.9  # pit opening
TOP = 2.45  # drive house floor
FOOT, HEAD = 1.45, 0.62  # derrick leg half spans at the deck and at the top
# fluid connections (game tiles, y down) and sides, from the prototype
FLUID = [((-2, -1), "west"), ((2, -1), "east"), ((1, 2), "south"), ((-1, 2), "south")]


def deck(m, q):
    p = m.p
    m.plinth(W, W)
    side = (W - 0.2 - HOLE) / 2
    z = 0.14 + (DECK - 0.14) / 2
    for sx in (-1, 1):
        m.box((side, W - 0.2, DECK - 0.14), (sx * (HOLE / 2 + side / 2), 0, z), q["basalt"], 0.04)
    for sy in (-1, 1):
        m.box((HOLE, side, DECK - 0.14), (0, sy * (HOLE / 2 + side / 2), z), q["basalt"], 0.04)
    # steel deck plates on the basalt, a hazard lip round the pit
    for k in range(4):
        rot = k * math.pi / 2
        c, s = math.cos(rot), math.sin(rot)
        r = HOLE / 2 + side / 2
        m.box((W - 0.5, side - 0.25, 0.04), (-s * r, c * r, DECK + 0.01), p["frame"], 0.01, rotation=(0, 0, rot))
        for j in range(-5, 6):
            m.box((0.025, side - 0.35, 0.012), (-s * r + c * j * 0.38, c * r + s * j * 0.38, DECK + 0.035),
                  p["dark_steel"], 0.0, rotation=(0, 0, rot))
        m.box((HOLE + 0.12, 0.09, 0.03), (-s * (HOLE / 2 + 0.03), c * (HOLE / 2 + 0.03), DECK + 0.03), p["hazard"],
              0.006, rotation=(0, 0, rot))
        # pit walls and a painted skirt
        m.box((HOLE, 0.05, DECK - 0.08), (-s * (HOLE / 2 - 0.025), c * (HOLE / 2 - 0.025), (DECK + 0.08) / 2),
              p["dark_steel"], 0.0, rotation=(0, 0, rot))
        m.box((W - 1.1, 0.05, 0.2), (-s * (W / 2 - 0.1), c * (W / 2 - 0.1), 0.33), p["paint"], 0.012,
              rotation=(0, 0, rot))
    m.box((HOLE, HOLE, 0.04), (0, 0, 0.08), p["black"], 0.0)
    # the hot rock at the bottom of the pit: glows while drilling
    rnd = random.Random(9)
    for k in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.15, 0.7)
        m.sphere(rnd.uniform(0.08, 0.14), (r * math.cos(a), r * math.sin(a), 0.1), q["hot"], scale=(1, 1, 0.4))
    # heavy corner blocks
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.55, 0.55, DECK + 0.08), (sx * (W / 2 - 0.32), sy * (W / 2 - 0.32), (DECK + 0.08) / 2 + 0.03),
                  q["basalt_light"], 0.05)
            m.box((0.6, 0.6, 0.05), (sx * (W / 2 - 0.32), sy * (W / 2 - 0.32), DECK + 0.12), p["dark_steel"], 0.015)
    band(m, W - 0.2, W - 0.2, DECK - 0.08, p["steel"], h=0.06)


def chute(m, q):
    """The output conveyor on the north edge, carrying ore up out of the pit."""
    p = m.p
    y0, y1 = HOLE / 2 - 0.25, W / 2 - 0.02
    length = y1 - y0
    slope = math.atan2(0.25, length)
    mid = (y0 + y1) / 2
    zc = DECK + 0.22
    m.box((0.7, length, 0.05), (0, mid, zc), p["rubber"], 0.01, rotation=(slope, 0, 0))
    for k in range(7):  # belt cleats
        y = y0 + 0.1 + k * (length - 0.2) / 6
        m.box((0.64, 0.025, 0.03), (0, y, zc + 0.03 + 0.25 * (y - mid) / length), p["dark_steel"], 0.0,
              rotation=(slope, 0, 0))
    for sx in (-1, 1):
        m.box((0.06, length, 0.2), (sx * 0.38, mid, zc + 0.05), p["paint_dark"], 0.012, rotation=(slope, 0, 0))
        m.box((0.12, 0.12, zc), (sx * 0.38, y1 - 0.1, zc / 2), p["dark_steel"], 0.01)
    m.cyl(0.07, 0.86, (0, y1 - 0.08, zc + 0.13), p["steel"], axis="x", vertices=16)  # head roller
    m.box((0.86, 0.08, 0.14), (0, y1 - 0.02, DECK - 0.04), p["hazard"], 0.01)
    for x, y in ((-0.15, mid - 0.2), (0.12, mid + 0.1), (-0.05, mid + 0.35), (0.18, mid - 0.4)):
        m.sphere(0.065, (x, y, zc + 0.08 + 0.25 * (y - mid) / length), p["stone"], scale=(1, 0.9, 0.7))


def derrick(m, q):
    p = m.p
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = (sx * FOOT, sy * FOOT, DECK + 0.08), (sx * HEAD, sy * HEAD, TOP)
            m.rod(a, b, 0.1, p["paint"], vertices=12)
            m.box((0.34, 0.34, 0.12), (sx * FOOT, sy * FOOT, DECK + 0.08), p["dark_steel"], 0.02)
            for k in range(3):  # bolts on the foot plates
                m.sphere(0.025, (sx * FOOT + (k - 1) * 0.1, sy * FOOT - sy * 0.15, DECK + 0.15), p["steel"])
    # cross braces on three sides (the front stays open on the cutter)
    for zb, kind in ((DECK + 0.75, 0), (DECK + 1.4, 1)):
        sb = FOOT + (HEAD - FOOT) * (zb - DECK) / (TOP - DECK)
        for k in range(4):
            if k == 2 and kind == 0:
                continue
            rot = k * math.pi / 2
            c, s = math.cos(rot), math.sin(rot)
            m.box((2 * sb, 0.07, 0.07), (-s * sb, c * sb, zb), p["steel"], 0.012, rotation=(0, 0, rot))
    # X bracing on the back
    z1, z2 = DECK + 0.75, DECK + 1.4
    s1 = FOOT + (HEAD - FOOT) * (z1 - DECK) / (TOP - DECK)
    s2 = FOOT + (HEAD - FOOT) * (z2 - DECK) / (TOP - DECK)
    m.rod((-s1, s1, z1), (s2, s2, z2), 0.03, p["steel"])
    m.rod((s1, s1, z1), (-s2, s2, z2), 0.03, p["steel"])
    m.box((2 * HEAD + 0.4, 2 * HEAD + 0.4, 0.14), (0, 0, TOP - 0.07), p["dark_steel"], 0.03)


def drive(m, q):
    """The drive house on the derrick: gearbox, twin vertical motors, a cable reel."""
    p = m.p
    z0 = TOP
    m.box((1.3, 1.05, 0.5), (0, 0, z0 + 0.25), p["frame"], 0.05)
    m.box((1.36, 1.11, 0.06), (0, 0, z0 + 0.04), p["paint_dark"], 0.02)
    m.box((1.36, 1.11, 0.06), (0, 0, z0 + 0.5), p["dark_steel"], 0.02)
    m.box((0.6, 0.04, 0.2), (0, -0.53, z0 + 0.26), p["paint"], 0.01)
    m.rivets((-0.5, -0.535, z0 + 0.4), (0.5, -0.535, z0 + 0.4), 6, (0, -1, 0), p["steel"], r=0.02)
    m.box((0.3, 0.04, 0.12), (0.42, -0.535, z0 + 0.2), p["window"], 0.008)
    for sx in (-1, 1):  # twin motors with cooling ribs
        x = sx * 0.34
        m.cyl(0.24, 0.62, (x, 0.08, z0 + 0.84), p["paint"], vertices=32)
        for k in range(6):
            m.cyl(0.255, 0.025, (x, 0.08, z0 + 0.6 + k * 0.09), p["steel"], vertices=32)
        m.cyl(0.27, 0.08, (x, 0.08, z0 + 1.17), p["dark_steel"], vertices=32)
        m.cyl(0.2, 0.04, (x, 0.08, z0 + 1.23), p["black"], vertices=24)
        for k in range(4):
            m.box((0.38, 0.02, 0.02), (x, 0.08, z0 + 1.25), p["steel"], 0.0, rotation=(0, 0, k * math.pi / 4))
    # the swivel on the drive axis
    m.cyl(0.18, 0.3, (0, -0.25, z0 + 0.65), p["dark_steel"], vertices=24)
    # power cable from the reel down a back leg
    m.cyl(0.22, 0.3, (0, 0.62, z0 + 0.3), p["paint_dark"], axis="x", vertices=24)
    m.cyl(0.16, 0.32, (0, 0.62, z0 + 0.3), p["rubber"], axis="x", vertices=24)
    m.pipe_path([(-0.12, 0.7, z0 + 0.2), (-HEAD - 0.1, HEAD + 0.15, z0 - 0.3),
                 (-FOOT + 0.05, FOOT + 0.12, DECK + 0.25)], 0.035, p["rubber"])
    m.point("light", (0, 0, z0 + 1.4))


def equipment(m, q):
    p = m.p
    # status lamp (tinted by the drill status) on the front right corner block
    spot = (W / 2 - 0.32, -(W / 2 - 0.32), DECK + 0.4)
    m.cyl(0.06, 0.26, (spot[0], spot[1], DECK + 0.25), p["dark_steel"], vertices=16)
    lamp = m.anim("status", "glow", 1)
    with m.under(lamp):
        m.sphere(0.085, spot, white_lamp())
    m.point("status", spot)
    # fluid inlets
    for tile, side in FLUID:
        nozzle(m, tile, side, reach=0.5)
        x, y = tile[0], -tile[1]
        m.box((0.34, 0.34, 0.3), (x, y, DECK + 0.05), p["paint_dark"], 0.03)
    # the mining fluid manifold to the swivel
    m.pipe_path([(-2, 1, DECK + 0.2), (-FOOT + 0.15, 1.0, DECK + 0.2), (-HEAD - 0.1, 0.3, TOP - 0.2),
                 (-0.2, -0.25, TOP + 0.7)], 0.05, p["pipe"])
    m.pipe_path([(2, 1, DECK + 0.2), (FOOT - 0.15, 1.0, DECK + 0.2)], 0.05, p["pipe"])
    for x in (-1, 1):
        m.pipe_path([(x, -2, DECK + 0.2), (x, -FOOT + 0.2, DECK + 0.2), (x * (HOLE / 2 + 0.1), -FOOT + 0.2, DECK + 0.2)],
                    0.05, p["pipe"])
    # the operator cab on the front left corner
    x, y = -(W / 2 - 0.55), -(W / 2 - 0.7)
    m.box((0.6, 0.6, 0.7), (x, y, DECK + 0.42), p["paint"], 0.04)
    m.box((0.66, 0.66, 0.06), (x, y, DECK + 0.8), p["dark_steel"], 0.02)
    m.box((0.46, 0.03, 0.26), (x, y - 0.31, DECK + 0.55), p["window"], 0.01)
    m.box((0.03, 0.4, 0.26), (x + 0.31, y, DECK + 0.55), p["window"], 0.01)
    m.status_lights([(x - 0.15, y - 0.31, DECK + 0.24)], r=0.035)


def head(m, q):
    """The drill string and the cutter: it turns and hammers down."""
    p = m.p
    group = m.anim("head", "color", FRAMES)

    def pose(f):
        group.rotation_euler = (0, 0, 2 * math.pi * 0.25 * f / FRAMES)
        group.location = (0, 0, -0.12 * (0.5 - 0.5 * math.cos(2 * math.pi * 2 * f / FRAMES)))
    m.anims["head"]["set"] = pose
    with m.under(group):
        m.cyl(0.12, TOP - 0.3, (0, 0, (TOP - 0.3) / 2 + 0.35), p["steel"], vertices=20)
        for z in (0.9, 1.5, 2.0):  # tool joints
            m.cyl(0.16, 0.12, (0, 0, z), p["dark_steel"], vertices=20)
        m.cyl(0.2, 0.18, (0, 0, TOP - 0.25), p["paint"], vertices=24)  # drive collar
        m.box((0.5, 0.06, 0.12), (0, 0, TOP - 0.25), p["dark_steel"], 0.01)
        # the cutter: a hub, four arms, a crown of glowing tungsten teeth
        m.cyl(0.32, 0.22, (0, 0, 0.42), p["frame"], vertices=32)
        m.cone(0.62, 0.3, 0.2, (0, 0, 0.24), p["dark_steel"], vertices=32)
        for k in range(4):
            a = 2 * math.pi * k / 4
            m.box((0.8, 0.12, 0.12), (0.36 * math.cos(a), 0.36 * math.sin(a), 0.38), p["paint_dark"], 0.02,
                  rotation=(0, 0, a))
        for k in range(12):
            a = 2 * math.pi * k / 12
            r = 0.62
            m.cone(0.06, 0.0, 0.14, (r * math.cos(a), r * math.sin(a), 0.12), q["hot"], rotation=(math.pi, 0, 0),
                   vertices=8)
            m.box((0.1, 0.06, 0.08), (r * math.cos(a), r * math.sin(a), 0.2), p["steel"], 0.01, rotation=(0, 0, a))
        for k in range(3):  # spiral flights up the string
            for j in range(10):
                z = 0.55 + j * 0.06
                a = 2 * math.pi * (k / 3 + j / 10 * 0.8)
                m.box((0.26, 0.06, 0.025), (0.2 * math.cos(a), 0.2 * math.sin(a), z), p["silver"], 0.004,
                      rotation=(0.4, 0, a))


def ore(m):
    """Broken ore heaped round the cutter: tinted by the resource in game."""
    group = m.anim("ore", "color", 1)
    mat = ore_material()
    rnd = random.Random(4)
    with m.under(group):
        for k in range(40):
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(0.7, 0.9)
            s = rnd.uniform(0.06, 0.1)
            m.sphere(s, (r * math.cos(a), r * math.sin(a), 0.12 + s * 0.4), mat, scale=(1, rnd.uniform(0.7, 1.1), 0.7))


def build(m):
    q = planet(m)
    deck(m, q)
    chute(m, q)
    derrick(m, q)
    drive(m, q)
    equipment(m, q)
    ore(m)
    head(m, q)


FAMILY = {"key": "big-mining-drill", "build": build, "directions": 4, "tiers": [1], "icon_view": (0, 45)}
