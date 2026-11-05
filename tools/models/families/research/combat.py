"""Weapons, capsules, armours and remotes."""

import math

from . import P, mat, lit, picture, group, lathe, slab, glow_light, rim, prism


# ---------------------------------------------------------------- capsules

def grenade_body(m, body):
    p = P(m)
    m.sphere(0.3, (0, 0, 0.3), body, scale=(1, 1, 1.12))
    for z in (0.18, 0.3, 0.42):  # segment grooves
        m.torus(0.29 * math.sqrt(max(0.1, 1 - ((z - 0.3) / 0.36) ** 2)), 0.018, (0, 0, z), p["dark_steel"])
    m.cyl(0.1, 0.1, (0, 0, 0.66), p["steel"], vertices=24)
    m.box((0.06, 0.08, 0.5), (0.12, 0, 0.5), p["amber"], 0.015, rotation=(0, 0.35, 0))  # spoon
    m.torus(0.06, 0.012, (-0.1, -0.02, 0.7), p["steel"], rotation=(math.pi / 2, 0, 0))  # pin ring


@picture("item-grenade", (15, 25))
def grenade(m):
    grenade_body(m, P(m)["olive"])
    rim(m, 60)


@picture("item-cluster-grenade", (15, 30))
def cluster_grenade(m):
    p = P(m)
    for x, y, s in ((-0.3, 0.12, 0.8), (0.3, 0.12, 0.8), (0, -0.15, 0.9)):
        with group(m, (x, y, 0), (0, 0, 0), s):
            grenade_body(m, p["olive"])
    m.torus(0.42, 0.04, (0, 0, 0.22), p["hazard"], rotation=(0, 0, 0))
    rim(m, 60)


def capsule_shell(m, band, inside, glass=True):
    """A thrown capsule: steel end caps, a band, a glass middle on its content."""
    p = P(m)
    with group(m, (0, 0, 0.32), (0, math.pi / 2, 0.35)):
        for s in (-1, 1):
            m.sphere(0.25, (0, 0, s * 0.22), p["steel"], scale=(1, 1, 0.9))
            m.cyl(0.255, 0.06, (0, 0, s * 0.2), band, vertices=40)
        if glass:
            m.cyl(0.23, 0.42, (0, 0, 0), p["clear"], vertices=40)
            m.cyl(0.2, 0.4, (0, 0, 0), inside, vertices=40)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            m.box((0.03, 0.03, 0.42), (0.235 * math.cos(a), 0.235 * math.sin(a), 0), p["dark_steel"], 0.005)
        m.cyl(0.06, 0.06, (0, 0, 0.47), p["dark_steel"], vertices=16)


@picture("item-poison-capsule", (15, 35))
def poison_capsule(m):
    capsule_shell(m, P(m)["green_paint"], lit("poison", (0.4, 0.95, 0.15), 0.9))
    glow_light(m, (0, -0.4, 0.4), (0.4, 0.95, 0.15), 10)
    rim(m, 60)


@picture("item-slowdown-capsule", (15, 35))
def slowdown_capsule(m):
    capsule_shell(m, P(m)["blue_paint"], lit("slowdown", (0.25, 0.5, 1.0), 0.8))
    glow_light(m, (0, -0.4, 0.4), (0.25, 0.5, 1.0), 10)
    rim(m, 60)


def drone(m, kind, scale=1.0, location=(0, 0, 0)):
    """A small combat robot: defender (amber), distractor (blue), destroyer (red)."""
    p = P(m)
    paint, eye = {"defender": (p["amber"], (1.0, 0.6, 0.15)), "distractor": (p["blue_paint"], (0.3, 0.6, 1.0)),
                  "destroyer": (p["red"], (1.0, 0.25, 0.15))}[kind]
    with group(m, location, (0, 0, 0), scale):
        m.sphere(0.24, (0, 0, 0), p["gunmetal"], scale=(1, 1, 0.7))
        m.sphere(0.18, (0, 0, 0.08), paint, scale=(1, 1, 0.75))
        m.sphere(0.07, (0, -0.2, 0.0), lit("eye_" + kind, eye, 3), scale=(1, 0.6, 1))
        m.torus(0.28, 0.025, (0, 0, -0.02), p["dark_steel"])
        if kind == "destroyer":
            for k in range(6):
                a = 2 * math.pi * k / 6
                m.cone(0.04, 0.0, 0.16, (0.3 * math.cos(a), 0.3 * math.sin(a), 0), p["steel"],
                       rotation=(0, math.pi / 2, a), vertices=8)
        elif kind == "distractor":
            m.rod((0, 0, 0.12), (0, 0, 0.32), 0.012, p["steel"])
            m.sphere(0.035, (0, 0, 0.33), lit("eye_" + kind, eye, 3))
        else:
            for s in (-1, 1):
                m.rod((s * 0.18, 0, -0.02), (s * 0.34, -0.08, -0.02), 0.025, p["dark_steel"])
                m.cyl(0.03, 0.12, (s * 0.36, -0.14, -0.02), p["steel"], axis="y", vertices=12)


