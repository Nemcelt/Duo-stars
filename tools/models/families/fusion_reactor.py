"""Fusion reactor (6x6, two directions): a tokamak on a chamfered steel
foundation. The torus is clad in twelve D-shaped magnet coils painted in the
tier colour; between them, slit windows show the plasma glowing magenta
while it runs. A central solenoid stack rises through the ring, and eight
radial ducts run from the torus to the eight connection ports (plasma on two
opposite sides, coolant on the two others: the direction picks which).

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

RING_R, TUBE_R, RING_Z = 1.62, 0.5, 0.95
BASE_Z = 0.36
# connection graphics positions (game x, y; the side they face), the vanilla order
PORTS = [((-1.5, -3), (0, 1)), ((1.5, -3), (0, 1)), ((3, -1.5), (1, 0)), ((3, 1.5), (1, 0)),
         ((1.5, 3), (0, -1)), ((-1.5, 3), (0, -1)), ((-3, 1.5), (-1, 0)), ((-3, -1.5), (-1, 0))]
PORT_Z = 0.55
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
    plate(INNER, 2.55, 0.62, 0.6, p["frame"], 0.03)
    plate(INNER, 2.55, 0.7, 0.12, p["dark_steel"], 0.01, z=0.08)
    plate(INNER + 0.05, 2.5, 0.66, 0.04, p["paint"], 0.008, z=PORT_Z + 0.31)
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
    H["prism"](chamfer(2.88, 0.7), 0, 0.0, 0.16, (0, 0, 0), p["dark_steel"], bevel=0.03)
    H["prism"](chamfer(2.6, 0.75), 0, 0.16, BASE_Z, (0, 0, 0), p["frame"], bevel=0.03)
    if t >= 2:
        H["prism"](chamfer(2.9, 0.7), 2.4, 0.13, 0.17, (0, 0, 0), p["trim"], bevel=0.006)
    for sx in (-1, 1):  # hazard bands on the chamfers
        for sy in (-1, 1):
            a = math.atan2(sy, sx)
            r = 2.6 * math.sqrt(2) - 0.75 / math.sqrt(2) - 0.33
            m.box((0.04, 0.6, 0.08), (r * math.cos(a), r * math.sin(a), 0.26), p["hazard"], 0.005,
                  rotation=(0, 0, a))
    # the torus and its coils
    m.torus(RING_R, TUBE_R, (0, 0, RING_Z), p["frame"])
    coils = 12
    for k in range(coils):
        a = 2 * math.pi * (k + 0.5) / coils
        cx, cy = RING_R * math.cos(a), RING_R * math.sin(a)
        # a D-shaped coil frame: a thick torus slice round the tube
        for off in (-0.07, 0.07):  # a coil: two thick painted hoops round the tube, copper between
            ox, oy = -math.sin(a) * off, math.cos(a) * off
            m.torus(TUBE_R + 0.07, 0.055, (cx + ox, cy + oy, RING_Z), p["paint"],
                    rotation=(math.pi / 2, 0, a))
        m.torus(TUBE_R + 0.06, 0.06, (cx, cy, RING_Z), c["coil"], rotation=(math.pi / 2, 0, a))
        # foot of the coil
        m.box((0.18, 0.3, RING_Z - TUBE_R - BASE_Z + 0.06), (cx * 1.02, cy * 1.02,
              (BASE_Z + RING_Z - TUBE_R) / 2 + 0.02), p["frame"], 0.015, rotation=(0, 0, a))
        # the plasma window between this coil and the next (on the outer face)
        b = 2 * math.pi * (k + 1) / coils
        wx, wy = (RING_R + TUBE_R - 0.02) * math.cos(b), (RING_R + TUBE_R - 0.02) * math.sin(b)
        m.box((0.05, 0.28, 0.12), (wx, wy, RING_Z + 0.05), c["plasma"], 0.01, rotation=(0, 0, b))
        m.box((0.06, 0.34, 0.03), (wx * 1.005, wy * 1.005, RING_Z + 0.13), p["frame"], 0.004, rotation=(0, 0, b))
        if t >= 3:
            m.sphere(0.03, (wx * 1.01, wy * 1.01, RING_Z - 0.12), p["light"])
    # the plasma seen in the ring's open top slot
    m.torus(RING_R, 0.11, (0, 0, RING_Z + TUBE_R - 0.03), c["plasma"])
    m.torus(RING_R - 0.17, 0.035, (0, 0, RING_Z + TUBE_R - 0.06), p["dark_steel"])
    m.torus(RING_R + 0.17, 0.035, (0, 0, RING_Z + TUBE_R - 0.06), p["dark_steel"])
    # central solenoid stack
    m.cyl(0.72, 0.2, (0, 0, BASE_Z + 0.1), p["dark_steel"], vertices=48)
    m.cyl(0.55, 1.9, (0, 0, BASE_Z + 0.2 + 0.95), p["paint_dark"], vertices=48)
    for k in range(7):
        m.cyl(0.6, 0.12, (0, 0, BASE_Z + 0.4 + k * 0.24), c["coil"], vertices=48)
    m.cyl(0.66, 0.14, (0, 0, BASE_Z + 2.15), p["frame"], vertices=48)
    m.cone(0.6, 0.32, 0.3, (0, 0, BASE_Z + 2.37), p["paint"], vertices=48)
    m.cyl(0.18, 0.3, (0, 0, BASE_Z + 2.65), p["dark_steel"], vertices=24)
    m.sphere(0.09, (0, 0, BASE_Z + 2.84), p["light"])
    for k in range(4):  # struts from the stack to the ring
        a = math.pi / 4 + k * math.pi / 2
        m.rod((0.55 * math.cos(a), 0.55 * math.sin(a), BASE_Z + 1.6),
              ((RING_R - 0.2) * math.cos(a), (RING_R - 0.2) * math.sin(a), RING_Z + 0.35), 0.04, p["frame"])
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
    # a control desk on the front left corner
    m.box((0.7, 0.4, 0.45), (-1.9, -1.9, BASE_Z + 0.22), p["frame"], 0.03, rotation=(0, 0, -math.pi / 4))
    m.box((0.4, 0.04, 0.1), (-1.78, -2.02, BASE_Z + 0.3), p["window"], 0.01, rotation=(0, 0, -math.pi / 4))
    m.status_lights([(-1.68, -2.14, BASE_Z + 0.5), (-1.82, -2.0, BASE_Z + 0.5), (-1.96, -1.86, BASE_Z + 0.5)],
                    r=0.035)
    # tier equipment
    if t >= 2:
        for z in (BASE_Z + 0.7, BASE_Z + 1.5):
            m.cyl(0.58, 0.05, (0, 0, z), p["trim"], vertices=48)
    if t >= 3:
        m.sight_port((0, -0.56, BASE_Z + 1.1), r=0.09)
    if t >= 4:
        for k in range(4):
            a = k * math.pi / 2
            m.box((0.04, 0.8, 0.3), ((RING_R + TUBE_R + 0.12) * math.cos(a + math.pi / 4),
                                    (RING_R + TUBE_R + 0.12) * math.sin(a + math.pi / 4), BASE_Z + 0.2),
                  p["titanium"], 0.01, rotation=(0, 0, a + math.pi / 4))
    if t >= 5:
        m.torus(RING_R, 0.025, (0, 0, RING_Z - TUBE_R - 0.02), p["gold"])
        m.conduits([[(0.56 * math.cos(a), 0.56 * math.sin(a), BASE_Z + 0.3),
                     (0.56 * math.cos(a), 0.56 * math.sin(a), BASE_Z + 2.05)] for a in (-2.2, -0.9)], r=0.026)
    if t >= 6:
        m.core((0, 0, BASE_Z + 3.15), r=0.14)
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            m.crystals((2.2 * math.cos(a), 2.2 * math.sin(a), BASE_Z), count=3, size=0.26, seed=100 + k)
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
