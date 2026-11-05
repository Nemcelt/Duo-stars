"""Armour equipment: each piece is a square grid module (dark steel with
amber corners) carrying its device. Mk2 pieces get gold corners."""

import math

from . import P, mat, lit, picture, group, prism, polygon, slab, tube, helix, glow_light, rim, star


def tile(m, w=0.9, d=0.9, mk2=False):
    p = P(m)
    corner = p["gold"] if mk2 else p["amber"]
    slab(m, w, d, 0.12, (0, 0, 0), p["dark_steel"], r=0.05, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.16, 0.05, 0.13), (sx * (w / 2 - 0.08), sy * (d / 2 - 0.02), 0.065), corner, 0.01)
            m.box((0.05, 0.16, 0.13), (sx * (w / 2 - 0.02), sy * (d / 2 - 0.08), 0.065), corner, 0.01)
    return 0.12


@picture("item-solar-panel-equipment", (0, 55))
def solar_panel_equipment(m):
    p = P(m)
    top = tile(m)
    cell = mat("solar_cell", (0.04, 0.08, 0.25), 0.6, 0.15, coat=(0.6, 0.7, 1.0))
    for i in range(3):
        for j in range(3):
            m.box((0.23, 0.23, 0.03), (-0.25 + 0.25 * i, -0.25 + 0.25 * j, top + 0.015), cell, 0.005)
    for t in (-0.125, 0.125):
        m.box((0.76, 0.012, 0.035), (0, t, top + 0.02), p["steel"], 0)
        m.box((0.012, 0.76, 0.035), (t, 0, top + 0.02), p["steel"], 0)
    rim(m, 40)


@picture("item-fission-reactor-equipment", (0, 50))
def fission_reactor_equipment(m):
    p = P(m)
    top = tile(m)
    core = lit("fission_core", (0.3, 1.0, 0.2), 1.2)
    m.cyl(0.3, 0.12, (0, 0, top + 0.06), p["steel"], vertices=48)
    m.cyl(0.22, 0.14, (0, 0, top + 0.07), p["clear"], vertices=48)
    m.cyl(0.19, 0.12, (0, 0, top + 0.06), core, vertices=48)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.box((0.1, 0.04, 0.1), (0.3 * math.cos(a), 0.3 * math.sin(a), top + 0.05), p["dark_steel"], 0.01,
              rotation=(0, 0, a))
    m.torus(0.3, 0.02, (0, 0, top + 0.12), p["hazard"])
    glow_light(m, (0, -0.2, top + 0.4), (0.3, 1.0, 0.2), 12)


def cells(m, count, mk2):
    p = P(m)
    top = tile(m, mk2=mk2)
    charge = lit("eq_charge", (0.3, 1.0, 0.35), 1.6)
    w = 0.7 / count
    for k in range(count):
        x = -0.35 + w * (k + 0.5)
        m.cyl(w * 0.4, 0.66, (x, 0, top + w * 0.4), p["steel"], axis="y", vertices=32)
        m.cyl(w * 0.41, 0.4, (x, 0, top + w * 0.4), p["gold"] if mk2 else p["amber"], axis="y", vertices=32)
        m.cyl(w * 0.2, 0.68, (x, 0, top + w * 0.4), p["copper"], axis="y", vertices=20)
        m.box((w * 0.3, 0.1, 0.02), (x, -0.1, top + w * 0.8 + 0.005), charge, 0.004)
    rim(m, 40)


@picture("item-battery-equipment", (0, 50))
def battery_equipment(m):
    cells(m, 2, False)


@picture("item-battery-mk2-equipment", (0, 50))
def battery_mk2_equipment(m):
    cells(m, 3, True)


