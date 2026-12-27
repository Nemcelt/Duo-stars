"""Binary turret: the mission reward, rendered in Blender (imported by render.py).

An obsidian drum (3x3) and a crown of eight claws (look B "the Crown", chosen by
the owner, 2026-12-27) hold a gyroscope on a pivot spindle: an outer meridian
ring spinning about the vertical axis and an inner gimbal tumbling inside it.
Like the other turrets, it rises above the top of its selection box. In the cage, a binary star: an orange giant
pulled into a teardrop, feeding a stream of plasma into the accretion disk of a
small blue-white star. The plasma surfaces boil (4D noise), the stream flows,
the disk turns, and both stars light the rings with their own colour.

The base is drawn in Factorio's projection (the world stretched by sqrt(2) on
Y and Z, see render.py); the cage is a true 3D object seen from 45 degrees, so
the stars stay round and the rings read as proper ellipses.

Writes to tools/models/build/entity/binary-turret/:
  base-<pass>.png                      the fixed drum and claws (color, shadow, glow)
  <state>-<frame>-<pass>.png           the cage (color, glow) for each STATES frame
  frames.json                          screen position and size of the stars per frame,
                                       for the coronas, flares and lights added by binary_art.py
"""

import json
import math
import os

import bpy
from mathutils import Quaternion, Vector

NAME = "duo-stars-binary-turret"
KEY = "binary-turret"

# Sprite frames: size in pixels, shift in tiles (Factorio sprite shift, y down).
# Read by binary_art.py and copied in prototypes/binary-turret.lua.
FRAMES = {
    "base": {"frame": (224, 320), "shift": (0, -0.85)},
    "base-shadow": {"frame": (448, 320), "shift": (1.8, 0.3)},
    "head": {"frame": (224, 224), "shift": (0, -1.72)},
}
CORE_HEIGHT = 1.72  # screen height of the orbit centre (the beam source), in tiles

# Animation states: frames, energy (brightness) at the start and the end, and
# how many turns the orbit makes over the loop. The rings make half a turn
# (meridian) and a full turn (gimbal) per orbit, so every loop is seamless.
STATES = {
    "idle": {"frames": 64, "energy": (1.0, 1.0)},     # folded: slow and calm
    "wake": {"frames": 12, "energy": (1.0, 1.7)},     # preparing: one fast spin, brightening
    "attack": {"frames": 32, "energy": (1.7, 1.7)},   # prepared and attacking: fast and bright
}

# Binary system, before CAGE_SCALE (true 3D, around the orbit centre).
ORANGE_ORBIT, BLUE_ORBIT = 0.40, 0.62   # distance of each star to the barycentre
ORANGE_RADIUS, BLUE_RADIUS = 0.33, 0.14
DISK = (0.17, 0.40)                     # accretion disk, inner and outer radius
MERIDIAN, GIMBAL = 1.32, 1.15           # ring radii
ORBIT_TILT = math.radians(-20)          # the far side of the orbit dips: an ellipse on screen
CAGE_SCALE = 0.86                       # the whole cage, in tiles
CAGE_RADIUS = CAGE_SCALE * (MERIDIAN + 0.05)  # the sphere the claws follow
SPINDLE_TOP = CORE_HEIGHT - CAGE_RADIUS / math.sqrt(2)  # model height where the meridian sits

QUICK = bool(os.environ.get("BINARY_QUICK"))  # test renders: two frames per state only
ONLY = os.environ.get("BINARY_ONLY", "").split()  # "base idle wake attack": render these parts only (parallel runs)

H = {}  # render.py helpers, filled by register()


def register(namespace):
    """Called by render.py with its globals: adds the model and its icon view."""
    H.update(namespace)
    namespace["MODELS"][NAME] = model_icon
    namespace["ICON_VIEW"][NAME] = (0, 32)


# ---------------------------------------------------------------- materials

