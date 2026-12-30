"""Pipe (1x1, every connection variant) and the generic pipe covers.

A round pipe resting on low sleepers; every arm ends at the tile edge on a
bolted half flange, so two neighbouring pipes close a full flange between
them. Straights carry a painted clamp on a sleeper; the window pieces a
bolted sight-glass sleeve; corners are swept elbows; tees and crosses meet in
a cast manifold block with a painted, bolted cover; endings close on a blind
flange with a domed cap. The pipe covers (fluid_box.pipe_covers of every
building that uses the vanilla ones) are short stubs with the same blind
flange.

The sockets (iron only) join the buildings to the pipes: pipes stop at the
tile edge and buildings before it, so every fluid box draws a socket at pipe
size over the gap (fluid_box.pipe_picture, prototypes/looks/pipe.lua), closed
by its own cover when nothing is connected. Look A, the sleeve, chosen by the
owner on tmp/maquette-prises.html.

Tiers are the metals of Duo Stars' pipes (prototypes/pipes.lua), not the
usual tier line: 1 iron (the vanilla pipe, Duo amber paint), 2 bronze (red
paint), 3 titanium (blue paint).

Pipes are built by the thousand: every picture is one sprite with its shadow
baked in. The shadow of a piece is rendered with its neighbours' arms in
place ("ghosts") and cut at the tile edges of its arms, so the shadows of a
run of pipes join without seams or double darkening. The window pieces have
a hole where the glass is (the fluid is drawn under the pipe sprite, between
the window background and the pipe), with a faint glass sheen.

Parts (frames.json "parts"): pipes, frost (the frozen overlays), covers,
cover-shadows, cover-frost, window-h, window-v. Also "variants" (picture key
of each frame) and "windows" (fluid window bounding boxes, tiles).
"""

import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector

N, E, S, W = (0, 1), (1, 0), (0, -1), (-1, 0)
# (pipe picture key, arms), in sheet order; the first is the icon
KINDS = [
    ("straight_horizontal_window", (E, W)),
    ("straight_horizontal", (E, W)),
    ("straight_vertical", (N, S)),
    ("straight_vertical_window", (N, S)),
    ("straight_vertical_single", ()),
    ("corner_up_right", (N, E)),
    ("corner_up_left", (N, W)),
    ("corner_down_right", (S, E)),
    ("corner_down_left", (S, W)),
    ("t_up", (W, E, N)),
    ("t_down", (W, E, S)),
    ("t_right", (N, S, E)),
    ("t_left", (N, S, W)),
    ("cross", (N, E, S, W)),
    ("ending_up", (N,)),
    ("ending_down", (S,)),
    ("ending_right", (E,)),
    ("ending_left", (W,)),
]
COVERS = [("north", N), ("east", E), ("south", S), ("west", W)]
TIERS = (1, 2, 3)

R, ZC = 0.2, 0.25  # pipe radius and axis height
FR, FT = 0.25, 0.035  # flange radius and half-flange thickness
SHADOW = 0.55  # darkness of the baked shadow (art.py's preview uses the same)
# sight glasses: horizontal pipe (half width, half height along the surface), vertical pipe (half width, half length)
WIN_H = (0.15, 0.07)
WIN_V = (0.095, 0.19)
SLEEVE = R + 0.02
FROST = (0.63, 0.67)  # frost factor ramp: faces turned up, in blotches


def kit():
    from families import kit as k
    return k


def metal(m):
    """The pipe metal of the tier: worn iron, bronze or titanium (grimier than the kit's)."""
    material = kit().H["material"]
    if m.tier == 2:
        return material("pipe_bronze", (0.80, 0.55, 0.30), 1.0, 0.38, noise=0.3)
    if m.tier == 3:
        return material("pipe_titanium", (0.40, 0.43, 0.48), 1.0, 0.34, noise=0.28)
    return material("pipe_iron", (0.40, 0.41, 0.43), 0.9, 0.42, noise=0.4)


def along(d, s, z=ZC):
    return (d[0] * s, d[1] * s, z)


def axis_of(d):
    return "x" if d[0] else "y"


# ---------------------------------------------------------------- parts

