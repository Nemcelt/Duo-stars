"""Railgun turret (3x5, Aquilo; a single, tier 1), after the base
game's: a long armoured hull like an open boat, built in 8 directions, with
high plated walls, a ploughed prow and the cryo gear at its stern, and a gun
that turns a little each way in it: a big painted breech with blue charge
windows along its flanks and ribbed coils behind, and a long square barrel
split by the glowing charge channel, ending in a heavy muzzle (the prototype's special
effect reveals it while the gun charges).

Parts (FAMILY["render"]), directions as in the prototype:
  base, base-shade      8 frames, one per base direction (0 = north, clockwise)
  head-<b>, -shade      19 frames each: the gun from -0.1 to +0.1 turn around base direction b
  rest, rest-shade      8 frames: the gun at rest in its cradle (folded, preparing, folding)
  led                   8 x 5 frames: the ammo indicator (0 to 4 bars), base direction-major
frames.json "centers": the charge effect centre per base direction.
"""

import math

import bpy
from mathutils import Vector

from families import gun_turret as turret
from families import kit
from families import radar as frames

BASES = 8
AIM = 19  # head directions per base direction
RANGE = 0.2  # turns, centred on the base direction
PIVOT = 0.44
REST_DROP = 0.1
LED_BARS = 4
NAMES = ("north", "north_east", "east", "south_east", "south", "south_west", "west", "north_west")
CRYO = (0.4, 0.82, 1.0)


def mat(name, *args, **kw):
    return kit.H["material"](name, *args, **kw)


def materials(m):
    return {
        "frost": mat("fam_frost", (0.82, 0.86, 0.9), 0.0, 0.65, noise=0.3),
        "coolant": mat("fam_coolant", (0.12, 0.25, 0.32), 0.2, 0.3, glow=CRYO, cold=(0.3, 0.55, 0.7)),
        "charge": mat("fam_rail_charge", (0.1, 0.16, 0.22), 0.5, 0.2, glow=(0.7, 0.9, 1.0), cold=(0.18, 0.26, 0.34)),
        "rail": mat("fam_rail", (0.7, 0.72, 0.76), 1.0, 0.25, noise=0.1),
    }


# ---------------------------------------------------------------- the cradle

def rail_base(m):
    """The hull: x half width 1.38 (its long sides turn to the back facing east or west), so its walls stay low."""
    p = m.p
    q = materials(m)
    m.box((2.6, 4.3, 0.1), (0, 0, 0.05), p["dark_steel"], 0.04)
    m.box((2.2, 4.0, 0.16), (0, 0, 0.16), p["frame"], 0.04)
    m.box((1.44, 3.3, 0.03), (0, 0.1, 0.255), p["black"], 0.0)  # the dark hold
    for k in range(9):  # ribs and cables in the hold
        m.box((1.4, 0.06, 0.04), (0, -1.4 + k * 0.36, 0.27), p["dark_steel"], 0.008)
    for x in (-0.3, 0.1, 0.34):
        m.pipe_path([(x, -1.3, 0.3), (x * 0.6, -0.2, 0.31), (x * 1.2, 1.2, 0.3)], 0.03, p["copper"])
    # the walls: overlapping plates leaning in, a painted rail along the top
    for sx in (-1, 1):
        for k in range(6):
            y = -1.55 + k * 0.62
            m.box((0.24, 0.58, 0.48), (sx * 1.02, y, 0.34), p["frame"] if k % 2 else p["paint_dark"], 0.05,
                  rotation=(0, -sx * 0.3, 0))
            m.box((0.1, 0.5, 0.14), (sx * 1.2, y, 0.16), p["dark_steel"], 0.02)
            m.sphere(0.032, (sx * 1.12, y - 0.2, 0.42), p["steel"])
        m.box((0.14, 3.5, 0.07), (sx * 0.92, 0.0, 0.6), p["paint"], 0.02)
        m.pipe_path([(sx * 0.78, -1.5, 0.5), (sx * 0.78, 1.4, 0.5)], 0.045, q["coolant"])
    # the ploughed prow: fluted plates sloping down in front
    for k in range(7):
        x = -0.84 + 0.28 * k
        m.box((0.24, 0.12, 0.5), (x, 1.98, 0.26), p["frame"] if k % 2 else p["steel"], 0.03, rotation=(0.6, 0, 0))
    m.box((1.9, 0.14, 0.1), (0, 1.78, 0.5), p["paint"], 0.03)
    m.box((1.7, 0.05, 0.06), (0, 2.13, 0.1), p["hazard"], 0.01)
    # the stern: frosted cryo flasks lying across, a painted engine block
    m.box((1.7, 0.34, 0.4), (0, -1.86, 0.32), p["paint_dark"], 0.05)
    for sx in (-1, 1):
        m.cyl(0.2, 0.62, (sx * 0.5, -1.62, 0.5), q["frost"], axis="x", vertices=32)
        for d in (-0.26, 0.0, 0.26):
            m.cyl(0.215, 0.05, (sx * 0.5 + d, -1.62, 0.5), p["frame"], axis="x", vertices=32)
        m.pipe_path([(sx * 0.2, -1.5, 0.62), (sx * 0.2, -1.1, 0.5), (sx * 0.34, -0.72, 0.4)], 0.05, q["coolant"])
        m.box((0.3, 0.03, 0.16), (sx * 0.5, -2.04, 0.32), p["window"], 0.01)
    # the turret ring
    m.cyl(0.7, 0.1, (0, 0, 0.32), p["dark_steel"], vertices=56)
    m.cyl(0.62, 0.06, (0, 0, PIVOT - 0.04), p["frame"], vertices=56)
    m.torus(0.7, 0.025, (0, 0, 0.38), p["steel"])
    # lamps on the prow, the ammo indicator housing on the right wall
    m.status_lights([(sx * 0.86, 1.86, 0.5) for sx in (-1, 1)], r=0.035)
    m.box((0.12, 0.42, 0.14), (1.2, -1.05, 0.44), p["dark_steel"], 0.015)


