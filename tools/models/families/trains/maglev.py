"""The Maglev train, "the Arrow" (owner's choice, 2026-12-23): locomotive, cargo
and fluid wagon on magnetic shoes that float over our rails, and its charging
post. Families: maglev_locomotive, maglev_cargo_wagon, maglev_fluid_wagon,
maglev_charger. Same frame of reference as the package: tiles, front to +Y,
rails at x = +-GAUGE, 7 tiles from one car to the next.

The bodies are lofted hulls (class Hull): superellipse sections along y, on
which windows, stripes and hatches are laid as skins.
"""

import math

import bmesh
import bpy
import numpy as np

from families import kit, trains
from families.trains import duo_badge, render_body, rotated, sloped

GLOW = (0.03, 0.36, 1.0)


def palette(m):
    p = trains.materials(m)
    mat = kit.H["material"]
    p["field"] = mat("maglev_field", (0.02, 0.15, 0.4), 0.0, 0.3, glow=(0.12, 0.55, 1.0), cold=(0.02, 0.16, 0.42),
                     emit=(GLOW, 1.25))
    p["cell"] = mat("maglev_cell", (0.10, 0.6, 0.75), 0.0, 0.15, glow=(0.30, 0.95, 0.9), cold=(0.03, 0.30, 0.28),
                    emit=((0.03, 0.75, 0.62), 0.55))
    p["canopy"] = mat("maglev_canopy", (0.02, 0.03, 0.045), 0.2, 0.06, coat=(0.5, 0.8, 1.0))
    p["shell"] = mat("maglev_shell", (0.80, 0.82, 0.85), 0.25, 0.32, noise=0.1)
    p["graphite"] = mat("maglev_graphite", (0.055, 0.06, 0.07), 0.5, 0.42, noise=0.15)
    return p


# ---------------------------------------------------------------- lofted hulls

def _hermite(ys, vs, y):
    """Monotone cubic through (ys, vs): no overshoot between keys."""
    ys, vs = np.array(ys, float), np.array(vs, float)
    h, d = np.diff(ys), np.diff(vs) / np.diff(ys)
    t = np.zeros(len(ys))
    t[0], t[-1] = d[0], d[-1]
    for k in range(1, len(ys) - 1):
        t[k] = 0 if d[k - 1] * d[k] <= 0 else 2 * d[k - 1] * d[k] / (d[k - 1] + d[k])
    k = int(np.clip(np.searchsorted(ys, y) - 1, 0, len(h) - 1))
    s = (y - ys[k]) / h[k]
    return ((1 + 2 * s) * (1 - s) ** 2 * vs[k] + s * (1 - s) ** 2 * h[k] * t[k]
            + s * s * (3 - 2 * s) * vs[k + 1] + s * s * (s - 1) * h[k] * t[k + 1])


class Hull:
    """A body lofted along y. keys: (y, width, z bottom, z top, top roundness, bottom roundness):
    roundness 2 is an ellipse, larger is boxier. x: centre."""

    def __init__(self, keys, x=0.0, linear=False):
        self.keys = sorted(keys)
        self.x = x
        self.linear = linear

    def at(self, y):
        ys = [k[0] for k in self.keys]
        if self.linear:
            return [float(np.interp(y, ys, [k[i] for k in self.keys])) for i in range(1, 6)]
        return [float(_hermite(ys, [k[i] for k in self.keys], y)) for i in range(1, 6)]

    def point(self, y, angle, off=0.0):
        """Surface point: angle 0 = +x side, 90 = top, 180 = -x side, 270 = bottom."""
        w, z0, z1, top, bottom = self.at(y)
        a = math.radians(angle)
        c, s = math.cos(a), math.sin(a)
        e = 2 / (top if s >= 0 else bottom)
        rx, rz = w / 2 + off, (z1 - z0) / 2 + off
        return (self.x + math.copysign(abs(c) ** e, c) * rx, y, (z0 + z1) / 2 + math.copysign(abs(s) ** e, s) * rz)


