"""Nuclear reactor (5x5), the showpiece of the power families. A ribbed
containment vessel on an octagonal base, open at the top on its well: the
fuel rods stand in a pool that glows Cherenkov blue while the reactor burns,
their heads glowing orange with the heat. Four finned coolant towers at the
corners loop hot pipes into the deck; a control console sits on the front.
The foundation (lower layer) carries a square heat channel through the 12
heat connection tiles; the patches close or continue it at each tile.

Tiers: 1 steel and amber, 6 fuel rods; 2 bronze straps on the vessel and
brackets on the base; 3 sight ports and blue lamps, 8 rods; 4 titanium armour
on the vessel, more fins and a crane gantry over the well; 5 gold trims,
violet conduits up the towers, 12 rods; 6 cryonite crystals round the deck
and a cyan core hanging over the well.

Sheets: body (colour), lights (glow of the pool and lamps: the working light),
core-heat (heat picture), shadow, lower and lower-heat (the foundation),
patches-on / patches-off and their -heat (12 variations, one per connection).
"""

import math

from families import boiler as parts
from families import heat_pipe

VESSEL_R, DECK_Z = 1.28, 1.58
WELL_R = 0.8
POOL_Z = 1.22
# heat connections in Factorio order: (x, y) map position, direction (0 N, 4 E, 8 S, 12 W)
CONNECTIONS = [((-2, -2), 0), ((0, -2), 0), ((2, -2), 0), ((2, -2), 4), ((2, 0), 4), ((2, 2), 4),
               ((2, 2), 8), ((0, 2), 8), ((-2, 2), 8), ((-2, 2), 12), ((-2, 0), 12), ((-2, -2), 12)]
OUTWARD = {0: heat_pipe.N, 4: heat_pipe.E, 8: heat_pipe.S, 12: heat_pipe.W}
PATCH_FRAME = {"frame": [64, 96], "shift": [0, -0.1875]}


def rods(t):
    return {1: 6, 2: 6, 3: 8, 4: 8, 5: 12, 6: 12}[t]


