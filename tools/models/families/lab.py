"""Lab (4x4, bigger than vanilla): an octagonal research drum with a glass
column of glowing reagent at its heart. Round the column a carousel of
science vials turns one way and an armillary of two crossed rings the
other; racks of science vials stand on the four diagonal corners.

Standard render (kit.render_building), one direction:
  rotor   colour: the vial carousel (half a turn per loop, the vials go red,
          green, blue twice round)
  rings   colour: the crossed rings (half a turn the other way)
  vials   glow: the carousel's vials, lit while researching
  core    glow (tier 6): the breathing cyan core on the column

Tiers: 1 steel and amber; 2 bronze bands, rivets and a bronze carousel;
3 sight ports, blue lights and lamps on the racks; 4 titanium armour, fins
and a third, beaded ring; 5 gold trim and violet conduits from the racks
to the column; 6 cryonite crystals on the racks and a cyan core on top.
"""

import math

from families import kit

FRAMES = 48
DECK = 0.55  # top of the drum
APOTHEM = 1.78  # octagon, flat to flat 3.56 (inside the 3.8 collision box)
# science colours (red, green, military, blue, production, utility)
SCIENCE = [(1.0, 0.18, 0.12), (0.25, 0.95, 0.25), (0.6, 0.6, 0.65), (0.2, 0.55, 1.0), (0.75, 0.25, 1.0),
           (1.0, 0.85, 0.15)]


def octagon(apothem, n=8):
    r = apothem / math.cos(math.pi / n)
    return [(r * math.cos(math.pi / n + 2 * math.pi * k / n), r * math.sin(math.pi / n + 2 * math.pi * k / n))
            for k in range(n)]


def vial_material(k):
    c = SCIENCE[k % len(SCIENCE)]
    return kit.H["material"](f"fam_vial_{k % len(SCIENCE)}", tuple(0.3 * x for x in c), 0.0, 0.2, glow=c,
                             cold=tuple(0.55 * x + 0.03 for x in c))


def vial(m, base, k, h=0.2, r=0.045, lit=None):
    """A tube of science k on a steel foot (the tube itself glows: plain glass
    would go black in the glow pass); `lit`: the group of the glowing tube."""
    x, y, z = base
    m.cyl(r + 0.012, 0.03, (x, y, z + 0.015), m.p["dark_steel"], vertices=16)
    if lit is not None:
        with m.under(lit):
            m.cyl(r, h, (x, y, z + 0.03 + h / 2), vial_material(k), vertices=16)
    else:
        m.cyl(r, h, (x, y, z + 0.03 + h / 2), vial_material(k), vertices=16)
    m.cyl(r + 0.008, 0.03, (x, y, z + 0.045 + h), m.p["trim"], vertices=16)


