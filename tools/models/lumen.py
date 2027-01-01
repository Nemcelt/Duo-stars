"""Models of Lumen, the moon of light (run inside Blender by tools/lumen-art.py).

Raw pictures go to tools/models/build/lumen/; tools/lumen-art.py turns them
into the game's sprites. Run everything with one command:

  python tools/lumen-art.py [--only prism,pipe,cluster,shard,rock,lantern,ore,oreicon,research,icon]

Units are tiles; +Y is north, the viewer stands to the south and looks down at
45 degrees; the pictures are stretched afterwards so that a tile is as tall as
it is wide. Rule of the mod: nothing sticks out of the selection box, so for
every point y + z <= top of the box (`fit` prints it).

Lights are separate pictures, added to the body by the game: each emission and
each lamp belongs to a group (S daylight; R, G, B, W the Prism's lights; E the
crystals of the ground), and a picture shows one group alone.

Look chosen by the owner (2027-01-01): Prism B "the three spires", one crystal
spire per colour around a white heart.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector, noise

OUT, ONLY = sys.argv[sys.argv.index("--") + 1:][:2]
ONLY = set(ONLY.split(","))
QUICK = bool(os.environ.get("LUMEN_QUICK"))
PX = 128  # raw pixels per tile: twice the sprites
SQ2 = math.sqrt(2)
RGBW = {"R": (1, .06, .09), "G": (.08, 1, .22), "B": (.07, .22, 1), "W": (1, .90, .72)}
HUES = {"gold": (1, .44, .07), "rose": (1, .09, .30), "cyan": (.05, .56, 1), "violet": (.24, .08, 1)}
AXIS = .25  # height of the pipes' axis, as in families/pipe.py

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 12
scene.cycles.transparent_max_bounces = 24
scene.cycles.film_transparent_glass = True
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
bpy.ops.preferences.addon_enable(module="cycles")
preferences = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA"):
    try:
        preferences.compute_device_type = kind
        preferences.get_devices()
        for device in preferences.devices:
            device.use = True
        scene.cycles.device = "GPU"
        break
    except Exception:
        pass

GROUPS = []  # (group, socket or lamp data, value)


def lit_by(group, target, value):
    GROUPS.append((group, target, value))


# ---------------------------------------------------------------- materials

def material(name, color, metallic=0, roughness=.5, emit=None, strength=0, group="W", transmission=0, bump=0, scale=8):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    b = tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["IOR"].default_value = 1.45
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        lit_by(group, b.inputs["Emission Strength"], strength)
    if bump:
        noise, node = tree.nodes.new("ShaderNodeTexNoise"), tree.nodes.new("ShaderNodeBump")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 8
        node.inputs["Strength"].default_value = bump
        tree.links.new(noise.outputs["Fac"], node.inputs["Height"])
        tree.links.new(node.outputs[0], b.inputs["Normal"])
    return mat


def math_node(tree, operation, *values):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = operation
    for i, v in enumerate(values):
        if isinstance(v, (int, float)):
            node.inputs[i].default_value = v
        else:
            tree.links.new(v, node.inputs[i])
    return node


def crystal_material(name, color, group, low, high, top=1.5):
    """Lit from inside: dim at the foot, bright at the tip and on the edges."""
    mat = material(name, tuple(.16 + .84 * v for v in color), 0, .07, transmission=.55)
    tree = mat.node_tree
    b = tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*color, 1)
    place, split = tree.nodes.new("ShaderNodeNewGeometry"), tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(place.outputs["Position"], split.inputs[0])
    ramp = tree.nodes.new("ShaderNodeMapRange")
    for i, v in ((2, top), (3, low), (4, high)):
        ramp.inputs[i].default_value = v
    tree.links.new(split.outputs[2], ramp.inputs[0])
    facing = tree.nodes.new("ShaderNodeLayerWeight")
    facing.inputs[0].default_value = .45
    edge = math_node(tree, "MULTIPLY_ADD", facing.outputs["Facing"], .9, ramp.outputs[0])
    out = math_node(tree, "MULTIPLY", edge.outputs[0], 1)
    lit_by(group, out.inputs[1], 1.0)
    tree.links.new(out.outputs[0], b.inputs["Emission Strength"])
    return mat


def beam_material(name, color, group, strength):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    new = tree.nodes.new
    out, add, clear_, glow, facing = (new("ShaderNodeOutputMaterial"), new("ShaderNodeAddShader"),
                                      new("ShaderNodeBsdfTransparent"), new("ShaderNodeEmission"),
                                      new("ShaderNodeLayerWeight"))
    glow.inputs[0].default_value = (*color, 1)
    facing.inputs[0].default_value = .35
    inner = math_node(tree, "SUBTRACT", 1, facing.outputs["Facing"])
    power = math_node(tree, "MULTIPLY", inner.outputs[0], 0)
    lit_by(group, power.inputs[1], strength)
    tree.links.new(power.outputs[0], glow.inputs[1])
    tree.links.new(clear_.outputs[0], add.inputs[0])
    tree.links.new(glow.outputs[0], add.inputs[1])
    tree.links.new(add.outputs[0], out.inputs[0])
    return mat


def tube_glass():
    """The glass of the light pipes: nearly clear in the middle, bright edges. No
    refraction, so that the light the game draws underneath shows straight through."""
    mat = bpy.data.materials.new("tube")
    mat.use_nodes = True
    tree = mat.node_tree
    b, out = tree.nodes["Principled BSDF"], tree.nodes["Material Output"]
    b.inputs["Base Color"].default_value = (.62, .70, .86, 1)
    b.inputs["Roughness"].default_value = .12
    clear_, mix, facing = (tree.nodes.new("ShaderNodeBsdfTransparent"), tree.nodes.new("ShaderNodeMixShader"),
                           tree.nodes.new("ShaderNodeLayerWeight"))
    facing.inputs[0].default_value = .5
    edge = math_node(tree, "POWER", facing.outputs["Facing"], 2.6)
    amount = math_node(tree, "MULTIPLY_ADD", edge.outputs[0], .85, .07)
    tree.links.new(amount.outputs[0], mix.inputs[0])
    tree.links.new(clear_.outputs[0], mix.inputs[1])
    tree.links.new(b.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], out.inputs[0])
    return mat


pearl = material("pearl", (.44, .42, .50), .15, .28, bump=.05, scale=30)
night = material("night", (.035, .035, .06), .85, .32, bump=.08, scale=20)
gold = material("gold", (.95, .62, .22), 1, .22)
steel = material("steel", (.42, .44, .50), .95, .30)
rock = material("rock", (.17, .15, .24), .05, .75, bump=.55, scale=5)
pane = tube_glass()
lit = {k: material("lit" + k, tuple(v * .25 for v in c), 0, .2, c, 3.2, k) for k, c in RGBW.items()}
beam = {k: beam_material("beam" + k, c, k, 1.5) for k, c in RGBW.items()}
glass = {k: crystal_material("glass" + k, c, k, .35, 1.5) for k, c in RGBW.items()}
glass.update({k: crystal_material("glass" + k, c, "E", .14, 1.0) for k, c in HUES.items()})
metal_ti = material("titanium", (.30, .42, .68), .9, .34, bump=.35, scale=9)
sponge_mat = material("sponge", (.36, .38, .42), .55, .65, bump=.5, scale=14)


# ---------------------------------------------------------------- shapes

def finish(obj, mat, bevel=.02, smooth=False):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 3, "ANGLE"
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


def box(size, at, mat, bevel=.03, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=rotation)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat, bevel)


def cyl(r, depth, at, mat, rotation=(0, 0, 0), vertices=48, bevel=.015, r2=None, smooth=False,
        caps=True):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r, radius2=r if r2 is None else r2, depth=depth,
                                    location=at, rotation=rotation,
                                    end_fill_type="NGON" if caps else "NOTHING")
    return finish(bpy.context.object, mat, bevel, smooth)


def ring(major, minor, at, mat, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=72, minor_segments=14,
                                     location=at, rotation=rotation)
    return finish(bpy.context.object, mat, 0, True)


def sphere(r, at, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=at)
    obj = bpy.context.object
    obj.scale = scale
    return finish(obj, mat, 0, True)


def ico(subdivisions, r, at, mat, bevel=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=r, location=at)
    return finish(bpy.context.object, mat, bevel)


def between(a, b, r, mat, r2=None, vertices=32, caps=True):
    a, b = Vector(a), Vector(b)
    d = b - a
    return cyl(r, d.length, (a + b) / 2, mat, d.to_track_quat("Z", "Y").to_euler(), vertices, 0, r2, True, caps)


def crystal(base, height, r, mat, tilt=0, yaw=0, flat=1.0):
    """A six-sided crystal; `flat` squeezes its height (kept inside the box)."""
    up = Vector((math.sin(tilt) * math.cos(yaw), math.sin(tilt) * math.sin(yaw), math.cos(tilt)))
    turn, base = up.to_track_quat("Z", "Y").to_euler(), Vector(base)
    height *= flat
    cyl(r * .82, height * .68, base + up * height * .34, mat, turn, 6, .006, r)
    cyl(r, height * .32, base + up * height * .84, mat, turn, 6, .006, 0)


def lamp(at, color, energy, group, size=.3):
    data = bpy.data.lights.new("lamp", "POINT")
    data.color, data.shadow_soft_size = color, size
    lit_by(group, data, energy)
    obj = bpy.data.objects.new("lamp", data)
    obj.location = at
    scene.collection.objects.link(obj)


def octagon(r, z0, z1, mat, bevel=.04, y=0, deep=1.0):
    obj = cyl(r / math.cos(math.pi / 8), z1 - z0, (0, y, (z0 + z1) / 2), mat, (0, 0, math.pi / 8), 8, bevel)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    obj.scale = (1, deep, 1)
    return obj


def chamfered(x, y0, y1, cut, z0, z1, mat, bevel=.03):
    """A plate with cut corners, x wide on each side, from y0 to y1."""
    outline = [(-x + cut, y0), (x - cut, y0), (x, y0 + cut), (x, y1 - cut),
               (x - cut, y1), (-x + cut, y1), (-x, y1 - cut), (-x, y0 + cut)]
    mesh, n = bpy.data.meshes.new("plate"), len(outline)
    mesh.from_pydata([(a, b, z0) for a, b in outline] + [(a, b, z1) for a, b in outline], [],
                     [list(range(n))[::-1], list(range(n, 2 * n))]
                     + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    obj = bpy.data.objects.new("plate", mesh)
    scene.collection.objects.link(obj)
    return finish(obj, mat, bevel)


# ---------------------------------------------------------------- studio

world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
sky = world.node_tree.nodes.get("Background")
sky.inputs[0].default_value = (.62, .64, .80, 1)
lit_by("S", sky.inputs[1], .75)
sun_data = bpy.data.lights.new("sun", "SUN")
sun_data.angle, sun_data.color = math.radians(7), (1, .97, .95)
lit_by("S", sun_data, 2.8)
sun = bpy.data.objects.new("sun", sun_data)
sun.rotation_euler = Vector((.7, -.25, -.7)).normalized().to_track_quat("-Z", "Y").to_euler()  # shadows go right, as in the game
camera_data = bpy.data.cameras.new("camera")
camera_data.type, camera_data.sensor_fit = "ORTHO", "HORIZONTAL"
camera = bpy.data.objects.new("camera", camera_data)
bpy.ops.mesh.primitive_plane_add(size=40)
floor = bpy.context.object
floor.is_shadow_catcher = True
floor.hide_render = True
for studio_object in (sun, camera):
    scene.collection.objects.link(studio_object)
scene.camera = camera
STUDIO = {"sun", "camera", floor.name}


def models():
    return [o for o in bpy.data.objects if o.name not in STUDIO]


def clear():
    GROUPS[:] = [g for g in GROUPS if not (isinstance(g[1], bpy.types.Light) and g[1].name != "sun")]
    for o in models():
        bpy.data.objects.remove(o)


def shot(name, width, height, groups, at=(0, 0), pitch=45, samples=64, px=PX, gain=1):
    """Renders each of `groups` around the screen point `at` (tiles, y down). "shadow" is the cast shadow."""
    a = math.radians(pitch)
    squash = SQ2 if pitch == 45 else 1
    camera_data.ortho_scale = width
    camera.rotation_euler = (a, 0, 0)
    view, up = Vector((0, -math.sin(a), math.cos(a))), Vector((0, math.cos(a), math.sin(a)))
    camera.location = view * 40 + Vector((at[0], 0, 0)) - up * at[1] / squash
    scene.render.resolution_x = round(width * px)
    scene.render.resolution_y = round(height * px / squash)
    for g in groups:
        shadow = g == "shadow"
        for k, target, value in GROUPS:
            on = (value if k == "S" else value * gain) if k in ("S" if shadow else g) else 0
            if isinstance(target, bpy.types.Light):
                target.energy = on
            else:
                target.default_value = on
        if shadow:
            sky.inputs[1].default_value = 0
        floor.hide_render = not shadow
        for o in models():
            o.visible_camera = not shadow and o.type != "LIGHT"  # a lamp would show as a disc
        scene.cycles.samples = 16 if QUICK else (24 if shadow else samples)
        scene.render.filepath = os.path.join(OUT, f"{name}-{g}.png")
        bpy.ops.render.render(write_still=True)


def fit(name, half, top, bottom):
    """Checks the models against the selection box (tiles from the centre, upwards)."""
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    points = []
    for o in models():
        if o.type == "MESH":
            e = o.evaluated_get(graph)
            points += [e.matrix_world @ v.co for v in e.data.vertices]
    x = max(abs(p.x) for p in points)
    high, low = max(p.y + p.z for p in points), min(p.y + p.z for p in points)
    ok = x <= half + 1e-3 and high <= top + 1e-3 and low >= bottom - 1e-3
    print(f"FIT {name}: side {x:.2f}/{half} top {high:.2f}/{top} bottom {low:.2f}/{bottom} {'ok' if ok else 'OUT OF THE BOX'}")


# ---------------------------------------------------------------- the Prism

HEART = (0, -.28, .84)
SPIRES = {"R": (-.84, .16), "G": (0, -.98), "B": (.84, .16)}
RING_FRAMES = 24


def prism_body():
    chamfered(1.40, -1.42, 1.22, .34, 0, .25, night)
    for x, y in ((-1, 1), (1, 1), (-1, -1), (1, -1)):  # bolts of the base
        cyl(.05, .05, (x * 1.22, -.1 + y, .26), gold, vertices=6, bevel=.008)
    octagon(1.20, .25, .36, pearl, y=-.16, deep=.93)
    for i in range(8):  # the plate is made of eight panels
        a = (i + .5) * math.pi / 4
        between((.5 * math.cos(a), -.16 + .5 * math.sin(a) * .93, .352), (1.27 * math.cos(a), -.16 + 1.27 * math.sin(a) * .93, .352), .018, night, vertices=8)
    ring(.98, .028, (0, -.16, .37), gold).scale = (1, .93, 1)
    ring(.54, .03, (0, -.28, .385), lit["W"])
    cyl(.50, .09, (0, -.28, .39), night)
    for k, (x, y) in SPIRES.items():
        cyl(.27, .20, (x, y, .44), pearl, vertices=6, r2=.22)
        ring(.235, .028, (x, y, .54), gold)
        crystal((x, y, .48), 1.5, .23, glass[k], flat=.56)
        for j in range(3):
            a = math.atan2(y + .28, x) + j * 2.1
            crystal((x + .17 * math.cos(a), y + .17 * math.sin(a), .48), .62, .08, glass[k], .35, a, flat=.62)
        heart = Vector(HEART)
        between(heart, heart + (Vector((x, y, .84)) - heart) * .9, .022, beam[k], .06)
        lamp((x * 1.12, y * 1.05 - .04, .92), RGBW[k], 15, k)
    cyl(.25, .34, (HEART[0], HEART[1], HEART[2] + .17), glass["W"], vertices=6, bevel=.006, r2=0)
    cyl(.25, .34, (HEART[0], HEART[1], HEART[2] - .17), glass["W"], (math.pi, 0, 0), 6, .006, 0)
    lamp((0, -.62, .95), RGBW["W"], 13, "W")
    for i, k in enumerate("RGB"):  # one small window per colour on the front
        box((.20, .04, .11), ((i - 1) * .32, -1.425, .14), lit[k], .01)


def prism_rings(turn):
    """Two rings around the heart; turn goes from 0 to 1, a half turn that loops."""
    outer, inner = ring(.47, .024, HEART, gold), ring(.38, .018, HEART, steel)
    # a tilted ring spun about the vertical: the tilt first, then the spin
    outer.matrix_world = Matrix.Translation(HEART) @ Matrix.Rotation(2 * math.pi * turn, 4, "Z") @ Matrix.Rotation(.55, 4, "X")
    inner.matrix_world = Matrix.Translation(HEART) @ Matrix.Rotation(-2 * math.pi * turn, 4, "Z") @ Matrix.Rotation(-.75, 4, "X")
    return outer, inner


def prism():
    clear()
    prism_body()
    fit("prism", 1.5, 1.5, -1.5)
    rings = prism_rings(0)
    fit("prism with its rings", 1.5, 1.5, -1.5)
    shot("prism", 6, 6, ["shadow"])
    for o in rings:
        o.hide_render = True
    shot("prism", 6, 6, ["S", "W", "R", "G", "B"], samples=96)
    for o in models():  # the rings alone, cut where the heart and the spires stand before them
        o.is_holdout = True
    for i in range(RING_FRAMES):
        for o in rings:
            bpy.data.objects.remove(o)
        rings = prism_rings(i / RING_FRAMES)
        shot(f"prism-ring{i:02d}", 1.5, 1.5, ["S"], (0, -HEART[1] - HEART[2]), samples=48)


# ---------------------------------------------------------------- pipes of light

N, E, S_, W = (0, 1), (1, 0), (0, -1), (-1, 0)
# same order as families/pipe.py
KINDS = [
    ("straight_horizontal_window", (E, W)), ("straight_horizontal", (E, W)), ("straight_vertical", (N, S_)),
    ("straight_vertical_window", (N, S_)), ("straight_vertical_single", ()), ("corner_up_right", (N, E)),
    ("corner_up_left", (N, W)), ("corner_down_right", (S_, E)), ("corner_down_left", (S_, W)), ("t_up", (W, E, N)),
    ("t_down", (W, E, S_)), ("t_right", (N, S_, E)), ("t_left", (N, S_, W)), ("cross", (N, E, S_, W)),
    ("ending_up", (N,)), ("ending_down", (S_,)), ("ending_right", (E,)), ("ending_left", (W,)),
]
PIPE_R = .17  # the glass
JOINT_R = .20  # the metal joints, as thick as the other pipes
NODE = .25  # the metal reaches this far from the centre, the rest of each arm is glass
PIPE_FRAME = (2.25, 2, (.2, -.2))


def along(d, s, z=AXIS):
    return (d[0] * s, d[1] * s, z)


def collar(d, s, r=JOINT_R, width=.05, mat=None):
    return between(along(d, s - width / 2), along(d, s + width / 2), r, mat or steel, vertices=40)


def tube(d, a, b):
    """Glass from a to b, open at both ends."""
    between(along(d, a), along(d, b), PIPE_R, pane, vertices=48, caps=False)


def dome(d, s):
    sphere(JOINT_R - .01, along(d, s), steel, (.55, 1, 1) if d[0] else (1, .55, 1))
    collar(d, s, JOINT_R + .015, .05, gold)


def pipe_piece(kind, arms):
    if kind == "straight_vertical_single":
        between(along(N, -.2), along(N, .2), JOINT_R - .012, steel, vertices=40)
        dome(N, .22)
        dome(S_, .22)
        return
    if kind.endswith("_window"):
        # glass all along, and a quarter of tile more over the piece before (left or
        # above), which the game draws first: the light of this window runs over it
        d = (1, 0) if arms[0][0] else (0, -1)
        tube(d, -.75, .5)
        for s in (-.5, .5):
            ring(PIPE_R + .008, .018, along(d, s), steel, (0, math.pi / 2, 0) if d[0] else (math.pi / 2, 0, 0))
        return
    for d in arms:
        tube(d, NODE, .5)
        between(along(d, 0), along(d, NODE - .03), JOINT_R - .012, steel, vertices=40)
        collar(d, NODE - .025, JOINT_R + .01, .05, gold)
    if not kind.startswith("straight"):
        sphere(JOINT_R + (.02 if len(arms) > 2 else -.012), (0, 0, AXIS), steel)
    else:
        for s in (-.08, 0, .08):  # a ribbed sleeve
            collar(arms[0], s, JOINT_R + .004, .035)
    if len(arms) > 2:
        cyl(.12, .05, (0, 0, AXIS + .20), gold, vertices=8, bevel=.01)
    if len(arms) == 1:
        dome((-arms[0][0], -arms[0][1]), .05)


def ghosts(arms):
    """The neighbours' pipes: the shadow of a line has no seam (cut at the tile edge afterwards)."""
    for d in arms:
        between(along(d, .4), along(d, 1.6), PIPE_R, steel, vertices=32)


