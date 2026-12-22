"""Cargo bay (4x4, no tiers) and the parts shared by the cargo stations
(space platform hub, cargo landing pad):

- the connection pieces: the rim wall the game lays around a group of bays
  and their hub or pad (vanilla CargoBayConnectableGraphicsSet). The game
  draws one piece per tile of the group (a 1-tile grid) at the tile centre,
  chosen by its 8 neighbours. Pieces, numbered like the vanilla sheets
  (graphics/entity/cargo-hubs/connections): 1-4 right wall, 5-8 top, 9-12
  bottom, 13-16 left, 17-18 top-right outer corner, 19-20 top-left, 21-22
  bottom-right, 23-24 bottom-left, 25-32 the inner corners in the same
  order, 33 vertical narrow bridge, 34-35 horizontal wide, 36-37 vertical
  wide, 38 horizontal narrow, 39-40 crossing. The walls straddle the tile's
  outer edge, like the vanilla ones; the bridges fill the vanilla bridges'
  extents. Each piece has four render layers (sheets conn-0 to conn-3: deck
  plate, floor cables, wall, wall top), its shadow (conn-shadow) and glow
  (conn-3 glow pass).
- hatch helpers: a round opening with sliding doors (giga hatches) and the
  occluders (the front lip drawn over a pod going in).

- `hose`: a ribbed flexible hose along a smooth curve; `white_hull`, the white
  space hull shared by the space buildings.

The bay, after the base game's: a great white capsule lying across the store
with amber ends, the roof hatch behind it (its cover slides open for the
pods), and open machinery in front: a ribbed drum, a pressure bottle, pipes.
"""

import math
import random

from families import boiler

CONN_FRAMES = 40
WALL_H = 0.42
WALL_T = 0.5  # wall thickness, centred on the tile edge
EDGES = {"right": (1, 0), "top": (0, 1), "bottom": (0, -1), "left": (-1, 0)}
# frame -> (kind, args, variant)
PIECES = {}
for _first, _edge in ((1, "right"), (5, "top"), (9, "bottom"), (13, "left")):
    for _k in range(4):
        PIECES[_first + _k] = ("wall", _edge, _k)
for _first, _corner in ((17, (1, 1)), (19, (-1, 1)), (21, (1, -1)), (23, (-1, -1))):
    for _k in range(2):
        PIECES[_first + _k] = ("outer", _corner, _k)
        PIECES[_first + 8 + _k] = ("inner", _corner, _k)
# bridges: model rectangles (x0, y0, x1, y1) from the vanilla pieces' extents
PIECES[33] = ("bridge", (-0.45, -0.28, 0.45, 1.4), 0)
PIECES[34] = ("bridge", (-1.66, -0.6, 1.78, 1.6), 0)
PIECES[35] = ("bridge", (-1.61, -0.72, 1.78, 1.6), 1)
PIECES[36] = ("bridge", (-1.58, -0.36, 1.64, 1.6), 0)
PIECES[37] = ("bridge", (-1.41, -0.69, 1.52, 1.65), 1)
PIECES[38] = ("bridge", (-1.36, 0.42, 1.34, 0.72), 0)
PIECES[39] = ("bridge", (-1.45, -1.19, 1.42, 1.77), 0)
PIECES[40] = ("bridge", (-1.36, -0.25, 1.59, 1.77), 1)


def kit():
    return boiler.kit()


def mat(name, color, metallic, roughness, **kw):
    return kit().H["material"](name, color, metallic, roughness, **kw)


def white_hull():
    return mat("space_hull", (0.8, 0.8, 0.77), 0.15, 0.42, noise=0.12)


def space_blue():
    return mat("cb_blue", (0.12, 0.25, 0.55), 0.3, 0.5, noise=0.2)


def hose(m, points, r, material, step=0.07):
    """A ribbed hose through `points` (Catmull-Rom curve)."""
    pts = [points[0]] + list(points) + [points[-1]]
    line = []
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
        n = max(2, int(math.dist(b, c) / step))
        for k in range(n):
            t = k / n
            line.append(tuple(0.5 * (2 * q + (r_ - p) * t + (2 * p - 5 * q + 4 * r_ - s) * t * t
                                     + (3 * q - p - 3 * r_ + s) * t ** 3) for p, q, r_, s in zip(a, b, c, d)))
    line.append(tuple(points[-1]))
    for k, (a, b) in enumerate(zip(line, line[1:])):
        m.rod(a, b, r if k % 2 else r * 0.8, material, 14)
    for end, near in ((line[0], line[1]), (line[-1], line[-2])):  # couplings
        away = tuple(e + (n - e) * 1.2 for e, n in zip(end, near))
        m.rod(end, away, r * 1.25, m.p["dark_steel"], 16)


