"""Biochamber (3x3, 4 directions): a caged glass culture vat on a steel
deck. Inside, a living culture (a lumpy membrane mass dotted with glowing
nodules) floats in nutrient fluid and breathes while it works; bubbles rise
round it. The two inputs at the back pump into the vat's cap, the vat drains
through valves to the two outputs at the front; two nutrient pods in their
cages flank it, and the nutrient hatch (the burner) is on the front.

Standard render (kit.render_building), 4 directions:
  culture  colour: glass, fluid, the breathing mass, bubbles
  glow     glow: the fluid and nodules lit (recipe tint, primary)

Tiers: 1 steel and amber; 2 bronze brackets, straps on the vat and clamps;
3 sight port and blue lamps; 4 titanium armour on the cabinets, fins at the
back and a third pod rib; 5 gold rings and violet conduits up the cage ribs;
6 cryonite crystals on the pods and a cyan core over the cap.

Also the home of the organic helpers shared with the other Gleba families
(captive spawner, biolab, agricultural tower): `blob`, `flesh`, `culture_glow`.
"""

import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

from families import chemical_plant as plant
from families import duo_lights, kit

FRAMES = 24
FLUID = plant.FLUID
D = 0.28  # deck top
VX, VY = 0.0, 0.12  # vat centre
GR = 0.62  # glass radius
G0, G1 = 0.5, 1.4  # glass wall bottom and top (the dome above)
DOME = [(GR, G0), (GR, G1), (GR * 0.95, G1 + 0.17), (GR * 0.78, G1 + 0.33), (GR * 0.45, G1 + 0.45),
        (0.1, G1 + 0.49)]


# ---------------------------------------------------------------- organic helpers

