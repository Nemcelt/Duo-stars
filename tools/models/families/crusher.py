"""Crusher (2x3, no tiers; north and east rendered, south and west repeat
them like the vanilla vertical / horizontal sheets): a low riveted housing
carrying an open feed hopper over a pair of toothed crushing rollers, and a
motor house with a big flywheel and space radiator fins.

Space hint: light lattice ribs on the hopper, white radiator panels on the
motor house, the Duo amber on the housing panels. While it works the rollers
turn against each other and the flywheel spins.
"""

import math

FRAMES = 16
TEETH = 10  # roller teeth: the rollers turn one tooth in FRAMES frames
SPOKES = 6


def hopper(m, x0, x1, y0, y1, z0, z1, flare, mat, lip):
    """An open funnel: four slanted plates from the throat (x0..x1, y0..y1 at
    z0) out by `flare` at z1, with a lip around the mouth."""
    h = z1 - z0
    a = math.atan2(flare, h)
    length = math.hypot(flare, h)
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    for sy, y in ((-1, y0), (1, y1)):
        m.box((x1 - x0 + 2 * flare, 0.04, length), (cx, y + sy * flare / 2, cz), mat, 0.01,
              rotation=(-sy * a, 0, 0))
    for sx, x in ((-1, x0), (1, x1)):
        m.box((0.04, y1 - y0 + 2 * flare, length), (x + sx * flare / 2, cy, cz), mat, 0.01,
              rotation=(0, sx * a, 0))
    w, d = x1 - x0 + 2 * flare, y1 - y0 + 2 * flare
    for sy in (-1, 1):
        m.box((w + 0.06, 0.06, 0.06), (cx, cy + sy * d / 2, z1), lip, 0.012)
    for sx in (-1, 1):
        m.box((0.06, d + 0.06, 0.06), (cx + sx * w / 2, cy, z1), lip, 0.012)


def roller(m, name, y, z, turns, p):
    group = m.spin(name, FRAMES, axis="x", turns=turns, location=(0, y, z))
    with m.under(group):
        for k, x in enumerate((-0.42, -0.14, 0.14, 0.42)):
            m.gear(TEETH, 0.2, 0.22, (x, 0, 0), p["steel"] if k % 2 == 0 else p["frame"],
                   rotation=(0, math.pi / 2, k * math.pi / TEETH))
        m.cyl(0.05, 1.12, (0, 0, 0), p["dark_steel"], axis="x", vertices=12)
    return group


