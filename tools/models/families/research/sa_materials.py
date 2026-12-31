"""Space Age materials and parts: the metals of Vulcanus, Fulgora and Aquilo,
carbon, ice, the electromagnetic parts, the quantum processor, the fusion
cell, quality modules, the space platform items and the asteroid chunks."""

import math
import random

from . import (P, mat, lit, picture, group, prism, polygon, rounded_rect, slab, lathe, tube, helix, star,
               glow_light, rim, spark)
from . import circuits, materials
from families import kit
from families.transport_belt import obj_from_bmesh

try:
    import bmesh
except ImportError:  # read outside Blender
    bmesh = None


def tungsten_mat():
    return mat("tungsten", (0.22, 0.24, 0.3), 0.95, 0.35, noise=0.15)


def holmium_mat():
    return mat("holmium", (0.85, 0.45, 0.6), 1.0, 0.25, noise=0.1)


def lithium_mat():
    return mat("lithium", (0.9, 0.92, 0.95), 0.9, 0.32, noise=0.08, coat=(0.75, 0.85, 1.0))


def basalt_mat():
    return mat("basalt", (0.07, 0.065, 0.065), 0.1, 0.8, noise=0.4)


# ---------------------------------------------------------------- Vulcanus

@picture("item-tungsten-plate", (10, 55))
def tungsten_plate(m):
    """Two heavy dark-blue plates, their edges still glowing from the cast."""
    p = P(m)
    tungsten = tungsten_mat()
    face = mat("tungsten_face", (0.3, 0.33, 0.42), 0.95, 0.25)
    ember = lit("cast_edge", (1.0, 0.35, 0.05), 1.0, base=(0.5, 0.12, 0.02))
    for k in range(2):
        with group(m, (0.02 * k, -0.03 * k, 0.15 * k), (0, 0, 0.14 * k - 0.07)):
            slab(m, 0.95, 0.64, 0.13, (0, 0, 0), tungsten, r=0.03, bevel=0.03)
            slab(m, 0.97, 0.66, 0.025, (0, 0, 0.05), ember, r=0.035, bevel=0.005)
            slab(m, 0.72, 0.42, 0.02, (0, 0, 0.125), face, r=0.02)
            for x in (-0.2, 0.0, 0.2):  # cast ribs
                m.box((0.05, 0.42, 0.025), (x, 0, 0.14), tungsten, 0.008)
            if k == 1:
                star(0.08, 0.014, (0.33, -0.2, 0.15), p["amber"])
    glow_light(m, (0, -0.6, 0.1), (1.0, 0.4, 0.1), 8)
    rim(m, 70, color=(1.0, 0.75, 0.55))


@picture("item-tungsten-carbide", (15, 45))
def tungsten_carbide(m):
    """A heap of hard, dark, faceted carbide blocks with a steel sheen."""
    carbide = mat("carbide", (0.12, 0.12, 0.14), 0.7, 0.3, noise=0.2, coat=(0.6, 0.65, 0.8))
    carbide2 = mat("carbide2", (0.18, 0.17, 0.2), 0.75, 0.25, noise=0.2)
    rnd = random.Random(8)
    for k in range(8):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0.12, 0.34) if k else 0
        z = 0.0 if k else 0.12
        size = rnd.uniform(0.16, 0.22) if k else 0.26
        prism(polygon(size, 3, rnd.uniform(0, 1)), 0, size * 0.9, (d * math.cos(a), d * math.sin(a), z),
              carbide if k % 2 else carbide2, rotation=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0), bevel=0.02)
    rim(m, 80)


# ---------------------------------------------------------------- Fulgora

@picture("item-holmium-plate", (10, 55))
def holmium_plate(m):
    """Two sheets of bright pink corrugated holmium."""
    holmium = mat("holmium_sheet", (0.72, 0.10, 0.34), 0.5, 0.3, noise=0.08)
    for k in range(2):
        with group(m, (0.03 * k, -0.05 * k, 0.16 * k), (0, 0, 0.14 * k - 0.07)):
            corrugated(holmium)
    rim(m, 50, color=(1.0, 0.8, 0.9))


def corrugated(material, waves=4, steps=48):
    bm = bmesh.new()
    rows = []
    for i in range(steps + 1):
        x = i / steps - 0.5
        z = 0.06 + 0.045 * math.sin(2 * math.pi * waves * x)
        rows.append([bm.verts.new((x, y, z + h)) for y, h in ((-0.33, 0), (0.33, 0), (0.33, 0.05), (-0.33, 0.05))])
    for p, q in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bmesh(bm, "corrugated", material, 0.004)


