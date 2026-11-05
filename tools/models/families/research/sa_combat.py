"""Space Age weapons, ammunition, armour and equipment, in the base pass's
language: gunmetal and steel, the Duo amber, glowing charges."""

import math
import random

from . import P, mat, lit, picture, group, prism, polygon, slab, lathe, tube, helix, star, glow_light, rim, spark
from . import ammo, combat, equipment

TESLA = (0.45, 0.7, 1.0)


def holmium_mat():
    return mat("holmium", (0.85, 0.45, 0.6), 1.0, 0.25, noise=0.1)


# ---------------------------------------------------------------- ammunition

@picture("item-tesla-ammo", (15, 35))
def tesla_ammo(m):
    """A charge cell: ceramic insulator discs on a steel core, a crackling
    blue coil showing between them."""
    p = P(m)
    ceramic = mat("insulator", (0.6, 0.5, 0.38), 0.0, 0.3, coat=(1, 1, 1))
    coil = lit("tesla_coil", (0.25, 0.5, 1.0), 0.8, base=(0.2, 0.4, 0.9))
    m.cyl(0.28, 0.1, (0, 0, 0.05), p["dark_steel"], vertices=40)
    m.cyl(0.29, 0.03, (0, 0, 0.11), p["amber"], vertices=40)
    m.cyl(0.12, 0.62, (0, 0, 0.41), p["steel"], vertices=24)
    tube(m, helix(0.16, 0.16, 0.66, 5, 16), 0.022, coil)
    for z in (0.2, 0.36, 0.52, 0.68):
        m.cyl(0.25, 0.035, (0, 0, z), ceramic, vertices=40)
    m.sphere(0.1, (0, 0, 0.78), p["steel"])
    spark(m, (0.0, -0.05, 0.86), 0.12, coil, rays=7, seed=4)
    glow_light(m, (0, -0.5, 0.45), TESLA, 14)
    rim(m, 70, color=(0.8, 0.9, 1.0))


@picture("item-railgun-ammo", (25, 30))
def railgun_ammo(m):
    """A long tungsten dart in a split sabot, fins at its tail."""
    p = P(m)
    tungsten = mat("tungsten", (0.22, 0.24, 0.3), 0.95, 0.35, noise=0.15)
    with group(m, (0, 0, 0.22), (0, math.pi / 2, 0.45)):
        m.cyl(0.05, 1.1, (0, 0, 0), tungsten, vertices=20)
        lathe(m, [(0.05, 0.55), (0.03, 0.66), (0.004, 0.74)], (0, 0, 0), p["steel"], n=20)
        for k in range(2):  # the sabot halves
            a = k * math.pi
            with group(m, (0.02 * math.cos(a), 0.02 * math.sin(a), 0.08), (0, 0, a)):
                prism([(0.06 * math.cos(t), 0.06 * math.sin(t)) for t in [math.pi * j / 10 - math.pi / 2 for j in range(11)]] +
                      [(0.2 * math.cos(t), 0.2 * math.sin(t)) for t in [math.pi / 2 - math.pi * j / 10 for j in range(11)]],
                      -0.18, 0.18, (0, 0, 0), p["amber"], bevel=0.01)
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            m.box((0.16, 0.012, 0.2), (0.09 * math.cos(a), 0.09 * math.sin(a), -0.48), p["dark_steel"], 0.004,
                  rotation=(0, 0, a))
        m.cyl(0.056, 0.03, (0, 0, -0.3), lit("rail_band", TESLA, 1.0), vertices=20)
    rim(m, 80)


@picture("item-capture-robot-rocket", (15, 40))
def capture_robot_rocket(m):
    """A rocket carrying a folded capture robot: a green-lit cage for a nose."""
    p = P(m)
    net = lit("capture", (0.35, 1.0, 0.45), 1.0)
    ammo.rocket_body(m, p["olive"], p["amber"])
    with group(m, (0, 0, 0.2), (0, math.pi / 2, 0.5)):
        for k in range(6):  # cage ribs over the nose
            a = 2 * math.pi * k / 6
            tube(m, [(0.13 * math.cos(a), 0.13 * math.sin(a), 0.1), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.25),
                     (0.06 * math.cos(a), 0.06 * math.sin(a), 0.43)], 0.012, p["steel"])
        m.sphere(0.07, (0, 0, 0.27), net)
        m.torus(0.14, 0.014, (0, 0, 0.2), net)
    glow_light(m, (0.3, -0.5, 0.4), (0.35, 1.0, 0.45), 8)