def blob(m, r, location, mat, seed=1, amount=0.18, scale=(1, 1, 1), detail=3):
    """A lumpy organic body: an icosphere pushed in and out by a few waves."""
    rnd = random.Random(seed)
    waves = [(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(),
              rnd.uniform(2.0, 4.5), rnd.uniform(0, 6.28)) for _ in range(5)]
    mesh = bpy.data.meshes.new("blob")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        k = sum(math.sin(f * n.dot(d) + ph) for d, f, ph in waves) / len(waves)
        v.co = n * (1 + amount * k)
        v.co.x *= r * scale[0]
        v.co.y *= r * scale[1]
        v.co.z *= r * scale[2]
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("blob", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    for poly in mesh.polygons:
        poly.use_smooth = True
    return kit.H["finish"](obj, mat, 0)


def ball(m, r, location, mat, segments=12):
    """A small smooth sphere built without bpy.ops (fast: bubbles, nodules by the hundred)."""
    mesh = bpy.data.meshes.new("ball")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(6, segments // 2), radius=r)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("ball", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    for poly in mesh.polygons:
        poly.use_smooth = True
    return kit.H["finish"](obj, mat, 0)


def strand(m, points, r, mat):
    """A thin tube through `points` built without bpy.ops (tendrils, veins)."""
    mesh = bpy.data.meshes.new("strand")
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    n = 8
    rings = []
    for i, c in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = d.orthogonal().normalized()
        v = d.cross(u)
        rings.append([bm.verts.new(c + r * (math.cos(2 * math.pi * k / n) * u + math.sin(2 * math.pi * k / n) * v))
                      for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("strand", mesh)
    bpy.context.scene.collection.objects.link(obj)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return kit.H["finish"](obj, mat, 0)


def flesh(name="gleba_flesh", color=(0.62, 0.24, 0.2)):
    """A wet membrane: glossy, a little sheen, mottled."""
    return kit.H["material"](name, color, 0.0, 0.3, noise=0.35, coat=(1.0, 0.85, 0.8))


def culture_glow(name="gleba_culture", glow=(0.62, 0.9, 0.36), cold=(0.55, 0.68, 0.3)):
    """Bioluminescent tissue: pale in colour, lit in the glow pass (recipe tint)."""
    return kit.H["material"](name, cold, 0.0, 0.3, glow=glow, cold=cold)


def clear(name, color, alpha, roughness=0.05):
    """See-through glass or fluid, readable at game zoom: a faint alpha-blended
    tint with highlights (real transmission reflects the sky and goes murky)."""
    materials = kit.H["MATERIALS"]
    if name in materials:
        return materials[name]
    mat = kit.H["material"](name, color, 0.0, roughness)
    mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
    return mat


def glass():
    return clear("gleba_glass", (0.75, 0.92, 0.88), 0.16)


def nutrient(name="gleba_nutrient", color=(0.62, 0.78, 0.32), alpha=0.32):
    """Nutrient fluid: clear yellow-green (the culture shows through it)."""
    return clear(name, color, alpha, 0.15)


def pod(m, x, y, z0, r=0.2, seed=3):
    """A nutrient pod: a membrane sac in a steel cage on a short stand."""
    p, t = m.p, m.tier
    m.cyl(r * 0.7, 0.12, (x, y, z0 + 0.06), p["dark_steel"], vertices=20)
    c = z0 + 0.12 + r
    blob(m, r * 0.92, (x, y, c), flesh(), seed=seed, amount=0.1, scale=(1, 1, 1.15))
    ribs = 4 if t < 4 else 6
    for k in range(ribs):
        a = 2 * math.pi * k / ribs + 0.4
        pts = []
        for j in range(7):
            phi = -math.pi / 2 + math.pi * j / 6
            rr = r * 1.02 * math.cos(phi)
            pts.append((x + rr * math.cos(a), y + rr * math.sin(a), c + r * 1.18 * math.sin(phi)))
        m.pipe_path(pts, 0.014, p["frame"])
    m.torus(r * 1.03, 0.018, (x, y, c), p["trim"] if t >= 2 else p["steel"])
    m.cyl(0.05, 0.06, (x, y, c + r * 1.2), p["dark_steel"], vertices=12)
    return (x, y, c + r * 1.22)


# ---------------------------------------------------------------- the vat contents

def contents(m, f, lit):
    """Frame f of the vat: in colour (`lit` False) the glass, fluid, mass and
    bubbles; in the glow part the fluid and nodules (the mass blocks them)."""
    phase = 2 * math.pi * f / FRAMES
    s = 1 + 0.07 * math.sin(phase)  # one breath per loop
    s2 = 1 + 0.05 * math.sin(phase + 1.3)
    level = G1 - 0.1 + 0.012 * math.sin(phase * 2)
    fluid = nutrient()
    mass = flesh("gleba_culture_mass", (0.70, 0.36, 0.22))
    black = kit.H["material"]("gleba_block", (0.1, 0.1, 0.1), 0.0, 0.5)
    if not lit:
        m.cyl(GR - 0.04, level - G0, (VX, VY, (G0 + level) / 2), fluid, vertices=40)
    cz = 0.95
    body = mass if not lit else black
    blob(m, 0.36 * s, (VX, VY + 0.02, cz), body, seed=7, amount=0.2, scale=(1, 0.9, 1.05), detail=4)
    blob(m, 0.18 * s2, (VX - 0.3, VY - 0.12, cz - 0.24), body, seed=8, amount=0.25)
    blob(m, 0.15 * s2, (VX + 0.3, VY - 0.06, cz + 0.22), body, seed=9, amount=0.25)
    # tendrils from the mass up to the feed head
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        sway = 0.03 * math.sin(phase + k)
        pts = [(VX + 0.15 * math.cos(a), VY + 0.15 * math.sin(a), cz + 0.28),
               (VX + 0.3 * math.cos(a) + sway, VY + 0.3 * math.sin(a), cz + 0.4),
               (VX + 0.22 * math.cos(a), VY + 0.22 * math.sin(a), level - 0.02)]
        strand(m, pts, 0.022, body)
    # glowing nodules on the front of the mass
    rnd = random.Random(21)
    node = culture_glow()
    for k in range(16):
        a = rnd.uniform(-math.pi * 1.1, 0.1)  # upper front (seen through the dome)
        e = rnd.uniform(-0.1, 1.2)
        rr = 0.36 * s * 1.0
        pos = (VX + rr * math.cos(e) * math.cos(a), VY + 0.02 + 0.9 * rr * math.cos(e) * math.sin(a),
               cz + rr * 1.05 * math.sin(e))
        size = rnd.uniform(0.022, 0.04) * (1 + 0.3 * math.sin(phase * 2 + k))
        ball(m, size, pos, node)
    if not lit:
        # rising bubbles and the glass
        bubble = kit.H["material"]("gleba_bubble", (0.9, 0.95, 0.8), 0.0, 0.1)
        for k in range(10):
            a = rnd.uniform(0, 2 * math.pi)
            h = (f / FRAMES + k * 0.137) % 1
            rr = rnd.uniform(0.33, GR - 0.07)
            ball(m, rnd.uniform(0.016, 0.03), (VX + rr * math.cos(a), VY + rr * math.sin(a),
                                                G0 + 0.04 + h * (level - G0 - 0.08)), bubble, segments=8)
        m.lathe(DOME, (VX, VY, 0), glass(), n=48, cap_bottom=False)


# ---------------------------------------------------------------- the building

def build(m):
    p, t = m.p, m.tier
    W = 2.4
    m.plinth(W, W)
    m.box((W - 0.12, W - 0.12, D - 0.14), (0, 0, 0.14 + (D - 0.14) / 2), p["frame"], 0.03)
    for k in range(-3, 4):  # grating ribs
        m.box((0.025, W - 0.36, 0.02), (k * 0.3, 0, D + 0.005), p["dark_steel"], 0.004)
    ins = [plant.nozzle(m, tile, side) for tile, side in FLUID if side == "north"]
    outs = [plant.nozzle(m, tile, side) for tile, side in FLUID if side == "south"]

    # the vat: base drum, glass (animated part), cap and feed head, cage ribs
    m.cyl(GR + 0.16, 0.08, (VX, VY, D + 0.04), p["dark_steel"], vertices=48)
    m.lathe([(GR + 0.12, D + 0.06), (GR + 0.12, G0 - 0.04), (GR + 0.06, G0 + 0.02)], (VX, VY, 0), p["paint"], n=48)
    m.cyl(GR + 0.02, 0.03, (VX, VY, G0 + 0.01), p["dark_steel"], vertices=48)
    for k, mat in enumerate(duo_lights.pair(kit.H["material"])):  # the Duo pair round the vat's foot, lit at work
        m.cyl(GR + 0.135, 0.035, (VX, VY, D + 0.09 + k * 0.055), mat, vertices=48)
    m.torus(GR + 0.02, 0.045, (VX, VY, G1), p["paint"])  # the dome's seat
    m.torus(GR + 0.05, 0.02, (VX, VY, G1 - 0.05), p["frame"])
    m.cyl(0.13, 0.12, (VX, VY, G1 + 0.55), p["dark_steel"], vertices=24)  # feed head on the apex
    m.cyl(0.16, 0.04, (VX, VY, G1 + 0.5), p["paint"], vertices=24)
    m.cyl(0.07, 0.08, (VX, VY, G1 + 0.65), p["frame"], vertices=16)
    ribs = 6
    for k in range(ribs):  # cage ribs up the wall and over the dome to the head
        a = 2 * math.pi * k / ribs + math.pi / 6
        pts = [(VX + (r + 0.03) * math.cos(a), VY + (r + 0.03) * math.sin(a), z) for r, z in DOME[:-1]]
        pts.append((VX + 0.15 * math.cos(a), VY + 0.15 * math.sin(a), G1 + 0.5))
        strand(m, pts, 0.026, p["frame"])
    for z in (G0 + 0.3, G1 - 0.26):  # cage hoops
        m.torus(GR + 0.04, 0.016, (VX, VY, z), p["trim"] if t >= 2 else p["steel"])
    m.rivets((VX - 0.5, VY - GR - 0.13, D + 0.16), (VX + 0.5, VY - GR - 0.13, D + 0.16), 6, (0, -1, 0), p["steel"],
             r=0.018)

    # feed: from the back nozzles, through pumps, up behind the vat into the cap
    for inner in ins:
        sx = 1 if inner.x > 0 else -1
        pump = (inner.x, inner.y - 0.18, 0.0)
        m.cyl(0.11, 0.26, (pump[0], pump[1], D + 0.13), p["dark_steel"], vertices=20)
        m.box((0.2, 0.15, 0.1), (pump[0], pump[1], D + 0.31), p["paint_dark"], 0.02)
        m.pipe_path([tuple(inner), (inner.x, inner.y - 0.18, plant.NOZZLE_Z)], 0.07, p["pipe"])
        top = (VX + sx * 0.4, VY + 0.5, G1 - 0.02)
        m.pipe_path([(pump[0], pump[1], D + 0.36), (pump[0], pump[1], G1 - 0.02), top], 0.05, p["pipe"])
        if t >= 2:
            m.cyl(0.07, 0.05, (pump[0], pump[1], 1.0), p["trim"], vertices=16)
    # drains: from the vat base, through hand valves, to the front nozzles
    for inner in outs:
        sx = 1 if inner.x > 0 else -1
        valve = (inner.x * 0.85, inner.y + 0.32, plant.NOZZLE_Z + 0.02)
        m.pipe_path([(VX + sx * 0.5, VY - 0.35, D + 0.18), (valve[0], valve[1], valve[2]), tuple(inner)],
                    0.06, p["pipe"])
        m.cyl(0.08, 0.16, valve, p["dark_steel"], vertices=16)
        m.rod(valve, (valve[0], valve[1], valve[2] + 0.18), 0.015, p["steel"])
        m.torus(0.07, 0.012, (valve[0], valve[1], valve[2] + 0.18), p["hazard"])

    # side cabinets and the nutrient pods on them
    tops = []
    for sx in (-1, 1):
        cx = sx * 0.98
        m.box((0.3, 0.8, 0.36), (cx, 0.05, D + 0.18), p["paint"], 0.025)
        m.box((0.32, 0.82, 0.035), (cx, 0.05, D + 0.36), p["dark_steel"], 0.008)
        for k in range(3):
            m.box((0.012, 0.5, 0.025), (cx + sx * 0.152, 0.05, D + 0.08 + k * 0.08), p["dark_steel"], 0.003)
        tops.append(pod(m, cx, 0.15, D + 0.37, r=0.17, seed=4 + sx))
        m.pipe_path([tops[-1], (cx, 0.15, tops[-1][2] + 0.1), (VX + sx * (GR + 0.05), VY, G1 - 0.02)], 0.025,
                    p["rubber"])

    # nutrient hatch (the burner) and status lights on the front
    hy = -1.0
    m.box((0.56, 0.24, 0.34), (0, hy, D + 0.17), p["dark_steel"], 0.02)
    m.box((0.44, 0.03, 0.2), (0, hy - 0.12, D + 0.19), p["paint_dark"], 0.01)
    m.box((0.06, 0.04, 0.05), (0.16, hy - 0.14, D + 0.19), p["steel"], 0.008)  # latch
    m.box((0.56, 0.04, 0.035), (0, hy - 0.12, D + 0.02), p["hazard"], 0.004)
    m.status_lights([(0, hy - 0.125, D + 0.39), (-0.18, hy - 0.125, D + 0.39), (0.18, hy - 0.125, D + 0.39)], r=0.03)
    m.point("light", (VX, VY, 0.95))

    # tier equipment
    m.corner_brackets(W - 0.12, W - 0.12, 0.15, D)
    if t >= 2:
        for z in (D + 0.12, G0 - 0.08):
            m.torus(GR + 0.13, 0.022, (VX, VY, z), p["trim"])
    if t >= 3:
        m.sight_port((VX - 0.36, VY - GR - 0.11, D + 0.14), r=0.065)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.7, 0.26, (sx * 1.13, 0.05, D + 0.18), facing=(sx, 0, 0))
        m.fins(-0.4, 0.4, VY + GR + 0.12, D + 0.02, G0 - 0.06, count=7, facing=(0, 1, 0))
    if t >= 5:
        m.torus(GR + 0.07, 0.02, (VX, VY, G1 + 0.05), p["gold"])
        m.gold_trim(W - 0.12, W - 0.12, D - 0.02)
        m.conduits([[(VX + (GR + 0.07) * math.cos(a), VY + (GR + 0.07) * math.sin(a), G0),
                      (VX + (GR + 0.07) * math.cos(a), VY + (GR + 0.07) * math.sin(a), G1)]
                     for a in (math.pi / 6 + math.pi / 3 * 4, math.pi / 6 + math.pi / 3 * 5)], r=0.022)
    if t >= 6:
        m.core((VX, VY, G1 + 0.86), r=0.09)
        m.rod((VX, VY, G1 + 0.69), (VX, VY, G1 + 0.76), 0.02, p["gold"])
        for k, top in enumerate(tops):
            m.crystals(top, count=3, size=0.2, seed=30 + k)

    # the living culture
    m.anim("culture", "color", FRAMES)
    for f, g in enumerate(m.frame_groups("culture")):
        with m.under(g):
            contents(m, f, lit=False)
    m.anim("glow", "glow", FRAMES)
    for f, g in enumerate(m.frame_groups("glow")):
        with m.under(g):
            contents(m, f, lit=True)


# GLEBA_DIRECTIONS=1 renders north only (quick looks while iterating)
FAMILY = {"key": "biochamber", "build": build, "directions": int(os.environ.get("GLEBA_DIRECTIONS", 4)), "icon_view": (0, 45)}