def ground_pipe(d):
    """The pipe dives into a collar: glass arm, gold joint, steel elbow."""
    tube(d, .30, .5)
    collar(d, .28, JOINT_R + .01, .05, gold)
    last = Vector(along(d, .28))
    for i in range(1, 25):
        a = math.pi / 2 * i / 24
        p = Vector(along(d, .28 - .36 * math.sin(a), .25 * math.cos(a)))
        between(last, p, JOINT_R - .012, steel, caps=False)
        sphere(JOINT_R - .012, p, steel)
        last = p
    x, y = d[0] * -.08, d[1] * -.08
    box((.60, .60, .05), (x, y, .025), night, .04)
    cyl(.27, .08, (x, y, .07), steel, vertices=40)
    ring(.235, .025, (x, y, .12), gold)


def pipe():
    w, h, at = PIPE_FRAME
    for i, (kind, arms) in enumerate(KINDS):
        clear()
        pipe_piece(kind, arms)
        shot(f"pipe{i:02d}", w, h, ["S"], at, samples=48)
        ghosts(arms)
        shot(f"pipe{i:02d}", w, h, ["shadow"], at)
    for i, d in enumerate((N, E, S_, W)):
        clear()
        ground_pipe(d)
        shot(f"ground{i}", w, h, ["S"], at, samples=48)
        ghosts((d,))
        shot(f"ground{i}", w, h, ["shadow"], at)


