"""Shared parts of the Duo Stars rolling stock (locomotive, cargo, fluid and
artillery wagons): the chassis, the bogie (the wheels sprite of every
vehicle), the train materials, and the many-direction render.

Rolling stock sprites (RollingStockRotatedSlopedGraphics):
  rotated  256 directions (128 when back_equals_front: a symmetric wagon),
           frame k = orientation k / 256, clockwise from north
  sloped   4 facings (N, E, S, W; only N, E when slope_back_equals_front)
           x 40 slopes: frame i of a facing has the front raised by
           (19.5 - i) * 1.25 degrees (measured on the vanilla sheets)
A vehicle pivots on the ground point under its centre; on a slope the
ground (the shadow catcher) tilts with it.

Model: tiles, front towards +Y (north), z up, the ground point under the
vehicle centre at the origin. Bogies sit at y = +-JOINT / 2.

Every set of frames becomes parts of frames.json named <set>1, <set>2...
of PER_FILE frames (4 per row), one sheet each, so sheets stay small; the
looks (prototypes/looks/locomotive.lua...) list them as `filenames`.

TRAIN_FEW=1: only a few frames per set (quick look while iterating).
"""

import math
import os

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from families import kit
from families.kit import descendants, fit, union

FEW = bool(os.environ.get("TRAIN_FEW"))
JOINT = 4.0  # joint_distance of every vanilla rolling stock
SLOPE_STEP = 1.25
SLOPES = [(19.5 - i) * SLOPE_STEP for i in range(40)]
LINE = 4
SQ2 = math.sqrt(2)
SUN = Vector((0.7, -0.25, -0.7))  # render.py's sun travel (stretched world)
GAUGE = 0.594  # rail head centres at x = +-GAUGE, as vanilla (rails.py draws them there)
WHEEL_R = 0.2


# ---------------------------------------------------------------- materials

def materials(m):
    """Train materials, added to m.p:
    tint        the runtime-tinted paint (neutral grey; the mask layer tints it)
    headlamp    lit in the glow pass (the front_light_pictures)
    tail        red lens, never lit (the engine's back_light does it)
    deck        diamond-plate walkway steel"""
    mat = kit.H["material"]
    p = m.p
    p["tint"] = mat("train_tint", (0.52, 0.52, 0.52), 0.35, 0.45, noise=0.22)
    p["headlamp"] = mat("train_headlamp", (0.55, 0.52, 0.45), 0.0, 0.15, glow=(1.0, 0.93, 0.75),
                        cold=(0.62, 0.6, 0.52))
    p["tail"] = mat("train_tail", (0.45, 0.05, 0.03), 0.0, 0.2)
    p["deck"] = mat("train_deck", (0.30, 0.31, 0.33), 0.85, 0.5, noise=0.4)
    p["amber"] = p["paint"]  # the Duo amber of tier 1
    return p


# ---------------------------------------------------------------- shapes

def rivet_row(m, a, b, n, normal, mat=None):
    m.rivets(a, b, n, normal, mat or m.p["dark_steel"], r=0.018)


def chassis(m, length=5.8, width=1.56, z0=0.40, z1=0.62, heavy=False):
    """The underframe: sills, deck, end beams with hazard plates, buffers,
    couplers and corner steps. Returns the deck height."""
    p = m.p
    L, W = length, width
    zc = (z0 + z1) / 2
    m.box((W - 0.1, L, z1 - z0), (0, 0, zc), p["dark_steel"], 0.03)
    for sx in (-1, 1):
        m.box((0.07, L - 0.08, z1 - z0 + 0.04), (sx * (W / 2 - 0.02), 0, zc), p["frame"], 0.015)
        rivet_row(m, (sx * (W / 2 + 0.02), -L / 2 + 0.2, zc), (sx * (W / 2 + 0.02), L / 2 - 0.2, zc),
                  int(L / 0.3), (sx, 0, 0))
    m.box((W + 0.04, L + 0.02, 0.04), (0, 0, z1 + 0.02), p["deck"], 0.01)
    for sy in (-1, 1):
        y = sy * (L / 2 + 0.04)
        m.box((W + 0.04, 0.1, z1 - z0 + 0.08), (0, y, zc), p["frame"], 0.02)
        m.box((W - 0.5, 0.02, 0.12), (0, y + sy * 0.055, zc + 0.02), p["hazard"], 0.003)
        for sx in (-1, 1):  # buffers
            m.cyl(0.06, 0.2, (sx * 0.55, y + sy * 0.13, zc), p["steel"], axis="y", vertices=16)
            m.cyl(0.11, 0.035, (sx * 0.55, y + sy * 0.24, zc), p["steel"], axis="y", vertices=24)
        m.box((0.16, 0.24, 0.1), (0, y + sy * 0.14, zc - 0.05), p["dark_steel"], 0.02)  # coupler
        m.box((0.24, 0.08, 0.14), (0, y + sy * 0.27, zc - 0.05), p["dark_steel"], 0.02)
        for sx in (-1, 1):  # corner steps and grab irons
            xs = sx * (W / 2 + 0.03)
            ys = y - sy * 0.22
            for k, z in enumerate((0.16, 0.3)):
                m.box((0.06, 0.24, 0.025), (xs, ys, z), p["deck"], 0.004)
            m.rod((xs, ys - 0.12, 0.12), (xs, ys - 0.12, z0), 0.012, p["frame"], vertices=6)
            m.rod((xs, ys + 0.12, 0.12), (xs, ys + 0.12, z0), 0.012, p["frame"], vertices=6)
            m.rod((xs + sx * 0.01, ys, z1 + 0.06), (xs + sx * 0.01, ys, z1 + 0.42), 0.014, p["yellow"], vertices=8)
    if heavy:
        for sx in (-1, 1):
            m.box((0.05, L - 1.0, 0.1), (sx * (W / 2 + 0.03), 0, z0 + 0.02), p["dark_steel"], 0.01)
    return z1 + 0.04


