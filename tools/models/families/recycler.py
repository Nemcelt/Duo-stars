"""Recycler (2x4, 4 directions, output at the north end), after the base
game's: a long low machine. At the south end a wide ribbed crusher drum under a
sloped painted hood, and a small boiler pot beside it; in the middle an open
frame where two toothed rollers turn against each other between painted
triangular side plates; at the north end a gearbox and a fat chimney either
side of the conveyor that carries the scrap to the output chute, under a small
Fulgoran holmium magnet drum. Working, the drum, the rollers and the magnet
turn, the scrap moves and the magnet sparks pink.

Tiers: 1 steel and amber; 2 bronze collars and straps; 3 sight port and blue
lights; 4 titanium armour on the side plates, fins on the hood and a second
magnet drum; 5 gold trim and violet conduits along the frame; 6 cryonite
crystals on the gearbox and a cyan core on the magnet.
"""

import math
import random

from families import duo_lights, kit
from families.foundry import planet

FRAMES = 16
WX, WY = 1.4, 3.4  # collision box
DECK = 0.24
CRUSH = (0.2, -1.22, 0.56, 0.36, 0.8)  # crusher drum: x, y, z, radius, width
ROLLERS = (-0.42, -0.08)  # toothed rollers (y)
ROLL_Z = 0.62
BELT_Z, BELT_W = 0.46, 0.5
BELT_Y0, BELT_Y1 = 0.12, 1.3
DRUM = (0.5, 0.86)  # magnet drum (y, z)
DRUM2 = (0.92, 0.82)
CHIMNEY = (0.45, 1.12)


def base(m, q):
    p, t = m.p, m.tier
    m.box((WX - 0.04, WY - 0.04, 0.12), (0, 0, 0.06), p["dark_steel"], 0.04)
    m.box((WX - 0.16, WY - 0.16, DECK - 0.12), (0, 0, 0.12 + (DECK - 0.12) / 2), p["frame"], 0.03)
    for sx in (-1, 1):  # painted side rails, a hose along each
        m.box((0.05, WY - 0.5, 0.1), (sx * (WX / 2 - 0.05), 0, 0.18), p["paint"], 0.012)
        for k in range(16):
            m.cyl(0.05, 0.05, (sx * 0.63, -0.72 + k * 0.095, DECK + 0.05), p["copper"] if k % 2 else p["dark_steel"], axis="y",
                  vertices=14)
    # the Duo pair along both sides, lit at work
    duo_lights.footing(m.box, duo_lights.pair(kit.H["material"]), 0.665, 0.25,
                       ((duo_lights.EAST, 0, WY - 0.6), (duo_lights.WEST, 0, WY - 0.6)), width=0.05, gap=0.07)
    if t >= 2:
        m.box((WX, WY, 0.03), (0, 0, 0.115), p["trim"], 0.01)
    fy = -WY / 2 + 0.05
    m.box((0.5, 0.05, 0.08), (0.2, fy, 0.18), p["hazard"], 0.01)
    m.status_lights([(-0.45, fy - 0.01, 0.18), (-0.3, fy - 0.01, 0.18), (-0.6, fy - 0.01, 0.18)], r=0.028)