# ---------------------------------------------------------------- the gun

def rail_head(m, head):
    p = m.p
    q = materials(m)
    z = 0.32
    with m.under(head):
        m.cyl(0.58, 0.08, (0, 0, 0.03), p["dark_steel"], vertices=48)  # turntable
        # ribbed coils at the back of the breech
        m.box((0.6, 0.3, 0.42), (0, -1.06, z - 0.02), p["dark_steel"], 0.06)
        for k in range(4):
            m.box((0.74, 0.08, 0.5), (0, -0.95 + 0.14 * k, z - 0.02), p["frame"], 0.05)
            m.box((0.66, 0.045, 0.44), (0, -0.88 + 0.14 * k, z), q["coolant"], 0.04)
        # the painted breech: a big block, a raised turtleback, blue windows on its flanks
        m.box((0.78, 0.9, 0.5), (0, 0.02, z), p["paint"], 0.09)
        m.box((0.46, 0.62, 0.12), (0, -0.04, z + 0.27), p["paint"], 0.05, taper=0.8)
        m.box((0.82, 0.08, 0.54), (0, 0.44, z), p["frame"], 0.03)
        for sx in (-1, 1):
            m.box((0.03, 0.62, 0.14), (sx * 0.39, 0.0, z + 0.06), q["charge"], 0.01)
            for k in range(4):
                m.box((0.05, 0.05, 0.2), (sx * 0.39, -0.24 + 0.16 * k, z + 0.06), p["dark_steel"], 0.01)
            m.box((0.05, 0.5, 0.03), (sx * 0.24, -0.02, z + 0.27), q["charge"], 0.008)
            # curved coolant arms from the coils round the breech to the barrel
            m.pipe_path([(sx * 0.36, -0.7, 0.14), (sx * 0.52, -0.2, 0.12), (sx * 0.52, 0.3, 0.14), (sx * 0.3, 0.62, 0.2)],
                        0.055, p["steel"])
        # the barrel: two square rails either side of the channel, painted sleeve, clamps
        y0, y1 = 0.45, 2.08
        L, c = y1 - y0, (y0 + y1) / 2
        m.box((0.46, L, 0.1), (0, c, z - 0.17), p["dark_steel"], 0.02)
        for sx in (-1, 1):
            m.box((0.18, L, 0.32), (sx * 0.14, c, z), q["rail"], 0.03)
            for k in range(6):  # side windows, blue
                m.box((0.02, 0.08, 0.1), (sx * 0.235, y0 + 0.72 + k * 0.13, z), q["charge"], 0.005)
        m.box((0.09, L - 0.04, 0.08), (0, c, z + 0.1), q["charge"], 0.01)
        for sx in (-1, 1):
            m.box((0.2, 0.56, 0.36), (sx * 0.17, y0 + 0.3, z), p["paint"], 0.05)
        for y in (y0 + 0.62, y0 + 1.46):
            m.box((0.52, 0.08, 0.38), (0, y, z - 0.01), p["frame"], 0.03)
        # the muzzle: a heavy block, hooked guards, lit inside
        m.box((0.56, 0.24, 0.42), (0, y1 + 0.02, z), p["dark_steel"], 0.05)
        m.box((0.13, 0.02, 0.2), (0, y1 + 0.145, z), q["charge"], 0.005)
        for sx in (-1, 1):
            m.pipe_path([(sx * 0.27, y1 - 0.24, z - 0.12), (sx * 0.4, y1 - 0.18, z - 0.12), (sx * 0.4, y1 + 0.1, z - 0.12)], 0.04,
                        p["steel"])
        # periscope and lamps on the breech
        m.cyl(0.07, 0.16, (-0.28, -0.3, z + 0.3), p["dark_steel"], vertices=18)
        m.cyl(0.045, 0.03, (-0.28, -0.22, z + 0.33), p["glass"], axis="y", vertices=16)
        m.status_lights([(sx * 0.3, 0.49, z + 0.14) for sx in (-1, 1)], r=0.028)


