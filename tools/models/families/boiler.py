"""Boiler (3x2, 4 directions), after the base game's: a short riveted firebox
with a grated fire door on the front, a thick water pipe coming out of each end
(blue band, bolted flange), and two upright steam drums side by side (the Duo
twins) joined by a manifold that feeds the steam outlet at the back. The
chimney stands on its own footing at the back left, the feed pump at the back
right. The body is short and low on purpose: in a column of boilers, each one
hides the bottom of the one above, and the water joint must stay in sight.

Tiers: 1 steel and amber; 2 bronze brackets, straps on the drums; 3 a sight
port and blue lamps on the firebox; 4 titanium armour on the ends and fins
on the chimney; 5 gold trim and violet conduits down the drums; 6 a cyan core
between the drums and cryonite crystals on the manifold.

This module also holds the part renderer shared by the power families
(accumulator, heat exchanger, heat pipe, nuclear reactor, solar panel, steam
engine, steam turbine): `render_parts`, a candidate for kit.py.
"""

import math
import random

DIRECTIONS = ("north", "east", "south", "west")
FIRE_FRAMES = 16


# ---------------------------------------------------------------- part renderer
# A family with its own render lists parts; each part is one sheet of frames
# (tools/models/families/art.py part_files). A part:
#   name     sheet name (file <key>-<tier>-<name>[-shadow|-glow].png)
#   views    list of view values, one frame each (default [None])
#   pose     function(view): poses the scene for that frame
#   visible  function(view) -> objects drawn
#   holdout  function(view) -> objects hiding what they cover (default none)
#   passes   ["color", "glow"] (default), ["shadow"], ["glow"]...
#   frame    optional fixed {"frame": [w, h], "shift": [x, y]}
#   samples  optional {pass: samples}
#   offset   optional function(view) -> (x, y) screen tiles: that frame is shot
#            around this point (variation sheets drawn at their own tile)
#   extra    copied to the part entry (Lua side)

def kit():
    from families import kit as k
    return k


def objects(*groups):
    """Meshes under the given groups (empties)."""
    k = kit()
    out = []
    for g in groups:
        out += k.descendants(g)
    return out


def turn(stage, index):
    """Rotates the model to direction `index` (0 north, clockwise)."""
    stage.root.rotation_euler = (0, 0, -index * math.pi / 2)


def screen(stage, point):
    """Screen point (tiles) of a model point, at the current pose."""
    import bpy
    from mathutils import Vector
    bpy.context.view_layer.update()
    x, y = kit().screen_point(stage.root.matrix_world @ Vector(point))
    return [round(x * 64) / 64, round(y * 64) / 64]


def bounds_of(objs, shadow=False):
    import bpy
    k = kit()
    bpy.context.view_layer.update()
    f = k.shadow_point if shadow else k.screen_point
    return k.extent(f(v) for v in k.vertices(objs))


def render_parts(stage, parts, meta=None):
    """Renders `parts` (see above); returns frames.json meta with "parts"."""
    k = kit()
    meta = meta if meta is not None else {}
    meta.setdefault("parts", {})
    for part in parts:
        name = part["name"]
        views = part.get("views") or [None]
        passes = part.get("passes", ["color", "glow"])
        pose = part.get("pose") or (lambda v: None)
        holdout = part.get("holdout") or (lambda v: [])
        shadow = passes == ["shadow"]
        frame = part.get("frame")
        if frame is None:
            bounds = None
            for v in views:
                pose(v)
                bounds = k.union(bounds, bounds_of(part["visible"](v), shadow))
            glowing = passes == ["glow"]
            margin = part.get("margin", k.MARGIN + 10 if shadow else (k.GLOW_MARGIN if glowing else k.MARGIN))
            frame = k.fit(bounds, margin)
        files = []
        for i, v in enumerate(views):
            pose(v)
            prefix = f"{name}-{i}"
            shot = frame
            if part.get("offset"):
                dx, dy = part["offset"](v)
                shot = {"frame": frame["frame"], "shift": [frame["shift"][0] + dx, frame["shift"][1] + dy]}
            for render_pass in passes:
                samples = part.get("samples", {}).get(render_pass)
                if samples is None and len(views) > 1:
                    samples = k.SAMPLES["anim-glow" if render_pass == "glow" else "anim-color"]
                stage.shoot(f"{prefix}-{render_pass}", shot, render_pass, part["visible"](v), holdout(v),
                            samples=samples)
            files.append(prefix)
        entry = {"files": files, "frame": frame["frame"], "shift": frame["shift"], "passes": passes,
                 "line_length": part.get("line_length", min(8, len(files)))}
        entry.update(part.get("extra", {}))
        meta["parts"][name] = entry
    return meta


