"""Renders the Titan nests (run inside Blender, through tools/creatures/make.py titan-biter-nest).

Look A "La carcasse", chosen by the owner on 2026-12-31: the silhouette of the
base game's nest in obsidian, horns at the foot, glowing mouths. The Titan
biter's is a split wing case over molten rock, the Titan spitter's a coiled body.

Usage: blender -b --factory-startup -P nests.py -- <nest> [--only <animation>] [--probe]
Writes build/<nest>/<animation>/<pass>/dDD_fFF.png for assemble.py; a direction
is a variation of the nest (other horns, another pattern):
  idle  the nest breathes, played forward then backward
  die   it goes out and caves in; the last frame is the remains
The colour pass is drawn with its lights almost out, `full` with them on: the glow
layer is the difference (glow_layer in assemble.py), so by day the two add up to
the full picture and by night only what shines is left.
Projection of render.py: the world stretched by sqrt(2) on Y and Z, 45 degrees.
"""

import contextlib
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
S2, PX_PER_TILE = math.sqrt(2), 64
LAVA, AMBER = (1.0, 0.17, 0.012), (1.0, 0.36, 0.03)
OBSIDIAN = (.028, .021, .028)
COLD = 0.1            # light left in the colour pass
MATS, LIGHTS, PARTS = {}, [], {}
PART, VAR = ["body"], [0]


def reset(config):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear(), LIGHTS.clear(), PARTS.clear()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.denoiser = "OPTIX"
    scene.render.use_persistent_data = True
    root = bpy.data.objects.new("root", None)
    scene.collection.objects.link(root)
    root.scale = (1, S2, S2)
    for name in ("ground", "foot", "horns", "core", "body", "left", "right", "mouths", "tusk"):
        PARTS[name] = bpy.data.objects.new(name, None)
        scene.collection.objects.link(PARTS[name])
        PARTS[name].parent = root
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.75, .8, .95, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .55
    scene.world = world
    lamps = {}
    for name, energy, travel, size in (("sun", 5.0, (.7, -.25, -.7), 5), ("rim", 1.6, (-.6, .8, -.45), 30)):
        data = bpy.data.lights.new(name, "SUN")
        data.energy, data.angle = energy, math.radians(size)
        lamps[name] = bpy.data.objects.new(name, data)
        scene.collection.objects.link(lamps[name])
        lamps[name].rotation_euler = Vector(travel).normalized().to_track_quat("-Z", "Y").to_euler()
    width, height = config["frame"]
    camera = bpy.data.cameras.new("camera")
    camera.type, camera.ortho_scale = "ORTHO", max(width, height) / PX_PER_TILE
    scene.camera = bpy.data.objects.new("camera", camera)
    scene.collection.objects.link(scene.camera)
    scene.camera.location, scene.camera.rotation_euler = (0, -30, 30), (math.radians(45), 0, 0)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    bpy.ops.mesh.primitive_plane_add(size=60)
    return scene, bpy.context.object, lamps["rim"]


@contextlib.contextmanager
def part(name):
    """What is modelled inside moves with that part (see pose)."""
    before, PART[0] = PART[0], name
    yield
    PART[0] = before


# ---------------------------------------------------------------- materials


def coords(n, l):
    """Object coordinates, shifted so that every variation has its own pattern."""
    add = n.new("ShaderNodeVectorMath")
    add.inputs[1].default_value = (VAR[0] * 3.7, VAR[0] * 1.9, 0)
    l.new(n.new("ShaderNodeTexCoord").outputs["Object"], add.inputs[0])
    return add.outputs[0]


