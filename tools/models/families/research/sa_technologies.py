"""Space Age research pictures that show no building: still lifes of their
subject, with the base pass's motifs (the red gear gem for productivity, a
burst of sparks for damage, streaks for speed)."""

import math
import random

from . import P, mat, lit, picture, group, prism, polygon, slab, lathe, tube, helix, star, glow_light, rim, spark
from . import ammo, circuits, logistics, materials, science
from . import gleba, sa_combat, sa_materials, sa_science
from .technologies import gem, shell_standing

PROD = (0.42, -0.35, 0.45)  # where the productivity gem stands


def productivity(m, builder, location=(0, 0.05, 0), rotation=(0, 0, 0), scale=0.85):
    with group(m, location, rotation, scale):
        builder(m)
    gem(m, PROD, 0.32)


# ---------------------------------------------------------------- productivity series

@picture("tech-asteroid-productivity", (15, 30))
def asteroid_productivity(m):
    productivity(m, sa_materials.metallic_chunk, (-0.05, 0.1, 0), scale=0.9)


@picture("tech-low-density-structure-productivity", (15, 40))
def low_density_structure_productivity(m):
    productivity(m, materials.low_density_structure)


@picture("tech-plastic-productivity", (15, 40))
def plastic_productivity(m):
    productivity(m, materials.plastic_bar)


@picture("tech-processing-unit-productivity", (10, 45))
def processing_unit_productivity(m):
    productivity(m, circuits.processing_unit)


@picture("tech-rocket-fuel-productivity", (15, 30))
def rocket_fuel_productivity(m):
    productivity(m, materials.rocket_fuel, (-0.1, 0.1, 0))


@picture("tech-rocket-part-productivity", (20, 35))
def rocket_part_productivity(m):
    productivity(m, materials.rocket_part, (-0.05, 0.1, 0))


@picture("tech-steel-plate-productivity", (10, 45))
def steel_plate_productivity(m):
    productivity(m, materials.steel_plate)


def scrap_heap(m, seed=5):
    """Fulgoran scrap: bent plates, a gear, a circuit board, cable ends."""
    p = P(m)
    rnd = random.Random(seed)
    rust = mat("scrap_rust", (0.4, 0.25, 0.18), 0.6, 0.6, noise=0.5)
    holmium = sa_materials.holmium_mat()
    for k in range(7):  # bent plates
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0, 0.3)
        m.box((rnd.uniform(0.2, 0.35), rnd.uniform(0.12, 0.22), 0.03), (d * math.cos(a), d * math.sin(a), 0.05 + 0.04 * k),
              (rust, p["steel"], holmium)[k % 3], 0.01, rotation=(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), a))
    with group(m, (0.1, -0.1, 0.3), (0.7, 0.2, 0.3), 0.35):
        materials.iron_gear(m)
    with group(m, (-0.2, 0.0, 0.3), (0.5, -0.3, 0.6), 0.35):
        circuits.electronic_circuit(m)
    tube(m, [(0.2, 0.2, 0.1), (0.3, 0.1, 0.25), (0.35, -0.05, 0.2)], 0.018, p["copper"])


@picture("tech-scrap-recycling-productivity", (15, 35))
def scrap_recycling_productivity(m):
    scrap_heap(m)
    gem(m, PROD, 0.32)
    rim(m, 60)


@picture("tech-research-productivity", (10, 25))
def research_productivity(m):
    """Three Space Age packs side by side, a productivity gem in front."""
    for k, fn in enumerate((sa_science.metallurgic, sa_science.electromagnetic, sa_science.agricultural)):
        with group(m, (-0.36 + 0.3 * k, 0.05 * (k % 2), 0.0), (0, 0, 0), 0.45):
            fn(m)
    gem(m, (0.38, -0.4, 0.35), 0.3)


# ---------------------------------------------------------------- asteroid processing

def crusher_jaws(m, z=0.0):
    """Two toothed steel jaws closing on whatever sits between them."""
    p = P(m)
    for s in (-1, 1):
        with group(m, (s * 0.38, 0, z + 0.35), (0, s * 0.25, 0)):
            m.box((0.16, 0.5, 0.6), (0, 0, 0), p["dark_steel"], 0.03)
            m.box((0.17, 0.52, 0.06), (0, 0, 0.25), p["amber"], 0.01)
            for k in range(4):
                m.cone(0.05, 0.0, 0.1, (-s * 0.12, -0.18 + 0.12 * k, -0.05), p["steel"], rotation=(0, -s * math.pi / 2, 0),
                       vertices=4)


