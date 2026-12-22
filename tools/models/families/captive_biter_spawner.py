"""Captive biter spawner (5x5, assembling-machine type, no direction), after the
base game's: a broad living mound of orange flesh, blistered with pale domes,
gripping the ground with curved horns; canisters plugged in its front feed it,
a ribbed white bellows on a toothed collar pumps at its back right, a vent
stands at its back left. The machines are the captors: no cage.

Standard render (kit.render_building), one direction:
  mound  colour: the breathing spawner
  glow   glow: the rims of its blisters and its veins, pulsing

Tiers: 1 only (no line).
"""

import math
import random

from families import biochamber as organic
from families import kit
from families.biolab import canister, ribbed_pump

FRAMES = 24
A, B, C = 1.98, 1.62, 1.12  # the mound's half axes
CY, CZ = -0.12, 0.02


def mats():
    H = kit.H
    return {
        "skin": organic.flesh("cbs_skin", (0.60, 0.25, 0.12)),
        "fold": organic.flesh("cbs_fold", (0.52, 0.16, 0.16)),
        "blister": organic.flesh("cbs_blister", (0.80, 0.58, 0.42)),
        "horn": H["material"]("cbs_horn", (0.42, 0.20, 0.10), 0.0, 0.55, noise=0.35),
        "vein": H["material"]("cbs_vein", (0.5, 0.18, 0.12), 0.0, 0.35, glow=(1.0, 0.35, 0.12), cold=(0.55, 0.2, 0.14)),
        "black": H["material"]("gleba_block", (0.1, 0.1, 0.1), 0.0, 0.5),
    }


BLISTERS = [(-0.95, -0.2, 0.4), (-0.05, 0.3, 0.4), (-0.1, -0.7, 0.38), (0.72, -0.55, 0.34), (0.88, 0.2, 0.3),
            (-1.4, 0.35, 0.22), (-0.62, 0.72, 0.24)]


def top(x, y, s=1.0):
    return CZ + C * s * math.sqrt(max(0.0, 1 - (x / A) ** 2 - ((y - CY) / B) ** 2))


def mound(m, f, lit):
    """Frame f of the spawner (lit: only the glowing parts, the rest blocks)."""
    c = m.c
    phase = 2 * math.pi * f / FRAMES
    # the blocks of the glow pass stay a hair under the colour ones (the icon shows both)
    s = (1 + 0.025 * math.sin(phase)) * (0.995 if lit else 1)
    skin, fold, blister = (c["black"],) * 3 if lit else (c["skin"], c["fold"], c["blister"])
    organic.blob(m, 1.0, (0, CY, CZ), skin, seed=41, amount=0.07, scale=(A, B, C * s), detail=5)
    rnd = random.Random(43)
    for k in range(18):  # folds spilling round the foot
        a = 2 * math.pi * k / 18 + rnd.uniform(-0.1, 0.1)
        x, y = 0.93 * A * math.cos(a), CY + 0.93 * B * math.sin(a)
        organic.blob(m, rnd.uniform(0.2, 0.3), (x, y, 0.2), fold, seed=50 + k, amount=0.3, scale=(1, 1, 0.75), detail=3)
    for k, (x, y, r) in enumerate(BLISTERS):
        z = top(x, y, s)
        swell = r * (1 + 0.05 * math.sin(phase * 2 + k))
        # pale flat discs set in a swollen glowing rim
        organic.blob(m, swell, (x, y, z - 0.05), c["vein"], seed=80 + k, amount=0.05, scale=(1.12, 1.0, 0.3), detail=3)
        organic.blob(m, swell * 0.97, (x, y - 0.02, z - 0.02), blister, seed=80 + k, amount=0.05, scale=(1.12, 1.0, 0.36), detail=3)
    for k in range(26):  # the hide's lumps
        a, u = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.35, 0.88)
        x, y = u * A * math.cos(a), CY + u * B * math.sin(a)
        if all(math.hypot(x - bx, y - by) > br + 0.12 for bx, by, br in BLISTERS):
            organic.blob(m, rnd.uniform(0.14, 0.24), (x, y, top(x, y, s) - 0.04), skin, seed=100 + k, amount=0.25,
                         scale=(1.2, 1, 0.5), detail=2)
    order = [0, 1, 4, 3, 2, 0, 5, 6, 1]
    for i, j in zip(order, order[1:]):
        (x0, y0, _), (x1, y1, _) = BLISTERS[i], BLISTERS[j]
        pts = []
        for u in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
            x, y = x0 + (x1 - x0) * u + 0.05 * math.sin(9 * u + i), y0 + (y1 - y0) * u
            pts.append((x, y, top(x, y, s) + 0.02))
        organic.strand(m, pts, 0.022, c["vein"])