def lamp_material():
    return mat("cb_lamp", (0.25, 0.18, 0.08), 0.0, 0.3, glow=(1.0, 0.62, 0.2), cold=(0.3, 0.2, 0.08))


# ---------------------------------------------------------------- connection pieces

def wall_run(m, L, x0, x1, y0, y1, along_x, variant, front):
    """A stretch of rim wall over the rectangle; L: layer groups. `front`:
    the wall faces the viewer (bottom walls show their outer face)."""
    p = m.p
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w, d = x1 - x0, y1 - y0
    with m.under(L[0]):  # deck plate
        m.box((w + 0.06, d + 0.06, 0.05), (cx, cy, 0.025), p["dark_steel"], 0.01)
    with m.under(L[1]):  # cables on the floor along the wall
        if along_x:
            m.rod((x0, cy - d / 2 - 0.02, 0.07), (x1, cy - d / 2 - 0.02, 0.07), 0.025, p["rubber"], 8)
        else:
            m.rod((cx - w / 2 - 0.02, y0, 0.07), (cx - w / 2 - 0.02, y1, 0.07), 0.025, p["rubber"], 8)
    with m.under(L[2]):  # the wall
        m.box((w, d, WALL_H - 0.05), (cx, cy, 0.05 + (WALL_H - 0.05) / 2), p["frame"], 0.02)
        if along_x:
            for sy in (-1, 1):
                m.box((w, 0.03, 0.2), (cx, cy + sy * d / 2, 0.24), p["paint"], 0.008)
        else:
            for sx in (-1, 1):
                m.box((0.03, d, 0.2), (cx + sx * w / 2, cy, 0.24), p["paint"], 0.008)
        if front and along_x:
            m.rivets((x0 + 0.06, cy - d / 2 - 0.02, 0.38), (x1 - 0.06, cy - d / 2 - 0.02, 0.38), 5, (0, -1, 0),
                     p["steel"], r=0.014)
            if variant % 2:
                m.box((0.3, 0.03, 0.16), (cx, cy - d / 2 - 0.025, 0.2), p["dark_steel"], 0.006)  # vent
                for k in range(4):
                    m.box((0.26, 0.02, 0.015), (cx, cy - d / 2 - 0.04, 0.14 + k * 0.04), p["steel"], 0.003)
    with m.under(L[3]):  # wall top: pipe run, flanges, lamps
        m.box((w + 0.01, d + 0.01, 0.04), (cx, cy, WALL_H), p["dark_steel"], 0.01)
        a, b = ((x0, cy, WALL_H + 0.08), (x1, cy, WALL_H + 0.08)) if along_x else \
            ((cx, y0, WALL_H + 0.08), (cx, y1, WALL_H + 0.08))
        m.rod(a, b, 0.07, p["pipe"], 16)
        mid = tuple((u + v) / 2 for u, v in zip(a, b))
        if variant in (0, 3):
            m.cyl(0.1, 0.06, mid, p["trim"], axis="x" if along_x else "y", vertices=16)
        if variant == 1:
            m.cyl(0.06, 0.12, (mid[0], mid[1], mid[2] + 0.08), p["copper"], vertices=12)
            m.sphere(0.07, (mid[0], mid[1], mid[2] + 0.16), p["copper"])
        if variant == 2:
            m.box((0.18, 0.18, 0.1), (mid[0], mid[1], WALL_H + 0.05), p["paint"], 0.015)
            m.sphere(0.035, (mid[0], mid[1], WALL_H + 0.12), lamp_material())


