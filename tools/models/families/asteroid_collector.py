"""Asteroid collector (3x3, 4 directions, no tiers), after the base game's: a
hunched armoured head on the platform edge. A white cowl steps down to every
side; at the front it opens on a dark toothed mouth, where the arm comes out,
between two round eye drums ringed in amber; blue coolant domes sit at the
back, ribbed hoses run along the flanks, a small sensor dish turns on top.
Under the overhang, a keel truss with a chute and a beacon, seen against
space.

The arm (drawn by the game between the hatch and the top body) is a chain of
vertebra links ending in a claw head that opens to catch asteroids.

Parts (FAMILY["render"], families/boiler.py render_parts), model north = the
arm reaches north:
  top-<d>     the body above the arm (colour), per direction
  shadow-<d>  its shadow
  dish-<d>    the sensor dish, FRAMES frames (colour)
  middle      the arm hatch, 4 directions (below_arm_pictures)
  bottom      the keel under the overhang, 4 directions (below_ground_pictures)
  lamp        the status lamp, white, 4 directions (the game tints it)
  head        the claw head: 32 directions x 5 opening states (closed to open)
  head_top    the head's top cover, drawn over a held asteroid
  link        an arm vertebra, 64 directions
"""

import math
import random

from families import boiler
from families import cargo_bay

DIRECTIONS = ("north", "east", "south", "west")
FRAMES = 16
HEAD_DIRS = 32
OPENINGS = 5
LINK_DIRS = 64
ARM_Z = 0.3  # height of the arm over the deck plane


def mat(name, color, metallic, roughness, **kw):
    return boiler.kit().H["material"](name, color, metallic, roughness, **kw)


