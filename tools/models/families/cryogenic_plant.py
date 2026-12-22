"""Cryogenic plant (5x5, 4 directions): an insulated cryostat column, clad in
quilted white panels and steel bands, stands at the heart of the deck; a
cold coil wound round its foot glows cryogenic blue, and a radiator with two
fans turns on its head. Three compressors at the front take the three inputs;
two caged glass tanks on the sides fill with the frosting product (recipe
tint); a header at the back feeds the three outputs. Frost gathers on the
cold pipes and caps.

Standard render (kit.render_building), 4 directions:
  fans    colour: the radiator fans (a third of a turn per loop)
  fluid   colour, recipe tint (primary): the product in the side tanks

Tiers: 1 steel and amber; 2 bronze brackets, straps and clamps; 3 sight
ports and blue lamps; 4 titanium armour on the compressors, fins on the
column and a third tank band; 5 gold trims and violet conduits up the
column; 6 cryonite crystals on the tank caps and a cyan core on the head.
"""

import math
import os
import random

from families import biochamber as organic
from families import chemical_plant as plant
from families import kit

FRAMES = 16
D = 0.3
CY = 0.0  # vessel centre (y): central, the plant turns four ways (inside its box, CLAUDE.md)
CR = 1.1  # vessel radius: the base game's big round cold vessel
CTOP = 1.12
# fluid connections from the prototype dump: inputs south (game y 2), outputs north
FLUID = [((-2, 2), "south"), ((0, 2), "south"), ((2, 2), "south"),
         ((-2, -2), "north"), ((0, -2), "north"), ((2, -2), "north")]
TANKS = (-1.45, 1.45)  # near the vessel: by the edges everything stays low
TR, T0, T1 = 0.24, 0.36, 0.58  # small and low: they stand near the edges


def materials():
    H = kit.H
    return {
        "quilt": H["material"]("cryo_quilt", (0.80, 0.84, 0.88), 0.0, 0.7, noise=0.12),
        "frost": H["material"]("cryo_frost", (0.86, 0.93, 1.0), 0.0, 0.85, noise=0.25),
        "ice": H["material"]("cryo_ice", (0.55, 0.78, 0.95), 0.0, 0.1, transmission=0.4),
        "cold": H["material"]("cryo_cold", (0.10, 0.32, 0.55), 0.3, 0.2, glow=(0.35, 0.78, 1.0),
                              cold=(0.16, 0.42, 0.62)),
        "fluid": H["material"]("cryo_fluid", (0.72, 0.78, 0.8), 0.0, 0.15, emit=((0.7, 0.78, 0.8), 0.05)),
        "glass": H["material"]("cryo_glass", (0.08, 0.12, 0.16), 0.3, 0.1),
        "bubble": H["material"]("cryo_bubble", (0.95, 0.97, 1.0), 0.0, 0.1),
    }


def frost(m, location, r, seed):
    """A crust of frost on a joint or a cap: a flat lumpy cake and a few lumps."""
    x, y, z = location
    organic.blob(m, r, location, m.c["frost"], seed=seed, amount=0.35, scale=(1, 1, 0.32), detail=3)
    rnd = random.Random(seed)
    for k in range(3):
        a = rnd.uniform(0, 2 * math.pi)
        organic.blob(m, r * 0.4, (x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), z + r * 0.12),
                     m.c["frost"], seed=seed + k + 1, amount=0.4, scale=(1, 1, 0.6), detail=2)


def icicles(m, x0, x1, y, z, count, seed):
    """Icicles hanging from a cold pipe or edge, from x0 to x1."""
    rnd = random.Random(seed)
    for k in range(count):
        x = x0 + (x1 - x0) * (k + rnd.uniform(0.2, 0.8)) / count
        h = rnd.uniform(0.07, 0.17)
        m.cone(0.018, 0.0, h, (x, y, z - h / 2), m.c["ice"], rotation=(math.pi, 0, 0), vertices=8)


