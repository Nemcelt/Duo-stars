"""Recycler (2x4, 4 directions, output at the north end): a feed hopper over
the shredder housing at the south end, where two toothed rollers turn
against each other; a conveyor carries the shredded scrap north under a
Fulgoran holmium magnet drum to the output chute. Working, the rollers and
the drum turn, the scrap moves and the magnet sparks pink.

Tiers: 1 steel and amber; 2 bronze brackets and straps on the housing;
3 sight port and blue lights; 4 titanium armour and fins on the housing and
a second magnet drum; 5 gold trim and violet conduits along the conveyor;
6 cryonite crystals on the magnet gantry and a cyan core on the drum.
"""

import math
import random

from families import kit
from families.foundry import planet

FRAMES = 16
WX, WY = 1.4, 3.4  # collision box
DECK = 0.28
HY0, HY1 = -1.62, -0.45  # shredder housing (y)
HZ = 1.0  # housing top
ROLL_Z = 0.86
BELT_Z = 0.52
BELT_Y0, BELT_Y1 = -0.45, 1.2
DRUM = (0.32, 1.12)  # magnet drum (y, z)
DRUM2 = (0.88, 1.0)


def base(m, q):
    p, t = m.p, m.tier
    m.box((WX - 0.04, WY - 0.04, 0.12), (0, 0, 0.06), p["dark_steel"], 0.03)
    m.box((WX - 0.12, WY - 0.12, DECK - 0.12), (0, 0, 0.12 + (DECK - 0.12) / 2), p["frame"], 0.03)
    for sx in (-1, 1):  # painted side rails
        m.box((0.05, WY - 0.3, 0.12), (sx * (WX / 2 - 0.05), 0, 0.2), p["paint"], 0.01)
    if t >= 2:
        m.box((WX, WY, 0.03), (0, 0, 0.115), p["trim"], 0.01)


def housing(m, q):
    p, t = m.p, m.tier
    hy = (HY0 + HY1) / 2
    hl = HY1 - HY0
    # the housing walls (open on top over the rollers)
    for sx in (-1, 1):
        m.box((0.12, hl, HZ - DECK), (sx * 0.58, hy, (HZ + DECK) / 2), p["paint"], 0.03)
    m.box((WX - 0.1, 0.12, HZ - DECK), (0, HY0 + 0.06, (HZ + DECK) / 2), p["paint"], 0.03)
    m.box((WX - 0.1, 0.12, HZ - DECK - 0.25), (0, HY1 - 0.06, (HZ + DECK - 0.25) / 2), p["paint_dark"], 0.03)
    m.box((1.04, hl - 0.24, 0.05), (0, hy, ROLL_Z - 0.3), p["black"], 0.0)  # dark throat under the rollers
    # the feed hopper: four sloped plates flaring up from the housing
    top = 0.4
    for sy in (-1, 1):
        y = hy + sy * (hl / 2 - 0.02)
        m.box((WX - 0.02, 0.06, top + 0.08), (0, y + sy * 0.08, HZ + top / 2), p["paint"], 0.015,
              rotation=(sy * 0.35, 0, 0))
    for sx in (-1, 1):
        m.box((0.06, hl + 0.1, top), (sx * 0.64, hy, HZ + top / 2 - 0.02), p["paint_dark"], 0.015,
              rotation=(0, -sx * 0.18, 0))
    m.box((WX + 0.02, 0.06, 0.06), (0, HY0 - 0.06, HZ + top), p["hazard"], 0.008)
    # roller bearings and the drive motor on the east wall
    for y in (-1.2, -0.86):
        for sx in (-1, 1):
            m.cyl(0.1, 0.06, (sx * 0.66, y, ROLL_Z), p["dark_steel"], axis="x", vertices=20)
    m.box((0.22, 0.5, 0.3), (0.5, -1.03, HZ + 0.02), p["frame"], 0.03)
    m.cyl(0.13, 0.4, (0.5, -1.03, HZ + 0.25), p["paint_dark"], axis="y", vertices=24)
    for k in range(5):
        m.cyl(0.14, 0.02, (0.5, -1.2 + k * 0.085, HZ + 0.25), p["steel"], axis="y", vertices=24)
    # the front face: control panel and lights
    fy = HY0 - 0.005
    m.box((0.5, 0.03, 0.22), (-0.2, fy, DECK + 0.4), p["dark_steel"], 0.01)
    m.box((0.3, 0.03, 0.1), (-0.25, fy - 0.01, DECK + 0.42), p["window"], 0.006)
    m.status_lights([(0.25, fy, DECK + 0.55), (0.25, fy, DECK + 0.42), (0.25, fy, DECK + 0.29)], r=0.03)
    m.point("light", (0, hy, HZ + 0.2))
    # tier equipment
    m.corner_brackets(WX - 0.1, hl, DECK, HZ)
    if t >= 2:
        for z in (DECK + 0.2, HZ - 0.08):
            for sx in (-1, 1):
                m.box((0.04, hl + 0.04, 0.05), (sx * 0.66, hy, z), p["trim"], 0.008)
            m.box((WX - 0.02, 0.04, 0.05), (0, HY0 - 0.01, z), p["trim"], 0.008)
    if t >= 3:
        m.sight_port((0.66, -0.7, DECK + 0.45), r=0.07, facing=(1, 0, 0))
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.8, 0.36, (sx * 0.64, hy, DECK + 0.38), facing=(sx, 0, 0), bolts=True)
        m.fins(-0.5, 0.5, HY1 + 0.02, DECK + 0.05, DECK + 0.42, count=6, facing=(0, 1, 0))
    if t >= 5:
        m.box((WX + 0.03, 0.035, 0.035), (0, HY0 - 0.02, HZ - 0.02), p["gold"], 0.008)
        for sx in (-1, 1):
            m.box((0.035, hl + 0.03, 0.035), (sx * 0.665, hy, HZ - 0.02), p["gold"], 0.008)


