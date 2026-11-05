"""Chemical plant (3x3, 4 directions): a domed reactor vessel whose stirrer
drive turns on top, fed by the two inputs at the back; two caged glass
tanks at the front, over the two outputs, fill with the bubbling product
(tinted with the recipe colour) while it works.

Tiers: 1 steel and amber, one drive wheel; 2 bronze brackets, straps and
pipe clamps; 3 sight ports and blue lights; 4 titanium armour, fins and a
second drive wheel; 5 gold trim and violet conduits round the vessel;
6 cryonite crystals on the tank caps and a cyan core on the drive.

Also the home of the pipe helpers shared with the oil refinery.
"""

import math
import random

from mathutils import Vector

from families import kit

FRAMES = 16
NOZZLE_Z = 0.3  # height of a nozzle's axis: vanilla pipes meet it there
SIDES = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
# fluid connections from the prototype dump: tile (x, y in game, y down) and side
FLUID = [((-1, -1), "north"), ((1, -1), "north"), ((-1, 1), "south"), ((1, 1), "south")]


def nozzle(m, tile, side, reach=0.5):
    """A flanged pipe stub at a fluid connection, reaching the building edge;
    returns its inner end (model space)."""
    p = m.p
    x, y = tile[0], -tile[1]
    dx, dy = SIDES[side]
    edge = Vector((x + dx * reach, y + dy * reach, NOZZLE_Z))
    inner = Vector((x, y, NOZZLE_Z))
    axis = "y" if dy else "x"
    m.cyl(0.13, (edge - inner).length, tuple((edge + inner) / 2), p["pipe"], axis=axis, vertices=24)
    m.cyl(0.19, 0.06, tuple(edge - Vector((dx, dy, 0)) * 0.04), p["dark_steel"], axis=axis, vertices=24)
    for k in range(6):  # flange bolts
        a = 2 * math.pi * k / 6
        o = Vector((math.cos(a) * 0.155 * abs(dy), math.cos(a) * 0.155 * abs(dx), math.sin(a) * 0.155))
        m.sphere(0.018, tuple(edge - Vector((dx, dy, 0)) * 0.075 + o), p["steel"])
    if m.tier >= 2:  # bronze clamp
        m.cyl(0.145, 0.05, tuple(edge - Vector((dx, dy, 0)) * 0.22), p["trim"], axis=axis, vertices=24)
    return inner


