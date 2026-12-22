"""Electromagnetic plant (4x4, 4 directions): a copper coil tower on a
painted drive drum, crowned with a Fulgoran holmium torus; a rotor of
electrode arms turns round the coil and arcs jump from the crown to the four
insulator posts at the corners while it works. Four flanged nozzles on a
pinwheel (the fluid connections) feed the drum; four cabinets between them.

Tiers: 1 steel and amber; 2 bronze brackets, coil clamps and straps; 3 sight
ports and blue lights; 4 titanium armour on the cabinets, fins on the drum
and a second crown; 5 gold trim and violet conduits up the coil; 6 cryonite
crystals on the posts and a cyan core over the crown.
"""

import math
import random

from mathutils import Vector

from families import kit
from families.chemical_plant import NOZZLE_Z, nozzle
from families.foundry import band, planet

FRAMES = 16
W = 3.4  # collision box
DECK = 0.3
# the base game's silhouette: a wide low drum round a dark pit where the coil
# turns, copper hoses round it; low everywhere but the centre (the plant turns
# four ways: inside its box, CLAUDE.md)
DR = 1.0  # drum radius
COIL_Z0, COIL_Z1 = 0.62, 0.98
CROWN_Z = 1.14
POST = 1.08  # corner posts
POST_TOP = 0.62
# fluid connections (game tiles, y down) and sides, from the prototype
FLUID = [((-1.5, 0.5), "west"), ((1.5, -0.5), "east"), ((0.5, 1.5), "south"), ((-0.5, -1.5), "north")]


def rotate(v, k):
    """Model point turned k quarter turns clockwise (seen from above)."""
    x, y = v[0], v[1]
    for _ in range(k % 4):
        x, y = y, -x
    return (x, y) + tuple(v[2:])


def deck(m, q):
    p, t = m.p, m.tier
    m.plinth(W, W)
    m.box((W - 0.12, W - 0.12, DECK - 0.14), (0, 0, 0.14 + (DECK - 0.14) / 2), p["frame"], 0.03)
    for k in range(-4, 5):
        m.box((0.025, W - 0.5, 0.012), (k * 0.36, 0, DECK + 0.004), p["dark_steel"], 0.0)
    m.corner_brackets(W - 0.12, W - 0.12, 0.15, DECK)
    if t >= 2:
        band(m, W - 0.12, W - 0.12, DECK - 0.05, p["trim"])
    if t >= 5:
        band(m, W - 0.12, W - 0.12, DECK - 0.11, p["gold"], h=0.03)


def cabinets(m, q):
    """Four cabinets between the nozzles, on a pinwheel."""
    p, t = m.p, m.tier
    for k in range(4):
        rot = -k * math.pi / 2
        x, y = rotate((-0.62, -1.28), k)
        size = (0.7, 0.42) if k % 2 == 0 else (0.42, 0.7)
        m.box((size[0], size[1], 0.6), (x, y, DECK + 0.3), p["paint"], 0.035)
        m.box((size[0] + 0.04, size[1] + 0.04, 0.05), (x, y, DECK + 0.62), p["dark_steel"], 0.015)
        # the outer face: vents, a hazard strip, lights on the south one
        fx, fy = rotate((0, -1), k)
        off = (size[1] if k % 2 == 0 else size[0]) / 2 + 0.01
        face = Vector((x + fx * off, y + fy * off, 0))
        side = Vector((-fy, fx, 0))
        for j in range(3):
            m.box((0.42 * abs(side.x) + 0.02, 0.42 * abs(side.y) + 0.02, 0.03),
                  tuple(face + Vector((0, 0, DECK + 0.14 + 0.07 * j))), p["dark_steel"], 0.004)
        m.box((0.5 * abs(side.x) + 0.04, 0.5 * abs(side.y) + 0.04, 0.05), tuple(face + Vector((0, 0, DECK + 0.05))),
              p["hazard"], 0.004)
        if k == 0:
            m.box((0.3, 0.03, 0.14), (x + 0.1, face.y, DECK + 0.44), p["window"], 0.008)
            m.status_lights([(x - 0.2, face.y, DECK + 0.46), (x - 0.2, face.y, DECK + 0.32),
                             (x + 0.1, face.y, DECK + 0.3)], r=0.03)
        if t >= 4:
            m.armour(0.5, 0.4, tuple(face + Vector((0, 0, DECK + 0.33))), facing=(fx, fy, 0), bolts=k == 0)
        # cable to the drum
        m.pipe_path([(x, y, DECK + 0.62), (x * 0.55, y * 0.55, DECK + 0.62)], 0.025, p["rubber"])


