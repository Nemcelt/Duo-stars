"""Plates, parts and intermediate products of the base game."""

import math
import random

from . import (P, mat, lit, picture, group, prism, polygon, rounded_rect, slab, lathe, tube, helix, star,
               glow_light, light, rim, spark)
from families import kit
from families.transport_belt import obj_from_bmesh

try:
    import bmesh
except ImportError:  # read outside Blender
    bmesh = None


def plates(m, material, stamp=None, count=3):
    """A small stack of chamfered plates, slightly fanned."""
    for k in range(count):
        with group(m, (0.03 * k - 0.03, -0.04 * k + 0.04, 0.085 * k), (0, 0, 0.18 * k - 0.15)):
            slab(m, 0.95, 0.62, 0.075, (0, 0, 0), material, r=0.05, bevel=0.022)
            if stamp and k == count - 1:  # a stamped Duo star on the top plate
                star(0.1, 0.012, (0.28, -0.14, 0.075), stamp)


# The plates (look A of tmp/maquette-plaques.html, owner's choice, 2026-12-31):
# one shape and one colour per metal, told apart at the size of a belt.

@picture("item-iron-plate", (10, 55))
def iron_plate(m):
    plates(m, mat("iron_sheet", (0.62, 0.63, 0.64), 0.55, 0.38, noise=0.1), mat("iron_stamp", (0.20, 0.21, 0.22), 0.3, 0.45))
    rim(m, 50)


@picture("item-copper-plate", (10, 55))
def copper_plate(m):
    plates(m, mat("copper_sheet", (0.90, 0.33, 0.10), 0.55, 0.32, noise=0.1), mat("copper_stamp", (0.36, 0.09, 0.02), 0.3, 0.45))
    rim(m, 50)


@picture("item-steel-plate", (28, 28))
def steel_plate(m):
    """Three I-beams."""
    steel = mat("beam_steel", (0.12, 0.145, 0.19), 0.55, 0.35, noise=0.1)
    cut = mat("beam_cut", (0.5, 0.55, 0.62), 0.7, 0.3)
    for x, z in ((-0.2, 0), (0.2, 0), (0, 0.37)):
        with group(m, (x, 0, z)):
            for flange in (0.03, 0.31):
                m.box((0.34, 1.15, 0.06), (0, 0, flange), steel, 0.012)
            m.box((0.07, 1.15, 0.26), (0, 0, 0.17), steel, 0.006)
            for zc, w, h in ((0.03, 0.34, 0.06), (0.31, 0.34, 0.06), (0.17, 0.07, 0.24)):  # sawn ends
                m.box((w - 0.02, 0.02, h - 0.015), (0, -0.575, zc), cut, 0.004)
    rim(m, 60)