# ---------------------------------------------------------------- guns

@picture("item-teslagun", (10, 15))
def teslagun(m):
    """A heavy pistol-grip gun ending in a ringed emitter coil."""
    p = P(m)
    coil = lit("tesla_coil", (0.25, 0.5, 1.0), 0.8, base=(0.2, 0.4, 0.9))
    ceramic = mat("insulator", (0.6, 0.5, 0.38), 0.0, 0.3, coat=(1, 1, 1))
    with group(m, (0, 0, 0.3), (0, 0, 0)):
        m.box((0.6, 0.16, 0.2), (-0.05, 0, 0.0), p["gunmetal"], 0.04)
        m.box((0.3, 0.17, 0.06), (-0.12, 0, 0.12), p["amber"], 0.02)
        combat.grip(m, -0.2, -0.1, p["leather"])
        m.box((0.12, 0.1, 0.18), (0.05, 0, -0.14), p["dark_steel"], 0.02)  # charge cell
        m.cyl(0.05, 0.42, (0.42, 0, 0.0), p["steel"], axis="x", vertices=20)
        for k in range(4):
            m.cyl(0.11 - 0.012 * k, 0.03, (0.3 + 0.1 * k, 0, 0.0), ceramic, axis="x", vertices=32)
        tube(m, [(0.25 + 0.4 * t / 24, 0.08 * math.cos(t), 0.08 * math.sin(t)) for t in range(0, 25)], 0.012, coil)
        m.sphere(0.06, (0.66, 0, 0), coil)
        spark(m, (0.7, 0, 0), 0.12, coil, rays=6, seed=2)
    glow_light(m, (0.6, -0.4, 0.3), TESLA, 12)
    rim(m, 60)


@picture("item-railgun", (10, 15))
def railgun(m):
    """A long two-rail gun: a stock, a capacitor bank, rails held by clamps."""
    p = P(m)
    tungsten = mat("tungsten", (0.22, 0.24, 0.3), 0.95, 0.35, noise=0.15)
    charge = lit("rail_charge", TESLA, 1.1)
    with group(m, (0, 0, 0.3), (0, 0, 0)):
        m.box((0.32, 0.12, 0.16), (-0.5, 0, -0.03), p["gunmetal"], 0.04, rotation=(0, 0.15, 0))  # stock
        m.box((0.36, 0.18, 0.2), (-0.2, 0, 0.0), p["gunmetal"], 0.04)
        combat.grip(m, -0.22, -0.12, p["leather"])
        for k in range(3):  # capacitor bank under the rails
            m.cyl(0.04, 0.3, (0.2, -0.04 + 0.04 * k, -0.13), p["dark_steel"], axis="x", vertices=16)
        m.box((0.3, 0.05, 0.04), (-0.2, -0.095, 0.03), charge, 0.01)
        for s in (-1, 1):
            m.box((0.85, 0.035, 0.05), (0.38, 0, s * 0.055), tungsten, 0.01)
        for x in (0.1, 0.4, 0.7):
            m.box((0.05, 0.09, 0.17), (x, 0, 0), p["amber"], 0.01)
        m.box((0.75, 0.02, 0.03), (0.4, 0, 0), charge, 0.005)
        m.cyl(0.04, 0.1, (-0.05, 0, 0.16), p["steel"], axis="x", vertices=16)  # sight
    glow_light(m, (0.4, -0.4, 0.3), TESLA, 10)
    rim(m, 60)


# ---------------------------------------------------------------- armour and equipment

