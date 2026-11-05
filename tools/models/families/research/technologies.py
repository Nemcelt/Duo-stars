"""Research pictures that are not an item: still lifes of the research's
subject. Shared motifs: a glowing red gear gem for productivity, the Duo
pair of stars (amber and blue) for the combined actions."""

import math
import random

from . import P, mat, lit, picture, group, prism, polygon, slab, lathe, tube, helix, star, glow_light, rim, spark
from . import ammo, combat, materials, circuits, science, modules

RED_GEM = (1.0, 0.28, 0.12)
AMBER_GLOW = (1.0, 0.62, 0.18)
BLUE_GLOW = (0.3, 0.6, 1.0)


def gem(m, location, size=0.3, kind="productivity", color=RED_GEM):
    """The module gem standing up, facing the viewer."""
    prism(modules.gem_outline(kind, size), -0.04, 0.04, location, lit("tech_gem_" + kind, color, 1.4), (math.pi / 2, 0, 0),
          bevel=0.015)
    glow_light(m, (location[0], location[1] - 0.3, location[2]), color, 8)


def duo(m, location, size=0.16):
    """The Duo pair of stars, standing."""
    p = P(m)
    x, y, z = location
    star(size, size * 0.35, (x - size * 0.8, y, z + size * 0.15), p["duo_star"], (math.pi / 2, 0, 0.15))
    star(size * 0.9, size * 0.35, (x + size * 0.8, y, z - size * 0.1), p["duo_blue_star"], (math.pi / 2, 0, -0.2))
    glow_light(m, (x - size, y - 0.3, z), AMBER_GLOW, 6)
    glow_light(m, (x + size, y - 0.3, z), BLUE_GLOW, 6)


def ore_pile(m, material, count=9, radius=0.4, seed=3, height=0.35):
    rnd = random.Random(seed)
    for k in range(count):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0, radius) * (0.3 if k < 2 else 1)
        z = height * max(0.0, 1 - d / radius) * 0.6
        prism(polygon(rnd.uniform(0.1, 0.16), rnd.choice((5, 6, 7)), rnd.uniform(0, 1)), 0, rnd.uniform(0.12, 0.2),
              (d * math.cos(a), d * math.sin(a), z), material,
              rotation=(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), 0), bevel=0.03)


def pickaxe(m, location=(0, 0, 0), rotation=(0, 0, 0), head=None):
    p = P(m)
    with group(m, location, rotation):
        m.cyl(0.035, 0.9, (0, 0, 0), mat("handle", (0.4, 0.24, 0.12), 0.0, 0.6, noise=0.3), vertices=16)
        m.cyl(0.042, 0.22, (0, 0, -0.3), p["leather"], vertices=16)
        m.box((0.1, 0.1, 0.12), (0, 0, 0.42), p["amber"], 0.02)
        for s in (-1, 1):  # the curved head, a pointed pick each side
            pts = [(s * 0.05, 0, 0.45), (s * 0.2, 0, 0.44), (s * 0.34, 0, 0.38), (s * 0.44, 0, 0.28)]
            tube(m, pts, 0.035, head or p["steel"])
            m.cone(0.033, 0.0, 0.1, (s * 0.47, 0, 0.23), head or p["steel"], rotation=(0, s * 2.4, 0), vertices=12)


def wrench(m, location=(0, 0, 0), rotation=(0, 0, 0), material=None):
    p = P(m)
    material = material or p["steel"]
    with group(m, location, rotation):
        m.box((0.07, 0.03, 0.7), (0, 0, 0), material, 0.012)
        prism([(0.08, 0.0), (0.1, 0.12), (0.04, 0.12), (0.03, 0.05), (-0.03, 0.05), (-0.04, 0.12), (-0.1, 0.12), (-0.08, 0.0)],
              -0.02, 0.02, (0, 0, 0.35), material, (math.pi / 2, 0, 0), bevel=0.008)
        m.torus(0.06, 0.02, (0, 0, -0.38), material, rotation=(math.pi / 2, 0, 0))
        m.box((0.075, 0.035, 0.25), (0, 0, -0.12), p["amber"], 0.01)


def shell_standing(m, location, scale=1.0):
    with group(m, location, (0, 0, 0), scale):
        ammo.artillery_shell(m)


# ---------------------------------------------------------------- oil and chemistry