def spiral_roll(material, r, length, location, turns=3.2, thickness=0.028, steps=70):
    """A sheet rolled up along x, its spiral showing at both ends."""
    x, y, z = location
    bm = bmesh.new()
    sides = []
    for s in (-1, 1):
        outer, inner = [], []
        for i in range(steps + 1):
            a, q = 2 * math.pi * turns * i / steps, 0.07 + (r - 0.07) * i / steps
            k = 1 - thickness / max(0.08, q)
            u, v = q * math.cos(a), q * math.sin(a)
            outer.append(bm.verts.new((x + s * length / 2, y + u, z + v)))
            inner.append(bm.verts.new((x + s * length / 2, y + u * k, z + v * k)))
        sides.append((outer, inner))
    (a, b), (c, d) = sides
    for i in range(steps):
        for face in ((a[i], a[i + 1], c[i + 1], c[i]), (b[i + 1], b[i], d[i], d[i + 1]),
                     (a[i + 1], a[i], b[i], b[i + 1]), (c[i], c[i + 1], d[i + 1], d[i])):
            bm.faces.new(face)
    for i in (0, steps):
        bm.faces.new((a[i], c[i], d[i], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bmesh(bm, "roll", material, 0)


@picture("item-lead-plate", (10, 42))
def lead_plate(m):
    """A roll of roofing lead, held by two wires."""
    lead = mat("lead_sheet", (0.20, 0.14, 0.33), 0.25, 0.5, noise=0.3)
    wire = mat("lead_wire", (0.42, 0.30, 0.10), 0.3, 0.45)
    with group(m, (0, 0, 0), (0, 0, -0.55)):
        spiral_roll(lead, 0.30, 1.05, (0, 0.14, 0.30))
        m.box((1.05, 0.62, 0.03), (0, -0.32, 0.015), lead, 0.006)
        for x in (-0.3, 0.3):
            m.torus(0.305, 0.014, (x, 0.14, 0.30), wire, rotation=(0, math.pi / 2, 0))
    rim(m, 50)


@picture("item-tin-plate", (0, 50))
def tin_plate(m):
    """Two pressed tin tiles, four bosses in a dark frame."""
    tin = mat("tin_sheet", (0.86, 0.74, 0.50), 0.5, 0.36, noise=0.1)
    groove = mat("tin_groove", (0.34, 0.22, 0.07), 0.4, 0.45)
    for k in range(2):
        with group(m, (0.02 * k, -0.03 * k, 0.12 * k), (0, 0, math.pi / 4 + 0.12 * k)):
            slab(m, 0.86, 0.86, 0.09, (0, 0, 0), tin, r=0.03, bevel=0.02)
            if k == 1:
                slab(m, 0.70, 0.70, 0.008, (0, 0, 0.09), groove, r=0.02, bevel=0.002)
                slab(m, 0.62, 0.62, 0.035, (0, 0, 0.09), tin, r=0.02, bevel=0.015)
                for x in (-0.155, 0.155):
                    for y in (-0.155, 0.155):
                        m.sphere(0.11, (x, y, 0.125), tin, scale=(1, 1, 0.45))
    rim(m, 50)


@picture("item-titanium-plate", (28, 34))
def titanium_plate(m):
    """Two blue U-shaped profiles with bright edges."""
    blue = mat("titanium_profile", (0.06, 0.24, 0.52), 0.6, 0.24, noise=0.05)
    edge = mat("titanium_edge", (0.45, 0.72, 0.95), 0.5, 0.3, noise=0.05)
    for x in (-0.24, 0.24):
        with group(m, (x, 0, 0)):
            m.box((0.42, 1.15, 0.07), (0, 0, 0.035), blue, 0.012)
            m.box((0.40, 0.02, 0.05), (0, -0.575, 0.035), edge, 0.004)
            for s in (-1, 1):
                m.box((0.07, 1.15, 0.30), (s * 0.175, 0, 0.17), blue, 0.012)
                m.box((0.072, 1.15, 0.02), (s * 0.175, 0, 0.325), edge, 0.004)
                m.box((0.05, 0.02, 0.28), (s * 0.175, -0.575, 0.17), edge, 0.004)
    rim(m, 55)


@picture("item-stone-brick", (15, 50))
def stone_brick(m):
    stone = mat("brick_stone", (0.62, 0.55, 0.45), 0.0, 0.9, noise=0.45)
    stone2 = mat("brick_stone2", (0.55, 0.48, 0.40), 0.0, 0.9, noise=0.5)
    for (x, y, z, r, s) in ((0.0, 0.18, 0.12, 0.05, stone2), (0.0, -0.18, 0.12, -0.04, stone), (0.02, 0.0, 0.37, 0.1, stone)):
        m.box((0.9, 0.34, 0.24), (x, y, z), s, 0.03, rotation=(0, 0, r))


@picture("item-iron-gear-wheel", (0, 60))
def iron_gear(m):
    """A spoked iron gear: toothed rim, four spokes, a keyed hub."""
    p = P(m)
    outline = kit.H["gear_outline"](12, 0.5, 0.41)
    prism(outline, -0.07, 0.07, (0, 0, 0), p["iron"], bevel=0.015, hole=0.32)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        m.box((0.24, 0.1, 0.1), (0.24 * math.cos(a), 0.24 * math.sin(a), 0), p["iron"], 0.02, rotation=(0, 0, a))
    m.cyl(0.15, 0.17, (0, 0, 0), p["iron"], vertices=32)
    m.cyl(0.075, 0.18, (0, 0, 0.002), p["dark_steel"], vertices=24)
    m.box((0.04, 0.05, 0.181), (0.075, 0, 0.002), p["dark_steel"], 0.0)


@picture("item-iron-stick", (40, 65))
def iron_stick(m):
    p = P(m)
    for y, z in ((-0.06, 0.0), (0.06, 0.0), (0.0, 0.1)):
        m.cyl(0.075, 1.05, (0, y * 1.3, z * 1.3), p["iron"], axis="x", vertices=20)
    m.cyl(0.18, 0.1, (0, 0, 0.05), p["amber"], axis="x", vertices=32)


@picture("item-copper-cable", (15, 45))
def copper_cable(m):
    """A coil of copper wire with a loose end."""
    p = P(m)
    for k, r in enumerate((0.36, 0.3)):
        tube(m, helix(r, -0.15 + 0.02 * k, 0.15, 6, 20, phase=k), 0.035, p["copper"])
    tube(m, [(0.36, 0, 0.15), (0.45, -0.15, 0.2), (0.55, -0.4, 0.1), (0.5, -0.55, 0.0)], 0.035, p["copper"])
    m.box((0.12, 0.1, 0.34), (-0.37, -0.02, 0.0), p["amber"], 0.02, rotation=(0, 0, 0.2))


@picture("item-plastic-bar", (20, 50))
def plastic_bar(m):
    """Two glossy white extruded bars with a ribbed top."""
    white = mat("plastic", (0.88, 0.88, 0.85), 0.0, 0.2, coat=(1, 1, 1))
    rib = mat("plastic_rib", (0.78, 0.78, 0.74), 0.0, 0.3)
    for k in range(2):
        with group(m, (0, 0.22 * k - 0.1, 0.13 * k), (0, 0, 0.05 * k)):
            prism(rounded_rect(0.95, 0.24, 0.08), 0, 0.14, (0, 0, 0), white, bevel=0.03)
            for x in (-0.3, 0, 0.3):
                m.box((0.04, 0.25, 0.02), (x, 0, 0.14), rib, 0.008)


def crystal(base, direction, length, r, material, rnd, sides=6, blunt=0.14):
    """A faceted crystal: a slightly irregular prism that ends in an off-centre point."""
    import bmesh
    from mathutils import Quaternion, Vector
    from families import transport_belt as tb
    turn = Vector(direction).normalized().to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), rnd.uniform(0, 6))
    radii = [r * rnd.uniform(0.82, 1.15) for _ in range(sides)]
    shoulders = [length * rnd.uniform(0.60, 0.74) for _ in range(sides)]
    tip = (rnd.uniform(-0.2, 0.2) * r, rnd.uniform(-0.2, 0.2) * r)
    bm = bmesh.new()
    for k in range(sides):
        c, s = math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides)
        for point in ((c * radii[k] * 0.72, s * radii[k] * 0.72, 0), (c * radii[k], s * radii[k], shoulders[k]),
                      (tip[0] + c * r * blunt, tip[1] + s * r * blunt, length)):
            bm.verts.new(Vector(base) + turn @ Vector(point))
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(7), verts=bm.verts, edges=bm.edges)
    return tb.obj_from_bmesh(bm, "crystal", material, 0.008)


