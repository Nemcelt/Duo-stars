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
    """The base game's reactor: a great closed dome, white, with round green
    windows glowing while it burns, on an octagonal base; the four heat
    nozzles at the middle of the sides, hot pipes from them into the dome's
    foot, the control console at the front. The dome is centred and squat:
    inside its 5x5 box by design (CLAUDE.md)."""
    p, t = m.p, m.tier
    kit_ = parts.kit()
    H = kit_.H
    # octagonal base, in the tier paint, hazard bands
    H["prism"](octagon(1.92), 0, 0.03, 0.36, (0, 0, 0), p["paint"], bevel=0.03)
    H["prism"](octagon(1.95), 0, 0.33, 0.4, (0, 0, 0), p["gold"] if t >= 5 else p["frame"], bevel=0.015)
    for k in range(8):
        a = k * math.pi / 4
        r = 1.92 * math.cos(math.pi / 8)
        m.box((1.1, 0.03, 0.07), (r * math.cos(a), r * math.sin(a), 0.2), p["hazard"], 0.005,
              rotation=(0, 0, a + math.pi / 2))
    if t >= 2:
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4
            m.box((0.08, 0.16, 0.3), (1.9 * math.cos(a), 1.9 * math.sin(a), 0.2), p["trim"], 0.01, rotation=(0, 0, a))
    # the dome: white shell, a ring of panels at its foot, a cap on top
    white = H["material"]("reactor_white", (0.82, 0.84, 0.84), 0.1, 0.35, noise=0.08)
    R, SQ, Z0 = 1.45, 0.62, 0.4
    m.cyl(R + 0.06, 0.18, (0, 0, Z0 + 0.09), p["frame"], vertices=64)
    m.sphere(R, (0, 0, Z0 + 0.12), white, scale=(1, 1, SQ))
    for k in range(16):  # panel seams
        a = 2 * math.pi * k / 16
        pts = [(R * 1.005 * math.cos(e) * math.cos(a), R * 1.005 * math.cos(e) * math.sin(a), Z0 + 0.12 + R * SQ * math.sin(e))
               for e in [i * 0.2 for i in range(8)]]
        m.pipe_path(pts, 0.012, p["paint_dark"])
    m.cyl(0.32, 0.12, (0, 0, Z0 + 0.12 + R * SQ), p["dark_steel"], vertices=32)
    m.cyl(0.24, 0.06, (0, 0, Z0 + 0.2 + R * SQ), p["paint"], vertices=32)
    # the green windows round the dome (they glow: the working light)
    green = kit_.emitter("reactor_window", (0.3, 1.0, 0.35), 1.4)
    windows = []
    for k in range(6):
        a = -math.pi / 2 + (k - 2.5) * 0.55
        e = 0.42
        c = (R * math.cos(e) * math.cos(a), R * math.cos(e) * math.sin(a), Z0 + 0.12 + R * SQ * math.sin(e))
        nrm = (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e) / SQ)
        rim = m.sphere(0.17, c, p["dark_steel"], scale=(1, 1, 0.75))
        win = m.sphere(0.13, (c[0] + 0.03 * nrm[0], c[1] + 0.03 * nrm[1], c[2] + 0.02), green, scale=(1, 1, 0.75))
        windows.append(win)
    m.lights_extra = windows
    if t >= 3:
        for sx in (-1, 1):
            m.sphere(0.05, (sx * 0.9, -1.25, Z0 + 0.25), p["light"])
    if t >= 4:
        for a in (-0.9, 0.9):
            ang = -math.pi / 2 + a
            m.box((0.5, 0.04, 0.3), (math.cos(ang) * (R + 0.02), math.sin(ang) * (R + 0.02), Z0 + 0.3),
                  p["titanium"], 0.012, rotation=(0, 0, ang + math.pi / 2))
    # heat nozzles at the middle of each side, hot pipes into the dome's foot
    for a in range(4):
        ang = a * math.pi / 2
        c, s_ = math.cos(ang), math.sin(ang)
        m.box((0.42, 0.42, 0.3), (c * 1.62, s_ * 1.62, 0.42), p["frame"], 0.03, rotation=(0, 0, ang))
        m.cyl(0.13, 0.5, (c * 1.62, s_ * 1.62, 0.4), p["dark_steel"], axis="x", vertices=20).rotation_euler = \
            (0, math.pi / 2, ang)
        with m.under(hot):
            m.pipe_path([(c * 1.45, s_ * 1.45, 0.5), (c * 1.3, s_ * 1.3, 0.62)], 0.07, parts.hot_material(m))
    with m.under(hot):
        m.torus(R + 0.07, 0.03, (0, 0, Z0 + 0.2), parts.hot_material(m))
    # control console on the front right
    cx, cy = 1.05, -1.5
    m.box((0.7, 0.32, 0.3), (cx, cy, 0.4 + 0.15), p["frame"], 0.03, rotation=(0, 0, 0.35))
    m.box((0.6, 0.04, 0.16), (cx + 0.06, cy - 0.15, 0.6), p["window"], 0.01, rotation=(0, 0, 0.35))
    if t >= 6:
        m.core((0, 0, Z0 + 0.45 + R * SQ), r=0.14)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2 + 0.4
            m.crystals((1.6 * math.cos(a), 1.6 * math.sin(a), 0.4), count=2, size=0.18, seed=40 + k)
    m.point("light", (0, 0, Z0 + 0.5))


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