def conveyor(m, q):
    p, t = m.p, m.tier
    length = BELT_Y1 - BELT_Y0
    mid = (BELT_Y0 + BELT_Y1) / 2
    m.box((0.82, length, 0.05), (0, mid, BELT_Z), p["rubber"], 0.01)
    for sx in (-1, 1):
        m.box((0.07, length + 0.1, 0.22), (sx * 0.46, mid, BELT_Z + 0.02), p["paint_dark"], 0.012)
        for k in range(4):
            y = BELT_Y0 + 0.2 + k * (length - 0.4) / 3
            m.box((0.1, 0.1, BELT_Z - DECK), (sx * 0.46, y, (BELT_Z + DECK) / 2), p["dark_steel"], 0.01)
    # the output chute at the north end
    y0, y1 = BELT_Y1, WY / 2 - 0.02
    slope = math.atan2(0.2, y1 - y0)
    m.box((0.86, y1 - y0 + 0.05, 0.04), (0, (y0 + y1) / 2, BELT_Z - 0.1), p["steel"], 0.01, rotation=(-slope, 0, 0))
    for sx in (-1, 1):
        m.box((0.05, y1 - y0, 0.18), (sx * 0.45, (y0 + y1) / 2, BELT_Z - 0.04), p["paint"], 0.01,
              rotation=(-slope, 0, 0))
    m.box((0.96, 0.07, 0.12), (0, y1 - 0.03, BELT_Z - 0.24), p["hazard"], 0.01)
    if t >= 5:
        for sx in (-1, 1):
            m.conduits([[(sx * 0.5, BELT_Y0, BELT_Z + 0.14), (sx * 0.5, BELT_Y1, BELT_Z + 0.14)]], r=0.022)


def gantry(m, q):
    """The magnet gantry over the conveyor."""
    p, t = m.p, m.tier
    drums = [DRUM] + ([DRUM2] if t >= 4 else [])
    for y, z in drums:
        for sx in (-1, 1):
            m.rod((sx * 0.6, y - 0.28, DECK), (sx * 0.6, y, z), 0.045, p["paint"])
            m.rod((sx * 0.6, y + 0.28, DECK), (sx * 0.6, y, z), 0.045, p["paint"])
            m.cyl(0.11, 0.1, (sx * 0.6, y, z), p["dark_steel"], axis="x", vertices=20)
        m.box((1.26, 0.1, 0.08), (0, y, z + 0.3), p["frame"], 0.015)
        for sx in (-1, 1):
            m.box((0.06, 0.06, 0.3), (sx * 0.6, y, z + 0.15), p["frame"], 0.01)
    # the magnet's power box on the beam
    y, z = DRUM
    m.box((0.36, 0.22, 0.2), (-0.3, y, z + 0.44), p["paint_dark"], 0.03)
    m.box((0.2, 0.03, 0.08), (-0.3, y - 0.12, z + 0.46), q["holmium_glow"], 0.006)
    if t >= 6:
        m.crystals((0.35, y, z + 0.34), count=3, size=0.2, seed=33)
        m.core((0.66, y, z), r=0.07, pulse=FRAMES)