def build(m):
    p = m.p
    W, D = 1.9, 2.9
    m.plinth(W, D)
    # housing
    HB = 0.62
    m.box((W - 0.16, D - 0.16, HB - 0.14), (0, 0, 0.14 + (HB - 0.14) / 2), p["frame"], 0.035)
    m.box((W - 0.1, D - 0.1, 0.05), (0, 0, 0.2), p["dark_steel"], 0.012)  # kick rail
    for sx in (-1, 1):  # painted side panels with rivet rows
        x = sx * ((W - 0.16) / 2 + 0.005)
        for y0, y1 in ((-1.25, -0.1), (0.1, 1.25)):
            m.box((0.04, y1 - y0, 0.3), (x, (y0 + y1) / 2, 0.42), p["paint"], 0.012)
            m.rivets((x + sx * 0.02, y0 + 0.05, 0.6), (x + sx * 0.02, y1 - 0.05, 0.6), 6, (sx, 0, 0), p["steel"],
                     r=0.016)
    yf = -((D - 0.16) / 2 + 0.005)  # front (south) panel: output chute and a hazard band
    m.box((1.3, 0.04, 0.3), (0, yf, 0.42), p["paint"], 0.012)
    m.box((0.6, 0.2, 0.26), (0, yf - 0.08, 0.3), p["dark_steel"], 0.02)  # output chute
    m.box((0.5, 0.04, 0.16), (0, yf - 0.18, 0.28), p["black"], 0.01)
    m.box((0.66, 0.04, 0.05), (0, yf - 0.19, 0.4), p["hazard"], 0.01)
    m.box((W - 0.12, D - 0.12, 0.05), (0, 0, HB), p["dark_steel"], 0.015)  # deck

    # crushing chamber (north half): roller box, hopper above, lattice ribs
    yc = 0.62
    m.box((1.5, 1.2, 0.2), (0, yc, HB + 0.1), p["dark_steel"], 0.02)
    for sx in (-1, 1):  # roller bearing cheeks
        m.box((0.14, 1.16, 0.5), (sx * 0.69, yc, HB + 0.3), p["frame"], 0.025)
        for sy in (-1, 1):
            m.cyl(0.11, 0.06, (sx * 0.77, yc + sy * 0.21, HB + 0.33), p["steel"], axis="x", vertices=20)
            m.cyl(0.05, 0.08, (sx * 0.79, yc + sy * 0.21, HB + 0.33), p["trim"], axis="x", vertices=12)
    m.box((0.06, 1.16, 0.1), (0, yc, HB + 0.2), p["black"], 0.01)  # dark gap between the rollers
    hopper(m, -0.62, 0.62, yc - 0.48, yc + 0.48, HB + 0.5, HB + 0.85, 0.1, p["frame"], p["paint"])
    rock = m.p["stone"]
    for k, (x, dy, r) in enumerate(((-0.35, 0.02, 0.07), (-0.05, -0.03, 0.09), (0.28, 0.03, 0.06), (0.45, -0.02, 0.05))):
        m.sphere(r, (x, yc + dy, HB + 0.52 + r * 0.4), rock, scale=(1.2, 0.9, 0.8))  # asteroid chunks in the nip
    for sx in (-1, 1):  # light space lattice holding the hopper
        for sy in (-1, 1):
            m.rod((sx * 0.74, yc + sy * 0.56, HB + 0.2), (sx * 0.72, yc + sy * 0.57, HB + 0.88), 0.022, p["steel"])
        m.rod((sx * 0.74, yc - 0.56, HB + 0.25), (sx * 0.73, yc + 0.56, HB + 0.82), 0.014, p["steel"])
        m.rod((sx * 0.74, yc + 0.56, HB + 0.25), (sx * 0.73, yc - 0.56, HB + 0.82), 0.014, p["steel"])
    m.rivets((-0.6, yc - 0.6, HB + 0.88), (0.6, yc - 0.6, HB + 0.88), 7, (0, 0, 1), p["steel"], r=0.016)
    roller(m, "roller_a", yc - 0.2, HB + 0.33, 1 / TEETH, p)
    roller(m, "roller_b", yc + 0.2, HB + 0.33, -1 / TEETH, p)

    # motor house (south half), radiator panels on top, flywheel on the east side
    ym = -0.66
    MH = 0.5
    m.box((1.3, 1.1, MH), (-0.08, ym, HB + MH / 2), p["frame"], 0.035)
    m.box((1.34, 0.6, 0.06), (-0.08, ym, HB + MH), p["paint"], 0.012)
    for k in range(9):  # radiator fins, white space panels
        m.box((1.1, 0.02, 0.12), (-0.08, ym - 0.44 + k * 0.11, HB + MH + 0.09), p["white"], 0.003)
    m.box((1.14, 0.05, 0.04), (-0.08, ym, HB + MH + 0.17), p["steel"], 0.006)
    for sx in (-1, 1):
        m.box((0.05, 0.96, 0.04), (-0.08 + sx * 0.56, ym, HB + MH + 0.17), p["steel"], 0.006)
    yfront = ym - 0.55  # control face toward the viewer
    m.box((0.5, 0.04, 0.24), (-0.38, yfront - 0.01, HB + 0.27), p["dark_steel"], 0.01)
    m.box((0.32, 0.03, 0.12), (-0.42, yfront - 0.03, HB + 0.3), p["window"], 0.006)
    m.status_lights([(-0.15, yfront - 0.02, HB + 0.32), (-0.62, yfront - 0.02, HB + 0.32)], r=0.035)
    m.rivets((-0.68, yfront - 0.01, HB + 0.45), (0.5, yfront - 0.01, HB + 0.45), 7, (0, -1, 0), p["steel"], r=0.015)
    # drive belt guard from the motor to the rollers, on the east side
    m.box((0.08, 1.0, 0.16), (0.74, -0.08, HB + 0.32), p["hazard"], 0.012)
    m.box((0.1, 0.3, 0.3), (0.74, ym + 0.1, HB + 0.25), p["dark_steel"], 0.02)
    # flywheel on the motor house front
    wheel = m.spin("flywheel", FRAMES, axis="y", turns=1 / SPOKES, location=(0.36, yfront - 0.08, HB + 0.29))
    with m.under(wheel):
        m.torus(0.25, 0.04, (0, 0, 0), p["dark_steel"], rotation=(math.pi / 2, 0, 0))
        m.cyl(0.07, 0.1, (0, 0, 0), p["trim"], axis="y", vertices=16)
        for k in range(SPOKES):
            a = 2 * math.pi * k / SPOKES
            m.rod((0, 0, 0), (0.24 * math.cos(a), 0, 0.24 * math.sin(a)), 0.022, p["steel"], 8)
        m.box((0.08, 0.05, 0.08), (0.25, -0.02, 0), p["paint"], 0.01)  # balance weight, shows the turning
    m.cyl(0.05, 0.1, (0.36, yfront - 0.02, HB + 0.29), p["dark_steel"], axis="y", vertices=12)  # axle boss
    m.point("light", (0, yc, HB + 0.9))


FAMILY = {"key": "crusher", "build": build, "directions": 2, "tiers": [1], "icon_view": (-25, 45)}