@picture("item-mech-armor", (0, 15))
def mech_armor(m):
    """A titanium cuirass with gold trims, a cyan core, back thrusters and a
    floating halo of leg jets: the armour that walks on air."""
    p = P(m)
    core = lit("mech_core", (0.3, 0.9, 1.0), 1.3)
    combat.torso(m, p["titanium"], p["gunmetal"], p["gold"], 0.2, glow=core)
    for s in (-1, 1):
        m.box((0.05, 0.04, 0.34), (s * 0.15, -0.21, 0.6), core, 0.01, rotation=(0, s * 0.2, 0))
        m.cyl(0.07, 0.3, (s * 0.2, 0.2, 0.62), p["dark_steel"], vertices=20)  # back thrusters
        m.cone(0.07, 0.04, 0.08, (s * 0.2, 0.2, 0.43), p["steel"], vertices=20)
        m.cone(0.05, 0.0, 0.18, (s * 0.2, 0.2, 0.31), lit("jet", (0.4, 0.8, 1.0), 1.2), rotation=(math.pi, 0, 0),
               vertices=16)
        m.box((0.22, 0.2, 0.05), (s * 0.42, 0, 1.02), p["gold"], 0.01, rotation=(0, s * 0.45, 0))
    m.torus(0.42, 0.018, (0, 0, 0.06), core)
    rim(m, 60, color=(0.7, 0.9, 1.0))


@picture("item-battery-mk3-equipment", (0, 50))
def battery_mk3_equipment(m):
    """Four cells banded in holmium on the gold-cornered grid module."""
    p = P(m)
    top = equipment.tile(m, mk2=True)
    holmium = holmium_mat()
    charge = lit("eq_charge3", (0.4, 0.8, 1.0), 1.6)
    w = 0.7 / 4
    for k in range(4):
        x = -0.35 + w * (k + 0.5)
        m.cyl(w * 0.4, 0.66, (x, 0, top + w * 0.4), p["titanium"], axis="y", vertices=32)
        m.cyl(w * 0.41, 0.4, (x, 0, top + w * 0.4), holmium, axis="y", vertices=32)
        m.cyl(w * 0.2, 0.68, (x, 0, top + w * 0.4), p["gold"], axis="y", vertices=20)
        m.box((w * 0.3, 0.1, 0.02), (x, -0.1, top + w * 0.8 + 0.005), charge, 0.004)
    rim(m, 40)


@picture("item-fusion-reactor-equipment", (0, 50))
def fusion_reactor_equipment(m):
    """A small tokamak on the grid module: a pink plasma ring in titanium coils."""
    p = P(m)
    top = equipment.tile(m, mk2=True)
    plasma = lit("plasma", (1.0, 0.5, 0.9), 1.3)
    m.cyl(0.36, 0.06, (0, 0, top + 0.03), p["dark_steel"], vertices=48)
    m.torus(0.24, 0.07, (0, 0, top + 0.12), p["clear"])
    m.torus(0.24, 0.045, (0, 0, top + 0.12), plasma)
    for k in range(10):
        a = 2 * math.pi * k / 10
        m.torus(0.085, 0.022, (0.24 * math.cos(a), 0.24 * math.sin(a), top + 0.12), p["titanium"],
                rotation=(math.pi / 2, 0, a + math.pi / 2))
    m.cyl(0.08, 0.16, (0, 0, top + 0.1), p["gold"], vertices=24)
    glow_light(m, (0, -0.25, top + 0.45), (1.0, 0.5, 0.9), 14)
    rim(m, 40)


@picture("item-toolbelt-equipment", (0, 50))
def toolbelt_equipment(m):
    """The grid module carrying a leather belt with pouches and a wrench."""
    p = P(m)
    top = equipment.tile(m)
    m.box((0.8, 0.14, 0.04), (0, 0.05, top + 0.02), p["leather"], 0.01)
    m.box((0.1, 0.16, 0.06), (0.32, 0.05, top + 0.03), p["brass"], 0.01)
    for x in (-0.25, -0.02, 0.2):  # pouches
        m.box((0.18, 0.2, 0.12), (x, -0.12, top + 0.06), p["leather"], 0.03)
        m.box((0.18, 0.08, 0.03), (x, -0.06, top + 0.12), mat("pouch_flap", (0.22, 0.12, 0.06), 0.0, 0.7), 0.01)
        m.sphere(0.018, (x, -0.13, top + 0.125), p["brass"])
    with group(m, (0.0, 0.25, top + 0.05), (math.pi / 2, 0, math.pi / 2), 0.6):
        from .technologies import wrench
        wrench(m)
    rim(m, 40)
