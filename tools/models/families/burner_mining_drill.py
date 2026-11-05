"""Burner mining drill (2x2, 4 directions, output to the north; no tiers): a
riveted boiler body across the back with a glowing fire door and a chimney,
a flywheel on its side, and a beam over the front pit where a small auger
bites into the ore. The chute on the north edge is centred and wide enough
for the mirrored drill too (output at x = -0.35 or +0.35).
"""

import math

FRAMES = 16
S = 1.4  # footprint: the collision box
BODY_Y0, BODY_Y1 = -0.12, 0.66  # the body spans the back of the footprint
BH = 0.58  # body height
PIT = (0.62, 0.48)  # pit opening, in front of the body
PIT_Y = -0.4
PIT_X = -0.14


def build(m):
    p = m.p
    m.plinth(S, S, h=0.1)
    bw, bd = S - 0.1, BODY_Y1 - BODY_Y0
    by = (BODY_Y0 + BODY_Y1) / 2
    # body: a riveted iron box with a painted band
    m.box((bw, bd, BH - 0.1), (0, by, 0.1 + (BH - 0.1) / 2), p["paint_dark"], 0.04)
    m.box((bw + 0.02, bd + 0.02, 0.1), (0, by, 0.47), p["paint"], 0.02)
    for sx in (-1, 1):  # iron corner posts
        for sy in (BODY_Y0, BODY_Y1):
            m.box((0.08, 0.08, BH - 0.08), (sx * (bw / 2 - 0.02), sy, 0.1 + (BH - 0.08) / 2), p["dark_steel"], 0.015)
    for sy in (BODY_Y0, BODY_Y1):  # iron rim around the top
        m.box((bw + 0.04, 0.05, 0.05), (0, sy, BH - 0.02), p["dark_steel"], 0.01)
    for sx in (-1, 1):
        m.box((0.05, bd, 0.05), (sx * (bw / 2), by, BH - 0.02), p["dark_steel"], 0.01)
    m.rivets((-0.55, BODY_Y0 + 0.06, BH + 0.005), (0.55, BODY_Y0 + 0.06, BH + 0.005), 8, (0, 0, 1), p["steel"],
             r=0.016)
    m.rivets((-0.6, BODY_Y0 - 0.012, 0.18), (0.6, BODY_Y0 - 0.012, 0.18), 9, (0, -1, 0), p["steel"], r=0.018)
    # fire door on the front face, the coals glowing through its grate
    fx = -0.34
    m.box((0.42, 0.04, 0.3), (fx, BODY_Y0 - 0.01, 0.3), p["dark_steel"], 0.015)
    m.box((0.34, 0.04, 0.2), (fx, BODY_Y0 - 0.025, 0.3), p["fire"], 0.005)
    for k in range(5):
        m.box((0.02, 0.03, 0.21), (fx - 0.14 + k * 0.07, BODY_Y0 - 0.045, 0.3), p["dark_steel"], 0.0)
    m.cyl(0.03, 0.06, (fx + 0.2, BODY_Y0 - 0.04, 0.3), p["steel"], axis="y", vertices=12)  # latch
    m.point("fire", (fx, BODY_Y0 - 0.05, 0.3))
    # pressure gauge
    m.cyl(0.065, 0.04, (-0.62, 0.2, 0.3), p["bronze"], axis="x", vertices=20)
    m.cyl(0.05, 0.02, (-0.64, 0.2, 0.3), p["white"], axis="x", vertices=20)
    # chimney with a spark cap
    cx, cy = -0.38, 0.36
    m.cyl(0.13, 0.08, (cx, cy, BH + 0.04), p["dark_steel"], vertices=20)
    m.cyl(0.1, 0.8, (cx, cy, BH + 0.4), p["dark_steel"], vertices=20)
    m.cyl(0.1, 0.04, (cx, cy, BH + 0.5), p["trim"], vertices=20)
    m.cone(0.15, 0.06, 0.1, (cx, cy, BH + 0.85), p["dark_steel"], vertices=20)
    m.point("smoke", (cx, cy, BH + 0.9))
    # coal hopper on top
    m.box((0.42, 0.36, 0.16), (0.2, 0.36, BH + 0.08), p["dark_steel"], 0.02, taper=1.25)
    for x, y in ((0.12, 0.32), (0.25, 0.4), (0.3, 0.3), (0.16, 0.44)):
        m.sphere(0.05, (x, y, BH + 0.17), p["black"], scale=(1, 1, 0.6))
    # the beam over the pit and the drive gearbox
    m.box((0.14, 0.5, 0.1), (PIT_X, PIT_Y + 0.12, BH - 0.02), p["paint_dark"], 0.02)
    m.box((0.24, 0.22, 0.16), (PIT_X, PIT_Y, BH - 0.02), p["frame"], 0.03)
    m.cyl(0.08, 0.06, (PIT_X, PIT_Y, BH + 0.08), p["trim"], vertices=16)
    for sx in (-1, 1):  # beam struts down to the plinth
        m.rod((PIT_X + sx * 0.36, PIT_Y - 0.18, 0.1), (PIT_X + sx * 0.1, PIT_Y, BH - 0.05), 0.03, p["steel"])
    # the pit: dark floor, hazard lip
    m.box((PIT[0], PIT[1], 0.02), (PIT_X, PIT_Y, 0.1), p["black"], 0.0)
    for sx in (-1, 1):
        m.box((0.05, PIT[1] + 0.05, 0.05), (PIT_X + sx * (PIT[0] / 2 + 0.025), PIT_Y, 0.12), p["hazard"], 0.008)
    m.box((PIT[0] + 0.1, 0.05, 0.05), (PIT_X, PIT_Y - PIT[1] / 2 - 0.025, 0.12), p["hazard"], 0.008)
    # output chute on the north edge
    m.box((0.84, 0.16, 0.05), (0, S / 2 - 0.06, 0.32), p["steel"], 0.01, rotation=(-0.35, 0, 0))
    for sx in (-1, 1):
        m.box((0.04, 0.16, 0.12), (sx * 0.42, S / 2 - 0.06, 0.35), p["paint_dark"], 0.01, rotation=(-0.35, 0, 0))

    # flywheel on the front face, right of the pit, turning in the screen plane
    m.box((0.1, 0.1, 0.2), (0.46, BODY_Y0 - 0.04, 0.24), p["dark_steel"], 0.015)  # bearing
    wheel = m.spin("wheel", FRAMES, axis="y", turns=1, location=(0.46, BODY_Y0 - 0.12, 0.36))
    with m.under(wheel):
        m.torus(0.2, 0.035, (0, 0, 0), p["dark_steel"], rotation=(math.pi / 2, 0, 0))
        m.cyl(0.05, 0.08, (0, 0, 0), p["trim"], axis="y", vertices=16)
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.rod((0, 0, 0), (0.19 * math.cos(a), 0, 0.19 * math.sin(a)), 0.018, p["steel"], vertices=8)
        m.box((0.09, 0.05, 0.07), (0, -0.01, -0.17), p["paint"], 0.008)  # counterweight: shows the turning
    # drive belt from the flywheel hub to the gearbox over the pit
    m.rod((0.46, BODY_Y0 - 0.17, 0.36), (PIT_X + 0.08, PIT_Y, BH - 0.05), 0.018, p["rubber"])
    # the auger in the pit
    auger = m.spin("auger", FRAMES, turns=1 / 2, location=(PIT_X, PIT_Y, 0))
    with m.under(auger):
        m.cyl(0.04, BH - 0.12, (0, 0, (BH - 0.12) / 2 + 0.06), p["steel"], vertices=12)
        steps = 10
        for blade in range(2):
            for k in range(steps):
                z = 0.13 + k * 0.32 / steps
                a = 2 * math.pi * (blade / 2 + k / steps * 0.9)
                m.box((0.17, 0.05, 0.02), (0.085 * math.cos(a), 0.085 * math.sin(a), z), p["silver"], 0.003,
                      rotation=(0.4, 0, a))
        m.cone(0.13, 0.04, 0.08, (0, 0, 0.12), p["dark_steel"], vertices=16)
        m.box((0.14, 0.035, 0.05), (0, 0, BH - 0.18), p["paint"], 0.005)


FAMILY = {"key": "burner-mining-drill", "build": build, "directions": 4, "tiers": [1], "icon_view": (0, 45)}
