"""Icon-only pictures of the base game: item icons and the research pictures
that show no building (prototypes/looks/items.lua, technologies.lua).

Each picture is an icon-only family (tools/models/families/kit.py): a module
tools/models/families/pic_<key>.py holds `FAMILY = family("<key>")`, and
`python make.py fam.<key>` renders graphics/icons/families/<key>-1.png (64 px)
and graphics/technology/families/<key>-1.png (256 px). The builders live in
this package (render.py does not glob it), registered with @picture:
  item-<name>   the icon of a base item (also the picture of the research
                that is about that item)
  tech-<name>   a research picture: a still life of its subject
Style: worn steel, the Duo amber, glass and glowing parts, like the building
renders; one clear subject that reads at 64 px.
"""

import math

import bpy
from mathutils import Vector

from families import kit

CATALOG = {}  # key: (build function, (yaw, pitch), tiers)

AMBER = (0.80, 0.52, 0.10)
DUO_BLUE = (0.16, 0.36, 0.95)


def picture(key, view=(20, 50), tiers=(1,)):
    """Registers the decorated function(m) as the builder of picture `key`."""
    def register(fn):
        CATALOG[key] = (fn, view, list(tiers))
        return fn
    return register


def family(key):
    """FAMILY of an icon-only picture: no entity sprites, tier 1 only unless it says more."""
    fn, view, tiers = CATALOG[key]
    return {"key": key, "build": fn, "tiers": tiers, "render": lambda stage, m: None, "icon_view": view}


# ---------------------------------------------------------------- materials

def mat(name, color, metallic=0.0, roughness=0.5, **kw):
    return kit.H["material"]("pic_" + name, color, metallic, roughness, **kw)


def lit(name, color, strength=2.0, base=None):
    """Always glowing (icons have no glow pass). The strength is capped: the
    Standard view transform clips bright emission to white."""
    return kit.H["material"]("pic_lit_" + name, base or tuple(0.55 * c for c in color), 0.0, 0.3,
                             emit=(color, min(strength, 1.3)))


def paint(name, color, roughness=0.45):
    return mat("paint_" + name, color, 0.35, roughness, noise=0.12)


def P(m):
    """The palette plus the picture materials used everywhere."""
    p = m.p
    if "amber" not in p:
        p["amber"] = paint("amber", AMBER)
        p["iron"] = mat("iron", (0.56, 0.58, 0.62), 0.9, 0.42, noise=0.25)
        p["brass"] = mat("brass", (0.88, 0.66, 0.28), 1.0, 0.3, noise=0.12)
        p["red"] = paint("red", (0.72, 0.10, 0.07))
        p["green_paint"] = paint("green", (0.16, 0.48, 0.16))
        p["blue_paint"] = paint("blue", (0.12, 0.28, 0.75))
        p["olive"] = paint("olive", (0.26, 0.30, 0.16), 0.6)
        p["gunmetal"] = mat("gunmetal", (0.20, 0.21, 0.23), 0.85, 0.4, noise=0.2)
        p["plastic_black"] = mat("plastic_black", (0.04, 0.04, 0.045), 0.0, 0.35)
        p["leather"] = mat("leather", (0.30, 0.17, 0.08), 0.0, 0.7, noise=0.3)
        p["clear"] = mat("clear", (0.92, 0.96, 0.97), 0.0, 0.03, transmission=1.0)
        p["duo_star"] = lit("duo_star", (1.0, 0.6, 0.12), 1.0, base=(0.9, 0.55, 0.12))
        p["duo_blue_star"] = lit("duo_blue_star", (0.2, 0.45, 1.0), 1.0, base=(0.15, 0.35, 0.9))
    return p


# ---------------------------------------------------------------- shapes

class group:
    """with group(m, location, rotation, scale): shapes made inside are placed
    in that frame (nested groups compose)."""

    def __init__(self, m, location=(0, 0, 0), rotation=(0, 0, 0), scale=1.0):
        parent = kit.H["ROOT"]["root"]
        self.obj = m.empty("group", parent=parent, location=location)
        self.obj.rotation_euler = rotation
        self.obj.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale

    def __enter__(self):
        self.previous = kit.H["ROOT"]["root"]
        kit.H["ROOT"]["root"] = self.obj
        return self.obj

    def __exit__(self, *args):
        kit.H["ROOT"]["root"] = self.previous


def prism(outline, z0, z1, location, material, rotation=(0, 0, 0), bevel=0.01, hole=0):
    return kit.H["prism"](outline, hole, z0, z1, location, material, rotation, bevel)


def star(r, thickness, location, material, rotation=(0, 0, 0), points=5, inner=0.42):
    return prism(kit.H["star_points"](r, r * inner, points), -thickness / 2, thickness / 2, location, material,
                 rotation, bevel=min(0.012, thickness / 3))