@picture("tech-advanced-oil-processing", (10, 25))
def advanced_oil_processing(m):
    """Three columns of the three oil fractions on a steel manifold."""
    p = P(m)
    m.box((0.95, 0.4, 0.12), (0, 0, 0.06), p["dark_steel"], 0.03)
    m.cyl(0.06, 0.95, (0, 0.1, 0.16), p["iron"], axis="x", vertices=20)
    for x, color, name in ((-0.32, (0.55, 0.22, 0.05), "heavy"), (0.0, (1.0, 0.62, 0.1), "light"),
                           (0.32, (0.55, 0.2, 0.75), "gas")):
        m.cyl(0.13, 0.75, (x, 0, 0.5), p["clear"], vertices=32)
        m.cyl(0.11, 0.6, (x, 0, 0.45), lit("oil_" + name, color, 0.7), vertices=32)
        for z in (0.13, 0.88):
            m.cyl(0.15, 0.06, (x, 0, z), p["steel"], vertices=32)
        m.cyl(0.155, 0.03, (x, 0, 0.82), p["amber"], vertices=32)
        glow_light(m, (x, -0.3, 0.5), color, 5)
    rim(m, 60)


@picture("tech-coal-liquefaction", (15, 30))
def coal_liquefaction(m):
    p = P(m)
    with group(m, (0.15, 0.15, 0), (0, 0, 0), 1.0):
        lathe(m, [(0.28, 0), (0.3, 0.05), (0.3, 0.7), (0.22, 0.78)], (0, 0, 0), p["clear"], cap_top=False)
        lathe(m, [(0.26, 0.02), (0.26, 0.5)], (0, 0, 0), lit("heavy_oil", (0.6, 0.25, 0.05), 0.6))
        m.torus(0.3, 0.025, (0, 0, 0.78), p["steel"])
        m.cyl(0.31, 0.06, (0, 0, 0.03), p["dark_steel"])
    with group(m, (-0.25, -0.3, 0), (0, 0, 0), 0.9):
        ore_pile(m, mat("coal", (0.06, 0.06, 0.065), 0.1, 0.35, noise=0.3), 8, 0.3, 5)
    glow_light(m, (0.15, -0.3, 0.4), (0.8, 0.35, 0.05), 6)
    rim(m, 60)


@picture("tech-lubricant", (15, 30))
def lubricant(m):
    """An oil can with a green drop at its spout, by a gear."""
    p = P(m)
    with group(m, (0.2, 0.25, 0.4), (math.pi / 2, 0, 0), 0.9):
        materials.iron_gear(m)
    lathe(m, [(0.25, 0), (0.27, 0.04), (0.27, 0.35), (0.12, 0.5), (0.06, 0.54)], (0, 0, 0), p["green_paint"])
    m.cyl(0.275, 0.05, (0, 0, 0.18), p["amber"])
    tube(m, [(0.0, 0, 0.5), (-0.12, -0.05, 0.6), (-0.32, -0.1, 0.72)], 0.025, p["brass"])
    drop = lit("lube", (0.3, 0.9, 0.3), 1.0)
    m.sphere(0.06, (-0.35, -0.11, 0.62), drop, scale=(1, 1, 1.3))
    m.cone(0.045, 0.0, 0.07, (-0.35, -0.11, 0.7), drop, vertices=16)
    m.torus(0.06, 0.018, (0.15, 0.0, 0.42), p["steel"], rotation=(0, math.pi / 2, 0))
    glow_light(m, (-0.35, -0.4, 0.6), (0.3, 0.9, 0.3), 5)
    rim(m, 50)


@picture("tech-ore-washing", (15, 40))
def ore_washing(m):
    """Ore chunks in a steel tray of glowing blue caustic wash."""
    p = P(m)
    m.box((1.0, 0.75, 0.22), (0, 0, 0.11), p["steel"], 0.04)
    m.box((0.9, 0.65, 0.04), (0, 0, 0.2), lit("wash", (0.25, 0.6, 1.0), 0.7), 0.01)
    with group(m, (-0.15, 0.0, 0.18), (0, 0, 0), 0.8):
        ore_pile(m, mat("ore_iron", (0.35, 0.38, 0.45), 0.3, 0.6, noise=0.4), 6, 0.3, 2)
    with group(m, (0.2, 0.05, 0.18), (0, 0, 0), 0.7):
        ore_pile(m, mat("ore_copper", (0.7, 0.35, 0.2), 0.3, 0.6, noise=0.4), 5, 0.25, 6)
    for x in (-0.5, 0.5):
        m.box((0.04, 0.77, 0.06), (x, 0, 0.21), p["amber"], 0.01)
    for k, (x, z) in enumerate(((-0.3, 0.55), (0.0, 0.65), (0.28, 0.5))):  # splashing drops
        m.sphere(0.04, (x, -0.2, z), lit("wash", (0.25, 0.6, 1.0), 0.7), scale=(1, 1, 1.3))
    glow_light(m, (0, -0.4, 0.4), (0.25, 0.6, 1.0), 10)