def bolts(m, d, s, radius, count=8, size=0.017):
    """Hex bolt heads on a ring of `radius` around the pipe axis, at distance s along d."""
    for k in range(count):
        a = 2 * math.pi * (k + 0.5) / count
        u, v = math.cos(a) * radius, math.sin(a) * radius
        c = (d[0] * s + (0 if d[0] else u), d[1] * s + (u if d[0] else 0), ZC + v)
        m.cyl(size, 0.022, c, m.p["dark_steel"], axis=axis_of(d), vertices=6, bevel=0.003)


def half_flange(m, d, s=0.5):
    """The half flange closing an arm at distance s (the tile edge), bolts facing the centre."""
    m.cyl(FR, FT, along(d, s - FT / 2), metal(m), axis=axis_of(d), vertices=40, bevel=0.006)
    bolts(m, d, s - FT - 0.008, FR - 0.03)


def arm(m, d, a, b=0.5, flange=True):
    m.rod(along(d, a), along(d, b), R, metal(m), vertices=40)
    if flange:
        half_flange(m, d, b)


def blind(m, d, s):
    """A blind flange at distance s along d, its bolts and domed cap on the side facing d."""
    m.cyl(FR, 0.05, along(d, s), metal(m), axis=axis_of(d), vertices=40, bevel=0.008)
    bolts(m, d, s + 0.033, FR - 0.035)
    scale = (0.42, 1, 1) if d[0] else (1, 0.42, 1)
    m.sphere(0.16, along(d, s + 0.022), metal(m), scale=scale)
    m.cyl(0.035, 0.03, along(d, s + 0.085), m.p["dark_steel"], axis=axis_of(d), vertices=6, bevel=0.004)


def clamp_ring(m, d, s, width=0.075):
    """A painted band around the pipe at distance s along d."""
    m.cyl(R + 0.014, width, along(d, s), m.p["paint"], axis=axis_of(d), vertices=40, bevel=0.006)


def clamp(m, d, s=0.0):
    """A painted clamp band on a dark sleeper."""
    p = m.p
    clamp_ring(m, d, s)
    h = ZC - R + 0.03
    w = 0.46
    size = (0.13, w, h) if d[0] else (w, 0.13, h)
    m.box(size, along(d, s, h / 2), p["dark_steel"], 0.012)
    for side in (-1, 1):
        o = side * (R + 0.03)
        c = (d[0] * s + (0 if d[0] else o), d[1] * s + (o if d[0] else 0), ZC * 0.55)
        m.box((0.075, 0.035, ZC * 1.1) if d[0] else (0.035, 0.075, ZC * 1.1), c, p["paint"], 0.006)


def window(m, d):
    """The sight-glass sleeve of a straight pipe along d; returns the hole (x0, y0, x1, y1), screen tiles."""
    p = m.p
    m.cyl(SLEEVE, 0.42, along(d, 0), p["dark_steel"], axis=axis_of(d), vertices=40, bevel=0.008)
    for s in (-0.225, 0.225):
        m.cyl(SLEEVE + 0.012, 0.04, along(d, s), p["paint"], axis=axis_of(d), vertices=40, bevel=0.005)
    if d[0]:  # horizontal: a plate on the front-top of the pipe, facing the camera
        a, t = WIN_H
        dist = SLEEVE + 0.012
        n = Vector((0, -1, 1)).normalized()
        centre = Vector((0, 0, ZC)) + n * dist
        m.box((2 * a + 0.07, 2 * t + 0.06, 0.05), tuple(centre - n * 0.012), metal(m), 0.008,
              rotation=(math.pi / 4, 0, 0))
        tv = Vector((0, 1, 1)).normalized()
        for sx in (-1, 1):
            for st in (-1, 1):
                b = centre + Vector((sx * (a + 0.02), 0, 0)) + tv * st * (t + 0.015) + n * 0.016
                m.cyl(0.013, 0.02, tuple(b), p["dark_steel"], vertices=6, bevel=0.003).rotation_euler = (math.pi / 4, 0, 0)
        hy = t * math.sqrt(2)
        return (-a, -ZC - hy, a, -ZC + hy)
    a, b = WIN_V  # vertical: a plate on top
    top = ZC + SLEEVE + 0.022
    m.box((2 * a + 0.06, 2 * b + 0.07, 0.07), (0, 0, top - 0.035), metal(m), 0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.013, 0.02, (sx * (a + 0.017), sy * (b + 0.02), top + 0.004), p["dark_steel"], vertices=6,
                  bevel=0.003)
    return (-a, -(b + top), a, b - top)


