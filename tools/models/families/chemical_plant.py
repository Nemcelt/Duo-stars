"""Chemical plant (3x3, 4 directions): a domed reactor vessel whose stirrer
drive turns on top, fed by the two inputs at the back; two caged glass
tanks at the front, over the two outputs, fill with the bubbling product
(tinted with the recipe colour) while it works.

Tiers: 1 steel and amber, one drive wheel; 2 bronze brackets, straps and
pipe clamps; 3 sight ports and blue lights; 4 titanium armour, fins and a
second drive wheel; 5 gold trim and violet conduits round the vessel;
6 cryonite crystals on the tank caps and a cyan core on the drive.

Also the home of the pipe helpers shared with the oil refinery.
"""

import math
import random

from mathutils import Vector

from families import kit

FRAMES = 16
NOZZLE_Z = 0.3  # height of a nozzle's axis: vanilla pipes meet it there
SIDES = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
# fluid connections from the prototype dump: tile (x, y in game, y down) and side
FLUID = [((-1, -1), "north"), ((1, -1), "north"), ((-1, 1), "south"), ((1, 1), "south")]


def nozzle(m, tile, side, reach=0.5):
    """A flanged pipe stub at a fluid connection, reaching the building edge;
    returns its inner end (model space)."""
    p = m.p
    x, y = tile[0], -tile[1]
    dx, dy = SIDES[side]
    edge = Vector((x + dx * reach, y + dy * reach, NOZZLE_Z))
    inner = Vector((x, y, NOZZLE_Z))
    axis = "y" if dy else "x"
    m.cyl(0.13, (edge - inner).length, tuple((edge + inner) / 2), p["pipe"], axis=axis, vertices=24)
    m.cyl(0.19, 0.06, tuple(edge - Vector((dx, dy, 0)) * 0.04), p["dark_steel"], axis=axis, vertices=24)
    for k in range(6):  # flange bolts
        a = 2 * math.pi * k / 6
        o = Vector((math.cos(a) * 0.155 * abs(dy), math.cos(a) * 0.155 * abs(dx), math.sin(a) * 0.155))
        m.sphere(0.018, tuple(edge - Vector((dx, dy, 0)) * 0.075 + o), p["steel"])
    if m.tier >= 2:  # bronze clamp
        m.cyl(0.145, 0.05, tuple(edge - Vector((dx, dy, 0)) * 0.22), p["trim"], axis=axis, vertices=24)
    return inner


