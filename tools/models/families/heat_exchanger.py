"""Heat exchanger (3x2, 4 directions), after the base game's: a round drum lying
across its frame, two windows in its back where the heat serpentines run, the
twin heat tubes arching over it from the connection, a steam dome behind.
Look A of tmp/maquette-chaleur.html, chosen by the owner (2026-12-31): the
windows are on the top, so the machine is seen working from every side. While
it works, bubbles rise in the windows, bright pulses run along the serpentines
and the Duo stripes light up; the tubes glow with the temperature.

Tiers: 1 steel and amber; 2 bronze bolts on the drum rings; 3 blue lamps on
the feet; 4 titanium bands round the drum ends; 5 gold rims and violet
conduits; 6 cryonite crystals and a cyan core on the dome.

Sheets per direction: body (colour), lights (glow of the lamps and stripes, at
work), shadow, fire (bubbles and pulses, glow), heat (the hot parts' glow, by
temperature); and the heat pipe covers (an ending outside the connection) per
direction: covers, covers-heat.
"""

import math

from mathutils import Vector

from families import boiler as parts
from families import heat_pipe, kit, shapes

FRAMES = 16
R, C = 0.57, (0.05, 0.64)  # the drum: radius, axis (y, z)
WINDOW = (34, 146, 0.26, 0.81)  # angles over the drum, places along it


def well():
    """The dark red bottom of the windows, glowing a little with the heat."""
    return kit.H["material"]("hx_well", (0.09, 0.022, 0.016), 0.1, 0.45, noise=0.3, glow=(1.0, 0.16, 0.03),
                             cold=(0.09, 0.022, 0.016), even=0.1)


def serpentine(sx, runs=4):
    """Runs along the arc of a window, joined at alternating ends."""
    a0, a1, x0, x1 = WINDOW[0] + 9, WINDOW[1] - 9, WINDOW[2] + 0.07, WINDOW[3] - 0.07
    points = []
    for k in range(runs):
        x = sx * (x0 + (x1 - x0) * k / (runs - 1))
        arc = [shapes.around("x", C, R + 0.035, a0 + (a1 - a0) * j / 12, x) for j in range(13)]
        points += arc if k % 2 == 0 else arc[::-1]
    return points


def drum(m, sx):
    """One end of the drum: cap, rings, window and its serpentine."""
    p, t = m.p, m.tier
    centre = lambda x: (sx * x, C[0], C[1])
    shapes.turned(m, "x", sx, [(R, 0), (R - 0.015, 0.1), (R - 0.08, 0.19), (R - 0.2, 0.26), (0.18, 0.3), (0, 0.31)],
                  centre(0.86), p["paint"])
    m.cyl(0.15, 0.07, centre(1.18), p["dark_steel"], axis="x", vertices=28)
    m.cyl(0.09, 0.05, centre(1.225), p["trim"], axis="x", vertices=6)
    for x, r in ((0.87, R + 0.055), (0.2, R + 0.045)):
        m.cyl(r, 0.075, centre(x), p["dark_steel"], axis="x", vertices=56, bevel=0.012)
        shapes.ring_bolts(m, "x", r - 0.004, sx * x, C, 18, p["trim"], 0.024, -20, 200)
    if t >= 4:
        m.cyl(R + 0.022, 0.05, centre(0.955), p["titanium"], axis="x", vertices=56, bevel=0.008)
    if t >= 5:
        for x in (0.825, 0.245):
            m.cyl(R + 0.05, 0.022, centre(x), p["gold"], axis="x", vertices=56, bevel=0.005)
    a0, a1, x0, x1 = WINDOW
    m.wells.append(shapes.sector("x", R - 0.01, R + 0.012, a0, a1, sx * x0, sx * x1, C, well()))
    for a in (a0, a1):
        shapes.sector("x", R, R + 0.05, a - 3, a + 3, sx * x0, sx * x1, C, p["paint"], n=2, bevel=0.008)
    path = serpentine(sx)
    with m.under(m.hot):
        shapes.sweep(path, 0.036, parts.hot_material(m))
    m.serpentines.append(path)