# ---------------------------------------------------------------- crystals, rocks

def stone(r, size, at, scale):
    """A broken block: a ball cut by random planes, so that it has flat faces and edges, then roughened."""
    planes = []
    for _ in range(13):
        n = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        planes.append((n, r.uniform(.52, .9)))
    o = ico(6, 1, at, rock)
    seat = Vector((r.uniform(0, 50), 0, 0))
    for v in o.data.vertices:
        d = v.co.normalized()
        reach = min([1.0] + [c / d.dot(n) for n, c in planes if d.dot(n) > .05])
        rough = noise.fractal(d * 3 + seat, 1, 2, 5)
        v.co = d * size * (reach + .05 * rough)
    o.scale = scale
    return o


def cluster(hue, seed, s=1.25):
    """Shapes: 0 one great crystal, 1 three tall ones, 2 a wide burst."""
    r, shape = random.Random(seed), seed % 3
    for i in range(3):
        stone(r, s * r.uniform(.30, .44), (r.uniform(-.30, .30) * s, r.uniform(-.30, .02) * s, .03), (1, .9, .5))
    for i in range(10):
        main = i < (1, 3, 4)[shape]
        a = i * 2.4 + seed
        if main:
            h = r.uniform(1.15, 1.35) if shape == 0 else r.uniform(.8, 1.15)
            thick = r.uniform(.17, .20) if shape == 0 else r.uniform(.11, .15)
            tilt = .08 if shape == 0 else r.uniform(.05, .35)
        else:
            h, thick, tilt = r.uniform(.35, .75), r.uniform(.05, .09), r.uniform(.4, .9)
        crystal((math.cos(a) * .14 * s, (-.14 + math.sin(a) * .10) * s, .04), h * s, thick * s, glass[hue], tilt, a)
    lamp((0, -.3 * s, .8 * s), HUES[hue], 55 * s * s, "E", .5)


