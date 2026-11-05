"""Character looks: armour worn by the player character, rendered in Blender
(a package: render.py only loads the modules directly in families/, so this
one is loaded through the thin family modules that use it).

A look is a full character (body, armour, cape, weapon) in 3 stages. Duo
Stars has one look per role (families/armor_engineer.py, armor_logistician.py,
armor_pilot.py); armour `duo-stars-armor-<role>-<level>` (levels 1 to 6)
shows stage 1 at levels 1-2, stage 2 at 3-4 and stage 3 at 5-6
(prototypes/looks/character.lua). Stage 3 armours fly: they also get the
flight animations.

How to make a new look
----------------------
1. Write tools/models/families/armor_<role>.py:

       from .character import Look, family

       def build(c):                       # c: a Character (below); c.stage is 1, 2 or 3
           enamel = c.material("x_enamel", (0.8, 0.8, 0.75), 0.0, 0.3)
           c.body(skin=..., suit=...)       # the base body (or build your own)
           c.add(shapes.shell(...), "chest")              # rigid plates on joints
           c.add(shapes.tube(...), "chest", mask=True)    # takes the player colour
           c.add(..., "halo", glow=True)                  # drawn in the glow layer too
           c.cloth("cape", "chest", top, length=0.9, rows=12, mat=cloth, mask=True)
           c.rifle(...); c.pick(...)        # props (or build your own on "gun"/"tool")

       FAMILY = family(Look(key="armor-<role>", build=build))

   Joints (rig.JOINTS): pelvis, waist, chest, head, upperarm/forearm/hand_L/R,
   thigh/shin/foot_L/R, tasset_L/R (follow the thighs halfway: hip plates),
   pauldron_L/R (follow the upper arms a third: shoulder plates), gun, tool
   (the held props, only drawn in the animations that use them) and halo
   (floats behind the head, turns 1/12 of a turn per cycle). Shapes are
   placed in the joint's local space: z up along the spine, y forward,
   limbs run along their joint's -Z (shapes.py, rig.py for the lengths).
   `when="flight"` on c.add draws a part only in the flight animations
   (thruster flames...), `when="ground"` only on the ground.
2. Render: `cd tools\\models; python make.py fam.armor-<role>` (or
   `fam.armor-<role>.<stage>`; `$env:FAMILY_QUICK=1` for fast tests and
   `$env:CHARACTER_ANIMS="idle,running"` to render only some animations).
   About 1 200 frames per stage (5 animations, 8 or 18 directions), each in
   colour, player-colour mask, glow (if any), shadow: 30 to 60 minutes per
   stage on the GPU.
3. Preview: `python tools/models/families/character/preview.py armor-<role>`
   writes build/families/armor-<role>/preview.png (every direction of idle
   and run, next to the vanilla character) and run.gif.
4. Add the look's key to LOOKS in prototypes/looks/character.lua.

What gets written (build/families/<key>/<stage>/frames.json, then sheets by
art.py): for each animation `a`, parts `a` (colour, 64 px per tile),
`a-mask` (player colour, apply_runtime_tint), `a-light` (glow, additive, if
the stage has glowing parts), `a-shade` (shadow, 32 px per tile, scale 1)
and for running_with_gun `a-flipped` (the shadow of the mirrored sprite,
see cycles.py). Each sheet has one row per direction.
"""

import json
import math
import os
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .. import kit
from . import cloth as cloth_mod
from . import cycles, rig, shapes

SCALE = 0.80            # character units -> tiles (a little taller than vanilla)
MARGIN = 4              # px around a frame
SAMPLES = {"color": 40, "mask": 16, "glow": 16, "shadow": 12}
STAGES = (1, 2, 3)
FLIGHT_STAGES = (3,)


class Look:
    def __init__(self, key, build, icon_view=(25, 20), stages=STAGES, flight=FLIGHT_STAGES):
        self.key, self.build, self.icon_view = key, build, icon_view
        self.stages, self.flight = tuple(stages), tuple(flight)


