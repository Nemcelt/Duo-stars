"""Lightning rod (tier 1, 1x1) and lightning collector (tiers 2 to 6, 2x2):
a lattice mast of painted steel on a basalt-and-steel foot, a copper rod
in insulator collars at its tip (where the lightning strikes: the
prototype's lightning_strike_offset). The collector stands on a capacitor
cabinet, four-legged, and carries a crown cage of holmium spikes round its
rod. Charging, light runs down the mast into the foot; discharging, the
capacitors glow and small arcs crackle on the crown.

Tiers: 1 the slim rod; 2 the collector, bronze brackets and collars; 3 sight
ports and blue lights, a second crown ring; 4 titanium armour on the cabinet
and fins; 5 gold trim and violet conduits up the legs; 6 cryonite crystals
on the crown and a cyan core in the cage.
"""

import math
import random

from mathutils import Vector

from families import boiler as parts
from families import kit
from families.foundry import band, planet

FRAMES = 16
TIP = {1: 4.1, 2: 4.8}  # lightning_strike_offset of the rod and the collector


def tip_of(t):
    return TIP[1] if t == 1 else TIP[2]


def lattice(m, legs, b0, b1, z0, z1, mat, leg_r, brace_r, segments):
    """A tapering lattice mast: `legs` legs from half span b0 (z0) to b1 (z1)."""
    corners = []
    for k in range(legs):
        a = 2 * math.pi * k / legs + (math.pi / 4 if legs == 4 else math.pi / 2)
        corners.append((math.cos(a), math.sin(a)))

    def at(c, z):
        b = b0 + (b1 - b0) * (z - z0) / (z1 - z0)
        return Vector((c[0] * b, c[1] * b, z))
    for c in corners:
        m.rod(tuple(at(c, z0)), tuple(at(c, z1)), leg_r, mat, vertices=10)
    for s in range(segments):
        za = z0 + (z1 - z0) * s / segments
        zb = z0 + (z1 - z0) * (s + 1) / segments
        for k in range(legs):
            c, d = corners[k], corners[(k + 1) % legs]
            m.rod(tuple(at(c, zb)), tuple(at(d, zb)), brace_r, mat, vertices=8)
            if s % 2 == 0:
                m.rod(tuple(at(c, za)), tuple(at(d, zb)), brace_r * 0.8, mat, vertices=6)
            else:
                m.rod(tuple(at(d, za)), tuple(at(c, zb)), brace_r * 0.8, mat, vertices=6)
    return lambda z: [at(c, z) for c in corners]


def rod_tip(m, q, z0, tip, r=0.05):
    """The copper rod in white insulator collars, up to the strike point."""
    p = m.p
    m.cyl(r * 1.6, 0.12, (0, 0, z0 + 0.06), p["dark_steel"], vertices=16)
    for k in range(4):
        m.cyl(r * 2.4 - 0.02 * (k % 2), 0.07, (0, 0, z0 + 0.16 + 0.08 * k), p["white"], vertices=16)
    m.cyl(r, tip - z0 - 0.5, (0, 0, (tip + z0 + 0.5) / 2 - 0.1), p["copper"], vertices=16)
    m.cone(r, 0.0, 0.22, (0, 0, tip - 0.11), p["copper"], vertices=16)
    m.sphere(r * 1.5, (0, 0, tip - 0.55), p["copper"])


def build_rod(m, q):
    p = m.p
    tip = tip_of(1)
    m.box((0.82, 0.82, 0.1), (0, 0, 0.05), p["dark_steel"], 0.02)
    m.box((0.66, 0.66, 0.22), (0, 0, 0.16), q["basalt_light"], 0.04)
    m.box((0.5, 0.5, 0.06), (0, 0, 0.3), p["paint"], 0.015)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.sphere(0.03, (sx * 0.27, sy * 0.27, 0.27), p["steel"])
    top = 3.45
    m.mast_points = lattice(m, 3, 0.26, 0.07, 0.32, top, p["paint"], 0.03, 0.014, 8)
    m.cyl(0.11, 0.08, (0, 0, top), p["dark_steel"], vertices=16)
    rod_tip(m, q, top + 0.03, tip, r=0.04)
    # ground cable and a small junction box with its lamp
    m.box((0.18, 0.06, 0.16), (0.12, -0.34, 0.24), p["dark_steel"], 0.015)
    m.status_lights([(0.12, -0.375, 0.27)], r=0.025)
    m.pipe_path([(0, -0.2, 0.33), (0.0, -0.05, 1.2)], 0.015, p["rubber"])
    m.flow = {"mast": (0.32, top), "foot": (0, 0, 0.3), "crown": [], "caps": [(0, 0, 0.3)]}