def half_tube(m, r, z0, z1, centre, mat, n=24):
    """The back half (towards +y) of a tube: glass seen through, behind the contents."""
    import bmesh
    import bpy
    mesh = bpy.data.meshes.new("half_tube")
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(math.pi * k / n), r * math.sin(math.pi * k / n), z)) for k in range(n + 1)]
             for z in (z0, z1)]
    for k in range(n):
        bm.faces.new((rings[0][k], rings[0][k + 1], rings[1][k + 1], rings[1][k]))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("half_tube", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = centre
    return kit.H["finish"](obj, mat, 0, smooth=True)


def compressor(m, inner):
    """An input compressor over the nozzle: a motor block and a finned head."""
    p, t = m.p, m.tier
    x, y = inner.x * 0.72, inner.y + 0.55  # in from the edges: low everywhere near them
    m.box((0.55, 0.5, 0.24), (x, y, D + 0.12), p["paint"], 0.03)
    m.box((0.57, 0.52, 0.04), (x, y, D + 0.25), p["dark_steel"], 0.01)
    for k in range(3):  # cooling ribs on the head
        m.cyl(0.18, 0.02, (x, y, D + 0.29 + k * 0.035), p["frame"], vertices=24)
    m.cyl(0.12, 0.06, (x, y, D + 0.4), p["dark_steel"], vertices=20)
    m.box((0.4, 0.03, 0.06), (x, y - 0.29, D + 0.06), p["hazard"], 0.004)
    m.pipe_path([tuple(inner), (inner.x, inner.y + 0.08, plant.NOZZLE_Z), (x, y - 0.3, D + 0.1)], 0.07, p["pipe"])
    if t >= 2:
        m.cyl(0.09, 0.05, (x, inner.y + 0.08, D + 0.02), p["trim"], vertices=16)
    return (x, y + 0.26, D + 0.2)


def build(m):
    p, t = m.p, m.tier
    m.c = c = materials()
    W = 4.2  # in from the edges: the plant turns four ways, so every edge can be the back
    m.plinth(W, W)
    m.box((W - 0.16, W - 0.16, D - 0.14), (0, 0, 0.14 + (D - 0.14) / 2), p["frame"], 0.03)
    for k in range(-5, 6):  # grating ribs
        m.box((0.03, W - 0.4, 0.02), (k * 0.36, 0, D + 0.005), p["dark_steel"], 0.004)
    nozzles = {side: [] for side in ("north", "south")}
    for tile, side in FLUID:
        nozzles[side].append(plant.nozzle(m, tile, side))

    # the cryostat column: quilted insulation between steel bands, a frosted dome
    m.cyl(CR + 0.14, 0.12, (0, CY, D + 0.06), p["dark_steel"], vertices=64)
    m.cyl(CR, CTOP - D - 0.12, (0, CY, (D + 0.12 + CTOP) / 2), p["paint_dark"], vertices=64)
    panels = 16
    for k in range(panels):
        a = 2 * math.pi * (k + 0.5) / panels
        if abs(math.sin(a) + 1) < 0.25 and abs(math.cos(a)) < 0.2:
            continue  # the window
        for z0, z1 in ((D + 0.3, CTOP - 0.08),):
            m.box((0.07, 0.33, z1 - z0 - 0.04), ((CR + 0.03) * math.cos(a), CY + (CR + 0.03) * math.sin(a),
                                                 (z0 + z1) / 2), p["paint"], 0.03, rotation=(0, 0, a))
    for z in (D + 0.25, CTOP - 0.04):  # steel bands
        m.cyl(CR + 0.08, 0.07, (0, CY, z), p["frame"], vertices=64)
    m.lathe([(CR + 0.02, CTOP - 0.02), (CR * 0.85, CTOP + 0.18), (CR * 0.5, CTOP + 0.3), (0.0, CTOP + 0.33)],
            (0, CY, 0), p["paint"], n=56, cap_bottom=False)
    frost(m, (0.25, CY - 0.35, CTOP + 0.12), 0.32, 11)
    frost(m, (-0.4, CY + 0.2, CTOP + 0.1), 0.28, 12)
    # window on the front of the column, lit by the cold light
    wy = CY - CR - 0.02
    m.cyl(0.24, 0.08, (0, wy, 0.78), p["dark_steel"], axis="y", vertices=32)  # the round porthole
    m.cyl(0.18, 0.08, (0, wy - 0.02, 0.78), p["window"], axis="y", vertices=32)
    for z in ():
        m.box((0.4, 0.07, 0.04), (0, wy - 0.01, z), p["trim"] if t >= 2 else p["steel"], 0.006)

    # the radiator on the head, with its two fans (animated)
    m.box((1.5, 0.66, 0.2), (0, CY, CTOP + 0.3), p["frame"], 0.03)
    icicles(m, -0.7, 0.7, CY - 0.34, CTOP + 0.2, 9, 5)
    m.box((1.54, 0.7, 0.04), (0, CY, CTOP + 0.42), p["dark_steel"], 0.01)
    for k in range(9):
        m.box((0.02, 0.62, 0.16), (-0.7 + k * 0.175, CY, CTOP + 0.3), p["dark_steel"], 0.003)
    fans = m.anim("fans", "color", FRAMES)
    hubs = []
    for sx in (-1, 1):
        m.ring(0.29, 0.25, CTOP + 0.42, CTOP + 0.5, (sx * 0.38, CY, 0), p["paint"], n=40)
        m.cyl(0.05, 0.06, (sx * 0.38, CY, CTOP + 0.47), p["dark_steel"], vertices=12)
        hub = m.empty("fan", fans, location=(sx * 0.38, CY, CTOP + 0.46))
        hubs.append(hub)
        with m.under(hub):
            for k in range(5):
                a = 2 * math.pi * k / 5
                m.box((0.22, 0.07, 0.012), (0.12 * math.cos(a), 0.12 * math.sin(a), 0), p["steel"], 0.004,
                      rotation=(0.35, 0, a))
            m.cyl(0.05, 0.04, (0, 0, 0.01), p["trim"], vertices=12)

    def turn_fans(f):
        for hub in hubs:
            hub.rotation_euler = (0, 0, 2 * math.pi / 3 * f / FRAMES)
    m.anims["fans"]["set"] = turn_fans

    # the cold coil round the foot of the column and the window light (body glow)
    turns, z0, z1 = 3, D + 0.18, D + 0.42
    pts = []
    for j in range(turns * 24 + 1):
        a = 2 * math.pi * j / 24
        pts.append(((CR + 0.13) * math.cos(a), CY + (CR + 0.13) * math.sin(a), z0 + (z1 - z0) * j / (turns * 24)))
    m.pipe_path(pts, 0.028, c["cold"])
    m.cyl(0.16, 0.03, (0, wy - 0.05, 0.78), c["cold"], axis="y", vertices=32)

    # compressors at the front, their lines up into the column
    for inner in nozzles["south"]:
        top = compressor(m, inner)
        if abs(inner.x) > 0.5:
            m.pipe_path([top, (top[0], top[1], D + 0.75), (inner.x * 0.42, CY - 0.6, D + 0.75)], 0.055, p["pipe"])
            frost(m, (top[0], top[1], D + 0.75), 0.08, int(20 + inner.x))
        else:
            m.pipe_path([(top[0], top[1] - 0.1, D + 0.72), (0, CY - CR - 0.02, D + 0.72)], 0.055, p["pipe"])

    # the header at the back, risers to the outputs
    hy = 1.55
    m.pipe_path([(-2, hy, 0.5), (2, hy, 0.5)], 0.08, c["frost"])
    icicles(m, -1.9, 1.9, hy - 0.04, 0.44, 14, 3)
    for sx in (-1, 1):  # cold boxes under the header's ends
        m.box((0.6, 0.4, 0.24), (sx * 1.4, 1.75, D + 0.12), c["quilt"], 0.04)
        m.box((0.64, 0.44, 0.05), (sx * 1.4, 1.75, D + 0.26), p["frame"], 0.01)
    m.cyl(0.11, 0.05, (0, hy, 0.5), p["frame"], axis="x", vertices=20)
    for inner in nozzles["north"]:
        m.pipe_path([(inner.x, hy, 0.5), (inner.x, hy, plant.NOZZLE_Z), tuple(inner)], 0.07, p["pipe"])
        frost(m, (inner.x, hy, 0.55), 0.1, int(40 + inner.x))
        m.cyl(0.12, 0.1, (inner.x, hy, 0.42), p["dark_steel"], vertices=20)
    m.pipe_path([(0.0, CY + CR, 0.6), (0.0, hy, 0.6), (0.0, hy, 0.5)], 0.065, p["pipe"])

    # the side tanks in their cages (the product: animated, tinted)
    for x in TANKS:
        y = CY
        m.cyl(TR + 0.08, 0.18, (x, y, D + 0.09), p["dark_steel"], vertices=32)
        m.cyl(TR + 0.06, 0.12, (x, y, T1 + 0.06), p["frame"], vertices=32)
        m.cyl(TR * 0.6, 0.1, (x, y, T1 + 0.16), p["dark_steel"], vertices=24)
        # (no frost on the caps: by the edges everything stays low)
        half_tube(m, TR - 0.02, T0, T1, (x, y, 0), c["glass"])
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            m.rod((x + math.cos(a) * TR, y + math.sin(a) * TR, T0), (x + math.cos(a) * TR, y + math.sin(a) * TR, T1),
                  0.028, p["frame"], 8)
        bands = (T0 + 0.35, T1 - 0.35) if t < 4 else (T0 + 0.35, (T0 + T1) / 2, T1 - 0.35)
        for z in bands:
            m.torus(TR + 0.005, 0.02, (x, y, z), p["trim"] if t >= 2 else p["steel"])
        sx = 1 if x > 0 else -1
        m.pipe_path([(x - sx * 0.3, y, T1 - 0.1), (x - sx * 0.6, y, T1 - 0.1), (sx * (CR + 0.08), CY, T1 - 0.1)],
                    0.05, p["pipe"])
        m.pipe_path([(x, y + 0.3, D + 0.2), (x, 1.55, D + 0.2), (x * 1.1, 1.55, 0.5)], 0.05, p["pipe"])
        if t >= 6:
            m.crystals((x * 0.8, y - 0.55, D + 0.02), count=2, size=0.16, seed=int(70 + x))

    # the base game's big corrugated hoses, from the vessel down to the compressors
    hose = kit.H["material"]("cryo_hose", (0.42, 0.33, 0.2), 0.3, 0.6)
    for inner in nozzles["south"]:
        x0, y0 = inner.x * 0.72, inner.y + 0.55
        a = math.atan2(y0 - CY, x0)
        start = (CR * 0.98 * math.cos(a), CY + CR * 0.98 * math.sin(a), 0.75)
        pts = [start, ((start[0] + x0) / 2, (start[1] + y0) / 2, 0.85), (x0, y0 + 0.15, D + 0.42)]
        m.pipe_path(pts, 0.085, hose)
        for k in range(1, 6):
            u = k / 6
            px = start[0] + (x0 - start[0]) * u
            py = start[1] + (y0 + 0.15 - start[1]) * u
            pz = start[2] + (D + 0.42 - start[2]) * u + 0.15 * math.sin(math.pi * u)
            m.torus(0.09, 0.02, (px, py, pz), hose, rotation=(math.pi / 2, 0, a + math.pi / 2))

    # control panel on the front left, status lights
    px, py = -0.95, -1.15
    m.box((0.6, 0.3, 0.5), (px, py, D + 0.25), p["dark_steel"], 0.02)
    m.box((0.46, 0.03, 0.18), (px, py - 0.155, D + 0.32), p["window"], 0.008)
    m.box((0.6, 0.04, 0.04), (px, py - 0.155, D + 0.06), p["hazard"], 0.004)
    # a vent stack on the front right, breathing frost
    vx, vy = 0.95, -1.2
    m.cyl(0.2, 0.4, (vx, vy, D + 0.2), c["quilt"], vertices=24)
    for z in (D + 0.08, D + 0.36):
        m.cyl(0.22, 0.05, (vx, vy, z), p["frame"], vertices=24)
    m.cone(0.12, 0.07, 0.1, (vx, vy, D + 0.45), p["dark_steel"], vertices=16)
    frost(m, (vx, vy, D + 0.4), 0.15, 77)
    m.status_lights([(px, py - 0.16, D + 0.56), (px - 0.18, py - 0.16, D + 0.56), (px + 0.18, py - 0.16, D + 0.56)],
                    r=0.035)
    m.point("light", (0, CY, 1.2))

    # tier equipment
    m.corner_brackets(W - 0.16, W - 0.16, 0.15, D)
    if t >= 3:
        m.sight_port((0.55, CY - CR - 0.06, 0.85), r=0.1)
        m.sight_port((-0.55, CY - CR - 0.06, 0.85), r=0.1)
    if t >= 4:
        for inner in nozzles["south"]:
            m.armour(0.45, 0.18, (inner.x * 0.72, inner.y + 0.55 - 0.26, D + 0.12))
        for k in range(8):
            a = math.pi / 2 + (k - 3.5) * 0.18
            m.box((0.14, 0.025, 0.55), ((CR + 0.07) * math.cos(a), CY + (CR + 0.07) * math.sin(a), 0.7),
                  p["frame"], 0.004, rotation=(0, 0, a))
    if t >= 5:
        m.gold_trim(W - 0.16, W - 0.16, D - 0.02)
        m.torus(CR + 0.09, 0.024, (0, CY, CTOP - 0.02), p["gold"])
        m.torus(CR + 0.09, 0.024, (0, CY, D + 0.49), p["gold"])
        m.conduits([[(sx * (CR + 0.1) * 0.7071, CY - (CR + 0.1) * 0.7071, D + 0.5),
                     (sx * (CR + 0.1) * 0.7071, CY - (CR + 0.1) * 0.7071, CTOP - 0.05)] for sx in (-1, 1)], r=0.026)
    if t >= 6:
        m.core((0, CY, CTOP + 0.62), r=0.08)

    # the product in the side tanks (recipe tint)
    m.anim("fluid", "color", FRAMES)
    rnd = random.Random(5)
    bubbles = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 1), rnd.uniform(0.02, 0.035)) for _ in range(9)]
    level = T1 - 0.14
    for f, g in enumerate(m.frame_groups("fluid")):
        with m.under(g):
            for x in TANKS:
                wave = 0.015 * math.sin(2 * math.pi * f / FRAMES + x)
                m.cyl(TR - 0.04, level - T0 + wave, (x, CY, (T0 + level + wave) / 2), c["fluid"], vertices=32)
                for a, phase, s in bubbles:
                    h = (f / FRAMES + phase + 0.3 * x) % 1
                    organic.ball(m, s, (x + (TR - 0.06) * math.cos(a), CY + (TR - 0.06) * math.sin(a),
                                        T0 + 0.05 + h * (level - T0 - 0.08)), c["bubble"], segments=8)


FAMILY = {"key": "cryogenic-plant", "build": build, "directions": int(os.environ.get("GLEBA_DIRECTIONS", 4)), "icon_view": (0, 45)}