def rock(name, color, rough=.4, cracks=0.0, scale=2.2, glow=LAVA, width=.03, strength=6, bump=.5, spread=.5, patches=0.0, metal=0.0):
    """Obsidian: dark mottled stone; `cracks` = share of the glowing seams kept, `patches` = amber marks."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    co = coords(n, l)
    t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 5; t.inputs["Detail"].default_value = 10; l.new(co, t.inputs[0])
    r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .72
    r.color_ramp.elements[0].color = (*[c * .35 for c in color], 1); r.color_ramp.elements[1].color = (*[min(1, c * 1.7) for c in color], 1)
    l.new(t.outputs["Fac"], r.inputs[0]); base = r.outputs[0]
    bm = n.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = bump; bm.inputs["Distance"].default_value = .12
    height = t.outputs["Fac"]
    def math_(op, a, b2, c=None):
        k = n.new("ShaderNodeMath"); k.operation = op
        for i, v in enumerate((a, b2, c)):
            if v is None: continue
            if isinstance(v, (int, float)): k.inputs[i].default_value = v
            else: l.new(v, k.inputs[i])
        return k.outputs[0]
    def ramp_(v, a, b2):
        k = n.new("ShaderNodeMapRange"); k.interpolation_type = "SMOOTHSTEP"; l.new(v, k.inputs[0]); k.inputs[1].default_value = a; k.inputs[2].default_value = b2; return k.outputs[0]
    em = None
    if cracks:
        warp = n.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 3; warp.inputs["Detail"].default_value = 5; l.new(co, warp.inputs[0])
        add = n.new("ShaderNodeVectorMath"); add.operation = "MULTIPLY_ADD"; l.new(warp.outputs["Color"], add.inputs[0]); add.inputs[1].default_value = (.35,) * 3; l.new(co, add.inputs[2])
        v = n.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = scale; l.new(add.outputs[0], v.inputs[0])
        big = n.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 1.1; big.inputs["Detail"].default_value = 2; l.new(co, big.inputs[0])
        seam = math_("SUBTRACT", 1, ramp_(v.outputs["Distance"], width * .3, width)); keep = ramp_(big.outputs["Fac"], 1 - cracks - .08, 1 - cracks + .08)
        em = math_("MULTIPLY", seam, keep); groove = ramp_(v.outputs["Distance"], 0, width * 3)
        height = math_("ADD", height, math_("MULTIPLY", groove, spread))
    if patches:
        p = n.new("ShaderNodeTexNoise"); p.inputs["Scale"].default_value = 3.2; p.inputs["Detail"].default_value = 7; p.inputs["Roughness"].default_value = .65; l.new(co, p.inputs[0])
        k = ramp_(p.outputs["Fac"], 1 - patches - .02, 1 - patches + .03); em = k if em is None else math_("MAXIMUM", em, k)
    l.new(base, b.inputs["Base Color"]); l.new(height, bm.inputs["Height"]); l.new(bm.outputs[0], b.inputs["Normal"])
    if em is not None:
        b.inputs["Emission Color"].default_value = (*glow, 1); out = math_("MULTIPLY", em, strength * .34); l.new(out, b.inputs["Emission Strength"]); LIGHTS.append((out.node.inputs[1], strength * .34))
    MATS[name] = m; return m


def lava(name="lava", hot=(1, .5, .08), cool=(.7, .05, .0), strength=3.0, scale=2.5):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (.03, .01, .01, 1); b.inputs["Roughness"].default_value = .35
    t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = 7; t.inputs["Distortion"].default_value = 1.2
    l.new(coords(n, l), t.inputs[0]); r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].position, e[0].color = .34, (.05, .004, 0, 1); e[1].position, e[1].color = .72, (*hot, 1); k = e.new(.5); k.color = (*cool, 1)
    l.new(t.outputs["Fac"], r.inputs[0]); l.new(r.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = strength; LIGHTS.append((b.inputs["Emission Strength"], strength))
    MATS[name] = m; return m


def scorched():
    """Burnt ground: dark ash that fades out, a few embers in it."""
    m = rock("scorch", (.035, .026, .024), .95, cracks=.42, scale=1.6, width=.035, strength=2.2, bump=.6)
    n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    if b.inputs["Alpha"].is_linked: return m
    co = n.new("ShaderNodeTexCoord").outputs["Object"]; ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; l.new(co, ln.inputs[0])
    t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 2.2; t.inputs["Detail"].default_value = 8; l.new(co, t.inputs[0])
    a = n.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; l.new(t.outputs["Fac"], a.inputs[0]); a.inputs[1].default_value = 2.4; l.new(ln.outputs["Value"], a.inputs[2])
    k = n.new("ShaderNodeMapRange"); k.inputs[1].default_value = 3.1; k.inputs[2].default_value = 4.1; k.inputs[3].default_value = 1; k.inputs[4].default_value = 0
    l.new(a.outputs[0], k.inputs[0]); l.new(k.outputs[0], b.inputs["Alpha"]); return m


# ---------------------------------------------------------------- shapes


def link(bm, mat, name="o", loc=(0, 0, 0), smooth=True, rot=None):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); o.parent = PARTS[PART[0]]; o.location = loc; me.materials.append(mat)
    if rot: o.rotation_euler = rot
    for p in me.polygons: p.use_smooth = smooth
    return o


def fbm(p, s, seed): return noise.fractal(p * s + Vector(((seed + 31 * VAR[0]) * 7.1, (seed + 31 * VAR[0]) * 3.3, seed)), 1.0, 2.0, 4)


def blob(r, loc, mat, seed=1, amount=.12, freq=1.4, detail=5, shape=None, rot=None, floor=None):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    for v in bm.verts:
        n = v.co.normalized(); k = 1 + amount * fbm(n, freq, seed)
        if shape: k *= shape(n)
        v.co = Vector((n.x * r[0] * k, n.y * r[1] * k, n.z * r[2] * k))
    return link(bm, mat, loc=loc, rot=rot)


def tube(points, radius, mat, sides=20, steps=8, rough=.0, seed=1, cap=True):
    """A tube through a smooth curve; `radius(u)` along it."""
    P = [Vector(p) for p in points]; pts = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(steps):
            t = k / steps; pts.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    pts.append(P[-1]); bm = bmesh.new(); rings = []; ref = Vector((.13, .21, 1)).normalized()
    for i, c in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); u = (ref - d * ref.dot(d)).normalized(); ref = u; v = d.cross(u)
        q = radius(i / (len(pts) - 1)); ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides; e = u * math.cos(a) + v * math.sin(a); s = q * (1 + rough * fbm(c + e * q, 2.0, seed)) if rough else q
            ring.append(bm.verts.new(c + e * s))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(sides): bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    if cap: bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1])
    return link(bm, mat)


def horn(a, r0, length, thick, mat, up=.9, curl=.3, z=.3, ribs=9, cy=0, tip=-.02):
    """A ribbed horn from the foot at azimuth `a`, rising then coming down (or up when tip > 0)."""
    pts = []
    for k in range(7):
        u = k / 6; b = a + curl * u; r = r0 + length * u
        pts.append((r * math.cos(b), cy + .84 * r * math.sin(b), z * (1 - u) + up * math.sin(math.pi * min(1, u * .95)) * .55 + tip * u))
    tube(pts, lambda u: thick * (1 - u) ** .75 * (1 + .09 * math.sin(u * ribs * 2 * math.pi)) + .012, mat, rough=.08, seed=int(a * 10) + 5, steps=12)


def smooth_profile(points, steps=8):
    P = [Vector((*p, 0)) for p in points]; out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(steps):
            t = k / steps; q = .5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3); out.append((max(.001, q.x), q.y))
    return out + [points[-1]]


def ground():
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=4.4, segments=64); link(bm, scorched(), loc=(0, 0, .012), smooth=False).visible_shadow = False


def foot(mat, a_, b_, count, seed, size=(.2, .42), cy=0, flat=.6):
    rnd = random.Random(seed + 100 * VAR[0])
    for k in range(count):
        a = 2 * math.pi * k / count + rnd.uniform(-.12, .12); u = rnd.uniform(.94, 1.1); s = rnd.uniform(*size)
        blob((s * 1.25, s, s * flat), (a_ * u * math.cos(a), cy + b_ * u * math.sin(a), s * .2), mat, seed + k, .4, 1.8, 4, rot=(0, 0, a))


def maw(loc, r, normal, shell, inner, seed):
    """A mouth of the nest: a swollen lip round a glowing throat."""
    q = Vector(normal).normalized().to_track_quat("Z", "Y"); pts = 28; bm = bmesh.new(); rings = []
    for (rr, z) in smooth_profile([(1.5, -.35), (1.38, .02), (1.12, .22), (.86, .16), (.74, -.1), (.66, -.3)], 5):
        rings.append([bm.verts.new(q @ Vector((r * rr * math.cos(2 * math.pi * k / pts) * 1.12, r * rr * math.sin(2 * math.pi * k / pts), r * z * (1 + .35 * math.sin(k * 1.7 + seed))))) for k in range(pts)])
    for a, b in zip(rings, rings[1:]):
        for k in range(pts): bm.faces.new((a[k], a[(k + 1) % pts], b[(k + 1) % pts], b[k]))
    link(bm, shell, loc=loc); b2 = bmesh.new(); bmesh.ops.create_circle(b2, cap_ends=True, radius=r * .86, segments=28); bmesh.ops.transform(b2, matrix=q.to_matrix().to_4x4() @ Matrix.Translation((0, 0, -r * .12)), verts=b2.verts)
    link(b2, inner, loc=loc)


# ---------------------------------------------------------------- the nests

HORNS = (
    ((-2.65, 1.5, 1.9, .42), (-1.95, 1.4, 1.2, .3), (-1.0, 1.45, 1.35, .34), (-.3, 1.55, 1.7, .4), (.45, 1.6, 1.2, .3),
     (2.2, 1.5, 1.2, .34), (2.85, 1.7, 1.2, .26)),
    ((-2.9, 1.5, 1.6, .38), (-2.2, 1.45, 1.5, .34), (-.75, 1.45, 1.6, .38), (.05, 1.6, 1.5, .36), (.75, 1.55, 1.1, .3),
     (2.45, 1.55, 1.3, .32), (3.05, 1.7, .9, .22)),
)


def horns(mat, front=True):
    """`front`: with the ones that would hide the mouths of the Titan biter's nest."""
    with part("horns"):
        for a, r0, length, thick in HORNS[VAR[0] % len(HORNS)]:
            if front or not -2.15 < a < -.9:
                horn(a, r0, length, thick, mat, cy=-.05)


