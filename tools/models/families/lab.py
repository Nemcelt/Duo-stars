"""Lab (4x4, bigger than vanilla): an octagonal research drum with a glass
column of glowing reagent at its heart. Round the column a carousel of
science vials turns one way and an armillary of two crossed rings the
other; racks of science vials stand on the four diagonal corners.

Standard render (kit.render_building), one direction:
  inside  glow: what shows through the dome while researching: the vials
          (red, green, blue twice round, half a turn per loop) over a dim blue
          floor, with the carousel and the crossed rings (half a turn the
          other way) in silhouette. The dome is dark when idle.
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


def vial(m, base, k, h=0.2, r=0.045, mat=None):
    """A tube of science k on a steel foot (the tube itself glows: plain glass
    would go black in the glow pass)."""
    x, y, z = base
    m.cyl(r + 0.012, 0.03, (x, y, z + 0.015), m.p["dark_steel"], vertices=16)
    m.cyl(r, h, (x, y, z + 0.03 + h / 2), mat or vial_material(k), vertices=16)
    if mat:  # a lit tube ends in a round top: a cap would show as a black notch
        m.sphere(r, (x, y, z + 0.03 + h), mat, scale=(1, 1, 0.6))
    else:
        m.cyl(r + 0.008, 0.03, (x, y, z + 0.045 + h), m.p["trim"], vertices=16)


def build(m):
    """Signature A - Duo (families/duo): the base game's geodesic glass dome on
    a low sloped deck in the tier paint; under the dome the vial carousel and
    the armillary turn round a glowing reagent column. The dome is low and set
    a little forward so it stays inside its 4x4 box by design."""
    from families.duo import Tub, on_its_tiles, tier_marks
    p, t = m.p, m.tier
    from families.duo import DUO_AMBER, DUO_BLUE
    from families.research import paint, prism
    with on_its_tiles(m, 4):
        # the octagonal base the dome stands on, in the tier paint
        m.plinth(3.9, 3.9, h=0.08)
        prism(octagon(1.8), 0.08, 0.26, (0, 0, 0), p["paint"], bevel=0.03)
        prism(octagon(1.84), 0.24, 0.3, (0, 0, 0), p["gold"] if t >= 5 else p["dark_steel"], bevel=0.015)
        for k, color in enumerate((paint("duo_amber", DUO_AMBER), paint("duo_blue", DUO_BLUE))):  # the Duo pair
            m.box((1.2 - 0.2 * k, 0.03, 0.035), (0, -1.81, 0.13 + k * 0.05), color, 0.005)
        for k in range(8):  # light strips on the octagon's corners
            a = math.pi / 8 + 2 * math.pi * k / 8
            r = 1.8 / math.cos(math.pi / 8)
            m.box((0.03, 0.03, 0.16), (r * math.cos(a), r * math.sin(a), 0.17), p["light"], 0.004)
        if t >= 2:
            for k in range(8):
                a = 2 * math.pi * k / 8
                m.sphere(0.035, (1.78 * math.cos(a), 1.78 * math.sin(a), 0.2), p["bronze"])
        if t >= 3:
            for sx in (-1, 1):
                m.sphere(0.04, (sx * 0.75, -1.78, 0.2), p["light"])
        if t >= 6:
            for sx in (-1, 1):
                m.crystals((sx * 1.35, -1.25, 0.3), count=2, size=0.18, seed=int(4 + sx))
        z0 = 0.3
        R, squash, cy = 1.45, 0.55, -0.1
        # the reagent column at the heart
        m.cyl(0.22, 0.08, (0, cy, z0 + 0.04), p["dark_steel"], vertices=32)
        m.cyl(0.14, 0.5, (0, cy, z0 + 0.3), p["window"], vertices=32)
        m.cyl(0.1, 0.48, (0, cy, z0 + 0.3), kit.emitter("lab_reagent", (0.35, 0.7, 1.0), 0.6), vertices=24)
        m.cyl(0.2, 0.06, (0, cy, z0 + 0.58), p["paint"], vertices=32)
        # the geodesic dome: blue glass in a triangulated frame (an icosphere's upper half)
        import bmesh
        glass = kit.H["material"]("lab_dome_glass", (0.1, 0.25, 0.65), 0.2, 0.06, transmission=0.35)
        dome = m.sphere(R, (0, cy, z0), glass, scale=(1, 1, squash))
        strut = p["trim"] if t >= 2 else kit.H["material"]("lab_strut", (0.75, 0.62, 0.38), 0.9, 0.35)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=R)
        for e in bm.edges:
            a_, b_ = e.verts[0].co, e.verts[1].co
            if a_.z < -0.01 or b_.z < -0.01:
                continue
            k = 1.045  # just outside the glass: a chord would sink into the curved dome
            m.rod((a_.x * k, cy + a_.y * k, z0 + a_.z * squash * k), (b_.x * k, cy + b_.y * k, z0 + b_.z * squash * k),
                  0.03, strut, 6)
        for v in bm.verts:  # a node at every joint
            if v.co.z >= -0.01:
                m.sphere(0.045, (v.co.x * 1.045, cy + v.co.y * 1.045, z0 + v.co.z * squash * 1.045), strut)
        bm.free()
        # the base ring of the dome and its four feet
        m.torus(R + 0.03, 0.05, (0, cy, z0 + 0.01), p["paint"])
        if t >= 6:
            m.core((0, cy, z0 + 0.78), r=0.09, pulse=FRAMES)
        m.point("light", (0, cy, z0 + 0.6))

        # what shows through the dome while researching: one glow animation
        inside = m.anim("inside", "glow", FRAMES)
        m.anims["inside"]["through"] = (dome,)
        rotor = m.empty("rotor", inside, (0, cy, z0 + 0.02))
        rings = m.empty("rings", inside, (0, cy, z0 + 0.48))

        def pose(f):  # half a turn per loop, the rings the other way
            rotor.rotation_euler = (0, 0, math.pi * f / FRAMES)
            rings.rotation_euler = (0, 0, -math.pi * f / FRAMES)
        m.anims["inside"]["set"] = pose
        with m.under(inside):
            m.cyl(1.2, 0.01, (0, cy, z0 + 0.03), kit.emitter("lab_floor", (0.05, 0.16, 0.4), 0.3), vertices=48)
        # the vial carousel round the column (RGB RGB)
        lit = [kit.emitter(f"lab_vial_{n}", c, 0.9) for n, c in enumerate(((1, 0.08, 0.04), (0.15, 0.9, 0.03), (0.08, 0.35, 1)))]
        with m.under(rotor):
            m.torus(0.78, 0.035, (0, 0, 0.06), p["trim"] if t >= 2 else p["steel"])
            m.torus(0.32, 0.03, (0, 0, 0.06), p["frame"])
            for k in range(6):
                a = 2 * math.pi * k / 6
                c, s = math.cos(a), math.sin(a)
                m.rod((0.32 * c, 0.32 * s, 0.06), (0.78 * c, 0.78 * s, 0.06), 0.02, p["frame"], vertices=10)
                m.box((0.13, 0.13, 0.04), (0.78 * c, 0.78 * s, 0.09), p["paint"], 0.012, rotation=(0, 0, a))
                vial(m, (0.78 * c, 0.78 * s, 0.11), k, h=0.32, r=0.1, mat=lit[k % 3])
        # the armillary over the column, turning the other way
        with m.under(rings):
            for tilt in (0.55, -0.55):
                m.torus(0.36, 0.022, (0, 0, 0), p["trim"] if t >= 2 else p["steel"], rotation=(tilt, 0, 0))
            if t >= 4:
                m.torus(0.42, 0.02, (0, 0, -0.03), p["titanium"])


FAMILY = {"key": "lab", "build": build, "directions": 1, "icon_view": (0, 70)}