def cluster_seed(c, v):
    return 3 * (7 * c + 2 * v + 1) + v


def clusters():
    for c, hue in enumerate(HUES):
        for v in range(3):
            clear()
            cluster(hue, cluster_seed(c, v))
            fit(f"cluster {hue} {v + 1}", 1.0, 1.7, -.9)
            shot(f"cluster-{hue}-{v + 1}", 4, 4, ["S", "shadow", "E"], (.25, -.45))


def shards():
    for c, hue in enumerate(HUES):
        for v in range(2):
            clear()
            r = random.Random(50 + 10 * c + v)
            for i in range(2 + v * 2):
                a = r.uniform(0, 6.28)
                crystal((math.cos(a) * .07 * i, math.sin(a) * .05 * i, 0), r.uniform(.2, .42), r.uniform(.04, .07),
                        glass[hue], r.uniform(.1, .8), a)
            lamp((0, -.15, .3), HUES[hue], 4, "E", .2)
            shot(f"shard-{hue}-{v + 1}", 1.5, 1.5, ["S", "E"], (0, -.12))


def boulder(seed, s):
    """A broken block of the moon's own rock."""
    r = random.Random(seed)
    for i in range(5):
        first = i == 0
        stone(r, s * (r.uniform(.62, .72) if first else r.uniform(.20, .40)),
              (0 if first else r.uniform(-.62, .62) * s, (-.12 if first else r.uniform(-.55, .1)) * s, .05 * s),
              (r.uniform(.9, 1.15), .85, r.uniform(.7, .95)))


