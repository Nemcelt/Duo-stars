"""Biolab (5x5, lab type), after the base game's: a great pink brain breathing
under a geodesic cage of pale struts, fed on every side by fat hoses and
leaning canisters; a ribbed white bellows at the back right, a turning cluster
of violet sample tubes at the back left, a fan housing at the front right.

Standard render (kit.render_building), one direction:
  rotor    colour: the sample tubes (a quarter turn per loop)
  culture  colour: the breathing brain
  glow     glow: its veins and nodules, pulsing

Tiers: 1 only (no line).
"""

import math
import random

from families import biochamber as organic
from families import kit
from families.lab import octagon

FRAMES = 32
DECK = 0.3
APOTHEM = 2.05  # inside the 4.4 collision box
CY, CZ = -0.15, 0.32  # the brain's centre
R, SQ, WX = 1.42, 0.9, 1.24  # radius, squash in height, stretch in width


def on_brain(a, e, k=1.0):
    """Point of the brain's surface at azimuth a, elevation e."""
    return (R * WX * k * math.cos(e) * math.cos(a), CY + R * k * math.cos(e) * math.sin(a), CZ + R * SQ * k * math.sin(e))


def culture(m, f, lit):
    phase = 2 * math.pi * f / FRAMES
    # the blocks of the glow pass stay a hair under the colour ones (the icon shows both)
    s = (1 + 0.018 * math.sin(phase)) * (0.995 if lit else 1)
    black = kit.H["material"]("gleba_block", (0.1, 0.1, 0.1), 0.0, 0.5)
    tissue = black if lit else organic.flesh("biolab_tissue", (0.60, 0.25, 0.27))
    fold = black if lit else organic.flesh("biolab_fold", (0.70, 0.36, 0.36))
    organic.blob(m, R * 0.95 * s, (0, CY, CZ), tissue, seed=60, amount=0.03, scale=(WX, 1, SQ), detail=4)
    rnd = random.Random(29)
    for ring, (e, n) in enumerate(((0.15, 15), (0.52, 13), (0.92, 8), (1.33, 3))):  # the folds
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (ring % 2)) / n + rnd.uniform(-0.08, 0.08)
            organic.blob(m, rnd.uniform(0.27, 0.34) * s, on_brain(a, e + rnd.uniform(-0.06, 0.06), 0.86 * s), fold,
                         seed=70 + ring * 20 + k, amount=0.3, scale=(1, 1, 0.9), detail=3)
    node = organic.culture_glow("biolab_glow", glow=(0.95, 0.45, 1.0), cold=(0.85, 0.62, 0.60))
    pulse = 0.5 + 0.5 * math.sin(phase * 2)
    for k in range(7):  # pale nodules, veins winding between them
        a, e = -math.pi / 2 + (k - 3) * 0.62, 0.45 + 0.35 * (k % 2)
        organic.blob(m, 0.24 + 0.015 * pulse, on_brain(a, e, 0.9 * s), node, seed=5 + k, amount=0.04, detail=3)
        organic.strand(m, [on_brain(a + 0.62 * u, e + (0.35 if k % 2 == 0 else -0.35) * u + 0.1 * math.sin(6 * u), 1.03 * s)
                           for u in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)], 0.018, node)


def ribbed_pump(m, a, b, r, mat):
    """A fat ribbed white bellows from a to b on a toothed collar (both living buildings have one)."""
    p = m.p
    n = 7
    m.rod(a, b, r * 0.8, p["dark_steel"], vertices=28)
    for k in range(n):
        u, v = (k + 0.12) / n, (k + 0.88) / n
        m.rod(tuple(i + (j - i) * u for i, j in zip(a, b)), tuple(i + (j - i) * v for i, j in zip(a, b)), r, mat, vertices=28)
    m.sphere(r * 1.05, a, p["frame"])
    m.sphere(r * 0.8, b, p["dark_steel"])
    for k in range(10):
        t = 2 * math.pi * k / 10
        m.box((0.14, 0.1, 0.08), (a[0] + (r + 0.1) * math.cos(t), a[1] + (r + 0.1) * math.sin(t), a[2] - r * 0.7),
              p["frame"], 0.012, rotation=(0, 0, t))