def cabinet(m, q):
    p, t = m.p, m.tier
    W = 1.7
    CH = 0.62
    m.plinth(1.9, 1.9, h=0.1)
    m.box((W - 0.1, W - 0.1, CH - 0.1), (0, 0, 0.1 + (CH - 0.1) / 2), q["basalt"], 0.04)
    for k in range(4):  # painted panels on every side
        rot = k * math.pi / 2
        c, s = math.cos(rot), math.sin(rot)
        m.box((W - 0.55, 0.04, CH - 0.3), (-s * (W / 2 - 0.04), c * (W / 2 - 0.04), 0.36), p["paint"], 0.012,
              rotation=(0, 0, rot))
    m.box((W - 0.04, W - 0.04, 0.06), (0, 0, CH), p["dark_steel"], 0.02)
    fy = -(W / 2 - 0.02)
    m.box((0.5, 0.04, 0.07), (0, fy, 0.2), p["hazard"], 0.008)
    m.box((0.3, 0.03, 0.1), (-0.15, fy - 0.01, 0.42), p["window"], 0.006)
    m.status_lights([(0.25, fy - 0.01, 0.42), (0.25, fy - 0.01, 0.3), (0.35, fy - 0.01, 0.42)], r=0.03)
    if t >= 3:
        m.sight_port((-0.45, fy - 0.01, 0.38), r=0.06)
    m.corner_brackets(W - 0.1, W - 0.1, 0.12, CH)
    m.straps(W - 0.1, W - 0.1, (0.22,))
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.9, 0.3, (sx * (W / 2 - 0.02), 0, 0.36), facing=(sx, 0, 0))
    if t >= 5:
        band(m, W - 0.1, W - 0.1, CH - 0.05, p["gold"], h=0.035)
    # capacitor cans in the corners of the cabinet top
    caps = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.6, sy * 0.6
            m.cyl(0.15, 0.32, (x, y, CH + 0.19), p["frame"], vertices=24)
            m.cyl(0.155, 0.04, (x, y, CH + 0.1), p["trim"] if t >= 2 else p["dark_steel"], vertices=24)
            m.cyl(0.1, 0.05, (x, y, CH + 0.37), p["white"], vertices=16)
            m.sphere(0.04, (x, y, CH + 0.42), p["copper"])
            if t >= 4:
                for j in range(5):
                    a = 2 * math.pi * j / 5
                    m.box((0.1, 0.02, 0.24), (x + 0.16 * math.cos(a), y + 0.16 * math.sin(a), CH + 0.2),
                          p["frame"], 0.004, rotation=(0, 0, a))
            caps.append((x, y, CH + 0.2))
    return CH, caps


def build_collector(m, q):
    p, t = m.p, m.tier
    tip = tip_of(t)
    CH, caps = cabinet(m, q)
    top = 3.8
    m.mast_points = lattice(m, 4, 0.45, 0.13, CH + 0.03, top, p["paint"], 0.045, 0.018, 9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.16, 0.16, 0.06), (sx * 0.32, sy * 0.32, CH + 0.05), p["dark_steel"], 0.01)
    m.cyl(0.2, 0.1, (0, 0, top), p["dark_steel"], vertices=24)
    rod_tip(m, q, top + 0.05, tip, r=0.055)
    # the crown cage round the rod
    zc = top + 0.5
    rings = [zc] + ([zc + 0.26] if t >= 3 else [])
    crown = []
    for z in rings:
        m.torus(0.36, 0.03, (0, 0, z), q["holmium"])
    n = 6 if t < 5 else 8
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        m.rod((0.06 * c, 0.06 * s, top + 0.2), (0.36 * c, 0.36 * s, zc), 0.018, p["steel"])
        end = (0.44 * c, 0.44 * s, rings[-1] + 0.3)
        m.rod((0.36 * c, 0.36 * s, rings[0]), end, 0.02, q["holmium"])
        m.sphere(0.035, end, q["holmium"])
        crown.append(end)
        if t >= 6 and k % 2 == 0:
            m.crystals((0.36 * c, 0.36 * s, rings[0]), count=2, size=0.16, seed=70 + k)
    if t >= 6:
        m.core((0, 0, zc + 0.12), r=0.09, pulse=None)
    if t >= 2:
        for z in (1.4, 2.4):
            for pt in m.mast_points(z):
                m.sphere(0.06, tuple(pt), p["trim"], scale=(1, 1, 0.7))
    if t >= 5:
        for k, pt in enumerate(m.mast_points(CH + 0.05)):
            hi = m.mast_points(top - 0.1)[k]
            m.conduits([[tuple(pt + Vector((0, 0, 0.02))), tuple(hi)]], r=0.018)
    # down conductors from the crown to the capacitors
    for x, y, z in caps:
        m.pipe_path([(x, y, z + 0.22), (x * 0.4, y * 0.4, z + 0.5), (x * 0.25, y * 0.25, CH + 0.6)], 0.018,
                    p["rubber"])
    m.flow = {"mast": (CH + 0.03, top), "foot": (0, 0, CH), "crown": crown, "caps": caps}