def rocks():
    for v in range(3):
        clear()
        boulder(70 + v, 1.15)
        fit(f"rock {v + 1}", 1.2, 1.2, -1.2)
        shot(f"rock-{v + 1}", 4, 3, ["S", "shadow"], (.25, -.1))
    for v in range(6):
        clear()
        boulder(90 + v, .2 + .07 * (v % 3))
        shot(f"pebble-{v + 1}", 1.5, 1.5, ["S", "shadow"], (.1, 0))


# ---------------------------------------------------------------- the lantern

def lantern_model():
    chamfered(.92, -.95, .74, .2, 0, .17, night)
    octagon(.66, .17, .27, pearl, .03, -.12, .93)
    ring(.50, .026, (0, -.12, .28), gold)
    ring(.30, .022, (0, -.12, .285), lit["W"])
    for i in range(4):
        a = i * math.pi / 2 + .785
        between((.42 * math.cos(a), -.12 + .40 * math.sin(a), .27), (.20 * math.cos(a), -.12 + .18 * math.sin(a), .80), .028, gold)
    ring(.20, .030, (0, -.12, .80), gold)
    crystal((0, -.12, .26), .98, .15, glass["W"], flat=.80)
    for j in range(4):
        a = j * 1.57 + .2
        crystal((.13 * math.cos(a), -.12 + .13 * math.sin(a), .26), .32, .06, glass["W"], .35, a)
    lamp((0, -.42, .85), RGBW["W"], 9, "W")
    box((.26, .04, .07), (0, -.955, .09), lit["W"], .01)


def lantern():
    clear()
    lantern_model()
    fit("lantern", 1.0, 1.0, -1.0)
    shot("lantern", 4, 4, ["S", "shadow", "W"])


# ---------------------------------------------------------------- icons

def icon(name, size, at=(0, 0), pitch=45, groups="SRGBWE", px=PX, gain=.3):
    shot("icon-" + name, size, size, [groups], at, pitch, 128, px, gain)


def light_icon(k):
    """One solid per colour: red a pyramid, green a sphere in its ring, blue a cube, white a star."""
    mat = glass[k]
    if k == "R":
        turn = math.pi / 6 + .25
        cyl(.62, .95, (0, 0, .02), mat, (0, 0, turn), 3, .03, 0)
        foot = [(.60 * math.sin(-turn + i * 2 * math.pi / 3), .60 * math.cos(-turn + i * 2 * math.pi / 3), -.45) for i in range(3)]
        for i in range(3):
            between(foot[i], (0, 0, .48), .028, gold)
            between(foot[i], foot[(i + 1) % 3], .028, gold)
    elif k == "G":
        sphere(.42, (0, 0, 0), mat)
        ring(.60, .035, (0, 0, 0), gold, (.5, .35, 0))
    elif k == "B":
        box((.62, .62, .62), (0, 0, 0), mat, .02, (0, 0, .6))
        turn = Matrix.Rotation(.6, 4, "Z")
        q = [turn @ Vector((x * .31, y * .31, z * .31)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        for i in range(8):
            for j in range(i + 1, 8):
                if abs((q[i] - q[j]).length - .62) < .01:
                    between(q[i], q[j], .028, gold)
    else:
        sphere(.22, (0, 0, 0), mat)
        tilt = math.radians(52)
        for i in range(8):  # a star that faces the viewer
            a = i * math.pi / 4
            n = Vector((math.cos(a), math.sin(a) * math.cos(tilt), math.sin(a) * math.sin(tilt)))
            between(n * .1, n * (.72 if i % 2 == 0 else .46), .13, mat, 0, 6)
    lamp((0, -.9, .9), RGBW[k], 6, k)


def sponge(at=(0, 0, 0)):
    """Grey porous metal, two broken blocks: every vertex near the centre of a pore sinks."""
    for size, place, turn, count, seed in (((.86, .70, .46), (0, 0, .25), .35, 110, 1), ((.46, .42, .32), (-.02, .02, .60), -.3, 45, 2)):
        r = random.Random(seed)
        o = ico(7, 1, Vector(place) + Vector(at), sponge_mat)
        o.rotation_euler = (0, 0, turn)

        def surface(d):  # a block with rounded edges
            q = (abs(d.x) ** 5 + abs(d.y) ** 5 + abs(d.z) ** 5) ** -.2
            return Vector([d[i] * q * size[i] / 2 for i in range(3)])
        pores = []
        for _ in range(count):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.2, 1))).normalized()
            pores.append((surface(d), r.uniform(.022, .075)))
        for v in o.data.vertices:
            d = v.co.normalized()
            spot = surface(d)
            sunk = max([0] + [math.sqrt(max(0, 1 - ((spot - c).length / w) ** 2)) * w * 1.5 for c, w in pores])
            v.co = spot - d * sunk + d * .02 * noise.fractal(spot * 7, 1, 2, 4)


