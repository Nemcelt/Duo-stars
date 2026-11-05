"""Small lamp: a discharge lamp. A glass globe on a cast foot wound with a
copper coil; inside, between two copper electrodes, a small aurora glows,
green at the foot and violet higher up: the glow of a gas excited by the
current. A thin band of the Duo amber rings the foot.

Single (tier 1). Parts:
  off     the lamp, unlit (picture_off)
  shadow  its shadow (picture_off)
  on      the lit globe only: glass, electrodes and aurora, the foot and cap
          held out (picture_on, tinted by the circuit colour)
  glow    the aurora alone, fainter (picture_on, drawn as glow)
"""

import math

import bmesh
import bpy

from families import pipe as pipes

GLOBE_Z, GLOBE_R = 0.32, 0.2
GREEN = (0.18, 1.0, 0.42)
AURORA_STRENGTH = 1.1
GLOW_SHARE = 0.3  # the glow layer is added on top of the lit picture: kept faint so the colours stay
GLOBE_SCALE = (1, 0.8, 0.82)  # depth and height both rise on screen: a squat ellipsoid reads as a round bulb
VIOLET = (0.58, 0.16, 1.0)


def kit():
    from families import kit as k
    return k


def aurora_material():
    """Emission green at the bottom edge to violet at the top, in rays, fading upwards; transparent elsewhere."""
    mat = bpy.data.materials.get("lamp_aurora")
    if mat:
        return mat
    mat = bpy.data.materials.new("lamp_aurora")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    coords = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Generated"], split.inputs[0])
    colour = nodes.new("ShaderNodeValToRGB")
    colour.color_ramp.elements[0].color = (*GREEN, 1)
    colour.color_ramp.elements[0].position = 0.2
    mid = colour.color_ramp.elements.new(0.42)
    mid.color = (0.25, 0.8, 0.85, 1)
    colour.color_ramp.elements[-1].color = (*VIOLET, 1)
    colour.color_ramp.elements[-1].position = 0.68
    links.new(split.outputs["Z"], colour.inputs[0])
    fade = nodes.new("ShaderNodeValToRGB")  # a bright lower edge, fading to nothing at the top
    fade.color_ramp.elements[0].color = (0, 0, 0, 1)
    edge = fade.color_ramp.elements.new(0.06)
    edge.color = (1, 1, 1, 1)
    high = fade.color_ramp.elements.new(0.6)
    high.color = (0.7, 0.7, 0.7, 1)
    fade.color_ramp.elements[-1].color = (0, 0, 0, 1)
    links.new(split.outputs["Z"], fade.inputs[0])
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (14, 14, 0.6)
    links.new(coords.outputs["Generated"], mapping.inputs[0])
    rays = nodes.new("ShaderNodeTexNoise")
    rays.inputs["Scale"].default_value = 2.5
    rays.inputs["Detail"].default_value = 2
    links.new(mapping.outputs[0], rays.inputs["Vector"])
    ray_ramp = nodes.new("ShaderNodeMapRange")
    ray_ramp.inputs["From Min"].default_value = 0.3
    ray_ramp.inputs["From Max"].default_value = 0.7
    ray_ramp.inputs["To Min"].default_value = 0.35
    links.new(rays.outputs["Fac"], ray_ramp.inputs["Value"])
    alpha = nodes.new("ShaderNodeMath")
    alpha.operation = "MULTIPLY"
    links.new(fade.outputs[0], alpha.inputs[0])
    links.new(ray_ramp.outputs[0], alpha.inputs[1])
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = AURORA_STRENGTH
    links.new(colour.outputs[0], emission.inputs["Color"])
    clear = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(alpha.outputs[0], mix.inputs[0])
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return mat


