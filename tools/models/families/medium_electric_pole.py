"""Medium electric pole (1x1): a steel mast on a concrete footing with a
painted sleeve, a crossarm carrying the red and green insulators and the
copper insulator on top. Also the shared pole render (big_electric_pole.py,
substation.py and small_electric_pole.py import `render_pole` and the
insulator helpers).

A pole is drawn in 4 orientations (vanilla `direction_count` 4): the head
(m.head: crossarm and insulators) turns by 45 degrees per frame, the red
insulator going from east (frame 0) clockwise to south (frame 2); the mast
and footing stay put. frames.json has the parts "body" (colour, and glow from
tier 3) and "shadow", and "connection_points": per frame, the screen points
of the wire ends (copper, red, green) and of their shadows, computed from the
model with the same sun as the shadow render.

Tiers: 1 steel and amber; 2 bronze straps and brackets; 3 blue aviation lamp
and status lamp; 4 titanium armour and a finned junction box; 5 gold trims and
a violet conduit up the mast; 6 cryonite crystals and a cyan core under the
copper insulator.
"""

import math

import bpy
from mathutils import Vector

from families import kit


def ceramic(m):
    material = kit.H["material"]
    if m.tier >= 6:
        return m.p["crystal"]
    return material("pole_ceramic", (0.86, 0.84, 0.78), 0.0, 0.18)


def band(m, colour):
    material = kit.H["material"]
    if colour == "red":
        return material("pole_red", (0.75, 0.08, 0.06), 0.2, 0.4)
    return material("pole_green", (0.10, 0.62, 0.16), 0.2, 0.4)


def insulator(m, x, y, z, discs=3, r=0.045, colour=None):
    """An insulator standing at (x, y, z); returns the wire point on its cap."""
    p = m.p
    m.cyl(0.016, 0.05, (x, y, z + 0.02), p["steel"], vertices=10)
    if colour:
        m.cyl(r * 0.8, 0.02, (x, y, z + 0.035), band(m, colour), vertices=20)
    zz = z + 0.06
    for k in range(discs):
        m.cyl(r, 0.022, (x, y, zz), ceramic(m), vertices=24)
        m.cyl(r * 0.55, 0.02, (x, y, zz + 0.02), ceramic(m), vertices=16)
        zz += 0.038
    m.cyl(r * 0.45, 0.03, (x, y, zz), p["copper"] if colour is None else p["steel"], vertices=16)
    return Vector((x, y, zz + 0.02))


def render_pole(stage, m):
    root = stage.root
    head = m.head
    every = stage.meshes()
    glowing = m.tier >= 3 or getattr(m, "glows", False)
    body = shadow = None
    for k in range(4):
        head.rotation_euler = (0, 0, -k * math.pi / 4)
        bpy.context.view_layer.update()
        body = kit.union(body, kit.extent(kit.screen_point(v) for v in kit.vertices(every)))
        shadow = kit.union(shadow, kit.extent(kit.shadow_point(v) for v in kit.vertices(every)))
    frame = kit.fit(body, kit.MARGIN)
    shadow_frame = kit.fit(shadow, kit.MARGIN + 10)
    points = []
    for k in range(4):
        head.rotation_euler = (0, 0, -k * math.pi / 4)
        bpy.context.view_layer.update()
        wire, shade = {}, {}
        for name, local in m.wires.items():
            world = (head if name != "copper" else root).matrix_world @ local
            wire[name] = [round(c * 64) / 64 for c in kit.screen_point(world)]
            shade[name] = [round(c * 64) / 64 for c in kit.shadow_point(world)]
        points.append({"wire": wire, "shadow": shade})
        stage.shoot(f"pole-{k}-color", frame, "color", every)
        if glowing:
            stage.shoot(f"pole-{k}-glow", frame, "glow", every)
        stage.shoot(f"pole-{k}-shadow", shadow_frame, "shadow", every)
    head.rotation_euler = (0, 0, 0)
    files = [f"pole-{k}" for k in range(4)]
    return {"parts": {
        "body": {"files": files, "frame": frame["frame"], "shift": frame["shift"], "line_length": 4,
                 "passes": ["color", "glow"] if glowing else ["color"]},
        "shadow": {"files": files, "frame": shadow_frame["frame"], "shift": shadow_frame["shift"], "line_length": 4,
                   "passes": ["shadow"]},
    }, "connection_points": points}


