"""What the models of the moons share (lumen.py, moons.py): the studio, the
materials, the shapes, and `shot`, which renders one picture per light. Run
inside Blender by tools/lumen-art.py and tools/moons-art.py, which pass
-- <folder of the raw pictures> <parts>.

Units are tiles; +Y is north, the viewer stands to the south and looks down at
45 degrees; the pictures are stretched afterwards so that a tile is as tall as
it is wide. Rule of the mod: nothing sticks out of the selection box, so for
every point y + z <= top of the box (`fit` prints it).

Lights are separate pictures, added to the body by the game: each emission and
each lamp belongs to a group (S is daylight), and a picture shows one group
alone. An object marked `lit_only` (an arc, a stream of molten gold) is left
out of the daylight picture: it exists only while the machine works.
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


def tube_glass(name="tube", color=(.62, .70, .86)):
    """The glass of the pipes of the moons: nearly clear in the middle, bright edges. No
    refraction, so that the light the game draws underneath shows straight through."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    b, out = tree.nodes["Principled BSDF"], tree.nodes["Material Output"]
    b.inputs["Base Color"].default_value = (*color, 1)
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


def crust(name, dark, hot, scale=3, width=.06, strength=6, rough=.8, group="W", patch=None):
    """Dark skin with glowing cracks; `patch` (0..1): only where a slow noise is higher."""
    mat = material(name, dark, .1, rough, bump=.5, scale=12)
    t = mat.node_tree
    b = t.nodes["Principled BSDF"]
    vor, ramp, noise_, mix = (t.nodes.new("ShaderNodeTexVoronoi"), t.nodes.new("ShaderNodeMapRange"),
                              t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMixRGB"))
    coord = t.nodes.new("ShaderNodeTexCoord")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = scale
    noise_.inputs["Scale"].default_value = 4
    mix.inputs[0].default_value = .12
    t.links.new(coord.outputs["Object"], noise_.inputs["Vector"])
    t.links.new(coord.outputs["Object"], mix.inputs[1])
    t.links.new(noise_.outputs["Color"], mix.inputs[2])
    t.links.new(mix.outputs[0], vor.inputs["Vector"])
    t.links.new(vor.outputs["Distance"], ramp.inputs[0])
    for i, v in ((1, 0), (2, width), (3, 1), (4, 0)):
        ramp.inputs[i].default_value = v
    glow = ramp.outputs[0]
    if patch is not None:
        slow, where = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMapRange")
        slow.inputs["Scale"].default_value = 1.6
        place_ = t.nodes.new("ShaderNodeNewGeometry")
        t.links.new(place_.outputs["Position"], slow.inputs["Vector"])
        t.links.new(slow.outputs["Fac"], where.inputs[0])
        where.inputs[1].default_value, where.inputs[2].default_value = patch, patch + .08
        glow = math_node(t, "MULTIPLY", glow, where.outputs[0]).outputs[0]
    out = math_node(t, "MULTIPLY", glow, 1)
    lit_by(group, out.inputs[1], strength)
    b.inputs["Emission Color"].default_value = (*hot, 1)
    t.links.new(out.outputs[0], b.inputs["Emission Strength"])
    return mat


def meat(name, a, b, rough=.24, scale=6, bump=.3, sss=.35, emit=None, strength=0, mottled=False, group="E"):
    """Wet tissue of two colours, light goes a little through it."""
    mat = material(name, a, 0, rough, emit, strength, group, bump=bump, scale=scale)
    tree = mat.node_tree
    p = tree.nodes["Principled BSDF"]
    p.inputs["Coat Weight"].default_value = .55
    p.inputs["Coat Roughness"].default_value = .12
    p.inputs["Subsurface Weight"].default_value = sss
    p.inputs["Subsurface Radius"].default_value = (.35, .09, .05)
    p.inputs["Subsurface Scale"].default_value = .2
    spots, ramp, mix = tree.nodes.new("ShaderNodeTexNoise"), tree.nodes.new("ShaderNodeMapRange"), tree.nodes.new("ShaderNodeMixRGB")
    spots.inputs["Scale"].default_value = scale * .55
    spots.inputs["Detail"].default_value = 5
    ramp.inputs[1].default_value, ramp.inputs[2].default_value = .36, .64
    mix.inputs[1].default_value, mix.inputs[2].default_value = (*a, 1), (*b, 1)
    tree.links.new(spots.outputs["Fac"], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], mix.inputs[0])
    tree.links.new(mix.outputs[0], p.inputs["Base Color"])
    if mottled:  # the light comes through where the skin is thin
        thin = math_node(tree, "MULTIPLY_ADD", ramp.outputs[0], .9, .12)
        out = math_node(tree, "MULTIPLY", thin.outputs[0], 1)
        for i, (group_, target, value) in enumerate(GROUPS):
            if target == p.inputs["Emission Strength"]:
                GROUPS[i] = (group_, out.inputs[1], value)
        tree.links.new(out.outputs[0], p.inputs["Emission Strength"])
    return mat