def build_body(m):
    p = m.p
    g = m.groups
    white, blue, copper = cargo_bay.white_hull(), cargo_bay.space_blue(), p["copper"]
    # chassis: low side sleds reaching over space
    m.box((2.7, 2.0, 0.12), (0, -0.4, 0.06), p["dark_steel"], 0.04)
    for sx in (-1, 1):
        m.box((0.3, 2.44, 0.18), (sx * 1.17, 0, 0.12), p["frame"], 0.05)
        m.box((0.2, 0.5, 0.05), (sx * 1.13, 0.9, 0.21), p["hazard"], 0.01)
        m.box((0.2, 1.1, 0.05), (sx * 1.13, -0.45, 0.21), p["paint"], 0.015)
        m.rivets((sx * 1.32, -1.1, 0.13), (sx * 1.32, 1.1, 0.13), 9, (sx, 0, 0), p["steel"], r=0.018)
    m.box((2.1, 1.0, 0.1), (0, 0.9, 0.07), p["frame"], 0.02)
    # the cowl: three stepped plates, the front one a brow over the mouth
    m.box((2.0, 1.45, 0.34), (0, -0.25, 0.28), p["frame"], 0.1, taper=0.92)
    m.box((1.5, 1.1, 0.28), (0, -0.12, 0.5), white, 0.12, taper=0.86)
    m.box((1.12, 0.95, 0.22), (0, -0.1, 0.7), white, 0.1, taper=0.84)
    m.box((0.46, 0.76, 0.04), (0, -0.1, 0.82), p["paint"], 0.015)  # Duo pair along the spine
    m.box((0.09, 0.76, 0.045), (0.31, -0.1, 0.82), blue, 0.01)
    m.box((1.34, 0.42, 0.16), (0, 0.5, 0.64), white, 0.06, rotation=(-0.42, 0, 0))  # brow
    m.box((1.1, 0.08, 0.05), (0, 0.66, 0.6), p["hazard"], 0.01, rotation=(-0.42, 0, 0))
    # the mouth: dark throat, jaw cheeks, grinding teeth, chunks inside
    m.box((1.15, 0.9, 0.06), (0, 0.72, 0.15), p["black"], 0.01)
    m.box((1.1, 0.05, 0.36), (0, 0.42, 0.34), p["black"], 0.0)
    for sx in (-1, 1):
        m.box((0.16, 0.72, 0.26), (sx * 0.64, 0.7, 0.25), white, 0.05)
        for k in range(4):
            m.cone(0.055, 0.0, 0.16, (sx * 0.52, 0.52 + k * 0.14, 0.32), p["steel"],
                   rotation=(0, -sx * math.pi / 2, 0), vertices=8)
    rock = mat("ac_rock", (0.28, 0.25, 0.23), 0.1, 0.85, noise=0.5)
    ice = mat("ac_ice", (0.55, 0.7, 0.8), 0.0, 0.2)
    for x, y, r, mm in ((-0.3, 0.62, 0.11, rock), (0.28, 0.66, 0.1, ice), (0.05, 0.56, 0.12, rock), (-0.32, 0.95, 0.07, ice)):
        m.sphere(r, (x, y, 0.22), mm, scale=(1.2, 0.9, 0.8))
    # eye drums either side of the brow
    for sx in (-1, 1):
        x = sx * 0.82
        m.cyl(0.235, 0.62, (x, 0.42, 0.33), p["frame"], axis="y", vertices=36)
        m.cyl(0.25, 0.12, (x, 0.3, 0.33), white, axis="y", vertices=36)
        m.cyl(0.25, 0.09, (x, 0.68, 0.33), p["paint"], axis="y", vertices=36)
        m.cyl(0.17, 0.05, (x, 0.74, 0.33), p["black"], axis="y", vertices=32)
        m.sphere(0.12, (x, 0.75, 0.33), p["glass"], scale=(1, 0.5, 1))
        # vents and a hose on each flank
        for k in range(4):
            m.box((0.05, 0.1, 0.18), (sx * 0.97, -0.95 + k * 0.2, 0.34), p["dark_steel"], 0.01)
        cargo_bay.hose(m, [(sx * 0.62, -0.78, 0.44), (sx * 0.9, -0.62, 0.42), (sx * 0.94, -0.25, 0.4), (sx * 0.84, 0.1, 0.36)],
                       0.075, copper)
    # coolant domes at the back
    for x in (-0.42, 0.0, 0.42):
        m.cyl(0.2, 0.2, (x, -0.84, 0.32), p["dark_steel"], vertices=28)
        m.sphere(0.2, (x, -0.84, 0.4), blue, scale=(1, 1, 0.8))
        m.torus(0.2, 0.022, (x, -0.84, 0.4), p["steel"])
    y_back = -1.22
    m.box((1.3, 0.05, 0.12), (0, y_back, 0.24), p["paint"], 0.02)
    # the sensor dish on the spine (an animated part)
    mx, my = -0.3, -0.3
    m.cyl(0.07, 0.1, (mx, my, 0.84), p["dark_steel"], vertices=16)
    dish = m.spin("dish", FRAMES, location=(mx, my, 0.89))
    with m.under(dish):
        m.cone(0.17, 0.05, 0.07, (0, 0.03, 0.05), white, rotation=(math.radians(-60), 0, 0), vertices=24)
        m.rod((0, 0.0, 0.05), (0, 0.12, 0.11), 0.012, p["steel"], 6)
        m.sphere(0.025, (0, 0.12, 0.11), p["paint"])
    # status lamp (white: the game tints it green, orange or red)
    lamp_mat = mat("ac_lamp", (0.25, 0.25, 0.25), 0.0, 0.3, glow=(1.0, 1.0, 1.0), cold=(0.28, 0.28, 0.26))
    lx, ly, lz = 0.6, -0.5, 0.66
    m.cyl(0.08, 0.05, (lx, ly, lz - 0.03), p["dark_steel"], vertices=16)
    g["lamp"] = [m.sphere(0.055, (lx, ly, lz), lamp_mat)]

    # the arm hatch on the front face (drawn below the arm)
    g["hatch"] = m.empty("hatch")
    with m.under(g["hatch"]):
        # a low jaw: the arm lies on it, its roof is the brow
        y = 1.22
        m.box((1.1, 0.2, 0.16), (0, y - 0.05, 0.1), p["frame"], 0.04)
        m.box((0.8, 0.22, 0.04), (0, y - 0.08, 0.18), p["hazard"], 0.01)
        for sx in (-1, 1):
            m.cyl(0.05, 0.12, (sx * 0.34, y - 0.04, 0.2), p["steel"], vertices=12)  # guide rollers
        m.rivets((-0.48, y + 0.055, 0.1), (0.48, y + 0.055, 0.1), 7, (0, 1, 0), p["steel"], r=0.015)

    # keel under the overhang, seen against space (drawn below the ground)
    g["under"] = m.empty("under")
    with m.under(g["under"]):
        m.box((2.3, 1.0, 0.08), (0, 0.95, -0.05), p["dark_steel"], 0.02)
        m.box((1.2, 0.6, 0.38), (0, 1.0, -0.28), p["frame"], 0.04, taper=1.4)
        m.cone(0.32, 0.12, 0.35, (0, 1.0, -0.62), p["paint_dark"], vertices=24)  # chute
        for sx in (-1, 1):
            m.rod((sx * 1.1, 0.5, -0.06), (sx * 0.5, 1.2, -0.45), 0.035, p["steel"])
            m.rod((sx * 1.1, 1.4, -0.06), (sx * 0.5, 0.75, -0.45), 0.035, p["steel"])
            m.box((0.18, 0.9, 0.16), (sx * 1.21, 0.95, -0.1), p["frame"], 0.02)
        m.sphere(0.06, (0.4, 1.45, -0.22), mat("ac_beacon", (0.6, 0.1, 0.05), 0.0, 0.3))


