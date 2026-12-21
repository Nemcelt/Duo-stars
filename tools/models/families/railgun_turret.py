"""Railgun turret (3x5, Aquilo; a single, tier 1): a long armoured cradle
built in 8 directions, with frost-white insulated cryo tanks at the back
feeding glowing coolant lines to the turret ring, side capacitor banks, and
a gun that turns a little each way in its cradle: a painted breech block
with insulated capacitor jackets, and two long parallel rails held by
clamps, a charge channel glowing between them (the prototype's special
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
PIVOT = 0.6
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
    p = m.p
    q = materials(m)
    m.box((2.76, 3.96, 0.1), (0, 0, 0.05), p["dark_steel"], 0.03)
    m.box((2.5, 3.72, 0.3), (0, 0, 0.25), p["frame"], 0.05, taper=0.93)
    m.box((2.36, 3.56, 0.06), (0, 0, 0.43), p["dark_steel"], 0.02)
    for sx in (-1, 1):  # sloped armour skirts in the paint, a steel rib between
        for y0, y1 in ((-1.7, -0.15), (0.15, 1.7)):
            m.box((0.06, y1 - y0, 0.3), (sx * 1.24, (y0 + y1) / 2, 0.25), p["paint"], 0.012,
                  rotation=(0, sx * math.radians(22), 0))
        m.box((0.1, 0.22, 0.34), (sx * 1.24, 0, 0.25), p["dark_steel"], 0.015, rotation=(0, sx * math.radians(22), 0))
    # cradle walls the gun rests between
    for sx in (-1, 1):
        m.box((0.22, 2.9, 0.26), (sx * 0.86, 0.25, 0.59), p["frame"], 0.03)
        m.box((0.24, 2.4, 0.05), (sx * 0.86, 0.35, 0.73), p["paint"], 0.012)
        for y in (-0.7, 0.4, 1.4):
            m.box((0.26, 0.08, 0.3), (sx * 0.86, y, 0.6), p["dark_steel"], 0.01)
    m.box((1.5, 0.2, 0.22), (0, 1.72, 0.56), p["frame"], 0.03)  # front rest the barrel lies on
    m.box((0.5, 0.24, 0.06), (0, 1.72, 0.69), p["rubber"], 0.02)
    m.box((1.9, 0.06, 0.06), (0, -1.88, 0.38), p["hazard"], 0.01)
    m.box((1.9, 0.06, 0.06), (0, 1.88, 0.38), p["hazard"], 0.01)
    # capacitor banks outside the walls
    for sx in (-1, 1):
        for k in range(6):
            y = -0.95 + 0.42 * k
            if abs(y) < 0.3:
                continue
            m.cyl(0.085, 0.24, (sx * 1.1, y, 0.58), p["dark_steel"], vertices=16)
            m.cyl(0.07, 0.03, (sx * 1.1, y, 0.71), q["frost"], vertices=16)
    # the turret ring
    m.cyl(0.78, 0.1, (0, 0, 0.51), p["dark_steel"], vertices=56)
    m.cyl(0.66, 0.06, (0, 0, PIVOT - 0.03), p["frame"], vertices=56)
    m.torus(0.78, 0.025, (0, 0, 0.56), p["steel"])
    # Aquilo: an insulated cryo tank across the back, coolant lines to the ring
    m.cyl(0.3, 2.1, (0, -1.5, 0.78), q["frost"], axis="x", vertices=40)
    for x in (-0.95, -0.5, 0.5, 0.95):
        m.cyl(0.315, 0.06, (x, -1.5, 0.78), p["frame"], axis="x", vertices=40)
    for sx in (-1, 1):
        m.sphere(0.3, (sx * 1.05, -1.5, 0.78), q["frost"], scale=(0.35, 1, 1))
        m.box((0.16, 0.5, 0.3), (sx * 0.75, -1.5, 0.42), p["dark_steel"], 0.02)  # saddles
        m.pipe_path([(sx * 0.3, -1.25, 0.66), (sx * 0.3, -0.9, 0.6), (sx * 0.38, -0.62, 0.58)], 0.04, q["coolant"])
    m.cyl(0.07, 0.1, (0.0, -1.5, 1.1), p["frame"], vertices=16)  # vent valve
    m.cyl(0.03, 0.12, (0.0, -1.5, 1.2), q["coolant"], vertices=12)
    # frost crust on the tank and the skid
    for x, y, z, r in ((-0.6, -1.25, 0.6, 0.1), (0.3, -1.22, 0.62, 0.08), (0.7, -1.3, 0.95, 0.07)):
        m.sphere(r, (x, y, z), q["frost"], scale=(1.6, 0.6, 0.8))
    # lamps at the front corners, the ammo indicator housing at the back right
    m.status_lights([(sx * 0.86, 1.71, 0.62) for sx in (-1, 1)], r=0.03)
    m.box((0.12, 0.34, 0.16), (1.17, -1.05, 0.5), p["dark_steel"], 0.015)


# ---------------------------------------------------------------- the gun

def rail_head(m, head):
    p = m.p
    q = materials(m)
    with m.under(head):
        m.cyl(0.62, 0.08, (0, 0, 0.04), p["dark_steel"], vertices=48)  # turntable
        # the breech block in the paint
        m.box((0.88, 1.4, 0.46), (0, -0.32, 0.31), p["paint"], 0.08)
        m.box((0.92, 0.08, 0.5), (0, 0.32, 0.31), p["frame"], 0.02)
        m.box((0.9, 1.0, 0.04), (0, -0.4, 0.55), p["frame"], 0.015)
        # insulated capacitor jackets on top, coolant rings round them
        for sx in (-1, 1):
            m.cyl(0.13, 1.05, (sx * 0.22, -0.4, 0.68), q["frost"], axis="y", vertices=24)
            for y in (-0.8, -0.4, 0.0):
                m.cyl(0.14, 0.04, (sx * 0.22, y, 0.68), q["coolant"], axis="y", vertices=24)
            m.cyl(0.1, 0.04, (sx * 0.22, -0.94, 0.68), p["dark_steel"], axis="y", vertices=24)
        # counterweight and cables at the back
        m.box((0.7, 0.3, 0.36), (0, -1.12, 0.26), p["frame"], 0.04)
        for sx in (-1, 1):
            m.pipe_path([(sx * 0.3, -1.2, 0.2), (sx * 0.42, -0.9, 0.06), (sx * 0.5, -0.5, 0.05)], 0.035, p["rubber"])
        # the rails: two bars, the charge channel between, clamps along them
        z = 0.38
        y0, y1 = 0.3, 2.68
        L = y1 - y0
        m.box((0.44, L - 0.1, 0.1), (0, (y0 + y1) / 2 - 0.05, z - 0.15), p["dark_steel"], 0.02)  # spine
        for sx in (-1, 1):
            m.box((0.13, L, 0.24), (sx * 0.12, (y0 + y1) / 2, z), q["rail"], 0.02)
            m.box((0.03, L - 0.2, 0.1), (sx * 0.195, (y0 + y1) / 2, z), p["dark_steel"], 0.008)  # insulators
        m.box((0.08, L - 0.06, 0.06), (0, (y0 + y1) / 2, z + 0.06), q["charge"], 0.01)
        # a painted shroud over the rear of the rails
        m.box((0.5, 0.9, 0.3), (0, y0 + 0.4, z + 0.02), p["paint"], 0.05)
        m.box((0.52, 0.05, 0.32), (0, y0 + 0.86, z + 0.02), p["frame"], 0.01)
        for k in range(3):
            y = y0 + 1.2 + k * (L - 1.45) / 2
            m.box((0.46, 0.09, 0.34), (0, y, z), p["frame"], 0.015)
            m.box((0.2, 0.095, 0.06), (0, y, z + 0.17), p["dark_steel"], 0.01)
        # muzzle block, lit inside
        m.box((0.5, 0.18, 0.36), (0, y1 + 0.02, z), p["dark_steel"], 0.03)
        m.box((0.1, 0.02, 0.12), (0, y1 + 0.1, z), q["charge"], 0.005)
        # sensor box and lamps on the breech
        m.box((0.16, 0.22, 0.14), (0.34, 0.12, 0.62), p["dark_steel"], 0.02)
        m.cyl(0.035, 0.03, (0.34, 0.24, 0.62), p["glass"], axis="y", vertices=16)
        m.status_lights([(sx * 0.28, 0.37, 0.42) for sx in (-1, 1)], r=0.025)
        m.box((0.6, 0.05, 0.05), (0, 0.37, 0.18), p["hazard"], 0.01)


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
                m.box((0.02, 0.06, 0.05), (1.235, -1.17 + 0.08 * k, 0.5), led, 0.005)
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
        x, y = kit.screen_point(head.matrix_world @ Vector((0, 0.9, 0.38)))
        centers[NAMES[b]] = [round(x, 3), round(y, 3)]
    pose(0, 0)
    return {"parts": parts, "bases": bases, "aim": aims, "centers": centers}


FAMILY = {"key": "railgun-turret", "build": build, "render": render, "tiers": [1], "icon_view": (0, 45)}