@picture("tech-flammables", (15, 30))
def flammables(m):
    """A fuel canister under a tall flame."""
    p = P(m)
    with group(m, (-0.15, 0.05, 0), (0, 0, 0), 0.9):
        ammo.flamethrower_ammo(m)
    flame = lit("big_flame", (1.0, 0.5, 0.1), 2.0)
    core = lit("flame_core", (1.0, 0.85, 0.4), 2.5)
    rnd = random.Random(2)
    for k in range(5):
        x = 0.25 + rnd.uniform(-0.1, 0.1)
        h = rnd.uniform(0.5, 0.9)
        m.cone(rnd.uniform(0.1, 0.16), 0.0, h, (x, -0.1 + rnd.uniform(-0.05, 0.05), 0.4 + h / 2), flame,
               rotation=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.25, 0.15), 0), vertices=20)
    m.cone(0.08, 0.0, 0.45, (0.25, -0.18, 0.62), core, vertices=16)
    glow_light(m, (0.25, -0.4, 0.7), (1.0, 0.5, 0.1), 25, 0.4)


# ---------------------------------------------------------------- productivity

@picture("tech-circuit-productivity", (10, 40))
def circuit_productivity(m):
    with group(m, (-0.2, 0.15, 0), (0, 0, 0.2), 0.8):
        circuits.advanced_circuit(m)
    with group(m, (0.15, -0.2, 0.05), (0, 0, -0.15), 0.8):
        circuits.electronic_circuit(m)
    gem(m, (0.42, -0.35, 0.45), 0.32)


@picture("tech-gear-productivity", (10, 40))
def gear_productivity(m):
    with group(m, (0, 0.2, 0.15), (0, 0, 0), 0.6):
        logistics_pipe(m)
    with group(m, (-0.3, -0.15, 0.08), (0, 0, 0.3), 0.6):
        materials.iron_stick(m)
    with group(m, (0.05, -0.15, 0.08), (0.4, 0, 0), 0.75):
        materials.iron_gear(m)
    gem(m, (0.42, -0.35, 0.45), 0.32)


def logistics_pipe(m):
    from . import logistics
    logistics.pipe(m)


@picture("tech-concrete-productivity", (10, 40))
def concrete_productivity(m):
    with group(m, (-0.1, 0.15, 0), (0, 0, 0.1), 0.8):
        materials.concrete(m)
    with group(m, (0.15, -0.25, 0.0), (0, 0, -0.3), 0.6):
        materials.stone_brick(m)
    gem(m, (0.42, -0.35, 0.45), 0.32)


@picture("tech-mining-productivity", (15, 30))
def mining_productivity(m):
    with group(m, (0, 0.05, 0), (0, 0, 0), 1.1):
        ore_pile(m, mat("ore_iron", (0.35, 0.38, 0.45), 0.3, 0.6, noise=0.4), 11, 0.45, 4)
    pickaxe(m, (-0.05, 0.0, 0.52), (0, -0.7, 0.2))
    gem(m, (0.42, -0.35, 0.5), 0.32)


# ---------------------------------------------------------------- tools and the character

@picture("tech-steel-axe", (10, 20))
def steel_axe(m):
    pickaxe(m, (0, 0, 0.5), (0, -0.6, 0), head=mat("blued_steel", (0.30, 0.33, 0.40), 0.95, 0.3, noise=0.15))
    rim(m, 80)


@picture("tech-character-training", (10, 20))
def character_training(m):
    """Crossed pickaxe and wrench (mining, crafting) over the Duo stars."""
    pickaxe(m, (0, 0.05, 0.5), (0, -0.7, 0))
    wrench(m, (0, -0.05, 0.5), (0, 0.7, 0))
    duo(m, (0, -0.2, 0.15), 0.12)
    rim(m, 80)


@picture("tech-toolbelt", (10, 35))
def toolbelt(m):
    """A leather belt with pouches, a buckle and a wrench in its loop."""
    p = P(m)
    pts = [(0.45 * math.cos(2 * math.pi * k / 16), 0.32 * math.sin(2 * math.pi * k / 16), 0.15) for k in range(16)]
    tube(m, pts, 0.05, p["leather"], closed=True)
    m.box((0.14, 0.04, 0.14), (0, -0.335, 0.15), p["brass"], 0.02)
    for k, a in enumerate((-2.4, -0.8, 0.0, 0.8)):
        x, y = 0.45 * math.cos(a + math.pi / 2 + math.pi), 0.32 * math.sin(a + math.pi / 2 + math.pi)
        if k == 2:
            continue
        m.box((0.18, 0.1, 0.2), (x * 1.05, y * 1.05 - 0.02, 0.1), p["leather"], 0.03, rotation=(0, 0, a))
        m.box((0.18, 0.1, 0.05), (x * 1.05, y * 1.05 - 0.02, 0.2), p["amber"], 0.01, rotation=(0, 0, a))
    wrench(m, (0.32, -0.22, 0.32), (0.3, 0.3, 0.6))
    rim(m, 60)


# ---------------------------------------------------------------- inserters and robots