def post(m, L, x, y, variant):
    p = m.p
    h = WALL_H + 0.12
    s = WALL_T + 0.04
    with m.under(L[0]):
        m.box((s + 0.06, s + 0.06, 0.05), (x, y, 0.025), p["dark_steel"], 0.01)
    with m.under(L[2]):
        m.box((s, s, h), (x, y, h / 2), p["frame"], 0.03)
        m.box((s + 0.02, s + 0.02, 0.06), (x, y, 0.2), p["hazard"], 0.01)
    with m.under(L[3]):
        m.box((s - 0.08, s - 0.08, 0.06), (x, y, h + 0.02), p["paint"], 0.015)
        if variant == 0:
            m.sphere(0.05, (x, y, h + 0.08), lamp_material())
        else:
            m.cyl(0.02, 0.3, (x, y, h + 0.2), p["steel"], vertices=8)  # antenna
            m.sphere(0.03, (x, y, h + 0.36), p["paint"])


def build_piece(m, frame, L):
    kind, args, variant = PIECES[frame]
    h = WALL_T / 2
    if kind == "wall":
        dx, dy = EDGES[args]
        if dx:
            x = dx * 0.5
            wall_run(m, L, x - h, x + h, -0.5, 0.5, False, variant, False)
        else:
            y = dy * 0.5
            wall_run(m, L, -0.5, 0.5, y - h, y + h, True, variant, dy < 0)
    elif kind == "outer":
        sx, sy = args
        y = sy * 0.5
        wall_run(m, L, min(sx * 0.5, -sx * 0.5), max(sx * 0.5, -sx * 0.5), y - h, y + h, True, variant, sy < 0)
        x = sx * 0.5
        wall_run(m, L, x - h, x + h, min(sy * 0.5, -sy * 0.5), max(sy * 0.5, -sy * 0.5), False, variant + 2, False)
        post(m, L, sx * 0.5, sy * 0.5, variant)
    elif kind == "inner":
        sx, sy = args
        post(m, L, sx * 0.5, sy * 0.5, variant)
    else:
        bridge(m, L, args, variant)


def bridge(m, L, rect, variant):
    """A deck between bays: plating, a grated walkway, pipes and side rails."""
    p = m.p
    x0, y0, x1, y1 = rect
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    horizontal = w >= d
    with m.under(L[0]):
        m.box((w, d, 0.06), (cx, cy, 0.03), p["dark_steel"], 0.01)
        m.box((w - 0.1, d - 0.1, 0.02), (cx, cy, 0.07), p["frame"], 0.005)
    with m.under(L[1]):
        n = max(2, int((w if horizontal else d) / 0.16))
        for k in range(n):  # walkway grating
            t = (k + 0.5) / n
            if horizontal:
                m.box((0.04, min(d - 0.12, 0.6), 0.02), (x0 + t * w, cy, 0.09), p["steel"], 0.004)
            else:
                m.box((min(w - 0.12, 0.6), 0.04, 0.02), (cx, y0 + t * d, 0.09), p["steel"], 0.004)
    with m.under(L[2]):
        for s in (-1, 1):  # pipes along the bridge
            if horizontal and d > 0.5:
                m.rod((x0, cy + s * (d / 2 - 0.12), 0.16), (x1, cy + s * (d / 2 - 0.12), 0.16), 0.07, p["pipe"], 16)
            elif not horizontal and w > 0.5:
                m.rod((cx + s * (w / 2 - 0.12), y0, 0.16), (cx + s * (w / 2 - 0.12), y1, 0.16), 0.07, p["pipe"], 16)
        if horizontal and d <= 0.5:
            m.rod((x0, cy, 0.1), (x1, cy, 0.1), 0.08, p["pipe"], 16)
    with m.under(L[3]):
        if horizontal and d > 0.5 or not horizontal and w > 0.5:
            for s in (-1, 1):
                if horizontal:
                    y = cy + s * (d / 2 - 0.12)
                    for x in (x0 + 0.3, cx, x1 - 0.3):
                        m.cyl(0.11, 0.05, (x, y, 0.16), p["trim"], axis="x", vertices=16)
                else:
                    x = cx + s * (w / 2 - 0.12)
                    for y in (y0 + 0.3, cy, y1 - 0.3):
                        m.cyl(0.11, 0.05, (x, y, 0.16), p["trim"], axis="y", vertices=16)
            m.sphere(0.04, (cx + 0.2, cy, 0.12), lamp_material())
            if variant:
                m.box((0.34, 0.34, 0.2), (cx - 0.3, cy, 0.17), p["paint"], 0.02)  # junction box


