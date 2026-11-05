"""Fusion generator (3x5, 4 directions): a long magnetic converter channel
lying on a steel bed, its tube ringed by tier-painted coils; between them,
slits show the plasma racing through it, a wave of magenta light running
from the intake to the exchanger while it works. The plasma enters at the
front through an intake manifold (two sockets, the two plasma inputs), the
hot coolant leaves at the back through a finned exchanger and two nozzles;
pass-through collars on the sides and back feed the next generator.

Tiers: 1 only (no line); the tier equipment follows m.tier.

Sheets (own render, boiler.render_parts), per direction d:
  body-<d>     colour and glow (lamps)
  shadow-<d>
  pulse-<d>    glow, PULSE frames: the plasma wave (the working light)
  input1-<d>, input2-<d>  colour and glow: a coupling on a connected plasma input
"""

import math

from families import boiler as parts
from families import chemical_plant as plant
from families import kit

PULSE = 12
AXIS_Z = 0.95
TUBE_R = 0.62
Y0, Y1 = -1.45, 1.25  # the channel, model y (front to back)
# plasma inputs (game tiles, they face south) and coolant outputs (face north)
INPUTS = [(-1, 2), (1, 2)]
OUTPUTS = [((-1, -2), "north"), ((1, -2), "north")]
LEVELS = 6


def plasma(level):
    k = level / (LEVELS - 1)
    glow = (1.0 * (0.25 + 0.75 * k), 0.25 * (0.25 + 0.75 * k), 0.7 * (0.25 + 0.75 * k))
    return kit.H["material"](f"fu_plasma_{level}", (0.35, 0.08, 0.25), 0.0, 0.2, glow=glow, cold=(0.3, 0.1, 0.25))


