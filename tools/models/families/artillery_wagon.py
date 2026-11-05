"""Artillery wagon: an armoured gun carriage on the shared chassis and
bogies (tools/models/families/trains). The armoured hull and its sloped
skirts carry the runtime tint; ammunition lockers sit at both ends and
folded stabiliser legs at the corners.

The gun turns on a ring at the wagon centre (the look sets
cannon_base_shift_when_* to 0): a steel turntable with an armoured cradle
(cannon base) holding a long barrel with a muzzle brake (cannon barrel),
trunnions at cannon_base_height, elevated 24 degrees like the vanilla
recoil (cannon_barrel_recoil_shiftings). On slopes the gun is parked
forward and tilts with the wagon.

Parts: r* (256 directions), s* (4 facings x 40 slopes) with mask and
shadow; rcannon*, rbarrel*, scannon*, sbarrel* and their shadows.
"""

import math

from mathutils import Vector

from families import trains
from families.trains import bogies, chassis, duo_badge, render_wagon

PIVOT = 1.672049  # cannon_base_height
ELEVATION = math.radians(24)


def hull(m, deck):
    p = m.p
    L, W = 5.4, 1.5
    top = 1.02
    h = top - deck
    m.box((W, L, h), (0, 0, deck + h / 2), p["tint"], 0.04)
    for sx in (-1, 1):  # sloped armour skirts
        m.box((0.06, L - 0.3, h + 0.12), (sx * (W / 2 + 0.06), 0, deck + h / 2 - 0.02), p["tint"], 0.015,
              rotation=(0, sx * math.radians(18), 0))
        for k in range(9):  # bolts along the skirt
            y = -L / 2 + 0.45 + k * (L - 0.9) / 8
            m.sphere(0.02, (sx * (W / 2 + 0.115), y, deck + 0.2), p["dark_steel"])
        duo_badge(m, (sx * (W / 2 + 0.11), 1.7, deck + 0.18), sx, r=0.06)
    m.box((W - 0.1, L - 0.1, 0.04), (0, 0, top + 0.01), p["deck"], 0.01)
    # the turret ring
    m.cyl(1.0, 0.08, (0, 0, top + 0.06), p["dark_steel"], vertices=64)
    m.torus(1.0, 0.03, (0, 0, top + 0.1), p["frame"])
    for k in range(24):
        a = 2 * math.pi * k / 24
        m.sphere(0.02, (0.93 * math.cos(a), 0.93 * math.sin(a), top + 0.1), p["steel"])
    # ammunition lockers and folded stabiliser legs
    for sy in (-1, 1):
        y = sy * 2.0
        m.box((1.3, 0.62, 0.32), (0, y, top + 0.17), p["tint"], 0.03)
        m.box((1.32, 0.05, 0.05), (0, y, top + 0.3), p["frame"], 0.008)
        for k in range(3):
            m.box((0.34, 0.03, 0.18), (-0.42 + k * 0.42, y - sy * 0.3, top + 0.15), p["dark_steel"], 0.006)
        m.box((1.0, 0.03, 0.06), (0, y + sy * 0.31, top + 0.2), p["hazard"], 0.004)
        for sx in (-1, 1):
            m.box((0.12, 0.5, 0.1), (sx * 0.83, sy * 2.45, deck + 0.08), p["frame"], 0.02,
                  rotation=(sy * math.radians(10), 0, 0))
            m.cyl(0.11, 0.04, (sx * 0.83, sy * 2.68, deck - 0.02), p["hazard"], vertices=16)
    return top + 0.1


def cannon(m, ring):
    """The turning cradle (group `cannon`) and the barrel (group `barrel`), facing north."""
    p = m.p
    group = m.empty("cannon")
    barrel = m.empty("barrel")
    with m.under(group):
        m.cyl(0.86, 0.12, (0, 0, ring + 0.06), p["frame"], vertices=56)
        m.cyl(0.8, 0.04, (0, 0, ring + 0.13), p["dark_steel"], vertices=56)
        # armoured housing, sloped front, Duo amber edge
        m.box((1.3, 1.4, 0.42), (0, -0.15, ring + 0.36), p["steel"], 0.05)
        m.box((1.2, 0.42, 0.36), (0, 0.6, ring + 0.3), p["steel"], 0.04, rotation=(math.radians(-30), 0, 0))
        m.box((1.32, 1.42, 0.05), (0, -0.15, ring + 0.55), p["amber"], 0.01)
        for sx in (-1, 1):  # trunnion cheeks
            m.box((0.14, 0.95, 0.62), (sx * 0.34, 0.0, PIVOT - 0.12), p["frame"], 0.025)
            m.box((0.02, 0.6, 0.3), (sx * 0.415, 0.0, PIVOT - 0.15), p["amber"], 0.005)
            m.cyl(0.15, 0.08, (sx * 0.43, 0.0, PIVOT), p["dark_steel"], axis="x", vertices=20)
            m.cyl(0.06, 0.6, (sx * 0.2, -0.25, ring + 0.62), p["pipe"], axis="y", vertices=12)  # recoil cylinders
        m.box((0.5, 0.5, 0.26), (0, -0.62, ring + 0.6), p["frame"], 0.03)  # breech guard / loader
        m.box((0.3, 0.3, 0.12), (-0.38, -0.55, ring + 0.55), p["dark_steel"], 0.02)
        m.sphere(0.04, (0.42, -0.72, ring + 0.55), p["light"])
        for k in range(5):
            m.box((0.44, 0.02, 0.02), (0, -0.87, ring + 0.5 + k * 0.05), p["dark_steel"], 0.003)
    axis = Vector((0, math.cos(ELEVATION), math.sin(ELEVATION)))
    pivot = Vector((0, 0, PIVOT))
    rot = (ELEVATION - math.pi / 2, 0, 0)  # cylinder z axis -> barrel axis
    with m.under(barrel):
        parts = [(0.22, -0.4, 0.5, p["steel"]), (0.16, 0.5, 1.2, p["steel"]), (0.125, 1.2, 3.3, p["steel"]),
                 (0.14, 1.7, 1.84, p["amber"]), (0.142, 1.84, 1.98, p["black"]), (0.19, 3.3, 3.66, p["dark_steel"])]
        for r, a, b, mat in parts:
            c = pivot + axis * ((a + b) / 2)
            obj = m.cyl(r, b - a, tuple(c), mat, vertices=28)
            obj.rotation_euler = rot
        tip = pivot + axis * 3.48
        for sx in (-1, 1):  # muzzle brake ports
            m.box((0.06, 0.2, 0.14), tuple(tip + Vector((sx * 0.19, 0, 0))), p["black"], 0.01,
                  rotation=(ELEVATION, 0, 0))
        m.torus(0.2, 0.035, tuple(pivot + axis * 0.45), p["frame"], rotation=rot)
    return group, barrel


def build(m):
    p = trains.materials(m)
    deck = chassis(m, length=5.8, heavy=True)
    ring = hull(m, deck)
    m.cannon, m.barrel = cannon(m, ring)
    bogies(m)


def render(stage, m):
    return render_wagon(stage, m, half=False,
                        extra=(("cannon", m.cannon, (m.barrel,)), ("barrel", m.barrel, (m.cannon,))))


FAMILY = {"key": "artillery-wagon", "build": build, "render": render, "tiers": [1], "icon_view": (-40, 40)}
