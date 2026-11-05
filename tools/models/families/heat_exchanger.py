"""Heat exchanger (3x2, 4 directions): a shell-and-tube vessel lying on two
saddles. The heat line comes in at the front (the heat pipe's trough and
glowing tube) into a finned hot header; water enters at both ends, steam
leaves from the dome at the back. Two gauge columns beside the header show
the water boiling (glowing bubbles rise in them while it works).

Tiers: 1 steel and amber; 2 bronze straps on the shell and brackets on the
saddles; 3 sight ports and blue lamps; 4 titanium armour on the header and
fins on the dome; 5 gold trims and violet conduits along the shell; 6 cryonite
crystals on the dome and a cyan core over the header.

Sheets per direction: body (colour, glow), shadow, fire (the bubbles, glow),
heat (the hot parts' glow, by temperature); and the heat pipe covers (an
ending stub outside the connection) per direction: covers, covers-heat.
"""

import math

from families import boiler as parts
from families import heat_pipe

FRAMES = 16
SHELL_Y, SHELL_Z, SHELL_R = 0.05, 0.66, 0.46
GAUGES = (-0.48, 0.48)


def build(m):
    p, t = m.p, m.tier
    m.plinth(2.9, 1.9)
    hot = m.empty("hot")
    m.hot = hot
    glass = []
    # saddles
    for sx in (-1, 1):
        x = sx * 0.85
        m.box((0.3, 1.2, 0.36), (x, SHELL_Y, 0.14 + 0.18), p["frame"], 0.03)
        m.box((0.36, 1.24, 0.05), (x, SHELL_Y, 0.16), p["dark_steel"], 0.02)
        if t >= 2:
            for sy in (-1, 1):
                m.box((0.34, 0.05, 0.3), (x, SHELL_Y + sy * 0.6, 0.32), p["trim"], 0.01)
    # the shell, domed ends
    m.cyl(SHELL_R, 2.1, (0, SHELL_Y, SHELL_Z), p["paint"], axis="x", vertices=40)
    for sx in (-1, 1):
        m.sphere(SHELL_R, (sx * 1.05, SHELL_Y, SHELL_Z), p["frame"], scale=(0.45, 1, 1))
        m.cyl(SHELL_R + 0.03, 0.07, (sx * 1.04, SHELL_Y, SHELL_Z), p["dark_steel"], axis="x", vertices=40)
        for k in range(10):  # flange bolts
            a = 2 * math.pi * k / 10
            m.cyl(0.02, 0.09, (sx * 1.04, SHELL_Y + 0.47 * math.cos(a), SHELL_Z + 0.47 * math.sin(a)),
                  p["steel"], axis="x", vertices=8)
    for x in (-0.5, 0.0, 0.5) if t >= 2 else ():
        m.cyl(SHELL_R + 0.012, 0.06, (x, SHELL_Y, SHELL_Z), p["trim"], axis="x", vertices=40)
    if t >= 5:
        for z in (SHELL_Z - 0.2, SHELL_Z + 0.2):
            m.rod((-0.95, SHELL_Y - math.sqrt(SHELL_R ** 2 - (z - SHELL_Z) ** 2) - 0.012, z),
                  (0.95, SHELL_Y - math.sqrt(SHELL_R ** 2 - (z - SHELL_Z) ** 2) - 0.012, z), 0.022, p["conduit"])
    # manhole and nameplate on the front of the shell, lifting lugs on top
    mz = SHELL_Z + 0.22
    my = SHELL_Y - math.sqrt(SHELL_R ** 2 - 0.22 ** 2)
    hatch = m.cyl(0.14, 0.06, (0.75, my, mz), p["frame"], axis="y", vertices=28)
    hatch.rotation_euler = (math.pi / 2 - math.asin(0.22 / SHELL_R), 0, 0)
    m.cyl(0.08, 0.08, (0.75, my - 0.03, mz + 0.01), p["dark_steel"], axis="y", vertices=20).rotation_euler =         hatch.rotation_euler
    m.box((0.3, 0.03, 0.12), (-0.78, SHELL_Y - SHELL_R + 0.03, SHELL_Z + 0.1), p["paint_dark"], 0.006)
    m.box((0.22, 0.032, 0.05), (-0.78, SHELL_Y - SHELL_R + 0.025, SHELL_Z + 0.1), p["steel"], 0.004)
    for x in (-0.65, 0.65):
        m.torus(0.06, 0.018, (x, SHELL_Y, SHELL_Z + SHELL_R + 0.05), p["steel"], rotation=(0, math.pi / 2, 0))
    # water inlets at both ends (model (+-1, -0.5), facing +-x)
    for sx in (-1, 1):
        m.pipe_path([(sx * 1.47, -0.5, 0.36), (sx * 1.2, -0.5, 0.36), (sx * 1.2, SHELL_Y - 0.1, 0.36),
                     (sx * 1.1, SHELL_Y - 0.1, 0.45)], 0.1, p["pipe"])
        m.cyl(0.16, 0.06, (sx * 1.4, -0.5, 0.36), p["frame"], axis="x")
    # steam dome and outlet (model (0, +0.5), facing north)
    m.cyl(0.24, 0.32, (0.0, SHELL_Y + 0.1, SHELL_Z + SHELL_R + 0.08), p["frame"], vertices=32)
    m.sphere(0.24, (0.0, SHELL_Y + 0.1, SHELL_Z + SHELL_R + 0.24), p["frame"], scale=(1, 1, 0.45))
    m.cyl(0.27, 0.05, (0.0, SHELL_Y + 0.1, SHELL_Z + SHELL_R + 0.0), p["dark_steel"], vertices=32)
    m.pipe_path([(0, SHELL_Y + 0.1, SHELL_Z + SHELL_R + 0.25), (0, 0.72, SHELL_Z + SHELL_R + 0.25), (0, 0.72, 0.4),
                 (0, 0.97, 0.4)], 0.1, p["pipe"])
    m.cyl(0.16, 0.06, (0, 0.92, 0.4), p["frame"], axis="y")
    m.cyl(0.07, 0.12, (0.3, SHELL_Y + 0.1, SHELL_Z + SHELL_R + 0.1), p["trim"], vertices=16)  # relief valve
    if t >= 4:
        for k in range(4):
            m.cyl(0.27, 0.02, (0.0, SHELL_Y + 0.1, SHELL_Z + SHELL_R + 0.1 + 0.06 * k), p["titanium"], vertices=32)
    # hot header at the front middle: the heat line enters from the edge (model (0, -0.5), facing south)
    hy = -0.66
    m.box((0.56, 0.4, 0.62), (0, hy, 0.14 + 0.31), p["frame"], 0.03)
    m.box((0.6, 0.44, 0.05), (0, hy, 0.77), p["dark_steel"], 0.015)
    m.box((0.42, 0.04, 0.2), (0, hy - 0.2, 0.62), p["paint_dark"], 0.01)
    with m.under(hot):
        for k in range(5):  # hot fins
            m.box((0.04, 0.3, 0.2), (-0.16 + 0.08 * k, hy + 0.02, 0.88), parts.hot_material(m), 0.006)
    with m.under(m.empty("inlet", location=(0, -1.0, 0))):
        # a trough run from the tile edge to the header, as on the heat pipe
        heat_pipe.run(m, (0, 1), 0.0, 0.16, hot)
    m.status_lights([(0.2, hy - 0.21, 0.4), (-0.2, hy - 0.21, 0.4), (0.0, hy - 0.21, 0.4)], r=0.035)
    if t >= 4:
        m.armour(0.5, 0.26, (0, hy - 0.2, 0.62), facing=(0, -1, 0))
    if t >= 5:
        m.box((0.62, 0.46, 0.03), (0, hy, 0.75), p["gold"], 0.008)
    if t >= 6:
        m.core((0, hy, 1.08), r=0.11)
        m.crystals((0.0, SHELL_Y + 0.1, SHELL_Z + SHELL_R + 0.32), count=3, size=0.24, seed=21)
    # gauge columns, glass with bubbles in it
    for gx in GAUGES:
        gy = SHELL_Y - SHELL_R - 0.06
        m.cyl(0.075, 0.06, (gx, gy, 0.32), p["dark_steel"], vertices=16)
        m.cyl(0.075, 0.06, (gx, gy, 1.0), p["dark_steel"], vertices=16)
        glass.append(m.cyl(0.055, 0.62, (gx, gy, 0.66), p["glass"], vertices=16))
        for sx in (-1, 1):
            m.rod((gx + sx * 0.06, gy - 0.04, 0.34), (gx + sx * 0.06, gy - 0.04, 0.98), 0.012, p["steel"])
        if t >= 3:
            m.sight_port((gx * 2.0, SHELL_Y - SHELL_R + 0.02, SHELL_Z - 0.18), r=0.07)
    m.glass = glass
    # bubbles
    m.anim("fire", "glow", FRAMES)
    groups = m.bubbles = m.frame_groups("fire")
    steam = parts.kit().emitter("pw_steam", (0.75, 0.92, 1.0), 4.0)
    for f, g in enumerate(groups):
        with m.under(g):
            for i, gx in enumerate(GAUGES):
                gy = SHELL_Y - SHELL_R - 0.06
                for k in range(4):
                    u = ((f / FRAMES) + k / 4 + i * 0.13) % 1.0
                    z = 0.38 + 0.56 * u
                    r = 0.018 + 0.018 * u
                    m.sphere(r, (gx + 0.012 * math.sin(7 * u + k), gy, z), steam)
                m.cyl(0.04, 0.5, (gx, gy, 0.62), parts.kit().emitter("pw_water", (0.1, 0.35, 0.6), 0.8), vertices=12)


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