def build_body(m):
    p, t = m.p, m.tier
    coil = kit.H["material"]("fu_coil", (0.75, 0.42, 0.22), 1.0, 0.35, noise=0.1)
    # the bed
    m.box((2.76, 4.76, 0.14), (0, 0, 0.07), p["dark_steel"], 0.03)
    if t >= 2:
        m.box((2.8, 4.8, 0.035), (0, 0, 0.13), p["trim"], 0.01)
    m.box((2.3, 4.4, 0.2), (0, 0, 0.24), p["frame"], 0.03)
    for sy in (-1, 1):  # hazard ends
        m.box((2.0, 0.04, 0.08), (0, sy * 2.2, 0.24), p["hazard"], 0.005)
    # cradles and the channel
    for y in (Y0 + 0.35, 0.0, Y1 - 0.35):
        m.box((1.6, 0.22, AXIS_Z - 0.3), (0, y, 0.34 + (AXIS_Z - 0.3) / 2 - 0.05), p["paint_dark"], 0.02)
    m.cyl(TUBE_R, Y1 - Y0, (0, (Y0 + Y1) / 2, AXIS_Z), p["dark_steel"], axis="y", vertices=48)
    rings = 9
    m.slits = []
    for k in range(rings):
        y = Y0 + 0.15 + k * (Y1 - Y0 - 0.3) / (rings - 1)
        m.cyl(TUBE_R + 0.1, 0.13, (0, y, AXIS_Z), p["paint"], axis="y", vertices=48)
        m.cyl(TUBE_R + 0.12, 0.04, (0, y, AXIS_Z), coil, axis="y", vertices=48)
        if k < rings - 1:
            m.slits.append(y + (Y1 - Y0 - 0.3) / (rings - 1) / 2)
    for y in m.slits:  # unlit slits (their light is the pulse part)
        for a in (math.pi / 2 - 0.5, math.pi / 2, math.pi / 2 + 0.5, -0.2, math.pi + 0.2):
            m.box((0.1, 0.12, 0.03), ((TUBE_R + 0.005) * math.cos(a), y, AXIS_Z + (TUBE_R + 0.005) * math.sin(a)),
                  plasma(0), 0.005, rotation=(0, -a + math.pi / 2, 0))
    # the intake manifold at the front, two sockets over the plasma inputs
    fy = -1.75
    m.box((2.3, 0.6, 0.8), (0, fy, 0.34 + 0.4), p["frame"], 0.04)
    m.box((2.34, 0.64, 0.06), (0, fy, 1.16), p["paint"], 0.015)
    for gx, gy in INPUTS:
        x = gx
        m.cyl(0.24, 0.12, (x, -gy - 0.1, 0.55), p["dark_steel"], axis="y", vertices=28)
        m.cyl(0.14, 0.13, (x, -gy - 0.11, 0.55), plasma(0), axis="y", vertices=24)
        m.box((0.5, 0.14, 0.12), (x, -gy - 0.1, 0.22), p["dark_steel"], 0.01)
    for sx in (-1, 1):  # hatches and bolts on the manifold's top, ribs on its front
        m.box((0.7, 0.4, 0.03), (sx * 0.55, fy, 1.2), p["dark_steel"], 0.01)
        m.box((0.08, 0.05, 0.04), (sx * 0.55 + 0.25, fy - 0.12, 1.22), p["steel"], 0.006)
        for k in range(4):
            m.sphere(0.02, (sx * 0.55 + (k % 2 - 0.5) * 0.62, fy + (k // 2 - 0.5) * 0.32, 1.215), p["steel"])
    for k in range(6):
        m.box((0.03, 0.04, 0.5), (-0.62 + k * 0.25, fy - 0.31, 0.78), p["dark_steel"], 0.004)
    m.pipe_path([(-1, fy, 0.9), (0, fy, 1.0), (0, Y0 + 0.05, AXIS_Z)], 0.12, p["pipe"])
    m.pipe_path([(1, fy, 0.9), (0, fy, 1.0)], 0.12, p["pipe"])
    m.status_lights([(-0.35, fy - 0.31, 1.0), (0.35, fy - 0.31, 1.0), (0, fy - 0.31, 1.0)], r=0.035)
    # the exchanger at the back, a radiator, the coolant nozzles
    by = 1.6
    m.box((2.3, 0.75, 1.05), (0, by, 0.34 + 0.52), p["paint"], 0.04)
    m.box((2.34, 0.79, 0.06), (0, by, 1.42), p["dark_steel"], 0.015)
    for k in range(11):
        m.box((0.025, 0.66, 0.5), (-1.0 + k * 0.2, by, 1.7), p["frame"], 0.004)
    m.box((2.2, 0.7, 0.05), (0, by, 1.95), p["dark_steel"], 0.01)
    for sx in (-1, 1):  # exchanger side fins and a gauge
        for k in range(6):
            m.box((0.04, 0.6, 0.06), (sx * 1.16, by, 0.5 + k * 0.13), p["frame"], 0.004)
    m.cyl(0.1, 0.04, (0.6, by - 0.385, 1.15), p["dark_steel"], axis="y", vertices=20)
    m.cyl(0.08, 0.045, (0.6, by - 0.39, 1.15), p["white"], axis="y", vertices=20)
    m.box((2.3, 0.05, 0.05), (0, by - 0.38, 0.45), p["hazard"], 0.004)
    m.cyl(TUBE_R + 0.05, 0.2, (0, Y1 + 0.05, AXIS_Z), p["frame"], axis="y", vertices=48)
    for tile, side in OUTPUTS:
        inner = plant.nozzle(m, tile, side)
        m.pipe_path([tuple(inner), (inner.x, inner.y - 0.3, plant.NOZZLE_Z)], 0.1, p["pipe"])
    # pass-through collars: back middle and the four side tiles
    m.cyl(0.18, 0.2, (0, 2.38, 0.55), p["dark_steel"], axis="y", vertices=24)
    for gx, gy in ((-1, 0), (1, 0), (-1, -1), (1, -1)):
        m.cyl(0.16, 0.12, (gx * 1.33, -gy, 0.5), p["dark_steel"], axis="x", vertices=24)
        m.cyl(0.1, 0.13, (gx * 1.34, -gy, 0.5), plasma(0), axis="x", vertices=20)
    # tier equipment
    if t >= 2:
        for sx in (-1, 1):
            m.rivets((sx * 1.16, -1.5, 0.3), (sx * 1.16, 1.5, 0.3), 10, (sx, 0, 0))
    if t >= 3:
        m.sight_port((0.6, fy - 0.31, 0.65), r=0.08)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.6, 0.6, (sx * 1.16, by, 0.86), facing=(sx, 0, 0))
    if t >= 5:
        m.conduits([[(sx * 0.5, Y0, AXIS_Z + 0.45), (sx * 0.5, Y1, AXIS_Z + 0.45)] for sx in (-1, 1)], r=0.025)
    if t >= 6:
        m.core((0, by, 2.25), r=0.13)
        m.crystals((-0.8, fy, 1.2), count=3, size=0.22, seed=120)


def build_input(m, i):
    """The coupling on plasma input i (drawn when connected): a collar out to the edge."""
    p = m.p
    gx, gy = INPUTS[i]
    x, y0 = gx, -gy  # tile centre (model), the edge is at y0 - 0.5
    m.cyl(0.25, 0.34, (x, y0 - 0.33, 0.55), p["pipe"], axis="y", vertices=32)
    m.cyl(0.3, 0.07, (x, y0 - 0.45, 0.55), p["frame"], axis="y", vertices=32)
    m.cyl(0.28, 0.06, (x, y0 - 0.22, 0.55), p["trim"] if m.tier >= 2 else p["steel"], axis="y", vertices=32)
    m.box((0.56, 0.34, 0.1), (x, y0 - 0.33, 0.2), p["dark_steel"], 0.01)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.sphere(0.02, (x + 0.27 * math.cos(a), y0 - 0.49, 0.55 + 0.27 * math.sin(a)), p["steel"])


def build(m):
    m.body = m.empty("body")
    with m.under(m.body):
        build_body(m)
    m.inputs = []
    for i in range(len(INPUTS)):
        g = m.empty(f"input{i + 1}")
        with m.under(g):
            build_input(m, i)
        m.inputs.append(g)
    # the plasma wave: lit slits, brightest where the wave is
    m.anim("pulse", "glow", PULSE)
    m.pulse = m.frame_groups("pulse")
    n = len(m.slits)
    for f, g in enumerate(m.pulse):
        with m.under(g):
            for j, y in enumerate(m.slits):
                w = (j / n - f / PULSE) % 1
                level = max(0, round((LEVELS - 1) * (1 - w) ** 2))
                for a in (math.pi / 2 - 0.5, math.pi / 2, math.pi / 2 + 0.5, -0.2, math.pi + 0.2):
                    m.box((0.1, 0.12, 0.03), ((TUBE_R + 0.012) * math.cos(a), y,
                                             AXIS_Z + (TUBE_R + 0.012) * math.sin(a)), plasma(level), 0.005,
                          rotation=(0, -a + math.pi / 2, 0))
            for gx, gy in INPUTS:
                m.cyl(0.14, 0.13, (gx, -gy - 0.14, 0.55), plasma(3), axis="y", vertices=24)


def render(stage, m):
    body = parts.objects(m.body)

    def extra(d, index):
        out = [{"name": f"pulse-{d}", "views": list(range(PULSE)), "passes": ["glow"],
                "visible": lambda f: parts.objects(m.pulse[f]), "holdout": lambda f: body, "line_length": 6}]
        for i, g in enumerate(m.inputs):
            out.append({"name": f"input{i + 1}-{d}", "visible": lambda v, g=g: parts.objects(g),
                        "holdout": lambda v: body})
        return out
    plist = parts.building_parts(stage, lambda: body, range(4), extra)
    return parts.render_parts(stage, plist)


def preview(d):
    """Working, both inputs connected."""
    return [(f"shadow-{d}", "shadow", 0, "shadow"), (f"body-{d}", "color", 0, "normal"),
            (f"input1-{d}", "color", 0, "normal"), (f"input2-{d}", "color", 0, "normal"),
            (f"body-{d}", "glow", 0, "add"), (f"pulse-{d}", "glow", 4, "add"),
            (f"input1-{d}", "glow", 0, "add"), (f"input2-{d}", "glow", 0, "add")]


FAMILY = {"key": "fusion-generator", "build": build, "render": render, "tiers": [1], "icon_view": (-30, 42),
          "preview": preview}
