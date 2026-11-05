"""Ammunition: magazines, shells, rockets. Normal ammunition is brass and
steel with the Duo amber; piercing has red, uranium glowing green,
explosive the hazard stripes."""

import math

from . import P, mat, lit, picture, group, lathe, tube, glow_light, rim

GREEN = (0.3, 1.0, 0.2)


def ogive(r, z0, length, steps=8, tip=0.004):
    """Profile of a pointed nose from radius r at z0."""
    return [(max(tip, r * math.cos(0.5 * math.pi * (k / steps) ** 1.3)), z0 + length * math.sin(0.5 * math.pi * k / steps))
            for k in range(steps + 1)]


def cartridge(m, r, case_len, tip_len, case_mat, tip_mat):
    """A rifle round standing on z = 0."""
    lathe(m, [(r * 0.9, 0), (r, 0.01), (r, case_len * 0.8), (r * 0.82, case_len)], (0, 0, 0), case_mat, n=24)
    lathe(m, [(r * 0.8, case_len - 0.005)] + ogive(r * 0.8, case_len, tip_len), (0, 0, 0), tip_mat, n=24)


def magazine(m, band, tip):
    p = P(m)
    with group(m, (0, 0, 0), (0, 0.18, 0)):
        m.box((0.42, 0.2, 0.74), (0, 0, 0.37), p["gunmetal"], 0.03)
        m.box((0.44, 0.22, 0.14), (0, 0, 0.42), band, 0.02)
        m.box((0.46, 0.24, 0.06), (0, 0, 0.03), p["dark_steel"], 0.02)
        # rounds on top, lying, pointing +x
        for k, (y, z) in enumerate(((-0.0, 0.78), (0.0, 0.86))):
            with group(m, (-0.2 + 0.04 * k, y, z), (0, math.pi / 2, 0)):
                cartridge(m, 0.05, 0.28, 0.16, p["brass"], tip)
    # a loose round in front
    with group(m, (0.15, -0.35, 0.05), (0, math.pi / 2, -0.5)):
        cartridge(m, 0.05, 0.28, 0.16, p["brass"], tip)
    rim(m, 60)


@picture("item-firearm-magazine", (20, 30))
def firearm_magazine(m):
    p = P(m)
    magazine(m, p["amber"], p["copper"])


@picture("item-piercing-rounds-magazine", (20, 30))
def piercing_magazine(m):
    p = P(m)
    magazine(m, p["red"], mat("tungsten", (0.18, 0.18, 0.2), 0.9, 0.3))


@picture("item-uranium-rounds-magazine", (20, 30))
def uranium_magazine(m):
    magazine(m, mat("paint_uranium", (0.12, 0.35, 0.1), 0.35, 0.45), lit("u_tip", GREEN, 1.2))
    glow_light(m, (0, -0.4, 0.8), GREEN, 8)


def shell(m, hull, base, band=None):
    for x, y, rz in ((-0.13, 0.05, 0), (0.13, -0.05, 0.4)):
        with group(m, (x, y, 0), (0, 0, rz)):
            m.cyl(0.13, 0.12, (0, 0, 0.06), base, vertices=32)
            m.cyl(0.14, 0.02, (0, 0, 0.01), base, vertices=32)
            m.cyl(0.12, 0.6, (0, 0, 0.42), hull, vertices=32)
            for k in range(6):  # crimped top
                a = 2 * math.pi * k / 6
                m.box((0.05, 0.02, 0.04), (0.06 * math.cos(a), 0.06 * math.sin(a), 0.72), hull, 0.01, rotation=(0.5, 0, a))
            if band:
                m.cyl(0.123, 0.06, (0, 0, 0.5), band, vertices=32)


@picture("item-shotgun-shell", (15, 30))
def shotgun_shell(m):
    p = P(m)
    shell(m, p["red"], p["brass"])
    rim(m, 50)


@picture("item-piercing-shotgun-shell", (15, 30))
def piercing_shotgun_shell(m):
    p = P(m)
    shell(m, mat("hull_grey", (0.22, 0.25, 0.24), 0.2, 0.5), p["steel"], p["red"])
    rim(m, 50)


def cannon_round(m, nose, band=None, glow=None):
    """A tank shell lying diagonally: brass case, steel projectile."""
    p = P(m)
    with group(m, (0, 0, 0.18), (0, math.pi / 2 - 0.75, -0.3)):
        lathe(m, [(0.16, -0.6), (0.18, -0.58), (0.18, -0.12), (0.15, 0.0)], (0, 0, 0), p["brass"])
        m.cyl(0.19, 0.04, (0, 0, -0.58), p["brass"], vertices=40)
        m.cyl(0.152, 0.06, (0, 0, 0.03), p["copper"], vertices=40)
        lathe(m, [(0.15, 0.0)] + ogive(0.15, 0.06, 0.5), (0, 0, 0), nose, n=40)
        if band:
            m.cyl(0.149, 0.07, (0, 0, 0.2), band, vertices=40)
        if glow:
            lathe(m, ogive(0.075, 0.38, 0.19), (0, 0, 0.001), glow, n=32)
    rim(m, 60)


@picture("item-cannon-shell", (15, 40))
def cannon_shell(m):
    cannon_round(m, P(m)["gunmetal"])


@picture("item-explosive-cannon-shell", (15, 40))
def explosive_cannon_shell(m):
    p = P(m)
    cannon_round(m, p["red"], band=p["hazard"])