def build_connections(m):
    """Every piece at the origin, in m.groups["conn"][frame] = [4 layer groups]; hidden in the icon."""
    m.groups["conn"] = {}
    for frame in range(1, CONN_FRAMES + 1):
        root = m.empty(f"conn-{frame}")
        L = [m.empty(f"conn-{frame}-{k}", root) for k in range(4)]
        build_piece(m, frame, L)
        m.groups["conn"][frame] = L
        for obj in boiler.objects(root):
            obj.hide_render = True


def connection_parts(m):
    conn = m.groups["conn"]
    frames = list(range(1, CONN_FRAMES + 1))
    parts = []
    for k in range(4):
        parts.append({"name": f"conn-{k}", "views": frames, "passes": ["color", "glow"] if k == 3 else ["color"],
                      "visible": lambda f, k=k: boiler.objects(conn[f][k]),
                      "holdout": lambda f, k=k: [o for j in range(k + 1, 4) for o in boiler.objects(conn[f][j])],
                      "line_length": 8})
    parts.append({"name": "conn-shadow", "views": frames, "passes": ["shadow"],
                  "visible": lambda f: [o for j in range(4) for o in boiler.objects(conn[f][j])], "line_length": 8})
    return parts


def connection_objects(m):
    return {o for L in m.groups["conn"].values() for g in L for o in boiler.objects(g)}


# ---------------------------------------------------------------- hatches

def round_opening(m, x, y, z, r, depth, rim_mat):
    """A round shaft opening at height z: dark shaft, lit interior ring, rim.
    Returns the objects of the rim's front half (the occluder)."""
    p = m.p
    shaft = mat("cb_shaft", (0.04, 0.04, 0.05), 0.4, 0.6)
    m.ring(r, r - 0.03, z - depth, z - 0.01, (x, y, 0), shaft, n=64)
    m.cyl(r, 0.02, (x, y, z - depth), shaft, vertices=48)
    for k in range(3):
        m.torus(r - 0.04, 0.012, (x, y, z - 0.15 - k * 0.22), lamp_material() if k == 0 else p["dark_steel"])
    m.ring(r + 0.16, r, z - 0.06, z + 0.06, (x, y, 0), rim_mat, n=64)
    m.torus(r + 0.17, 0.03, (x, y, z + 0.06), p["trim"])
    # the occluder: the front half of the rim, again (drawn over the pods)
    lip = m.empty("lip")
    with m.under(lip):
        from mathutils import Vector
        n = 16
        for k in range(n + 1):
            a = math.pi + math.pi * k / n
            c = Vector((x + (r + 0.08) * math.cos(a), y + (r + 0.08) * math.sin(a), z))
            m.box((0.18, 2 * math.pi * (r + 0.08) / (2 * n) + 0.03, 0.13), tuple(c), rim_mat, 0.01,
                  rotation=(0, 0, a))
        m.torus(r + 0.17, 0.03, (x, y, z + 0.06), p["trim"])  # same trim, so the lip matches the rim
    return lip


def sliding_doors(m, name, x, y, z, r, frames):
    """Two half-disc doors sliding apart east and west over `frames` frames
    (frame 0 closed). Returns a list of per-frame groups."""
    p = m.p
    grp = m.empty(name)
    groups = [m.empty(f"{name}-{f}", grp) for f in range(frames)]
    for f, g in enumerate(groups):
        t = f / (frames - 1)
        t = 0.5 - 0.5 * math.cos(math.pi * t)
        with m.under(g):
            for s in (-1, 1):
                dx = s * (0.02 + t * (r + 0.05))
                cx = x + dx + s * r / 2
                m.box((r, 2 * r * 0.98, 0.06), (cx, y, z + 0.02), p["frame"], 0.02)
                m.box((r * 0.8, 1.6 * r, 0.02), (cx + s * 0.04, y, z + 0.06), p["paint"], 0.008)
                m.box((0.06, 2 * r * 0.95, 0.025), (x + dx + s * 0.04, y, z + 0.055), p["hazard"], 0.004)
                m.sphere(0.04, (x + dx + s * 0.25, y + r * 0.6, z + 0.08), lamp_material())
    return groups


# ---------------------------------------------------------------- the bay

HATCH = (-0.32, 0.98, 0.54)  # roof hatch centre (game offset (-0.32, -1.5) is that point on screen)
HATCH_FRAMES = 21


