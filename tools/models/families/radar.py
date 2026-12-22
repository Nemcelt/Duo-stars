"""Radar (3x3), after the base game's: a round equipment drum standing on four
splayed lattice legs, side cabinets, and a turntable on which a broad curved
reflector turns, ribbed like a sail, with its feed horn on a boom. The base is
fixed; the reflector is a 64-direction rotation.

Also holds `render_frames`, the frame-sheet helper of the families with
their own render (radar, roboport, robots): one part = one sheet of frames.

Tiers: 1 steel and amber; 2 bronze bands and a bronze reflector rim;
3 sight ports, blue lights and a lit feed horn; 4 titanium armour and fins on
the counterweight; 5 gold rim and violet conduits
behind the reflector; 6 a cryonite crystal feed and a cyan core in the hub.
"""

import math
import os

import bpy
from mathutils import Matrix, Vector

from families import kit
from families.kit import descendants, extent, fit, screen_point, shadow_point, union, vertices

DIRECTIONS = 64
# FAMILY_FEW=1: only a few directions (quick look at the rotation while iterating; never for the final sheets)
FEW = bool(os.environ.get("FAMILY_FEW"))


# ---------------------------------------------------------------- frame sheets

def shoot(stage, path, frame, render_pass, visible, holdout=(), context=(), samples=None):
    """Stage.shoot, plus `context`: objects that are not drawn but still cast
    shadows and reflect (a cut-out part matching the full render)."""
    stage.fit()  # inside the selection box (CLAUDE.md)
    if not context:
        return stage.shoot(path, frame, render_pass, visible, holdout, samples)
    scene = stage.scene
    (width, height), (sx, sy) = frame["frame"], frame["shift"]
    stage.camera_data.ortho_scale = max(width, height) / 64
    stage.camera.location = Vector((0, -30, 30)) + Vector((sx, 0, 0)) - stage.up * sy
    scene.render.resolution_x, scene.render.resolution_y = width, height
    kit.H["glow_pass"](render_pass == "glow")
    visible, holdout, context = set(visible), set(holdout), set(context)
    for obj in stage.meshes():
        obj.hide_render = obj not in visible and obj not in holdout and obj not in context
        obj.is_holdout = obj in holdout
        obj.visible_camera = render_pass != "shadow" and obj not in context
    stage.ground.hide_render = render_pass != "shadow"
    stage.light.hide_render = render_pass == "glow"
    stage.background.inputs[1].default_value = 0.0 if render_pass == "glow" else 0.8
    scene.render.film_transparent = render_pass != "glow"
    scene.cycles.samples = samples or kit.SAMPLES[render_pass]
    if kit.QUICK:
        scene.cycles.samples = max(4, scene.cycles.samples // 6)
    kit.H["render"](os.path.join(stage.out, path + ".png"))
    for obj in context:
        obj.visible_camera = True


def render_frames(stage, name, count, pose, members, passes=("color", "glow"), holdout=(), line=8,
                  margin=kit.MARGIN, samples=None, order=None, context=(), bounds=None):
    """Renders `count` frames of a part into one sheet entry of frames.json "parts":
    pose(k) sets the scene for frame k, members(k) are its objects; `holdout`
    hides what it covers (never in the shadow pass); `context` objects are not
    drawn but shade the part. All frames share one frame size and shift (the
    union of their bounds, or `bounds` (screen tiles x0, y0, x1, y1): a crop).
    `order`: frame indices in sheet order (default 0..count-1)."""
    shadow = list(passes) == ["shadow"]
    project = shadow_point if shadow else screen_point
    order = list(order if order is not None else range(count))
    if bounds is None:
        for k in order:
            pose(k)
            bpy.context.view_layer.update()
            bounds = union(bounds, extent(project(v) for v in vertices(members(k))))
        frame = fit(bounds, margin + (10 if shadow else 0))
    else:
        frame = fit(bounds, 0)
    files = []
    for k in order:
        pose(k)
        bpy.context.view_layer.update()
        for render_pass in passes:
            shoot(stage, f"{name}-{k}-{render_pass}", frame, render_pass, members(k),
                  holdout=() if render_pass == "shadow" else holdout,
                  context=() if render_pass == "shadow" else context,
                  samples=(samples or {}).get(render_pass))
        files.append(f"{name}-{k}")
    return {"files": files, "frame": frame["frame"], "shift": frame["shift"],
            "line_length": min(line, len(files)), "passes": list(passes)}


def still(stage, name, objects, passes=("color", "glow")):
    return render_frames(stage, name, 1, lambda k: None, lambda k: objects, passes)


# ---------------------------------------------------------------- model

PIVOT = 0.4  # turntable height
CENTRE, HALF_W, HALF_H = 0.36, 0.76, 0.34  # the reflector: height over the turntable, half width, half height


def sail(x):
    """Half height of the reflector at x: full in the middle, cut down to its ends,
    so that its corners stay in the box whichever side they turn to."""
    return HALF_H * math.sqrt(max(0.0, 1 - (abs(x) / (HALF_W * 1.03)) ** 2.4))


def dish(m, group):
    """The turning part, facing north (+Y) under `group` (at the turntable)."""
    p, t = m.p, m.tier
    rim = p["gold"] if t >= 5 else (p["trim"] if t >= 2 else p["dark_steel"])

    pale = kit.H["material"]("fam_reflector", (0.62, 0.62, 0.57), 0.2, 0.5, noise=0.2)

    def at(x, dy=0.0):  # the curve: the ends come forward
        return -0.2 + 0.42 * x * x + dy
    with m.under(group):
        m.cyl(0.44, 0.08, (0, 0, 0.03), p["dark_steel"], vertices=48)
        m.torus(0.38, 0.03, (0, 0, 0.07), p["trim"] if t >= 2 else p["steel"])
        # the reflector: vertical slats along the curve, pale inside, painted outside
        n = 44
        step = 2 * HALF_W / n
        top, bottom = [], []
        for k in range(n):
            x = -HALF_W + (k + 0.5) * step
            h, a = sail(x), math.atan(0.84 * x)
            length = step / math.cos(a) + 0.012
            lean = 0.16
            m.box((length, 0.03, 2 * h), (x, at(x, 0.018), CENTRE), pale, 0.0, rotation=(lean, 0, a))
            m.box((length, 0.03, 2 * h), (x, at(x, -0.018), CENTRE), p["paint"], 0.0, rotation=(lean, 0, a))
            top.append((x, at(x) - h * lean, CENTRE + h))
            bottom.append((x, at(x) + h * lean, CENTRE - h))
        m.pipe_path([bottom[0]] + top + [bottom[-1]], 0.032, rim)
        m.pipe_path(bottom, 0.032, rim)
        for z in (-0.13, 0.13):  # stringers across the back
            m.pipe_path([(x, at(x, -0.05) - z * 0.16, CENTRE + z) for x in [-0.66 + 0.165 * k for k in range(9)]], 0.018, p["dark_steel"])
        for x in (-0.5, -0.25, 0.0, 0.25, 0.5):
            h = sail(x) - 0.03
            m.rod((x, at(x, -0.05) + h * 0.16, CENTRE - h), (x, at(x, -0.05) - h * 0.16, CENTRE + h), 0.018, p["dark_steel"], vertices=8)
        # yoke behind it, with the counterweight
        for sx in (-1, 1):
            m.rod((sx * 0.22, -0.1, 0.06), (sx * 0.2, -0.24, CENTRE + 0.08), 0.045, p["frame"], vertices=14)
        m.box((0.46, 0.16, 0.2), (0, -0.36, 0.2), p["paint_dark"], 0.04)
        if t >= 4:
            for k in range(5):
                m.box((0.03, 0.06, 0.2), (-0.16 + 0.08 * k, -0.45, 0.2), p["titanium"], 0.004)
        # the feed horn on its white boom
        focus = (0, 0.4, CENTRE + 0.06)
        m.rod((0, 0.12, 0.08), focus, 0.03, p["white"], vertices=12)
        for sx in (-1, 1):
            m.rod((sx * 0.3, at(0.3), CENTRE - 0.24), focus, 0.014, p["frame"], vertices=8)
        m.cone(0.05, 0.1, 0.12, (0, 0.36, CENTRE + 0.06), p["paint_dark"] if t < 6 else p["gold"],
               rotation=(math.pi / 2, 0, 0), vertices=24)
        m.sphere(0.045, (0, 0.44, CENTRE + 0.07), p["light"])  # the feed light, on in every tier
        if t >= 3:
            for x in (top[1], top[-2]):
                m.sphere(0.035, x, p["light"])
        if t >= 5:
            m.conduits([[(x, at(x, -0.075), CENTRE) for x in (-0.66, -0.4, -0.13, 0.13, 0.4, 0.66)]], r=0.024)
        if t >= 6:
            m.cone(0.05, 0.0, 0.2, (0, 0.5, CENTRE + 0.07), p["crystal"], rotation=(-math.pi / 2, 0, 0), vertices=6)
            m.core((0, -0.36, 0.33), r=0.08)


def build(m):
    p, t = m.p, m.tier
    # the drum: a wide dark foot, painted wall with panels, the collar under the turntable
    m.cyl(0.98, 0.1, (0, 0, 0.06), p["dark_steel"], vertices=64)
    m.cyl(0.8, 0.24, (0, 0, 0.2), p["paint"], vertices=64)
    m.cyl(0.84, 0.05, (0, 0, 0.32), p["frame"], vertices=64)
    m.cyl(0.6, 0.1, (0, 0, 0.36), p["dark_steel"], vertices=56)
    m.torus(0.6, 0.028, (0, 0, 0.4), p["trim"] if t >= 2 else p["steel"])
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        m.box((0.05, 0.05, 0.22), (0.81 * math.cos(a), 0.81 * math.sin(a), 0.2), p["dark_steel"], 0.01, rotation=(0, 0, a))
    # four lattice legs from the collar down to the corners, hooked feet
    for sx in (-1, 1):
        for sy in (-1, 1):
            fy = 1.2 if sy < 0 else 1.08
            knee, foot = (sx * 0.98, sy * (fy - 0.24), 0.34 if sy < 0 else 0.26), (sx * 1.24, sy * fy, 0.06)
            hip = (sx * 0.52, sy * 0.52, 0.36)
            for a, b in ((hip, knee), (knee, foot)):
                d = 0.075
                for off in (-d, d):  # two chords and the lattice between them
                    m.rod((a[0] + sx * off, a[1] - sy * off, a[2]), (b[0] + sx * off, b[1] - sy * off, b[2]), 0.03, p["steel"],
                          vertices=10)
                n = 5 if a is hip else 3
                for k in range(n):
                    u, v = k / n, (k + 1) / n
                    s0, s1 = (-d, d) if k % 2 else (d, -d)
                    m.rod(tuple(a[i] + (b[i] - a[i]) * u + (sx * s0, -sy * s0, 0)[i] for i in range(3)),
                          tuple(a[i] + (b[i] - a[i]) * v + (sx * s1, -sy * s1, 0)[i] for i in range(3)), 0.018, p["frame"], vertices=8)
            m.box((0.26, 0.12, 0.1), knee, p["paint"], 0.03, rotation=(0, 0, -sx * sy * math.pi / 4))
            m.box((0.26, 0.26, 0.08), (sx * 1.24, sy * fy, 0.05), p["dark_steel"], 0.03)
            m.sphere(0.04, (sx * 1.24, sy * fy, 0.11), p["trim"] if t >= 2 else p["steel"])
    # cabinets on the west and east, a junction box, a gas bottle
    for sx in (-1, 1):
        m.box((0.4, 0.74, 0.34), (sx * 1.1, 0.0, 0.2), p["frame"], 0.04)
        m.box((0.44, 0.78, 0.04), (sx * 1.1, 0.0, 0.38), p["dark_steel"], 0.012)
        for k in range(4):
            m.box((0.03, 0.12, 0.2), (sx * 1.31, -0.24 + 0.16 * k, 0.2), p["dark_steel"], 0.006)
        m.box((0.3, 0.03, 0.14), (sx * 1.1, -0.385, 0.22), p["paint"], 0.01)
    m.cyl(0.12, 0.2, (1.1, 0.12, 0.48), p["white"], vertices=24)
    m.sphere(0.12, (1.1, 0.12, 0.58), p["white"], scale=(1, 1, 0.5))
    m.cyl(0.04, 0.06, (1.1, 0.12, 0.66), p["dark_steel"], vertices=12)
    m.box((0.36, 0.1, 0.2), (0, -0.84, 0.19), p["dark_steel"], 0.02)
    m.box((0.3, 0.03, 0.05), (0, -0.9, 0.26), p["hazard"], 0.008)
    m.status_lights([(-1.1, -0.41, 0.31), (1.1, -0.41, 0.31), (0, -0.91, 0.17)])
    if t >= 2:
        for z in (0.12, 0.27):
            m.torus(0.805, 0.016, (0, 0, z), p["trim"])
    if t >= 3:
        for sx in (-1, 1):
            m.sight_port((sx * 0.46, -0.69, 0.2), r=0.07, facing=(sx * 0.55, -0.83, 0))
    if t >= 4:
        for sx in (-1, 1):
            m.box((0.3, 0.6, 0.025), (sx * 1.1, -0.02 if sx < 0 else -0.16, 0.41), p["titanium"], 0.008)
    if t >= 5:
        m.torus(0.845, 0.018, (0, 0, 0.345), p["gold"])
        m.conduits([[(sx * 0.24, -0.84, 0.1), (sx * 0.24, -0.8, 0.35), (sx * 0.2, -0.6, 0.38)] for sx in (-1, 1)])
    if t >= 6:
        m.crystals((-1.1, 0.12, 0.4), count=4, size=0.26, seed=3)
        m.crystals((0.66, -1.12, 0.03), count=3, size=0.22, seed=5)
    m.dish = m.empty("dish", location=(0, 0, PIVOT))
    dish(m, m.dish)
    m.dish.rotation_euler = (0, 0, -2 * math.pi * 0.42)  # the icon shows its face; the render sets every pose


def render(stage, m):
    group = m.dish
    turning = descendants(group)
    moving = set(turning)
    base = [o for o in stage.meshes() if o not in moving]
    count = 8 if FEW else DIRECTIONS

    def pose(k):
        group.rotation_euler = (0, 0, -2 * math.pi * k / count)

    parts = {
        "base": still(stage, "base", base),
        "base_shadow": still(stage, "base_shadow", base, ("shadow",)),
        "dish": render_frames(stage, "dish", count, pose, lambda k: turning, holdout=base),
        "dish_shadow": render_frames(stage, "dish_shadow", count, pose, lambda k: turning, ("shadow",)),
    }
    pose(0)
    return {"parts": parts}


FAMILY = {"key": "radar", "build": build, "render": render, "icon_view": (0, 45)}
