"""Steam turbine (3x5, vertical and horizontal): a turned casing, from the
small high-pressure nose at the north to the wide low-pressure end, split
along its middle by a bolted flange, drives the generator at the south end.
The generator's cooling fan spins under a grille on its top (tier 4+: two
fans side by side).

Tiers: 1 steel and amber; 2 bronze bands on the casing and brackets on the
generator; 3 sight ports and blue lamps; 4 twin fans, titanium armour and
casing fins; 5 gold trims and violet conduits along the casing; 6 cryonite
crystals and a cyan core in the nose.
"""

import math

from families import boiler as parts

FRAMES = 12
AXIS_Z = 0.8
GEN_Y0, GEN_Y1 = -2.12, -0.55
BLADES = 5


def fans(t):
    """(x, y, radius) of the generator fans."""
    cy = (GEN_Y0 + GEN_Y1) / 2
    return [(0, cy, 0.58)] if t < 4 else [(-0.37, cy, 0.34), (0.37, cy, 0.34)]


def build(m):
    p, t = m.p, m.tier
    m.plinth(2.8, 4.8)
    # bed and exhaust hood under the low-pressure end
    m.box((1.6, 2.6, 0.18), (0, 0.75, 0.23), p["dark_steel"], 0.03)
    m.box((1.2, 0.9, 0.5), (0, -0.05, 0.39), p["frame"], 0.03)
    # the casing: a solid of revolution along +y, from the low-pressure end at y = -0.35
    profile = [(0.28, 0.0), (0.62, 0.04), (0.67, 0.35), (0.64, 0.8), (0.52, 1.35), (0.42, 1.85), (0.34, 2.15),
               (0.18, 2.22), (0.0, 2.24)]
    casing = m.lathe(profile, (0, -0.35, AXIS_Z), p["paint"], n=48)
    casing.rotation_euler = (-math.pi / 2, 0, 0)
    # horizontal split flange with bolts
    for sx in (-1, 1):
        pts = [(0.67, 0.35), (0.64, 0.8), (0.52, 1.35), (0.42, 1.85)]
        for (r0, y0), (r1, y1) in zip(pts, pts[1:]):
            m.box((0.08, y1 - y0 + 0.02, 0.06), (sx * ((r0 + r1) / 2 + 0.02), -0.35 + (y0 + y1) / 2, AXIS_Z),
                  p["frame"], 0.01, rotation=(0, 0, sx * math.atan2(r1 - r0, y1 - y0)))
        for k in range(6):
            u = 0.4 + 1.4 * k / 5
            r = 0.67 - 0.17 * max(0, u - 0.6)
            m.cyl(0.02, 0.05, (sx * (r + 0.03), -0.35 + u, AXIS_Z + 0.04), p["steel"], vertices=8)
    # stage rings
    for u, r in ((0.05, 0.66), (0.9, 0.63), (1.6, 0.48)):
        m.torus(r, 0.03, (0, -0.35 + u, AXIS_Z), p["frame"], rotation=(math.pi / 2, 0, 0))
    if t >= 2:
        for u, r in ((0.5, 0.67), (1.2, 0.56)):
            m.torus(r + 0.01, 0.022, (0, -0.35 + u, AXIS_Z), p["trim"], rotation=(math.pi / 2, 0, 0))
    if t >= 4:
        for k in range(5):
            m.torus(0.5 - 0.02 * k + 0.04, 0.012, (0, 1.0 + 0.09 * k, AXIS_Z), p["titanium"],
                    rotation=(math.pi / 2, 0, 0))
    if t >= 5:
        m.conduits([[(0.0, -0.2, AXIS_Z + 0.68), (0.0, 0.5, AXIS_Z + 0.65), (0.0, 1.0, AXIS_Z + 0.55),
                     (0.0, 1.6, AXIS_Z + 0.43)]], r=0.024)
    if t >= 6:
        m.core((0, 1.95, AXIS_Z + 0.3), r=0.1)
    # inlets: north connection (model (0, +2)) into the nose, south one along the east side
    m.pipe_path([(0, 2.46, 0.36), (0, 2.12, 0.36), (0, 2.12, AXIS_Z - 0.05), (0, 1.9, AXIS_Z - 0.05)], 0.11,
                p["pipe"])
    m.pipe_path([(0, -2.46, 0.36), (0, -2.3, 0.36), (1.08, -2.3, 0.36), (1.08, 1.4, 0.36), (1.08, 1.4, AXIS_Z),
                 (0.45, 1.4, AXIS_Z)], 0.09, p["pipe"])
    for y in (2.38, -2.38):
        m.cyl(0.17, 0.06, (0, y, 0.36), p["frame"], axis="y")
    m.cyl(0.14, 0.1, (1.08, 0.3, 0.36), p["trim"], axis="y", vertices=20)  # stop valve
    m.cyl(0.05, 0.25, (1.08, 0.3, 0.52), p["steel"], vertices=10)
    m.torus(0.12, 0.015, (1.08, 0.3, 0.65), p["paint"])
    # coupling
    m.cyl(0.2, 0.12, (0, -0.47, AXIS_Z), p["dark_steel"], axis="y", vertices=24)
    m.cyl(0.07, 0.25, (0, -0.47, AXIS_Z), p["steel"], axis="y", vertices=16)
    # the generator
    gw, gh = 1.6, 1.12
    gy = (GEN_Y0 + GEN_Y1) / 2
    gen = m.empty("generator", location=(0, gy, 0))
    with m.under(gen):
        d = GEN_Y1 - GEN_Y0
        m.box((gw, d, gh - 0.14), (0, 0, 0.14 + (gh - 0.14) / 2), p["frame"], 0.05)
        for sx in (-1, 1):
            m.box((0.04, d - 0.3, gh - 0.45), (sx * (gw / 2 + 0.01), 0, 0.55), p["paint"], 0.012)
            for k in range(5):
                m.box((0.05, 0.04, gh - 0.4), (sx * (gw / 2 + 0.02), -d / 2 + 0.2 + k * (d - 0.4) / 4, 0.55),
                      p["dark_steel"], 0.006)
        m.box((gw - 0.3, 0.04, 0.3), (0, -d / 2 - 0.01, 0.55), p["paint"], 0.01)
        m.box((0.5, 0.05, 0.18), (0, -d / 2 - 0.02, 0.3), p["dark_steel"], 0.01)
        m.box((0.36, 0.03, 0.08), (0, -d / 2 - 0.04, 0.3), p["window"], 0.005)
        m.status_lights([(0.55, -d / 2 - 0.02, 0.85), (-0.55, -d / 2 - 0.02, 0.85), (0.4, -d / 2 - 0.02, 0.85)],
                        r=0.04)
        m.sight_port((-0.45, -d / 2 - 0.02, 0.32), r=0.07)
        m.sight_port((0.45, -d / 2 - 0.02, 0.32), r=0.07)
        m.corner_brackets(gw, d, 0.15, gh)
        m.straps(gw, d, (0.3,))
        if t >= 4:
            for sx in (-1, 1):
                m.armour(1.0, 0.4, (sx * (gw / 2 + 0.01), 0, 0.6), facing=(sx, 0, 0))
        m.gold_trim(gw, d, gh - 0.02)
        # fan shrouds and grilles on the top
        for fx, fy, r in fans(t):
            m.ring(r + 0.07, r, gh - 0.02, gh + 0.1, (fx, fy - gy, 0), p["dark_steel"])
            m.cyl(r, 0.02, (fx, fy - gy, gh - 0.22), p["black"], vertices=32)
            for k in range(-3, 4):
                o = k * r / 3.5
                L = 2 * math.sqrt(max(0.0, r * r - o * o))
                m.box((0.018, L, 0.018), (fx + o, fy - gy, gh + 0.08), p["steel"], 0.0)
            m.cyl(0.06, 0.03, (fx, fy - gy, gh + 0.09), p["trim"], vertices=16)
        if t >= 6:
            m.crystals((gw / 2 - 0.15, -d / 2 + 0.15, gh), count=3, size=0.26, seed=31)
            m.crystals((-gw / 2 + 0.15, -d / 2 + 0.15, gh), count=3, size=0.26, seed=32)
    # the fans, turning one blade spacing per loop
    m.anim("fans", "color", FRAMES)
    groups = m.fan_frames = m.frame_groups("fans")
    for f, g in enumerate(groups):
        for fx, fy, r in fans(t):
            hub = m.empty("hub", g, location=(fx, fy, gh - 0.1))
            hub.rotation_euler = (0, 0, -2 * math.pi * f / (FRAMES * BLADES))
            with m.under(hub):
                m.cyl(0.08, 0.1, (0, 0, 0), p["dark_steel"], vertices=16)
                for k in range(BLADES):
                    a = 2 * math.pi * k / BLADES
                    m.box((r * 0.82, 0.12 * r / 0.58 + 0.04, 0.012), (math.cos(a) * r * 0.46, math.sin(a) * r * 0.46, 0),
                          p["paint"] if k == 0 else p["steel"], 0.005, rotation=(0.45, 0, a))
    m.point("smoke", (0, 1.9, AXIS_Z + 0.4))


def render(stage, m):
    every = stage.meshes()
    frames = m.fan_frames
    moving = {o for g in frames for o in parts.objects(g)}
    static = [o for o in every if o not in moving]

    def extra(d, index):
        return [{"name": f"fans-{d}", "views": list(range(FRAMES)), "passes": ["color"],
                 "visible": lambda f: parts.objects(frames[f]), "holdout": lambda f: static}]
    casting = static + parts.objects(frames[0])
    meta = parts.render_parts(stage, parts.building_parts(stage, lambda: static, (0, 1), extra, lambda: casting))
    meta["points"] = {}
    for index in (0, 1):
        parts.turn(stage, index)
        meta["points"][parts.DIRECTIONS[index]] = {n: parts.screen(stage, tuple(v)) for n, v in m.points.items()}
    parts.turn(stage, 0)
    return meta


def preview(d):
    return [(f"shadow-{d}", "shadow", 0, "shadow"), (f"body-{d}", "color", 0, "normal"),
            (f"fans-{d}", "color", 0, "normal"), (f"body-{d}", "glow", 0, "add")]


FAMILY = {"key": "steam-turbine", "build": build, "render": render, "icon_view": (-30, 45), "preview": preview,
          "preview_directions": ("north", "east")}