def handrails(m, x, y0, y1, z0, z1, posts=6, mat=None):
    mat = mat or m.p["yellow"]
    for k in range(posts):
        y = y0 + (y1 - y0) * k / (posts - 1)
        m.rod((x, y, z0), (x, y, z1), 0.012, mat, vertices=6)
    m.rod((x, y0, z1), (x, y1, z1), 0.014, mat, vertices=8)
    m.rod((x, y0, (z0 + z1) / 2), (x, y1, (z0 + z1) / 2), 0.01, mat, vertices=6)


def duo_badge(m, centre, side, r=0.075):
    """The Duo Stars mark on a side face (side = +-1 for +-x): two amber
    stars on a dark plate."""
    p = m.p
    x, y, z = centre
    m.box((0.02, 0.42, 0.2), (x, y, z), p["dark_steel"], 0.01)
    for k, dy in enumerate((-0.1, 0.1)):
        star = kit.H["prism"](kit.H["star_points"](r * (1 if k else 0.8), r * 0.42), 0, 0, 0.015,
                              (x + side * 0.012, y + dy, z + (0.02 if k else -0.02)), p["amber"],
                              rotation=(0, side * math.pi / 2, 0), bevel=0.003)
        star.parent = kit.H["ROOT"]["root"]


def louvres(m, x, y0, y1, z0, z1, side, n=None):
    """Slanted louvre slats on a side face (side +-1), between y0 and y1."""
    p = m.p
    n = n or max(2, int((z1 - z0) / 0.05))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        m.box((0.035, y1 - y0, 0.022), (x + side * 0.01, (y0 + y1) / 2, z), p["dark_steel"], 0.003,
              rotation=(0, side * math.radians(35), 0))
    m.box((0.02, y1 - y0 + 0.04, z1 - z0 + 0.04), (x - side * 0.005, (y0 + y1) / 2, (z0 + z1) / 2), p["black"], 0.004)


def bogie(m, group):
    """Two axles in a side frame with coil springs and amber axle boxes,
    centred on `group` (the wheels sprite)."""
    p = m.p
    with m.under(group):
        for ay in (-0.45, 0.45):
            m.cyl(0.03, 2 * GAUGE + 0.1, (0, ay, WHEEL_R), p["steel"], axis="x", vertices=10)
            for sx in (-1, 1):
                x = sx * GAUGE
                m.cyl(WHEEL_R, 0.07, (x, ay, WHEEL_R), p["steel"], axis="x", vertices=28)
                m.cyl(WHEEL_R + 0.025, 0.02, (x - sx * 0.04, ay, WHEEL_R), p["dark_steel"], axis="x", vertices=28)
                m.cyl(0.08, 0.075, (x + sx * 0.002, ay, WHEEL_R), p["dark_steel"], axis="x", vertices=16)
                m.box((0.1, 0.16, 0.14), (sx * (GAUGE + 0.12), ay, WHEEL_R), p["amber"], 0.015)  # axle box
        for sx in (-1, 1):
            x = sx * (GAUGE + 0.13)
            m.box((0.07, 1.36, 0.1), (x, 0, WHEEL_R + 0.12), p["frame"], 0.02)
            m.box((0.07, 1.0, 0.07), (x, 0, WHEEL_R - 0.06), p["frame"], 0.015)
            for ay in (-0.45, 0.45):
                m.box((0.07, 0.08, 0.26), (x, ay * 0.55, WHEEL_R + 0.03), p["frame"], 0.01)
            for k in (-1, 1):  # coil springs
                for j in range(4):
                    m.torus(0.05, 0.012, (x, k * 0.1, WHEEL_R + 0.02 + j * 0.035), p["dark_steel"])
            m.box((0.05, 0.16, 0.05), (x, 0.66 * 1, WHEEL_R - 0.02), p["dark_steel"], 0.01)  # brake shoes
            m.box((0.05, 0.16, 0.05), (x, -0.66, WHEEL_R - 0.02), p["dark_steel"], 0.01)
        m.box((2 * GAUGE + 0.34, 0.3, 0.1), (0, 0, WHEEL_R + 0.18), p["dark_steel"], 0.02)  # bolster
        m.cyl(0.14, 0.06, (0, 0, WHEEL_R + 0.25), p["steel"], vertices=20)


