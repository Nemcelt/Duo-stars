"""Storage tank (3x3, 2 directions): a riveted cylindrical tank with ribs, a
painted band and a low domed roof with a hub, elbow pipes and a bolted rim
(as the base game's; low and a little forward, so its back stays inside the
3x3 box), pipe manifolds on two opposite corners
(north-west and south-east; north-east and south-west once rotated), a
ladder, and a level gauge on the front.

The game draws the fluid level in a window fixed on screen
(window_bounding_box {{-0.125, 0.6875}, {0.1875, 1.1875}}), in both
directions: the round tank, the gauge housing and its glass stay while the
pipe manifolds turn (`m.rotor`, turned by the custom render for the east
direction). The glass is its own part, the window_background.

Tiers: 1 steel and amber; 2 bronze bands and rivets; 3 blue lights and roof
sight ports; 4 titanium armour plates and roof fins; 5 gold ring and violet
conduits; 6 cryonite crystals and a cyan core on the roof.
"""

import math

from . import kit

R = 1.05  # shell radius
H = 0.56  # shell top
SHIFT = -0.2  # the shell stands a little forward
WINDOW = ((-0.125, 0.6875), (0.1875, 1.1875))  # screen box of the fluid level (prototype)
GLASS_Y = -1.31  # front of the gauge glass


def shell(m):
    """The tank itself, round and centred on its group: it does not turn."""
    p, t = m.p, m.tier
    metal = kit.H["material"]("fam_tank_%d" % t, (0.34, 0.35, 0.37) if t < 4 else (0.3, 0.32, 0.37), 0.6, 0.55,
                              noise=0.3)
    m.cyl(R + 0.05, 0.08, (0, 0, 0.04), p["dark_steel"], vertices=64)
    m.cyl(R, H - 0.06, (0, 0, 0.06 + (H - 0.06) / 2), metal, vertices=64)
    m.cyl(R + 0.012, 0.16, (0, 0, H - 0.14), p["paint"], vertices=64)
    for k in range(16):  # upright seams
        a = 2 * math.pi * (k + 0.5) / 16
        m.box((0.03, 0.05, H - 0.12), ((R + 0.01) * math.cos(a), (R + 0.01) * math.sin(a), 0.06 + (H - 0.12) / 2),
              p["dark_steel"], 0.008, rotation=(0, 0, a))
    # the roof: a bolted rim, a low dome, plate seams
    m.torus(R - 0.005, 0.035, (0, 0, H), p["trim"] if t >= 2 else p["frame"])
    dome = [(R - 0.02, H), (0.85, H + 0.09), (0.6, H + 0.17), (0.3, H + 0.22), (0.0, H + 0.235)]
    m.lathe(dome, (0, 0, 0), metal, n=64, cap_bottom=True)
    for k in range(28):
        a = 2 * math.pi * k / 28
        m.sphere(0.02, ((R - 0.07) * math.cos(a), (R - 0.07) * math.sin(a), H + 0.03), p["steel"])
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        m.pipe_path([(r * math.cos(a), r * math.sin(a), z + 0.004) for r, z in dome[1:4]], 0.011, p["dark_steel"])
    # the hub and its two elbow pipes across the roof
    m.cyl(0.2, 0.06, (0, 0, H + 0.24), p["dark_steel"], vertices=32)
    m.cyl(0.12, 0.1, (0, 0, H + 0.3), p["paint"], vertices=28)
    m.pipe_path([(0, 0, H + 0.3), (-0.42, 0.05, H + 0.3), (-0.45, 0.32, H + 0.24), (-0.72, 0.42, H + 0.16)], 0.04, p["pipe"])
    m.pipe_path([(0, 0, H + 0.33), (0.35, -0.28, H + 0.29), (0.74, -0.46, H + 0.16)], 0.03, p["pipe"])
    m.cyl(0.13, 0.05, (0.42, 0.3, H + 0.2), p["dark_steel"], vertices=24)  # hatch
    m.cyl(0.1, 0.04, (0.42, 0.3, H + 0.235), p["paint_dark"], vertices=24)
    # ladder on the south-west
    a = math.radians(-135)
    lx, ly = (R + 0.06) * math.cos(a), (R + 0.06) * math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)
    for q in (-1, 1):
        m.rod((lx + q * 0.12 * tx, ly + q * 0.12 * ty, 0.02), (lx + q * 0.12 * tx, ly + q * 0.12 * ty, H + 0.06), 0.016, p["steel"])
    for k in range(6):
        m.box((0.24, 0.02, 0.02), (lx, ly, 0.1 + k * 0.09), p["steel"], 0.0, rotation=(0, 0, a + math.pi / 2))
    if t >= 2:
        m.torus(R + 0.012, 0.02, (0, 0, 0.2), p["trim"])
    if t >= 3:
        for b in (0.9, 2.3):
            m.cyl(0.07, 0.03, (0.72 * math.cos(b), 0.72 * math.sin(b), H + 0.145), p["window"], vertices=20)
            m.torus(0.08, 0.014, (0.72 * math.cos(b), 0.72 * math.sin(b), H + 0.155), p["trim"])
    if t >= 4:
        for b in (math.radians(-55), math.radians(-20), math.radians(200)):
            m.box((0.05, 0.36, 0.24), ((R + 0.02) * math.cos(b), (R + 0.02) * math.sin(b), 0.22), p["titanium"], 0.012,
                  rotation=(0, 0, b))
        for k in range(10):
            b = 2 * math.pi * k / 10
            m.box((0.16, 0.025, 0.05), (0.32 * math.cos(b), 0.32 * math.sin(b), H + 0.24), p["frame"], 0.004,
                  rotation=(0, 0, b))
    if t >= 5:
        m.torus(R + 0.02, 0.016, (0, 0, H - 0.235), p["gold"])
        for b in (-0.8, -2.0):
            path = [((R + 0.04) * math.cos(b + k * 0.1), (R + 0.04) * math.sin(b + k * 0.1), 0.1 + k * 0.08) for k in range(6)]
            m.conduits([path], r=0.022)
    if t >= 6:
        for b, seed in ((2.75, 3), (-0.1, 6), (4.0, 8)):
            m.crystals((0.68 * math.cos(b), 0.68 * math.sin(b), H + 0.12), count=3, size=0.22, seed=seed)
        m.core((0, 0, H + 0.42), r=0.1, pulse=16)


