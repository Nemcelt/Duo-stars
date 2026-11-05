"""Modules: a steel cartridge with gold contacts and a glass window over
glowing gems. The gem shape gives the kind (speed: chevrons, efficiency:
leaves, productivity: gears), their number the level (1 to 3); the frame
metal goes steel, bronze, gold."""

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


def module(m, kind, level):
    p = P(m)
    color = KINDS[kind]
    trim = {1: p["steel"], 2: p["bronze"], 3: p["gold"]}[level]
    # the cartridge
    slab(m, 0.98, 0.72, 0.14, (0, 0, 0), p["dark_steel"], r=0.08, bevel=0.02)
    slab(m, 1.0, 0.74, 0.04, (0, 0, 0.1), trim, r=0.09, bevel=0.012)
    for k in range(8):  # contacts on the back edge
        m.box((0.06, 0.06, 0.02), (-0.33 + k * 0.095, 0.34, 0.05), p["gold"], 0.004)
    # the window and its gems
    gem = lit(f"gem_{kind}", color, 1.3)
    well = mat(f"well_{kind}", tuple(0.12 * c for c in color), 0.3, 0.4)
    slab(m, 0.8, 0.46, 0.02, (0, -0.04, 0.14), well, r=0.05, bevel=0.005)
    size = {1: 0.34, 2: 0.3, 3: 0.24}[level]
    for k in range(level):
        x = (k - (level - 1) / 2) * size * 1.15
        prism(gem_outline(kind, size), 0.15, 0.2, (x, -0.04, 0), gem, bevel=0.012)
    slab(m, 0.8, 0.46, 0.012, (0, -0.04, 0.215), p["clear"], r=0.05, bevel=0.004)
    for sx in (-1, 1):  # screws
        for sy in (-1, 1):
            m.cyl(0.025, 0.012, (sx * 0.44, sy * 0.3 - 0.02, 0.145), p["steel"], vertices=12, bevel=0)
    glow_light(m, (0, -0.4, 0.5), color, 8)
    rim(m, 40)


# pictures: item-speed-module-1 item-speed-module-2 item-speed-module-3 item-efficiency-module-1 item-efficiency-module-2 item-efficiency-module-3 item-productivity-module-1 item-productivity-module-2 item-productivity-module-3
def register():
    for kind in KINDS:
        for level in (1, 2, 3):
            key = f"item-{kind}-module-{level}"
            picture(key, (0, 58))((lambda k, l: lambda m: module(m, k, l))(kind, level))


register()