def crusher(m, q):
    """The housing round the crusher drum: cheeks, a sloped hood behind it, the boiler pot."""
    p, t = m.p, m.tier
    x, y, z, r, w = CRUSH
    for sx in (-1, 1):
        cx = x + sx * (w / 2 + 0.05)
        m.box((0.07, 0.62, 0.4), (cx, y + 0.02, DECK + 0.18), p["dark_steel"], 0.03)
        m.cyl(0.2, 0.1, (cx, y, z), p["frame"], axis="x", vertices=28)
        m.cyl(0.09, 0.13, (cx, y, z), p["trim"], axis="x", vertices=20)
    # the hood: a painted plate sloping up behind the drum, then down to the rollers
    m.box((w + 0.06, 0.46, 0.06), (x, y + 0.46, z + 0.27), p["paint"], 0.02, rotation=(-0.25, 0, 0))
    m.box((w + 0.06, 0.06, 0.52), (x, y + 0.66, z - 0.04), p["paint_dark"], 0.02)
    m.box((w + 0.1, 0.07, 0.07), (x, y + 0.24, z + 0.33), p["hazard"], 0.012)
    m.rivets((x - 0.34, y + 0.6, z + 0.26), (x + 0.34, y + 0.6, z + 0.26), 6, (0, 0, 1), p["steel"], r=0.02)
    # the boiler pot, front left
    bx, by = -0.46, -1.3
    m.cyl(0.2, 0.1, (bx, by, DECK + 0.05), p["dark_steel"], vertices=28)
    m.cyl(0.17, 0.34, (bx, by, DECK + 0.24), p["paint_dark"], vertices=28)
    m.torus(0.175, 0.02, (bx, by, DECK + 0.22), p["trim"])
    m.sphere(0.17, (bx, by, DECK + 0.41), p["bronze"], scale=(1, 1, 0.6))
    m.cyl(0.06, 0.12, (bx, by, DECK + 0.54), p["dark_steel"], vertices=16)
    m.pipe_path([(bx, by, DECK + 0.6), (bx, by + 0.36, DECK + 0.6), (bx, by + 0.52, DECK + 0.2)], 0.045, p["copper"])
    m.point("light", (0, -0.5, 1.0))
    if t >= 3:
        m.sight_port((bx, by - 0.17, DECK + 0.26), r=0.05)
    if t >= 4:
        for k in range(6):
            m.box((0.03, 0.34, 0.07), (x - 0.32 + k * 0.128, y + 0.46, z + 0.33), p["titanium"], 0.005, rotation=(-0.25, 0, 0))
    if t >= 5:
        m.box((w + 0.08, 0.035, 0.03), (x, y + 0.68, z + 0.23), p["gold"], 0.006)


def frame(m, q):
    """The open frame over the rollers: triangular side plates with a round port, beams."""
    p, t = m.p, m.tier
    from families import transport_belt as tb
    import bmesh
    yc = -0.25
    for sx in (-1, 1):
        bm = bmesh.new()
        outline = [(yc - 0.42, DECK), (yc + 0.42, DECK), (yc + 0.14, ROLL_Z + 0.3), (yc - 0.14, ROLL_Z + 0.3)]
        a = [bm.verts.new((sx * 0.5, y, z)) for y, z in outline]
        b = [bm.verts.new((sx * 0.57, y, z)) for y, z in outline]
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(a)
        bm.faces.new(b[::-1])
        tb.obj_from_bmesh(bm, "side", p["paint"], 0.015)
        m.cyl(0.14, 0.05, (sx * 0.585, yc, DECK + 0.24), p["frame"], axis="x", vertices=28)
        m.cyl(0.09, 0.06, (sx * 0.59, yc, DECK + 0.24), p["black"], axis="x", vertices=24)
        for y in ROLLERS:
            m.cyl(0.07, 0.05, (sx * 0.59, y, ROLL_Z), p["dark_steel"], axis="x", vertices=16)
        if t >= 4:
            m.box((0.025, 0.4, 0.09), (sx * 0.585, yc, DECK + 0.07), p["titanium"], 0.006)
        if t >= 5:
            m.conduits([[(sx * 0.6, yc - 0.4, DECK + 0.03), (sx * 0.6, yc - 0.15, ROLL_Z + 0.26), (sx * 0.6, yc + 0.15, ROLL_Z + 0.26),
                         (sx * 0.6, yc + 0.4, DECK + 0.03)]], r=0.018)
    m.box((1.0, 0.7, 0.04), (0, yc, DECK + 0.06), p["black"], 0.0)  # dark throat under the rollers
    for y in (yc - 0.1, yc + 0.1):
        m.rod((-0.54, y, ROLL_Z + 0.31), (0.54, y, ROLL_Z + 0.31), 0.03, p["frame"], vertices=12)
    m.box((0.2, 0.3, 0.14), (-0.32, yc, ROLL_Z + 0.36), p["trim"] if t >= 2 else p["dark_steel"], 0.03)
    m.rod((-0.3, yc, ROLL_Z + 0.42), (-0.42, 0.62, 0.95), 0.03, p["silver"], vertices=12)


