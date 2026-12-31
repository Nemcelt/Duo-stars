"""Inserters (1x1): a turntable on a footing plate, and an arm the engine
draws in two parts, rotated and stretched between the platform and the hand
position. Shared by every inserter family (bulk_inserter.py,
stack_inserter.py, burner_inserter.py and long_handed_inserter.py import
`family`).

Three silhouettes that read apart in a dense base:
  inserter  a round drum, a slim I-beam arm and a two-finger claw (also the
            burner and long-handed inserters, with their own paint and drive)
  bulk      a wide, heavy platform with twin drive motors and rams, a double
            beam and a six-finger shovel claw with a scoop plate
  stack     a steel machine whose tier paint is only on stacked plates: a
            stacking mast on the platform, plates along the arm, and a
            forklift fork that clamps a stack of plates

Parts written to frames.json (one sheet each):
  platform         4 directions (north, east, south, west), colour and glow
  platform_shadow  its shadow, 4 directions
  hand_base        the arm from the shoulder (bottom of the frame) to the
                   elbow (top), seen from straight above, 136 px high at 128 px
                   per tile (drawn at scale 0.25), like the vanilla sprite
  hand_open, hand_closed   the hand from the elbow (bottom) to the claw (top),
                   164 px high; colour and a shadow silhouette
The joints sit on the same rows as in the vanilla sprites, so the engine
stretches and turns them the same way; the frames are centred on the arm axis.

Model: pickup side +Y (north), drop side -Y. The drop side carries a hazard
plate, the pickup side an intake lip.

Tiers: 1 steel and amber; 2 bronze brackets, straps and rivets; 3 sight port
and blue lamps; 4 titanium skirt, armour plates and fins; 5 gold trim and
violet conduits; 6 cryonite crystals and a cyan core in the hub.
"""

import math
import os
import shutil

import bpy
from mathutils import Vector

from families import kit

DIRS = kit.DIRECTIONS
HAND_PX = 128  # hand sprites: 128 px per tile (drawn at scale 0.25)
HUB_Z = 0.13  # top of the turntable
HUB_SHIFT = 0.16  # the platform is drawn south so the hub top sits on the tile centre, like vanilla

# per kind: frames (px) of the base arm and the hands, claw width, platform size, drum, beam width
STYLES = {
    "inserter": {"base": (32, 136), "closed": (72, 164), "open": (72, 164), "claw": 0.40, "plate": 0.68,
                 "drum": 0.21, "beam": 0.14},
    "burner": {"base": (32, 136), "closed": (72, 164), "open": (72, 164), "claw": 0.38, "plate": 0.66,
               "drum": 0.2, "beam": 0.14},
    "long": {"base": (32, 136), "closed": (72, 164), "open": (72, 164), "claw": 0.40, "plate": 0.68,
             "drum": 0.21, "beam": 0.13},
    "bulk": {"base": (40, 136), "closed": (100, 164), "open": (130, 164), "claw": 0.72, "plate": 0.84,
             "drum": 0.25, "beam": 0.2},
    "stack": {"base": (32, 136), "closed": (72, 164), "open": (72, 164), "claw": 0.38, "plate": 0.7,
              "drum": 0.2, "beam": 0.13},
}


def own_paint(m, kind):
    """The single (tierless) inserters have their own paint."""
    material = kit.H["material"]
    if kind == "burner":  # blackened iron with bronze fittings
        m.p["paint"] = material("ins_burner_paint", (0.20, 0.17, 0.15), 0.6, 0.6, noise=0.35)
        m.p["paint_dark"] = material("ins_burner_dark", (0.09, 0.08, 0.075), 0.6, 0.6, noise=0.3)
        m.p["trim"] = m.p["bronze"]
        m.p["fire"] = material("ins_burner_embers", (0.3, 0.08, 0.02), 0.0, 0.8, emit=((1.0, 0.35, 0.05), 2.0))
    elif kind == "long":  # deep teal, hazard on the long reach
        m.p["paint"] = material("ins_long_paint", (0.07, 0.40, 0.38), 0.4, 0.4, noise=0.12)
        m.p["paint_dark"] = material("ins_long_dark", (0.04, 0.17, 0.17), 0.45, 0.5, noise=0.15)


# ---------------------------------------------------------------- platforms