def roller(m, q, angle, y, sense):
    p = m.p
    holder = m.empty("roller", location=(0, y, ROLL_Z))
    holder.rotation_euler = (sense * angle, 0, 0)
    with m.under(holder):
        m.cyl(0.1, 1.1, (0, 0, 0), p["dark_steel"], axis="x", vertices=16)
        for k in range(7):  # toothed cutter discs, staggered
            x = -0.45 + k * 0.15
            m.gear(8, 0.2, 0.06, (x, 0, 0), p["trim"] if k % 2 else p["steel"], rotation=(0, math.pi / 2, 0))


def drum(m, q, angle, y, z):
    p = m.p
    holder = m.empty("drum", location=(0, y, z))
    holder.rotation_euler = (angle, 0, 0)
    with m.under(holder):
        m.cyl(0.24, 1.0, (0, 0, 0), q["holmium"], axis="x", vertices=32)
        for k in range(6):  # pole shoes
            a = 2 * math.pi * k / 6
            m.box((1.02, 0.06, 0.04), (0, 0.24 * math.cos(a), 0.24 * math.sin(a)), p["dark_steel"], 0.006,
                  rotation=(a, 0, 0))
        for x in (-0.5, 0.5):
            m.cyl(0.26, 0.04, (x, 0, 0), p["frame"], axis="x", vertices=32)


SCRAP = None


def scrap_pieces():
    global SCRAP
    if SCRAP is None:
        rnd = random.Random(8)
        SCRAP = [(rnd.uniform(-0.32, 0.32), rnd.uniform(0, 1), rnd.uniform(0.04, 0.08), rnd.randrange(3),
                  rnd.uniform(0, math.pi)) for _ in range(16)]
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
            roller(m, q, 2 * math.pi / 8 * u, -1.2, 1)
            roller(m, q, 2 * math.pi / 8 * u, -0.86, -1)
            for y, z in drums:
                drum(m, q, -2 * math.pi / 6 * u, y, z)
            for x, phase, s, kind, rot in scrap_pieces():
                v = (phase + u / 4) % 1  # a piece moves a quarter of the belt per loop
                m.box((s * 1.6, s, s * 0.6), (x, BELT_Y0 + 0.05 + v * (length - 0.1), BELT_Z + 0.04), mats[kind],
                      0.004, rotation=(0, 0, rot))
    # the magnet sparks: pink flashes under the drum, glowing chips stuck to it
    m.anim("sparks", "glow", FRAMES)
    rnd = random.Random(30 + t)
    for f, g in enumerate(m.frame_groups("sparks")):
        with m.under(g):
            for y, z in drums:
                for k in range(3):
                    x = rnd.uniform(-0.4, 0.4)
                    a = rnd.uniform(-0.8, 0.8)
                    top = (x, y + 0.24 * math.sin(a), z - 0.24 * math.cos(a))
                    end = (x + rnd.uniform(-0.08, 0.08), y + rnd.uniform(-0.1, 0.1), BELT_Z + 0.08)
                    m.pipe_path([top, ((top[0] + end[0]) / 2 + rnd.uniform(-0.05, 0.05), (top[1] + end[1]) / 2,
                                       (top[2] + end[2]) / 2), end], 0.01, q["arc"])
            m.sphere(0.06, (rnd.uniform(-0.3, 0.3), -1.03, ROLL_Z + 0.12), kit.emitter("sa_spark", (1.0, 0.45, 0.15), 1.8))


def build(m):
    q = planet(m)
    base(m, q)
    housing(m, q)
    conveyor(m, q)
    gantry(m, q)
    animation(m, q)


FAMILY = {"key": "recycler", "build": build, "directions": 4, "icon_view": (-25, 45), "height": 0.6}
