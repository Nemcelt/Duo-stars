"""Fusion generator (3x5, 4 directions), after the base game's: a fat painted
barrel at the back under a broad white hoop with a louvred spine, tapering
through a finned neck into a cannon-like nozzle with a round plasma eye at the
front. Slits along it show the plasma racing through, a wave of magenta light
running from the front to the barrel while it works. The plasma enters by two
sockets at the front corners, the hot coolant leaves at the back through two
nozzles; collars on the sides and back feed the next generator. The barrel is
half sunk in the bed: any side can be the back, so it stays inside its box.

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
AXIS_Z = 0.2  # the barrel's axis, half sunk in the bed
PORT_Z = 0.36  # the reactor's port height
SLIT_ANGLES = (math.pi / 2 - 0.75, math.pi / 2, math.pi / 2 + 0.75, 0.4, math.pi - 0.4)
# plasma inputs (game tiles, they face south) and coolant outputs (face north)
INPUTS = [(-1, 2), (1, 2)]
OUTPUTS = [((-1, -2), "north"), ((1, -2), "north")]
LEVELS = 6


def plasma(level):
    k = level / (LEVELS - 1)
    glow = (1.0 * (0.25 + 0.75 * k), 0.25 * (0.25 + 0.75 * k), 0.7 * (0.25 + 0.75 * k))
    return kit.H["material"](f"fu_plasma_{level}", (0.35, 0.08, 0.25), 0.0, 0.2, glow=glow, cold=(0.3, 0.1, 0.25))


def radius(y):
    """The machine's outer radius at model y: nozzle, tapered neck, barrel."""
    if y < -0.95:
        return 0.42 + 0.1 * (y + 1.7) / 0.75
    if y < 0.1:
        return 0.52 + 0.33 * (y + 0.95) / 1.05
    return 0.87


def slits(m, group_level):
    for j, y in enumerate(m.slits):
        r = radius(y) + 0.012
        for a in SLIT_ANGLES:
            m.box((0.16, 0.09, 0.04), (r * math.cos(a), y, AXIS_Z + r * math.sin(a)), plasma(group_level(j)), 0.005,
                  rotation=(0, -a + math.pi / 2, 0))


