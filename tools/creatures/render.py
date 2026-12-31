"""Renders a rigged 3D creature into Factorio-style frames (run inside Blender).

Usage (normally through tools/creatures/make.py):
  blender --background --factory-startup --python tools/creatures/render.py -- <creature> [--probe] [--quick] [--only <animation>]

Reads tools/creatures/creatures.json, imports the model found under
art-sources/<creature>/ (any depth), and writes one PNG per direction and
frame to tools/creatures/build/<creature>/<animation>/<pass>/dDD_fFF.png:
  color   the lit creature, recoloured with the creature's palette
  shadow  its shadow alone on a transparent ground (sun from the top left)
  glow    the glowing parts on black (Factorio additive glow layer)

Projection: Factorio draws the ground without foreshortening and heights
straight up. An orthographic camera pitched 45 degrees does that once the
world is stretched by sqrt(2) on Y and Z, so the creature, its ground and its
shadow live under a stretched empty. 64 px per tile (sprites use scale 0.5).
Direction 0 faces north (up the screen), then clockwise in 16 steps.

--probe lists the actions and the model size, and renders direction 0 of the
first frame of each animation to build/<creature>/probe/, to check facing,
size and palette before a full render. --quick renders 4 directions only.
--resume keeps the frames already rendered (after an interrupted render).
--pass renders one pass only (color, shadow or glow).
--gpu renders on the graphics card (OptiX), several times faster.
"shadow_frame" in creatures.json: a wider picture for the shadow pass, which
reaches further than the body (a shadow cut at the edge shows in game).
"""

import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCES = os.path.join(os.path.dirname(os.path.dirname(HERE)), "art-sources")
PX_PER_TILE = 64
DIRECTIONS = 16


# ---------------------------------------------------------------- arguments

def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        sys.exit("usage: blender -b -P render.py -- <creature> [--probe] [--quick]")
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    single = argv[argv.index("--pass") + 1] if "--pass" in argv else None
    return argv[0], "--probe" in argv, "--quick" in argv, only, "--resume" in argv, single


# -------------------------------------------------------------------- scene

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    if "--gpu" in sys.argv:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
        scene.cycles.device = "GPU"
        scene.cycles.denoiser = "OPTIX"  # the default one runs on the processor, 5 s a frame
        scene.render.use_persistent_data = True
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_percentage = 100
    return scene


def import_model(folder, wanted=None):
    files = sorted(os.path.join(root, f) for root, _, names in os.walk(folder) for f in names)
    if wanted:
        files = [os.path.join(folder, wanted)]
    for ext in (".glb", ".gltf", ".fbx", ".blend"):
        for path in files:
            if path.lower().endswith(ext):
                before = set(bpy.data.objects)
                if ext in (".glb", ".gltf"):
                    bpy.ops.import_scene.gltf(filepath=path)
                elif ext == ".fbx":
                    bpy.ops.import_scene.fbx(filepath=path)
                else:
                    with bpy.data.libraries.load(path, link=False) as (src, dst):
                        dst.objects = src.objects
                        dst.actions = src.actions
                    for obj in dst.objects:
                        if obj and obj.type in ("MESH", "ARMATURE", "EMPTY"):
                            bpy.context.scene.collection.objects.link(obj)
                print("imported", path)
                return [o for o in bpy.data.objects if o not in before and o.name in bpy.context.scene.objects]
    sys.exit("no .glb/.gltf/.fbx/.blend model in " + folder)


def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


# --------------------------------------------------------------- animation

def armatures(objects):
    return [o for o in objects if o.type == "ARMATURE"]


def find_action(key):
    matches = [a for a in bpy.data.actions if a.name == key]
    matches = matches or [a for a in bpy.data.actions if key.lower() in a.name.lower()]
    if not matches:
        sys.exit(f"no action matching '{key}'; actions: {[a.name for a in bpy.data.actions]}")
    return matches[0]


def play(rigs, action):
    for rig in rigs:
        data = rig.animation_data or rig.animation_data_create()
        for track in data.nla_tracks:
            track.mute = True
        data.action = action
        if hasattr(data, "action_slot") and data.action_slot is None and len(action.slots) > 0:
            data.action_slot = action.slots[0]


def frame_times(action, count, mode, window=None):
    start, end = action.frame_range
    if window:
        start, end = window
    if mode == "once":  # death: the last frame is the final pose
        return [start + (end - start) * k / max(count - 1, 1) for k in range(count)]
    return [start + (end - start) * k / count for k in range(count)]  # loops


