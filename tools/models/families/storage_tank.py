"""Storage tank (3x3, 2 directions): a riveted cylindrical tank with ribs, a
painted band and a domed roof, pipe manifolds on two opposite corners
(north-west and south-east; north-east and south-west once rotated), a
ladder, and a level gauge on the front.

The game draws the fluid level in a window fixed on screen
(window_bounding_box {{-0.125, 0.6875}, {0.1875, 1.1875}}), in both
directions: the gauge housing and its glass stay in front while the tank
turns (everything else is under `m.rotor`, turned by the custom render for
the east direction). The glass is its own part, the window_background.

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights and roof
sight ports; 4 titanium armour plates and roof fins; 5 gold ring and violet
conduits; 6 cryonite crystals and a cyan core on the roof.
"""

import math

from . import kit

R = 1.18  # shell radius
H = 1.05  # shell top
WINDOW = ((-0.125, 0.6875), (0.1875, 1.1875))  # screen box of the fluid level (prototype)
GLASS_Y = -1.31  # front of the gauge glass


def shell(m):
    p, t = m.p, m.tier
    m.cyl(1.27, 0.1, (0, 0, 0.05), p["dark_steel"], vertices=64)
    metal = kit.H["material"]("fam_tank_%d" % t, (0.34, 0.35, 0.37) if t < 4 else (0.3, 0.32, 0.37), 0.6, 0.55,
                              noise=0.3)
    m.cyl(R, H - 0.1, (0, 0, 0.1 + (H - 0.1) / 2), metal, vertices=64)
    m.cyl(R + 0.01, 0.3, (0, 0, H - 0.3), p["paint"], vertices=64)
    m.cyl(R + 0.02, 0.05, (0, 0, 0.14), p["dark_steel"], vertices=64)
    # vertical ribs
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        m.box((0.05, 0.06, H - 0.2), ((R + 0.015) * math.cos(a), (R + 0.015) * math.sin(a), 0.15 + (H - 0.2) / 2),
              p["dark_steel"], 0.01, rotation=(0, 0, a))
    # domed roof, rim, hatch and vent
    m.lathe([(R + 0.03, H - 0.02), (R + 0.03, H + 0.04), (1.0, H + 0.16), (0.7, H + 0.28), (0.35, H + 0.35),
             (0.0, H + 0.37)], (0, 0, 0), metal, n=64, cap_bottom=True)
    m.cyl(0.2, 0.08, (0.35, 0.3, H + 0.33), p["dark_steel"], vertices=24)
    m.cyl(0.16, 0.04, (0.35, 0.3, H + 0.38), p["paint_dark"], vertices=24)
    m.cyl(0.05, 0.3, (-0.4, 0.45, H + 0.42), p["pipe"], vertices=16)
    m.cone(0.1, 0.04, 0.08, (-0.4, 0.45, H + 0.6), p["dark_steel"], vertices=16)
    # railing ring around the roof edge
    for k in range(20):
        a = 2 * math.pi * k / 20
        m.rod((1.05 * math.cos(a), 1.05 * math.sin(a), H + 0.12), (1.05 * math.cos(a), 1.05 * math.sin(a), H + 0.3),
              0.012, p["steel"], vertices=6)
    m.torus(1.05, 0.015, (0, 0, H + 0.3), p["hazard"])
    # ladder on the south-west
    a = math.radians(-130)
    lx, ly = (R + 0.07) * math.cos(a), (R + 0.07) * math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)
    for s in (-1, 1):
        m.box((0.03, 0.03, H + 0.25), (lx + s * 0.12 * tx, ly + s * 0.12 * ty, (H + 0.25) / 2 + 0.05), p["steel"],
              0.005)
    for k in range(9):
        m.box((0.26, 0.02, 0.02), (lx, ly, 0.2 + k * 0.11), p["steel"], 0.0, rotation=(0, 0, a + math.pi / 2))
    if t >= 2:
        for z in (0.42, H - 0.12):
            m.torus(R + 0.03, 0.022, (0, 0, z), p["trim"])
        for k in range(16):
            b = 2 * math.pi * k / 16
            m.sphere(0.016, ((R + 0.012) * math.cos(b), (R + 0.012) * math.sin(b), 0.52), p["trim"])
    if t >= 3:
        for b in (0.6, 2.4):
            m.cyl(0.07, 0.03, (0.75 * math.cos(b), 0.75 * math.sin(b), H + 0.26), p["window"], vertices=20)
            m.torus(0.08, 0.014, (0.75 * math.cos(b), 0.75 * math.sin(b), H + 0.27), p["trim"])
    if t >= 4:
        for k in range(4):
            b = 2 * math.pi * (k + 0.5) / 4 + math.pi / 8
            m.box((0.05, 0.42, 0.42), ((R + 0.03) * math.cos(b), (R + 0.03) * math.sin(b), 0.45), p["titanium"], 0.012,
                  rotation=(0, 0, b))
        for k in range(10):
            b = 2 * math.pi * k / 10
            m.box((0.22, 0.025, 0.08), (0.55 * math.cos(b), 0.55 * math.sin(b), H + 0.33), p["frame"], 0.004,
                  rotation=(0, 0, b))
    if t >= 5:
        m.torus(R + 0.035, 0.02, (0, 0, H - 0.47), p["gold"])
        for b in (2.2, 0.9):
            path = [((R + 0.06) * math.cos(b + k * 0.12), (R + 0.06) * math.sin(b + k * 0.12), 0.15 + k * 0.15)
                    for k in range(6)]
            m.conduits([path], r=0.025)
    if t >= 6:
        for b, seed in ((2.0, 3), (0.2, 6), (4.0, 8)):
            m.crystals((0.8 * math.cos(b), 0.8 * math.sin(b), H + 0.2), count=3, size=0.3, seed=seed)
        m.core((0, 0, H + 0.55), r=0.14, pulse=16)