def nozzles(m, q):
    p = m.p
    for tile, side in FLUID:
        inner = nozzle(m, tile, side, reach=0.5)
        # a feed pipe from the nozzle into the drum
        d = Vector((inner.x, inner.y, 0))
        into = d.normalized() * (DR - 0.05)
        m.pipe_path([tuple(inner), (into.x * 1.2, into.y * 1.2, NOZZLE_Z), (into.x, into.y, NOZZLE_Z + 0.25)], 0.07,
                    p["pipe"])
        m.cyl(0.11, 0.2, (inner.x, inner.y, NOZZLE_Z + 0.08), p["dark_steel"], vertices=20)
        if m.tier >= 2:
            m.cyl(0.085, 0.05, (into.x * 1.2, into.y * 1.2, NOZZLE_Z), p["trim"], axis="x" if abs(d.x) > abs(d.y) else "y",
                  vertices=20)


def tower(m, q):
    p, t = m.p, m.tier
    # drive drum
    m.cyl(DR + 0.08, 0.1, (0, 0, DECK + 0.05), p["dark_steel"], vertices=48)
    m.cyl(DR, 0.5, (0, 0, DECK + 0.35), p["paint"], vertices=48)
    m.cyl(DR + 0.03, 0.06, (0, 0, DECK + 0.6), p["dark_steel"], vertices=48)
    m.cyl(DR - 0.1, 0.02, (0, 0, DECK + 0.64), p["rubber"], vertices=48, bevel=0)  # the dark pit
    for k in range(3):  # copper hoses looping round the drum
        a0 = 2 * math.pi * k / 3 + 0.4
        pts = [((DR + 0.09) * math.cos(a0 + u * 1.4), (DR + 0.09) * math.sin(a0 + u * 1.4),
                DECK + 0.18 + 0.22 * math.sin(math.pi * u)) for u in [i / 8 for i in range(9)]]
        m.pipe_path(pts, 0.075, q["copper_coil"])
        for u in [i / 6 for i in range(1, 6)]:  # corrugation
            a = a0 + u * 1.4
            m.torus(0.08, 0.018, ((DR + 0.09) * math.cos(a), (DR + 0.09) * math.sin(a), DECK + 0.18 + 0.22 * math.sin(math.pi * u)),
                    q["copper_coil"], rotation=(math.pi / 2, 0, a))
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        m.box((0.03, 0.03, 0.44), ((DR + 0.01) * math.cos(a), (DR + 0.01) * math.sin(a), DECK + 0.35),
              p["dark_steel"], 0.006, rotation=(0, 0, a))
    # coil: a glass core wound with copper, clamped by steel bands
    m.cyl(0.34, 0.06, (0, 0, COIL_Z0 - 0.03), p["frame"], vertices=40)
    m.cyl(0.22, COIL_Z1 - COIL_Z0 + 0.15, (0, 0, (COIL_Z0 + COIL_Z1) / 2), q["holmium_glow"], vertices=24)
    n = 5
    for k in range(n):
        z = COIL_Z0 + 0.06 + (COIL_Z1 - COIL_Z0 - 0.12) * k / (n - 1)
        m.torus(0.28, 0.05, (0, 0, z), q["copper_coil"])
    for k in range(4):
        a = 2 * math.pi * k / 4 + math.pi / 4
        m.box((0.06, 0.06, COIL_Z1 - COIL_Z0 + 0.1), (0.44 * math.cos(a), 0.44 * math.sin(a), (COIL_Z0 + COIL_Z1) / 2),
              p["trim"] if t >= 2 else p["dark_steel"], 0.01, rotation=(0, 0, a))
    m.cyl(0.48, 0.08, (0, 0, COIL_Z1 + 0.05), p["frame"], vertices=40)
    m.cyl(0.12, CROWN_Z - COIL_Z1, (0, 0, (CROWN_Z + COIL_Z1) / 2), p["steel"], vertices=20)
    # the holmium crown
    m.torus(0.2, 0.06, (0, 0, CROWN_Z), q["holmium"])  # small: the dark pit round it shows
    m.cyl(0.16, 0.04, (0, 0, CROWN_Z), q["holmium"], vertices=32)
    m.sphere(0.09, (0, 0, CROWN_Z + 0.05), p["trim"], scale=(1, 1, 0.6))
    if t >= 4:  # a second, smaller crown
        m.torus(0.18, 0.05, (0, 0, CROWN_Z + 0.14), q["holmium"])
    m.point("light", (0, 0, CROWN_Z))
    # tier equipment on the drum
    if t >= 3:
        for k in range(2):
            a = math.radians(-90 + (k * 2 - 1) * 35)
            m.sight_port(((DR + 0.02) * math.cos(a), (DR + 0.02) * math.sin(a), DECK + 0.35), r=0.08,
                         facing=(math.cos(a), math.sin(a), 0))
    if t >= 4:
        for k in range(10):
            a = math.radians(40 + k * 10)
            m.box((0.12, 0.03, 0.36), ((DR + 0.06) * math.cos(a), (DR + 0.06) * math.sin(a), DECK + 0.35),
                  p["frame"], 0.004, rotation=(0, 0, a + math.pi / 2))
    if t >= 2:
        m.cyl(DR + 0.025, 0.05, (0, 0, DECK + 0.18), p["trim"], vertices=48)
    if t >= 5:
        m.cyl(DR + 0.035, 0.03, (0, 0, DECK + 0.52), p["gold"], vertices=48)
        for k in range(4):
            a = 2 * math.pi * k / 4
            c, s = math.cos(a), math.sin(a)
            m.conduits([[(c * DR * 0.9, s * DR * 0.9, DECK + 0.62), (c * 0.5, s * 0.5, COIL_Z0),
                         (c * 0.5, s * 0.5, COIL_Z1), (c * 0.3, s * 0.3, CROWN_Z - 0.1)]], r=0.022)
    if t >= 6:
        m.core((0, 0, CROWN_Z + 0.3), r=0.08, pulse=FRAMES)