def footing(m, w, d, deck):
    """Chamfered footing plate w x d with a deck of material `deck`, corner
    bolts, the drop-side hazard plate and the pickup-side intake lip."""
    p = m.p
    m.box((w, d, 0.05), (0, 0, 0.025), p["dark_steel"], 0.06)
    m.box((w - 0.07, d - 0.07, 0.025), (0, 0, 0.055), deck, 0.025)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.028, 0.03, (sx * (w / 2 - 0.07), sy * (d / 2 - 0.07), 0.07), p["trim"], vertices=6)
    m.box((0.30 if w < 0.8 else 0.44, 0.07, 0.03), (0, -(d / 2 - 0.02), 0.07), p["hazard"], 0.01)
    m.box((0.22, 0.06, 0.05), (0, d / 2 - 0.03, 0.07), p["dark_steel"], 0.015)
    m.box((0.16, 0.02, 0.02), (0, d / 2 - 0.005, 0.09), p["trim"], 0.005)


def drum(m, r, mat=None):
    p = m.p
    m.cyl(r, 0.07, (0, 0, 0.095), mat or p["paint"], vertices=40)
    m.torus(r, 0.014, (0, 0, 0.128), p["trim"])
    m.cyl(r - 0.065, 0.02, (0, 0, HUB_Z), p["dark_steel"], vertices=40)
    m.cyl(0.055, 0.03, (0, 0, HUB_Z + 0.01), p["steel"], vertices=24)
    for k in range(8):  # turntable bolts
        a = 2 * math.pi * (k + 0.5) / 8
        m.sphere(0.012, ((r - 0.035) * math.cos(a), (r - 0.035) * math.sin(a), HUB_Z - 0.003), p["steel"])


def platform_tiers(m, w, d, r, fins_x):
    """Tier equipment of a platform: corner brackets and drum rivets (2), sight
    port (3), titanium skirt and fins at x = fins_x (4), gold ring and
    conduits (5), crystals and the hub core (6)."""
    p, t = m.p, m.tier
    if t >= 2:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (w / 2 - 0.035), sy * (d / 2 - 0.035)
                m.box((0.11, 0.025, 0.05), (x - sx * 0.04, y, 0.085), p["trim"], 0.008)
                m.box((0.025, 0.11, 0.05), (x, y - sy * 0.04, 0.085), p["trim"], 0.008)
        for k in range(10):
            a = 2 * math.pi * k / 10
            m.sphere(0.011, ((r + 0.002) * math.cos(a), (r + 0.002) * math.sin(a), 0.085), p["trim"])
    if t >= 3:
        m.sight_port((0, -r, 0.095), r=0.03)
    if t >= 4:
        m.ring(r + 0.035, r + 0.005, 0.06, 0.1, (0, 0, 0), p["titanium"], n=40)
        for x in fins_x:
            for k in range(4):
                m.box((0.012, 0.03, 0.07), (x, -0.06 + 0.04 * k, 0.1), p["frame"], 0.003)
    if t >= 5:
        m.torus(r + 0.035, 0.01, (0, 0, 0.103), p["gold"])
        for x in fins_x:
            sx = 1 if x > 0 else -1
            for sy in (-1, 1):
                m.conduits([[(x - sx * 0.11, sy * 0.07, 0.07), (sx * r * 0.7, sy * r * 0.7, 0.07),
                             (0, sy * (r + 0.03), 0.07)]], r=0.013)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * (w / 2 - 0.08), -(d / 2 - 0.1), 0.06), count=3, size=0.11, seed=3 + sx)
        m.sphere(0.035, (0, 0, HUB_Z + 0.03), p["core"])