def bogies(m):
    """Both bogies at +-JOINT/2; returns their groups (front first)."""
    groups = []
    for sy in (1, -1):
        g = m.empty("bogie", location=(0, sy * JOINT / 2, 0))
        bogie(m, g)
        groups.append(g)
    m.bogie_groups = groups
    return groups


# ---------------------------------------------------------------- frames

def points_of(objects, root):
    """Evaluated vertices of `objects` in root-local coordinates (numpy N x 3)."""
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    inv = root.matrix_world.inverted()
    out = []
    for obj in objects:
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        n = len(mesh.vertices)
        if n:
            co = np.empty(n * 3, np.float32)
            mesh.vertices.foreach_get("co", co)
            co = co.reshape(n, 3)
            mat = np.array(inv @ ev.matrix_world)
            co = co @ mat[:3, :3].T + mat[:3, 3]
            out.append(co)
        ev.to_mesh_clear()
    return np.concatenate(out) if out else np.zeros((1, 3), np.float32)


def pose_matrix(orientation, slope=0.0):
    return np.array(Euler((math.radians(slope), 0, -2 * math.pi * orientation)).to_matrix())


STRETCH = np.diag([1.0, SQ2, SQ2])


def screen_bounds(pts, rot, shadow=False):
    w = pts @ (STRETCH @ rot).T
    if shadow:
        n = STRETCH_INV_T @ (rot @ np.array([0, 0, 1.0]))
        d = np.array(SUN)
        t = -(w @ n) / float(n @ d)
        w = w + t[:, None] * d[None, :]
    sx = w[:, 0]
    sy = -(w[:, 1] + w[:, 2]) / SQ2
    return [float(sx.min()), float(sy.min()), float(sx.max()), float(sy.max())]


STRETCH_INV_T = np.linalg.inv(STRETCH).T