def robot_capsule(m, kind, band):
    p = P(m)
    with group(m, (0, 0.15, 0.2), (0, math.pi / 2, 0.35)):
        m.cyl(0.25, 0.5, (0, 0, 0), p["gunmetal"], vertices=40)
        m.cyl(0.255, 0.08, (0, 0, 0.18), band, vertices=40)
        m.cyl(0.255, 0.08, (0, 0, -0.18), band, vertices=40)
    drone(m, kind, 0.9, (0.02, -0.2, 0.55))
    rim(m, 60)


@picture("item-defender-capsule", (15, 35))
def defender_capsule(m):
    robot_capsule(m, "defender", P(m)["amber"])


@picture("item-distractor-capsule", (15, 35))
def distractor_capsule(m):
    robot_capsule(m, "distractor", P(m)["blue_paint"])


@picture("item-destroyer-capsule", (15, 35))
def destroyer_capsule(m):
    robot_capsule(m, "destroyer", P(m)["red"])


@picture("item-cliff-explosives", (20, 35))
def cliff_explosives(m):
    """A heavy charge on a sled, with a detonator and a red flag."""
    p = P(m)
    m.box((0.8, 0.5, 0.06), (0, 0, 0.03), p["dark_steel"], 0.015)
    for x in (-0.2, 0.2):
        m.cyl(0.18, 0.5, (x, 0, 0.24), p["red"], axis="y", vertices=32)
        m.cyl(0.185, 0.06, (x, -0.16, 0.24), p["hazard"], axis="y", vertices=32)
    m.box((0.18, 0.14, 0.14), (0, 0.05, 0.48), p["gunmetal"], 0.02)
    m.sphere(0.035, (0, -0.03, 0.56), lit("detonator", (1.0, 0.2, 0.1), 4))
    m.rod((0.3, 0.15, 0.06), (0.3, 0.15, 0.85), 0.012, p["steel"])
    prism([(0, 0), (0.22, -0.06), (0, -0.14)], -0.005, 0.005, (0.31, 0.15, 0.84), p["red"], (math.pi / 2, 0, 0))
    rim(m, 60)


@picture("item-repair-pack", (15, 40))
def repair_pack(m):
    """A small amber tool case with a wrench and a hammer on it."""
    p = P(m)
    m.box((0.8, 0.45, 0.32), (0, 0, 0.16), p["amber"], 0.04)
    m.box((0.82, 0.47, 0.04), (0, 0, 0.3), p["dark_steel"], 0.01)
    for x in (-0.3, 0.3):
        m.box((0.06, 0.48, 0.06), (x, 0, 0.16), p["steel"], 0.01)
    # wrench lying on top
    with group(m, (0.0, 0.0, 0.36), (0, 0, 0.5)):
        m.box((0.55, 0.07, 0.03), (0, 0, 0), p["steel"], 0.01)
        prism([(0.0, 0.08), (0.12, 0.1), (0.12, 0.04), (0.05, 0.03), (0.05, -0.03), (0.12, -0.04), (0.12, -0.1), (0.0, -0.08)],
              -0.02, 0.02, (0.27, 0, 0), p["steel"], bevel=0.008)
    with group(m, (0.0, 0.0, 0.38), (0, 0, -0.6)):
        m.box((0.5, 0.05, 0.04), (0, 0, 0), p["leather"], 0.015)
        m.box((0.08, 0.22, 0.08), (0.27, 0, 0), p["gunmetal"], 0.015)
    rim(m, 50)