def building_parts(stage, body, directions, extra=None, casting=None):
    """The usual parts of a building in `directions` (indices): body-<d>
    (colour, glow) of the objects body(), shadow-<d> of casting() (default
    body()); `extra(d, index)` returns more parts."""
    casting = casting or body
    parts = []
    for index in directions:
        d = DIRECTIONS[index]

        def pose(v, index=index):
            turn(stage, index)
        parts.append({"name": f"body-{d}", "pose": pose, "visible": lambda v: body()})
        parts.append({"name": f"shadow-{d}", "pose": pose, "visible": lambda v: casting(), "passes": ["shadow"]})
        for p in (extra(d, index) if extra else []):
            p.setdefault("pose", pose)
            parts.append(p)
    return parts


def hot_material(m):
    """Heat-carrying copper: glowing orange in the glow pass, brighter where the
    sun strikes, so that a hot tube stays round (an even glow drew it flat)."""
    materials = kit().H["MATERIALS"]
    if "pw_hot" in materials:
        return materials["pw_hot"]
    copper = (0.50, 0.23, 0.13)
    mat = kit().H["material"]("pw_hot", copper, 0.9, 0.36, noise=0.3, glow=(0.5, 0.1, 0.014), cold=copper, even=1.0)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    strength = next(n for n in nodes if n.type == "EMISSION" and n.inputs["Strength"].is_linked).inputs["Strength"]
    level = strength.links[0].from_socket
    geometry, facing = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVectorMath")
    facing.operation = "DOT_PRODUCT"
    facing.inputs[1].default_value = (-0.69, 0.25, 0.69)  # towards the sun (render.py)
    shade, lit = nodes.new("ShaderNodeMapRange"), nodes.new("ShaderNodeMath")
    shade.inputs[3].default_value, shade.inputs[4].default_value = 0.4, 1.5
    lit.operation = "MULTIPLY"
    links.new(geometry.outputs["Normal"], facing.inputs[0])
    links.new(facing.outputs["Value"], shade.inputs[0])
    links.new(level, lit.inputs[0])
    links.new(shade.outputs[0], lit.inputs[1])
    links.new(lit.outputs[0], strength)
    return mat


def flame(m, base, height, width, seed):
    """A tongue of fire: two stacked emitter cones, slightly leaning."""
    rnd = random.Random(seed)
    hot = kit().emitter("pw_flame", (1.0, 0.55, 0.15), 6.0)
    core = kit().emitter("pw_flame_core", (1.0, 0.85, 0.45), 9.0)
    x, y, z = base
    lean = rnd.uniform(-0.25, 0.25)
    m.cone(width, 0.0, height, (x, y, z + height / 2), hot, rotation=(0, lean, 0), vertices=10)
    m.cone(width * 0.5, 0.0, height * 0.6, (x, y - 0.01, z + height * 0.3), core, rotation=(0, lean, 0), vertices=8)


# ---------------------------------------------------------------- the boiler