def canister(m, foot, top, r, mat, band):
    """A capsule with dark collars leaning from foot to top."""
    p = m.p
    m.rod(foot, top, r, mat, vertices=28)
    for q in (foot, top):
        m.sphere(r, q, p["frame"])
    for u in (0.1, 0.5, 0.9):
        c = tuple(i + (j - i) * u for i, j in zip(foot, top))
        d = tuple(i + (j - i) * (u + 0.07) for i, j in zip(foot, top))
        m.rod(c, d, r + 0.025, band, vertices=28)


def build(m):
    p = m.p
    H = kit.H
    W = 4.4
    white = H["material"]("bio_white", (0.80, 0.83, 0.84), 0.1, 0.4, noise=0.1)
    strut = H["material"]("bio_strut", (0.70, 0.68, 0.66), 0.7, 0.4, noise=0.1)
    blue = H["material"]("bio_blue", (0.12, 0.32, 0.55), 0.3, 0.3)
    m.plinth(W - 0.05, W - 0.05, h=0.1)
    H["prism"](octagon(APOTHEM), 0, 0.08, DECK - 0.04, (0, 0, 0), p["frame"], bevel=0.03)
    H["prism"](octagon(APOTHEM + 0.03), 0, DECK - 0.06, DECK, (0, 0, 0), p["dark_steel"], bevel=0.015)
    for k in range(8):  # painted panels, hatches on the four sides
        a = 2 * math.pi * k / 8
        c, s = math.cos(a), math.sin(a)
        m.box((0.04, 1.1 if k % 2 == 0 else 0.8, 0.14), (c * (APOTHEM + 0.01), s * (APOTHEM + 0.01), 0.17), p["paint"],
              0.012, rotation=(0, 0, a))
        if k % 2 == 0:
            m.box((0.06, 0.44, 0.1), (c * (APOTHEM + 0.02), s * (APOTHEM + 0.02), 0.16), p["hazard"], 0.01,
                  rotation=(0, 0, a))
    # the geodesic cage over the brain (the upper half of an icosphere)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=R)
    k = 1.075

    def at(co):
        return (co.x * WX * k, CY + co.y * k, CZ + co.z * SQ * k)
    for e in bm.edges:
        a_, b_ = e.verts[0].co, e.verts[1].co
        if a_.z > -0.01 and b_.z > -0.01:
            m.rod(at(a_), at(b_), 0.045, strut, 8)
    for v in bm.verts:
        if v.co.z > -0.01:
            m.sphere(0.1, at(v.co), strut, scale=(1, 1, 0.7))
    bm.free()
    for q, h, z, mat in ((0.1, 0.12, CZ - 0.02, p["paint"]), (0.12, 0.05, CZ + 0.05, p["dark_steel"])):
        collar = m.cyl(R * k + q, h, (0, CY, z), mat, vertices=64)
        collar.scale.x *= WX
    # fat hoses from the deck's rim up to the cage, all round but the front middle
    tentacle = organic.flesh("biolab_root", (0.55, 0.22, 0.30))
    for j in range(12):
        a = 2 * math.pi * (j + 0.5) / 12
        c, s = math.cos(a), math.sin(a)
        r0 = 1.98
        m.pipe_path([(r0 * c, r0 * s, DECK), (1.98 * c, 1.88 * s, 0.5), (1.8 * c, CY * 0.7 + 1.62 * s, 0.72),
                     (1.42 * WX * c, CY + 1.42 * s, 0.72)], 0.085, tentacle if j % 3 == 0 else p["rubber"])
        m.cyl(0.12, 0.08, (r0 * c, r0 * s, DECK + 0.03), p["frame"], vertices=20)
    # the bellows, back right; the fan housing and its blue cylinder, front right
    ribbed_pump(m, (0.95, 0.68, 1.12), (1.75, 0.98, 1.0), 0.27, white)
    m.box((0.6, 0.5, 0.42), (1.6, 1.15, DECK + 0.2), p["frame"], 0.04)
    m.rod((1.2, -0.95, 0.95), (1.65, -1.3, 0.75), 0.24, blue, vertices=28)
    for u in (0.0, 0.5, 1.0):
        c0 = (1.2 + 0.45 * u, -0.95 - 0.35 * u, 0.95 - 0.2 * u)
        m.rod(c0, (c0[0] + 0.05, c0[1] - 0.04, c0[2] - 0.02), 0.265, white, vertices=28)
    fx, fy = 1.68, -1.62
    m.box((0.72, 0.72, 0.62), (fx, fy, DECK + 0.25), p["paint"], 0.05)
    m.box((0.76, 0.76, 0.06), (fx, fy, DECK + 0.57), p["dark_steel"], 0.015)
    m.cyl(0.26, 0.04, (fx, fy - 0.36, DECK + 0.25), p["black"], axis="y", vertices=32)
    m.torus(0.26, 0.03, (fx, fy - 0.37, DECK + 0.25), p["frame"], rotation=(math.pi / 2, 0, 0))
    for j in range(6):
        a = math.pi * j / 6
        m.box((0.48, 0.02, 0.06), (fx, fy - 0.385, DECK + 0.25), p["steel"], 0.004, rotation=(0, a, 0))
    # leaning canisters along the front, a green tank on the left corner
    green = H["material"]("bio_green", (0.16, 0.34, 0.20), 0.2, 0.3)
    canister(m, (-1.75, -1.65, 0.45), (-1.2, -1.3, 0.75), 0.21, green, white)
    canister(m, (-0.62, -2.0, 0.42), (-0.55, -1.62, 0.95), 0.16, white, p["dark_steel"])
    canister(m, (0.75, -1.98, 0.42), (0.68, -1.62, 0.9), 0.15, blue, white)
    canister(m, (-1.98, -0.6, 0.42), (-1.62, -0.55, 0.95), 0.16, white, p["dark_steel"])
    # front console, status lights
    m.box((0.62, 0.3, 0.3), (0.08, -1.95, DECK + 0.14), p["frame"], 0.03)
    m.box((0.46, 0.03, 0.14), (0.08, -2.11, DECK + 0.18), p["window"], 0.008)
    m.status_lights([(-0.15, -2.11, DECK + 0.03), (0.3, -2.11, DECK + 0.03), (0.08, -2.11, DECK + 0.03)], r=0.035)
    m.point("light", (0, 0, 1.4))
    # the sample tubes, back left
    rx, ry = -1.62, 0.95
    m.cyl(0.42, 0.4, (rx, ry, DECK + 0.2), p["frame"], vertices=36)
    m.cyl(0.46, 0.06, (rx, ry, DECK + 0.4), white, vertices=36)
    violet = H["material"]("bio_violet", (0.40, 0.12, 0.62), 0.1, 0.15)
    rotor = m.spin("rotor", FRAMES, turns=0.25, location=(rx, ry, DECK + 0.43))
    with m.under(rotor):
        m.cyl(0.13, 0.46, (0, 0, 0.23), white, vertices=24)
        m.sphere(0.13, (0, 0, 0.46), p["frame"], scale=(1, 1, 0.6))
        for j in range(4):
            a = math.pi / 2 * j
            c, s = math.cos(a), math.sin(a)
            m.cyl(0.11, 0.3, (0.29 * c, 0.29 * s, 0.19), violet, vertices=20)
            m.cyl(0.125, 0.06, (0.29 * c, 0.29 * s, 0.36), white, vertices=20)
            m.cyl(0.125, 0.05, (0.29 * c, 0.29 * s, 0.03), white, vertices=20)
            m.rod((0.1 * c, 0.1 * s, 0.36), (0.29 * c, 0.29 * s, 0.36), 0.03, p["steel"], vertices=10)

    # the living brain
    m.anim("culture", "color", FRAMES)
    for f, g in enumerate(m.frame_groups("culture")):
        with m.under(g):
            culture(m, f, lit=False)
    m.anim("glow", "glow", FRAMES)
    for f, g in enumerate(m.frame_groups("glow")):
        with m.under(g):
            culture(m, f, lit=True)


FAMILY = {"key": "biolab", "build": build, "directions": 1, "tiers": [1], "icon_view": (0, 55)}
