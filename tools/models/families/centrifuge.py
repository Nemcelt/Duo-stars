"""Centrifuge (3x3), Duo Stars signature (tmp/PLAN-redesign.md), from the base
game's silhouette: three fat perforated drums in a triangle (one behind, two
in front), each crowned with a stack of ribbed coils and served by a yellow
crane arm, a small copper-topped tower at the centre, copper cables between
the drums, round dark pads underneath. Duo dress: drum shells in the tier
paint, the Duo pair (amber and blue) round the front drums' feet, light
rings on the pads.

Inside its box by design: the game draws a point at screen y = -(y + z), so
the back drum and its arm are lower than the front ones.

Working: the coil stacks turn (rotor) and the perforations glow green (tubes).

Tiers: 2 bronze bands on the drums; 3 blue lamps on the tower; 4 titanium
caps on the coils; 5 gold rims and violet conduits along the cables;
6 cryonite crystals on the pads and a cyan core on the tower.
"""

import math

from families import kit
from families.duo import DUO_AMBER, DUO_BLUE, on_its_tiles
from families.research import paint

FRAMES = 16
# x, y, shell radius, shell height, coil height, crane height
DRUMS = ((-0.62, -0.5, 0.56, 0.52, 0.34, 1.05), (0.62, -0.5, 0.56, 0.52, 0.34, 1.05),
         (0.0, 0.62, 0.5, 0.36, 0.2, 0.62))
PAD = 0.1


def coil_points(x, y, r):
    return [(x + r * math.cos(a), y + r * math.sin(a)) for a in [2 * math.pi * k / 14 for k in range(14)]]


def drum(m, x, y, r, h, ch, front):
    p, t = m.p, m.tier
    m.cyl(r + 0.1, PAD, (x, y, PAD / 2), p["dark_steel"], vertices=40)  # the round pad
    m.cyl(r + 0.02, 0.05, (x, y, PAD + 0.025), p["frame"], vertices=40)
    m.cyl(r, h, (x, y, PAD + 0.05 + h / 2), p["paint"], vertices=40)  # the perforated shell
    for row in range(3):
        zr = PAD + 0.14 + row * (h - 0.18) / 2.5
        for k in range(14):
            a = 2 * math.pi * (k + 0.5 * row) / 14
            m.sphere(0.035, (x + r * math.cos(a), y + r * math.sin(a), zr), p["rubber"], scale=(1, 1, 1))
    top = PAD + 0.05 + h
    m.torus(r - 0.02, 0.035, (x, y, top), p["gold"] if t >= 5 else p["dark_steel"])
    if t >= 2:
        m.cyl(r + 0.015, 0.05, (x, y, PAD + 0.12), p["bronze"], vertices=40)
    if front:  # the Duo pair round the front drums' feet
        for k, color in enumerate((paint("duo_amber", DUO_AMBER), paint("duo_blue", DUO_BLUE))):
            m.cyl(r + 0.012, 0.035, (x, y, PAD + 0.2 + k * 0.05), color, vertices=40)
    m.cyl(r * 0.78, 0.04, (x, y, top + 0.01), p["dark_steel"], vertices=36)  # the lid round the coils
    return top


def crane(m, x, y, base_z, h, toward):
    """A yellow crane arm: a post beside the drum and a jib over its coils."""
    p = m.p
    px, py = x + toward[0] * 0.5, y + toward[1] * 0.5
    m.rod((px, py, base_z), (px, py, base_z + h), 0.035, p["hazard"])
    m.rod((px + 0.06, py, base_z), (px + 0.06, py, base_z + h * 0.9), 0.02, p["hazard"])
    m.rod((px, py, base_z + h), (x, y, base_z + h - 0.08), 0.03, p["hazard"])
    m.box((0.08, 0.08, 0.1), (x, y, base_z + h - 0.12), p["dark_steel"], 0.015)
    m.rod((x, y, base_z + h - 0.17), (x, y, base_z + h - 0.3), 0.008, p["steel"], 6)


