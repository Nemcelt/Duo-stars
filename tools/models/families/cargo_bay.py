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

The bay: a squat cargo store with corrugated amber panels, radiator fins
and a roof hatch whose cover slides open for the pods.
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

HATCH = (-0.32, 0.75, 0.78)  # roof hatch centre (game offset (-0.32, -1.5) is that point on screen)
HATCH_FRAMES = 21


def build(m):
    p = m.p
    m.groups = {}
    S = 3.3
    H = 0.72
    m.groups["floor"] = m.empty("floor")
    with m.under(m.groups["floor"]):
        m.box((S + 0.2, S + 0.2, 0.08), (0, 0, 0.04), p["dark_steel"], 0.03)
    m.box((S, S, H - 0.08), (0, 0, 0.08 + (H - 0.08) / 2), p["frame"], 0.05)
    # corrugated amber panels on the front and sides
    for k in range(13):
        x = -1.45 + k * 0.24
        m.box((0.1, 0.04, 0.42), (x, -S / 2 - 0.01, 0.38), p["paint"], 0.01)
    for sx in (-1, 1):
        for k in range(13):
            m.box((0.04, 0.1, 0.42), (sx * (S / 2 + 0.01), -1.45 + k * 0.24, 0.38), p["paint"], 0.01)
    m.box((S + 0.04, 0.06, 0.06), (0, -S / 2, 0.62), p["dark_steel"], 0.01)
    m.box((S + 0.04, 0.06, 0.06), (0, -S / 2, 0.14), p["dark_steel"], 0.01)
    m.box((0.6, 0.05, 0.1), (1.1, -S / 2 - 0.03, 0.5), p["hazard"], 0.01)
    # roof: an open storage well full of crates under a gantry crane
    m.box((S + 0.06, S + 0.06, 0.07), (0, 0, H), p["dark_steel"], 0.02)
    m.box((3.0, 1.75, 0.04), (0, -0.72, H + 0.04), mat("cb_shaft", (0.04, 0.04, 0.05), 0.4, 0.6), 0.005)
    for sx in (-1, 1):
        m.box((0.12, 1.85, 0.2), (sx * 1.54, -0.72, H + 0.1), p["frame"], 0.02)  # well walls / crane rails
        m.box((0.14, 1.85, 0.03), (sx * 1.54, -0.72, H + 0.21), p["steel"], 0.005)
    m.box((3.2, 0.12, 0.2), (0, -1.62, H + 0.1), p["frame"], 0.02)
    m.box((3.2, 0.12, 0.2), (0, 0.18, H + 0.1), p["frame"], 0.02)
    crate_mats = [p["paint"], p["frame"], mat("cb_blue", (0.12, 0.25, 0.55), 0.3, 0.5, noise=0.2), p["paint_dark"]]
    rnd = random.Random(3)
    for i in range(5):
        for j in range(3):
            h = rnd.choice((0.22, 0.3, 0.38))
            cx, cy = -1.2 + i * 0.6, -1.3 + j * 0.56
            cm = crate_mats[(i + 2 * j) % 4]
            m.box((0.52, 0.48, h), (cx, cy, H + 0.06 + h / 2), cm, 0.02)
            m.box((0.54, 0.06, 0.04), (cx, cy - 0.21, H + 0.06 + h - 0.03), p["dark_steel"], 0.005)
            m.box((0.06, 0.5, 0.04), (cx, cy, H + 0.06 + h + 0.005), p["dark_steel"], 0.005)
    # the crane bridge and its hoist
    m.box((3.25, 0.16, 0.14), (0, -0.55, H + 0.32), p["paint"], 0.02)
    for sx in (-1, 1):
        m.box((0.2, 0.3, 0.12), (sx * 1.54, -0.55, H + 0.28), p["dark_steel"], 0.02)
    m.box((0.3, 0.26, 0.16), (0.45, -0.55, H + 0.22), p["frame"], 0.02)
    m.rod((0.45, -0.55, H + 0.14), (0.45, -0.55, H + 0.5), 0.012, p["black"], 6)
    m.box((0.2, 0.08, 0.03), (0.45, -0.65, H + 0.41), p["hazard"], 0.004)
    m.box((0.9, 1.0, 0.1), (1.0, 0.82, H + 0.05), p["frame"], 0.02)  # pump house beside the hatch
    for k in range(6):
        m.box((0.03, 0.9, 0.12), (0.65 + k * 0.13, 0.82, H + 0.16), p["white"], 0.004)
    m.rivets((-1.45, -1.62, H + 0.21), (1.45, -1.62, H + 0.21), 13, (0, 0, 1), p["steel"], r=0.016)
    x, y, z = HATCH
    m.box((1.5, 1.2, 0.12), (x, y, z - 0.02), p["frame"], 0.03)
    m.box((1.1, 0.95, 0.04), (x, y, z + 0.03), mat("cb_shaft", (0.04, 0.04, 0.05), 0.4, 0.6), 0.005)
    m.box((1.2, 0.07, 0.08), (x, y + 0.5, z + 0.05), p["hazard"], 0.01)
    m.box((0.08, 1.0, 0.05), (x + 0.75, y, z + 0.05), p["steel"], 0.01)  # cover rail
    m.status_lights([(1.4, -S / 2 - 0.03, 0.5)], r=0.04)
    # the occluder: the front lip of the opening
    lip = m.empty("lip")
    with m.under(lip):
        m.box((1.5, 0.14, 0.13), (x, y - 0.53, z), p["frame"], 0.03)
    m.groups["lip"] = lip
    # the hatch cover, rolling open east
    grp = m.empty("cover")
    m.groups["cover"] = [m.empty(f"cover-{f}", grp) for f in range(HATCH_FRAMES)]
    for f, g in enumerate(m.groups["cover"]):
        t = 0.5 - 0.5 * math.cos(math.pi * f / (HATCH_FRAMES - 1))
        with m.under(g):
            dx = t * 1.0
            m.box((1.12, 0.98, 0.06), (x + dx, y, z + 0.1), p["paint"], 0.02)
            m.box((1.14, 0.1, 0.07), (x + dx, y - 0.4, z + 0.12), p["frame"], 0.01)
            m.box((1.14, 0.1, 0.07), (x + dx, y + 0.4, z + 0.12), p["frame"], 0.01)
            m.cyl(0.06, 1.0, (x + dx + 0.55, y, z + 0.12), p["dark_steel"], axis="y", vertices=12)
            m.sphere(0.035, (x + dx - 0.45, y - 0.4, z + 0.18), lamp_material())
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