def curtain(m, points, z0, z1, rows=5):
    """A folded sheet of aurora through `points` (x, y), from heights z0(t) to z1(t)."""
    mesh = bpy.data.meshes.new("curtain")
    bm = bmesh.new()
    grid = []
    n = len(points)
    for i, (x, y) in enumerate(points):
        t = i / (n - 1)
        a, b = z0(t), z1(t)
        grid.append([bm.verts.new((x, y, a + (b - a) * r / rows)) for r in range(rows + 1)])
    for c0, c1 in zip(grid, grid[1:]):
        for r in range(rows):
            bm.faces.new((c0[r], c1[r], c1[r + 1], c0[r + 1]))
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("curtain", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return kit().H["finish"](obj, aurora_material(), 0)


def aurora(m):
    """Two folded curtains between the electrode tips."""
    for phase, offset, lift in ((0.0, -0.025, 0.0), (1.9, 0.03, 0.025)):
        points = []
        for i in range(25):
            t = i / 24
            x = -0.13 + 0.26 * t
            y = offset + 0.045 * math.sin(2 * math.pi * (1.3 * t) + phase)
            points.append((x, y))
        curtain(m, points,
                lambda t, ph=phase, l=lift: GLOBE_Z - 0.1 + l + 0.025 * math.sin(math.pi * (2 * t + ph)),
                lambda t, ph=phase, l=lift: GLOBE_Z + 0.1 + l - 0.05 * abs(2 * t - 1) + 0.02 * math.sin(5 * t + ph))



def build(m):
    p = m.p
    material = kit().H["material"]
    iron = pipes.metal(m)
    copper = p["copper"]
    glass = material("lamp_glass", (0.9, 0.88, 0.97), 0.0, 0.18, transmission=0.75)
    m.body = m.empty("body")
    m.glass = m.empty("globe")
    m.inside = m.empty("inside")
    m.light_group = m.empty("aurora")
    with m.under(m.body):
        m.cyl(0.24, 0.07, (0, 0, 0.035), p["dark_steel"], vertices=8, bevel=0.012)
        m.cyl(0.243, 0.018, (0, 0, 0.055), p["paint"], vertices=8, bevel=0.004)
        m.torus(0.165, 0.026, (0, 0, 0.095), copper)
        m.cyl(0.11, 0.08, (0, 0, 0.11), iron, vertices=32, bevel=0.01)
        m.cyl(0.13, 0.02, (0, 0, 0.15), iron, vertices=32, bevel=0.005)
        m.cyl(0.06, 0.04, (0, 0, GLOBE_Z + GLOBE_R * 0.82 - 0.008), p["dark_steel"], vertices=32, bevel=0.008)
        m.torus(0.058, 0.011, (0, 0, GLOBE_Z + GLOBE_R * 0.82 + 0.012), copper)
        m.sphere(0.024, (0, 0, GLOBE_Z + GLOBE_R * 0.82 + 0.04), copper)
    with m.under(m.inside):
        for x in (-0.06, 0.06):
            m.rod((x, 0, 0.15), (x * 0.9, 0, GLOBE_Z - 0.09), 0.011, copper, vertices=10)
            m.sphere(0.018, (x * 0.9, 0, GLOBE_Z - 0.09), copper)
    with m.under(m.glass):
        m.sphere(GLOBE_R, (0, 0, GLOBE_Z), glass, scale=GLOBE_SCALE)
    with m.under(m.light_group):
        aurora(m)



def render(stage, m):
    k = kit()
    body = k.descendants(m.body)
    globe = k.descendants(m.glass)
    inside = k.descendants(m.inside)
    glow = k.descendants(m.light_group)
    lamp = body + globe + inside
    frame = k.fit(k.extent(k.screen_point(v) for v in k.vertices(lamp)), k.GLOW_MARGIN)
    shadow = k.fit(k.extent(k.shadow_point(v) for v in k.vertices(lamp)), k.MARGIN + 6)

    stage.shoot("off-0-color", frame, "color", lamp, samples=96)
    stage.shoot("shadow-0-shadow", shadow, "shadow", lamp, samples=32)
    # lit, the globe clears: the aurora shows through clear glass
    milky = globe[0].data.materials[0]
    globe[0].data.materials[0] = kit().H["material"]("lamp_glass_lit", (0.58, 0.55, 0.72), 0.0, 0.03,
                                                     transmission=1.0)
    stage.shoot("on-0-color", frame, "color", globe + inside + glow, holdout=body, samples=128)
    globe[0].data.materials[0] = milky
    strength = aurora_material().node_tree.nodes["Emission"].inputs["Strength"]
    strength.default_value = AURORA_STRENGTH * GLOW_SHARE
    stage.shoot("glow-0-glow", frame, "glow", glow, holdout=body + inside, samples=64)
    strength.default_value = AURORA_STRENGTH
    parts = {}
    for name, f, passes in (("off", frame, ["color"]), ("shadow", shadow, ["shadow"]), ("on", frame, ["color"]),
                            ("glow", frame, ["glow"])):
        parts[name] = {"files": [f"{name}-0"], "frame": f["frame"], "shift": f["shift"], "passes": passes,
                       "line_length": 1}
    return {"parts": parts}


FAMILY = {"key": "small-lamp", "build": build, "render": render, "tiers": (1,), "icon_view": (0, 35)}