def biter_nest():
    ground_and_foot = rock("skin", OBSIDIAN, .5, cracks=.62, scale=2.6, width=.05, strength=7)
    shell = rock("elytra", (.05, .036, .052), .22, cracks=.4, scale=1.5, width=.022, strength=7, bump=.18)
    dark, hot = rock("horn", (.05, .037, .035), .35, bump=.35), lava()
    with part("ground"):
        ground()
    with part("foot"):
        foot(ground_and_foot, 2.0, 1.65, 20, 5)
    horns(dark, front=False)
    r = (2.0, 1.66, 1.5)
    with part("core"):
        blob((1.9, 1.56, 1.38), (0, 0, 0), hot, 3, .05, 1.4)
    for side in (-1, 1):  # the two wing cases, ridged, a glowing seam between them
        bm, cut = bmesh.new(), []
        bmesh.ops.create_uvsphere(bm, u_segments=220, v_segments=130, radius=1)
        for v in bm.verts:
            n = v.co.normalized()
            x = n.x * side
            if x < .035 + .02 * math.sin(n.y * 14 + VAR[0]) or n.z < -.1 or n.y < -.66 + .22 * x:
                cut.append(v)
                continue
            k = 1 + .016 * math.cos(math.asin(max(-1, min(1, x))) * 26) + .05 * fbm(n, 1.5, 4) + .05 * min(1, (x - .03) * 6)
            v.co = Vector((n.x * r[0] * k, n.y * r[1] * k, n.z * r[2] * k))
        bmesh.ops.delete(bm, geom=cut, context="VERTS")
        with part("left" if side < 0 else "right"):
            thickness = link(bm, shell).modifiers.new("thickness", "SOLIDIFY")
        thickness.thickness, thickness.offset = .1, -1
    blob((1.66, .74, 1.12), (0, -.98, 0), ground_and_foot, 12, .1, 1.6, 6)  # the head end closes the shell
    with part("mouths"):
        for x, y, z, size, n in ((-1.0, -1.5, .62, .27, (-.4, -1, .8)), (0, -1.72, .66, .36, (0, -1, .8)),
                                 (1.0, -1.5, .62, .27, (.4, -1, .8))):
            maw((x, y, z), size, n, dark, hot, size * 9 + VAR[0])
    with part("tusk"):
        tube([(0, -1.05, .95), (0, -1.3, 1.45), (0, -1.55, 1.95), (0, -1.5, 2.5)],
             lambda u: .24 * (1 - u) ** .6 + .02, dark, rough=.08)


