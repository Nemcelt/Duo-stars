"""Electric furnace (3x3): an induction crucible on a squat housing. Copper
coils wrap the crucible, whose open mouth shows the molten bath; a hot
loading door at the front, a transformer cabinet and insulator posts at
the back. Working, the bath bubbles and a pulse climbs the coils.

Tiers: 1 three coils, steel and amber; 2 bronze brackets and straps;
3 sight ports and blue lights, four coils; 4 titanium armour and cabinet
fins; 5 gold trim, violet conduits to the coils, five coils; 6 cryonite
crystals on the posts and a cyan core floating over the bath.
"""

import math
import random

from families import kit

COILS = {1: 3, 2: 3, 3: 4, 4: 4, 5: 5, 6: 5}
FRAMES = 16


def build(m):
    p, t = m.p, m.tier
    W = 2.9
    m.plinth(W, W)
    # housing: a low block with chamfered corners
    B = 2.62
    H1 = 0.78
    m.box((B, B, H1 - 0.14), (0, 0, 0.14 + (H1 - 0.14) / 2), p["frame"], 0.05)
    m.box((B + 0.04, B + 0.04, 0.06), (0, 0, H1), p["dark_steel"], 0.02)
    # painted panels on the sides and the front (two halves around the door)
    for sx in (-1, 1):
        m.box((0.04, B - 0.5, 0.42), (sx * (B / 2 + 0.005), 0, 0.46), p["paint"], 0.015)
        m.box((0.8, 0.04, 0.42), (sx * 0.86, -(B / 2 + 0.005), 0.46), p["paint"], 0.015)
        # side vents: slits glowing with the heat inside
        for k in range(4):
            z = 0.32 + 0.09 * k
            m.box((0.05, 0.7, 0.035), (sx * (B / 2 + 0.03), 0, z), p["fire"], 0.005)
            m.box((0.07, 0.74, 0.02), (sx * (B / 2 + 0.04), 0, z + 0.035), p["dark_steel"], 0.004)
    m.box((B - 0.5, 0.04, 0.42), (0, B / 2 + 0.005, 0.46), p["paint_dark"], 0.015)

    # loading door with a glowing slot, under a hood
    m.box((0.78, 0.12, 0.5), (0, -(B / 2 + 0.03), 0.44), p["dark_steel"], 0.025)
    m.box((0.6, 0.05, 0.08), (0, -(B / 2 + 0.1), 0.52), p["fire"], 0.01)
    m.box((0.64, 0.06, 0.03), (0, -(B / 2 + 0.11), 0.575), p["steel"], 0.008)
    m.box((0.64, 0.06, 0.03), (0, -(B / 2 + 0.11), 0.465), p["steel"], 0.008)
    m.box((0.9, 0.2, 0.06), (0, -(B / 2 + 0.06), 0.72), p["frame"], 0.02)
    m.box((0.7, 0.05, 0.05), (0, -(B / 2 + 0.12), 0.27), p["hazard"], 0.005)
    for sx in (-1, 1):  # door hinges and handle
        m.cyl(0.03, 0.12, (sx * 0.3, -(B / 2 + 0.1), 0.34), p["steel"], vertices=12)
    m.rod((-0.15, -(B / 2 + 0.13), 0.36), (0.15, -(B / 2 + 0.13), 0.36), 0.018, p["steel"])

    # the crucible: refractory shell narrowing to the open mouth
    R = 0.98
    top = 1.52
    m.lathe([(R, H1), (R, 1.3), (R * 0.92, 1.42), (0.62, top), (0.5, top), (0.5, top - 0.06)], (0, 0, 0),
            p["frame"], n=56, cap_bottom=False)
    m.cyl(R + 0.04, 0.08, (0, 0, H1 + 0.06), p["dark_steel"], vertices=56)
    m.ring(R + 0.012, R - 0.06, H1 + 0.11, H1 + 0.5, (0, 0, 0), p["paint"], n=56)  # painted band under the coils
    m.torus(0.56, 0.04, (0, 0, top), p["paint_dark"])
    m.ring(0.52, 0.4, top - 0.25, top - 0.04, (0, 0, 0), p["brick"], n=40)
    # the molten bath (glows in the glow pass)
    m.cyl(0.42, 0.04, (0, 0, top - 0.15), p["molten"], vertices=40)
    # induction coils around the shell
    coils = COILS[t]
    zs = [H1 + 0.16 + k * (0.46 / max(1, coils - 1)) for k in range(coils)]
    for z in zs:
        m.torus(R + 0.04, 0.035, (0, 0, z), p["copper"])
    for a in (0.6, 2.55, 4.2):  # coil clamps
        c, s = math.cos(a), math.sin(a)
        m.box((0.08, 0.08, zs[-1] - zs[0] + 0.14), (c * (R + 0.08), s * (R + 0.08), (zs[0] + zs[-1]) / 2),
              p["dark_steel"], 0.015, rotation=(0, 0, a))

    # back: transformer cabinet and two insulator posts feeding the coils
    m.box((1.1, 0.42, 0.55), (0, B / 2 - 0.14, H1 + 0.27), p["paint"], 0.03)
    m.box((1.14, 0.46, 0.05), (0, B / 2 - 0.14, H1 + 0.56), p["dark_steel"], 0.015)
    for sx in (-1, 1):
        x, y = sx * 1.08, 1.08
        m.box((0.3, 0.3, 0.12), (x, y, H1 + 0.06), p["dark_steel"], 0.02)
        m.cyl(0.05, 0.6, (x, y, H1 + 0.4), p["steel"], vertices=12)
        for k in range(4):
            m.cyl(0.11 - 0.012 * k, 0.05, (x, y, H1 + 0.2 + 0.11 * k), p["white"], vertices=20)
        m.sphere(0.06, (x, y, H1 + 0.72), p["copper"])
        m.pipe_path([(x, y, H1 + 0.72), (x * 0.78, y * 0.78, H1 + 0.72), (x * 0.7, y * 0.66, zs[-1])], 0.025,
                    p["copper"])
    # front corners: small control boxes with the status lamps
    for sx in (-1, 1):
        m.box((0.34, 0.3, 0.26), (sx * 1.06, -1.06, H1 + 0.13), p["dark_steel"], 0.02)
    m.status_lights([(-1.06, -1.22, H1 + 0.15), (1.06, -1.22, H1 + 0.15), (-0.98, -1.22, H1 + 0.15)], r=0.045)
    m.point("light", (0, 0, top + 0.2))

    # tier equipment
    m.corner_brackets(B, B, 0.15, H1)
    m.straps(B, B, (0.24, H1 - 0.08))
    if t >= 3:
        for sx in (-1, 1):
            m.sight_port((sx * 0.86, -(B / 2 + 0.02), 0.46), r=0.09)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(1.2, 0.36, (sx * (B / 2 + 0.03), 0, 0.68), facing=(sx, 0, 0), bolts=True)
        m.fins(-0.48, 0.48, B / 2 + 0.07, H1 + 0.05, H1 + 0.5, count=8, facing=(0, 1, 0))
    m.gold_trim(B, B, H1 - 0.03)
    if t >= 5:
        m.torus(0.6, 0.02, (0, 0, top + 0.01), p["gold"])
        for sx in (-1, 1):
            m.conduits([[(sx * 1.06, -1.06, H1 + 0.27), (sx * 0.72, -0.72, H1 + 0.4), (sx * 0.66, -0.66, zs[0])]],
                       r=0.03)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 1.08, 1.08, H1 + 0.76), count=3, size=0.28, seed=int(11 + sx))
        m.core((0, 0, top + 0.35), r=0.12, pulse=FRAMES)

    # working: the bath bubbles and a pulse climbs the coils
    m.anim("heat", "glow", FRAMES)
    blob = kit.emitter("efurnace_blob", (1.0, 0.62, 0.2), 2.2)
    pulse = kit.emitter("efurnace_coil", (1.0, 0.42, 0.1), 0.5)
    rnd = random.Random(3)
    bubbles = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0.05, 0.3), rnd.uniform(0, 1)) for _ in range(6)]
    for f, g in enumerate(m.frame_groups("heat")):
        with m.under(g):
            for a, r, phase in bubbles:
                s = math.sin(math.pi * ((f / FRAMES + phase) % 1))
                if s > 0.25:
                    m.sphere(0.05 * s + 0.015, (r * math.cos(a), r * math.sin(a), top - 0.13), blob,
                             scale=(1, 1, 0.5))
            lit = (f * coils) // FRAMES
            m.torus(R + 0.045, 0.03, (0, 0, zs[lit]), pulse)


FAMILY = {"key": "electric-furnace", "build": build, "directions": 1, "icon_view": (0, 45), "height": 0.5}