def platform(m, kind):
    """The classic platform (inserter, burner, long-handed)."""
    p, t, s = m.p, m.tier, STYLES[kind]
    W, r = s["plate"], s["drum"]
    footing(m, W, W, p["paint"])
    drum(m, r)
    # drive: a motor box on the east side (a firebox for the burner)
    mx = r + 0.07
    if kind == "burner":
        m.box((0.13, 0.2, 0.13), (mx, 0, 0.11), p["paint_dark"], 0.02)
        m.box((0.02, 0.12, 0.06), (mx + 0.066, 0, 0.1), p["fire"], 0.005)
        for z in (0.08, 0.1, 0.12):  # grate bars over the fire
            m.box((0.02, 0.13, 0.008), (mx + 0.072, 0, z), p["dark_steel"], 0)
        m.cyl(0.028, 0.16, (mx - 0.02, 0.07, 0.24), p["paint_dark"], vertices=16)  # chimney
        m.cyl(0.036, 0.02, (mx - 0.02, 0.07, 0.32), p["trim"], vertices=16)
    else:
        m.box((0.11, 0.18, 0.1), (mx, 0, 0.1), p["paint_dark"], 0.02)
        m.cyl(0.04, 0.06, (mx, 0, 0.165), p["steel"], vertices=16)
        m.sphere(0.02, (mx, -0.05, 0.155), p["light"])
        if t >= 3:
            m.sphere(0.02, (mx, 0.05, 0.155), p["light"])
    if kind == "long":  # a counterweight on the pickup side
        m.box((0.2, 0.08, 0.08), (0, r + 0.03, 0.1), p["paint_dark"], 0.02)
        m.box((0.2, 0.02, 0.03), (0, r + 0.075, 0.1), p["hazard"], 0.005)
    platform_tiers(m, W, W, r, [mx + 0.06])


def bulk_platform(m, kind):
    """Wide and heavy: twin drive motors lying along the arm axis, a big drum,
    hydraulic rams and chunky feet."""
    p, t, s = m.p, m.tier, STYLES[kind]
    W, D, r = s["plate"], s["plate"] - 0.1, s["drum"]
    footing(m, W, D, p["paint"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.14, 0.14, 0.07), (sx * (W / 2 - 0.05), sy * (D / 2 - 0.05), 0.035), p["paint_dark"], 0.02)
    drum(m, r)
    mx = W / 2 - 0.1
    for sx in (-1, 1):  # twin motors with ribs and end caps, a gearbox to the drum
        m.cyl(0.08, 0.34, (sx * mx, 0, 0.13), p["paint_dark"], axis="y", vertices=24)
        for y in (-0.17, 0.17):
            m.cyl(0.07, 0.03, (sx * mx, y, 0.13), p["steel"], axis="y", vertices=24)
        for y in (-0.09, -0.03, 0.03, 0.09):
            m.cyl(0.085, 0.012, (sx * mx, y, 0.13), p["frame"], axis="y", vertices=24)
        m.box((0.1, 0.12, 0.08), (sx * (r + 0.03), 0, 0.1), p["dark_steel"], 0.02)
        m.sphere(0.022, (sx * mx, -0.1, 0.215), p["light"])
        if t >= 3:
            m.sphere(0.022, (sx * mx, 0.1, 0.215), p["light"])
    for sy in (-1, 1):  # rams from the feet to the drum
        for sx in (-1, 1):
            a = (sx * (W / 2 - 0.1), sy * (D / 2 - 0.08), 0.07)
            b = (sx * (r - 0.06), sy * (r - 0.02), 0.125)
            m.rod(a, b, 0.02, p["steel"], vertices=10)
            m.cyl(0.03, 0.04, a, p["paint_dark"], vertices=12)
    platform_tiers(m, W, D, r, [])
    if t >= 4:  # titanium ribs on the motors
        for sx in (-1, 1):
            m.cyl(0.088, 0.05, (sx * mx, 0, 0.13), p["titanium"], axis="y", vertices=24)


def stack_platform(m, kind):
    """A steel deck and drum, the tier paint on stacked plates: a stacking mast
    (two rails and a stack of plates) on the east side, painted corner plates."""
    p, t, s = m.p, m.tier, STYLES[kind]
    W, r = s["plate"], s["drum"]
    footing(m, W, W, p["frame"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.13, 0.13, 0.02), (sx * (W / 2 - 0.1), sy * (W / 2 - 0.1), 0.075), p["paint"], 0.006)
    drum(m, r, p["frame"])
    m.torus(r - 0.02, 0.016, (0, 0, 0.1), p["paint"])
    # stacking mast
    mx, my = r + 0.1, 0.04
    m.box((0.22, 0.26, 0.05), (mx, my, 0.085), p["dark_steel"], 0.015)
    for dx in (-0.075, 0.075):
        m.box((0.035, 0.035, 0.62), (mx + dx, my + 0.1, 0.4), p["dark_steel"], 0.008)
    m.box((0.2, 0.05, 0.04), (mx, my + 0.1, 0.71), p["trim"], 0.01)
    for k in range(5):  # the stack: plates offset a little, like stacked items
        mat = p["paint"] if k % 2 == 0 else p["steel"]
        m.box((0.2, 0.2, 0.045), (mx + 0.01 * (k % 2), my - 0.01, 0.14 + 0.075 * k), mat, 0.01,
              rotation=(0, 0, 0.07 * (k % 3 - 1)))
    m.box((0.16, 0.04, 0.05), (mx, my + 0.08, 0.5), p["paint"], 0.01)  # carriage on the rails
    m.sphere(0.022, (mx, my + 0.1, 0.75), p["light"])
    if t >= 3:
        m.sphere(0.02, (-(r + 0.05), -0.12, 0.1), p["light"])
    # a chain guard on the west side
    m.box((0.06, 0.24, 0.06), (-(r + 0.05), 0.02, 0.09), p["paint"], 0.015)
    platform_tiers(m, W, W, r, [-(r + 0.09)])