def build_head(m):
    """The claw head at the origin, pointing north; m.groups head parts."""
    from mathutils import Vector
    p = m.p
    g = m.groups
    g["head"] = m.empty("head_root")
    with m.under(g["head"]):
        g["head_low"] = m.empty("head_low")
        with m.under(g["head_low"]):
            z = ARM_Z
            m.box((0.34, 0.5, 0.2), (0, -0.05, z), p["frame"], 0.05)
            m.cyl(0.13, 0.4, (0, -0.05, z - 0.02), p["dark_steel"], axis="y", vertices=20)
            m.cyl(0.08, 0.14, (0, -0.32, z), p["steel"], axis="y", vertices=16)  # link socket
            m.box((0.5, 0.12, 0.12), (0, 0.22, z), p["dark_steel"], 0.03)  # finger knuckle bar
        g["head_top"] = m.empty("head_top")
        with m.under(g["head_top"]):
            z = ARM_Z + 0.12
            m.box((0.3, 0.44, 0.06), (0, -0.04, z), p["paint"], 0.02)
            m.box((0.08, 0.5, 0.05), (0, 0.02, z + 0.04), p["trim"], 0.01)
            m.cone(0.07, 0.0, 0.3, (0, 0.33, z - 0.02), p["steel"], rotation=(math.radians(-90), 0, 0), vertices=8)
            m.sphere(0.035, (0.09, -0.2, z + 0.04), p["light"])
        g["fingers"] = []
        for f in range(OPENINGS):
            grp = m.empty(f"fingers-{f}")
            g["fingers"].append(grp)
            spread = math.radians(6 + 52 * f / (OPENINGS - 1))
            with m.under(grp):
                for sx in (-1, 1):
                    hinge = (sx * 0.2, 0.24, ARM_Z)
                    a = sx * spread  # leaning outward
                    d1 = (math.sin(a), math.cos(a))
                    p1 = (hinge[0] + 0.3 * d1[0], hinge[1] + 0.3 * d1[1], ARM_Z)
                    b = a - sx * math.radians(70 - 25 * f / (OPENINGS - 1))  # tip curling in
                    d2 = (math.sin(b), math.cos(b))
                    p2 = (p1[0] + 0.24 * d2[0], p1[1] + 0.24 * d2[1], ARM_Z)
                    m.rod(hinge, p1, 0.05, p["frame"], 10)
                    m.rod(p1, p2, 0.04, p["steel"], 10)
                    m.sphere(0.06, hinge, p["dark_steel"])
                    m.sphere(0.05, p1, p["dark_steel"])
                    tip = Vector((d2[0], d2[1], 0))
                    m.cone(0.045, 0.0, 0.12, tuple(Vector(p2) + tip * 0.05), p["trim"],
                           rotation=tip.to_track_quat("Z", "Y").to_euler(), vertices=8)
                # middle finger, under the head (a third grip point)
                k = 0.22 + 0.08 * f / (OPENINGS - 1)
                m.rod((0, 0.24, ARM_Z - 0.1), (0, 0.24 + k, ARM_Z - 0.16), 0.04, p["frame"], 10)
                m.cone(0.04, 0.0, 0.1, (0, 0.24 + k + 0.04, ARM_Z - 0.17), p["trim"],
                       rotation=(math.radians(-90), 0, 0), vertices=8)
    g["link"] = m.empty("link_root")
    with m.under(g["link"]):
        z = ARM_Z
        m.box((0.22, 0.34, 0.15), (0, 0, z), p["paint"], 0.04)
        m.box((0.12, 0.5, 0.08), (0, 0.02, z - 0.02), p["frame"], 0.02)  # spine reaching the next link
        m.cyl(0.1, 0.27, (0, 0.2, z), p["dark_steel"], axis="x", vertices=16)  # joint pin
        m.box((0.26, 0.06, 0.06), (0, -0.13, z + 0.06), p["frame"], 0.01)
        m.rod((0.08, -0.2, z + 0.07), (0.08, 0.2, z + 0.07), 0.016, p["rubber"], 6)


