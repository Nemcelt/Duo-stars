"""Heating tower (3x3, reactor type): an octagonal firebox of refractory brick
in steel bands, and a tapered stack rising from it, its waist wrapped in
glowing heat-exchanger fins and its foot in a quilted cold jacket (Aquilo).
Fire burns behind the two front ports and flares at the crown while it
burns; four hot pipes leave the firebox for the heat connections in the
middle of each side.

Tiers: 1 only (no line). The tier equipment still follows m.tier.

Sheets (own render, boiler.render_parts): body (colour), lights (glow of the
ports and lamps), core-heat (heat picture: fins and pipes), shadow, fire
(glow, FIRE frames: the working light), patches-on / patches-off and their
-heat (4 variations, Factorio's connection order).
"""

import math
import random

from families import boiler as parts
from families import heat_pipe
from families import kit

FIRE = 16
CONNECTIONS = [((0, -1), 0), ((1, 0), 4), ((0, 1), 8), ((-1, 0), 12)]
OUTWARD = {0: heat_pipe.N, 4: heat_pipe.E, 8: heat_pipe.S, 12: heat_pipe.W}
PATCH_FRAME = {"frame": [64, 96], "shift": [0, -0.1875]}
DRUM = 1.0  # firebox apothem
DZ = 1.15  # firebox top
TOP = 3.35  # crown


