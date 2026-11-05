"""Captive biter spawner (5x5, assembling-machine type, no direction): a live
biter spawner held in an industrial cage. The mound of purple-red flesh,
ribbed with bone spurs and pierced by glowing maws, sits on a drained steel
pad; four I-beam pillars and a top frame hold it down with riveted straps.
A feeder at the front left pumps food into it (the burner), and the eggs it
lays roll into a collection tray at the front right.

Standard render (kit.render_building), one direction:
  mound  colour: the breathing spawner (with its spurs and maws)
  glow   glow: the maws and veins, pulsing

Tiers: 1 only (no line); the tier equipment follows m.tier.
"""

import math
import random

from families import biochamber as organic
from families import kit

FRAMES = 24
PAD = 0.22
MOUND_Z = PAD - 0.15  # the mound's centre (half sunk in the pad)
MR = 1.45  # mound radius
PILLAR = 1.85
TOPZ = 1.95


def mats():
    H = kit.H
    return {
        "hide": organic.flesh("cbs_hide", (0.24, 0.10, 0.20)),
        "skin": organic.flesh("cbs_skin", (0.42, 0.14, 0.24)),
        "bone": H["material"]("cbs_bone", (0.78, 0.70, 0.55), 0.0, 0.45, noise=0.2),
        "maw": H["material"]("cbs_maw", (0.35, 0.08, 0.04), 0.0, 0.4, glow=(1.0, 0.45, 0.12),
                             cold=(0.35, 0.1, 0.05)),
        "vein": H["material"]("cbs_vein", (0.3, 0.1, 0.12), 0.0, 0.35, glow=(1.0, 0.3, 0.2), cold=(0.32, 0.1, 0.12)),
        "egg": H["material"]("cbs_egg", (0.85, 0.80, 0.60), 0.0, 0.25, coat=(1.0, 0.95, 0.8)),
        "black": H["material"]("gleba_block", (0.1, 0.1, 0.1), 0.0, 0.5),
    }


MAWS = [(-0.75, -0.2, 0.42), (0.1, -0.7, 0.34), (0.7, -0.3, 0.3), (-0.2, 0.55, 0.32), (0.75, 0.6, 0.26),
        (-0.85, 0.65, 0.26)]


def mound(m, f, lit):
    """Frame f of the spawner: hide, folds, maws, spurs (lit: only the glowing parts, the rest blocks)."""
    c = m.c
    phase = 2 * math.pi * f / FRAMES
    s = 1 + 0.035 * math.sin(phase)
    hide = c["black"] if lit else c["hide"]
    skin = c["black"] if lit else c["skin"]
    organic.blob(m, MR * s, (0, 0.05, MOUND_Z), hide, seed=41, amount=0.12, scale=(1.0, 0.92, 0.62), detail=4)
    rnd = random.Random(43)
    for k in range(9):  # folds and lumps
        a = 2 * math.pi * k / 9 + rnd.uniform(-0.2, 0.2)
        r = rnd.uniform(0.75, 1.15)
        z = MOUND_Z + 0.62 * MR * math.sqrt(max(0.0, 1 - (r / MR) ** 2)) * s
        organic.blob(m, rnd.uniform(0.25, 0.4) * s, (r * math.cos(a), 0.05 + 0.92 * r * math.sin(a), z - 0.08),
                     skin, seed=50 + k, amount=0.3, scale=(1, 1, 0.6), detail=3)
    for k, (x, y, r) in enumerate(MAWS):  # maws: a lip ring and a glowing throat
        top = MOUND_Z + 0.62 * MR * math.sqrt(max(0.0, 1 - (x * x + y * y) / (MR * MR))) * s
        open_ = 0.85 + 0.15 * math.sin(phase * 2 + k)
        if not lit:
            m.torus(r * 0.55 * open_, r * 0.18, (x, y, top + 0.02), skin)
        organic.ball(m, r * 0.45 * open_, (x, y, top + 0.0), c["maw"], segments=16)
    # veins between the maws
    vein_pts = [MAWS[0], MAWS[1], MAWS[2], MAWS[4], MAWS[3], MAWS[5], MAWS[0]]
    for (x0, y0, _), (x1, y1, _) in zip(vein_pts, vein_pts[1:]):
        pts = []
        for j in range(6):
            t = j / 5
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            z = MOUND_Z + 0.62 * MR * math.sqrt(max(0.0, 1 - (x * x + y * y) / (MR * MR))) * s + 0.02
            pts.append((x, y, z))
        organic.strand(m, pts, 0.025, c["vein"])
    if not lit:  # bone spurs round the rim
        for k in range(12):
            a = 2 * math.pi * (k + 0.5) / 12
            r = MR * (0.86 if k % 2 else 0.6)
            top = MOUND_Z + 0.62 * MR * math.sqrt(max(0.0, 1 - (r / MR) ** 2)) * s
            base = (r * math.cos(a), 0.05 + 0.9 * r * math.sin(a), top - 0.08)
            h = 0.55 if k % 2 else 0.4
            tilt = 0.7 if k % 2 else 0.35
            m.cone(0.09, 0.0, h, (base[0] + math.cos(a) * h * 0.3, base[1] + math.sin(a) * h * 0.3, base[2] + h * 0.42),
                   c["bone"], rotation=(-math.sin(a) * tilt, math.cos(a) * tilt, 0), vertices=10)


