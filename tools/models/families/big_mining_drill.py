"""Big mining drill (5x5, 4 directions, output to the north; no tiers): a
after the base game's: four great painted claw legs bent down from a domed
drive head, over a wide open pit, and a drill string driving a huge toothed
cutter wheel between them. Working, the head turns and hammers down into the glowing hot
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
DECK = 0.28
HOLE = 3.1  # pit opening
TOP = 1.95  # drive head floor
FOOT, HEAD = 1.86, 0.6  # claw leg half spans at the deck and at the top
KNEE = (1.72, 1.35)  # half span and height of the knees
# fluid connections (game tiles, y down) and sides, from the prototype
FLUID = [((-2, -1), "west"), ((2, -1), "east"), ((1, 2), "south"), ((-1, 2), "south")]


def deck(m, q):
    p = m.p
    m.plinth(W, W, h=0.1)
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
        m.box((W - 1.3, 0.05, 0.12), (-s * (W / 2 - 0.1), c * (W / 2 - 0.1), 0.19), p["paint"], 0.012,
              rotation=(0, 0, rot))
    m.box((HOLE, HOLE, 0.04), (0, 0, 0.08), p["black"], 0.0)
    # the hot rock at the bottom of the pit: glows while drilling
    rnd = random.Random(9)
    for k in range(26):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.2, 1.3)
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
    """Four claw legs: a tapered dark shin with its ram, a knee, a thick painted arm."""
    p = m.p
    kr, kz = KNEE
    for sx in (-1, 1):
        for sy in (-1, 1):
            foot, knee, top = (sx * FOOT, sy * FOOT, DECK), (sx * kr, sy * kr, kz), (sx * HEAD, sy * HEAD, TOP + 0.2)
            m.cone(0.34, 0.2, 0.22, (foot[0], foot[1], DECK + 0.1), p["dark_steel"], vertices=24)
            m.rod(foot, knee, 0.15, p["frame"], vertices=20)
            for d in (-0.2, 0.2):  # twin rams along the shin
                m.rod((foot[0] - sx * abs(d) * 0.6 + d * 0.4, foot[1] - sy * 0.12, DECK + 0.1),
                      (knee[0] - sx * 0.2 + d * 0.4, knee[1] - sy * 0.1, kz - 0.1), 0.045, p["silver"], vertices=12)
            m.sphere(0.29, knee, p["dark_steel"])
            m.sphere(0.14, (knee[0], knee[1] - 0.22, knee[2]), p["trim"])
            m.rod(knee, top, 0.25, p["paint"], vertices=28)
            for u in (0.3, 0.7):
                c = tuple(a + (b - a) * u for a, b in zip(knee, top))
                e = tuple(a + (b - a) * (u + 0.05) for a, b in zip(knee, top))
                m.rod(c, e, 0.27, p["dark_steel"], vertices=28)
    m.cyl(1.0, 0.16, (0, 0, TOP - 0.02), p["dark_steel"], vertices=8)


def drive(m, q):
    """The drive head: a painted dome on a ring, twin motors low on its flanks."""
    p = m.p
    z0 = TOP
    m.cyl(0.98, 0.34, (0, 0, z0 + 0.2), p["paint"], vertices=48)
    m.cyl(1.02, 0.07, (0, 0, z0 + 0.38), p["frame"], vertices=48)
    m.sphere(0.94, (0, 0, z0 + 0.38), p["paint"], scale=(1, 1, 0.45))
    for k in range(8):  # ribs over the dome
        a = math.pi / 8 + k * math.pi / 4
        m.pipe_path([(0.95 * math.cos(e) * math.cos(a), 0.95 * math.cos(e) * math.sin(a), z0 + 0.38 + 0.43 * math.sin(e))
                     for e in [i * 0.24 for i in range(6)]], 0.025, p["dark_steel"])
    m.cyl(0.34, 0.12, (0, 0, z0 + 0.82), p["dark_steel"], vertices=32)
    m.cyl(0.25, 0.06, (0, 0, z0 + 0.9), p["black"], vertices=32)  # cooling grille on the crown
    for k in range(4):
        m.box((0.48, 0.025, 0.025), (0, 0, z0 + 0.94), p["steel"], 0.0, rotation=(0, 0, k * math.pi / 4))
    m.box((0.6, 0.05, 0.18), (0, -0.98, z0 + 0.2), p["hazard"], 0.01)
    for sx in (-1, 1):
        m.box((0.2, 0.05, 0.12), (sx * 0.5, -0.86, z0 + 0.22), p["window"], 0.01, rotation=(0, 0, sx * 0.55))
        m.cyl(0.2, 0.5, (sx * 1.02, 0, z0 + 0.2), p["frame"], axis="y", vertices=28)
        for k in range(5):
            m.cyl(0.215, 0.025, (sx * 1.02, -0.18 + k * 0.09, z0 + 0.2), p["steel"], axis="y", vertices=28)
    m.pipe_path([(-0.7, 0.7, z0 + 0.3), (-1.3, 1.5, 1.6), (-1.7, 1.95, DECK + 0.2)], 0.05, p["rubber"])
    m.point("light", (0, 0, z0 + 1.1))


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
    m.pipe_path([(-2, 1, DECK + 0.2), (-FOOT + 0.15, 1.0, DECK + 0.2), (-HEAD - 0.4, 0.5, TOP),
                 (-0.8, 0.3, TOP + 0.2)], 0.05, p["pipe"])
    m.pipe_path([(2, 1, DECK + 0.2), (FOOT - 0.15, 1.0, DECK + 0.2)], 0.05, p["pipe"])
    for x in (-1, 1):
        m.pipe_path([(x, -2, DECK + 0.2), (x, -FOOT + 0.2, DECK + 0.2), (x * (HOLE / 2 + 0.1), -FOOT + 0.2, DECK + 0.2)],
                    0.05, p["pipe"])


def head(m, q):
    """The drill string and the cutter: it turns and hammers down."""
    p = m.p
    group = m.anim("head", "color", FRAMES)

    def pose(f):
        group.rotation_euler = (0, 0, 2 * math.pi * 0.25 * f / FRAMES)
        group.location = (0, 0, -0.12 * (0.5 - 0.5 * math.cos(2 * math.pi * 2 * f / FRAMES)))
    m.anims["head"]["set"] = pose
    with m.under(group):
        m.cyl(0.2, TOP - 0.3, (0, 0, (TOP - 0.3) / 2 + 0.35), p["steel"], vertices=20)
        for z in (0.9, 1.35):  # tool joints
            m.cyl(0.26, 0.12, (0, 0, z), p["dark_steel"], vertices=20)
        m.cyl(0.32, 0.2, (0, 0, TOP - 0.25), p["paint"], vertices=24)  # drive collar
        m.box((0.72, 0.1, 0.12), (0, 0, TOP - 0.25), p["dark_steel"], 0.01)
        # the cutter wheel: a hub, six curved blades, a crown of glowing tungsten teeth
        m.cyl(0.42, 0.26, (0, 0, 0.5), p["frame"], vertices=32)
        m.cone(0.5, 0.2, 0.2, (0, 0, 0.3), p["dark_steel"], vertices=32)
        for k in range(6):
            a0 = 2 * math.pi * k / 6
            for j in range(6):  # each blade sweeps back as it goes out
                u = j / 5
                a, r = a0 + 0.55 * u * u, 0.4 + 0.72 * u
                m.box((0.24, 0.26 - 0.1 * u, 0.12), (r * math.cos(a), r * math.sin(a), 0.44 - 0.12 * u), p["silver"], 0.02,
                      rotation=(0.35, 0, a + 0.6 * u))
            a, r = a0 + 0.62, 1.2
            m.cone(0.1, 0.0, 0.26, (r * math.cos(a), r * math.sin(a), 0.24), q["hot"], rotation=(math.pi, 0, 0), vertices=8)
            m.box((0.2, 0.16, 0.12), (r * math.cos(a), r * math.sin(a), 0.36), p["dark_steel"], 0.02, rotation=(0, 0, a))


def ore(m):
    """Broken ore heaped round the cutter: tinted by the resource in game."""
    group = m.anim("ore", "color", 1)
    mat = ore_material()
    rnd = random.Random(4)
    with m.under(group):
        for k in range(64):
            a = rnd.uniform(0, 2 * math.pi)
            r = rnd.uniform(1.15, 1.45)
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
