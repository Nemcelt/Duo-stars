"""Shared kit of the remodelled vanilla families (run inside Blender, through
render.py, which calls families.register()).

Every vanilla building family of Duo Stars (assembler, furnace, lab, belts...)
gets its own procedural model, which evolves with the tier: the same
silhouette, with the tier's paint and more equipment at each tier:

  1  steel and the Duo amber paint
  2  bronze straps, corner brackets and rivets
  3  glass sight ports and blue status lights
  4  brushed titanium armour plates and heat-sink fins
  5  gold trims and glowing violet conduits
  6  cryonite crystals and a cyan energy core

A family module (tools/models/families/<name>.py) defines FAMILY:
  key        name of the family (the line id in prototypes/tiers/lines.lua)
  build      function(m): builds the model of tier m.tier, facing north
  directions 1, 2 or 4 rendered directions (default 1)
  tiers      tiers rendered (default 1 to 6)
  render     optional function(stage, m) replacing the standard building
             render (inserters, belts, turrets... draw several parts)
  box        selection box (x0, y0, x1, y1) in tiles, for a new entity that the
             test-load dump does not know yet (default: read from the dump)
  icon_view  (yaw, pitch) of the icon camera (default (0, 45))
  height     vertical scale of the whole model (default 1). The game draws
             a building's height above its footprint, so a tall model sticks
             out of its box at the back: a lower one keeps its top over the
             tiles it stands on, where inserters reach it.
and models are named "fam.<key>.<tier>" (python tools/models/make.py
fam.assembling-machine.3, or fam.assembling-machine for every tier).

The standard render writes, in build/families/<key>/<tier>/, per direction:
  body-<dir>-color.png, body-<dir>-shadow.png, body-<dir>-glow.png
  anim-<name>-<dir>-<f>.png   frames of an animated part (colour or glow)
  frames.json                 frame sizes and shifts (tiles), screen points
tools/models/families/art.py turns them into sheets and the Lua table
prototypes/looks/sheets/<key>.lua.

Model units are tiles; model +Y is north, the viewer is to the south.
"""

import json
import math
import re
import os

import bpy
import bmesh
from mathutils import Vector

H = {}  # render.py helpers, filled by register()
SQ2 = math.sqrt(2)
DIRECTIONS = ("north", "east", "south", "west")
QUICK = bool(os.environ.get("FAMILY_QUICK"))  # test renders: few samples
KEEP_SHADOWS = bool(os.environ.get("DUO_KEEP_SHADOWS"))  # after a colour change: reuse the shadows already rendered
KEEP_ANIMS = bool(os.environ.get("DUO_KEEP_ANIMS"))  # after a change of the still parts only: reuse the animated ones
SAMPLES = {"color": 96, "shadow": 32, "glow": 32, "anim-glow": 24, "anim-color": 48}
MARGIN = 6
GLOW_MARGIN = 12

# Paint of each tier (same hues as lib/graphics.lua tier_colors; tier 1 is
# the Duo amber). Saturated a little less than the icons: lit metal paint.
TIER_PAINT = {
    1: (0.80, 0.52, 0.10),
    2: (0.78, 0.14, 0.09),
    3: (0.10, 0.32, 0.85),
    4: (0.14, 0.62, 0.20),
    5: (0.50, 0.16, 0.80),
    6: (0.022, 0.024, 0.032),  # obsidian: nothing yellow, tier 1 is amber
}
# Glow colour of each tier's lights (tier 1-2: warm amber status lamps).
TIER_GLOW = {
    1: (1.0, 0.62, 0.18),
    2: (1.0, 0.45, 0.20),
    3: (0.30, 0.62, 1.0),
    4: (0.40, 1.0, 0.45),
    5: (0.70, 0.30, 1.0),
    6: (0.25, 0.85, 1.0),
}


# ---------------------------------------------------------------- palette

def emitter(name, color, strength):
    """A part that only exists lit (flame, arc, beam): pure emission."""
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


