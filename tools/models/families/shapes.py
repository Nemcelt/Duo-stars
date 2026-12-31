"""Shapes shared by the round machines (heat exchanger, heat pipe, steam
turbine), for kit.py's Model: smooth bent tubes, curved slabs, solids turned
around a lying axis, pipe ends, corrugated hoses. Not a family.
"""

import math

import bmesh
import bpy
from mathutils import Vector

from families import kit


def mesh(verts, faces, mat, bevel=0.0):
    data = bpy.data.meshes.new("shape")
    data.from_pydata(verts, [], faces)
    data.validate()
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    obj = bpy.data.objects.new("shape", data)
    bpy.context.scene.collection.objects.link(obj)
    return kit.H["finish"](obj, mat, bevel, smooth=True)


def cut():
    """Draws nothing, and hides what is behind it."""
    materials = kit.H["MATERIALS"]
    if "shape_cut" not in materials:
        mat = materials["shape_cut"] = bpy.data.materials.new("shape_cut")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        mat.node_tree.links.new(nodes.new("ShaderNodeHoldout").outputs[0], nodes["Material Output"].inputs["Surface"])
    return materials["shape_cut"]


def sweep(points, radius, mat, n=16, joined=False):
    """One tube along `points`, mitred at the bends. `joined`: its ends meet the
    next piece, on another sprite; they are cut out, or the end facing the
    viewer would show as a bright ring across a hot line."""
    from families import duo_lights
    pts = []
    for q in map(Vector, points):
        if not pts or (q - pts[-1]).length > 1e-5:
            pts.append(q)
    dirs = [(b - a).normalized() for a, b in zip(pts, pts[1:])]
    ref = Vector((0, 0, 1)) if abs(dirs[0].z) < 0.9 else Vector((1, 0, 0))
    u = (ref - dirs[0] * ref.dot(dirs[0])).normalized()
    verts, faces = [], []
    for i, q in enumerate(pts):
        d0, d1 = dirs[max(0, i - 1)], dirs[min(i, len(dirs) - 1)]
        w = d0.cross(u)
        t = (d0 + d1).normalized()
        c = max(0.35, t.dot(d0))
        for k in range(n):
            a = 2 * math.pi * k / n
            o = (u * math.cos(a) + w * math.sin(a)) * radius
            verts.append(tuple(q + o - d0 * (o.dot(t) / c)))  # slid along the tube to the mitre plane
        u = d0.rotation_difference(d1) @ u
    for i in range(len(pts) - 1):
        for k in range(n):
            j = (k + 1) % n
            faces.append((i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k))
    faces += [tuple(range(n)), tuple(range((len(pts) - 1) * n, len(pts) * n))]
    obj = mesh(verts, faces, mat)
    if joined and not duo_lights.ICON["on"]:
        obj.data.materials.append(cut())
        for face in list(obj.data.polygons)[-2:]:
            face.material_index = 1
    return obj


def around(axis, centre, r, degrees, u):
    """Point at `u` along the axis (x or y) through centre = (across, z): angle 0 is +across, 90 up."""
    a = math.radians(degrees)
    across, z = centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)
    return (u, across, z) if axis == "x" else (across, u, z)


def sector(axis, r0, r1, a0, a1, u0, u1, centre, mat, n=14, bevel=0.0):
    """Curved slab between two radii, two angles and two places along the axis."""
    verts, faces = [], []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        verts += [around(axis, centre, r, a, u) for r, u in ((r0, u0), (r1, u0), (r1, u1), (r0, u1))]
    for k in range(n):
        for j in range(4):
            i = (j + 1) % 4
            faces.append((4 * k + j, 4 * k + i, 4 * k + 4 + i, 4 * k + 4 + j))
    faces += [(0, 1, 2, 3), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)]
    return mesh(verts, faces, mat, bevel)


