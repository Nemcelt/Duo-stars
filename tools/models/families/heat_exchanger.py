"""Heat exchanger (3x2, 4 directions), after the base game's: the boiler's
sister, a riveted block with a great arched grate on its front whose bars glow
red with the heat, and a tall pipe at the back left. The heat line (the heat
pipe's trough and glowing tube) runs in under the grate; water enters at both
ends, steam leaves at the back. Two gauge columns beside the grate show the
water boiling (glowing bubbles rise in them while it works).

Tiers: 1 steel and amber; 2 bronze arch and straps; 3 sight ports and blue
lamps; 4 titanium armour on the ends and fins on the tall pipe; 5 gold trims
and violet conduits; 6 cryonite crystals and a cyan core on the block.

Sheets per direction: body (colour, glow), shadow, fire (the bubbles, glow),
heat (the hot parts' glow, by temperature); and the heat pipe covers (an
ending stub outside the connection) per direction: covers, covers-heat.
"""

import math

from families import boiler as parts
from families import heat_pipe

FRAMES = 16
FW, Y0, Y1, FH = 2.5, -0.78, 0.45, 1.12  # the block
GAUGES = (-0.88, 0.88)


def build(m):
    p, t = m.p, m.tier
    m.plinth(2.9, 1.9)
    hot = m.empty("hot")
    m.hot = hot
    glass = []
    fd, cy = Y1 - Y0, (Y0 + Y1) / 2
    box = m.empty("block", location=(0, cy, 0))
    with m.under(box):  # the kit's block helpers work around the origin
        fy = -fd / 2
        m.box((FW, fd - 0.16, FH - 0.14), (0, 0.08, 0.14 + (FH - 0.14) / 2), p["frame"], 0.05)
        for sx in (-1, 1):  # painted cheeks either side of the grate
            m.box((0.62, 0.2, FH - 0.14), (sx * (FW / 2 - 0.31), fy + 0.1, 0.14 + (FH - 0.14) / 2), p["paint"], 0.04)
            m.box((0.04, fd - 0.3, FH - 0.44), (sx * (FW / 2 + 0.01), 0, 0.66), p["paint"], 0.012)
        m.box((FW + 0.05, fd + 0.05, 0.08), (0, 0, FH), p["dark_steel"], 0.025)
        m.rivets((-FW / 2 + 0.12, fy - 0.005, FH - 0.1), (-0.72, fy - 0.005, FH - 0.1), 4, (0, -1, 0), p["steel"])
        m.rivets((0.72, fy - 0.005, FH - 0.1), (FW / 2 - 0.12, fy - 0.005, FH - 0.1), 4, (0, -1, 0), p["steel"])
        # the grate: a dark recess in an arched frame, hot bars standing in it
        # a dark red back wall, so the grate reads as the hot one even when cold (and in the icon)
        red = parts.kit().H["material"]("hx_red", (0.5, 0.035, 0.02), 0.0, 0.6, noise=0.2)
        m.box((1.2, 0.03, 0.72), (0, fy + 0.15, 0.7), red, 0.0)
        arch = [(-0.6, fy + 0.02, 0.38), (-0.6, fy + 0.02, 0.76)] + \
               [(-0.6 * math.cos(a), fy + 0.02, 0.76 + 0.28 * math.sin(a)) for a in [math.pi * k / 10 for k in range(1, 10)]] + \
               [(0.6, fy + 0.02, 0.76), (0.6, fy + 0.02, 0.38)]
        m.pipe_path(arch, 0.055, p["gold"] if t >= 5 else p["trim"] if t >= 2 else p["dark_steel"])
        m.box((1.3, 0.14, 0.07), (0, fy + 0.04, 0.37), p["dark_steel"], 0.015)
        m.corner_brackets(FW, fd, 0.15, FH)
        m.straps(FW, fd, (0.24,))
        m.gold_trim(FW, fd, FH - 0.05)
        if t >= 4:
            for sx in (-1, 1):
                m.armour(0.7, 0.4, (sx * (FW / 2 + 0.02), 0.05, 0.66), facing=(sx, 0, 0))
        m.status_lights([(sx * 0.66, fy - 0.01, 0.28) for sx in (-1, 1)], r=0.035)
    with m.under(hot):
        for k in range(5):
            x = -0.4 + 0.2 * k
            top = 0.76 + 0.24 * math.sqrt(1 - (x / 0.6) ** 2)
            m.box((0.11, 0.07, top - 0.44), (x, Y0 + 0.06, (top + 0.44) / 2), parts.hot_material(m), 0.03)
    # twin coil housings on the top, hot rings showing between their plates
    for sx in (-1, 1):
        x, y = sx * 0.55, 0.0
        m.cyl(0.3, 0.1, (x, y, FH + 0.08), p["dark_steel"], vertices=36)
        with m.under(hot):
            m.cyl(0.24, 0.05, (x, y, FH + 0.155), parts.hot_material(m), vertices=36)
        m.cyl(0.29, 0.1, (x, y, FH + 0.23), p["paint"], vertices=36)
        m.sphere(0.27, (x, y, FH + 0.28), p["frame"], scale=(1, 1, 0.4))
        if t >= 2:
            m.torus(0.295, 0.018, (x, y, FH + 0.23), p["trim"])
        if t >= 5:
            m.conduits([[(x, y - 0.3, FH + 0.05), (x, y - 0.31, FH + 0.24)]], r=0.024)
    # water inlets at both ends (model (+-1, -0.5), facing +-x)
    for sx in (-1, 1):
        m.rod((sx * 1.2, -0.5, 0.36), (sx * 1.47, -0.5, 0.36), 0.12, p["pipe"])
        m.cyl(0.17, 0.06, (sx * 1.4, -0.5, 0.36), p["frame"], axis="x")
    # steam manifold and outlet (model (0, +0.5), facing north)
    mz = FH + 0.42
    m.rod((-0.55, 0.0, mz), (0.55, 0.0, mz), 0.07, p["pipe"])
    m.pipe_path([(0, 0.0, mz), (0, 0.66, mz), (0, 0.66, 0.4), (0, 0.97, 0.4)], 0.1, p["pipe"])
    m.cyl(0.12, 0.14, (0, 0.0, mz), p["frame"], axis="x")
    m.cyl(0.16, 0.06, (0, 0.92, 0.4), p["frame"], axis="y")
    # the tall pipe, back left
    px, py = -1.08, 0.3
    m.cyl(0.2, 0.12, (px, py, FH + 0.08), p["dark_steel"], vertices=24)
    m.cyl(0.14, 1.1, (px, py, FH + 0.6), p["steel"], vertices=24)
    m.cyl(0.19, 0.12, (px, py, FH + 1.14), p["dark_steel"], vertices=24)
    m.cyl(0.12, 0.02, (px, py, FH + 1.21), p["black"], vertices=24)
    if t >= 2:
        m.torus(0.145, 0.02, (px, py, FH + 0.5), p["trim"])
    if t >= 4:
        for k in range(4):
            m.cyl(0.19, 0.025, (px, py, FH + 0.68 + 0.09 * k), p["titanium"], vertices=24)
    # the heat line enters from the edge (model (0, -0.5), facing south), under the grate
    with m.under(m.empty("inlet", location=(0, -1.0, 0))):
        heat_pipe.run(m, (0, 1), 0.0, 0.2, hot)
    if t >= 6:
        m.core((0, -0.3, FH + 0.16), r=0.11)
        m.crystals((0.95, 0.25, FH + 0.04), count=3, size=0.24, seed=21)
    # gauge columns on the cheeks, glass with bubbles in it
    gy = Y0 - 0.05
    for gx in GAUGES:
        for z in (0.36, 0.98):
            m.cyl(0.075, 0.06, (gx, gy, z), p["dark_steel"], vertices=16)
        glass.append(m.cyl(0.055, 0.56, (gx, gy, 0.67), p["glass"], vertices=16))
        for sx in (-1, 1):
            m.rod((gx + sx * 0.06, gy - 0.04, 0.38), (gx + sx * 0.06, gy - 0.04, 0.96), 0.012, p["steel"])
        if t >= 3:
            m.sight_port((gx * 1.23, Y0 - 0.01, 0.8), r=0.06)
    m.glass = glass
    # bubbles
    m.anim("fire", "glow", FRAMES)
    groups = m.bubbles = m.frame_groups("fire")
    steam = parts.kit().emitter("pw_steam", (0.75, 0.92, 1.0), 4.0)
    for f, g in enumerate(groups):
        with m.under(g):
            for i, gx in enumerate(GAUGES):
                for k in range(4):
                    u = ((f / FRAMES) + k / 4 + i * 0.13) % 1.0
                    z = 0.41 + 0.5 * u
                    r = 0.018 + 0.018 * u
                    m.sphere(r, (gx + 0.012 * math.sin(7 * u + k), gy, z), steam)
                m.cyl(0.04, 0.48, (gx, gy, 0.64), parts.kit().emitter("pw_water", (0.1, 0.35, 0.6), 0.8), vertices=12)