def set_time(scene, t):
    scene.frame_set(int(math.floor(t)), subframe=t - math.floor(t))


# ------------------------------------------------------------------ framing

def world_bounds(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for obj in objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        for v in mesh.vertices:
            p = evaluated.matrix_world @ v.co
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
        evaluated.to_mesh_clear()
    return lo, hi


# ---------------------------------------------------------------- materials
# Every material becomes: texture luminance -> body palette (lit), and the
# brightest part -> glow colour. A "glow pass" value switches the output.

def ramp(nodes, stops):
    node = nodes.new("ShaderNodeValToRGB")
    elements = node.color_ramp.elements
    while len(elements) > len(stops):
        elements.remove(elements[-1])
    while len(elements) < len(stops):
        elements.new(0.5)
    for element, (pos, rgb) in zip(elements, stops):
        element.position = pos
        element.color = (rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, 1)
    return node


def math_node(nodes, links, operation, a, b=None):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    for socket, value in ((node.inputs[0], a), (node.inputs[1], b)):
        if value is None:
            continue
        if isinstance(value, (int, float)):
            socket.default_value = value
        else:
            links.new(value, socket)
    return node.outputs[0]


def procedural_luminance(nodes, links, cracks, target):
    """For models without a texture: mottled plates (noise) split by bright
    cracks (Voronoi cell edges), on the UV map so the pattern follows the
    animation. `cracks`: {"scale", "width", "noise"}."""
    uv = nodes.new("ShaderNodeTexCoord").outputs["UV"]
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = cracks.get("noise", 12)
    noise.inputs["Detail"].default_value = 6
    links.new(uv, noise.inputs["Vector"])
    voronoi = nodes.new("ShaderNodeTexVoronoi")
    voronoi.feature = "DISTANCE_TO_EDGE"
    voronoi.inputs["Scale"].default_value = cracks.get("scale", 18)
    links.new(uv, voronoi.inputs["Vector"])
    # crack = 1 on a cell edge, 0 past `width`
    edge = math_node(nodes, links, "DIVIDE", voronoi.outputs["Distance"], cracks.get("width", 0.06))
    crack = math_node(nodes, links, "SUBTRACT", 1.0, math_node(nodes, links, "MINIMUM", edge, 1.0))
    plates = math_node(nodes, links, "MULTIPLY", noise.outputs["Fac"], 0.75)
    links.new(math_node(nodes, links, "MAXIMUM", plates, crack), target)


def restyle_material(material, look, albedo=None):
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    principled = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    outputs = [n for n in nodes if n.type == "OUTPUT_MATERIAL"] or [nodes.new("ShaderNodeOutputMaterial")]

    luminance = nodes.new("ShaderNodeRGBToBW")
    base = principled.inputs["Base Color"] if principled else None
    if look.get("cracks"):
        procedural_luminance(nodes, links, look["cracks"], luminance.inputs[0])
    elif albedo:
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = bpy.data.images.load(albedo, check_existing=True)
        links.new(texture.outputs[0], luminance.inputs[0])
    elif base is not None and base.is_linked:
        links.new(base.links[0].from_socket, luminance.inputs[0])
    else:
        color = base.default_value if base is not None else (0.5, 0.5, 0.5, 1)
        luminance.inputs[0].default_value = color

    gamma = nodes.new("ShaderNodeMath")
    gamma.operation = "POWER"
    gamma.inputs[1].default_value = look.get("gamma", 1.0)
    links.new(luminance.outputs[0], gamma.inputs[0])

    # luminance range of the texture spread over the palette
    spread = nodes.new("ShaderNodeMapRange")
    spread.inputs["From Min"].default_value, spread.inputs["From Max"].default_value = look.get("range", (0, 1))
    spread.clamp = True
    links.new(gamma.outputs[0], spread.inputs["Value"])

    body = ramp(nodes, look["body"])
    glow = ramp(nodes, look["glow"])
    links.new(spread.outputs["Result"], body.inputs[0])
    links.new(spread.outputs["Result"], glow.inputs[0])

    surface = nodes.new("ShaderNodeBsdfPrincipled")
    surface.inputs["Roughness"].default_value = look.get("roughness", 0.55)
    links.new(body.outputs[0], surface.inputs["Base Color"])
    emission = nodes.new("ShaderNodeEmission")
    links.new(glow.outputs[0], emission.inputs[0])
    lit = nodes.new("ShaderNodeAddShader")
    emission_lit = nodes.new("ShaderNodeEmission")
    links.new(glow.outputs[0], emission_lit.inputs[0])
    emission_lit.inputs[1].default_value = look.get("glow_in_color", 0.6)
    links.new(surface.outputs[0], lit.inputs[0])
    links.new(emission_lit.outputs[0], lit.inputs[1])

    switch = nodes.new("ShaderNodeMixShader")
    switch.name = "duo_glow_switch"
    links.new(lit.outputs[0], switch.inputs[1])
    links.new(emission.outputs[0], switch.inputs[2])
    for output in outputs:  # old files may have one output per render engine
        for link in list(output.inputs["Surface"].links):
            links.remove(link)
        links.new(switch.outputs[0], output.inputs["Surface"])


def set_glow_pass(on):
    for material in bpy.data.materials:
        if material.node_tree and "duo_glow_switch" in material.node_tree.nodes:
            material.node_tree.nodes["duo_glow_switch"].inputs[0].default_value = 1.0 if on else 0.0


# ------------------------------------------------------------------- render

class Rig:
    def __init__(self, scene, config, objects):
        self.scene = scene
        self.config = config

        # stretched world > direction > normalised model
        self.stretch = empty("duo_stretch")
        self.stretch.scale = (1, math.sqrt(2), math.sqrt(2))
        self.turn = empty("duo_turn", self.stretch)
        self.roll = empty("duo_roll", self.turn)  # extra roll for deaths, around the body centre
        self.norm = empty("duo_norm", self.roll)
        excluded = set(config.get("exclude", []))
        for obj in list(objects):
            if obj.name in excluded:
                bpy.data.objects.remove(obj)
                objects.remove(obj)
        meshes = [o for o in objects if o.type == "MESH"]
        self.meshes = meshes
        for obj in objects:
            if obj.parent is None:
                obj.parent = self.norm

        rest = config["animations"].get("run")
        play(armatures(objects), find_action(rest["action"]))
        set_time(scene, find_action(rest["action"]).frame_range[0])
        # measured in the unstretched world, then stretched for the projection
        self.stretch.scale = (1, 1, 1)
        bpy.context.view_layer.update()
        lo, hi = world_bounds(meshes)
        self.stretch.scale = (1, math.sqrt(2), math.sqrt(2))
        size = max(hi.x - lo.x, hi.y - lo.y)
        factor = config["length"] / size
        self.norm.scale = (factor, factor, factor)
        centre = (hi.z - lo.z) / 2 * factor
        self.roll.location = (0, 0, centre)
        self.norm.location = (-(lo.x + hi.x) / 2 * factor, -(lo.y + hi.y) / 2 * factor, -lo.z * factor - centre)
        self.rigs = armatures(objects)
        print(f"model size {size:.3f} units, height {hi.z - lo.z:.3f} -> scale {factor:.4f}")

        ground = bpy.data.meshes.new("duo_ground")
        ground.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
        self.ground = bpy.data.objects.new("duo_ground", ground)
        scene.collection.objects.link(self.ground)
        self.ground.parent = self.stretch
        self.ground.is_shadow_catcher = True

        sun_data = bpy.data.lights.new("duo_sun", "SUN")
        sun_data.energy = config.get("sun", 4.0)
        sun_data.angle = math.radians(config.get("sun_softness", 8))
        self.sun = bpy.data.objects.new("duo_sun", sun_data)
        scene.collection.objects.link(self.sun)
        travel = Vector(config.get("sun_direction", (0.7, -0.25, -0.7))).normalized()
        self.sun.rotation_euler = travel.to_track_quat("-Z", "Y").to_euler()

        world = bpy.data.worlds.new("duo_world")
        world.use_nodes = True
        self.background = world.node_tree.nodes["Background"]
        scene.world = world

        camera_data = bpy.data.cameras.new("duo_camera")
        camera_data.type = "ORTHO"
        width, height = config["frame"]
        camera_data.ortho_scale = max(width, height) / PX_PER_TILE
        self.camera = bpy.data.objects.new("duo_camera", camera_data)
        scene.collection.objects.link(self.camera)
        self.camera.location = (0, -30, 30)
        self.camera.rotation_euler = (math.radians(45), 0, 0)
        scene.camera = self.camera
        scene.render.resolution_x, scene.render.resolution_y = width, height

        for material in {s.material for o in meshes for s in o.material_slots if s.material}:
            albedo = config["look"].get("albedo")
            restyle_material(material, config["look"], albedo and os.path.join(SOURCES, config["name"], albedo))

    def setup_pass(self, name):
        scene = self.scene
        glow = name == "glow"
        shadow = name == "shadow"
        set_glow_pass(glow)
        for obj in self.meshes:
            obj.visible_camera = not shadow
        self.ground.hide_render = not shadow
        self.sun.hide_render = glow
        self.background.inputs[1].default_value = 0.0 if glow else self.config.get("ambient", 0.35)
        scene.render.film_transparent = not glow
        width, height = self.config.get("shadow_frame", self.config["frame"]) if shadow else self.config["frame"]
        self.camera.data.ortho_scale = max(width, height) / PX_PER_TILE
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.cycles.samples = self.config.get("samples", {}).get(name, {"color": 48, "shadow": 16, "glow": 16}[name])

    def face(self, direction):
        yaw = self.config.get("yaw_offset", 0.0) - direction * 360.0 / DIRECTIONS
        self.turn.rotation_euler = (0, 0, math.radians(yaw))

    def screen_shift(self, rig_object, bone):
        """Where the tail of `bone` is drawn, in tiles from the ground centre."""
        point = rig_object.matrix_world @ rig_object.pose.bones[bone].tail
        view = world_to_camera_view(self.scene, self.camera, point)
        width, height = self.scene.render.resolution_x, self.scene.render.resolution_y
        return [round((view.x - 0.5) * width / PX_PER_TILE, 4), round((0.5 - view.y) * height / PX_PER_TILE, 4)]

    def set_roll(self, degrees):
        self.roll.rotation_euler = (0, math.radians(degrees), 0)

    def render(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)


def main():
    name, probe, quick, only, resume, single = arguments()
    with open(os.path.join(HERE, "creatures.json"), encoding="utf-8") as f:
        config = json.load(f)[name]
    config["name"] = name
    scene = reset_scene()
    objects = import_model(os.path.join(SOURCES, name), config.get("model"))
    print("actions:", [(a.name, tuple(round(x, 1) for x in a.frame_range)) for a in bpy.data.actions])
    rig = Rig(scene, config, objects)
    out = os.path.join(HERE, "build", name)

    directions = [0] if probe else ([0, 4, 8, 12] if quick else range(DIRECTIONS))
    passes = ["color"] if probe else [single] if single else ["color", "shadow", "glow"]
    for animation, spec in config["animations"].items():
        if only and animation != only:
            continue
        action = find_action(spec["action"])
        play(rig.rigs, action)
        times = frame_times(action, spec["frames"], spec.get("mode", "loop"), spec.get("window"))
        if probe:
            times = times[:1]
        # "mouth_bone": where projectiles leave from, per direction, at "mouth_at" of the animation
        if spec.get("mouth_bone") and not probe:
            set_time(scene, times[int(spec.get("mouth_at", 0.6) * (len(times) - 1))])
            mouth = {}
            for direction in directions:
                rig.face(direction)
                bpy.context.view_layer.update()
                mouth[direction] = rig.screen_shift(rig.rigs[0], spec["mouth_bone"])
            os.makedirs(os.path.join(out, animation), exist_ok=True)
            with open(os.path.join(out, animation, "mouth.json"), "w", encoding="utf-8") as f:
                json.dump(mouth, f)
        for render_pass in passes:
            rig.setup_pass(render_pass)
            # "directions": only these (e.g. [8] for an animation always seen facing south)
            for direction in ([0] if probe else spec.get("directions", directions)):
                rig.face(direction)
                for index, t in enumerate(times):
                    set_time(scene, t)
                    # "roll": degrees the body turns over on its long axis by the end (a beetle on its back)
                    progress = index / max(len(times) - 1, 1)
                    rig.set_roll(spec.get("roll", 0) * progress * progress * (3 - 2 * progress))
                    folder = os.path.join(out, "probe") if probe else os.path.join(out, animation, render_pass)
                    file = f"{animation}.png" if probe else f"d{direction:02d}_f{index:02d}.png"
                    if resume and os.path.isfile(os.path.join(folder, file)):
                        continue
                    rig.render(os.path.join(folder, file))
    print("done:", out)


main()
