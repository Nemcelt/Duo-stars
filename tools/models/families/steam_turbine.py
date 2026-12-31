"""Steam turbine (3x5, vertical and horizontal), after the base game's: a great
fan in an upright drum at the north end, then the stepped nose of the turbine
lying to the south, with an open slot where its blades are seen turning. Two
stacks stand beside the slot: the steam leaves by them, and by nothing else.
Look A of tmp/maquette-chaleur.html, chosen by the owner (2026-12-31).

Tiers: 1 steel and amber; 2 bronze rim, hub and bolts; 3 blue lamps at the
nose; 4 titanium fins on the casing; 5 gold collars on the stacks and violet
conduits along the casing; 6 cryonite crystals on the skid and a cyan core on
the nose.

Sheets per direction: body (colour, the still parts), lights (glow of the lamps
and stripes), shadow, fans (colour: the fan and the blades, turning by one
blade over the loop). Points: vent-1 and vent-2, the mouths of the stacks.
"""

import math

from families import boiler as parts
from families import kit, shapes

FRAMES = 8
AXIS_Z = 0.8
FAN, FAN_R, FAN_TOP, FAN_BLADES = (0, 0.98), 1.2, 0.98, 18
ROTOR_BLADES = 26
CASING_Y = -0.12
# (radius, distance to the start of the casing, length, material), southwards
STEPS = [(0.76, 0.0, 0.42, "frame"), (0.70, 0.62, 0.36, "paint"), (0.56, 0.98, 0.34, "frame"), (0.42, 1.32, 0.3, "paint")]


def blade():
    return kit.H["material"]("st_blade", (0.24, 0.27, 0.31), 0.45, 0.6, noise=0.2)


def spinning(m, name, location, axis, step):
    """A group turning by `step` radians around `axis` (0 x, 1 y, 2 z) over the loop."""
    group = m.empty(name, location=location)
    m.spins.append((group, axis, step))
    return group


def pose(m, f):
    for group, axis, step in m.spins:
        angles = [0, 0, 0]
        angles[axis] = step * f / FRAMES
        group.rotation_euler = angles


def fan_drum(m):
    """The upright drum, open on top under a wide rolled rim, and its fan."""
    p, (x, y), r, h = m.p, FAN, FAN_R, FAN_TOP
    ring = [(math.cos(2 * math.pi * k / 20), math.sin(2 * math.pi * k / 20), 2 * math.pi * k / 20) for k in range(20)]
    m.lathe([(r - 0.1, 0.08), (r - 0.08, 0.14), (r - 0.08, h - 0.3)], (x, y, 0), p["frame"], n=64)
    for c, s, a in ring:
        m.box((0.05, 0.035, h - 0.42), (x + (r - 0.075) * c, y + (r - 0.075) * s, 0.1 + (h - 0.3) / 2),
              p["dark_steel"], 0.006, rotation=(0, 0, a))
        m.sphere(0.022, (x + r * c, y + r * s, h - 0.06), p["dark_steel"])
    m.lathe([(r - 0.08, h - 0.32), (r - 0.02, h - 0.24), (r, h - 0.08), (r, h - 0.02), (r - 0.04, h),
             (r - 0.12, h - 0.02), (r - 0.17, h - 0.1), (r - 0.19, h - 0.4)], (x, y, 0), p["paint"], n=64)
    m.torus(r - 0.045, 0.022, (x, y, h), p["trim"])
    m.cyl(r - 0.16, 0.02, (x, y, h - 0.36), shapes.soot(), vertices=56)
    reach = r - 0.21
    with m.under(spinning(m, "fan", (x, y, h - 0.17), 2, -2 * math.pi / FAN_BLADES)):
        for k in range(FAN_BLADES):
            a = 2 * math.pi * k / FAN_BLADES
            m.box((reach * 0.78, 2.6 * reach / FAN_BLADES, 0.018),
                  (math.cos(a) * reach * 0.58, math.sin(a) * reach * 0.58, 0), blade(), 0.006, rotation=(0.55, 0, a))
        m.cyl(reach * 0.24, 0.16, (0, 0, 0.02), p["dark_steel"], vertices=32)
        m.sphere(reach * 0.19, (0, 0, 0.1), p["trim"] if m.tier >= 2 else p["paint"], scale=(1, 1, 0.5))