@picture("item-land-mine", (10, 45))
def land_mine(m):
    p = P(m)
    lathe(m, [(0.42, 0), (0.45, 0.04), (0.42, 0.12), (0.3, 0.16)], (0, 0, 0), p["olive"])
    m.cyl(0.22, 0.05, (0, 0, 0.18), p["gunmetal"], vertices=40)
    m.torus(0.36, 0.02, (0, 0, 0.1), p["hazard"])
    m.sphere(0.05, (0, 0, 0.21), lit("mine_light", (1.0, 0.2, 0.1), 4), scale=(1, 1, 0.6))
    glow_light(m, (0, -0.1, 0.35), (1.0, 0.2, 0.1), 5)


# ---------------------------------------------------------------- guns

def diagonal(fn):
    """Guns lie across the icon, muzzle up to the right, a little thickened."""
    def build(m):
        with group(m, (0, 0, 0), (0, -0.55, 0), (1, 1.5, 1.45)):
            fn(m)
    build.__doc__ = fn.__doc__
    return build


def grip(m, x, z, mat_, angle=0.3, length=0.3):
    m.box((0.1, 0.08, length), (x, 0, z - length / 2), mat_, 0.02, rotation=(0, angle, 0))


@picture("item-pistol", (10, 15))
@diagonal
def pistol(m):
    p = P(m)
    m.box((0.62, 0.1, 0.13), (0.06, 0, 0.42), p["gunmetal"], 0.02)
    m.box((0.62, 0.11, 0.02), (0.06, 0, 0.49), p["amber"], 0.005)
    m.cyl(0.03, 0.08, (0.4, 0, 0.42), p["black"], axis="x", vertices=16)
    m.box((0.28, 0.09, 0.08), (-0.05, 0, 0.32), p["dark_steel"], 0.015)
    grip(m, -0.17, 0.3, p["leather"], 0.3, 0.3)
    m.torus(0.05, 0.01, (0.0, 0, 0.27), p["dark_steel"], rotation=(math.pi / 2, 0, 0))
    rim(m, 50)


@picture("item-submachine-gun", (10, 15))
@diagonal
def submachine_gun(m):
    p = P(m)
    m.box((0.7, 0.11, 0.16), (0, 0, 0.42), p["gunmetal"], 0.02)
    m.cyl(0.035, 0.3, (0.48, 0, 0.44), p["dark_steel"], axis="x", vertices=16)
    m.cyl(0.055, 0.18, (0.4, 0, 0.44), p["dark_steel"], axis="x", vertices=16)
    m.box((0.1, 0.09, 0.32), (0.05, 0, 0.22), p["amber"], 0.015, rotation=(0, -0.1, 0))  # magazine
    grip(m, -0.18, 0.34, p["leather"], 0.25, 0.25)
    m.box((0.36, 0.06, 0.06), (-0.5, 0, 0.42), p["dark_steel"], 0.015)  # wire stock
    m.box((0.05, 0.06, 0.2), (-0.68, 0, 0.36), p["dark_steel"], 0.015)
    m.box((0.12, 0.05, 0.05), (0.1, 0, 0.53), p["steel"], 0.01)
    rim(m, 50)


@picture("item-shotgun", (10, 15))
@diagonal
def shotgun(m):
    p = P(m)
    wood = mat("wood_stock", (0.42, 0.22, 0.1), 0.0, 0.5, noise=0.3)
    for y in (-0.035, 0.035):
        m.cyl(0.04, 0.8, (0.3, y, 0.46), p["gunmetal"], axis="x", vertices=20)
    m.box((0.24, 0.12, 0.14), (-0.18, 0, 0.44), p["dark_steel"], 0.02)
    m.box((0.5, 0.1, 0.13), (-0.5, 0, 0.38), wood, 0.03, rotation=(0, 0.18, 0))
    m.box((0.3, 0.1, 0.06), (0.16, 0, 0.4), wood, 0.02)
    m.box((0.06, 0.13, 0.15), (-0.18, 0, 0.44), p["amber"], 0.005)
    rim(m, 50)


@picture("item-combat-shotgun", (10, 15))
@diagonal
def combat_shotgun(m):
    p = P(m)
    m.cyl(0.05, 0.75, (0.32, 0, 0.47), p["gunmetal"], axis="x", vertices=20)
    m.cyl(0.035, 0.5, (0.25, 0, 0.38), p["dark_steel"], axis="x", vertices=16)
    m.box((0.2, 0.1, 0.1), (0.3, 0, 0.38), p["amber"], 0.03)  # pump
    m.box((0.36, 0.13, 0.17), (-0.15, 0, 0.44), p["gunmetal"], 0.02)
    m.cyl(0.15, 0.1, (-0.12, 0, 0.25), p["dark_steel"], axis="y", vertices=24)  # drum
    grip(m, -0.33, 0.36, p["plastic_black"], 0.3, 0.25)
    m.box((0.32, 0.08, 0.12), (-0.5, 0, 0.42), p["plastic_black"], 0.03)
    rim(m, 50)


