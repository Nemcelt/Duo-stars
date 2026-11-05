"""Science packs: a glass vessel of glowing liquid on a steel foot with the
Duo amber band, under a steel cap. Each pack has its own vessel shape (the
silhouette tells them apart, the liquid colour confirms)."""

import math

from . import P, lit, picture, lathe, prism, polygon, tube, helix, star, glow_light, rim

BASE = 0.12  # top of the foot: the vessels stand on it


def clip(profile, fill, shrink=0.86):
    """The liquid inside a vessel profile: narrower, cut flat at z = fill."""
    out = []
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        if z0 > fill:
            break
        out.append((max(0.01, r0 * shrink), z0 + 0.02))
        if z1 > fill:
            t = (fill - z0) / (z1 - z0)
            out.append((max(0.01, (r0 + (r1 - r0) * t) * shrink), fill))
    return out


def foot_and_cap(m, cap_z, neck_r):
    p = P(m)
    m.cyl(0.34, 0.07, (0, 0, 0.035), p["dark_steel"], vertices=48)
    m.cyl(0.355, 0.045, (0, 0, 0.09), p["amber"], vertices=48)
    m.cyl(0.33, 0.02, (0, 0, BASE - 0.005), p["steel"], vertices=48)
    # cap: a steel collar, an amber ring and a domed top
    m.cyl(neck_r + 0.035, 0.1, (0, 0, cap_z + 0.05), p["steel"], vertices=32)
    m.cyl(neck_r + 0.05, 0.035, (0, 0, cap_z + 0.11), p["amber"], vertices=32)
    m.sphere(neck_r + 0.03, (0, 0, cap_z + 0.13), p["steel"], scale=(1, 1, 0.45))


def vessel(m, name, profile, color, fill, strength=0.7):
    p = P(m)
    lathe(m, profile, (0, 0, 0), p["clear"], n=48, cap_top=False)
    lathe(m, clip(profile, fill), (0, 0, 0), lit("sci_" + name, color, strength, base=color), n=48)
    glow_light(m, (0, -0.1, fill - 0.15), color, energy=12, size=0.2)


def sphere_profile(r, cz, neck_r, top):
    pts = []
    t_top = math.pi - math.asin(neck_r / r)
    for k in range(0, 15):
        t = 0.25 + (t_top - 0.25) * k / 14
        pts.append((r * math.sin(t), cz - r * math.cos(t)))
    return [(r * math.sin(0.25), BASE)] + pts + [(neck_r, top)]


@picture("item-automation-science-pack", (15, 30))
def automation(m):
    """Round-bottom flask, red."""
    prof = sphere_profile(0.33, BASE + 0.33, 0.1, 0.92)
    vessel(m, "red", prof, (0.9, 0.04, 0.02), 0.52)
    foot_and_cap(m, 0.9, 0.1)
    rim(m, 80)


@picture("item-logistic-science-pack", (15, 30))
def logistic(m):
    """Conical flask, green."""
    prof = [(0.3, BASE), (0.33, BASE + 0.04), (0.33, BASE + 0.07), (0.12, 0.74), (0.1, 0.78), (0.1, 0.92)]
    vessel(m, "green", prof, (0.05, 0.75, 0.08), 0.45)
    foot_and_cap(m, 0.9, 0.1)
    rim(m, 80)


@picture("item-military-science-pack", (15, 30))
def military(m):
    """An armoured canister with a bullet-nosed cap and a window on its smoky charge."""
    p = P(m)
    foot_and_cap(m, 0.88, 0.1)
    m.cyl(0.29, 0.62, (0, 0, BASE + 0.31), p["gunmetal"], vertices=48)
    # windows: three tall glass slots showing the grey charge
    charge = lit("sci_grey", (0.75, 0.78, 0.85), 1.1, base=(0.35, 0.36, 0.4))
    m.cyl(0.27, 0.56, (0, 0, BASE + 0.31), charge, vertices=48)
    for k in range(3):
        a = -math.pi / 2 + (k - 1) * 0.9
        m.box((0.13, 0.05, 0.42), (0.285 * math.cos(a), 0.285 * math.sin(a), BASE + 0.31), p["glass"], 0.01,
              rotation=(0, 0, a + math.pi / 2))
    for z in (BASE + 0.05, BASE + 0.57):
        m.cyl(0.305, 0.05, (0, 0, z), p["hazard"], vertices=48)
    # shoulder up to the neck, then the ogive nose over the cap
    lathe(m, [(0.29, BASE + 0.62), (0.22, 0.8), (0.13, 0.88)], (0, 0, 0), p["gunmetal"])
    lathe(m, [(0.14, 0.98), (0.12, 1.06), (0.07, 1.13), (0.01, 1.17)], (0, 0, 0), p["brass"])
    rim(m, 100)