@picture("item-superconductor", (20, 45))
def superconductor(m):
    """A flat ribbon of layered holmium and copper on a steel reel, its core
    glowing a cold magenta."""
    p = P(m)
    holmium = holmium_mat()
    glow = lit("sc_glow", (0.95, 0.3, 0.9), 1.0, base=(0.6, 0.2, 0.55))
    for x in (-0.22, 0.22):  # the reel, axis across the view
        m.cyl(0.38, 0.04, (x, 0.1, 0.4), p["steel"], axis="x", vertices=48)
    for k, r in enumerate((0.31, 0.28, 0.25, 0.22)):  # wound layers: holmium, glowing core, copper
        m.cyl(r, 0.4 - 0.002 * k, (0, 0.1, 0.4), (holmium, glow, p["copper"], holmium)[k], axis="x", vertices=48)
    m.cyl(0.07, 0.52, (0, 0.1, 0.4), p["dark_steel"], axis="x", vertices=24)
    # the loose end of the ribbon unrolled towards the viewer
    m.box((0.36, 0.5, 0.03), (0, -0.3, 0.06), holmium, 0.008, rotation=(0.2, 0, 0))
    m.box((0.2, 0.5, 0.034), (0, -0.3, 0.06), glow, 0.004, rotation=(0.2, 0, 0))
    m.box((0.36, 0.2, 0.03), (0, -0.05, 0.12), holmium, 0.008, rotation=(0.8, 0, 0))
    glow_light(m, (0.2, -0.5, 0.4), (0.95, 0.3, 0.9), 10)
    rim(m, 70)


@picture("item-supercapacitor", (15, 35))
def supercapacitor(m):
    """A fat capacitor can: blue sleeve, stacked glowing plates behind a window,
    holmium terminals."""
    p = P(m)
    holmium = holmium_mat()
    sleeve = mat("cap_sleeve", (0.08, 0.2, 0.6), 0.3, 0.35, coat=(0.8, 0.9, 1.0))
    charge = lit("cap_charge", (0.4, 0.75, 1.0), 1.2)
    m.cyl(0.32, 0.72, (0, 0, 0.38), sleeve, vertices=48)
    for k in range(5):  # the charged plate stack seen through a slot
        m.box((0.18, 0.04, 0.035), (0, -0.31, 0.2 + 0.09 * k), charge, 0.006)
    m.box((0.24, 0.03, 0.48), (0, -0.305, 0.38), p["clear"], 0.01)
    for z in (0.04, 0.72):
        m.cyl(0.33, 0.07, (0, 0, z), p["steel"], vertices=48)
    m.torus(0.33, 0.02, (0, 0, 0.6), p["amber"])
    for x in (-0.13, 0.13):
        m.cyl(0.055, 0.14, (x, 0.02, 0.82), holmium, vertices=24)
        m.cyl(0.075, 0.03, (x, 0.02, 0.89), holmium, vertices=24)
    glow_light(m, (0, -0.55, 0.38), (0.4, 0.75, 1.0), 10)
    rim(m, 70)


# ---------------------------------------------------------------- Aquilo

@picture("item-lithium", (20, 45))
def lithium(m):
    """Soft silvery lithium flakes heaped on a steel tray."""
    p = P(m)
    flake = lithium_mat()
    dull = mat("lithium_dull", (0.62, 0.64, 0.66), 0.8, 0.45, noise=0.25)
    slab(m, 0.8, 0.65, 0.06, (0, 0, 0), p["dark_steel"], r=0.05)
    m.box((0.82, 0.05, 0.08), (0, -0.32, 0.05), p["amber"], 0.01)
    rnd = random.Random(6)
    for k in range(22):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0, 0.3)
        z = 0.06 + 0.3 * (1 - d / 0.3)
        prism(polygon(rnd.uniform(0.09, 0.16), rnd.choice((4, 5, 6)), rnd.random()), 0, 0.04,
              (d * math.cos(a), d * math.sin(a) * 0.8, z), flake if k % 3 else dull,
              rotation=(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), 0), bevel=0.01)
    rim(m, 70, color=(0.85, 0.9, 1.0))