def horn(m, a, length, r, lift=0.35):
    """A curved horn growing out of the mound's foot at azimuth a, its tip down on the ground."""
    x0, y0 = 0.72 * A * math.cos(a), CY + 0.72 * B * math.sin(a)
    n = 7
    pts = []
    for k in range(n + 1):
        u = k / n
        pts.append((x0 + length * u * math.cos(a + 0.2 * u), y0 + length * u * math.sin(a + 0.2 * u),
                    0.42 + lift * math.sin(math.pi * u) * 0.7 - 0.3 * u))
    for k, (p0, p1) in enumerate(zip(pts, pts[1:])):
        q = r * (1 - (k / n) * 0.85)
        m.rod(p0, p1, q, m.c["horn"], vertices=16)
        m.sphere(q, p1, m.c["horn"])


def build(m):
    p = m.p
    m.c = mats()
    H = kit.H
    white = H["material"]("bio_white", (0.80, 0.83, 0.84), 0.1, 0.4, noise=0.1)
    green = H["material"]("bio_green", (0.16, 0.34, 0.20), 0.2, 0.3)
    # a low steel ring moors the beast
    m.lathe([(2.12, 0.0), (2.12, 0.09), (2.0, 0.12)], (0, 0, 0), p["dark_steel"], n=48, cap_top=True)
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4
        m.box((0.24, 0.34, 0.1), (2.06 * math.cos(a), 2.06 * math.sin(a), 0.1), p["paint"], 0.02, rotation=(0, 0, a))
        m.sphere(0.04, (2.06 * math.cos(a), 2.06 * math.sin(a), 0.16), p["steel"])
    # the horns: four great ones to the corners, small ones between
    for a, length, r in ((-2.45, 1.35, 0.36), (-0.88, 1.4, 0.38), (0.55, 0.95, 0.3), (2.5, 0.95, 0.3),
                         (-3.0, 0.8, 0.17), (-0.35, 0.8, 0.17), (2.95, 0.75, 0.16), (0.1, 0.75, 0.16), (1.3, 0.4, 0.12),
                         (1.85, 0.4, 0.12)):
        horn(m, a, length, r)
    # the captors' plumbing
    ribbed_pump(m, (0.72, 0.5, 1.15), (1.6, 0.85, 1.05), 0.27, white)
    m.box((0.5, 0.36, 0.5), (1.72, 1.1, 0.4), p["frame"], 0.04)
    m.cyl(0.17, 0.5, (-0.95, 0.42, 1.05), white, vertices=28)
    m.cyl(0.2, 0.07, (-0.95, 0.42, 1.12), p["dark_steel"], vertices=28)
    m.cyl(0.13, 0.05, (-0.95, 0.42, 1.32), p["paint"], vertices=24)
    m.pipe_path([(-0.95, 0.5, 0.95), (-1.2, 0.7, 0.85), (-1.65, 0.8, 0.5), (-1.95, 0.85, 0.15)], 0.06, p["rubber"])
    canister(m, (-1.98, -0.85, 0.36), (-1.55, -0.55, 0.85), 0.19, white, p["paint"])
    canister(m, (-0.72, -2.0, 0.3), (-0.6, -1.45, 0.82), 0.21, green, white)
    canister(m, (-0.02, -2.05, 0.3), (0.05, -1.5, 0.8), 0.17, white, p["paint"])
    for x0, y0, z0, x1, y1 in ((-1.55, -0.55, 0.9, -1.2, -0.3), (-0.6, -1.45, 0.9, -0.55, -0.9), (0.05, -1.5, 0.85, 0.35, -1.0)):
        m.pipe_path([(x0, y0, z0), ((x0 + x1) / 2, (y0 + y1) / 2, top((x0 + x1) / 2, (y0 + y1) / 2) + 0.18),
                     (x1, y1, top(x1, y1))], 0.045, p["rubber"])
    m.box((0.5, 0.3, 0.26), (0.62, -2.05, 0.22), p["paint"], 0.03)
    m.status_lights([(0.48, -2.21, 0.26), (0.62, -2.21, 0.26), (0.76, -2.21, 0.26)], r=0.03)
    m.point("light", (0, 0, 1.0))

    # the living spawner
    m.anim("mound", "color", FRAMES)
    for f, g in enumerate(m.frame_groups("mound")):
        with m.under(g):
            mound(m, f, lit=False)
    m.anim("glow", "glow", FRAMES)
    for f, g in enumerate(m.frame_groups("glow")):
        with m.under(g):
            mound(m, f, lit=True)


FAMILY = {"key": "captive-biter-spawner", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 55)}
