"""Nauvis petrochemistry buildings (docs/NAUVIS.md, part B), rendered in
Blender (imported by render.py, which calls register()).

Seven procedural models, built facing north like the game's direction 0
(model +Y is north, the viewer is to the south). Each building is rendered in
the directions it needs (two when its pipe connections are the same after a
half turn), in Factorio's projection (64 px per tile, drawn at scale 0.5),
with the sun from the top left like render.py's buildings. Per direction:
  body-<dir>-color.png    the building (animated parts left out)
  body-<dir>-shadow.png   its shadow on the ground, in a frame of its own
  body-<dir>-glow.png     glowing parts, lit (drawn while working)
  anim-<name>-<dir>-<f>.png  frames of an animated part: the flare flame, the
                          arc, the sparks (glow) or the cooling fan (colour),
                          the rest of the building hiding what it covers
  frames.json             frame size and shift of every sheet (tiles)
Frames are fitted to the model, so a model can change without touching them
by hand; tools/models/petrochemistry_art.py makes the sheets and the Lua
table that prototypes/petrochemistry/looks.lua copies (python
tools/models/petrochemistry_art.py --check compares the two).

Pipe connections are drawn as flanged nozzles exactly where the fluid boxes of
prototypes/petrochemistry/init.lua connect (FLUID below).
"""

import json
import math
import os
import random

import bpy
import bmesh
from mathutils import Vector

H = {}  # render.py helpers, filled by register()
SQ2 = math.sqrt(2)
DIRECTIONS = ("north", "east", "south", "west")

# key: directions rendered and the paint colour of tier 1 (saturated: the tier
# paint of tools/make-graphics.py repaints it on tiers 2 to 6).
BUILDINGS = {
    "gas-plant": {"directions": 4, "paint": (0.36, 0.62, 0.22)},
    "steam-cracker": {"directions": 4, "paint": (0.72, 0.30, 0.55)},
    "chlor-alkali-cell": {"directions": 2, "paint": (0.62, 0.70, 0.12)},
    "air-separator": {"directions": 2, "paint": (0.18, 0.42, 0.85)},
    "arc-furnace": {"directions": 2, "paint": (0.48, 0.28, 0.80)},
    "oxygen-converter": {"directions": 2, "paint": (0.85, 0.42, 0.12)},
    "cooling-tower": {"directions": 2, "paint": (0.12, 0.62, 0.58)},
}
NAMES = {"duo-stars-" + key: key for key in BUILDINGS}

# Pipe connections of each building facing north (prototypes/petrochemistry/init.lua):
# Factorio tile position (x, y, y down) and the side the pipe leaves by.
CHEMICAL_PLANT = [((-1, -1), "north"), ((1, -1), "north"), ((-1, 1), "south"), ((1, 1), "south")]
FLUID = {
    "gas-plant": [((-1, 2), "south"), ((1, 2), "south"), ((-2, -2), "north"), ((0, -2), "north"), ((2, -2), "north")],
    "steam-cracker": [((0, -2), "north"), ((-1, -1), "west"), ((0, 2), "south"),
                      ((1, 1), "east"), ((-1, 1), "west")],  # the last two: dry gas fuel
    "chlor-alkali-cell": CHEMICAL_PLANT,
    "air-separator": [((0, -2), "north"), ((0, 2), "south")],
    "arc-furnace": CHEMICAL_PLANT,
    "oxygen-converter": CHEMICAL_PLANT,
    "cooling-tower": CHEMICAL_PLANT,
}
SIDES = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0)}
NOZZLE_Z = 0.3  # height of a nozzle's axis: vanilla pipes meet it there

SAMPLES = {"color": 96, "shadow": 32, "glow": 32, "anim-glow": 24, "anim-color": 48}
MARGIN = 6  # px around the fitted frames
GLOW_MARGIN = 12  # px around glowing animated parts (make.py adds a halo)
QUICK = bool(os.environ.get("PETRO_QUICK"))  # test renders: few samples
KEEP_ANIMS = bool(os.environ.get("DUO_KEEP_ANIMS"))  # see families/kit.py


def register(namespace):
    """Called by render.py with its globals: adds the icon models and views."""
    H.update(namespace)
    for name, key in NAMES.items():
        namespace["MODELS"][name] = (lambda k: lambda p: build_model(k, p))(key)
        namespace["ICON_VIEW"][name] = (0, 45)


# ---------------------------------------------------------------- building context

class Model:
    """What a model builder gets: the palette, groups for animated parts."""

    def __init__(self, key, p):
        self.key = key
        self.p = p
        self.root = H["ROOT"]["root"]
        self.anims = {}  # name: {"kind", "frames", "group", "set"}

    def under(self, parent):
        class Under:
            def __enter__(self):
                self.previous = H["ROOT"].get("root")
                H["ROOT"]["root"] = parent

            def __exit__(self, *args):
                H["ROOT"]["root"] = self.previous
        return Under()

    def empty(self, name, parent=None, location=(0, 0, 0)):
        obj = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = parent or self.root
        obj.location = location
        return obj

    def anim(self, name, kind, frames, location=(0, 0, 0)):
        """An animated part: `kind` "glow" (only drawn lit, in the glow pass) or
        "color". Returns its group; set its frames with frame_groups or `set`."""
        group = self.empty(name, location=location)
        self.anims[name] = {"kind": kind, "frames": frames, "group": group,
                            "members": lambda f: descendants(group),  # objects drawn in frame f
                            "set": lambda f: None}  # poses the part for frame f
        return group

    def frame_groups(self, name):
        """One sub-group per frame of the animation `name`: frame f draws only
        the objects of its group."""
        spec = self.anims[name]
        groups = [self.empty(f"{name}-{f}", spec["group"]) for f in range(spec["frames"])]
        spec["members"] = lambda f: descendants(groups[f])
        return groups


def emitter(name, color, strength):
    """A part that only exists lit (flame, arc, sparks): pure emission."""
    materials = H["MATERIALS"]
    if name in materials:
        return materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color, 1)
    emission.inputs["Strength"].default_value = strength
    links.new(emission.outputs[0], nodes["Material Output"].inputs["Surface"])
    materials[name] = mat
    return mat


def petro_palette(key, p):
    m = H["material"]
    p = dict(p)
    p["paint"] = m("petro_paint_" + key, BUILDINGS[key]["paint"], 0.3, 0.45, noise=0.1)
    p["concrete"] = m("petro_concrete", (0.50, 0.49, 0.47), 0.0, 0.9, noise=0.35)
    p["refractory"] = m("petro_refractory", (0.44, 0.42, 0.39), 0.0, 0.85, noise=0.4)  # unsaturated: no tier paint
    p["pipe"] = m("petro_pipe", (0.50, 0.52, 0.55), 0.85, 0.35, noise=0.15)
    p["rubber"] = m("petro_rubber", (0.06, 0.06, 0.065), 0.0, 0.7)
    p["graphite"] = m("petro_graphite", (0.10, 0.10, 0.11), 0.4, 0.45, noise=0.3)
    p["insulator"] = m("petro_insulator", (0.82, 0.80, 0.76), 0.0, 0.3)
    p["frost"] = m("petro_frost", (0.80, 0.86, 0.92), 0.0, 0.75, noise=0.35)
    p["sulfur"] = m("petro_sulfur", (0.86, 0.78, 0.30), 0.0, 0.8, noise=0.3)
    p["water"] = m("petro_water", (0.10, 0.20, 0.24), 0.2, 0.08)
    # Glowing parts: dark in the colour pass, lit in the glow pass (render.py materials).
    p["fire_window"] = m("petro_fire_window", (0.10, 0.07, 0.06), 0.0, 0.3, glow=(1.0, 0.45, 0.10),
                         cold=(0.11, 0.08, 0.07), emit=((1.0, 0.40, 0.08), 0.15))
    p["lamp_amber"] = m("petro_lamp_amber", (0.20, 0.15, 0.08), 0.0, 0.3, glow=(1.0, 0.65, 0.20), cold=(0.20, 0.16, 0.10))
    p["lamp_green"] = m("petro_lamp_green", (0.10, 0.18, 0.10), 0.0, 0.3, glow=(0.40, 1.0, 0.35), cold=(0.12, 0.18, 0.12))
    p["window_warm"] = m("petro_window_warm", (0.14, 0.15, 0.17), 0.3, 0.15, glow=(1.0, 0.82, 0.50), cold=(0.14, 0.15, 0.17))
    p["cold_light"] = m("petro_cold_light", (0.62, 0.74, 0.86), 0.0, 0.25, glow=(0.35, 0.70, 1.0), cold=(0.55, 0.66, 0.78))
    p["sight"] = m("petro_sight", (0.62, 0.70, 0.20), 0.0, 0.08, transmission=0.4, glow=(0.75, 1.0, 0.20),
                   cold=(0.55, 0.62, 0.18), emit=((0.70, 1.0, 0.2), 0.2))
    p["hot_mouth"] = m("petro_hot_mouth", (0.12, 0.06, 0.04), 0.0, 0.8, glow=(1.0, 0.50, 0.10), cold=(0.14, 0.07, 0.04),
                       emit=((1.0, 0.45, 0.1), 0.3))
    p["arc_bath"] = m("petro_arc_bath", (0.10, 0.06, 0.12), 0.0, 0.7, glow=(0.45, 0.22, 0.75), cold=(0.10, 0.07, 0.12),
                      emit=((0.7, 0.4, 1.0), 0.1))
    p["electrode_tip"] = m("petro_electrode_tip", (0.12, 0.09, 0.08), 0.3, 0.5, glow=(1.0, 0.55, 0.25),
                           cold=(0.12, 0.10, 0.09))
    return p


