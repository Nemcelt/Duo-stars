"""Pump (1x2, 4 directions, pumping from south to north), after the base
game's: a bolted bell flange at each end, two ribbed copper hoses side by side
arching from each bell into a twin cylinder block in the middle, each cylinder
open on a long window. Behind the window bars the fluid runs north: a white
moving part tinted by the fluid in game (fluid_animation, runtime tint); the
bars are the glass_pictures. A drive gear turns on the side (coupling).

Tiers: 1 steel and amber; 2 bronze clamps; 3 blue lights and a sight port;
4 titanium armour on the block; 5 gold window rims and violet conduits;
6 cryonite crystals on the block.
"""

import math

from . import kit

FRAMES = 16
L = 1.8  # footprint length (y), the collision box
PZ = 0.21  # pipe axis height
CYL_X = 0.16  # the two cylinders
SLOT = 0.075  # half width of the windows


def white_fluid():
    return kit.H["material"]("fam_fluid_white", (0.9, 0.9, 0.9), 0.0, 0.25, noise=0.2)


def hose(m, points, r, mat, step=0.045):
    """A ribbed hose along a smooth curve through `points` (Catmull-Rom)."""
    pts = [points[0]] + list(points) + [points[-1]]
    curve = []
    for i in range(1, len(pts) - 2):
        a, b, c, d = pts[i - 1:i + 3]
        for k in range(12):
            u = k / 12
            curve.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * u * u
                                      + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * u ** 3) for j in range(3)))
    curve.append(tuple(points[-1]))
    out, left = [curve[0]], step  # even steps along it
    for a, b in zip(curve, curve[1:]):
        length = math.dist(a, b)
        done = 0.0
        while length - done >= left:
            done += left
            out.append(tuple(a[j] + (b[j] - a[j]) * done / length for j in range(3)))
            left = step
        left -= length - done
    out.append(curve[-1])
    dark = m.p["dark_steel"]
    for k, (a, b) in enumerate(zip(out, out[1:])):
        if math.dist(a, b) < 0.005:
            continue
        e = tuple(a[j] + (b[j] - a[j]) * 1.15 for j in range(3))
        m.rod(a, e, r if k % 2 else r * 0.84, mat if k % 2 else dark, vertices=20)


def cylinders(m, y0, y1, z):
    """The twin cylinder block from y0 to y1, its top at z: windows on the top,
    the running fluid (anim "fluid") and the window bars (anim "glass")."""
    p, t = m.p, m.tier
    mid, length = (y0 + y1) / 2, y1 - y0
    m.box((0.62, length, 0.06), (0, mid, 0.09), p["dark_steel"], 0.02)
    m.box((0.6, length - 0.06, z - 0.2), (0, mid, 0.1 + (z - 0.2) / 2), p["frame"], 0.03)
    for x in (-0.27, 0.0, 0.27):  # painted beams beside the windows
        m.box((0.32 - 2 * SLOT if x == 0 else 0.09, length, 0.16), (x, mid, z - 0.08), p["paint"], 0.03)
    for y in (y0 + 0.05, y1 - 0.05):
        m.box((0.64, 0.11, 0.2), (0, y, z - 0.08), p["trim"] if t >= 2 else p["dark_steel"], 0.03)
        for x in (-0.26, 0.0, 0.26):
            m.sphere(0.018, (x, y, z + 0.02), p["steel"])
    for sx in (-1, 1):
        m.box((2 * SLOT + 0.02, length - 0.18, 0.02), (sx * CYL_X, mid, z - 0.13), p["black"], 0.0)
        if t >= 5:
            for d in (-1, 1):
                m.box((0.014, length - 0.2, 0.014), (sx * CYL_X + d * (SLOT + 0.006), mid, z + 0.004), p["gold"], 0.003)
    # the fluid: white blobs running north in both windows, one spacing per loop
    mat = white_fluid()
    m.anim("fluid", "color", FRAMES)
    slot = length - 0.22
    s0, n = mid - slot / 2, 3
    for f, g in enumerate(m.frame_groups("fluid")):
        with m.under(g):
            for sx in (-1, 1):
                m.box((2 * SLOT, slot, 0.02), (sx * CYL_X, mid, z - 0.1), mat, 0.0)
                for k in range(n):
                    u = (k + f / FRAMES + (0.5 if sx > 0 else 0)) % n / n
                    grow = min(1.0, 6 * u, 6 * (1 - u))
                    m.sphere(0.06 * grow + 0.004, (sx * CYL_X, s0 + slot * u, z - 0.09), mat, scale=(1, 1.3, 0.55))
    glass = m.anim("glass", "color", 1)
    with m.under(glass):
        for sx in (-1, 1):
            for k in range(2):
                m.box((2 * SLOT + 0.03, 0.022, 0.02), (sx * CYL_X, s0 + slot * (k + 1) / 3, z - 0.01), p["dark_steel"], 0.004)


