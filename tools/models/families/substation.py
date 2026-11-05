"""Substation (2x2): a transformer housing in the tier paint with radiator
fins, on a concrete pad, and a short mast whose head (turning) carries the
red and green insulators, the copper insulator on top.
Rendered by medium_electric_pole.render_pole (4 orientations, wire points)."""

from families.medium_electric_pole import insulator, render_pole


def build(m):
    p, t = m.p, m.tier
    m.glows = True  # its status lamps glow at every tier
    W = 1.36
    m.box((W, W, 0.08), (0, 0, 0.04), p["concrete"], 0.03)
    # transformer housing
    B, HB = 1.04, 0.78
    m.box((B, B, HB - 0.08), (0, 0, 0.08 + (HB - 0.08) / 2), p["paint"], 0.04)
    m.box((B + 0.04, B + 0.04, 0.06), (0, 0, HB), p["dark_steel"], 0.02)
    m.box((B - 0.16, B - 0.16, 0.06), (0, 0, HB + 0.05), p["paint"], 0.02)
    for sx in (-1, 1):  # radiator fins on east and west
        for k in range(7):
            y = -0.39 + 0.13 * k
            m.box((0.1, 0.03, HB - 0.24), (sx * (B / 2 + 0.05), y, 0.12 + (HB - 0.24) / 2), p["frame"], 0.006)
    # front: a hatch and a hazard plate
    m.box((0.5, 0.03, 0.34), (0, -B / 2 - 0.01, 0.4), p["dark_steel"], 0.015)
    m.box((0.36, 0.02, 0.08), (0, -B / 2 - 0.025, 0.64), p["hazard"], 0.005)
    # bushings on the lid
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.04, 0.16, (sx * 0.3, sy * 0.3, HB + 0.15), p["white"], vertices=16)
            for z in (0.1, 0.17):
                m.cyl(0.05, 0.02, (sx * 0.3, sy * 0.3, HB + z), p["white"], vertices=16)
    # mast
    TOP = 2.3
    m.cyl(0.13, 0.12, (0, 0, HB + 0.14), p["dark_steel"], vertices=24)
    m.lathe([(0.1, HB + 0.1), (0.08, TOP)], (0, 0, 0), p["frame"], n=24)
    m.cyl(0.11, 0.25, (0, 0, HB + 0.45), p["paint"], vertices=24)
    copper = insulator(m, 0, 0, TOP + 0.18, discs=3, r=0.065)
    head = m.empty("head")
    m.head = head
    with m.under(head):
        z = TOP + 0.02
        m.box((1.5, 0.11, 0.1), (0, 0, z), p["dark_steel"], 0.02)
        m.box((0.26, 0.2, 0.2), (0, 0, z + 0.02), p["paint_dark"], 0.03)
        m.cyl(0.035, 0.18, (0, 0, z + 0.14), p["frame"], vertices=12)
        for sx in (-1, 1):
            m.box((0.08, 0.14, 0.13), (sx * 0.73, 0, z), p["paint"], 0.015)
            m.rod((sx * 0.5, 0, z - 0.04), (0, 0, z - 0.4), 0.02, p["frame"], vertices=8)
        red = insulator(m, 0.64, 0, z + 0.05, r=0.06, colour="red")
        green = insulator(m, -0.64, 0, z + 0.05, r=0.06, colour="green")
        if t >= 5:
            for sx in (-1, 1):
                m.box((0.22, 0.12, 0.02), (sx * 0.38, 0, z + 0.06), p["gold"], 0.005)
        if t >= 6:
            for sx in (-1, 1):
                m.crystals((sx * 0.4, 0, z + 0.05), count=2, size=0.14, seed=6 + sx)
    m.wires = {"copper": copper, "red": red, "green": green}

    # tier equipment
    if t >= 2:  # slim bronze corner angles with rivets, a strap low on the housing
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((0.035, 0.1, HB - 0.12), (sx * (B / 2 + 0.01), sy * (B / 2 - 0.04), 0.1 + (HB - 0.12) / 2), p["trim"], 0.008)
                m.box((0.1, 0.035, HB - 0.12), (sx * (B / 2 - 0.04), sy * (B / 2 + 0.01), 0.1 + (HB - 0.12) / 2), p["trim"], 0.008)
            m.rivets((sx * (B / 2 - 0.04), -B / 2 - 0.03, 0.2), (sx * (B / 2 - 0.04), -B / 2 - 0.03, HB - 0.08), 4, (0, -1, 0))
    m.straps(B, B, (0.14,))
    m.status_lights([(-0.33, -B / 2 - 0.01, 0.62), (0.33, -B / 2 - 0.01, 0.62)], r=0.03)
    if t >= 3:
        m.sight_port((0, -B / 2 - 0.02, 0.38), r=0.09)
        m.sphere(0.04, (0.12, 0, TOP - 0.05), p["light"])
    if t >= 4:
        m.armour(0.8, 0.3, (0, B / 2, 0.42), facing=(0, 1, 0))
        for sx in (-1, 1):
            m.armour(0.16, 0.3, (sx * 0.36, -B / 2, 0.36), facing=(0, -1, 0))
    m.gold_trim(B, B, HB - 0.06)
    if t >= 5:
        m.conduits([[(sx * 0.3, sy * 0.3, HB + 0.24), (0, 0, HB + 0.5)] for sx in (-1, 1) for sy in (-1, 1)], r=0.018)
    if t >= 6:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.crystals((sx * 0.6, sy * 0.6, 0.08), count=3, size=0.2, seed=int(3 + sx + 3 * sy))
        m.core((0, 0, HB + 0.5), r=0.12)


FAMILY = {"key": "substation", "build": build, "render": render_pole, "icon_view": (20, 35)}
