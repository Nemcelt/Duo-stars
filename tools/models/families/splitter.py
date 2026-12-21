"""Splitter (2x1): a gantry across the two belts. End towers carry a
painted beam with a white chevron over each belt (the direction items go);
under it, over each belt, a paddle roller turns while items
pass (the structure animation); a divider housing in the middle, between
the belts, has a turning gear on top and the status lamps on its face.
The belts under it are the tier's transport belt animation.

Its own render: per direction the static parts once (colour, glow) and the
moving parts (rollers, gear) per frame over them, held out by the statics.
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
BEAM_Y, BEAM_Z0, BEAM_Z1 = 0.0, 0.24, 0.4
SPLIT = -0.25  # east / west: screen y (tiles from the centre) above which is the patch


def build_static(m):
    """Facing north (+y); the two belts at x = -0.5 and 0.5."""
    p, t = m.p, m.tier
    # beam across both belts: steel box, painted top panel, hazard band under its face
    m.box((1.86, 0.28, BEAM_Z1 - BEAM_Z0), (0, BEAM_Y, (BEAM_Z0 + BEAM_Z1) / 2), p["frame"], 0.02)
    m.box((1.7, 0.22, 0.03), (0, BEAM_Y, BEAM_Z1 + 0.01), p["paint"], 0.01)
    # a white chevron painted over each belt, pointing where the items go
    # (centred between the tier 4 fins, which stand at x = +-0.343 and +-0.571)
    a, arm_w = 0.055, 0.03
    for x in (-0.457, 0.457):
        for side in (-1, 1):
            m.box((a * math.sqrt(2) + arm_w * 0.6, arm_w, 0.008), (x + side * a / 2, BEAM_Y + a / 2 - 0.03, BEAM_Z1 + 0.028),
                  p["white"], 0.003, rotation=(0, 0, -side * math.radians(45)))
    m.box((1.7, 0.02, 0.05), (0, BEAM_Y - 0.145, BEAM_Z0 + 0.05), p["hazard"], 0.004)
    m.box((1.7, 0.02, 0.05), (0, BEAM_Y + 0.145, BEAM_Z0 + 0.05), p["hazard"], 0.004)
    # end towers over the outer rails
    for sx in (-1, 1):
        x = sx * 0.92
        m.box((0.16, 0.44, BEAM_Z1 + 0.06), (x, BEAM_Y, (BEAM_Z1 + 0.06) / 2), p["frame"], 0.02)
        m.box((0.17, 0.3, 0.2), (x, BEAM_Y, 0.17), p["paint"], 0.012)
        m.box((0.18, 0.46, 0.04), (x, BEAM_Y, 0.03), p["dark_steel"], 0.01)
        m.box((0.18, 0.46, 0.03), (x, BEAM_Y, BEAM_Z1 + 0.07), p["trim"], 0.008)
        m.cyl(0.055, 0.03, (sx * 0.84, BEAM_Y, 0.13), p["trim"], axis="x", vertices=20)  # roller bearing
    # divider housing between the belts, its nose against the incoming items
    m.box((0.22, 0.62, 0.46), (0, 0.04, 0.23), p["frame"], 0.025)
    m.box((0.14, 0.14, 0.4), (0, -0.27, 0.2), p["frame"], 0.02, rotation=(0, 0, math.radians(45)))
    m.box((0.23, 0.5, 0.04), (0, 0.06, 0.47), p["paint"], 0.012)
    m.box((0.16, 0.02, 0.14), (0, -0.33, 0.25), p["dark_steel"], 0.006)
    m.cyl(0.13, 0.03, (0, 0.08, 0.5), p["dark_steel"], vertices=28)  # gear seat
    m.status_lights([(0, -0.345, 0.29), (-0.05, -0.345, 0.22), (0.05, -0.345, 0.22)], r=0.02)
    m.point("light", (0, -0.2, 0.56))

    if t >= 2:  # bronze straps on the towers, rivets along the beam
        for sx in (-1, 1):
            for z in (0.09, 0.3):
                m.box((0.175, 0.455, 0.03), (sx * 0.92, BEAM_Y, z), p["trim"], 0.006)
        m.rivets((-0.75, BEAM_Y - 0.142, BEAM_Z1 - 0.02), (0.75, BEAM_Y - 0.142, BEAM_Z1 - 0.02), 10, (0, -1, 0),
                 r=0.012)
    if t >= 3:  # lamps on the beam, a sight port on the divider
        for x in (-0.5, 0.5):
            m.cyl(0.028, 0.02, (x, BEAM_Y - 0.142, BEAM_Z0 + 0.11), p["dark_steel"], axis="y", vertices=16)
            m.sphere(0.022, (x, BEAM_Y - 0.152, BEAM_Z0 + 0.11), p["light"], scale=(1, 0.6, 1))
        m.sight_port((0, 0.35, 0.28), r=0.05, facing=(0, 1, 0))
    if t >= 4:  # titanium armour on the towers, fins on the beam
        for sx in (-1, 1):
            m.box((0.02, 0.34, 0.24), (sx * 1.005, BEAM_Y, 0.2), p["titanium"], 0.006)
            m.box((0.2, 0.02, 0.24), (sx * 0.92, BEAM_Y - 0.225, 0.2), p["titanium"], 0.006)
        for k in range(8):
            x = -0.8 + k * 0.2286
            if abs(x) < 0.15:
                continue
            m.box((0.025, 0.2, 0.05), (x, BEAM_Y, BEAM_Z1 + 0.045), p["frame"], 0.004)
    if t >= 5:  # gold trim on the beam, glowing conduits along its face
        m.box((1.8, 0.295, 0.018), (0, BEAM_Y, BEAM_Z1 - 0.02), p["gold"], 0.004)
        m.conduits([[(-0.82, BEAM_Y - 0.15, BEAM_Z1 - 0.06), (-0.13, BEAM_Y - 0.15, BEAM_Z1 - 0.06)],
                    [(0.13, BEAM_Y - 0.15, BEAM_Z1 - 0.06), (0.82, BEAM_Y - 0.15, BEAM_Z1 - 0.06)]], r=0.014)
    if t >= 6:  # crystals on the towers, a core on the divider's nose
        for sx in (-1, 1):
            m.crystals((sx * 0.92, BEAM_Y, BEAM_Z1 + 0.08), count=3, size=0.18, seed=11 + sx)
        m.core((0, -0.24, 0.5), r=0.05)


def build_moving(m):
    """Rollers with paddles over each belt and the gear on the divider."""
    p, t = m.p, m.tier
    paddles = []
    for sx in (-1, 1):
        roller = m.empty(f"roller{sx}", location=(sx * 0.47, BEAM_Y, 0.13))
        with m.under(roller):
            m.cyl(0.03, 0.64, (0, 0, 0), p["steel"], axis="x", vertices=16)
            for k in range(4):
                a = k * math.pi / 2
                c, s = math.cos(a), math.sin(a)
                # radial paddle: the z axis turned by a about x
                m.box((0.6, 0.012, 0.075), (0, -0.055 * s, 0.055 * c), p["dark_steel"] if t < 4 else p["titanium"],
                      0.004, rotation=(a, 0, 0))
                m.box((0.6, 0.016, 0.014), (0, -0.093 * s, 0.093 * c), p["paint"], 0.003, rotation=(a, 0, 0))
        paddles.append(roller)
    gear = m.empty("gear", location=(0, 0.08, 0.52))
    with m.under(gear):
        m.gear(12, 0.12, 0.035, (0, 0, 0), p["trim"])
        m.cyl(0.03, 0.05, (0, 0, 0.01), p["dark_steel"], vertices=16)
    return paddles, gear


def build(m):
    """The icon: the splitter over its two belt tiles."""
    build_static(m)
    build_moving(m)
    for x in (-0.5, 0.5):
        tb.icon_belt(m, tb.line((x, -0.5), (0, 1)))


def pose(paddles, gear, f):
    for roller in paddles:
        roller.rotation_euler = ((math.pi / 2) * f / FRAMES, 0, 0)  # the underside pushes the items forward
    gear.rotation_euler = (0, 0, -(2 * math.pi / 12) * f / FRAMES)


def render(stage, m):
    bpy, kit = tb.bl()
    out, root = stage.out, stage.root
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)
    tb.clear(root)
    with m.under(root):
        build_static(m)
        static = set(stage.meshes())
        paddles, gear = build_moving(m)
    moving = [o for o in stage.meshes() if o not in static]
    px = tb.PX
    parts = {}
    for index, direction in enumerate(DIRECTIONS):
        root.rotation_euler = (0, 0, -index * math.pi / 2)
        bounds = None
        for f in (0, FRAMES // 2):
            pose(paddles, gear, f)
            b = stage.frame_of(stage.meshes())
            s = stage.shadow_frame_of(stage.meshes())
            for fr in (b, s):
                (w, h), (sx, sy) = fr["frame"], fr["shift"]
                box = [sx - w / 128, sy - h / 128, sx + w / 128, sy + h / 128]
                bounds = kit.union(bounds, box)
        frame = kit.fit(bounds, 2)
        (w, h), shift = frame["frame"], frame["shift"]
        size = (w * 2, h * 2)
        pose(paddles, gear, 0)
        tb.shoot(stage, os.path.join(work, "static.exr"), size, shift, "color", static, samples=96)
        tb.shoot(stage, os.path.join(work, "glow.exr"), size, shift, "glow", stage.meshes(), samples=32)
        base = tb.load(os.path.join(work, "static.exr"))
        glow = tb.load(os.path.join(work, "glow.exr"))
        glow[..., 3] = 1
        frames = []
        for f in range(FRAMES):
            pose(paddles, gear, f)
            tb.shoot(stage, os.path.join(work, "moving.exr"), size, shift, "color", moving, holdout=static,
                     samples=48, ground=False)
            anim = tb.load(os.path.join(work, "moving.exr"))
            frames.append(anim + base * (1 - np.clip(anim[..., 3:4], 0, 1)))
        pose(paddles, gear, 0)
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
