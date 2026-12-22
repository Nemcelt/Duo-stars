"""Stone furnace (2x2, no tiers), after the base game's: a stepped pyramid of
rough-cut blocks with a course of amber glazed bricks, a square smelting throat
glowing in its flat top, and a stone mouth standing out at the front where the
fire burns while it works. It leans in, so its back stays inside its box.
"""

import math
import random

from families.oil_refinery import flame

FRAMES = 16
CY = -0.12  # the pyramid's centre
COURSES = 6
S0, S1, TOP = 0.64, 0.3, 0.74  # half widths at the ground and the top, height


def build(m):
    p = m.p
    rnd = random.Random(2)
    stone, dark = p["stone"], kit_dark(m)
    m.box((1.4, 1.34, 0.05), (0, CY, 0.025), stone, 0.02)
    # mortar core
    m.cone((S0 - 0.05) * math.sqrt(2), (S1 - 0.04) * math.sqrt(2), TOP - 0.04, (0, CY, TOP / 2), dark, vertices=4,
           rotation=(0, 0, math.pi / 4))
    lean = math.atan2(S0 - S1, TOP)
    h = TOP / COURSES
    for i in range(COURSES):
        z = (i + 0.5) * h
        s = S0 + (S1 - S0) * z / TOP
        n = max(3, 6 - i // 2 - (i % 2))
        for k in range(4):  # the four faces
            rot = k * math.pi / 2
            c, q = math.cos(rot), math.sin(rot)
            w = 2 * s / n
            for j in range(n):
                u = -s + (j + 0.5) * w
                if k == 2 and i < 3 and abs(u) < 0.2:
                    continue  # the fire mouth
                d = s - 0.06 + rnd.uniform(-0.012, 0.012)
                glazed = i in (2, 3) and (j + i) % 2 == 0
                m.box((w * rnd.uniform(0.88, 0.95), 0.15, h * rnd.uniform(0.86, 0.94)), (c * u - q * d, CY + q * u + c * d, z),
                      p["paint"] if glazed else stone, 0.03, rotation=(lean * c, lean * q, rot))
    # the flat top: a rim of big blocks round the throat
    for k in range(4):
        rot = k * math.pi / 2
        c, q = math.cos(rot), math.sin(rot)
        m.box((0.6, 0.14, 0.13), (-q * 0.24, CY + c * 0.24, TOP + 0.02), stone, 0.035, rotation=(0, 0, rot))
    m.box((0.36, 0.36, 0.03), (0, CY, TOP + 0.0), p["molten"], 0.0)
    for sx in (-1, 1):  # iron bars over the throat
        m.box((0.03, 0.42, 0.03), (sx * 0.08, CY, TOP + 0.07), p["dark_steel"], 0.005)
    # the mouth: jambs, a lintel and a sill standing out of the front face
    for sx in (-1, 1):
        for i in range(3):
            m.box((0.15, 0.24, 0.13), (sx * 0.22 + rnd.uniform(-0.01, 0.01), -0.76, 0.09 + i * 0.135), stone, 0.03,
                  rotation=(0, 0, rnd.uniform(-0.05, 0.05)))
    m.box((0.34, 0.26, 0.13), (-0.15, -0.75, 0.5), stone, 0.035)
    m.box((0.3, 0.26, 0.13), (0.17, -0.75, 0.5), stone, 0.035)
    m.box((0.6, 0.2, 0.05), (0, -0.82, 0.035), stone, 0.02)
    m.box((0.3, 0.16, 0.38), (0, -0.66, 0.24), p["black"], 0.01)
    m.box((0.27, 0.16, 0.06), (0, -0.79, 0.08), p["fire"], 0.02)  # glowing coals
    for k in range(4):
        m.box((0.2, 0.045, 0.045), (rnd.uniform(-0.04, 0.04), -0.8 + rnd.uniform(-0.05, 0.05), 0.12), p["dark_steel"], 0.01,
              rotation=(0, 0, rnd.uniform(-0.6, 0.6)))
    m.point("smoke", (0, CY, TOP + 0.1))
    m.point("light", (0, -0.8, 0.25))
    flame(m, "fire", (0, -0.8, 0.1), size=0.42, frames=FRAMES, lean=0.0, seed=3)


def kit_dark(m):
    from families import kit
    return kit.H["material"]("stone_mortar", (0.16, 0.14, 0.12), 0.0, 0.95, noise=0.4)


FAMILY = {"key": "stone-furnace", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 45)}
