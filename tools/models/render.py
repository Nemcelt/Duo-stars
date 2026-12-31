"""Renders the mod's procedural 3D models (run inside Blender).

Usage (normally through tools/models/make.py):
  blender --background --factory-startup --python tools/models/render.py -- [model ...]

Every model is built from code below (no model files): metals, glass and
glowing parts are Blender materials, lit like Factorio's art (sun from the top
left, soft sky). Writes to tools/models/build/:
  icons/<model>.png              512 px, transparent, seen from above at an angle
  entity/<model>/<pass>.png      buildings only: color, shadow and glow passes,
                                 seen with Factorio's projection (64 px per tile)

Projection (as in tools/creatures/render.py): Factorio draws the ground without
foreshortening and heights straight up. An orthographic camera pitched 45
degrees does that once the world is stretched by sqrt(2) on Y and Z.
Model units are tiles; the building faces south (-Y).
"""

import math
import re
import os
import sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
PX_PER_TILE = 64  # high resolution sprites: 64 px per tile, drawn at scale 0.5
ICON_SIZE = 512

# Building frames: size in pixels and where the frame centre is from the
# building centre, in tiles (the Factorio sprite shift). Read by make.py too.
BUILDINGS = {
    # scale: the model is built 3 tiles wide, the building is 2x2.
    "alloy-furnace": {"frame": (320, 384), "shift": (0.5, -0.8), "scale": 2 / 3},
    # Lumen: the Prism (3x3), the flux lantern (2x2), crystal clusters and shards.
    "prism": {"frame": (352, 416), "shift": (0.5, -1.25)},
    "flux-lantern": {"frame": (224, 320), "shift": (0.4, -1.0)},
}
# Cendre, Ion, Muta, Givre: a building (3x3) and a generator (2x2) each.
for _key in ("ash-crucible", "ion-coil", "mutation-vat", "cryo-forge"):
    BUILDINGS[_key] = {"frame": (352, 416), "shift": (0.5, -1.25)}
for _key in ("ember-hearth", "ion-dynamo", "spore-burner", "methane-engine"):
    BUILDINGS[_key] = {"frame": (224, 320), "shift": (0.4, -1.0)}
for _k in range(1, 5):
    BUILDINGS[f"light-crystal-cluster-{_k}"] = {"frame": (192, 256), "shift": (0, -0.9)}
    BUILDINGS[f"light-crystal-shards-{_k}"] = {"frame": (96, 96), "shift": (0, -0.2)}


# ---------------------------------------------------------------- scene

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = True
    scene.cycles.samples = 64
    scene.render.film_transparent = True
    scene.cycles.film_transparent_glass = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.resolution_percentage = 100
    use_gpu(scene)
    return scene


def use_gpu(scene):
    """Cycles on the graphics card (OptiX, else CUDA) unless DUO_CPU is set;
    reset_scene's factory settings reset the preference each time."""
    if os.environ.get("DUO_CPU"):
        return
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        devices = [d for d in prefs.devices if d.type == kind]
        if devices:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return


def sky(strength=1.0):
    """Darker below the horizon, bright above: metals get something to reflect."""
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = nodes["Background"]
    coords = nodes.new("ShaderNodeTexCoord")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.06, 0.06, 0.07, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.85, 0.88, 0.95, 1)
    remap = nodes.new("ShaderNodeMapRange")
    remap.inputs[1].default_value = -1
    remap.inputs[2].default_value = 1
    links.new(coords.outputs["Normal"], separate.inputs[0])
    links.new(separate.outputs["Z"], remap.inputs[0])
    links.new(remap.outputs[0], ramp.inputs[0])
    links.new(ramp.outputs[0], background.inputs[0])
    background.inputs[1].default_value = strength
    bpy.context.scene.world = world
    return background