def tier_palette(tier):
    """render.py's palette plus the tier's materials:
    paint, paint_dark  the tier colour (body panels, a darker shade for recesses)
    frame              the structural metal (steel; titanium from tier 4)
    trim               edges and straps (steel, bronze, bronze, titanium, gold, silver)
    light              status lamps: dark in colour, lit in the glow pass
    conduit            glowing energy lines (tier colour)
    core               the tier 6 energy core / any bright glowing heart
    crystal            cryonite crystals (glowing a little even in colour)
    rubber, concrete, pipe, glass, hazard, ...  common materials"""
    m = H["material"]
    p = dict(H["palette"]())
    paint = TIER_PAINT[tier]
    glow = TIER_GLOW[tier]
    p["paint"] = m(f"fam_paint_{tier}", paint, 0.35, 0.42, noise=0.12)
    p["paint_dark"] = m(f"fam_paint_dark_{tier}", tuple(c * 0.45 for c in paint), 0.4, 0.5, noise=0.15)
    p["frame"] = p["titanium"] if tier >= 4 else p["steel"]
    p["trim"] = {1: p["steel"], 2: p["bronze"], 3: p["bronze"], 4: p["titanium"], 5: p["gold"], 6: p["silver"]}[tier]
    if tier == 6:  # the gold parts of the models turn silver on obsidian
        p["gold"] = p["silver"]
    p["light"] = m(f"fam_light_{tier}", tuple(0.25 * c for c in glow), 0.0, 0.25, glow=glow,
                   cold=tuple(0.3 * c + 0.05 for c in glow))
    p["conduit"] = m(f"fam_conduit_{tier}", tuple(0.2 * c for c in glow), 0.2, 0.3, glow=glow,
                     cold=tuple(0.35 * c for c in glow), emit=(glow, 0.25))
    p["core"] = m("fam_core", (0.2, 0.7, 0.9), 0.0, 0.1, glow=(0.35, 0.95, 1.0), cold=(0.25, 0.65, 0.85),
                  emit=((0.3, 0.9, 1.0), 0.8))
    p["crystal"] = m("fam_crystal", (0.25, 0.75, 1.0), 0.0, 0.05, transmission=0.4, glow=(0.3, 0.85, 1.0),
                     cold=(0.30, 0.72, 0.95), emit=((0.2, 0.75, 1.0), 0.5))
    p["rubber"] = m("fam_rubber", (0.05, 0.05, 0.055), 0.0, 0.75)
    p["concrete"] = m("fam_concrete", (0.48, 0.47, 0.45), 0.0, 0.9, noise=0.35)
    p["pipe"] = m("fam_pipe", (0.50, 0.52, 0.55), 0.85, 0.35, noise=0.15)
    p["window"] = m("fam_window", (0.10, 0.14, 0.18), 0.3, 0.1, glow=(1.0, 0.85, 0.55), cold=(0.12, 0.16, 0.2))
    p["fire"] = m("fam_fire", (0.12, 0.06, 0.04), 0.0, 0.8, glow=(1.0, 0.45, 0.10), cold=(0.14, 0.07, 0.04),
                  emit=((1.0, 0.42, 0.08), 0.2))
    return p


# ---------------------------------------------------------------- the model

def descendants(obj):
    return [o for o in obj.children_recursive if o.type == "MESH"]


