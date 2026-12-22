"""Space platform hub (8x8, no tiers), and the cargo station shared with the
cargo landing pad (cargo_landing_pad.py): `station(m, kind)`.

After the base game's: a great white dome (the receiving silo, north-east,
where the pods land), banded amber and blue, whose two halves telescope into
its collar; a big dish beside it, blocky towers at the north-west and consoles
round the south, tied together by ribbed hoses. The hub adds the amber sending
pit (south-west, where pods rise) and a command bridge with lit windows
(blinking: the cockpit animation); the pad has a concrete deck, a ventilation
fan turning in place of the pit and a drone door on its roof block.

Parts (FAMILY["render"]):
  floor            the deck plate (lower-object-above-shadow)
  body, shadow     the station
  upper-lip        front lip of the receiving silo (occluder over landing pods)
  upper-doors      its doors, HATCH_FRAMES frames (colour, glow) + upper-doors-shadow
  lower-lip        front lip of the sending pit (hub)
  lower-doors      its doors (hub)
  cockpit          the bridge windows, COCKPIT frames (glow; hub)
  fan              the fan, FAN frames (colour; pad)
  drone-door       the drone door opening, DRONE frames (colour; pad)
The connection pieces are the cargo bay's (cargo_bay.py).
"""

import math
import random

from families import boiler
from families import cargo_bay

HATCH_FRAMES = 20
COCKPIT = 9
FAN = 32
FAN_BLADES = 8
DRONE = 7
UPPER = (1.4, 1.35, 0.5, 1.55)  # receiving silo: x, y, rim height, radius
LOWER = (-1.6, -1.4, 0.3, 1.15)  # sending pit (hub)
DRONE_AT = (-2.1, 1.9, 0.9)  # drone door (pad): screen (-2.1, -2.8)


def mat(name, color, metallic, roughness, **kw):
    return cargo_bay.mat(name, color, metallic, roughness, **kw)


def silo(m, x, y, z, r):
    """The raised receiving collar: a ribbed drum up to the rim height."""
    p = m.p
    m.cyl(r + 0.3, z - 0.1, (x, y, (z - 0.1) / 2), p["frame"], vertices=64)
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        m.box((0.08, 0.12, z - 0.2), (x + (r + 0.31) * math.cos(a), y + (r + 0.31) * math.sin(a), (z - 0.2) / 2 + 0.05),
              p["dark_steel"], 0.01, rotation=(0, 0, a))
    m.cyl(r + 0.33, 0.08, (x, y, z * 0.55), p["paint"], vertices=64)
    m.cyl(r + 0.32, 0.06, (x, y, z - 0.08), p["dark_steel"], vertices=64)
    return cargo_bay.round_opening(m, x, y, z, r, z - 0.1, p["paint"])


DOME = 1.0  # height of the closed dome over its collar


