"""Landing pad unloading bay (4x4 connectable + one tile out, 4 directions,
no tiers): a cargo bay store (it joins the connection rim of cargo_bay.py)
with an extractor on its front edge: a sorting turret over a chute that
reaches into the extra tile, where the items come out.

Parts (FAMILY["render"]): floor-<d>, body-<d> (colour, glow), shadow-<d>.
"""

import math
import random

from families import boiler
from families import cargo_bay

DIRECTIONS = ("north", "east", "south", "west")


def build(m):
    p = m.p
    g = m.groups = {}
    S, H = 3.3, 0.72
    g["floor"] = m.empty("floor")
    with m.under(g["floor"]):
        m.box((S + 0.2, S + 0.2, 0.08), (0, 0, 0.04), p["dark_steel"], 0.03)
        m.box((1.6, 1.0, 0.08), (0, 2.4, 0.04), p["dark_steel"], 0.03)  # the extra tile
    m.box((S, S, H - 0.08), (0, 0, 0.08 + (H - 0.08) / 2), p["frame"], 0.05)
    for k in range(13):
        x = -1.45 + k * 0.24
        m.box((0.1, 0.04, 0.42), (x, -S / 2 - 0.01, 0.38), p["paint"], 0.01)
    for sx in (-1, 1):
        for k in range(13):
            m.box((0.04, 0.1, 0.42), (sx * (S / 2 + 0.01), -1.45 + k * 0.24, 0.38), p["paint"], 0.01)
    m.box((S + 0.06, S + 0.06, 0.07), (0, 0, H), p["dark_steel"], 0.02)
    # roof crates
    rnd = random.Random(5)
    mats = [p["paint"], p["frame"], cargo_bay.mat("cb_blue", (0.12, 0.25, 0.55), 0.3, 0.5, noise=0.2)]
    for i in range(4):
        for j in range(2):
            h = rnd.choice((0.22, 0.3, 0.38))
            m.box((0.55, 0.5, h), (-1.1 + i * 0.62, -1.1 + j * 0.58, H + 0.04 + h / 2), mats[(i + j) % 3], 0.02)
    # the extractor: a turret on the front edge, a chute out over the extra tile
    m.cyl(0.75, 0.25, (0, 1.0, H + 0.12), p["dark_steel"], vertices=40)
    m.cyl(0.62, 0.45, (0, 1.0, H + 0.45), p["paint"], vertices=40)
    m.cyl(0.65, 0.06, (0, 1.0, H + 0.7), p["frame"], vertices=40)
    m.box((0.7, 0.5, 0.35), (0, 1.0, H + 0.85), p["frame"], 0.05)
    m.box((0.5, 0.04, 0.16), (0, 0.74, H + 0.88), cargo_bay.mat("ub_window", (0.08, 0.12, 0.16), 0.3, 0.1), 0.01)
    m.box((0.7, 1.4, 0.3), (0, 2.0, 0.55), p["frame"], 0.04, rotation=(math.radians(-18), 0, 0))  # chute
    m.box((0.5, 1.3, 0.05), (0, 2.0, 0.71), p["hazard"], 0.008, rotation=(math.radians(-18), 0, 0))
    m.box((0.9, 0.6, 0.5), (0, 2.55, 0.28), p["dark_steel"], 0.04)  # output port
    m.box((0.6, 0.05, 0.3), (0, 2.86, 0.28), p["black"], 0.01)
    for sx in (-1, 1):
        m.rod((sx * 0.4, 1.5, 0.1), (sx * 0.35, 2.2, 0.5), 0.04, p["steel"])
    m.sphere(0.05, (0.3, 2.86, 0.5), cargo_bay.lamp_material())
    m.status_lights([(1.4, -S / 2 - 0.03, 0.5)], r=0.04)


def render(stage, m):
    every = stage.meshes()
    floor = boiler.objects(m.groups["floor"])
    body = [o for o in every if o not in set(floor)]

    def extra(d, index):
        return [{"name": f"floor-{d}", "visible": lambda v: floor, "passes": ["color"]}]
    return boiler.render_parts(stage, boiler.building_parts(stage, lambda: body, range(4), extra))


FAMILY = {"key": "landing-pad-unloading-bay", "build": build, "render": render, "tiers": [1],
          "icon_view": (-20, 45)}