def icons():
    for k, name in (("R", "light-red"), ("G", "light-green"), ("B", "light-blue"), ("W", "light-white")):
        clear()
        light_icon(k)
        icon(name, 1.7, pitch=52, groups="S" + k)
    clear()
    r = random.Random(4)
    for i, (x, y, s) in enumerate(((-.30, .12, .36), (.30, .16, .33), (.02, -.24, .40), (-.02, .05, .30))):
        o = stone(r, s * 1.15, (x, y, s * .6 + (.34 if i == 3 else 0)), (1, 1, 1))
        o.data.materials[0] = metal_ti
    for x, y, z, a in ((-.1, -.42, .5, -1.4), (.36, -.1, .5, .2), (-.42, -.1, .45, 2.9)):
        crystal((x, y, z), .34, .08, glass["violet"], .7, a)
    icon("raw-titanium", 1.65, (0, -.28), 52, "S")
    clear()
    sponge()
    icon("titanium-sponge", 1.55, (0, -.32), 52, "S")
    clear()
    heart, chlorine = material("ti-atom", (.50, .58, .72), .6, .25), material("cl-atom", (.72, .78, .12), 0, .2)
    bond = material("bond", (.55, .56, .60), .7, .3)
    sphere(.30, (0, 0, 0), heart)
    for p in ((0, .1, .58), (-.54, .1, -.22), (.54, .1, -.22), (.02, -.50, -.30)):
        between((0, 0, 0), p, .05, bond)
        sphere(.235, p, chlorine)
    icon("titanium-chloride", 1.75, (0, -.05), 75, "S")
    clear()
    prism_body()
    prism_rings(.1)
    icon("prism", 3.15, (0, -.04))
    clear()
    lantern_model()
    icon("flux-lantern", 2.1, (0, -.02))
    for name in ("light-pipe", "light-pipe-to-ground"):
        clear()
        if name == "light-pipe":
            tube(E, -.5, .5)
            for s in (-1, 1):
                collar(E, s * .42, JOINT_R + .015, .12)
                collar(E, s * .34, JOINT_R + .02, .035, gold)
            for k, a, b in (("R", -.46, -.14), ("G", -.14, .16), ("B", .16, .46)):
                between((a, 0, AXIS), (b, 0, AXIS), .105, lit[k])
        else:
            ground_pipe(E)
            between((.30, 0, AXIS), (.48, 0, AXIS), .105, lit["B"])
        for o in models():  # seen from a corner
            o.matrix_world = Matrix.Rotation(math.radians(-30), 4, "Z") @ o.matrix_world
        icon(name, 1.25, (0, -.22 if name == "light-pipe" else -.12), 45, "SRGB")
    for c, hue in enumerate(HUES):
        clear()
        cluster(hue, cluster_seed(c, 1))
        icon("cluster-" + hue, 2.7, (0, -.42), 45, "SE")
    research()


def research():
    """Titanium refining: the sponge and a finished bar, before the flask of chloride."""
    clear()
    clear_glass = tube_glass()
    liquid = material("chloride", (.62, .66, .16), 0, .15, (.55, .62, .10), .35, "S")
    x, y = .42, .30
    sphere(.44, (x, y, .46), clear_glass)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=.40, location=(x, y, .46))
    o = finish(bpy.context.object, liquid, 0, True)
    for v in o.data.vertices:
        v.co.z = min(v.co.z, .06)
    between((x, y, .84), (x, y, 1.30), .13, clear_glass)
    ring(.14, .03, (x, y, 1.30), gold)
    ring(.24, .04, (x, y, .05), steel)
    sponge((-.48, .12, 0))
    bar = material("titanium-bar", (.50, .58, .74), 1, .24)
    for i in range(2):
        box((.94, .24, .17), (-.05 + .07 * i, -.56 + .03 * i, .09 + .18 * i), bar, .04, (0, 0, .16))
    icon("titanium-refining", 2.1, (-.02, -.44), 52, "S", 256)


# ---------------------------------------------------------------- deposits

ORE_LUMPS = (19, 16, 13, 10, 8, 6, 4, 3)  # per stage, from a full deposit to the last crumbs


def instance(mesh, place, turn, scale):
    o = bpy.data.objects.new("lump", mesh)
    scene.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(place) @ turn.to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))


def ore_places(r, count):
    """Spots of an irregular heap, about a tile and a half wide, evenly spread; the first ones are the biggest."""
    places = []
    while len(places) < count:
        tries = []
        for _ in range(8):
            a, d = r.uniform(0, 2 * math.pi), math.sqrt(r.random())
            tries.append((math.cos(a) * d * .62 - .05, math.sin(a) * d * .52 - .06))
        places.append(max(tries, key=lambda t: min([9] + [math.dist(t, q) for q in places])))
    return places