@picture("item-chemical-science-pack", (15, 30))
def chemical(m):
    """Hexagonal vial, blue."""
    p = P(m)
    hexa = polygon(0.27, 6, math.pi / 6)
    prism(hexa, BASE, 0.74, (0, 0, 0), p["clear"], bevel=0.02)
    prism(polygon(0.235, 6, math.pi / 6), BASE + 0.02, 0.56, (0, 0, 0), lit("sci_blue", (0.1, 0.45, 1.0), 0.8, base=(0.1, 0.45, 1.0)),
          bevel=0.01)
    lathe(m, [(0.24, 0.74), (0.12, 0.8), (0.1, 0.9)], (0, 0, 0), p["glass"], cap_top=False)
    for a in range(6):  # steel ribs on the edges
        ang = math.pi / 6 + a * math.pi / 3
        m.box((0.035, 0.035, 0.6), (0.27 * math.cos(ang), 0.27 * math.sin(ang), BASE + 0.31), p["steel"], 0.01)
    foot_and_cap(m, 0.88, 0.1)
    glow_light(m, (0, -0.1, 0.4), (0.15, 0.55, 1.0), 12, 0.2)
    rim(m, 80)


@picture("item-production-science-pack", (15, 30))
def production(m):
    """Tall tube wound with a copper coil, purple."""
    p = P(m)
    prof = [(0.22, BASE), (0.22, 0.86), (0.1, 0.9), (0.1, 0.94)]
    vessel(m, "purple", prof, (0.62, 0.15, 1.0), 0.7)
    tube(m, helix(0.235, BASE + 0.08, 0.8, 4.5, 16), 0.02, p["copper"])
    for z in (BASE + 0.04, 0.84):
        m.torus(0.235, 0.028, (0, 0, z), p["steel"])
    foot_and_cap(m, 0.92, 0.1)
    rim(m, 80)


@picture("item-utility-science-pack", (15, 30))
def utility(m):
    """A glass sphere in a steel cage, yellow."""
    p = P(m)
    prof = sphere_profile(0.34, BASE + 0.36, 0.1, 0.92)
    vessel(m, "yellow", prof, (0.95, 0.65, 0.02), 0.6)
    c = BASE + 0.36
    for k in range(3):
        m.torus(0.355, 0.018, (0, 0, c), p["steel"], rotation=(math.pi / 2, 0, k * math.pi / 3))
    m.torus(0.355, 0.024, (0, 0, c), p["amber"])
    foot_and_cap(m, 0.9, 0.1)
    rim(m, 80)


@picture("item-space-science-pack", (15, 30))
def space(m):
    """A capsule of white light holding a star, in titanium rails."""
    p = P(m)
    prof = [(0.2, BASE)] + [(0.2 + 0.04 * math.sin(math.pi * k / 6), BASE + 0.05 + 0.65 * k / 6) for k in range(7)]
    prof += [(0.16, 0.86), (0.1, 0.9), (0.1, 0.94)]
    vessel(m, "white", prof, (0.6, 0.75, 0.95), 0.72, 0.5)
    star(0.15, 0.05, (0, -0.24, 0.5), p["duo_star"], (math.pi / 2, 0, 0))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.box((0.04, 0.04, 0.78), (0.25 * math.cos(a), 0.25 * math.sin(a), BASE + 0.39), p["titanium"], 0.01)
    foot_and_cap(m, 0.92, 0.1)
    rim(m, 80, color=(0.7, 0.8, 1.0))
