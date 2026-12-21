"""Modules: glass vials of glowing liquid in a metal clip on a dark base.
The colour and the symbol on the clip give the kind (speed: chevron,
efficiency: leaf, productivity: gear, quality: diamond in sa_materials.py),
the number of vials the level (1 to 3); the caps and clip go steel, bronze,
gold. Fewer vials are a little stouter so every level fills its slot."""

import math

from . import P, mat, lit, picture, prism, slab, glow_light, rim
from families import kit

KINDS = {
    "speed": (0.2, 0.5, 1.0),
    "efficiency": (0.25, 0.95, 0.3),
    "productivity": (1.0, 0.28, 0.12),
}


def chevron(size):
    s = size
    return [(-0.5 * s, 0.6 * s), (0.1 * s, 0.6 * s), (0.6 * s, 0), (0.1 * s, -0.6 * s), (-0.5 * s, -0.6 * s), (0, 0)]


def leaf(size, n=10):
    pts = []
    for k in range(n + 1):
        t = math.pi * k / n
        pts.append((size * 0.6 * math.cos(t), size * 0.32 * math.sin(t)))
    for k in range(1, n):
        t = math.pi + math.pi * k / n
        pts.append((size * 0.6 * math.cos(t), size * 0.32 * math.sin(t)))
    return pts


def gem_outline(kind, size):
    if kind == "speed":
        return chevron(size)
    if kind == "efficiency":
        return leaf(size)
    return kit.H["gear_outline"](8, size * 0.5, size * 0.38)


def vials(m, key, color, outline, level):
    """`level` vials of `color` liquid, the symbol `outline` on the clip."""
    p = P(m)
    trim = {1: p["steel"], 2: p["bronze"], 3: p["gold"]}[level]
    liquid = lit(f"vial_{key}", color, 1.1)
    radius = {1: 0.2, 2: 0.16, 3: 0.13}[level]
    gap = radius * 2.3
    xs = [(k - (level - 1) / 2) * gap for k in range(level)]
    for x in xs:
        m.cyl(radius, 0.62, (x, 0, 0.43), p["clear"], vertices=32)
        m.cyl(radius * 0.8, 0.5, (x, 0, 0.41), liquid, vertices=32)
        m.cyl(radius + 0.015, 0.09, (x, 0, 0.15), trim, vertices=32)
        m.cyl(radius + 0.015, 0.07, (x, 0, 0.77), trim, vertices=32)
        m.sphere(radius * 0.38, (x, 0, 0.83), p["dark_steel"])
    width = max(0.5, gap * level + 0.12)
    slab(m, width, 0.4, 0.12, (0, 0, 0), p["dark_steel"], r=0.05, bevel=0.015)
    m.box((width + 0.02, 0.05, 0.08), (0, -radius - 0.03, 0.45), trim, 0.01)
    plate = mat("vial_plate", (0.1, 0.1, 0.11), 0.6, 0.4)
    m.box((0.24, 0.02, 0.24), (0, -radius - 0.07, 0.45), plate, 0.01)
    gem = lit(f"vial_symbol_{key}", color, 1.3)
    prism(outline, -0.01, 0.01, (0, -radius - 0.085, 0.45), gem, rotation=(math.pi / 2, 0, 0), bevel=0.004)
    glow_light(m, (0, -0.5, 0.5), color, 12)
    rim(m, 40)


def module(m, kind, level):
    vials(m, kind, KINDS[kind], gem_outline(kind, 0.2), level)


# pictures: item-speed-module-1 item-speed-module-2 item-speed-module-3 item-efficiency-module-1 item-efficiency-module-2 item-efficiency-module-3 item-productivity-module-1 item-productivity-module-2 item-productivity-module-3
def register():
    for kind in KINDS:
        for level in (1, 2, 3):
            key = f"item-{kind}-module-{level}"
            picture(key, (0, 25))((lambda k, l: lambda m: module(m, k, l))(kind, level))


register()