def build(m):
    base, head = turret.turret_groups(m, pivot=PIVOT, sink=REST_DROP)
    with m.under(base):
        rail_base(m)
    rail_head(m, head)
    # the ammo indicator: frame f lights f bars (a glow-only animation)
    m.anim("led", "glow", LED_BARS + 1).parent = base
    led = kit.emitter("fam_rail_led", CRYO, 1.6)
    m.led = m.frame_groups("led")
    for f, group in enumerate(m.led):
        with m.under(group):
            for k in range(f):
                m.box((0.02, 0.06, 0.05), (1.265, -1.17 + 0.08 * k, 0.44), led, 0.005)
    m.turret["head"].rotation_euler = (0, 0, -2 * math.pi * 0.375)  # icon: aims to the front right
    base.rotation_euler = (0, 0, -2 * math.pi * 0.375)


def render(stage, m):
    base, head = m.turret["base"], m.turret["head"]
    led_groups = m.led
    led_meshes = set(o for g in led_groups for o in kit.descendants(g))
    base_meshes = [o for o in kit.descendants(base) if o not in led_meshes]
    head_meshes = kit.descendants(head)
    samples = turret.HEAD_SAMPLES
    count = 2 if frames.FEW else BASES

    def orientation(b, i):
        return b / BASES + RANGE * (i / (AIM - 1) - 0.5)

    def pose(b, o, drop=0.0):
        base.rotation_euler = (0, 0, -2 * math.pi * b / BASES)
        head.rotation_euler = (0, 0, -2 * math.pi * o)
        head.location = (0, 0, PIVOT - drop)

    parts = {}
    stage.fit_turn = base  # the base turns, not the root: the box turns with it
    bases = [b * (BASES // count) for b in range(count)]
    still = lambda k: pose(bases[k], bases[k] / BASES)
    parts["base"] = frames.render_frames(stage, "base", count, still, lambda k: base_meshes, line=4)
    parts["base-shade"] = frames.render_frames(stage, "base-shade", count, still, lambda k: base_meshes, ("shadow",),
                                               line=4)
    aims = 3 if frames.FEW else AIM
    for b in bases:
        index = [round(i * (AIM - 1) / (aims - 1)) for i in range(aims)]
        aim = lambda k, b=b: pose(b, orientation(b, index[k]))
        parts[f"head-{b}"] = frames.render_frames(stage, f"head-{b}", aims, aim, lambda k: head_meshes,
                                                  holdout=base_meshes, line=7, samples=samples)
        parts[f"head-{b}-shade"] = frames.render_frames(stage, f"head-{b}-shade", aims, aim, lambda k: head_meshes,
                                                        ("shadow",), line=7, samples=samples)
    rest = lambda k: pose(bases[k], bases[k] / BASES, REST_DROP)
    parts["rest"] = frames.render_frames(stage, "rest", count, rest, lambda k: head_meshes, holdout=base_meshes,
                                         line=4, samples=samples)
    parts["rest-shade"] = frames.render_frames(stage, "rest-shade", count, rest, lambda k: head_meshes, ("shadow",),
                                               line=4, samples=samples)
    n = LED_BARS + 1
    parts["led"] = frames.render_frames(stage, "led", count * n, lambda k: pose(bases[k // n], 0),
                                        lambda k: kit.descendants(led_groups[k % n]), ("glow",),
                                        holdout=base_meshes, line=n, margin=kit.GLOW_MARGIN)
    # the charge effect circle: on the rails, a third of the way out, per base direction
    centers = {}
    for b in bases:
        pose(b, b / BASES)
        bpy.context.view_layer.update()
        x, y = kit.screen_point(head.matrix_world @ Vector((0, 1.1, 0.32)))
        centers[NAMES[b]] = [round(x, 3), round(y, 3)]
    pose(0, 0)
    return {"parts": parts, "bases": bases, "aim": aims, "centers": centers}


FAMILY = {"key": "railgun-turret", "build": build, "render": render, "tiers": [1], "icon_view": (0, 45)}