def ores():
    """Each deposit is one picture: 8 stages down, 8 variations across, two tiles a frame, as in the base game."""
    from mathutils import Euler
    for kind in ("regolith", "titanium", "light-crystal"):
        clear()
        r = random.Random(kind)
        if kind == "light-crystal":
            gem = crystal_material("gem", (1, .56, .10), "E", .25, 1.3, .42)
            crystal((0, 0, 0), 1, .17, gem)
            bpy.ops.object.select_all(action="DESELECT")
            pieces = [o for o in models() if o.type == "MESH"]
            for o in pieces:
                o.select_set(True)
                o.modifiers.clear()
            bpy.context.view_layer.objects.active = pieces[0]
            bpy.ops.object.join()
            bpy.context.scene.cursor.location = (0, 0, 0)
            bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
            shapes, mats = [bpy.context.object.data], None
        else:
            shapes = []
            mats = material("ore-" + kind, *ORE_LOOKS[kind],
                            bump=.4, scale=12)
            for i in range(10):
                o = stone(r, 1, (0, 0, 0), (1, 1, 1))
                o.data.materials[0] = mats
                shapes.append(o.data)
        pebble = stone(r, 1, (0, 0, 0), (1, 1, 1)).data
        for mesh in shapes + [pebble]:
            mesh.use_fake_user = True
        for o in models():
            bpy.data.objects.remove(o)
        for stage in range(8):
            for v in range(8):
                x0, y0 = v * 2 - 7, 7 - stage * 2
                for i, (x, y) in enumerate(ore_places(r, ORE_LUMPS[stage])):
                    spin = Euler((r.uniform(0, 6.3), r.uniform(0, 6.3), r.uniform(0, 6.3)))
                    at = Vector((x0 + x * (.9 if kind == "light-crystal" else 1), y0 + y, 0))  # its shadows are longer
                    if kind == "light-crystal":
                        size = r.uniform(.07, .11)
                        instance(pebble, at + Vector((0, 0, .01)), spin, (size, size, size))
                        for k in range(3 if i < 6 else 2):
                            a, lean = r.uniform(0, 6.3), r.uniform(.05, .75)
                            h = r.uniform(.24, .40) if k == 0 else r.uniform(.12, .22)
                            instance(shapes[0], at, Euler((0, lean, a)), (h * .85, h * .85, h))
                    else:
                        size = (r.uniform(.14, .19) if i < 3 else r.uniform(.07, .125)) * (1.1 if kind == "regolith" else 1)
                        instance(r.choice(shapes), at + Vector((0, 0, size * .45)), spin, (size, size, size * r.uniform(.75, 1)))
        shot("ore-" + kind, 16, 16, ["S", "shadow"] + (["E"] if kind == "light-crystal" else []), gain=.42)
        for mesh in shapes + [pebble]:
            mesh.use_fake_user = False


ORE_LOOKS = {"regolith": ((.60, .55, .70), 0, .85), "titanium": ((.44, .56, .76), .80, .32)}


def ore_icons():
    """The ores in the hand and on belts, four heaps each, of the same lumps as the deposits. Their outlines differ:
    a low heap of round dusty lumps, a few spiky crystals, blocks of dark rock studded
    with blue nuggets (the ore must not look like raw titanium, one blue lump)."""
    spots = {
        "regolith": [[(-.34, .14, .30), (.30, .18, .33), (-.02, -.24, .36), (.44, -.26, .18), (-.46, -.28, .17), (0, .10, .24)],
                     [(-.28, -.08, .40), (.34, .08, .30), (.14, -.38, .20), (-.02, .32, .22), (.48, -.28, .13)],
                     [(.02, .06, .44), (-.44, -.20, .22), (.38, -.26, .25), (-.10, -.42, .15)],
                     [(-.38, .18, .25), (.10, .26, .28), (.42, -.06, .24), (-.14, -.22, .34), (.28, -.40, .16)]],
        "titanium": [[(-.30, .08, .40), (.34, .16, .34), (.10, -.34, .33)],
                     [(-.24, -.06, .42), (.36, .10, .32), (.22, -.38, .20)],
                     [(.10, .06, .42), (-.42, -.16, .27), (.34, -.40, .18)],
                     [(-.36, .14, .30), (.22, .20, .36), (.02, -.32, .32)]],
    }
    for kind, heaps in spots.items():
        mat = material("icon-" + kind, *ORE_LOOKS[kind], bump=.4, scale=9)
        dark = material("icon-rock-" + kind, (.15, .12, .17), 0, .8, bump=.5, scale=8)
        for v, heap in enumerate(heaps):
            clear()
            r = random.Random(f"{kind}{v}")
            for x, y, size in heap:
                o = stone(r, size, (x, y, size * .55), (1, 1, .9))
                o.data.materials[0] = dark if kind == "titanium" else mat
                if kind == "titanium":  # nuggets on the faces turned to the viewer
                    for k in range(4):
                        a, b = -math.pi / 2 + (k - 1.5) * .95 + r.uniform(-.2, .2), (.25, 1.0)[k % 2] + r.uniform(-.1, .15)
                        d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
                        o = stone(r, size * r.uniform(.28, .38), Vector((x, y, size * .55)) + d * size * .68, (1, 1, 1))
                        o.data.materials[0] = mat
            icon(f"ore-{kind}-{v}", 1.9, (0, -.15), 52, "S")
    gem = crystal_material("gem-icon", (1, .56, .10), "E", .25, 1.2, .9)
    sets = [[(-.26, .04, .62, .15, .35, 2.7), (.08, .12, .92, .19, .06, .4), (.34, -.06, .58, .14, .50, .1), (.02, -.30, .40, .12, .75, 4.6)],
            [(-.08, .06, .86, .19, .30, 3.0), (.28, -.10, .56, .15, .45, .2)],
            [(.04, .04, .98, .21, .10, 1.2), (-.22, -.16, .46, .13, .70, 3.7)],
            [(-.28, .00, .58, .15, .45, 2.9), (.02, .06, .72, .17, .05, 0), (.30, .00, .60, .15, .50, .2)]]
    for v, heap in enumerate(sets):
        clear()
        r = random.Random(f"gem{v}")
        for x, y, h, thick, lean, a in heap:
            crystal((x, y, .05), h, thick, gem, lean, a)
        stone(r, .24, (.02, -.02, .03), (1.5, 1, .7))
        icon(f"ore-light-crystal-{v}", 1.7, (0, -.35), 52, "SE", gain=.38)