def build(m):
    """Signature A - Duo (tmp/PLAN-redesign.md), from the base game's silhouette:
    two big round domed tanks side by side in the tier paint, a lot of
    piping, the chimney at the centre, the four pipe stubs. The plant turns
    four ways, so any side can be the back: every point keeps (its distance
    from the centre along an axis) + (its height) within the box's half depth,
    hence the steep domes and the central chimney. The Duo pair rings the
    tanks; their sight glasses show the product (liquid)."""
    from families.duo import DUO_AMBER, DUO_BLUE
    from families.research import paint
    p, t = m.p, m.tier
    m.plinth(2.62, 2.62, h=0.1)
    m.box((2.5, 2.5, 0.04), (0, 0, 0.12), p["frame"], 0.01)
    ins = [nozzle(m, tile, side) for tile, side in FLUID if side == "north"]
    outs = [nozzle(m, tile, side) for tile, side in FLUID if side == "south"]
    # the big round vessel at the centre: a squat dome in the tier paint
    R, Z1 = 0.72, 0.34
    m.cyl(R + 0.04, 0.06, (0, 0, 0.17), p["dark_steel"], vertices=56)
    m.cyl(R, Z1 - 0.14, (0, 0, 0.14 + (Z1 - 0.14) / 2), p["paint"], vertices=56)
    m.sphere(R, (0, 0, Z1), p["paint"], scale=(1, 1, 0.62))
    m.torus(R + 0.005, 0.025, (0, 0, Z1), p["gold"] if t >= 5 else p["dark_steel"])
    for k, color in enumerate((paint("duo_amber", DUO_AMBER), paint("duo_blue", DUO_BLUE))):  # the Duo pair
        m.cyl(R + 0.01, 0.03, (0, 0, 0.21 + k * 0.045), color, vertices=56)
    for a in range(8):  # rivet seams on the dome
        ang = 2 * math.pi * a / 8
        m.rod((R * 0.98 * math.cos(ang), R * 0.98 * math.sin(ang), Z1 + 0.02),
              (0.25 * math.cos(ang), 0.25 * math.sin(ang), Z1 + 0.42), 0.012, p["paint_dark"], 6)
    if t >= 2:
        m.cyl(R + 0.015, 0.035, (0, 0, Z1 - 0.06), p["bronze"], vertices=56)
    if t >= 4:
        m.sphere(R * 0.7, (0, 0, Z1 + 0.04), p["titanium"], scale=(1, 1, 0.55))
    # four small round pots at the corners, low (any side can be the back)
    pots = [(-0.95, -0.95), (0.95, -0.95), (-0.95, 0.95), (0.95, 0.95)]
    for x, y in pots:
        m.cyl(0.22, 0.16, (x, y, 0.2), p["frame"], vertices=28)
        m.sphere(0.22, (x, y, 0.28), p["steel"], scale=(1, 1, 0.45))
        m.cyl(0.05, 0.05, (x, y, 0.38), p["dark_steel"], vertices=12)
    # the chimney rising from the vessel's top
    m.cyl(0.12, 0.06, (0, 0, Z1 + 0.44), p["dark_steel"], vertices=24)
    m.cyl(0.075, 0.5, (0, 0, Z1 + 0.7), p["pipe"], vertices=20)
    m.cyl(0.095, 0.05, (0, 0, Z1 + 0.96), p["dark_steel"], vertices=20)
    if t >= 3:
        m.sphere(0.035, (0.0, -0.09, Z1 + 0.82), p["light"])
    if t >= 6:
        m.core((0, 0, Z1 + 1.06), r=0.06)
    # piping: arched pipes from the inputs over the pots into the vessel, the vessel down to the outputs
    for i in ins:
        sx = 1 if i.x > 0 else -1
        m.pipe_path([(i.x, i.y, 0.3), (i.x, 0.95, 0.42), (sx * 0.62, 0.62, 0.5), (sx * 0.45, 0.35, Z1 + 0.2)], 0.055,
                    p["pipe"])
    for o in outs:
        sx = 1 if o.x > 0 else -1
        m.pipe_path([(sx * 0.5, -0.4, Z1 + 0.05), (sx * 0.75, -0.75, 0.42), (o.x, -0.95, 0.42), (o.x, o.y, 0.3)], 0.055,
                    p["pipe"])
    for x, y in pots:  # the pots feed the vessel
        m.pipe_path([(x * 0.8, y * 0.8, 0.3), (x * 0.62, y * 0.62, 0.26)], 0.04, p["pipe"])
    # more pipework, as busy as the original: a ring main round the vessel, risers with valves
    valve = kit.H["material"]("chem_valve", (0.6, 0.08, 0.05), 0.2, 0.4)
    m.torus(R + 0.14, 0.045, (0, 0, 0.3), p["pipe"])
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        x, y = (R + 0.14) * math.cos(a), (R + 0.14) * math.sin(a)
        m.pipe_path([(x, y, 0.3), (x * 0.9, y * 0.9, 0.5), (x * 0.72, y * 0.72, Z1 + 0.12)], 0.04, p["pipe"])
        m.torus(0.06, 0.014, (x * 0.95, y * 0.95, 0.42), valve, rotation=(math.pi / 2, 0, a + math.pi / 2))
    for sx in (-1, 1):  # two vertical stacks beside the chimney
        m.cyl(0.05, 0.38, (sx * 0.22, 0.0, Z1 + 0.5), p["pipe"], vertices=14)
        m.cyl(0.065, 0.04, (sx * 0.22, 0.0, Z1 + 0.7), p["dark_steel"], vertices=14)
    for sx in (-1, 1):  # light strips on the footing edges
        m.box((0.03, 2.2, 0.025), (sx * 1.25, 0, 0.13), p["light"], 0.004)
    if t >= 5:
        m.conduits([[(-0.95, 0.95, 0.4), (-0.5, 0.5, Z1 + 0.25), (0, 0, Z1 + 0.42)],
                    [(0.95, -0.95, 0.4), (0.5, -0.5, Z1 + 0.25), (0, 0, Z1 + 0.42)]], r=0.022)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 0.62, -1.05, 0.12), count=2, size=0.15, seed=int(9 + sx))
    m.point("light", (0, 0, Z1 + 0.8))
    tanks = [(-0.95, -0.95), (0.95, -0.95)]
    R = 0.22

    # working: the product rises in the tanks' sight glasses (recipe tint)
    TR = R + 0.012
    m.anim("liquid", "color", FRAMES)
    liquid = H_material(m, "chem_liquid", (0.62, 0.62, 0.6))
    for f, g in enumerate(m.frame_groups("liquid")):
        with m.under(g):
            for x, y in tanks:
                level = 0.04 + 0.08 * (0.5 + 0.5 * math.sin(2 * math.pi * f / FRAMES + x))
                m.cyl(TR, level, (x, y, 0.14 + level / 2), liquid, vertices=40)  # the pots' sight band


def H_material(m, name, color):
    """A pale glossy liquid: the recipe tint colours it in game."""
    return kit.H["material"](name, color, 0.0, 0.18, emit=(color, 0.05))


FAMILY = {"key": "chemical-plant", "build": build, "directions": 4, "icon_view": (0, 70)}