def build_body(m):
    p, t = m.p, m.tier
    coil = kit.H["material"]("fu_coil", (0.75, 0.42, 0.22), 1.0, 0.35, noise=0.1)
    white = kit.H["material"]("fu_white", (0.80, 0.82, 0.82), 0.1, 0.4, noise=0.1)
    # the bed
    m.box((2.76, 4.76, 0.1), (0, 0, 0.05), p["dark_steel"], 0.03)
    m.box((2.3, 4.4, 0.16), (0, 0, 0.16), p["frame"], 0.03)
    for sx in (-1, 1):
        m.box((0.04, 1.6, 0.07), (sx * 1.16, 0.4, 0.17), p["hazard"], 0.005)
    # barrel, neck and nozzle: stacked rings following radius(y)
    m.cyl(0.85, 1.35, (0, 0.8, AXIS_Z), p["paint"], axis="y", vertices=64)
    m.sphere(0.85, (0, 1.45, AXIS_Z), p["frame"], scale=(1, 0.3, 1))
    steps = 7
    for k in range(steps):  # the tapered neck, each ring a step wider
        y = -0.95 + (k + 0.5) * 1.05 / steps
        m.cyl(radius(y) - 0.02, 1.05 / steps - 0.05, (0, y, AXIS_Z), p["paint"], axis="y", vertices=56)
        m.cyl(radius(y) - 0.07, 1.05 / steps, (0, y, AXIS_Z), p["dark_steel"], axis="y", vertices=56)
    for k in range(18):  # fins round the collar between the neck and the barrel
        a = math.pi * (k + 0.5) / 18
        m.box((0.05, 0.24, 0.07), (0.86 * math.cos(a), 0.12, AXIS_Z + 0.86 * math.sin(a)), coil, 0.01,
              rotation=(0, -a + math.pi / 2, 0))
    m.cyl(0.47, 0.8, (0, -1.32, AXIS_Z + 0.04), p["paint"], axis="y", vertices=48)
    for y in (-0.98, -1.35, -1.7):
        m.cyl(0.5, 0.07, (0, y, AXIS_Z + 0.04), p["dark_steel"], axis="y", vertices=48)
    # the eye
    m.cyl(0.36, 0.14, (0, -1.76, AXIS_Z + 0.12), white, axis="y", vertices=40)
    m.cyl(0.27, 0.15, (0, -1.78, AXIS_Z + 0.12), p["dark_steel"], axis="y", vertices=40)
    m.cyl(0.19, 0.16, (0, -1.79, AXIS_Z + 0.12), plasma(0), axis="y", vertices=32)
    # the broad hoop over the barrel, with its orange vents, and the louvred spine
    m.cyl(0.9, 0.42, (0, 0.95, AXIS_Z), white, axis="y", vertices=64)
    for y in (0.72, 1.18):
        m.cyl(0.915, 0.05, (0, y, AXIS_Z), p["dark_steel"], axis="y", vertices=64)
    for a in (0.45, 0.72, 0.99, math.pi - 0.45, math.pi - 0.72, math.pi - 0.99):
        m.box((0.17, 0.26, 0.03), (0.905 * math.cos(a), 0.95, AXIS_Z + 0.905 * math.sin(a)), coil, 0.01,
              rotation=(0, -a + math.pi / 2, 0))
    m.box((0.42, 1.0, 0.14), (0, 0.75, AXIS_Z + 0.88), p["frame"], 0.04)
    for k in range(6):
        m.box((0.34, 0.06, 0.05), (0, 0.4 + k * 0.14, AXIS_Z + 0.96), p["dark_steel"], 0.008, rotation=(0.5, 0, 0))
    m.slits = [-1.52, -1.17, -0.875, -0.725, -0.575, -0.425, -0.275, -0.125, 0.4, 0.58]
    slits(m, lambda j: 0)
    # round vessels and pipes down both flanks
    for sx in (-1, 1):
        for y, r in ((-1.15, 0.17), (-0.55, 0.19), (0.5, 0.14), (1.5, 0.19)):
            x = sx * (1.0 if r < 0.18 else 0.98)
            m.cyl(r + 0.02, 0.1, (x, y, 0.26), p["dark_steel"], vertices=28)
            m.sphere(r, (x, y, 0.3), white if y < -1 or y > 1 else p["frame"], scale=(1, 1, 0.75))
        m.pipe_path([(sx * 0.98, -1.0, 0.3), (sx * 0.98, -0.75, 0.3)], 0.07, p["pipe"])
        m.pipe_path([(sx * 0.98, -0.35, 0.3), (sx * 1.02, 0.0, 0.3), (sx * 1.02, 0.4, 0.3)], 0.06, coil)
        m.pipe_path([(sx * 1.02, 0.65, 0.28), (sx * 1.02, 1.3, 0.28)], 0.06, p["pipe"])
    # plasma sockets at the front corners, lines from them into the nozzle
    for gx, gy in INPUTS:
        x = gx
        m.box((0.56, 0.5, 0.36), (x, -gy + 0.12, 0.28), p["frame"], 0.05)
        m.cyl(0.24, 0.12, (x, -gy - 0.1, PORT_Z), p["dark_steel"], axis="y", vertices=28)
        m.cyl(0.14, 0.13, (x, -gy - 0.11, PORT_Z), plasma(0), axis="y", vertices=24)
        m.pipe_path([(x * 0.85, -gy + 0.3, 0.36), (x * 0.7, -1.4, 0.36), (x * 0.45, -1.3, 0.36)], 0.1, p["pipe"])
    m.status_lights([(-0.3, -2.18, 0.2), (0.3, -2.18, 0.2), (0, -2.18, 0.2)], r=0.035)
    # the exchanger at the back: a low finned block, the coolant nozzles
    m.box((1.5, 0.42, 0.24), (0, 1.92, 0.3), p["paint"], 0.03)
    for k in range(9):
        m.box((0.05, 0.36, 0.05), (-0.64 + k * 0.16, 1.92, 0.43), p["dark_steel"], 0.006)
    for tile, side in OUTPUTS:
        inner = plant.nozzle(m, tile, side)
        m.pipe_path([tuple(inner), (inner.x, inner.y - 0.3, plant.NOZZLE_Z)], 0.1, p["pipe"])
    # pass-through collars: back middle and the four side tiles
    m.cyl(0.16, 0.2, (0, 2.36, 0.24), p["dark_steel"], axis="y", vertices=24)
    for gx, gy in ((-1, 0), (1, 0), (-1, -1), (1, -1)):
        m.cyl(0.15, 0.12, (gx * 1.33, -gy, 0.2), p["dark_steel"], axis="x", vertices=24)
        m.cyl(0.09, 0.13, (gx * 1.34, -gy, 0.2), plasma(0), axis="x", vertices=20)


def build_input(m, i):
    """The coupling on plasma input i (drawn when connected): a collar out to the edge."""
    p = m.p
    gx, gy = INPUTS[i]
    x, y0 = gx, -gy  # tile centre (model), the edge is at y0 - 0.5
    m.cyl(0.25, 0.34, (x, y0 - 0.33, PORT_Z), p["pipe"], axis="y", vertices=32)
    m.cyl(0.3, 0.07, (x, y0 - 0.45, PORT_Z), p["frame"], axis="y", vertices=32)
    m.cyl(0.28, 0.06, (x, y0 - 0.22, PORT_Z), p["trim"] if m.tier >= 2 else p["steel"], axis="y", vertices=32)
    m.box((0.56, 0.34, 0.1), (x, y0 - 0.33, 0.06), p["dark_steel"], 0.01)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.sphere(0.02, (x + 0.27 * math.cos(a), y0 - 0.49, PORT_Z + 0.27 * math.sin(a)), p["steel"])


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
            slits(m, lambda j: max(0, round((LEVELS - 1) * (1 - (j / n - f / PULSE) % 1) ** 2)))
            m.cyl(0.19, 0.16, (0, -1.80, AXIS_Z + 0.12), plasma(max(1, round((LEVELS - 1) * (1 - f / PULSE) ** 2))), axis="y",
                  vertices=32)
            for gx, gy in INPUTS:
                m.cyl(0.14, 0.13, (gx, -gy - 0.14, PORT_Z), plasma(3), axis="y", vertices=24)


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
