"""Assembling machine (3x3): a square works housing open at the top, where a
turning crafting head works with its arms. The reference family of
tools/models/families/kit.py.

The housing has riveted painted panels, roller-shutter hatches with feed
rollers on the sides, vented corner towers joined by cable trays, a front
control desk with a screen and buttons, and a motor house with a fan grille
at the back. The head carries a gear ring and arms with elbows and
alternating tools (grippers and welding tips).

Tiers: 1 two arms, steel and amber; 2 bronze brackets, straps and tower
bands, three arms; 3 sight ports and blue lights on the towers; 4 titanium
armour and fins, four arms; 5 gold trim, violet conduits and a work light
ring; 6 cryonite crystals on the towers and a cyan core in the head.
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
    B = W - 0.2
    m.box((B, B, H1 - 0.14), (0, 0, 0.14 + (H1 - 0.14) / 2), p["frame"], 0.04)
    m.box((B + 0.03, B + 0.03, 0.05), (0, 0, 0.2), p["dark_steel"], 0.015)  # kick rail
    # painted panels (recessed) with rivet rows; the front one split by the desk
    for sx in (-1, 1):
        x = sx * (B / 2 + 0.005)
        for y0, y1 in ((-0.95, -0.42), (0.42, 0.95)):
            m.box((0.04, y1 - y0, 0.5), (x, (y0 + y1) / 2, 0.58), p["paint"], 0.015)
            m.rivets((x + sx * 0.02, y0 + 0.05, 0.8), (x + sx * 0.02, y1 - 0.05, 0.8), 4, (sx, 0, 0), p["steel"], r=0.018)
    for sy in (-1, 1):
        y = sy * (B / 2 + 0.005)
        for x0, x1 in ((-0.95, -0.5), (0.5, 0.95)):
            m.box((x1 - x0, 0.04, 0.5), ((x0 + x1) / 2, y, 0.58), p["paint"], 0.015)
            m.rivets((x0 + 0.05, y + sy * 0.02, 0.8), (x1 - 0.05, y + sy * 0.02, 0.8), 4, (0, sy, 0), p["steel"], r=0.018)
    # collar around the well, with a dark lip and bolts
    m.ring(1.3, 0.95, H1 - 0.02, H2, (0, 0, 0), p["frame"], n=64)
    m.box((W - 0.15, W - 0.15, 0.08), (0, 0, H1), p["dark_steel"], 0.02)
    m.ring(0.98, 0.9, H1, H2 + 0.02, (0, 0, 0), p["paint_dark"], n=64)
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        m.sphere(0.022, (1.14 * math.cos(a), 1.14 * math.sin(a), H2 + 0.005), p["steel"], scale=(1, 1, 0.6))
    # corner towers: vented, with a lamp cap; cable trays between the back ones
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.2, sy * 1.2
            m.box((0.36, 0.36, H2 + 0.15), (x, y, (H2 + 0.15) / 2), p["frame"], 0.03)
            m.box((0.4, 0.4, 0.06), (x, y, H2 + 0.15), p["trim"], 0.015)
            m.box((0.26, 0.26, 0.08), (x, y, H2 + 0.22), p["dark_steel"], 0.02)
            for k in range(4):  # vent slats on the outward faces
                z = 0.5 + k * 0.1
                m.box((0.24, 0.02, 0.035), (x, y + sy * 0.185, z), p["dark_steel"], 0.004)
                m.box((0.02, 0.24, 0.035), (x + sx * 0.185, y, z), p["dark_steel"], 0.004)
            if t >= 2:
                m.box((0.39, 0.39, 0.05), (x, y, H2 - 0.15), p["trim"], 0.01)
    m.box((2.0, 0.12, 0.05), (0, 1.2, H2 + 0.06), p["dark_steel"], 0.01)
    for k in range(3):
        m.rod((-1.0, 1.17 + k * 0.03, H2 + 0.1), (1.0, 1.17 + k * 0.03, H2 + 0.1), 0.016,
              (p["rubber"], p["paint_dark"], p["rubber"])[k], 8)
    # input / output hatches on the sides: roller shutters and feed rollers
    for sx in (-1, 1):
        x = sx * (W / 2 - 0.02)
        m.box((0.08, 0.72, 0.44), (x, 0, 0.44), p["dark_steel"], 0.02)
        for k in range(6):
            m.box((0.03, 0.6, 0.04), (x + sx * 0.04, 0, 0.27 + k * 0.055), p["steel"], 0.006)
        m.box((0.1, 0.5, 0.06), (sx * (W / 2), 0, 0.66), p["hazard"], 0.01)
        m.cyl(0.035, 0.6, (x + sx * 0.06, 0, 0.21), p["rubber"], axis="y", vertices=12)  # feed roller
        m.box((0.12, 0.66, 0.03), (x + sx * 0.04, 0, 0.17), p["frame"], 0.008)
    # front control desk: screen, buttons, a handle bar
    y = -(W / 2 - 0.02)
    m.box((0.9, 0.14, 0.44), (0, y, 0.48), p["dark_steel"], 0.02)
    m.box((0.96, 0.22, 0.05), (0, y - 0.03, 0.72), p["frame"], 0.015, rotation=(math.radians(-15), 0, 0))
    m.box((0.56, 0.04, 0.2), (0, y - 0.07, 0.52), p["window"], 0.01)
    for k in range(4):
        m.cyl(0.022, 0.03, (-0.3 + k * 0.2, y - 0.09, 0.33), (p["hazard"], p["light"], p["steel"], p["rubber"])[k],
              axis="y", vertices=12)
    m.rod((-0.4, y - 0.12, 0.27), (0.4, y - 0.12, 0.27), 0.015, p["steel"])
    m.status_lights([(-0.3, -(W / 2 + 0.07), 0.8), (0.3, -(W / 2 + 0.07), 0.8), (0, -(W / 2 + 0.07), 0.8)])
    # back motor house with a fan grille
    yb = W / 2 - 0.02
    m.box((0.8, 0.16, 0.42), (0, yb, 0.5), p["dark_steel"], 0.02)
    m.cyl(0.16, 0.04, (0, yb + 0.08, 0.5), p["frame"], axis="y", vertices=24)
    for k in range(4):
        m.box((0.3, 0.02, 0.02), (0, yb + 0.1, 0.5), p["dark_steel"], 0.003, rotation=(0, k * math.pi / 4, 0))
    m.point("light", (0, 0, H2 + 0.3))

    # tier equipment
    m.corner_brackets(B, B, 0.15, H1)
    m.straps(B, B, (0.3, H1 - 0.1))
    if t >= 3:
        for x in (-0.95, 0.95):
            m.sight_port((x, -(W / 2 - 0.08), 0.58), r=0.1)
        for sx in (-1, 1):  # lamps on the front towers
            m.status_lights([(sx * 1.2, -1.39, H2 - 0.05), (sx * 1.2, -1.39, H2 - 0.2)], r=0.04)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(1.5, 0.45, (sx * (W / 2 - 0.08), 0, 0.58), facing=(sx, 0, 0))
        m.fins(-0.9, 0.9, W / 2 - 0.12, 0.25, 0.85, count=7, facing=(0, 1, 0))
    m.gold_trim(B, B, H1 - 0.03)
    if t >= 5:
        m.torus(1.05, 0.025, (0, 0, H2 + 0.03), p["gold"])
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.conduits([[(sx * 1.2, sy * 1.02, H2 + 0.05), (sx * 0.72, sy * 0.72, H2 + 0.05)]], r=0.035)
    if t >= 6:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.crystals((sx * 1.2, sy * 1.2, H2 + 0.25), count=3, size=0.32, seed=int(5 + sx + 3 * sy))

    # the crafting head, turning in the well
    arms = ARMS[t]
    head = m.spin("head", FRAMES, turns=1 / arms, location=(0, 0, H1))
    with m.under(head):
        m.cyl(0.85, 0.12, (0, 0, 0.05), p["dark_steel"], vertices=56)
        m.gear(24, 0.62, 0.06, (0, 0, 0.14), p["steel"])
        m.cyl(0.32, 0.55, (0, 0, 0.35), p["frame"], vertices=32)
        m.cyl(0.33, 0.1, (0, 0, 0.3), p["paint"], vertices=32)
        m.cyl(0.36, 0.08, (0, 0, 0.62), p["trim"], vertices=32)
        m.cyl(0.2, 0.08, (0, 0, 0.69), p["dark_steel"], vertices=24)
        for k in range(arms):
            a = 2 * math.pi * k / arms
            c, s = math.cos(a), math.sin(a)
            # shoulder, upper arm reaching out and down, elbow, forearm, tool
            m.box((0.18, 0.18, 0.16), (0.36 * c, 0.36 * s, 0.5), p["paint"], 0.02, rotation=(0, 0, a))
            m.rod((0.36 * c, 0.36 * s, 0.5), (0.68 * c, 0.68 * s, 0.42), 0.055, p["steel"])
            m.rod((0.4 * c, 0.4 * s, 0.56), (0.66 * c, 0.66 * s, 0.47), 0.02, p["rubber"])  # hydraulic hose
            m.rod((0.68 * c, 0.68 * s, 0.42), (0.72 * c, 0.72 * s, 0.16), 0.045, p["steel"])
            m.sphere(0.068, (0.68 * c, 0.68 * s, 0.42), p["dark_steel"])
            if k % 2 == 0:  # gripper
                for side in (-1, 1):
                    m.box((0.03, 0.03, 0.1), (0.72 * c - side * 0.04 * s, 0.72 * s + side * 0.04 * c, 0.1),
                          p["trim"], 0.005, rotation=(side * 0.3 * c, side * 0.3 * s, 0))
            else:  # welding tip
                m.cone(0.06, 0.015, 0.12, (0.72 * c, 0.72 * s, 0.09), p["trim"])
        if t >= 5:
            m.torus(0.5, 0.03, (0, 0, 0.12), p["conduit"])
        if t >= 6:
            m.core((0, 0, 0.84), r=0.14)


FAMILY = {"key": "assembling-machine", "build": build, "directions": 1, "icon_view": (0, 45), "height": 0.5}