def build(m):
    p, t = m.p, m.tier
    m.c = c = mats()
    H = kit.H
    W = 4.4
    m.plinth(W, W)
    # the pad: steel plates round a drained well, hazard border
    m.box((W - 0.1, W - 0.1, PAD - 0.14), (0, 0, 0.14 + (PAD - 0.14) / 2), p["frame"], 0.03)
    for k in range(-5, 6):
        m.box((0.03, W - 0.4, 0.02), (k * 0.38, 0, PAD + 0.004), p["dark_steel"], 0.004)
    for sx in (-1, 1):
        m.box((W - 0.2, 0.08, 0.03), (0, sx * (W / 2 - 0.12), PAD + 0.01), p["hazard"], 0.004)
        m.box((0.08, W - 0.2, 0.03), (sx * (W / 2 - 0.12), 0, PAD + 0.01), p["hazard"], 0.004)
    m.cyl(MR + 0.12, 0.05, (0, 0.05, PAD + 0.02), p["dark_steel"], vertices=64)
    # the cage: four I-beam pillars, the top frame, straps over the mound
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * PILLAR, sy * PILLAR
            m.box((0.24, 0.06, TOPZ), (x, y, TOPZ / 2), p["paint"], 0.01)
            m.box((0.06, 0.24, TOPZ), (x, y, TOPZ / 2), p["paint"], 0.01)
            m.box((0.34, 0.34, 0.12), (x, y, PAD + 0.06), p["dark_steel"], 0.02)
            for z in (0.6, 1.4, 2.1):
                m.sphere(0.022, (x, y - sy * 0.035 - 0.0, z), p["steel"])
    for sy in (-1, 1):
        m.box((2 * PILLAR + 0.3, 0.16, 0.16), (0, sy * PILLAR, TOPZ), p["frame"], 0.02)
        m.box((0.16, 2 * PILLAR + 0.3, 0.16), (sy * PILLAR, 0, TOPZ), p["frame"], 0.02)
    for k in range(-1, 2):  # restraint straps from the frame down over the mound
        x = k * 0.6
        pts = []
        for j in range(9):
            y = -PILLAR + 0.05 + (2 * PILLAR - 0.1) * j / 8
            r = math.sqrt(max(0.0, 1 - (x * x + y * y) / ((MR + 0.12) ** 2)))
            z = MOUND_Z + 0.62 * (MR + 0.12) * r + 0.06
            pts.append((x, y * 0.98, z if abs(y) < PILLAR - 0.3 else TOPZ - 0.08))
        for a, b in zip(pts, pts[1:]):
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
            dy, dz = b[1] - a[1], b[2] - a[2]
            m.box((0.14, math.hypot(dy, dz) + 0.02, 0.03), mid, p["trim"] if t >= 2 else p["steel"], 0.005,
                  rotation=(math.atan2(dz, dy), 0, 0))
    # cross beams over the middle, carrying the straps
    m.box((0.18, 2 * PILLAR, 0.12), (0, 0, TOPZ + 0.1), p["paint_dark"], 0.02)
    m.box((2 * PILLAR, 0.18, 0.12), (0, 0, TOPZ + 0.1), p["paint_dark"], 0.02)
    m.cyl(0.25, 0.2, (0, 0, TOPZ + 0.12), p["dark_steel"], vertices=24)
    m.sphere(0.08, (0, 0, TOPZ + 0.26), p["light"])
    # the feeder at the front left: hopper and pump, the tube into the mound
    fx, fy = -1.35, -1.6
    m.box((0.6, 0.5, 0.45), (fx, fy, PAD + 0.22), p["paint"], 0.03)
    m.cone(0.32, 0.18, 0.3, (fx, fy, PAD + 0.6), p["dark_steel"], vertices=4, rotation=(0, 0, math.pi / 4))
    m.box((0.5, 0.04, 0.05), (fx, fy - 0.26, PAD + 0.1), p["hazard"], 0.004)
    m.status_lights([(fx - 0.15, fy - 0.26, PAD + 0.35), (fx + 0.15, fy - 0.26, PAD + 0.35),
                     (fx, fy - 0.26, PAD + 0.35)], r=0.03)
    m.pipe_path([(fx + 0.2, fy + 0.2, PAD + 0.3), (-0.95, -0.95, PAD + 0.35), (-0.75, -0.55, MOUND_Z + 0.75)],
                0.06, p["rubber"])
    # the egg tray at the front right, with a few eggs
    ex, ey = 1.3, -1.6
    m.box((0.8, 0.55, 0.12), (ex, ey, PAD + 0.06), p["dark_steel"], 0.02)
    for sx in (-1, 1):
        m.box((0.04, 0.55, 0.16), (ex + sx * 0.38, ey, PAD + 0.14), p["frame"], 0.008)
    m.box((0.8, 0.04, 0.16), (ex, ey - 0.26, PAD + 0.14), p["frame"], 0.008)
    m.box((0.5, 0.5, 0.04), (ex - 0.25, ey + 0.45, PAD + 0.25), p["steel"], 0.008, rotation=(0.5, 0, 0.6))
    for k, (dx, dy) in enumerate(((-0.2, 0.05), (0.05, -0.08), (0.22, 0.08), (0.0, 0.14))):
        m.sphere(0.09, (ex + dx, ey + dy, PAD + 0.2), c["egg"], scale=(1, 0.8, 0.75))
    m.point("light", (0, 0, 1.0))

    # tier equipment
    if t >= 2:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((0.3, 0.3, 0.05), (sx * PILLAR, sy * PILLAR, 1.2), p["trim"], 0.01)
    if t >= 3:
        for sx in (-1, 1):
            m.sphere(0.04, (sx * PILLAR, -PILLAR - 0.04, TOPZ - 0.2), p["light"])
    if t >= 4:
        m.armour(0.5, 0.35, (fx, fy - 0.26, PAD + 0.22))
    if t >= 5:
        m.box((2 * PILLAR + 0.34, 0.04, 0.04), (0, -PILLAR - 0.09, TOPZ + 0.06), p["gold"], 0.006)
        m.conduits([[(sx * PILLAR, -PILLAR - 0.13, PAD + 0.2), (sx * PILLAR, -PILLAR - 0.13, TOPZ - 0.1)]
                    for sx in (-1, 1)], r=0.025)
    if t >= 6:
        m.core((0, 0, TOPZ + 0.5), r=0.12)
        for sx in (-1, 1):
            m.crystals((sx * PILLAR, PILLAR, TOPZ + 0.08), count=3, size=0.25, seed=140 + sx)

    # the living spawner
    m.anim("mound", "color", FRAMES)
    for f, g in enumerate(m.frame_groups("mound")):
        with m.under(g):
            mound(m, f, lit=False)
    m.anim("glow", "glow", FRAMES)
    for f, g in enumerate(m.frame_groups("glow")):
        with m.under(g):
            mound(m, f, lit=True)


FAMILY = {"key": "captive-biter-spawner", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 45)}