class Model:
    """What a family builder gets: the tier, the palette, shape helpers and
    groups for animated parts."""

    def __init__(self, key, tier):
        self.key = key
        self.tier = tier
        self.p = tier_palette(tier)
        self.root = H["ROOT"]["root"]
        self.root.scale = (1, 1, FAMILIES[key].get("height", 1))
        self.anims = {}  # name: {"kind", "frames", "group", "members", "set"}
        self.points = {}  # name: model point, written to frames.json as screen points

    def under(self, parent):
        """with m.under(group): shapes made inside go under `group`."""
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
        # inside families/duo on_its_tiles, its group (animated parts move with
        # the model); else the model root, as always
        current = H["ROOT"].get("root")
        obj.parent = parent or (current if current is not None and current.get("duo_fit") else self.root)
        obj.location = location
        return obj

    def anim(self, name, kind, frames, location=(0, 0, 0)):
        """An animated part: `kind` "glow" (only drawn lit, in the glow pass) or
        "color". Returns its group; pose it with `set` or use frame_groups."""
        group = self.empty(name, location=location)
        self.anims[name] = {"kind": kind, "frames": frames, "group": group,
                            "members": lambda f: descendants(group), "set": lambda f: None}
        return group

    def spin(self, name, frames, axis="z", turns=1.0, location=(0, 0, 0)):
        """A colour part turning `turns` times over the animation (fans, rotors)."""
        group = self.anim(name, "color", frames, location)
        index = "xyz".index(axis)

        def pose(f):
            rotation = [0, 0, 0]
            rotation[index] = 2 * math.pi * turns * f / frames
            group.rotation_euler = rotation
        self.anims[name]["set"] = pose
        return group

    def slide(self, name, frames, offset, location=(0, 0, 0)):
        """A colour part moving to `offset` and back over the animation (pistons)."""
        group = self.anim(name, "color", frames, location)
        base = Vector(location)

        def pose(f):
            t = 0.5 - 0.5 * math.cos(2 * math.pi * f / frames)
            group.location = base + Vector(offset) * t
        self.anims[name]["set"] = pose
        return group

    def pulse(self, name, frames, location=(0, 0, 0)):
        """A glow part whose objects are scaled up and down (breathing core)."""
        group = self.anim(name, "glow", frames, location)

        def pose(f):
            s = 0.85 + 0.15 * math.sin(2 * math.pi * f / frames)
            group.scale = (s, s, s)
        self.anims[name]["set"] = pose
        return group

    def frame_groups(self, name):
        """One sub-group per frame of the animation `name`: frame f draws only
        the objects of its group."""
        spec = self.anims[name]
        groups = [self.empty(f"{name}-{f}", spec["group"]) for f in range(spec["frames"])]
        spec["members"] = lambda f: descendants(groups[f])
        return groups

    def point(self, name, location):
        """A screen point written to frames.json (light, smoke, recipe icon)."""
        self.points[name] = Vector(location)

    # ---- shapes (tiles, z up)

    def box(self, size, location, mat, bevel=0.02, rotation=(0, 0, 0), taper=1.0):
        return H["box"](size, location, mat, bevel, rotation, taper)

    def cyl(self, radius, depth, location, mat, axis="z", vertices=32, bevel=0.01):
        rotation = {"z": (0, 0, 0), "x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0)}[axis]
        return H["cylinder"](radius, depth, location, mat, rotation=rotation, vertices=vertices, bevel=bevel)

    def rod(self, p0, p1, radius, mat, vertices=16):
        a, b = Vector(p0), Vector(p1)
        d = b - a
        return H["cylinder"](radius, d.length, tuple((a + b) / 2), mat, rotation=d.to_track_quat("Z", "Y").to_euler(),
                             vertices=vertices, bevel=0)

    def sphere(self, radius, location, mat, scale=(1, 1, 1)):
        return H["sphere"](radius, location, mat, scale)

    def cone(self, r1, r2, depth, location, mat, rotation=(0, 0, 0), vertices=32):
        return H["cone"](r1, r2, depth, location, mat, rotation, vertices)

    def torus(self, major, minor, location, mat, rotation=(0, 0, 0)):
        return H["torus"](major, minor, location, mat, rotation)

    def ring(self, r_out, r_in, z0, z1, location, mat, n=48):
        return H["prism"](H["circle"](r_out, n), r_in, z0, z1, location, mat, bevel=0.01)

    def gear(self, teeth, r_out, thickness, location, mat, rotation=(0, 0, 0)):
        return H["gear"](teeth, r_out, thickness, location, mat, rotation)

    def lathe(self, profile, location, mat, n=40, cap_bottom=True, cap_top=False):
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

    def pipe_path(self, points, radius, mat):
        for a, b in zip(points, points[1:]):
            self.rod(a, b, radius, mat, vertices=20)
        for pt in points[1:-1]:
            self.sphere(radius * 1.05, pt, mat)

    # ---- tier equipment, shared by every family

    def plinth(self, w, d, h=0.14):
        """Dark steel footing w x d tiles, with the tier trim on its edge from tier 2."""
        p = self.p
        self.box((w - 0.06, d - 0.06, h), (0, 0, h / 2), p["dark_steel"], 0.03)
        if self.tier >= 2:
            self.box((w - 0.02, d - 0.02, 0.035), (0, 0, h - 0.02), p["trim"], 0.01)
        return h

    def rivets(self, start, end, count, normal, mat=None, r=0.025):
        """A row of rivet heads from `start` to `end`, facing `normal`."""
        a, b, n = Vector(start), Vector(end), Vector(normal).normalized()
        for k in range(count):
            t = k / max(1, count - 1)
            c = a.lerp(b, t) + n * 0.005
            self.sphere(r, tuple(c), mat or self.p["trim"], scale=(1, 1, 0.6) if abs(n.z) > 0.5 else (1, 1, 1))

    def corner_brackets(self, w, d, z0, z1):
        """Tier 2+: L brackets on the four vertical corners of a w x d block, with rivets."""
        if self.tier < 2:
            return
        p = self.p
        t = 0.05
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (w / 2 + t / 2 - 0.01), sy * (d / 2 + t / 2 - 0.01)
                h = z1 - z0
                self.box((t, 0.22, h), (x, sy * (d / 2 - 0.09), z0 + h / 2), p["trim"], 0.01)
                self.box((0.22, t, h), (sx * (w / 2 - 0.09), y, z0 + h / 2), p["trim"], 0.01)
                if sy < 0:  # rivets on the front face, the one we see
                    self.rivets((sx * (w / 2 - 0.09), y - 0.03, z0 + 0.1), (sx * (w / 2 - 0.09), y - 0.03, z1 - 0.1),
                                max(2, int(h / 0.25)), (0, -1, 0))

    def straps(self, w, d, zs):
        """Tier 2+: horizontal straps around a w x d block at heights `zs`."""
        if self.tier < 2:
            return
        for z in zs:
            self.box((w + 0.04, d + 0.04, 0.06), (0, 0, z), self.p["trim"], 0.01)

    def status_lights(self, spots, r=0.05):
        """Status lamps at `spots` (front faces). Tier 1-2: one amber lamp;
        tier 3+: every spot, in the tier colour."""
        use = spots[:1] if self.tier < 3 else spots
        for s in use:
            self.cyl(r * 1.4, 0.03, (s[0], s[1] + 0.012, s[2]), self.p["dark_steel"], axis="y", vertices=16)
            self.sphere(r, (s[0], s[1] - 0.01, s[2]), self.p["light"], scale=(1, 0.6, 1))

    def sight_port(self, center, r=0.11, facing=(0, -1, 0)):
        """Tier 3+: a round glass port in a trim ring (on a front face)."""
        if self.tier < 3:
            return
        f = Vector(facing).normalized()
        axis = "y" if abs(f.y) > 0.5 else "x"
        c = Vector(center)
        self.cyl(r + 0.035, 0.04, tuple(c + f * 0.01), self.p["trim"], axis=axis, vertices=32)
        self.cyl(r, 0.05, tuple(c + f * 0.02), self.p["window"], axis=axis, vertices=32)

    def armour(self, w, h, center, facing=(0, -1, 0), bolts=True):
        """Tier 4+: a brushed titanium plate w x h on a face, with corner bolts."""
        if self.tier < 4:
            return
        f = Vector(facing).normalized()
        c = Vector(center) + f * 0.02
        size = (w, 0.04, h) if abs(f.y) > 0.5 else (0.04, w, h)
        self.box(size, tuple(c), self.p["titanium"], 0.012)
        if bolts:
            side = Vector((1, 0, 0)) if abs(f.y) > 0.5 else Vector((0, 1, 0))
            for sx in (-1, 1):
                for sz in (-1, 1):
                    b = c + side * sx * (w / 2 - 0.05) + Vector((0, 0, sz * (h / 2 - 0.05))) + f * 0.025
                    self.sphere(0.018, tuple(b), self.p["dark_steel"])

    def fins(self, x0, x1, y, z0, z1, count=6, facing=(0, -1, 0)):
        """Tier 4+: heat-sink fins along a face from x0 to x1."""
        if self.tier < 4:
            return
        f = Vector(facing).normalized()
        for k in range(count):
            x = x0 + (x1 - x0) * (k + 0.5) / count
            self.box((0.03, 0.12, z1 - z0), (x, y + f.y * 0.06, (z0 + z1) / 2), self.p["frame"], 0.005)

    def gold_trim(self, w, d, z):
        """Tier 5+: a thin gold band around a w x d block at height z."""
        if self.tier < 5:
            return
        self.box((w + 0.03, d + 0.03, 0.035), (0, 0, z), self.p["gold"], 0.008)

    def conduits(self, paths, r=0.03):
        """Tier 5+: glowing conduits along `paths` (lists of points)."""
        if self.tier < 5:
            return
        for path in paths:
            self.pipe_path(path, r, self.p["conduit"])

    def crystals(self, base, count=3, size=0.25, seed=1):
        """Tier 6: a cluster of cryonite crystals at `base`."""
        if self.tier < 6:
            return
        import random
        rnd = random.Random(seed)
        b = Vector(base)
        for k in range(count):
            a = 2 * math.pi * k / count + rnd.uniform(-0.3, 0.3)
            tilt = rnd.uniform(0.15, 0.45)
            length = size * rnd.uniform(0.7, 1.1)
            d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
            mid = b + d * length / 2
            self.cone(length * 0.22, 0.0, length, tuple(mid), self.p["crystal"],
                      rotation=d.to_track_quat("Z", "Y").to_euler(), vertices=6)

    def core(self, center, r=0.18, pulse=None):
        """Tier 6: a glowing cyan energy core held in a gold cage; with
        `pulse` = frames, it breathes (a glow animation named "core")."""
        if self.tier < 6:
            return
        c = Vector(center)
        self.torus(r * 1.25, 0.025, tuple(c), self.p["gold"])
        self.torus(r * 1.25, 0.025, tuple(c), self.p["gold"], rotation=(math.pi / 2, 0, 0))
        if pulse:
            group = self.pulse("core", pulse, location=tuple(c))
            with self.under(group):
                self.sphere(r, (0, 0, 0), self.p["core"])
        else:
            self.sphere(r, tuple(c), self.p["core"])

    def dress(self, w, d, h, front_lights=(), port=None, plate=None):
        """The standard tier equipment of a w x d x h block: brackets and straps
        (2+), sight port and lights (3+), armour (4+), gold trim (5+)."""
        self.corner_brackets(w, d, 0.15, h)
        self.straps(w, d, (0.3, h - 0.08))
        self.status_lights(list(front_lights))
        if port:
            self.sight_port(port)
        if plate:
            self.armour(*plate)
        self.gold_trim(w, d, h - 0.02)


# ---------------------------------------------------------------- rendering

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
    points = list(points)
    if not points:
        return [0, 0, 0.1, 0.1]
    xs, ys = zip(*points)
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


def fit_meshes(root, meshes, box, originals, index=None, top_free=False):
    """Holds every vertex of `meshes` inside the selection box `box` (x0, y0,
    x1, y1 in game tiles, y down, facing north; it need not be centred) for
    the current rotation of `root` (see Stage.fit), from the untouched
    vertices kept in `originals` (mesh name: coordinates). In model space (y
    north) a point shows at screen y = -(y + z)."""
    if not box:
        return
    meshes = [o for o in meshes if not o.get("fit_free")]  # pipe ports, which meet the neighbour's pipe
    if index is None:
        index = round(-root.rotation_euler.z / (math.pi / 2)) % 4
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = {0: (x0, y0, x1, y1), 1: (-y1, x0, -y0, x1), 2: (-x1, -y1, -x0, -y0),
                      3: (y0, -x1, y1, -x0)}[index]
    x0, y0, x1, y1 = x0 + FIT_MARGIN, y0 + FIT_MARGIN, x1 - FIT_MARGIN, y1 - FIT_MARGIN
    back, front = -y0, -y1  # model y of the box's back (north) and front edges
    if top_free:
        back = 1e9  # the top may rise above the box
    bpy.context.view_layer.update()
    space = root.parent.matrix_world.inverted()
    for obj in meshes:
        mesh = obj.data
        if mesh.users > 1:
            obj.data = mesh = mesh.copy()
        if mesh.name not in originals:
            originals[mesh.name] = [v.co.copy() for v in mesh.vertices]
    if FIT_MODE == "scale":
        # the whole model shrunk towards its front edge, depth and height
        # alike, until its highest point shows inside the box: every part
        # stays whole, the building is drawn smaller from the front
        reach = max((lambda p: p.y - front + max(p.z, 0.0))((space @ obj.matrix_world) @ co)
                    for obj in meshes for co in originals[obj.data.name]) if meshes else 0
        k = min(1.0, (back - front) / reach) if reach > 0 else 1.0
        for obj in meshes:
            mesh = obj.data
            to_model = space @ obj.matrix_world
            inverse = to_model.inverted()
            for v, co in zip(mesh.vertices, originals[mesh.name]):
                p = to_model @ co
                p.y = front + (p.y - front) * k
                p.z *= k
                p.x = max(min(p.x, x1), x0)
                v.co = inverse @ p
            mesh.update()
        bpy.context.view_layer.update()
        return
    # a model taller than its box is deep (a column seen from the side) cannot
    # fit by folding its back alone: it is lowered first, in this direction only
    top = max(((space @ obj.matrix_world) @ co).z for obj in meshes for co in originals[obj.data.name]) \
        if meshes else 0
    squash = 1.0 if top_free else (min(1.0, (back - front - 0.05) / top) if top > 0 else 1.0)
    for obj in meshes:
        mesh = obj.data
        original = originals[mesh.name]
        to_model = space @ obj.matrix_world
        inverse = to_model.inverted()
        for v, co in zip(mesh.vertices, original):
            p = to_model @ co
            p.z *= squash
            p.y = max(min(p.y, back - max(p.z, 0.0)), front - min(p.z, 0.0))
            p.x = max(min(p.x, x1), x0)
            v.co = inverse @ p
        mesh.update()
    bpy.context.view_layer.update()


class Stage:
    """The scene around a model: Factorio projection, ground shadow catcher,
    sun and sky, and `shoot` to render a set of objects in one pass."""

    def __init__(self, root, out, size=None):
        scene = bpy.context.scene
        self.size = size  # the selection box (x0, y0, x1, y1) facing north, or None: no fit
        self.fit_turn = None  # the object whose turn gives the direction (default: the root)
        self.top_free = False  # a machine that turns four ways: its top may rise above the box
        self.fit_offset = 0  # quarter turns between that object at rest and the game's north
        self.still = False  # nothing moves out of the box between two shots: one fit per direction is enough
        self.fitted = None
        self.originals = {}
        self.scene = scene
        self.root = root
        self.out = out
        os.makedirs(out, exist_ok=True)
        stretch = bpy.data.objects.new("stretch", None)
        scene.collection.objects.link(stretch)
        root.parent = stretch
        stretch.scale = (1, SQ2, SQ2)
        ground_mesh = bpy.data.meshes.new("ground")
        ground_mesh.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
        self.ground = bpy.data.objects.new("ground", ground_mesh)
        scene.collection.objects.link(self.ground)
        self.ground.parent = stretch
        self.ground.is_shadow_catcher = True
        self.background = H["sky"](0.8)
        self.light = H["sun"](4.0)
        self.camera_data = bpy.data.cameras.new("camera")
        self.camera_data.type = "ORTHO"
        self.camera = bpy.data.objects.new("camera", self.camera_data)
        scene.collection.objects.link(self.camera)
        self.camera.rotation_euler = (math.radians(45), 0, 0)
        scene.camera = self.camera
        self.up = Vector((0, math.cos(math.radians(45)), math.sin(math.radians(45))))

    def meshes(self):
        return descendants(self.root)

    def frame_of(self, objects, margin=MARGIN):
        bpy.context.view_layer.update()
        return fit(extent(screen_point(v) for v in vertices(objects)), margin)

    def shadow_frame_of(self, objects, margin=MARGIN + 10):
        bpy.context.view_layer.update()
        return fit(extent(shadow_point(v) for v in vertices(objects)), margin)

    def fit(self):
        """Keeps the model inside the entity's selection box (project rule,
        CLAUDE.md): the game draws a point at screen y = -(y + z), so every
        vertex is held to y + z <= H/2, -y <= H/2 and |x| <= W/2 for the
        current direction. Only the back moves in practice: its faces turn
        away from the camera, so the folded back stays unseen, while a tall
        part near the back leans forward (those are reworked by hand).
        Applied before every shot, from the untouched vertices."""
        turn = self.fit_turn or self.root
        if self.still and self.fitted == turn.rotation_euler.z:
            return
        self.fitted = turn.rotation_euler.z
        quarters = -turn.rotation_euler.z / (math.pi / 2) + self.fit_offset
        if self.fit_turn and self.size and abs(quarters - round(quarters)) > 0.1:
            # a base on a diagonal: the box turned with it, by its outer bounds
            c, s = math.cos(quarters * math.pi / 2), math.sin(quarters * math.pi / 2)
            x0, y0, x1, y1 = self.size
            xs, ys = zip(*((x * c - y * s, x * s + y * c) for x in (x0, x1) for y in (y0, y1)))
            fit_meshes(self.root, self.meshes(), (min(xs), min(ys), max(xs), max(ys)), self.originals, 0, self.top_free)
            return
        fit_meshes(self.root, self.meshes(), self.size, self.originals, round(quarters) % 4, self.top_free)

    def shoot(self, path, frame, render_pass, visible, holdout=(), samples=None):
        """Renders `visible` (objects) in `render_pass` ("color", "shadow" or
        "glow") into out/<path>.png, `holdout` hiding what it covers."""
        if render_pass == "shadow" and KEEP_SHADOWS and os.path.exists(os.path.join(self.out, path + ".png")):
            return
        self.fit()
        scene = self.scene
        (width, height), (sx, sy) = frame["frame"], frame["shift"]
        self.camera_data.ortho_scale = max(width, height) / 64
        self.camera.location = Vector((0, -30, 30)) + Vector((sx, 0, 0)) - self.up * sy
        scene.render.resolution_x, scene.render.resolution_y = width, height
        H["glow_pass"](render_pass == "glow")
        visible, holdout = set(visible), set(holdout)
        for obj in self.meshes():
            obj.hide_render = obj not in visible and obj not in holdout
            obj.is_holdout = obj in holdout
            obj.visible_camera = render_pass != "shadow"
        self.ground.hide_render = render_pass != "shadow"
        self.light.hide_render = render_pass == "glow"
        self.background.inputs[1].default_value = 0.0 if render_pass == "glow" else 0.8
        scene.render.film_transparent = render_pass != "glow"
        scene.cycles.samples = samples or SAMPLES[render_pass]
        if QUICK:
            scene.cycles.samples = max(4, scene.cycles.samples // 6)
        H["render"](os.path.join(self.out, path + ".png"))


def render_building(stage, m, directions):
    """The standard render: body, shadow, glow and animated parts per direction."""
    root = stage.root
    every = stage.meshes()
    animated = {n: descendants(spec["group"]) for n, spec in m.anims.items()}
    moving = {o for objs in animated.values() for o in objs}
    static = [o for o in every if o not in moving]
    casting = set(static) | {o for s in m.anims.values() if s["kind"] != "glow" for o in s["members"](0)}
    meta = {"directions": list(directions), "frames": {},
            "anims": {n: {"kind": s["kind"], "frames": s["frames"]} for n, s in m.anims.items()},
            "points": {}}
    for index, direction in enumerate(directions):
        root.rotation_euler = (0, 0, -index * math.pi / 2)
        for spec in m.anims.values():
            spec["set"](0)
        frames = {"body": stage.frame_of(static), "shadow": stage.shadow_frame_of(casting)}
        for n, spec in m.anims.items():
            bounds = None
            for f in range(spec["frames"]):
                spec["set"](f)
                bpy.context.view_layer.update()
                bounds = union(bounds, extent(screen_point(v) for v in vertices(spec["members"](f))))
            frames[n] = fit(bounds, GLOW_MARGIN if spec["kind"] == "glow" else MARGIN)
            spec["set"](0)
        bpy.context.view_layer.update()
        meta["frames"][direction] = frames
        meta["points"][direction] = {}
        for n, point in m.points.items():
            sx, sy = screen_point(root.matrix_world @ point)
            meta["points"][direction][n] = [round(sx * 64) / 64, round(sy * 64) / 64]
        stage.shoot(f"body-{direction}-color", frames["body"], "color", static)
        stage.shoot(f"body-{direction}-shadow", frames["shadow"], "shadow", casting)
        stage.shoot(f"body-{direction}-glow", frames["body"], "glow", static)
        for n, spec in m.anims.items():
            glow = spec["kind"] == "glow"
            for f in range(spec["frames"]):
                if KEEP_ANIMS and os.path.exists(os.path.join(stage.out, f"anim-{n}-{direction}-{f}.png")):
                    continue
                spec["set"](f)
                # glowing parts behind the body are hidden by it; colour parts too
                # (except behind the glass listed in spec["through"])
                stage.shoot(f"anim-{n}-{direction}-{f}", frames[n], "glow" if glow else "color",
                            spec["members"](f), holdout=[o for o in static if o not in spec.get("through", ())],
                            samples=SAMPLES["anim-glow" if glow else "anim-color"])
            spec["set"](0)
    return meta


# ---------------------------------------------------------------- families

FAMILIES = {}  # key: FAMILY dict


def model_name(key, tier):
    return f"fam.{key}.{tier}"


def parse(name):
    """"fam.<key>.<tier>" -> (key, tier), or None."""
    if not name.startswith("fam."):
        return None
    key, tier = name[4:].rsplit(".", 1)
    return key, int(tier)


def new_root():
    H["reset_scene"]()
    H["MATERIALS"].clear()
    root = bpy.data.objects.new("root", None)
    bpy.context.scene.collection.objects.link(root)
    H["ROOT"]["root"] = root
    return root


def build(key, tier):
    """Builds the model under a fresh root; returns (root, Model)."""
    root = new_root()
    m = Model(key, tier)
    FAMILIES[key]["build"](m)
    H["ROOT"]["root"] = root
    return root, m


def icon_model(key, tier):
    """MODELS entry: builds the model, animations at their first frame."""
    def make(_palette):
        m = Model(key, tier)
        FAMILIES[key]["build"](m)
        for spec in m.anims.values():
            spec["set"](0)
            first = set(spec["members"](0))
            for obj in descendants(spec["group"]):
                obj.hide_render = obj not in first
        return m
    return make


def render_entity(name):
    key, tier = parse(name)
    family = FAMILIES[key]
    root, m = build(key, tier)
    H["ROOT"].clear()
    out = os.path.join(H["BUILD"], "families", key, str(tier))
    stage = Stage(root, out, None if family.get("fit") is False else family.get("box") or footprint(key, tier))
    stage.top_free = key in FIT_TOP_FREE
    if family.get("render"):
        meta = family["render"](stage, m)
    else:
        meta = render_building(stage, m, DIRECTIONS[:family.get("directions", 1)])
    if meta is not None:
        with open(os.path.join(out, "frames.json"), "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=1)


FIT_MODE = os.environ.get("DUO_FIT", "fold")  # "fold": the back folds forward; "scale": shrunk whole
# Machines that turn four ways may rise above the box top (owner's choice,
# CLAUDE.md): only their sides and bottom are held.
FIT_TOP_FREE = {"foundry", "electromagnetic-plant", "cryogenic-plant", "biochamber", "recycler", "chemical-plant", "big-mining-drill", "burner-mining-drill", "electric-mining-drill", "pump", "pumpjack", "steam-cracker", "boiler", "heat-exchanger", "steam-engine", "steam-turbine", "chlor-alkali-cell", "air-separator", "arc-furnace", "oxygen-converter", "cooling-tower", "fusion-generator", "gun-turret", "laser-turret", "flamethrower-turret", "artillery-turret", "rocket-turret", "tesla-turret", "railgun-turret", "binary-turret", "underground-belt", "street-lamp"}
FIT_MARGIN = 0.05  # bevels round edges a little outside the fitted vertices
# Entities drawn beyond their box by design: no fit (CLAUDE.md, tools/check-footprint.py).
FIT_EXEMPT = {
    "pipe", "pipe-to-ground", "heat-pipe", "straight-rail", "curved-rail-a", "curved-rail-b", "half-diagonal-rail",
    "rail-ramp", "rail-support", "stone-wall", "gate", "transport-belt", "small-electric-pole", "medium-electric-pole",
    "big-electric-pole", "substation", "duo-lighthouse", "heating-tower", "agricultural-tower", "oil-refinery",
    "gas-plant", "lightning-rod", "lightning-collector", "rail-signal", "rail-chain-signal", "train-stop",
    "locomotive", "cargo-wagon", "fluid-wagon", "artillery-wagon", "maglev-locomotive",
    "maglev-cargo-wagon", "maglev-fluid-wagon", "car", "tank", "capture-robot",
    "construction-robot", "logistic-robot", "inserter", "burner-inserter", "long-handed-inserter", "bulk-inserter",
    "stack-inserter",
}
_BOXES = None


def footprint(key, tier):
    """Selection box (x0, y0, x1, y1) of tier `tier` of `key`, facing north,
    from the test-load dump; None when exempt or unknown."""
    global _BOXES
    if key in FIT_EXEMPT:
        return None
    if _BOXES is None:
        _BOXES = {}
        path = os.path.join(os.path.dirname(os.path.dirname(H["HERE"])), ".test", "data-raw-dump-normal.json")
        if not os.path.exists(path):
            print("footprint: no test-load dump, models are not fitted to their box")
            return None
        with open(path, encoding="utf-8") as fh:
            dump = json.load(fh)
        for entities in dump.values():
            if isinstance(entities, dict):
                for name, entity in entities.items():
                    if isinstance(entity, dict) and "selection_box" in entity:
                        box = entity["selection_box"]
                        if isinstance(box, dict):
                            box = [box["left_top"], box["right_bottom"]]
                        (x0, y0), (x1, y1) = [(q["x"], q["y"]) if isinstance(q, dict) else q[:2] for q in box[:2]]
                        _BOXES.setdefault(name, (x0, y0, x1, y1))
    names = [f"duo-stars-{key}-{tier}", key, f"{key}-1", f"duo-stars-{key}", f"duo-stars-{key}-1"]
    names += [f"duo-stars-{key}-{t}" for t in range(2, 7)]  # every tier has the box of the line
    for name in names:
        if name in _BOXES:
            return _BOXES[name]
    base = re.sub(r"-\d+$", "", key)  # a variant (light-crystal-cluster-3): the entity's box
    if base != key:
        return footprint(base, tier)
    return None


def register(namespace, modules):
    """Called by render.py with its globals and the family modules."""
    H.update(namespace)
    for module in modules:
        family = module.FAMILY
        FAMILIES[family["key"]] = family
        for tier in family.get("tiers", range(1, 7)):
            name = model_name(family["key"], tier)
            namespace["MODELS"][name] = icon_model(family["key"], tier)
            namespace["ICON_VIEW"][name] = family.get("icon_view", (0, 45))
