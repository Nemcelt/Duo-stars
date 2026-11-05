"""Stone furnace (2x2, no tiers): a beehive kiln of rough-cut stones bound
by two iron hoops, with an arched fire mouth at the front where the fire
burns while it works, and a smelting pot glowing in the open top.
"""

import math
import random

from families.oil_refinery import flame

FRAMES = 16


def build(m):
    p = m.p
    rnd = random.Random(2)
    stone = p["stone"]
    dark = kit_dark(m)
    # footing of flat slabs
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.box((0.42, 0.3, 0.08), (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.04), stone, 0.03,
              rotation=(0, 0, a + rnd.uniform(-0.1, 0.1)))
    # inner mortar body
    m.lathe([(0.52, 0.05), (0.52, 0.4), (0.5, 0.65), (0.36, 0.85), (0.26, 0.9)], (0, 0, 0), dark, n=32)
    # courses of stones, narrowing upward; the mouth left open at the front
    courses = [(0.66, 0.05, 0.17, 11), (0.64, 0.22, 0.17, 11), (0.6, 0.39, 0.16, 10), (0.53, 0.55, 0.15, 9),
               (0.44, 0.7, 0.13, 8), (0.34, 0.83, 0.1, 7)]
    for i, (r, z, h, n) in enumerate(courses):
        off = (i % 2) * math.pi / n
        for k in range(n):
            a = 2 * math.pi * k / n + off + rnd.uniform(-0.05, 0.05)
            if i < 3 and abs(((a + math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi) < 0.42:
                continue  # the fire mouth
            w = 2 * math.pi * r / n * rnd.uniform(0.86, 0.96)
            rr = r + rnd.uniform(-0.015, 0.02)
            m.box((0.17, w, h * rnd.uniform(0.88, 0.97)), (math.cos(a) * rr, math.sin(a) * rr, z + h / 2), stone,
                  0.035, rotation=(rnd.uniform(-0.04, 0.04), -0.35 * i / 5, a))
    # the arched mouth: lintel stone and the fire bed inside
    m.box((0.5, 0.2, 0.12), (0, -0.6, 0.6), stone, 0.04, rotation=(0.1, 0, 0))
    for sx in (-1, 1):
        m.box((0.13, 0.2, 0.5), (sx * 0.24, -0.6, 0.3), stone, 0.035, rotation=(0, 0, sx * 0.08))
    m.box((0.4, 0.2, 0.46), (0, -0.42, 0.3), p["black"], 0.02)
    m.box((0.34, 0.2, 0.06), (0, -0.58, 0.11), p["fire"], 0.02)  # glowing coals
    for k in range(5):
        m.box((0.24, 0.05, 0.05), (rnd.uniform(-0.08, 0.08), -0.58 + rnd.uniform(-0.06, 0.06), 0.15),
              p["dark_steel"], 0.01, rotation=(0, 0, rnd.uniform(-0.6, 0.6)))
    # iron hoops and the front band (Duo amber)
    m.torus(0.665, 0.022, (0, 0, 0.36), p["dark_steel"])
    m.torus(0.47, 0.02, (0, 0, 0.7), p["dark_steel"])
    m.box((0.62, 0.05, 0.06), (0, -0.7, 0.68), p["paint"], 0.01, rotation=(0.1, 0, 0))
    # the smelting pot in the open top
    m.ring(0.27, 0.2, 0.84, 0.97, (0, 0, 0), p["dark_steel"], n=32)
    m.cyl(0.2, 0.03, (0, 0, 0.92), p["molten"], vertices=28)
    m.point("smoke", (0, 0.05, 1.0))
    m.point("light", (0, -0.6, 0.3))
    flame(m, "fire", (0, -0.6, 0.12), size=0.5, frames=FRAMES, lean=0.0, seed=3)


def kit_dark(m):
    from families import kit
    return kit.H["material"]("stone_mortar", (0.16, 0.14, 0.12), 0.0, 0.95, noise=0.4)


FAMILY = {"key": "stone-furnace", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 45)}