def turned(m, axis, sense, profile, at, mat, n=56):
    """Solid of revolution of `profile` [(radius, distance)] from `at`, along +axis or -axis (`sense`)."""
    obj = m.lathe([(max(r, 0.004), z) for r, z in profile], at, mat, n=n, cap_top=True)
    obj.rotation_euler = (0, sense * math.pi / 2, 0) if axis == "x" else (-sense * math.pi / 2, 0, 0)
    return obj


def ring_bolts(m, axis, r, u, centre, count, mat, size=0.022, a0=0, a1=360):
    for k in range(count):
        m.sphere(size, around(axis, centre, r, a0 + (a1 - a0) * (k + 0.5) / count, u), mat)


def hose(m, points, r, mat):
    """A corrugated hose along a smooth curve through `points`."""
    P = [Vector(q) for q in points]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    curve = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        n = max(2, int((c - b).length / 0.05))
        for k in range(n):
            t = k / n
            curve.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                + (3 * b - a - 3 * c + d) * t ** 3))
    curve.append(P[-2])
    for i, (a, b) in enumerate(zip(curve, curve[1:])):
        m.rod(tuple(a), tuple(b + (b - a) * 0.3), r if i % 2 else r * 0.78, mat, vertices=14)


def pipe_end(m, start, edge, bolts=8):
    """A bare fluid pipe from `start` to the tile edge `edge` (model x, y), with
    a bolted flange there: slightly thicker than the game's pipe, on its axis."""
    from families import pipe
    (x0, y0), (x1, y1) = start, edge
    length = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    axis = "x" if abs(ux) > 0.5 else "y"
    r, z, fr, ft = pipe.R + 0.05, pipe.ZC + 0.05, pipe.FR + 0.05, 0.05
    port = m.empty("port")
    with m.under(port):
        m.rod((x0, y0, z), (x1, y1, z), r, iron(), vertices=40)
        m.cyl(fr, ft, (x1 - ux * ft / 2, y1 - uy * ft / 2, z), iron(), axis=axis, vertices=40, bevel=0.006)
        for k in range(bolts):
            a = 2 * math.pi * (k + 0.5) / bolts
            side, up = math.cos(a) * (fr - 0.035), math.sin(a) * (fr - 0.035)
            m.cyl(0.02, 0.03, (x1 - ux * (ft + 0.01) - uy * side, y1 - uy * (ft + 0.01) + ux * side, z + up),
                  m.p["dark_steel"], axis=axis, vertices=6, bevel=0.003)
    for obj in kit.descendants(port):
        obj["fit_free"] = True  # it meets the neighbour's pipe


def stripes(m, at, length, axis="x"):
    """The Duo stripes lit at work (families/duo_lights.py), lying side by side at `at`."""
    from families import duo_lights
    for s, mat in zip((-1, 1), duo_lights.pair(kit.H["material"])):
        if axis == "x":
            m.box((length, 0.06, 0.02), (at[0], at[1] + s * 0.06, at[2]), mat, 0.005)
        else:
            m.box((0.06, length, 0.02), (at[0] + s * 0.06, at[1], at[2]), mat, 0.005)


def dot(radius, at, mat):
    """A small light, cheap to make and to fit: the frames of a glow hold hundreds."""
    data = bpy.data.meshes.get("dot-" + mat.name)
    if data is None:
        data = bpy.data.meshes.new("dot-" + mat.name)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        bm.to_mesh(data)
        bm.free()
        data.materials.append(mat)
    obj = bpy.data.objects.new("dot", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location, obj.scale = at, (radius,) * 3
    obj.parent = kit.H["ROOT"]["root"]
    obj["fit_free"] = True
    return obj


def iron():
    """The bare iron of the fluid pipes (families/pipe.py, tier 1)."""
    return kit.H["material"]("pipe_iron", (0.40, 0.41, 0.43), 0.9, 0.42, noise=0.4)


def soot():
    """The dark ground plate of the open machines."""
    return kit.H["material"]("shape_soot", (0.055, 0.058, 0.065), 0.5, 0.55, noise=0.3)