def _mesh(m, name, rows, mat, closed, caps, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    grid = [[bm.verts.new(v) for v in row] for row in rows]
    n = len(rows[0])
    for a, b in zip(grid, grid[1:]):
        for k in range(n if closed else n - 1):
            j = (k + 1) % n
            bm.faces.new((a[k], a[j], b[j], b[k]))
    if caps:
        bm.faces.new(grid[0][::-1])
        bm.faces.new(grid[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return kit.H["finish"](obj, mat, 0, smooth=smooth)


def hull(m, h, mat, y0=None, y1=None, steps=70, n=72, off=0.0):
    y0 = h.keys[0][0] if y0 is None else y0
    y1 = h.keys[-1][0] if y1 is None else y1
    rows = [[h.point(y, 360 * k / n, off) for k in range(n)] for y in np.linspace(y0, y1, steps)]
    return _mesh(m, "hull", rows, mat, True, True)


def patch(m, h, mat, y0, y1, a0, a1, off=0.012, steps=30, n=24, slant=0.0):
    """A skin over part of the hull (window, stripe): y0..y1, angles a0..a1 (`slant`: y shift
    from one edge to the other)."""
    rows = []
    for y in np.linspace(y0, y1, steps):
        row = []
        for k in range(n):
            t = k / (n - 1)
            row.append(h.point(min(max(y + slant * t, h.keys[0][0]), h.keys[-1][0]), a0 + (a1 - a0) * t, off))
        rows.append(row)
    return _mesh(m, "patch", rows, mat, False, False)


def both(m, h, mat, y0, y1, a0, a1, **kw):
    patch(m, h, mat, y0, y1, a0, a1, **kw)
    patch(m, h, mat, y0, y1, 180 - a0, 180 - a1, **kw)


def band(m, h, mat, y0, y1, f0, f1, off=0.012, steps=80):
    """A stripe along both sides between two heights (-1 = bottom, 0 = waist, 1 = top)."""
    for side in (1, -1):
        rows = []
        for y in np.linspace(y0, y1, steps):
            _, _, _, top, bottom = h.at(y)
            row = []
            for f in np.linspace(f0, f1, 8):
                a = math.degrees(math.asin(math.copysign(abs(f) ** ((top if f >= 0 else bottom) / 2), f)))
                row.append(h.point(y, a if side > 0 else 180 - a, off))
            rows.append(row)
        _mesh(m, "band", rows, mat, False, False)


def seam(m, h, y, mat=None, a0=-25, a1=205, w=0.022):
    patch(m, h, mat or m.p["graphite"], y - w / 2, y + w / 2, a0, a1, off=0.006, steps=2, n=60)


# ---------------------------------------------------------------- the running gear and the battery

def magnets(m, y0, y1, z=0.12, width=0.34, height=0.12):
    """The shoes floating over both rails: a dark casing, the blue field under it."""
    p = m.p
    length, yc = y1 - y0, (y0 + y1) / 2
    for sx in (-1, 1):
        m.box((width, length, height), (sx * trains.GAUGE, yc, z + height / 2 + 0.03), p["graphite"], 0.03)
        m.box((width + 0.05, length - 0.12, 0.06), (sx * trains.GAUGE, yc, z + 0.02), p["field"], 0.02)


def cells(m, centre, count, along="y", r=0.09, length=0.34, gap=0.05, casing=True):
    """A row of battery cells lying across the train, lit at their waist."""
    p = m.p
    x, y, z = centre
    for k in range(count):
        d = (k - (count - 1) / 2) * (2 * r + gap)
        c = (x, y + d, z) if along == "y" else (x + d, y, z)
        axis = "x" if along == "y" else "y"
        m.cyl(r, length, c, p["graphite"], axis=axis, vertices=24)
        m.cyl(r + 0.006, length * 0.55, c, p["cell"], axis=axis, vertices=24, bevel=0)
        m.cyl(r * 0.55, length + 0.05, c, p["steel"], axis=axis, vertices=16, bevel=0)


# ---------------------------------------------------------------- the vehicles

def skirt(m, y0, y1, nose=False):
    keys = [(y0, 1.34, 0.17, 0.52, 6, 6), (y1 - (0.9 if nose else 0.01), 1.34, 0.17, 0.52, 6, 6)]
    if nose:
        keys.append((y1, 0.5, 0.22, 0.45, 4, 4))
    else:
        keys.append((y1, 1.34, 0.17, 0.52, 6, 6))
    hull(m, Hull(keys), m.p["graphite"], steps=40)
    magnets(m, y0 + 0.25, y1 - (0.95 if nose else 0.25))


SECTION = (1.56, 0.36, 1.40, 2.9, 7)


def loco(m):
    p = palette(m)
    w, z0, z1, a, b = SECTION
    h = Hull([(-3.22, w - 0.06, z0, z1 - 0.03, a, b), (-3.1, w, z0, z1, a, b), (0.2, w, z0, z1, a, b),
              (1.0, w - 0.02, z0, z1 - 0.03, a, b), (1.7, w - 0.16, z0, z1 - 0.2, 2.7, b),
              (2.4, w - 0.5, z0 - 0.02, 0.92, 2.5, 5), (2.95, w - 0.92, z0 - 0.04, 0.68, 2.3, 4),
              (3.28, 0.22, 0.36, 0.5, 2.1, 3)])
    hull(m, h, p["tint"], steps=110, n=96)
    skirt(m, -3.15, 3.0, nose=True)
    patch(m, h, p["canopy"], 1.12, 2.12, 38, 142, off=0.014, steps=40, n=40)  # wrap-round windscreen
    patch(m, h, p["graphite"], 1.0, 1.12, 34, 146, off=0.012, n=40, steps=4)
    band(m, h, p["shell"], -3.1, 2.8, -0.66, -0.26)  # white belt
    band(m, h, p["amber"], -3.1, 2.7, -0.24, -0.12)  # Duo line
    both(m, h, p["headlamp"], 2.42, 2.85, 14, 40, off=0.012)
    for y in (-2.3, -0.7, 0.75):
        seam(m, h, y)
    # roof: the battery bay, two flush coolers
    m.box((0.62, 1.3, 0.07), (0, -1.5, z1 + 0.0), p["graphite"], 0.03)
    cells(m, (0, -1.5, z1 + 0.05), 5, r=0.085, length=0.46, gap=0.055)
    for y in (-2.72, -0.2):
        m.box((0.6, 0.5, 0.05), (0, y, z1 + 0.0), p["dark_steel"], 0.02)
        for k in range(6):
            m.box((0.52, 0.03, 0.03), (0, y - 0.19 + k * 0.076, z1 + 0.03), p["steel"], 0.004)
    m.box((0.05, 0.5, 0.12), (0, 0.55, z1 + 0.05), p["tint"], 0.02)  # antenna fin
    for sx in (-1, 1):
        duo_badge(m, (sx * (w / 2 + 0.012), -1.5, 0.98), sx, r=0.1)
    # rear end: a gangway frame and the tail lamps
    hull(m, Hull([(-3.29, 1.1, 0.48, 1.2, 3, 6), (-3.2, 1.22, 0.42, 1.28, 3, 6)]), p["graphite"], steps=2)
    m.box((0.62, 0.03, 0.5), (0, -3.29, 0.8), p["dark_steel"], 0.02)
    for sx in (-1, 1):
        m.box((0.16, 0.03, 0.06), (sx * 0.44, -3.29, 1.02), p["tail"], 0.01)


def wagon_hull():
    w, z0, z1, a, b = SECTION
    return Hull([(-3.22, w - 0.06, z0, z1 - 0.03, a, b), (-3.1, w, z0, z1, a, b), (3.1, w, z0, z1, a, b),
                 (3.22, w - 0.06, z0, z1 - 0.03, a, b)])


def bellows(m, z1):
    """Gangway rings closing the gap between two cars."""
    p = m.p
    for sy in (-1, 1):
        for k in range(3):
            y = sy * (3.24 + k * 0.075)
            hull(m, Hull([(y - 0.028, 1.22, 0.42, z1 - 0.12, 3, 6), (y + 0.028, 1.22, 0.42, z1 - 0.12, 3, 6)]),
                 p["graphite"], steps=2)


def cargo(m):
    p = palette(m)
    w, z0, z1, a, b = SECTION
    h = wagon_hull()
    hull(m, h, p["tint"], steps=60, n=96)
    skirt(m, -3.15, 3.15)
    bellows(m, z1)
    band(m, h, p["shell"], -3.1, 3.1, -0.66, -0.26)
    band(m, h, p["amber"], -3.1, 3.1, -0.24, -0.12)
    for y in (-2.05, 0.0, 2.05):  # three flush roof hatches
        patch(m, h, p["graphite"], y - 0.86, y + 0.86, 47, 133, off=0.008, n=40)
        for sx in (0, 1):
            patch(m, h, p["tint"], y - 0.81, y + 0.81, 49.5 + sx * 41.5, 89 + sx * 41.5, off=0.022, n=24)
        m.box((0.26, 0.06, 0.03), (0, y, z1 + 0.025), p["amber"], 0.008)
    for y in (-1.02, 1.02):
        seam(m, h, y)
    for sx in (-1, 1):
        duo_badge(m, (sx * (w / 2 + 0.012), 0, 0.98), sx, r=0.1)


def tank(m):
    p = palette(m)
    skirt(m, -3.15, 3.15)
    m.box((1.44, 6.2, 0.1), (0, 0, 0.5), p["graphite"], 0.03)
    h = Hull([(-3.02, 0.5, 0.75, 1.15, 2, 2), (-2.8, 1.16, 0.55, 1.36, 2.1, 2.1), (-2.4, 1.42, 0.5, 1.42, 2.2, 2.4),
              (2.4, 1.42, 0.5, 1.42, 2.2, 2.4), (2.8, 1.16, 0.55, 1.36, 2.1, 2.1), (3.02, 0.5, 0.75, 1.15, 2, 2)])
    hull(m, h, p["shell"], steps=80, n=96)
    bellows(m, 0.92)
    patch(m, h, p["tint"], -1.25, 1.25, -20, 200, off=0.012, n=72)
    for y in (-2.2, -1.3, 1.3, 2.2):
        patch(m, h, p["graphite"], y - 0.045, y + 0.045, -20, 200, off=0.03, n=72, steps=2)
    patch(m, h, p["amber"], -0.05, 0.05, -20, 200, off=0.02, n=72, steps=2)
    for y in (-1.75, 1.75):  # filling caps
        m.cyl(0.2, 0.08, (0, y, 1.44), p["dark_steel"], vertices=32)
        m.cyl(0.13, 0.06, (0, y, 1.5), p["steel"], vertices=24)


# ---------------------------------------------------------------- the charging post (3 x 3)

def post(m):
    """Faces south; the current jumps to the parked train from the coil head. Low at the back
    so that nothing sticks out of its box (back edge + height)."""
    p = palette(m)
    m.box((2.86, 2.72, 0.14), (0, -0.07, 0.07), p["dark_steel"], 0.04)
    m.box((2.7, 2.56, 0.05), (0, -0.07, 0.16), p["deck"], 0.02)
    for sx in (-1, 1):
        m.box((0.16, 2.6, 0.03), (sx * 1.27, -0.07, 0.19), p["hazard"], 0.004)
    # battery rack: eight slots, four charged
    m.box((2.2, 0.92, 0.42), (0, -0.72, 0.38), p["graphite"], 0.05)
    m.box((2.26, 0.98, 0.08), (0, -0.72, 0.24), p["amber"], 0.02)
    for k in range(6):
        x = -0.9 + k * 0.36
        m.cyl(0.14, 0.7, (x, -0.72, 0.62), p["dark_steel"], axis="y", vertices=28)
        m.cyl(0.147, 0.4, (x, -0.72, 0.62), p["cell"] if k < 4 else p["steel"], axis="y", vertices=28, bevel=0)
        m.cyl(0.08, 0.78, (x, -0.72, 0.62), p["steel"], axis="y", vertices=16)
    # transformer, coolers and the coil head
    m.box((1.0, 0.8, 0.44), (-0.68, 0.24, 0.40), p["steel"], 0.05)
    for k in range(7):
        m.box((0.05, 0.7, 0.14), (-1.04 + k * 0.12, 0.24, 0.68), p["dark_steel"], 0.008)
    m.cyl(0.52, 0.2, (0.62, 0.15, 0.26), p["graphite"], vertices=48)
    for k in range(4):
        m.torus(0.36, 0.055, (0.62, 0.15, 0.40 + k * 0.088), p["copper"])
    m.cyl(0.24, 0.42, (0.62, 0.15, 0.5), p["graphite"], vertices=40)
    m.torus(0.42, 0.05, (0.62, 0.15, 0.745), p["titanium"])
    m.cyl(0.36, 0.06, (0.62, 0.15, 0.745), p["field"], vertices=40)
    m.cyl(0.13, 0.1, (0.62, 0.15, 0.77), p["titanium"], vertices=32)
    m.pipe_path([(-0.2, 0.2, 0.52), (0.04, 0.2, 0.52), (0.04, 0.2, 0.34), (0.2, 0.2, 0.34)], 0.05, p["copper"])
    for sx in (-1, 1):  # front posts with status lamps
        m.box((0.2, 0.2, 0.6), (sx * 1.24, -1.22, 0.44), p["paint"], 0.03)
        m.box((0.12, 0.03, 0.26), (sx * 1.24, -1.33, 0.5), p["field"], 0.01)
    m.point("light", (0.62, 0.15, 0.8))


def render(stage, m, half=False):
    """Every set of a vehicle: body, mask, shadow and lights (the field and the
    battery shine by themselves). No bogie: it has no wheels."""
    m.bogie_groups = []
    body = stage.meshes()
    parts = {}
    sets = (("r", rotated(stage, 128 if half else 256, half), 32), ("s", sloped(stage, 2 if half else 4), 20))
    for prefix, poses, per_file in sets:
        parts.update(render_body(stage, m, prefix, poses, body, body, per_file, lights=True))
    return {"parts": parts, "half": half}
