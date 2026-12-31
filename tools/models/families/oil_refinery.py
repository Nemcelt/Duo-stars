"""Oil refinery (5x5, 4 directions), after the base game's: a crowd of fat
painted, riveted vessels. Two great distillation columns at the back, a
goose-neck as thick as a man arching between their tops; a slim crowned flare
whose flame burns while it works; a drum with a dark sight glass slung across
the middle; a row of round tanks along the front, one of them the fired
heater with its glowing peep windows and its chimney; curling pipes
everywhere between.

Tiers: 1 steel and amber bands; 2 bronze brackets, straps and column
rings; 3 sight ports and blue lights on the columns; 4 titanium armour on
the heater, fins and a third, short column; 5 gold trim and violet
conduits along the rack; 6 cryonite crystals on the column tops and a
cyan core in the rack.

Also the home of the flame shared with the burner furnaces.
"""

import math
import random

from families import duo_lights, kit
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
    m.cyl(r, h - 0.3, (x, y, 0.3 + (h - 0.3) / 2), p["paint"], vertices=48)
    m.sphere(r, (x, y, h), p["frame"], scale=(1, 1, 0.42))
    for k in range(12):  # lagging staves round the head, rivets
        a = 2 * math.pi * k / 12
        m.box((0.05, r * 0.36, 0.42), (x + (r + 0.01) * math.cos(a), y + (r + 0.01) * math.sin(a), h - 0.2), p["frame"], 0.012,
              rotation=(0, 0, a))
        m.sphere(0.022, (x + (r + 0.02) * math.cos(a), y + (r + 0.02) * math.sin(a), h - 0.55), p["steel"])
    m.cyl(0.07, 0.25, (x, y, h + r * 0.42 + 0.08), p["dark_steel"], vertices=16)
    m.cyl(r + 0.02, 0.12, (x, y, 0.75), p["frame"], vertices=48)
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

    # the Duo pair along the footing, lit at work: on the four sides, the refinery turns four ways
    duo_lights.footing(m.box, duo_lights.pair(kit.H["material"]), 2.31, D + 0.02,
                       ((duo_lights.FRONT, 0, 1.4), (duo_lights.EAST, 0, 3.6), (duo_lights.WEST, 0, 3.6),
                        (duo_lights.BACK, -1, 1.3), (duo_lights.BACK, 1, 1.3)), width=0.07, gap=0.12)
    ins = [nozzle(m, tile, side) for tile, side in FLUID if side == "south"]
    outs = [nozzle(m, tile, side) for tile, side in FLUID if side == "north"]

    # distillation columns at the back
    c1 = (0.35, 0.95, 0.66, 3.1)
    c2 = (-0.75, 1.15, 0.45, 2.7)
    c3 = (1.7, 1.05, 0.46, 1.9)
    column(m, *c1, platforms=(1.7,), facing=(1, -0.2))
    column(m, *c2, platforms=(), facing=(-1, -0.2))
    column(m, *c3, platforms=(1.45,), facing=(0.3, -1))
    if t >= 4:  # a short stripper column between them
        column(m, -1.45, 0.35, 0.3, 2.0, platforms=(), facing=(0, -1))
    # the goose-neck: a thick arch from the second column's head to the great one's
    arch = [(c2[0], c2[1], c2[3] - 0.1)] + [
        (c2[0] + (c1[0] - c2[0]) * (0.5 - 0.5 * math.cos(a)), c2[1] + (c1[1] - c2[1]) * (0.5 - 0.5 * math.cos(a)),
         3.15 + 0.55 * math.sin(a)) for a in [math.pi * k / 10 for k in range(11)]]
    m.pipe_path(arch, 0.24, p["pipe"])
    for k in (1, 4, 6, 8, 10):
        a, b = arch[k], arch[k + 1] if k + 1 < len(arch) else (arch[k][0], arch[k][1], arch[k][2] - 0.1)
        d = math.dist(a, b)
        m.rod(a, tuple(i + (j - i) * 0.09 / d for i, j in zip(a, b)), 0.29, p["dark_steel"], vertices=28)
    # lines from the columns down to the outputs, swept round their feet
    for out, (cx, cy, r, h) in zip(outs, (c2, c1, c3)):
        side = -1 if out.x < cx else 1
        m.pipe_path([(cx + side * r * 0.9, cy, 1.15), (out.x, cy + 0.25, 1.15), (out.x, out.y - 0.1, 0.95),
                     (out.x, out.y - 0.1, NOZZLE_Z), tuple(out)], 0.11, p["pipe"])
        m.box((0.28, 0.28, 0.3), (out.x, out.y - 0.1, 0.38), p["dark_steel"], 0.02)  # valve
        m.cyl(0.13, 0.04, (out.x, out.y - 0.1, 0.58), p["hazard"], vertices=20)

    # the fired heater: a round fat furnace at the front left
    hx, hy, hr, hh = -1.72, -0.75, 0.56, 1.45
    m.cyl(hr + 0.06, 0.16, (hx, hy, D + 0.08), p["dark_steel"], vertices=40)
    m.cyl(hr, hh - D, (hx, hy, D + (hh - D) / 2), p["paint"], vertices=48)
    m.sphere(hr, (hx, hy, hh), p["frame"], scale=(1, 1, 0.45))
    for z in (0.95, hh - 0.08):
        m.cyl(hr + 0.03, 0.08, (hx, hy, z), p["dark_steel"], vertices=48)
    for k in range(4):  # peep windows
        a = -math.pi / 2 + (k - 1.5) * 0.5
        c, s_ = math.cos(a), math.sin(a)
        m.box((0.05, 0.2, 0.24), (hx + hr * c, hy + hr * s_, 0.62), p["fire"], 0.01, rotation=(0, 0, a))
        m.box((0.07, 0.26, 0.05), (hx + (hr + 0.02) * c, hy + (hr + 0.02) * s_, 0.77), p["dark_steel"], 0.01, rotation=(0, 0, a))
    cx, cy = hx, hy + 0.3
    m.cyl(0.17, 1.3, (cx, cy, hh + 0.6), p["steel"], vertices=24)
    m.cyl(0.21, 0.1, (cx, cy, hh + 1.2), p["dark_steel"], vertices=24)
    m.point("smoke", (cx, cy, hh + 1.3))
    # the sight-glass drum slung across the middle
    dx, dy, dz = 0.05, -0.35, 1.25
    m.cyl(0.36, 1.5, (dx, dy, dz), p["paint"], axis="x", vertices=40)
    for sx in (-1, 1):
        m.sphere(0.36, (dx + sx * 0.75, dy, dz), p["frame"], scale=(0.5, 1, 1))
        m.cyl(0.39, 0.09, (dx + sx * 0.66, dy, dz), p["dark_steel"], axis="x", vertices=40)
        m.box((0.16, 0.5, dz - 0.4), (dx + sx * 0.5, dy, D + (dz - 0.4) / 2), p["dark_steel"], 0.02)
    m.box((0.9, 0.06, 0.3), (dx, dy - 0.3, dz + 0.22), p["frame"], 0.02, rotation=(-0.65, 0, 0))
    m.box((0.76, 0.06, 0.2), (dx, dy - 0.32, dz + 0.235), p["window"], 0.01, rotation=(-0.65, 0, 0))
    # the row of tanks along the front
    for x, y, r, h, mat in ((-0.85, -1.45, 0.42, 1.15, p["paint"]), (-0.05, -1.3, 0.31, 0.95, p["bronze"]),
                            (0.7, -1.5, 0.42, 1.2, p["paint_dark"])):
        m.cyl(r + 0.04, 0.1, (x, y, D + 0.05), p["dark_steel"], vertices=36)
        m.cyl(r, h - D, (x, y, D + (h - D) / 2), mat, vertices=40)
        m.sphere(r, (x, y, h), p["frame"], scale=(1, 1, 0.45))
        for z in (0.5, h - 0.08):
            m.cyl(r + 0.02, 0.05, (x, y, z), p["dark_steel"], vertices=40)
        m.cyl(0.08, 0.16, (x, y, h + r * 0.45), p["steel"], vertices=16)
        for k in range(8):
            a = 2 * math.pi * k / 8
            m.sphere(0.02, (x + (r + 0.02) * math.cos(a), y + (r + 0.02) * math.sin(a), h - 0.2), p["steel"])
    # feed pumps on the inputs, pipes curling up into the tanks and the heater
    for inner, x in zip(ins, (-0.85, 0.62)):
        m.cyl(0.17, 0.36, (inner.x, inner.y + 0.12, 0.42), p["paint_dark"], axis="x", vertices=24)
        m.pipe_path([tuple(inner), (inner.x, inner.y + 0.12, NOZZLE_Z)], 0.09, p["pipe"])
        m.pipe_path([(inner.x, inner.y + 0.1, 0.5), (inner.x, inner.y + 0.2, 0.8), (x, -1.5, 0.8)], 0.08, p["pipe"])
    for path in ([(-0.85, -1.45, 1.25), (-0.85, -1.1, 1.4), (-1.3, -0.85, 1.4)],
                 [(-0.85, -1.2, 0.75), (-0.75, -0.8, 0.9), (-0.7, -0.35, 1.25)],
                 [(0.62, -1.5, 1.28), (0.62, -1.0, 1.42), (0.5, -0.4, 1.6)],
                 [(0.0, -1.35, 1.0), (0.1, -0.95, 1.05), (0.1, -0.7, 1.1)],
                 [(-1.7, -0.2, 1.1), (-1.5, 0.5, 1.3), (-1.15, 1.0, 1.3)],
                 [(0.8, -0.35, 1.25), (1.15, 0.0, 1.35), (1.05, 0.7, 1.5)],
                 [(0.85, 0.55, 2.1), (1.2, 0.6, 2.2), (1.65, 0.85, 1.95)]):
        m.pipe_path(path, 0.1, p["pipe"])
        for q in (path[0], path[-1]):
            m.sphere(0.13, q, p["dark_steel"])

    # flare stack at the front right
    fx, fy = -1.95, 1.15
    m.box((0.5, 0.5, 0.2), (fx, fy, D + 0.1), p["dark_steel"], 0.03)
    for a in range(3):
        ang = 2 * math.pi * a / 3 + 0.3
        m.rod((fx + 0.28 * math.cos(ang), fy + 0.28 * math.sin(ang), D), (fx, fy, 2.2), 0.018, p["frame"], 8)
    m.cyl(0.15, 2.3, (fx, fy, D + 1.15), p["paint_dark"], vertices=20)
    m.cyl(0.21, 0.2, (fx, fy, D + 2.33), p["dark_steel"], vertices=20)
    m.ring(0.42, 0.34, D + 1.55, D + 1.63, (fx, fy, 0), p["dark_steel"], n=32)  # the gallery
    for k in range(8):  # the crown's teeth, the gallery's spokes
        a = 2 * math.pi * k / 8
        m.box((0.05, 0.07, 0.16), (fx + 0.2 * math.cos(a), fy + 0.2 * math.sin(a), D + 2.48), p["frame"], 0.01, rotation=(0, 0, a))
        m.rod((fx, fy, D + 1.59), (fx + 0.38 * math.cos(a), fy + 0.38 * math.sin(a), D + 1.59), 0.025, p["frame"], 8)
    m.pipe_path([(c2[0] - 0.4, c2[1], 0.6), (fx, fy, 0.6)], 0.09, p["pipe"])
    tip = (fx, fy, D + 2.46)
    m.point("light", tip)
    flame(m, "flame", tip, size=1.3, lean=0.15)

    # control house at the front right
    m.box((0.85, 0.9, 0.75), (1.75, -1.5, D + 0.37), p["paint"], 0.04)
    m.box((0.92, 0.97, 0.07), (1.75, -1.5, D + 0.77), p["dark_steel"], 0.02)
    m.box((0.5, 0.03, 0.22), (1.75, -1.96, D + 0.5), p["window"], 0.01)
    m.box((0.6, 0.03, 0.05), (1.75, -1.96, D + 0.12), p["hazard"], 0.005)
    m.cyl(0.24, 0.12, (1.75, -1.4, D + 0.86), p["frame"], vertices=28)  # roof fan
    m.cyl(0.19, 0.03, (1.75, -1.4, D + 0.92), p["black"], vertices=28)
    m.status_lights([(1.5, -1.97, D + 0.28), (1.75, -1.97, D + 0.28), (2.0, -1.97, D + 0.28)], r=0.04)
    for x, y, r, h in (c1, c3):  # beacons on the column tops
        m.status_lights([(x, y - r * 0.3, h + 0.3)], r=0.04)

    # tier equipment
    if t >= 2:
        for z in (0.78, hh - 0.2):
            m.cyl(hr + 0.035, 0.05, (hx, hy, z), p["trim"], vertices=48)
        for sx in (-1, 1):
            m.cyl(0.38, 0.06, (dx + sx * 0.35, dy, dz), p["trim"], axis="x", vertices=40)
    if t >= 3:
        for a in (-2.4, -0.75):
            m.sight_port((hx + (hr + 0.01) * math.cos(a), hy + (hr + 0.01) * math.sin(a), 1.12), r=0.09,
                         facing=(math.cos(a), math.sin(a), 0))
    if t >= 4:
        m.armour(0.6, 0.5, (1.75 + 0.43, -1.5, D + 0.4), facing=(1, 0, 0))
        for k in range(5):
            m.cyl(c3[2] + 0.06, 0.03, (c3[0], c3[1], 0.95 + 0.09 * k), p["titanium"], vertices=48)
    if t >= 5:
        for x, y, r, h in (c1, c2, c3):
            m.cyl(r + 0.035, 0.05, (x, y, h - 0.46), p["gold"], vertices=48)
        m.conduits([[(-0.72, dy - 0.25, dz + 0.27), (0.82, dy - 0.25, dz + 0.27)],
                    [(1.28, -1.97, D + 0.7), (2.2, -1.97, D + 0.7)]], r=0.035)
    if t >= 6:
        for k, (x, y, r, h) in enumerate((c1, c3)):
            m.crystals((x + 0.1, y - 0.1, h + r * 0.35), count=4, size=0.36, seed=31 + k)
        m.core((dx, dy, dz + 0.5), r=0.15, pulse=FRAMES)


FAMILY = {"key": "oil-refinery", "build": build, "directions": 4, "icon_view": (0, 45)}