def manifolds(m):
    """Pipe ports on the north-west and south-east corners (prototype pipe connections)."""
    p, t = m.p, m.tier
    z = 0.3
    for sx, sy in ((-1, 1), (1, -1)):
        c = (sx * 1.0, sy * 1.0, z)
        m.cyl(0.14, 0.3, (c[0], c[1], z - 0.05), p["pipe"], vertices=24)
        m.cyl(0.16, 0.04, (c[0], c[1], z + 0.1), p["dark_steel"], vertices=24)
        m.rod(c, (c[0], c[1] + sy * 0.3, z), 0.1, p["pipe"], vertices=20)
        m.rod(c, (c[0] + sx * 0.3, c[1], z), 0.1, p["pipe"], vertices=20)
        m.cyl(0.13, 0.04, (c[0], c[1] + sy * 0.28, z), p["trim"], axis="y", vertices=20)
        m.cyl(0.13, 0.04, (c[0] + sx * 0.28, c[1], z), p["trim"], axis="x", vertices=20)
        m.rod(c, (c[0] * 0.8, c[1] * 0.8, z), 0.09, p["pipe"], vertices=20)  # into the shell
        m.torus(0.08, 0.014, (c[0], c[1], z + 0.2), p["paint"])  # valve wheel
        m.rod((c[0], c[1], z + 0.1), (c[0], c[1], z + 0.2), 0.015, p["steel"])


def gauge(m):
    """The level gauge on the front, which does not turn: housing and glass."""
    p, t = m.p, m.tier
    (x0, y0), (x1, y1) = WINDOW
    cx = (x0 + x1) / 2
    # screen y = -(model y + z), so the glass at GLASS_Y spans these heights:
    z0, z1 = -GLASS_Y - y1, -GLASS_Y - y0
    w, h = x1 - x0, z1 - z0
    zc = (z0 + z1) / 2
    m.box((w + 0.16, 0.14, h + 0.14), (cx, GLASS_Y + 0.08, zc), p["dark_steel"], 0.02)
    m.box((w + 0.2, 0.06, 0.05), (cx, GLASS_Y + 0.05, z1 + 0.08), p["paint"], 0.01)
    for k in range(5):  # level ticks
        m.box((0.04, 0.01, 0.012), (x1 + 0.05, GLASS_Y - 0.005, z0 + 0.05 + k * (h - 0.1) / 4), p["white"], 0.0)
    if t >= 3:
        m.status_lights([(cx - 0.06, GLASS_Y + 0.0, z1 + 0.13), (cx + 0.06, GLASS_Y + 0.0, z1 + 0.13)], r=0.025)
    glass = m.anim("window", "color", 1)
    with m.under(glass):
        m.box((w, 0.01, h), (cx, GLASS_Y, zc), p["window"], 0.0)


def build(m):
    m.rotor = m.empty("rotor")
    with m.under(m.rotor):
        shell(m)
        manifolds(m)
    gauge(m)
    m.point("window", ((WINDOW[0][0] + WINDOW[1][0]) / 2, GLASS_Y, 0.37))


def render(stage, m):
    """North, then east with the tank turned and the gauge left in front."""
    meta = kit.render_building(stage, m, ["north"])
    m.rotor.rotation_euler = (0, 0, -math.pi / 2)
    east = kit.render_building(stage, m, ["east"])
    m.rotor.rotation_euler = (0, 0, 0)
    meta["directions"] += east["directions"]
    meta["frames"].update(east["frames"])
    meta["points"].update(east["points"])
    return meta


FAMILY = {"key": "storage-tank", "build": build, "directions": 2, "render": render, "icon_view": (0, 45)}
