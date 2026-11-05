"""Oil refinery (5x5, 4 directions): two distillation columns at the back,
over the three outputs, with their platforms, ladders and overhead lines;
a fired heater at the front left, fed by the two inputs, its firebox
glowing through the peep windows; a flare stack at the front right whose
flame burns while it works; a pipe rack across the middle.

Tiers: 1 steel and amber bands; 2 bronze brackets, straps and column
rings; 3 sight ports and blue lights on the columns; 4 titanium armour on
the heater, fins and a third, short column; 5 gold trim and violet
conduits along the rack; 6 cryonite crystals on the column tops and a
cyan core in the rack.

Also the home of the flame shared with the burner furnaces.
"""

import math
import random

from families import kit
from families.chemical_plant import NOZZLE_Z, nozzle

FRAMES = 16
FLUID = [((-1, 2), "south"), ((1, 2), "south"), ((-2, -2), "north"), ((0, -2), "north"), ((2, -2), "north")]


def flame(m, name, base, size=1.0, frames=FRAMES, lean=0.1, seed=7):
    """Licking tongues of fire rising from `base` (a glow animation)."""
    m.anim(name, "glow", frames)
    outer = kit.emitter("fam_flame_outer", (1.0, 0.36, 0.06), 1.1)
    middle = kit.emitter("fam_flame_middle", (1.0, 0.58, 0.15), 1.3)
    core = kit.emitter("fam_flame_core", (1.0, 0.86, 0.55), 1.5)
    rng = random.Random(seed)
    tongues = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.7, 1.1), rng.uniform(-0.06, 0.06)) for _ in range(5)]
    bx, by, bz = base
    for f, g in enumerate(m.frame_groups(name)):
        t = 2 * math.pi * f / frames
        with m.under(g):
            for k, (phase, s, off) in enumerate(tongues):
                h = 0.45 * size * s * (1 + 0.22 * math.sin(t * 2 + phase) + 0.1 * math.sin(t * 3 + 2 * phase))
                tilt = lean + 0.05 * math.sin(t + phase)
                x = bx + off * size + tilt * h * 0.8 + 0.03 * size * math.sin(t * 2 + k)
                y = by + 0.04 * size * math.cos(t + phase)
                r = 0.13 * size * s
                m.sphere(r, (x, y, bz + h * 0.55), outer, scale=(1.0, 1.0, h / r * 0.55))
            h = 0.32 * size * (1 + 0.15 * math.sin(t * 2))
            m.sphere(0.1 * size, (bx + 0.05 * size, by, bz + h * 0.45), middle, scale=(1.1, 1.1, h / (0.1 * size) * 0.5))
            m.sphere(0.07 * size, (bx + 0.03 * size, by, bz + 0.1 * size), core, scale=(1.2, 1.2, 1.3))


def ladder(m, x, y, z0, z1, facing=(0, -1)):
    p = m.p
    fx, fy = facing
    sx, sy = -fy * 0.09, fx * 0.09
    for s in (-1, 1):
        m.rod((x + sx * s, y + sy * s, z0), (x + sx * s, y + sy * s, z1), 0.014, p["steel"], 8)
    z = z0 + 0.14
    while z < z1:
        m.rod((x - sx, y - sy, z), (x + sx, y + sy, z), 0.01, p["steel"], 6)
        z += 0.14


def column(m, x, y, r, h, platforms=(), facing=(0, -1)):
    """Distillation column on a skirt: painted bands, platforms with rails, a ladder."""
    p, t = m.p, m.tier
    m.cyl(r + 0.08, 0.3, (x, y, 0.38), p["dark_steel"], vertices=40)
    m.cyl(r, h - 0.3, (x, y, 0.3 + (h - 0.3) / 2), p["steel"], vertices=48)
    m.sphere(r, (x, y, h), p["steel"], scale=(1, 1, 0.42))
    m.cyl(0.07, 0.25, (x, y, h + r * 0.42 + 0.08), p["dark_steel"], vertices=16)
    for z in (0.75, h - 0.35):
        m.cyl(r + 0.012, 0.2, (x, y, z), p["paint"], vertices=48)
    for z in [0.55 + k * 0.3 for k in range(int((h - 0.8) / 0.3))]:  # seams
        m.cyl(r + 0.006, 0.02, (x, y, z), p["dark_steel"], vertices=48)
    if t >= 2:
        for z in (1.0, h - 0.6):
            m.cyl(r + 0.02, 0.06, (x, y, z), p["trim"], vertices=48)
    for z in platforms:
        m.ring(r + 0.24, r, z - 0.03, z, (x, y, 0), p["dark_steel"], n=40)
        for k in range(12):
            a = 2 * math.pi * k / 12
            m.rod((x + math.cos(a) * (r + 0.22), y + math.sin(a) * (r + 0.22), z),
                  (x + math.cos(a) * (r + 0.22), y + math.sin(a) * (r + 0.22), z + 0.2), 0.01, p["steel"], 6)
        m.torus(r + 0.22, 0.012, (x, y, z + 0.2), p["hazard"] if z == platforms[-1] else p["steel"])
    fx, fy = facing
    ladder(m, x + fx * (r + 0.05), y + fy * (r + 0.05), 0.3, (platforms[-1] if platforms else h) + 0.2, facing)