def sulfur_crystals(m):
    """A spray of golden crystals, tall in the middle, on a crust of small
    ones (look A, chosen by the owner on 2026-12-27)."""
    deep = mat("sulfur_deep", (0.60, 0.25, 0.003), 0.0, 0.13, transmission=0.2, noise=0.25)
    mid = mat("sulfur_mid", (0.76, 0.41, 0.004), 0.0, 0.11, transmission=0.2, noise=0.2)
    pale = mat("sulfur_pale", (0.86, 0.60, 0.02), 0.0, 0.13, transmission=0.12, noise=0.12)
    rnd = random.Random(21)
    crystal((0.03, 0.05, 0), (0.10, 0.0, 1), 0.94, 0.20, pale, rnd)
    for x, y, heading, tilt, length, r, tone in (  # degrees
            (-0.15, 0.03, 190, 20, 0.80, 0.176, mid), (0.20, 0.02, 350, 27, 0.76, 0.169, mid),
            (0.05, 0.20, 80, 15, 0.86, 0.156, deep), (-0.28, -0.02, 188, 42, 0.62, 0.143, deep),
            (0.33, -0.03, 352, 50, 0.58, 0.137, deep), (-0.06, -0.17, 250, 24, 0.54, 0.156, pale),
            (0.14, -0.19, 292, 32, 0.48, 0.137, mid), (-0.25, -0.18, 222, 48, 0.42, 0.111, mid),
            (0.30, -0.18, 318, 55, 0.40, 0.104, pale)):
        t, a = math.radians(tilt), math.radians(heading)
        crystal((x, y, 0), (math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)), length, r, tone, rnd)
    for _ in range(16):  # the crust, on the side we see
        a, d = rnd.uniform(math.pi, 2 * math.pi), rnd.uniform(0.24, 0.40)
        crystal((d * 1.1 * math.cos(a), d * math.sin(a), 0), (math.cos(a) * 0.8, math.sin(a) * 0.8, 1),
                rnd.uniform(0.14, 0.24), rnd.uniform(0.06, 0.09), rnd.choice((deep, mid, pale)), rnd, 5, 0.2)


