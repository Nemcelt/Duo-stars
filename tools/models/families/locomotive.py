"""Locomotive: a Duo Stars diesel-electric road engine. A cab with a raked
windscreen at the front, a long engine hood with side walkways, yellow
handrails, roof fans, a radiator block and an exhaust stack, on the shared
chassis and bogies (tools/models/families/trains).

The cab and hood side panels carry the runtime tint (the train colour); a
Duo amber stripe runs along the hood and the cab. Headlamps and cab windows
light up (front_light_pictures). Also renders the wheels sprite shared by
every rolling stock (parts wheelsr*, wheelss*).

Parts: r* rotated (256 directions), s* sloped (4 facings x 40 slopes), each
with mask, shadow and light sets.
"""

import math

from families import trains
from families.trains import (bogies, chassis, duo_badge, handrails, louvres, render_body, render_wheels, rotated,
                            sloped)


def cab(m, deck):
    p = m.p
    y0, y1 = 1.45, 2.55
    top = 1.52
    w = 1.52
    h = top - deck
    m.box((w, y1 - y0, h), (0, (y0 + y1) / 2, deck + h / 2), p["tint"], 0.04)
    m.box((w + 0.06, y1 - y0 + 0.08, 0.06), (0, (y0 + y1) / 2, top + 0.02), p["dark_steel"], 0.02)  # roof cap
    m.box((w - 0.12, y1 - y0 - 0.1, 0.05), (0, (y0 + y1) / 2, top + 0.06), p["tint"], 0.02)
    m.box((0.5, 0.4, 0.06), (-0.25, 1.75, top + 0.1), p["frame"], 0.015)  # air conditioner
    for k in range(4):
        m.box((0.44, 0.02, 0.015), (-0.25, 1.62 + k * 0.08, top + 0.135), p["dark_steel"], 0.003)
    m.box((w + 0.012, y1 - y0 + 0.012, 0.07), (0, (y0 + y1) / 2, deck + 0.22), p["amber"], 0.01)  # Duo stripe
    for sx in (-1, 1):  # side windows and a door
        m.box((0.03, 0.62, 0.24), (sx * (w / 2 + 0.005), 2.0, 1.27), p["window"], 0.01)
        m.box((0.035, 0.68, 0.03), (sx * (w / 2 + 0.01), 2.0, 1.40), p["dark_steel"], 0.005)
        m.box((0.035, 0.68, 0.03), (sx * (w / 2 + 0.01), 2.0, 1.14), p["dark_steel"], 0.005)
        m.box((0.03, 0.02, 0.7), (sx * (w / 2 + 0.008), 1.62, 1.0), p["dark_steel"], 0.004)
        m.box((0.03, 0.02, 0.7), (sx * (w / 2 + 0.008), 1.5, 1.0), p["dark_steel"], 0.004)
        duo_badge(m, (sx * (w / 2 + 0.01), 2.05, 0.88), sx)
    # raked windscreen with a frame and a sun visor
    rake = math.radians(28)
    m.box((w - 0.04, 0.24, 0.42), (0, y1 + 0.02, top - 0.2), p["tint"], 0.03, rotation=(-rake, 0, 0))
    m.box((w - 0.28, 0.04, 0.3), (0, y1 + 0.12, top - 0.18), p["window"], 0.01, rotation=(-rake, 0, 0))
    m.box((0.04, 0.05, 0.32), (0, y1 + 0.13, top - 0.18), p["dark_steel"], 0.005, rotation=(-rake, 0, 0))
    m.box((w - 0.2, 0.12, 0.025), (0, y1 + 0.07, top + 0.02), p["dark_steel"], 0.008)
    # the nose: a short hood under the windscreen, headlamps and a plough
    ny0, ny1 = y1 - 0.05, 2.92
    m.box((w - 0.16, ny1 - ny0, 0.42), (0, (ny0 + ny1) / 2, deck + 0.21), p["tint"], 0.05)
    m.box((w - 0.14, ny1 - ny0 + 0.01, 0.06), (0, (ny0 + ny1) / 2, deck + 0.22), p["amber"], 0.01)
    m.box((w - 0.4, 0.02, 0.1), (0, ny1 + 0.005, deck + 0.08), p["hazard"], 0.003)
    for sx in (-1, 1):
        m.cyl(0.085, 0.05, (sx * 0.47, ny1 + 0.01, deck + 0.33), p["dark_steel"], axis="y", vertices=24)
        m.cyl(0.065, 0.04, (sx * 0.47, ny1 + 0.03, deck + 0.33), p["headlamp"], axis="y", vertices=24)
        m.box((0.18, 0.03, 0.03), (sx * 0.47, ny1 + 0.03, deck + 0.44), p["dark_steel"], 0.005)
    m.cyl(0.07, 0.06, (0, y1 + 0.03, top + 0.07), p["dark_steel"], axis="y", vertices=20)  # top headlamp
    m.cyl(0.055, 0.05, (0, y1 + 0.06, top + 0.07), p["headlamp"], axis="y", vertices=20)
    m.box((w - 0.1, 0.06, 0.16), (0, 3.02, 0.32), p["dark_steel"], 0.02, rotation=(math.radians(-30), 0, 0))
    # roof: horns, antenna, amber beacon
    for sx, length in ((-1, 0.16), (1, 0.12)):
        m.cone(0.035, 0.015, length, (sx * 0.18, 1.9, top + 0.12), p["steel"], rotation=(-math.pi / 2, 0, 0),
               vertices=12)
    m.rod((-0.5, 1.65, top + 0.05), (-0.5, 1.65, top + 0.4), 0.01, p["steel"], vertices=6)
    m.cyl(0.05, 0.05, (0.45, 1.62, top + 0.09), p["dark_steel"], vertices=16)
    m.sphere(0.045, (0.45, 1.62, top + 0.14), p["light"], scale=(1, 1, 0.8))
    return y0


