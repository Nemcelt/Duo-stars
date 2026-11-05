"""Biolab (5x5, lab type): an octagonal steel drum carrying a glass bell jar,
in which a convoluted neural culture sits on a feeding stalk, its veins and
nodules pulsing with light while it researches. Round the jar a carousel of
sample arms turns; four incubator pods in their cages stand on the corners,
feeding the jar through nutrient lines.

Standard render (kit.render_building), one direction:
  rotor    colour: the sample carousel (a quarter turn per loop)
  culture  colour: jar glass, fluid and the breathing culture
  glow     glow: the culture's veins and nodules, pulsing
  core     glow (tier 6): the breathing cyan core over the jar

Tiers: 1 only (no line); the tier equipment follows m.tier like the others.
"""

import math
import random

from families import biochamber as organic
from families import kit
from families.lab import octagon, vial

FRAMES = 32
DECK = 0.52
APOTHEM = 2.05  # inside the 4.4 collision box
JR = 0.82  # jar radius
J0, J1 = DECK + 0.34, 1.85  # jar wall bottom and top (dome above)


def culture(m, f, lit):
    phase = 2 * math.pi * f / FRAMES
    s = 1 + 0.05 * math.sin(phase)
    black = kit.H["material"]("gleba_block", (0.1, 0.1, 0.1), 0.0, 0.5)
    tissue = organic.flesh("biolab_tissue", (0.80, 0.34, 0.42)) if not lit else black
    fluid = organic.nutrient("biolab_fluid", (0.45, 0.65, 0.62), 0.3)
    level = J1 + 0.25
    if not lit:
        m.cyl(JR - 0.04, level - J0, (0, 0, (J0 + level) / 2), fluid, vertices=48)
    cz = 1.38
    # the stalk and the culture: two lobes and a crown of small folds
    organic.strand(m, [(0, 0, J0), (0.04, 0.02, cz - 0.4), (0, 0, cz - 0.2)], 0.07, tissue)
    for sx in (-1, 1):
        organic.blob(m, 0.4 * s, (sx * 0.22, 0, cz), tissue, seed=60 + sx, amount=0.14,
                     scale=(0.85, 1.15, 0.8), detail=4)
    for k in range(6):
        a = 2 * math.pi * k / 6
        organic.blob(m, 0.14 * s, (0.4 * math.cos(a), 0.45 * math.sin(a), cz + 0.24), tissue, seed=70 + k,
                     amount=0.3)
    # glowing veins over the front lobes, nodules at their ends
    node = organic.culture_glow("biolab_glow", glow=(0.95, 0.45, 1.0), cold=(0.62, 0.4, 0.68))
    rnd = random.Random(31)
    pulse = 0.5 + 0.5 * math.sin(phase * 2)
    for k in range(9):
        a0 = rnd.uniform(-math.pi * 1.0, 0.0)
        sx = 1 if math.cos(a0) > 0 else -1
        pts = []
        for j in range(6):
            a = a0 + 0.1 * j * (1 if k % 2 else -1)
            e = -0.2 + 0.24 * j
            r = 0.41 * s
            pts.append((sx * 0.22 + r * 0.85 * math.cos(e) * math.cos(a), r * 1.15 * math.cos(e) * math.sin(a),
                        cz + r * 0.82 * math.sin(e)))
        organic.strand(m, pts, 0.016, node)
        organic.ball(m, 0.03 + 0.02 * pulse * (k % 3 == 0), pts[-1], node)
    if not lit:
        bubble = kit.H["material"]("gleba_bubble", (0.9, 0.95, 0.8), 0.0, 0.1)
        for k in range(10):
            a = rnd.uniform(0, 2 * math.pi)
            h = (f / FRAMES + k * 0.13) % 1
            r = rnd.uniform(0.45, JR - 0.08)
            organic.ball(m, rnd.uniform(0.015, 0.028), (r * math.cos(a), r * math.sin(a),
                                                        J0 + 0.05 + h * (level - J0 - 0.1)), bubble, segments=8)
        # the jar: a wall and its dome
        m.lathe([(JR, J0), (JR, J1), (JR * 0.92, J1 + 0.25), (JR * 0.6, J1 + 0.45), (0.2, J1 + 0.53)],
                (0, 0, 0), organic.glass(), n=56, cap_bottom=False)