def claw(m, location, rotation=(0, 0, 0), spread=1.0):
    """An inserter hand: a wrist and two gripping fingers `spread` apart."""
    p = P(m)
    with group(m, location, rotation, (spread, 1, 1)):
        m.cyl(0.1, 0.16, (0, 0, 0.3), p["amber"], vertices=24)
        m.cyl(0.05, 0.5, (0, 0, 0.6), p["steel"], vertices=16)
        m.box((0.36, 0.12, 0.08), (0, 0, 0.2), p["dark_steel"], 0.02)
        for s in (-1, 1):
            m.box((0.05, 0.1, 0.32), (s * 0.17, 0, 0.02), p["steel"], 0.01, rotation=(0, -s * 0.12, 0))
            m.box((0.08, 0.1, 0.04), (s * 0.15, 0, -0.13), p["dark_steel"], 0.01)


@picture("tech-inserter-capacity", (15, 25))
def inserter_capacity(m):
    """An inserter claw gripping a tall stack of plates."""
    p = P(m)
    for k in range(6):
        with group(m, (0, 0, 0.075 * k), (0, 0, 0.08 * ((k * 7) % 3 - 1))):
            slab(m, 0.5, 0.42, 0.065, (0, 0, 0), p["iron"] if k % 2 == 0 else p["copper"], r=0.03, bevel=0.015)
    claw(m, (0, 0, 0.4), (0, 0, 0), 1.5)
    rim(m, 70)


def robot(m, location, scale=1.0):
    p = P(m)
    with group(m, location, (0, 0, 0), scale):
        m.sphere(0.25, (0, 0, 0), p["steel"], scale=(1.25, 1, 0.7))
        m.sphere(0.2, (0, 0, 0.07), p["amber"], scale=(1.2, 1, 0.6))
        m.torus(0.28, 0.03, (0, 0, -0.03), p["dark_steel"])
        m.sphere(0.06, (0, -0.24, 0.0), lit("robot_eye", (1.0, 0.55, 0.1), 3), scale=(1, 0.5, 1))
        for s in (-1, 1):
            m.rod((s * 0.28, 0, 0.02), (s * 0.45, 0, 0.1), 0.03, p["dark_steel"])
            m.cyl(0.14, 0.02, (s * 0.5, 0, 0.12), mat("rotor", (0.2, 0.2, 0.22), 0.6, 0.4), vertices=32)


@picture("tech-robot-cargo", (15, 25))
def robot_cargo(m):
    """A robot lifting a stack of crates."""
    p = P(m)
    wood = mat("crate_wood", (0.48, 0.3, 0.15), 0.0, 0.75, noise=0.35)
    for k, (x, z, r) in enumerate(((0.0, 0.1, 0.0), (0.03, 0.31, 0.2), (-0.02, 0.52, -0.1))):
        m.box((0.36, 0.3, 0.2), (x, 0, z), wood if k % 2 == 0 else p["iron"], 0.02, rotation=(0, 0, r))
        m.box((0.37, 0.31, 0.03), (x, 0, z), p["amber"] if k % 2 == 0 else p["dark_steel"], 0.005, rotation=(0, 0, r))
    for s in (-1, 1):
        m.rod((s * 0.12, 0, 0.62), (s * 0.08, 0, 0.82), 0.015, p["dark_steel"])
    robot(m, (0, 0, 0.92), 0.9)
    rim(m, 60)


@picture("tech-worker-robots-speed", (15, 30))
def worker_robots_speed(m):
    """A robot streaking forward on glowing thruster trails."""
    with group(m, (0.15, 0, 0.4), (0, -0.25, 0)):
        robot(m, (0, 0, 0), 1.0)
    trail = lit("trail", AMBER_GLOW, 1.6)
    for k, (y, z) in enumerate(((-0.05, 0.4), (0.08, 0.5), (0.0, 0.3))):
        m.cone(0.05, 0.0, 0.7 - 0.1 * k, (-0.35 - 0.05 * k, y, z), trail, rotation=(0, -math.pi / 2, 0), vertices=16)
    glow_light(m, (-0.3, -0.3, 0.4), AMBER_GLOW, 10)
    rim(m, 50)


@picture("tech-follower-robots", (15, 30))
def follower_robots(m):
    """Three combat drones in formation."""
    for (x, y, z, kind) in ((0.0, 0.1, 0.65, "defender"), (-0.38, -0.05, 0.35, "distractor"), (0.38, -0.05, 0.3, "destroyer")):
        combat.drone(m, kind, 0.9, (x, y, z))
    rim(m, 60)


# ---------------------------------------------------------------- weapons

def muzzle_flash(m, location, size=0.25):
    spark(m, location, size, lit("muzzle", (1.0, 0.7, 0.25), 3.0), rays=9, seed=5)
    glow_light(m, location, (1.0, 0.6, 0.2), 15)


@picture("tech-military", (10, 15))
def military(m):
    """A submachine gun and a shotgun crossed."""
    with group(m, (0, 0.05, 0), (0, 0, 0)):
        combat.submachine_gun(m)
    with group(m, (0, -0.1, 0.0), (0, 0, math.pi), 1.0):
        combat.shotgun(m)


