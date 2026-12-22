"""Accumulator (2x2), after the base game's: four fat cells standing in a
trussed tray, a terminal cap on each, yellow leads to a bus block between them,
and a white aerial at each corner. Charging, light climbs the cells;
discharging, it runs down (tier colour).

The cells are oval (squashed in depth, as the base game draws them), which
keeps their tops inside the 2x2 box (CLAUDE.md).

Tiers: 1 steel and amber bands; 2 bronze bands and tray corners; 3 blue lamps
and sight ports; 4 titanium armour on the tray, fins on the caps; 5 gold bands
and violet conduits up the cells; 6 cryonite crystals and a cyan core on the
bus block.
"""

import math

from families import boiler as parts
from families.research import group

FRAMES = 12
CELL_R, CELL_X = 0.4, 0.42
CELL_YS = (-0.55, -0.02)  # front and back rows
SQUASH = 0.66  # depth of the oval cells
Z0, Z1 = 0.16, 0.56  # the cells


def build(m):
    p, t = m.p, m.tier
    K = parts.kit()
    metal = K.H["material"]("accu_cell", (0.42, 0.47, 0.6), 0.75, 0.32, noise=0.15)
    yellow = K.H["material"]("accu_lead", (0.85, 0.62, 0.04), 0.0, 0.45)
    red = K.H["material"]("accu_red", (0.6, 0.05, 0.04), 0.0, 0.5)
    blue = K.H["material"]("accu_blue", (0.05, 0.16, 0.65), 0.0, 0.5)
    band = p["gold"] if t >= 5 else p["bronze"] if t >= 2 else p["paint"]
    # the tray: a floor, a trussed front, side rails, feet
    y0, y1 = -0.92, 0.62
    mid, depth = (y0 + y1) / 2, y1 - y0
    m.box((1.8, depth, 0.07), (0, mid, 0.09), p["dark_steel"], 0.02)
    for z in (0.1, 0.27):
        m.box((1.84, 0.05, 0.045), (0, y0, z), p["frame"], 0.01)
    for k in range(9):
        x = -0.84 + k * 0.21
        a, b = (0.115, 0.255) if k % 2 else (0.255, 0.115)
        if k < 8:
            m.rod((x, y0, a), (x + 0.21, y0, b), 0.014, p["frame"], vertices=8)
    for sx in (-1, 1):
        m.box((0.05, depth, 0.16), (sx * 0.89, mid, 0.17), p["paint"], 0.012)
        for y in (y0 + 0.04, y1 - 0.04):
            m.box((0.13, 0.13, 0.26), (sx * 0.86, y, 0.13), p["trim"] if t >= 2 else p["dark_steel"], 0.02)
    m.box((0.4, 0.03, 0.09), (0, y0 - 0.025, 0.185), p["hazard"], 0.006)
    # low electronics behind the cells
    m.box((1.3, 0.24, 0.14), (0, 0.44, 0.18), p["paint_dark"], 0.03)
    for k in range(7):
        m.box((0.06, 0.2, 0.02), (-0.48 + 0.16 * k, 0.44, 0.26), p["dark_steel"], 0.004)
    # the four cells
    m.cells = [(sx * CELL_X, y) for y in CELL_YS for sx in (-1, 1)]
    for x, y in m.cells:
        with group(m, (x, y, 0), scale=(1, SQUASH, 1)):
            m.cyl(CELL_R + 0.015, 0.05, (0, 0, Z0), p["dark_steel"], vertices=48)
            m.cyl(CELL_R, Z1 - Z0, (0, 0, (Z0 + Z1) / 2), metal, vertices=48, bevel=0.03)
            m.cyl(CELL_R + 0.012, 0.07, (0, 0, Z1 - 0.09), band, vertices=48)
            m.torus(CELL_R - 0.05, 0.02, (0, 0, Z1), p["frame"])
            m.cyl(0.2, 0.05, (0, 0, Z1 + 0.02), p["dark_steel"], vertices=32)
            m.cone(0.16, 0.09, 0.08, (0, 0, Z1 + 0.08), p["frame"], vertices=28)
            m.cyl(0.05, 0.05, (0, 0, Z1 + 0.13), p["copper"], vertices=16)
            if t >= 4:
                for k in range(8):
                    a = 2 * math.pi * k / 8
                    m.box((0.09, 0.02, 0.05), (0.26 * math.cos(a), 0.26 * math.sin(a), Z1 + 0.025), p["titanium"], 0.004,
                          rotation=(0, 0, a))
            if t >= 5:
                for a in (-math.pi / 2 - 0.5, -math.pi / 2 + 0.5):
                    c, s = math.cos(a) * (CELL_R + 0.012), math.sin(a) * (CELL_R + 0.012)
                    m.conduits([[(c, s, Z0 + 0.04), (c, s, Z1 - 0.13)]], r=0.02)
        # the lead: up from the cap and over to the bus
        inner = 0.09 if x > 0 else -0.09
        m.pipe_path([(x, y, Z1 + 0.13), (x * 0.8, y - 0.02, Z1 + 0.2), (x * 0.45, y - 0.03, Z1 + 0.18), (inner, y - 0.02, Z1 + 0.08)],
                    0.03, yellow)
    # the bus block between the cells
    m.box((0.17, 0.78, 0.12), (0, -0.28, Z1 + 0.03), p["white"], 0.025)
    for k in range(5):
        y = -0.6 + 0.16 * k
        m.box((0.2, 0.05, 0.03), (0, y, Z1 + 0.095), p["copper"] if k % 2 else p["dark_steel"], 0.006)
    # corner aerials with their wires
    for sx in (-1, 1):
        for y, z in ((-0.84, 0.52), (0.36, 0.52)):
            x = sx * 0.87
            m.rod((sx * 0.84, y, 0.26), (x, y, z - 0.08), 0.022, p["white"], vertices=10)
            for k in range(2):
                m.cyl(0.04, 0.02, (x, y, z - 0.09 + 0.045 * k), p["white"], vertices=16)
            m.sphere(0.026, (x, y, z), p["white"])
            m.pipe_path([(x, y, z - 0.09), (sx * 0.72, y - 0.02 if y < 0 else y, 0.34), (sx * 0.5, y - 0.03 if y < 0 else y, 0.27)],
                        0.013, red if sx > 0 else blue)
    m.status_lights([(0.0, y0 - 0.045, 0.27), (-0.5, y0 - 0.03, 0.27), (0.5, y0 - 0.03, 0.27)], r=0.03)
    if t >= 3:
        for sx in (-1, 1):
            m.sight_port((sx * CELL_X, CELL_YS[0] - CELL_R * SQUASH - 0.005, 0.38), r=0.06)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.42, 0.12, (sx * 0.5, y0 - 0.02, 0.185))
            m.box((0.02, 0.9, 0.12), (sx * 0.92, mid, 0.18), p["titanium"], 0.008)
    if t >= 6:
        m.core((0, -0.28, Z1 + 0.16), r=0.075)
        for sx in (-1, 1):
            m.crystals((sx * 0.55, 0.44, 0.25), count=3, size=0.16, seed=60 + sx)

    # charge and discharge: a glowing ring runs up (charge) or down (discharge) every cell
    glow = K.emitter(f"pw_charge_{t}", K.TIER_GLOW[t], 1.4)
    m.flows = {}
    levels = 6
    for name, sign in (("charge", 1), ("discharge", -1)):
        m.anim(name, "glow", FRAMES)
        groups = m.frame_groups(name)
        for f, g in enumerate(groups):
            u = f / FRAMES if sign > 0 else 1 - f / FRAMES
            with m.under(g):
                for x, y in m.cells:
                    holder = m.empty("ring", g, location=(x, y, 0))
                    holder.scale = (1, SQUASH, 1)
                    with m.under(holder):
                        for k in range(levels):
                            level = k / (levels - 1)
                            d = min(abs(level - u), 1 - abs(level - u))  # wraps round
                            if d < 0.3:
                                m.torus(CELL_R, 0.026 * (1 - d / 0.3) + 0.006, (0, 0, Z0 + 0.05 + (Z1 - Z0 - 0.19) * level), glow)
                        m.sphere(0.03 + 0.02 * (0.5 + 0.5 * math.cos(2 * math.pi * u)), (0, 0, Z1 + 0.16), glow)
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