class Character:
    """What a look's build function gets: the stage, joints, materials,
    shape helpers, and the registry of parts and cloths."""

    def __init__(self, m, look):
        self.m, self.look, self.stage = m, look, m.tier
        self.root = m.root
        self.joints = {}
        for name in rig.JOINTS:
            e = bpy.data.objects.new("joint_" + name, None)
            bpy.context.scene.collection.objects.link(e)
            e.parent = self.root
            self.joints[name] = e
        self.parts = []    # {"obj", "joint", "mask", "glow", "when"}
        self.cloths = []   # {"obj", "name", "joint", "top", "sheet", "rows", "cols"}
        self.extra_colliders = []  # (joint, a, b, radius) in joint space

    # ---- materials

    def material(self, name, color, metallic=0.0, roughness=0.5, **kw):
        return kit.H["material"](name, color, metallic, roughness, **kw)

    def energy(self, name, color, strength=1.5, cold=None):
        """A glowing material: bright in the colour pass, lit in the glow pass."""
        return kit.H["material"](name, tuple(0.6 * c for c in color), 0.0, 0.3, glow=color,
                                 cold=cold or tuple(min(1, 0.55 + 0.5 * c) for c in color),
                                 emit=(color, strength))

    def banded_cloth(self, name, base, trim=(1.0, 0.74, 0.34), hem=0.18, edge=0.07, roughness=0.75):
        """A cloth material of colour `base` whose hem (the last `hem` of its
        length) and side edges (`edge` of its width) take the player colour,
        with a gold line along the band. Use it on a cloth with mask=True:
        only the band is drawn in the mask layer (the rest is held out)."""
        return banded_material(name, base, trim, hem, edge, roughness)

    def engrave(self, mat, scale=60.0, strength=0.25, distortion=6.0):
        """Fine filigree engraved in a plate material (a bump of swirling
        bands): texture only at game zoom, richness up close."""
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes["Principled BSDF"]
        if bsdf.inputs["Normal"].is_linked:
            return mat
        coords = nodes.new("ShaderNodeTexCoord")
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type = "RINGS"
        wave.inputs["Scale"].default_value = scale
        wave.inputs["Distortion"].default_value = distortion
        wave.inputs["Detail"].default_value = 2.0
        links.new(coords.outputs["Object"], wave.inputs["Vector"])
        steps = nodes.new("ShaderNodeMapRange")
        steps.inputs[1].default_value, steps.inputs[2].default_value = 0.72, 0.8
        links.new(wave.outputs["Fac"], steps.inputs[0])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.002
        links.new(steps.outputs[0], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    # ---- parts

    def add(self, obj, joint, mask=False, glow=False, when=None):
        """Parents a shape (made in the joint's local space) to a joint."""
        obj.parent = self.joints[joint]
        obj.matrix_parent_inverse = Matrix.Identity(4)
        self.parts.append({"obj": obj, "joint": joint, "mask": mask, "glow": glow, "when": when})
        return obj

    def cloth(self, name, joint, top, length, rows, mat, mask=False, flare=1.2, lean=0.25, thickness=0.012,
              drag=2.5, bend=0.12, back=(0, -1, 0), stiffness=1.0, flutter=1.0, when=None):
        """A cloth sheet hanging from `top` (points in the joint's space, its
        top edge), simulated per animation (cloth.py)."""
        top = np.asarray(top, dtype=float)
        cols = len(top)
        obj = shapes.sheet(name, mat, rows, cols, thickness=thickness)
        obj.parent = self.root
        obj.matrix_parent_inverse = Matrix.Identity(4)
        spec = {"obj": obj, "name": name, "joint": joint, "top": top, "rows": rows, "cols": cols,
                "length": length, "flare": flare, "lean": lean, "drag": drag, "bend": bend,
                "back": back, "stiffness": stiffness, "flutter": flutter}
        self.cloths.append(spec)
        self.parts.append({"obj": obj, "joint": None, "mask": mask, "glow": False, "when": when, "cloth": spec})
        return obj

    def collider(self, joint, a, b, radius):
        """An extra capsule the cloths slide over (a backpack, big pauldrons)."""
        self.extra_colliders.append((joint, Vector(a), Vector(b), radius))

    # ---- the base body and props

    def body(self, **kw):
        from . import body
        return body.build(self, **kw)

    def rifle(self, **kw):
        from . import body
        return body.rifle(self, **kw)

    def pick(self, **kw):
        from . import body
        return body.pick(self, **kw)

    # ---- posing

    def apply(self, joints, sheets=None):
        """Sets the joints (character-space matrices) and the cloth positions."""
        for name, e in self.joints.items():
            e.matrix_basis = joints[name]
        for spec in self.cloths:
            if sheets is not None and spec["name"] in sheets:
                pts = sheets[spec["name"]]
            else:
                pts = rest_sheet(spec, joints)
            spec["obj"].data.vertices.foreach_set("co", np.asarray(pts, dtype=np.float32).ravel())
            spec["obj"].data.update()


def banded_material(name, base, trim, hem, edge, roughness):
    materials = kit.H["MATERIALS"]
    if name in materials:
        return materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(uv.outputs[0], sep.inputs[0])

    def ramp(value, a, b):  # 0 at a, 1 at b
        m = nodes.new("ShaderNodeMapRange")
        m.inputs[1].default_value, m.inputs[2].default_value = a, b
        links.new(value, m.inputs[0])
        return m.outputs[0]

    def maximum(x, y):
        m = nodes.new("ShaderNodeMath")
        m.operation = "MAXIMUM"
        links.new(x, m.inputs[0])
        links.new(y, m.inputs[1])
        return m.outputs[0]
    v = sep.outputs[1]  # 1 at the top edge, 0 at the hem
    u = sep.outputs[0]
    band = maximum(ramp(v, hem + 0.01, hem - 0.01),
                   maximum(ramp(u, edge + 0.01, edge - 0.01), ramp(u, 1 - edge - 0.01, 1 - edge + 0.01)))
    line = nodes.new("ShaderNodeMath")  # a gold line just inside the band
    line.operation = "MULTIPLY"
    links.new(ramp(v, hem + 0.045, hem + 0.03), line.inputs[0])
    links.new(ramp(v, hem + 0.0, hem + 0.015), line.inputs[1])
    colour = nodes.new("ShaderNodeMix")
    colour.data_type = "RGBA"
    colour.inputs["A"].default_value = (*base, 1)
    colour.inputs["B"].default_value = (0.8, 0.8, 0.8, 1)
    links.new(band, colour.inputs["Factor"])
    gold = nodes.new("ShaderNodeMix")
    gold.data_type = "RGBA"
    links.new(colour.outputs["Result"], gold.inputs["A"])
    gold.inputs["B"].default_value = (*trim, 1)
    links.new(line.outputs[0], gold.inputs["Factor"])
    links.new(gold.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(line.outputs[0], bsdf.inputs["Metallic"])
    # mask pass: everything but the band is held out
    mask_switch = nodes.new("ShaderNodeValue")
    mask_switch.name = "mask_switch"
    mask_switch.outputs[0].default_value = 0.0
    inv = nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    links.new(band, inv.inputs[1])
    hold_f = nodes.new("ShaderNodeMath")
    hold_f.operation = "MULTIPLY"
    links.new(inv.outputs[0], hold_f.inputs[0])
    links.new(mask_switch.outputs[0], hold_f.inputs[1])
    holdout = nodes.new("ShaderNodeHoldout")
    mix_hold = nodes.new("ShaderNodeMixShader")
    links.new(hold_f.outputs[0], mix_hold.inputs[0])
    links.new(bsdf.outputs[0], mix_hold.inputs[1])
    links.new(holdout.outputs[0], mix_hold.inputs[2])
    # glow pass: black (kit's glow_switch)
    switch = nodes.new("ShaderNodeValue")
    switch.name = "glow_switch"
    switch.outputs[0].default_value = 0.0
    black = nodes.new("ShaderNodeEmission")
    black.inputs["Color"].default_value = (0, 0, 0, 1)
    mix = nodes.new("ShaderNodeMixShader")
    links.new(switch.outputs[0], mix.inputs[0])
    links.new(mix_hold.outputs[0], mix.inputs[1])
    links.new(black.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    materials[name] = mat
    return mat


def mask_pass(on):
    for mat in bpy.data.materials:
        if mat.node_tree and "mask_switch" in mat.node_tree.nodes:
            mat.node_tree.nodes["mask_switch"].outputs[0].default_value = 1.0 if on else 0.0


def rest_sheet(spec, joints):
    m = np.array(joints[spec["joint"]])
    top = spec["top"] @ m[:3, :3].T + m[:3, 3]
    return cloth_mod.hanging_grid(top, spec["length"], spec["rows"], spec["flare"], spec["back"], spec["lean"])


# ---------------------------------------------------------------- simulation

def simulate(c, anim, poses_joints):
    spec = cycles.ANIMS[anim]
    n = spec["frames"]
    out = {}
    for cs in c.cloths:
        mats = [np.array(j[cs["joint"]]) for j in poses_joints]

        def anchor(f, cs=cs, mats=mats):
            f0 = int(math.floor(f)) % n
            f1 = (f0 + 1) % n if spec["cyclic"] else min(f0 + 1, n - 1)
            u = f - math.floor(f)
            a = cs["top"] @ mats[f0][:3, :3].T + mats[f0][:3, 3]
            b = cs["top"] @ mats[f1][:3, :3].T + mats[f1][:3, 3]
            return a * (1 - u) + b * u

        caps = []
        for j in poses_joints:
            cc = [(np.array(a), np.array(b), r) for a, b, r in rig.colliders(j)]
            for joint, a, b, r in c.extra_colliders:
                cc.append((np.array((j[joint] @ a).to_3d()), np.array((j[joint] @ b).to_3d()), r))
            caps.append(cc)
        sheet = cloth_mod.Sheet(rest_sheet(cs, poses_joints[0]), stiffness=cs["stiffness"], bend=cs["bend"],
                                drag=cs["drag"])
        out[cs["name"]] = sheet.run(n, spec["dt"], anchor, spec["wind"], lambda f: caps[int(f) % n],
                                    cyclic=spec["cyclic"], flutter=cs["flutter"] * spec.get("flutter", 1.0))
    return out


# ---------------------------------------------------------------- framing

def local_corners(c):
    """Bounding box corners of every rigid part in its joint's space."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for part in c.parts:
        obj = part["obj"]
        if part["joint"] is None:
            continue
        ev = obj.evaluated_get(dg)
        corners = np.array([list(v) for v in ev.bound_box])
        mb = np.array(obj.matrix_basis)
        out[obj.name] = corners @ mb[:3, :3].T + mb[:3, 3]
    return out


def to_screen(pts, yaw, mirror=False, shadow=False):
    """Character-space points -> screen tiles for the root turned by `yaw` (radians)."""
    pts = np.asarray(pts, dtype=float).reshape(-1, 3) * SCALE
    if mirror:
        pts = pts * np.array([-1, 1, 1])
    cs, sn = math.cos(yaw), math.sin(yaw)
    x = pts[:, 0] * cs - pts[:, 1] * sn
    y = pts[:, 0] * sn + pts[:, 1] * cs
    z = pts[:, 2]
    y, z = y * math.sqrt(2), z * math.sqrt(2)  # the stage's stretch
    if shadow:
        k = z / 0.7
        return np.stack([x + 0.7 * k, -(y - 0.25 * k) / math.sqrt(2)], 1)
    return np.stack([x, -(y + z) / math.sqrt(2)], 1)


def bounds(c, parts, joints_list, sheets_list, yaws, corners, mirror=False, shadow=False):
    box = None
    for joints, sheets in zip(joints_list, sheets_list):
        pts = []
        for part in parts:
            if part["joint"] is None:
                pts.append(np.asarray(sheets[part["cloth"]["name"]]).reshape(-1, 3))
            else:
                m = np.array(joints[part["joint"]])
                pts.append(corners[part["obj"].name] @ m[:3, :3].T + m[:3, 3])
        if not pts:
            continue
        pts = np.concatenate(pts)
        for yaw in yaws:
            s = to_screen(pts, yaw, mirror, shadow)
            b = [s[:, 0].min(), s[:, 1].min(), s[:, 0].max(), s[:, 1].max()]
            box = kit.union(box, b)
    return box


def fit(box, half=False):
    spec = kit.fit(box, MARGIN * (1 if not half else 2))
    if half:
        w, h = spec["frame"]
        spec["frame"] = [(w // 2 + 1) // 2 * 2, (h // 2 + 1) // 2 * 2]
        spec["render"] = [spec["frame"][0] * 2, spec["frame"][1] * 2]
    return spec


# ---------------------------------------------------------------- rendering

class Shooter:
    """Renders frames of one look stage: the scene of a kit.Stage, but the
    visibility is set once per pass and only the pose changes per frame."""

    def __init__(self, stage, c):
        self.stage, self.c = stage, c
        scene = stage.scene
        scene.render.use_persistent_data = True
        scene.cycles.use_denoising = True
        self.root = c.root

    def setup(self, render_pass, visible, holdout=()):
        st, scene = self.stage, self.stage.scene
        kit.H["glow_pass"](render_pass == "glow")
        mask_pass(render_pass == "mask")
        visible, holdout = set(visible), set(holdout)
        for part in self.c.parts:
            obj = part["obj"]
            obj.hide_render = obj not in visible and obj not in holdout
            obj.is_holdout = obj in holdout
            obj.visible_camera = render_pass != "shadow"
        st.ground.hide_render = render_pass != "shadow"
        st.light.hide_render = render_pass == "glow"
        st.background.inputs[1].default_value = 0.0 if render_pass == "glow" else 0.8
        scene.render.film_transparent = render_pass != "glow"
        samples = SAMPLES[render_pass]
        if kit.QUICK:
            samples = max(4, samples // 4)
        scene.cycles.samples = samples

    def camera(self, spec):
        st, scene = self.stage, self.stage.scene
        (width, height), (sx, sy) = spec["frame"], spec["shift"]
        rw, rh = spec.get("render", spec["frame"])
        st.camera_data.ortho_scale = max(rw, rh) / 64
        st.camera.location = Vector((0, -30, 30)) + Vector((sx, 0, 0)) - st.up * sy
        scene.render.resolution_x, scene.render.resolution_y = width, height

    def turn(self, yaw, mirror=False):
        self.root.rotation_euler = (0, 0, yaw)
        self.root.scale = (-SCALE if mirror else SCALE, SCALE, SCALE)

    def shoot(self, path):
        kit.H["render"](os.path.join(self.stage.out, path + ".png"))


def visible_parts(c, anim):
    spec = cycles.ANIMS[anim]
    out = []
    for part in c.parts:
        j = part["joint"]
        if j in ("gun", "tool") and j not in spec["props"]:
            continue
        if part["when"] == "flight" and not spec["flight"]:
            continue
        if part["when"] == "ground" and spec["flight"]:
            continue
        out.append(part)
    return out


def render_anim(shooter, c, anim, parts_meta):
    spec = cycles.ANIMS[anim]
    n = spec["frames"]
    poses = [spec["pose"](f) for f in range(n)]
    joints = [rig.solve(p) for p in poses]
    t0 = time.time()
    sim = simulate(c, anim, joints)
    sheets = [{k: v[f] for k, v in sim.items()} for f in range(n)]
    print(f"[character] {c.look.key} {c.stage} {anim}: cloth {time.time() - t0:.1f}s", flush=True)
    yaws = [-math.radians(a) for a in spec["directions"]]
    corners = local_corners(c)
    parts = visible_parts(c, anim)
    objs = [p["obj"] for p in parts]
    mask = [p for p in parts if p["mask"]]
    glow = [p for p in parts if p["glow"]]
    layers = {}

    def files(kind, dirs):
        return [f"{anim}/{kind}-{d:02d}-{f:02d}" for d in range(dirs) for f in range(n)]

    jobs = [("", "color", parts, False, False), ("-mask", "mask", mask, False, False),
            ("-light", "glow", glow, False, False), ("-shade", "shadow", parts, True, False)]
    if anim == "running_with_gun":
        jobs.append(("-flipped", "shadow", parts, True, True))
    for suffix, render_pass, members, half, mirror in jobs:
        if not members:
            continue
        box = bounds(c, members, joints, sheets, [(-y if mirror else y) for y in yaws], corners,
                     mirror=mirror, shadow=render_pass == "shadow")
        frame_spec = fit(box, half)
        kind = suffix[1:] or "body"
        name = anim + suffix
        art_pass = {"mask": "color"}.get(render_pass, render_pass)
        parts_meta[name] = {"files": files(kind, len(yaws)), "frame": frame_spec["frame"],
                            "shift": frame_spec["shift"], "line_length": n,
                            "passes": [art_pass], "scale": 1 if half else 0.5,
                            "anim": anim, "layer": render_pass if not mirror else "flipped_shadow"}
        layers[render_pass if not mirror else "flipped_shadow"] = name
        visible = [p["obj"] for p in members]
        holdout = [o for o in objs if o not in visible] if render_pass == "mask" else []
        if render_pass == "glow":
            visible = objs  # the rest renders black and hides glow behind it
        shooter.setup(render_pass, visible, holdout)
        shooter.camera(frame_spec)
        t1 = time.time()
        for d, yaw in enumerate(yaws):
            shooter.turn(-yaw if mirror else yaw, mirror)
            for f in range(n):
                c.apply(joints[f], sheets[f])
                shooter.shoot(f"{anim}/{kind}-{d:02d}-{f:02d}-{art_pass}")
        print(f"[character] {c.look.key} {c.stage} {anim}{suffix}: {len(yaws) * n} frames "
              f"{time.time() - t1:.0f}s", flush=True)
    shooter.turn(0)
    return {"frames": n, "directions": len(yaws), "speed": spec["speed"], "layers": layers,
            "flight": spec["flight"]}


def render(stage, m):
    """FAMILY["render"]: every animation of the stage."""
    c = m.character
    shooter = Shooter(stage, c)
    wanted = os.environ.get("CHARACTER_ANIMS")
    names = list(cycles.GROUND) + (list(cycles.FLIGHT) if c.stage in c.look.flight else [])
    if wanted:
        names = [n for n in names if n in wanted.split(",")]
    parts_meta, anims = {}, {}
    old = os.path.join(stage.out, "frames.json")
    if wanted and os.path.exists(old):  # keep the animations not rendered this time
        with open(old, encoding="utf-8") as f:
            previous = json.load(f)
        parts_meta.update(previous.get("parts", {}))
        anims.update(previous.get("anims", {}))
    for anim in names:
        for k in [k for k, v in parts_meta.items() if v.get("anim") == anim]:
            del parts_meta[k]
        anims[anim] = render_anim(shooter, c, anim, parts_meta)
    return {"parts": parts_meta, "anims": anims, "look": c.look.key, "stage": c.stage}


def family(look):
    """The FAMILY dict of a look (see kit.py): stages are its tiers."""
    def build(m):
        c = Character(m, look)
        m.character = c
        look.build(c)
        joints = rig.solve(cycles.ANIMS["idle"]["pose"](0))  # the icon pose, props hidden
        joints["gun"] = joints["tool"] = joints["chest"]
        c.apply(joints)
        for part in c.parts:
            if part["joint"] in ("gun", "tool") or part["when"] == "flight":
                part["obj"].hide_render = True
    return {"key": look.key, "build": build, "render": render, "tiers": look.stages,
            "icon_view": look.icon_view}