def covers(m):
    """Heat pipe covers: per absolute direction, a stub in the tile beyond the connection."""
    out = {}
    for d, arm in (("north", heat_pipe.S), ("east", heat_pipe.W), ("south", heat_pipe.N), ("west", heat_pipe.E)):
        g = m.empty(f"cover-{d}", location=(0, 0, 0))
        hot = m.empty(f"cover-hot-{d}", g)
        with m.under(g):
            heat_pipe.run(m, arm, 0.14, 0.5, hot)
            with m.under(m.empty("cap", g, location=(arm[0] * 0.12, arm[1] * 0.12, 0))):
                m.box((0.3, 0.3, 0.3), (0, 0, 0.15), m.p["frame"], 0.02)
                m.box((0.2, 0.2, 0.03), (0, 0, 0.31), m.p["paint"], 0.006)
        out[d] = (g, hot)
    return out


def render(stage, m):
    every = stage.meshes()
    bubbles = m.bubbles
    floating = {o for g in bubbles for o in parts.objects(g)}
    static = [o for o in every if o not in floating]
    hot = parts.objects(m.hot)
    glass = set(m.glass)

    def extra(d, index):
        return [{"name": f"fire-{d}", "views": list(range(FRAMES)), "passes": ["glow"],
                 "visible": lambda f: parts.objects(bubbles[f]), "holdout": lambda f: [o for o in static if o not in glass]},
                {"name": f"heat-{d}", "passes": ["glow"], "visible": lambda v: hot,
                 "holdout": lambda v: [o for o in static if o not in set(hot)]}]
    meta = parts.render_parts(stage, parts.building_parts(stage, lambda: static, range(4), extra))
    # the covers, built after the exchanger (and out of its sheets), straight from above at the origin
    parts.turn(stage, 0)
    cover = covers(m)
    for d, (g, h) in cover.items():
        meta = parts.render_parts(stage, [
            {"name": f"cover-{d}", "passes": ["color"], "visible": lambda v, g=g: parts.objects(g),
             "frame": heat_pipe.FRAME},
            {"name": f"cover-heat-{d}", "passes": ["glow"], "visible": lambda v, h=h: parts.objects(h),
             "holdout": lambda v, g=g, h=h: [o for o in parts.objects(g) if o not in set(parts.objects(h))],
             "frame": heat_pipe.FRAME}], meta)
    return meta


def preview(d):
    return [(f"shadow-{d}", "shadow", 0, "shadow"), (f"body-{d}", "color", 0, "normal"),
            (f"body-{d}", "glow", 0, "add"), (f"heat-{d}", "glow", 0, "add"), (f"fire-{d}", "glow", 5, "add")]


FAMILY = {"key": "heat-exchanger", "build": build, "render": render, "icon_view": (-20, 45), "preview": preview,
          "preview_directions": parts.DIRECTIONS}