def bell(m, y, sign, r=0.2):
    """A bell flange at the pipe end y, narrowing towards the machine."""
    p, t = m.p, m.tier
    m.cyl(r, 0.06, (0, y - sign * 0.03, PZ), p["trim"] if t >= 2 else p["steel"], axis="y", vertices=32)
    m.cyl(0.15, 0.02, (0, y, PZ), p["black"], axis="y", vertices=24)
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.sphere(0.014, (0.175 * math.cos(a), y - sign * 0.065, PZ + 0.175 * math.sin(a)), p["dark_steel"])
    m.cyl(0.16, 0.16, (0, y - sign * 0.13, PZ), p["pipe"], axis="y", vertices=32)
    m.sphere(0.2, (0, y - sign * 0.24, PZ + 0.02), p["pipe"], scale=(1.15, 0.8, 0.95))


def build(m):
    p, t = m.p, m.tier
    z = 0.52
    m.box((0.56, L - 0.3, 0.06), (0, 0, 0.03), p["dark_steel"], 0.02)
    for sign in (-1, 1):
        bell(m, sign * (L / 2 - 0.02), sign)
        for sx in (-1, 1):
            hose(m, [(sx * 0.12, sign * 0.6, 0.28), (sx * 0.17, sign * 0.66, 0.46), (sx * 0.17, sign * 0.5, 0.58),
                     (sx * CYL_X, sign * 0.34, 0.5), (sx * CYL_X, sign * 0.26, 0.44)], 0.105, p["copper"])
    cylinders(m, -0.3, 0.3, z)
    # the side pipe on the west, the drive gear on the east
    m.pipe_path([(-0.34, -0.55, 0.14), (-0.36, -0.3, 0.14), (-0.36, 0.3, 0.14), (-0.3, 0.55, 0.18)], 0.03, p["silver"])
    m.box((0.08, 0.34, 0.12), (0.32, 0.0, 0.14), p["dark_steel"], 0.02)
    coupling = m.spin("coupling", FRAMES, axis="x", turns=1 / 4, location=(0.38, 0.0, 0.2))
    with m.under(coupling):
        m.gear(12, 0.14, 0.04, (0, 0, 0), p["steel"], rotation=(0, math.pi / 2, 0))
        m.cyl(0.04, 0.06, (0, 0, 0), p["paint"], axis="x", vertices=16)
    m.box((0.05, 0.16, 0.01), (0, 0.0, z + 0.005), p["hazard"], 0.002)
    m.status_lights([(0.2, -0.31, 0.36), (-0.2, -0.31, 0.36)], r=0.022)
    if t >= 3:
        m.sight_port((-0.3, 0.0, 0.32), r=0.05, facing=(-1, 0, 0))
        for y in (-0.25, 0.25):
            m.sphere(0.022, (0, y, z + 0.03), p["light"])
    if t >= 4:
        for sx in (-1, 1):
            m.box((0.02, 0.36, 0.12), (sx * 0.32, 0, z - 0.09), p["titanium"], 0.008)
    if t >= 5:
        m.conduits([[(sx * 0.33, -0.28, z - 0.02), (sx * 0.33, 0.28, z - 0.02)] for sx in (-1, 1)], r=0.018)
    if t >= 6:
        m.crystals((0, 0.0, z), count=3, size=0.18, seed=4)


FAMILY = {"key": "pump", "build": build, "directions": 4, "icon_view": (0, 45)}
