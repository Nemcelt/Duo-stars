"""Personal equipment of the tier lines: one model per piece, drawn after the
base game's icon so that it reads at once, the tier colour on its painted parts
(owner's choice, 2026-12-30). Icons and research pictures of the six tiers,
named after the line (prototypes/tiers/lines.lua, `pictured`)."""
import math

import bmesh
import bpy
from mathutils import Euler, Vector

from families import kit
from . import P, mat, lit, picture, group, prism, slab, tube, rim, light, glow_light, rounded_rect

TIERS = range(1, 7)
GLOW = {1: (1.0, 0.62, 0.10), 2: (1.0, 0.13, 0.06), 3: (0.10, 0.42, 1.0), 4: (0.16, 1.0, 0.18), 5: (0.55, 0.16, 1.0),
        6: (0.72, 0.80, 0.95)}
PAINT = {1: (0.85, 0.47, 0.03), 2: (0.62, 0.035, 0.022), 3: (0.03, 0.17, 0.70), 4: (0.06, 0.42, 0.06),
         5: (0.27, 0.05, 0.60), 6: (0.018, 0.020, 0.028)}


def look(m):
    p = dict(P(m))
    t = m.tier
    p["tier"] = mat(f"eq_paint_{t}", PAINT[t], 0.25, 0.36, noise=0.10)
    p["edge"] = p["silver"] if t == 6 else p["steel"]
    p["rubber"] = mat("eq_rubber", (0.03, 0.03, 0.034), 0.0, 0.5)
    p["cover"] = mat("eq_cover", (0.50, 0.52, 0.55), 0.7, 0.35, noise=0.1)
    p["strap"] = mat("eq_strap", (0.42, 0.24, 0.10), 0.0, 0.65, noise=0.25)
    p["hide"] = mat("eq_hide", (0.13, 0.085, 0.05), 0.0, 0.7, noise=0.3)
    p["glow"] = lit(f"eq_glow_{t}", GLOW[t], 1.2)
    p["green"] = lit("eq_green", (0.12, 1.0, 0.10), 1.2)
    return p


def ribbon(m, points, width, thick, material, closed=False):
    """A strap: a flat band through (y, z) points, `width` along x."""
    n = len(points)
    mesh = bpy.data.meshes.new("ribbon"); bm = bmesh.new(); rows = []
    for k in range(n):
        a = Vector(points[(k - 1) % n] if closed or k else points[k]); b = Vector(points[(k + 1) % n] if closed or k < n - 1 else points[k])
        d = (b - a).normalized(); nrm = Vector((-d.y, d.x)) * thick / 2; c = Vector(points[k])
        rows.append([bm.verts.new((sx * width / 2, *(c + s * nrm))) for sx, s in ((-1, 1), (1, 1), (1, -1), (-1, -1))])
    for k in range(n if closed else n - 1):
        r, q = rows[k], rows[(k + 1) % n]
        for i in range(4):
            j = (i + 1) % 4; bm.faces.new((r[i], r[j], q[j], q[i]))
    if not closed:
        bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new("ribbon", mesh); bpy.context.scene.collection.objects.link(obj)
    return kit.H["finish"](obj, material, 0.008)