# ---------------------------------------------------------------- arm parts
# Built flat along +Y (frame up), seen from straight above, centred on the
# frame centre; z = 0 is the arm's mid-plane.

BASE_SHOULDER, BASE_ELBOW = -0.455, 0.435  # vanilla rows 126 and 12 of 136


def joints(m, r_eye=0.085, r_shoulder=0.062):
    p, t = m.p, m.tier
    y0, y1 = BASE_SHOULDER, BASE_ELBOW
    m.cyl(r_shoulder, 0.06, (0, y0, 0), p["dark_steel"], vertices=24)
    m.cyl(0.03, 0.08, (0, y0, 0.01), p["trim"], vertices=16)
    m.cyl(r_eye, 0.06, (0, y1, 0.005), p["dark_steel"], vertices=32)
    m.torus(r_eye * 0.78, 0.011, (0, y1, 0.035), p["trim"])
    if t >= 6:
        m.sphere(0.034, (0, y1, 0.04), p["core"])
    else:
        m.cyl(0.032, 0.08, (0, y1, 0.012), p["steel"], vertices=16)


def base_tiers(m, w):
    p, t = m.p, m.tier
    y0, y1 = BASE_SHOULDER, BASE_ELBOW
    L = y1 - y0
    if t >= 2:
        for y in (y0 + 0.22, y1 - 0.26):
            m.box((w + 0.024, 0.026, 0.066), (0, y, 0), p["trim"], 0.006)
    if t >= 3:
        m.sphere(0.018, (0, y0 + 0.1, 0.03), p["light"])
    if t >= 4:
        for sx in (-1, 1):
            m.box((0.022, L * 0.42, 0.065), (sx * (w / 2 + 0.006), (y0 + y1) / 2 - 0.02, 0.004), p["titanium"], 0.005)
    if t >= 5:
        m.rod((-0.02, y0 + 0.1, 0.036), (-0.02, y1 - 0.12, 0.036), 0.009, p["conduit"], vertices=8)
    if t >= 6:
        m.crystals((0, (y0 + y1) / 2 + 0.05, 0.02), count=3, size=0.07, seed=7)


def hand_base(m, kind):
    """The classic base arm: an I-beam (a truss for the long-handed)."""
    p = m.p
    w = STYLES[kind]["beam"]
    y0, y1 = BASE_SHOULDER, BASE_ELBOW
    L = y1 - y0
    if kind == "long":  # a truss: two rails and a zigzag web
        for sx in (-1, 1):
            m.box((0.034, L - 0.08, 0.045), (sx * 0.05, (y0 + y1) / 2, 0), p["paint"], 0.008)
        n = 6
        for k in range(n):
            a = y0 + 0.05 + (L - 0.1) * k / n
            b = y0 + 0.05 + (L - 0.1) * (k + 1) / n
            sx = 1 if k % 2 == 0 else -1
            m.rod((-sx * 0.05, a, 0.005), (sx * 0.05, b, 0.005), 0.013, p["frame"], vertices=8)
    else:
        m.box((w, L - 0.06, 0.05), (0, (y0 + y1) / 2, 0), p["paint"], 0.012)
        for sx in (-1, 1):  # flanges: an I-beam from above
            m.box((0.018, L - 0.1, 0.06), (sx * (w / 2 - 0.004), (y0 + y1) / 2, 0.003), p["frame"], 0.004)
        m.box((w * 0.34, L - 0.3, 0.012), (0, (y0 + y1) / 2 + 0.02, 0.028), p["paint_dark"], 0.004)
    joints(m)
    base_tiers(m, w)


