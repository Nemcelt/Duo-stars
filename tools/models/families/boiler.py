"""Boiler (3x2, 4 directions): a riveted firebox with a grated fire door on
the front, and two upright steam drums side by side (the Duo twins) joined by
a manifold that feeds the steam outlet at the back. The chimney stands on the
back left corner.

Tiers: 1 steel and amber; 2 bronze brackets, straps on the drums; 3 a sight
port and blue lamps on the firebox; 4 titanium armour on the sides and fins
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
    """Heat-carrying metal: copper-dark in colour, glowing orange in the glow pass."""
    return kit().H["material"]("pw_hot", (0.45, 0.25, 0.16), 0.85, 0.4, glow=(1.0, 0.36, 0.08),
                               cold=(0.42, 0.24, 0.16))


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

def build(m):
    p, t = m.p, m.tier
    m.plinth(2.9, 1.9)
    m.groups = {}
    # firebox: y from -0.85 (front) to 0.45, a group centred on it for the tier helpers
    box = m.empty("firebox", location=(0, -0.2, 0))
    FW, FD, FH = 2.5, 1.3, 0.78
    with m.under(box):
        fy = -FD / 2
        R = 0.26  # depth of the fire door recess
        m.box((FW, FD - R, FH - 0.14), (0, R / 2, 0.14 + (FH - 0.14) / 2), p["frame"], 0.04)
        for sx in (-1, 1):  # front cheeks either side of the door
            m.box((FW / 2 - 0.62, R + 0.02, FH - 0.14), (sx * (0.62 + (FW / 2 - 0.62) / 2), fy + R / 2, 0.14 + (FH - 0.14) / 2),
                  p["frame"], 0.03)
        m.box((1.26, R + 0.02, FH - 0.64), (0, fy + R / 2, 0.64 + (FH - 0.64) / 2), p["frame"], 0.02)  # lintel
        m.box((1.26, R + 0.02, 0.08), (0, fy + R / 2, 0.18), p["dark_steel"], 0.01)  # sill
        for sx in (-1, 1):  # painted side panels
            m.box((0.04, FD - 0.36, FH - 0.4), (sx * (FW / 2 + 0.01), 0, 0.47), p["paint"], 0.012)
        m.box((FW + 0.04, FD + 0.04, 0.07), (0, 0, FH), p["dark_steel"], 0.02)  # top plate
        m.box((0.7, 0.5, 0.03), (0.75, 0.15, FH + 0.04), p["frame"], 0.01)  # access hatch
        m.rivets((0.45, -0.07, FH + 0.055), (1.05, -0.07, FH + 0.055), 6, (0, 0, 1), p["steel"], r=0.02)
        # the fire: glowing back wall and coal bed in the recess, grate bars in front
        m.box((1.2, 0.03, 0.4), (0, fy + R - 0.01, 0.43), p["fire"], 0.01)
        m.box((1.18, R - 0.04, 0.06), (0, fy + R / 2, 0.24), p["fire"], 0.02)
        for k in range(6):
            m.box((0.025, 0.03, 0.4), (-0.5 + 0.2 * k, fy - 0.01, 0.43), p["dark_steel"], 0.005)
        m.box((1.28, 0.05, 0.05), (0, fy - 0.02, 0.645), p["paint"], 0.01)
        m.box((1.28, 0.05, 0.04), (0, fy - 0.02, 0.215), p["steel"], 0.01)
        # ash pan handle and hazard band
        m.box((0.5, 0.05, 0.05), (0, fy - 0.06, 0.2), p["hazard"], 0.01)
        # rivet rows on the front
        m.rivets((-FW / 2 + 0.12, fy - 0.005, 0.7), (FW / 2 - 0.12, fy - 0.005, 0.7), 11, (0, -1, 0), p["steel"])
        m.status_lights([(0.85, fy - 0.01, 0.55), (-0.85, fy - 0.01, 0.55), (0.7, fy - 0.01, 0.55)])
        m.sight_port((-0.82, fy - 0.01, 0.36), r=0.08)
        m.corner_brackets(FW, FD, 0.15, FH)
        m.straps(FW, FD, (0.3,))
        if t >= 4:
            for sx in (-1, 1):
                m.armour(0.7, 0.34, (sx * (FW / 2 + 0.01), 0.28, 0.47), facing=(sx, 0, 0))
        m.gold_trim(FW, FD, FH - 0.04)
        # the flames, seen through the grate
        m.anim("fire", "glow", FIRE_FRAMES, location=(0, -0.2, 0))
        groups = m.frame_groups("fire")
        for f, g in enumerate(groups):
            with m.under(g):
                rnd = random.Random(100 + f)
                for k in range(7):
                    x = -0.48 + 0.16 * k + rnd.uniform(-0.03, 0.03)
                    phase = math.sin(2 * math.pi * (f / FIRE_FRAMES) * 2 + k * 1.7)
                    flame(m, (x, fy + 0.14, 0.26), 0.24 + 0.08 * phase + rnd.uniform(0, 0.06), 0.075, f * 11 + k)
    m.groups["fire"] = groups

    # twin steam drums
    DZ0, DZ1 = FH, 1.38
    for sx in (-1, 1):
        x, y = sx * 0.62, 0.02
        m.cyl(0.43, DZ1 - DZ0, (x, y, (DZ0 + DZ1) / 2), p["paint"], vertices=40)
        m.sphere(0.43, (x, y, DZ1), p["frame"], scale=(1, 1, 0.42))
        m.cyl(0.46, 0.06, (x, y, DZ0 + 0.04), p["dark_steel"], vertices=40)
        m.cyl(0.445, 0.05, (x, y, DZ1 - 0.02), p["frame"], vertices=40)
        m.cyl(0.08, 0.1, (x, y, DZ1 + 0.2), p["steel"], vertices=16)  # safety valve
        m.sphere(0.05, (x, y, DZ1 + 0.27), p["trim"])
        # water gauge glass on the front of each drum
        m.box((0.06, 0.05, 0.36), (x + sx * 0.18, y - 0.42, 1.06), p["glass"], 0.01)
        m.box((0.1, 0.04, 0.04), (x + sx * 0.18, y - 0.42, 1.25), p["steel"], 0.005)
        m.box((0.1, 0.04, 0.04), (x + sx * 0.18, y - 0.42, 0.87), p["steel"], 0.005)
        if t >= 2:
            for z in (DZ0 + 0.18, DZ1 - 0.12):
                m.torus(0.44, 0.022, (x, y, z), p["trim"])
        if t >= 4:
            m.armour(0.3, 0.3, (x - sx * 0.05, y - 0.43, 1.05), facing=(0, -1, 0), bolts=True)
        if t >= 5:
            m.conduits([[(x - sx * 0.3, y - 0.31, DZ1 - 0.05), (x - sx * 0.3, y - 0.31, DZ0 + 0.05)]], r=0.028)
    # manifold and steam outlet (north, model (0, +0.5) -> edge y = 1)
    m.rod((-0.62, 0.02, 1.52), (0.62, 0.02, 1.52), 0.09, p["pipe"])
    m.cyl(0.13, 0.16, (0, 0.02, 1.52), p["frame"], axis="x")
    m.pipe_path([(0, 0.02, 1.52), (0, 0.62, 1.52), (0, 0.62, 0.4), (0, 0.96, 0.4)], 0.11, p["pipe"])
    m.cyl(0.17, 0.06, (0, 0.92, 0.4), p["frame"], axis="y")
    m.cyl(0.1, 0.12, (0.12, 0.02, 1.66), p["dark_steel"], vertices=20)  # pressure gauge
    m.cyl(0.075, 0.02, (0.12, -0.04, 1.66), p["white"], axis="y", vertices=20)
    # water inlets (model (+-1, -0.5), facing +-x)
    for sx in (-1, 1):
        m.rod((sx * 1.2, -0.5, 0.36), (sx * 1.47, -0.5, 0.36), 0.12, p["pipe"])
        m.cyl(0.17, 0.06, (sx * 1.4, -0.5, 0.36), p["frame"], axis="x")
    # chimney, back left
    cx, cy = -1.1, 0.58
    m.cyl(0.2, 0.12, (cx, cy, FH + 0.06), p["dark_steel"], vertices=24)
    m.cyl(0.14, 1.15, (cx, cy, FH + 0.6), p["steel"], vertices=24)
    m.cyl(0.18, 0.08, (cx, cy, FH + 1.18), p["dark_steel"], vertices=24)
    m.cyl(0.12, 0.02, (cx, cy, FH + 1.225), p["black"], vertices=24)
    if t >= 2:
        m.torus(0.145, 0.02, (cx, cy, FH + 0.55), p["trim"])
    if t >= 4:
        for k in range(4):
            m.cyl(0.19, 0.025, (cx, cy, FH + 0.25 + 0.09 * k), p["frame"], vertices=24)
    m.point("smoke", (cx, cy, FH + 1.3))
    if t >= 5:
        m.torus(0.15, 0.02, (cx, cy, FH + 1.1), p["gold"])
    if t >= 6:
        m.core((0, 0.02, 1.08), r=0.15)
        m.crystals((0.35, 0.02, 1.6), count=3, size=0.24, seed=3)
        m.crystals((-0.35, 0.02, 1.6), count=3, size=0.24, seed=4)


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