@picture("tech-advanced-asteroid-processing", (15, 30))
def advanced_asteroid_processing(m):
    """An oxide chunk caught in crusher jaws, splitting into ice shards and
    a glowing drop of thruster fuel."""
    crusher_jaws(m)
    with group(m, (0, 0, 0.05), (0, 0, 0), 0.6):
        sa_materials.oxide_chunk(m)
    fuel = lit("thruster_fuel", (1.0, 0.35, 0.15), 1.0)
    oxidizer = lit("oxidizer", (0.35, 0.6, 1.0), 1.0)
    for x, material in ((-0.18, fuel), (0.18, oxidizer)):
        m.sphere(0.06, (x, -0.38, 0.12), material, scale=(1, 1, 1.3))
        m.cone(0.045, 0.0, 0.07, (x, -0.38, 0.2), material, vertices=16)
    spark(m, (0.0, -0.2, 0.55), 0.25, lit("crush_spark", (1.0, 0.75, 0.4), 1.3), rays=8, seed=6)
    glow_light(m, (0, -0.6, 0.3), (1.0, 0.6, 0.4), 10)
    rim(m, 70)


@picture("tech-asteroid-reprocessing", (15, 30))
def asteroid_reprocessing(m):
    """Three chunks turning on an amber cycle ring: one kind made into another."""
    p = P(m)
    m.torus(0.42, 0.03, (0, 0, 0.3), p["amber"], rotation=(0.25, 0, 0))
    for k in range(3):  # arrow heads along the ring
        a = 2 * math.pi * k / 3 + 0.9
        with group(m, (0, 0, 0.3), (0.25, 0, 0)):
            prism([(0, 0.07), (0.1, 0), (0, -0.07)], -0.02, 0.02, (0.42 * math.cos(a), 0.42 * math.sin(a), 0), p["amber"],
                  rotation=(0, 0, a + math.pi / 2), bevel=0.005)
    for k, fn in enumerate((sa_materials.metallic_chunk, sa_materials.carbonic_chunk, sa_materials.oxide_chunk)):
        a = 2 * math.pi * k / 3 - math.pi / 2
        with group(m, (0.42 * math.cos(a), 0.42 * math.sin(a) * 0.95, 0.1 + 0.1 * math.sin(a)), (0, 0, 0), 0.35):
            fn(m)


# ---------------------------------------------------------------- Gleba

@picture("tech-bacteria-cultivation", (15, 35))
def bacteria_cultivation(m):
    """Two dishes, copper and iron colonies, fed from a bioflux capsule."""
    with group(m, (-0.2, 0.15, 0), (0, 0, 0), 0.65):
        gleba.copper_bacteria(m)
    with group(m, (0.22, -0.12, 0), (0, 0, 0), 0.65):
        gleba.iron_bacteria(m)
    with group(m, (0.0, 0.25, 0.28), (0, 0, 0.3), 0.5):
        gleba.bioflux(m)


@picture("tech-bioflux-processing", (15, 30))
def bioflux_processing(m):
    """Bioflux turned into industry: the capsule, a bioplastic bar, sulfur
    crystals and a drop of lubricant."""
    with group(m, (-0.05, 0.2, 0.05), (0, 0, 0.2), 0.7):
        gleba.bioflux(m)
    with group(m, (-0.2, -0.2, 0), (0, 0, -0.3), 0.5):
        materials.plastic_bar(m)
    with group(m, (0.33, -0.12, 0), (0, 0, 0), 0.31):
        materials.sulfur_crystals(m)
    lube = lit("lube", (0.3, 0.9, 0.3), 1.0)
    m.sphere(0.06, (0.4, -0.35, 0.45), lube, scale=(1, 1, 1.3))
    m.cone(0.045, 0.0, 0.07, (0.4, -0.35, 0.53), lube, vertices=16)
    rim(m, 60)


@picture("tech-fish-breeding", (15, 30))
def fish_breeding(m):
    """A glass tank of green water, two fish and a nutrient bar beside it."""
    p = P(m)
    water = mat("tank_water", (0.55, 0.85, 0.75), 0.0, 0.05, transmission=0.9)
    m.box((0.8, 0.5, 0.08), (0, 0, 0.04), p["dark_steel"], 0.02)
    m.box((0.82, 0.52, 0.04), (0, 0, 0.08), p["amber"], 0.01)
    m.box((0.76, 0.46, 0.5), (0, 0, 0.35), p["clear"], 0.02)
    m.box((0.72, 0.42, 0.4), (0, 0, 0.31), water, 0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.04, 0.04, 0.52), (sx * 0.38, sy * 0.23, 0.35), p["steel"], 0.006)
    scales = mat("fish", (0.9, 0.45, 0.15), 0.5, 0.3, coat=(1.0, 0.9, 0.7))
    fin = mat("fish_fin", (0.95, 0.7, 0.3), 0.0, 0.4)
    for (x, z, a) in ((-0.12, 0.38, 0.2), (0.14, 0.24, -0.3)):
        with group(m, (x, -0.02, z), (0, 0, a)):
            m.sphere(0.12, (0, -0.08, 0), scales, scale=(1.6, 0.6, 0.8))
            prism([(0, 0), (0.09, 0.07), (0.09, -0.07)], -0.01, 0.01, (-0.2, 0, 0), fin, rotation=(math.pi / 2, 0, 0),
                  bevel=0.003)
            m.sphere(0.015, (0.12, -0.05, 0.02), p["black"])
    with group(m, (0.4, -0.35, 0.0), (0, 0, 0.4), 0.35):
        gleba.nutrients(m)
    rim(m, 60)