def water_port(m, sx):
    """The water connection on the end `sx` (model (+-1, -0.5), facing +-x): a
    bare pipe thicker than the game's, a blue band and a bolted flange on the
    tile edge, where it meets the neighbour's (`fit_free`)."""
    from families import pipe
    p = m.p
    iron = kit().H["material"]("pipe_iron", (0.40, 0.41, 0.43), 0.9, 0.42, noise=0.4)  # as pipe.metal, tier 1
    blue = kit().H["material"]("boiler_water", (0.03, 0.22, 0.62), 0.2, 0.4, noise=0.08)
    r, z, fr, ft = pipe.R + 0.05, pipe.ZC + 0.05, pipe.FR + 0.05, 0.05
    port = m.empty(f"water-{sx}")
    with m.under(port):
        m.rod((sx * 0.7, -0.5, z), (sx * 1.5, -0.5, z), r, iron, vertices=40)
        m.cyl(fr, ft, (sx * (1.5 - ft / 2), -0.5, z), iron, axis="x", vertices=40, bevel=0.006)
        m.cyl(r + 0.022, 0.13, (sx * 1.33, -0.5, z), blue, axis="x", vertices=40)
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            m.cyl(0.02, 0.03, (sx * (1.49 - ft), -0.5 + math.cos(a) * (fr - 0.035), z + math.sin(a) * (fr - 0.035)),
                  p["dark_steel"], axis="x", vertices=6, bevel=0.003)
    for obj in objects(port):
        obj["fit_free"] = True
    m.box((0.34, 0.4, z - 0.05), (sx * 1.05, -0.5, (z - 0.05) / 2), p["dark_steel"], 0.02)  # sleeper
    m.pipe_path([(sx * 1.06, -0.5, z + 0.05), (sx * 1.06, 0.12, z + 0.05), (sx * 0.8, 0.12, z + 0.05)], 0.075, p["bronze"])


