"""Radar (3x3): a squat equipment housing carrying a turntable, on which a
parabolic dish with its feed horn turns. The base is fixed; the dish (with
its mast and counterweight) is a 64-direction rotation.

Also holds `render_frames`, the frame-sheet helper of the families with
their own render (radar, roboport, robots): one part = one sheet of frames.

Tiers: 1 steel and amber; 2 bronze brackets, straps and a bronze dish rim;
3 sight ports, blue lights and a lit feed horn; 4 titanium armour, fins on
the counterweight, a second feed strut ring; 5 gold rim and violet conduits
round the dish; 6 a cryonite crystal feed and a cyan core in the hub.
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

ELEVATION = math.radians(38)  # dish axis above the horizon
PIVOT = 1.02  # turntable height


def dish(m, group):
    """The turning part, facing north (+Y) under `group` (at the turntable)."""
    p, t = m.p, m.tier
    R, f = 0.86, 0.5
    depth = R * R / (4 * f)
    turn = Matrix.Rotation(-(math.pi / 2 - ELEVATION), 4, "X")
    axis = (turn @ Vector((0, 0, 1))).normalized()
    vertex = Vector((0, -0.12, 0.62))
    with m.under(group):
        # turntable, mast and the elevation hub
        m.cyl(0.52, 0.1, (0, 0, 0.05), p["dark_steel"], vertices=48)
        m.cyl(0.46, 0.05, (0, 0, 0.12), p["trim"], vertices=48)
        m.box((0.34, 0.3, 0.42), (0, -0.05, 0.33), p["frame"], 0.03)
        for sx in (-1, 1):  # yoke cheeks
            m.box((0.07, 0.36, 0.5), (sx * 0.24, -0.08, 0.42), p["paint"], 0.015)
        m.cyl(0.08, 0.6, (0, -0.1, 0.6), p["steel"], axis="x", vertices=20)
        # counterweight behind the dish, in the tier paint
        back = vertex - axis * 0.28
        m.box((0.5, 0.26, 0.3), tuple(back), p["paint"], 0.03, rotation=turn.to_euler())
        m.box((0.54, 0.06, 0.06), tuple(back - axis * 0.12 + Vector((0, 0, 0.1))), p["trim"], 0.01,
              rotation=turn.to_euler())
        if t >= 4:
            for k in range(5):
                x = -0.2 + 0.1 * k
                m.box((0.025, 0.12, 0.3), tuple(back - axis * 0.16 + Vector((x, 0, 0))), p["titanium"], 0.004,
                      rotation=turn.to_euler())
        # the dish: a parabolic shell, lit inside, ribbed outside
        n = 10
        inner = [(R * (k / n) ** 0.85 + 0.001, (R * (k / n) ** 0.85) ** 2 / (4 * f)) for k in range(n + 1)]
        outer = [(r, z - 0.05 - 0.04 * (1 - r / R)) for r, z in reversed(inner)]
        face = m.lathe(inner + [(R + 0.035, depth + 0.01)], tuple(vertex), p["white"], n=56, cap_bottom=False)
        shell = m.lathe([(R + 0.036, depth + 0.005)] + outer, tuple(vertex), p["paint"], n=56, cap_bottom=False)
        for obj in (face, shell):
            obj.rotation_euler = turn.to_euler()
        for k in range(6):  # ribs on the back
            a = 2 * math.pi * k / 6 + math.pi / 6
            pts = []
            for s in (0.12, 0.5, 0.85):
                r = R * s
                q = Vector((r * math.cos(a), r * math.sin(a), r * r / (4 * f) - 0.07))
                pts.append(vertex + turn @ q)
            m.pipe_path([tuple(x) for x in pts], 0.018, p["dark_steel"])
        rim = vertex + axis * (depth + 0.01)
        m.torus(R + 0.03, 0.028 if t >= 2 else 0.02, tuple(rim),
                p["gold"] if t >= 5 else (p["trim"] if t >= 2 else p["dark_steel"]), rotation=turn.to_euler())
        if t >= 5:
            m.torus(R - 0.08, 0.022, tuple(rim - axis * 0.03), p["conduit"], rotation=turn.to_euler())
        # feed horn on struts at the focus
        focus = vertex + axis * (f * 0.92)
        strut_r = 0.62 * R
        for k in range(3 if t < 4 else 4):
            a = math.pi / 2 + 2 * math.pi * k / (3 if t < 4 else 4)
            q = Vector((strut_r * math.cos(a), strut_r * math.sin(a), strut_r ** 2 / (4 * f)))
            m.rod(tuple(vertex + turn @ q), tuple(focus), 0.016, p["frame"], vertices=10)
        m.cone(0.09, 0.05, 0.16, tuple(focus), p["paint_dark"] if t < 6 else p["gold"], rotation=turn.to_euler(),
               vertices=24)
        m.sphere(0.05, tuple(focus + axis * 0.06), p["light"])  # the feed light, on in every tier
        if t >= 3:
            for sx in (-1, 1):
                m.sphere(0.03, tuple(rim + Vector((sx * (R + 0.02), 0, 0))), p["light"])
        if t >= 6:
            m.cone(0.05, 0.0, 0.3, tuple(focus + axis * 0.2), p["crystal"], rotation=turn.to_euler(), vertices=6)
            m.core((0, -0.1, 0.6), r=0.1)


def build(m):
    p, t = m.p, m.tier
    W = 2.8
    m.plinth(W, W)
    H = 0.62
    m.box((W - 0.3, W - 0.3, H - 0.14), (0, 0, 0.14 + (H - 0.14) / 2), p["frame"], 0.04)
    # painted panels on the visible faces, a junction box on the west face (circuit connector)
    m.box((W - 0.9, 0.04, 0.3), (0, -(W / 2 - 0.15), 0.4), p["paint"], 0.015)
    m.box((0.04, W - 0.9, 0.3), (W / 2 - 0.15, 0, 0.4), p["paint"], 0.015)
    m.box((0.06, 0.5, 0.3), (-(W / 2 - 0.13), 0.1, 0.38), p["dark_steel"], 0.015)
    # equipment cabinets at the front corners and the rotating drum on top
    for sx in (-1, 1):
        m.box((0.55, 0.45, 0.35), (sx * 0.85, -0.85, H + 0.17), p["frame"], 0.03)
        m.box((0.45, 0.04, 0.2), (sx * 0.85, -1.08, H + 0.18), p["paint_dark"], 0.01)
        for k in range(3):
            m.box((0.4, 0.02, 0.025), (sx * 0.85, -1.105, H + 0.11 + 0.05 * k), p["dark_steel"], 0.004)
    m.box((0.5, 0.4, 0.25), (-0.85, 0.85, H + 0.12), p["frame"], 0.03)
    m.cyl(0.06, 0.9, (0.9, 0.9, H + 0.45), p["steel"], vertices=12)  # whip antenna
    m.sphere(0.045, (0.9, 0.9, H + 0.92), p["light"])
    m.cyl(0.78, 0.12, (0, 0, H + 0.06), p["dark_steel"], vertices=56)
    m.cyl(0.62, PIVOT - H - 0.1, (0, 0, (H + PIVOT - 0.1) / 2 + 0.06), p["paint"], vertices=48)
    m.cyl(0.66, 0.05, (0, 0, PIVOT - 0.05), p["trim"], vertices=48)
    m.status_lights([(-0.85, -1.11, H + 0.29), (0.85, -1.11, H + 0.29), (0, -(W / 2 - 0.1), 0.27)])
    # tier equipment
    m.corner_brackets(W - 0.3, W - 0.3, 0.15, H)
    m.straps(W - 0.3, W - 0.3, (0.24, H - 0.06))
    if t >= 3:
        m.sight_port((-0.62, -(W / 2 - 0.12), 0.38), r=0.08)
        m.sight_port((0.62, -(W / 2 - 0.12), 0.38), r=0.08)
    if t >= 4:
        m.armour(1.6, 0.34, (W / 2 - 0.13, 0, 0.38), facing=(1, 0, 0))
        m.fins(-0.5, 0.5, W / 2 - 0.2, 0.2, 0.55, count=6, facing=(0, 1, 0))
    m.gold_trim(W - 0.3, W - 0.3, H - 0.03)
    if t >= 5:
        m.conduits([[(sx * 0.85, -0.62, H + 0.3), (sx * 0.5, -0.35, H + 0.3), (sx * 0.4, -0.3, PIVOT - 0.15)]
                    for sx in (-1, 1)])
    if t >= 6:
        m.crystals((-0.85, 0.85, H + 0.25), count=4, size=0.36, seed=3)
    m.dish = m.empty("dish", location=(0, 0, PIVOT))
    dish(m, m.dish)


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


FAMILY = {"key": "radar", "build": build, "render": render, "icon_view": (25, 40)}