def build(m):
    p = m.p
    m.groups = {}
    S, H = 3.3, 0.34
    white, blue = white_hull(), space_blue()
    copper = p["copper"]
    x, y, z = HATCH
    m.groups["floor"] = m.empty("floor")
    with m.under(m.groups["floor"]):
        m.box((S + 0.2, S + 0.2, 0.08), (0, 0, 0.04), p["dark_steel"], 0.03)
    # the frame: a low chassis, open at the front on its pipework
    m.box((S, S - 0.02, H - 0.08), (0, 0, 0.08 + (H - 0.08) / 2), p["dark_steel"], 0.05)
    m.box((S - 0.1, 1.15, 0.2), (0, 0.95, 0.4), p["frame"], 0.04)  # hatch deck, behind the capsule
    # the capsule across the store: white shell, amber ends, a window onto its load
    cy, cz, cr = 0.02, 0.56, 0.52
    m.cyl(cr, 2.3, (0, cy, cz), white, axis="x", vertices=56)
    for sx in (-1, 1):
        m.cyl(cr + 0.005, 0.4, (sx * 1.25, cy, cz), p["paint"], axis="x", vertices=56)
        m.sphere(cr, (sx * 1.44, cy, cz), p["paint"], scale=(0.36, 1, 1))
        m.cyl(cr + 0.03, 0.07, (sx * 1.04, cy, cz), p["dark_steel"], axis="x", vertices=56)
        m.cyl(0.16, 0.08, (sx * 1.6, cy, cz), p["steel"], axis="x", vertices=24)
    for px in (-0.5, 0.35):  # panel seams
        m.cyl(cr + 0.008, 0.025, (px, cy, cz), p["frame"], axis="x", vertices=56)
    m.box((0.95, 0.34, 0.06), (-0.5, cy - 0.33, cz + 0.4), p["dark_steel"], 0.03, rotation=(0.72, 0, 0))
    m.box((0.8, 0.22, 0.07), (-0.5, cy - 0.34, cz + 0.41), p["black"], 0.02, rotation=(0.72, 0, 0))
    for k in range(4):  # cargo seen through it
        m.box((0.15, 0.17, 0.08), (-0.8 + k * 0.2, cy - 0.345, cz + 0.415), (p["paint"], blue, copper, p["steel"])[k],
              0.01, rotation=(0.72, 0, 0))
    m.box((0.5, 0.3, 0.05), (0.68, cy - 0.33, cz + 0.4), p["paint"], 0.02, rotation=(0.72, 0, 0))  # Duo pair
    m.box((0.5, 0.06, 0.06), (0.68, cy - 0.45, cz + 0.27), blue, 0.01, rotation=(0.95, 0, 0))
    # front machinery: ribbed drum, pressure bottle, pipe bank
    m.cyl(0.33, 1.05, (0.42, -1.0, 0.45), p["frame"], axis="x", vertices=40)
    for k in range(10):
        m.cyl(0.35, 0.045, (-0.03 + k * 0.1, -1.0, 0.45), copper, axis="x", vertices=40)
    for sx in (-1, 1):
        m.cyl(0.38, 0.09, (0.42 + sx * 0.55, -1.0, 0.45), white, axis="x", vertices=40)
    m.cyl(0.24, 0.62, (1.32, -0.98, 0.55), white, vertices=36)
    m.sphere(0.24, (1.32, -0.98, 0.86), white, scale=(1, 1, 0.6))
    m.cyl(0.255, 0.08, (1.32, -0.98, 0.62), p["paint"], vertices=36)
    m.cyl(0.08, 0.1, (1.32, -0.98, 1.03), p["dark_steel"], vertices=16)
    for k in range(4):
        zz = 0.42 + 0.0 * k
        m.pipe_path([(-1.5, -0.7 - k * 0.2, zz), (-0.45, -0.7 - k * 0.2, zz)], 0.065,
                    (p["pipe"], copper, p["pipe"], p["steel"])[k])
    for px in (-1.3, -0.65):
        m.box((0.1, 0.86, 0.2), (px, -1.0, 0.42), p["dark_steel"], 0.02)
    hose(m, [(-1.2, -1.35, 0.42), (-0.75, -1.5, 0.45), (-0.3, -1.4, 0.4), (-0.12, -1.1, 0.42)], 0.085, copper)
    hose(m, [(1.5, -0.6, 0.45), (1.55, -0.45, 0.7), (1.4, -0.3, 0.8)], 0.08, copper)
    # the front and side skirts: amber panels between dark ribs
    for k in range(4):
        m.box((0.7, 0.05, 0.2), (-1.2 + k * 0.8, -S / 2 + 0.01, 0.2), p["paint"] if k != 2 else white, 0.02)
    for sx in (-1, 1):
        for k in range(4):
            m.box((0.05, 0.7, 0.2), (sx * (S / 2 - 0.01), -1.2 + k * 0.8, 0.2), p["paint"] if k % 2 else white, 0.02)
    m.box((0.6, 0.05, 0.07), (1.1, -S / 2 - 0.01, 0.32), p["hazard"], 0.01)
    # the pump house beside the hatch
    m.box((0.8, 0.8, 0.1), (1.08, 0.98, 0.5), white, 0.03)
    for k in range(5):
        m.box((0.05, 0.62, 0.06), (0.84 + k * 0.12, 0.98, 0.56), p["dark_steel"], 0.006)
    # the hatch
    m.box((1.44, 0.98, 0.1), (x, y, z - 0.05), p["frame"], 0.03)
    m.box((1.1, 0.72, 0.03), (x, y, z + 0.005), mat("cb_shaft", (0.04, 0.04, 0.05), 0.4, 0.6), 0.005)
    m.box((1.2, 0.06, 0.05), (x, y + 0.4, z + 0.01), p["hazard"], 0.01)
    m.box((0.06, 0.8, 0.04), (x + 0.7, y, z + 0.02), p["steel"], 0.01)  # cover rail
    m.status_lights([(1.4, -S / 2 - 0.01, 0.2)], r=0.04)
    # the occluder: the front lip of the opening
    lip = m.empty("lip")
    with m.under(lip):
        m.box((1.44, 0.12, 0.1), (x, y - 0.42, z), p["frame"], 0.03)
    m.groups["lip"] = lip
    # the hatch cover, rolling open east
    grp = m.empty("cover")
    m.groups["cover"] = [m.empty(f"cover-{f}", grp) for f in range(HATCH_FRAMES)]
    for f, g in enumerate(m.groups["cover"]):
        t = 0.5 - 0.5 * math.cos(math.pi * f / (HATCH_FRAMES - 1))
        with m.under(g):
            dx = t * 1.0
            m.box((1.1, 0.72, 0.05), (x + dx, y, z + 0.05), p["paint"], 0.02)
            m.box((1.12, 0.07, 0.06), (x + dx, y - 0.31, z + 0.06), white, 0.01)
            m.box((1.12, 0.07, 0.06), (x + dx, y + 0.31, z + 0.06), white, 0.01)
            m.box((0.1, 0.74, 0.06), (x + dx, y, z + 0.06), blue, 0.01)
            m.sphere(0.03, (x + dx - 0.45, y - 0.31, z + 0.1), lamp_material())
    for g in m.groups["cover"][1:]:
        for obj in boiler.objects(g):
            obj.hide_render = True
    build_connections(m)