@picture("item-sulfur", (12, 38))
def sulfur(m):
    sulfur_crystals(m)
    light(m, "AREA", (-1.7, -1.6, 2.0), 16, (1, 0.97, 0.9), 0.5)
    rim(m, 60)


@picture("item-battery", (15, 40))
def battery(m):
    """A steel cell with an amber wrap, a copper terminal and a charge gauge."""
    p = P(m)
    charge = lit("charge", (0.3, 1.0, 0.35), 2.0)
    m.cyl(0.28, 0.8, (0, 0, 0.4), p["steel"], vertices=48)
    m.cyl(0.29, 0.5, (0, 0, 0.4), p["amber"], vertices=48)
    m.box((0.14, 0.05, 0.36), (0, -0.28, 0.4), p["dark_steel"], 0.01)
    for k in range(3):
        m.box((0.09, 0.02, 0.08), (0, -0.305, 0.28 + 0.11 * k), charge, 0.005)
    m.cyl(0.1, 0.08, (0, 0, 0.84), p["copper"], vertices=32)
    m.cyl(0.24, 0.02, (0, 0, 0.8), p["dark_steel"], vertices=48)
    glow_light(m, (0, -0.4, 0.4), (0.3, 1.0, 0.35), 6)


def maglev_battery(m, charged):
    """The Maglev's battery, on its side: graphite caps, a window on the charge."""
    p = P(m)
    core = lit("maglev_charge", (0.05, 0.95, 0.75), 1.1) if charged else mat("maglev_spent", (0.05, 0.06, 0.065), 0.2, 0.3)
    m.cyl(0.29, 1.0, (0, 0, 0.32), p["dark_steel"], axis="x", vertices=56)
    m.cyl(0.305, 0.56, (0, 0, 0.32), core, axis="x", vertices=56)
    for sx in (-1, 1):
        m.cyl(0.33, 0.1, (sx * 0.3, 0, 0.32), p["amber"], axis="x", vertices=56)
        m.cyl(0.33, 0.08, (sx * 0.47, 0, 0.32), p["steel"], axis="x", vertices=56)
        m.cyl(0.15, 0.12, (sx * 0.55, 0, 0.32), p["copper"], axis="x", vertices=32)
    for k in range(4):
        a = -math.pi / 2 + (k - 1.5) * 0.7
        m.box((0.6, 0.05, 0.05), (0, 0.31 * math.cos(a), 0.32 - 0.31 * math.sin(a)), p["steel"], 0.01)
    if charged:
        glow_light(m, (0, -0.5, 0.5), (0.05, 0.95, 0.75), 6)
    else:
        m.sphere(0.06, (0, -0.2, 0.57), lit("maglev_empty", (1.0, 0.12, 0.05), 1.3))


@picture("item-maglev-battery", (24, 42))
def maglev_battery_charged(m):
    maglev_battery(m, True)