def build(m):
    p, t = m.p, m.tier
    m.plinth(2.9, 1.9)
    m.groups = {}
    # firebox: y from -0.85 (front) to 0.45, a group centred on it for the tier helpers
    box = m.empty("firebox", location=(0, -0.2, 0))
    FW, FD, FH = 1.66, 1.3, 0.86
    DW = 0.98  # fire door
    with m.under(box):
        fy = -FD / 2
        R = 0.26  # depth of the fire door recess
        m.box((FW, FD - R, FH - 0.14), (0, R / 2, 0.14 + (FH - 0.14) / 2), p["frame"], 0.04)
        cheek = (FW - DW) / 2
        for sx in (-1, 1):  # front cheeks either side of the door
            m.box((cheek, R + 0.02, FH - 0.14), (sx * (DW + cheek) / 2, fy + R / 2, 0.14 + (FH - 0.14) / 2), p["frame"], 0.03)
        m.box((DW, R + 0.02, FH - 0.64), (0, fy + R / 2, 0.64 + (FH - 0.64) / 2), p["frame"], 0.02)  # lintel
        m.box((DW, R + 0.02, 0.08), (0, fy + R / 2, 0.18), p["dark_steel"], 0.01)  # sill
        for sx in (-1, 1):  # painted end caps
            m.box((0.12, FD - 0.2, FH - 0.3), (sx * (FW / 2 + 0.05), 0, 0.14 + (FH - 0.3) / 2), p["paint"], 0.05)
        m.box((FW + 0.04, FD + 0.04, 0.07), (0, 0, FH), p["dark_steel"], 0.02)  # top plate
        m.box((0.6, 0.36, 0.03), (0.42, -0.36, FH + 0.04), p["frame"], 0.01)  # access hatch
        m.rivets((0.17, -0.5, FH + 0.055), (0.67, -0.5, FH + 0.055), 5, (0, 0, 1), p["steel"], r=0.02)
        # the fire: glowing back wall and coal bed in the recess, grate bars in front
        m.box((DW - 0.06, 0.03, 0.4), (0, fy + R - 0.01, 0.43), p["fire"], 0.01)
        m.box((DW - 0.08, R - 0.04, 0.06), (0, fy + R / 2, 0.24), p["fire"], 0.02)
        for k in range(5):
            m.box((0.025, 0.03, 0.4), (-0.4 + 0.2 * k, fy - 0.01, 0.43), p["dark_steel"], 0.005)
        m.box((DW + 0.02, 0.05, 0.05), (0, fy - 0.02, 0.645), p["paint"], 0.01)
        m.box((DW + 0.02, 0.05, 0.04), (0, fy - 0.02, 0.215), p["steel"], 0.01)
        # ash pan handle and hazard band
        m.box((0.5, 0.05, 0.05), (0, fy - 0.06, 0.2), p["hazard"], 0.01)
        # rivet rows on the front
        m.rivets((-FW / 2 + 0.1, fy - 0.005, 0.74), (FW / 2 - 0.1, fy - 0.005, 0.74), 9, (0, -1, 0), p["steel"])
        m.status_lights([(0.61, fy - 0.01, 0.56), (-0.61, fy - 0.01, 0.56), (0.73, fy - 0.01, 0.56)])
        m.sight_port((-0.66, fy - 0.01, 0.36), r=0.08)
        m.corner_brackets(FW, FD, 0.15, FH)
        m.straps(FW, FD, (0.3,))
        if t >= 4:
            for sx in (-1, 1):
                m.armour(0.5, 0.3, (sx * (FW / 2 + 0.11), 0.3, 0.45), facing=(sx, 0, 0))
        m.gold_trim(FW, FD, FH - 0.04)
        # the flames, seen through the grate
        m.anim("fire", "glow", FIRE_FRAMES, location=(0, -0.2, 0))
        groups = m.frame_groups("fire")
        for f, g in enumerate(groups):
            with m.under(g):
                rnd = random.Random(100 + f)
                for k in range(6):
                    x = -0.375 + 0.15 * k + rnd.uniform(-0.03, 0.03)
                    phase = math.sin(2 * math.pi * (f / FIRE_FRAMES) * 2 + k * 1.7)
                    flame(m, (x, fy + 0.14, 0.26), 0.24 + 0.08 * phase + rnd.uniform(0, 0.06), 0.075, f * 11 + k)
    m.groups["fire"] = groups

    for sx in (-1, 1):
        water_port(m, sx)

    # twin steam drums
    DX, DY, DR = 0.42, 0.12, 0.29
    DZ0, DZ1 = FH, FH + 0.3
    for sx in (-1, 1):
        x, y = sx * DX, DY
        m.cyl(DR, DZ1 - DZ0, (x, y, (DZ0 + DZ1) / 2), p["paint"], vertices=40)
        m.sphere(DR, (x, y, DZ1), p["frame"], scale=(1, 1, 0.42))
        m.cyl(DR + 0.03, 0.06, (x, y, DZ0 + 0.04), p["dark_steel"], vertices=40)
        m.cyl(DR + 0.015, 0.05, (x, y, DZ1 - 0.02), p["frame"], vertices=40)
        m.cyl(0.08, 0.1, (x, y, DZ1 + 0.2), p["steel"], vertices=16)  # safety valve
        m.sphere(0.05, (x, y, DZ1 + 0.27), p["trim"])
        # water gauge glass on the front of each drum
        m.box((0.05, 0.04, 0.2), (x + sx * 0.12, y - DR, FH + 0.15), p["glass"], 0.01)
        if t >= 2:
            for z in (DZ0 + 0.18, DZ1 - 0.12):
                m.torus(DR + 0.01, 0.02, (x, y, z), p["trim"])
        if t >= 4:
            m.armour(0.24, 0.2, (x - sx * 0.05, y - DR, FH + 0.15), facing=(0, -1, 0), bolts=True)
        if t >= 5:
            m.conduits([[(x - sx * 0.22, y - 0.21, DZ1 - 0.05), (x - sx * 0.22, y - 0.21, DZ0 + 0.05)]], r=0.024)
    # manifold and steam outlet (north, model (0, +0.5) -> edge y = 1)
    MZ = DZ1 + 0.2
    m.rod((-DX, DY, MZ), (DX, DY, MZ), 0.08, p["pipe"])
    m.cyl(0.12, 0.14, (0, DY, MZ), p["frame"], axis="x")
    m.pipe_path([(0, DY, MZ), (0, 0.62, MZ), (0, 0.62, 0.4), (0, 0.96, 0.4)], 0.1, p["pipe"])
    m.cyl(0.17, 0.06, (0, 0.92, 0.4), p["frame"], axis="y")
    m.cyl(0.09, 0.1, (0.12, DY, MZ + 0.13), p["dark_steel"], vertices=20)  # pressure gauge
    m.cyl(0.07, 0.02, (0.12, DY - 0.06, MZ + 0.13), p["white"], axis="y", vertices=20)
    # feed pump, back right
    m.box((0.42, 0.42, 0.3), (1.12, 0.62, 0.29), p["frame"], 0.04)
    m.cyl(0.14, 0.14, (1.12, 0.62, 0.5), p["paint"], vertices=28)
    # chimney on its footing, back left
    cx, cy, base, top = -1.12, 0.62, 0.64, 2.52
    m.box((0.46, 0.46, base - 0.14), (cx, cy, (base + 0.14) / 2), p["frame"], 0.04)
    m.box((0.3, 0.3, 0.2), (-0.86, cy - 0.12, 0.45), p["dark_steel"], 0.02)  # flue from the firebox
    m.cyl(0.2, 0.12, (cx, cy, base + 0.06), p["dark_steel"], vertices=24)
    m.cyl(0.14, top - base, (cx, cy, (top + base) / 2), p["steel"], vertices=24)  # tall, as the base game's
    m.cyl(0.18, 0.08, (cx, cy, top + 0.03), p["dark_steel"], vertices=24)
    m.cyl(0.12, 0.02, (cx, cy, top + 0.075), p["black"], vertices=24)
    if t >= 2:
        m.torus(0.145, 0.02, (cx, cy, base + 0.85), p["trim"])
    if t >= 4:
        for k in range(4):
            m.cyl(0.19, 0.025, (cx, cy, base + 0.3 + 0.09 * k), p["frame"], vertices=24)
    m.point("smoke", (cx, cy, top + 0.15))
    if t >= 5:
        m.torus(0.15, 0.02, (cx, cy, top - 0.05), p["gold"])
    if t >= 6:
        m.core((0, DY, DZ1 + 0.05), r=0.12)
        m.crystals((0.22, DY, MZ + 0.08), count=3, size=0.2, seed=3)
        m.crystals((-0.22, DY, MZ + 0.08), count=3, size=0.2, seed=4)


def render(stage, m):
    every = stage.meshes()
    fire = m.groups["fire"]
    flames = {o for g in fire for o in objects(g)}
    static = [o for o in every if o not in flames]

    def extra(d, index):
        return [{"name": f"fire-{d}", "views": list(range(FIRE_FRAMES)), "passes": ["glow"],
                 "visible": lambda f: objects(fire[f]), "holdout": lambda f: static}]
    parts = building_parts(stage, lambda: static, range(4), extra)
    meta = render_parts(stage, parts)
    meta["points"] = {}
    for index, d in enumerate(DIRECTIONS):
        turn(stage, index)
        meta["points"][d] = {n: screen(stage, tuple(v)) for n, v in m.points.items()}
    turn(stage, 0)
    return meta


# Preview layers (scratch preview tool): (part, pass, frame, mode) per direction.
def preview(d):
    return [(f"shadow-{d}", "shadow", 0, "shadow"), (f"body-{d}", "color", 0, "normal"),
            (f"body-{d}", "glow", 0, "add"), (f"fire-{d}", "glow", 3, "add")]


FAMILY = {"key": "boiler", "build": build, "render": render, "icon_view": (-20, 45), "preview": preview,
          "preview_directions": DIRECTIONS}