def build(m):
    p, t = m.p, m.tier
    # footing
    m.box((0.38, 0.38, 0.1), (0, 0, 0.05), p["concrete"], 0.02)
    m.box((0.28, 0.28, 0.03), (0, 0, 0.115), p["dark_steel"], 0.01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.02, 0.03, (sx * 0.11, sy * 0.11, 0.135), p["trim"], vertices=6)
    # mast: a steel sleeve, then a tapered tube in the tier paint
    TOP = 2.98
    m.cyl(0.11, 0.68, (0, 0, 0.47), p["frame"], vertices=28)
    m.cyl(0.12, 0.04, (0, 0, 0.82), p["trim"], vertices=28)
    m.lathe([(0.095, 0.8), (0.085, 1.8), (0.07, TOP)], (0, 0, 0), p["paint"], n=28)
    m.cyl(0.085, 0.05, (0, 0, TOP), p["dark_steel"], vertices=24)
    for k in range(7):  # climbing pegs
        sx = 1 if k % 2 == 0 else -1
        m.rod((sx * 0.07, 0, 1.0 + 0.2 * k), (sx * 0.16, 0, 1.0 + 0.2 * k), 0.013, p["steel"], vertices=8)
    # copper insulator on top (does not turn)
    copper = insulator(m, 0, 0, TOP + 0.02, discs=3, r=0.065)
    # the turning head
    head = m.empty("head")
    m.head = head
    with m.under(head):
        m.box((1.22, 0.1, 0.1), (0, 0, 2.66), p["dark_steel"], 0.02)
        m.box((0.22, 0.17, 0.18), (0, 0, 2.66), p["paint_dark"], 0.025)
        for sx in (-1, 1):
            m.rod((sx * 0.4, 0, 2.62), (0, 0, 2.28), 0.022, p["frame"], vertices=10)
            m.box((0.07, 0.12, 0.12), (sx * 0.6, 0, 2.66), p["paint"], 0.015)
        red = insulator(m, 0.47, 0, 2.71, r=0.055, colour="red")
        green = insulator(m, -0.47, 0, 2.71, r=0.055, colour="green")
        if t >= 2:
            for sx in (-1, 1):
                m.rivets((sx * 0.16, -0.052, 2.66), (sx * 0.36, -0.052, 2.66), 4, (0, -1, 0), r=0.014)
        if t >= 5:
            for sx in (-1, 1):
                m.box((0.16, 0.105, 0.02), (sx * 0.28, 0, 2.715), p["gold"], 0.005)
        if t >= 6:
            for sx in (-1, 1):
                m.crystals((sx * 0.27, 0, 2.71), count=2, size=0.13, seed=4 + sx)
    m.wires = {"copper": copper, "red": red, "green": green}

    # tier equipment
    if t >= 2:
        for z in (1.35, 2.05):
            m.cyl(0.095, 0.04, (0, 0, z), p["trim"], vertices=24)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((0.07, 0.07, 0.11), (sx * 0.16, sy * 0.16, 0.085), p["trim"], 0.01)
    if t >= 3:
        m.status_lights([(0, -0.11, 0.6)], r=0.024)
        m.sphere(0.035, (0.1, 0, TOP - 0.1), p["light"])
        m.cyl(0.014, 0.05, (0.07, 0, TOP - 0.1), p["dark_steel"], axis="x", vertices=8)
    if t >= 4:
        m.cyl(0.125, 0.4, (0, 0, 0.35), p["titanium"], vertices=28)
        m.box((0.16, 0.08, 0.22), (0, -0.14, 1.05), p["frame"], 0.015)
        for k in range(5):
            m.box((0.012, 0.04, 0.2), (-0.064 + 0.032 * k, -0.19, 1.05), p["frame"], 0.003)
    if t >= 5:
        m.cyl(0.115, 0.03, (0, 0, 0.6), p["gold"], vertices=28)
        m.cyl(0.085, 0.025, (0, 0, 2.5), p["gold"], vertices=24)
        m.conduits([[(0.115, 0, 0.2), (0.115, 0, 0.84), (0.1, 0, 0.9), (0.085, 0, 2.4)]], r=0.018)
    if t >= 6:
        for sx in (-1, 1):
            m.crystals((sx * 0.16, -0.16, 0.1), count=3, size=0.18, seed=8 + sx)
        m.core((0, 0, TOP - 0.24), r=0.1)

FAMILY = {"key": "medium-electric-pole", "build": build, "render": render_pole, "icon_view": (0, 30)}