def build(m):
    p, t = m.p, m.tier
    W = 3.8
    m.plinth(W - 0.05, W - 0.05)
    # the drum
    kit.H["prism"](octagon(APOTHEM), 0, 0.12, DECK - 0.06, (0, 0, 0), p["frame"], bevel=0.03)
    kit.H["prism"](octagon(APOTHEM + 0.03), 0, DECK - 0.08, DECK, (0, 0, 0), p["dark_steel"], bevel=0.015)
    kit.H["prism"](octagon(APOTHEM - 0.16), 0, DECK - 0.02, DECK + 0.012, (0, 0, 0), p["paint_dark"], bevel=0.008)
    # painted panels on the eight faces, inlet hatches on the four sides (inserters)
    for k in range(8):
        a = 2 * math.pi * k / 8
        c, s = math.cos(a), math.sin(a)
        side = k % 2 == 0  # facing east, north, west, south
        width = 0.9 if side else 0.55
        m.box((0.04, width, 0.26), (c * (APOTHEM + 0.005), s * (APOTHEM + 0.005), 0.33), p["paint"], 0.012,
              rotation=(0, 0, a))
        if side:
            m.box((0.06, 0.4, 0.2), (c * (APOTHEM + 0.02), s * (APOTHEM + 0.02), 0.3), p["dark_steel"], 0.012,
                  rotation=(0, 0, a))
            m.box((0.07, 0.42, 0.04), (c * (APOTHEM + 0.03), s * (APOTHEM + 0.03), 0.43), p["hazard"], 0.006,
                  rotation=(0, 0, a))
    # deck: a raised round platform for the carousel, sunk lamp ring
    m.cyl(1.25, 0.08, (0, 0, DECK + 0.04), p["frame"], vertices=64)
    m.cyl(1.12, 0.04, (0, 0, DECK + 0.09), p["paint_dark"], vertices=64)
    m.cyl(0.58, 0.18, (0, 0, DECK + 0.17), p["dark_steel"], vertices=48)
    m.torus(0.6, 0.025, (0, 0, DECK + 0.26), p["trim"])
    # the glass column with its glowing reagent
    z0, z1 = DECK + 0.26, 2.05
    glow = kit.TIER_GLOW[t]
    reagent = kit.H["material"](f"fam_reagent_{t}", tuple(0.25 * c for c in glow), 0.0, 0.08, transmission=0.35,
                                glow=glow, cold=tuple(0.45 * c + 0.12 for c in glow))
    m.cyl(0.4, z1 - z0, (0, 0, (z0 + z1) / 2), reagent, vertices=48)
    for z in (z0 + 0.35, z0 + 0.75, z0 + 1.15):
        m.torus(0.41, 0.022, (0, 0, z), p["frame"])
    m.cyl(0.46, 0.1, (0, 0, z1 + 0.03), p["frame"], vertices=48)
    m.cone(0.4, 0.12, 0.2, (0, 0, z1 + 0.18), p["paint"], vertices=48)
    m.cyl(0.05, 0.3, (0, 0, z1 + 0.4), p["steel"], vertices=12)
    m.sphere(0.06, (0, 0, z1 + 0.56), p["light"])
    # vial racks on the four diagonal corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 1.12, sy * 1.12
            m.box((0.5, 0.5, 0.06), (cx, cy, DECK + 0.03), p["dark_steel"], 0.015)
            m.box((0.04, 0.04, 0.38), (cx + sx * 0.2, cy + sy * 0.2, DECK + 0.25), p["frame"], 0.008)
            m.box((0.46, 0.04, 0.04), (cx, cy + sy * 0.2, DECK + 0.32), p["frame"], 0.008)
            m.box((0.04, 0.46, 0.04), (cx + sx * 0.2, cy, DECK + 0.32), p["frame"], 0.008)
            n0 = (0 if sy < 0 else 3) + (0 if sx < 0 else 1)
            for k, (dx, dy) in enumerate(((-0.1, -0.1), (0.1, -0.1), (-0.1, 0.1), (0.1, 0.1))):
                vial(m, (cx + dx, cy + dy, DECK + 0.06), n0 + k, h=0.22)
            if t >= 3:
                m.sphere(0.03, (cx + sx * 0.2, cy + sy * 0.2, DECK + 0.47), p["light"])
            if t >= 6:
                m.crystals((cx + sx * 0.2, cy + sy * 0.2, DECK + 0.48), count=3, size=0.28,
                           seed=int(11 + sx + 3 * sy))
    # front console (south face), status lights; the circuit connector is at the south-east corner
    m.box((0.7, 0.1, 0.16), (0, -(APOTHEM - 0.02), DECK - 0.02), p["dark_steel"], 0.015)
    m.box((0.5, 0.04, 0.08), (0, -(APOTHEM + 0.03), DECK - 0.02), p["window"], 0.008)
    lights = [(-0.25, -(APOTHEM + 0.04), DECK + 0.03), (0.25, -(APOTHEM + 0.04), DECK + 0.03),
              (0, -(APOTHEM + 0.04), DECK + 0.03)]
    m.status_lights(lights, r=0.035)
    m.point("light", (0, 0, 1.4))

    # tier equipment round the drum
    if t >= 2:
        for z in (0.2, DECK - 0.14):
            kit.H["prism"](octagon(APOTHEM + 0.025), APOTHEM - 0.1, z - 0.025, z + 0.025, (0, 0, 0), p["trim"],
                           bevel=0.006)
        m.rivets((-0.7, -(APOTHEM + 0.03), 0.2), (0.7, -(APOTHEM + 0.03), 0.2), 8, (0, -1, 0))
    if t >= 3:
        m.sight_port((-0.62, -(APOTHEM + 0.01), 0.3), r=0.08)
        m.sight_port((0.62, -(APOTHEM + 0.01), 0.3), r=0.08)
    if t >= 4:
        m.armour(0.9, 0.24, (APOTHEM + 0.01, 0, 0.18), facing=(1, 0, 0))
        m.armour(0.9, 0.24, (-(APOTHEM + 0.01), 0, 0.18), facing=(-1, 0, 0))
        m.fins(-0.6, 0.6, APOTHEM - 0.02, 0.15, 0.48, count=7, facing=(0, 1, 0))
    if t >= 5:
        kit.H["prism"](octagon(APOTHEM + 0.035), APOTHEM - 0.1, DECK - 0.03, DECK + 0.005, (0, 0, 0), p["gold"],
                       bevel=0.005)
        m.torus(1.2, 0.02, (0, 0, DECK + 0.1), p["gold"])
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.conduits([[(sx * 0.95, sy * 0.95, DECK + 0.1), (sx * 0.45, sy * 0.45, DECK + 0.16),
                             (sx * 0.3, sy * 0.3, DECK + 0.3)]], r=0.026)
    if t >= 6:
        m.core((0, 0, z1 + 0.62), r=0.11, pulse=FRAMES)

    # the vial carousel round the column (half a turn per loop: RGB RGB)
    rotor = m.spin("rotor", FRAMES, turns=0.5, location=(0, 0, DECK + 0.3))
    lit = m.empty("vials-lit", rotor)
    m.anims["vials"] = {"kind": "glow", "frames": FRAMES, "group": lit,
                        "members": lambda f: kit.descendants(lit), "set": m.anims["rotor"]["set"]}
    with m.under(rotor):
        m.torus(1.0, 0.04, (0, 0, 0.1), p["trim"] if t >= 2 else p["steel"])
        m.torus(0.48, 0.03, (0, 0, 0.1), p["frame"])
        for k in range(6):
            a = 2 * math.pi * k / 6
            c, s = math.cos(a), math.sin(a)
            m.rod((0.48 * c, 0.48 * s, 0.1), (1.0 * c, 1.0 * s, 0.1), 0.022, p["frame"], vertices=10)
            m.box((0.16, 0.16, 0.05), (1.0 * c, 1.0 * s, 0.13), p["paint"], 0.015, rotation=(0, 0, a))
            vial(m, (1.0 * c, 1.0 * s, 0.155), (0, 1, 3)[k % 3], h=0.3, r=0.055, lit=lit)
    # the armillary: two crossed rings, turning the other way (a third, beaded one from tier 4)
    rings = m.spin("rings", FRAMES, turns=-0.5, location=(0, 0, 1.55))
    with m.under(rings):
        for tilt in (0.55, -0.55):
            m.torus(0.62, 0.028, (0, 0, 0), p["trim"] if t >= 2 else p["steel"], rotation=(tilt, 0, 0))
        if t >= 4:
            m.torus(0.7, 0.024, (0, 0, -0.05), p["titanium"])
            for k in range(6):
                a = 2 * math.pi * k / 6
                m.sphere(0.045, (0.7 * math.cos(a), 0.7 * math.sin(a), -0.05), p["paint"])


FAMILY = {"key": "lab", "build": build, "directions": 1, "icon_view": (0, 45), "height": 0.75}