def build(m):
    p, t = m.p, m.tier
    H = kit.H
    W = 4.4
    m.plinth(W - 0.05, W - 0.05)
    H["prism"](octagon(APOTHEM), 0, 0.12, DECK - 0.06, (0, 0, 0), p["frame"], bevel=0.03)
    H["prism"](octagon(APOTHEM + 0.03), 0, DECK - 0.08, DECK, (0, 0, 0), p["dark_steel"], bevel=0.015)
    H["prism"](octagon(APOTHEM - 0.18), 0, DECK - 0.02, DECK + 0.012, (0, 0, 0), p["paint_dark"], bevel=0.008)
    for k in range(8):
        a = 2 * math.pi * k / 8
        c, s = math.cos(a), math.sin(a)
        side = k % 2 == 0
        width = 1.1 if side else 0.7
        m.box((0.04, width, 0.26), (c * (APOTHEM + 0.005), s * (APOTHEM + 0.005), 0.33), p["paint"], 0.012,
              rotation=(0, 0, a))
        if side:  # inlet hatches (inserters)
            m.box((0.06, 0.44, 0.2), (c * (APOTHEM + 0.02), s * (APOTHEM + 0.02), 0.3), p["dark_steel"], 0.012,
                  rotation=(0, 0, a))
            m.box((0.07, 0.46, 0.04), (c * (APOTHEM + 0.03), s * (APOTHEM + 0.03), 0.43), p["hazard"], 0.006,
                  rotation=(0, 0, a))
    # the jar's base: a drum with a feed ring, the jar's cap
    m.cyl(1.08, 0.3, (0, 0, DECK + 0.15), p["paint"], vertices=64)
    m.cyl(1.12, 0.05, (0, 0, DECK + 0.3), p["dark_steel"], vertices=64)
    m.cyl(JR + 0.05, 0.05, (0, 0, J0 - 0.02), p["frame"], vertices=64)
    for k in range(8):  # jar clamps
        a = 2 * math.pi * k / 8 + math.pi / 8
        m.box((0.07, 0.1, 0.16), ((JR + 0.04) * math.cos(a), (JR + 0.04) * math.sin(a), J0 + 0.06), p["frame"],
              0.01, rotation=(0, 0, a))
    m.cyl(0.24, 0.06, (0, 0, J1 + 0.56), p["frame"], vertices=32)
    dome = [(JR, J0), (JR, J1), (JR * 0.92, J1 + 0.25), (JR * 0.6, J1 + 0.45), (0.22, J1 + 0.53)]
    for k in range(8):  # cage ribs over the jar
        a = 2 * math.pi * k / 8
        organic.strand(m, [((r + 0.025) * math.cos(a), (r + 0.025) * math.sin(a), z) for r, z in dome], 0.024,
                       p["frame"])
    m.torus(JR + 0.03, 0.03, (0, 0, J1), p["paint"])
    # analyser consoles between the pods, nutrient lines across the deck
    for k in range(4):
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        if k == 3:
            continue  # the front stays clear for the console
        r = 1.5
        m.box((0.3, 0.5, 0.3), (r * c, r * s, DECK + 0.15), p["dark_steel"], 0.02, rotation=(0, 0, a))
        m.box((0.04, 0.36, 0.14), ((r + 0.15) * c, (r + 0.15) * s, DECK + 0.2), p["window"], 0.008,
              rotation=(0, 0, a))
        m.box((0.32, 0.52, 0.04), (r * c, r * s, DECK + 0.31), p["paint"], 0.008, rotation=(0, 0, a))
        m.pipe_path([((r - 0.15) * c, (r - 0.15) * s, DECK + 0.1), (1.08 * c, 1.08 * s, DECK + 0.1)], 0.03,
                    p["pipe"])
    m.cyl(0.12, 0.2, (0, 0, J1 + 0.68), p["dark_steel"], vertices=24)
    m.sphere(0.06, (0, 0, J1 + 0.82), p["light"])
    # incubator pods on the four corners, nutrient lines into the base
    tops = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 1.38, sy * 1.38
            m.box((0.62, 0.62, 0.06), (cx, cy, DECK + 0.03), p["dark_steel"], 0.015)
            tops.append(organic.pod(m, cx, cy, DECK + 0.06, r=0.24, seed=int(80 + sx + 3 * sy)))
            m.pipe_path([(cx - sx * 0.2, cy - sy * 0.2, DECK + 0.12), (sx * 0.9, sy * 0.9, DECK + 0.12),
                         (sx * 0.72, sy * 0.72, DECK + 0.22)], 0.035, p["rubber"])
            for k, (dx, dy) in enumerate(((0.22, -0.22), (-0.22, 0.22))):  # sample vials by the pod
                vial(m, (cx + sx * dx * 1.0 + 0.0, cy + sy * dy * 1.0, DECK + 0.06), (k + int(sx > 0)) % 6, h=0.16)
            if t >= 3:
                m.sphere(0.03, (cx + sx * 0.27, cy + sy * 0.27, DECK + 0.12), p["light"])
            if t >= 6:
                m.crystals(tops[-1], count=3, size=0.22, seed=int(90 + sx + 3 * sy))
    # front console, status lights
    m.box((0.8, 0.1, 0.16), (0, -(APOTHEM - 0.02), DECK - 0.02), p["dark_steel"], 0.015)
    m.box((0.6, 0.04, 0.08), (0, -(APOTHEM + 0.03), DECK - 0.02), p["window"], 0.008)
    m.status_lights([(-0.3, -(APOTHEM + 0.04), DECK + 0.03), (0.3, -(APOTHEM + 0.04), DECK + 0.03),
                     (0, -(APOTHEM + 0.04), DECK + 0.03)], r=0.035)
    m.point("light", (0, 0, 1.4))

    # tier equipment
    if t >= 2:
        for z in (0.2, DECK - 0.14):
            H["prism"](octagon(APOTHEM + 0.025), APOTHEM - 0.1, z - 0.025, z + 0.025, (0, 0, 0), p["trim"],
                       bevel=0.006)
        m.torus(1.1, 0.025, (0, 0, DECK + 0.08), p["trim"])
        m.rivets((-0.8, -(APOTHEM + 0.03), 0.2), (0.8, -(APOTHEM + 0.03), 0.2), 9, (0, -1, 0))
    if t >= 3:
        m.sight_port((-0.7, -(APOTHEM + 0.01), 0.3), r=0.08)
        m.sight_port((0.7, -(APOTHEM + 0.01), 0.3), r=0.08)
    if t >= 4:
        m.armour(1.0, 0.24, (APOTHEM + 0.01, 0, 0.18), facing=(1, 0, 0))
        m.armour(1.0, 0.24, (-(APOTHEM + 0.01), 0, 0.18), facing=(-1, 0, 0))
        m.fins(-0.7, 0.7, APOTHEM - 0.02, 0.15, 0.48, count=8, facing=(0, 1, 0))
    if t >= 5:
        H["prism"](octagon(APOTHEM + 0.035), APOTHEM - 0.1, DECK - 0.03, DECK + 0.005, (0, 0, 0), p["gold"],
                   bevel=0.005)
        m.torus(JR + 0.06, 0.02, (0, 0, J0 - 0.02), p["gold"])
        m.conduits([[(sx * 1.1, sy * 1.1, DECK + 0.08), (sx * 0.76, sy * 0.76, DECK + 0.32)]
                    for sx in (-1, 1) for sy in (-1, 1)], r=0.026)
    if t >= 6:
        m.core((0, 0, J1 + 1.0), r=0.11, pulse=FRAMES)

    # the sample carousel, low round the base (a quarter turn per loop)
    rotor = m.spin("rotor", FRAMES, turns=0.25, location=(0, 0, DECK + 0.08))
    with m.under(rotor):
        m.torus(1.3, 0.035, (0, 0, 0.04), p["trim"] if t >= 2 else p["steel"])
        for k in range(8):
            a = 2 * math.pi * k / 8
            c, s = math.cos(a), math.sin(a)
            m.rod((1.08 * c, 1.08 * s, 0.04), (1.3 * c, 1.3 * s, 0.04), 0.02, p["frame"], vertices=10)
            m.box((0.14, 0.14, 0.04), (1.3 * c, 1.3 * s, 0.07), p["paint"], 0.012, rotation=(0, 0, a))
            vial(m, (1.3 * c, 1.3 * s, 0.09), (0, 1, 3, 4)[k % 4], h=0.14, r=0.04)

    # the culture in its jar
    m.anim("culture", "color", FRAMES)
    for f, g in enumerate(m.frame_groups("culture")):
        with m.under(g):
            culture(m, f, lit=False)
    m.anim("glow", "glow", FRAMES)
    for f, g in enumerate(m.frame_groups("glow")):
        with m.under(g):
            culture(m, f, lit=True)


FAMILY = {"key": "biolab", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 45)}