def arc(cy, cz, ry, rz, a0, a1, n=20):
    return [(cy + ry * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


class limb(group):
    """A frame whose z runs from p0 to p1 (self.length long)."""
    def __init__(self, m, p0, p1):
        d = Vector(p1) - Vector(p0); self.length = d.length
        super().__init__(m, p0, d.to_track_quat("Z", "Y").to_euler())

    def __enter__(self):
        super().__enter__(); return self.length


# ---------------------------------------------------------------- battery

@picture("battery-equipment", (-38, 42), TIERS)
def battery(m):
    p = look(m); n = min(m.tier, 3)
    L, W, H = 0.98, 0.42, 0.62
    D = n * W
    red = mat("eq_red", (0.75, 0.02, 0.015), 0, 0.3); blue = mat("eq_blue", (0.03, 0.20, 0.75), 0, 0.3)
    for k in range(n):
        y = -D / 2 + W * (k + 0.5)
        slab(m, L, W - 0.015, H, (0, y, 0), p["rubber"], r=W / 2 - 0.01, bevel=0.02)
        slab(m, L - 0.1, W - 0.11, 0.02, (0, y, H - 0.005), p["cover"], r=W / 2 - 0.06, bevel=0.005)
        tube(m, [(a, y + b, H) for a, b in rounded_rect(L - 0.05, W - 0.065, W / 2 - 0.035, 8)], 0.03, p["rubber"], closed=True, resolution=3)
        for x, c in ((-0.27, red), (0.27, blue)):
            m.cyl(0.125, 0.09, (x, y, H + 0.045), c, bevel=0.02)
            m.cyl(0.07, 0.07, (x, y, H + 0.115), p["gold"], vertices=6, bevel=0.012)
    slab(m, L + 0.05, D + 0.05, 0.36, (0, 0, 0.13), p["tier"], r=W / 2 + 0.012, bevel=0.015)
    y = -D / 2 - 0.07
    m.box((0.42, 0.15, 0.56), (-0.2, y, 0.33), p["cover"], 0.03)
    m.box((0.31, 0.03, 0.45), (-0.2, y - 0.075, 0.33), p["rubber"], 0.01)
    h = 0.41 / n
    for k in range(n):
        m.box((0.26, 0.03, h - 0.035), (-0.2, y - 0.09, 0.33 - 0.205 + h * (k + 0.5)), p["green"], 0.008)
    rim(m, 60)


# ---------------------------------------------------------------- solar panel

@picture("solar-panel-equipment", (20, 48), TIERS)
def solar(m):
    p = look(m)
    cell = mat("eq_cell", (0.02, 0.23, 0.50), 0.35, 0.18, coat=(0.5, 0.8, 1.0))
    line = mat("eq_cell_line", (0.004, 0.05, 0.13), 0.2, 0.4)
    c = 0.27
    def octagon(w, d, c): return [(w, d - c), (w - c, d), (c - w, d), (-w, d - c), (-w, c - d), (c - w, -d), (w - c, -d), (w, c - d)]
    prism(octagon(0.74, 0.56, c), 0, 0.10, (0, 0, 0), p["rubber"], bevel=0.02)
    prism(octagon(0.68, 0.50, c * 0.93), 0.05, 0.115, (0, 0, 0), cell, bevel=0.004)
    pts = octagon(0.71, 0.53, c * 0.97)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        with limb(m, (*a, 0.10), (*b, 0.10)) as l:
            m.box((0.10, 0.10, l + 0.02), (0, 0, l / 2), p["tier"], 0.022)
    for a in pts:
        m.cyl(0.066, 0.135, (*a, 0.105), p["edge"], vertices=20, bevel=0.015)
    for k in range(-2, 3):  # slats, and the thin lines of the cells between them
        y = k * 0.168; half = min(0.67, 0.67 - max(0, abs(y) - 0.24))
        m.box((2 * half, 0.034, 0.05), (0, y, 0.125), p["edge"], 0.008)
    for k in range(-3, 4):
        x = k * 0.17; half = min(0.48, 0.48 - max(0, abs(x) - 0.43))
        m.box((0.012, 2 * half, 0.004), (x, 0, 0.117), line, 0)
    light(m, "AREA", (-1.4, 1.6, 1.6), 30, (0.85, 0.95, 1), 1.0)
    rim(m, 40)


# ---------------------------------------------------------------- shield

def bubble(name, color, edge, centre):
    """See-through energy: bright at the edge, clear in the middle."""
    x = bpy.data.materials.new(name); x.use_nodes = True
    nt = x.node_tree; nt.nodes.clear(); N = nt.nodes.new; K = nt.links.new
    out = N("ShaderNodeOutputMaterial"); mix = N("ShaderNodeMixShader"); tr = N("ShaderNodeBsdfTransparent"); em = N("ShaderNodeEmission")
    em.inputs[0].default_value = (*color, 1); em.inputs[1].default_value = 1.0
    lw = N("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.5
    ramp = N("ShaderNodeMapRange"); ramp.inputs[1].default_value = 0.35; ramp.inputs[2].default_value = 0.95
    ramp.inputs[3].default_value = centre; ramp.inputs[4].default_value = edge
    K(lw.outputs[1], ramp.inputs[0]); K(ramp.outputs[0], mix.inputs[0]); K(tr.outputs[0], mix.inputs[1]); K(em.outputs[0], mix.inputs[2]); K(mix.outputs[0], out.inputs[0])
    return x


SHIELD_VIEW = (-32, 45)


@picture("energy-shield-equipment", SHIELD_VIEW, TIERS)
def shield(m):
    p = look(m); t = m.tier; g = GLOW[t]
    with group(m, (0, 0, -0.02), (0, 0, 0)):
        slab(m, 0.84, 0.62, 0.26, (0, 0, -0.13), p["hide"], r=0.09, bevel=0.03)
        slab(m, 0.87, 0.65, 0.07, (0, 0, -0.035), p["tier"], r=0.10, bevel=0.012)
        for x in (-0.33, 0.33):
            for y in (-0.22, 0.22):
                m.cyl(0.035, 0.03, (x, y, 0.135), p["edge"], vertices=6, bevel=0.006)
        m.cyl(0.26, 0.08, (0, 0, 0.15), p["cover"], vertices=48, bevel=0.02)
        m.torus(0.225, 0.045, (0, 0, 0.20), p["edge"])
        m.sphere(0.215, (0, 0, 0.23), p["glow"])
        for x in (-0.12, 0.12):  # belt loops
            m.box((0.07, 0.04, 0.2), (x, -0.325, 0.0), p["edge"], 0.01)
        with group(m, (0.50, -0.06, -0.02), (0, 0, 0)):  # buckle
            for y in (-0.1, 0.1): m.box((0.17, 0.045, 0.05), (0, y, 0), p["edge"], 0.01)
            for x in (-0.065, 0.065): m.box((0.045, 0.24, 0.05), (x, 0, 0), p["edge"], 0.01)
    R = 0.69
    m.sphere(R, (0, 0, 0.12), bubble(f"eq_bubble_{t}", tuple(0.75 * v for v in g), 0.9, 0.12))
    line = bubble(f"eq_lattice_{t}", g, 0.75, 0.45)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    yaw, pitch = SHIELD_VIEW; a = math.radians(yaw)
    eye = Vector((0, -math.cos(math.radians(pitch)), math.sin(math.radians(pitch)))); eye.rotate(Euler((0, 0, -a)))
    for e in bm.edges:  # honeycomb, on the far side only
        q = [f.calc_center_median().normalized() for f in e.link_faces]
        if (q[0] + q[1]).normalized().dot(eye) < 0.05:
            m.rod(*(tuple(R * 0.985 * v + Vector((0, 0, 0.12))) for v in q), 0.011, line, vertices=6)
    bm.free()
    glow_light(m, (0, -0.1, 0.62), g, 10)
    rim(m, 40)


# ---------------------------------------------------------------- laser

@picture("personal-laser-defense-equipment", (-48, 32), TIERS)
def laser(m):
    p = look(m); red = lit("eq_laser", (1.0, 0.05, 0.02), 1.3)
    ribbon(m, arc(0.10, -0.46, 0.40, 0.48, 4, 176), 0.66, 0.11, p["hide"])        # shoulder pad
    for x in (-0.31, 0.31):
        tube(m, [(x, y, z) for y, z in arc(0.10, -0.46, 0.45, 0.53, 4, 176)], 0.028, p["strap"], resolution=3)
    for y in (-0.33, 0.53):
        m.box((0.40, 0.05, 0.10), (0, y, -0.40), p["edge"], 0.015)
    with group(m, (0.36, 0.10, -0.40), (0, 0, -math.pi / 2)):                     # strap round the arm
        ribbon(m, arc(0.06, 0.0, 0.32, 0.26, 105, -105), 0.20, 0.045, p["strap"])
        m.box((0.25, 0.08, 0.12), (0, 0.05, 0.245), p["edge"], 0.018)
    m.box((0.30, 0.34, 0.07), (0, 0.10, 0.06), p["dark_steel"], 0.02)              # mount
    for x in (-0.1, 0.1): m.box((0.05, 0.24, 0.16), (x, 0.08, 0.14), p["edge"], 0.015)
    def shell(w, h, c): return [(w, -h + c), (w, h - c), (w - c, h), (c - w, h), (-w, h - c), (-w, -h + c), (c - w, -h), (w - c, -h)]
    with group(m, (0, 0, 0.42)):
        up = (math.pi / 2, 0, 0)
        prism(shell(0.215, 0.20, 0.09), -0.50, 0.12, (0, 0, 0), p["tier"], up, 0.018)
        prism(shell(0.17, 0.155, 0.07), -0.54, 0.3, (0, 0, 0), p["dark_steel"], up, 0.012)
        prism(shell(0.20, 0.185, 0.08), 0.23, 0.50, (0, 0, 0), p["tier"], up, 0.018)
        for k in range(4):  # cooling slots
            y = 0.40 - 0.135 * k
            m.box((0.30, 0.052, 0.03), (0, y, 0.196), p["plastic_black"], 0.004)
            for s in (-1, 1):
                m.box((0.10, 0.052, 0.03), (s * 0.172, y, 0.157), p["plastic_black"], 0.004, rotation=(0, s * math.pi / 4, 0))
                m.box((0.03, 0.052, 0.12), (s * 0.206, y, 0.05), p["plastic_black"], 0.004)
        m.cyl(0.105, 0.62, (0, -0.42, 0), p["silver"], axis="y", vertices=40, bevel=0.012)
        m.torus(0.098, 0.026, (0, -0.73, 0), p["edge"], (math.pi / 2, 0, 0))
        m.cyl(0.078, 0.02, (0, -0.735, 0), red, axis="y", vertices=32, bevel=0)
        m.cyl(0.075, 0.34, (-0.23, -0.02, 0.21), p["cover"], axis="y", vertices=28, bevel=0.015)  # sight
        m.cyl(0.056, 0.02, (-0.23, -0.195, 0.21), red, axis="y", vertices=28, bevel=0)
    glow_light(m, (0, -0.95, 0.42), (1, 0.1, 0.05), 5)
    rim(m, 60)


# ---------------------------------------------------------------- exoskeleton

@picture("exoskeleton-equipment", (-40, 26), TIERS)
def exoskeleton(m):
    p = look(m)
    def joint(q, r, w):
        m.cyl(r, w, q, p["dark_steel"], axis="x", vertices=32, bevel=0.018)
        m.cyl(r * 0.62, w + 0.05, q, p["silver"], axis="x", vertices=24, bevel=0.014)
    legs = ((-1, (-0.40, -0.40, 0.66), (-0.42, -0.24, 0.20)), (1, (0.40, -0.16, 0.60), (0.42, 0.26, 0.24)))
    for s, knee, ankle in legs:
        hip = (s * 0.31, 0.12, 0.98)
        joint(hip, 0.135, 0.20); joint(knee, 0.13, 0.21); joint(ankle, 0.095, 0.18)
        with limb(m, hip, knee) as l:
            m.box((0.20, 0.23, l * 0.60), (0, 0, l * 0.5), p["tier"], 0.05, taper=0.85)
            m.cyl(0.07, l, (0, 0, l / 2), p["cover"], bevel=0)
            m.box((0.215, 0.05, l * 0.36), (0, 0, l * 0.5), p["cover"], 0.012)
        with limb(m, knee, ankle) as l:
            m.box((0.18, 0.19, l * 0.62), (0, 0, l * 0.47), p["tier"], 0.045, taper=0.8)
            m.cyl(0.06, l, (0, 0, l / 2), p["cover"], bevel=0)
        q0, q1 = Vector(knee) + Vector((0, 0.17, 0.02)), Vector(ankle) + Vector((0, 0.17, 0.06))  # calf piston
        m.rod(q0, q1, 0.03, p["silver"]); m.rod(q0, (q0 + q1) / 2, 0.05, p["dark_steel"])
        x, y, z = ankle
        with group(m, (x, y, z - 0.16), (0.0 if s < 0 else 0.2, 0, 0)):  # foot, the back heel lifted
            slab(m, 0.29, 0.60, 0.06, (0, -0.13, -0.05), p["rubber"], r=0.11)
            m.box((0.25, 0.28, 0.14), (0, -0.26, 0.06), p["tier"], 0.055)
            m.box((0.22, 0.20, 0.15), (0, 0.03, 0.06), p["cover"], 0.04)
    # harness: hip belt, back plate, shoulder straps, motor pack
    belt = [(0.36 * math.cos(math.radians(a)), 0.16 + 0.24 * math.sin(math.radians(a)), 1.05) for a in range(0, 360, 12)]
    tube(m, belt, 0.062, p["tier"], closed=True, resolution=3)
    m.box((0.20, 0.07, 0.13), (0, -0.08, 1.05), p["edge"], 0.02)
    m.box((0.46, 0.18, 0.50), (0, 0.40, 1.34), p["cover"], 0.05, taper=0.9)
    m.box((0.30, 0.10, 0.34), (0, 0.30, 1.35), p["tier"], 0.03)
    for s in (-1, 1):
        with group(m, (s * 0.17, 0, 0)):
            ribbon(m, [(0.38, 1.60), (0.26, 1.67), (0.10, 1.66), (-0.02, 1.56), (-0.07, 1.38), (-0.07, 1.20), (-0.06, 1.06)], 0.10, 0.035, p["strap"])
        m.cyl(0.075, 0.44, (s * 0.27, 0.42, 1.34), p["dark_steel"], vertices=24, bevel=0.025)
    m.cyl(0.10, 0.08, (0, 0.42, 1.61), p["dark_steel"], bevel=0.02); m.cyl(0.062, 0.12, (0, 0.42, 1.61), p["glow"], bevel=0.01)
    rim(m, 70)


# ---------------------------------------------------------------- roboport

@picture("personal-roboport-equipment", (-24, 36), TIERS)
def roboport(m):
    p = look(m)
    slab(m, 0.72, 0.50, 0.66, (0, 0.05, 0), p["hide"], r=0.16, bevel=0.03)
    slab(m, 0.75, 0.53, 0.22, (0, 0.05, 0.30), p["tier"], r=0.17, bevel=0.02)
    m.box((0.22, 0.12, 0.20), (0, -0.24, 0.14), p["cover"], 0.03)
    for s in (-1, 1):
        m.cyl(0.115, 0.46, (s * 0.44, 0.10, 0.27), p["cover"], vertices=32, bevel=0.03)
        m.cyl(0.12, 0.10, (s * 0.44, 0.10, 0.27), p["tier"], vertices=32, bevel=0.01)
        with group(m, (s * 0.21, 0, 0)):  # shoulder straps, down the front
            ribbon(m, [(-0.16, 0.70), (-0.29, 0.69), (-0.39, 0.60), (-0.43, 0.45), (-0.42, 0.28), (-0.36, 0.12), (-0.24, 0.03)], 0.13, 0.035, p["strap"])
            m.box((0.17, 0.05, 0.08), (0, -0.435, 0.40), p["edge"], 0.012)
    with group(m, (0, 0.03, 0.74), (math.radians(16), 0, 0)):  # the hatch the robots leave by
        m.cyl(0.39, 0.16, (0, 0, -0.03), p["dark_steel"], vertices=56, bevel=0.02)
        m.torus(0.37, 0.062, (0, 0, 0.06), p["tier"])
        m.cyl(0.33, 0.01, (0, 0, 0.055), p["plastic_black"], vertices=48, bevel=0)
        for k in range(6):  # iris
            a = 2 * math.pi * k / 6
            blade = [(0.02, -0.03), (0.18, -0.13), (0.325, -0.05), (0.31, 0.10), (0.17, 0.09)]
            with group(m, (0, 0, 0.07), (0, 0, a)):
                prism(blade, 0, 0.018, (0, 0, 0), p["cover"], (0.10, 0, 0), 0.004)
        m.cyl(0.035, 0.05, (0, 0, 0.085), p["glow"], vertices=20, bevel=0.01)
    for s in (-1, 1):  # charging arms, behind
        x = s * 0.27
        m.rod((x, 0.32, 0.45), (x, 0.36, 1.10), 0.045, p["edge"])
        m.rod((x - 0.17, 0.36, 1.10), (x + 0.17, 0.36, 1.10), 0.05, p["edge"])
        for e in (-0.17, 0.17): m.sphere(0.075, (x + e, 0.36, 1.10), p["tier"])
        m.rod((x - 0.13, 0.36, 1.10), (x, 0.33, 0.95), 0.028, p["cover"]); m.rod((x + 0.13, 0.36, 1.10), (x, 0.33, 0.95), 0.028, p["cover"])
    rim(m, 60)


# ---------------------------------------------------------------- reactors

@picture("reactor-equipment", (-22, 32), TIERS)
def reactor(m):
    """One model for every tier; the core tells fission (tier 1, green) from fusion (pink)."""
    p = look(m)
    core = (0.12, 1.0, 0.10) if m.tier == 1 else (1.0, 0.28, 0.85)
    white = mat("eq_white", (0.72, 0.72, 0.70), 0.1, 0.35, noise=0.08)
    plasma = lit("eq_core_fission" if m.tier == 1 else "eq_core_fusion", core, 1.3)
    m.cyl(0.47, 0.34, (0, 0, 0.17), p["dark_steel"], vertices=64, bevel=0.03)
    for k in range(22):
        a = 2 * math.pi * k / 22
        m.box((0.07, 0.065, 0.28), (0.47 * math.cos(a), 0.47 * math.sin(a), 0.17), p["cover"], 0.015, rotation=(0, 0, a))
    m.torus(0.475, 0.045, (0, 0, 0.36), p["tier"])
    m.lathe([(0.46, 0.36), (0.42, 0.44), (0.29, 0.60), (0.27, 0.64)], (0, 0, 0), p["tier"], n=56, cap_top=True)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        m.rod((0.44 * math.cos(a), 0.44 * math.sin(a), 0.43), (0.29 * math.cos(a), 0.29 * math.sin(a), 0.615), 0.022, p["edge"])
    # tower: a white sleeve open on a window, the plasma behind the glass
    def sleeve(a0, a1, z0, z1, r0=0.205, r1=0.25):
        n = 28; angles = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
        prism([(r1 * math.cos(a), r1 * math.sin(a)) for a in angles] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in reversed(angles)], z0, z1, (0, 0, 0), white, bevel=0.006)
    m.ring(0.25, 0.205, 0.62, 0.74, (0, 0, 0), white); m.ring(0.25, 0.205, 1.06, 1.36, (0, 0, 0), white)
    sleeve(-32, 212, 0.73, 1.07)
    m.cyl(0.10, 0.62, (0, 0, 0.95), plasma, vertices=32)
    for z in (0.80, 0.90, 1.00): m.torus(0.135, 0.022, (0, 0, z), p["copper"])
    m.torus(0.228, 0.04, (0, 0, 1.37), p["tier"]); m.cyl(0.2, 0.02, (0, 0, 1.33), p["plastic_black"], vertices=40, bevel=0)
    m.ring(0.256, 0.21, 1.14, 1.19, (0, 0, 0), p["tier"])
    m.box((0.12, 0.10, 0.12), (0.33, -0.22, 0.52), p["cover"], 0.02, rotation=(0, 0, -0.6))
    glow_light(m, (0, -0.42, 0.95), core, 5)
    rim(m, 60)