def build(m):
    m.groups = {}
    build_body(m)
    build_head(m)
    # the head is drawn 1.5 times its modelled size, centred on the arm height
    m.groups["head"].scale = (1.5, 1.5, 1.5)
    m.groups["head"].location = (0, 0, -0.5 * ARM_Z)
    hidden = [o for name in ("head", "link", "under") for o in boiler.objects(m.groups[name])]
    for obj in hidden:
        obj.hide_render = True  # not in the icon (the parts' renders show them)


def render(stage, m):
    k = boiler.kit()
    g = m.groups
    every = stage.meshes()
    head_all = set(boiler.objects(g["head"])) | set(boiler.objects(g["link"]))
    hatch = boiler.objects(g["hatch"])
    under = boiler.objects(g["under"])
    dish = set(k.descendants(m.anims["dish"]["group"]))
    lamp = set(g["lamp"])
    top = [o for o in every if o not in head_all and o not in dish and o not in set(hatch) | set(under) | lamp]
    lamp_holder = top + hatch

    def turn(index):
        boiler.turn(stage, index)
        g["head"].rotation_euler = (0, 0, 0)
        g["link"].rotation_euler = (0, 0, 0)

    parts = []
    for index, d in enumerate(DIRECTIONS):
        def pose(v, index=index):
            turn(index)
        parts.append({"name": f"top-{d}", "pose": pose, "passes": ["color"],
                      "visible": lambda v: top + list(lamp)})
        parts.append({"name": f"shadow-{d}", "pose": pose, "passes": ["shadow"],
                      "visible": lambda v: top + hatch + list(dish) + list(lamp)})

        def pose_dish(f, index=index):
            turn(index)
            m.anims["dish"]["set"](f)
        parts.append({"name": f"dish-{d}", "views": list(range(FRAMES)), "pose": pose_dish, "passes": ["color"],
                      "visible": lambda f: list(dish), "holdout": lambda f: top})
    every_dir = list(range(4))
    parts.append({"name": "middle", "views": every_dir, "pose": turn, "passes": ["color"],
                  "visible": lambda v: hatch, "holdout": lambda v: top, "line_length": 4})
    parts.append({"name": "bottom", "views": every_dir, "pose": turn, "passes": ["color"],
                  "visible": lambda v: under, "holdout": lambda v: top + hatch, "line_length": 4})
    parts.append({"name": "lamp", "views": every_dir, "pose": turn, "passes": ["glow"],
                  "visible": lambda v: list(lamp), "holdout": lambda v: lamp_holder, "line_length": 4})

    # the arm, at the origin, model unturned
    fingers = g["fingers"]
    low = boiler.objects(g["head_low"])
    cover = boiler.objects(g["head_top"])
    head_views = [(i, f) for i in range(HEAD_DIRS) for f in range(OPENINGS)]

    def pose_head(v):
        turn(0)
        g["head"].rotation_euler = (0, 0, -2 * math.pi * v[0] / HEAD_DIRS)
    parts.append({"name": "head", "views": head_views, "pose": pose_head, "passes": ["color"],
                  "visible": lambda v: low + boiler.objects(fingers[v[1]]), "line_length": OPENINGS})
    parts.append({"name": "head_top", "views": head_views, "pose": pose_head, "passes": ["color"],
                  "visible": lambda v: cover, "line_length": OPENINGS})

    def pose_link(i):
        turn(0)
        g["link"].rotation_euler = (0, 0, -2 * math.pi * i / LINK_DIRS)
    parts.append({"name": "link", "views": list(range(LINK_DIRS)), "pose": pose_link, "passes": ["color"],
                  "visible": lambda i: boiler.objects(g["link"]), "line_length": 16})
    meta = boiler.render_parts(stage, parts)
    turn(0)
    return meta


FAMILY = {"key": "asteroid-collector", "build": build, "render": render, "tiers": [1],
          "icon_view": (150, 45)}  # the mouth toward the viewer
