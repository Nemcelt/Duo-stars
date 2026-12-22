"""Landing pad unloading bay (4x4 connectable + one tile out, 4 directions,
no tiers): a cargo bay store (it joins the connection rim of cargo_bay.py)
in its look (white hull, amber panels), with an extractor on its front edge: a
domed sorting turret whose ribbed hoses feed a chute reaching into the extra
tile, where the items come out. It turns four ways: its hull steps down to
every side, inside its box by design.

Parts (FAMILY["render"]): floor-<d>, body-<d> (colour, glow), shadow-<d>.
"""

import math

from families import boiler
from families import cargo_bay

DIRECTIONS = ("north", "east", "south", "west")


def build(m):
    p = m.p
    g = m.groups = {}
    S = 3.3
    white, blue, copper = cargo_bay.white_hull(), cargo_bay.space_blue(), p["copper"]
    g["floor"] = m.empty("floor")
    with m.under(g["floor"]):
        m.box((S + 0.2, S + 0.2, 0.08), (0, 0, 0.04), p["dark_steel"], 0.03)
        m.box((1.6, 1.0, 0.08), (0, 2.4, 0.04), p["dark_steel"], 0.03)  # the extra tile
    m.box((S, S, 0.2), (0, 0, 0.17), p["dark_steel"], 0.05)
    for k in range(4):  # low skirts on every side, the hull stepping up behind them
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        for j in range(3):
            o = -1.0 + j
            m.box((0.86, 0.05, 0.15), (o * c + (S / 2 - 0.01) * s, o * s - (S / 2 - 0.01) * c, 0.18),
                  p["paint"] if j != 1 else white, 0.015, rotation=(0, 0, a))
    m.box((2.7, 2.7, 0.3), (0, 0, 0.4), p["frame"], 0.08)
    m.box((2.3, 2.3, 0.3), (0, 0, 0.55), white, 0.12)
    for sx in (-1, 1):
        for sy in (-1, 1):  # corner bottles
            m.cyl(0.17, 0.3, (sx * 1.3, sy * 1.3, 0.36), copper if sx * sy > 0 else p["steel"], vertices=28)
            m.sphere(0.17, (sx * 1.3, sy * 1.3, 0.5), white, scale=(1, 1, 0.5))
        m.box((0.35, 1.2, 0.05), (sx * 0.95, -0.1, 0.71), p["paint"], 0.015)
        m.box((0.07, 1.2, 0.055), (sx * 0.7, -0.1, 0.71), blue, 0.01)
    # the store's roller door toward the south
    m.box((0.9, 0.5, 0.05), (0, -0.82, 0.71), p["dark_steel"], 0.02)
    for k in range(5):
        m.box((0.8, 0.05, 0.05), (0, -1.0 + k * 0.09, 0.73), p["steel"], 0.01)
    # the extractor: a domed turret, hoses, a chute out over the extra tile
    m.cyl(0.72, 0.12, (0, 0.15, 0.75), p["dark_steel"], vertices=48)
    m.cyl(0.62, 0.16, (0, 0.15, 0.85), p["paint"], vertices=48)
    m.sphere(0.6, (0, 0.15, 0.92), white, scale=(1, 1, 0.5))
    m.torus(0.6, 0.03, (0, 0.15, 0.93), blue)
    m.cyl(0.2, 0.08, (0, 0.15, 1.21), p["dark_steel"], vertices=28)
    m.box((0.7, 1.5, 0.24), (0, 1.55, 0.52), p["frame"], 0.05, rotation=(math.radians(-14), 0, 0))  # chute
    m.box((0.5, 1.4, 0.04), (0, 1.55, 0.65), p["hazard"], 0.008, rotation=(math.radians(-14), 0, 0))
    for sx in (-1, 1):
        cargo_bay.hose(m, [(sx * 0.55, 0.4, 0.85), (sx * 0.85, 0.9, 0.72), (sx * 0.75, 1.5, 0.45), (sx * 0.4, 1.95, 0.4)],
                       0.09, copper)
    m.box((0.9, 0.5, 0.3), (0, 2.38, 0.21), white, 0.05)  # output port
    m.box((0.92, 0.12, 0.32), (0, 2.46, 0.21), p["paint"], 0.02)
    m.box((0.6, 0.05, 0.22), (0, 2.62, 0.2), p["black"], 0.01)
    m.sphere(0.045, (0.35, 2.38, 0.38), cargo_bay.lamp_material())
    m.status_lights([(1.4, -S / 2 - 0.01, 0.2)], r=0.04)


def render(stage, m):
    every = stage.meshes()
    floor = boiler.objects(m.groups["floor"])
    body = [o for o in every if o not in set(floor)]

    def extra(d, index):
        return [{"name": f"floor-{d}", "visible": lambda v: floor, "passes": ["color"]}]
    return boiler.render_parts(stage, boiler.building_parts(stage, lambda: body, range(4), extra))


FAMILY = {"key": "landing-pad-unloading-bay", "build": build, "render": render, "tiers": [1],
          "icon_view": (-20, 45)}