pearl = material("pearl", (.44, .42, .50), .15, .28, bump=.05, scale=30)
night = material("night", (.035, .035, .06), .85, .32, bump=.08, scale=20)
gold = material("gold", (.95, .62, .22), 1, .22)
steel = material("steel", (.42, .44, .50), .95, .30)
rock = material("rock", (.17, .15, .24), .05, .75, bump=.55, scale=5)
pane = tube_glass()
bronze = material("bronze", (.55, .30, .14), 1, .34)
darkbody = material("darkbody", (.10, .085, .08), .5, .6, bump=.2, scale=12)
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


def shot(name, width, height, groups, at=(0, 0), pitch=45, samples=64, px=PX, gain=1, black=False):
    """Renders each of `groups` around the screen point `at` (tiles, y down). "shadow" is the cast shadow.
    `black`: the lights alone on black, or a flame with nothing behind it is lost (it has no alpha)."""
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
        scene.render.film_transparent = not black or "S" in g or shadow
        for o in models():
            o.visible_camera = not shadow and o.type != "LIGHT"  # a lamp would show as a disc
            o.hide_render = bool(o.get("lit_only")) and g in ("S", "shadow")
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


def knobbly(o, size, scale, seed=0):
    """Takes the lathe out of a shape: its skin goes up and down."""
    seat = Vector((seed * 7.3, seed * 3.1, 0))
    for q in o.data.vertices:
        n = q.co.normalized() if q.co.length > 1e-4 else Vector((0, 0, 1))
        q.co += n * size * noise.fractal(q.co * scale + seat, 1, 2, 3)
    return o


def over(o, points, r, mat, taper=0, lift=.4):
    """A vessel that runs on the skin of `o`, whatever its shape: `points` are around it, in its own space."""
    bpy.context.view_layer.update()
    line = []
    for p in points:
        ok, near, normal, _ = o.closest_point_on_mesh(Vector(p))
        line.append(o.matrix_world @ (near + normal * r * lift))
    return wire(line, r, mat, taper=taper)


def place(objects, at, turn, scale=1):
    bpy.context.view_layer.update()
    move = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(scale, 4)
    for o in objects:
        o.matrix_world = move @ o.matrix_world


def lump(seed, s, at, mat, scale=(1, 1, 1)):
    o = stone(random.Random(seed), s, at, scale)
    o.data.materials[0] = mat
    return o


def lathe(profile, at, mat, n=64, smooth=True, solid=0):
    """Turned shape: profile [(radius, z)]."""
    verts, faces = [], []
    for r, z in profile:
        for i in range(n):
            a = 2 * math.pi * i / n
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(profile) - 1):
        for i in range(n):
            k = (i + 1) % n
            faces.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    mesh = bpy.data.meshes.new("lathe")
    mesh.from_pydata(verts, [], faces)
    o = bpy.data.objects.new("lathe", mesh)
    o.location = at
    scene.collection.objects.link(o)
    return finish(o, mat, 0, smooth)


def wire(points, r, mat, closed=False, taper=0):
    c = bpy.data.curves.new("wire", "CURVE")
    c.use_fill_caps = True
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = "3D", r, 6, 10
    s = c.splines.new("NURBS")
    s.points.add(len(points) - 1)
    for i, (p, q) in enumerate(zip(s.points, points)):
        p.co = (*q, 1)
        p.radius = 1 - taper * i / (len(points) - 1)
    s.order_u, s.use_endpoint_u, s.use_cyclic_u = 3, True, closed
    o = bpy.data.objects.new("wire", c)
    c.materials.append(mat)
    scene.collection.objects.link(o)
    return o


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


ORE_LUMPS = (19, 16, 13, 10, 8, 6, 4, 3)  # per stage, from a full deposit to the last crumbs
