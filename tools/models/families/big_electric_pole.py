"""Big electric pole (2x2): a tapering lattice tower on four concrete pads,
legs in the tier paint and steel bracing, a long crossarm (the turning head)
with the red and green insulators and the copper insulator on a top spike.
Rendered by medium_electric_pole.render_pole (4 orientations, wire points)."""

from families.medium_electric_pole import insulator, render_pole

LEVELS = (0.12, 0.8, 1.5, 2.2, 2.85, 3.3)


def leg_at(z, sx, sy):
    """Point of the leg (sx, sy) at height z: from 0.55 at the foot to 0.17 at the top."""
    k = 0.55 - (0.55 - 0.17) * (z - LEVELS[0]) / (LEVELS[-1] - LEVELS[0])
    return (sx * k, sy * k, z)


def build(m):
    p, t = m.p, m.tier
    corners = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
    for sx, sy in corners:  # pads and legs
        m.box((0.3, 0.3, 0.12), (sx * 0.55, sy * 0.55, 0.06), p["concrete"], 0.02)
        m.box((0.2, 0.2, 0.04), (sx * 0.55, sy * 0.55, 0.13), p["dark_steel"], 0.01)
        m.rod(leg_at(LEVELS[0], sx, sy), leg_at(LEVELS[-1], sx, sy), 0.045, p["paint"], vertices=12)
    for i, (sx, sy) in enumerate(corners):  # ties and X braces on each face
        nx, ny = corners[(i + 1) % 4]
        for a in LEVELS[1:]:
            m.rod(leg_at(a, sx, sy), leg_at(a, nx, ny), 0.02, p["frame"], vertices=8)
        for a, b in zip(LEVELS, LEVELS[1:]):
            m.rod(leg_at(a, sx, sy), leg_at(b, nx, ny), 0.014, p["frame"], vertices=6)
            m.rod(leg_at(a, nx, ny), leg_at(b, sx, sy), 0.014, p["frame"], vertices=6)
    top = LEVELS[-1]
    m.box((0.44, 0.44, 0.08), (0, 0, top + 0.02), p["dark_steel"], 0.02)
    m.box((0.36, 0.36, 0.05), (0, 0, top + 0.08), p["paint"], 0.015)
    # copper on a spike (does not turn)
    m.cyl(0.04, 0.3, (0, 0, top + 0.25), p["frame"], vertices=12)
    copper = insulator(m, 0, 0, top + 0.4, discs=4, r=0.07)
    head = m.empty("head")
    m.head = head
    with m.under(head):
        z = top + 0.14
        m.box((2.0, 0.12, 0.11), (0, 0, z), p["dark_steel"], 0.02)
        m.box((1.7, 0.06, 0.04), (0, 0, z + 0.07), p["paint"], 0.01)
        for sx in (-1, 1):
            m.box((0.1, 0.16, 0.14), (sx * 0.98, 0, z), p["paint"], 0.02)
            m.rod((sx * 0.65, 0, z - 0.05), (sx * 0.2, 0, top - 0.4), 0.022, p["frame"], vertices=8)
        red = insulator(m, 0.88, 0, z + 0.05, discs=4, r=0.065, colour="red")
        green = insulator(m, -0.88, 0, z + 0.05, discs=4, r=0.065, colour="green")
        if t >= 2:
            for sx in (-1, 1):
                m.rivets((sx * 0.3, -0.065, z), (sx * 0.75, -0.065, z), 6, (0, -1, 0), r=0.016)
        if t >= 5:
            for sx in (-1, 1):
                m.box((0.3, 0.13, 0.02), (sx * 0.5, 0, z + 0.065), p["gold"], 0.005)
        if t >= 6:
            for sx in (-1, 1):
                m.crystals((sx * 0.6, 0, z + 0.06), count=3, size=0.16, seed=2 + sx)
    m.wires = {"copper": copper, "red": red, "green": green}

    # tier equipment
    if t >= 2:  # bronze gusset plates where the ties meet the legs
        for sx, sy in corners:
            for z in LEVELS[1:-1]:
                x, y, _ = leg_at(z, sx, sy)
                m.box((0.1, 0.1, 0.1), (x, y, z), p["trim"], 0.015)
    if t >= 3:
        m.status_lights([(0, -0.23, top + 0.02)], r=0.03)
        m.sphere(0.045, (0.15, -0.15, top + 0.14), p["light"])
        m.sphere(0.045, (-0.15, 0.15, top + 0.14), p["light"])
    if t >= 4:  # titanium leg shoes and a finned box at the foot
        for sx, sy in corners:
            m.cyl(0.07, 0.4, (sx * 0.53, sy * 0.53, 0.32), p["titanium"], vertices=16)
        m.box((0.3, 0.14, 0.3), (0, -0.2, 0.3), p["frame"], 0.02)
        for k in range(6):
            m.box((0.015, 0.06, 0.28), (-0.12 + 0.048 * k, -0.29, 0.3), p["frame"], 0.004)
    if t >= 5:
        m.box((0.46, 0.46, 0.03), (0, 0, top + 0.11), p["gold"], 0.008)
        for sx, sy in corners:
            m.conduits([[leg_at(0.4, sx, sy), leg_at(top - 0.1, sx, sy)]], r=0.02)
    if t >= 6:
        for sx, sy in corners:
            m.crystals((sx * 0.55, sy * 0.55, 0.14), count=3, size=0.22, seed=int(5 + sx + 3 * sy))
        m.core((0, 0, 1.8), r=0.14)


FAMILY = {"key": "big-electric-pole", "build": build, "render": render_pole, "icon_view": (20, 30)}