def build(m):
    p, t = m.p, m.tier
    W = 2.9
    m.plinth(W, W)
    # deck
    D = 0.3
    m.box((W - 0.16, W - 0.16, D - 0.14), (0, 0, 0.14 + (D - 0.14) / 2), p["frame"], 0.03)
    for k in range(-3, 4):  # grating ribs
        m.box((0.03, W - 0.4, 0.02), (k * 0.36, 0, D + 0.005), p["dark_steel"], 0.004)

    # pipes: inputs at the back go up into the vessel, the tanks drain to the outputs
    ins = [nozzle(m, tile, side) for tile, side in FLUID if side == "north"]
    outs = [nozzle(m, tile, side) for tile, side in FLUID if side == "south"]

    # the reactor vessel, a little behind the centre
    vx, vy = 0, 0.22
    R = 0.66
    m.cyl(R + 0.08, 0.14, (vx, vy, D + 0.07), p["dark_steel"], vertices=48)
    m.lathe([(R, D + 0.1), (R, 1.25), (R * 0.95, 1.42), (R * 0.75, 1.56), (R * 0.4, 1.66), (0.18, 1.69)],
            (vx, vy, 0), p["paint"], n=56, cap_bottom=False)
    for z in (0.62, 1.05):
        m.cyl(R + 0.03, 0.06, (vx, vy, z), p["steel"], vertices=56)
    m.rivets((vx - 0.4, vy - R + 0.04, 0.68), (vx + 0.4, vy - R + 0.04, 0.68), 6, (0, -1, 0), p["steel"], r=0.02)
    m.cyl(0.17, 0.06, (vx, vy - R * 0.72, 1.5), p["dark_steel"], vertices=24).rotation_euler = (math.radians(-50), 0, 0)
    m.cyl(0.13, 0.08, (vx, vy - R * 0.74, 1.51), p["frame"], vertices=24).rotation_euler = (math.radians(-50), 0, 0)
    m.rod((vx + 0.3, vy - R + 0.04, 0.45), (vx + 0.3, vy - R + 0.04, 1.15), 0.025, p["window"])
    for z in (0.45, 1.15):
        m.box((0.08, 0.08, 0.05), (vx + 0.3, vy - R + 0.05, z), p["dark_steel"], 0.01)
    for x, inner in zip((-1, 1), ins):  # feed pipes rising behind the vessel
        top = (inner.x * 0.55, vy + 0.5, 1.15)
        m.pipe_path([tuple(inner), (inner.x, inner.y - 0.15, NOZZLE_Z), (inner.x, vy + 0.62, NOZZLE_Z),
                     (inner.x, vy + 0.62, 1.15), top], 0.07, p["pipe"])
        m.cyl(0.11, 0.24, (inner.x, inner.y - 0.12, 0.42), p["dark_steel"], vertices=20)  # feed pump
        m.box((0.2, 0.16, 0.12), (inner.x, inner.y - 0.12, 0.6), p["paint_dark"], 0.02)
        if t >= 2:
            m.cyl(0.09, 0.05, (inner.x, vy + 0.62, 0.8), p["trim"], vertices=20)

    # stirrer drive on the dome: gearbox, motor, and the turning wheel(s)
    m.cyl(0.2, 0.2, (vx, vy, 1.76), p["dark_steel"], vertices=32)
    m.box((0.3, 0.22, 0.2), (vx + 0.3, vy, 1.74), p["frame"], 0.03)  # motor
    for k in range(5):
        m.box((0.31, 0.012, 0.16), (vx + 0.3, vy - 0.115, 1.74 - 0.06 + k * 0.03), p["dark_steel"], 0.002)
    wheels = 2 if t >= 4 else 1
    for w in range(wheels):
        z = 1.9 + 0.13 * w
        drive = m.spin(f"drive{w}" if w else "drive", FRAMES, turns=(1 / 3) * (1 if w == 0 else -1),
                       location=(vx, vy, z))
        with m.under(drive):
            m.cyl(0.4 - 0.08 * w, 0.05, (0, 0, 0), p["steel"], vertices=40)
            m.torus(0.4 - 0.08 * w, 0.025, (0, 0, 0.0), p["paint_dark"])
            m.cyl(0.08, 0.1, (0, 0, 0.02), p["trim"], vertices=20)
            for k in range(3):
                a = 2 * math.pi * k / 3
                m.box((0.36 - 0.08 * w, 0.07, 0.05), (math.cos(a) * 0.19, math.sin(a) * 0.19, 0.035),
                      p["paint_dark"], 0.01, rotation=(0, 0, a))
                m.cyl(0.05, 0.07, (math.cos(a) * (0.33 - 0.08 * w), math.sin(a) * (0.33 - 0.08 * w), 0.04), p["hazard"], vertices=12)
            if t >= 6 and w == wheels - 1:
                m.core((0, 0, 0.18), r=0.08)

    # the glass tanks over the outputs, in their cages
    TR, T0, T1 = 0.3, D + 0.16, 1.28
    for inner in outs:
        x, y = inner.x, -0.82
        m.cyl(TR + 0.06, 0.16, (x, y, D + 0.08), p["dark_steel"], vertices=32)
        m.cyl(TR + 0.05, 0.1, (x, y, T1 + 0.05), p["frame"], vertices=32)
        m.cyl(TR * 0.6, 0.1, (x, y, T1 + 0.14), p["dark_steel"], vertices=24)
        # the back of the glass: dark, so an empty tank still reads as glass
        m.lathe([(TR - 0.02, T0), (TR - 0.02, T1)], (x, y, 0), p["window"], n=32, cap_bottom=False)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            m.rod((x + math.cos(a) * TR, y + math.sin(a) * TR, T0), (x + math.cos(a) * TR, y + math.sin(a) * TR, T1),
                  0.025, p["frame"], 8)
        for z in (T0 + 0.3, T1 - 0.3):
            m.torus(TR + 0.005, 0.018, (x, y, z), p["trim"] if t >= 2 else p["steel"])
        # drain to the output nozzle and the line from the vessel
        m.pipe_path([(x, y, D + 0.1), (x, y - 0.3, NOZZLE_Z), tuple(inner)], 0.065, p["pipe"])
        m.pipe_path([(x, y, T1 + 0.18), (x, y, T1 + 0.3), (x * 0.5, vy - 0.2, T1 + 0.3), (x * 0.4, vy - 0.4, 1.2)],
                    0.05, p["pipe"])
        if t >= 6:
            m.crystals((x + 0.05, y, T1 + 0.2), count=3, size=0.24, seed=int(17 + x))

    # control box between the tanks
    m.box((0.5, 0.2, 0.42), (0, -1.1, D + 0.21), p["dark_steel"], 0.02)
    m.box((0.36, 0.03, 0.14), (0, -1.21, D + 0.28), p["window"], 0.008)
    m.box((0.46, 0.04, 0.04), (0, -1.21, D + 0.06), p["hazard"], 0.004)
    m.status_lights([(0, -1.21, D + 0.48), (-0.14, -1.21, D + 0.48), (0.14, -1.21, D + 0.48)], r=0.035)
    # side cabinets
    for sx in (-1, 1):
        m.box((0.34, 0.9, 0.5), (sx * 1.18, 0.3, D + 0.25), p["paint"], 0.03)
        m.box((0.36, 0.92, 0.04), (sx * 1.18, 0.3, D + 0.5), p["dark_steel"], 0.01)
        for k in range(3):
            m.box((0.02, 0.6, 0.03), (sx * 1.355, 0.3, D + 0.15 + k * 0.1), p["dark_steel"], 0.004)
    m.point("light", (vx, vy, 1.4))

    # tier equipment
    m.corner_brackets(W - 0.16, W - 0.16, 0.15, D)
    if t >= 2:
        for z in (0.45, 1.2):
            m.torus(R + 0.02, 0.025, (vx, vy, z), p["trim"])
    if t >= 3:
        m.sight_port((vx, vy - R - 0.01, 0.85), r=0.1)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.8, 0.4, (sx * 1.35, 0.3, D + 0.25), facing=(sx, 0, 0))
        m.fins(-0.4, 0.4, vy + R + 0.02, 0.5, 1.1, count=6, facing=(0, 1, 0))
    if t >= 5:
        m.torus(R * 0.76, 0.022, (vx, vy, 1.55), p["gold"])
        m.gold_trim(W - 0.16, W - 0.16, D - 0.02)
        m.conduits([[(vx - R - 0.04, vy, 0.4), (vx - R - 0.04, vy, 1.2), (vx - R * 0.8, vy, 1.4)],
                     [(vx + R + 0.04, vy, 0.4), (vx + R + 0.04, vy, 1.2), (vx + R * 0.8, vy, 1.4)]], r=0.03)

    # working: the tanks fill with the bubbling product (recipe tint)
    m.anim("liquid", "color", FRAMES)
    liquid = H_material(m, "chem_liquid", (0.62, 0.62, 0.6))
    bubble = H_material(m, "chem_bubble", (0.9, 0.9, 0.9))
    rnd = random.Random(5)
    bubbles = [(rnd.uniform(-2.7, -0.45), 0, rnd.uniform(0, 1), rnd.uniform(0.022, 0.04))
               for _ in range(9)]
    level = T1 - 0.12
    for f, g in enumerate(m.frame_groups("liquid")):
        with m.under(g):
            for inner in outs:
                x, y = inner.x, -0.82
                wave = 0.015 * math.sin(2 * math.pi * f / FRAMES + x)
                m.cyl(TR - 0.035, level - T0 + wave, (x, y, (T0 + level + wave) / 2), liquid, vertices=32)
                for a, r, phase, s in bubbles:
                    h = (f / FRAMES + phase + 0.37 * x) % 1
                    m.sphere(s, (x + (TR - 0.05) * math.cos(a), y + (TR - 0.05) * math.sin(a),
                                 T0 + 0.05 + h * (level - T0 - 0.08)), bubble)


def H_material(m, name, color):
    """A pale glossy liquid: the recipe tint colours it in game."""
    return kit.H["material"](name, color, 0.0, 0.18, emit=(color, 0.05))


FAMILY = {"key": "chemical-plant", "build": build, "directions": 4, "icon_view": (0, 45)}