def half_dome(m, x, y, z, r, s, open_, e0, e1, h, material):
    """The band e0..e1 (elevations) of the dome's half on side s (-1 west, 1
    east), telescoped into the collar by open_ (0 closed, 1 open)."""
    import bmesh
    import bpy
    n, rows = 28, 8
    mesh = bpy.data.meshes.new("half_dome")
    bm = bmesh.new()
    grid = []
    for i in range(rows + 1):
        e = e0 + (e1 - e0) * i / rows
        row = []
        for k in range(n + 1):
            a = -math.pi / 2 + math.pi * k / n
            px, py = r * math.cos(e) * math.cos(a), r * math.cos(e) * math.sin(a)
            edge = math.sqrt(max(0.0, r * r - py * py)) * 0.94 * open_  # the collar side it folds against
            px = max(px, 0.012) if open_ < 0.02 else edge + (px * (1 - 0.94 * open_))
            row.append(bm.verts.new((s * px, py, h * math.sin(e) * (1 - 0.8 * open_))))
        grid.append(row)
    for lower, upper in zip(grid, grid[1:]):
        for k in range(n):
            bm.faces.new((lower[k], lower[k + 1], upper[k + 1], upper[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.z for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("half_dome", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (x, y, z)
    return boiler.kit().H["finish"](obj, material, 0, smooth=True)


def dome_doors(m, name, x, y, z, r, frames):
    """The receiving silo's doors: a dome in two halves (frame 0 closed)."""
    p = m.p
    white, blue = cargo_bay.white_hull(), cargo_bay.space_blue()
    grp = m.empty(name)
    groups = [m.empty(f"{name}-{f}", grp) for f in range(frames)]
    for f, g in enumerate(groups):
        t = 0.5 - 0.5 * math.cos(math.pi * f / (frames - 1))
        with m.under(g):
            for s in (-1, 1):
                for e0, e1, material in ((0.0, 0.2, white), (0.2, 0.36, p["paint"]), (0.36, 0.44, blue),
                                         (0.44, 1.38, white), (1.38, math.pi / 2, p["dark_steel"])):
                    half_dome(m, x, y, z, r, s, t, e0, e1, DOME, material)
                if t < 0.02:  # panel seams, and the split between the halves
                    for a in (-1.2, -0.6, 0.0, 0.6, 1.2):
                        m.pipe_path([(x + s * r * math.cos(e) * math.cos(a), y + r * math.cos(e) * math.sin(a),
                                      z + DOME * math.sin(e)) for e in [0.05 + 0.19 * k for k in range(8)]], 0.012, p["frame"])
            if t < 0.02:
                m.pipe_path([(x, y + r * math.cos(e), z + DOME * math.sin(e) + 0.005)
                             for e in [0.05 + math.pi * k / 18 for k in range(18)]], 0.03, p["dark_steel"])
    return groups


def pit_doors(m, name, x, y, z, r, frames):
    return cargo_bay.sliding_doors(m, name, x, y, z, r, frames)


def block(m, x, y, w, d, h, material, top=None):
    """A machine block with a dark foot and roof edge."""
    p = m.p
    m.box((w + 0.06, d + 0.06, 0.12), (x, y, 0.18), p["dark_steel"], 0.02)
    m.box((w, d, h - 0.12), (x, y, 0.12 + (h - 0.12) / 2), material, 0.06)
    m.box((w - 0.16, d - 0.16, 0.05), (x, y, h + 0.01), top or p["dark_steel"], 0.02)


def station(m, kind):
    p = m.p
    g = m.groups = {}
    hub = kind == "hub"
    g["floor"] = m.empty("floor")
    deck = p["dark_steel"] if hub else p["concrete"]
    with m.under(g["floor"]):
        m.box((7.5, 7.5, 0.08), (0, 0, 0.04), deck, 0.03)
        for k in range(-3, 4):  # deck seams
            m.box((7.4, 0.02, 0.01), (0, k, 0.085), p["black"], 0.002)
    m.box((7.3, 7.3, 0.08), (0, 0, 0.1), p["frame"], 0.03)

    white, blue, copper = cargo_bay.white_hull(), cargo_bay.space_blue(), p["copper"]
    lamp = cargo_bay.lamp_material()
    window = mat("hub_window", (0.08, 0.12, 0.16), 0.3, 0.1)
    # receiving silo under its dome
    ux, uy, uz, ur = UPPER
    g["upper-lip"] = silo(m, ux, uy, uz, ur)
    g["upper-doors"] = dome_doors(m, "upper", ux, uy, uz + 0.05, ur, HATCH_FRAMES)
    if hub:  # sending pit
        lx, ly, lz, lr = LOWER
        m.cyl(lr + 0.32, lz, (lx, ly, lz / 2), p["frame"], vertices=64)
        for k in range(12):
            a = 2 * math.pi * k / 12
            m.box((0.12, 0.3, 0.1), (lx + (lr + 0.27) * math.cos(a), ly + (lr + 0.27) * math.sin(a), lz), white, 0.02,
                  rotation=(0, 0, a))
        g["lower-lip"] = cargo_bay.round_opening(m, lx, ly, lz, lr, 0.9, p["paint"])
        g["lower-doors"] = pit_doors(m, "lower", lx, ly, lz + 0.03, lr, HATCH_FRAMES)
    # north-west block: command bridge (hub) or drone hangar (pad)
    bx, by = -2.35, 1.95
    if hub:
        block(m, bx, by, 2.1, 1.9, 0.95, white, blue)
        m.box((2.12, 0.05, 0.16), (bx, by - 0.94, 0.68), blue, 0.01)
        m.box((2.12, 0.05, 0.07), (bx, by - 0.945, 0.54), p["paint"], 0.01)
        block_y = by - 0.4  # the bridge cabin, forward on the block so its roof stays in the box
        m.box((1.6, 0.95, 0.6), (bx, block_y, 1.25), white, 0.1)
        m.box((1.45, 0.8, 0.06), (bx, block_y, 1.56), blue, 0.03)
        m.box((1.4, 0.05, 0.22), (bx, block_y - 0.47, 1.3), window, 0.01)
        m.box((0.05, 0.7, 0.2), (bx + 0.79, block_y, 1.3), window, 0.01)
        for k in range(5):
            m.box((0.28, 0.05, 0.2), (bx - 0.8 + k * 0.4, by - 0.955, 0.33), window, 0.01)
        m.cyl(0.03, 0.6, (bx - 0.5, block_y, 1.85), p["steel"], vertices=8)
        m.sphere(0.045, (bx - 0.5, block_y, 2.16), lamp)
        m.anim("cockpit", "glow", COCKPIT)
        groups = m.frame_groups("cockpit")
        lit = boiler.kit().emitter("hub_lit", (0.55, 0.85, 1.0), 2.5)
        warm = boiler.kit().emitter("hub_warm", (1.0, 0.7, 0.35), 2.0)
        for f, grp in enumerate(groups):
            rnd = random.Random(f * 3 + 1)
            with m.under(grp):
                for k in range(6):
                    if rnd.random() < 0.75:
                        m.box((0.18, 0.02, 0.15), (bx - 0.56 + k * 0.225, block_y - 0.505, 1.3), lit, 0)
                for k in range(5):
                    if rnd.random() < 0.6:
                        m.box((0.24, 0.02, 0.15), (bx - 0.8 + k * 0.4, by - 0.99, 0.33), warm, 0)
                for k in range(3):
                    if rnd.random() < 0.7:
                        m.box((0.02, 0.18, 0.14), (bx + 0.825, block_y - 0.22 + k * 0.22, 1.3), lit, 0)
        g["cockpit"] = groups
    else:
        block(m, bx, by, 2.1, 1.9, 0.9, p["frame"], p["dark_steel"])
        for k in range(8):
            m.box((0.12, 0.05, 0.5), (bx - 0.88 + k * 0.25, by - 0.95, 0.5), p["paint"], 0.015)
        dx, dy, dz = DRONE_AT
        m.box((0.75, 0.6, 0.06), (dx, dy, dz + 0.02), p["dark_steel"], 0.01)
        m.box((0.6, 0.45, 0.03), (dx, dy, dz + 0.04), mat("cb_shaft", (0.04, 0.04, 0.05), 0.4, 0.6), 0.004)
        m.box((0.75, 0.06, 0.06), (dx, dy - 0.3, dz + 0.06), p["hazard"], 0.01)
        grp = m.empty("drone")
        g["drone-door"] = [m.empty(f"drone-{f}", grp) for f in range(DRONE)]
        for f, d in enumerate(g["drone-door"]):
            t = f / (DRONE - 1)
            with m.under(d):
                for s in (-1, 1):
                    m.box((0.3 * (1 - t) + 0.02, 0.46, 0.04), (dx + s * (0.3 - 0.15 * (1 - t)), dy, dz + 0.08),
                          p["paint"], 0.008)
        for k in range(4):  # lying bottles beside the door
            m.cyl(0.13, 0.7, (-3.15, 1.35 + k * 0.32, 1.02), copper if k % 2 else white, axis="x", vertices=24)

    # the big dish, beside the dome
    ex, ey = 2.75, -1.05
    m.cyl(0.42, 0.35, (ex, ey, 0.28), white, vertices=36)
    m.cyl(0.44, 0.08, (ex, ey, 0.4), p["paint"], vertices=36)
    m.cyl(0.12, 0.5, (ex, ey, 0.65), p["steel"], vertices=20)
    tilt = (math.radians(38), math.radians(-14), 0)
    root = m.empty("dish", location=(ex - 0.02, ey - 0.12, 1.0))
    root.rotation_euler = tilt
    with m.under(root):
        profile = [(0.12, 0.0), (0.4, 0.05), (0.66, 0.15), (0.88, 0.3), (0.9, 0.33), (0.84, 0.31), (0.62, 0.19),
                   (0.38, 0.09), (0.02, 0.05)]
        m.lathe(profile, (0, 0, 0), white, n=48)
        m.torus(0.89, 0.028, (0, 0, 0.32), p["frame"])
        for k in range(3):
            a = math.pi / 2 + 2 * math.pi * k / 3
            m.rod((0.7 * math.cos(a), 0.7 * math.sin(a), 0.22), (0, 0, 0.72), 0.018, p["steel"], 8)
        m.cyl(0.07, 0.12, (0, 0, 0.72), p["dark_steel"], vertices=16)

    # the south: consoles of different sizes, tied by hoses
    hull = white if hub else p["frame"]
    block(m, 0.55, -2.75, 1.5, 1.3, 0.62, hull, p["dark_steel"])
    m.box((0.9, 0.05, 0.24), (0.55, -3.41, 0.42), window, 0.01)
    for k in range(5):
        m.box((0.2, 0.9, 0.05), (0.05 + k * 0.25, -2.7, 0.67), p["steel"] if k % 2 else p["frame"], 0.01)
    block(m, 2.45, -2.75, 1.9, 1.3, 0.5, blue if hub else p["paint"], hull)
    m.box((1.5, 0.05, 0.16), (2.45, -3.41, 0.32), p["paint"] if hub else p["dark_steel"], 0.01)
    m.cyl(0.36, 0.3, (2.05, -2.7, 0.65), p["frame"], vertices=36)
    m.sphere(0.34, (2.05, -2.7, 0.8), hull, scale=(1, 1, 0.5))
    m.cyl(0.24, 0.8, (2.95, -2.7, 0.72), copper, axis="y", vertices=28)
    for sy in (-1, 1):
        m.cyl(0.26, 0.1, (2.95, -2.7 + sy * 0.36, 0.72), p["dark_steel"], axis="y", vertices=28)
    block(m, -2.9, -3.2, 1.1, 0.5, 0.42, p["paint"], p["dark_steel"])
    block(m, -1.3, -3.2, 1.3, 0.5, 0.36, hull, p["dark_steel"])
    m.box((1.2, 0.05, 0.1), (-1.3, -3.46, 0.24), p["hazard"], 0.01)
    hose = cargo_bay.hose
    hose(m, [(-0.3, -3.1, 0.4), (-0.35, -2.4, 0.5), (0.0, -1.7, 0.45), (0.5, -1.1, 0.4), (0.75, -0.75, 0.35)], 0.13, copper)
    hose(m, [(1.3, -2.3, 0.5), (1.5, -1.8, 0.65), (1.9, -1.5, 0.45), (2.4, -1.2, 0.35)], 0.1, copper)
    hose(m, [(-1.3, 1.6, 0.5), (-0.95, 1.75, 0.6), (-0.6, 1.6, 0.4)], 0.13, copper)
    hose(m, [(-3.3, 1.0, 0.4), (-3.45, 0.4, 0.45), (-3.3, -0.4, 0.4)], 0.1, copper)
    m.pipe_path([(-1.6, 0.8, 0.25), (-1.6, 0.35, 0.25), (-0.45, 0.35, 0.25)], 0.08, p["pipe"])
    m.pipe_path([(0.6, -1.95, 0.25), (0.1, -1.3, 0.25), (0.1, -0.5, 0.25)], 0.07, p["pipe"])
    for k in range(4):  # valve boxes along the east side
        m.box((0.36, 0.5, 0.26 + 0.1 * (k % 2)), (3.38, -0.1 + k * 0.62, 0.26), p["paint_dark"] if k % 2 else hull, 0.04)
    m.status_lights([(3.2, -3.42, 0.42), (2.95, -3.42, 0.42), (2.7, -3.42, 0.42)], r=0.04)
    for a in (0.5, 1.4, 2.4, 3.3, 5.0, 5.9):  # landing lights on the collar
        m.sphere(0.055, (ux + (ur + 0.27) * math.cos(a), uy + (ur + 0.27) * math.sin(a), uz - 0.02), lamp)

    if not hub:  # the fan, turning in the deck
        fx, fy = LOWER[0], LOWER[1]
        m.cyl(1.2, 0.3, (fx, fy, 0.24), p["frame"], vertices=56)
        m.ring(1.2, 1.0, 0.3, 0.48, (fx, fy, 0), p["paint"], n=56)
        m.cyl(1.0, 0.02, (fx, fy, 0.4), p["black"], vertices=48)
        fan = m.spin("fan", FAN, turns=1 / FAN_BLADES, location=(fx, fy, 0.44))
        with m.under(fan):
            m.cyl(0.2, 0.1, (0, 0, 0.02), p["dark_steel"], vertices=20)
            for k in range(FAN_BLADES):
                a = 2 * math.pi * k / FAN_BLADES
                m.box((0.8, 0.22, 0.015), (0.52 * math.cos(a), 0.52 * math.sin(a), 0), p["steel"], 0.004,
                      rotation=(0.35, 0, a))
        g["fan"] = fan
    # hide the extra frames in the icon
    for name in ("upper-doors", "lower-doors", "drone-door"):
        for grp in g.get(name, [])[1:]:
            for obj in boiler.objects(grp):
                obj.hide_render = True


def build(m):
    station(m, "hub")


def station_render(stage, m):
    every = stage.meshes()
    g = m.groups
    moving = set()
    for name in ("upper-doors", "lower-doors", "cockpit", "drone-door"):
        for grp in g.get(name, []):
            moving |= set(boiler.objects(grp))
    if "fan" in g:
        moving |= set(boiler.objects(g["fan"]))
    lips = set()
    for name in ("upper-lip", "lower-lip"):
        if name in g:
            lips |= set(boiler.objects(g[name]))
    floor = boiler.objects(g["floor"])
    body = [o for o in every if o not in moving and o not in lips and o not in set(floor)]
    first = [o for name in ("upper-doors", "lower-doors") if name in g for o in boiler.objects(g[name][0])]
    parts = [
        {"name": "floor", "visible": lambda v: floor, "passes": ["color"]},
        {"name": "body", "visible": lambda v: body},
        {"name": "shadow", "visible": lambda v: body + first, "passes": ["shadow"]},
    ]
    for name in ("upper", "lower"):
        if f"{name}-lip" not in g:
            continue
        doors = g[f"{name}-doors"]
        parts.append({"name": f"{name}-lip", "visible": lambda v, n=name: boiler.objects(g[f"{n}-lip"]),
                      "passes": ["color"]})
        parts.append({"name": f"{name}-doors", "views": list(range(HATCH_FRAMES)), "passes": ["color", "glow"],
                      "visible": lambda f, d=doors: boiler.objects(d[f]), "holdout": lambda f: body,
                      "line_length": 5})
    if "cockpit" in g:
        parts.append({"name": "cockpit", "views": list(range(COCKPIT)), "passes": ["glow"],
                      "visible": lambda f: boiler.objects(g["cockpit"][f]), "holdout": lambda f: body})
    if "fan" in g:
        fan = boiler.objects(g["fan"])
        parts.append({"name": "fan", "views": list(range(FAN)), "passes": ["color"],
                      "pose": lambda f: m.anims["fan"]["set"](f), "visible": lambda f: fan,
                      "holdout": lambda f: body})
    if "drone-door" in g:
        parts.append({"name": "drone-door", "views": list(range(DRONE)), "passes": ["color"],
                      "visible": lambda f: boiler.objects(g["drone-door"][f]), "holdout": lambda f: body,
                      "line_length": 4})
    return boiler.render_parts(stage, parts)


FAMILY = {"key": "space-platform-hub", "build": build, "render": station_render, "tiers": [1],
          "icon_view": (-20, 45)}