@picture("item-lithium-plate", (15, 42))
def lithium_plate(m):
    """Three soft grey-green blocks on a dark oxide base."""
    lithium = mat("lithium_block", (0.44, 0.60, 0.48), 0.35, 0.38, noise=0.12)
    oxide = mat("lithium_oxide", (0.13, 0.21, 0.16), 0.3, 0.6, noise=0.12)
    for x, y, z, turn in ((-0.25, 0.14, 0, 0.1), (0.27, 0.05, 0, -0.15), (-0.02, -0.02, 0.29, 0.3)):
        with group(m, (x, y, z), (0, 0, turn)):
            m.box((0.46, 0.46, 0.12), (0, 0, 0.06), oxide, 0.015)
            m.box((0.46, 0.46, 0.16), (0, 0, 0.19), lithium, 0.03)
    rim(m, 45)


def ice_mat():
    return mat("ice", (0.72, 0.88, 1.0), 0.0, 0.08, transmission=0.85)


@picture("item-ice", (20, 45))
def ice(m):
    """Three cut blocks of clear blue ice, frost on their edges."""
    ice_ = ice_mat()
    frost = mat("frost", (0.86, 0.93, 1.0), 0.0, 0.75, noise=0.25)
    for (x, y, z, rot, s) in ((-0.2, 0.12, 0.17, 0.2, 0.34), (0.2, -0.05, 0.15, -0.3, 0.3), (0.0, 0.0, 0.48, 0.6, 0.27)):
        m.box((s, s, s), (x, y, z), ice_, 0.04, rotation=(0, 0, rot))
        m.box((s * 0.9, s * 0.9, 0.02), (x, y, z + s / 2), frost, 0.01, rotation=(0, 0, rot))
    glow_light(m, (0, -0.5, 0.4), (0.5, 0.8, 1.0), 6)
    rim(m, 80, color=(0.75, 0.9, 1.0))


@picture("item-ice-platform", (10, 50))
def ice_platform(m):
    """A floating tile of thick ice held in a steel frame."""
    p = P(m)
    frost = mat("frost", (0.86, 0.93, 1.0), 0.0, 0.75, noise=0.25)
    m.box((0.9, 0.9, 0.18), (0, 0, 0.09), ice_mat(), 0.03)
    m.box((0.8, 0.8, 0.06), (0, 0, 0.05), mat("deep_water", (0.03, 0.1, 0.2), 0.0, 0.2), 0.01)
    rnd = random.Random(2)
    for k in range(12):  # frost patches on the surface
        prism(polygon(rnd.uniform(0.03, 0.07), 5, rnd.random()), 0.18, 0.186,
              (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 0), frost, bevel=0.004)
    for s in (-1, 1):
        m.box((0.95, 0.06, 0.08), (0, s * 0.45, 0.14), p["steel"], 0.01)
        m.box((0.06, 0.95, 0.08), (s * 0.45, 0, 0.14), p["steel"], 0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.06, 0.1, (sx * 0.45, sy * 0.45, 0.16), p["amber"], vertices=16)
    rim(m, 60, color=(0.75, 0.9, 1.0))


@picture("item-foundation", (10, 50))
def foundation(m):
    """A heavy concrete tile on steel piles: building ground anywhere."""
    p = P(m)
    concrete = materials.concrete_mat()
    m.box((0.9, 0.9, 0.16), (0, 0, 0.32), concrete, 0.03)
    m.box((0.92, 0.92, 0.05), (0, 0, 0.25), p["steel"], 0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.07, 0.28, (sx * 0.33, sy * 0.33, 0.12), p["dark_steel"], vertices=20)
            m.cone(0.07, 0.0, 0.1, (sx * 0.33, sy * 0.33, -0.07), p["dark_steel"], rotation=(math.pi, 0, 0), vertices=20)
    m.box((0.86, 0.86, 0.01), (0, 0, 0.405), p["hazard"], 0.0)
    m.box((0.7, 0.7, 0.012), (0, 0, 0.408), concrete, 0.0)
    rim(m, 60)


# ---------------------------------------------------------------- carbon

@picture("item-carbon", (15, 50))
def carbon(m):
    """Pressed black carbon briquettes."""
    black = mat("carbon", (0.035, 0.035, 0.04), 0.2, 0.55, noise=0.3)
    rnd = random.Random(3)
    for k, (x, y, z) in enumerate(((-0.2, 0.1, 0), (0.18, 0.12, 0), (0.0, -0.15, 0), (0.0, 0.05, 0.16))):
        piece = m.sphere(0.2, (x, y, z + 0.1), black, scale=(1.15, 0.85, 0.55))
        piece.rotation_euler = (0, 0, rnd.uniform(-0.5, 0.5))
    rim(m, 90)