def render(stage, m):
    every = stage.meshes()
    g = m.groups
    conn = connection_objects(m)
    cover = {o for c in g["cover"] for o in boiler.objects(c)}
    lip = boiler.objects(g["lip"])
    floor = boiler.objects(g["floor"])
    body = [o for o in every if o not in conn and o not in cover and o not in set(lip) | set(floor)]
    parts = [
        {"name": "floor", "visible": lambda v: floor, "passes": ["color"]},
        {"name": "body", "visible": lambda v: body},
        {"name": "shadow", "visible": lambda v: body + boiler.objects(g["cover"][0]), "passes": ["shadow"]},
        {"name": "lip", "visible": lambda v: lip, "passes": ["color"]},
        {"name": "hatch", "views": list(range(HATCH_FRAMES)), "passes": ["color", "glow"],
         "visible": lambda f: boiler.objects(g["cover"][f]), "holdout": lambda f: body, "line_length": 7},
        {"name": "hatch-shadow", "views": list(range(HATCH_FRAMES)), "passes": ["shadow"],
         "visible": lambda f: boiler.objects(g["cover"][f]), "line_length": 7},
    ]
    parts += connection_parts(m)
    meta = boiler.render_parts(stage, parts)
    meta["points"] = {"hatch": boiler.screen(stage, HATCH)}
    return meta


FAMILY = {"key": "cargo-bay", "build": build, "render": render, "tiers": [1], "icon_view": (-20, 45)}
