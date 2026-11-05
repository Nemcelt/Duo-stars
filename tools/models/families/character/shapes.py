"""Mesh shapes of the character looks: rounded armour plates and cloth.

Everything is made from grids of points (numpy (rows, cols, 3)) turned into
smooth meshes, with Solidify (plate thickness) and Subdivision (rolled
edges) modifiers. The main shapes:

  shell     a patch of an ellipsoid: breastplates, pauldrons, helmets, tassets
  lathe     a surface of revolution (elliptical): limbs, cuffs, helmet domes
  tube      a round tube along a path: rims, piping, halo rings, straps
  edge      the points along one border of a shell (for a gold rim tube)
  gem       a faceted stone
Units are character units (about 1 m); shapes are placed in the local space
of the joint they are parented to.
"""

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector


def mesh_object(name, grid, mat, closed_u=False, cap=False, thickness=0.0, subsurf=2, smooth=True,
                tris=None):
    """A mesh from a (rows, cols, 3) grid of points; `closed_u` joins the last
    column to the first. `thickness` adds a Solidify (outward = against the
    normal side the grid winds to), `subsurf` levels of Subdivision."""
    grid = np.asarray(grid, dtype=float)
    rows, cols = grid.shape[:2]
    verts = [tuple(p) for p in grid.reshape(-1, 3)]
    faces = []
    cu = cols if closed_u else cols - 1
    for r in range(rows - 1):
        for c in range(cu):
            c2 = (c + 1) % cols
            faces.append((r * cols + c, r * cols + c2, (r + 1) * cols + c2, (r + 1) * cols + c))
    if cap and closed_u:
        for r in (0, rows - 1):
            centre = grid[r].mean(axis=0)
            verts.append(tuple(centre))
            k = len(verts) - 1
            for c in range(cols):
                c2 = (c + 1) % cols
                f = (r * cols + c2, r * cols + c, k) if r == 0 else (r * cols + c, r * cols + c2, k)
                faces.append(f)
    if tris:
        faces += tris
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if thickness:
        mod = obj.modifiers.new("solidify", "SOLIDIFY")
        mod.thickness = thickness
        mod.offset = -1
        mod.use_even_offset = True
        mod.use_quality_normals = True
    if subsurf:
        mod = obj.modifiers.new("subsurf", "SUBSURF")
        mod.levels = mod.render_levels = subsurf
    return obj


def ellipsoid(rx, ry, rz, u, v):
    """Point of an ellipsoid: u = azimuth from +Y toward +X, v = angle from the top (+Z)."""
    return np.stack([rx * np.sin(v) * np.sin(u), ry * np.sin(v) * np.cos(u), rz * np.cos(v)], axis=-1)


def shell_grid(radii, u_range, v_range, cols=18, rows=12, warp=None):
    rx, ry, rz = radii
    u = np.radians(np.linspace(u_range[0], u_range[1], cols))
    v = np.radians(np.linspace(v_range[0], v_range[1], rows))
    uu, vv = np.meshgrid(u, v)
    pts = ellipsoid(rx, ry, rz, uu, vv)
    if warp is not None:
        pts = warp(pts, uu, vv)
    return pts


