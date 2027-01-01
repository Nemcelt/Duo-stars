"""Models of Cendre, Ion, Muta and Givre (run inside Blender by tools/moons-art.py):
what their puzzles make, the parts they send home, their building, and what
Nauvis, Vulcanus, Fulgora, Gleba and Aquilo make of it. Studio and shapes: moon_kit.py.

Looks chosen by the owner (2027-01-01) on tmp/maquette-visuels-lunes.html: one
mood a moon, plainer than Lumen. Cendre: black crust, embers, bronze. Ion: blue
steel, copper, lightning. Muta: violet crystal, green shoots, glass. Givre (on
tmp/maquette-visuels-givre.html): pale ice, and a warm flame where the vapour burns.
Group W is the light of the work, H the heat of the braziers; the lights of a building move over FRAMES
pictures, its body does not.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from moon_kit import *  # noqa: E402,F403  the studio, the materials, the shapes

FRAMES = 16
AMBER, BLUE = (1.0, .30, .02), (.05, .22, 1.0)  # the Duo stripes, as in families/duo_lights.py


# ---------------------------------------------------------------- materials

def crust(name, dark, hot, scale=3, width=.06, strength=6, rough=.8):
    """Dark skin with glowing cracks."""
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
    out = math_node(t, "MULTIPLY", ramp.outputs[0], 1)
    lit_by("W", out.inputs[1], strength)
    b.inputs["Emission Color"].default_value = (*hot, 1)
    t.links.new(out.outputs[0], b.inputs["Emission Strength"])
    return mat


goldraw = material("goldraw", (.90, .52, .12), 1, .36, bump=.45, scale=9)
ash = material("ash", (.055, .045, .045), .1, .85, bump=.6, scale=9)
clay = material("clay", (.20, .12, .09), 0, .8, bump=.3, scale=20)
bronze = material("bronze", (.55, .30, .14), 1, .34)
molten = material("molten", (1, .35, .03), 0, .35, (1, .20, .008), 1.5, "W", bump=.3, scale=5)
hotskin = crust("hotskin", (.75, .20, .03), (1, .26, .012), 2.6, .26, 1.7, .5)
lava = crust("lava", (.035, .028, .030), (1, .15, .008), 3.0, .10, 2.6)
silver = material("silver", (.80, .84, .92), 1, .24, bump=.15, scale=12)
dull = material("dull", (.42, .46, .54), .9, .45, bump=.35, scale=10)
galena = material("galena", (.11, .12, .16), .55, .5, bump=.5, scale=7)
steel2 = material("steel2", (.22, .25, .33), .95, .32)
holmium = material("holmium", (.90, .33, .55), .9, .30, bump=.12, scale=14)
plasma = material("plasma", (.35, .8, 1), 0, .3, (.04, .40, 1), 1.25, "W")
arc = material("arc", (.7, .95, 1), 0, .3, (.35, .75, 1), 2.2, "W")
copper = material("copper", (.85, .42, .22), 1, .28)
mut = crystal_material("mut", (.48, .10, .95), "W", .10, .42, .9)
mutmetal = material("mutmetal", (.36, .12, .62), .85, .32, bump=.3, scale=8)
sprout = material("sprout", (.35, .95, .25), 0, .4, (.20, .9, .10), .45, "W")
leaf = material("leaf", (.18, .55, .14), 0, .45, (.15, .9, .10), .25, "W")
enzyme = material("enzyme", (.20, .95, .80), 0, .22, (.03, .70, .48), .35, "W")
enzyme2 = material("enzyme2", (.55, .98, .45), 0, .25, (.22, .85, .10), .3, "W")
paste = material("paste", (.44, .16, .70), .05, .30, (.35, .05, .8), .15, "W", bump=.12, scale=5)
green = material("green", (.16, .22, .14), .6, .45, bump=.1)
cortexm = material("cortexm", (.62, .16, .78), .05, .32, (.62, .08, .9), .5, "W")


goldraw = material("goldraw", (.90, .52, .12), 1, .36, bump=.45, scale=9)
ash = material("ash", (.055, .045, .045), .1, .85, bump=.6, scale=9)
clay = material("clay", (.20, .12, .09), 0, .8, bump=.3, scale=20)
bronze = material("bronze", (.55, .30, .14), 1, .34)
molten = material("molten", (1, .35, .03), 0, .35, (1, .20, .008), 1.5, "W", bump=.3, scale=5)
hotskin = crust("hotskin", (.75, .20, .03), (1, .26, .012), 2.6, .26, 1.7, .5)
lava = crust("lava", (.035, .028, .030), (1, .15, .008), 3.0, .10, 2.6)
silver = material("silver", (.80, .84, .92), 1, .24, bump=.15, scale=12)
dull = material("dull", (.42, .46, .54), .9, .45, bump=.35, scale=10)
galena = material("galena", (.11, .12, .16), .55, .5, bump=.5, scale=7)
steel2 = material("steel2", (.22, .25, .33), .95, .32)
holmium = material("holmium", (.90, .33, .55), .9, .30, bump=.12, scale=14)
plasma = material("plasma", (.35, .8, 1), 0, .3, (.04, .40, 1), 1.25, "W")
arc = material("arc", (.7, .95, 1), 0, .3, (.35, .75, 1), 2.2, "W")
copper = material("copper", (.85, .42, .22), 1, .28)
mut = crystal_material("mut", (.48, .10, .95), "W", .10, .42, .9)
mutmetal = material("mutmetal", (.36, .12, .62), .85, .32, bump=.3, scale=8)
sprout = material("sprout", (.35, .95, .25), 0, .4, (.20, .9, .10), .45, "W")
leaf = material("leaf", (.18, .55, .14), 0, .45, (.15, .9, .10), .25, "W")
enzyme = material("enzyme", (.20, .95, .80), 0, .22, (.03, .70, .48), .35, "W")
enzyme2 = material("enzyme2", (.55, .98, .45), 0, .25, (.22, .85, .10), .3, "W")
paste = material("paste", (.44, .16, .70), .05, .30, (.35, .05, .8), .15, "W", bump=.12, scale=5)
green = material("green", (.16, .22, .14), .6, .45, bump=.1)
cortexm = material("cortexm", (.62, .16, .78), .05, .32, (.62, .08, .9), .5, "W")
clock = []  # (socket, value of the step 0..1): what moves in the light of a building


def melt(name, axis=None, cold=(.30, .12, .03), hot=(1, .24, .012), strength=2.2):
    """Molten gold at work, dull when cold (or another bath): it simmers, or flows along `axis`."""
    mat = material(name, cold, .3, .45, bump=.3, scale=6)
    tree = mat.node_tree
    b = tree.nodes["Principled BSDF"]
    place = tree.nodes.new("ShaderNodeNewGeometry")
    if axis is None:
        wave = tree.nodes.new("ShaderNodeTexNoise")
        wave.noise_dimensions = "4D"
        wave.inputs["Scale"].default_value = 3.2
        shift = tree.nodes.new("ShaderNodeVectorMath")
        tree.links.new(place.outputs["Position"], shift.inputs[0])
        tree.links.new(shift.outputs[0], wave.inputs["Vector"])
        # a loop: the noise is read along a circle
        clock.append((shift.inputs[1], lambda s: (.16 * math.sin(2 * math.pi * s), 0, 0)))
        clock.append((wave.inputs["W"], lambda s: .5 * math.cos(2 * math.pi * s)))
        low, high = .36, .64
    else:
        wave = tree.nodes.new("ShaderNodeTexWave")
        wave.bands_direction = axis
        wave.inputs["Scale"].default_value = 1.1
        wave.inputs["Distortion"].default_value = 2.5
        wave.inputs["Detail"].default_value = 1
        tree.links.new(place.outputs["Position"], wave.inputs["Vector"])
        clock.append((wave.inputs["Phase Offset"], lambda s: 2 * math.pi * s))
        low, high = 0, 1
    ramp = tree.nodes.new("ShaderNodeMapRange")
    for i, v in ((1, low), (2, high), (3, .40), (4, 1)):
        ramp.inputs[i].default_value = v
    tree.links.new(wave.outputs["Fac"], ramp.inputs[0])
    out = math_node(tree, "MULTIPLY", ramp.outputs[0], 1)
    lit_by("W", out.inputs[1], strength)
    b.inputs["Emission Color"].default_value = (*hot, 1)
    tree.links.new(out.outputs[0], b.inputs["Emission Strength"])
    return mat


simmer, pour, fall = melt("simmer"), melt("pour", "Y"), melt("fall", "Z")
darkbody = material("darkbody", (.10, .085, .08), .5, .6, bump=.2, scale=12)
ionbody = material("ionbody", (.13, .16, .24), .8, .38, bump=.06, scale=20)
mutabody = material("mutabody", (.15, .20, .13), .5, .5, bump=.12, scale=14)
duo = [material(f"duo{i}", dark, 0, .35, color, 1.6, "W")
       for i, (color, dark) in enumerate(((AMBER, (.20, .12, .03)), (BLUE, (.03, .07, .20))))]
brew = material("brew", (.035, .11, .03), 0, .18, (.05, .55, .04), .16, "W", bump=.15, scale=7)
glowmut = crystal_material("glowmut", (.48, .10, .95), "W", .7, 1.9, 1.1)
bubble = material("bubble", (.6, 1, .6), 0, .2, (.45, 1, .40), 1.6, "W")
ember = material("ember", (.35, .10, .03), 0, .4, (1, .20, .008), 1.5, "W")

frost = material("frost", (.74, .88, .97), 0, .55, bump=.35, scale=16)
ice = crystal_material("ice", (.20, .66, 1), "W", .04, .26, 1.0)
iceblock = material("iceblock", (.55, .80, .95), 0, .10, (.10, .45, .8), .10, "W", transmission=.45, bump=.15, scale=5)
ironblue = material("ironblue", (.30, .38, .47), .9, .34, bump=.06, scale=18)
givrebody = material("givrebody", (.21, .27, .34), .6, .42, bump=.08, scale=18)
rime = material("rime", (.86, .94, 1), 0, .7, bump=.5, scale=22)
chill = melt("chill", None, (.06, .30, .46), (.02, .42, .95), .95)  # the bath of cold methane
amber = material("amberlight", (.45, .20, .05), 0, .3, (1, .34, .03), 1.8, "W")
lith = material("lith", (.62, .68, .62), .85, .32, bump=.25, scale=12)
grate = material("grate", (.07, .075, .085), .9, .5, bump=.2, scale=16)
outer = beam_material("flameout", (1, .24, .02), "W", 1.5)
inner = beam_material("flamein", (1, .62, .16), "W", 1.9)
blue = beam_material("flameblue", (.05, .35, 1), "W", 1.6)


hot = material("hot", (.50, .23, .13), .9, .36, (1, .20, .02), .9, "H")  # copper that carries the heat
clearice = material("clearice", (.10, .42, .85), 0, .10, (.02, .25, .8), .15, "W", transmission=.35)
drop = material("drop", (.8, .95, 1), 0, .2, (.45, .85, 1), 1.3, "W")
bond = material("bond", (.55, .56, .60), .7, .3)


# ---------------------------------------------------------------- shapes

def lump(seed, s, at, mat, scale=(1, 1, 1)):
    o = stone(random.Random(seed), s, at, scale)
    o.data.materials[0] = mat
    return o


def heap(seed, mat, s=1.0, spots=None):
    for i, (x, y, k) in enumerate(spots or ((-.32, .14, .40), (.32, .18, .36), (.03, -.24, .43), (-.02, .06, .32))):
        lump(seed + i, k * 1.12 * s, (x * s, y * s, (k * .6 + (.36 if i == 3 else 0)) * s), mat)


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


def ingot(at, turn, mat, s=1.0):
    """A cast bar, narrower at the top."""
    x, y, h, k = .46 * s, .19 * s, .22 * s, .72
    foot = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)]
    top = [(a * .88, b * k, h) for a, b, _ in foot]
    mesh = bpy.data.meshes.new("ingot")
    mesh.from_pydata(foot + top, [], [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)])
    o = bpy.data.objects.new("ingot", mesh)
    o.location, o.rotation_euler = at, (0, 0, turn)
    scene.collection.objects.link(o)
    return finish(o, mat, .02)


def made(draw, at, turn=0, scale=1):
    """A thing drawn by its own function, set down in a scene."""
    before = set(models())
    draw()
    place([o for o in models() if o not in before], at, turn, scale)


def flame(x, y, z, h, r, foot=True, lean=0):
    """A tongue of fire; `foot`: blue at its base, as gas burns."""
    prof = [(0, 0), (.62, .05), (.95, .20), (1, .32), (.80, .52), (.46, .74), (.17, .92), (0, 1)]
    for k, mat in ((1, outer), (.58, inner)):
        o = lathe([(r * k * a, h * k * b) for a, b in prof], (x, y, z), mat, 24)
        o.rotation_euler = (0, lean, 0)
    if foot:
        lathe([(r * 1.05 * a, h * .34 * b) for a, b in prof], (x, y, z - .01), blue, 24)


# ---------------------------------------------------------------- Cendre, then Nauvis and Vulcanus

def hot_gold():
    """The nuggets of raw_gold, still glowing: it cools into them."""
    heap(4, hotskin)
    lamp((0, -.5, .7), (1, .4, .08), 10, "W")


def raw_gold():
    """Cold nuggets, stained with ash."""
    heap(4, goldraw)
    for i, (x, y, z, s) in enumerate(((-.50, -.08, .20, .13), (.18, -.46, .16, .14), (.46, .0, .42, .11), (-.12, -.1, .72, .11), (-.25, .34, .5, .12))):
        lump(30 + i, s, (x, y, z), ash)


def lava_flux():
    """Broken lava in a clay pot."""
    lathe([(0, 0), (.34, 0), (.44, .10), (.52, .42), (.50, .60), (.56, .66), (.56, .72), (.47, .72), (.44, .60), (.44, .52)], (0, 0, 0), clay)
    ring(.53, .035, (0, 0, .46), bronze)
    for s in (-1, 1):
        ring(.10, .03, (s * .60, 0, .46), bronze, (math.pi / 2, 0, 0))
    r = random.Random(3)
    for i in range(26):
        a, d = r.uniform(0, 6.28), .38 * math.sqrt(r.random())
        lump(60 + i, r.uniform(.07, .13), (d * math.cos(a), d * math.sin(a), .58 + .18 * (1 - d / .4)), lava)
    cyl(.44, .03, (0, 0, .56), molten)
    lamp((0, -.1, 1.1), (1, .28, .05), 8, "W")


def solution():
    """Gold in the middle of four chlorines: the ion that acid really makes of it."""
    heart = material("au", (.95, .58, .14), .9, .2)
    chlorine = material("cl", (.72, .78, .12), 0, .2)
    bond = material("bond", (.55, .56, .60), .7, .3)
    sphere(.31, (0, 0, 0), heart)
    for a in (.35, .35 + math.pi / 2, .35 + math.pi, .35 + 1.5 * math.pi):
        p = (math.cos(a) * .60, math.sin(a) * .60 * .55, math.sin(a) * .60 * .84)
        between((0, 0, 0), p, .05, bond)
        sphere(.215, p, chlorine)


def ember_core():
    sphere(.42, (0, 0, .50), lava)
    for i in range(4):
        a = i * math.pi / 2 + .4
        d = Vector((math.cos(a), math.sin(a), 0))
        wire([d * .30 + Vector((0, 0, .02)), d * .52 + Vector((0, 0, .22)), d * .54 + Vector((0, 0, .62)), d * .10 + Vector((0, 0, .97))], .055, bronze)
    cyl(.36, .10, (0, 0, .05), bronze, vertices=8)
    cyl(.17, .10, (0, 0, .97), bronze, vertices=8)
    lamp((0, -.7, .7), (1, .3, .05), 6, "W")


# ---------------------------------------------------------------- Ion, then Nauvis and Fulgora

def raw_silver():
    """Native silver: wires that grow out of a dark ore."""
    heap(24, galena, .92)
    r = random.Random(8)
    for i in range(17):
        x, y = r.uniform(-.42, .42), r.uniform(-.36, .22)
        z = .42 + .25 * (1 - abs(x) * 1.6)
        a, L = r.uniform(0, 6.28), r.uniform(.22, .42)
        p = [Vector((x, y, z - .25)), Vector((x, y, z))]
        for k in range(3):
            a += r.uniform(-1.3, 1.3)
            p.append(p[-1] + Vector((math.cos(a) * .12, math.sin(a) * .10, L * (.45 - .14 * k))))
        wire(p, r.uniform(.034, .058), silver, False, .75)
    for i, (x, y, z, s) in enumerate(((-.28, -.30, .30, .16), (.34, -.20, .34, .15), (.02, -.44, .30, .13))):
        lump(70 + i, s, (x, y, z), silver)


def cell(full, at=(0, 0, 0), s=1):
    """A glass tube between two caps; the storm is inside."""
    x, y, z = at
    def P(v): return Vector(v) * s + Vector(at)
    for h in (.07, .93):
        cyl(.33 * s, .14 * s, P((0, 0, h)), steel2, vertices=48, bevel=.03 * s)
        ring(.29 * s, .025 * s, P((0, 0, .15 if h < .5 else .85)), silver)
    cyl(.14 * s, .08 * s, P((0, 0, 1.03)), copper, bevel=.02 * s)
    between(P((0, 0, .14)), P((0, 0, .86)), .27 * s, pane)
    for i in range(4):
        a = i * math.pi / 2 + .78
        between(P((.31 * math.cos(a), .31 * math.sin(a), .1)), P((.31 * math.cos(a), .31 * math.sin(a), .9)), .022 * s, steel)
    if full:
        r = random.Random(5)
        sphere(.15 * s, P((0, 0, .50)), plasma, (1, 1, 1.5))
        for i in range(5):
            a = i * 1.26
            wire([P((0, 0, .5)), P((.10 * math.cos(a), .10 * math.sin(a), .62 + .05 * (i % 2))), P((.14 * math.cos(a + .6), .14 * math.sin(a + .6), .72)), P((.05 * math.cos(a), .05 * math.sin(a), .85))], .014 * s, arc)
            wire([P((0, 0, .5)), P((.12 * math.cos(a), .12 * math.sin(a), .40)), P((.13 * math.cos(a - .6), .13 * math.sin(a - .6), .28)), P((.05 * math.cos(a), .05 * math.sin(a), .15))], .014 * s, arc)
        lamp(P((0, -.5, .5)), (.2, .65, 1), 5 * s, "W")
    else:
        between(P((0, 0, .14)), P((0, 0, .34)), .035 * s, copper)
        between(P((0, 0, .66)), P((0, 0, .86)), .035 * s, copper)


def electrode():
    """Three holmium rods held by silver."""
    for i, (x, z) in enumerate(((-.26, .17), (.26, .17), (0, .58))):
        d = Vector((math.cos(.45), math.sin(.45), 0))
        n = Vector((-d.y, d.x, 0))
        c = n * x * 1.55 + Vector((0, 0, z + .03))
        between(c - d * .62, c + d * .50, .19, holmium, vertices=48)
        between(c + d * .50, c + d * .66, .19, holmium, .07)
        for k in (-.55, -.47, .30):
            between(c + d * (k - .03), c + d * (k + .03), .205, silver)
        between(c - d * .74, c - d * .62, .09, copper)


def anode():
    """Cast plates with two ears to hang by, as in a real refinery."""
    for i in range(3):
        y = .46 - .44 * i
        box((.92, .15, .80), (0, y, .40), dull, .05)
        box((1.36, .15, .18), (0, y, .74), dull, .05)
        for s in (-1, 1):
            cyl(.055, .17, (s * .57, y, .74), galena, (math.pi / 2, 0, 0), bevel=0)
    place(models(), (0, 0, 0), -.50)


def silver_core():
    sphere(.33, (0, 0, .52), silver)
    wire([Vector((.43 * math.cos(a), .43 * math.sin(a), .22 + .60 * i / 84)) for i in range(85) for a in (i * 2 * math.pi / 14,)], .034, copper)
    for z in (.10, .94):
        cyl(.46, .12, (0, 0, z), steel2, vertices=48, bevel=.03)
        ring(.44, .025, (0, 0, z + (.07 if z < .5 else -.07)), plasma)
    for i in range(3):
        a = i * 2.09 + .5
        between((.47 * math.cos(a), .47 * math.sin(a), .1), (.47 * math.cos(a), .47 * math.sin(a), .94), .03, steel)
    cyl(.16, .08, (0, 0, 1.03), plasma, bevel=.02)
    lamp((0, -.8, .6), (.2, .65, 1), 3, "W")


# ---------------------------------------------------------------- Muta, then Nauvis and Gleba

def shoot(base, h, bend, a, r=.03, mat=sprout, leaves=True):
    d = Vector((math.cos(a), math.sin(a), 0))
    b = Vector(base)
    tip = b + d * bend + Vector((0, 0, h))
    wire([b, b + Vector((0, 0, h * .5)), b + d * bend * .5 + Vector((0, 0, h * .85)), tip], r, mat)
    if leaves:
        for s in (-1, 1):
            n = Vector((-d.y, d.x, 0)) * s
            o = sphere(.085, tip + n * .075 + Vector((0, 0, .02)), mat, (1, .55, .28))
            o.rotation_euler = (0, 0, math.atan2(n.y, n.x))
    return tip


def living():
    """Violet crystals of metal, green shoots between them."""
    for i, (x, y, h, r, t, a) in enumerate(((0, .10, .98, .17, .05, 0), (-.28, .0, .72, .14, .42, 3.2), (.30, .02, .78, .14, .38, 0),
                                            (-.12, -.26, .52, .12, .5, 4.2), (.20, -.28, .46, .11, .55, 5.2), (-.38, .24, .46, .10, .6, 2.7), (.34, .28, .50, .10, .55, .6))):
        crystal((x, y, .02), h, r, mut, t, a)
    for x, y, h, b, a in ((-.34, -.28, .44, .14, 3.9), (.42, -.18, .48, .14, 5.8), (.04, -.44, .34, .10, 4.9), (-.16, .02, .92, .12, 2.6), (.18, -.04, .86, .10, .3)):
        shoot((x, y, .04), h, b, a)
    for i in range(5):
        lump(90 + i, .17, (.36 * math.cos(i * 1.26 - 1.2), .30 * math.sin(i * 1.26 - 1.2), .05), mutmetal, (1, 1, .7))


def enzyme_knot():
    """A folded ribbon: what a protein looks like."""
    r = random.Random(21)
    def knot(seed, mat, rad, phase):
        pts = []
        for i in range(60):
            t = i / 60 * 2 * math.pi
            pts.append(Vector((math.sin(2 * t + phase) * .30 + math.sin(3 * t) * .22, math.cos(3 * t + phase) * .30 + math.sin(t) * .10,
                          .52 + .30 * math.sin(4 * t + phase) + .12 * math.cos(t))))
        wire(pts, rad, mat, True)
    knot(1, enzyme, .085, .3)
    knot(2, enzyme2, .060, 1.9)
    for p in ((.12, -.34, .62), (-.34, -.10, .34), (.36, .10, .48)):
        sphere(.10, p, mutmetal)


def paste_tub():
    """An open tub."""
    lathe([(0, 0), (.42, 0), (.48, .05), (.55, .50), (.58, .52), (.58, .58), (.50, .58), (.47, .40)], (0, 0, 0), green)
    ring(.53, .03, (0, 0, .42), steel)
    cyl(.49, .04, (0, 0, .46), paste)
    for rad, z, r in ((.30, .50, .13), (.13, .60, .13)):
        ring(rad, r, (0, 0, z), paste)
    sphere(.12, (0, 0, .70), paste)
    box((.30, .02, .16), (0, -.535, .25), sprout, .01, (-.14, 0, 0))


def cortex():
    """A brain of folds, held by roots."""
    for side in (-1, 1):
        o = ico(6, .40, (side * .16, 0, .56), cortexm)
        seat = Vector((side * 5, 2, 1))
        for v in o.data.vertices:
            d = v.co.normalized()
            n = noise.noise(d * 1.7 + seat) + .35 * noise.noise(d * 3.4 + seat)
            v.co = d * (.335 + .075 * abs(math.sin(n * 10)) ** .5)
        o.scale = (.82, 1.05, .95)
        for p in o.data.polygons:
            p.use_smooth = True
    r = random.Random(4)
    for i in range(6):
        a = i * math.pi / 3 + .3
        d = Vector((math.cos(a), math.sin(a), 0))
        wire([d * .12 + Vector((0, 0, .05)), d * .48 + Vector((0, 0, .08)), d * .56 + Vector((0, 0, .38)), d * .44 + Vector((0, 0, .62))], .045, leaf)
        sphere(.055, d * .44 + Vector((0, 0, .62)), sprout)
    cyl(.34, .10, (0, 0, .05), green, vertices=8)
    lamp((0, -.8, .8), (.7, .2, 1), 3, "W")


# ---------------------------------------------------------------- Givre, then Nauvis and Aquilo

def raw_cryonite():
    """Crystals quenched: ice-blue blades out of a dark ore, white with rime."""
    for i, (x, y, s) in enumerate(((-.30, .10, .30), (.32, .12, .28), (.02, -.24, .30), (0, .12, .30))):
        lump(44 + i, s * 1.1, (x, y, s * .45), galena, (1, 1, .75))
    for x, y, h, r, t, a in ((0, .08, .98, .17, .06, 0), (-.27, .0, .74, .14, .48, 3.2), (.29, .02, .80, .14, .42, 0),
                             (-.14, -.24, .56, .12, .58, 4.2), (.20, -.26, .50, .12, .62, 5.3)):
        crystal((x, y, .10), h, r, ice, t, a)
    for i in range(9):
        a = i * .7
        lump(70 + i, .10 + .03 * (i % 3), (.44 * math.cos(a), .36 * math.sin(a) - .05, .10), rime, (1, 1, .6))


def lithium_seed():
    """A six-armed star of ice grown around a bead of lithium."""
    c = Vector((0, 0, .56))
    for i in range(6):
        a = i * math.pi / 3 + .2
        d = Vector((math.cos(a), .616 * math.sin(a), .788 * math.sin(a)))
        crystal(c + d * .10, .54, .10, ice, math.acos(max(-1, min(1, d.normalized().z))), math.atan2(d.y, d.x))
        for s in (-1, 1):
            b = a + s * .75
            e = Vector((math.cos(b), .616 * math.sin(b), .788 * math.sin(b)))
            p = c + d * .36
            crystal(p, .24, .055, ice, math.acos(max(-1, min(1, e.normalized().z))), math.atan2(e.y, e.x))
    sphere(.19, c, lith)


def frost_core():
    """A block of ice in a radiator: fins all round, a cold heart."""
    cyl(.27, .74, (0, 0, .52), ice, vertices=6)
    for i in range(6):
        a = i * math.pi / 3
        d = Vector((math.cos(a), math.sin(a), 0))
        between(d * .41 + Vector((0, 0, .1)), d * .41 + Vector((0, 0, .94)), .035, ironblue)
    for z in (.26, .39, .52, .65, .78):
        ring(.41, .024, (0, 0, z), frost)
    for z in (.10, .94):
        cyl(.47, .11, (0, 0, z), ironblue, vertices=6, bevel=.03)
    cyl(.19, .07, (0, 0, 1.02), chill, vertices=6, bevel=.02)
    ring(.44, .03, (0, 0, .985), frost)
    lamp((0, -.8, .6), (.25, .7, 1), 4, "W")


def methane(heart, corner, at, s):
    c = Vector(at)
    sphere(.29 * s, c, heart)
    for q in ((0, .1, .52), (-.48, .1, -.2), (.48, .1, -.2), (.02, -.44, -.28)):
        p = c + Vector(q) * s
        between(c, p, .05 * s, bond)
        sphere(.18 * s, p, corner)


def cold_methane():
    methane(material("cm", (.03, .22, .62), 0, .2), material("cmh", (.45, .82, 1), 0, .2), (0, 0, 0), 1)
    for x, z, s in ((-.56, .42, .17), (.58, .36, .14), (-.20, -.60, .12)):
        for i in range(3):
            a = i * math.pi / 3 + .3
            d = Vector((math.cos(a), 0, math.sin(a))) * s
            between(Vector((x, -.2, z)) - d, Vector((x, -.2, z)) + d, .022, rime)


def methane_vapour():
    a, b = material("vm", (.62, .15, .01), 0, .2), material("vmh", (1, .62, .22), 0, .2)
    methane(a, b, (-.10, 0, -.20), .78)
    for x in (-.42, -.05, .32):
        wire([Vector((x + .07 * math.sin(k * 1.6), -.1, .36 + k * .07)) for k in range(7)], .030, b)


def cryonite_liquor():
    """Cryonite loosened in a ring of glycol."""
    a, b = material("lq", (.05, .50, .55), 0, .2), material("lqh", (.72, .97, .95), 0, .2)
    pts = [Vector((.56 * math.cos(u), .345 * math.sin(u), .441 * math.sin(u))) for u in (i * math.pi / 3 + .52 for i in range(6))]
    for i, p in enumerate(pts):
        between(p, pts[(i + 1) % 6], .045, bond)
        sphere(.19 if i % 2 else .145, p, a if i % 2 else b)
    ico(1, .25, (0, 0, 0), ice, .01)


def clear_cryonite():
    """What the refining gives: clear blue stone."""
    heap(4, clearice, .9)


# ---------------------------------------------------------------- buildings, 3x3

def base(body, trim, glow):
    chamfered(1.38, -1.40, 1.02, .34, 0, .17, steel2)
    chamfered(1.22, -1.24, .86, .30, .17, .26, body)
    for sx in (-1, 1):
        for sy in (-1.10, .72):
            cyl(.07, .05, (sx * 1.10, sy, .20), trim, vertices=6)
    box((.44, .05, .08), (0, -1.40, .09), glow, .01)
    for sx in (-1, 1):  # the Duo stripes, lit at work like on every machine
        for i, mat in enumerate(duo):
            box((.19, .05, .07), (sx * (.42 + .25 * i), -1.40, .09), mat, .01)


def mould(x, y, z, fill):
    for s in (-1, 1):
        box((.09, .22, .15), (x + s * .33, y, z + .075), clay, .02)
        box((.75, .08, .16), (x, y + s * .15, z + .08), clay, .02)
    box((.58, .24, .10), (x, y, z + .05), fill, .01)


def crucible():
    """Gold runs out of the pot, down the channel, into two moulds."""
    base(darkbody, bronze, ember)
    octagon(.66, .26, .44, clay, .04, -.08, .90)
    ring(.58, .045, (0, -.08, .44), ember)
    lathe([(0, .44), (.25, .44), (.39, .52), (.49, .78), (.49, .93), (.54, .96), (.54, 1.01), (.44, 1.01), (.43, .90)], (0, -.06, 0), darkbody)
    ring(.50, .042, (0, -.06, .78), bronze)
    cyl(.435, .05, (0, -.06, .91), simmer)
    for s in (-1, 1):
        box((.12, .30, .70), (s * .68, -.06, .61), bronze, .03)
        cyl(.10, .20, (s * .60, -.06, .80), steel, (0, math.pi / 2, 0))
    for s in (-1, 1):  # the lip, and the stream that falls from it
        box((.05, .20, .10), (s * .10, -.62, .95), darkbody, .01)
    box((.24, .20, .04), (0, -.62, .91), darkbody, .01)
    box((.15, .30, .03), (0, -.60, .945), pour, .01)["lit_only"] = True
    between((0, -.73, .94), (0, -.75, .47), .055, fall, .04)["lit_only"] = True
    box((.26, .42, .10), (0, -.80, .38), clay, .02)
    box((.15, .40, .04), (0, -.80, .43), pour, .01)
    for s in (-1, 1):
        box((.30, .15, .10), (s * .16, -.98, .36), clay, .02)
        box((.26, .08, .04), (s * .16, -.98, .41), pour, .01)
        mould(s * .62, -.98, .26, simmer)
    for s in (-1, 1):
        cyl(.13, .74, (s * .98, .37, .60), clay, r2=.10)
        ring(.11, .03, (s * .98, .37, .96), bronze)
        cyl(.075, .02, (s * .98, .37, .97), ember)
    lamp((0, -.95, 1.0), (1, .36, .06), 14, "W")
    lamp((0, .0, 1.5), (1, .36, .06), 6, "W")


CELLS = [(-.96, .36), (-.96, -.22), (-.72, -.80), (.72, -.80), (.96, -.22), (.96, .36)]
EMPTIES = (2, 5)
TOP = Vector((0, -.04, 1.18))


def coil():
    """A coil over a rack of cells, full and empty."""
    base(ionbody, silver, plasma)
    octagon(.50, .26, .44, steel2, .04, -.04, .92)
    between((0, -.04, .44), (0, -.04, 1.16), .15, galena)
    wire([Vector((.24 * math.cos(a), -.04 + .24 * math.sin(a), .50 + .56 * i / 112)) for i in range(113) for a in (i * 2 * math.pi / 14,)], .030, copper)
    ring(.30, .07, (0, -.04, 1.12), silver)
    sphere(.17, TOP, plasma)
    for i, (x, y) in enumerate(CELLS):
        cell(i not in EMPTIES, (x, y, .26), .62)
    lamp((0, -.7, 1.3), (.2, .65, 1), 10, "W")


def coil_arcs(step):
    """Two or three arcs leap from the coil to the cells, never twice the same."""
    for o in models():
        if o.get("arc"):
            bpy.data.objects.remove(o)
    r = random.Random(100 + step)
    for target in r.sample(range(6), 2 + step % 2):
        b = Vector((*CELLS[target], .90))
        points = []
        for i in range(9):
            t = i / 8
            loose = math.sin(math.pi * t)
            points.append(TOP.lerp(b, t) + Vector((r.uniform(-.11, .11), r.uniform(-.09, .09), r.uniform(-.10, .06))) * loose)
        o = wire(points, r.uniform(.012, .022), arc)
        o["arc"] = o["lit_only"] = True


SAPS = [(-1.02, -.86, sprout), (1.02, -.86, enzyme)]


def vat():
    """A culture of living mutanium under glass, fed by two saps."""
    base(mutabody, mutmetal, sprout)
    before = set(models())
    lathe([(.84, .26), (.90, .32), (.90, .44), (.82, .48)], (0, -.08, 0), mutmetal)
    cyl(.80, .06, (0, -.08, .44), brew)
    lathe([(.78, .46), (.80, .70), (.72, .95), (.50, 1.14), (.22, 1.23), (0, 1.25)], (0, -.08, 0), pane)
    centre = Vector((0, -.08, 0))
    for s in range(4):
        a = s * math.pi / 2 + .78
        d = Vector((math.cos(a), math.sin(a), 0))
        wire([centre + d * r + Vector((0, 0, z)) for r, z in ((.84, .44), (.86, .76), (.68, 1.06), (.14, 1.27))], .032, mutmetal)
    sphere(.11, (0, -.08, 1.27), mutmetal)
    for x, y, h, r, t, a in ((0, .0, .66, .15, .05, 0), (-.28, -.06, .48, .12, .35, 3.2), (.29, -.04, .52, .12, .32, 0), (-.10, -.42, .36, .10, .4, 4.3), (.22, -.40, .32, .09, .45, 5.4)):
        crystal((x, y, .46), h, r, glowmut, t, a)
    for x, y, h, b, a in ((-.46, -.38, .34, .08, 3.9), (.50, -.28, .38, .08, 5.8), (.05, -.58, .26, .08, 4.9), (-.14, .04, .60, .1, 2.6)):
        shoot((x, y, .46), h, b, a, .026)
    place([o for o in models() if o not in before], (0, -.10, 0), 0)
    for x, y, sap in SAPS:
        s = 1 if x > 0 else -1
        cyl(.15, .44, (x, y, .46), pane)
        cyl(.12, .36, (x, y, .44), sap)
        cyl(.17, .07, (x, y, .70), mutmetal)
        wire([Vector((x, y, .72)), Vector((x, -.80, .90)), Vector((s * .98, -.52, .80)), Vector((s * .82, -.44, .48))], .045, green)
    lamp((0, -.7, 1.2), (.6, .3, 1), 7, "W")


def vat_bubbles(step):
    """Bubbles rise in the two saps and in the vat; each comes back where it started."""
    for o in models():
        if o.get("bubble"):
            bpy.data.objects.remove(o)
    r = random.Random(7)
    spots = [(x + r.uniform(-.08, .08), y - .11, .30, .30) for x, y, _ in SAPS for _ in range(3)]
    spots += [(r.uniform(-.5, .5), -.18 + r.uniform(-.55, .1), .50, .42) for _ in range(9)]
    for x, y, z, h in spots:
        t = (step / FRAMES + r.random()) % 1
        o = sphere(r.uniform(.022, .045) * math.sin(math.pi * min(1, t * 1.15 + .08)) + .004, (x, y, z + h * t), bubble)
        o["bubble"] = o["lit_only"] = True


BATH = Vector((0, -.05, .64))


def cryo_forge():
    """A bath of cold methane between four blocks of ice; the metal is plunged in it.
    Cold comes in at the back, vapour leaves at the front (the game draws the sockets)."""
    base(givrebody, frost, chill)
    octagon(.78, .26, .50, ironblue, .05, -.05, .95)
    lathe([(.66, .44), (.72, .50), (.72, .72), (.66, .76), (.58, .74), (.57, .60)], (0, -.05, 0), ironblue)
    cyl(.58, .05, BATH, chill)
    ring(.72, .035, (0, -.05, .60), frost)
    for x, y, h, r, t, a in ((0, .10, .57, .13, .04, 0), (-.26, .0, .41, .11, .40, 3.2), (.27, .02, .45, .11, .36, 0), (-.06, -.28, .31, .09, .42, 4.6)):
        crystal((x, y, .56), h, r, ice, t, a)
    for sx in (-1, 1):
        for y, h in ((.56, .50), (-.78, .40)):
            box((.36, .36, h), (sx * .96, y, .26 + h / 2), iceblock, .05)
            box((.40, .40, .07), (sx * .96, y, .29), ironblue, .02)
            for k in range(3):
                lump(int(50 + k + 9 * sx + y * 20), .09, (sx * .96 + .10 * (k - 1), y - .05 * k, .26 + h), rime, (1, 1, .5))
        wire([Vector((sx * .96, y, z)) for y, z in ((-.56, .36), (-.20, .48), (.10, .48), (.36, .36))], .055, frost)
        wire([Vector((sx * x, y, z)) for x, y, z in ((.96, -.10, .48), (.84, -.08, .56), (.70, -.06, .58))], .050, ironblue)
    between((0, -.70, .34), (0, -1.24, .30), .15, ironblue)
    for y in (-.88, -1.02):
        ring(.16, .028, (0, y, .32), amber, (math.pi / 2, 0, 0))
    lamp((0, -.5, 1.3), (.2, .65, 1), 10, "W")


def forge_bubbles(step):
    """Methane boils round the metal; each bubble comes back where it started."""
    for o in models():
        if o.get("bubble"):
            bpy.data.objects.remove(o)
    r = random.Random(11)
    for _ in range(15):
        a, d = r.uniform(0, 2 * math.pi), .52 * math.sqrt(r.uniform(.12, 1))
        t = (step / FRAMES + r.random()) % 1
        o = sphere(r.uniform(.022, .046) * math.sin(math.pi * t) + .003, BATH + Vector((d * math.cos(a), d * math.sin(a), .02 + .05 * t)), drop)
        o["bubble"] = o["lit_only"] = True


# The braziers. Heat leaves in the middle of the four sides: the tubes of a heat
# pipe (families/heat_pipe.py: same height, radius and distance) climb over the edge of the plate.
SIDES = [Vector((0, 1, 0)), Vector((1, 0, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0))]  # the game's order
RUN = [((.84, .33), (1.00, .30), (1.12, .085), (1.5, .085))] + [((1.0, .33), (1.22, .33), (1.40, .20), (1.46, .085), (1.5, .085))] * 3


def tubes(side, points):
    d = SIDES[side]
    n = Vector((-d.y, d.x, 0))
    for s in (-1, 1):
        o = wire([d * r + n * .068 * s + Vector((0, 0, z)) for r, z in points], .066, hot)
        o.data.splines[0].order_u = 2
        o["hot"] = True


def outlet(side, foot):
    """On the plate: the tubes from the foot of the bowl to the edge, and their clamp."""
    d = SIDES[side]
    tubes(side, ((foot, .33), *RUN[side][:3 if side else 2]))
    at = RUN[side][0][0] + .08
    box((.08, .32, .17), d * at + Vector((0, 0, .34)), ironblue, .02, (0, 0, math.atan2(d.y, d.x)))


BOWL = Vector((0, -.16, 0))


def brazier():
    """The bowl, on its foot."""
    base(givrebody, bronze, amber)
    for side, foot in enumerate((.50, .66, .80, .66)):
        outlet(side, foot)
    octagon(.66, .26, .42, ironblue, .04, -.16, .95)
    lathe([(.30, .40), (.52, .46), (.74, .62), (.78, .72), (.72, .74), (.64, .66), (.40, .56), (0, .54)], BOWL, grate)
    ring(.76, .035, BOWL + Vector((0, 0, .71)), hot)["hot"] = True


def methane_brazier():
    """Blocks of frozen methane that burn."""
    brazier()
    for i, (x, y, z, s) in enumerate(((-.26, -.06, .68, .22), (.24, -.04, .68, .21), (0, -.38, .68, .20), (0, -.10, .84, .20))):
        lump(10 + i, s, (x, y, z), iceblock)
    lamp((0, -.3, 1.2), (1, .45, .1), 14, "W")


def gas_brazier():
    """A crown of burners, fed from the ports on the corners."""
    brazier()
    cyl(.13, .10, BOWL + Vector((0, 0, .60)), bronze)
    ring(.50, .055, BOWL + Vector((0, 0, .64)), bronze)
    for x, y in ((-1, -1), (1, -1), (-1, .74)):
        box((.34, .34, .20), (x, y, .34), ironblue, .04)
        ring(.09, .025, (x, y, .45), bronze)
    for line in (((-1, -1, .33), (-.60, -1, .33), (-.34, -1, .54), (.34, -1, .54), (.60, -1, .33), (1, -1, .33)),
                 ((-1, -1, .33), (-1, -.58, .33), (-1, -.34, .54), (-1, .30, .54), (-1, .50, .33), (-1, .74, .33)),
                 ((-.94, -.94, .36), (-.70, -.74, .40), (-.50, -.58, .50))):
        wire([Vector(q) for q in line], .055, bronze)
    lamp((0, -.3, 1.2), (1, .45, .1), 14, "W")


def burn(fires):
    """Flames that dance and come back where they started: (x, y, z, height, radius, gas)."""
    def step_of(step):
        for o in models():
            if o.get("fire"):
                bpy.data.objects.remove(o)
        before = set(models())
        for i, (x, y, z, h, r, gas) in enumerate(fires):
            a = 2 * math.pi * step / FRAMES
            tall = 1 + .13 * math.sin(a * (1 + i % 3) + i * 1.9) + .07 * math.sin(a * 4 + i * 2.7)
            flame(x, y, z, h * tall, r * (1.05 - .10 * (tall - 1)), gas, .12 * math.sin(a * (1 + i % 2) + i * 2.3))
        for o in models():
            if o not in before:
                o["fire"] = o["lit_only"] = True
    return step_of


CROWN = [(.50 * math.cos(a), -.16 + .50 * math.sin(a), .66, .30, .095, True) for a in (i * 2 * math.pi / 9 - math.pi / 2 for i in range(9))]
CROWN.append((0, -.16, .64, .50, .15, True))
LOGS = [(-.30, .02, .76, .44, .12, False), (.30, .02, .76, .42, .12, False), (0, .04, .76, .58, .16, False), (-.14, -.34, .76, .36, .10, False), (.18, -.32, .76, .38, .10, False)]


BUILDINGS = {"ash-crucible": (crucible, None), "ion-coil": (coil, coil_arcs), "mutation-vat": (vat, vat_bubbles),
             "cryo-forge": (cryo_forge, forge_bubbles), "methane-brazier": (methane_brazier, burn(LOGS)), "gas-brazier": (gas_brazier, burn(CROWN))}


def heat(name):
    """The hot parts of a brazier, then the tubes up to the next heat pipes, which
    the game draws under it."""
    for o in models():
        o.is_holdout = o.type != "LIGHT" and not o.get("hot")
    shot(name + "-heat", 6, 6, ["SH"])
    for o in models():
        bpy.data.objects.remove(o)
    for side in range(4):
        tubes(side, RUN[side])
    shot(name + "-on", 6, 6, ["S", "SH"])


def building(name):
    draw, step_of = BUILDINGS[name]
    clear()
    draw()
    fit(name, 1.5, 1.5, -1.5)
    shot(name, 6, 6, ["S", "shadow"])
    for step in range(FRAMES):
        if step_of:
            step_of(step)
        for socket, value in clock:
            socket.default_value = value(step / FRAMES)
        shot(f"{name}-{step:02d}", 6, 6, ["W"], samples=24, px=96)
    shot("icon-" + name, 3.2, 3.2, ["SW"], (0, -.05), 45, 128)
    if name.endswith("brazier"):
        for o in models():
            if o.get("fire"):
                bpy.data.objects.remove(o)
        heat(name)


# ---------------------------------------------------------------- research pictures

def gold_refining():
    made(raw_gold, (-.52, .36, 0), 0, .95)
    made(lava_flux, (.52, .36, 0), 0, .92)
    lustre = material("gold-bar", (1, .62, .12), 1, .22)
    ingot((-.20, -.50, 0), .16, lustre, 1.05)
    ingot((.44, -.66, 0), .16, lustre, 1.05)
    ingot((.13, -.57, .23), .16, lustre, 1.05)


def silver_refining():
    """Anodes and electrodes hang in the bath; clean silver in front."""
    bath = material("bath", (.20, .42, .62), 0, .1, (.05, .30, .60), .18, "W", transmission=.5)
    for s in (-1, 1):
        box((.09, .92, .62), (s * .98, .30, .31), steel2, .03)
    box((1.96, .09, .62), (0, .74, .31), steel2, .03)
    box((1.96, .05, .62), (0, -.15, .31), pane, .02)
    box((1.96, .92, .10), (0, .30, .05), steel2, .03)
    box((1.84, .82, .40), (0, .30, .28), bath, .01)
    for x in (-.55, .05):
        box((.10, .60, .78), (x, .30, .62), dull, .03)
        for s in (-1, 1):
            box((.12, .16, .16), (x, .30 + s * .36, .96), dull, .03)
    for x in (-.25, .35, .68):
        between((x, .10, .26), (x, .10, 1.08), .085, holmium)
        for z in (.72, .98):
            between((x, .10, z - .03), (x, .10, z + .03), .10, silver)
        sphere(.07, (x, .10, 1.11), copper)
    lustre = material("silver-bar", (.86, .89, .95), 1, .2)
    ingot((-.34, -.62, 0), .16, lustre, 1.05)
    ingot((.32, -.78, 0), .16, lustre, 1.05)
    ingot((.0, -.70, .23), .16, lustre, 1.05)


def mutanium_refining():
    made(living, (-.42, .36, 0), 0, 1.05)
    made(enzyme_knot, (.58, .30, 0), .3, .85)
    made(paste_tub, (.48, -.62, 0), 0, .72)
    lustre = material("mutanium-metal", (.52, .20, .92), .75, .28)
    ingot((-.46, -.58, 0), .16, lustre, 1.05)
    ingot((-.40, -.57, .23), .05, lustre, .95)


def cryonite_refining():
    made(raw_cryonite, (-.50, .36, 0), 0, 1.0)
    made(lithium_seed, (.56, .30, 0), 0, .92)
    made(clear_cryonite, (.10, -.66, 0), .3, .72)


# name of the picture: (model, tiles seen, point looked at); research pictures at twice the size
ICONS = {
    "cendre": {"hot-gold": (hot_gold, 1.72, (0, -.28)), "raw-gold": (raw_gold, 1.72, (0, -.28)), "lava-flux": (lava_flux, 1.62, (0, -.24)),
               "gold-solution": (solution, 1.75, (0, 0)), "ember-core": (ember_core, 1.55, (0, -.28))},
    "ion": {"raw-silver": (raw_silver, 1.72, (0, -.28)), "ion-cell": (lambda: cell(True), 1.35, (0, -.34)), "empty-ion-cell": (lambda: cell(False), 1.35, (0, -.34)),
            "holmium-electrode": (electrode, 1.75, (0, -.24)), "silver-anode": (anode, 2.3, (0, -.30)), "silver-core": (silver_core, 1.50, (0, -.33))},
    "muta": {"living-mutanium": (living, 1.75, (0, -.28)), "mutant-enzyme": (enzyme_knot, 1.55, (0, -.32)), "mutanium-paste": (paste_tub, 1.50, (0, -.18)),
             "mutant-cortex": (cortex, 1.50, (0, -.28))},
    "givre": {"raw-cryonite": (raw_cryonite, 1.72, (0, -.28)), "lithium-seed": (lithium_seed, 1.50, (0, -.33)), "frost-core": (frost_core, 1.50, (0, -.33)),
              "cold-methane": (cold_methane, 1.75, (0, 0)), "methane-vapour": (methane_vapour, 1.75, (0, 0)), "cryonite-liquor": (cryonite_liquor, 1.60, (0, 0))},
}
RESEARCH = {"cendre": ("gold-refining", gold_refining), "ion": ("silver-refining", silver_refining), "muta": ("mutanium-refining", mutanium_refining),
            "givre": ("cryonite-refining", cryonite_refining)}
OF_MOON = {"cendre:building": "ash-crucible", "ion:building": "ion-coil", "muta:building": "mutation-vat", "givre:building": "cryo-forge",
           "givre:solid": "methane-brazier", "givre:gas": "gas-brazier"}

for job in sorted(ONLY):  # cendre:icon, ion:building...
    moon, _, part = job.partition(":")
    if part == "icon":
        for name, (draw, size, at) in ICONS[moon].items():
            clear()
            draw()
            shot("icon-" + name, size, size, ["SW"], at, 52, 96, 192)
        name, draw = RESEARCH[moon]
        clear()
        draw()
        shot("icon-" + name, 2.9, 2.9, ["SW"], (0, -.20), 52, 128)
    else:
        building(OF_MOON[job])
print("MOONS done", sorted(ONLY))