@picture("item-maglev-battery-empty", (24, 42))
def maglev_battery_empty(m):
    maglev_battery(m, False)


def engine_block(m, electric):
    p = P(m)
    body = p["blue_paint"] if electric else p["amber"]
    # a block on its side, ribs, an output shaft
    m.cyl(0.3, 0.7, (0, 0, 0.32), p["steel"], axis="x", vertices=40)
    for k in range(6):
        m.cyl(0.33, 0.04, (-0.28 + 0.112 * k, 0, 0.32), body if electric else p["dark_steel"], axis="x", vertices=40)
    m.cyl(0.07, 0.25, (0.45, 0, 0.32), p["iron"], axis="x", vertices=20)
    m.cyl(0.16, 0.06, (0.55, 0, 0.32), p["dark_steel"], axis="x", vertices=32)
    m.cyl(0.25, 0.08, (-0.38, 0, 0.32), body, axis="x", vertices=40)
    m.box((0.7, 0.5, 0.06), (0, 0, 0.03), p["dark_steel"], 0.015)
    if electric:
        # copper windings in a slot, a glowing coil, a terminal box
        m.box((0.4, 0.06, 0.12), (0, -0.3, 0.42), p["copper"], 0.01)
        m.cyl(0.05, 0.02, (-0.15, -0.33, 0.25), lit("motor", (0.3, 0.7, 1.0), 2.5), axis="y", vertices=16)
        m.box((0.3, 0.2, 0.1), (0.05, 0.0, 0.66), p["dark_steel"], 0.02)
        for x in (-0.03, 0.12):
            m.cyl(0.025, 0.08, (x, -0.05, 0.74), p["copper"], vertices=12)
    else:
        # cylinder heads on top, an exhaust pipe
        for x in (-0.15, 0.12):
            m.box((0.2, 0.3, 0.14), (x, 0, 0.66), p["dark_steel"], 0.025)
            m.cyl(0.04, 0.06, (x, -0.1, 0.75), p["copper"], vertices=12)
        tube(m, [(0.25, 0.1, 0.6), (0.35, 0.2, 0.72), (0.42, 0.3, 0.68)], 0.04, p["iron"])


@picture("item-engine-unit", (25, 40))
def engine_unit(m):
    engine_block(m, False)
    rim(m, 60)


@picture("item-electric-engine-unit", (25, 40))
def electric_engine_unit(m):
    engine_block(m, True)
    rim(m, 60)


@picture("item-low-density-structure", (25, 50))
def low_density_structure(m):
    """A light lattice panel: a copper honeycomb in a steel frame."""
    p = P(m)
    slab(m, 0.95, 0.7, 0.06, (0, 0, 0), p["steel"], r=0.04)
    for i in range(5):
        for j in range(4):
            x = -0.36 + i * 0.18 + (0.09 if j % 2 else 0)
            y = -0.24 + j * 0.16
            if abs(x) < 0.42:
                prism(polygon(0.085, 6, math.pi / 6), 0.06, 0.16, (x, y, 0), p["copper"], bevel=0.004, hole=0.06)
    m.box((0.97, 0.05, 0.06), (0, -0.33, 0.16), p["dark_steel"], 0.01)
    m.box((0.97, 0.05, 0.06), (0, 0.33, 0.16), p["dark_steel"], 0.01)
    rim(m, 50)


@picture("item-rocket-fuel", (15, 35))
def rocket_fuel(m):
    """A pressurised fuel canister with a hazard band and a glowing gauge."""
    p = P(m)
    lathe(m, [(0.26, 0), (0.28, 0.04), (0.28, 0.66), (0.2, 0.78), (0.08, 0.84), (0.08, 0.9)], (0, 0, 0), p["red"])
    m.cyl(0.29, 0.05, (0, 0, 0.12), p["dark_steel"])
    m.cyl(0.29, 0.05, (0, 0, 0.58), p["dark_steel"])
    m.cyl(0.285, 0.12, (0, 0, 0.35), p["hazard"])
    m.cyl(0.1, 0.06, (0, 0, 0.93), p["steel"])
    m.cyl(0.07, 0.03, (0, -0.28, 0.48), lit("fuel_gauge", (1.0, 0.55, 0.1), 2.5), axis="y", vertices=24)
    rim(m, 60)