@picture("tech-health", (10, 25))
def health(m):
    """A glowing red heart in an amber steel frame, a pulse line across it."""
    p = P(m)
    heart = lit("heart", (1.0, 0.15, 0.12), 1.2, base=(0.7, 0.05, 0.04))
    pts = []
    for k in range(40):
        t = 2 * math.pi * k / 40
        pts.append((0.022 * 16 * math.sin(t) ** 3,
                    0.022 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
    prism(pts, -0.07, 0.07, (0, 0, 0.48), heart, (math.pi / 2, 0, 0), bevel=0.03)
    frame = [(1.15 * x, 1.15 * y) for x, y in pts]
    prism(frame, -0.04, 0.04, (0, 0.05, 0.48), p["steel"], (math.pi / 2, 0, 0), bevel=0.01)
    prism([(1.22 * x, 1.22 * y) for x, y in pts], -0.03, 0.03, (0, 0.08, 0.48), p["amber"], (math.pi / 2, 0, 0),
          bevel=0.01)
    line = lit("pulse", (1.0, 0.9, 0.85), 1.3)
    wave = [(-0.55, 0.45), (-0.2, 0.45), (-0.12, 0.62), (-0.04, 0.3), (0.04, 0.55), (0.1, 0.45), (0.55, 0.45)]
    for (x0, z0), (x1, z1) in zip(wave, wave[1:]):
        m.rod((x0, -0.1, z0), (x1, -0.1, z1), 0.016, line)
    glow_light(m, (0, -0.5, 0.5), (1.0, 0.2, 0.15), 15)
    rim(m, 60)


# ---------------------------------------------------------------- Vulcanus and Aquilo

@picture("tech-calcite-processing", (15, 30))
def calcite_processing(m):
    """White calcite chunks dissolving in a flask of acid, steam rising."""
    p = P(m)
    calcite = mat("calcite", (0.88, 0.86, 0.8), 0.0, 0.5, noise=0.3)
    with group(m, (0.15, 0.1, 0), (0, 0, 0), 0.85):
        prof = science.sphere_profile(0.3, science.BASE + 0.3, 0.1, 0.85)
        science.vessel(m, "acid", prof, (0.75, 0.9, 0.2), 0.42, 0.6)
        science.foot_and_cap(m, 0.83, 0.1)
    steam = mat("steam", (0.9, 0.92, 0.95), 0.0, 0.9, transmission=0.3)
    for k, (x, z, r) in enumerate(((0.2, 0.95, 0.08), (0.12, 1.08, 0.1), (0.22, 1.2, 0.12))):
        m.sphere(r, (x, 0.1, z), steam)
    rnd = random.Random(3)
    for k in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        prism(polygon(rnd.uniform(0.08, 0.12), 6, rnd.random()), 0, 0.12,
              (-0.3 + 0.12 * math.cos(a), -0.2 + 0.1 * math.sin(a), 0.0 + 0.05 * (k == 0)), calcite,
              rotation=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0), bevel=0.02)
    rim(m, 60)


@picture("tech-rail-support-foundations", (15, 30))
def rail_support_foundations(m):
    """A rail carried on a steel pillar standing in glowing lava."""
    p = P(m)
    lava = lit("lava", (1.0, 0.3, 0.03), 0.7, base=(0.35, 0.06, 0.01))
    crust = mat("basalt", (0.07, 0.065, 0.065), 0.1, 0.8, noise=0.4)
    m.cyl(0.55, 0.05, (0, 0, 0.025), lava, vertices=48)
    rnd = random.Random(2)
    for k in range(16):  # crust plates on the lava
        a, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.2, 0.5)
        prism(polygon(rnd.uniform(0.07, 0.12), 6, rnd.random()), 0.03, 0.07, (d * math.cos(a), d * math.sin(a), 0), crust,
              bevel=0.01)
    m.cyl(0.13, 0.55, (0, 0, 0.3), p["concrete"], vertices=32)
    m.cyl(0.16, 0.06, (0, 0, 0.06), p["dark_steel"], vertices=32)
    m.box((0.5, 0.3, 0.08), (0, 0, 0.6), p["steel"], 0.02)
    m.box((0.52, 0.32, 0.04), (0, 0, 0.56), p["amber"], 0.01)
    with group(m, (0, 0, 0.62), (0, 0, 0), 0.8):
        logistics.rail(m)
    glow_light(m, (0, -0.5, 0.2), (1.0, 0.4, 0.1), 18, 0.5)
    rim(m, 60)


