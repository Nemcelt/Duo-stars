"""Accumulator (2x2): a square cabinet carrying a stack of coil rings round
a glass core, under a terminal cap wired to four insulator posts. Charging,
light climbs the stack; discharging, it runs down (tier colour).

Tiers: 1 steel and amber, 5 rings; 2 bronze brackets and straps; 3 sight
ports and blue lamps, 6 rings; 4 titanium armour and fins on the cap;
5 gold trims and violet conduits up the posts, 7 rings; 6 cryonite crystals
on the posts and a cyan core in the cap.
"""

import math

from families import boiler as parts

FRAMES = 12
STACK_Z0, STACK_Z1 = 0.62, 1.38


def rings(t):
    return {1: 5, 2: 5, 3: 6, 4: 6, 5: 7, 6: 7}[t]


def ring_heights(t):
    n = rings(t)
    return [STACK_Z0 + 0.06 + (STACK_Z1 - STACK_Z0 - 0.12) * k / (n - 1) for k in range(n)]


def build(m):
    p, t = m.p, m.tier
    W = 1.78
    m.plinth(1.9, 1.9, h=0.1)
    # cabinet
    CH = 0.56
    m.box((W - 0.1, W - 0.1, CH - 0.1), (0, 0, 0.1 + (CH - 0.1) / 2), p["frame"], 0.04)
    for sx in (-1, 1):
        m.box((0.04, W - 0.5, CH - 0.28), (sx * (W / 2 - 0.04), 0, 0.33), p["paint"], 0.012)
    m.box((W - 0.5, 0.04, CH - 0.28), (0, -(W / 2 - 0.04), 0.33), p["paint"], 0.012)
    m.box((W - 0.04, W - 0.04, 0.06), (0, 0, CH), p["dark_steel"], 0.02)
    m.box((0.5, 0.05, 0.08), (0, -(W / 2 - 0.01), 0.2), p["hazard"], 0.008)
    for sx in (-1, 1):  # vents
        for k in range(3):
            m.box((0.26, 0.03, 0.025), (sx * 0.52, -(W / 2 - 0.02), 0.22 + 0.05 * k), p["dark_steel"], 0.004)
    m.status_lights([(0.0, -(W / 2 - 0.01), 0.42), (-0.3, -(W / 2 - 0.01), 0.42), (0.3, -(W / 2 - 0.01), 0.42)],
                    r=0.035)
    if t >= 3:
        for sx in (-1, 1):
            m.sight_port((sx * 0.52, -(W / 2 - 0.03), 0.38), r=0.06)
    m.corner_brackets(W - 0.1, W - 0.1, 0.12, CH)
    m.straps(W - 0.1, W - 0.1, (0.22,))
    if t >= 4:
        for sx in (-1, 1):
            m.armour(1.0, 0.26, (sx * (W / 2 - 0.03), 0, 0.33), facing=(sx, 0, 0))
    m.gold_trim(W - 0.1, W - 0.1, CH - 0.03)
    # the stack: base collar, glass core, coil rings
    m.cyl(0.42, 0.08, (0, 0, CH + 0.06), p["frame"], vertices=40)
    m.cyl(0.16, STACK_Z1 - STACK_Z0, (0, 0, (STACK_Z0 + STACK_Z1) / 2), p["glass"], vertices=32)
    m.cyl(0.09, STACK_Z1 - STACK_Z0, (0, 0, (STACK_Z0 + STACK_Z1) / 2), p["conduit"], vertices=20)
    for z in ring_heights(t):
        m.torus(0.27, 0.06, (0, 0, z), p["copper"])
        m.torus(0.33, 0.015, (0, 0, z), p["paint"])
    for k in range(3):  # spacer rods
        a = 2 * math.pi * k / 3 + 0.3
        m.rod((0.36 * math.cos(a), 0.36 * math.sin(a), STACK_Z0), (0.36 * math.cos(a), 0.36 * math.sin(a), STACK_Z1),
              0.02, p["dark_steel"])
    # terminal cap
    m.cyl(0.4, 0.1, (0, 0, STACK_Z1 + 0.05), p["frame"], vertices=40)
    m.cyl(0.3, 0.08, (0, 0, STACK_Z1 + 0.14), p["paint"], vertices=40)
    m.sphere(0.12, (0, 0, STACK_Z1 + 0.2), p["trim"], scale=(1, 1, 0.6))
    if t >= 4:
        for k in range(3):
            m.cyl(0.36 - 0.03 * k, 0.02, (0, 0, STACK_Z1 + 0.22 + 0.04 * k), p["titanium"], vertices=32)
    if t >= 6:
        m.core((0, 0, STACK_Z1 + 0.42), r=0.1)
    # insulator posts at the corners, cables to the cap
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.66, sy * 0.66
            m.cyl(0.08, 0.06, (x, y, CH + 0.05), p["dark_steel"], vertices=16)
            for k in range(4):
                m.cyl(0.075 - 0.008 * (k % 2), 0.07, (x, y, CH + 0.12 + 0.075 * k), p["white"], vertices=16)
            m.sphere(0.04, (x, y, CH + 0.45), p["copper"])
            m.pipe_path([(x, y, CH + 0.45), (x * 0.6, y * 0.6, STACK_Z1 + 0.1), (x * 0.4, y * 0.4, STACK_Z1 + 0.1)],
                        0.018, p["rubber"])
            if t >= 5:
                m.conduits([[(x, y - sy * 0.09, CH + 0.06), (x, y - sy * 0.09, CH + 0.42)]], r=0.018)
            if t >= 6:
                m.crystals((x, y, CH + 0.48), count=3, size=0.18, seed=60 + sx + 3 * sy)

    # charge and discharge: a glowing band runs up (charge) or down (discharge) the stack
    glow = parts.kit().emitter(f"pw_charge_{t}", parts.kit().TIER_GLOW[t], 1.4)
    hs = ring_heights(t)
    m.flows = {}
    for name, sign in (("charge", 1), ("discharge", -1)):
        m.anim(name, "glow", FRAMES)
        groups = m.frame_groups(name)
        for f, g in enumerate(groups):
            u = f / FRAMES if sign > 0 else 1 - f / FRAMES
            with m.under(g):
                for k, z in enumerate(hs):
                    level = k / (len(hs) - 1)
                    d = min(abs(level - u), 1 - abs(level - u))  # wraps round
                    if d < 0.3:
                        r = 0.065 * (1 - d / 0.3) + 0.01
                        m.torus(0.27, r, (0, 0, z), glow)
                m.cyl(0.11, 0.12, (0, 0, STACK_Z0 + (STACK_Z1 - STACK_Z0) * u), glow, vertices=16)
        m.flows[name] = groups


def render(stage, m):
    every = stage.meshes()
    flowing = {o for groups in m.flows.values() for g in groups for o in parts.objects(g)}
    static = [o for o in every if o not in flowing]
    parts.turn(stage, 0)
    plist = [
        {"name": "body", "visible": lambda v: static},
        {"name": "shadow", "passes": ["shadow"], "visible": lambda v: static},
    ]
    for name, groups in m.flows.items():
        plist.append({"name": name, "views": list(range(FRAMES)), "passes": ["glow"],
                      "visible": lambda f, g=groups: parts.objects(g[f]),
                      "holdout": lambda f: [o for o in static if o.active_material is None
                                            or o.active_material.name != "glass"]})
    return parts.render_parts(stage, plist)


def preview(d):
    return [("shadow", "shadow", 0, "shadow"), ("body", "color", 0, "normal"), ("body", "glow", 0, "add"),
            ("charge", "glow", 3, "add")]


FAMILY = {"key": "accumulator", "build": build, "render": render, "icon_view": (0, 45), "preview": preview}