@picture("item-explosives", (20, 45))
def explosives(m):
    """A bundle of red charges strapped together, a lit fuse on top."""
    p = P(m)
    end = mat("charge_end", (0.85, 0.8, 0.7), 0.0, 0.8)
    for (x, y) in ((-0.13, 0.08), (0.13, 0.08), (0.0, -0.13), (-0.26, -0.12), (0.26, -0.12)):
        m.cyl(0.12, 0.8, (x, y, 0.4), p["red"], vertices=24)
        m.cyl(0.1, 0.81, (x, y, 0.4), end, vertices=24)
    for z in (0.2, 0.62):
        m.box((0.78, 0.5, 0.05), (0, -0.02, z), p["hazard"], 0.02)
    tube(m, [(0, -0.13, 0.8), (0.05, -0.15, 0.95), (0.15, -0.1, 1.0)], 0.015, p["black"])
    spark(m, (0.16, -0.1, 1.01), 0.1, lit("fuse", (1.0, 0.7, 0.2), 4), rays=7, seed=2)


def tiles(m, material, joints=None, hazard=False):
    p = P(m)
    for k in range(2):
        with group(m, (0.02 * k, -0.02 * k, 0.12 * k), (0, 0, 0.12 * k - 0.06)):
            m.box((0.9, 0.9, 0.11), (0, 0, 0.055), material, 0.025)
            if hazard:
                m.box((0.86, 0.86, 0.01), (0, 0, 0.112), p["hazard"], 0.0)
            else:
                for t in (-0.15, 0.15):
                    m.box((0.9, 0.012, 0.006), (0, t, 0.11), joints, 0)
                    m.box((0.012, 0.9, 0.006), (t, 0, 0.11), joints, 0)


def concrete_mat():
    return mat("concrete", (0.5, 0.49, 0.47), 0.0, 0.9, noise=0.4)


def reinforced(m, hazard=False):
    """Refined concrete: a slab half poured over its steel mesh, so that it
    never reads as plain concrete, even in a belt-sized icon."""
    slab = mat("refined_concrete", (0.17, 0.19, 0.22), 0.05, 0.6, noise=0.25)
    bars = mat("rebar", (0.60, 0.20, 0.06), 0.55, 0.5, noise=0.35)
    m.box((0.98, 0.98, 0.1), (0, 0, 0.05), slab, 0.02)
    m.box((0.98, 0.5, 0.3), (0, 0.24, 0.16), slab, 0.025)
    for k in range(5):
        u = (k - 2) * 0.184
        m.rod((-0.47, u, 0.17), (0.47, u, 0.17), 0.032, bars, vertices=12)
        m.rod((u, -0.47, 0.22), (u, 0.47, 0.22), 0.032, bars, vertices=12)
    if hazard:
        m.box((0.94, 0.46, 0.012), (0, 0.24, 0.312), P(m)["hazard"], 0)


@picture("item-concrete", (10, 50))
def concrete(m):
    tiles(m, concrete_mat(), mat("joint", (0.25, 0.25, 0.25), 0, 0.9))


@picture("item-refined-concrete", (25, 45))
def refined_concrete(m):
    reinforced(m)


@picture("item-hazard-concrete", (10, 50))
def hazard_concrete(m):
    tiles(m, concrete_mat(), hazard=True)


@picture("item-refined-hazard-concrete", (25, 45))
def refined_hazard_concrete(m):
    reinforced(m, hazard=True)