def place(pts, at=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    m = Matrix.LocRotScale(Vector(at), _euler(rot), Vector(scale))
    a = np.asarray(pts, dtype=float)
    flat = a.reshape(-1, 3)
    out = flat @ np.array(m.to_3x3()).T + np.array(m.translation)
    return out.reshape(a.shape)


def _euler(rot):
    from mathutils import Euler
    return Euler(rot, "XYZ")


def shell(name, mat, radii, u_range, v_range, thickness=0.02, at=(0, 0, 0), rot=(0, 0, 0), cols=18, rows=12,
          warp=None, subsurf=2):
    """A curved plate: the ellipsoid patch between azimuths `u_range` and
    polar angles `v_range` (degrees), placed at `at` rotated by `rot`."""
    pts = place(shell_grid(radii, u_range, v_range, cols, rows, warp), at, rot)
    obj = mesh_object(name, pts, mat, thickness=thickness, subsurf=subsurf)
    obj["grid"] = pts.tolist()
    return obj


def edge(obj, side, lift=0.006):
    """Points along a border of a shell grid ('top', 'bottom', 'left', 'right'),
    lifted a little off the surface (for rims)."""
    g = np.array(obj["grid"])
    line = {"top": g[0], "bottom": g[-1], "left": g[:, 0], "right": g[:, -1]}[side]
    centre = g.reshape(-1, 3).mean(axis=0)
    out = line + (line - centre) / (np.linalg.norm(line - centre, axis=1)[:, None] + 1e-9) * lift
    return out


def lathe(name, mat, profile, at=(0, 0, 0), rot=(0, 0, 0), sx=1.0, sy=1.0, n=24, cap=True, subsurf=2,
          thickness=0.0, arc=None):
    """Surface of revolution around local Z: `profile` [(radius, z)], scaled
    by sx/sy (elliptical sections). `arc` (deg0, deg1) makes an open part."""
    if arc:
        a = np.radians(np.linspace(arc[0], arc[1], n))
    else:
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rings = []
    for r, z in profile:
        rings.append(np.stack([sx * r * np.sin(a), sy * r * np.cos(a), np.full_like(a, z)], axis=-1))
    pts = place(np.array(rings), at, rot)
    obj = mesh_object(name, pts, mat, closed_u=arc is None, cap=cap and arc is None, subsurf=subsurf,
                      thickness=thickness)
    obj["grid"] = pts.tolist()
    return obj


def tube(name, mat, points, radius, n=8, closed=False, subsurf=1, taper=None):
    """A tube of `radius` (or radius * taper(t)) along the points."""
    pts = np.asarray(points, dtype=float)
    count = len(pts)
    if closed:
        tangents = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tangents = np.gradient(pts, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None] + 1e-9
    ref = np.array([0.0, 0.0, 1.0]) if abs(tangents[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    normal = np.cross(tangents[0], ref)
    normal /= np.linalg.norm(normal)
    rings = []
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for i in range(count):
        t = tangents[i]
        normal = normal - t * normal.dot(t)  # parallel transport
        normal /= np.linalg.norm(normal) + 1e-9
        binormal = np.cross(t, normal)
        r = radius * (taper(i / max(count - 1, 1)) if taper else 1.0)
        rings.append(pts[i] + r * (np.cos(a)[:, None] * normal + np.sin(a)[:, None] * binormal))
    grid = np.array(rings)
    if closed:
        grid = np.concatenate([grid, grid[:1]], axis=0)
    obj = mesh_object(name, grid, mat, closed_u=True, cap=not closed, subsurf=subsurf)
    return obj


def arc_points(radius, a0, a1, n=24, at=(0, 0, 0), rot=(0, 0, 0), sx=1.0, sy=1.0):
    """Points of a circular arc in the local XY plane (degrees, from +Y toward +X)."""
    a = np.radians(np.linspace(a0, a1, n))
    pts = np.stack([sx * radius * np.sin(a), sy * radius * np.cos(a), np.zeros_like(a)], axis=-1)
    return place(pts, at, rot)


def gem(name, mat, radius, at=(0, 0, 0), rot=(0, 0, 0), depth=0.6, facets=8):
    """A cut stone, table toward local +Y."""
    a = np.linspace(0, 2 * math.pi, facets, endpoint=False)
    rings = [np.stack([radius * 0.55 * np.sin(a), np.full_like(a, radius * depth), radius * 0.55 * np.cos(a)], -1),
             np.stack([radius * np.sin(a), np.full_like(a, radius * depth * 0.4), radius * np.cos(a)], -1),
             np.stack([radius * 0.2 * np.sin(a), np.full_like(a, -radius * 0.2), radius * 0.2 * np.cos(a)], -1)]
    pts = place(np.array(rings), at, rot)
    return mesh_object(name, pts, mat, closed_u=True, cap=True, subsurf=0, smooth=False)


def sphere(name, mat, radius, at=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), rows=10, cols=16, subsurf=1):
    v = np.linspace(0.02, math.pi - 0.02, rows)
    u = np.linspace(0, 2 * math.pi, cols, endpoint=False)
    uu, vv = np.meshgrid(u, v)
    pts = ellipsoid(radius * scale[0], radius * scale[1], radius * scale[2], uu, vv)
    pts = place(pts, at, rot)
    return mesh_object(name, pts, mat, closed_u=True, cap=True, subsurf=subsurf)


def sheet(name, mat, rows, cols, thickness=0.012, subsurf=1):
    """A flat grid for cloth (positions set every frame by the renderer)."""
    grid = np.zeros((rows, cols, 3))
    grid[..., 0] = np.linspace(0, 1, cols)[None, :]
    grid[..., 2] = -np.linspace(0, 1, rows)[:, None]
    obj = mesh_object(name, grid, mat, thickness=thickness, subsurf=subsurf)
    me = obj.data
    uv = me.uv_layers.new(name="UVMap")  # u across, v down (0 = the anchored edge)
    coords = []
    for poly in me.polygons:
        for vi in poly.vertices:
            coords += [(vi % cols) / (cols - 1), 1 - (vi // cols) / (rows - 1)]
    uv.data.foreach_set("uv", coords)
    mod = obj.modifiers.get("solidify")
    if mod:
        mod.offset = 0
    return obj