def bulk_base(m, kind):
    """A double beam with cross ties and a hydraulic ram down the middle."""
    p = m.p
    w = STYLES[kind]["beam"]
    y0, y1 = BASE_SHOULDER, BASE_ELBOW
    L = y1 - y0
    for sx in (-1, 1):
        m.box((0.07, L - 0.06, 0.055), (sx * 0.062, (y0 + y1) / 2, 0), p["paint"], 0.012)
        m.box((0.016, L - 0.12, 0.06), (sx * 0.092, (y0 + y1) / 2, 0.003), p["frame"], 0.004)
    for k in range(4):
        m.box((0.1, 0.035, 0.04), (0, y0 + 0.16 + k * 0.19, -0.005), p["dark_steel"], 0.006)
    m.cyl(0.026, 0.4, (0, y0 + 0.32, 0.01), p["paint_dark"], axis="y", vertices=16)
    m.rod((0, y0 + 0.5, 0.01), (0, y1 - 0.1, 0.01), 0.014, p["steel"], vertices=10)
    joints(m, r_eye=0.1, r_shoulder=0.075)
    base_tiers(m, w)


def stack_base(m, kind):
    """A dark beam carrying a row of plates in the tier paint (stacked items)."""
    p = m.p
    w = STYLES[kind]["beam"]
    y0, y1 = BASE_SHOULDER, BASE_ELBOW
    L = y1 - y0
    m.box((w, L - 0.06, 0.05), (0, (y0 + y1) / 2, 0), p["frame"], 0.012)
    for k in range(5):
        m.box((w + 0.02, 0.1, 0.03), (0, y0 + 0.16 + k * 0.13, 0.03), p["paint"], 0.008)
    for sx in (-1, 1):
        m.box((0.014, L - 0.12, 0.06), (sx * (w / 2 + 0.003), (y0 + y1) / 2, 0.003), p["frame"], 0.004)
    joints(m)
    base_tiers(m, w)


HAND_ELBOW, HAND_WRIST, HAND_TIP = -0.6, 0.33, 0.61  # vanilla rows 159, 40 and 4 of 164


def finger(m, root_x, angle, length, width, mat, tip):
    """A finger from (root_x, wrist) along +Y turned by `angle` (radians, + = outward to the right)."""
    a = Vector((math.sin(angle), math.cos(angle), 0))
    base = Vector((root_x, HAND_WRIST + 0.03, 0))
    mid = base + a * (length / 2)
    end = base + a * (length - 0.025)
    m.box((width, length, 0.045), tuple(mid), mat, 0.01, rotation=(0, 0, -angle))
    m.box((width + 0.016, 0.05, 0.05), tuple(end), tip, 0.01, rotation=(0, 0, -angle))
    m.cyl(width * 0.55, 0.06, tuple(base), m.p["dark_steel"], vertices=12)


def hand_tiers(m, claw, strut_w):
    p, t = m.p, m.tier
    y0, yw = HAND_ELBOW, HAND_WRIST
    if t >= 2:
        for y in (y0 + 0.25, y0 + 0.6):
            m.box((strut_w + 0.03, 0.026, 0.066), (0, y, 0), p["trim"], 0.006)
    if t >= 3:
        m.sphere(0.02, (-0.05, yw - 0.04, 0.04), p["light"])
    if t >= 4:
        m.box((0.085, 0.3, 0.012), (0, y0 + 0.3, 0.034), p["titanium"], 0.004)
        for sy in (-1, 1):
            for sx in (-1, 1):
                m.sphere(0.008, (sx * 0.03, y0 + 0.3 + sy * 0.13, 0.041), p["dark_steel"])
    if t >= 5:
        m.box((claw - 0.06, 0.016, 0.01), (0, yw - 0.022, 0.033), p["gold"], 0.003)
        m.rod((-0.035, y0 + 0.08, 0.036), (-0.035, yw - 0.1, 0.036), 0.009, p["conduit"], vertices=8)
    if t >= 6:
        m.crystals((0, yw - 0.04, 0.03), count=3, size=0.075, seed=11)