def flows(m, q):
    """Charge: a band of light runs down the mast into the foot. Discharge:
    the capacitors glow and arcs crackle round the crown."""
    t = m.tier
    glow = kit.emitter(f"lr_glow_{t}", kit.TIER_GLOW[t], 1.4)
    bolt = kit.emitter("lr_bolt", (0.85, 0.75, 1.0), 5.0)
    z0, z1 = m.flow["mast"]
    tip = tip_of(t)
    rnd = random.Random(50 + t)
    m.flows = {}
    m.anim("charge", "glow", FRAMES)
    groups = m.frame_groups("charge")
    for f, g in enumerate(groups):
        u = f / (FRAMES - 1)
        with m.under(g):
            fade = 1 - u
            if fade > 0.05:  # the tip still hot from the strike
                m.sphere(0.06 + 0.12 * fade, (0, 0, tip - 0.1), bolt)
            z = z1 + (z0 - z1) * min(1, u * 1.15)
            m.cyl(0.035 if t == 1 else 0.05, max(0.05, tip - 0.3 - z) * 0.35, (0, 0, z + 0.15), glow, vertices=12)
            for pt in m.mast_points(max(z0, min(z1, z))):
                m.sphere(0.05 if t == 1 else 0.07, tuple(pt), glow)
            if u > 0.6:
                for c in m.flow["caps"]:
                    m.sphere(0.05 + 0.08 * (u - 0.6) / 0.4, (c[0], c[1], c[2] + 0.2), glow)
    m.flows["charge"] = groups
    m.anim("discharge", "glow", FRAMES)
    groups = m.frame_groups("discharge")
    for f, g in enumerate(groups):
        u = f / (FRAMES - 1)
        level = 0.5 + 0.5 * math.cos(math.pi * u)
        with m.under(g):
            for c in m.flow["caps"]:
                if t == 1:
                    m.cyl(0.07, 0.3 * level + 0.02, (c[0], c[1], c[2] + 0.02), glow, vertices=16)
                    continue
                for j in range(3):  # the cans glow in rings, fading from the top
                    if level > j / 3:
                        m.torus(0.165, 0.02 + 0.015 * level, (c[0], c[1], c[2] - 0.08 + 0.12 * j), glow)
                m.sphere(0.05 + 0.04 * level, (c[0], c[1], c[2] + 0.22), glow)
            crown = m.flow["crown"]
            if crown and f % 3 != 2:
                a = Vector(crown[f % len(crown)])
                b = Vector(crown[(f + 2) % len(crown)])
                pts = [a.lerp(b, s / 5) + Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05),
                                                  0.12 * math.sin(math.pi * s / 5) + rnd.uniform(-0.04, 0.04)))
                       for s in range(6)]
                m.pipe_path([tuple(v) for v in pts], 0.012, bolt)
            if not crown and f % 4 == 0:
                m.sphere(0.07, (0, 0, tip - 0.1), bolt)
    m.flows["discharge"] = groups


def build(m):
    q = planet(m)
    if m.tier == 1:
        build_rod(m, q)
    else:
        build_collector(m, q)
    m.point("tip", (0, 0, tip_of(m.tier)))
    flows(m, q)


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
                      "holdout": lambda f: static})
    meta = parts.render_parts(stage, plist)
    meta["points"] = {"tip": parts.screen(stage, (0, 0, tip_of(m.tier)))}
    return meta


FAMILY = {"key": "lightning-rod", "build": build, "render": render, "icon_view": (0, 35)}