def steam_port(m):
    """The steam outlet at the back (model (0, +0.5), facing north), under its dome."""
    p = m.p
    m.cyl(0.24, 0.2, (0, 0.52, 0.86), p["frame"], vertices=36)
    m.sphere(0.24, (0, 0.52, 0.96), p["paint"], scale=(1, 1, 0.55))
    m.cyl(0.27, 0.05, (0, 0.52, 0.8), p["dark_steel"], vertices=36)
    m.cyl(0.2, 0.55, (0, 0.52, 0.55), shapes.iron(), vertices=36)
    shapes.pipe_end(m, (0, 0.5), (0, 1.0))


def build(m):
    p, t = m.p, m.tier
    m.hot, m.wells, m.serpentines = m.empty("hot"), [], []
    m.box((2.5, 1.5, 0.07), (0, 0.02, 0.035), shapes.soot(), 0.02)
    for x in (-0.62, 0.62):  # feet
        m.box((0.2, 1.24, 0.34), (x, 0.05, 0.2), p["dark_steel"], 0.03)
    m.status_lights([(sx * 0.62, -0.575, 0.27) for sx in (-1, 1)], 0.035)
    shapes.turned(m, "x", 1, [(R, -0.88), (R, 0.88)], (0, *C), p["frame"])
    for sx in (-1, 1):
        drum(m, sx)
        parts.water_port(m, sx)
    # the heat line: the pipe's own tubes from the edge, then arching over the drum
    with m.under(m.hot):
        for x in (-heat_pipe.GAP, heat_pipe.GAP):
            line = [(x, -1.0, heat_pipe.TZ), (x, -0.8, heat_pipe.TZ), (x, -0.68, 0.22)]
            line += [shapes.around("x", C, R + 0.11, a, x) for a in range(196, 84, -8)]
            shapes.sweep(line, heat_pipe.TR, parts.hot_material(m), joined=True)["fit_free"] = True  # meets the pipe on the edge
    for a in (190, 152):
        shapes.sector("x", R + 0.03, R + 0.2, a - 4, a + 4, -0.17, 0.17, C, p["dark_steel"], n=2, bevel=0.012)
    top = C[1] + R + 0.08
    m.box((0.4, 0.34, 0.2), (0, C[0] + 0.12, top), p["dark_steel"], 0.04)
    shapes.stripes(m, (0, C[0] + 0.12, top + 0.11), 0.26)
    steam_port(m)
    # feed pump, back left; relief valve, back right
    m.cyl(0.19, 0.5, (-1.12, 0.52, 0.3), p["frame"], vertices=30)
    m.cyl(0.21, 0.06, (-1.12, 0.52, 0.5), p["dark_steel"], vertices=30)
    m.sphere(0.17, (-1.12, 0.52, 0.55), p["paint"], scale=(1, 1, 0.6))
    m.pipe_path([(-1.12, 0.52, 0.66), (-1.12, 0.52, 0.86), (-0.95, 0.42, 0.98), (-0.87, 0.36, 1.0)], 0.045, p["bronze"])
    m.pipe_path([(1.12, 0.5, 0.1), (1.12, 0.5, 0.75), (0.9, 0.42, 0.95)], 0.05, p["bronze"])
    m.torus(0.1, 0.018, (1.12, 0.5, 0.92), p["paint"])
    m.cyl(0.02, 0.2, (1.12, 0.5, 0.84), p["steel"], vertices=10)
    for sx in (-1, 1):
        m.conduits([[shapes.around("x", C, R + 0.03, a, sx * 1.0) for a in range(20, 165, 12)]], r=0.024)
    if t >= 6:
        m.core((0, 0.52, 1.17), r=0.09)
        m.crystals((1.12, 0.66, 0.1), 3, 0.3, 5)
        m.crystals((-0.8, 0.66, 0.1), 3, 0.24, 6)
    # at work
    m.anim("fire", "glow", FRAMES)
    m.fire = m.frame_groups("fire")
    for f, g in enumerate(m.fire):
        with m.under(g):
            work(m, f / FRAMES)