@picture("item-landfill", (15, 45))
def landfill(m):
    """A steel tray of packed earth and gravel."""
    p = P(m)
    dirt = mat("dirt", (0.36, 0.27, 0.18), 0.0, 0.95, noise=0.5)
    gravel = mat("gravel", (0.26, 0.24, 0.22), 0, 0.9, noise=0.4)
    m.box((0.9, 0.9, 0.3), (0, 0, 0.15), p["steel"], 0.03)
    m.box((0.82, 0.82, 0.3), (0, 0, 0.17), dirt, 0.02)
    rnd = random.Random(3)
    m.sphere(0.4, (0, 0, 0.3), dirt, scale=(1, 1, 0.35))
    for k in range(18):
        x, y = rnd.uniform(-0.33, 0.33), rnd.uniform(-0.33, 0.33)
        z = 0.3 + 0.14 * max(0.0, 1 - (x * x + y * y) / 0.16) ** 0.5
        m.sphere(rnd.uniform(0.035, 0.06), (x, y, z), gravel, scale=(1, 0.8, 0.5))
    for x in (-0.45, 0.45):
        m.box((0.05, 0.92, 0.08), (x, 0, 0.28), p["amber"], 0.01)


@picture("item-flying-robot-frame", (20, 60))
def flying_robot_frame(m):
    """A bare robot chassis: a hull, two rotor rings and a camera eye."""
    p = P(m)
    m.sphere(0.3, (0, 0, 0.35), p["steel"], scale=(1.2, 1, 0.75))
    m.torus(0.33, 0.035, (0, 0, 0.35), p["amber"])
    for sx in (-1, 1):
        m.rod((sx * 0.3, 0, 0.4), (sx * 0.55, 0, 0.5), 0.035, p["dark_steel"])
        m.torus(0.17, 0.045, (sx * 0.6, 0, 0.52), p["dark_steel"])
        m.cyl(0.15, 0.015, (sx * 0.6, 0, 0.52), mat("rotor", (0.2, 0.2, 0.22), 0.6, 0.4), vertices=32)
        m.cyl(0.03, 0.05, (sx * 0.6, 0, 0.52), p["steel"])
    m.sphere(0.08, (0, -0.3, 0.33), lit("robot_eye", (1.0, 0.55, 0.1), 3), scale=(1, 0.5, 1))
    m.cyl(0.1, 0.04, (0, -0.29, 0.33), p["dark_steel"], axis="y")
    rim(m, 60)


def pellets(m, glow, seed=1):
    rnd = random.Random(seed)
    for k in range(5):
        a = 2 * math.pi * k / 4 + rnd.uniform(-0.2, 0.2)
        d = 0.27 if k else 0
        m.sphere(0.17, (d * math.cos(a), d * math.sin(a), 0.15 + (0 if k else 0.14)), glow, scale=(1, 1, 0.75))


@picture("item-uranium-235", (15, 45))
def uranium_235(m):
    pellets(m, lit("u235", (0.25, 0.9, 0.15), 0.9), 2)
    glow_light(m, (0, -0.3, 0.4), (0.35, 1.0, 0.25), 15)


@picture("item-uranium-238", (15, 45))
def uranium_238(m):
    pellets(m, mat("u238", (0.12, 0.28, 0.1), 0.6, 0.35, noise=0.2, emit=((0.2, 0.6, 0.15), 0.25)), 3)


def fuel_cell(m, glow):
    p = P(m)
    m.cyl(0.3, 0.85, (0, 0, 0.43), p["steel"], vertices=40)
    for k in range(4):  # windows on the pellet stack
        a = -math.pi / 2 + (k - 1.5) * 0.55
        m.box((0.09, 0.04, 0.55), (0.29 * math.cos(a), 0.29 * math.sin(a), 0.43), glow, 0.01,
              rotation=(0, 0, a + math.pi / 2))
    for z in (0.08, 0.78):
        m.cyl(0.32, 0.1, (0, 0, z), p["dark_steel"], vertices=40)
    m.cyl(0.31, 0.04, (0, 0, 0.88), p["hazard"], vertices=40)
    m.cyl(0.08, 0.06, (0, 0, 0.92), p["steel"], vertices=20)


@picture("item-uranium-fuel-cell", (15, 35))
def uranium_fuel_cell(m):
    fuel_cell(m, lit("u235", (0.25, 0.9, 0.15), 0.9))
    glow_light(m, (0, -0.45, 0.45), (0.35, 1.0, 0.25), 12)
    rim(m, 50)