# ---------------------------------------------------------------- weapons

def target_plate(m):
    return m.box((0.85, 0.09, 0.85), (0.1, 0.25, 0.45),
                 mat("blued_steel", (0.30, 0.33, 0.40), 0.95, 0.3, noise=0.15), 0.02, rotation=(0, 0, -0.35))


@picture("tech-artillery-damage", (15, 25))
def artillery_damage(m):
    """An artillery shell standing in the glare of its own blast."""
    blast = lit("blast", (1.0, 0.45, 0.08), 1.3)
    spark(m, (0.15, 0.3, 0.6), 0.7, blast, rays=12, seed=5)
    shell_standing(m, (-0.1, -0.1, 0.0), 0.9)
    glow_light(m, (0.1, -0.2, 0.6), (1.0, 0.5, 0.1), 25, 0.4)
    rim(m, 60)


@picture("tech-electric-weapons-damage", (15, 25))
def electric_weapons_damage(m):
    """A tesla cell discharging an arc into a steel plate."""
    target_plate(m)
    arc = lit("tesla_coil", (0.25, 0.5, 1.0), 0.8, base=(0.2, 0.4, 0.9))
    with group(m, (-0.35, -0.15, 0.0), (0, 0, 0), 0.7):
        sa_combat.tesla_ammo(m)
    pts = [(-0.33, -0.17, 0.62), (-0.2, -0.1, 0.7), (-0.12, -0.02, 0.58), (0.0, 0.05, 0.66), (0.1, 0.12, 0.52)]
    for a0, a1 in zip(pts, pts[1:]):
        m.rod(a0, a1, 0.018, arc)
    spark(m, pts[-1], 0.3, lit("arc_hit", (0.6, 0.8, 1.0), 1.3), rays=10, seed=4)
    glow_light(m, (0.0, -0.3, 0.6), sa_combat.TESLA, 18)
    rim(m, 60)


@picture("tech-railgun-damage", (15, 25))
def railgun_damage(m):
    """A railgun dart punched clean through a steel plate."""
    target_plate(m)
    with group(m, (-0.05, -0.05, 0.25), (0, 0, -0.35), 0.9):
        sa_combat.railgun_ammo(m)
    spark(m, (0.12, 0.2, 0.47), 0.35, lit("impact", (1.0, 0.55, 0.15), 1.3), rays=11, seed=8)
    glow_light(m, (0.1, -0.1, 0.5), (1.0, 0.55, 0.15), 15)
    rim(m, 60)


@picture("tech-railgun-shooting-speed", (15, 25))
def railgun_shooting_speed(m):
    """Three darts in flight one behind the other, blue streaks behind them."""
    streak = lit("rail_streak", (0.45, 0.7, 1.0), 1.0)
    for k in range(3):
        x, z = -0.25 + 0.25 * k, 0.15 + 0.22 * k
        with group(m, (x, 0, z), (0, 0, 0), 0.55):
            sa_combat.railgun_ammo(m)
        m.cone(0.035, 0.0, 0.55, (x - 0.42, 0.18, z + 0.0), streak, rotation=(0, -math.pi / 2, 0.45), vertices=12)
    glow_light(m, (0, -0.4, 0.4), sa_combat.TESLA, 10)


# ---------------------------------------------------------------- logistics

@picture("tech-transport-belt-capacity", (20, 35))
def transport_belt_capacity(m):
    """A belt section carrying stacked plates, four high."""
    p = P(m)
    rubber = mat("belt_rubber", (0.07, 0.07, 0.08), 0.0, 0.7)
    m.box((1.0, 0.5, 0.08), (0, 0, 0.12), rubber, 0.02)
    for s in (-1, 1):
        m.box((1.02, 0.05, 0.16), (0, s * 0.27, 0.12), p["amber"], 0.01)
        for x in (-0.4, 0.0, 0.4):
            m.cyl(0.05, 0.06, (x, s * 0.3, 0.12), p["steel"], axis="y", vertices=16)
    for k in range(6):
        m.box((0.03, 0.5, 0.012), (-0.45 + 0.18 * k, 0, 0.165), p["dark_steel"], 0.0)
    for x, n in ((-0.25, 4), (0.25, 4)):
        for k in range(n):  # a stack of plates on the belt
            with group(m, (x, 0, 0.17 + 0.075 * k), (0, 0, 0.12 * (k % 2) - 0.06)):
                slab(m, 0.34, 0.28, 0.06, (0, 0, 0), (p["iron"], p["copper"])[k % 2], r=0.03, bevel=0.012)
    rim(m, 60)