@picture("item-carbon-fiber", (15, 40))
def carbon_fiber(m):
    """A spool of black woven fiber with its loose ribbon."""
    p = P(m)
    fiber = mat("fiber", (0.05, 0.05, 0.06), 0.4, 0.3, coat=(0.7, 0.75, 0.8), noise=0.3)
    for y in (-0.22, 0.22):
        m.cyl(0.36, 0.04, (0, y, 0.38), p["amber"], axis="y", vertices=48)
    m.cyl(0.29, 0.42, (0, 0, 0.38), fiber, axis="y", vertices=48)
    for k in range(9):  # the weave
        y = -0.18 + 0.045 * k
        m.torus(0.29, 0.012, (0, y, 0.38), mat("fiber_thread", (0.1, 0.1, 0.11), 0.5, 0.25),
                rotation=(math.pi / 2, 0, 0.0))
    m.cyl(0.08, 0.5, (0, 0, 0.38), p["steel"], axis="y", vertices=24)
    m.box((0.55, 0.3, 0.02), (0.35, -0.05, 0.08), fiber, 0.006, rotation=(0, -0.3, 0))
    for k in range(5):
        m.box((0.55, 0.008, 0.024), (0.35, -0.17 + 0.06 * k, 0.08), mat("fiber_thread", (0.1, 0.1, 0.11), 0.5, 0.25),
              0, rotation=(0, -0.3, 0))
    rim(m, 80)


# ---------------------------------------------------------------- processors and power

@picture("item-quantum-processor", (10, 50))
def quantum_processor(m):
    """A dark board carrying a glass dome over an entangled pair of glowing
    crystals, gold traces running to its edges."""
    p = P(m)
    board = mat("pcb_quantum", (0.05, 0.06, 0.12), 0.3, 0.35)
    slab(m, 0.9, 0.9, 0.06, (0, 0, 0), board, r=0.05)
    circuits.traces(m, 0.062, p["gold"], [(-0.42, y, -0.2, y) for y in (-0.2, -0.07, 0.07, 0.2)] +
                    [(0.2, y, 0.42, y) for y in (-0.2, -0.07, 0.07, 0.2)] +
                    [(x, 0.2, x, 0.42) for x in (-0.1, 0.1)] + [(x, -0.42, x, -0.2) for x in (-0.1, 0.1)])
    m.cyl(0.26, 0.06, (0, 0, 0.09), p["titanium"], vertices=48)
    m.cyl(0.22, 0.02, (0, 0, 0.12), lithium_mat(), vertices=48)
    crystal = lit("qubit", (0.4, 0.9, 1.0), 1.2)
    for s in (-1, 1):
        m.cone(0.05, 0.0, 0.2, (s * 0.07, 0, 0.23), crystal, vertices=6)
        m.cone(0.05, 0.0, 0.08, (s * 0.07, 0, 0.09), crystal, rotation=(math.pi, 0, 0), vertices=6)
    tube(m, [(-0.07, 0, 0.3), (0, -0.05, 0.36), (0.07, 0, 0.3)], 0.008, crystal)
    lathe(m, [(0.22, 0.13), (0.22, 0.2)] + [(0.22 * math.cos(t), 0.2 + 0.22 * math.sin(t))
                                             for t in (0.4, 0.8, 1.2, 1.5)] + [(0.01, 0.42)], (0, 0, 0), p["clear"],
          cap_top=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.12, 0.12, 0.04), (sx * 0.36, sy * 0.36, 0.08), p["gold"], 0.01)
    glow_light(m, (0, -0.35, 0.4), (0.4, 0.9, 1.0), 14)
    rim(m, 60)


@picture("item-fusion-power-cell", (15, 35))
def fusion_power_cell(m):
    """A titanium capsule lying down, a hot pink-white plasma column in its
    window, cooling rings and gold contacts at the ends."""
    p = P(m)
    plasma = lit("plasma", (1.0, 0.5, 0.9), 1.3)
    core = lit("plasma_core", (1.0, 0.9, 1.0), 1.3)
    with group(m, (0, 0, 0.3), (0, math.pi / 2, 0.35)):
        m.cyl(0.26, 0.9, (0, 0, 0), p["titanium"], vertices=48)
        m.cyl(0.18, 0.62, (0, 0, 0), plasma, vertices=40)
        m.cyl(0.08, 0.64, (0, 0, 0), core, vertices=24)
        for k in range(3):  # windows between the cooling rings
            a = -math.pi / 2 + (k - 1) * 0.8
            m.box((0.12, 0.05, 0.62), (0.25 * math.cos(a), 0.25 * math.sin(a), 0), p["clear"], 0.01,
                  rotation=(0, 0, a + math.pi / 2))
        for z in (-0.33, -0.11, 0.11, 0.33):
            m.torus(0.27, 0.03, (0, 0, z), p["dark_steel"])
        for s in (-1, 1):
            m.cyl(0.27, 0.06, (0, 0, s * 0.45), p["gold"], vertices=48)
            m.cyl(0.1, 0.06, (0, 0, s * 0.5), p["gold"], vertices=24)
    glow_light(m, (0, -0.5, 0.35), (1.0, 0.5, 0.9), 15)
    rim(m, 70)


