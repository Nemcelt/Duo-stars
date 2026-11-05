"""Planet discovery pictures: each planet as a globe lit by the icon sun,
with a thin atmosphere rim, its signature (lava seams, lightning, spores,
ice sheets) and the Duo orbit: a thin steel ring carrying the amber star."""

import math
import random

import bpy

from . import P, mat, lit, picture, group, star, tube, glow_light, rim, light, spark

R = 0.6  # planet radius


SUN = (-0.88, 0.12, 0.45)  # towards the light: the day side faces the left, a crescent of night on the right


def surface(name, stops, scale=3.0, detail=6.0, roughness=0.75, bump=0.25, seams=None, stretch=(1, 1, 1),
            warp=0.0, metallic=0.0, night=0.04, gain=0.6):
    """A procedural planet surface: noise -> colour ramp `stops` [(pos, rgb)],
    bumped, darkened to `night` on the side away from SUN (the icon lights
    come from everywhere: the shader draws the terminator); `seams` (rgb,
    strength, width) glow along warped Voronoi cell edges."""
    full = "pic_planet_" + name
    if bpy.data.materials.get(full):
        return bpy.data.materials[full]
    material = bpy.data.materials.new(full)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = stretch
    links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.6
    noise.inputs["Distortion"].default_value = warp
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = [(pos, tuple(gain * c for c in color)) for pos, color in stops]
    elements = ramp.color_ramp.elements
    elements[0].position, elements[0].color = stops[0][0], (*stops[0][1], 1)
    elements[1].position, elements[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, color in stops[1:-1]:
        e = elements.new(pos)
        e.color = (*color, 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    geometry = nodes.new("ShaderNodeNewGeometry")
    dot = nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = SUN
    links.new(geometry.outputs["Normal"], dot.inputs[0])
    day = nodes.new("ShaderNodeMapRange")
    day.inputs["From Min"].default_value = -0.2
    day.inputs["From Max"].default_value = 0.35
    day.inputs["To Min"].default_value = night
    day.inputs["To Max"].default_value = 1.0
    links.new(dot.outputs["Value"], day.inputs["Value"])
    shade = nodes.new("ShaderNodeMix")
    shade.data_type = "RGBA"
    shade.blend_type = "MULTIPLY"
    shade.inputs["Factor"].default_value = 1.0
    links.new(ramp.outputs[0], shade.inputs["A"])
    links.new(day.outputs["Result"], shade.inputs["B"])
    links.new(shade.outputs["Result"], bsdf.inputs["Base Color"])
    gloss = nodes.new("ShaderNodeMath")  # no sky reflection on the night side either
    gloss.operation = "MULTIPLY"
    gloss.inputs[1].default_value = 0.5
    links.new(day.outputs["Result"], gloss.inputs[0])
    links.new(gloss.outputs["Value"], bsdf.inputs["Specular IOR Level"])
    bump_node = nodes.new("ShaderNodeBump")
    bump_node.inputs["Strength"].default_value = bump
    links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
    links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    if seams:
        color, strength, width = seams
        voronoi = nodes.new("ShaderNodeTexVoronoi")
        voronoi.feature = "DISTANCE_TO_EDGE"
        voronoi.inputs["Scale"].default_value = scale * 1.3
        warp_noise = nodes.new("ShaderNodeTexNoise")
        warp_noise.inputs["Scale"].default_value = scale * 2
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "VECTOR"
        mix.inputs["Factor"].default_value = 0.35
        links.new(mapping.outputs["Vector"], mix.inputs["A"])
        links.new(warp_noise.outputs["Color"], mix.inputs["B"])
        links.new(mix.outputs["Result"], voronoi.inputs["Vector"])
        edge = nodes.new("ShaderNodeMapRange")
        edge.inputs["From Min"].default_value = 0.0
        edge.inputs["From Max"].default_value = width
        edge.inputs["To Min"].default_value = strength
        edge.inputs["To Max"].default_value = 0.0
        links.new(voronoi.outputs["Distance"], edge.inputs["Value"])
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        links.new(edge.outputs["Result"], bsdf.inputs["Emission Strength"])
    return material


def haze(name, color, strength=1.2, power=0.5):
    """The atmosphere: a transparent shell glowing at grazing angles."""
    full = "pic_haze_" + name
    if bpy.data.materials.get(full):
        return bpy.data.materials[full]
    material = bpy.data.materials.new(full)
    material.use_nodes = True
    material.blend_method = "BLEND"
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    weight = nodes.new("ShaderNodeLayerWeight")
    weight.inputs["Blend"].default_value = power
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color, 1)
    emission.inputs["Strength"].default_value = strength
    edge = nodes.new("ShaderNodeMapRange")  # only the outer rim glows
    edge.inputs["From Min"].default_value = 0.72
    edge.inputs["From Max"].default_value = 1.0
    links.new(weight.outputs["Facing"], edge.inputs["Value"])
    mix = nodes.new("ShaderNodeMixShader")
    links.new(edge.outputs["Result"], mix.inputs["Fac"])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return material


def globe(m, material, atmosphere, location=(0, 0, 0), r=R, tilt=0.3):
    obj = m.sphere(r, location, material)
    obj.rotation_euler = (tilt, 0.2, 0.7)
    if atmosphere:
        m.sphere(r * 1.05, location, haze(*atmosphere))
    return obj


def orbit(m, r=R * 1.35, tilt=(0.3, -0.2, 0), star_angle=-1.9):
    """The Duo orbit: a thin steel ring and the amber star riding it."""
    p = P(m)
    m.torus(r, 0.008, (0, 0, 0), p["steel"], rotation=tilt)
    with group(m, (0, 0, 0), tilt):
        x, y = r * math.cos(star_angle), r * math.sin(star_angle)
        star(0.07, 0.025, (x, y, 0), p["duo_star"], (0, 0, star_angle))
    for k in range(3):  # small beacons along the ring
        a = star_angle + 1.6 + k * 1.3
        with group(m, (0, 0, 0), tilt):
            m.sphere(0.012, (r * math.cos(a), r * math.sin(a), 0), p["duo_blue_star"])


def sunlight(m, color=(1.0, 0.92, 0.8), energy=260):
    """A strong low key light from the side: a crisp terminator."""
    light(m, "AREA", (-3.0, -1.5, 1.2), energy, color, size=1.5)


@picture("tech-planet-vulcanus", (0, 15))
def vulcanus(m):
    """Black basalt cracked by seams of lava, under a smoky orange haze."""
    rock = surface("vulcanus", [(0.35, (0.025, 0.022, 0.022)), (0.5, (0.07, 0.06, 0.055)), (0.62, (0.13, 0.09, 0.07)),
                                (0.75, (0.22, 0.12, 0.06))], scale=2.6, bump=0.5, roughness=0.85,
                   seams=((1.0, 0.32, 0.03), 1.3, 0.025))
    globe(m, rock, ("vulcanus", (1.0, 0.4, 0.1), 0.9))
    plume = lit("plume", (1.0, 0.45, 0.08), 1.3)
    rnd = random.Random(2)
    for k in range(3):  # ash and fire plumes off the limb
        a = -0.5 + k * 0.4
        x, z = R * 0.9 * math.cos(a), R * 0.9 * math.sin(a)
        m.cone(0.035, 0.0, 0.14 + 0.05 * k, (x * 1.06, -0.25, z * 1.06), plume, rotation=(0, math.pi / 2 - a, 0),
               vertices=12)
    orbit(m)
    glow_light(m, (0.5, -0.9, 0.3), (1.0, 0.45, 0.1), 30, 0.5)
    sunlight(m, (1.0, 0.85, 0.7))
    rim(m, 120, color=(1.0, 0.6, 0.3))


@picture("tech-planet-fulgora", (0, 15))
def fulgora(m):
    """Violet-grey scrap dunes, pink holmium flats, lightning on the night side."""
    dunes = surface("fulgora", [(0.3, (0.06, 0.035, 0.09)), (0.45, (0.22, 0.12, 0.28)), (0.56, (0.38, 0.22, 0.4)),
                                (0.62, (0.95, 0.3, 0.62)), (0.68, (0.32, 0.18, 0.34)), (0.85, (0.12, 0.07, 0.16))],
                    scale=3.5, warp=1.5, stretch=(1, 1, 3), bump=0.3)
    globe(m, dunes, ("fulgora", (0.75, 0.45, 1.0), 1.0))
    bolt = lit("bolt", (0.75, 0.45, 1.0), 1.0, base=(0.75, 0.45, 1.0))
    for k, (x, z, h) in enumerate(((0.42, 0.3, 0.42), (0.3, -0.12, 0.3))):  # zigzag forks on the night side
        pts = [(x + (0.045 if j % 2 else -0.03) + 0.02 * j, -0.62, z - h * j / 5) for j in range(6)]
        for a0, a1 in zip(pts, pts[1:]):
            m.rod(a0, a1, 0.01, bolt)
        fork = [pts[2], (pts[2][0] + 0.08, -0.62, pts[2][2] - 0.06), (pts[2][0] + 0.1, -0.62, pts[2][2] - 0.14)]
        for a0, a1 in zip(fork, fork[1:]):
            m.rod(a0, a1, 0.007, bolt)
        spark(m, pts[-1], 0.07, bolt, rays=6, seed=k)
    orbit(m, star_angle=-2.3)
    glow_light(m, (0.45, -0.75, 0.1), (0.7, 0.5, 1.0), 40, 0.3)
    sunlight(m, (1.0, 0.9, 0.95))
    rim(m, 120, color=(0.85, 0.65, 1.0))


@picture("tech-planet-gleba", (0, 15))
def gleba(m):
    """Swamps of green and rust-orange life under a damp haze, spores drifting."""
    swamp = surface("gleba", [(0.3, (0.04, 0.09, 0.04)), (0.45, (0.14, 0.26, 0.05)), (0.55, (0.36, 0.34, 0.07)),
                              (0.63, (0.55, 0.22, 0.05)), (0.75, (0.07, 0.14, 0.08))], scale=4.0, warp=2.5, bump=0.35,
                    roughness=0.45)
    globe(m, swamp, ("gleba", (0.55, 0.9, 0.35), 0.9))
    spore = lit("gleba_spore", (0.8, 1.0, 0.45), 1.2)
    rnd = random.Random(4)
    for k in range(12):
        a = rnd.uniform(-0.6, 1.8)
        d = R * rnd.uniform(1.1, 1.35)
        m.sphere(rnd.uniform(0.012, 0.025), (d * math.cos(a), -0.3, d * math.sin(a)), spore)
    orbit(m, star_angle=-1.6)
    sunlight(m, (1.0, 0.95, 0.8))
    rim(m, 110, color=(0.75, 1.0, 0.6))


@picture("tech-planet-aquilo", (0, 15))
def aquilo(m):
    """A frozen ocean world: white ice sheets, dark blue leads, a cold aurora."""
    ice = surface("aquilo", [(0.35, (0.05, 0.12, 0.25)), (0.48, (0.2, 0.42, 0.62)), (0.55, (0.75, 0.86, 0.95)),
                             (0.75, (0.95, 0.97, 1.0))], scale=3.0, warp=0.5, bump=0.2, roughness=0.35,
                  seams=((0.2, 0.6, 1.0), 0.6, 0.015), gain=0.8)
    globe(m, ice, ("aquilo", (0.4, 0.75, 1.0), 1.1))
    aurora = lit("aurora", (0.3, 1.0, 0.75), 0.9)
    m.torus(R * 0.45, 0.012, (0, 0, R * 0.92), aurora, rotation=(0.25, 0, 0))
    m.torus(R * 0.38, 0.008, (0, 0, R * 0.96), aurora, rotation=(0.25, 0, 0))
    frost = mat("ring_ice", (0.8, 0.9, 1.0), 0.0, 0.4, transmission=0.3)
    rnd = random.Random(9)
    for k in range(26):  # a thin ring of ice shards
        a = 2 * math.pi * k / 26 + rnd.uniform(-0.1, 0.1)
        rr = R * rnd.uniform(1.3, 1.42)
        with group(m, (0, 0, 0), (0.3, -0.2, 0)):
            m.box((0.03, 0.02, 0.02), (rr * math.cos(a), rr * math.sin(a), rnd.uniform(-0.01, 0.01)), frost, 0.005,
                  rotation=(rnd.random(), rnd.random(), rnd.random()))
    orbit(m, R * 1.6, star_angle=-2.0)
    sunlight(m, (0.85, 0.92, 1.0), 220)
    rim(m, 130, color=(0.65, 0.85, 1.0))


@picture("tech-solar-system-edge", (0, 15))
def solar_system_edge(m):
    """Far out: the sun shrunk to a spark, a broken belt of asteroids and a
    shattered dark world glowing promethium blue in its cracks."""
    core = surface("shattered", [(0.35, (0.03, 0.03, 0.05)), (0.6, (0.12, 0.12, 0.16)), (0.8, (0.2, 0.2, 0.26))],
                   scale=3.0, bump=0.5, seams=((0.25, 0.45, 1.0), 1.3, 0.05))
    rnd = random.Random(11)
    globe(m, core, None, (0.05, 0.1, 0.0), R * 0.7)
    for k in range(7):  # the shards drifting off it
        a = rnd.uniform(0, 2 * math.pi)
        d = R * rnd.uniform(0.8, 1.0)
        piece = m.sphere(rnd.uniform(0.05, 0.09), (0.05 + d * math.cos(a), 0.1, d * math.sin(a)), core,
                         scale=(1, 0.7, 0.8))
        piece.rotation_euler = (rnd.random() * 3, rnd.random() * 3, 0)
    rock = mat("edge_rock", (0.22, 0.2, 0.19), 0.2, 0.85, noise=0.5)
    for k in range(34):  # the outer belt
        a = 2 * math.pi * k / 34 + rnd.uniform(-0.08, 0.08)
        rr = R * rnd.uniform(1.25, 1.5)
        with group(m, (0, 0, 0), (0.3, -0.2, 0)):
            obj = m.sphere(rnd.uniform(0.015, 0.04), (rr * math.cos(a), rr * math.sin(a), rnd.uniform(-0.03, 0.03)), rock,
                           scale=(1, 0.7, 0.6))
            obj.rotation_euler = (rnd.random() * 3, rnd.random() * 3, 0)
    sun_spark = lit("far_sun", (1.0, 0.9, 0.7), 1.3)
    spark(m, (-0.62, -0.3, 0.6), 0.1, sun_spark, rays=8, seed=3)
    glow_light(m, (0.05, -0.6, 0.0), (0.3, 0.45, 1.0), 25, 0.4)
    orbit(m, R * 1.7, star_angle=-1.7)
    rim(m, 120, color=(0.6, 0.7, 1.0))
