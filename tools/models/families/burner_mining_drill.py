"""Burner mining drill (2x2, 4 directions, output to the north; no tiers), after
the base game's: four splayed iron legs meeting in a head over a big auger, a
small riveted firebox with a glowing door hung on the east side, its chimney,
and a flywheel on the head. The chute on the north edge is centred and wide
enough for the mirrored drill too (output at x = -0.35 or +0.35).
"""

import math

FRAMES = 16
S = 1.4  # footprint: the collision box
FOOT, HEAD, TOP = 0.56, 0.2, 0.98  # leg half spans at the ground and the head, head height


def build(m):
    p = m.p
    # ground: a dark pit with an iron lip, a foot under each leg
    m.cyl(0.5, 0.03, (0, 0, 0.02), p["black"], vertices=40)
    m.ring(0.52, 0.46, 0.02, 0.09, (0, 0, 0), p["dark_steel"], n=40)
    for k in range(9):
        a = 2 * math.pi * k / 9 + 0.2
        m.sphere(0.055, (0.4 * math.cos(a), 0.4 * math.sin(a), 0.05), p["stone"], scale=(1, 0.9, 0.7))
    for sx in (-1, 1):
        for sy in (-1, 1):
            foot, top = (sx * FOOT, sy * FOOT, 0.08), (sx * HEAD, sy * HEAD, TOP)
            m.box((0.24, 0.24, 0.08), (foot[0], foot[1], 0.04), p["dark_steel"], 0.02)
            m.rod(foot, top, 0.07, p["frame"], vertices=12)
            k = 0.62  # painted sleeve on the upper leg
            m.rod(tuple(f + (t - f) * k for f, t in zip(foot, top)), top, 0.085, p["paint"], vertices=14)
            m.sphere(0.03, (foot[0], foot[1] - 0.09, 0.09), p["steel"])
    for k in range(4):  # braces, the front left open on the auger
        if k == 2:
            continue
        a = k * math.pi / 2
        r = FOOT + (HEAD - FOOT) * 0.45
        m.box((2 * r, 0.05, 0.05), (-math.sin(a) * r, math.cos(a) * r, 0.5), p["steel"], 0.01, rotation=(0, 0, a))
    # the head: gearbox plate, bevel housing
    m.box((0.58, 0.58, 0.1), (0, 0, TOP), p["dark_steel"], 0.03)
    m.box((0.44, 0.44, 0.18), (0, 0, TOP + 0.13), p["paint"], 0.04)
    m.cyl(0.14, 0.1, (0, 0, TOP + 0.26), p["bronze"], vertices=24)
    m.rivets((-0.22, -0.225, TOP + 0.18), (0.22, -0.225, TOP + 0.18), 5, (0, -1, 0), p["steel"], r=0.016)
    # firebox hung between the east legs, its door to the front
    fx, fy = 0.44, 0.02
    m.box((0.38, 0.62, 0.5), (fx, fy, 0.45), p["paint_dark"], 0.04)
    m.box((0.42, 0.66, 0.05), (fx, fy, 0.71), p["dark_steel"], 0.015)
    m.box((0.42, 0.66, 0.05), (fx, fy, 0.21), p["dark_steel"], 0.015)
    fd = fy - 0.31
    m.box((0.3, 0.04, 0.3), (fx, fd - 0.01, 0.45), p["dark_steel"], 0.015)
    m.box((0.23, 0.04, 0.21), (fx, fd - 0.025, 0.45), p["fire"], 0.005)
    for k in range(4):
        m.box((0.02, 0.03, 0.22), (fx - 0.09 + k * 0.06, fd - 0.045, 0.45), p["dark_steel"], 0.0)
    m.point("fire", (fx, fd - 0.05, 0.45))
    # chimney at the back of the firebox
    cx, cy = fx + 0.04, 0.22
    m.cyl(0.11, 0.08, (cx, cy, 0.76), p["dark_steel"], vertices=20)
    m.cyl(0.08, 0.72, (cx, cy, 1.08), p["dark_steel"], vertices=20)
    m.cyl(0.095, 0.05, (cx, cy, 1.1), p["bronze"], vertices=20)
    m.cone(0.12, 0.05, 0.08, (cx, cy, 1.48), p["dark_steel"], vertices=20)
    m.point("smoke", (cx, cy, 1.54))
    # steam pipe from the firebox to the head
    m.pipe_path([(fx, 0.0, 0.72), (fx, 0.0, TOP + 0.12), (0.2, 0.0, TOP + 0.12)], 0.045, p["bronze"])
    # output chute on the north edge
    m.box((0.84, 0.2, 0.05), (0, S / 2 - 0.1, 0.24), p["steel"], 0.01, rotation=(-0.35, 0, 0))
    for sx in (-1, 1):
        m.box((0.04, 0.2, 0.12), (sx * 0.42, S / 2 - 0.1, 0.27), p["paint_dark"], 0.01, rotation=(-0.35, 0, 0))

    # flywheel on the west side of the head, turning in the screen plane
    m.cyl(0.05, 0.3, (-0.36, -0.12, TOP + 0.12), p["dark_steel"], axis="y", vertices=16)
    m.rod((-0.36, -0.05, TOP + 0.12), (-0.18, -0.05, TOP + 0.12), 0.05, p["frame"])
    wheel = m.spin("wheel", FRAMES, axis="y", turns=1, location=(-0.36, -0.28, TOP + 0.12))
    with m.under(wheel):
        m.torus(0.2, 0.035, (0, 0, 0), p["dark_steel"], rotation=(math.pi / 2, 0, 0))
        m.cyl(0.05, 0.08, (0, 0, 0), p["bronze"], axis="y", vertices=16)
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.rod((0, 0, 0), (0.19 * math.cos(a), 0, 0.19 * math.sin(a)), 0.018, p["steel"], vertices=8)
        m.box((0.09, 0.05, 0.07), (0, -0.01, -0.17), p["paint"], 0.008)  # counterweight: shows the turning
    # the big auger between the legs
    auger = m.spin("auger", FRAMES, turns=1 / 2)
    with m.under(auger):
        m.cyl(0.07, TOP - 0.1, (0, 0, (TOP - 0.1) / 2 + 0.06), p["steel"], vertices=16)
        steps = 24
        for blade in range(2):
            for k in range(steps):
                u = k / steps
                a = 2 * math.pi * (blade / 2 + u * 1.25)
                r = 0.32 - 0.12 * u
                m.box((r, 0.08, 0.025), (r / 2 * math.cos(a), r / 2 * math.sin(a), 0.12 + u * 0.66), p["silver"], 0.003,
                      rotation=(0.4, 0, a))
        m.cone(0.24, 0.06, 0.1, (0, 0, 0.11), p["dark_steel"], vertices=20)


FAMILY = {"key": "burner-mining-drill", "build": build, "directions": 4, "tiers": [1], "icon_view": (0, 45)}