def spitter_nest():
    skin = rock("skin", OBSIDIAN, .5, cracks=.6, scale=2.6, width=.05, strength=6, glow=AMBER)
    coil = rock("coil", (.045, .028, .024), .32, patches=.41, glow=AMBER, strength=3.4, bump=.35)
    dark, hot = rock("horn", (.05, .037, .035), .35, bump=.35), lava("lava-amber", hot=(1, .62, .12), cool=(.85, .16, .0))
    with part("ground"):
        ground()
    with part("foot"):
        foot(skin, 2.05, 1.7, 20, 8)
    horns(dark)
    blob((1.75, 1.45, 1.3), (0, 0, 0), skin, 3, .05, 1.4)
    points, count = [], 46
    for k in range(count + 1):
        u = k / count
        a, r = -2.0 - .7 * VAR[0] + 2 * math.pi * 2.75 * u, 1.72 * (1 - u ** 1.25 * .82)
        points.append((r * math.cos(a), .84 * r * math.sin(a), .32 + 1.42 * u ** .85))
    rings = 40  # of the coiled body
    tube(points, lambda u: (.44 - .1 * u) * (.80 + .2 * abs(math.sin(math.pi * rings * u)) ** .55) * (1 if u > .02 else .5 + 25 * u),
         coil, sides=30, steps=10, rough=.03)
    maw(Vector(points[-1]) + Vector((0, -.12, .22)), .34, (0, -.55, 1), dark, hot, 2)  # part of the body
    with part("mouths"):
        for x, y, z, size, n in ((-1.25, -1.35, .42, .22, (-.4, -1, .9)), (1.2, -1.4, .4, .24, (.4, -1, .9))):
            maw((x, y, z), size, n, dark, hot, size * 9)


