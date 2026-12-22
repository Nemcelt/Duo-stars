"""Splitter (2x1), after the base game's: a low machine bar across the two
belts carrying, over each belt, a spoked drive wheel under a crank plate, and
behind it a bent painted guard whose apex points where the items go; a white
chevron over each belt says it again. Under the bar, over each belt, a paddle
roller turns while items pass (the structure animation); a divider housing
stands in the middle. The belts under it are the tier's transport belt animation.

Its own render: per direction the static parts once (colour, glow) and the
moving parts (rollers, drive wheels) per frame over them, held out by the statics.
East and west are cut in two, like vanilla: the upper part is the
structure_patch, the rest the structure.

Tiers: 1 steel and amber; 2 bronze straps and rivets; 3 blue lamps and a
sight port; 4 titanium armour on the towers, fins on the beam; 5 gold trim
and glowing violet conduits along the beam; 6 cryonite crystals on the
towers and a cyan core on the divider.
"""

import math
import os

import numpy as np

from families import transport_belt as tb

KEY = "splitter"
FRAMES = 16  # a quarter turn of the 4-paddle rollers
DIRECTIONS = ("north", "east", "south", "west")
BEAM_Y, BEAM_Z0, BEAM_Z1 = -0.06, 0.17, 0.26
WHEEL = (0.27, 0.13)  # drive wheels: x, radius
SPLIT = -0.25  # east / west: screen y (tiles from the centre) above which is the patch


def build_static(m):
    """Facing north (+y); the two belts at x = -0.5 and 0.5."""
    p, t = m.p, m.tier
    y, z1 = BEAM_Y, BEAM_Z1
    # the bar across both belts, lower at its ends
    m.box((1.36, 0.26, z1 - BEAM_Z0), (0, y, (BEAM_Z0 + z1) / 2), p["frame"], 0.02)
    m.box((1.7, 0.2, 0.05), (0, y, BEAM_Z0 - 0.02), p["dark_steel"], 0.012)
    m.box((1.3, 0.02, 0.045), (0, y - 0.135, BEAM_Z0 + 0.03), p["hazard"], 0.004)
    m.rod((-0.66, y - 0.15, z1 - 0.015), (0.66, y - 0.15, z1 - 0.015), 0.018, p["silver"], vertices=12)
    # the bent guards: over each belt two painted plates meeting in an apex to the north
    for x in (-0.44, 0.44):
        for side in (-1, 1):
            tilt = -side * 0.24
            m.box((0.44, 0.05, 0.13), (x + side * 0.2, 0.155, 0.185), p["paint"], 0.012, rotation=(0, 0, tilt))
            m.box((0.44, 0.075, 0.02), (x + side * 0.2, 0.15, 0.125), p["dark_steel"], 0.005, rotation=(0, 0, tilt))
            m.sphere(0.018, (x + side * 0.34, 0.098, 0.2), p["steel"])
            m.box((0.05, 0.16, 0.04), (x + side * 0.2, 0.07, 0.15), p["dark_steel"], 0.008)
    # a white chevron painted over each belt, pointing where the items go
    a, arm_w = 0.085, 0.036
    for x in (-0.55, 0.55):
        m.box((0.24, 0.23, 0.012), (x, y, z1 + 0.004), p["dark_steel"], 0.006)
        for side in (-1, 1):
            m.box((a * math.sqrt(2) + arm_w * 0.6, arm_w, 0.01), (x + side * a / 2, y - 0.005, z1 + 0.014),
                  p["white"], 0.003, rotation=(0, 0, -side * math.radians(45)))
    # the drive wheels' dark seats
    for sx in (-1, 1):
        m.cyl(WHEEL[1] + 0.012, 0.02, (sx * WHEEL[0], y, z1), p["black"], vertices=32)
    # end feet over the outer rails, sloping out
    for sx in (-1, 1):
        x = sx * 0.76
        m.box((0.16, 0.42, 0.13), (x, y, 0.065), p["frame"], 0.02)
        m.box((0.13, 0.3, 0.06), (x - sx * 0.01, y, 0.15), p["paint"], 0.015)
        m.cyl(0.045, 0.03, (sx * 0.68, y, 0.12), p["trim"], axis="x", vertices=20)  # roller bearing
        for sy in (-1, 1):
            m.sphere(0.016, (x, y + sy * 0.17, 0.133), p["steel"])
    # divider housing between the belts, its nose against the incoming items
    m.box((0.2, 0.46, 0.2), (0, -0.05, 0.1), p["frame"], 0.02)
    m.box((0.14, 0.14, 0.18), (0, -0.29, 0.09), p["frame"], 0.02, rotation=(0, 0, math.radians(45)))
    m.box((0.13, 0.24, 0.05), (0, y, z1 + 0.01), p["paint"], 0.015)
    m.status_lights([(0, -0.35, 0.14), (-0.04, -0.33, 0.08), (0.04, -0.33, 0.08)], r=0.018)
    m.point("light", (0, -0.2, 0.4))

    if t >= 2:  # bronze edges on the guards and the feet, rivets along the bar
        for x in (-0.44, 0.44):
            for side in (-1, 1):
                m.box((0.44, 0.056, 0.02), (x + side * 0.2, 0.155, 0.245), p["trim"], 0.005, rotation=(0, 0, -side * 0.24))
        for sx in (-1, 1):
            m.box((0.17, 0.43, 0.025), (sx * 0.76, y, 0.1), p["trim"], 0.006)
        m.rivets((-0.62, y - 0.132, z1 - 0.045), (0.62, y - 0.132, z1 - 0.045), 10, (0, -1, 0), r=0.011)
    if t >= 3:  # lamps beside the chevrons
        for sx in (-1, 1):
            m.sphere(0.024, (sx * 0.41, y - 0.09, z1 + 0.012), p["light"], scale=(1, 1, 0.6))
            m.sphere(0.024, (sx * 0.1, y - 0.1, z1 + 0.012), p["light"], scale=(1, 1, 0.6))
    if t >= 4:  # titanium plates on the guards and the feet
        for x in (-0.44, 0.44):
            for side in (-1, 1):
                m.box((0.24, 0.058, 0.07), (x + side * 0.19, 0.153, 0.18), p["titanium"], 0.006, rotation=(0, 0, -side * 0.24))
        for sx in (-1, 1):
            m.box((0.1, 0.24, 0.02), (sx * 0.75, y, 0.185), p["titanium"], 0.006)
    if t >= 5:  # gold trim on the bar, glowing conduits along its face
        m.box((1.37, 0.268, 0.014), (0, y, z1 - 0.012), p["gold"], 0.004)
        m.conduits([[(-0.64, y - 0.16, BEAM_Z0 + 0.0), (-0.13, y - 0.16, BEAM_Z0 + 0.0)],
                    [(0.13, y - 0.16, BEAM_Z0 + 0.0), (0.64, y - 0.16, BEAM_Z0 + 0.0)]], r=0.014)
    if t >= 6:  # crystals on the feet, a core on the divider's nose
        for sx in (-1, 1):
            m.crystals((sx * 0.75, y - 0.1, 0.17), count=3, size=0.13, seed=11 + sx)
        m.core((0, -0.29, 0.22), r=0.045)