def shield(m, mk2):
    p = P(m)
    top = tile(m, mk2=mk2)
    color = (0.3, 0.75, 1.0)
    energy = lit("shield_" + ("2" if mk2 else "1"), color, 1.0)
    count = 7 if mk2 else 1
    r = 0.13 if mk2 else 0.33
    spots = [(0, 0)] + ([(0.26 * math.cos(math.pi / 6 + k * math.pi / 3), 0.26 * math.sin(math.pi / 6 + k * math.pi / 3))
                         for k in range(6)] if mk2 else [])
    for (x, y) in spots[:count]:
        prism(polygon(r, 6, math.pi / 6), top, top + 0.05, (x, y, 0), p["gold"] if mk2 else p["steel"], bevel=0.008)
        prism(polygon(r * 0.8, 6, math.pi / 6), top + 0.05, top + 0.08, (x, y, 0), energy, bevel=0.006)
    glow_light(m, (0, -0.2, top + 0.4), color, 10)


@picture("item-energy-shield-equipment", (0, 55))
def energy_shield_equipment(m):
    shield(m, False)


@picture("item-energy-shield-mk2-equipment", (0, 55))
def energy_shield_mk2_equipment(m):
    shield(m, True)


@picture("item-personal-laser-defense-equipment", (10, 40))
def personal_laser_defense(m):
    """A small laser head on a swivel, its lens glowing red."""
    p = P(m)
    top = tile(m)
    m.cyl(0.25, 0.08, (0, 0, top + 0.04), p["steel"], vertices=40)
    with group(m, (0, 0, top + 0.22), (0.35, 0, 0)):
        m.sphere(0.2, (0, 0, 0), p["gunmetal"], scale=(1, 1.2, 0.8))
        m.cyl(0.06, 0.3, (0, -0.25, 0), p["dark_steel"], axis="y", vertices=20)
        m.cyl(0.05, 0.02, (0, -0.4, 0), lit("laser_lens", (1.0, 0.2, 0.15), 3), axis="y", vertices=20)
        m.box((0.03, 0.3, 0.06), (0.12, 0, 0.1), p["amber"], 0.01)
    glow_light(m, (0, -0.6, top + 0.3), (1.0, 0.2, 0.15), 8)
    rim(m, 50)


@picture("item-discharge-defense-equipment", (10, 45))
def discharge_defense(m):
    """A coil tower with arcs crackling around its top."""
    p = P(m)
    top = tile(m)
    m.cyl(0.12, 0.4, (0, 0, top + 0.2), p["dark_steel"], vertices=24)
    tube(m, helix(0.16, top + 0.04, top + 0.36, 5, 14), 0.02, p["copper"])
    m.sphere(0.15, (0, 0, top + 0.47), p["steel"])
    arc = lit("arc", (0.5, 0.75, 1.0), 4)
    for k in range(3):
        a = 2 * math.pi * k / 3
        pts = [(0.13 * math.cos(a), 0.13 * math.sin(a), top + 0.5)]
        for t in range(1, 4):
            rr = 0.13 + 0.1 * t
            pts.append((rr * math.cos(a + 0.25 * (-1) ** t), rr * math.sin(a + 0.25 * (-1) ** t), top + 0.5 - 0.1 * t))
        tube(m, pts, 0.012, arc)
    glow_light(m, (0, -0.2, top + 0.6), (0.5, 0.75, 1.0), 12)


@picture("item-exoskeleton-equipment", (15, 30))
def exoskeleton(m):
    """A leg servo: two struts, a knee joint motor, a hydraulic piston."""
    p = P(m)
    top = tile(m)
    with group(m, (0, 0, top), (0, 0, 0)):
        m.rod((-0.25, 0, 0.05), (0.0, 0, 0.55), 0.06, p["steel"])
        m.rod((0.0, 0, 0.55), (0.28, 0, 0.1), 0.06, p["steel"])
        m.cyl(0.11, 0.18, (0, 0, 0.55), p["amber"], axis="y", vertices=32)
        m.cyl(0.06, 0.2, (0, 0, 0.55), p["dark_steel"], axis="y", vertices=20)
        m.rod((-0.15, -0.08, 0.15), (0.1, -0.08, 0.4), 0.04, p["dark_steel"])
        m.rod((0.1, -0.08, 0.4), (0.2, -0.08, 0.48), 0.025, p["silver"])
        m.sphere(0.03, (0, -0.1, 0.55), lit("exo", (0.3, 0.7, 1.0), 3))
    rim(m, 50)