def casing(m):
    """The stepped nose; the slot after its first step shows the turning blades."""
    p = m.p
    for r, start, length, name in STEPS:
        y = CASING_Y - start
        shapes.turned(m, "y", -1, [(r - 0.03, 0), (r, 0.03), (r, length - 0.05), (r - 0.05, length)],
                      (0, y, AXIS_Z), p[name])
        m.cyl(r + 0.035, 0.07, (0, y - 0.05, AXIS_Z), p["dark_steel"], axis="y", vertices=56, bevel=0.01)
        shapes.ring_bolts(m, "y", r + 0.03, y - 0.05, (0, AXIS_Z), 16, p["trim"])
        if m.tier >= 4 and name == "frame":
            for k in range(3):
                m.cyl(r + 0.03, 0.022, (0, y - 0.15 - 0.07 * k, AXIS_Z), p["titanium"], axis="y", vertices=56, bevel=0.005)
    r, start, length, _ = STEPS[0]
    y = CASING_Y - start - length - 0.1
    m.cyl(r - 0.24, 0.24, (0, y, AXIS_Z), shapes.soot(), axis="y", vertices=48)
    r1, r0 = r - 0.02, r - 0.26
    with m.under(spinning(m, "rotor", (0, y, AXIS_Z), 1, 2 * 2 * math.pi / ROTOR_BLADES)):
        for k in range(ROTOR_BLADES):
            a = 2 * math.pi * k / ROTOR_BLADES
            m.box((r1 - r0, 0.17, 0.03), ((r0 + r1) / 2 * math.cos(a), 0, (r0 + r1) / 2 * math.sin(a)),
                  blade() if k % 2 else p["steel"], 0.004, rotation=(0.6, -a, 0))


def stack(m, sx, y=-0.42, top=1.02, r=0.14):
    """An exhaust: a short stack with a flared, blackened mouth. The steam leaves here."""
    p, x = m.p, sx * 1.12
    m.cyl(r + 0.05, 0.1, (x, y, 0.14), p["dark_steel"], vertices=30)
    m.cyl(r, top - 0.1, (x, y, (top + 0.1) / 2), shapes.iron(), vertices=30)
    m.cyl(r + 0.025, 0.09, (x, y, 0.1 + (top - 0.1) * 0.6), p["gold"] if m.tier >= 5 else p["paint"], vertices=30)
    m.lathe([(r, 0), (r + 0.05, 0.1), (r + 0.06, 0.14), (r + 0.02, 0.15), (r - 0.02, 0.06)], (x, y, top - 0.02),
            p["steel"], n=30)
    m.cyl(r - 0.015, 0.01, (x, y, top + 0.06), p["black"], vertices=30, bevel=0)
    m.pipe_path([(x, y, 0.3), (sx * 0.7, y, 0.42)], 0.1, shapes.iron())
    m.point("vent-1" if sx < 0 else "vent-2", (x, y, top + 0.12))