def build_moving(m):
    """Rollers with paddles over each belt, and the drive wheels under their crank plates."""
    p, t = m.p, m.tier
    paddles = []
    for sx in (-1, 1):
        roller = m.empty(f"roller{sx}", location=(sx * 0.4, BEAM_Y, 0.105))
        with m.under(roller):
            m.cyl(0.025, 0.54, (0, 0, 0), p["steel"], axis="x", vertices=16)
            for k in range(4):
                a = k * math.pi / 2
                c, s = math.cos(a), math.sin(a)
                m.box((0.5, 0.012, 0.06), (0, -0.042 * s, 0.042 * c), p["dark_steel"] if t < 4 else p["titanium"],
                      0.004, rotation=(a, 0, 0))
                m.box((0.5, 0.016, 0.014), (0, -0.072 * s, 0.072 * c), p["paint"], 0.003, rotation=(a, 0, 0))
        paddles.append(roller)
    wheels = []
    for sx in (-1, 1):
        wheel = m.empty(f"wheel{sx}", location=(sx * WHEEL[0], BEAM_Y, BEAM_Z1 + 0.02))
        with m.under(wheel):
            r = WHEEL[1]
            m.torus(r - 0.014, 0.014, (0, 0, 0), p["steel"])
            for k in range(12):  # spokes: the loop turns by one of them
                a = 2 * math.pi * k / 12
                m.box((0.075, 0.018, 0.014), ((r - 0.05) * math.cos(a), (r - 0.05) * math.sin(a), 0), p["silver"], 0.003,
                      rotation=(0.4, 0, a))
            m.cyl(0.05, 0.03, (0, 0, 0), p["trim"], vertices=20)
        wheels.append(wheel)
        # the crank plate over the wheel: still, so it can live with the moving parts
        c = (sx * WHEEL[0], BEAM_Y, BEAM_Z1 + 0.045)
        ang = sx * 0.8
        m.box((0.13, 0.07, 0.018), c, p["paint_dark"], 0.006, rotation=(0, 0, ang))
        for e in (-1, 1):
            m.cyl(0.036, 0.02, (c[0] + e * 0.065 * math.cos(ang), c[1] + e * 0.065 * math.sin(ang), c[2]), p["paint_dark"],
                  vertices=20)
        m.sphere(0.018, (c[0] - 0.06 * math.cos(ang), c[1] - 0.06 * math.sin(ang), c[2] + 0.012), p["trim"])
    return paddles, wheels