# ---------------------------------------------------------------- quality modules

QUALITY = (1.0, 0.45, 0.06)


def diamond(size):
    s = size
    return [(0, 0.6 * s), (0.45 * s, 0.15 * s), (0, -0.6 * s), (-0.45 * s, 0.15 * s)]


def quality_module(m, level):
    """The modules' vials (modules.py) of amber liquid, a diamond on the clip."""
    from .modules import vials
    vials(m, "quality", QUALITY, diamond(0.2), level)


@picture("item-quality-module-1", (0, 25))
def quality_module_1(m):
    quality_module(m, 1)


@picture("item-quality-module-2", (0, 25))
def quality_module_2(m):
    quality_module(m, 2)


@picture("item-quality-module-3", (0, 25))
def quality_module_3(m):
    quality_module(m, 3)


# ---------------------------------------------------------------- space platform

def truss(m, w, z, material):
    """A square lattice frame w x w at height z."""
    t = 0.05
    for s in (-1, 1):
        m.box((w, t, t), (0, s * w / 2, z), material, 0.008)
        m.box((t, w, t), (s * w / 2, 0, z), material, 0.008)
    for a in (math.pi / 4, -math.pi / 4):
        m.box((w * 1.35, t * 0.7, t * 0.7), (0, 0, z), material, 0.006, rotation=(0, 0, a))