@picture("item-rocket-launcher", (15, 20))
@diagonal
def rocket_launcher(m):
    p = P(m)
    m.cyl(0.11, 1.0, (0, 0, 0.45), p["olive"], axis="x", vertices=32)
    for x in (-0.48, 0.48):
        m.cyl(0.13, 0.08, (x, 0, 0.45), p["dark_steel"], axis="x", vertices=32)
    m.cyl(0.115, 0.06, (0.2, 0, 0.45), p["amber"], axis="x", vertices=32)
    grip(m, -0.05, 0.36, p["dark_steel"], 0.2, 0.2)
    grip(m, 0.25, 0.36, p["dark_steel"], 0.1, 0.15)
    m.box((0.16, 0.06, 0.1), (0.05, 0.0, 0.6), p["gunmetal"], 0.02)
    m.cyl(0.03, 0.03, (0.13, 0, 0.62), lit("sight", (1.0, 0.25, 0.1), 3), axis="x", vertices=12)
    rim(m, 50)


@picture("item-flamethrower", (15, 20))
@diagonal
def flamethrower(m):
    p = P(m)
    m.cyl(0.05, 0.8, (0.15, 0, 0.5), p["gunmetal"], axis="x", vertices=20)
    m.cyl(0.08, 0.1, (0.55, 0, 0.5), p["brass"], axis="x", vertices=20)
    m.cyl(0.14, 0.5, (-0.05, 0, 0.3), p["red"], axis="x", vertices=32)  # tank under the barrel
    m.cyl(0.145, 0.06, (-0.05, 0, 0.3), p["hazard"], axis="x", vertices=32)
    grip(m, -0.25, 0.48, p["dark_steel"], 0.25, 0.22)
    m.cone(0.05, 0.0, 0.18, (0.68, 0, 0.5), lit("flame", (1.0, 0.55, 0.12), 3.0), rotation=(0, math.pi / 2, 0), vertices=16)
    glow_light(m, (0.7, -0.15, 0.5), (1.0, 0.5, 0.15), 8)
    rim(m, 50)


# ---------------------------------------------------------------- armours

def torso(m, plate, under, trim, shoulders=0.16, glow=None, collar=True):
    """A cuirass seen from the front: a V-shaped body, a chest plate,
    shoulder guards and a belt."""
    p = P(m)
    m.box((0.74, 0.36, 0.8), (0, 0, 0.52), under, 0.08, rotation=(math.pi, 0, 0), taper=0.68)
    m.sphere(0.3, (0, -0.1, 0.62), plate, scale=(1.0, 0.42, 1.0))
    m.box((0.5, 0.1, 0.22), (0, -0.12, 0.3), plate, 0.04, taper=1.15)
    for s in (-1, 1):
        m.sphere(shoulders, (s * 0.36, 0, 0.86), plate, scale=(1.2, 1.0, 0.7))
        m.torus(shoulders * 1.05, 0.02, (s * 0.36, 0, 0.84), trim, rotation=(0, s * 0.35, 0))
    m.box((0.5, 0.3, 0.07), (0, 0, 0.16), trim, 0.02)
    if collar:
        m.torus(0.13, 0.035, (0, 0.0, 0.88), trim)
    if glow:
        m.sphere(0.075, (0, -0.225, 0.64), glow, scale=(1, 0.5, 1))
        glow_light(m, (0, -0.5, 0.7), glow_color(glow), 10)


def glow_color(material):
    return tuple(material.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value)[:3]


@picture("item-light-armor", (0, 15))
def light_armor(m):
    p = P(m)
    torso(m, p["leather"], mat("cloth", (0.25, 0.2, 0.15), 0, 0.9, noise=0.3), p["steel"], 0.13)
    for z in (0.5, 0.66):
        m.box((0.36, 0.05, 0.06), (0, -0.23, z), p["steel"], 0.01)


@picture("item-heavy-armor", (0, 15))
def heavy_armor(m):
    p = P(m)
    torso(m, p["iron"], p["leather"], p["dark_steel"], 0.15)
    for x in (-0.18, 0.18):
        for z in (0.48, 0.62, 0.76):
            m.sphere(0.02, (x, -0.19, z), p["dark_steel"])
    m.box((0.06, 0.05, 0.4), (0, -0.21, 0.6), p["amber"], 0.01)
    rim(m, 50)