NESTS = {"titan-biter-nest": biter_nest, "titan-spitter-nest": spitter_nest}


# ---------------------------------------------------------------- animation

def light(level):
    for socket, strength in LIGHTS:
        socket.default_value = strength * level


def place(name, location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
    PARTS[name].location, PARTS[name].scale = location, scale
    PARTS[name].rotation_euler = [math.radians(a) for a in rotation]


def pose(animation, u):
    """Places every part at `u` (0 to 1) of the animation; returns how bright it shines."""
    if animation == "idle":
        b = .5 - .5 * math.cos(math.pi * u)  # breathes in; the game plays it back
        place("body", scale=(1 + .012 * b, 1 + .012 * b, 1 + .045 * b))
        for name, side in (("left", -1), ("right", 1)):
            place(name, (side * .05 * b, 0, .02 * b), (0, side * 1.2 * b, 0), (1, 1, 1 + .035 * b))
        place("core", scale=(1 + .012 * b, 1 + .012 * b, 1 + .03 * b))
        place("mouths", (0, -.02 * b, .02 * b), scale=(1 + .015 * b,) * 3)
        place("tusk", (0, -.01 * b, .03 * b))
        return .8 + .3 * b
    s = u * u * (3 - 2 * u)
    place("body", rotation=(0, 0, 8 * s), scale=(1 + .08 * s, 1 + .08 * s, 1 - .68 * s))
    place("core", scale=(1 - .12 * s, 1 - .12 * s, 1 - .88 * s))  # the molten rock drains away
    for name, side in (("left", -1), ("right", 1)):  # the wing cases fall open
        place(name, (side * .3 * s, .1 * s, -.12 * s), (0, side * 13 * s, side * -9 * s), (1, 1, 1 - .42 * s))
    place("mouths", (0, 0, -.12 * s), scale=(1, 1, 1 - .6 * s))
    place("tusk", (.5 * s, -.3 * s, -.55 * s), (0, 34 * s, 0), (1, 1, 1 - .25 * s))
    place("horns", scale=(1 + .04 * s, 1 + .04 * s, 1 - .5 * s))
    place("foot", scale=(1, 1, 1 - .35 * s))
    return 1.35 * u / .15 + (1 - u / .15) if u < .15 else 1.35 * (1 - (u - .15) / .85) ** 1.6


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    name = argv[0]
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    with open(os.path.join(HERE, "creatures.json"), encoding="utf-8") as f:
        config = json.load(f)[name]
    for animation, spec in config["animations"].items():
        if only and animation != only:
            continue
        for variation in range(1 if "--probe" in argv else spec["variations"]):
            VAR[0] = variation
            scene, plane, rim = reset(config)
            NESTS[name]()
            solids = [o for o in bpy.data.objects if o.type == "MESH" and o is not plane]
            count = spec["frames"]
            for index in ([0, count - 1] if "--probe" in argv else range(count)):
                level = pose(animation, index / (count - 1))
                for render_pass in ("full", "color", "shadow"):
                    shadow = render_pass == "shadow"
                    light({"full": level, "color": level * COLD, "shadow": 0}[render_pass])
                    plane.is_shadow_catcher, plane.is_holdout = shadow, not shadow
                    rim.hide_render = shadow
                    for o in solids:
                        o.visible_camera = not shadow
                    scene.cycles.samples = 64 if shadow else 256
                    scene.render.filepath = os.path.join(HERE, "build", name, "probe" if "--probe" in argv else animation, render_pass,
                                                         f"{animation}{index:02d}.png" if "--probe" in argv else f"d{variation:02d}_f{index:02d}.png")
                    bpy.ops.render.render(write_still=True)
    print("done:", name)


main()