def fill(centre, radius):
    """Soft light from the front left: highlights on edges facing the viewer."""
    data = bpy.data.lights.new("fill", "AREA")
    data.energy = 60 * radius * radius
    data.size = radius * 2
    obj = bpy.data.objects.new("fill", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = centre + Vector((-2.5, -3.0, 2.5)) * radius
    obj.rotation_euler = (centre - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def sun(energy=4.0, travel=(0.7, -0.25, -0.7), softness=6):
    data = bpy.data.lights.new("sun", "SUN")
    data.energy = energy
    data.angle = math.radians(softness)
    obj = bpy.data.objects.new("sun", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = Vector(travel).normalized().to_track_quat("-Z", "Y").to_euler()
    return obj


# ---------------------------------------------------------------- materials

MATERIALS = {}


def material(name, color, metallic=0.0, roughness=0.5, glow=None, transmission=0.0, noise=0.0, cold=None,
             emit=None, film=0.0, coat=None, veins=None, even=None):
    """`glow`: emission colour of glowing parts of buildings. They are drawn
    cold (`cold` colour) in the colour pass and lit in the glow pass;
    `even`: lit evenly at that strength, without the crust of molten metal.
    `emit`: (colour, strength) of a part that always glows (icons).
    `noise` adds grime; `film` is a thin film thickness in nm (iridescence);
    `coat`: tint of a clear coat (a metal with a sheen of another colour);
    `veins`: colour of veins running through the metal (an alloy of two metals)."""
    if name in MATERIALS:
        return MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Transmission Weight"].default_value = transmission
    if transmission:
        bsdf.inputs["IOR"].default_value = 1.45
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*emit[0], 1)
        bsdf.inputs["Emission Strength"].default_value = emit[1]
    if veins:
        texture = nodes.new("ShaderNodeTexNoise")
        texture.inputs["Scale"].default_value = 7
        texture.inputs["Detail"].default_value = 3
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.52
        ramp.color_ramp.elements[0].color = (*color, 1)
        ramp.color_ramp.elements[1].position = 0.6
        ramp.color_ramp.elements[1].color = (*veins, 1)
        links.new(texture.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    if coat:
        bsdf.inputs["Coat Weight"].default_value = 1.0
        bsdf.inputs["Coat Tint"].default_value = (*coat, 1)
        bsdf.inputs["Coat Roughness"].default_value = 0.1
    if film:
        bsdf.inputs["Thin Film Thickness"].default_value = film
        bsdf.inputs["Thin Film IOR"].default_value = 1.6
    if noise:
        texture = nodes.new("ShaderNodeTexNoise")
        texture.inputs["Scale"].default_value = 18
        texture.inputs["Detail"].default_value = 6
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = tuple(c * (1 - noise) for c in color) + (1,)
        ramp.color_ramp.elements[1].color = tuple(min(1, c * (1 + noise * 0.4)) for c in color) + (1,)
        links.new(texture.outputs["Fac"], ramp.inputs[0])
        links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.15
        links.new(texture.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    output = nodes["Material Output"]
    # Pass switch: 0 = colour pass, 1 = glow pass (glowing parts emit, the rest is black).
    switch = nodes.new("ShaderNodeValue")
    switch.name = "glow_switch"
    switch.outputs[0].default_value = 0.0
    black = nodes.new("ShaderNodeEmission")
    black.inputs["Color"].default_value = (0, 0, 0, 1)
    lit = black
    if glow:
        bsdf.inputs["Base Color"].default_value = (*(cold or (0.12, 0.05, 0.03)), 1)
        lit = nodes.new("ShaderNodeEmission")
        lit.inputs["Color"].default_value = (*glow, 1)
        # molten metal: brighter veins under a darker crust
        crust = nodes.new("ShaderNodeTexNoise")
        crust.inputs["Scale"].default_value = 9
        crust.inputs["Detail"].default_value = 4
        level = nodes.new("ShaderNodeMapRange")
        level.inputs[1].default_value = 0.35
        level.inputs[2].default_value = 0.7
        level.inputs[3].default_value = even or 0.25
        level.inputs[4].default_value = even or 0.9
        links.new(crust.outputs["Fac"], level.inputs[0])
        links.new(level.outputs[0], lit.inputs["Strength"])
    mix = nodes.new("ShaderNodeMixShader")
    links.new(switch.outputs[0], mix.inputs[0])
    links.new(bsdf.outputs[0], mix.inputs[1])
    links.new(lit.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    MATERIALS[name] = mat
    return mat


def bricks():
    mat = material("brick", (0.45, 0.24, 0.16), 0.0, 0.85)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    texture = nodes.new("ShaderNodeTexBrick")
    texture.inputs["Color1"].default_value = (0.50, 0.25, 0.16, 1)
    texture.inputs["Color2"].default_value = (0.36, 0.18, 0.12, 1)
    texture.inputs["Mortar"].default_value = (0.22, 0.20, 0.18, 1)
    texture.inputs["Scale"].default_value = 3.5
    texture.inputs["Mortar Size"].default_value = 0.025
    coords = nodes.new("ShaderNodeTexCoord")
    upright = nodes.new("ShaderNodeMapping")  # courses run horizontally on the walls
    upright.inputs["Rotation"].default_value = (math.pi / 2, 0, 0)
    links.new(coords.outputs["Object"], upright.inputs["Vector"])
    links.new(upright.outputs["Vector"], texture.inputs["Vector"])
    links.new(texture.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.4
    links.new(texture.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], nodes["Principled BSDF"].inputs["Normal"])
    return mat


def hazard():
    """Yellow and black diagonal stripes."""
    mat = material("hazard", (0.95, 0.68, 0.05), 0.0, 0.5)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    wave = nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 0
    coords = nodes.new("ShaderNodeTexCoord")
    links.new(coords.outputs["Object"], wave.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (0.03, 0.03, 0.03, 1)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (0.95, 0.68, 0.05, 1)
    links.new(wave.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs[0], nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def glow_pass(on):
    for mat in bpy.data.materials:
        if mat.node_tree and "glow_switch" in mat.node_tree.nodes:
            mat.node_tree.nodes["glow_switch"].outputs[0].default_value = 1.0 if on else 0.0


def palette():
    return {
        "steel": material("steel", (0.42, 0.44, 0.47), 0.9, 0.38, noise=0.25),
        "dark_steel": material("dark_steel", (0.13, 0.14, 0.16), 0.8, 0.5, noise=0.3),
        "stone": material("stone", (0.36, 0.33, 0.30), 0.0, 0.9, noise=0.5),
        "brick": bricks(),
        "hazard": hazard(),
        "copper": material("copper", (0.86, 0.42, 0.24), 1.0, 0.32, noise=0.15),
        "bronze": material("bronze", (0.92, 0.62, 0.30), 1.0, 0.33, noise=0.15),
        "tin": material("tin", (0.74, 0.76, 0.78), 1.0, 0.28, noise=0.1),
        "lead": material("lead", (0.33, 0.35, 0.40), 0.7, 0.55, noise=0.3),
        "gold": material("gold", (1.0, 0.72, 0.30), 1.0, 0.22),
        "glass": material("glass", (0.55, 0.82, 0.86), 0.0, 0.05, transmission=0.8),
        "black": material("black", (0.03, 0.03, 0.035), 0.0, 0.4),
        "solder": material("solder", (0.70, 0.72, 0.74), 1.0, 0.3),
        "yellow": material("yellow", (0.95, 0.70, 0.08), 0.0, 0.45),
        "white": material("white", (0.85, 0.85, 0.82), 0.0, 0.55),
        "titanium": material("titanium", (0.36, 0.38, 0.43), 1.0, 0.35, noise=0.2),
        "silver": material("silver", (0.92, 0.93, 0.95), 1.0, 0.18),
        "mutanium": material("mutanium", (0.30, 0.08, 0.45), 0.3, 0.3, emit=((0.62, 0.15, 1.0), 0.7)),
        "cryonite": material("cryonite", (0.15, 0.70, 1.0), 0.0, 0.05, transmission=0.5, emit=((0.1, 0.7, 1.0), 0.45)),
        "titacier": material("titacier", (0.25, 0.38, 0.62), 1.0, 0.25, noise=0.15),
        "argenfer": material("argenfer", (0.85, 0.85, 0.82), 1.0, 0.2, noise=0.6),
        "goldanium": material("goldanium", (1.0, 0.80, 0.38), 1.0, 0.3, veins=(0.62, 0.30, 1.0)),
        "cryolithe": material("cryolithe", (0.45, 0.85, 1.0), 0.0, 0.06, transmission=0.5, emit=((0.2, 0.75, 1.0), 0.3)),
        "duo_blue": material("duo_blue", (0.16, 0.28, 0.85), 1.0, 0.25),
        "star": material("star", (1.0, 0.92, 0.6), 0.0, 0.3, emit=((1.0, 0.85, 0.45), 3.0)),
        "molten": material("molten", (0.1, 0.05, 0.03), 0.0, 0.8, glow=(1.0, 0.36, 0.05), cold=(0.16, 0.06, 0.03)),
    }


# ---------------------------------------------------------------- shapes

ROOT = {}


def finish(obj, mat, bevel=0.0, smooth=False):
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
    if smooth:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
        except Exception:
            bpy.ops.object.shade_smooth()
        obj.select_set(False)
    if "root" in ROOT:
        obj.parent = ROOT["root"]
    return obj


def box(size, location, mat, bevel=0.02, rotation=(0, 0, 0), taper=1.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.scale = size
    if taper != 1.0:  # narrower top face (ingots)
        for v in obj.data.vertices:
            if v.co.z > 0:
                v.co.x *= taper
                v.co.y *= taper
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat, bevel)


def cylinder(radius, depth, location, mat, rotation=(0, 0, 0), vertices=48, bevel=0.01):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=location, rotation=rotation, vertices=vertices)
    return finish(bpy.context.active_object, mat, bevel, smooth=True)


def cone(r1, r2, depth, location, mat, rotation=(0, 0, 0), vertices=48):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=location, rotation=rotation, vertices=vertices)
    return finish(bpy.context.active_object, mat, 0.01, smooth=True)


def torus(major, minor, location, mat, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=location, rotation=rotation,
                                     major_segments=48, minor_segments=12)
    return finish(bpy.context.active_object, mat, smooth=True)


def sphere(radius, location, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=location, segments=48, ring_count=24)
    obj = bpy.context.active_object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat, smooth=True)


def prism(outline, holes_radius, z0, z1, location, mat, rotation=(0, 0, 0), bevel=0.01):
    """Extruded ring: `outline` points (x, y) outside, a round hole of
    `holes_radius` inside (0 for none), from z0 to z1."""
    mesh = bpy.data.meshes.new("prism")
    bm = bmesh.new()
    n = len(outline)
    rings = []
    for z in (z1, z0):
        outer = [bm.verts.new((x, y, z)) for x, y in outline]
        if holes_radius:
            inner = [bm.verts.new((holes_radius * math.cos(math.atan2(y, x)), holes_radius * math.sin(math.atan2(y, x)), z))
                     for x, y in outline]
        else:
            inner = None
        rings.append((outer, inner))
    (top_o, top_i), (bot_o, bot_i) = rings
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot_o[i], bot_o[j], top_o[j], top_o[i]))
        if holes_radius:
            bm.faces.new((top_o[i], top_o[j], top_i[j], top_i[i]))
            bm.faces.new((bot_i[i], bot_i[j], bot_o[j], bot_o[i]))
            bm.faces.new((top_i[i], top_i[j], bot_i[j], bot_i[i]))
    if not holes_radius:
        bm.faces.new(top_o)
        bm.faces.new(list(reversed(bot_o)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("prism", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = rotation
    return finish(obj, mat, bevel)


def gear_outline(teeth, r_out, r_root):
    points = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        step = 2 * math.pi / teeth
        for f, r in ((0.0, r_root), (0.18, r_out), (0.5, r_out), (0.68, r_root)):
            points.append((r * math.cos(a + f * step), r * math.sin(a + f * step)))
    return points


def circle(radius, n=48):
    return [(radius * math.cos(2 * math.pi * k / n), radius * math.sin(2 * math.pi * k / n)) for k in range(n)]


def gear(teeth, r_out, thickness, location, mat, rotation=(0, 0, 0), hole=0.25):
    r_root = r_out - 0.16 * r_out * 12 / max(teeth, 12) - 0.05
    obj = prism(gear_outline(teeth, r_out, r_root), r_out * hole, -thickness / 2, thickness / 2, location, mat, rotation, 0.018)
    return obj


# ---------------------------------------------------------------- models
# Each model builds its objects around the origin, in tiles.

def ingot(location, mat, rotation=0.0):
    box((0.62, 0.3, 0.16), location, mat, 0.025, (0, 0, rotation), taper=0.82)


def model_ingots(mat):
    def build_model(p):
        for x, y, z, r in ((-0.17, 0.1, 0.08, 0.0), (0.17, 0.1, 0.08, 0.0), (0.0, -0.22, 0.08, 0.0), (0.0, -0.05, 0.24, 0.2)):
            ingot((x, y, z), p[mat], r)
    return build_model


def star_points(r_out, r_in, n=5):
    return [((r_out if k % 2 == 0 else r_in) * math.cos(math.pi / 2 + k * math.pi / n),
             (r_out if k % 2 == 0 else r_in) * math.sin(math.pi / 2 + k * math.pi / n)) for k in range(2 * n)]


def model_duo_alloy(p):
    """Two ingots, gold and blue, joined by a star."""
    ingot((-0.17, 0.0, 0.08), p["goldanium"])
    ingot((0.17, 0.0, 0.08), p["duo_blue"])
    prism(star_points(0.2, 0.085), 0, 0, 0.05, (0, 0, 0.17), p["star"], (0.2, 0, 0.15), bevel=0.01)


def model_spool(wire):
    def build_model(p):
        cylinder(0.14, 0.62, (0, 0, 0), p["dark_steel"], rotation=(0, math.pi / 2, 0))
        for x in (-0.31, 0.31):
            cylinder(0.36, 0.05, (x, 0, 0), p["steel"], rotation=(0, math.pi / 2, 0))
        for k in range(9):  # wound wire, two layers
            x = -0.25 + k * 0.0625
            torus(0.2, 0.034, (x, 0, 0), p[wire], rotation=(0, math.pi / 2, 0))
            torus(0.265, 0.034, (x + 0.03, 0, 0), p[wire], rotation=(0, math.pi / 2, 0))
        cylinder(0.03, 0.4, (0.15, -0.32, -0.12), p[wire], rotation=(0.3, math.pi / 2, 0.5))
    return build_model


def model_gear(metal, teeth=14):
    def build_model(p):
        gear(teeth, 0.5, 0.14, (0, 0, 0), p[metal], hole=0.3)
        cylinder(0.2, 0.17, (0, 0, 0), p[metal])
        cylinder(0.11, 0.2, (0, 0, 0), p["black"])
    return build_model


def model_glass(p):
    for k in range(3):
        box((0.9, 0.62, 0.05), (0.04 * k - 0.04, -0.03 * k, 0.065 * k), p["glass"], 0.01, (0, 0, 0.12 * k - 0.1))


def model_lens(p):
    sphere(0.42, (0, 0, 0), p["glass"], scale=(1, 1, 0.28))
    torus(0.42, 0.045, (0, 0, 0), p["bronze"])


def model_cryonite_lens(p):
    sphere(0.4, (0, 0, 0), p["cryonite"], scale=(1, 1, 0.3))
    torus(0.42, 0.05, (0, 0, 0), p["titanium"])
    for k in range(3):  # claws holding the crystal
        a = 2 * math.pi * k / 3 + 0.5
        box((0.07, 0.14, 0.2), (0.44 * math.cos(a), 0.44 * math.sin(a), 0), p["titanium"], 0.02, (0, 0, a))


def model_silver_paste(p):
    cylinder(0.34, 0.36, (0, 0, 0), p["steel"])
    cylinder(0.31, 0.37, (0, 0, 0.005), p["dark_steel"])
    sphere(0.3, (0, 0, 0.17), p["silver"], scale=(1, 1, 0.3))
    box((0.07, 0.62, 0.02), (0.18, -0.18, 0.3), p["steel"], 0.01, (0.5, 0, 0.6))  # spatula


def model_mutanium_rod(p):
    for x, z in ((-0.12, 0), (0.12, 0), (0, 0.2)):
        cylinder(0.11, 1.0, (0, x, z), p["mutanium"], rotation=(0, math.pi / 2, 0))
    for x in (-0.3, 0.3):
        torus(0.24, 0.03, (x, 0, 0.07), p["dark_steel"], rotation=(0, math.pi / 2, 0))


def model_lead_shielding(p):
    box((0.95, 0.62, 0.22), (0, 0, 0), p["lead"], 0.03)
    box((0.95, 0.62, 0.22), (0.05, 0.02, 0.23), p["lead"], 0.03, (0, 0, 0.08))
    top = 0.345
    cylinder(0.2, 0.012, (0.05, 0.02, top), p["yellow"], vertices=48, bevel=0)
    cylinder(0.045, 0.02, (0.05, 0.02, top + 0.004), p["black"], vertices=24, bevel=0)
    for k in range(3):  # radiation sign
        a0 = math.pi / 2 + 2 * math.pi * k / 3 - math.pi / 6
        pts = [(0.065 * math.cos(a0 + t * math.pi / 3 / 8), 0.065 * math.sin(a0 + t * math.pi / 3 / 8)) for t in range(9)]
        pts += [(0.18 * math.cos(a0 + t * math.pi / 3 / 8), 0.18 * math.sin(a0 + t * math.pi / 3 / 8)) for t in range(8, -1, -1)]
        prism(pts, 0, 0, 0.012, (0.05, 0.02, top), p["black"], (0, 0, 0.08), bevel=0)


# Tier colours, as in lib/graphics.lua: 2 red, 3 blue, 4 green, 5 purple, 6 obsidian.
TIER_PAINT = {2: (0.85, 0.16, 0.10), 3: (0.10, 0.35, 0.90), 4: (0.15, 0.70, 0.20), 5: (0.55, 0.18, 0.85), 6: (0.022, 0.024, 0.032)}
# Frame beams and gears per tier.
FRAME_METALS = {2: ("steel", "bronze"), 3: ("steel", "bronze"), 4: ("titacier", "titanium"),
                5: ("argenfer", "goldanium"), 6: ("titacier", "silver")}


def model_frame(p, tier):
    paint = material(f"paint{tier}", TIER_PAINT[tier], 0.3, 0.45)
    beam, cog = (p[m] for m in FRAME_METALS[tier])
    s, t = 0.42, 0.06
    for x in (-s, s):
        for y in (-s, s):
            box((t, t, 2 * s + t), (x, y, 0), beam, 0.01)
    for z in (-s, s):
        for x in (-s, s):
            box((t, 2 * s, t), (x, 0, z), beam, 0.01)
        for y in (-s, s):
            box((2 * s, t, t), (0, y, z), beam, 0.01)
    for x in (-s, s):  # painted corner brackets
        for y in (-s, s):
            for z in (-s, s):
                box((0.13, 0.13, 0.13), (x, y, z), paint, 0.015)
    if tier == 6:  # the Duo alloy core: a glowing star
        prism(star_points(0.26, 0.11), 0, -0.04, 0.04, (0, 0, 0), p["star"], (math.pi / 2, 0, 0), bevel=0.015)
    else:
        gear(12, 0.26, 0.07, (0, 0, -0.1), cog, rotation=(math.pi / 2, 0, 0))
        gear(10, 0.18, 0.07, (0.24, 0.04, 0.12), cog, rotation=(math.pi / 2, 0, 0))
    if tier >= 3:
        for x in (-s, s):
            box((0.012, 2 * s, 2 * s), (x, 0, 0), p["glass"], 0)
        box((2 * s, 2 * s, 0.03), (0, 0, -s), p["white"], 0.01)
    if tier == 5:  # mutanium rods along the bottom
        for y in (-0.15, 0.15):
            cylinder(0.035, 0.8, (0, y, -s + 0.06), p["mutanium"], rotation=(0, math.pi / 2, 0))


PCB = {2: (0.42, 0.05, 0.04), 3: (0.03, 0.12, 0.42), 4: (0.03, 0.30, 0.08), 5: (0.26, 0.05, 0.40), 6: (0.04, 0.04, 0.05)}


def model_board(p, tier):
    pcb = material(f"pcb{tier}", PCB[tier], 0.0, 0.5)
    trace = p["gold"] if tier >= 5 else p["copper"]
    box((1.0, 0.72, 0.045), (0, 0, 0), pcb, 0.008)
    for k in range(7):  # gold contacts on the edge
        box((0.06, 0.09, 0.012), (-0.36 + k * 0.12, -0.33, 0.028), p["gold"], 0.003)
    for k in range(5):  # traces
        box((0.6, 0.016, 0.006), (0.05, -0.2 + k * 0.08, 0.025), trace, 0.0)
    box((0.26, 0.26, 0.05), (-0.18, 0.08, 0.045), p["black"], 0.01)
    box((0.16, 0.12, 0.04), (0.22, 0.12, 0.04), p["black"], 0.008)
    for k in range(6):  # chip pins
        box((0.02, 0.05, 0.01), (-0.28 + k * 0.04, -0.07, 0.03), p["solder"], 0)
        box((0.02, 0.05, 0.01), (-0.28 + k * 0.04, 0.23, 0.03), p["solder"], 0)
    for x, y in ((0.36, -0.12), (0.36, 0.0), (0.42, 0.26), (-0.42, 0.28)):
        cylinder(0.025, 0.03, (x, y, 0.035), p["silver"] if tier >= 5 else p["solder"], vertices=16, bevel=0)
    if tier >= 3:  # silicon die
        die = material("die", (0.25, 0.20, 0.55), 0.6, 0.15)
        box((0.18, 0.18, 0.015), (-0.18, 0.08, 0.075), die, 0.004)
    if tier >= 4:  # processor with a titanium heat spreader
        box((0.2, 0.2, 0.05), (0.22, 0.12, 0.08), p["titanium"], 0.01)
    if tier == 5:  # gold bond wires
        for k in range(4):
            cylinder(0.008, 0.2, (-0.25 + 0.05 * k, -0.06, 0.09), p["gold"], rotation=(math.pi / 2, 0, 0), vertices=8, bevel=0)
    if tier == 6:  # quantum core under a cryonite lens
        sphere(0.09, (-0.18, 0.08, 0.13), p["cryonite"], scale=(1, 1, 0.6))
    cylinder(0.05, 0.12, (0.3, -0.12, 0.08), material("capacitor", (0.15, 0.25, 0.55), 0.3, 0.4), vertices=24)


def model_alloy_furnace(p):
    """Two crucibles (copper and tin) pour into a casting furnace in the
    middle; ingots leave by the front. 3x3 tiles."""
    # base
    box((2.9, 2.9, 0.22), (0, 0, 0.11), p["stone"], 0.04)
    box((2.62, 2.62, 0.12), (0, 0, 0.28), p["dark_steel"], 0.03)
    for x in (-1.2, 1.2):
        for y in (-1.2, 1.2):
            cylinder(0.06, 0.06, (x, y, 0.37), p["steel"], vertices=16)
    # casting furnace: brick body, steel hood, glowing mouth
    box((1.3, 1.1, 1.15), (0, 0.05, 0.91), p["brick"], 0.05)
    box((1.42, 1.22, 0.12), (0, 0.05, 1.54), p["dark_steel"], 0.03)
    box((1.1, 0.9, 0.4), (0, 0.1, 1.78), p["steel"], 0.04, taper=0.7)
    for x in (-0.66, 0.66):  # steel corner posts
        for y in (-0.5, 0.6):
            box((0.1, 0.1, 1.25), (x, y, 0.96), p["steel"], 0.015)
    box((2.5, 0.08, 0.06), (0, -1.27, 0.37), p["hazard"], 0.01)  # hazard edge at the front
    box((0.62, 0.06, 0.38), (0, -0.5, 0.72), p["molten"], 0.02)
    box((0.78, 0.1, 0.08), (0, -0.52, 0.95), p["dark_steel"], 0.02)
    box((0.78, 0.1, 0.08), (0, -0.52, 0.5), p["dark_steel"], 0.02)
    # pouring channel to the front and fresh ingots
    box((0.26, 0.7, 0.1), (0, -0.85, 0.4), p["dark_steel"], 0.02)
    box((0.16, 0.66, 0.02), (0, -0.85, 0.46), p["molten"], 0)
    for k, (x, y) in enumerate(((0.55, -0.95), (0.85, -0.95), (0.7, -0.75))):
        box((0.26, 0.13, 0.08), (x, y, 0.38 + (0.08 if k == 2 else 0)), p["bronze"], 0.015, taper=0.82)
    # chimney
    cylinder(0.2, 2.5, (0, 0.75, 1.6), p["dark_steel"])
    for z in (1.0, 1.9, 2.7):
        torus(0.2, 0.03, (0, 0.75, z), p["steel"])
    cylinder(0.26, 0.1, (0, 0.75, 2.87), p["steel"])
    cylinder(0.17, 0.02, (0, 0.75, 2.92), p["black"])
    # the Duo stripes lit at work, along the front edge
    duo_lights.footing(box, duo_lights.pair(material, dull=True), 1.405, 0.235, ((0, 0, 2.3),), width=0.05, gap=0.07)
    # crucibles on legs, glowing metal inside, spouts towards the furnace
    for side, mat in ((-1, p["copper"]), (1, p["tin"])):
        x = side * 0.98
        y = 0.45
        for lx, ly in ((-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)):
            box((0.07, 0.07, 0.8), (x + lx, y + ly, 0.74), p["dark_steel"], 0.01)
        cone(0.34, 0.44, 0.85, (x, y, 1.52), mat)
        torus(0.44, 0.04, (x, y, 1.94), p["dark_steel"])
        cylinder(0.39, 0.02, (x, y, 1.955), p["molten"], bevel=0)
        torus(0.36, 0.035, (x, y, 1.25), p["dark_steel"])
        spout = Vector((-side * 0.55, -0.15, -0.25))
        mid = Vector((x, y, 1.85)) + spout / 2
        cylinder(0.07, spout.length, tuple(mid), mat, rotation=spout.to_track_quat("Z", "Y").to_euler())
    # pipes and a control box on the side
    box((0.3, 0.22, 0.4), (1.05, -0.75, 0.55), p["steel"], 0.03)
    box((0.12, 0.02, 0.08), (1.0, -0.865, 0.62), material("lamp", (0.2, 0.8, 0.3), 0.0, 0.3), 0.005)
    cylinder(0.07, 0.9, (-1.05, -0.55, 0.42), p["bronze"], rotation=(math.pi / 2, 0, 0))


# ---------------------------------------------------------------- Lumen
# Light crystals: pale, half clear, glowing gold from inside. In buildings
# they glow in the glow pass (drawn at night and while working); in icons
# they always shine.

def lumen_palette(p):
    p["lumen_crystal"] = material("lumen_crystal", (0.40, 0.30, 0.78), 0.0, 0.12, transmission=0.1,
                                  glow=(1.0, 0.74, 0.34), cold=(0.36, 0.27, 0.72), emit=((1.0, 0.70, 0.30), 0.25))
    p["lumen_core"] = material("lumen_core", (1.0, 0.9, 0.7), 0.0, 0.1,
                               glow=(1.0, 0.88, 0.58), cold=(0.86, 0.72, 0.46), emit=((1.0, 0.82, 0.5), 0.6))
    p["lumen_icon_crystal"] = material("lumen_icon_crystal", (0.40, 0.30, 0.80), 0.0, 0.1, transmission=0.1,
                                       emit=((1.0, 0.70, 0.30), 0.4))
    p["lumen_icon_light"] = material("lumen_icon_light", (1.0, 0.8, 0.45), 0.0, 0.2, emit=((1.0, 0.72, 0.30), 1.2))
    p["pearl"] = material("pearl", (0.42, 0.40, 0.52), 0.3, 0.4, noise=0.25, film=320)
    p["night_metal"] = material("night_metal", (0.16, 0.15, 0.22), 0.85, 0.4, noise=0.25)
    return p


def crystal(base, length, radius, tilt=0.0, yaw=0.0, mat=None):
    """Hexagonal crystal standing on `base`, leaning by `tilt` towards `yaw`."""
    direction = Vector((math.sin(tilt) * math.cos(yaw), math.sin(tilt) * math.sin(yaw), math.cos(tilt)))
    body = length * 0.78
    centre = Vector(base) + direction * (body / 2)
    rotation = direction.to_track_quat("Z", "Y").to_euler()
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=body, location=centre, rotation=rotation, vertices=6)
    finish(bpy.context.active_object, mat, 0.006)
    tip = Vector(base) + direction * (body + length * 0.11)
    bpy.ops.mesh.primitive_cone_add(radius1=radius, radius2=0, depth=length * 0.22, location=tip, rotation=rotation,
                                    vertices=6)
    finish(bpy.context.active_object, mat, 0.004)


def model_crystal_cluster(seed, small=False):
    """A cluster of light crystals growing from a pale rock."""
    def build_model(p):
        import random
        lumen_palette(p)
        rng = random.Random(seed)
        scale = 0.32 if small else 1.0
        if not small:
            for k in range(5):  # rock it grows from
                sphere(rng.uniform(0.25, 0.4), (rng.uniform(-0.45, 0.45), rng.uniform(-0.3, 0.3), 0.02), p["pearl"],
                       scale=(1.3, 1.0, 0.45))
        count = 4 if small else rng.randint(7, 10)
        for k in range(count):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(0, 0.45) * scale
            main = k == 0
            crystal((r * math.cos(a), r * math.sin(a), 0.05 * scale),
                    (rng.uniform(1.3, 1.9) if main else rng.uniform(0.5, 1.2)) * scale,
                    (rng.uniform(0.13, 0.17) if main else rng.uniform(0.06, 0.11)) * scale,
                    tilt=(rng.uniform(0, 0.15) if main else rng.uniform(0.25, 0.7)), yaw=a,
                    mat=p["lumen_crystal"])
    return build_model


def model_prism(p):
    """The Prism, 3x3: a great light crystal floats between four pearl
    pillars over a lens; burner doors at the front, flux trays around."""
    lumen_palette(p)
    octagon = [(1.42 * math.cos(math.pi / 8 + k * math.pi / 4), 1.42 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    prism(octagon, 0, 0, 0.24, (0, 0, 0), p["night_metal"], bevel=0.03)
    inner = [(1.15 * math.cos(math.pi / 8 + k * math.pi / 4), 1.15 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    prism(inner, 0, 0.24, 0.36, (0, 0, 0), p["pearl"], bevel=0.02)
    # lens dish under the crystal
    cylinder(0.62, 0.08, (0, 0.1, 0.42), p["titanium"])
    sphere(0.55, (0, 0.1, 0.47), p["lumen_core"], scale=(1, 1, 0.12))
    # four pillars with crystal caps and arms holding the ring
    for x, y in ((-0.95, -0.85), (0.95, -0.85), (-0.95, 1.05), (0.95, 1.05)):
        box((0.26, 0.26, 1.9), (x, y, 1.3), p["pearl"], 0.04, taper=0.8)
        box((0.32, 0.32, 0.12), (x, y, 0.42), p["night_metal"], 0.02)
        crystal((x, y, 2.25), 0.5, 0.09, mat=p["lumen_crystal"])
        arm = Vector((-x, 0.1 - y, 0)) * 0.55
        mid = Vector((x, y, 1.95)) + arm / 2
        cylinder(0.035, arm.length, tuple(mid), p["titanium"], rotation=arm.to_track_quat("Z", "Y").to_euler(), vertices=12)
    torus(0.55, 0.05, (0, 0.1, 1.95), p["titanium"])
    torus(0.55, 0.02, (0, 0.1, 1.95), p["lumen_core"])
    # the great crystal: double-pointed, floating
    for direction in (1, -1):
        bpy.ops.mesh.primitive_cone_add(radius1=0.46, radius2=0, depth=1.1 if direction > 0 else 0.7,
                                        location=(0, 0.1, 1.55 + direction * (0.55 if direction > 0 else 0.35)),
                                        rotation=(0 if direction > 0 else math.pi, 0, 0.3), vertices=6)
        finish(bpy.context.active_object, p["lumen_crystal"], 0.01)
    sphere(0.16, (0, 0.1, 1.55), p["lumen_core"])
    # burner doors at the front, flux trays on the sides
    box((0.9, 0.12, 0.42), (0, -1.2, 0.55), p["night_metal"], 0.03)
    box((0.6, 0.04, 0.2), (0, -1.27, 0.55), p["lumen_core"], 0.01)
    for side in (-1, 1):
        box((0.45, 0.6, 0.12), (side * 1.05, 0.15, 0.42), p["titanium"], 0.02)
        for k in range(3):
            crystal((side * 1.05 + (k - 1) * 0.12, 0.1 + 0.08 * k, 0.48), 0.28, 0.05, tilt=0.4, yaw=k * 2.0,
                    mat=p["lumen_crystal"])


def model_flux_lantern(p):
    """Flux lantern, 2x2: a burner base under a cage holding a crystal of
    light, a copper coil on top."""
    lumen_palette(p)
    box((1.85, 1.85, 0.2), (0, 0, 0.1), p["night_metal"], 0.03)
    box((1.4, 1.4, 0.55), (0, 0.05, 0.47), p["pearl"], 0.04)
    box((0.6, 0.06, 0.24), (0, -0.66, 0.42), p["lumen_core"], 0.01)  # fire door
    box((0.72, 0.08, 0.06), (0, -0.67, 0.58), p["night_metal"], 0.01)
    for k in range(6):  # cage bars
        a = 2 * math.pi * k / 6
        cylinder(0.03, 1.2, (0.45 * math.cos(a), 0.05 + 0.45 * math.sin(a), 1.35), p["titanium"], vertices=12)
    torus(0.46, 0.04, (0, 0.05, 0.78), p["titanium"])
    torus(0.46, 0.04, (0, 0.05, 1.95), p["titanium"])
    crystal((0, 0.05, 0.8), 1.05, 0.2, mat=p["lumen_crystal"])
    sphere(0.14, (0, 0.05, 1.25), p["lumen_core"])
    cylinder(0.32, 0.12, (0, 0.05, 2.05), p["night_metal"])
    for k in range(5):
        torus(0.2, 0.035, (0, 0.05, 2.15 + 0.07 * k), p["copper"])
    cylinder(0.05, 0.5, (0, 0.05, 2.35), p["steel"], vertices=12)
    sphere(0.08, (0, 0.05, 2.62), p["lumen_core"])
    for x in (-0.75, 0.75):  # insulators
        cylinder(0.07, 0.3, (x, 0.65, 0.9), p["white"], vertices=16)


def model_light_flux(p):
    """A mote of light caught in a ring of small crystals."""
    lumen_palette(p)
    sphere(0.22, (0, 0, 0.3), p["lumen_icon_light"])
    for k in range(6):
        a = 2 * math.pi * k / 6
        crystal((0.33 * math.cos(a), 0.33 * math.sin(a), 0.0), 0.5, 0.06, tilt=0.5, yaw=a + math.pi, mat=p["lumen_icon_crystal"])


def model_photonic_fuel(p):
    """A titanium canister with glowing windows."""
    lumen_palette(p)
    cylinder(0.3, 0.9, (0, 0, 0.45), p["night_metal"])
    for z in (0.12, 0.78):
        torus(0.3, 0.04, (0, 0, z), p["titanium"])
    for k in range(3):
        a = 2 * math.pi * k / 3 - 0.6
        box((0.12, 0.05, 0.5), (0.29 * math.cos(a), 0.29 * math.sin(a), 0.45), p["lumen_icon_light"], 0.02, (0, 0, a + math.pi / 2))
    cylinder(0.12, 0.12, (0, 0, 0.95), p["titanium"])


def model_photonic_processor(p):
    """A dark chip with traces of light and a crystal at its heart."""
    lumen_palette(p)
    box((0.8, 0.8, 0.1), (0, 0, 0.05), p["night_metal"], 0.02)
    for k in range(4):
        box((0.6, 0.025, 0.012), (0, -0.27 + k * 0.18, 0.106), p["lumen_icon_light"], 0)
    box((0.3, 0.3, 0.06), (0, 0, 0.13), p["titanium"], 0.02)
    crystal((0, 0, 0.15), 0.22, 0.07, mat=p["lumen_icon_crystal"])
    for k in range(5):
        for side in (-1, 1):
            box((0.05, 0.12, 0.02), (-0.3 + k * 0.15, side * 0.44, 0.03), p["gold"], 0.005)


def model_photonic_matrix(p):
    """A titanium frame holding a lattice of light crystals over a chip."""
    lumen_palette(p)
    box((0.95, 0.95, 0.1), (0, 0, 0.05), p["night_metal"], 0.02)
    for side in (-1, 1):
        box((0.95, 0.08, 0.16), (0, side * 0.44, 0.13), p["titanium"], 0.02)
        box((0.08, 0.95, 0.16), (side * 0.44, 0, 0.13), p["titanium"], 0.02)
    for i in range(3):
        for j in range(3):
            crystal(((i - 1) * 0.26, (j - 1) * 0.26, 0.1), 0.32, 0.06, mat=p["lumen_icon_crystal"])
    sphere(0.08, (0, 0, 0.42), p["lumen_icon_light"])

# ---------------------------------------------------------------- Cendre, Ion, Muta, Givre
# Each satellite: a building of its own, a generator and three items sharing
# one shape, painted in the satellite's colours.

SAT_STYLE = {
    # body colour, accent light, metal material, dark accent (cold glow)
    "cendre": dict(body=(0.17, 0.12, 0.11), accent=(1.0, 0.45, 0.12), metal="gold", cold=(0.35, 0.12, 0.05)),
    "ion": dict(body=(0.15, 0.17, 0.23), accent=(0.35, 0.85, 1.0), metal="silver", cold=(0.08, 0.22, 0.32)),
    "muta": dict(body=(0.18, 0.22, 0.14), accent=(0.70, 0.38, 1.0), metal="mutanium", cold=(0.22, 0.10, 0.32)),
    "givre": dict(body=(0.46, 0.56, 0.66), accent=(0.55, 0.88, 1.0), metal="cryonite", cold=(0.25, 0.45, 0.6)),
}


def sat_palette(p, key):
    style = SAT_STYLE[key]
    p["sat_body"] = material(key + "_body", style["body"], 0.7, 0.45, noise=0.3)
    p["sat_glow"] = material(key + "_glow", style["cold"], 0.0, 0.2, glow=style["accent"], cold=style["cold"],
                             emit=(style["accent"], 0.3))
    p["sat_light"] = material(key + "_light", style["accent"], 0.0, 0.2, emit=(style["accent"], 1.5))
    p["sat_metal"] = p[style["metal"]]
    return style


def model_sat_processor(key):
    def build_model(p):
        sat_palette(p, key)
        box((0.8, 0.8, 0.1), (0, 0, 0.05), p["sat_body"], 0.02)
        for k in range(4):
            box((0.6, 0.025, 0.012), (0, -0.27 + k * 0.18, 0.106), p["sat_light"], 0)
        box((0.32, 0.32, 0.08), (0, 0, 0.14), p["sat_metal"], 0.02)
        for k in range(5):
            for side in (-1, 1):
                box((0.05, 0.12, 0.02), (-0.3 + k * 0.15, side * 0.44, 0.03), p["gold"], 0.005)
    return build_model


def model_sat_core(key):
    def build_model(p):
        sat_palette(p, key)
        sphere(0.24, (0, 0, 0.3), p["sat_light"])
        for rot in ((0, 0, 0), (math.pi / 2, 0, 0), (0, math.pi / 2, 0)):
            torus(0.38, 0.045, (0, 0, 0.3), p["sat_metal"], rotation=rot)
        cylinder(0.3, 0.06, (0, 0, 0.0), p["sat_body"])
    return build_model


def model_sat_fuel(key):
    def build_model(p):
        sat_palette(p, key)
        cylinder(0.3, 0.9, (0, 0, 0.45), p["sat_body"])
        for z in (0.12, 0.78):
            torus(0.3, 0.04, (0, 0, z), p["sat_metal"])
        for k in range(3):
            a = 2 * math.pi * k / 3 - 0.6
            box((0.12, 0.05, 0.5), (0.29 * math.cos(a), 0.29 * math.sin(a), 0.45), p["sat_light"], 0.02,
                (0, 0, a + math.pi / 2))
        cylinder(0.12, 0.12, (0, 0, 0.95), p["sat_metal"])
    return build_model


def model_bioplastic(p):
    green = material("bioplastic", (0.45, 0.85, 0.35), 0.0, 0.25, transmission=0.3, emit=((0.5, 1.0, 0.3), 0.3))
    for k in range(3):
        box((0.85, 0.6, 0.07), (0.03 * k - 0.03, -0.02 * k, 0.08 * k), green, 0.03, (0, 0, 0.1 * k - 0.1))


def model_sat_generator(key):
    """A generator, 2x2: a fire box under a housing with a glowing ring and a coil."""
    def build_model(p):
        sat_palette(p, key)
        box((1.85, 1.85, 0.2), (0, 0, 0.1), p["dark_steel"], 0.03)
        box((1.4, 1.4, 0.5), (0, 0.05, 0.45), p["sat_body"], 0.04)
        box((0.6, 0.06, 0.24), (0, -0.66, 0.42), p["sat_glow"], 0.01)
        cylinder(0.5, 0.9, (0, 0.05, 1.1), p["sat_body"])
        torus(0.5, 0.06, (0, 0.05, 1.2), p["sat_glow"])
        torus(0.52, 0.04, (0, 0.05, 0.75), p["sat_metal"])
        torus(0.52, 0.04, (0, 0.05, 1.5), p["sat_metal"])
        for k in range(5):
            torus(0.22, 0.035, (0, 0.05, 1.65 + 0.07 * k), p["copper"])
        cylinder(0.05, 0.4, (0, 0.05, 2.05), p["steel"], vertices=12)
        sphere(0.09, (0, 0.05, 2.3), p["sat_glow"])
        for x in (-0.75, 0.75):
            cylinder(0.07, 0.3, (x, 0.65, 0.9), p["white"], vertices=16)
    return build_model


def sat_base(p):
    octagon = [(1.42 * math.cos(math.pi / 8 + k * math.pi / 4), 1.42 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    prism(octagon, 0, 0, 0.24, (0, 0, 0), p["dark_steel"], bevel=0.03)
    inner = [(1.18 * math.cos(math.pi / 8 + k * math.pi / 4), 1.18 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    prism(inner, 0, 0.24, 0.34, (0, 0, 0), p["sat_body"], bevel=0.02)
    box((0.9, 0.12, 0.42), (0, -1.2, 0.5), p["dark_steel"], 0.03)
    box((0.6, 0.04, 0.2), (0, -1.27, 0.5), p["sat_glow"], 0.01)
    # the Duo stripes lit at work, on the two slanted sides of the front
    duo_lights.footing(box, duo_lights.pair(material, dull=True), 1.255, 0.25,
                       ((math.pi / 4, 0, 0.8), (-math.pi / 4, 0, 0.8)), gap=0.085)


def model_ash_crucible(p):
    """Cendre's ash crucible: a great bowl of embers on gold legs, a chimney."""
    sat_palette(p, "cendre")
    sat_base(p)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        cylinder(0.07, 1.1, (0.7 * math.cos(a), 0.1 + 0.7 * math.sin(a), 0.85), p["gold"], vertices=16)
    cone(0.45, 0.95, 0.75, (0, 0.1, 1.55), p["sat_body"])
    torus(0.95, 0.07, (0, 0.1, 1.93), p["gold"])
    cylinder(0.88, 0.04, (0, 0.1, 1.9), p["sat_glow"], bevel=0)
    for k in range(6):
        a = 2 * math.pi * k / 6
        sphere(0.12, (0.45 * math.cos(a), 0.1 + 0.45 * math.sin(a), 1.95), p["sat_glow"], scale=(1, 1, 0.6))
    cylinder(0.18, 2.3, (0.95, 0.9, 1.4), p["sat_body"])
    torus(0.18, 0.03, (0.95, 0.9, 2.5), p["gold"])
    cylinder(0.12, 0.02, (0.95, 0.9, 2.56), p["sat_glow"], bevel=0)


def model_ion_coil(p):
    """Ion's coil: a tall silver column of rings around a cyan sphere."""
    sat_palette(p, "ion")
    sat_base(p)
    cylinder(0.25, 2.0, (0, 0.1, 1.3), p["sat_body"])
    for k in range(7):
        torus(0.42 - 0.03 * k, 0.05, (0, 0.1, 0.6 + 0.25 * k), p["silver"])
    sphere(0.34, (0, 0.1, 2.55), p["sat_glow"])
    torus(0.5, 0.04, (0, 0.1, 2.55), p["silver"], rotation=(math.pi / 2, 0, 0.4))
    for x, y in ((-0.95, -0.8), (0.95, -0.8), (-0.95, 1.0), (0.95, 1.0)):
        cylinder(0.12, 0.7, (x, y, 0.65), p["sat_body"], vertices=16)
        for k in range(3):
            torus(0.13, 0.03, (x, y, 0.5 + 0.15 * k), p["copper"])
        sphere(0.09, (x, y, 1.05), p["sat_glow"])


def model_mutation_vat(p):
    """Muta's mutation vat: a glass dome over a glowing living brew."""
    sat_palette(p, "muta")
    sat_base(p)
    cylinder(0.95, 0.5, (0, 0.1, 0.6), p["sat_body"])
    cylinder(0.85, 0.5, (0, 0.1, 1.05), p["sat_glow"])
    sphere(0.9, (0, 0.1, 1.3), p["glass"], scale=(1, 1, 0.9))
    torus(0.92, 0.06, (0, 0.1, 0.85), p["mutanium"])
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        sphere(0.14, (0.45 * math.cos(a), 0.1 + 0.45 * math.sin(a), 1.4 + 0.1 * k), material("spore", (0.55, 1.0, 0.35), 0.0, 0.3, glow=(0.55, 1.0, 0.35), cold=(0.25, 0.5, 0.15)))
    for side in (-1, 1):
        cylinder(0.08, 1.4, (side * 1.1, 0.6, 0.9), material("bio_tube", (0.35, 0.6, 0.25), 0.2, 0.4), vertices=16)


def model_cryo_forge(p):
    """Givre's cryo-forge: ice blocks around a glowing cryonite cluster."""
    sat_palette(p, "givre")
    sat_base(p)
    ice = material("ice_block", (0.72, 0.86, 0.96), 0.0, 0.1, transmission=0.3)
    for x, y, h in ((-0.85, -0.6, 1.0), (0.85, -0.6, 0.8), (-0.85, 0.9, 1.3), (0.85, 0.9, 1.1)):
        box((0.55, 0.55, h), (x, y, 0.34 + h / 2), ice, 0.06)
    cylinder(0.6, 0.2, (0, 0.15, 0.44), p["titanium"])
    for k in range(7):
        a = 2 * math.pi * k / 7
        lean = 0 if k == 0 else 0.45
        r = 0 if k == 0 else 0.22
        base = (r * math.cos(a), 0.15 + r * math.sin(a), 0.5)
        length = 1.6 if k == 0 else 0.8
        direction = Vector((math.sin(lean) * math.cos(a), math.sin(lean) * math.sin(a), math.cos(lean)))
        rotation = direction.to_track_quat("Z", "Y").to_euler()
        centre = Vector(base) + direction * length * 0.4
        bpy.ops.mesh.primitive_cylinder_add(radius=0.12 if k == 0 else 0.07, depth=length * 0.8, location=centre,
                                            rotation=rotation, vertices=6)
        finish(bpy.context.active_object, p["sat_glow"], 0.005)
        bpy.ops.mesh.primitive_cone_add(radius1=0.12 if k == 0 else 0.07, radius2=0, depth=length * 0.25,
                                        location=Vector(base) + direction * length * 0.92, rotation=rotation, vertices=6)
        finish(bpy.context.active_object, p["sat_glow"], 0.004)


MODELS = {
    "duo-stars-bronze": model_ingots("bronze"),
    "duo-stars-titacier": model_ingots("titacier"),
    "duo-stars-argenfer": model_ingots("argenfer"),
    "duo-stars-goldanium": model_ingots("goldanium"),
    "duo-stars-cryolithe": model_ingots("cryolithe"),
    "duo-stars-duo-alloy": model_duo_alloy,
    "duo-stars-tin-wire": model_spool("tin"),
    "duo-stars-gold-wire": model_spool("gold"),
    "duo-stars-bronze-gear-wheel": model_gear("bronze"),
    "duo-stars-titanium-gear-wheel": model_gear("titanium", 12),
    "duo-stars-glass": model_glass,
    "duo-stars-lens": model_lens,
    "duo-stars-cryonite-lens": model_cryonite_lens,
    "duo-stars-silver-paste": model_silver_paste,
    "duo-stars-mutanium-rod": model_mutanium_rod,
    "duo-stars-lead-shielding": model_lead_shielding,
    "duo-stars-alloy-furnace": model_alloy_furnace,
    "duo-stars-prism": model_prism,
    "duo-stars-flux-lantern": model_flux_lantern,
    "duo-stars-light-flux": model_light_flux,
    "duo-stars-photonic-fuel": model_photonic_fuel,
    "duo-stars-photonic-processor": model_photonic_processor,
    "duo-stars-photonic-matrix": model_photonic_matrix,
}
MODELS["duo-stars-ash-crucible"] = model_ash_crucible
MODELS["duo-stars-ion-coil"] = model_ion_coil
MODELS["duo-stars-mutation-vat"] = model_mutation_vat
MODELS["duo-stars-cryo-forge"] = model_cryo_forge
MODELS["duo-stars-bioplastic"] = model_bioplastic
for _key, _names in {
    "cendre": ("duo-stars-gold-circuit", "duo-stars-ember-core", "duo-stars-ember-fuel", "duo-stars-ember-hearth"),
    "ion": ("duo-stars-ion-capacitor", "duo-stars-silver-core", "duo-stars-ion-cell", "duo-stars-ion-dynamo"),
    "muta": ("duo-stars-mutant-neuron", "duo-stars-mutant-cortex", "duo-stars-biofuel", "duo-stars-spore-burner"),
    "givre": ("duo-stars-cryo-chip", "duo-stars-frost-core", "duo-stars-liquid-methane", "duo-stars-methane-engine"),
}.items():
    MODELS[_names[0]] = model_sat_processor(_key)
    MODELS[_names[1]] = model_sat_core(_key)
    MODELS[_names[2]] = model_sat_fuel(_key)
    MODELS[_names[3]] = model_sat_generator(_key)
for _k in range(1, 5):
    MODELS[f"duo-stars-light-crystal-cluster-{_k}"] = model_crystal_cluster(100 + _k)
    MODELS[f"duo-stars-light-crystal-shards-{_k}"] = model_crystal_cluster(200 + _k, small=True)
for _tier in range(2, 7):
    MODELS[f"duo-stars-frame-{_tier}"] = (lambda t: lambda p: model_frame(p, t))(_tier)
    MODELS[f"duo-stars-board-{_tier}"] = (lambda t: lambda p: model_board(p, t))(_tier)


# ---------------------------------------------------------------- loader
# 1x1 loader: a hood on the container side swallows (or spits) the belt that
# the game draws under it. Built for direction north with the container to the
# north (+Y): the game keeps the container on the side the loader faces, in
# both modes (as the vanilla loader sheet shows). Lamps on the hood show the
# flow: cyan chevrons pointing in when loading, amber pointing out when unloading.
LOADER_PAINT = {1: (0.95, 0.66, 0.06), **TIER_PAINT}
LOADER_METALS = {1: ("steel", "steel"), 2: ("steel", "bronze"), 3: ("steel", "bronze"),
                 4: ("titacier", "titanium"), 5: ("argenfer", "goldanium"), 6: ("titacier", "silver")}


def model_loader(tier, mode="in"):
    def build_model(p):
        paint = material(f"loader_paint{tier}", LOADER_PAINT[tier], 0.35, 0.4)
        body, trim = (p[m] for m in LOADER_METALS[tier])
        lamp_color = (0.2, 0.95, 1.0) if mode == "in" else (1.0, 0.55, 0.08)
        lamp = material(f"lamp_{mode}", lamp_color, 0.0, 0.3, glow=lamp_color, cold=tuple(c * 0.35 for c in lamp_color))
        f = 1  # the container side
        point = -1 if mode == "in" else 1  # chevrons toward the container, or away from it
        # hood: back block with a sloped front over the belt
        box((0.9, 0.42, 0.34), (0, f * 0.27, 0.17), p["dark_steel"], 0.03)
        box((0.94, 0.46, 0.08), (0, f * 0.27, 0.38), paint, 0.025)
        # mouth: dark opening facing the belt, with a hazard lip and flaps
        box((0.7, 0.04, 0.24), (0, f * 0.05, 0.13), p["black"], 0.01)
        box((0.9, 0.06, 0.05), (0, f * 0.04, 0.28), p["hazard"], 0.01)
        for k in range(5):
            box((0.12, 0.015, 0.2), (-0.28 + k * 0.14, f * 0.025, 0.12), material("rubber", (0.05, 0.05, 0.05), 0, 0.8), 0.004)
        # side cheeks of the hood
        for x in (-0.46, 0.46):
            box((0.05, 0.5, 0.42), (x, f * 0.25, 0.21), body, 0.015)
            for y in (0.12, 0.38):
                cylinder(0.025, 0.02, (x * 1.06, f * y, 0.3), trim, rotation=(0, math.pi / 2, 0), vertices=12, bevel=0)
        # rails guiding the belt into the mouth
        for x in (-0.45, 0.45):
            box((0.05, 0.52, 0.09), (x, -f * 0.22, 0.045), body, 0.012)
            box((0.06, 0.08, 0.11), (x, -f * 0.46, 0.055), paint, 0.012)
        # drive motor on the side of the hood
        cylinder(0.09, 0.16, (0.32, f * 0.32, 0.5), trim, rotation=(0, math.pi / 2, 0), vertices=24)
        cylinder(0.06, 0.04, (0.42, f * 0.32, 0.5), p["dark_steel"], rotation=(0, math.pi / 2, 0), vertices=24)
        # two chevron lamps on the hood, pointing where the items go
        for y in (0.16, 0.3):
            for side in (-1, 1):
                box((0.16, 0.04, 0.03), (side * 0.06, f * 0.27 + y - 0.23, 0.43), lamp, 0.006,
                    rotation=(0, 0, point * side * math.radians(40)))
    return build_model


for _tier in range(1, 7):
    MODELS[f"duo-stars-loader-{_tier}"] = model_loader(_tier)


# ---------------------------------------------------------------- turrets
# 2x2 turrets: a fixed armoured base and a head that turns. The head is built
# aiming north (+Y) around its pivot (the top of its turntable at the origin);
# render_turret turns it and raises it out of the base. Plasma and twin turrets
# share the base, so they read as one set.
TURRET_DIRECTIONS = 64  # head directions when prepared
TURRET_RAISING = 8  # frames of the raising animation, in 4 directions
TURRET_RECOIL = 0.15  # how far a twin barrel kicks back when it fires
# Sprite sheet frames: size in pixels and shift in tiles (as BUILDINGS).
# Read by make.py and copied in lib/graphics.lua (graphics.turret_frames).
TURRET = {
    "base": {"frame": (160, 176), "shift": (0, -0.3)},
    "base-shadow": {"frame": (224, 160), "shift": (0.45, 0.1)},
    "head": {"frame": (176, 224), "shift": (0, -0.75)},
    "head-shadow": {"frame": (288, 224), "shift": (0.8, 0.1)},
}
# Frames of a turret that differ from TURRET: the twin's barrels reach further.
TURRET_FRAMES = {"twin-turret": {"head": {"frame": (208, 224), "shift": (0, -0.75)}}}


def turret_palette(p, kind, icon=False):
    """Lights and paint of a turret. `icon`: glowing parts always shine (icons
    have no glow pass)."""
    if kind == "plasma":
        color, cold, paint = (0.72, 0.18, 1.0), (0.10, 0.09, 0.11), (0.34, 0.16, 0.50)
        strength = (0.45, 0.85)  # bright, but violet, not white
        icon_light = ("plasma_icon", (0.70, 0.30, 1.0), ((0.75, 0.2, 1.0), 1.8))
    else:  # twin: small blue indicator lights
        color, cold, paint = (0.25, 0.62, 1.0), (0.09, 0.10, 0.12), (0.12, 0.30, 0.66)
        strength = (0.7, 1.0)
        icon_light = ("light_icon", (0.35, 0.65, 1.0), ((0.3, 0.65, 1.0), 2.0))
    if icon:
        name, base_color, emit = icon_light
        p["turret_light"] = material(name, base_color, 0.0, 0.3, emit=emit)
    else:
        # Dark in the colour pass (no tier paint on it), lit in the glow pass.
        p["turret_light"] = material(kind + "_light", cold, 0.0, 0.3, glow=color, cold=cold)
        level = next(n for n in p["turret_light"].node_tree.nodes if n.type == "MAP_RANGE")
        level.inputs[3].default_value, level.inputs[4].default_value = strength
    # the paint takes the tier colour on tiers 2 to 6
    p["turret_paint"] = material(kind + "_paint", paint, 0.4, 0.4, noise=0.15)
    p["armour"] = material("armour", (0.17, 0.18, 0.20), 0.85, 0.42, noise=0.25)
    return p


def octagon(radius):
    return [(radius * math.cos(math.pi / 8 + k * math.pi / 4), radius * math.sin(math.pi / 8 + k * math.pi / 4))
            for k in range(8)]


def turret_base(p, slit=0.36):
    """The fixed base, on the ground, 2x2 tiles; `slit`: length of the lights on its faces."""
    prism(octagon(1.0), 0, 0, 0.14, (0, 0, 0), p["dark_steel"], bevel=0.03)
    box((1.6, 1.6, 0.26), (0, 0, 0.27), p["armour"], 0.07, taper=0.86)
    for x in (-0.66, 0.66):  # titanium armour blocks on the corners
        for y in (-0.66, 0.66):
            box((0.36, 0.36, 0.3), (x, y, 0.21), p["titanium"], 0.045, taper=0.8)
            cylinder(0.045, 0.03, (x, y, 0.37), p["steel"], vertices=12)
    for k in range(4):  # a light and a band of paint on each face
        a = k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        box((slit, 0.04, 0.05), (0.75 * s, -0.75 * c, 0.27), p["turret_light"], 0.01, rotation=(0, 0, a))
        box((0.46, 0.05, 0.03), (0.76 * s, -0.76 * c, 0.33), p["turret_paint"], 0.01, rotation=(0, 0, a))
    cylinder(0.64, 0.16, (0, 0, 0.47), p["dark_steel"])  # collar the head turns on
    torus(0.64, 0.035, (0, 0, 0.53), p["titanium"])


def plasma_head(p, group):
    """A short barrel in magnetic containment rings around a plasma core seen
    through the gaps."""
    cylinder(0.54, 0.1, (0, 0, 0.05), p["titanium"])  # turntable
    torus(0.54, 0.03, (0, 0, 0.09), p["dark_steel"])
    # armoured housing, sloped all round, with a titanium top plate
    box((0.8, 0.9, 0.36), (0, -0.12, 0.28), p["armour"], 0.07, taper=0.82)
    box((0.56, 0.62, 0.06), (0, -0.16, 0.48), p["titanium"], 0.025)
    box((0.34, 0.05, 0.03), (0, -0.16, 0.515), p["turret_light"], 0.008)  # vent over the core chamber
    for side in (-1, 1):  # cheek plates with a band of paint
        box((0.08, 0.74, 0.3), (side * 0.42, -0.12, 0.27), p["titanium"], 0.03)
        box((0.02, 0.56, 0.07), (side * 0.465, -0.12, 0.3), p["turret_paint"], 0.008)
    # capacitor drum at the back
    cylinder(0.19, 0.66, (0, -0.6, 0.27), p["dark_steel"], rotation=(0, math.pi / 2, 0))
    for x in (-0.2, 0.2):
        torus(0.19, 0.03, (x, -0.6, 0.27), p["titanium"], rotation=(0, math.pi / 2, 0))
    box((0.28, 0.04, 0.05), (0, -0.79, 0.3), p["turret_light"], 0.01)
    # barrel: the plasma core in containment rings, held by four rails
    y0, y1, z = 0.22, 1.02, 0.32
    cylinder(0.21, 0.14, (0, y0 + 0.02, z), p["titanium"], rotation=(math.pi / 2, 0, 0))  # breech collar
    cylinder(0.11, y1 - y0, (0, (y0 + y1) / 2, z), p["turret_light"], rotation=(math.pi / 2, 0, 0))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        box((0.05, y1 - y0, 0.05), (0.17 * math.cos(a), (y0 + y1) / 2, z + 0.17 * math.sin(a)), p["steel"], 0.01,
            rotation=(0, -a, 0))
    for k, y in enumerate((0.36, 0.53, 0.70, 0.87)):
        torus(0.2, 0.055 if k % 2 == 0 else 0.045, (0, y, z), p["titanium"] if k % 2 == 0 else p["dark_steel"],
              rotation=(math.pi / 2, 0, 0))
    # muzzle: a flared emitter with the core glowing in its mouth
    cone(0.16, 0.23, 0.16, (0, y1 + 0.06, z), p["titanium"], rotation=(-math.pi / 2, 0, 0))
    cylinder(0.14, 0.02, (0, y1 + 0.145, z), p["turret_light"], rotation=(math.pi / 2, 0, 0), bevel=0)


def twin_head(p, group):
    """Two machine-gun barrels side by side in a heavy armoured mantlet, ammo
    boxes on the flanks. Each barrel is built in its own group ("left",
    "right") so it can recoil."""
    cylinder(0.56, 0.1, (0, 0, 0.05), p["titanium"])  # turntable
    torus(0.56, 0.03, (0, 0, 0.09), p["dark_steel"])
    # heavy housing with a sloped front mantlet and a titanium top plate
    box((0.82, 0.86, 0.4), (0, -0.1, 0.3), p["armour"], 0.07, taper=0.86)
    box((0.62, 0.5, 0.06), (0, -0.2, 0.52), p["titanium"], 0.025)
    box((0.74, 0.16, 0.36), (0, 0.33, 0.3), p["titanium"], 0.04, rotation=(math.radians(-14), 0, 0))
    box((0.6, 0.1, 0.03), (0, -0.34, 0.555), p["turret_paint"], 0.008)  # band of paint across the top
    for x in (-0.13, 0.13):  # indicator lights at the back of the top plate
        box((0.07, 0.035, 0.02), (x, -0.42, 0.56), p["turret_light"], 0.006)
    box((0.6, 0.2, 0.26), (0, -0.6, 0.26), p["dark_steel"], 0.04)  # counterweight at the back
    # ammo boxes on the flanks, feed chutes into the housing
    for side in (-1, 1):
        x = side * 0.55
        box((0.24, 0.52, 0.32), (x, -0.12, 0.28), p["steel"], 0.035)
        box((0.02, 0.4, 0.09), (x + side * 0.125, -0.12, 0.31), p["turret_paint"], 0.008)
        box((0.26, 0.54, 0.04), (x, -0.12, 0.45), p["dark_steel"], 0.015)  # lid
        box((0.05, 0.02, 0.03), (x + side * 0.128, -0.31, 0.38), p["turret_light"], 0.005)
        box((0.12, 0.18, 0.06), (side * 0.38, 0.12, 0.4), p["dark_steel"], 0.015, rotation=(0, side * 0.5, 0))
    # the barrels: receiver, cooling jacket with fins, long barrel, muzzle brake
    z = 0.32
    for name, side in (("left", -1), ("right", 1)):
        ROOT["root"] = group(name)
        x = side * 0.19
        box((0.19, 0.3, 0.19), (x, 0.45, z), p["dark_steel"], 0.03)
        cylinder(0.09, 0.38, (x, 0.76, z), p["steel"], rotation=(math.pi / 2, 0, 0), vertices=24)
        for y in (0.62, 0.71, 0.80, 0.89):
            torus(0.092, 0.02, (x, y, z), p["dark_steel"], rotation=(math.pi / 2, 0, 0))
        cylinder(0.055, 0.32, (x, 1.1, z), p["dark_steel"], rotation=(math.pi / 2, 0, 0), vertices=24)
        cylinder(0.075, 0.12, (x, 1.28, z), p["titanium"], rotation=(math.pi / 2, 0, 0), vertices=24)
        cylinder(0.035, 0.02, (x, 1.345, z), p["black"], rotation=(math.pi / 2, 0, 0), vertices=16, bevel=0)


# key: (lights and paint, head builder, base light length, head pivot height, folded sink)
TURRETS = {
    "plasma-turret": ("plasma", plasma_head, 0.36, 0.55, 0.32),
    "twin-turret": ("twin", twin_head, 0.12, 0.55, 0.32),
}


def turret_parts(key, p):
    """Builds the base and the head under the current root; returns their
    empties and the head's movable groups (the twin's barrels)."""
    kind, head_builder, slit, pivot, _ = TURRETS[key]
    outer = ROOT.get("root")
    parts = []
    for name in ("base", "head"):
        part = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(part)
        part.parent = outer
        parts.append(part)
    base, head = parts
    groups = {}

    def group(name):
        if name not in groups:
            groups[name] = bpy.data.objects.new(name, None)
            bpy.context.scene.collection.objects.link(groups[name])
            groups[name].parent = head
        return groups[name]

    ROOT["root"] = base
    turret_base(p, slit)
    ROOT["root"] = head
    head_builder(p, group)
    ROOT["root"] = outer
    head.location = (0, 0, pivot)
    return base, head, groups


def model_turret(key, yaw):
    def build_model(p):
        """Icon: the whole turret, the head aiming to the front left."""
        _, head, _ = turret_parts(key, turret_palette(p, TURRETS[key][0], icon=True))
        head.rotation_euler = (0, 0, math.radians(yaw))
    return build_model


MODELS["duo-stars-plasma-turret"] = model_turret("plasma-turret", 145)
MODELS["duo-stars-twin-turret"] = model_turret("twin-turret", 145)

# Icon view per model: yaw of the model and camera pitch from horizontal.
ICON_VIEW = {
    "duo-stars-bronze-gear-wheel": (0, 62),
    "duo-stars-titanium-gear-wheel": (0, 62),
    "duo-stars-glass": (-15, 55),
    "duo-stars-lens": (0, 50),
    "duo-stars-cryonite-lens": (0, 50),
    "duo-stars-silver-paste": (0, 50),
    "duo-stars-duo-alloy": (20, 50),
    "duo-stars-alloy-furnace": (0, 45),
    "duo-stars-prism": (0, 40),
    "duo-stars-flux-lantern": (0, 40),
    "duo-stars-photonic-processor": (-20, 55),
    "duo-stars-gold-circuit": (-20, 55),
    "duo-stars-ion-capacitor": (-20, 55),
    "duo-stars-mutant-neuron": (-20, 55),
    "duo-stars-cryo-chip": (-20, 55),
    "duo-stars-ash-crucible": (0, 40),
    "duo-stars-ion-coil": (0, 40),
    "duo-stars-mutation-vat": (0, 40),
    "duo-stars-cryo-forge": (0, 40),
    "duo-stars-photonic-matrix": (-20, 55),
    "duo-stars-plasma-turret": (0, 45),
    "duo-stars-twin-turret": (0, 45),
}
for _tier in range(2, 7):
    ICON_VIEW[f"duo-stars-board-{_tier}"] = (-20, 55)


# ---------------------------------------------------------------- rendering

def build(name):
    reset_scene()
    MATERIALS.clear()
    root = bpy.data.objects.new("root", None)
    bpy.context.scene.collection.objects.link(root)
    ROOT["root"] = root
    MODELS[name](palette())
    ROOT.clear()
    return root


def bounds(root):
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in root.children_recursive if o.type == "MESH" for c in o.bound_box]
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return lo, hi


def render(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_icon(name):
    root = build(name)
    yaw, pitch = ICON_VIEW.get(name, (30, 50))
    root.rotation_euler = (0, 0, math.radians(yaw))
    lo, hi = bounds(root)
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    scene = bpy.context.scene
    sky(0.7)
    sun(5.0, travel=(0.6, 0.35, -0.75))
    fill(centre, radius)
    camera_data = bpy.data.cameras.new("camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = radius * 2.3
    camera = bpy.data.objects.new("camera", camera_data)
    scene.collection.objects.link(camera)
    tilt = math.radians(90 - pitch)
    camera.location = centre + Vector((0, -math.sin(tilt), math.cos(tilt))) * 20
    camera.rotation_euler = (tilt, 0, 0)
    scene.camera = camera
    scene.render.resolution_x = scene.render.resolution_y = ICON_SIZE
    scene.cycles.samples = 96
    render(os.path.join(BUILD, "icons", name + ".png"))


def render_building(name):
    key = name.replace("duo-stars-", "")
    spec = BUILDINGS[key]
    root = build(name)
    root.scale = (spec.get("scale", 1),) * 3
    scene = bpy.context.scene
    stretch = bpy.data.objects.new("stretch", None)
    scene.collection.objects.link(stretch)
    root.parent = stretch
    stretch.scale = (1, math.sqrt(2), math.sqrt(2))

    ground_mesh = bpy.data.meshes.new("ground")
    ground_mesh.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("ground", ground_mesh)
    scene.collection.objects.link(ground)
    ground.parent = stretch
    ground.is_shadow_catcher = True

    background = sky(0.8)
    light = sun(4.0)
    width, height = spec["frame"]
    camera_data = bpy.data.cameras.new("camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = max(width, height) / PX_PER_TILE
    camera = bpy.data.objects.new("camera", camera_data)
    scene.collection.objects.link(camera)
    camera.rotation_euler = (math.radians(45), 0, 0)
    up = Vector((0, math.cos(math.radians(45)), math.sin(math.radians(45))))
    sx, sy = spec["shift"]
    camera.location = Vector((0, -30, 30)) + Vector((sx, 0, 0)) - up * sy
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = width, height
    meshes = [o for o in root.children_recursive if o.type == "MESH"]
    # inside the selection box (CLAUDE.md): see families/kit.py fit_meshes
    family_kit.fit_meshes(root, meshes, family_kit.footprint(re.sub(r"-stage-\d+$", "", key), 1), {})

    out = os.path.join(BUILD, "entity", key)
    for render_pass in ("color", "shadow", "glow"):
        glow_pass(render_pass == "glow")
        for obj in meshes:
            obj.visible_camera = render_pass != "shadow"
        ground.hide_render = render_pass != "shadow"
        light.hide_render = render_pass == "glow"
        background.inputs[1].default_value = 0.0 if render_pass == "glow" else 0.8
        scene.render.film_transparent = render_pass != "glow"
        scene.cycles.samples = {"color": 128, "shadow": 32, "glow": 32}[render_pass]
        render(os.path.join(out, render_pass + ".png"))


LOADER_FRAME = 128  # 2x2 tiles around the 1x1 loader: room for height and shadow
LOADER_HEIGHT = 0.75  # a low hood: it covers little of the container behind it


# The sleeve that joins the hood to the container: the loader stops at its
# selection box and the chest is set back in its own, which left a gap (owner's
# request, 2026-12-30). It reaches DOCK_REACH tiles into the container's tile,
# under the container (the loader is drawn below it). Per direction (hood to the
# north, east, south, west): the sleeve's width and its shift across, in model x;
# seen from the side it stays low and forward, or it would show above the chest.
DOCK_REACH = 0.16
DOCK = {0: (0.80, 0.0), 1: (0.66, 0.09), 2: (0.80, 0.0), 3: (0.66, -0.09)}


def loader_dock(p, tier):
    """Returns the pose function of the sleeve: pose(direction index)."""
    group = bpy.data.objects.new("dock", None)
    bpy.context.scene.collection.objects.link(group)
    group.parent = ROOT["root"]
    body = p[LOADER_METALS[tier][0]]
    paint = MATERIALS[f"loader_paint{tier}"]
    end = 0.5 + DOCK_REACH
    parts = [box((1, end - 0.40, 0.22), (0, (end + 0.40) / 2, 0.11), body, 0.01),
             box((1.05, 0.045, 0.25), (0, 0.525, 0.125), paint, 0.01)]
    for part in parts:
        part["fit_free"] = 1  # crosses the selection box on purpose
        part.parent = group

    def pose(index):
        width, shift = DOCK[index]
        group.scale = (width, 1, 1)
        group.location = (shift, 0, 0)
    return pose


def render_loader(tier):
    """Sheet frames of one loader tier: build/entity/loader/<tier>/<mode>-<i>-<pass>.png,
    i = 0..3 for north, east, south, west (the order of a Sprite4Way sheet)."""
    scene = None
    for mode in ("in", "out"):
        reset_scene()
        MATERIALS.clear()
        root = bpy.data.objects.new("root", None)
        bpy.context.scene.collection.objects.link(root)
        ROOT["root"] = root
        p = palette()
        model_loader(tier, mode)(p)
        dock = loader_dock(p, tier)
        ROOT.clear()
        scene = bpy.context.scene
        stretch = bpy.data.objects.new("stretch", None)
        scene.collection.objects.link(stretch)
        root.parent = stretch
        root.scale = (1, 1, LOADER_HEIGHT)
        stretch.scale = (1, math.sqrt(2), math.sqrt(2))
        ground_mesh = bpy.data.meshes.new("ground")
        ground_mesh.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
        ground = bpy.data.objects.new("ground", ground_mesh)
        scene.collection.objects.link(ground)
        ground.parent = stretch
        ground.is_shadow_catcher = True
        background = sky(0.8)
        light = sun(4.0)
        camera_data = bpy.data.cameras.new("camera")
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = LOADER_FRAME / PX_PER_TILE
        camera = bpy.data.objects.new("camera", camera_data)
        scene.collection.objects.link(camera)
        camera.rotation_euler = (math.radians(45), 0, 0)
        camera.location = Vector((0, -30, 30))
        scene.camera = camera
        scene.render.resolution_x = scene.render.resolution_y = LOADER_FRAME
        meshes = [o for o in root.children_recursive if o.type == "MESH"]
        out = os.path.join(BUILD, "entity", "loader", str(tier))
        originals = {}
        for index in range(4):
            root.rotation_euler = (0, 0, -index * math.pi / 2)
            dock(index)
            # inside the selection box (CLAUDE.md): see families/kit.py fit_meshes
            # A loader turns four ways, and any side can be the back: folding its
            # top into the box cut the hood, so the top may rise above it.
            family_kit.fit_meshes(root, meshes, family_kit.footprint("loader", tier), originals, top_free=True)
            for render_pass in ("color", "shadow", "glow"):
                glow_pass(render_pass == "glow")
                for obj in meshes:
                    obj.visible_camera = render_pass != "shadow"
                ground.hide_render = render_pass != "shadow"
                light.hide_render = render_pass == "glow"
                background.inputs[1].default_value = 0.0 if render_pass == "glow" else 0.8
                scene.render.film_transparent = render_pass != "glow"
                scene.cycles.samples = {"color": 128, "shadow": 32, "glow": 32}[render_pass]
                render(os.path.join(out, f"{mode}-{index}-{render_pass}.png"))


def render_turret(key):
    """Frames of a turret (TURRETS) in build/entity/<key>/:
    base-<pass>.png, the fixed base;
    head-<i>-<pass>.png, the prepared head in direction i (0 = north, clockwise);
    fire-<i>-<barrel>-color.png, the same with one barrel recoiling (turrets with barrels);
    raise-<d>-<f>-<pass>.png, frame f of the head rising in direction d (north, east, south, west).
    The base is a holdout in the head frames: the folded head disappears into it."""
    kind, _, _, pivot, sink = TURRETS[key]
    reset_scene()
    MATERIALS.clear()
    scene = bpy.context.scene
    root = bpy.data.objects.new("root", None)
    scene.collection.objects.link(root)
    ROOT["root"] = root
    base, head, barrels = turret_parts(key, turret_palette(palette(), kind))
    ROOT.clear()
    stretch = bpy.data.objects.new("stretch", None)
    scene.collection.objects.link(stretch)
    root.parent = stretch
    stretch.scale = (1, math.sqrt(2), math.sqrt(2))
    ground_mesh = bpy.data.meshes.new("ground")
    ground_mesh.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("ground", ground_mesh)
    scene.collection.objects.link(ground)
    ground.parent = stretch
    ground.is_shadow_catcher = True
    background = sky(0.8)
    light = sun(4.0)
    camera_data = bpy.data.cameras.new("camera")
    camera_data.type = "ORTHO"
    camera = bpy.data.objects.new("camera", camera_data)
    scene.collection.objects.link(camera)
    camera.rotation_euler = (math.radians(45), 0, 0)
    scene.camera = camera
    up = Vector((0, math.cos(math.radians(45)), math.sin(math.radians(45))))
    base_meshes = [o for o in base.children_recursive if o.type == "MESH"]
    head_meshes = [o for o in head.children_recursive if o.type == "MESH"]
    out = os.path.join(BUILD, "entity", key)

    fit_size = family_kit.footprint(key, 1)
    fit_originals = {}

    def shoot(path, part, render_pass):
        # inside the selection box (CLAUDE.md): see families/kit.py fit_meshes
        family_kit.fit_meshes(root, base_meshes + head_meshes, fit_size, fit_originals)
        frame = part + ("-shadow" if render_pass == "shadow" else "")
        spec = TURRET_FRAMES.get(key, {}).get(frame, TURRET[frame])
        width, height = spec["frame"]
        sx, sy = spec["shift"]
        camera_data.ortho_scale = max(width, height) / PX_PER_TILE
        camera.location = Vector((0, -30, 30)) + Vector((sx, 0, 0)) - up * sy
        scene.render.resolution_x, scene.render.resolution_y = width, height
        glow_pass(render_pass == "glow")
        for obj in base_meshes + head_meshes:
            mine = obj in (base_meshes if part == "base" else head_meshes)
            # the other part: hidden, except the base hides the head sinking into it
            obj.hide_render = not mine and (part == "base" or render_pass == "shadow")
            obj.is_holdout = not mine
            obj.visible_camera = render_pass != "shadow"
        ground.hide_render = render_pass != "shadow"
        light.hide_render = render_pass == "glow"
        background.inputs[1].default_value = 0.0 if render_pass == "glow" else 0.8
        scene.render.film_transparent = render_pass != "glow"
        scene.cycles.samples = {"color": 64, "shadow": 16, "glow": 24}[render_pass]
        render(os.path.join(out, path + "-" + render_pass + ".png"))

    passes = ("color", "shadow", "glow")
    for render_pass in passes:
        shoot("base", "base", render_pass)
    for i in range(TURRET_DIRECTIONS):
        head.rotation_euler = (0, 0, -2 * math.pi * i / TURRET_DIRECTIONS)
        head.location = (0, 0, pivot)
        for render_pass in passes:
            shoot(f"head-{i}", "head", render_pass)
        for name, barrel in barrels.items():  # the barrels fire in turn: colour only, lights stay put
            barrel.location = (0, -TURRET_RECOIL, 0)
            shoot(f"fire-{i}-{name}", "head", "color")
            barrel.location = (0, 0, 0)
    for d in range(4):
        head.rotation_euler = (0, 0, -d * math.pi / 2)
        for f in range(TURRET_RAISING):
            t = f / (TURRET_RAISING - 1)
            t = t * t * (3 - 2 * t)  # eased: starts and stops softly
            head.location = (0, 0, pivot - sink * (1 - t))
            for render_pass in passes:
                shoot(f"raise-{d}-{f}", "head", render_pass)


sys.path.insert(0, HERE)
import binary  # noqa: E402 - the Binary turret, in its own file

binary.register(globals())

import trade_parts  # noqa: E402 - trade parts of building tiers, in their own file

trade_parts.register(globals())

import fluids  # noqa: E402 - the petrochemistry fluids and PVC, in their own file

fluids.register(globals())

import probe  # noqa: E402 - survey probes, in their own file

probe.register(globals())

import projects  # noqa: E402 - Nauvis projects, built stage by stage, in their own file

projects.register(globals())

import petrochemistry  # noqa: E402 - the Nauvis petrochemistry buildings, in their own file

petrochemistry.register(globals())

import glob  # noqa: E402
import importlib  # noqa: E402

from families import kit as family_kit  # noqa: E402 - the remodelled vanilla families
from families import duo_lights  # noqa: E402 - the stripes lit at work

FAMILY_MODULES = [importlib.import_module("families." + os.path.basename(f)[:-3])
                  for f in sorted(glob.glob(os.path.join(HERE, "families", "*.py")))
                  if os.path.basename(f) not in ("__init__.py", "kit.py", "art.py", "duo_lights.py", "shapes.py")]
family_kit.register(globals(), FAMILY_MODULES)


def expand(names):
    """"fam.<key>" stands for every tier of the family."""
    out = []
    for name in names:
        if name.startswith("fam.") and name.count(".") == 1:
            key = name[4:]
            out += [family_kit.model_name(key, t) for t in family_kit.FAMILIES[key].get("tiers", range(1, 7))]
        else:
            out.append(name)
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = expand(argv) if argv else [n for n in MODELS if not n.startswith("fam.")]
    for name in names:
        duo_lights.ICON["on"] = True
        render_icon(name)
        duo_lights.ICON["on"] = False
        if family_kit.parse(name):
            family_kit.render_entity(name)
        if name.replace("duo-stars-", "") in BUILDINGS:
            render_building(name)
        if name.startswith("duo-stars-loader-"):
            render_loader(int(name.rsplit("-", 1)[1]))
        if name.replace("duo-stars-", "") in TURRETS:
            render_turret(name.replace("duo-stars-", ""))
        if name == binary.NAME:
            binary.render_entity()
        if name in petrochemistry.NAMES:
            petrochemistry.render_entity(name)
    print("done:", BUILD)


main()