@picture("tech-weapon-shooting-speed", (10, 15))
def weapon_shooting_speed(m):
    """A submachine gun firing, spent cases flying."""
    p = P(m)
    combat.submachine_gun(m)
    muzzle_flash(m, (0.62, 0, 0.98), 0.25)
    for k, (x, z, r) in enumerate(((0.0, 0.95, 0.5), (-0.12, 1.1, 1.2), (-0.25, 1.2, 2.0))):
        with group(m, (x, -0.15, z), (r, 0.6, 0)):
            ammo.cartridge(m, 0.04, 0.2, 0.0001, p["brass"], p["brass"])


@picture("tech-shooting-speed", (10, 25))
def shooting_speed(m):
    """Every weapon faster: rounds racing on speed trails, under the Duo stars."""
    p = P(m)
    trail = lit("trail", AMBER_GLOW, 1.2)
    for k, (y, z) in enumerate(((0.1, 0.65), (0.0, 0.4), (-0.1, 0.15))):
        with group(m, (0.15 - 0.08 * k, y, z), (0, math.pi / 2, 0)):
            ammo.cartridge(m, 0.07, 0.32, 0.22, p["brass"], p["copper"])
        m.cone(0.055, 0.0, 0.55, (-0.18 - 0.08 * k, y, z), trail, rotation=(0, -math.pi / 2, 0), vertices=16)
    glow_light(m, (-0.2, -0.4, 0.4), AMBER_GLOW, 10)
    duo(m, (0.1, -0.2, 0.95), 0.12)
    rim(m, 60)


@picture("tech-physical-projectile-damage", (15, 25))
def physical_projectile_damage(m):
    """A round punching into a steel plate, sparks flying."""
    p = P(m)
    m.box((0.85, 0.09, 0.85), (0.1, 0.25, 0.45), mat("blued_steel", (0.30, 0.33, 0.40), 0.95, 0.3, noise=0.15), 0.02,
          rotation=(0, 0, -0.35))
    with group(m, (-0.2, -0.25, 0.42), (-math.pi / 2 + 0.15, 0, -0.75)):
        ammo.cartridge(m, 0.1, 0.4, 0.3, p["brass"], p["copper"])
    hot = lit("impact", (1.0, 0.55, 0.15), 1.3)
    spark(m, (0.12, 0.17, 0.48), 0.4, hot, rays=11, seed=3)
    glow_light(m, (0.1, -0.1, 0.5), (1.0, 0.55, 0.15), 15)
    rim(m, 60)


@picture("tech-stronger-explosives", (15, 25))
def stronger_explosives(m):
    """A grenade bursting with fire."""
    combat.grenade_body(m, P(m)["olive"])
    blast = lit("blast", (1.0, 0.45, 0.08), 1.3)
    spark(m, (0.1, 0.25, 0.45), 0.7, blast, rays=12, seed=9)
    glow_light(m, (0.1, -0.2, 0.5), (1.0, 0.5, 0.1), 25, 0.4)


def laser_head(m, location, rotation=(0, 0, 0)):
    p = P(m)
    with group(m, location, rotation):
        m.cyl(0.16, 0.5, (0, 0, 0), p["gunmetal"], axis="x", vertices=32)
        for x in (-0.15, 0.0, 0.15):
            m.cyl(0.18, 0.04, (x, 0, 0), p["dark_steel"], axis="x", vertices=32)
        m.cyl(0.18, 0.06, (0.27, 0, 0), p["amber"], axis="x", vertices=32)
        m.cyl(0.1, 0.03, (0.3, 0, 0), lit("laser_lens", (1.0, 0.25, 0.15), 3), axis="x", vertices=24)


@picture("tech-laser", (15, 25))
def laser(m):
    """A focusing lens splitting light into a red beam."""
    p = P(m)
    m.sphere(0.32, (0, 0, 0.5), p["clear"], scale=(0.3, 1, 1))
    m.torus(0.33, 0.04, (0, 0, 0.5), p["brass"], rotation=(0, math.pi / 2, 0))
    m.box((0.08, 0.1, 0.2), (0, 0, 0.1), p["dark_steel"], 0.02)
    m.cyl(0.03, 0.6, (0.35, 0, 0.5), lit("laser_beam", (1.0, 0.2, 0.15), 3), axis="x", vertices=16)
    m.cone(0.3, 0.02, 0.5, (-0.3, 0, 0.5), lit("white_light", (1.0, 0.95, 0.85), 0.4), rotation=(0, math.pi / 2, 0),
           vertices=32)
    glow_light(m, (0.4, -0.3, 0.5), (1.0, 0.2, 0.15), 12)