@picture("item-depleted-uranium-fuel-cell", (15, 35))
def depleted_fuel_cell(m):
    fuel_cell(m, mat("depleted", (0.12, 0.2, 0.1), 0.3, 0.5, emit=((0.15, 0.4, 0.12), 0.3)))
    rim(m, 50)


@picture("item-nuclear-fuel", (15, 40))
def nuclear_fuel(m):
    """A canister of green glowing fuel in a titanium cage."""
    p = P(m)
    lathe(m, [(0.24, 0.0), (0.26, 0.05), (0.26, 0.7), (0.15, 0.82), (0.08, 0.86), (0.08, 0.92)], (0, 0, 0), p["clear"],
          cap_top=False)
    lathe(m, [(0.22, 0.03), (0.22, 0.6)], (0, 0, 0), lit("nuclear_fuel", (0.3, 1.0, 0.2), 1.0, base=(0.3, 1.0, 0.2)))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.box((0.05, 0.05, 0.8), (0.27 * math.cos(a), 0.27 * math.sin(a), 0.42), p["titanium"], 0.01)
    for z in (0.04, 0.72):
        m.torus(0.27, 0.03, (0, 0, z), p["titanium"])
    m.cyl(0.1, 0.06, (0, 0, 0.94), p["red"])
    glow_light(m, (0, -0.35, 0.35), (0.3, 1.0, 0.2), 15)


@picture("item-barrel", (15, 35))
def barrel(m, painted=None):
    """An empty steel barrel: ribs, an amber band, a bung on top. With
    `painted` ("side" or "top"), only that part shows, in white: the mask the
    game tints in the colour of the fluid (prototypes/barrels.lua)."""
    p = P(m)
    parts = [
        lathe(m, [(0.3, 0), (0.33, 0.1), (0.34, 0.45), (0.33, 0.8), (0.3, 0.9)], (0, 0, 0), p["steel"]),
        *(m.torus(0.343, 0.022, (0, 0, z), p["dark_steel"]) for z in (0.3, 0.6)),
        m.cyl(0.345, 0.12, (0, 0, 0.45), p["amber"]),
        m.torus(0.29, 0.025, (0, 0, 0.9), p["steel"]),
        m.cyl(0.05, 0.03, (0.15, 0.05, 0.91), p["dark_steel"], vertices=16),
    ]
    if painted:
        white = mat("barrel_mask", (0.95, 0.95, 0.95), 0.1, 0.5)
        for part in parts:  # they still hide what they cover
            part.is_holdout = True
        if painted == "side":
            lathe(m, [(0.334, 0.11), (0.342, 0.45), (0.334, 0.79)], (0, 0, 0), white, cap_top=False)
        else:
            m.cyl(0.275, 0.012, (0, 0, 0.9), white, vertices=40)


def tipped_barrel(m, painted=None):
    """The barrel being emptied: lying, its lid towards the lower right."""
    with group(m, (0, 0, 0), (0, 1.95, -0.55)):
        barrel(m, painted)


picture("item-barrel-side-mask", (15, 35))(lambda m: barrel(m, "side"))
picture("item-barrel-top-mask", (15, 35))(lambda m: barrel(m, "top"))
picture("item-barrel-tipped", (15, 35))(tipped_barrel)
picture("item-barrel-tipped-side-mask", (15, 35))(lambda m: tipped_barrel(m, "side"))
picture("item-barrel-tipped-top-mask", (15, 35))(lambda m: tipped_barrel(m, "top"))


@picture("item-rocket-part", (25, 40))
def rocket_part(m):
    """A rocket hull section: a white ring with ribs and an amber band."""
    p = P(m)
    m.ring(0.5, 0.4, 0, 0.6, (0, 0, 0), p["white"])
    m.ring(0.505, 0.4, 0.25, 0.35, (0, 0, 0), p["amber"])
    for z in (0.02, 0.58):
        m.ring(0.51, 0.45, z - 0.02, z + 0.02, (0, 0, 0), p["steel"])
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.box((0.03, 0.06, 0.56), (0.43 * math.cos(a), 0.43 * math.sin(a), 0.3), p["dark_steel"], 0.005, rotation=(0, 0, a))
    rim(m, 60)