def manifolds(m):
    """Pipe ports on the north-west and south-east corners (prototype pipe connections)."""
    p, t = m.p, m.tier
    z = 0.12
    for sx, sy in ((-1, 1), (1, -1)):
        c = (sx * 1.0, sy * 1.0, z)
        m.cyl(0.13, 0.2, (c[0], c[1], 0.12), p["pipe"], vertices=24)
        m.cyl(0.15, 0.03, (c[0], c[1], 0.22), p["dark_steel"], vertices=24)
        m.rod(c, (c[0], c[1] + sy * 0.26, z), 0.1, p["pipe"], vertices=20)
        m.rod(c, (c[0] + sx * 0.26, c[1], z), 0.1, p["pipe"], vertices=20)
        m.cyl(0.12, 0.04, (c[0], c[1] + sy * 0.18, z), p["trim"], axis="y", vertices=20)
        m.cyl(0.12, 0.04, (c[0] + sx * 0.18, c[1], z), p["trim"], axis="x", vertices=20)
        m.rod(c, (c[0] * 0.55, c[1] * 0.55 + SHIFT * 0.4, z), 0.09, p["pipe"], vertices=20)  # into the shell
        m.torus(0.08, 0.016, (c[0], c[1], 0.3), p["paint"])  # valve wheel
        m.rod((c[0], c[1], 0.22), (c[0], c[1], 0.3), 0.015, p["steel"])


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
        manifolds(m)
    with m.under(m.empty("tank", location=(0, SHIFT, 0))):
        shell(m)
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