def build(m):
    p, t = m.p, m.tier
    m.spins = []
    # the skid
    m.box((1.9, 4.3, 0.05), (0, 0, 0.03), shapes.soot(), 0.01)
    for sx in (-1, 1):
        m.box((0.16, 4.4, 0.12), (sx * 0.93, 0, 0.06), p["dark_steel"], 0.02)
    for y in (-2.05, 0, 2.05):
        m.box((2.1, 0.18, 0.12), (0, y, 0.06), p["dark_steel"], 0.02)
    m.box((1.3, 0.5, 0.6), (0, -0.05, 0.4), p["dark_steel"], 0.05)
    fan_drum(m)
    casing(m)
    # steam pipes: into the nose at the south, under the drum at the north
    m.pipe_path([(0, -1.7, AXIS_Z - 0.1), (0, -2.06, 0.3), (0, -2.2, 0.3)], 0.2, shapes.iron())
    shapes.pipe_end(m, (0, -2.1), (0, -2.5))
    shapes.pipe_end(m, (0, 1.9), (0, 2.5))
    for sx in (-1, 1):
        stack(m, sx)
        shapes.hose(m, [(sx * 0.62, -0.62, 1.12), (sx * 0.86, -0.75, 0.9), (sx * 1.0, -0.98, 0.55),
                        (sx * 0.82, -1.18, 0.35), (sx * 0.5, -1.2, 0.5)], 0.075, p["copper"])
    # control box and oil tank beside the nose
    m.box((0.3, 0.62, 0.36), (1.06, -1.5, 0.26), p["frame"], 0.04)
    m.box((0.24, 0.5, 0.02), (1.06, -1.5, 0.45), p["paint"], 0.01)
    shapes.stripes(m, (1.06, -1.5, 0.47), 0.36, "y")
    m.cyl(0.17, 0.6, (-1.04, -1.5, 0.3), p["frame"], axis="y", vertices=28)
    m.cyl(0.18, 0.08, (-1.04, -1.5, 0.3), p["paint"], axis="y", vertices=28)
    m.status_lights([(1.06, -1.82, 0.3), (-1.04, -1.81, 0.3)], 0.04)
    for sx in (-1, 1):
        m.conduits([[(sx * 0.42, -0.78, 1.36), (sx * 0.42, -1.08, 1.34), (sx * 0.34, -1.14, 1.26),
                     (sx * 0.34, -1.4, 1.24), (sx * 0.26, -1.48, 1.13), (sx * 0.26, -1.7, 1.12)]], r=0.024)
    if t >= 6:
        m.core((0, -1.6, AXIS_Z + 0.47), r=0.09)
        m.crystals((1.12, -0.95, 0.08), 3, 0.28, 31)
        m.crystals((-1.12, -0.95, 0.08), 3, 0.28, 32)


def render(stage, m):
    stage.still = True
    moving = [o for group, _, _ in m.spins for o in parts.objects(group)]
    static = [o for o in stage.meshes() if o not in set(moving)]

    def of(index):
        d = parts.DIRECTIONS[index]
        out = [{"name": f"body-{d}", "passes": ["color"], "visible": lambda v: static},
               {"name": f"lights-{d}", "passes": ["glow"], "visible": lambda v: static, "holdout": lambda v: moving},
               {"name": f"shadow-{d}", "passes": ["shadow"], "visible": lambda v: static + moving},
               {"name": f"fans-{d}", "views": list(range(FRAMES)), "passes": ["color"], "visible": lambda f: moving,
                "holdout": lambda f: static}]

        def turned(f):
            parts.turn(stage, index)
            pose(m, f or 0)
        for part in out:
            part["pose"] = turned
        return out
    meta = parts.render_parts(stage, [part for index in (0, 1) for part in of(index)])
    meta["points"] = {}
    for index in (0, 1):
        parts.turn(stage, index)
        meta["points"][parts.DIRECTIONS[index]] = {n: parts.screen(stage, tuple(v)) for n, v in m.points.items()}
    parts.turn(stage, 0)
    return meta


def preview(d):
    return [(f"shadow-{d}", "shadow", 0, "shadow"), (f"body-{d}", "color", 0, "normal"),
            (f"fans-{d}", "color", 0, "normal"), (f"lights-{d}", "glow", 0, "add")]


FAMILY = {"key": "steam-turbine", "build": build, "render": render, "icon_view": (-30, 45), "preview": preview,
          "preview_directions": ("north", "east")}
