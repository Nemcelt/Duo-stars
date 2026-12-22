"""Fusion reactor (6x6, two directions), after the base game's: a great fat
torus in the tier paint, banded by magenta plasma hoops that glow while it
runs, round a tall white and painted central tower; two white capsule tanks
lean on the ring, and eight radial ducts run from the torus to the eight
connection ports (plasma on two opposite sides, coolant on the two others:
the direction picks which). Low ring, height in the middle: inside its box.

The structure is the same in both directions (Factorio draws one); the ports
are the 8 connection graphics, each a sheet of 5 frames, the states of the
vanilla sheets: 0 open port, 1 capped port, 2 open port with a coupling to
the edge, 3 capped port with an extension to the edge, 4 a bridge to the
neighbour. The vanilla plasma UV maps are dropped: the plasma glow is drawn.

Tiers: 1 only (no line); the tier equipment follows m.tier.

Sheets (own render, boiler.render_parts): body (colour), lights (glow: plasma
windows and lamps, the working light), shadow, conn-<k> (colour and glow, 5
frames) and conn-<k>-shadow, k = 1 to 8 in the vanilla order.
"""

import math

from families import boiler as parts
from families import kit

RING_R, TUBE_R, RING_Z = 1.5, 0.56, 0.62
BASE_Z = 0.2
# connection graphics positions (game x, y; the side they face), the vanilla order
PORTS = [((-1.5, -3), (0, 1)), ((1.5, -3), (0, 1)), ((3, -1.5), (1, 0)), ((3, 1.5), (1, 0)),
         ((1.5, 3), (0, -1)), ((-1.5, 3), (0, -1)), ((-3, 1.5), (-1, 0)), ((-3, -1.5), (-1, 0))]
PORT_Z = 0.36  # low: the generator's sockets sit at the same height
INNER = 2.2  # where the body's duct ends and the port graphic starts (distance from the centre)


def materials():
    H = kit.H
    return {
        "plasma": H["material"]("fu_plasma", (0.35, 0.08, 0.25), 0.0, 0.2, glow=(1.0, 0.25, 0.7),
                                cold=(0.3, 0.1, 0.25)),
        "coil": H["material"]("fu_coil", (0.75, 0.42, 0.22), 1.0, 0.35, noise=0.1),
    }


def chamfer(half, cut):
    return [(half - cut, -half), (half, -half + cut), (half, half - cut), (half - cut, half),
            (-half + cut, half), (-half, half - cut), (-half, -half + cut), (-half + cut, -half)]


def port_frame(m, k, frame):
    """Connection graphic k, frame `frame`, built at its place (model space)."""
    p, c = m.p, m.c
    (gx, gy), (dx, dy) = PORTS[k]
    x, y = gx - dx * 0.0, -gy
    out = (dx, dy)
    axis = "x" if dx else "y"
    edge = 3.0
    # the port sits at distance 2.55 from the centre along its side's normal
    base = (gx if dx == 0 else dx * INNER, -gy if dy == 0 else dy * INNER)

    def at(d):  # point at distance d from the centre along the outward normal
        return (base[0] + dx * (d - INNER), base[1] + dy * (d - INNER), PORT_Z)

    def tube(d0, d1, r, mat, vertices=24):
        a, b = at(d0), at(d1)
        m.cyl(r, d1 - d0, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, PORT_Z), mat, axis=axis, vertices=vertices)

    def plate(d0, d1, w, h, mat, bevel=0.02, z=PORT_Z):
        a, b = at(d0), at(d1)
        size = (d1 - d0, w, h) if dx else (w, d1 - d0, h)
        m.box(size, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), mat, bevel)

    # the housing every frame shares: a square collar on a foot
    plate(INNER, 2.55, 0.62, 0.52, p["frame"], 0.03)
    plate(INNER, 2.55, 0.7, 0.12, p["dark_steel"], 0.01, z=0.08)
    plate(INNER + 0.05, 2.5, 0.66, 0.04, p["paint"], 0.008, z=PORT_Z + 0.27)
    if frame in (0, 2):  # open port: flange, bolts and the lit throat
        tube(2.55, 2.7, 0.24, p["dark_steel"], 32)
        tube(2.68, 2.73, 0.27, p["frame"], 32)
        tube(2.72, 2.74, 0.15, c["plasma"], 24)
        for j in range(8):
            a = 2 * math.pi * j / 8
            o = (math.cos(a) * 0.22 * abs(dy), math.cos(a) * 0.22 * abs(dx), math.sin(a) * 0.22)
            q = at(2.735)
            m.sphere(0.018, (q[0] + o[0], q[1] + o[1], q[2] + o[2]), p["steel"])
        if frame == 2:  # coupling collar out to the edge
            tube(2.74, edge, 0.22, p["pipe"], 32)
            tube(2.82, 2.9, 0.25, p["trim"] if m.tier >= 2 else p["steel"], 32)
            plate(2.74, edge, 0.5, 0.1, p["dark_steel"], 0.01, z=0.08)
    elif frame in (1, 3):  # capped port: a blank plate with a hazard band
        plate(2.55, 2.66, 0.56, 0.52, p["dark_steel"], 0.02)
        plate(2.66, 2.68, 0.4, 0.06, p["hazard"], 0.004)
        if frame == 3:  # extension block to the edge
            plate(2.68, edge, 0.5, 0.46, p["paint_dark"], 0.03)
            plate(2.68, edge, 0.56, 0.1, p["dark_steel"], 0.01, z=0.08)
    else:  # bridge: a duct out to the neighbour, with the plasma line
        plate(2.55, edge, 0.56, 0.5, p["frame"], 0.03)
        plate(2.6, edge, 0.6, 0.06, p["paint"], 0.008, z=PORT_Z + 0.28)
        tube(2.6, edge, 0.08, c["plasma"], 16)
        for d in (2.7, 2.9):
            plate(d - 0.02, d + 0.02, 0.62, 0.54, p["trim"] if m.tier >= 2 else p["dark_steel"], 0.006)