def hand(m, kind, opened):
    """The classic two-finger claw."""
    p, s = m.p, STYLES[kind]
    y0, yw = HAND_ELBOW, HAND_WRIST
    length = HAND_TIP - yw - 0.03
    m.cyl(0.055, 0.05, (0, y0 + 0.01, 0), p["dark_steel"], vertices=20)
    if kind == "long":
        for sx in (-1, 1):
            m.box((0.034, yw - y0 - 0.06, 0.045), (sx * 0.05, (y0 + yw) / 2 - 0.02, 0), p["paint"], 0.008)
        for k in range(6):
            a = y0 + 0.05 + (yw - y0 - 0.14) * k / 6
            b = y0 + 0.05 + (yw - y0 - 0.14) * (k + 1) / 6
            sx = 1 if k % 2 == 0 else -1
            m.rod((-sx * 0.05, a, 0.005), (sx * 0.05, b, 0.005), 0.013, p["frame"], vertices=8)
    else:
        m.box((0.14, yw - y0 - 0.06, 0.05), (0, (y0 + yw) / 2 - 0.02, 0), p["paint"], 0.012)
        m.box((0.04, yw - y0 - 0.3, 0.012), (0, (y0 + yw) / 2 - 0.04, 0.028), p["paint_dark"], 0.004)
        if kind != "burner":  # the claw's actuator
            m.cyl(0.022, 0.2, (0.03, yw - 0.22, 0.035), p["paint_dark"], axis="y", vertices=12)
            m.rod((0.03, yw - 0.14, 0.035), (0.03, yw - 0.04, 0.035), 0.01, p["steel"], vertices=8)
    m.box((0.16, 0.1, 0.07), (0, yw - 0.04, 0), p["dark_steel"], 0.015)
    claw = s["claw"]
    m.box((claw, 0.07, 0.055), (0, yw + 0.01, 0.005), p["frame"], 0.012)
    for sx in (-1, 1):
        m.box((0.03, 0.08, 0.06), (sx * (claw / 2 - 0.015), yw + 0.01, 0.006), p["trim"], 0.008)
    if kind == "long":
        m.box((claw - 0.1, 0.03, 0.01), (0, yw + 0.01, 0.034), p["hazard"], 0.003)
    if opened:
        roots, angles = (-0.15, 0.15), (-0.32, 0.32)
    else:
        roots, angles = (-0.095, 0.095), (0.07, -0.07)
    for x, a in zip(roots, angles):
        finger(m, x, a, length, 0.045, p["steel"], p["trim"])
    hand_tiers(m, claw, 0.105)


def bulk_hand(m, kind, opened):
    """A wide shovel: double strut and ram, a scoop plate and six chunky fingers."""
    p, t = m.p, m.tier
    y0, yw = HAND_ELBOW, HAND_WRIST
    length = HAND_TIP - yw - 0.04
    m.cyl(0.07, 0.05, (0, y0 + 0.01, 0), p["dark_steel"], vertices=20)
    for sx in (-1, 1):
        m.box((0.075, yw - y0 - 0.06, 0.055), (sx * 0.068, (y0 + yw) / 2 - 0.02, 0), p["paint"], 0.012)
    m.cyl(0.032, 0.42, (0, y0 + 0.36, 0.012), p["paint_dark"], axis="y", vertices=16)
    m.rod((0, y0 + 0.5, 0.012), (0, yw - 0.06, 0.012), 0.018, p["steel"], vertices=12)
    m.box((0.32, 0.12, 0.075), (0, yw - 0.05, 0), p["dark_steel"], 0.018)
    claw = STYLES[kind]["claw"] * (1.0 if opened else 0.9)
    m.box((claw, 0.08, 0.06), (0, yw + 0.01, 0.005), p["frame"], 0.014)
    for sx in (-1, 1):
        m.box((0.045, 0.1, 0.07), (sx * (claw / 2 - 0.02), yw + 0.01, 0.006), p["trim"], 0.01)
    # the scoop plate between the finger roots, its edge striped
    m.box((claw - 0.1, 0.12, 0.016), (0, yw + 0.1, -0.02), p["paint_dark"], 0.008)
    m.box((claw - 0.14, 0.02, 0.012), (0, yw + 0.155, -0.008), p["hazard"], 0.004)
    if opened:
        roots, angles = (-0.32, -0.19, -0.06, 0.06, 0.19, 0.32), (-0.38, -0.2, -0.06, 0.06, 0.2, 0.38)
    else:
        roots, angles = (-0.275, -0.165, -0.055, 0.055, 0.165, 0.275), (0.03, 0.015, 0, 0, -0.015, -0.03)
    for x, a in zip(roots, angles):
        finger(m, x, a, length, 0.06, p["steel"], p["trim"])
    hand_tiers(m, claw, 0.21)
    if t >= 3:
        m.sphere(0.02, (0.05, yw - 0.04, 0.04), p["light"])


