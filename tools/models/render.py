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
}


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
    return scene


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
             emit=None, film=0.0, coat=None, veins=None):
    """`glow`: emission colour of glowing parts of buildings. They are drawn
    cold (`cold` colour) in the colour pass and lit in the glow pass.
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
        level.inputs[3].default_value = 0.25
        level.inputs[4].default_value = 0.9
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


def model_pipe(metal, bolts="steel"):
    def build_model(p):
        rot = (0, math.pi / 2, 0)
        cylinder(0.16, 0.95, (0, 0, 0), p[metal], rotation=rot)
        for x in (-0.46, 0.46):
            cylinder(0.22, 0.07, (x, 0, 0), p[metal], rotation=rot)
            for k in range(6):
                a = 2 * math.pi * k / 6
                cylinder(0.025, 0.09, (x, 0.18 * math.cos(a), 0.18 * math.sin(a)), p[bolts], rotation=rot, vertices=12)
        cylinder(0.12, 0.02, (0.5, 0, 0), p["black"], rotation=rot)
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


# Tier colours, as in lib/graphics.lua: 2 red, 3 blue, 4 green, 5 purple, 6 gold.
TIER_PAINT = {2: (0.85, 0.16, 0.10), 3: (0.10, 0.35, 0.90), 4: (0.15, 0.70, 0.20), 5: (0.55, 0.18, 0.85), 6: (1.0, 0.72, 0.15)}
# Frame beams and gears per tier.
FRAME_METALS = {2: ("steel", "bronze"), 3: ("steel", "bronze"), 4: ("titacier", "titanium"),
                5: ("argenfer", "goldanium"), 6: ("titacier", "goldanium")}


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
    "duo-stars-bronze-pipe": model_pipe("bronze"),
    "duo-stars-titanium-pipe": model_pipe("titanium", "dark_steel"),
    "duo-stars-glass": model_glass,
    "duo-stars-lens": model_lens,
    "duo-stars-cryonite-lens": model_cryonite_lens,
    "duo-stars-silver-paste": model_silver_paste,
    "duo-stars-mutanium-rod": model_mutanium_rod,
    "duo-stars-lead-shielding": model_lead_shielding,
    "duo-stars-alloy-furnace": model_alloy_furnace,
}
for _tier in range(2, 7):
    MODELS[f"duo-stars-frame-{_tier}"] = (lambda t: lambda p: model_frame(p, t))(_tier)
    MODELS[f"duo-stars-board-{_tier}"] = (lambda t: lambda p: model_board(p, t))(_tier)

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


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = argv or list(MODELS)
    for name in names:
        render_icon(name)
        if name.replace("duo-stars-", "") in BUILDINGS:
            render_building(name)
    print("done:", BUILD)


main()