def posts(m, q):
    """Insulator posts at the corners, holmium balls on top: the arcs land there."""
    p, t = m.p, m.tier
    tops = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * POST, sy * POST
            m.box((0.3, 0.3, 0.1), (x, y, DECK + 0.05), p["dark_steel"], 0.02)
            m.cyl(0.05, POST_TOP - DECK, (x, y, (POST_TOP + DECK) / 2), p["steel"], vertices=12)
            for k in range(2):
                z = DECK + 0.12 + k * 0.1
                m.cyl(0.11 - 0.025 * (k % 2), 0.08, (x, y, z), p["white"], vertices=16)
            m.sphere(0.1, (x, y, POST_TOP), q["holmium"])
            tops.append(Vector((x, y, POST_TOP)))
            if t >= 6:
                m.crystals((x * 0.85, y * 0.85, DECK + 0.05), count=2, size=0.14, seed=40 + sx + 3 * sy)
    return tops


def rotor(m, q):
    """Electrode arms turning round the coil."""
    p = m.p
    group = m.spin("rotor", FRAMES, turns=1 / 3, location=(0, 0, 0))
    with m.under(group):
        m.torus(0.62, 0.03, (0, 0, COIL_Z0 + 0.1), p["dark_steel"])
        for k in range(3):
            a = 2 * math.pi * k / 3
            c, s = math.cos(a), math.sin(a)
            m.box((0.24, 0.07, 0.07), (0.62 * c, 0.62 * s, COIL_Z0 + 0.1), p["paint_dark"], 0.01, rotation=(0, 0, a))
            m.rod((0.66 * c, 0.66 * s, COIL_Z0 + 0.1), (0.62 * c, 0.62 * s, COIL_Z1 - 0.05), 0.03, p["steel"])
            m.sphere(0.06, (0.62 * c, 0.62 * s, COIL_Z1 - 0.03), q["holmium"])
            m.box((0.08, 0.08, 0.05), (0.62 * c, 0.62 * s, COIL_Z0 + 0.15), p["hazard"], 0.006)


def arc(m, a, b, rnd, mat, r=0.016, jitter=0.12, steps=9):
    pts = []
    for k in range(steps + 1):
        u = k / steps
        v = a.lerp(b, u) + Vector((0, 0, 0.25 * math.sin(math.pi * u)))
        if 0 < k < steps:
            v += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * jitter
        pts.append(tuple(v))
    m.pipe_path(pts, r, mat)


def arcs(m, q, tops):
    """The glow animation: arcs from the crown to the posts, a different pair each frame."""
    m.anim("arcs", "glow", FRAMES)
    rnd = random.Random(21 + m.tier)
    for f, g in enumerate(m.frame_groups("arcs")):
        with m.under(g):
            for j in (f % 4, (f * 3 + 1) % 4) if f % 2 == 0 else (f % 4,):
                b = tops[j]
                d = Vector((b.x, b.y, 0)).normalized()
                a = Vector((d.x * 0.5, d.y * 0.5, CROWN_Z))
                arc(m, a, b, rnd, q["arc"])
                if rnd.random() < 0.6:  # a fork
                    arc(m, a.lerp(b, 0.4), b + Vector((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), -0.3)), rnd,
                        q["arc"], r=0.01, jitter=0.07, steps=5)
                m.sphere(0.13, tuple(b), q["arc"])
            # the coil hums: a ring of light climbs it
            z = COIL_Z0 + (COIL_Z1 - COIL_Z0) * (f % 8) / 7
            m.torus(0.37, 0.05, (0, 0, z), q["arc"])


def build(m):
    q = planet(m)
    deck(m, q)
    cabinets(m, q)
    nozzles(m, q)
    tower(m, q)
    tops = posts(m, q)
    rotor(m, q)
    arcs(m, q, tops)


FAMILY = {"key": "electromagnetic-plant", "build": build, "directions": 4, "icon_view": (0, 45)}