# ---------------------------------------------------------------- research pictures

def chip(at, turn, k):
    """The photonic processor: a dark board, gold pins, traces of light around a crystal."""
    before = set(models())
    box((1.5, 1.2, .14), (0, 0, .07), night, .04)
    for i in range(5):
        for side in (-1, 1):
            box((.11, .20, .05), (-.56 + i * .28, side * .66, .04), gold, .015)
    for y in (-.45, -.16, .16, .45):
        box((1.2, .05, .03), (0, y, .15), lit[k], .01)
    box((.50, .44, .12), (0, 0, .18), steel, .03)
    crystal((0, 0, .22), .52, .15, glass[k])
    place(set(models()) - before, at, turn)


def matrix(at, turn):
    """The photonic matrix: nine crystals in a steel tray."""
    before = set(models())
    box((1.5, 1.5, .10), (0, 0, .05), night, .03)
    for a in range(4):
        x, y = round(math.cos(a * math.pi / 2)) * .72, round(math.sin(a * math.pi / 2)) * .72
        box((.09 if x else 1.53, 1.53 if x else .09, .26), (x, y, .13), steel, .03)
    for i in range(3):
        for j in range(3):
            crystal(((i - 1) * .44, (j - 1) * .44, .10), .46, .11, glass["W"])
    place(set(models()) - before, at, turn)


def place(objects, at, turn, scale=1):
    bpy.context.view_layer.update()
    move = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(scale, 4)
    for o in objects:
        o.matrix_world = move @ o.matrix_world


def titanium_lumps(at, s, seed):
    r = random.Random(seed)
    for x, y, size in ((-.24, .06, .30), (.22, .10, .27), (.02, -.20, .33)):
        o = stone(r, size * s, Vector(at) + Vector((x * s, y * s, size * s * .5)), (1, 1, 1))
        o.data.materials[0] = metal_ti


def research_pictures():
    # refining: a crystal over the Prism, split into three beams
    clear()
    prism_body()
    prism_rings(.1)
    top = Vector((0, -.28, 1.95))
    cyl(.24, .42, top + Vector((0, 0, .21)), glass["gold"], vertices=6, bevel=.008, r2=0)
    cyl(.24, .42, top - Vector((0, 0, .21)), glass["gold"], (math.pi, 0, 0), 6, .008, 0)
    for k, (x, y) in SPIRES.items():
        between(top + (Vector((x, y, 1.25)) - top) * .16, (x, y, 1.25), .035, lit[k])
    icon("research-refining", 3.2, (0, -.37), 50, "SRGBWE", 192, .34)
    # power: the lantern inside the colour wheel, three arrows that chase each other
    clear()
    lantern_model()
    place(models(), (0, .1, 0), 0, 1.15)
    view = Matrix.Translation((0, .12, .42)) @ Matrix.Rotation(math.radians(50), 4, "X")  # faces the viewer
    for i, k in enumerate("RGB"):
        start = math.radians(100 - 120 * i)
        points = [view @ Vector((1.52 * math.cos(start - math.radians(2.8 * j)), 1.52 * math.sin(start - math.radians(2.8 * j)), 0))
                  for j in range(31)]
        for a, b in zip(points, points[1:]):
            between(a, b + (b - a) * .12, .10, lit[k], caps=False)
        sphere(.10, points[0], lit[k])
        ahead = (points[-1] - points[-2]).normalized()
        between(points[-1] - ahead * .04, points[-1] + ahead * .42, .24, lit[k], 0)
    icon("research-power", 4.0, (0, -.40), 50, "SRGBWE", 192, .26)
    # processors: the processor in blue light, the raw titanium that comes with it
    clear()
    chip((-.08, .30, 0), -.35, "B")
    titanium_lumps((.66, -.84, 0), 1.0, 11)
    lamp((-.1, -.2, 1.3), RGBW["B"], 28, "B", .3)
    icon("research-processors", 2.9, (0, -.10), 50, "SB", 192, .42)
    # rocket: the matrix, and the rocket that leaves in a pillar of light
    clear()
    x, y = .42, .70
    cyl(.66, .14, (x, y, .07), night, vertices=8, bevel=.03)
    ring(.52, .04, (x, y, .15), gold)
    ring(.38, .05, (x, y, .16), lit["W"])
    between((x, y, .16), (x, y, .62), .34, beam["W"], .20)
    between((x, y, .62), (x, y, 1.72), .23, pearl, .23)
    sphere(.23, (x, y, 1.72), pearl, (1, 1, 2.2))
    for z in (.72, 1.60):
        ring(.235, .025, (x, y, z), gold)
    sphere(.085, (x, y - .205, 1.38), lit["B"])
    for i in range(3):
        a = i * 2 * math.pi / 3 - math.pi / 2
        box((.30, .05, .42), (x + .33 * math.cos(a), y + .33 * math.sin(a), .72), night, .02, (0, 0, a))
    matrix((-.34, -.42, 0), -.35)
    lamp((-.3, -.9, 1.2), RGBW["W"], 20, "W")
    icon("research-rocket", 3.5, (0, -.65), 50, "SWB", 192, .30)


for part, build in (("prism", prism), ("pipe", pipe), ("cluster", clusters), ("shard", shards), ("rock", rocks),
                    ("lantern", lantern), ("ore", ores), ("oreicon", ore_icons), ("research", research_pictures), ("icon", icons)):
    if part in ONLY:
        build()
print("LUMEN done", sorted(ONLY))