def tube(m, path, radius, mat, steps=20, ring=40):
    """A tube swept along path(t) -> point (t from 0 to 1), open ends."""
    mesh = bpy.data.meshes.new("tube")
    bm = bmesh.new()
    rings = []
    for i in range(steps + 1):
        t = i / steps
        c = Vector(path(t))
        tangent = (Vector(path(min(1, t + 1e-3))) - Vector(path(max(0, t - 1e-3)))).normalized()
        up = Vector((0, 0, 1)) if abs(tangent.z) < 0.9 else Vector((1, 0, 0))
        b = tangent.cross(up).normalized()
        n = b.cross(tangent).normalized()
        rings.append([bm.verts.new(c + radius * (math.cos(2 * math.pi * k / ring) * b +
                                                 math.sin(2 * math.pi * k / ring) * n)) for k in range(ring)])
    for lower, upper in zip(rings, rings[1:]):
        for k in range(ring):
            j = (k + 1) % ring
            bm.faces.new((lower[k], lower[j], upper[j], upper[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("tube", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return kit().H["finish"](obj, mat, 0)


def elbow(m, d1, d2):
    """A swept elbow from the edge of arm d1 to the edge of arm d2."""
    c = Vector(((d1[0] + d2[0]) * 0.5, (d1[1] + d2[1]) * 0.5, ZC))
    a0 = math.atan2(-d2[1], -d2[0])
    a1 = math.atan2(-d1[1], -d1[0])
    delta = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi

    def path(t):
        a = a0 + delta * t
        return c + 0.5 * Vector((math.cos(a), math.sin(a), 0))
    tube(m, path, R, metal(m))
    for d in (d1, d2):
        half_flange(m, d)
    mid = Vector(path(0.5))
    tangent = (Vector(path(0.52)) - Vector(path(0.48))).normalized()
    m.rod(tuple(mid - tangent * 0.035), tuple(mid + tangent * 0.035), R + 0.014, m.p["paint"], vertices=40)


def manifold(m, arms):
    """A cast manifold block where three or four arms meet."""
    p = m.p
    h = ZC + R + 0.025
    m.box((0.5, 0.5, h), (0, 0, h / 2), metal(m), 0.05)
    for d in arms:
        arm(m, d, 0.2)
    for d in (N, E, S, W):
        if d not in arms:  # a cast boss closes the side without an arm
            m.cyl(0.15, 0.03, along(d, 0.25), metal(m), axis=axis_of(d), vertices=32, bevel=0.008)
    m.box((0.36, 0.36, 0.03), (0, 0, h + 0.008), p["paint"], 0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.018, 0.022, (sx * 0.135, sy * 0.135, h + 0.03), p["dark_steel"], vertices=6, bevel=0.003)


def variant(m, kind, arms):
    """Builds a picture; returns the window hole for the window pieces."""
    if kind == "straight_vertical_single":
        m.rod(along(N, -0.27), along(N, 0.27), R, metal(m), vertices=40)
        blind(m, N, 0.27)
        blind(m, S, 0.27)
        clamp(m, N)
        return None
    if len(arms) == 1:
        d = arms[0]
        arm(m, d, 0.0)
        blind(m, (-d[0], -d[1]), 0.02)
        return None
    if len(arms) == 2 and arms[0][0] == -arms[1][0] and arms[0][1] == -arms[1][1]:
        d = arms[0] if arms[0] in (E, N) else arms[1]
        m.rod(along(d, -0.5), along(d, 0.5), R, metal(m), vertices=40)
        half_flange(m, d)
        half_flange(m, (-d[0], -d[1]))
        if kind.endswith("window"):
            return window(m, d)
        clamp(m, d)
        return None
    if len(arms) == 2:
        elbow(m, *arms)
        return None
    manifold(m, arms)
    return None


def cover(m, d):
    """A pipe cover: a stub out of the building edge (at -0.5 along d, in the
    neighbour tile where Factorio draws it) closed by a blind flange."""
    m.cyl(FR, FT, along(d, -0.5 + FT / 2), metal(m), axis=axis_of(d), vertices=40, bevel=0.006)
    bolts(m, d, -0.5 + FT + 0.008, FR - 0.03)
    m.rod(along(d, -0.5), along(d, -0.33), R, metal(m), vertices=40)
    m.cyl(R + 0.014, 0.04, along(d, -0.43), m.p["paint"], axis=axis_of(d), vertices=40, bevel=0.005)
    blind(m, d, -0.31)


def socket(m, d):
    """The socket of a building, from inside it to the tile edge (at -0.5
    along d, like the covers). The building hides its root, except to the
    south, where it is drawn over the front and ends on a wall flange."""
    mat, ax = metal(m), axis_of(d)

    def ring(s, r, width, material):
        m.cyl(r, width, along(d, s), material, axis=ax, vertices=40, bevel=0.006)

    root = -0.84 if d == S else -1.0
    m.rod(along(d, root), along(d, -0.5), R, mat, vertices=40)
    if d == S:
        ring(root, R + 0.075, 0.05, m.p["dark_steel"])
    ring(-0.5 - FT / 2, FR, FT, mat)
    bolts(m, d, -0.5 - FT - 0.008, FR - 0.03)
    ring(-0.77, R + 0.04, 0.1, m.p["dark_steel"])  # the sleeve
    ring(-0.70, R + 0.022, 0.04, m.p["steel"])


def ghost(m, d):
    """The neighbour's arm beyond the edge of arm d (shadow pass only)."""
    m.rod(along(d, 0.5), along(d, 1.6), R, metal(m), vertices=24)
    m.cyl(FR, FT, along(d, 0.5 + FT / 2), metal(m), axis=axis_of(d), vertices=24, bevel=0)


# ---------------------------------------------------------------- model

def build(m):
    m.anim("pieces", "color", len(KINDS))
    m.groups = m.frame_groups("pieces")
    m.holes = {}
    for g, (kind, arms) in zip(m.groups, KINDS):
        with m.under(g):
            hole = variant(m, kind, arms)
        if hole:
            m.holes[kind] = hole


# ---------------------------------------------------------------- images (numpy, inside Blender)

def read_png(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1].copy()


def write_png(a, path):
    h, w = a.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(a[::-1], np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def tile_grid(frame):
    """Screen tile coordinates (x, y) of the pixel centres of a frame."""
    (w, h), (sx, sy) = frame["frame"], frame["shift"]
    xs = sx + (np.arange(w) + 0.5 - w / 2) / 64
    ys = sy + (np.arange(h) + 0.5 - h / 2) / 64
    return np.meshgrid(xs, ys)


def bake(color, shadow, frame, arms=(), hole=None):
    """Colour over its shadow (cut at the tile edges of the arms) in one sprite; a glass sheen in the hole."""
    x, y = tile_grid(frame)
    s = shadow[..., 3] * SHADOW
    for d in arms:
        cut = {E: x > 0.5, W: x < -0.5, N: y < -0.5, S: y > 0.5}[d]
        s = np.where(cut, 0.0, s)
    ca = color[..., 3]
    out = np.zeros_like(color)
    out[..., 3] = ca + s * (1 - ca)
    safe = np.maximum(out[..., 3], 1e-6)
    out[..., :3] = color[..., :3] * (ca / safe)[..., None]
    if hole:
        x0, y0, x1, y1 = hole
        inside = (x > x0) & (x < x1) & (y > y0) & (y < y1)
        u = (x - x0) / (x1 - x0)
        v = (y - y0) / (y1 - y0)
        sheen = 0.07 + 0.3 * np.exp(-((u * 0.8 + v * 0.7 - 0.42) / 0.07) ** 2)
        out[inside, :3] = (0.86, 0.93, 1.0)
        out[inside, 3] = sheen[inside]
    return out


def background(hole):
    """The dark inside of the pipe seen through a window (drawn under the fluid); returns (image, frame)."""
    x0, y0, x1, y1 = hole
    w = int(math.ceil((x1 - x0) * 64)) + 4
    h = int(math.ceil((y1 - y0) * 64)) + 4
    frame = {"frame": [w, h], "shift": [round((x0 + x1) / 2 * 64) / 64, round((y0 + y1) / 2 * 64) / 64]}
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(h) + 0.5) / h
    uu, vv = np.meshgrid(u, v)
    edge = np.minimum(np.minimum(uu, 1 - uu), np.minimum(vv, 1 - vv))
    shade = 0.05 + 0.09 * vv + 0.04 * np.clip(edge * 6, 0, 1)
    a = np.ones((h, w, 4), np.float32)
    a[..., 0] = shade * 0.95
    a[..., 1] = shade
    a[..., 2] = shade * 1.08
    return a, frame


def frost_material():
    """Snow and rime on the faces turned to the sky, in blotches; elsewhere a holdout (transparent)."""
    mat = bpy.data.materials.get("pipe_frost")
    if mat:
        return mat
    mat = bpy.data.materials.new("pipe_frost")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.86, 0.93, 1.0, 1)
    bsdf.inputs["Roughness"].default_value = 0.45
    geometry = nodes.new("ShaderNodeNewGeometry")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geometry.outputs["Normal"], split.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7
    noise.inputs["Detail"].default_value = 6
    links.new(geometry.outputs["Position"], noise.inputs["Vector"])
    half = nodes.new("ShaderNodeMath")
    half.operation = "MULTIPLY"
    links.new(split.outputs["Z"], half.inputs[0])
    half.inputs[1].default_value = 0.5
    blend = nodes.new("ShaderNodeMath")  # upward faces (0.5) plus blotches (0 to 0.45)
    blend.operation = "MULTIPLY_ADD"
    links.new(noise.outputs["Fac"], blend.inputs[0])
    blend.inputs[1].default_value = 0.45
    links.new(half.outputs[0], blend.inputs[2])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = FROST[0]
    ramp.color_ramp.elements[1].position = FROST[1]
    links.new(blend.outputs[0], ramp.inputs[0])
    holdout = nodes.new("ShaderNodeHoldout")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(ramp.outputs[0], mix.inputs[0])
    links.new(holdout.outputs[0], mix.inputs[1])
    links.new(bsdf.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return mat


# ---------------------------------------------------------------- render

def frame_around(objects, shadows=(), margin=4):
    k = kit()
    bpy.context.view_layer.update()
    bounds = k.extent(k.screen_point(v) for v in k.vertices(objects))
    if shadows:
        bounds = k.union(bounds, k.extent(k.shadow_point(v) for v in k.vertices(shadows)))
    return k.fit(bounds, margin)


def shoot_frost(stage, path, frame, visible, samples=32, holdout=()):
    layer = bpy.context.view_layer
    layer.material_override = frost_material()
    try:
        stage.shoot(path, frame, "color", visible, holdout=holdout, samples=samples)
    finally:
        layer.material_override = None


def baked_pieces(stage, m, name, pieces, frame, samples=64):
    """Renders pieces [(objects, ghost objects, arms, hole)] as baked sprites <name>-<i>-color.png
    and their frozen overlays frost-<name>-<i>-color.png; returns the file prefixes."""
    files, frost = [], []
    for i, (objects, ghosts, arms, hole) in enumerate(pieces):
        stage.shoot(f"{name}-{i}-raw", frame, "color", objects, samples=samples)
        stage.shoot(f"{name}-{i}-shade", frame, "shadow", objects + ghosts, samples=24)
        color = read_png(os.path.join(stage.out, f"{name}-{i}-raw.png"))
        shadow = read_png(os.path.join(stage.out, f"{name}-{i}-shade.png"))
        write_png(bake(color, shadow, frame, arms, hole), os.path.join(stage.out, f"{name}-{i}-color.png"))
        shoot_frost(stage, f"frost-{name}-{i}-color", frame, objects)
        files.append(f"{name}-{i}")
        frost.append(f"frost-{name}-{i}")
    return files, frost


def part(files, frame, passes=("color",), line=6):
    return {"files": files, "frame": frame["frame"], "shift": frame["shift"], "passes": list(passes),
            "line_length": min(line, len(files))}


def render(stage, m):
    k = kit()
    pieces = []
    every = []
    for g, (kind, arms) in zip(m.groups, KINDS):
        objects = k.descendants(g)
        ghost_group = m.empty(f"ghost-{kind}")
        with m.under(ghost_group):
            for d in arms:
                ghost(m, d)
        pieces.append((objects, k.descendants(ghost_group), arms, m.holes.get(kind)))
        every += objects
    frame = frame_around(every, every)
    files, frost = baked_pieces(stage, m, "pipe", pieces, frame)
    meta = {"parts": {"pipes": part(files, frame), "frost": part(frost, frame)},
            "variants": [kind for kind, _ in KINDS], "windows": {}}

    for kind, name, key in (("straight_horizontal_window", "window-h", "horizontal"),
                            ("straight_vertical_window", "window-v", "vertical")):
        hole = m.holes[kind]
        img, win = background(hole)
        write_png(img, os.path.join(stage.out, f"{name}-0-color.png"))
        meta["parts"][name] = part([f"{name}-0"], win)
        x0, y0, x1, y1 = hole
        e = 1 / 64
        meta["windows"][key] = [[x0 - e, y0 - e], [x1 + e, y1 + e]]

    groups = []
    for name, d in COVERS:
        g = m.empty(f"cover-{name}")
        with m.under(g):
            cover(m, d)
        groups.append(k.descendants(g))
    every = [o for g in groups for o in g]
    cover_frame = frame_around(every)
    shadow_frame = k.fit(k.extent(k.shadow_point(v) for v in k.vertices(every)), 8)
    files, frost, shades = [], [], []
    for i, objects in enumerate(groups):
        stage.shoot(f"cover-{i}-color", cover_frame, "color", objects, samples=64)
        stage.shoot(f"cover-shade-{i}-shadow", shadow_frame, "shadow", objects, samples=24)
        shoot_frost(stage, f"cover-frost-{i}-color", cover_frame, objects)
        files.append(f"cover-{i}")
        shades.append(f"cover-shade-{i}")
        frost.append(f"cover-frost-{i}")
    meta["parts"]["covers"] = part(files, cover_frame, line=4)
    meta["parts"]["cover-shadows"] = part(shades, shadow_frame, ("shadow",), line=4)
    meta["parts"]["cover-frost"] = part(frost, cover_frame, line=4)
    meta["covers"] = [name for name, _ in COVERS]
    if m.tier == 1:
        render_sockets(stage, m, meta)
    return meta


def render_sockets(stage, m, meta):
    """The sockets of the buildings and their covers, one frame per direction."""
    k = kit()
    sockets, covers = [], []
    for name, d in COVERS:
        g = m.empty(f"socket-{name}")
        with m.under(g):
            socket(m, d)
        sockets.append(k.descendants(g))
        g = m.empty(f"socket-cover-{name}")
        with m.under(g):
            blind(m, d, -0.475)
        covers.append(k.descendants(g))
    for name, groups in (("socket", sockets), ("socket-cover", covers)):
        every = [o for g in groups for o in g]
        frame = frame_around(every)
        shadow_frame = k.fit(k.extent(k.shadow_point(v) for v in k.vertices(every)), 8)
        for i, objects in enumerate(groups):
            # the north cover stands behind its socket, whichever the game draws first
            hidden = sockets[i] if name == "socket-cover" and COVERS[i][1] == N else ()
            stage.shoot(f"{name}-{i}-color", frame, "color", objects, holdout=hidden, samples=64)
            stage.shoot(f"{name}-shade-{i}-shadow", shadow_frame, "shadow", objects, samples=24)
            shoot_frost(stage, f"{name}-frost-{i}-color", frame, objects, holdout=hidden)
        files = range(len(groups))
        meta["parts"][name + "s"] = part([f"{name}-{i}" for i in files], frame, line=4)
        meta["parts"][name + "-shadows"] = part([f"{name}-shade-{i}" for i in files], shadow_frame, ("shadow",), line=4)
        meta["parts"][name + "-frost"] = part([f"{name}-frost-{i}" for i in files], frame, line=4)


FAMILY = {"key": "pipe", "build": build, "render": render, "tiers": TIERS, "icon_view": (-25, 50)}