def hood(m, deck, y0, y1):
    p = m.p
    w = 1.16
    top = 1.30
    h = top - deck
    yc = (y0 + y1) / 2
    m.box((w, y1 - y0, h - 0.1), (0, yc, deck + (h - 0.1) / 2), p["tint"], 0.04)
    m.box((w - 0.26, y1 - y0, 0.12), (0, yc, top - 0.06), p["tint"], 0.03)  # roof
    for sx in (-1, 1):  # chamfered roof edges
        m.box((0.2, y1 - y0, 0.04), (sx * (w / 2 - 0.08), yc, top - 0.085), p["tint"], 0.012,
              rotation=(0, -sx * math.radians(38), 0))
    m.box((0.18, y1 - y0 - 0.3, 0.04), (0, yc, top + 0.01), p["frame"], 0.01)  # roof spine
    for k in range(5):  # lifting eyes and roof hatch seams
        y = y0 + 0.4 + k * (y1 - y0 - 0.8) / 4
        m.box((w - 0.3, 0.02, 0.015), (0, y, top + 0.002), p["dark_steel"], 0.003)
    m.box((w + 0.012, y1 - y0 - 0.04, 0.07), (0, yc, deck + 0.18), p["amber"], 0.01)  # Duo stripe
    for sx in (-1, 1):
        x = sx * (w / 2 + 0.004)
        # access doors: seams, latches and louvres on the side
        for k in range(1, 8):
            y = y0 + (y1 - y0) * k / 8
            m.box((0.012, 0.018, h - 0.18), (x, y, deck + h / 2 + 0.04), p["dark_steel"], 0.003)
            m.box((0.02, 0.05, 0.03), (x + sx * 0.008, y - 0.12, deck + 0.42), p["steel"], 0.004)
        louvres(m, x, y0 + 0.12, y0 + 1.0, deck + 0.14, deck + 0.52, sx)  # radiator
        louvres(m, x, y0 + 1.6, y0 + 2.1, deck + 0.3, deck + 0.5, sx, n=4)  # engine air intake
        m.box((0.03, 0.9, 0.04), (x, y0 + 0.56, deck + 0.55), p["frame"], 0.004)
        m.box((0.03, 0.9, 0.04), (x, y0 + 0.56, deck + 0.12), p["frame"], 0.004)
        m.box((0.025, 0.36, 0.12), (x, y1 - 0.45, deck + 0.5), p["dark_steel"], 0.01)  # number board
        m.box((0.03, 0.3, 0.06), (x + sx * 0.002, y1 - 0.45, deck + 0.5), p["white"], 0.005)
        handrails(m, sx * 0.74, y0 + 0.1, y1 - 0.1, deck, deck + 0.42, posts=7)
        # a sand box and a fuel filler at the walkway edge
        m.box((0.12, 0.2, 0.12), (sx * 0.7, y1 - 0.3, deck + 0.06), p["dark_steel"], 0.02)
    # roof equipment: two radiator fans, an exhaust stack, a brake-grid box
    for fy in (y0 + 0.38, y0 + 0.92):
        m.cyl(0.27, 0.05, (0, fy, top + 0.04), p["dark_steel"], vertices=40)
        m.torus(0.27, 0.025, (0, fy, top + 0.07), p["frame"])
        for k in range(4):
            m.box((0.5, 0.025, 0.02), (0, fy, top + 0.075), p["frame"], 0.004, rotation=(0, 0, k * math.pi / 4))
        m.cyl(0.06, 0.03, (0, fy, top + 0.09), p["amber"], vertices=16)
    m.box((0.62, 0.5, 0.12), (0, y0 + 1.9, top + 0.07), p["frame"], 0.02)  # exhaust silencer
    m.cyl(0.08, 0.22, (0.12, y0 + 1.9, top + 0.22), p["dark_steel"], vertices=16)
    m.cyl(0.08, 0.22, (-0.12, y0 + 1.9, top + 0.22), p["dark_steel"], vertices=16)
    m.cyl(0.055, 0.02, (0.12, y0 + 1.9, top + 0.33), p["black"], vertices=16)
    m.cyl(0.055, 0.02, (-0.12, y0 + 1.9, top + 0.33), p["black"], vertices=16)
    m.box((0.86, 0.62, 0.09), (0, y1 - 0.5, top + 0.06), p["frame"], 0.02)  # brake grid
    for k in range(6):
        m.box((0.8, 0.025, 0.02), (0, y1 - 0.75 + k * 0.1, top + 0.11), p["dark_steel"], 0.003)
    # rear end: tail lamps, a ladder
    m.box((w - 0.1, 0.03, h - 0.2), (0, y0 - 0.005, deck + h / 2), p["frame"], 0.01)
    for sx in (-1, 1):
        m.cyl(0.06, 0.04, (sx * 0.48, y0 - 0.38, deck + 0.18), p["dark_steel"], axis="y", vertices=16)
        m.cyl(0.045, 0.03, (sx * 0.48, y0 - 0.4, deck + 0.18), p["tail"], axis="y", vertices=16)
    for k in range(4):
        m.box((0.3, 0.025, 0.02), (0, y0 - 0.03, deck + 0.12 + k * 0.14), p["yellow"], 0.004)


def build(m):
    p = trains.materials(m)
    deck = chassis(m, length=5.8)
    front = cab(m, deck)
    hood(m, deck, -2.62, front)
    # underslung fuel tank and air reservoirs between the bogies
    m.box((1.12, 1.9, 0.26), (0, 0, 0.3), p["frame"], 0.08)
    m.box((1.14, 1.6, 0.05), (0, 0, 0.3), p["amber"], 0.01)
    for sx in (-1, 1):
        m.cyl(0.07, 1.2, (sx * 0.64, 0, 0.3), p["steel"], axis="y", vertices=16)
    bogies(m)


def render(stage, m):
    body = trains.body_objects(stage, m)
    casting = stage.meshes()
    parts = {}
    parts.update(render_body(stage, m, "r", rotated(stage, 256), body, casting, 32, lights=True))
    parts.update(render_body(stage, m, "s", sloped(stage), body, casting, 20, lights=True))
    parts.update(render_wheels(stage, m))
    return {"parts": parts}


FAMILY = {"key": "locomotive", "build": build, "render": render, "tiers": [1], "icon_view": (-40, 40)}