@picture("item-uranium-cannon-shell", (15, 40))
def uranium_cannon_shell(m):
    cannon_round(m, mat("paint_uranium", (0.12, 0.35, 0.1), 0.35, 0.45), glow=lit("u_tip", GREEN, 1.2))
    glow_light(m, (0.3, -0.3, 0.5), GREEN, 8)


@picture("item-explosive-uranium-cannon-shell", (15, 40))
def explosive_uranium_cannon_shell(m):
    p = P(m)
    cannon_round(m, mat("paint_uranium", (0.12, 0.35, 0.1), 0.35, 0.45), band=p["hazard"], glow=lit("u_tip", GREEN, 1.2))
    glow_light(m, (0.3, -0.3, 0.5), GREEN, 8)


@picture("item-artillery-shell", (15, 25))
def artillery_shell(m):
    """A heavy standing shell: olive body, copper driving bands, a fuze."""
    p = P(m)
    lathe(m, [(0.26, 0), (0.28, 0.03), (0.28, 0.55)] + ogive(0.28, 0.55, 0.6, steps=10, tip=0.06), (0, 0, 0),
          p["olive"], n=48)
    for z in (0.08, 0.16):
        m.cyl(0.29, 0.05, (0, 0, z), p["copper"], vertices=48)
    m.cyl(0.283, 0.07, (0, 0, 0.62), p["amber"], vertices=48)
    lathe(m, [(0.065, 1.13), (0.06, 1.2), (0.03, 1.25), (0.005, 1.26)], (0, 0, 0), p["steel"], n=24)
    rim(m, 60)


def rocket_body(m, nose, band=None, length=0.95):
    p = P(m)
    with group(m, (0, 0, 0.2), (0, math.pi / 2, 0.5)):
        m.cyl(0.12, length * 0.6, (0, 0, -length * 0.2), p["steel"], vertices=32)
        lathe(m, [(0.12, length * 0.1)] + ogive(0.12, length * 0.1, length * 0.35), (0, 0, 0), nose, n=32)
        if band:
            m.cyl(0.122, 0.07, (0, 0, length * 0.05), band, vertices=32)
        m.cyl(0.123, 0.05, (0, 0, -length * 0.15), p["amber"], vertices=32)
        lathe(m, [(0.08, -length * 0.56), (0.11, -length * 0.5)], (0, 0, 0), p["dark_steel"], n=24)
        for k in range(4):  # fins
            a = math.pi / 4 + k * math.pi / 2
            m.box((0.2, 0.02, 0.22), (0.17 * math.cos(a), 0.17 * math.sin(a), -length * 0.42), p["dark_steel"], 0.006,
                  rotation=(0, 0, a))
    rim(m, 60)


@picture("item-rocket", (15, 40))
def rocket(m):
    rocket_body(m, P(m)["steel"])


@picture("item-explosive-rocket", (15, 40))
def explosive_rocket(m):
    p = P(m)
    rocket_body(m, p["red"], p["hazard"])


@picture("item-atomic-bomb", (15, 30))
def atomic_bomb(m):
    """A fat warhead: a glowing core window, a yellow and black nose."""
    p = P(m)
    yellow = p["yellow"]
    lathe(m, [(0.1, 0), (0.3, 0.1), (0.34, 0.35), (0.34, 0.6)] + ogive(0.34, 0.6, 0.45, steps=10, tip=0.04), (0, 0, 0),
          p["gunmetal"], n=48)
    m.cyl(0.345, 0.12, (0, 0, 0.62), yellow, vertices=48)
    m.cyl(0.346, 0.05, (0, 0, 0.62), p["black"], vertices=48)
    core = lit("atomic_core", GREEN, 1.4)
    for k in range(3):
        a = -math.pi / 2 + (k - 1) * 0.8
        m.box((0.12, 0.05, 0.18), (0.335 * math.cos(a), 0.335 * math.sin(a), 0.42), core, 0.015,
              rotation=(0, 0, a + math.pi / 2))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.box((0.03, 0.22, 0.3), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.12), p["dark_steel"], 0.01,
              rotation=(0, 0, a + math.pi / 2))
    glow_light(m, (0, -0.5, 0.45), GREEN, 15)
    rim(m, 70)


@picture("item-flamethrower-ammo", (15, 30))
def flamethrower_ammo(m):
    """A fuel tank with a valve and a small pilot flame."""
    p = P(m)
    lathe(m, [(0.2, 0), (0.3, 0.06), (0.3, 0.6), (0.22, 0.72), (0.08, 0.76)], (0, 0, 0), p["red"], n=40)
    m.cyl(0.305, 0.1, (0, 0, 0.32), p["hazard"], vertices=40)
    for z in (0.08, 0.58):
        m.cyl(0.305, 0.03, (0, 0, z), p["dark_steel"], vertices=40)
    m.cyl(0.06, 0.1, (0, 0, 0.8), p["brass"], vertices=16)
    m.cyl(0.1, 0.03, (0, 0, 0.82), p["dark_steel"], vertices=16)
    tube(m, [(0, 0, 0.84), (0.08, -0.05, 0.9), (0.2, -0.1, 0.9)], 0.03, p["steel"])
    flame = lit("flame", (1.0, 0.55, 0.12), 3.0)
    m.cone(0.05, 0.0, 0.2, (0.3, -0.12, 0.92), flame, rotation=(0, math.pi / 2 - 0.3, 0), vertices=16)
    glow_light(m, (0.3, -0.2, 0.9), (1.0, 0.5, 0.15), 10)
    rim(m, 60)
