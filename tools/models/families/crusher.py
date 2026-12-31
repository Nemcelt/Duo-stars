"""Crusher (2x3, no tiers; north and east rendered, south and west repeat
them like the vanilla vertical / horizontal sheets), after the base game's: a
squat armoured tub almost filled by its open crushing chamber, two great
studded rollers turning against each other, and the drive packed at the north
end: a finned motor, a flywheel lying on top, copper hoses.

Its walls stay low and lean in, so neither view sticks out of the box.
"""

import math

from families import cargo_bay, duo_lights, kit

FRAMES = 16
TEETH = 10  # stud rows round a roller: the rollers turn one row in FRAMES frames
SPOKES = 6
ROLLER_R = 0.36


def roller(m, name, y, z, turns, p):
    group = m.spin(name, FRAMES, axis="x", turns=turns, location=(0, y, z))
    with m.under(group):
        m.cyl(ROLLER_R, 1.16, (0, 0, 0), p["dark_steel"], axis="x", vertices=40)
        for k in range(TEETH):
            a = 2 * math.pi * k / TEETH
            for j in range(5):
                if (j + k) % 2:
                    continue
                x = -0.4 + j * 0.2
                m.box((0.2, 0.15, 0.13), (x, (ROLLER_R + 0.03) * math.cos(a), (ROLLER_R + 0.03) * math.sin(a)),
                      p["steel"], 0.03, rotation=(a - math.pi / 2, 0, 0), taper=0.55)
    return group


def build(m):
    p = m.p
    white, copper = cargo_bay.white_hull(), p["copper"]
    W, D = 1.9, 2.9
    m.box((W - 0.06, D - 0.06, 0.08), (0, 0, 0.04), p["dark_steel"], 0.03)
    # the chamber: dark floor, leaning walls, a thick rim
    y0, y1 = -1.22, 0.42
    yc = (y0 + y1) / 2
    m.box((1.3, y1 - y0, 0.04), (0, yc, 0.1), p["black"], 0.0)
    for sx in (-1, 1):
        m.box((0.12, y1 - y0 + 0.2, 0.26), (sx * 0.7, yc, 0.17), p["frame"], 0.03, rotation=(0, -sx * 0.3, 0))
        for k in range(3):  # armour plates along the sides, Duo amber between white
            m.box((0.05, 0.46, 0.2), (sx * 0.79, y0 + 0.28 + k * 0.54, 0.16), p["paint"] if k == 1 else white, 0.02,
                  rotation=(0, -sx * 0.45, 0))
        m.box((0.13, y1 - y0 + 0.16, 0.06), (sx * 0.63, yc, 0.28), white, 0.02)
        m.rivets((sx * 0.63, y0, 0.31), (sx * 0.63, y1, 0.31), 9, (0, 0, 1), p["steel"], r=0.018)
        for y in (yc - 0.39, yc + 0.39):  # bearings
            m.cyl(0.12, 0.1, (sx * 0.68, y, 0.15), p["dark_steel"], axis="x", vertices=24)
    m.box((1.14, 0.2, 0.34), (0, y0 - 0.06, 0.24), white, 0.05)  # front lintel
    m.box((1.0, 0.05, 0.2), (0, y0 - 0.17, 0.3), p["paint"], 0.02)
    m.box((0.5, 0.05, 0.12), (0, y0 - 0.2, 0.2), p["black"], 0.01)  # output slot
    m.box((0.6, 0.05, 0.05), (0, y0 - 0.2, 0.29), p["hazard"], 0.01)
    for k, mat in enumerate(duo_lights.pair(kit.H["material"])):  # the Duo pair on the lintel, lit at work
        m.box((0.9 - 0.1 * k, 0.05, 0.03), (0, y0 - 0.11 + 0.09 * k, 0.42), mat, 0.006)
    m.status_lights([(-0.45, y0 - 0.17, 0.36), (0.45, y0 - 0.17, 0.36)], r=0.035)
    for sx in (-1, 1):
        m.cyl(0.11, 0.2, (sx * 0.63, y0 - 0.04, 0.15), p["dark_steel"], vertices=20)  # corner posts
    roller(m, "roller_a", yc - 0.42, 0.05, 1 / TEETH, p)
    roller(m, "roller_b", yc + 0.42, 0.05, -1 / TEETH, p)
    rock = p["stone"]
    for x, r in ((-0.38, 0.07), (-0.08, 0.1), (0.27, 0.075)):
        m.sphere(r, (x * 0.9, yc, 0.3), rock, scale=(1.2, 0.9, 0.8))  # asteroid chunks in the nip

    # the drive, at the north end
    m.box((1.36, 0.62, 0.24), (0, 0.86, 0.18), p["frame"], 0.05)
    m.box((1.1, 0.12, 0.34), (0, 0.5, 0.26), white, 0.04)  # bulkhead over the chamber
    m.box((0.9, 0.05, 0.12), (0, 0.44, 0.4), p["hazard"], 0.01)
    m.cyl(0.18, 0.5, (0.32, 0.76, 0.36), white, axis="x", vertices=32)  # the motor
    for k in range(6):
        m.cyl(0.195, 0.03, (0.12 + k * 0.08, 0.76, 0.36), p["dark_steel"], axis="x", vertices=32)
    m.cyl(0.14, 0.05, (0.59, 0.76, 0.32), p["paint"], axis="x", vertices=28)
    m.cyl(0.3, 0.1, (-0.26, 0.78, 0.33), p["dark_steel"], vertices=40)  # flywheel well
    wheel = m.spin("flywheel", FRAMES, turns=1 / SPOKES, location=(-0.26, 0.76, 0.4))
    with m.under(wheel):
        m.torus(0.23, 0.045, (0, 0, 0), p["steel"])
        m.cyl(0.08, 0.1, (0, 0, 0), p["paint"], vertices=20)
        for k in range(SPOKES):
            a = 2 * math.pi * k / SPOKES
            m.rod((0, 0, 0), (0.22 * math.cos(a), 0.22 * math.sin(a), 0), 0.028, p["steel"], 8)
    m.box((1.2, 0.16, 0.1), (0, 1.2, 0.15), p["paint"], 0.02)
    hose = cargo_bay.hose
    hose(m, [(0.58, 0.62, 0.28), (0.7, 0.48, 0.18), (0.72, 0.2, 0.15)], 0.06, copper)
    hose(m, [(0.1, 1.0, 0.3), (0.35, 1.12, 0.24), (0.58, 1.02, 0.22), (0.66, 0.88, 0.2)], 0.06, copper)
    m.point("light", (0, yc, 0.7))


FAMILY = {"key": "crusher", "build": build, "directions": 2, "tiers": [1], "icon_view": (-25, 45)}
