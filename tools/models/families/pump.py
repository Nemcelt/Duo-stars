"""Pump (1x2, 4 directions, pumping from south to north): an inline pipe
body, a painted motor on the south half, a turning coupling and a volute
casing on the north half with a window on top. Behind the window bars the
fluid swirls: a white turning part tinted by the fluid in game
(fluid_animation, runtime tint); the bars are the glass_pictures.

Tiers: 1 steel and amber; 2 bronze bands; 3 blue lights and a sight port;
4 titanium armour and motor fins; 5 gold window ring and a violet conduit;
6 cryonite crystals on the motor.
"""

import math

from . import kit

FRAMES = 16
L = 1.8  # footprint length (y), the collision box
WID = 0.58  # footprint width (x)
PZ = 0.2  # pipe axis height
CASING = (0, 0.32)  # casing centre (x, y)
CZ = 0.44  # casing top


def white_fluid():
    return kit.H["material"]("fam_fluid_white", (0.9, 0.9, 0.9), 0.0, 0.25, noise=0.2)


def pipe_body(m):
    p, t = m.p, m.tier
    m.box((WID - 0.02, L - 0.1, 0.06), (0, 0, 0.03), p["dark_steel"], 0.02)
    m.cyl(0.14, L - 0.04, (0, 0, PZ), p["pipe"], axis="y", vertices=24)
    for y in (-(L / 2 - 0.06), L / 2 - 0.06):
        m.cyl(0.19, 0.07, (0, y, PZ), p["trim"] if t >= 2 else p["steel"], axis="y", vertices=24)
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.5
            m.sphere(0.018, (0.155 * math.cos(a), y - 0.04 * (1 if y < 0 else -1), PZ + 0.155 * math.sin(a)),
                     p["dark_steel"])
    # flow arrow on the pipe (south to north)
    m.box((0.05, 0.22, 0.02), (0, -0.82 + 0.15, PZ + 0.14), p["hazard"], 0.005)


def casing(m):
    p, t = m.p, m.tier
    cx, cy = CASING
    m.cyl(0.27, CZ - 0.06, (cx, cy, 0.06 + (CZ - 0.06) / 2), p["frame"], vertices=40)
    m.cyl(0.29, 0.08, (cx, cy, 0.12), p["paint_dark"], vertices=40)
    m.ring(0.29, 0.19, CZ - 0.02, CZ + 0.04, (cx, cy, 0), p["dark_steel"], n=40)
    # the well under the window
    m.cyl(0.19, 0.04, (cx, cy, CZ - 0.06), p["black"], vertices=32)
    for k in range(8):  # casing bolts
        a = 2 * math.pi * k / 8
        m.sphere(0.02, (cx + 0.24 * math.cos(a), cy + 0.24 * math.sin(a), CZ + 0.045), p["steel"])
    if t >= 5:
        m.torus(0.22, 0.02, (cx, cy, CZ + 0.045), p["gold"])
    # fluid swirl behind the window: white, tinted by the fluid
    swirl = m.spin("fluid", FRAMES, turns=1 / 4, location=(cx, cy, CZ - 0.03))
    mat = white_fluid()
    with m.under(swirl):
        m.cyl(0.18, 0.02, (0, 0, -0.01), mat, vertices=32)
        for k in range(4):
            a = 2 * math.pi * k / 4
            for j in range(4):
                b = a + j * 0.3
                r = 0.05 + j * 0.035
                m.sphere(0.03, (r * math.cos(b), r * math.sin(b), 0.01), mat, scale=(1.4, 0.8, 0.4))
    # window bars (glass_pictures): a cross over the window
    glass = m.anim("glass", "color", 1)
    with m.under(glass):
        for a in (0, math.pi / 2):
            m.box((0.4, 0.03, 0.025), (cx, cy, CZ + 0.05), p["dark_steel"], 0.005, rotation=(0, 0, a + math.pi / 4))
        m.cyl(0.04, 0.03, (cx, cy, CZ + 0.055), p["trim"], vertices=16)


def motor(m):
    p, t = m.p, m.tier
    y0 = -0.42
    r = 0.2
    m.box((0.36, 0.5, 0.1), (0, y0, 0.12), p["dark_steel"], 0.02)  # motor stand
    m.cyl(r, 0.5, (0, y0, 0.36), p["paint"], axis="y", vertices=32)
    for k in range(5):
        m.cyl(r + 0.02, 0.02, (0, y0 - 0.18 + k * 0.09, 0.36), p["steel"], axis="y", vertices=32)
    m.cyl(r + 0.02, 0.06, (0, y0 - 0.26, 0.36), p["dark_steel"], axis="y", vertices=32)
    m.cyl(r - 0.04, 0.04, (0, y0 - 0.3, 0.36), p["black"], axis="y", vertices=24)  # fan cover
    m.box((0.12, 0.12, 0.08), (0, y0, 0.58), p["dark_steel"], 0.015)  # terminal box
    m.status_lights([(0.1, y0 - 0.27, 0.48), (-0.1, y0 - 0.27, 0.48)], r=0.025)
    if t >= 2:
        for y in (y0 - 0.2, y0 + 0.2):
            m.cyl(r + 0.03, 0.03, (0, y, 0.36), p["trim"], axis="y", vertices=32)
    if t >= 3:
        m.sight_port((0.2, y0 + 0.05, 0.36), r=0.05, facing=(1, 0, 0))
    if t >= 4:
        m.armour(0.4, 0.2, (-(r + 0.01), y0, 0.36), facing=(-1, 0, 0), bolts=False)
        for k in range(4):
            m.box((0.025, 0.4, 0.06), ((k - 1.5) * 0.06, y0, 0.58), p["frame"], 0.004)
    if t >= 5:
        m.conduits([[(0.24, -0.85, 0.1), (0.24, 0.0, 0.1), (0.2, 0.2, CZ - 0.05)]], r=0.022)
    if t >= 6:
        m.crystals((0, y0 - 0.05, 0.62), count=3, size=0.22, seed=4)
    # coupling between motor and casing, turning
    coupling = m.spin("coupling", FRAMES, axis="y", turns=1 / 4, location=(0, -0.08, 0.3))
    with m.under(coupling):
        m.cyl(0.09, 0.14, (0, 0, 0), p["steel"], axis="y", vertices=16)
        for k in range(4):
            a = 2 * math.pi * k / 4
            m.box((0.04, 0.12, 0.04), (0.09 * math.cos(a), 0, 0.09 * math.sin(a)), p["paint_dark"], 0.005)
    m.box((0.3, 0.03, 0.28), (0, 0.04, 0.3), p["dark_steel"], 0.01)  # casing flange behind it


def build(m):
    pipe_body(m)
    casing(m)
    motor(m)


FAMILY = {"key": "pump", "build": build, "directions": 4, "icon_view": (0, 45)}