@picture("tech-laser-shooting-speed", (15, 25))
def laser_shooting_speed(m):
    """A laser emitter firing a train of pulses."""
    laser_head(m, (-0.3, 0, 0.4), (0, -0.25, 0))
    beam = lit("laser_beam", (1.0, 0.2, 0.15), 3)
    for k in range(3):
        x = 0.1 + 0.25 * k
        m.cyl(0.035, 0.17, (x, 0, 0.47 + 0.065 * k), beam, axis="x", vertices=12).rotation_euler = (0, math.pi / 2 - 0.25, 0)
    glow_light(m, (0.3, -0.3, 0.55), (1.0, 0.2, 0.15), 12)
    rim(m, 50)


@picture("tech-laser-weapons-damage", (15, 25))
def laser_weapons_damage(m):
    """A beam burning a glowing hole into a steel plate."""
    laser_head(m, (-0.35, 0, 0.45), (0, 0, 0))
    m.cyl(0.03, 0.5, (0.15, 0, 0.45), lit("laser_beam", (1.0, 0.2, 0.15), 3), axis="x", vertices=16)
    m.box((0.08, 0.6, 0.7), (0.42, 0.0, 0.4), mat("blued_steel", (0.30, 0.33, 0.40), 0.95, 0.3, noise=0.15), 0.02)
    m.cyl(0.08, 0.09, (0.42, 0, 0.45), lit("molten_spot", (1.0, 0.5, 0.1), 2.5), axis="x", vertices=24)
    spark(m, (0.36, 0, 0.45), 0.2, lit("impact", (1.0, 0.55, 0.15), 2.5), rays=8, seed=4)
    glow_light(m, (0.3, -0.3, 0.45), (1.0, 0.4, 0.1), 15)


@picture("tech-artillery-range", (15, 25))
def artillery_range(m):
    """An artillery shell inside a targeting ring."""
    shell_standing(m, (0, 0, 0), 0.85)
    ring = lit("target_ring", (1.0, 0.25, 0.12), 1.8)
    m.torus(0.5, 0.025, (0, 0, 0.55), ring, rotation=(math.pi / 2, 0, 0))
    for k in range(4):
        a = k * math.pi / 2
        m.box((0.18, 0.03, 0.03), (0.55 * math.cos(a), -0.02, 0.55 + 0.55 * math.sin(a)), ring, 0.005,
              rotation=(0, -a, 0))
    glow_light(m, (0, -0.4, 0.55), (1.0, 0.25, 0.12), 8)


@picture("tech-artillery-speed", (15, 25))
def artillery_speed(m):
    """Three shells in a loading rack."""
    p = P(m)
    for k, x in enumerate((-0.32, 0.0, 0.32)):
        shell_standing(m, (x, 0.05 * abs(k - 1), 0.08), 0.6)
    m.box((0.95, 0.35, 0.08), (0, 0, 0.04), p["dark_steel"], 0.02)
    m.box((0.97, 0.37, 0.05), (0, 0, 0.3), p["amber"], 0.01)
    for x in (-0.48, 0.48):
        m.box((0.05, 0.3, 0.35), (x, 0, 0.17), p["dark_steel"], 0.01)


@picture("tech-braking-force", (20, 30))
def braking_force(m):
    """A train brake disc glowing hot under its amber caliper."""
    p = P(m)
    with group(m, (0, 0, 0.5), (math.pi / 2, 0, 0)):
        m.ring(0.48, 0.12, -0.04, 0.04, (0, 0, 0), p["steel"], n=64)
        m.ring(0.49, 0.44, -0.045, 0.045, (0, 0, 0), lit("hot_disc", (1.0, 0.3, 0.04), 0.9, base=(0.35, 0.1, 0.02)), n=64)
        for k in range(10):
            a = 2 * math.pi * k / 10
            m.cyl(0.03, 0.1, (0.28 * math.cos(a), 0.28 * math.sin(a), 0), p["dark_steel"], vertices=12)
        m.cyl(0.13, 0.14, (0, 0, 0), p["dark_steel"], vertices=32)
        m.box((0.3, 0.26, 0.2), (0.35, 0.3, 0), p["amber"], 0.04, rotation=(0, 0, 0.75))
    glow_light(m, (0.3, -0.4, 0.8), (1.0, 0.4, 0.08), 15)
    rim(m, 60)


# ---------------------------------------------------------------- nuclear

@picture("tech-kovarex-enrichment", (15, 40))
def kovarex(m):
    """A ring of U-238 around a bright U-235 core, in a glowing orbit."""
    dull = mat("u238", (0.12, 0.28, 0.1), 0.6, 0.35, noise=0.2, emit=((0.2, 0.6, 0.15), 0.25))
    bright = lit("u235", (0.25, 0.9, 0.15), 0.9)
    m.sphere(0.2, (0, 0, 0.35), bright, scale=(1, 1, 0.8))
    for k in range(7):
        a = 2 * math.pi * k / 7
        m.sphere(0.11, (0.42 * math.cos(a), 0.42 * math.sin(a), 0.2), dull if k % 3 else bright, scale=(1, 1, 0.8))
    m.torus(0.42, 0.015, (0, 0, 0.2), lit("orbit", (0.3, 1.0, 0.25), 1.5))
    glow_light(m, (0, -0.3, 0.6), (0.3, 1.0, 0.25), 15)


