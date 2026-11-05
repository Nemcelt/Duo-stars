"""Car: a Duo Stars utility rover. A tinted body tub with fenders, a
glazed cab under a roll cage with a light bar, a bull bar and headlamps, a
flat bed with an amber toolbox and a spare wheel, four chunky off-road
wheels (2 frames of motion) and a pintle machine gun on the cab roof (the
turret, 64 directions). See tools/models/families/trains/vehicles.py.
"""

import math

from families import trains
from families.trains import vehicles

R = 0.27


def build(m):
    p = trains.materials(m)
    hubs = []
    for sx in (-1, 1):
        for y in (0.66, -0.66):
            g = m.empty("wheel")
            hubs.append(vehicles.wheel(m, (sx * 0.6, y, R), R, 0.2, sx, group=g))
    # chassis and the tinted tub
    m.box((0.9, 2.0, 0.14), (0, 0, 0.34), p["dark_steel"], 0.03)
    m.box((1.2, 2.0, 0.36), (0, -0.02, 0.56), p["tint"], 0.06)
    for sx in (-1, 1):
        for y in (0.66, -0.66):  # fenders
            m.box((0.28, 0.72, 0.08), (sx * 0.6, y, 0.66), p["tint"], 0.03)
            m.box((0.3, 0.74, 0.03), (sx * 0.6, y, 0.7), p["dark_steel"], 0.01)
        m.box((0.03, 1.1, 0.05), (sx * 0.61, 0.0, 0.5), p["amber"], 0.01)  # Duo stripe
        trains.duo_badge(m, (sx * 0.605, -0.05, 0.6), sx, r=0.05)
    # the cab
    m.box((1.1, 0.72, 0.36), (0, 0.06, 0.92), p["tint"], 0.05)
    for sx in (-1, 1):
        m.box((0.02, 0.52, 0.2), (sx * 0.556, 0.06, 0.95), p["window"], 0.01)
    m.box((0.92, 0.05, 0.2), (0, 0.43, 0.95), p["window"], 0.01, rotation=(math.radians(-20), 0, 0))
    m.box((1.0, 0.62, 0.05), (0, 0.04, 1.12), p["tint"], 0.02)  # roof
    for sx in (-1, 1):  # roll cage
        m.rod((sx * 0.5, -0.32, 1.14), (sx * 0.5, 0.4, 1.14), 0.025, p["dark_steel"], vertices=8)
        m.rod((sx * 0.5, -0.32, 0.74), (sx * 0.5, -0.32, 1.14), 0.025, p["dark_steel"], vertices=8)
    m.rod((-0.5, -0.32, 1.14), (0.5, -0.32, 1.14), 0.025, p["dark_steel"], vertices=8)
    m.box((0.7, 0.1, 0.06), (0, 0.38, 1.18), p["dark_steel"], 0.015)  # light bar
    for x in (-0.24, -0.08, 0.08, 0.24):
        m.cyl(0.035, 0.03, (x, 0.43, 1.18), p["headlamp"], axis="y", vertices=12)
    # hood, bull bar, headlamps
    m.box((1.08, 0.55, 0.12), (0, 0.7, 0.78), p["tint"], 0.04)
    for k in range(4):
        m.box((0.6, 0.03, 0.015), (0, 0.55 + 0.1 * k, 0.845), p["dark_steel"], 0.004)
    for sx in (-1, 1):
        m.cyl(0.07, 0.04, (sx * 0.4, 1.0, 0.64), p["dark_steel"], axis="y", vertices=16)
        m.cyl(0.055, 0.03, (sx * 0.4, 1.02, 0.64), p["headlamp"], axis="y", vertices=16)
    m.rod((-0.5, 1.08, 0.45), (0.5, 1.08, 0.45), 0.03, p["dark_steel"], vertices=8)
    m.rod((-0.5, 1.08, 0.7), (0.5, 1.08, 0.7), 0.03, p["dark_steel"], vertices=8)
    for x in (-0.5, -0.15, 0.15, 0.5):
        m.rod((x, 1.08, 0.4), (x, 1.08, 0.72), 0.025, p["dark_steel"], vertices=8)
    # the bed: toolbox, spare wheel, tail lamps
    m.box((1.04, 0.66, 0.03), (0, -0.62, 0.755), p["deck"], 0.01)
    m.box((0.9, 0.22, 0.18), (0, -0.4, 0.86), p["amber"], 0.02)
    m.cyl(0.2, 0.12, (0.0, -0.78, 0.83), p["rubber"], vertices=24)
    m.cyl(0.11, 0.13, (0.0, -0.78, 0.83), p["dark_steel"], vertices=16)
    for sx in (-1, 1):
        m.box((0.1, 0.03, 0.06), (sx * 0.48, -1.02, 0.62), p["tail"], 0.01)
    # the pintle machine gun (turret)
    m.turret = m.empty("turret")
    with m.under(m.turret):
        m.cyl(0.14, 0.05, (0, 0.04, 1.17), p["dark_steel"], vertices=20)
        m.box((0.1, 0.14, 0.14), (0, 0.04, 1.27), p["frame"], 0.02)
        m.box((0.12, 0.3, 0.09), (0, 0.18, 1.32), p["dark_steel"], 0.015)
        m.cyl(0.025, 0.45, (0, 0.5, 1.33), p["steel"], axis="y", vertices=10)
        m.box((0.08, 0.1, 0.12), (0.1, 0.12, 1.3), p["amber"], 0.01)  # ammo box
        m.box((0.2, 0.02, 0.12), (0, 0.06, 1.36), p["dark_steel"], 0.005)  # shield

    def motion(f):
        for hub in hubs:
            hub.rotation_euler = (f * math.pi / 6, 0, 0)

    m.motion = motion


def render(stage, m):
    return vehicles.render_vehicle(stage, m, m.turret)


FAMILY = {"key": "car", "build": build, "render": render, "tiers": [1], "icon_view": (-35, 40)}