def build_body(m):
    p, t, c = m.p, m.tier, m.c
    H = kit.H
    # foundation
    H["prism"](chamfer(2.88, 0.7), 0, 0.0, 0.1, (0, 0, 0), p["dark_steel"], bevel=0.03)
    H["prism"](chamfer(2.6, 0.75), 0, 0.1, BASE_Z, (0, 0, 0), p["frame"], bevel=0.03)
    if t >= 2:
        H["prism"](chamfer(2.9, 0.7), 2.4, 0.13, 0.17, (0, 0, 0), p["trim"], bevel=0.006)
    for sx in (-1, 1):  # hazard bands on the chamfers
        for sy in (-1, 1):
            a = math.atan2(sy, sx)
            r = 2.6 * math.sqrt(2) - 0.75 / math.sqrt(2) - 0.33
            m.box((0.04, 0.6, 0.08), (r * math.cos(a), r * math.sin(a), 0.16), p["hazard"], 0.005,
                  rotation=(0, 0, a))
    # the torus: one fat painted ring, armour seams, magenta plasma hoops between dark collars
    white = H["material"]("fu_white", (0.80, 0.82, 0.82), 0.1, 0.4, noise=0.1)
    m.torus(RING_R, TUBE_R, (0, 0, RING_Z), p["paint"])
    hoops = 8
    for k in range(hoops):
        a = 2 * math.pi * (k + 0.5) / hoops
        for off, r, w, mat in ((-0.11, 0.02, 0.05, p["dark_steel"]), (0.0, 0.015, 0.06, c["plasma"]),
                               (0.11, 0.02, 0.05, p["dark_steel"])):
            m.torus(TUBE_R + r - 0.03, w, (RING_R * math.cos(a) - math.sin(a) * off, RING_R * math.sin(a) + math.cos(a) * off,
                                           RING_Z), mat, rotation=(math.pi / 2, 0, a))
        b = 2 * math.pi * k / hoops  # a hatch and a vent on each painted segment
        for e, w, l, mat in ((1.0, 0.3, 0.36, p["frame"]), (0.35, 0.16, 0.5, p["dark_steel"])):
            r = RING_R + (TUBE_R + 0.005) * math.cos(e)
            m.box((w, l, 0.05), (r * math.cos(b), r * math.sin(b), RING_Z + (TUBE_R + 0.005) * math.sin(e)), mat, 0.012,
                  rotation=(0, math.pi / 2 - e, b))
        r = RING_R + (TUBE_R + 0.03) * math.cos(1.0)
        m.sphere(0.035, (r * math.cos(b), r * math.sin(b), RING_Z + (TUBE_R + 0.03) * math.sin(1.0)), p["light"])
    # the central tower: painted drum, white armour staves, dark gaps, a crowned head
    m.cyl(0.86, 0.35, (0, 0, BASE_Z + 0.17), p["dark_steel"], vertices=48)
    m.cyl(0.52, 1.75, (0, 0, BASE_Z + 0.9), p["dark_steel"], vertices=48)
    for z0, z1, mat in ((0.45, 0.95, p["paint"]), (1.0, 1.4, p["paint"]), (1.45, 1.8, p["paint"])):
        m.cyl(0.58, z1 - z0, (0, 0, (z0 + z1) / 2), mat, vertices=48)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.box((0.12, 0.34, 1.4), (0.58 * math.cos(a), 0.58 * math.sin(a), 1.2), white, 0.04, rotation=(0, 0, a))
        for z in (0.75, 1.2, 1.65):
            m.box((0.13, 0.2, 0.05), (0.585 * math.cos(a), 0.585 * math.sin(a), z), p["dark_steel"], 0.01, rotation=(0, 0, a))
    m.cyl(0.62, 0.14, (0, 0, 1.92), white, vertices=48)
    m.cyl(0.5, 0.1, (0, 0, 2.02), p["paint"], vertices=48)
    m.cyl(0.2, 0.14, (0, 0, 2.1), p["dark_steel"], vertices=24)
    m.sphere(0.08, (0, 0, 2.2), p["light"])
    for k in range(8):  # cables and pipes from the tower's foot over to the ring
        a = 2 * math.pi * k / 8
        mat = p["rubber"] if k % 2 else c["coil"]
        m.pipe_path([(0.6 * math.cos(a), 0.6 * math.sin(a), 0.85), (0.86 * math.cos(a), 0.86 * math.sin(a), 0.95),
                     (1.12 * math.cos(a), 1.12 * math.sin(a), 0.98)], 0.06, mat)
    # white capsule tanks leaning on the ring's front corners and right side
    for x, y, h in ((-1.95, -1.75, 0.95), (1.95, -1.75, 0.95), (2.1, 0.45, 0.7)):
        m.cyl(0.26, h, (x, y, BASE_Z + h / 2), white, vertices=32)
        m.sphere(0.26, (x, y, BASE_Z + h), white, scale=(1, 1, 0.6))
        for z in (0.12, h - 0.1):
            m.cyl(0.28, 0.06, (x, y, BASE_Z + z), p["dark_steel"], vertices=32)
        m.cyl(0.1, 0.06, (x, y, BASE_Z + h + 0.15), p["dark_steel"], vertices=20)
        m.pipe_path([(x * 0.93, y * 0.93, BASE_Z + h - 0.2), (x * 0.75, y * 0.75, BASE_Z + h - 0.05)], 0.06, p["pipe"])
    # radial ducts from the torus to the eight ports
    for (gx, gy), (dx, dy) in PORTS:
        base = (gx if dx == 0 else dx * INNER, -gy if dy == 0 else dy * INNER)
        start = (base[0] - dx * 1.0, base[1] - dy * 1.0)
        axis = "x" if dx else "y"
        mid = ((start[0] + base[0]) / 2, (start[1] + base[1]) / 2)
        m.cyl(0.17, 1.0, (mid[0], mid[1], PORT_Z), p["pipe"], axis=axis, vertices=24)
        for d in (0.3, 0.7):
            q = (start[0] + dx * d, start[1] + dy * d)
            m.cyl(0.2, 0.06, (q[0], q[1], PORT_Z), p["trim"] if t >= 2 else p["dark_steel"], axis=axis, vertices=24)
    m.status_lights([(-0.2, -2.42, BASE_Z + 0.03), (0.0, -2.42, BASE_Z + 0.03), (0.2, -2.42, BASE_Z + 0.03)], r=0.035)
    m.point("light", (0, 0, RING_Z))