@picture("tech-nuclear-fuel-reprocessing", (15, 35))
def nuclear_fuel_reprocessing(m):
    """A spent fuel cell giving back its uranium pellets."""
    with group(m, (-0.15, 0.1, 0), (0, 0, 0), 0.9):
        materials.depleted_fuel_cell(m)
    dull = mat("u238", (0.12, 0.28, 0.1), 0.6, 0.35, noise=0.2, emit=((0.2, 0.6, 0.15), 0.25))
    for (x, y, z) in ((0.3, -0.25, 0.1), (0.45, -0.1, 0.1), (0.38, -0.2, 0.26)):
        m.sphere(0.11, (x, y, z), dull, scale=(1, 1, 0.8))
    tube(m, [(0.05, -0.25, 0.6), (0.3, -0.3, 0.6), (0.4, -0.25, 0.45)], 0.025, lit("arrow_green", (0.3, 1.0, 0.25), 1.5))
    m.cone(0.06, 0.0, 0.1, (0.42, -0.24, 0.38), lit("arrow_green", (0.3, 1.0, 0.25), 1.5), rotation=(math.pi, 0, 0))


@picture("tech-uranium-mining", (15, 30))
def uranium_mining(m):
    """A pile of glowing uranium ore with a drill bit driven into it."""
    p = P(m)
    ore = mat("uranium_ore", (0.2, 0.32, 0.15), 0.2, 0.5, noise=0.4, emit=((0.3, 0.9, 0.2), 0.35))
    with group(m, (0, 0.05, 0), (0, 0, 0), 1.1):
        ore_pile(m, ore, 11, 0.45, 8)
    with group(m, (0.15, 0.0, 0.4), (0, 0.4, 0)):
        lathe(m, [(0.1, 0.0), (0.1, 0.35), (0.12, 0.4), (0.12, 0.55)], (0, 0, 0), p["dark_steel"])
        m.cone(0.1, 0.0, 0.3, (0, 0, -0.15), p["steel"], rotation=(math.pi, 0, 0))
        tube(m, helix(0.1, -0.25, 0.35, 3, 14), 0.02, p["steel"])
        m.cyl(0.13, 0.06, (0, 0, 0.45), p["amber"])
    glow_light(m, (0, -0.4, 0.3), (0.3, 0.9, 0.2), 10)


# ---------------------------------------------------------------- research speed

@picture("tech-flask-rack", (10, 25))
def flask_rack(m):
    """Four science packs in a steel rack."""
    p = P(m)
    m.box((1.1, 0.4, 0.06), (0, 0, 0.03), p["dark_steel"], 0.02)
    m.box((1.12, 0.42, 0.05), (0, 0, 0.42), p["amber"], 0.01)
    for x in (-0.56, 0.56):
        m.box((0.05, 0.4, 0.45), (x, 0, 0.22), p["steel"], 0.01)
    for k, fn in enumerate((science.automation, science.logistic, science.chemical, science.utility)):
        with group(m, (-0.39 + 0.26 * k, 0.03 * (k % 2), 0.06), (0, 0, 0), 0.45):
            fn(m)


# ---------------------------------------------------------------- the combined actions

@picture("tech-action-overdrive", (10, 30))
def action_overdrive(m):
    """A gear struck by two bolts, amber and blue: a machine at double speed."""
    p = P(m)
    with group(m, (0, 0.1, 0.5), (math.pi / 2, 0, 0)):
        materials.iron_gear(m)
    bolt = [(-0.04, 0.2), (0.08, 0.2), (0.01, 0.03), (0.09, 0.03), (-0.08, -0.22), (-0.02, -0.03), (-0.1, -0.03)]
    for x, material in ((-0.2, p["duo_star"]), (0.2, p["duo_blue_star"])):
        prism([(1.6 * a, 1.6 * b) for a, b in bolt], -0.03, 0.03, (x, -0.15, 0.5), material, (math.pi / 2, 0, 0), 0.01)
    glow_light(m, (0, -0.5, 0.5), AMBER_GLOW, 10)
    rim(m, 60)