@picture("item-night-vision-equipment", (0, 25))
def night_vision(m):
    """Goggles with two glowing green lenses on a strap."""
    p = P(m)
    top = tile(m)
    lens = lit("nv_lens", (0.3, 1.0, 0.3), 1.2)
    for x in (-0.2, 0.2):
        m.cyl(0.15, 0.22, (x, -0.05, top + 0.2), p["gunmetal"], axis="y", vertices=32)
        m.cyl(0.11, 0.02, (x, -0.165, top + 0.2), lens, axis="y", vertices=32)
        m.torus(0.15, 0.02, (x, -0.16, top + 0.2), p["amber"], rotation=(math.pi / 2, 0, 0))
    m.box((0.14, 0.12, 0.08), (0, -0.05, top + 0.2), p["dark_steel"], 0.02)
    tube(m, [(-0.35, 0.05, top + 0.2), (-0.4, 0.3, top + 0.2), (0, 0.38, top + 0.22), (0.4, 0.3, top + 0.2),
             (0.35, 0.05, top + 0.2)], 0.03, p["leather"])
    glow_light(m, (0, -0.5, top + 0.2), (0.3, 1.0, 0.3), 8)


@picture("item-belt-immunity-equipment", (10, 40))
def belt_immunity(m):
    """Magnetic sole plates holding against a belt: two blue clamps."""
    p = P(m)
    top = tile(m)
    for x in (-0.2, 0.2):
        slab(m, 0.28, 0.6, 0.08, (x, 0, top), p["gunmetal"], r=0.1)
        for k in range(3):
            m.box((0.22, 0.05, 0.03), (x, -0.18 + 0.18 * k, top + 0.09), lit("magnet", (0.3, 0.6, 1.0), 1.5), 0.005)
    m.box((0.7, 0.08, 0.05), (0, 0.33, top + 0.025), p["hazard"], 0.01)
    glow_light(m, (0, -0.3, top + 0.3), (0.3, 0.6, 1.0), 6)


def roboport_eq(m, mk2):
    p = P(m)
    top = tile(m, mk2=mk2)
    m.cyl(0.28, 0.1, (0, 0, top + 0.05), p["steel"], vertices=40)
    m.cyl(0.22, 0.02, (0, 0, top + 0.1), p["dark_steel"], vertices=40)
    for k in range(4 if mk2 else 2):  # docking lamps
        a = math.pi / 4 + 2 * math.pi * k / (4 if mk2 else 2)
        m.sphere(0.03, (0.3 * math.cos(a), 0.3 * math.sin(a), top + 0.1), lit("dock", (1.0, 0.6, 0.15), 3))
    m.rod((0.25, 0.25, top), (0.3, 0.3, top + 0.4), 0.015, p["steel"])
    m.sphere(0.03, (0.3, 0.3, top + 0.4), lit("dock", (1.0, 0.6, 0.15), 3))
    # a robot hovering over the pad
    with group(m, (0, 0, top + 0.3), (0, 0, 0), 0.7):
        m.sphere(0.2, (0, 0, 0), p["steel"], scale=(1.2, 1, 0.7))
        m.torus(0.22, 0.025, (0, 0, 0), p["gold"] if mk2 else p["amber"])
        m.sphere(0.05, (0, -0.2, 0), lit("robot_eye", (1.0, 0.55, 0.1), 3), scale=(1, 0.5, 1))
    rim(m, 50)


@picture("item-personal-roboport-equipment", (10, 40))
def personal_roboport(m):
    roboport_eq(m, False)


@picture("item-personal-roboport-mk2-equipment", (10, 40))
def personal_roboport_mk2(m):
    roboport_eq(m, True)
