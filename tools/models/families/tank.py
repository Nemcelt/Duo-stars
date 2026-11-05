"""Tank: a Duo Stars armoured crawler. Wide tracks with road wheels (2
frames of motion: the track links move half a pitch), a tinted hull with a
sloped glacis and side skirts, an engine deck with grilles and exhausts,
and a tinted turret (64 directions) with a long cannon, a muzzle brake, a
commander hatch and a machine gun. See tools/models/families/trains/vehicles.py.
"""

import math

from families import trains
from families.trains import vehicles

PITCH = 0.16
TRACK_X = 0.72


def build(m):
    p = trains.materials(m)
    for sx in (-1, 1):
        x = sx * TRACK_X
        m.box((0.34, 2.3, 0.36), (x, 0, 0.24), p["rubber"], 0.04)
        for sy in (-1, 1):
            m.cyl(0.18, 0.34, (x, sy * 1.15, 0.24), p["rubber"], axis="x", vertices=24)
            m.cyl(0.13, 0.36, (x, sy * 1.15, 0.24), p["dark_steel"], axis="x", vertices=20)  # sprockets
        for k in range(5):  # road wheels on the outer side
            y = -0.9 + 0.45 * k
            m.cyl(0.13, 0.04, (x + sx * 0.17, y, 0.2), p["dark_steel"], axis="x", vertices=20)
            m.cyl(0.05, 0.05, (x + sx * 0.18, y, 0.2), p["amber"], axis="x", vertices=12)
    links = m.empty("links")
    with m.under(links):  # track links on the upper run, moved by the motion frames
        for sx in (-1, 1):
            for k in range(-7, 8):
                m.box((0.36, 0.05, 0.03), (sx * TRACK_X, k * PITCH, 0.425), p["dark_steel"], 0.008)
    # hull
    m.box((1.24, 2.4, 0.34), (0, -0.02, 0.5), p["tint"], 0.05, taper=0.94)
    m.box((1.18, 0.5, 0.06), (0, 1.2, 0.5), p["tint"], 0.02, rotation=(math.radians(-38), 0, 0))  # glacis
    for sx in (-1, 1):  # side skirts over the tracks
        m.box((0.4, 2.2, 0.06), (sx * 0.72, 0, 0.52), p["tint"], 0.02)
        m.box((0.05, 2.2, 0.2), (sx * 0.92, 0, 0.44), p["tint"], 0.015)
        m.box((0.055, 2.0, 0.04), (sx * 0.925, 0, 0.42), p["hazard"], 0.006)
        trains.duo_badge(m, (sx * 0.95, 0.5, 0.45), sx, r=0.05)
    m.box((1.0, 0.7, 0.04), (0, -0.85, 0.675), p["dark_steel"], 0.01)  # engine deck
    for k in range(6):
        m.box((0.9, 0.04, 0.02), (0, -1.12 + k * 0.1, 0.7), p["frame"], 0.004)
    for sx in (-1, 1):
        m.cyl(0.05, 0.15, (sx * 0.42, -1.2, 0.72), p["dark_steel"], vertices=12)
        m.cyl(0.07, 0.04, (sx * 0.42, 1.22, 0.6), p["dark_steel"], axis="y", vertices=16)
        m.cyl(0.055, 0.03, (sx * 0.42, 1.24, 0.6), p["headlamp"], axis="y", vertices=16)
        m.box((0.1, 0.03, 0.05), (sx * 0.45, -1.23, 0.58), p["tail"], 0.01)
    # turret
    m.turret = m.empty("turret")
    z = 0.67
    with m.under(m.turret):
        m.cyl(0.5, 0.06, (0, -0.1, z + 0.03), p["dark_steel"], vertices=40)
        m.box((0.96, 1.06, 0.28), (0, -0.15, z + 0.2), p["tint"], 0.06, taper=0.82)
        for sx in (-1, 1):  # stowage boxes and smoke dischargers on the turret sides
            m.box((0.08, 0.5, 0.12), (sx * 0.5, -0.25, z + 0.16), p["frame"], 0.015)
            for k in range(3):
                m.cyl(0.03, 0.12, (sx * 0.42, 0.22 + 0.06 * k, z + 0.34), p["dark_steel"], axis="y", vertices=8)
        m.box((0.6, 0.3, 0.26), (0, 0.42, z + 0.18), p["tint"], 0.05, rotation=(math.radians(-18), 0, 0))  # mantlet
        m.box((0.94, 0.05, 0.04), (0, -0.62, z + 0.3), p["amber"], 0.01)
        m.cyl(0.075, 1.5, (0, 1.2, z + 0.2), p["steel"], axis="y", vertices=20)
        m.cyl(0.1, 0.3, (0, 0.62, z + 0.2), p["frame"], axis="y", vertices=20)
        m.cyl(0.1, 0.18, (0, 1.95, z + 0.2), p["dark_steel"], axis="y", vertices=20)  # muzzle brake
        m.box((0.24, 0.06, 0.06), (0, 1.95, z + 0.2), p["black"], 0.01)
        m.cyl(0.14, 0.06, (0.2, -0.3, z + 0.38), p["frame"], vertices=20)  # commander hatch
        m.cyl(0.1, 0.03, (0.2, -0.3, z + 0.42), p["dark_steel"], vertices=20)
        m.box((0.06, 0.3, 0.06), (-0.25, -0.1, z + 0.42), p["dark_steel"], 0.01)  # machine gun
        m.cyl(0.018, 0.35, (-0.25, 0.2, z + 0.42), p["steel"], axis="y", vertices=8)
        m.box((0.22, 0.3, 0.12), (0, -0.72, z + 0.18), p["frame"], 0.02)  # bustle rack
        m.sphere(0.035, (-0.35, -0.55, z + 0.38), p["light"])

    def motion(f):
        links.location = (0, f * PITCH / 2, 0)

    m.motion = motion


def render(stage, m):
    return vehicles.render_vehicle(stage, m, m.turret)


FAMILY = {"key": "tank", "build": build, "render": render, "tiers": [1], "icon_view": (-35, 40)}
