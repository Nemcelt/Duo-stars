"""Assembling machine (3x3): a square works housing open at the top, where a
turning crafting head works with its arms. The reference family of
tools/models/families/kit.py.

Tiers: 1 two arms, steel and amber; 2 bronze brackets and straps, three arms;
3 sight ports and blue lights; 4 titanium armour and fins, four arms;
5 gold trim, violet conduits and a work light; 6 cryonite crystals on the
corners and a cyan core in the head.
"""

import math

ARMS = {1: 2, 2: 3, 3: 3, 4: 4, 5: 4, 6: 4}
FRAMES = 16  # the head turns one arm spacing in 16 frames: a seamless loop


def build(m):
    p, t = m.p, m.tier
    W = 2.9  # footprint, a little inside the 3 tiles
    m.plinth(W, W)
    # housing: a lower block and an upper collar, the top open on the head well
    H1, H2 = 0.95, 1.25
    m.box((W - 0.2, W - 0.2, H1 - 0.14), (0, 0, 0.14 + (H1 - 0.14) / 2), p["frame"], 0.04)
    # painted side panels (recessed)
    for sx in (-1, 1):
        m.box((0.04, W - 0.7, 0.5), (sx * (W / 2 - 0.1), 0, 0.55), p["paint"], 0.015)
    m.box((W - 0.7, 0.04, 0.5), (0, -(W / 2 - 0.1), 0.55), p["paint"], 0.015)
    m.box((W - 0.7, 0.04, 0.5), (0, W / 2 - 0.1, 0.55), p["paint"], 0.015)
    # collar around the well
    m.ring(1.3, 0.95, H1 - 0.02, H2, (0, 0, 0), p["frame"], n=48)
    m.box((W - 0.15, W - 0.15, 0.08), (0, 0, H1), p["dark_steel"], 0.02)
    m.ring(0.98, 0.9, H1, H2 + 0.02, (0, 0, 0), p["paint_dark"], n=48)
    # corner towers with the tier's lamps
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.36, 0.36, H2 + 0.15), (sx * 1.2, sy * 1.2, (H2 + 0.15) / 2), p["frame"], 0.03)
            m.box((0.4, 0.4, 0.06), (sx * 1.2, sy * 1.2, H2 + 0.15), p["trim"], 0.015)
    # input / output hatches on the sides
    for sx in (-1, 1):
        m.box((0.08, 0.7, 0.4), (sx * (W / 2 - 0.02), 0, 0.42), p["dark_steel"], 0.02)
        m.box((0.1, 0.5, 0.06), (sx * (W / 2), 0, 0.62), p["hazard"], 0.01)
    # front control panel
    m.box((0.9, 0.12, 0.42), (0, -(W / 2 - 0.02), 0.48), p["dark_steel"], 0.02)
    m.box((0.7, 0.04, 0.22), (0, -(W / 2 + 0.04), 0.52), p["window"], 0.01)
    m.status_lights([(-0.3, -(W / 2 + 0.05), 0.78), (0.3, -(W / 2 + 0.05), 0.78), (0, -(W / 2 + 0.05), 0.78)])
    m.point("light", (0, 0, H2 + 0.3))

    # tier equipment
    m.corner_brackets(W - 0.2, W - 0.2, 0.15, H1)
    m.straps(W - 0.2, W - 0.2, (0.3, H1 - 0.1))
    if t >= 3:
        for x in (-0.95, 0.95):
            m.sight_port((x, -(W / 2 - 0.08), 0.55), r=0.1)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(1.5, 0.45, (sx * (W / 2 - 0.08), 0, 0.55), facing=(sx, 0, 0))
        m.fins(-0.9, 0.9, W / 2 - 0.12, 0.25, 0.85, count=7, facing=(0, 1, 0))
    m.gold_trim(W - 0.2, W - 0.2, H1 - 0.03)
    if t >= 5:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.conduits([[(sx * 1.2, sy * 1.02, H2 + 0.05), (sx * 0.72, sy * 0.72, H2 + 0.05)]], r=0.035)
    if t >= 6:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.crystals((sx * 1.2, sy * 1.2, H2 + 0.18), count=3, size=0.32, seed=int(5 + sx + 3 * sy))

    # the crafting head, turning in the well
    arms = ARMS[t]
    head = m.spin("head", FRAMES, turns=1 / arms, location=(0, 0, H1))
    with m.under(head):
        m.cyl(0.85, 0.12, (0, 0, 0.05), p["dark_steel"], vertices=48)
        m.cyl(0.32, 0.55, (0, 0, 0.35), p["frame"], vertices=32)
        m.cyl(0.36, 0.08, (0, 0, 0.62), p["trim"], vertices=32)
        for k in range(arms):
            a = 2 * math.pi * k / arms
            c, s = math.cos(a), math.sin(a)
            # shoulder, upper arm reaching out and down, tool
            m.box((0.18, 0.18, 0.16), (0.36 * c, 0.36 * s, 0.5), p["paint"], 0.02)
            m.rod((0.36 * c, 0.36 * s, 0.5), (0.68 * c, 0.68 * s, 0.42), 0.055, p["steel"])
            m.rod((0.68 * c, 0.68 * s, 0.42), (0.72 * c, 0.72 * s, 0.16), 0.045, p["steel"])
            m.sphere(0.065, (0.68 * c, 0.68 * s, 0.42), p["dark_steel"])
            m.cone(0.06, 0.02, 0.1, (0.72 * c, 0.72 * s, 0.1), p["trim"])
        if t >= 5:
            m.torus(0.5, 0.03, (0, 0, 0.12), p["conduit"])
        if t >= 6:
            m.core((0, 0, 0.82), r=0.14)


FAMILY = {"key": "assembling-machine", "build": build, "directions": 1, "icon_view": (0, 45)}