def build(m):
    m.c = materials()
    m.body = m.empty("body")
    with m.under(m.body):
        build_body(m)
    # the connection graphics: one group per (port, frame); hidden in the icon but the open ports
    m.anim("ports", "color", 1 + len(PORTS) * 5)
    groups = m.frame_groups("ports")
    m.ports = {}
    with m.under(groups[0]):  # the icon: every port open
        for k in range(len(PORTS)):
            port_frame(m, k, 0)
    for k in range(len(PORTS)):
        for frame in range(5):
            g = groups[1 + 5 * k + frame]
            with m.under(g):
                port_frame(m, k, frame)
            m.ports[(k, frame)] = g


def render(stage, m):
    body = parts.objects(m.body)
    parts.turn(stage, 0)
    plist = [
        {"name": "body", "passes": ["color"], "visible": lambda v: body},
        {"name": "lights", "passes": ["glow"], "visible": lambda v: body},
        {"name": "shadow", "passes": ["shadow"], "visible": lambda v: body},
    ]
    for k in range(len(PORTS)):
        def objs(frame, k=k):
            return parts.objects(m.ports[(k, frame)])
        plist.append({"name": f"conn-{k + 1}", "views": list(range(5)), "visible": objs,
                      "holdout": lambda v: body, "line_length": 5, "samples": {"color": 64, "glow": 24}})
        plist.append({"name": f"conn-{k + 1}-shadow", "views": list(range(5)), "passes": ["shadow"],
                      "visible": objs, "line_length": 5, "samples": {"shadow": 24}})
    meta = parts.render_parts(stage, plist)
    meta["points"] = {"north": {n: parts.screen(stage, tuple(v)) for n, v in m.points.items()}}
    return meta


def preview(d):
    """Running, with the ports in the five states round the ring."""
    out = [("shadow", "shadow", 0, "shadow")]
    for k in range(len(PORTS)):
        out.append((f"conn-{k + 1}-shadow", "shadow", k % 5, "shadow"))
    out += [("body", "color", 0, "normal"), ("lights", "glow", 0, "add")]
    for k in range(len(PORTS)):
        out.append((f"conn-{k + 1}", "color", k % 5, "normal"))
        out.append((f"conn-{k + 1}", "glow", k % 5, "add"))
    return out


FAMILY = {"key": "fusion-reactor", "build": build, "render": render, "tiers": [1], "icon_view": (-20, 42),
          "preview": preview}