@picture("item-space-platform-foundation", (15, 45))
def space_platform_foundation(m):
    """A light deck panel on a double lattice: walkable plates, open truss."""
    p = P(m)
    truss(m, 0.9, 0.04, p["titanium"])
    truss(m, 0.9, 0.24, p["titanium"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.03, 0.22, (sx * 0.45, sy * 0.45, 0.14), p["steel"], vertices=12)
            m.sphere(0.05, (sx * 0.45, sy * 0.45, 0.26), p["amber"])
    deck = mat("deck", (0.45, 0.47, 0.5), 0.8, 0.4, noise=0.2)
    for i in range(2):
        for j in range(2):
            m.box((0.4, 0.4, 0.03), (-0.21 + 0.42 * i, -0.21 + 0.42 * j, 0.29), deck, 0.01)
    rim(m, 70, color=(0.75, 0.85, 1.0))


@picture("item-space-platform-starter-pack", (20, 35))
def space_platform_starter_pack(m):
    """A sealed launch crate with the folded hub on top: a platform in a box."""
    p = P(m)
    crate = p["dark_steel"]
    m.box((0.8, 0.7, 0.5), (0, 0, 0.25), crate, 0.04)
    for z in (0.06, 0.44):
        m.box((0.83, 0.73, 0.06), (0, 0, z), p["amber"], 0.015)
    for sx in (-1, 1):
        m.box((0.05, 0.73, 0.5), (sx * 0.39, 0, 0.25), p["steel"], 0.01)
    star(0.1, 0.02, (0, -0.355, 0.25), p["duo_star"], (math.pi / 2, 0, 0))
    # the folded hub: a short drum, solar wings folded flat, an antenna
    m.cyl(0.22, 0.2, (0, 0, 0.6), p["titanium"], vertices=40)
    m.cyl(0.24, 0.04, (0, 0, 0.7), p["amber"], vertices=40)
    cell = mat("solar_cell", (0.04, 0.08, 0.25), 0.6, 0.15, coat=(0.6, 0.7, 1.0))
    for sx in (-1, 1):
        m.box((0.3, 0.32, 0.03), (sx * 0.33, 0, 0.73), cell, 0.008, rotation=(0, sx * 0.25, 0))
    m.cyl(0.012, 0.3, (0.08, 0, 0.87), p["steel"], vertices=8)
    m.sphere(0.03, (0.08, 0, 1.02), lit("beacon", (1.0, 0.6, 0.15), 1.3))
    rim(m, 70)


# ---------------------------------------------------------------- asteroid chunks

def rock(m, radius, location, material, seed, rough=0.3, scale=(1, 1, 1), subdivisions=2):
    """A faceted rock: an icosphere pushed in and out by noise, flat shaded."""
    import bmesh
    import bpy
    from mathutils import Vector, noise
    rnd = random.Random(seed)
    offset = Vector((rnd.uniform(0, 50), rnd.uniform(0, 50), rnd.uniform(0, 50)))
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    for v in bm.verts:
        n = noise.noise(v.co * (2.2 / radius) + offset) + 0.5 * noise.noise(v.co * (5 / radius) + offset)
        v.co *= 1 + rough * n
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    mesh = bpy.data.meshes.new("rock")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("rock", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (rnd.random(), rnd.random(), rnd.random())
    return kit.H["finish"](obj, material, 0)


def chunk(m, stone, seed, inserts=None, insert_count=0, size=0.42):
    """A faceted asteroid fragment; `inserts` dot the side facing the viewer
    (metal grains, crystals or glowing seams)."""
    rnd = random.Random(seed)
    rock(m, size, (0, 0, size * 0.8), stone, seed, 0.32, (1.15, 0.95, 0.85))
    for k in range(insert_count):
        a, e = rnd.uniform(-math.pi * 0.85, -math.pi * 0.35), rnd.uniform(-0.3, 0.7)
        d = size * 0.98
        location = (d * math.cos(a) * math.cos(e) * 1.1, d * math.sin(a) * math.cos(e), size * 0.8 + d * math.sin(e) * 0.8)
        inserts(m, location, rnd)


@picture("item-metallic-asteroid-chunk", (15, 30))
def metallic_chunk(m):
    rock = mat("ast_metal_rock", (0.3, 0.27, 0.25), 0.4, 0.7, noise=0.5, veins=(0.6, 0.6, 0.62))
    grain = mat("ast_grain", (0.75, 0.75, 0.78), 1.0, 0.25)

    def nugget(m, location, rnd):
        prism(polygon(rnd.uniform(0.06, 0.11), 5, rnd.random()), -0.04, 0.04, location, grain,
              rotation=(rnd.random(), rnd.random(), 0), bevel=0.01)
    chunk(m, rock, 1, nugget, 9)
    rim(m, 90)


@picture("item-carbonic-asteroid-chunk", (15, 30))
def carbonic_chunk(m):
    rock = mat("ast_carbon_rock", (0.05, 0.05, 0.055), 0.1, 0.85, noise=0.5)
    soot = mat("ast_soot", (0.12, 0.1, 0.09), 0.0, 0.95, noise=0.6)

    def crust(m, location, rnd):
        prism(polygon(rnd.uniform(0.05, 0.09), 6, rnd.random()), -0.015, 0.015, location, soot,
              rotation=(rnd.random(), rnd.random(), 0), bevel=0.01)
    chunk(m, rock, 2, crust, 7)
    rim(m, 110)


@picture("item-oxide-asteroid-chunk", (15, 30))
def oxide_chunk(m):
    rock = mat("ast_oxide_rock", (0.42, 0.5, 0.58), 0.1, 0.6, noise=0.4)
    crystal = mat("ast_ice", (0.7, 0.88, 1.0), 0.0, 0.08, transmission=0.7)

    def shard(m, location, rnd):
        m.cone(0.05, 0.0, rnd.uniform(0.14, 0.24), location, crystal,
               rotation=(rnd.uniform(-1.2, 1.2), rnd.uniform(-1.2, 1.2), 0), vertices=6)
    chunk(m, rock, 3, shard, 10)
    rim(m, 90, color=(0.75, 0.9, 1.0))


@picture("item-promethium-asteroid-chunk", (15, 30))
def promethium_chunk(m):
    rock = mat("ast_prom_rock", (0.04, 0.04, 0.07), 0.3, 0.6, noise=0.4)
    glow = lit("prom_seam", (0.3, 0.45, 1.0), 1.3)

    def seam(m, location, rnd):
        a = rnd.uniform(0, math.pi)
        m.box((0.18, 0.025, 0.025), location, glow, 0.008, rotation=(rnd.random(), rnd.random(), a))
        m.sphere(0.03, location, glow)
    chunk(m, rock, 4, seam, 9)
    glow_light(m, (0, -0.7, 0.4), (0.3, 0.45, 1.0), 15)
    rim(m, 90, color=(0.6, 0.65, 1.0))