def stack_hand(m, kind, opened):
    """A forklift fork: a carriage on two rails and two flat tines; closed, a
    clamp holds a stack of plates on the tines."""
    p, t = m.p, m.tier
    y0, yw = HAND_ELBOW, HAND_WRIST
    m.cyl(0.055, 0.05, (0, y0 + 0.01, 0), p["dark_steel"], vertices=20)
    m.box((0.13, yw - y0 - 0.06, 0.05), (0, (y0 + yw) / 2 - 0.02, 0), p["frame"], 0.012)
    for k in range(4):
        m.box((0.15, 0.09, 0.03), (0, y0 + 0.17 + k * 0.17, 0.03), p["paint"], 0.008)
    # mast rails and the carriage
    for sx in (-1, 1):
        m.box((0.03, 0.2, 0.06), (sx * 0.13, yw - 0.06, 0.005), p["frame"], 0.006)
    m.box((0.32, 0.06, 0.06), (0, yw - 0.12, 0.005), p["dark_steel"], 0.012)
    m.box((0.44, 0.08, 0.065), (0, yw + 0.0, 0.01), p["paint"], 0.012)
    m.box((0.38, 0.02, 0.014), (0, yw - 0.02, 0.045), p["hazard"], 0.004)
    # tines: long flat forks
    gap = 0.18 if opened else 0.13
    for sx in (-1, 1):
        m.box((0.07, HAND_TIP - yw - 0.02, 0.03), (sx * gap, (yw + HAND_TIP) / 2 + 0.01, -0.01), p["steel"], 0.008)
        m.box((0.06, 0.04, 0.028), (sx * gap, HAND_TIP - 0.02, -0.01), p["trim"], 0.008)
    if not opened:  # the clamped stack of plates
        for k in range(3):
            mat = p["paint"] if k % 2 == 0 else p["steel"]
            m.box((0.34 - 0.03 * k, 0.2 - 0.02 * k, 0.03), (0.012 * (k % 2), 0.47, 0.02 + 0.034 * k), mat, 0.006,
                  rotation=(0, 0, 0.05 * (k - 1)))
        m.box((0.06, 0.24, 0.02), (0, 0.46, 0.125), p["dark_steel"], 0.006)
    hand_tiers(m, 0.34, 0.13)


PLATFORMS = {"bulk": bulk_platform, "stack": stack_platform}
BASES = {"bulk": bulk_base, "stack": stack_base}
HANDS = {"bulk": bulk_hand, "stack": stack_hand}


def parts_of(kind):
    return PLATFORMS.get(kind, platform), BASES.get(kind, hand_base), HANDS.get(kind, hand)


# ---------------------------------------------------------------- model

def make_build(kind):
    make_platform, make_base, make_hand = parts_of(kind)

    def build(m):
        own_paint(m, kind)
        make_platform(m, kind)
        # the icon's arm: raised from the hub, the hand reaching down (not in the platform sheet)
        arm = m.empty("icon_arm", location=(0, 0, HUB_Z + 0.03))
        m.icon_arm = arm
        arm.rotation_euler = (math.radians(38), 0, 0)
        with m.under(m.empty("icon_base", arm, location=(0, -BASE_SHOULDER, 0))):
            make_base(m, kind)
        wrist = m.empty("icon_wrist", arm, location=(0, BASE_ELBOW - BASE_SHOULDER, 0))
        wrist.rotation_euler = (math.radians(-95), 0, 0)
        size = 1.35 if kind == "bulk" else 1
        hand_group = m.empty("icon_hand", wrist, location=(0, -HAND_ELBOW * size, 0))
        hand_group.scale = (size,) * 3
        with m.under(hand_group):
            # the stack inserter shows its clamped stack, the bulk inserter a crate
            make_hand(m, kind, kind not in ("stack", "bulk"))
            if kind == "bulk":
                wood = kit.H["material"]("inserter_crate", (0.52, 0.33, 0.16), 0.0, 0.75, noise=0.3)
                m.box((0.5, 0.34, 0.34), (0, 0.60, 0), wood, 0.02)
                for s in (-1, 1):
                    m.box((0.06, 0.36, 0.36), (s * 0.2, 0.60, 0), m.p["dark_steel"], 0.01)
    return build