def duo_pair(m, location, size=0.14, rotation=(0, 0, 0)):
    """The Duo mark: an amber star and a blue star side by side."""
    p = P(m)
    with group(m, location, rotation):
        star(size, size * 0.3, (-size * 0.75, 0, 0), p["duo_star"], (math.pi / 2, 0, 0.1))
        star(size * 0.85, size * 0.3, (size * 0.8, 0, -size * 0.1), p["duo_blue_star"], (math.pi / 2, 0, -0.15))


def rounded_rect(w, d, r, n=6):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180),
                       (w / 2 - r, -d / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def polygon(r, n, phase=0.0):
    return [(r * math.cos(phase + 2 * math.pi * k / n), r * math.sin(phase + 2 * math.pi * k / n)) for k in range(n)]


def slab(m, w, d, h, location, material, r=0.06, rotation=(0, 0, 0), bevel=0.012):
    """A rounded-corner slab w x d, h thick, its base at location z."""
    x, y, z = location
    return prism(rounded_rect(w, d, r), 0, h, (x, y, z), material, rotation, bevel)


def lathe(m, profile, location, material, rotation=(0, 0, 0), n=40, cap_top=True):
    obj = m.lathe(profile, location, material, n=n, cap_bottom=True, cap_top=cap_top)
    obj.rotation_euler = rotation
    return obj


def round_profile(r, z0, z1, steps=10):
    """(radius, z) of a dome from z0 (radius r) up to a point at z1."""
    return [(r * math.cos(0.5 * math.pi * k / steps), z0 + (z1 - z0) * math.sin(0.5 * math.pi * k / steps))
            for k in range(steps + 1)][:-1] + [(0.001, z1)]


def tube(m, points, radius, material, closed=False, resolution=12):
    """A smooth tube through `points` (a curve made into a mesh)."""
    curve = bpy.data.curves.new("tube", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    curve.resolution_u = resolution
    spline = curve.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for pt, co in zip(spline.points, points):
        pt.co = (*co, 1)
    spline.use_endpoint_u = not closed
    spline.use_cyclic_u = closed
    spline.order_u = 3
    spline.use_smooth = True
    obj = bpy.data.objects.new("tube", curve)
    bpy.context.scene.collection.objects.link(obj)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
    bpy.data.objects.remove(obj)
    out = bpy.data.objects.new("tube", mesh)
    bpy.context.scene.collection.objects.link(out)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return kit.H["finish"](out, material, 0)


def helix(radius, z0, z1, turns, steps_per_turn=12, phase=0.0):
    n = max(2, int(turns * steps_per_turn))
    return [(radius * math.cos(phase + 2 * math.pi * turns * k / n), radius * math.sin(phase + 2 * math.pi * turns * k / n),
             z0 + (z1 - z0) * k / n) for k in range(n + 1)]


def light(m, kind, location, energy, color=(1, 1, 1), size=1.0, target=(0, 0, 0)):
    """An extra light turning with the model (rim lights for the still lifes)."""
    data = bpy.data.lights.new("pic_light", kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.size = size
    elif kind == "POINT":
        data.shadow_soft_size = size
    obj = bpy.data.objects.new("pic_light", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = m.root
    obj.location = location
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    return obj


def rim(m, energy=120, color=(1.0, 0.82, 0.55), distance=3.0, height=1.5, side=1):
    """A warm light from behind: bright edges on the silhouette."""
    return light(m, "AREA", (side * distance * 0.6, distance, height), energy, color, size=1.2)


def glow_light(m, location, color, energy=30, size=0.3):
    """Light cast by a glowing part on what is around it."""
    return light(m, "POINT", location, energy, color, size)


def bolt_ring(m, radius, z, count, material, r=0.022, axis_z=True):
    for k in range(count):
        a = 2 * math.pi * k / count
        m.sphere(r, (radius * math.cos(a), radius * math.sin(a), z), material, scale=(1, 1, 0.6))


def spark(m, location, size, material, rays=8, seed=0):
    """A burst of thin glowing rays (explosions, flashes)."""
    import random
    rnd = random.Random(seed)
    c = Vector(location)
    for k in range(rays):
        a = 2 * math.pi * k / rays + rnd.uniform(-0.2, 0.2)
        e = rnd.uniform(-0.6, 0.9)
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        length = size * rnd.uniform(0.6, 1.0)
        m.cone(size * 0.08, 0.0, length, tuple(c + d * length / 2), material,
               rotation=d.to_track_quat("Z", "Y").to_euler(), vertices=8)
    m.sphere(size * 0.3, tuple(c), material)


# The builders, by subject (imported last: they use the helpers above).
import importlib  # noqa: E402
import os  # noqa: E402

for _name in ("science", "materials", "circuits", "modules", "ammo", "combat", "equipment", "equipment_tiers", "logistics",
              "technologies",
              # Space Age
              "sa_science", "planets", "sa_materials", "gleba", "sa_combat", "sa_technologies"):
    if os.path.exists(os.path.join(os.path.dirname(__file__), _name + ".py")):
        importlib.import_module(__name__ + "." + _name)