@picture("tech-action-tandem-drilling", (10, 25))
def action_tandem_drilling(m):
    """Two drill bits side by side, amber and blue collars."""
    p = P(m)
    for x, collar in ((-0.22, p["amber"]), (0.22, p["blue_paint"])):
        with group(m, (x, 0, 0.35), (0, 0, 0)):
            m.cone(0.13, 0.0, 0.35, (0, 0, -0.17), p["steel"], rotation=(math.pi, 0, 0))
            m.cyl(0.13, 0.45, (0, 0, 0.22), p["dark_steel"])
            tube(m, helix(0.13, -0.3, 0.42, 3.5, 14), 0.025, p["steel"])
            m.cyl(0.16, 0.08, (0, 0, 0.5), collar)
            m.cyl(0.06, 0.15, (0, 0, 0.6), p["steel"])
    with group(m, (0, 0.05, -0.05), (0, 0, 0), 1.0):
        ore_pile(m, mat("ore_iron", (0.35, 0.38, 0.45), 0.3, 0.6, noise=0.4), 7, 0.5, 11, 0.15)
    duo(m, (0, -0.25, 1.0), 0.11)


@picture("tech-action-eureka", (10, 25))
def action_eureka(m):
    """A flask bursting with light: research done at once."""
    science.chemical(m)
    burst = lit("eureka_burst", (1.0, 0.85, 0.45), 3)
    spark(m, (0, 0, 1.15), 0.4, burst, rays=10, seed=12)
    duo(m, (0, -0.3, 1.15), 0.1)
    glow_light(m, (0, -0.3, 1.1), (1.0, 0.85, 0.45), 15)


@picture("tech-action-twin-shield", (10, 25))
def action_twin_shield(m):
    """Two overlapping energy shields, amber and blue."""
    p = P(m)
    for x, y, color, frame in ((-0.18, 0.05, AMBER_GLOW, p["amber"]), (0.18, -0.08, BLUE_GLOW, p["blue_paint"])):
        outline = [(0, 0.45), (0.32, 0.36), (0.32, 0.0), (0, -0.4), (-0.32, 0.0), (-0.32, 0.36)]
        prism(outline, -0.03, 0.03, (x, y, 0.5), frame, (math.pi / 2, 0, 0), bevel=0.02)
        prism([(a * 0.82, b * 0.82) for a, b in outline], -0.045, 0.045, (x, y - 0.005, 0.51),
              lit("shield_" + str(x), color, 0.9), (math.pi / 2, 0, 0), bevel=0.01)
        glow_light(m, (x, y - 0.4, 0.5), color, 8)
    rim(m, 50)


@picture("tech-action-rally-cry", (10, 25))
def action_rally_cry(m):
    """A banner carrying the Duo stars."""
    p = P(m)
    m.cyl(0.03, 1.3, (-0.35, 0, 0.65), p["steel"], vertices=16)
    m.sphere(0.06, (-0.35, 0, 1.32), p["gold"])
    cloth = mat("banner", (0.55, 0.08, 0.05), 0.0, 0.7, noise=0.2)
    with group(m, (0.0, 0, 0.95), (0, 0, 0)):
        for k in range(6):  # a waving cloth in strips
            x = -0.32 + 0.12 * k
            m.box((0.125, 0.03, 0.5), (x, 0.04 * math.sin(k * 1.1), -0.02 * k), cloth, 0.005, rotation=(0, 0, 0.3 * math.cos(k * 1.1)))
        m.box((0.74, 0.04, 0.04), (0.0, 0, 0.26), p["gold"], 0.01)
    duo(m, (0.0, -0.08, 0.88), 0.13)
    rim(m, 60)


@picture("tech-action-combined-strike", (10, 25))
def action_combined_strike(m):
    """An artillery shell falling on a target, under the Duo stars."""
    with group(m, (0, 0, 0.1), (0, -0.4, 0), 0.8):
        ammo.artillery_shell(m)
    ring = lit("target_ring", (1.0, 0.25, 0.12), 1.8)
    m.torus(0.45, 0.025, (0, 0, 0.02), ring)
    m.torus(0.25, 0.02, (0, 0, 0.02), ring)
    duo(m, (0.15, -0.2, 1.1), 0.12)


@picture("tech-action-synced-reactor", (10, 30))
def action_synced_reactor(m):
    """Two power cores, amber and blue, joined by an arc."""
    p = P(m)
    for x, color, name in ((-0.3, AMBER_GLOW, "a"), (0.3, BLUE_GLOW, "b")):
        m.cyl(0.2, 0.12, (x, 0, 0.06), p["dark_steel"], vertices=32)
        m.cyl(0.15, 0.5, (x, 0, 0.37), p["clear"], vertices=32)
        m.cyl(0.11, 0.46, (x, 0, 0.37), lit("core_" + name, color, 1.2), vertices=32)
        for z in (0.14, 0.62):
            m.torus(0.15, 0.025, (x, 0, z), p["gold"])
        m.cyl(0.07, 0.08, (x, 0, 0.66), p["steel"])
        glow_light(m, (x, -0.35, 0.4), color, 10)
    arc = lit("sync_arc", (1.0, 0.95, 0.85), 3)
    tube(m, [(-0.3, 0, 0.7), (-0.15, 0, 0.88), (0.0, -0.02, 0.82), (0.15, 0, 0.9), (0.3, 0, 0.7)], 0.02, arc)