def build(m):
    p, t = m.p, m.tier
    with on_its_tiles(m, 3):
        m.plinth(2.9, 2.9, h=0.05)
        tops = []
        for x, y, r, h, ch, cz in DRUMS:
            tops.append(drum(m, x, y, r, h, ch, y < 0))
        # the central tower with its copper top
        m.cyl(0.2, 0.6, (0, 0.02, PAD + 0.3), p["frame"], vertices=28)
        m.cyl(0.22, 0.06, (0, 0.02, PAD + 0.62), p["dark_steel"], vertices=28)
        m.sphere(0.17, (0, 0.02, PAD + 0.66), p["copper"], scale=(1, 1, 0.7))
        if t >= 3:
            for a in (0.8, 2.35):
                m.sphere(0.035, (0.2 * math.cos(a), 0.02 - 0.2 * math.sin(a), PAD + 0.45), p["light"])
        if t >= 6:
            m.core((0, 0.02, PAD + 0.9), r=0.08)
        # copper cables from the tower to each drum
        for x, y, r, h, ch, cz in DRUMS:
            d = math.hypot(x, y - 0.02)
            ux, uy = x / d, (y - 0.02) / d
            m.pipe_path([(ux * 0.2, 0.02 + uy * 0.2, PAD + 0.35), (ux * (d - r) * 0.6, 0.02 + uy * (d - r) * 0.6, PAD + 0.2),
                         (x - ux * r, y - uy * r, PAD + 0.25)], 0.03, p["copper"])
            if t >= 5:
                m.conduits([[(ux * 0.22, 0.02 + uy * 0.22, PAD + 0.5), (x - ux * (r + 0.02), y - uy * (r + 0.02), PAD + 0.45)]],
                           r=0.02)
        # the crane arms: outward on the front drums, a short one on the back drum
        for (x, y, r, h, ch, cz), toward in zip(DRUMS, ((-1, 0), (1, 0), (0.8, -0.2))):
            crane(m, x, y, PAD, cz, toward)
        if t >= 6:
            for x, y, *_ in DRUMS[:2]:
                m.crystals((x * 1.5, y - 0.35, 0.05), count=2, size=0.18, seed=int(7 + x * 3))
        for x, y, r, *_ in DRUMS:  # light rings on the pads
            m.torus(r + 0.08, 0.015, (x, y, PAD + 0.005), p["light"])
        m.point("light", (0, 0, PAD + 0.9))

        # working: the coil stacks turn and the perforations glow
        rotor = m.anim("rotor", "color", FRAMES)
        heads = []
        with m.under(rotor):
            for (x, y, r, h, ch, cz), top in zip(DRUMS, tops):
                hub = m.empty("coil_stack", rotor, location=(x, y, top + 0.03))
                heads.append(hub)
                with m.under(hub):
                    for k in range(4):  # the ribbed coils, narrowing upwards
                        rr = r * (0.66 - 0.08 * k)
                        m.torus(rr, 0.045, (0, 0, 0.04 + k * ch / 4), p["titanium"] if t >= 4 else p["steel"])
                    m.cyl(r * 0.3, ch, (0, 0, ch / 2), p["dark_steel"], vertices=20)
                    for k in range(3):
                        a = 2 * math.pi * k / 3
                        m.box((r * 0.5, 0.04, 0.03), (math.cos(a) * r * 0.25, math.sin(a) * r * 0.25, ch + 0.01),
                              p["paint"], 0.005, rotation=(0, 0, a))

        def turn(f):
            for k, hub in enumerate(heads):
                hub.rotation_euler = (0, 0, (2 * math.pi / 3) * f / FRAMES * (1 if k % 2 == 0 else -1))
        m.anims["rotor"]["set"] = turn
        m.anim("tubes", "glow", FRAMES)
        for f, g in enumerate(m.frame_groups("tubes")):
            level = 0.5 + 0.5 * math.sin(2 * math.pi * f / FRAMES) ** 2
            glow = kit.emitter(f"centrifuge_holes_{f}", (0.3, 1.0, 0.25), 0.9 * level)
            with m.under(g):
                for x, y, r, h, *_ in DRUMS:
                    for row in range(3):
                        zr = PAD + 0.14 + row * (h - 0.18) / 2.5
                        for k in range(14):
                            a = 2 * math.pi * (k + 0.5 * row) / 14
                            if math.sin(a) < 0.2:  # only the holes the camera sees
                                m.sphere(0.03, (x + (r + 0.004) * math.cos(a), y + (r + 0.004) * math.sin(a), zr),
                                         glow)


FAMILY = {"key": "centrifuge", "build": build, "directions": 1, "icon_view": (0, 70)}