def build_model(key, p):
    """Builds `key` under render.py's root; returns the Model (icons: the
    animations show their first frame)."""
    model = Model(key, petro_palette(key, p))
    MODEL_BUILDERS[key](model)
    for spec in model.anims.values():
        spec["set"](0)
        first = set(spec["members"](0))
        for obj in descendants(spec["group"]):
            obj.hide_render = obj not in first
    return model


# The buildings below that turn only two ways keep inside their selection box in
# both (CLAUDE.md): with the half depth h, every point has y + z <= h facing
# north and -x + z <= h (3 tiles deep: 1.5) facing east. So the tall parts stand
# at the front right, the low ones at the back and on the left.

# ---------------------------------------------------------------- shapes

def box(size, location, mat, bevel=0.02, rotation=(0, 0, 0), taper=1.0):
    return H["box"](size, location, mat, bevel, rotation, taper)


def cyl(radius, depth, location, mat, axis="z", vertices=32, bevel=0.01):
    rotation = {"z": (0, 0, 0), "x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0)}[axis]
    return H["cylinder"](radius, depth, location, mat, rotation=rotation, vertices=vertices, bevel=bevel)


def rod(p0, p1, radius, mat, vertices=16):
    """A cylinder from p0 to p1."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    return H["cylinder"](radius, d.length, tuple((a + b) / 2), mat, rotation=d.to_track_quat("Z", "Y").to_euler(),
                         vertices=vertices, bevel=0)


def ring(r_out, r_in, z0, z1, location, mat, n=48):
    return H["prism"](H["circle"](r_out, n), r_in, z0, z1, location, mat, bevel=0.01)


def lathe(profile, location, mat, n=40, cap_bottom=True, cap_top=False):
    """Solid of revolution of `profile` [(radius, z)] around the vertical axis."""
    mesh = bpy.data.meshes.new("lathe")
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z))
                      for k in range(n)])
    for lower, upper in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((lower[k], lower[j], upper[j], upper[k]))
    if cap_bottom:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("lathe", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    return H["finish"](obj, mat, 0, smooth=True)


def base(m, w, d, mat=None):
    """Concrete slab with a steel kerb, w x d tiles."""
    p = m.p
    box((w - 0.26, d - 0.26, 0.12), (0, 0, 0.06), p["dark_steel"], 0.03)
    box((w - 0.42, d - 0.42, 0.08), (0, 0, 0.15), mat or p["concrete"], 0.02)


def nozzles(m):
    """A flanged pipe stub at each fluid connection, reaching the building edge."""
    p = m.p
    for (px, py), side in FLUID[m.key]:
        x, y = px, -py  # tile centre in model space
        dx, dy = SIDES[side]
        edge = Vector((x + dx * 0.5, y + dy * 0.5, NOZZLE_Z))
        inner = Vector((x + dx * 0.05, y + dy * 0.05, NOZZLE_Z))
        axis = "y" if dy else "x"
        mid = (edge + inner) / 2
        cyl(0.14, (edge - inner).length, tuple(mid), p["pipe"], axis=axis, vertices=24)
        flange = edge - Vector((dx, dy, 0)) * 0.05
        cyl(0.2, 0.06, tuple(flange), p["dark_steel"], axis=axis, vertices=24)
        cyl(0.17, 0.08, tuple(inner), p["dark_steel"], axis=axis, vertices=24)
        box((0.3, 0.3, NOZZLE_Z - 0.1), (inner.x, inner.y, 0.15 + (NOZZLE_Z - 0.1) / 2), p["dark_steel"], 0.02)


def pipe_path(points, radius, mat):
    """Pipe through `points`, with round elbows."""
    for a, b in zip(points, points[1:]):
        rod(a, b, radius, mat, vertices=20)
    for pt in points[1:-1]:
        H["sphere"](radius * 1.05, pt, mat)


def ladder(m, x, y, z0, z1, facing=(0, -1)):
    p = m.p
    fx, fy = facing
    side = Vector((-fy, fx, 0)) * 0.09
    for s in (-1, 1):
        rod((x + side.x * s, y + side.y * s, z0), (x + side.x * s, y + side.y * s, z1), 0.015, p["steel"], 8)
    z = z0 + 0.15
    while z < z1:
        rod((x - side.x, y - side.y, z), (x + side.x, y + side.y, z), 0.01, p["steel"], 6)
        z += 0.15


def column(m, x, y, r, h, bands=(), dome=True):
    """Vertical vessel on a skirt, with platform rings and painted bands."""
    p = m.p
    cyl(r + 0.05, 0.3, (x, y, 0.35), p["dark_steel"])
    cyl(r, h - 0.2, (x, y, 0.2 + (h - 0.2) / 2), p["steel"], vertices=40)
    if dome:
        H["sphere"](r, (x, y, h), p["steel"], scale=(1, 1, 0.45))
    for z in bands:
        cyl(r + 0.012, 0.18, (x, y, z), p["paint"], vertices=40)
    return h


# ---------------------------------------------------------------- gas plant (5x5)

def duo_stripes(m, half, bars, **look):
    """The Duo pair on the kerb of the slab, lit at work (families/duo_lights.py)."""
    from families import duo_lights
    duo_lights.footing(box, duo_lights.pair(H["material"], dull=True), half, 0.205, bars, **look)


FRONT, EAST, BACK, WEST = 0.0, math.pi / 2, math.pi, -math.pi / 2


def model_gas_plant(m):
    """Gas plant: two amine absorber columns at the back left, a flare stack
    with its flame at the back right, sulfur hoppers at the front left, the
    regenerator drum and a control house at the front right."""
    p = m.p
    base(m, 5, 5)
    nozzles(m)
    duo_stripes(m, 2.24, ((FRONT, 0, 1.4), (EAST, 0, 3.6), (WEST, 0, 3.6), (BACK, -1, 1.3), (BACK, 1, 1.3)),
                width=0.07, gap=0.12)
    # absorber columns with platforms and ladders
    for x, y, r, h in ((-1.55, 1.25, 0.5, 3.2), (-0.45, 1.45, 0.4, 2.6)):
        column(m, x, y, r, h, bands=(h * 0.55,))
        for z in (h * 0.35, h * 0.8):
            ring(r + 0.16, r, z, z + 0.04, (x, y, 0), p["dark_steel"])
        ladder(m, x, y - r - 0.06, 0.4, h * 0.85)
        cyl(0.07, 0.25, (x, y, h + r * 0.45 + 0.08), p["pipe"], vertices=16)
    # pipe rack across the middle, carrying gas from the inlets to the columns
    for x in (-1.9, 0.2, 1.9):
        for y in (-0.25, 0.25):
            box((0.08, 0.08, 1.15), (x, y, 0.72), p["dark_steel"], 0.01)
        box((0.1, 0.62, 0.08), (x, 0, 1.3), p["dark_steel"], 0.01)
    for k, y in enumerate((-0.15, 0.0, 0.15)):
        rod((-2.2, y, 1.4 + 0.02 * k), (2.2, y, 1.4 + 0.02 * k), 0.06, p["pipe"])
    for x in (-1, 1):  # inlets at the front up to the rack
        pipe_path([(x, -2.05, NOZZLE_Z), (x, -2.05, 0.9), (x, -0.15, 0.9), (x, -0.15, 1.4)], 0.09, p["pipe"])
    for x in (-2, 0, 2):  # outlets at the back from the rack
        pipe_path([(x, 2.05, NOZZLE_Z), (x, 2.05, 0.75), (x, 0.15, 0.75), (x, 0.15, 1.4)], 0.09, p["pipe"])
    # flare stack: a guyed tower with the burner tip on top
    fx, fy, top = 1.55, 1.55, 4.3
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        rod((fx + 0.55 * math.cos(a), fy + 0.55 * math.sin(a), 0.2), (fx, fy, top - 0.3), 0.035, p["dark_steel"], 8)
    cyl(0.25, 0.25, (fx, fy, 0.32), p["concrete"])
    cyl(0.13, top - 0.2, (fx, fy, 0.2 + (top - 0.2) / 2), p["steel"], vertices=24)
    for z in (1.2, 2.4, 3.5):
        cyl(0.145, 0.16, (fx, fy, z), p["paint"], vertices=24)
    cyl(0.2, 0.3, (fx, fy, top), p["dark_steel"], vertices=24)
    ring(0.24, 0.19, top + 0.1, top + 0.2, (fx, fy, 0), p["steel"])
    cyl(0.16, 0.02, (fx, fy, top + 0.15), p["hot_mouth"], vertices=24, bevel=0)
    pipe_path([(0.2, 0.15, 1.4), (fx - 0.2, fy - 0.2, 1.4), (fx - 0.2, fy - 0.2, 0.6), (fx, fy - 0.15, 0.6)], 0.06,
              p["pipe"])
    flame(m, (fx, fy, top + 0.16))
    # sulfur hoppers at the front left: inverted pyramids on legs, sulfur on top
    for x in (-1.6, -0.6):
        y = -1.15
        for lx in (-0.32, 0.32):
            for ly in (-0.32, 0.32):
                box((0.06, 0.06, 1.0), (x + lx, y + ly, 0.68), p["dark_steel"], 0.01)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.08, radius2=0.56, depth=0.7, location=(x, y, 1.2),
                                        rotation=(0, 0, math.pi / 4))
        H["finish"](bpy.context.active_object, p["steel"], 0.02)
        box((0.82, 0.82, 0.12), (x, y, 1.6), p["paint"], 0.02)
        box((0.68, 0.68, 0.04), (x, y, 1.64), p["sulfur"], 0.03)
        H["sphere"](0.26, (x, y, 1.65), p["sulfur"], scale=(1.1, 1.1, 0.45))
        box((0.2, 0.2, 0.25), (x, y, 0.78), p["dark_steel"], 0.02)  # discharge gate
        box((0.5, 0.36, 0.22), (x, y - 0.05, 0.31), p["steel"], 0.02)  # bin
        box((0.42, 0.28, 0.04), (x, y - 0.05, 0.42), p["sulfur"], 0.01)
    rod((-1.6, -1.15, 1.75), (-0.6, -1.15, 1.75), 0.04, p["pipe"])
    # regenerator drum on saddles and a reboiler
    cyl(0.38, 1.6, (1.0, -0.75, 0.75), p["steel"], axis="x", vertices=40)
    for x in (0.4, 1.6):
        box((0.12, 0.6, 0.45), (x, -0.75, 0.38), p["dark_steel"], 0.02)
        cyl(0.392, 0.1, (x + (0.18 if x < 1 else -0.18), -0.75, 0.75), p["paint"], axis="x", vertices=40)
    for x in (0.2, 1.8):
        H["sphere"](0.38, (x, -0.75, 0.75), p["steel"], scale=(0.4, 1, 1))
    cyl(0.18, 0.9, (0.35, -1.65, 0.6), p["steel"], vertices=24)
    H["sphere"](0.18, (0.35, -1.65, 1.05), p["steel"], scale=(1, 1, 0.5))
    rod((0.35, -1.65, 0.95), (0.6, -0.95, 1.0), 0.05, p["pipe"])
    # control house with lit windows
    box((0.9, 0.7, 0.75), (1.75, -1.75, 0.55), p["white"], 0.03)
    box((1.0, 0.8, 0.08), (1.75, -1.75, 0.96), p["paint"], 0.02)
    for x in (1.55, 1.95):
        box((0.26, 0.02, 0.2), (x, -2.105, 0.65), p["window_warm"], 0.005)
    box((0.02, 0.36, 0.2), (1.295, -1.75, 0.65), p["window_warm"], 0.005)
    box((0.06, 0.04, 0.06), (2.1, -2.12, 0.88), p["lamp_green"], 0.005)


def flame(m, tip, frames=16):
    """Flare flame: a few licking tongues of fire, leaning with the wind."""
    m.anim("flame", "glow", frames)
    outer = emitter("petro_flame_outer", (1.0, 0.36, 0.06), 1.1)
    middle = emitter("petro_flame_middle", (1.0, 0.58, 0.15), 1.3)
    core = emitter("petro_flame_core", (1.0, 0.86, 0.55), 1.4)
    rng = random.Random(7)
    tongues = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.7, 1.1), rng.uniform(-0.05, 0.05)) for _ in range(5)]
    tx, ty, tz = tip
    for f, g in enumerate(m.frame_groups("flame")):
        t = 2 * math.pi * f / frames
        with m.under(g):
            for k, (phase, size, off) in enumerate(tongues):
                h = 0.45 * size * (1 + 0.22 * math.sin(t * 2 + phase) + 0.1 * math.sin(t * 3 + 2 * phase))
                lean = 0.12 + 0.05 * math.sin(t + phase)
                x = tx + off + lean * h * 0.8 + 0.03 * math.sin(t * 2 + k)
                y = ty + 0.04 * math.cos(t + phase)
                H["sphere"](0.13 * size, (x, y, tz + h * 0.55), outer, scale=(1.0, 1.0, h / (0.13 * size) * 0.55))
            h = 0.32 * (1 + 0.15 * math.sin(t * 2))
            H["sphere"](0.1, (tx + 0.05, ty, tz + h * 0.45), middle, scale=(1.1, 1.1, h / 0.1 * 0.5))
            H["sphere"](0.07, (tx + 0.03, ty, tz + 0.1), core, scale=(1.2, 1.2, 1.3))


# ---------------------------------------------------------------- steam cracker (3x5)

def model_steam_cracker(m):
    """Steam cracker: a tall firebox with rows of burner windows, the
    convection section and its stack above, transfer-line exchangers and the
    steam drum at the back."""
    p = m.p
    base(m, 3, 5)
    nozzles(m)
    duo_stripes(m, (1.26, 1.26, 2.26, 2.26, 1.26, 1.26), ((EAST, -1.75, 0.7), (WEST, 1.75, 0.7),
                (FRONT, -0.72, 0.8), (FRONT, 0.72, 0.8), (EAST, 1.8, 0.7), (WEST, -1.9, 0.5)))
    # radiant firebox: steel casing over refractory, stiffener ribs
    fy0, fy1, fh = -1.9, 0.55, 1.2  # low: the game draws height above the footprint
    cy = (fy0 + fy1) / 2
    box((2.3, fy1 - fy0, fh), (0, cy, 0.2 + fh / 2), p["steel"], 0.03)
    for x in (-1.16, 1.16):  # ribs on the sides
        for y in (-1.6, -1.0, -0.4, 0.2):
            box((0.05, 0.08, fh - 0.1), (x, y, 0.2 + fh / 2), p["dark_steel"], 0.01)
    for x in (-0.8, -0.27, 0.27, 0.8):  # ribs on the front
        box((0.08, 0.05, fh - 0.1), (x, fy0 - 0.02, 0.2 + fh / 2), p["dark_steel"], 0.01)
    box((2.4, fy1 - fy0 + 0.1, 0.22), (0, cy, 0.2 + fh - 0.12), p["paint"], 0.02)
    box((2.36, fy1 - fy0 + 0.06, 0.12), (0, cy, 0.3), p["refractory"], 0.02)
    # burner windows: low on the front and along both sides, a burner under each
    for x in (-0.55, 0, 0.55):
        box((0.22, 0.03, 0.18), (x, fy0 - 0.03, 0.55), p["fire_window"], 0.01)
        box((0.22, 0.03, 0.18), (x, fy0 - 0.03, 0.95), p["fire_window"], 0.01)
    for side in (-1, 1):
        for y in (-1.55, -0.95, -0.35, 0.25):
            box((0.03, 0.2, 0.18), (side * 1.17, y + 0.15, 0.62), p["fire_window"], 0.01)
            cyl(0.04, 0.14, (side * 1.22, y + 0.15, 0.4), p["dark_steel"], axis="x", vertices=12)
        rod((side * 1.27, -1.75, 0.4), (side * 1.27, 0.5, 0.4), 0.045, p["pipe"])  # fuel header
    for side, y in ((1, -1.0), (-1, -1.0)):  # fuel inlets (dry gas) into the headers
        pipe_path([(side * 1.35, y, NOZZLE_Z), (side * 1.27, y, 0.4)], 0.07, p["pipe"])
    # convection section on top, then the stack
    box((1.7, 1.5, 0.5), (0, -0.2, 0.2 + fh + 0.25), p["dark_steel"], 0.03)
    for z in (0.15, 0.35):
        box((1.74, 1.54, 0.04), (0, -0.2, 0.2 + fh + z), p["steel"], 0.01)
    box((1.2, 1.0, 0.2), (0, -0.2, 0.2 + fh + 0.6), p["steel"], 0.03, taper=0.55)
    stack_z0 = 0.2 + fh + 0.68
    cyl(0.22, 0.55, (0, -0.2, stack_z0 + 0.27), p["dark_steel"], vertices=32)
    cyl(0.25, 0.08, (0, -0.2, stack_z0 + 0.56), p["steel"], vertices=32)
    cyl(0.18, 0.02, (0, -0.2, stack_z0 + 0.6), p["black"], vertices=32, bevel=0)
    cyl(0.226, 0.12, (0, -0.2, stack_z0 + 0.3), p["paint"], vertices=32)
    # back: two transfer-line exchangers and the steam drum
    for x in (-0.6, 0.6):
        cyl(0.26, 1.0, (x, 1.45, 0.2 + 0.5), p["steel"], vertices=32)
        H["sphere"](0.26, (x, 1.45, 1.2), p["steel"], scale=(1, 1, 0.5))
        rod((x, 1.25, 1.1), (x * 0.6, 0.45, 1.3), 0.08, p["pipe"])  # from the firebox
        cyl(0.27, 0.12, (x, 1.45, 0.9), p["paint"], vertices=32)
    cyl(0.3, 1.9, (0, 1.6, 1.6), p["steel"], axis="x", vertices=32)
    for x in (-0.95, 0.95):
        H["sphere"](0.3, (x, 1.6, 1.6), p["steel"], scale=(0.35, 1, 1))
    for x in (-0.6, 0.6):
        rod((x, 1.6, 1.25), (x, 1.6, 1.35), 0.06, p["pipe"])
    cyl(0.05, 0.3, (0.4, 1.6, 2.0), p["pipe"], vertices=12)  # safety valve
    # NGL feed from the back up to the convection section
    pipe_path([(0, 2.05, NOZZLE_Z), (0, 2.05, 0.7), (0, 1.0, 0.7), (0, 0.7, 1.75), (0, 0.5, 1.75)], 0.08, p["pipe"])
    # steam from the west into the drum
    pipe_path([(-1.35, 1.0, NOZZLE_Z), (-1.2, 1.0, NOZZLE_Z), (-1.2, 1.0, 0.8), (-1.2, 1.6, 0.8),
               (-1.2, 1.6, 1.6), (-0.95, 1.6, 1.6)], 0.07, p["pipe"])
    # ethylene out at the front, from the bottom of the firebox
    pipe_path([(0, -2.05, NOZZLE_Z), (0, -1.95, NOZZLE_Z)], 0.08, p["pipe"])
    cyl(0.1, 0.12, (0, -2.2, 0.48), p["steel"], vertices=16)  # valve
    cyl(0.12, 0.02, (0, -2.2, 0.56), p["paint"], vertices=16, bevel=0)  # handwheel


# ---------------------------------------------------------------- chlor-alkali cell (3x3)

def model_chlor_alkali_cell(m):
    """Chlor-alkali cell: a low bank of membrane cells pressed in a frame, copper
    bus bars along the top, the chlorine header with its tall sight glasses at
    the front, the caustic header at the back, the rectifier on the left."""
    p = m.p
    base(m, 3, 3)
    nozzles(m)
    duo_stripes(m, 1.26, ((FRONT, 0, 1.4), (BACK, 0, 1.4), (EAST, 0, 1.6), (WEST, 0, 1.6)))
    x0, x1, zt = -0.5, 1.2, 0.8
    # press frame: end plates and tie rods
    for x in (x0 - 0.12, x1):
        box((0.16, 1.2, zt - 0.15), (x, 0.0, 0.2 + (zt - 0.15) / 2), p["paint"], 0.03)
        box((0.22, 1.3, 0.1), (x, 0.0, 0.24), p["dark_steel"], 0.02)
    for y in (-0.52, 0.52):
        for z in (0.4, 0.68):
            rod((x0 - 0.22, y, z), (x1 + 0.12, y, z), 0.025, p["steel"], 8)
    # the cells: alternating anode and cathode frames
    n = 8
    for k in range(n):
        x = x0 + 0.1 + k * (x1 - x0 - 0.22) / (n - 1)
        box((0.17, 1.06, zt - 0.28), (x, 0.0, 0.2 + (zt - 0.28) / 2), p["steel"] if k % 2 == 0 else p["lead"], 0.02)
        box((0.18, 1.08, 0.04), (x, 0.0, zt - 0.08), p["dark_steel"], 0.01)
        box((0.07, 0.07, 0.08), (x, -0.38 if k % 2 else 0.38, zt - 0.02), p["copper"], 0.01)  # bus connectors
    for y in (-0.38, 0.38):  # copper bus bars, and down to the rectifier
        box((x1 - x0, 0.13, 0.05), ((x0 + x1) / 2, y, zt + 0.04), p["copper"], 0.01)
    pipe_path([(x0, -0.38, zt + 0.02), (x0 - 0.22, -0.38, 0.62), (x0 - 0.35, -0.38, 0.35)], 0.045, p["copper"])
    # the caustic header at the back, low; the chlorine header at the front
    for y, z in ((0.85, 0.5), (-0.88, 0.6)):
        rod((-0.75, y, z), (1.25, y, z), 0.08, p["pipe"])
        for k in range(5):
            x = -0.35 + k * 0.36
            rod((x, y * 0.6, z), (x, y, z), 0.03, p["pipe"], 8)
    for x in (-1, 1):  # risers from the nozzles to the headers
        pipe_path([(x, 1.35, NOZZLE_Z), (x, 1.05, NOZZLE_Z), (x * 0.75, 0.85, 0.5)], 0.08, p["pipe"])
        pipe_path([(x, -1.35, NOZZLE_Z), (x, -1.1, NOZZLE_Z), (x * 0.75, -0.88, 0.6)], 0.08, p["pipe"])
    # sight glasses on the chlorine header, yellow-green when chlorine flows
    for x in (0.2, 0.6, 1.0):
        cyl(0.13, 0.06, (x, -0.88, 0.72), p["dark_steel"], vertices=20)
        cyl(0.095, 0.4, (x, -0.88, 0.94), p["sight"], vertices=20)
        cyl(0.13, 0.06, (x, -0.88, 1.16), p["dark_steel"], vertices=20)
        for a in range(3):
            ang = 2 * math.pi * a / 3 + 0.5
            rod((x + 0.115 * math.cos(ang), -0.88 + 0.115 * math.sin(ang), 0.72),
                (x + 0.115 * math.cos(ang), -0.88 + 0.115 * math.sin(ang), 1.16), 0.014, p["steel"], 6)
    # rectifier cabinet lying on the left, with its lamps
    box((0.4, 0.95, 0.24), (-0.95, 0.0, 0.27), p["white"], 0.03)
    for k in range(4):
        box((0.34, 0.05, 0.02), (-0.95, 0.1 + k * 0.1, 0.39), p["dark_steel"], 0.004)
    for x in (-1.04, -0.9):
        box((0.06, 0.02, 0.05), (x, -0.48, 0.32), p["lamp_green"] if x < -1 else p["lamp_amber"], 0.005)


# ---------------------------------------------------------------- air separator (3x5)

def model_air_separator(m):
    """Air separator: a stout frosted cold box at the front right (the
    distillation column inside glows cold blue through its seams), the main air
    compressor lying along the left, adsorber vessels and the louvred filter
    house at the back."""
    p = m.p
    base(m, 3, 5)
    nozzles(m)
    duo_stripes(m, (2.26, 2.26, 1.26, 1.26), ((FRONT, -0.72, 0.8), (FRONT, 0.72, 0.8), (EAST, 0.9, 1.6), (WEST, 0, 3.4)))
    # cold box: frosted panels, steel seams, a blue light strip and windows
    cx, cy, w, d, h = 0.86, -0.85, 1.0, 1.7, 1.55
    box((w, d, h), (cx, cy, 0.2 + h / 2), p["frost"], 0.05)
    for dx in (-w / 2, w / 2):
        for dy in (-d / 2, d / 2):
            box((0.09, 0.09, h + 0.02), (cx + dx * 0.97, cy + dy * 0.98, 0.2 + h / 2), p["steel"], 0.015)
    for z in (0.5, 1.0):
        box((w + 0.03, d + 0.03, 0.05), (cx, cy, 0.2 + z), p["steel"], 0.01)
    box((w + 0.05, d + 0.05, 0.16), (cx, cy, 0.2 + h - 0.14), p["paint"], 0.02)
    front = cy - d / 2 - 0.02
    box((0.09, 0.03, h - 0.45), (cx - 0.25, front, 0.2 + h / 2 - 0.12), p["cold_light"], 0.005)
    for z in (0.25, 0.75, 1.2):
        box((0.34, 0.03, 0.2), (cx + 0.18, front, 0.2 + z), p["cold_light"], 0.005)
        for y in (-0.5, 0.0, 0.5):
            box((0.03, 0.26, 0.16), (cx - w / 2 - 0.02, cy + y, 0.2 + z), p["cold_light"], 0.005)
    box((w - 0.1, d - 0.1, 0.05), (cx, cy, 0.2 + h + 0.02), p["dark_steel"], 0.02)
    for y in (-0.45, 0.35):  # column heads through the roof
        cyl(0.26, 0.1, (cx + 0.1, cy + y, 0.2 + h + 0.07), p["paint"], vertices=36)
        H["sphere"](0.22, (cx + 0.1, cy + y, 0.2 + h + 0.12), p["steel"], scale=(1, 1, 0.35))
    ladder(m, cx + 0.3, front - 0.02, 0.3, h + 0.1, facing=(0, -1))
    # main air compressor: motor, casing, volute, along the left
    x = -0.48
    cyl(0.3, 0.85, (x, -1.45, 0.52), p["paint"], axis="y", vertices=32)
    for k in range(7):
        cyl(0.315, 0.03, (x, -1.8 + k * 0.12, 0.52), p["dark_steel"], axis="y", vertices=32)
    cyl(0.12, 0.3, (x, -0.9, 0.52), p["steel"], axis="y", vertices=16)
    cyl(0.3, 0.42, (x + 0.05, -0.55, 0.52), p["steel"], axis="y", vertices=40)
    H["torus"](0.29, 0.075, (x + 0.05, -0.55, 0.52), p["steel"], rotation=(math.pi / 2, 0, 0))
    box((0.6, 1.6, 0.14), (x, -1.1, 0.26), p["dark_steel"], 0.02)  # skid
    # filter house at the back right: a louvred box
    box((0.9, 0.7, 0.62), (0.88, 1.2, 0.5), p["steel"], 0.03)
    for k in range(4):
        box((0.8, 0.03, 0.04), (0.88, 0.83, 0.32 + k * 0.13), p["dark_steel"], 0.005, rotation=(0.6, 0, 0))
    box((0.98, 0.78, 0.06), (0.88, 1.2, 0.82), p["dark_steel"], 0.02)
    cyl(0.26, 0.05, (0.88, 1.2, 0.86), p["black"], vertices=32)
    # adsorbers in the middle, the air lines
    for y in (0.35, 0.95):
        cyl(0.24, 0.72, (-0.12, y, 0.56), p["steel"], vertices=32)
        H["sphere"](0.24, (-0.12, y, 0.92), p["steel"], scale=(1, 1, 0.5))
        cyl(0.25, 0.1, (-0.12, y, 0.7), p["paint"], vertices=32)
        cyl(0.27, 0.08, (-0.12, y, 0.24), p["dark_steel"], vertices=32)
    cyl(0.2, 1.1, (-0.95, 0.65, 0.34), p["frost"], axis="y", vertices=32)  # a lying liquid tank
    for y in (0.1, 1.2):
        H["sphere"](0.2, (-0.95, y, 0.34), p["steel"], scale=(1, 0.5, 1))
    pipe_path([(x + 0.05, -0.3, 0.52), (x + 0.05, 0.3, 0.5), (-0.3, 0.35, 0.5)], 0.09, p["pipe"])
    pipe_path([(0.45, 1.2, 0.6), (0.1, 0.95, 0.6)], 0.09, p["pipe"])
    pipe_path([(-0.12, 0.35, 1.02), (0.3, 0.3, 1.02), (0.7, 0.2, 1.02), (0.7, -0.05, 1.02)], 0.07, p["pipe"])
    pipe_path([(-0.75, 0.65, 0.34), (-0.3, 0.65, 0.34)], 0.06, p["white"])
    # oxygen out at the back, nitrogen at the front (insulated lines)
    pipe_path([(0, 2.05, NOZZLE_Z), (0, 1.65, NOZZLE_Z), (0.3, 1.0, NOZZLE_Z), (0.36, -0.05, NOZZLE_Z)], 0.09, p["white"])
    pipe_path([(0, -2.05, NOZZLE_Z), (0, -1.5, NOZZLE_Z), (0.4, -1.4, NOZZLE_Z)], 0.09, p["white"])


# ---------------------------------------------------------------- arc furnace (3x3)

def model_arc_furnace(m):
    """Arc furnace: a wide open crucible whose bath glows violet; three graphite
    electrodes dip into it from arms on a mast at the front right, the arc
    flickering between them. Transformer and fume stack on the right (orange
    fumes in game), the gas mixer lying along the back."""
    p = m.p
    base(m, 3, 3)
    nozzles(m)
    cx, cy = 0.12, -0.25
    # crucible shell on a cradle
    box((1.6, 1.4, 0.12), (cx, cy, 0.25), p["dark_steel"], 0.03)
    lathe([(0.55, 0.26), (0.74, 0.32), (0.82, 0.45), (0.82, 0.7), (0.78, 0.76)], (cx, cy, 0), p["refractory"])
    cyl(0.84, 0.15, (cx, cy, 0.5), p["paint"], vertices=48)
    H["torus"](0.78, 0.055, (cx, cy, 0.76), p["dark_steel"])
    cyl(0.73, 0.04, (cx, cy, 0.7), p["arc_bath"], vertices=48, bevel=0)
    for k in range(8):  # cooling panels
        a = 2 * math.pi * k / 8 + 0.2
        box((0.04, 0.2, 0.26), (cx + 0.83 * math.cos(a), cy + 0.83 * math.sin(a), 0.58), p["steel"], 0.01,
            rotation=(0, 0, a))
    # mast at the front right with three arms fanned over the bath
    mx, my = 1.2, -1.0
    box((0.28, 0.28, 1.75), (mx, my, 0.2 + 0.87), p["paint"], 0.03)
    box((0.42, 0.42, 0.16), (mx, my, 0.28), p["dark_steel"], 0.02)
    box((0.34, 0.34, 0.1), (mx, my, 1.95), p["dark_steel"], 0.02)
    tips = []
    for k in range(3):
        a = 2 * math.pi * k / 3 - 0.6
        ex, ey = cx + 0.32 * math.cos(a), cy + 0.02 + 0.32 * math.sin(a)
        z = 1.1 if ex < cx - 0.1 else 1.26 if ey > cy else 1.36
        rod((mx, my, z + 0.12), (ex, ey, z), 0.055, p["steel"])
        box((0.18, 0.18, 0.12), (ex, ey, z), p["dark_steel"], 0.02)  # clamp
        cyl(0.1, z + 0.08 - 0.84, (ex, ey, (z + 0.08 + 0.84) / 2), p["graphite"], vertices=20)
        cyl(0.102, 0.1, (ex, ey, 0.89), p["electrode_tip"], vertices=20)
        tips.append((ex, ey, 0.84))
        # flexible copper cables from the transformer up the mast
        pipe_path([(1.14, 0.42 + 0.1 * k, 0.72), (1.3, -0.3 + 0.05 * k, 1.0), (mx + 0.1, my + 0.1, z + 0.05)], 0.028, p["copper"])
    # transformer on the right, its fins and insulators
    box((0.5, 0.62, 0.42), (1.18, 0.55, 0.41), p["steel"], 0.03)
    for k in range(5):
        box((0.56, 0.03, 0.34), (1.18, 0.31 + k * 0.12, 0.4), p["dark_steel"], 0.005)
    for k in range(3):
        cyl(0.045, 0.12, (1.14, 0.42 + 0.1 * k, 0.67), p["insulator"], vertices=12)
    box((0.06, 0.04, 0.05), (1.2, 0.22, 0.52), p["lamp_amber"], 0.005)
    # fume stack: a hood over the crucible's right rim
    cone(0.26, 0.17, 0.22, (1.12, -0.12, 0.85), p["dark_steel"])
    cyl(0.15, 0.35, (1.12, -0.12, 1.08), p["steel"], vertices=24)
    cyl(0.19, 0.08, (1.12, -0.12, 1.25), p["dark_steel"], vertices=24)
    cyl(0.13, 0.02, (1.12, -0.12, 1.3), p["black"], vertices=24, bevel=0)
    # gas mixer lying along the back, acid line to the front outlets
    cyl(0.17, 1.3, (0.0, 0.98, 0.34), p["steel"], axis="x", vertices=24)
    for x in (-0.45, 0.45):
        cyl(0.185, 0.08, (x, 0.98, 0.34), p["paint"], axis="x", vertices=24)
    for x in (-1, 1):
        pipe_path([(x, 1.25, NOZZLE_Z), (x * 0.65, 0.98, 0.32)], 0.07, p["pipe"])
        pipe_path([(x, -1.15, NOZZLE_Z), (x * 0.6, -0.95, 0.4)], 0.07, p["pipe"])
    rod((0.0, 0.85, 0.36), (cx, cy + 0.75, 0.5), 0.07, p["pipe"])
    arc(m, tips, (cx, cy, 0.72))


def cone(r1, r2, depth, location, mat):
    return H["cone"](r1, r2, depth, location, mat)


def arc(m, tips, bath, frames=8):
    """Electric arcs from each electrode tip to the bath and between tips,
    a new shape every frame, over a violet plasma glow."""
    m.anim("arc", "glow", frames)
    bolt = emitter("petro_arc_bolt", (0.8, 0.6, 1.0), 1.6)
    rng = random.Random(11)
    for f, g in enumerate(m.frame_groups("arc")):
        with m.under(g):
            strength = 0.25 + 0.2 * rng.random()
            plasma = emitter(f"petro_arc_plasma_{f}", (0.55, 0.25, 1.0), strength)
            H["sphere"](0.3, (bath[0], bath[1], bath[2] + 0.06), plasma, scale=(1, 1, 0.2))
            ends = [(t, (bath[0] + rng.uniform(-0.25, 0.25), bath[1] + rng.uniform(-0.25, 0.25), bath[2])) for t in tips]
            if rng.random() < 0.7:
                a, b = rng.sample(range(3), 2)
                ends.append((tips[a], tips[b]))
            for start, end in ends:
                s, e = Vector(start), Vector(end)
                points = [s]
                n = 5
                for i in range(1, n):
                    q = s.lerp(e, i / n)
                    points.append(q + Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(-0.03, 0.03))))
                points.append(e)
                for a, b in zip(points, points[1:]):
                    rod(tuple(a), tuple(b), 0.018, bolt, vertices=6)


# ---------------------------------------------------------------- oxygen converter (3x3)

def model_oxygen_converter(m):
    """Oxygen converter: a squat pear-shaped vessel held on trunnions between two
    pedestals; an oxygen lance hangs from a crane post at the front right into
    the glowing mouth, and sparks fly out while it blows."""
    p = m.p
    base(m, 3, 3)
    nozzles(m)
    cx, cy = 0.28, -0.32
    # pedestals and bearings
    for x, w in ((cx - 0.9, 0.24), (cx + 0.95, 0.26)):
        box((w, 0.62, 0.5), (x, cy, 0.2 + 0.25), p["dark_steel"], 0.03)
        box((w + 0.04, 0.66, 0.08), (x, cy, 0.62), p["paint"], 0.02)
        cyl(0.12, w + 0.02, (x, cy, 0.68), p["steel"], axis="x", vertices=24)
    ring(0.8, 0.68, 0.6, 0.78, (cx, cy, 0), p["paint"])  # trunnion ring
    # the vessel: pear shape, mouth on top
    lathe([(0.25, 0.2), (0.48, 0.24), (0.64, 0.38), (0.7, 0.56), (0.7, 0.82), (0.6, 1.0), (0.42, 1.18), (0.32, 1.27),
           (0.32, 1.33), (0.26, 1.33), (0.26, 1.24)], (cx, cy, 0), p["dark_steel"])
    for z, r in ((0.5, 0.71), (0.93, 0.66)):
        cyl(r, 0.05, (cx, cy, z), p["steel"], vertices=40)
    H["torus"](0.31, 0.035, (cx, cy, 1.33), p["paint"])
    cyl(0.26, 0.04, (cx, cy, 1.25), p["hot_mouth"], vertices=32, bevel=0)
    # crane post at the front right carrying the lance
    gx, gy = 1.25, -1.12
    box((0.22, 0.22, 1.7), (gx, gy, 0.2 + 0.85), p["paint"], 0.03)
    box((0.36, 0.36, 0.14), (gx, gy, 0.27), p["dark_steel"], 0.02)
    rod((gx, gy, 1.8), (cx, cy, 1.63), 0.07, p["steel"])  # boom
    rod((gx, gy, 1.35), ((gx + cx) / 2, (gy + cy) / 2, 1.7), 0.035, p["dark_steel"], 8)
    box((0.3, 0.3, 0.2), (gx, gy, 1.82), p["dark_steel"], 0.03)
    cyl(0.055, 0.36, (cx, cy, 1.46), p["pipe"], vertices=16)  # the lance
    cyl(0.1, 0.1, (cx, cy, 1.62), p["dark_steel"], vertices=16)
    pipe_path([(gx + 0.13, gy + 0.1, 0.3), (gx + 0.15, gy + 0.12, 1.6), (0.9, -0.75, 1.58), (cx + 0.05, cy - 0.05, 1.62)], 0.035,
              p["rubber"])  # oxygen hose
    # oxygen receiver lying at the back, water lines in front
    cyl(0.19, 1.2, (0.15, 0.88, 0.38), p["steel"], axis="x", vertices=28)
    for x in (-0.45, 0.75):
        H["sphere"](0.19, (x, 0.88, 0.38), p["steel"], scale=(0.5, 1, 1))
    for x in (-0.15, 0.45):
        cyl(0.205, 0.08, (x, 0.88, 0.38), p["paint"], axis="x", vertices=28)
    for x in (-1, 1):
        pipe_path([(x, 1.2, NOZZLE_Z), (x * 0.6 + 0.15, 0.9, 0.36)], 0.07, p["pipe"])
        pipe_path([(x, -1.15, NOZZLE_Z), (x * 0.45 + 0.2, -0.95, 0.4)], 0.07, p["pipe"])
    box((0.4, 0.5, 0.14), (-0.96, 0.25, 0.27), p["steel"], 0.03)  # control desk
    box((0.3, 0.14, 0.03), (-0.96, 0.12, 0.36), p["window_warm"], 0.005)
    box((0.08, 0.04, 0.06), (cx + 0.95, cy - 0.33, 0.5), p["lamp_amber"], 0.005)
    sparks(m, (cx, cy, 1.28))


def sparks(m, mouth, frames=8, count=28):
    """Sparks shot from the mouth: each streak follows its own arc, and the
    frames loop."""
    m.anim("sparks", "glow", frames)
    hot = emitter("petro_spark", (1.0, 0.72, 0.30), 2.0)
    warm = emitter("petro_spark_warm", (1.0, 0.45, 0.10), 1.6)
    rng = random.Random(5)
    shots = []
    for _ in range(count):
        a = rng.uniform(-2.0, 0.35)  # toward the front right: inside the box both ways
        speed = rng.uniform(0.6, 1.2)
        shots.append((a, speed, rng.uniform(1.0, 1.7), rng.random(), rng.random() < 0.5))
    mx, my, mz = mouth
    for f, g in enumerate(m.frame_groups("sparks")):
        with m.under(g):
            H["sphere"](0.28, (mx, my, mz + 0.05), emitter("petro_mouth_flare_%d" % f, (1.0, 0.55, 0.15),
                                                           0.3 + 0.12 * math.sin(2 * math.pi * f / frames)),
                        scale=(0.85, 0.85, 0.2))
            for a, speed, up, phase, bright in shots:
                t = ((f / frames) + phase) % 1.0  # age of the spark, looping
                life = 0.6
                if t > life:
                    continue
                s = t / life
                horizontal = speed * s * 0.75
                z = mz + up * s * 0.6 - 1.4 * (s * 0.6) ** 2 * 2
                pos = Vector((mx + horizontal * math.cos(a), my + horizontal * math.sin(a), max(z, mz - 0.6)))
                vel = Vector((math.cos(a) * speed, math.sin(a) * speed, up - 2.8 * s * 0.6)).normalized()
                length = 0.09 * (1 - s * 0.5)
                rod(tuple(pos - vel * length), tuple(pos + vel * length), 0.012, hot if bright else warm, vertices=6)


# ---------------------------------------------------------------- cooling tower (3x3)

def model_cooling_tower(m):
    """Forced-draft cooling tower: a low louvred cell over a wide water basin,
    the great fan turning in its flared stack on top (steam rises from it in
    game)."""
    p = m.p
    base(m, 3, 3)
    nozzles(m)
    cx, cy = 0.22, -0.22  # the cell stands to the front right
    # basin and cell
    box((2.52, 2.52, 0.08), (0, 0, 0.19), p["concrete"], 0.03)
    box((2.34, 2.34, 0.02), (0, 0, 0.235), p["water"], 0.0)
    zb, zt, half = 0.22, 0.56, 0.98
    for dx in (-half + 0.05, half - 0.05):
        for dy in (-half + 0.05, half - 0.05):
            box((0.14, 0.14, zt - zb), (cx + dx, cy + dy, (zb + zt) / 2), p["dark_steel"], 0.015)
    box((2 * half - 0.16, 2 * half - 0.16, zt - zb), (cx, cy, (zb + zt) / 2), p["dark_steel"], 0.02)
    for k in range(3):  # louvres on all four faces
        z = zb + 0.07 + k * 0.1
        for a in range(4):
            ang = a * math.pi / 2
            c, s = math.cos(ang), math.sin(ang)
            r = half - 0.06
            box((2 * half - 0.2, 0.04, 0.09), (cx + r * s, cy - r * c, z), p["steel"], 0.005, rotation=(0.5, 0, ang))
    # deck with a painted edge, a handrail along the front
    box((2 * half + 0.02, 2 * half + 0.02, 0.08), (cx, cy, zt + 0.03), p["steel"], 0.02)
    box((2 * half + 0.06, 2 * half + 0.06, 0.08), (cx, cy, zt - 0.04), p["paint"], 0.02)
    fy, fx = cy - half + 0.03, cx + half - 0.03
    rod((cx - half + 0.5, fy, zt + 0.22), (fx, fy, zt + 0.22), 0.016, p["yellow"], 6)
    rod((fx, fy, zt + 0.22), (fx, cy + 0.1, zt + 0.22), 0.016, p["yellow"], 6)
    for k in range(4):
        rod((cx - half + 0.5 + k * (2 * half - 0.53) / 3, fy, zt), (cx - half + 0.5 + k * (2 * half - 0.53) / 3, fy, zt + 0.22),
            0.016, p["yellow"], 6)
    # fan stack: a flared shroud, dark inside
    sz0, sz1 = zt + 0.06, zt + 0.33
    lathe([(0.86, sz0), (0.8, sz0 + 0.06), (0.76, sz0 + 0.14), (0.78, sz1 - 0.05), (0.84, sz1)], (cx, cy, 0),
          p["concrete"], cap_bottom=False)
    lathe([(0.81, sz1), (0.72, sz1 - 0.05), (0.71, sz0 + 0.12), (0.71, sz0 + 0.02)], (cx, cy, 0), p["dark_steel"],
          cap_bottom=False)
    cyl(0.72, 0.02, (cx, cy, sz0 + 0.02), p["black"], vertices=48, bevel=0)
    ring(0.86, 0.78, sz1 - 0.02, sz1 + 0.03, (cx, cy, 0), p["paint"])
    for k in range(4):  # fan support beams
        a = math.pi / 4 + k * math.pi / 2
        rod((cx, cy, sz0 + 0.07), (cx + 0.72 * math.cos(a), cy + 0.72 * math.sin(a), sz0 + 0.07), 0.03, p["dark_steel"], 8)
    cyl(0.12, 0.1, (cx, cy, sz0 + 0.09), p["dark_steel"], vertices=20)  # gearbox
    # the fan: hub and four twisted blades
    fan = m.anim("fan", "color", 8, location=(cx, cy, sz0 + 0.18))
    with m.under(fan):
        cyl(0.13, 0.09, (0, 0, 0), p["steel"], vertices=24)
        H["sphere"](0.09, (0, 0, 0.04), p["paint"], scale=(1, 1, 0.6))
        for k in range(4):
            a = k * math.pi / 2
            box((0.56, 0.17, 0.02), (0.39 * math.cos(a), 0.39 * math.sin(a), 0), p["steel"], 0.008,
                rotation=(0.35, 0, a))

    def turn(f):
        fan.rotation_euler = (0, 0, -(math.pi / 2) * f / 8)
    m.anims["fan"]["set"] = turn
    # pump beside the cell with its lamps
    cyl(0.12, 0.5, (-0.98, -0.35, 0.31), p["paint"], axis="y", vertices=24)
    cyl(0.135, 0.06, (-0.98, -0.15, 0.31), p["dark_steel"], axis="y", vertices=24)
    box((0.06, 0.02, 0.05), (fx - 0.15, fy - 0.04, zt - 0.14), p["lamp_green"], 0.005)
    box((0.06, 0.02, 0.05), (cx - half + 0.2, fy - 0.04, zt - 0.14), p["lamp_amber"], 0.005)
    # water and glycol lines from the nozzles into the cell
    for x in (-1, 1):
        pipe_path([(x, 1.35, NOZZLE_Z), (x, 1.05, NOZZLE_Z), (x * 0.7 + 0.1, 0.7, 0.36)], 0.08, p["pipe"])
        pipe_path([(x, -1.4, NOZZLE_Z), (x, -1.2, NOZZLE_Z)], 0.08, p["pipe"])
    pipe_path([(-1.0, -1.05, NOZZLE_Z), (-0.98, -0.6, 0.31)], 0.07, p["pipe"])


MODEL_BUILDERS = {
    "gas-plant": model_gas_plant,
    "steam-cracker": model_steam_cracker,
    "chlor-alkali-cell": model_chlor_alkali_cell,
    "air-separator": model_air_separator,
    "arc-furnace": model_arc_furnace,
    "oxygen-converter": model_oxygen_converter,
    "cooling-tower": model_cooling_tower,
}

# Where the vanilla steam (cooling tower) and the orange fumes (arc furnace)
# rise from, model space; written to frames.json as screen positions per direction.
EMITTERS = {
    "cooling-tower": {"steam": (0.22, -0.22, 0.95)},
    "arc-furnace": {"fumes": (1.12, -0.12, 1.32)},
    "gas-plant": {"flame": (1.55, 1.55, 4.75)},
    "steam-cracker": {"fire": (0.0, -0.7, 0.8)},
    "oxygen-converter": {"mouth": (0.28, -0.32, 1.35)},
    "air-separator": {"cold": (0.86, -0.85, 1.2)},
    "chlor-alkali-cell": {"sight": (0.6, -0.88, 0.95)},
}


# ---------------------------------------------------------------- rendering

def descendants(obj):
    return [o for o in obj.children_recursive if o.type == "MESH"]


def screen_point(v):
    """World point (stretched scene) -> screen tiles (x right, y down) from the building centre."""
    return v.x, -(v.y + v.z) / SQ2


def shadow_point(v):
    """Where the sun (travel 0.7, -0.25, -0.7, render.py's sun) puts the point's shadow, on screen."""
    k = v.z / 0.7
    return v.x + 0.7 * k, -(v.y - 0.25 * k) / SQ2


def vertices(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        matrix = evaluated.matrix_world
        for v in mesh.vertices:
            yield matrix @ v.co
        evaluated.to_mesh_clear()


def extent(points):
    xs, ys = zip(*list(points))
    return [min(xs), min(ys), max(xs), max(ys)]


def union(a, b):
    if a is None:
        return b
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


def fit(bounds, margin):
    """Frame (w, h px) and shift (tiles) around screen bounds, whole pixels."""
    x0, y0, x1, y1 = bounds
    cx = round((x0 + x1) / 2 * 64) / 64
    cy = round((y0 + y1) / 2 * 64) / 64
    w = 2 * math.ceil(max(cx - x0, x1 - cx) * 64 + margin)
    h = 2 * math.ceil(max(cy - y0, y1 - cy) * 64 + margin)
    w, h = (w + 3) // 4 * 4, (h + 3) // 4 * 4
    return {"frame": [w, h], "shift": [cx, cy]}


def render_entity(name):
    """Renders every direction and animation of a building (see the module doc)."""
    key = NAMES[name]
    H["reset_scene"]()
    H["MATERIALS"].clear()
    scene = bpy.context.scene
    root = bpy.data.objects.new("root", None)
    scene.collection.objects.link(root)
    H["ROOT"]["root"] = root
    model = Model(key, petro_palette(key, H["palette"]()))
    MODEL_BUILDERS[key](model)
    H["ROOT"].clear()

    stretch = bpy.data.objects.new("stretch", None)
    scene.collection.objects.link(stretch)
    root.parent = stretch
    stretch.scale = (1, SQ2, SQ2)
    ground_mesh = bpy.data.meshes.new("ground")
    ground_mesh.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
    ground = bpy.data.objects.new("ground", ground_mesh)
    scene.collection.objects.link(ground)
    ground.parent = stretch
    ground.is_shadow_catcher = True
    background = H["sky"](0.8)
    light = H["sun"](4.0)
    camera_data = bpy.data.cameras.new("camera")
    camera_data.type = "ORTHO"
    camera = bpy.data.objects.new("camera", camera_data)
    scene.collection.objects.link(camera)
    camera.rotation_euler = (math.radians(45), 0, 0)
    scene.camera = camera
    up = Vector((0, math.cos(math.radians(45)), math.sin(math.radians(45))))

    every = descendants(root)
    animated = {n: descendants(spec["group"]) for n, spec in model.anims.items()}
    moving = {o for objs in animated.values() for o in objs}
    static = [o for o in every if o not in moving]
    # the shadow: the static parts and the solid animated ones at rest
    casting = set(static) | {o for s in model.anims.values() if s["kind"] != "glow" for o in s["members"](0)}
    out = os.path.join(H["BUILD"], "entity", key)
    os.makedirs(out, exist_ok=True)
    directions = DIRECTIONS[:BUILDINGS[key]["directions"]]
    meta = {"directions": list(directions), "frames": {},
            "anims": {n: {"kind": s["kind"], "frames": s["frames"]} for n, s in model.anims.items()},
            "emitters": {}}

    from families import kit as family_kit
    size = family_kit.footprint(name.replace("duo-stars-", ""), 1)
    originals = {}

    def shoot(path, frame, render_pass, visible, holdout=(), samples=None):
        # inside the selection box (CLAUDE.md): see families/kit.py fit_meshes
        family_kit.fit_meshes(root, every, size, originals, top_free=key in family_kit.FIT_TOP_FREE)
        (width, height), (sx, sy) = frame["frame"], frame["shift"]
        camera_data.ortho_scale = max(width, height) / 64
        camera.location = Vector((0, -30, 30)) + Vector((sx, 0, 0)) - up * sy
        scene.render.resolution_x, scene.render.resolution_y = width, height
        H["glow_pass"](render_pass == "glow")
        for obj in every:
            obj.hide_render = obj not in visible and obj not in holdout
            obj.is_holdout = obj in holdout
            obj.visible_camera = render_pass != "shadow"
        ground.hide_render = render_pass != "shadow"
        light.hide_render = render_pass == "glow"
        background.inputs[1].default_value = 0.0 if render_pass == "glow" else 0.8
        scene.render.film_transparent = render_pass != "glow"
        scene.cycles.samples = samples or SAMPLES[render_pass]
        if QUICK:
            scene.cycles.samples = max(4, scene.cycles.samples // 6)
        H["render"](os.path.join(out, path + ".png"))

    for index, direction in enumerate(directions):
        root.rotation_euler = (0, 0, -index * math.pi / 2)
        for spec in model.anims.values():
            spec["set"](0)
        bpy.context.view_layer.update()
        frames = {"body": fit(extent(screen_point(v) for v in vertices(static)), MARGIN),
                  "shadow": fit(extent(shadow_point(v) for v in vertices(casting)), MARGIN + 10)}
        for n, spec in model.anims.items():
            bounds = None
            for f in range(spec["frames"]):
                spec["set"](f)
                bpy.context.view_layer.update()
                bounds = union(bounds, extent(screen_point(v) for v in vertices(spec["members"](f))))
            frames[n] = fit(bounds, GLOW_MARGIN if spec["kind"] == "glow" else MARGIN)
            spec["set"](0)
        bpy.context.view_layer.update()
        meta["frames"][direction] = frames
        meta["emitters"][direction] = {}
        for n, point in EMITTERS.get(key, {}).items():
            sx, sy = screen_point(root.matrix_world @ Vector(point))
            meta["emitters"][direction][n] = [round(sx * 64) / 64, round(sy * 64) / 64]

        # body: colour (static parts), shadow (everything solid), glow (static parts lit)
        shoot(f"body-{direction}-color", frames["body"], "color", set(static))
        shoot(f"body-{direction}-shadow", frames["shadow"], "shadow", casting)
        shoot(f"body-{direction}-glow", frames["body"], "glow", set(static))
        # animated parts, the static body hiding what it covers
        for n, spec in model.anims.items():
            for f in range(spec["frames"]):
                if KEEP_ANIMS and os.path.exists(os.path.join(out, f"anim-{n}-{direction}-{f}.png")):
                    continue
                spec["set"](f)
                glow = spec["kind"] == "glow"
                shoot(f"anim-{n}-{direction}-{f}", frames[n], "glow" if glow else "color", set(spec["members"](f)),
                      holdout=set(static), samples=SAMPLES["anim-glow" if glow else "anim-color"])
            spec["set"](0)
    with open(os.path.join(out, "frames.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