def emitter(name, color, strength, alpha=None):
    """A part that always shines, in the colour and the glow pass alike."""
    if name in H["MATERIALS"]:
        return H["MATERIALS"][name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    emission = nodes.new("ShaderNodeEmission")
    emission.name = "emission"
    emission.inputs["Color"].default_value = (*color, 1)
    emission.inputs["Strength"].default_value = strength
    links.new(emission.outputs[0], nodes["Material Output"].inputs["Surface"])
    mat["strength"] = strength
    H["MATERIALS"][name] = mat
    return mat


def node(nodes, kind, **inputs):
    n = nodes.new(kind)
    for key, value in inputs.items():
        n.inputs[key].default_value = value
    return n


def math_node(nodes, links, op, a, b=None, c=None):
    """A math node on values or sockets; returns its output socket."""
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    for socket, value in ((0, a), (1, b), (2, c)):
        if value is None:
            continue
        if isinstance(value, (int, float)):
            n.inputs[socket].default_value = value
        else:
            links.new(value, n.inputs[socket])
    return n.outputs[0]


def ramp_node(nodes, stops):
    r = nodes.new("ShaderNodeValToRGB")
    elements = r.color_ramp.elements
    while len(elements) < len(stops):
        elements.new(0.5)
    for element, (position, color) in zip(elements, stops):
        element.position = position
        element.color = (*color, 1)
    return r


def star_material(name, stops, strength, scale):
    """Boiling plasma: 4D noise through a heat ramp, darker at the limb.
    `drive`: the mapping offset and W values set per frame (seamless loop)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.name = "drift"
    links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    noise = node(nodes, "ShaderNodeTexNoise", Scale=scale, Detail=9.0, Roughness=0.62)
    noise.noise_dimensions = "4D"
    noise.name = "boil"
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    heat = ramp_node(nodes, stops)
    links.new(noise.outputs["Fac"], heat.inputs[0])
    facing = nodes.new("ShaderNodeLayerWeight")
    facing.inputs["Blend"].default_value = 0.5
    limb = node(nodes, "ShaderNodeMapRange")
    limb.inputs[1].default_value, limb.inputs[2].default_value = 0.0, 1.0
    limb.inputs[3].default_value, limb.inputs[4].default_value = 1.0, 0.5
    links.new(facing.outputs["Facing"], limb.inputs[0])
    shade = nodes.new("ShaderNodeMix")
    shade.data_type = "RGBA"
    shade.blend_type = "MULTIPLY"
    shade.inputs[0].default_value = 1.0
    links.new(heat.outputs[0], shade.inputs[6])
    links.new(limb.outputs[0], shade.inputs[7])
    emission = nodes.new("ShaderNodeEmission")
    emission.name = "emission"
    emission.inputs["Strength"].default_value = strength
    links.new(shade.outputs[2], emission.inputs["Color"])
    links.new(emission.outputs[0], nodes["Material Output"].inputs["Surface"])
    mat["strength"] = strength
    return mat


def stream_material():
    """The mass-transfer stream: orange at the giant, white-hot midway, blue at the
    disk, with clumps of plasma flowing along it (U runs along the stream)."""
    mat = bpy.data.materials.new("binary_stream")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    coords = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["UV"], split.inputs[0])
    u = split.outputs["X"]
    phase = nodes.new("ShaderNodeValue")
    phase.name = "phase"
    waves = []
    for count, speed in ((5, 3), (9, 5)):  # clumps: whole periods per loop, seamless
        a = math_node(nodes, links, "MULTIPLY", u, float(count))
        b = math_node(nodes, links, "MULTIPLY_ADD", phase.outputs[0], -float(speed), a)
        waves.append(math_node(nodes, links, "SINE", math_node(nodes, links, "MULTIPLY", b, 2 * math.pi)))
    clumps = math_node(nodes, links, "MULTIPLY_ADD", math_node(nodes, links, "MAXIMUM", waves[0], waves[1]), 0.32, 0.68)
    fade_in = math_node(nodes, links, "SMOOTH_MIN", math_node(nodes, links, "MULTIPLY", u, 12.0), 1.0, 0.3)
    facing = nodes.new("ShaderNodeLayerWeight")
    facing.inputs["Blend"].default_value = 0.35
    edge = math_node(nodes, links, "SUBTRACT", 1.0, facing.outputs["Facing"])
    alpha = math_node(nodes, links, "MULTIPLY", math_node(nodes, links, "MULTIPLY", clumps, fade_in), edge)
    alpha = math_node(nodes, links, "MINIMUM", math_node(nodes, links, "MULTIPLY", alpha, 1.6), 1.0)
    heat = ramp_node(nodes, [(0.0, (1.0, 0.42, 0.06)), (0.4, (1.0, 0.8, 0.5)), (0.7, (0.75, 0.85, 1.0)),
                             (1.0, (0.4, 0.62, 1.0))])
    links.new(u, heat.inputs[0])
    emission = nodes.new("ShaderNodeEmission")
    emission.name = "emission"
    emission.inputs["Strength"].default_value = 1.5
    links.new(heat.outputs[0], emission.inputs["Color"])
    clear = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(alpha, mix.inputs[0])
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    mat["strength"] = 1.5
    return mat


def disk_material():
    """Accretion disk: white-hot inside, violet-blue outside, two spiral arms."""
    mat = bpy.data.materials.new("binary_disk")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    coords = nodes.new("ShaderNodeTexCoord")
    split = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Object"], split.inputs[0])
    length = nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    links.new(coords.outputs["Object"], length.inputs[0])
    r = length.outputs["Value"]
    radial = nodes.new("ShaderNodeMapRange")
    radial.inputs[1].default_value, radial.inputs[2].default_value = DISK[0], DISK[1]
    radial.inputs[3].default_value, radial.inputs[4].default_value = 1.0, 0.0
    links.new(r, radial.inputs[0])
    angle = math_node(nodes, links, "ARCTAN2", split.outputs["Y"], split.outputs["X"])
    arms = math_node(nodes, links, "MULTIPLY_ADD", angle, 2.0, math_node(nodes, links, "MULTIPLY", r, 34.0))
    arms = math_node(nodes, links, "MULTIPLY_ADD", math_node(nodes, links, "SINE", arms), 0.3, 0.7)
    soft = math_node(nodes, links, "POWER", radial.outputs[0], 0.6)
    alpha = math_node(nodes, links, "MULTIPLY", soft, arms)
    heat = ramp_node(nodes, [(0.0, (0.25, 0.15, 1.0)), (0.55, (0.15, 0.45, 1.0)), (1.0, (0.70, 0.85, 1.0))])
    links.new(radial.outputs[0], heat.inputs[0])
    emission = nodes.new("ShaderNodeEmission")
    emission.name = "emission"
    emission.inputs["Strength"].default_value = 1.35
    links.new(heat.outputs[0], emission.inputs["Color"])
    clear = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(alpha, mix.inputs[0])
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    mat["strength"] = 1.35
    return mat


def binary_palette(p):
    p["hull"] = H["material"]("binary_hull", (0.10, 0.11, 0.15), 0.85, 0.34, noise=0.2)
    p["deck"] = H["material"]("binary_deck", (0.07, 0.075, 0.10), 0.6, 0.55, noise=0.3)
    p["obsidian"] = H["material"]("binary_obsidian", (0.028, 0.030, 0.042), 0.75, 0.24, noise=0.15)
    p["blue_line"] = emitter("binary_blue_line", (0.22, 0.50, 1.0), 1.15)
    p["orange_line"] = emitter("binary_orange_line", (1.0, 0.42, 0.06), 1.15)
    p["white_line"] = emitter("binary_white_line", (0.85, 0.82, 1.0), 1.3)
    p["orange_star"] = star_material("binary_orange_star", [
        (0.30, (0.40, 0.03, 0.0)), (0.45, (0.85, 0.22, 0.02)), (0.58, (1.0, 0.50, 0.10)), (0.75, (1.0, 0.72, 0.32))],
        1.15, 5.0)
    p["blue_star"] = star_material("binary_blue_star", [
        (0.30, (0.12, 0.30, 1.0)), (0.55, (0.45, 0.68, 1.0)), (0.80, (0.90, 0.95, 1.0))], 1.5, 9.0)
    p["prominence"] = emitter("binary_prominence", (1.0, 0.32, 0.05), 1.4)
    p["stream"] = stream_material()
    p["disk"] = disk_material()
    p["hot_spot"] = emitter("binary_hot_spot", (0.9, 0.92, 1.0), 2.5)
    return p


# ---------------------------------------------------------------- shapes

def empty(name, parent, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = location
    return obj


def under(parent):
    """Context: the shapes built inside are parented to `parent`."""
    class Scope:
        def __enter__(self):
            self.outer = H["ROOT"].get("root")
            H["ROOT"]["root"] = parent
            return parent

        def __exit__(self, *_):
            H["ROOT"]["root"] = self.outer
    return Scope()


def bezier(p0, p1, p2, p3, n):
    pts = []
    for k in range(n + 1):
        t = k / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        pts.append(Vector(p0) * a + Vector(p1) * b + Vector(p2) * c + Vector(p3) * d)
    return pts


def tube(points, radii, mat, sides=12, name="tube"):
    """A tube along `points` with a radius per point; U runs along it (0 to 1)."""
    mesh = bpy.data.meshes.new(name)
    verts, faces, n = [], [], len(points)
    up = Vector((0, 0, 1))
    for i, point in enumerate(points):
        tangent = (points[min(i + 1, n - 1)] - points[max(i - 1, 0)]).normalized()
        side = tangent.cross(up)
        if side.length < 1e-3:
            side = tangent.cross(Vector((1, 0, 0)))
        side.normalize()
        normal = side.cross(tangent).normalized()
        for s in range(sides):
            a = 2 * math.pi * s / sides
            verts.append(point + (side * math.cos(a) + normal * math.sin(a)) * radii[i])
    for i in range(n - 1):
        for s in range(sides):
            t = (s + 1) % sides
            faces.append((i * sides + s, i * sides + t, (i + 1) * sides + t, (i + 1) * sides + s))
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    uv = mesh.uv_layers.new(name="UVMap")
    for face in mesh.polygons:
        for loop in face.loop_indices:
            vi = mesh.loops[loop].vertex_index
            uv.data[loop].uv = ((vi // sides) / (n - 1), (vi % sides) / sides)
    for face in mesh.polygons:
        face.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return H["finish"](obj, mat)


def flat_ring(radius, width, thickness, location, mat, rotation=(0, 0, 0), n=128):
    return H["prism"](H["circle"](radius, n), radius - width, -thickness / 2, thickness / 2, location, mat, rotation, 0.004)


# ---------------------------------------------------------------- the drum and its crown

def cup(gap, a0, a1, centre, squash, limit=1.43, n=14):
    """Points (distance outwards, height) following the cage at `gap` from
    angle `a0` to `a1` in degrees (0: its equator, -90: its bottom)."""
    out = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        out.append((min((CAGE_RADIUS + gap) * math.cos(a), limit), centre + (CAGE_RADIUS + gap) * squash * math.sin(a)))
    return out


def seam(points, radius, mat, turn, side=0.0):
    """A thin tube along `points` (as cup), on the claw turned by `turn`, `side` off its middle."""
    c, s = math.cos(turn), math.sin(turn)
    return tube([Vector((d * c + side * s, d * s - side * c, z)) for d, z in points], [radius] * len(points), mat,
                sides=8, name="seam")


def crown(p, centre=CORE_HEIGHT, squash=1 / math.sqrt(2)):
    """The fixed base, 3x3 tiles: the drum, eight claws round the cage and the
    spindle. `centre`, `squash`: height of the orbit centre and of the cage in
    model space (Factorio's projection flattens it; the icon does not)."""
    prism, box, cylinder, cone, torus, sphere = (H[k] for k in ("prism", "box", "cylinder", "cone", "torus", "sphere"))
    for radius, z0, z1, mat in ((1.44, 0, 0.14, "dark_steel"), (1.36, 0.14, 0.42, "obsidian"), (1.40, 0.38, 0.44, "silver"),
                                (1.22, 0.44, 0.52, "deck"), (0.74, 0.52, 0.66, "obsidian"), (0.76, 0.63, 0.67, "silver")):
        prism(H["circle"](radius, 64), 0, z0, z1, (0, 0, 0), p[mat], bevel=0.03 if z1 - z0 > 0.08 else 0.012)
    for k in range(16):  # windows round the drum, blue and orange in turn
        a = (k + 0.5) * math.pi / 8
        box((0.05, 0.2, 0.1), (1.35 * math.cos(a), 1.35 * math.sin(a), 0.27), p["blue_line" if k % 2 else "orange_line"],
            0.012, (0, 0, a))
    for k in range(8):
        a = (k + 0.5) * math.pi / 4
        light = p["blue_line" if k % 2 else "orange_line"]
        inner = cup(0.05, -66, -8, centre, squash)
        outer = cup(0.25, -8, -50, centre, squash, 1.42)
        tip = (inner[-1][0] + 0.05, inner[-1][1] + 0.12)
        prism(inner + [tip] + outer + [(1.2, 0.5), (0.8, 0.5)], 0, -0.105, 0.105, (0, 0, 0), p["obsidian"],
              (math.pi / 2, 0, a), 0.03)
        seam(cup(0.265, -12, -48, centre, squash), 0.03, p["silver"], a)
        for side in (-0.11, 0.11):  # light lines along both faces
            seam(cup(0.13, -56, -14, centre, squash), 0.022, light, a, side)
    # pivot spindle up to the meridian ring
    top = centre - CAGE_RADIUS * squash
    cylinder(0.46, 0.10, (0, 0, 0.71), p["hull"])
    torus(0.46, 0.025, (0, 0, 0.76), p["gold"])
    cylinder(0.30, 0.08, (0, 0, 0.79), p["dark_steel"])
    cone(0.20, 0.09, top - 0.80, (0, 0, (top + 0.80) / 2), p["titanium"])
    sphere(0.07, (0, 0, top), p["white_line"])


# ---------------------------------------------------------------- the cage

class Cage:
    """The moving parts, under one empty at the orbit centre (true 3D)."""

    def __init__(self, p, parent, tilt=ORBIT_TILT, lights=True):
        torus, cylinder, box, sphere, cone = (H[k] for k in ("torus", "cylinder", "box", "sphere", "cone"))
        self.root = parent
        self.meridian = empty("meridian", parent)
        with under(self.meridian):
            flat_ring(MERIDIAN, 0.15, 0.095, (0, 0, 0), p["titanium"], rotation=(math.pi / 2, 0, 0))
            for y in (-0.049, 0.049):  # glowing grooves on both faces
                flat_ring(MERIDIAN - 0.05, 0.024, 0.006, (0, y, 0), p["blue_line"], rotation=(math.pi / 2, 0, 0))
            for k in range(36):  # dial ticks outside
                a = k * math.pi / 18
                long = k % 3 == 0
                box((0.02, 0.05, 0.06 if long else 0.035), ((MERIDIAN + 0.02) * math.sin(a), 0, (MERIDIAN + 0.02) * math.cos(a)),
                    p["gold"], 0.004, (0, a, 0))
            for side in (-1, 1):  # pivots of the gimbal, with an orange bearing light
                cylinder(0.035, 0.2, (side * (GIMBAL + 0.07), 0, 0), p["gold"], rotation=(0, math.pi / 2, 0), vertices=16)
                torus(0.07, 0.022, (side * (MERIDIAN - 0.02), 0, 0), p["dark_steel"], rotation=(0, math.pi / 2, 0))
                sphere(0.04, (side * (MERIDIAN + 0.03), 0, 0), p["orange_line"])
            cone(0.06, 0.0, 0.16, (0, 0, MERIDIAN + 0.1), p["gold"])  # crown
            sphere(0.045, (0, 0, MERIDIAN + 0.02), p["white_line"])
            cylinder(0.07, 0.08, (0, 0, -MERIDIAN + 0.01), p["dark_steel"], vertices=24)
        self.gimbal = empty("gimbal", self.meridian)
        with under(self.gimbal):
            flat_ring(GIMBAL, 0.105, 0.074, (0, 0, 0), p["gold"])
            for z in (-0.038, 0.038):
                flat_ring(GIMBAL - 0.045, 0.018, 0.005, (0, 0, z), p["orange_line"])
            for side in (-1, 1):
                sphere(0.045, (0, side * GIMBAL, 0), p["blue_line"])
                box((0.05, 0.12, 0.08), (0, side * (GIMBAL - 0.02), 0), p["titanium"], 0.01)
                box((0.1, 0.05, 0.08), (side * (GIMBAL - 0.02), 0, 0), p["titanium"], 0.01)
        # The binary itself, in the tilted orbit plane.
        self.plane = empty("orbit-plane", parent)
        self.plane.rotation_euler = (tilt, 0, 0)
        self.orbit = empty("orbit", self.plane)
        with under(self.orbit):
            self.orange = sphere(ORANGE_RADIUS, (-ORANGE_ORBIT, 0, 0), p["orange_star"], scale=(1.12, 1, 1))
            self.blue = sphere(BLUE_RADIUS, (BLUE_ORBIT, 0, 0), p["blue_star"])
            # the stream leaves the giant at the inner Lagrange point and curls into the disk
            hit = Vector((BLUE_ORBIT + DISK[1] * math.cos(math.radians(215)), DISK[1] * math.sin(math.radians(215)), 0))
            tangent = Vector((-math.sin(math.radians(215)), math.cos(math.radians(215)), 0))
            start = Vector((-ORANGE_ORBIT + ORANGE_RADIUS * 1.1, 0, 0))
            path = bezier(start, start + Vector((0.16, 0.015, 0)), hit - tangent * 0.13, hit, 24)
            self.stream = tube(path, [0.05 - 0.032 * (i / 24) ** 0.8 for i in range(25)], p["stream"], sides=10,
                               name="stream")
            self.hot_spot = sphere(0.032, tuple(hit), p["hot_spot"])
        self.disk = empty("disk", self.orbit, (BLUE_ORBIT, 0, 0))
        with under(self.disk):
            H["prism"](H["circle"](DISK[1], 64), DISK[0], -0.004, 0.004, (0, 0, 0), p["disk"], bevel=0)
        # prominences: loops of plasma on the giant's limb
        self.prominences = []
        with under(self.orange):
            for direction, turn, height in (((-0.4, 0.8, 0.45), 0.0, 0.1), ((-0.6, -0.7, -0.3), 1.2, 0.08),
                                            ((0.1, 0.3, 0.95), 2.2, 0.07)):
                d = Vector(direction).normalized()
                t = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
                t.rotate(Quaternion(d, turn))
                arc = []
                for k in range(13):
                    s = math.pi * k / 12
                    arc.append(d * (ORANGE_RADIUS * 0.97 + height * math.sin(s)) + t * (0.07 * math.cos(s)))
                # the giant is stretched 1.12 times towards its companion
                loop = tube([Vector((v.x * 1.12, v.y, v.z)) for v in arc], [0.011] * 13, p["prominence"], sides=6,
                            name="prominence")
                self.prominences.append(loop)
        self.emitters = [o for o in parent.children_recursive if o.type == "MESH" and o.active_material
                         and "strength" in o.active_material]
        self.lights = []
        if lights:  # each star lights the rings in its colour
            for star, color, energy in ((self.orange, (1.0, 0.5, 0.16), 55.0), (self.blue, (0.5, 0.65, 1.0), 40.0)):
                data = bpy.data.lights.new("star-light", "POINT")
                data.color = color
                data.energy = energy
                data.shadow_soft_size = 0.15
                light = bpy.data.objects.new("star-light", data)
                bpy.context.scene.collection.objects.link(light)
                light.parent = star
                light["energy"] = energy
                self.lights.append(light)
        self.materials = {m.name: m for m in (p["orange_star"], p["blue_star"], p["stream"], p["disk"])}

    def pose(self, turn, energy, boil):
        """`turn`: progress through one orbit (0 to 1); `boil`: progress of the
        surface loop (0 to 1); `energy` scales every light."""
        a = 2 * math.pi * turn
        self.orbit.rotation_euler = (0, 0, a)
        self.meridian.rotation_euler = (0, 0, -a / 2)
        self.gimbal.rotation_euler = (a, 0, 0)
        self.disk.rotation_euler = (0, 0, 2 * a)
        for mat in self.materials.values():
            mat.node_tree.nodes["emission"].inputs["Strength"].default_value = mat["strength"] * energy
        for mat, amount in ((self.materials["binary_orange_star"], 0.45), (self.materials["binary_blue_star"], 0.6)):
            b = 2 * math.pi * boil
            mat.node_tree.nodes["drift"].inputs["Location"].default_value = (0, 0, amount * math.sin(b))
            mat.node_tree.nodes["boil"].inputs["W"].default_value = amount * math.cos(b)
        self.materials["binary_stream"].node_tree.nodes["phase"].outputs[0].default_value = turn
        for light in self.lights:
            light.data.energy = light["energy"] * energy


# ---------------------------------------------------------------- icon

def model_icon(p):
    """Icon: the whole turret, the stars seen apart."""
    p = binary_palette(p)
    root = H["ROOT"]["root"]
    height = SPINDLE_TOP + CAGE_RADIUS
    with under(empty("crown", root)):
        crown(p, height, 1.0)
    centre = empty("cage", root, (0, 0, height))
    centre.scale = (CAGE_SCALE,) * 3
    cage = Cage(p, centre, tilt=math.radians(8), lights=True)
    cage.pose(0.1, 1.3, 0.0)


# ---------------------------------------------------------------- entity frames

def screen(world, shift_y):
    """Pixel position in a frame centred at `shift_y` tiles (Factorio shift, y down)."""
    up = (world.y + world.z) / math.sqrt(2)
    return world.x * H["PX_PER_TILE"], -(up + shift_y) * H["PX_PER_TILE"]


def render_entity():
    """Base and cage frames of the Binary turret (see the module docstring)."""
    H["reset_scene"]()
    H["MATERIALS"].clear()
    scene = bpy.context.scene
    p = binary_palette(H["palette"]())
    stretch = empty("stretch", None)
    stretch.scale = (1, math.sqrt(2), math.sqrt(2))
    base_root = empty("crown", stretch)
    with under(base_root):
        crown(p)
    # the cage cancels the stretch: true 3D around the orbit centre
    centre = empty("cage", stretch, (0, 0, CORE_HEIGHT))
    centre.scale = (CAGE_SCALE, CAGE_SCALE / math.sqrt(2), CAGE_SCALE / math.sqrt(2))
    cage = Cage(p, centre)
    ground_mesh = bpy.data.meshes.new("ground")
    ground_mesh.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("ground", ground_mesh)
    scene.collection.objects.link(ground)
    ground.parent = stretch
    ground.is_shadow_catcher = True
    background = H["sky"](0.95)
    light = H["sun"](4.4)
    camera_data = bpy.data.cameras.new("camera")
    camera_data.type = "ORTHO"
    camera = bpy.data.objects.new("camera", camera_data)
    scene.collection.objects.link(camera)
    camera.rotation_euler = (math.radians(45), 0, 0)
    scene.camera = camera
    up = Vector((0, math.cos(math.radians(45)), math.sin(math.radians(45))))
    base_meshes = [o for o in base_root.children_recursive if o.type == "MESH"]
    cage_meshes = [o for o in centre.children_recursive if o.type == "MESH"]
    for obj in cage.emitters:  # light does not cast shadows
        obj.visible_shadow = False
    out = os.path.join(H["BUILD"], "entity", KEY)
    os.makedirs(out, exist_ok=True)

    from families import kit as family_kit
    fit_size = family_kit.footprint(KEY, 1)
    fit_originals = {}

    def shoot(path, part, render_pass):
        # inside the selection box (CLAUDE.md): see families/kit.py fit_meshes
        family_kit.fit_meshes(base_root, base_meshes + cage_meshes, fit_size, fit_originals,
                              top_free=KEY in family_kit.FIT_TOP_FREE)
        spec = FRAMES[part + ("-shadow" if render_pass == "shadow" else "")]
        width, height = spec["frame"]
        sx, sy = spec["shift"]
        camera_data.ortho_scale = max(width, height) / H["PX_PER_TILE"]
        camera.location = Vector((0, -30, 30)) + Vector((sx, 0, 0)) - up * sy
        scene.render.resolution_x, scene.render.resolution_y = width, height
        H["glow_pass"](render_pass == "glow")
        for obj in base_meshes + cage_meshes:
            mine = obj in (base_meshes if part == "base" else cage_meshes)
            if render_pass == "shadow":  # the base shadow holds the whole turret
                obj.hide_render, obj.is_holdout = False, False
            else:
                # the cage is hidden from the base frames; the base hides the cage behind it
                obj.hide_render = not mine and part == "base"
                obj.is_holdout = not mine
            obj.visible_camera = render_pass != "shadow"
        ground.hide_render = render_pass != "shadow"
        light.hide_render = render_pass == "glow"
        for star_light in cage.lights:
            star_light.hide_render = render_pass != "color"
        background.inputs[1].default_value = 0.0 if render_pass == "glow" else 0.95
        scene.render.film_transparent = render_pass != "glow"
        scene.cycles.samples = {"color": 48, "shadow": 24, "glow": 16}[render_pass]
        H["render"](os.path.join(out, path + "-" + render_pass + ".png"))

    cage.pose(0.0, 1.0, 0.0)
    if not ONLY or "base" in ONLY:
        for render_pass in ("color", "shadow", "glow"):
            shoot("base", "base", render_pass)

    meta = {"frames": FRAMES, "states": {}}
    head_shift = FRAMES["head"]["shift"][1]
    for state, spec in STATES.items():
        count = spec["frames"]
        e0, e1 = spec["energy"]
        frames = []
        for f in range(count):
            t = f / count
            if state == "wake":  # one turn, easing in, with a flash at the end
                turn = t * t
                energy = e0 + (e1 - e0) * t + 0.5 * math.sin(math.pi * t) ** 4
            else:
                turn = t
                energy = e0 if state == "idle" else e0 * (1 + 0.1 * math.sin(2 * math.pi * 4 * t))
            cage.pose(turn, energy, t)
            bpy.context.view_layer.update()
            stars = {}
            for key, obj, radius in (("orange", cage.orange, ORANGE_RADIUS), ("blue", cage.blue, BLUE_RADIUS)):
                world = obj.matrix_world.translation
                x, y = screen(world, head_shift)
                stars[key] = {"x": x, "y": y, "r": radius * CAGE_SCALE * H["PX_PER_TILE"],
                              "ground": (world.x, world.y / math.sqrt(2)), "depth": world.z - world.y}
            frames.append({"turn": turn, "energy": energy, "stars": stars})
            if QUICK and f % (count // 2) or ONLY and state not in ONLY:
                continue
            for render_pass in ("color", "glow"):
                shoot(f"{state}-{f}", "head", render_pass)
        meta["states"][state] = frames
    with open(os.path.join(out, "frames.json"), "w") as file:
        json.dump(meta, file, indent=1)