def shoot_top(stage, path, size, visible):
    """Renders `visible` seen from straight above, centred on the origin, at
    HAND_PX px per tile, into out/<path>-color.png (and the shadow silhouette)."""
    H = kit.H
    scene = stage.scene
    stretch = stage.root.parent
    stretch.scale = (1, 1, 1)
    camera = stage.camera
    camera.rotation_euler = (0, 0, 0)
    camera.location = Vector((0, 0, 20))
    w, h = size
    stage.camera_data.ortho_scale = max(w, h) / HAND_PX
    scene.render.resolution_x, scene.render.resolution_y = w, h
    H["glow_pass"](False)
    visible = set(visible)
    for obj in stage.meshes():
        obj.hide_render = obj not in visible
        obj.is_holdout = False
        obj.visible_camera = True
    stage.ground.hide_render = True
    stage.light.hide_render = False
    stage.background.inputs[1].default_value = 0.8
    scene.render.film_transparent = True
    scene.cycles.samples = max(4, 64 // 6) if kit.QUICK else 64
    color = os.path.join(stage.out, path + "-color.png")
    H["render"](color)
    shutil.copyfile(color, os.path.join(stage.out, path + "-shadow.png"))
    # back to the Factorio view
    stretch.scale = (1, kit.SQ2, kit.SQ2)
    camera.rotation_euler = (math.radians(45), 0, 0)


def make_render(kind):
    _, make_base, make_hand = parts_of(kind)

    def render(stage, m):
        root = stage.root
        arm = set(kit.descendants(m.icon_arm))
        plat = [o for o in stage.meshes() if o not in arm]
        root.location = (0, -HUB_SHIFT, 0)
        body = shadow = None
        for i in range(4):
            root.rotation_euler = (0, 0, -i * math.pi / 2)
            bpy.context.view_layer.update()
            body = kit.union(body, kit.extent(kit.screen_point(v) for v in kit.vertices(plat)))
            shadow = kit.union(shadow, kit.extent(kit.shadow_point(v) for v in kit.vertices(plat)))
        frame = kit.fit(body, kit.MARGIN)
        shadow_frame = kit.fit(shadow, kit.MARGIN + 10)
        for i, d in enumerate(DIRS):
            root.rotation_euler = (0, 0, -i * math.pi / 2)
            stage.shoot(f"platform-{d}-color", frame, "color", plat)
            stage.shoot(f"platform-{d}-glow", frame, "glow", plat)
            stage.shoot(f"platform-{d}-shadow", shadow_frame, "shadow", plat)
        root.location = (0, 0, 0)
        root.rotation_euler = (0, 0, 0)
        s = STYLES[kind]
        parts = {
            "platform": {"files": [f"platform-{d}" for d in DIRS], "frame": frame["frame"], "shift": frame["shift"],
                         "line_length": 4, "passes": ["color", "glow"]},
            "platform_shadow": {"files": [f"platform-{d}" for d in DIRS], "frame": shadow_frame["frame"],
                                "shift": shadow_frame["shift"], "line_length": 4, "passes": ["shadow"]},
        }
        pieces = [("hand_base", s["base"], lambda: make_base(m, kind)),
                  ("hand_open", s["open"], lambda: make_hand(m, kind, True)),
                  ("hand_closed", s["closed"], lambda: make_hand(m, kind, False))]
        for name, size, make in pieces:
            group = m.empty(name)
            with m.under(group):
                make()
            shoot_top(stage, name, size, kit.descendants(group))
            parts[name] = {"files": [name], "frame": list(size), "shift": [0, 0], "passes": ["color", "shadow"]}
        return {"parts": parts, "hub_shift": HUB_SHIFT}
    return render


def family(kind, key, tiers=range(1, 7)):
    return {"key": key, "build": make_build(kind), "render": make_render(kind), "tiers": tiers,
            "icon_view": (35, 40)}


FAMILY = family("inserter", "inserter")