def octagon(r):
    return [(r * math.cos(math.pi / 8 + k * math.pi / 4), r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


def flame(m, f, base, size, seed):
    """Frame f of a flame: licking tongues of fire round a brighter heart."""
    from families import biochamber as organic
    rnd = random.Random(seed * 100 + f)
    fire = kit.emitter("ht_fire", (1.0, 0.32, 0.04), 0.9)
    core = kit.emitter("ht_fire_core", (1.0, 0.58, 0.16), 1.2)
    x, y, z = base
    for k in range(4):
        a = 2 * math.pi * k / 4 + f * 0.5 + seed
        h = size * (0.55 + 0.45 * abs(math.sin(math.pi * f / FIRE * 2 + k * 1.9))) * rnd.uniform(0.85, 1.1)
        cx, cy = x + 0.22 * size * math.cos(a), y + 0.22 * size * math.sin(a)
        organic.blob(m, h / 2, (cx, cy, z + h * 0.45), fire, seed=seed * 7 + f + k, amount=0.25,
                     scale=(0.5, 0.5, 1.0), detail=2)
    organic.blob(m, size * 0.28, (x, y, z + size * 0.22), core, seed=seed + f, amount=0.2,
                 scale=(0.8, 0.8, 1.1), detail=2)


def build_body(m, hot):
    p, t = m.p, m.tier
    H = kit.H
    hotm = parts.hot_material(m)
    # skirt and firebox
    m.box((2.46, 2.46, 0.16), (0, 0, 0.08), p["dark_steel"], 0.03)
    if t >= 2:
        m.box((2.5, 2.5, 0.035), (0, 0, 0.15), p["trim"], 0.01)
    H["prism"](octagon(DRUM + 0.06), 0, 0.16, 0.32, (0, 0, 0), p["frame"], bevel=0.02)
    H["prism"](octagon(DRUM), 0, 0.32, DZ, (0, 0, 0), p["brick"], bevel=0.015)
    for z in (0.5, 0.86, DZ - 0.03):  # steel bands
        H["prism"](octagon(DRUM + 0.03), DRUM - 0.1, z - 0.035, z + 0.035, (0, 0, 0), p["paint"], bevel=0.006)
    for k in range(8):  # band bolts at the corners
        a = math.pi / 8 + k * math.pi / 4
        r = (DRUM + 0.03) / math.cos(math.pi / 8)
        for z in (0.5, 0.86):
            m.sphere(0.025, (r * math.cos(a), r * math.sin(a), z), p["steel"])
    # fire ports on the two front diagonals, a fuel hatch in the middle
    m.ports = []
    for sx in (-1, 1):
        a = -math.pi / 2 + sx * math.pi / 4
        c, s = math.cos(a), math.sin(a)
        r = DRUM * 1.0
        m.box((0.05, 0.42, 0.3), (r * c, r * s, 0.68), p["dark_steel"], 0.01, rotation=(0, 0, a))
        m.box((0.03, 0.32, 0.2), ((r + 0.02) * c, (r + 0.02) * s, 0.68), p["fire"], 0.005, rotation=(0, 0, a))
        for k in range(4):  # grate bars
            off = -0.12 + 0.08 * k
            m.box((0.03, 0.02, 0.24), ((r + 0.04) * c - off * s, (r + 0.04) * s + off * c, 0.68), p["steel"], 0.003,
                  rotation=(0, 0, a))
        m.ports.append(((r - 0.12) * c, (r - 0.12) * s, 0.56))
    hy = -DRUM
    m.box((0.48, 0.08, 0.36), (0, hy - 0.02, 0.62), p["paint_dark"], 0.015)
    m.box((0.08, 0.05, 0.06), (0.15, hy - 0.07, 0.62), p["steel"], 0.008)
    m.box((0.5, 0.06, 0.04), (0, hy - 0.04, 0.4), p["hazard"], 0.004)
    m.status_lights([(-0.16, hy - 0.08, 0.92), (0, hy - 0.08, 0.92), (0.16, hy - 0.08, 0.92)], r=0.03)
    # the stack
    H["prism"](octagon(DRUM - 0.05), 0, DZ, DZ + 0.08, (0, 0, 0), p["dark_steel"], bevel=0.01)
    m.lathe([(0.66, DZ + 0.08), (0.62, 1.9), (0.5, 2.9), (0.47, TOP)], (0, 0, 0), p["paint"], n=48)
    quilt = kit.H["material"]("cryo_quilt", (0.80, 0.84, 0.88), 0.0, 0.7, noise=0.12)
    for k in range(12):  # the cold jacket at its foot
        a = 2 * math.pi * (k + 0.5) / 12
        m.box((0.06, 0.28, 0.42), (0.66 * math.cos(a), 0.66 * math.sin(a), DZ + 0.32), quilt, 0.025,
              rotation=(0, 0, a - 0.04))
    m.cyl(0.71, 0.06, (0, 0, DZ + 0.56), p["frame"], vertices=48)
    with m.under(hot):  # heat-exchanger fins round the waist
        for k in range(7):
            z = 1.95 + k * 0.1
            r = 0.62 - (z - 1.9) * 0.12
            m.cyl(r + 0.12, 0.035, (0, 0, z), hotm, vertices=48)
    m.cyl(0.6, 0.06, (0, 0, 1.87), p["frame"], vertices=48)
    m.cyl(0.55, 0.06, (0, 0, 2.68), p["frame"], vertices=48)
    for k in range(6):  # fin tie rods
        a = 2 * math.pi * k / 6 + 0.26
        m.rod((0.66 * math.cos(a), 0.66 * math.sin(a), 1.88), (0.62 * math.cos(a), 0.62 * math.sin(a), 2.67), 0.018,
              p["steel"])
    for z in (2.85, 3.1):
        m.cyl(0.5, 0.05, (0, 0, z), p["trim"] if t >= 2 else p["dark_steel"], vertices=48)
    # the crown: a flared ring round the open top
    m.ring(0.6, 0.38, TOP - 0.04, TOP + 0.08, (0, 0, 0), p["dark_steel"], n=48)
    m.cyl(0.39, 0.02, (0, 0, TOP - 0.06), p["black"], vertices=32)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.box((0.12, 0.05, 0.14), (0.56 * math.cos(a), 0.56 * math.sin(a), TOP - 0.1), p["frame"], 0.01,
              rotation=(0, 0, a))
    # ladder up the stack's back
    for sx in (-0.1, 0.1):
        m.rod((sx, 0.72, DZ + 0.1), (sx, 0.53, TOP - 0.1), 0.014, p["steel"])
    for k in range(10):
        z = DZ + 0.2 + k * 0.2
        y = 0.72 - (0.19 * (z - DZ - 0.1) / (TOP - DZ - 0.2))
        m.rod((-0.1, y, z), (0.1, y, z), 0.01, p["steel"])
    # hot pipes to the four sides (meeting the patch at the tile centre)
    for (x, y), d in CONNECTIONS:
        o = OUTWARD[d]
        start = (o[0] * (DRUM - 0.05), o[1] * (DRUM - 0.05))
        box = (0.3, 0.3, 0.32)
        m.box(box, (o[0] * (DRUM + 0.02), o[1] * (DRUM + 0.02), 0.16 + 0.16), p["frame"], 0.02)
        with m.under(hot):
            m.rod((start[0], start[1], heat_pipe.TZ), (o[0] * 1.0, o[1] * 1.0, heat_pipe.TZ), heat_pipe.TR, hotm,
                  vertices=20)

    # tier equipment
    if t >= 2:
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4
            r = DRUM / math.cos(math.pi / 8) + 0.02
            m.box((0.06, 0.14, DZ - 0.36), (r * math.cos(a), r * math.sin(a), (0.34 + DZ) / 2), p["trim"], 0.008,
                  rotation=(0, 0, a))
    if t >= 3:
        m.sight_port((0, -0.5, 2.97), r=0.06)
    if t >= 4:
        for a in (0, math.pi):
            m.armour(0.7, 0.4, (math.cos(a) * (DRUM + 0.01), 0, 0.7), facing=(math.cos(a), 0, 0))
    if t >= 5:
        m.cyl(0.52, 0.035, (0, 0, 3.0), p["gold"], vertices=48)
        H["prism"](octagon(DRUM + 0.045), DRUM - 0.1, DZ - 0.05, DZ - 0.01, (0, 0, 0), p["gold"], bevel=0.004)
        m.conduits([[(sx * 0.6, -0.15, DZ + 0.1), (sx * 0.58, -0.15, 1.85)] for sx in (-1, 1)], r=0.024)
    if t >= 6:
        m.core((0, 0, TOP + 0.55), r=0.12)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.3
            m.crystals((0.85 * math.cos(a), 0.85 * math.sin(a), DZ + 0.02), count=3, size=0.22, seed=50 + k)
    m.point("light", (0, 0, TOP))


def build_patch(m, connected, outward, hot):
    """A patch at the connection tile: the outer half of the tile."""
    p = m.p
    hotm = parts.hot_material(m)
    if connected:
        heat_pipe.run(m, outward, 0.0, 0.5, hot)
        heat_pipe.clamp(m, outward, 0.3)
    else:
        heat_pipe.run(m, outward, 0.0, 0.12, hot)
        o = (outward[0] * 0.2, outward[1] * 0.2)
        size = (0.18, 0.42, 0.34) if outward[0] else (0.42, 0.18, 0.34)
        m.box(size, (o[0], o[1], 0.17), p["frame"], 0.025)
        size = (0.04, 0.3, 0.2) if outward[0] else (0.3, 0.04, 0.2)
        m.box(size, (o[0] + outward[0] * 0.09, o[1] + outward[1] * 0.09, 0.17), p["hazard"], 0.006)
        with m.under(hot):
            m.cyl(0.07, 0.04, (o[0], o[1], 0.35), hotm, vertices=16)


def build(m):
    m.body = m.empty("body")
    m.body_hot = m.empty("body-hot", m.body)
    with m.under(m.body):
        build_body(m, m.body_hot)
    # the fire: one group per frame (frame 0 is the icon's)
    m.anim("fire", "glow", FIRE)
    m.fire = m.frame_groups("fire")
    for f, g in enumerate(m.fire):
        with m.under(g):
            flame(m, f, (0, 0, TOP - 0.06), 0.85, 1)
            for k, (x, y, z) in enumerate(m.ports):
                flame(m, f, (x, y, z), 0.3, 2 + k)
    # the patches: one frame each (frame 0 empty: the icon shows none)
    m.anim("patches", "color", 2 * len(CONNECTIONS) + 1)
    groups = m.frame_groups("patches")
    m.patches = {}
    for i, ((x, y), d) in enumerate(CONNECTIONS):
        for j, connected in enumerate((True, False)):
            g = groups[1 + 2 * i + j]
            tile = m.empty("tile", g, location=(x, -y, 0))
            hot = m.empty("patch-hot", tile)
            with m.under(tile):
                build_patch(m, connected, OUTWARD[d], hot)
            m.patches[(i, connected)] = (g, hot)


def render(stage, m):
    body = parts.objects(m.body)
    body_hot = parts.objects(m.body_hot)
    hot_set = set(body_hot)
    parts.turn(stage, 0)

    def patch_offset(i):
        (x, y), _ = CONNECTIONS[i]
        return parts.screen(stage, (x, -y, 0))
    plist = [
        {"name": "body", "passes": ["color"], "visible": lambda v: body},
        {"name": "lights", "passes": ["glow"], "visible": lambda v: [o for o in body if o not in hot_set],
         "holdout": lambda v: body_hot},
        {"name": "core-heat", "passes": ["glow"], "visible": lambda v: body_hot,
         "holdout": lambda v: [o for o in body if o not in hot_set]},
        {"name": "shadow", "passes": ["shadow"], "visible": lambda v: body},
        {"name": "fire", "views": list(range(FIRE)), "passes": ["glow"],
         "visible": lambda f: parts.objects(m.fire[f]), "holdout": lambda f: body, "line_length": 8},
    ]
    for connected, name in ((True, "patches-on"), (False, "patches-off")):
        def allp(i, c=connected):
            return parts.objects(m.patches[(i, c)][0])

        def hotp(i, c=connected):
            return parts.objects(m.patches[(i, c)][1])
        views = list(range(len(CONNECTIONS)))
        plist.append({"name": name, "views": views, "passes": ["color"], "visible": allp,
                      "holdout": lambda i: body, "frame": PATCH_FRAME, "offset": patch_offset,
                      "line_length": 4, "samples": {"color": 64}})
        plist.append({"name": name + "-heat", "views": views, "passes": ["glow"], "visible": hotp,
                      "holdout": lambda i, a=allp, h=hotp: body + [o for o in a(i) if o not in set(h(i))],
                      "frame": PATCH_FRAME, "offset": patch_offset, "line_length": 4, "samples": {"glow": 24}})
    meta = parts.render_parts(stage, plist)
    meta["points"] = {"north": {n: parts.screen(stage, tuple(v)) for n, v in m.points.items()}}
    return meta


def preview(d):
    """Burning and hot, every patch connected but the west one."""
    out = [("shadow", "shadow", 0, "shadow")]
    for i, ((x, y), dd) in enumerate(CONNECTIONS):
        name = "patches-off" if dd == 12 else "patches-on"
        out.append((name, "color", i, "normal", (x, y)))
        out.append((name + "-heat", "glow", i, "add", (x, y)))
    out += [("body", "color", 0, "normal"), ("core-heat", "glow", 0, "add"), ("lights", "glow", 0, "add"),
            ("fire", "glow", 3, "add")]
    return out


FAMILY = {"key": "heating-tower", "build": build, "render": render, "tiers": [1], "icon_view": (-20, 40),
          "preview": preview}