def build(m):
    p, t = m.p, m.tier
    W = 4.9
    m.plinth(W, W)
    D = 0.24
    m.box((W - 0.2, W - 0.2, D - 0.14), (0, 0, 0.14 + (D - 0.14) / 2), p["concrete"], 0.02)
    for k in range(-6, 7):  # expansion joints
        m.box((0.02, W - 0.3, 0.01), (k * 0.36, 0, D), p["dark_steel"], 0.002)

    ins = [nozzle(m, tile, side) for tile, side in FLUID if side == "south"]
    outs = [nozzle(m, tile, side) for tile, side in FLUID if side == "north"]

    # distillation columns at the back
    c1 = (-1.15, 0.95, 0.6, 3.7)
    c2 = (1.2, 1.05, 0.48, 3.1)
    column(m, *c1, platforms=(1.6, 2.9), facing=(1, -0.2))
    column(m, *c2, platforms=(1.4, 2.4), facing=(-1, -0.2))
    if t >= 4:  # a short stripper column between them
        column(m, 0.05, 1.75, 0.3, 2.0, platforms=(1.3,), facing=(0, -1))
    # overhead lines from the column tops down to the outputs
    for out, (cx, cy, r, h) in zip(outs, (c1, c1, c2)):
        top = h - 0.25 if out.x <= 0 else h - 0.3
        side = 1 if out.x > cx else -1
        m.pipe_path([(cx + side * r * 0.9, cy, top), (out.x, cy + 0.15, top), (out.x, out.y - 0.1, top),
                     (out.x, out.y - 0.1, NOZZLE_Z), tuple(out)], 0.07, p["pipe"])
        m.box((0.24, 0.24, 0.3), (out.x, out.y - 0.1, 0.38), p["dark_steel"], 0.02)  # valve
        m.cyl(0.12, 0.04, (out.x, out.y - 0.1, 0.58), p["paint"], vertices=20)

    # the fired heater at the front left
    hx, hy, hw, hd, hh = -1.0, -1.05, 1.7, 1.2, 1.15
    m.box((hw, hd, hh - D), (hx, hy, D + (hh - D) / 2), p["frame"], 0.04)
    m.box((hw + 0.06, hd + 0.06, 0.08), (hx, hy, hh), p["dark_steel"], 0.02)
    m.box((hw - 0.2, 0.04, 0.5), (hx, hy - hd / 2 - 0.005, 0.72), p["paint"], 0.015)
    for k in range(4):  # peep windows on the firebox
        x = hx - 0.6 + k * 0.4
        m.box((0.2, 0.05, 0.12), (x, hy - hd / 2 - 0.02, 0.5), p["fire"], 0.01)
        m.box((0.26, 0.06, 0.03), (x, hy - hd / 2 - 0.03, 0.575), p["dark_steel"], 0.006)
    m.box((hw - 0.3, 0.06, 0.05), (hx, hy - hd / 2 - 0.02, 0.32), p["hazard"], 0.005)
    # convection section and stack on the heater
    m.box((hw - 0.5, hd - 0.4, 0.5), (hx, hy + 0.1, hh + 0.25), p["paint_dark"], 0.03)
    m.cyl(0.18, 1.5, (hx + 0.35, hy + 0.15, hh + 0.5 + 0.75), p["steel"], vertices=24)
    m.cyl(0.21, 0.1, (hx + 0.35, hy + 0.15, hh + 2.0), p["dark_steel"], vertices=24)
    m.cyl(0.19, 0.12, (hx + 0.35, hy + 0.15, hh + 1.2), p["paint"], vertices=24)
    m.point("smoke", (hx + 0.35, hy + 0.15, hh + 2.1))
    # inputs into the heater, through the feed pumps
    for inner in ins:
        x = inner.x
        m.cyl(0.13, 0.32, (x, inner.y + 0.1, 0.42), p["paint_dark"], vertices=20)
        m.box((0.3, 0.2, 0.08), (x, inner.y + 0.1, 0.6), p["dark_steel"], 0.02)
    m.pipe_path([tuple(ins[0]), (ins[0].x, hy - hd / 2 - 0.05, NOZZLE_Z)], 0.07, p["pipe"])
    m.pipe_path([tuple(ins[1]), (ins[1].x, -1.3, NOZZLE_Z), (ins[1].x, -1.3, 0.85), (hx + hw / 2 + 0.05, -1.3, 0.85)],
                0.07, p["pipe"])
    # transfer line from the heater to the big column
    m.pipe_path([(hx - 0.3, hy + hd / 2, 0.9), (hx - 0.3, 0.2, 0.9), (c1[0], c1[1] - c1[2] - 0.02, 0.9)],
                0.09, p["pipe"])

    # pipe rack across the middle
    rz = 1.35
    for x in (-2.1, 2.1):
        for y in (-0.15, 0.25):
            m.box((0.08, 0.08, rz - D), (x, y, D + (rz - D) / 2), p["frame"], 0.01)
    m.box((4.3, 0.5, 0.06), (0, 0.05, rz), p["frame"], 0.015)
    for k, y in enumerate((-0.08, 0.06, 0.2)):
        m.rod((-2.15, y, rz + 0.08), (2.15, y, rz + 0.08), 0.05, p["pipe"] if k != 1 else p["paint_dark"])

    # flare stack at the front right
    fx, fy = 1.65, -1.45
    m.box((0.5, 0.5, 0.2), (fx, fy, D + 0.1), p["dark_steel"], 0.03)
    for a in range(3):
        ang = 2 * math.pi * a / 3 + 0.3
        m.rod((fx + 0.28 * math.cos(ang), fy + 0.28 * math.sin(ang), D), (fx, fy, 2.2), 0.018, p["frame"], 8)
    m.cyl(0.1, 2.3, (fx, fy, D + 1.15), p["steel"], vertices=20)
    m.cyl(0.14, 0.18, (fx, fy, D + 2.35), p["dark_steel"], vertices=20)
    m.cyl(0.11, 0.08, (fx, fy, D + 2.4), p["hazard"], vertices=20)
    m.pipe_path([(c2[0], c2[1] - c2[2], 0.6), (fx, 0.0, 0.6), (fx, fy + 0.1, 0.6)], 0.05, p["pipe"])
    tip = (fx, fy, D + 2.46)
    m.point("light", tip)
    flame(m, "flame", tip, size=1.3, lean=0.15)

    # control house at the front right, by the flare
    m.box((0.9, 0.7, 0.75), (0.7, -1.65, D + 0.37), p["paint"], 0.03)
    m.box((1.0, 0.8, 0.06), (0.7, -1.65, D + 0.77), p["dark_steel"], 0.02)
    m.box((0.5, 0.03, 0.22), (0.7, -2.005, D + 0.48), p["window"], 0.01)
    m.box((0.18, 0.03, 0.5), (0.35, -2.005, D + 0.28), p["dark_steel"], 0.01)
    m.status_lights([(0.95, -2.02, D + 0.65), (0.45, -2.02, D + 0.65), (1.05, -2.02, D + 0.3)], r=0.04)
    for cx, cy, r, h in (c1, c2):  # beacons on the column tops
        m.status_lights([(cx, cy - r * 0.3, h + 0.3)], r=0.04)

    # tier equipment
    m.corner_brackets(hw, hd, D, hh)
    m.straps(hw, hd, (0.45, hh - 0.1))
    if t >= 3:
        for k in (0, 1):
            m.sight_port((-1.75 + k * 1.5, hy - hd / 2 - 0.01, 0.9), r=0.09)
    if t >= 4:
        m.armour(1.0, 0.7, (hx - hw / 2 - 0.01, hy, 0.68), facing=(-1, 0, 0))
        m.armour(0.7, 0.5, (1.15, -1.65, D + 0.4), facing=(1, 0, 0))
        m.fins(hx - 0.6, hx + 0.6, hy + hd / 2 + 0.0, hh, hh + 0.45, count=8, facing=(0, 1, 0))
    if t >= 5:
        m.gold_trim(hw, hd, hh - 0.03)
        for cx, cy, r, h in (c1, c2):
            m.cyl(r + 0.03, 0.04, (cx, cy, h - 0.12), p["gold"], vertices=48)
        m.conduits([[(-2.15, -0.22, rz + 0.08), (2.15, -0.22, rz + 0.08)],
                    [(-2.1, -0.22, rz + 0.08), (-2.1, -0.22, D + 0.05)]], r=0.035)
    if t >= 6:
        for k, (cx, cy, r, h) in enumerate((c1, c2)):
            m.crystals((cx, cy, h + r * 0.4), count=4, size=0.36, seed=31 + k)
        m.core((0, 0.05, rz + 0.3), r=0.15, pulse=FRAMES)


FAMILY = {"key": "oil-refinery", "build": build, "directions": 4, "icon_view": (0, 45)}