def build(m):
    """The icon: the splitter over its two belt tiles."""
    build_static(m)
    build_moving(m)
    for x in (-0.5, 0.5):
        tb.icon_belt(m, tb.line((x, -0.5), (0, 1)))


def pose(paddles, wheels, f):
    for roller in paddles:
        roller.rotation_euler = ((math.pi / 2) * f / FRAMES, 0, 0)  # the underside pushes the items forward
    for sx, wheel in zip((-1, 1), wheels):
        wheel.rotation_euler = (0, 0, -sx * (2 * math.pi / 12) * f / FRAMES)


def render(stage, m):
    bpy, kit = tb.bl()
    out, root = stage.out, stage.root
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)
    tb.clear(root)
    with m.under(root):
        build_static(m)
        static = set(stage.meshes())
        paddles, wheels = build_moving(m)
    moving = [o for o in stage.meshes() if o not in static]
    px = tb.PX
    parts = {}
    for index, direction in enumerate(DIRECTIONS):
        root.rotation_euler = (0, 0, -index * math.pi / 2)
        bounds = None
        for f in (0, FRAMES // 2):
            pose(paddles, wheels, f)
            b = stage.frame_of(stage.meshes())
            s = stage.shadow_frame_of(stage.meshes())
            for fr in (b, s):
                (w, h), (sx, sy) = fr["frame"], fr["shift"]
                box = [sx - w / 128, sy - h / 128, sx + w / 128, sy + h / 128]
                bounds = kit.union(bounds, box)
        frame = kit.fit(bounds, 2)
        (w, h), shift = frame["frame"], frame["shift"]
        size = (w * 2, h * 2)
        pose(paddles, wheels, 0)
        tb.shoot(stage, os.path.join(work, "static.exr"), size, shift, "color", static, samples=96)
        tb.shoot(stage, os.path.join(work, "glow.exr"), size, shift, "glow", stage.meshes(), samples=32)
        base = tb.load(os.path.join(work, "static.exr"))
        glow = tb.load(os.path.join(work, "glow.exr"))
        glow[..., 3] = 1
        frames = []
        for f in range(FRAMES):
            pose(paddles, wheels, f)
            tb.shoot(stage, os.path.join(work, "moving.exr"), size, shift, "color", moving, holdout=static,
                     samples=48, ground=False)
            anim = tb.load(os.path.join(work, "moving.exr"))
            frames.append(anim + base * (1 - np.clip(anim[..., 3:4], 0, 1)))
        pose(paddles, wheels, 0)
        # screen y (tiles from the splitter centre) of every row of the 2x frames
        rows = shift[1] + ((np.arange(size[1]) + 0.5) / px - size[1] / px / 2)
        cut = direction in ("east", "west")
        for name, mask in ((f"structure-{direction}", rows >= SPLIT if cut else np.ones_like(rows, bool)),
                           (f"patch-{direction}", rows < SPLIT if cut else None)):
            if mask is None:
                continue
            files = []
            for f, img in enumerate(frames):
                prefix = f"{name}-{f}"
                tb.write_png(os.path.join(out, prefix + "-color.png"),
                             tb.to_png(tb.half(img * mask[:, None, None])))
                files.append(prefix)
            parts[name] = {"files": files, "frame": [w, h], "shift": shift, "line_length": 8, "passes": ["color"]}
        tb.write_png(os.path.join(out, f"lights-{direction}-glow.png"), tb.to_png(tb.half(glow), glow=True))
        parts[f"lights-{direction}"] = {"files": [f"lights-{direction}"], "frame": [w, h], "shift": shift,
                                        "passes": ["glow"]}
        solid = tb.half(tb.solid_alpha(frames[0])[..., None])[..., 0]
        tb.write_png(os.path.join(out, f"frozen-{direction}-color.png"), tb.frost(solid, seed=40 + index))
        parts[f"frozen-{direction}"] = {"files": [f"frozen-{direction}"], "frame": [w, h], "shift": shift,
                                        "passes": ["color"]}
    root.rotation_euler = (0, 0, 0)
    tb.clear(root)
    return {"parts": parts, "frames": FRAMES, "split": SPLIT}


FAMILY = {"key": KEY, "build": build, "render": render, "icon_view": (25, 45)}