def work(m, phase):
    """Bubbles rising to the top of the windows, pulses along the serpentines."""
    bubble = kit.emitter("hx_bubble", (0.55, 0.9, 1.0), 0.35)
    spark = kit.emitter("hx_spark", (1.0, 0.8, 0.5), 0.6)
    for sx in (-1, 1):
        for column in range(3):
            x = sx * (0.33 + 0.137 * (column + 0.5))
            for k in range(3):
                u = ((phase + k) / 3 + 0.11 * column) % 1
                for a in (44 + 44 * u, 136 - 44 * u):
                    shapes.dot(0.018 + 0.017 * u, shapes.around("x", C, R + 0.03, a, x), bubble)
    for path in m.serpentines:
        points = [Vector(q) for q in path]
        reach = [0.0]
        for a, b in zip(points, points[1:]):
            reach.append(reach[-1] + (b - a).length)
        for k in range(3):
            for tail in range(5):
                s = ((phase + k) / 3 * reach[-1] - tail * 0.05) % reach[-1]
                i = min(max(j for j, length in enumerate(reach) if length <= s), len(points) - 2)
                q = points[i].lerp(points[i + 1], (s - reach[i]) / max(1e-6, reach[i + 1] - reach[i]))
                shapes.dot(0.04 - 0.004 * tail, tuple(q), spark)


def covers(m):
    """Heat pipe covers: per absolute direction, an ending in the tile beyond the connection."""
    out = {}
    for d, arm in (("north", heat_pipe.S), ("east", heat_pipe.W), ("south", heat_pipe.N), ("west", heat_pipe.E)):
        g = m.empty(f"cover-{d}")
        hot = m.empty(f"cover-hot-{d}", g)
        with m.under(g):
            heat_pipe.variant(m, "ending", (arm,), 0, hot)
        out[d] = (g, hot)
    return out


def render(stage, m):
    stage.still = True
    floating = {o for g in m.fire for o in parts.objects(g)}
    static = [o for o in stage.meshes() if o not in floating]
    hot = parts.objects(m.hot) + m.wells
    cold = [o for o in static if o not in set(hot)]

    def of(index):
        d = parts.DIRECTIONS[index]
        out = [{"name": f"body-{d}", "passes": ["color"], "visible": lambda v: static},
               {"name": f"lights-{d}", "passes": ["glow"], "visible": lambda v: cold, "holdout": lambda v: hot},
               {"name": f"shadow-{d}", "passes": ["shadow"], "visible": lambda v: static},
               {"name": f"fire-{d}", "views": list(range(FRAMES)), "passes": ["glow"],
                "visible": lambda f: parts.objects(m.fire[f]), "holdout": lambda f: static},
               {"name": f"heat-{d}", "passes": ["glow"], "visible": lambda v: hot, "holdout": lambda v: cold}]
        for part in out:
            part["pose"] = lambda v: parts.turn(stage, index)
        return out
    meta = parts.render_parts(stage, [part for index in range(4) for part in of(index)])
    # the covers, built after the exchanger (and out of its sheets), straight from above at the origin
    parts.turn(stage, 0)
    for d, (g, h) in covers(m).items():
        lit = parts.objects(h)
        whole = parts.objects(g)
        rest = [o for o in whole if o not in set(lit)]
        meta = parts.render_parts(stage, [
            {"name": f"cover-{d}", "passes": ["color"], "visible": lambda v: whole, "frame": heat_pipe.FRAME},
            {"name": f"cover-heat-{d}", "passes": ["glow"], "visible": lambda v: lit, "holdout": lambda v: rest,
             "frame": heat_pipe.FRAME}], meta)
    return meta


def preview(d):
    return [(f"shadow-{d}", "shadow", 0, "shadow"), (f"body-{d}", "color", 0, "normal"),
            (f"lights-{d}", "glow", 0, "add"), (f"heat-{d}", "glow", 0, "add"), (f"fire-{d}", "glow", 5, "add")]


FAMILY = {"key": "heat-exchanger", "build": build, "render": render, "icon_view": (-20, 45), "preview": preview,
          "preview_directions": parts.DIRECTIONS}