@picture("item-modular-armor", (0, 15))
def modular_armor(m):
    p = P(m)
    torso(m, p["gunmetal"], p["dark_steel"], p["amber"], 0.15)
    for x in (-0.12, 0.12):  # equipment slots
        for z in (0.5, 0.66):
            m.box((0.17, 0.04, 0.12), (x, -0.215, z), p["dark_steel"], 0.01)
            m.box((0.13, 0.03, 0.02), (x, -0.235, z + 0.04), p["amber"], 0.003)
    rim(m, 50)


@picture("item-power-armor", (0, 15))
def power_armor(m):
    p = P(m)
    torso(m, p["blue_paint"], p["gunmetal"], p["steel"], 0.17, glow=lit("armor_core", (0.3, 0.7, 1.0), 2.5))
    for s in (-1, 1):
        m.box((0.05, 0.04, 0.3), (s * 0.15, -0.21, 0.6), p["steel"], 0.01, rotation=(0, s * 0.2, 0))
    rim(m, 60, color=(0.7, 0.8, 1.0))


@picture("item-power-armor-mk2", (0, 15))
def power_armor_mk2(m):
    p = P(m)
    violet = lit("armor_core2", (0.7, 0.3, 1.0), 2.5)
    torso(m, p["titanium"], p["gunmetal"], p["gold"], 0.19, glow=violet)
    for s in (-1, 1):
        m.box((0.05, 0.04, 0.32), (s * 0.15, -0.21, 0.6), violet, 0.01, rotation=(0, s * 0.2, 0))
        m.box((0.2, 0.18, 0.04), (s * 0.4, 0, 1.0), p["gold"], 0.01, rotation=(0, s * 0.4, 0))
    rim(m, 60, color=(0.8, 0.7, 1.0))


# ---------------------------------------------------------------- remotes

def remote(m, screen_color, mark):
    p = P(m)
    slab(m, 0.5, 0.8, 0.12, (0, 0, 0), p["gunmetal"], r=0.08, bevel=0.02)
    slab(m, 0.38, 0.4, 0.02, (0, 0.1, 0.12), lit("screen_" + mark, screen_color, 0.5, base=tuple(0.5 * c for c in screen_color)), r=0.03, bevel=0.005)
    for k, x in enumerate((-0.12, 0.0, 0.12)):
        m.cyl(0.04, 0.03, (x, -0.25, 0.13), p["amber"] if k == 1 else p["dark_steel"], vertices=16)
    m.rod((0.18, 0.35, 0.1), (0.24, 0.45, 0.5), 0.015, p["steel"])
    m.sphere(0.03, (0.24, 0.45, 0.5), lit("tip_" + mark, screen_color, 3))
    dark = mat("screen_mark", (0.02, 0.02, 0.02), 0, 0.5)
    if mark == "artillery":  # a crosshair
        m.torus(0.09, 0.012, (0, 0.1, 0.135), dark)
        m.box((0.26, 0.015, 0.005), (0, 0.1, 0.135), dark, 0)
        m.box((0.015, 0.26, 0.005), (0, 0.1, 0.135), dark, 0)
    elif mark == "discharge":  # a lightning bolt
        prism([(-0.02, 0.12), (0.06, 0.12), (0.01, 0.02), (0.07, 0.02), (-0.05, -0.13), (-0.01, -0.02), (-0.06, -0.02)],
              0.13, 0.136, (0, 0.1, 0), dark, bevel=0)
    else:  # spidertron: a dot and its legs
        m.cyl(0.04, 0.006, (0, 0.1, 0.133), dark, vertices=16, bevel=0)
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.box((0.12, 0.012, 0.005), (0.08 * math.cos(a), 0.1 + 0.08 * math.sin(a), 0.134), dark, 0, rotation=(0, 0, a))


@picture("item-artillery-targeting-remote", (0, 55))
def artillery_remote(m):
    remote(m, (1.0, 0.3, 0.1), "artillery")


@picture("item-discharge-defense-remote", (0, 55))
def discharge_remote(m):
    remote(m, (0.3, 0.65, 1.0), "discharge")


@picture("item-spidertron-remote", (0, 55))
def spidertron_remote(m):
    remote(m, (1.0, 0.65, 0.15), "spidertron")