class Poses:
    """A list of (orientation, slope) poses applied to the root (and the
    ground, so shadows fall on the slope)."""

    def __init__(self, stage, items):
        self.stage = stage
        self.items = list(items)
        if FEW:
            step = max(1, len(self.items) // 8)
            self.items = self.items[::step]

    def __len__(self):
        return len(self.items)

    def apply(self, k):
        orientation, slope = self.items[k]
        e = (math.radians(slope), 0, -2 * math.pi * orientation)
        self.stage.root.rotation_euler = e
        self.stage.ground.rotation_euler = e

    def reset(self):
        self.stage.root.rotation_euler = (0, 0, 0)
        self.stage.ground.rotation_euler = (0, 0, 0)

    def frame(self, objects, shadow=False, margin=kit.MARGIN):
        pts = points_of(objects, self.stage.root)
        bounds = None
        for orientation, slope in self.items:
            bounds = union(bounds, screen_bounds(pts, pose_matrix(orientation, slope), shadow))
        return fit(bounds, margin + (10 if shadow else 0))


def rotated(stage, count, half=False):
    """Poses of a rotated sprite: `count` directions over a full turn (or half)."""
    span = 0.5 if half else 1.0
    return Poses(stage, [(span * k / count, 0.0) for k in range(count)])


def sloped(stage, facings=4):
    return Poses(stage, [(f / 4, s) for f in range(facings) for s in SLOPES])


def fast(scene):
    """Keeps the Cycles scene between frames (only transforms change)."""
    scene.render.use_persistent_data = True
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = True


def render_set(stage, name, poses, visible, render_pass="color", holdout=(), frame=None, per_file=32,
               samples=None, context=(), line=LINE):
    """Renders `visible` in every pose into parts <name>1..; returns (parts, frame)."""
    from families.radar import shoot
    fast(stage.scene)
    if samples is None and render_pass == "color":
        samples = 64  # hundreds of frames: denoised, fewer samples than a building
    shadow = render_pass == "shadow"
    if frame is None:
        frame = poses.frame(visible, shadow)
    files = []
    for k in range(len(poses)):
        poses.apply(k)
        bpy.context.view_layer.update()
        shoot(stage, f"{name}-{k}-{render_pass}", frame, render_pass, visible,
              holdout=() if shadow else holdout, context=() if shadow else context, samples=samples)
        files.append(f"{name}-{k}")
    poses.reset()
    parts = {}
    for c in range(0, len(files), per_file):
        chunk = files[c:c + per_file]
        parts[f"{name}{c // per_file + 1}"] = {"files": chunk, "frame": frame["frame"], "shift": frame["shift"],
                                               "line_length": min(line, len(chunk)), "passes": [render_pass]}
    return parts, frame


def tinted(objects, p):
    """The objects painted with the runtime tint."""
    return [o for o in objects if o.active_material == p["tint"]]


def render_body(stage, m, prefix, poses, body, casting, per_file, lights=False, samples=None):
    """Body (colour), mask, shadow and optionally lights of one pose set."""
    parts = {}
    got, frame = render_set(stage, prefix, poses, body, per_file=per_file, samples=samples)
    parts.update(got)
    paint = tinted(body, m.p)
    others = [o for o in body if o not in paint]
    got, _ = render_set(stage, prefix + "mask", poses, paint, holdout=others, frame=frame, per_file=per_file,
                        samples=24)
    parts.update(got)
    got, _ = render_set(stage, prefix + "shadow", poses, casting, "shadow", per_file=per_file)
    parts.update(got)
    if lights:
        got, _ = render_set(stage, prefix + "light", poses, body, "glow", frame=frame, per_file=per_file)
        parts.update(got)
    return parts


def render_wheels(stage, m):
    """The front bogie, moved to the origin, alone: the wheels sprite."""
    group = m.bogie_groups[0]
    group.location = (0, 0, 0)
    objects = descendants(group)
    parts = {}
    got, _ = render_set(stage, "wheelsr", rotated(stage, 256), objects, samples=48)
    parts.update(got)
    got, _ = render_set(stage, "wheelss", sloped(stage), objects, per_file=20, samples=48)
    parts.update(got)
    group.location = (0, JOINT / 2, 0)
    return parts


class OpenPoses(Poses):
    """Poses of an opening part at a fixed orientation: pose k sets
    open(k / (count - 1)) (cargo wagon doors)."""

    def __init__(self, stage, orientation, count, open_fn):
        self.stage = stage
        self.orientation = orientation
        self.open_fn = open_fn
        self.items = [(orientation, 0.0)] * count

    def apply(self, k):
        Poses.apply(self, k)
        self.open_fn(k / (len(self.items) - 1))

    def reset(self):
        Poses.reset(self)
        self.open_fn(0.0)

    def frame(self, objects, shadow=False, margin=kit.MARGIN):
        bounds = None
        rot = pose_matrix(self.orientation)
        for t in (0.0, 1.0):
            self.open_fn(t)
            bounds = union(bounds, screen_bounds(points_of(objects, self.stage.root), rot))
        self.open_fn(0.0)
        return fit(bounds, margin)


def render_wagon(stage, m, half=True, extra=(), doors=None):
    """Body, mask and shadow of a wagon (rotated 128 or 256, sloped 2 or 4
    facings). `extra`: [(set name, group, holdout groups)] rendered in the
    same poses without a mask (artillery cannon). `doors`: (group, open_fn)
    of roof hatches, rendered opening at both straight orientations."""
    exclude = [g for _, g, _ in extra]
    body = body_objects(stage, m, exclude)
    casting = body + [o for g in m.bogie_groups for o in descendants(g)]
    parts = {}
    sets = (("r", rotated(stage, 128 if half else 256, half), 32), ("s", sloped(stage, 2 if half else 4), 20))
    for prefix, poses, per_file in sets:
        parts.update(render_body(stage, m, prefix, poses, body, casting, per_file))
        for name, group, hidden in extra:
            objs = descendants(group)
            hold = [o for g in hidden for o in descendants(g)]
            got, _ = render_set(stage, prefix + name, poses, objs, holdout=hold, per_file=per_file)
            parts.update(got)
            got, _ = render_set(stage, prefix + name + "shadow", poses, objs, "shadow", per_file=per_file)
            parts.update(got)
    if doors:
        group, open_fn = doors
        objs = descendants(group)
        others = [o for o in body if o not in objs]
        paint = tinted(objs, m.p)
        for name, orientation in (("doorh", 0.25), ("doorv", 0.0)):
            poses = OpenPoses(stage, orientation, 8, open_fn)
            got, frame = render_set(stage, name, poses, objs, holdout=others, per_file=8)
            parts.update(got)
            got, _ = render_set(stage, name + "mask", poses, paint, holdout=others + [o for o in objs if o not in paint],
                                frame=frame, per_file=8, samples=24)
            parts.update(got)
    return {"parts": parts, "half": half}


def body_objects(stage, m, exclude=()):
    """Every mesh but the bogies (and `exclude` groups)."""
    skip = set()
    for g in list(getattr(m, "bogie_groups", [])) + list(exclude):
        skip.update(descendants(g))
    return [o for o in stage.meshes() if o not in skip]