def north_end(m, q):
    """Conveyor and chute, the gearbox on its west side, the chimney on its east side."""
    p, t = m.p, m.tier
    length = BELT_Y1 - BELT_Y0
    mid = (BELT_Y0 + BELT_Y1) / 2
    m.box((BELT_W, length, 0.05), (0, mid, BELT_Z), p["rubber"], 0.01)
    for sx in (-1, 1):
        m.box((0.05, length, 0.2), (sx * (BELT_W / 2 + 0.03), mid, BELT_Z), p["paint_dark"], 0.012)
    y0, y1 = BELT_Y1, WY / 2 - 0.02
    slope = math.atan2(0.14, y1 - y0)
    m.box((BELT_W + 0.04, y1 - y0 + 0.06, 0.04), (0, (y0 + y1) / 2, BELT_Z - 0.08), p["steel"], 0.01, rotation=(-slope, 0, 0))
    m.box((BELT_W + 0.16, 0.07, 0.1), (0, y1 - 0.03, BELT_Z - 0.2), p["hazard"], 0.01)
    # gearbox, painted panel on its top
    gx, gy = -0.47, 1.12
    m.box((0.38, 0.7, 0.44), (gx, gy, DECK + 0.2), p["dark_steel"], 0.04)
    m.box((0.3, 0.58, 0.05), (gx, gy, DECK + 0.44), p["paint"], 0.02)
    for k in range(4):
        m.box((0.2, 0.03, 0.02), (gx, gy - 0.15 + k * 0.08, DECK + 0.475), p["dark_steel"], 0.003)
    m.cyl(0.13, 0.36, (gx, 0.58, DECK + 0.2), p["paint"], axis="y", vertices=24)
    for k in range(4):
        m.cyl(0.14, 0.025, (gx, 0.46 + k * 0.08, DECK + 0.2), p["steel"], axis="y", vertices=24)
    # the fat chimney
    cx, cy = CHIMNEY
    r0 = 0.24
    m.cyl(r0 + 0.02, 0.1, (cx - 0.04, cy, DECK + 0.05), p["dark_steel"], vertices=32)
    m.lathe([(r0, DECK + 0.08), (r0, DECK + 0.32), (0.17, DECK + 0.5), (0.13, DECK + 0.7), (0.12, DECK + 1.05)], (cx - 0.04, cy, 0),
            p["frame"], n=36)
    m.cyl(r0 + 0.012, 0.12, (cx - 0.04, cy, DECK + 0.2), p["paint"], vertices=32)
    m.cyl(0.155, 0.06, (cx - 0.04, cy, DECK + 0.68), p["trim"] if t >= 2 else p["dark_steel"], vertices=28)
    m.cyl(0.15, 0.16, (cx - 0.04, cy, DECK + 1.05), p["bronze"], vertices=28)
    m.cyl(0.11, 0.02, (cx - 0.04, cy, DECK + 1.135), p["black"], vertices=24)
    m.pipe_path([(0.45, 0.4, DECK + 0.1), (0.45, 0.4, DECK + 0.34), (0.45, 0.85, DECK + 0.34)], 0.06, p["copper"])
    if t >= 5:
        m.torus(r0 + 0.016, 0.014, (cx - 0.04, cy, DECK + 0.285), p["gold"])
    if t >= 6:
        m.crystals((gx, gy + 0.2, DECK + 0.46), count=3, size=0.2, seed=33)
    # magnet bearings over the conveyor
    for y, z in [DRUM] + ([DRUM2] if t >= 4 else []):
        for sx in (-1, 1):
            m.box((0.05, 0.12, z - DECK), (sx * 0.33, y, (z + DECK) / 2), p["frame"], 0.012)
            m.cyl(0.08, 0.07, (sx * 0.33, y, z), p["dark_steel"], axis="x", vertices=20)
    if t >= 6:
        m.core((-0.4, DRUM[0], DRUM[1]), r=0.055, pulse=FRAMES)


def roller(m, q, angle, y, sense):
    p = m.p
    holder = m.empty("roller", location=(0, y, ROLL_Z))
    holder.rotation_euler = (sense * angle, 0, 0)
    with m.under(holder):
        m.cyl(0.09, 0.96, (0, 0, 0), p["dark_steel"], axis="x", vertices=16)
        for k in range(7):  # toothed cutter discs, staggered
            m.gear(8, 0.19, 0.055, (-0.39 + k * 0.13, 0, 0), p["trim"] if k % 2 else p["steel"], rotation=(0, math.pi / 2, 0))