def octagon(r):
    return [(r * math.cos(math.pi / 8 + k * math.pi / 4), r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


def build_lower(m, hot):
    """The foundation: a concrete slab and the square heat channel at half size 2."""
    p = m.p
    slab = parts.kit().H["material"]("pw_slab", (0.27, 0.27, 0.26), 0.1, 0.85, noise=0.3)
    m.box((4.92, 4.92, 0.03), (0, 0, 0.015), slab, 0.01)
    for k in range(-4, 5):  # expansion joints
        m.box((4.9, 0.02, 0.034), (0, k * 0.5, 0.015), p["dark_steel"], 0.0)
        m.box((0.02, 4.9, 0.034), (k * 0.5, 0, 0.015), p["dark_steel"], 0.0)
    for sx in (-1, 1):
        m.box((4.92, 0.06, 0.04), (0, sx * 2.43, 0.02), p["dark_steel"], 0.005)
        m.box((0.06, 4.92, 0.04), (sx * 2.43, 0, 0.02), p["dark_steel"], 0.005)
    for side, d in ((2, heat_pipe.E), (-2, heat_pipe.E)):
        with m.under(m.empty("ring", location=(0, side, 0))):
            heat_pipe.run(m, d, -1.78, 1.78, hot)
    for side in (2, -2):
        with m.under(m.empty("ring", location=(side, 0, 0))):
            heat_pipe.run(m, heat_pipe.N, -1.78, 1.78, hot)
    for sx in (-1, 1):
        for sy in (-1, 1):
            with m.under(m.empty("corner", location=(2 * sx, 2 * sy, 0))):
                heat_pipe.junction(m, 0, size=0.46)
    for x, y in ((0, 2), (0, -2), (2, 0), (-2, 0)):
        with m.under(m.empty("mid", location=(x, y, 0))):
            heat_pipe.clamp(m, heat_pipe.N if x else heat_pipe.E, 0.0)


def build_body(m, hot):
    p, t = m.p, m.tier
    H = parts.kit().H
    # octagonal base
    H["prism"](octagon(1.95), 0, 0.03, 0.4, (0, 0, 0), p["dark_steel"], bevel=0.03)
    H["prism"](octagon(1.97), 0, 0.37, 0.43, (0, 0, 0), p["frame"], bevel=0.015)
    for k in range(8):  # hazard bands on the base faces
        a = k * math.pi / 4
        r = 1.95 * math.cos(math.pi / 8)
        m.box((1.2, 0.03, 0.08), (r * math.cos(a), r * math.sin(a), 0.28), p["hazard"], 0.005, rotation=(0, 0, a + math.pi / 2))
    if t >= 2:
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4
            m.box((0.08, 0.16, 0.36), (1.93 * math.cos(a), 1.93 * math.sin(a), 0.22), p["trim"], 0.01, rotation=(0, 0, a))
    # vessel and ribs
    m.ring(VESSEL_R, WELL_R - 0.03, 0.43, DECK_Z - 0.02, (0, 0, 0), p["paint"], n=64)  # hollow: the well
    for k in range(12):
        a = 2 * math.pi * k / 12
        m.box((0.1, 0.07, DECK_Z - 0.45), (math.cos(a) * (VESSEL_R + 0.02), math.sin(a) * (VESSEL_R + 0.02),
                                           (0.45 + DECK_Z) / 2), p["frame"], 0.01, rotation=(0, 0, a))
    m.cyl(VESSEL_R + 0.06, 0.1, (0, 0, 0.5), p["frame"], vertices=64)
    if t >= 2:
        for z in (0.85, 1.25):
            m.torus(VESSEL_R + 0.03, 0.03, (0, 0, z), p["trim"])
    if t >= 3:
        for a in (-0.5, 0.5, -1.2, 1.2):
            ang = -math.pi / 2 + a
            c = (math.cos(ang) * (VESSEL_R + 0.02), math.sin(ang) * (VESSEL_R + 0.02), 1.05)
            m.cyl(0.13, 0.05, c, p["trim"], axis="x", vertices=24).rotation_euler = (0, math.pi / 2, ang)
            m.cyl(0.1, 0.06, (c[0] * 1.01, c[1] * 1.01, c[2]), p["window"], axis="x", vertices=24).rotation_euler = \
                (0, math.pi / 2, ang)
    if t >= 4:
        for a in (-0.85, 0.85):
            ang = -math.pi / 2 + a
            m.box((0.5, 0.04, 0.45), (math.cos(ang) * (VESSEL_R + 0.05), math.sin(ang) * (VESSEL_R + 0.05), 0.75),
                  p["titanium"], 0.012, rotation=(0, 0, ang + math.pi / 2))
    # deck around the well
    m.ring(VESSEL_R + 0.1, WELL_R, DECK_Z - 0.06, DECK_Z + 0.04, (0, 0, 0), p["frame"], n=64)
    m.ring(WELL_R + 0.05, WELL_R - 0.02, DECK_Z, DECK_Z + 0.08, (0, 0, 0), p["dark_steel"], n=64)
    for k in range(16):  # deck bolts
        a = 2 * math.pi * k / 16
        m.cyl(0.022, 0.03, (math.cos(a) * 1.18, math.sin(a) * 1.18, DECK_Z + 0.045), p["steel"], vertices=8)
    if t >= 5:
        m.torus(VESSEL_R + 0.1, 0.025, (0, 0, DECK_Z + 0.02), p["gold"])
    # the well: walls, pool, rods
    m.ring(WELL_R, WELL_R - 0.05, POOL_Z - 0.3, DECK_Z, (0, 0, 0), p["dark_steel"], n=64)
    pool = m.cyl(WELL_R - 0.04, 0.04, (0, 0, POOL_Z), m.pool_mat, vertices=64)
    m.lights_extra = [pool]
    n = rods(t)
    spots = [(0.0, 0.0)] + [(0.5 * math.cos(2 * math.pi * k / n), 0.5 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for x, y in spots:
        m.cyl(0.065, 0.32, (x, y, POOL_Z + 0.12), p["steel"], vertices=16)
        with m.under(hot):
            m.cyl(0.075, 0.05, (x, y, POOL_Z + 0.29), parts.hot_material(m), vertices=16)
    m.cyl(0.11, 0.45, (0, 0, POOL_Z + 0.2), p["frame"], vertices=20)  # central control rod drive
    m.cyl(0.13, 0.05, (0, 0, POOL_Z + 0.44), p["paint"], vertices=20)
    with m.under(hot):
        m.torus(WELL_R - 0.03, 0.025, (0, 0, POOL_Z + 0.05), parts.hot_material(m))
    # coolant towers at the corners, hot loops into the deck
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.43, sy * 1.43
            m.cyl(0.3, 1.5, (x, y, 0.43 + 0.75), p["frame"], vertices=32)
            fins = 10 if t < 4 else 14
            for k in range(fins):
                m.cyl(0.36, 0.022, (x, y, 0.62 + k * (0.9 / fins)), p["dark_steel"], vertices=32)
            m.cyl(0.33, 0.14, (x, y, 1.9), p["paint"], vertices=32)
            m.sphere(0.3, (x, y, 1.97), p["paint_dark"], scale=(1, 1, 0.35))
            m.cyl(0.07, 0.4, (x, y, 2.15), p["steel"], vertices=16)  # vent stack
            m.cyl(0.09, 0.05, (x, y, 2.35), p["dark_steel"], vertices=16)
            with m.under(hot):
                k = 0.82
                m.pipe_path([(x * 0.98, y * 0.98, 1.75), (x * k, y * k, 1.75), (x * 0.62, y * 0.62, DECK_Z + 0.06)],
                            0.065, parts.hot_material(m))
            m.cyl(0.36, 0.06, (x, y, 0.47), p["trim"] if t >= 2 else p["dark_steel"], vertices=32)
            if t >= 3:
                m.cyl(0.035, 0.03, (x, y - 0.3, 1.82), p["light"], axis="y", vertices=12)
            if t >= 5:
                m.conduits([[(x - sx * 0.31, y, 0.5), (x - sx * 0.31, y, 1.85)]], r=0.025)
    # heat nozzles at the middle of each side, down to the channel
    for a in range(4):
        ang = a * math.pi / 2
        c, s = math.cos(ang), math.sin(ang)
        m.box((0.42, 0.42, 0.3), (c * 1.62, s * 1.62, 0.42), p["frame"], 0.03,
              rotation=(0, 0, ang))
        m.cyl(0.13, 0.5, (c * 1.62, s * 1.62, 0.4), p["dark_steel"], axis="x", vertices=20).rotation_euler = \
            (0, math.pi / 2, ang)
    # control console on the front right
    cx, cy = 0.9, -1.55
    m.box((0.8, 0.36, 0.55), (cx, cy, 0.43 + 0.27), p["frame"], 0.03, rotation=(0, 0, 0.35))
    m.box((0.7, 0.04, 0.26), (cx + 0.06, cy - 0.17, 0.78), p["window"], 0.01, rotation=(0, 0, 0.35))
    m.box((0.82, 0.38, 0.05), (cx, cy, 0.99), p["paint"], 0.015, rotation=(0, 0, 0.35))
    m.status_lights([(cx - 0.25, cy - 0.27, 0.58), (cx + 0.12, cy - 0.15, 0.58), (cx - 0.07, cy - 0.21, 0.58)],
                    r=0.035)
    # ladder up the vessel at the front left
    for sx in (-0.12, 0.12):
        m.rod((-0.75 + sx, -1.08, 0.43), (-0.75 + sx, -1.08, DECK_Z), 0.018, p["steel"])
    for k in range(7):
        m.rod((-0.87, -1.09, 0.55 + 0.15 * k), (-0.63, -1.09, 0.55 + 0.15 * k), 0.012, p["steel"])
    # tier 4+: a crane gantry over the well
    if t >= 4:
        for sx in (-1, 1):
            m.box((0.08, 0.08, 0.55), (sx * 1.05, 0.25, DECK_Z + 0.3), p["frame"], 0.01)
        m.box((2.2, 0.1, 0.1), (0, 0.25, DECK_Z + 0.6), p["paint_dark"], 0.015)
        m.box((2.2, 0.03, 0.06), (0, 0.19, DECK_Z + 0.6), p["hazard"], 0.005)
        m.box((0.24, 0.2, 0.16), (-0.25, 0.25, DECK_Z + 0.5), p["frame"], 0.015)
        m.rod((-0.25, 0.25, DECK_Z + 0.42), (-0.25, 0.25, DECK_Z + 0.1), 0.01, p["steel"])
    if t >= 6:
        m.core((0, 0, DECK_Z + 0.75), r=0.2)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2 + 0.4
            m.crystals((1.12 * math.cos(a), 1.12 * math.sin(a), DECK_Z + 0.04), count=3, size=0.28, seed=40 + k)
    m.point("light", (0, 0, POOL_Z))


def build_patch(m, connected, outward, hot):
    """A patch at the origin (the connection tile): the outer half of the tile."""
    p = m.p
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
            m.cyl(0.07, 0.04, (o[0], o[1], 0.35), parts.hot_material(m), vertices=16)


def build(m):
    m.pool_mat = parts.kit().H["material"]("pw_pool", (0.05, 0.18, 0.3), 0.0, 0.08, glow=(0.25, 0.65, 1.0),
                                           cold=(0.06, 0.2, 0.32))
    m.body = m.empty("body")
    m.body_hot = m.empty("body-hot", m.body)
    with m.under(m.body):
        build_body(m, m.body_hot)
    m.lower = m.empty("lower")
    m.lower_hot = m.empty("lower-hot", m.lower)
    with m.under(m.lower):
        build_lower(m, m.lower_hot)
    # the patches: one frame each (hidden in the icon)
    m.anim("patches", "color", 2 * len(CONNECTIONS) + 1)
    groups = m.frame_groups("patches")  # frame 0 empty: the icon shows no patch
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
    lower = parts.objects(m.lower)
    lower_hot = set(parts.objects(m.lower_hot))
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
        {"name": "lower", "passes": ["color"], "visible": lambda v: lower, "holdout": lambda v: body},
        {"name": "lower-heat", "passes": ["glow"], "visible": lambda v: list(lower_hot),
         "holdout": lambda v: body + [o for o in lower if o not in lower_hot]},
    ]
    for connected, name in ((True, "patches-on"), (False, "patches-off")):
        def allp(i, c=connected):
            return parts.objects(m.patches[(i, c)][0])

        def hotp(i, c=connected):
            return parts.objects(m.patches[(i, c)][1])
        views = list(range(len(CONNECTIONS)))
        plist.append({"name": name, "views": views, "passes": ["color"], "visible": allp,
                      "holdout": lambda i: body, "frame": PATCH_FRAME, "offset": patch_offset,
                      "line_length": 12, "samples": {"color": 64}})
        plist.append({"name": name + "-heat", "views": views, "passes": ["glow"], "visible": hotp,
                      "holdout": lambda i, a=allp, h=hotp: body + [o for o in a(i) if o not in set(h(i))],
                      "frame": PATCH_FRAME, "offset": patch_offset, "line_length": 12, "samples": {"glow": 24}})
    meta = parts.render_parts(stage, plist)
    meta["points"] = {"north": {n: parts.screen(stage, tuple(v)) for n, v in m.points.items()}}
    meta["connections"] = [[list(pos), d] for pos, d in CONNECTIONS]
    return meta


def preview(d):
    """Working and hot, with every patch connected but the west ones."""
    out = [("shadow", "shadow", 0, "shadow"), ("lower", "color", 0, "normal"), ("lower-heat", "glow", 0, "add")]
    for i, ((x, y), dd) in enumerate(CONNECTIONS):
        name = "patches-off" if dd == 12 else "patches-on"
        out.append((name, "color", i, "normal", (x, y)))
        out.append((name + "-heat", "glow", i, "add", (x, y)))
    out += [("body", "color", 0, "normal"), ("core-heat", "glow", 0, "add"), ("lights", "glow", 0, "add")]
    return out


FAMILY = {"key": "nuclear-reactor", "build": build, "render": render, "icon_view": (-25, 45), "preview": preview}
