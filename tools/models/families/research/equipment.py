"""Armour equipment without tiers (the tier lines are in equipment_tiers.py):
each piece is a square grid module (dark steel with
amber corners) carrying its device. Mk2 pieces get gold corners."""

import math

from . import P, mat, lit, picture, group, prism, polygon, slab, tube, helix, glow_light, rim, star


def tile(m, w=0.9, d=0.9, mk2=False):
    p = P(m)
    corner = p["gold"] if mk2 else p["amber"]
    slab(m, w, d, 0.12, (0, 0, 0), p["dark_steel"], r=0.05, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.16, 0.05, 0.13), (sx * (w / 2 - 0.08), sy * (d / 2 - 0.02), 0.065), corner, 0.01)
            m.box((0.05, 0.16, 0.13), (sx * (w / 2 - 0.02), sy * (d / 2 - 0.08), 0.065), corner, 0.01)
    return 0.12


@picture("item-discharge-defense-equipment", (10, 45))
def discharge_defense(m):
    """A coil tower with arcs crackling around its top."""
    p = P(m)
    top = tile(m)
    m.cyl(0.12, 0.4, (0, 0, top + 0.2), p["dark_steel"], vertices=24)
    tube(m, helix(0.16, top + 0.04, top + 0.36, 5, 14), 0.02, p["copper"])
    m.sphere(0.15, (0, 0, top + 0.47), p["steel"])
    arc = lit("arc", (0.5, 0.75, 1.0), 4)
    for k in range(3):
        a = 2 * math.pi * k / 3
        pts = [(0.13 * math.cos(a), 0.13 * math.sin(a), top + 0.5)]
        for t in range(1, 4):
            rr = 0.13 + 0.1 * t
            pts.append((rr * math.cos(a + 0.25 * (-1) ** t), rr * math.sin(a + 0.25 * (-1) ** t), top + 0.5 - 0.1 * t))
        tube(m, pts, 0.012, arc)
    glow_light(m, (0, -0.2, top + 0.6), (0.5, 0.75, 1.0), 12)


@picture("item-night-vision-equipment", (0, 25))
def night_vision(m):
    """Goggles with two glowing green lenses on a strap."""
    p = P(m)
    top = tile(m)
    lens = lit("nv_lens", (0.3, 1.0, 0.3), 1.2)
    for x in (-0.2, 0.2):
        m.cyl(0.15, 0.22, (x, -0.05, top + 0.2), p["gunmetal"], axis="y", vertices=32)
        m.cyl(0.11, 0.02, (x, -0.165, top + 0.2), lens, axis="y", vertices=32)
        m.torus(0.15, 0.02, (x, -0.16, top + 0.2), p["amber"], rotation=(math.pi / 2, 0, 0))
    m.box((0.14, 0.12, 0.08), (0, -0.05, top + 0.2), p["dark_steel"], 0.02)
    tube(m, [(-0.35, 0.05, top + 0.2), (-0.4, 0.3, top + 0.2), (0, 0.38, top + 0.22), (0.4, 0.3, top + 0.2),
             (0.35, 0.05, top + 0.2)], 0.03, p["leather"])
    glow_light(m, (0, -0.5, top + 0.2), (0.3, 1.0, 0.3), 8)


@picture("item-belt-immunity-equipment", (10, 40))
def belt_immunity(m):
    """Magnetic sole plates holding against a belt: two blue clamps."""
    p = P(m)
    top = tile(m)
    for x in (-0.2, 0.2):
        slab(m, 0.28, 0.6, 0.08, (x, 0, top), p["gunmetal"], r=0.1)
        for k in range(3):
            m.box((0.22, 0.05, 0.03), (x, -0.18 + 0.18 * k, top + 0.09), lit("magnet", (0.3, 0.6, 1.0), 1.5), 0.005)
    m.box((0.7, 0.08, 0.05), (0, 0.33, top + 0.025), p["hazard"], 0.01)
    glow_light(m, (0, -0.3, top + 0.3), (0.3, 0.6, 1.0), 6)