def crusher_drum(m, q, angle):
    """The ribbed drum: 12 slats, the loop turns by two of them."""
    p = m.p
    x, y, z, r, w = CRUSH
    holder = m.empty("crusher", location=(x, y, z))
    holder.rotation_euler = (angle, 0, 0)
    with m.under(holder):
        m.cyl(r - 0.03, w, (0, 0, 0), p["dark_steel"], axis="x", vertices=48)
        for k in range(12):
            a = 2 * math.pi * k / 12
            m.box((w - 0.02, 0.13, 0.05), (0, (r - 0.015) * math.cos(a), (r - 0.015) * math.sin(a)),
                  p["steel"] if k % 2 else p["frame"], 0.012, rotation=(a + math.pi / 2, 0, 0))
        for dx in (-w / 2 + 0.03, 0, w / 2 - 0.03):
            m.cyl(r + 0.015, 0.04, (dx, 0, 0), p["dark_steel"], axis="x", vertices=48)


def drum(m, q, angle, y, z):
    p = m.p
    holder = m.empty("drum", location=(0, y, z))
    holder.rotation_euler = (angle, 0, 0)
    with m.under(holder):
        m.cyl(0.15, 0.56, (0, 0, 0), q["holmium"], axis="x", vertices=32)
        for k in range(6):  # pole shoes
            a = 2 * math.pi * k / 6
            m.box((0.57, 0.045, 0.03), (0, 0.15 * math.cos(a), 0.15 * math.sin(a)), p["dark_steel"], 0.005, rotation=(a, 0, 0))


SCRAP = None


def scrap_pieces():
    global SCRAP
    if SCRAP is None:
        rnd = random.Random(8)
        SCRAP = [(rnd.uniform(-0.17, 0.17), rnd.uniform(0, 1), rnd.uniform(0.04, 0.07), rnd.randrange(3),
                  rnd.uniform(0, math.pi)) for _ in range(13)]
    return SCRAP


def animation(m, q):
    p, t = m.p, m.tier
    mats = [q["rust"], p["steel"], q["holmium"]]
    m.anim("works", "color", FRAMES)
    length = BELT_Y1 - BELT_Y0
    drums = [DRUM] + ([DRUM2] if t >= 4 else [])
    for f, g in enumerate(m.frame_groups("works")):
        u = f / FRAMES
        with m.under(g):
            crusher_drum(m, q, 2 * math.pi / 6 * u)
            roller(m, q, 2 * math.pi / 8 * u, ROLLERS[0], 1)
            roller(m, q, 2 * math.pi / 8 * u, ROLLERS[1], -1)
            for y, z in drums:
                drum(m, q, -2 * math.pi / 6 * u, y, z)
            for x, phase, s, kind, rot in scrap_pieces():
                v = (phase + u) % 1  # a piece rides the whole belt in a loop
                m.box((s * 1.6, s, s * 0.6), (x, BELT_Y0 + 0.05 + v * (length - 0.1), BELT_Z + 0.04), mats[kind],
                      0.004, rotation=(0, 0, rot))
    # the magnet sparks: pink flashes under the drum, orange ones at the rollers
    m.anim("sparks", "glow", FRAMES)
    rnd = random.Random(30 + t)
    for f, g in enumerate(m.frame_groups("sparks")):
        with m.under(g):
            for y, z in drums:
                for k in range(3):
                    x = rnd.uniform(-0.22, 0.22)
                    a = rnd.uniform(-0.8, 0.8)
                    top = (x, y + 0.15 * math.sin(a), z - 0.15 * math.cos(a))
                    end = (x + rnd.uniform(-0.06, 0.06), y + rnd.uniform(-0.1, 0.1), BELT_Z + 0.06)
                    m.pipe_path([top, ((top[0] + end[0]) / 2 + rnd.uniform(-0.04, 0.04), (top[1] + end[1]) / 2,
                                       (top[2] + end[2]) / 2), end], 0.01, q["arc"])
            m.sphere(0.05, (rnd.uniform(-0.3, 0.3), sum(ROLLERS) / 2, ROLL_Z + 0.12), kit.emitter("sa_spark", (1.0, 0.45, 0.15), 1.8))


def build(m):
    q = planet(m)
    base(m, q)
    crusher(m, q)
    frame(m, q)
    north_end(m, q)
    animation(m, q)


FAMILY = {"key": "recycler", "build": build, "directions": 4, "icon_view": (-25, 45), "height": 0.6}
