"""What stands on Ion: craters of glass that the lightning prefers, trees of glass
where it struck, arches whose arc never stops, balls of lightning, charged
fulgurites and the deposits; its pipe of plasma. Run inside Blender by
tools/moon-scenery.py; its coil, its dynamo and the icons of its items are in
moons.py. Mood chosen by the owner (2027-01-01): "sky that strikes".

Studio and shapes: moon_kit.py. Group E is what glows by itself, always. The arcs
are drawn anew in each picture, never twice the same: no loop shows.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from moon_kit import *  # noqa: E402,F403
import moon_pipe  # noqa: E402

AZURE, WHITE = (.10, .48, 1), (.55, .80, 1)
FRAMES = 2 if os.environ.get("LUMEN_FEW") else 16
scene.render.use_persistent_data = True

sandy = material("sandy", (.062, .085, .195), .1, .85, bump=.9, scale=34)
slate = material("slate", (.060, .066, .105), .2, .62, bump=.55, scale=7)
slate2 = material("slate2", (.095, .105, .155), .2, .66, bump=.55, scale=9)
horn = material("horn", (.15, .17, .25), .2, .60, bump=.55, scale=8)
charged = crust("charged", (.060, .066, .105), AZURE, 3.0, .05, 3.2, .6, "E", .50)
mirror = crust("mirror", (.008, .020, .060), (.05, .27, 1), 2.6, .030, 3.0, .05, "E")
bark = crust("bark", (.040, .052, .105), (.05, .30, 1), 4.2, .055, 1.5, .34, "E")
fulgur = material("fulgur", (.30, .48, .78), 0, .14, AZURE, .30, "E", transmission=.5, bump=.15, scale=9)
shard = crystal_material("shard", (.14, .52, 1), "E", .10, .85, .7)
tip = material("tip", (.5, .7, 1), 0, .2, AZURE, 6, "E")
arc = material("arc", (.7, .9, 1), 0, .4, WHITE, 11, "E")
ball = material("ball", (.6, .85, 1), 0, .3, (.25, .62, 1), 3.2, "E")
halo = beam_material("halo", AZURE, "E", 1.0)


def bolt(a, b, r_, loose, width=.016, forks=1, steps=9):
    """A broken line of light from a to b, with a fork or two that lead nowhere."""
    a, b = Vector(a), Vector(b)
    points = []
    for i in range(steps):
        t = i / (steps - 1)
        k = math.sin(math.pi * t) * loose
        points.append(a.lerp(b, t) + Vector((r_.uniform(-k, k), r_.uniform(-k, k), r_.uniform(-k, k))))
    for p, q in zip(points, points[1:]):
        between(p, q, width, arc, vertices=8)["lit_only"] = True
    for _ in range(forks):
        p = points[r_.randrange(2, steps - 2)]
        for _ in range(r_.randrange(2, 4)):
            q = p + Vector((r_.uniform(-.16, .16), r_.uniform(-.14, .14), r_.uniform(-.14, .10)))
            between(p, q, width * .55, arc, vertices=6)["lit_only"] = True
            p = q


def still(thing, v, w, h, arcs, frames=FRAMES, samples=40):
    """A thing whose light alone moves: one body, one shadow, `frames` pictures of light; arcs(step) draws them."""
    shot(f"{thing}-{v + 1}", w, h, ["S", "shadow"], samples=72)
    kept = set(models())
    for f in range(frames):
        arcs(f)
        shot(f"{thing}-{v + 1}-{f:02d}", w, h, ["E"], samples=samples)
        for o in models():
            if o not in kept:
                bpy.data.objects.remove(o)
        GROUPS[:] = [g for g in GROUPS if g[1] is not None]


# ---------------------------------------------------------------- scenery

def needle(at, k, a, lean=.10):
    """A tube of melted sand on end, thick at the foot, that ends in a point."""
    at = Vector(at)
    up = Vector((lean * math.cos(a), lean * math.sin(a), 1))
    between(at, at + up * k * .55, .17 * (.5 + .5 * k), fulgur, .10 * (.5 + .5 * k), 9)
    between(at + up * k * .54, at + up * k, .10 * (.5 + .5 * k), fulgur, .012, 9)


def craters():
    """A bowl melted by a thousand bolts: a cracked mirror, needles where they land, splinters thrown outwards all around."""
    for v, q in enumerate((2.0, 1.85, 2.1)):
        clear()
        r = random.Random(300 + v)
        o = lathe([(1.62 * q, -.10), (1.40 * q, .0), (1.20 * q, .12 * q), (1.06 * q, .20 * q), (.97 * q, .17 * q), (.90 * q, .02), (.80 * q, -.16 * q), (.60 * q, -.24 * q), (0, -.26 * q)], (0, 0, 0), sandy, 200)
        for p in o.data.vertices:
            far = p.co.xy.length / q
            a = math.atan2(p.co.y, p.co.x)
            p.co.xy *= 1 + .055 * math.sin(3 * a + v) + .035 * math.sin(7 * a + 2 * v)
            p.co.z += (.075 * q * noise.fractal(p.co * 1.3 + Vector((v * 9, 0, 0)), 1, 2, 5) + .030 * noise.fractal(p.co * 5, 1, 2, 4)) * (far > .7)
        cyl(.86 * q, .03, (0, 0, -.15 * q), mirror, vertices=90, bevel=0)
        for i, (k, d, a) in enumerate(((1.42, 0, 0), (.95, .24, 2.3), (.72, .30, 4.2), (.55, .36, 5.5), (.42, .48, 1.0), (.34, .56, 3.4))):
            needle((d * math.cos(a), d * math.sin(a), -.16 * q), k, a, .05 if not i else .16)
        sphere(.055, (.07, .0, -.16 * q + 1.44), tip)
        lamp((0, -.35, .55), AZURE, 15, "E", .2)
        for i in range(74):  # splinters
            a = i * 2.39996
            e = r.uniform(.96, 1.26) * q
            c, s, tall = math.cos(a), math.sin(a), r.uniform(.14, .40) * (1.6 if i % 5 == 0 else 1)
            foot = Vector((e * c, e * s, .10 * q * max(0, 1.3 - abs(e / q - 1.06) * 4)))
            between(foot, foot + Vector((.20 * c, .16 * s, tall)), r.uniform(.045, .095), shard, .006, 6)
        for i in range(26):
            a, e = r.uniform(0, 6.28), r.uniform(1.12, 1.48) * q
            lump(r.randrange(999), r.uniform(.05, .15), (e * math.cos(a), e * math.sin(a), .03), slate if i % 3 else slate2)
        fit(f"crater {v + 1}", 3.3, 3.3, -3.3)
        shot(f"crater-{v + 1}", 8, 8, ["S", "E", "shadow"], samples=96)


def gnarled(line, r_, mat, taper, rough):
    """A branch or a root: a tapered tube, knotted so that it is never a pipe."""
    o = wire(line, r_, mat, taper=taper)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    for p in o.data.vertices:
        q = p.co.copy()
        p.co += Vector((noise.fractal(q * 7, 1, 2, 3), noise.fractal(q * 7 + Vector((9, 0, 0)), 1, 2, 3), noise.fractal(q * 7 + Vector((0, 9, 0)), 1, 2, 3))) * r_ * rough
    return o


def tree(x, y, s, seed):
    """Sand that climbed the bolt and set: a burnt trunk whose cracks still glow,
    twigs of clear glass. Returns the ends of its branches."""
    r = random.Random(seed)
    ends = []

    def grow(p, d, length, thick, n):
        line = [p]
        for _ in range(3):  # the path of a bolt: each branch is broken twice
            d = (d + Vector((r.uniform(-.38, .38), r.uniform(-.26, .26), r.uniform(-.06, .16)))).normalized()
            line.append(line[-1] + d * length / 3)
        gnarled(line, thick, bark if n else fulgur, .38 if n else .80, .5 if n else .12)
        p = line[-1]
        if n == 0:
            sphere(thick * .42, p, tip)
            ends.append(p)
            return
        start, count = r.uniform(0, 6.28), 3 if n != 2 else 2
        for i in range(count):
            a = start + i * 6.28 / count + r.uniform(-.5, .5)
            grow(p if i or n == 3 else line[2], (d * .95 + Vector((math.cos(a) * 1.05, math.sin(a) * .6, r.uniform(.0, .45)))).normalized(),
                 length * r.uniform(.58, .84), thick * (.60 if n > 1 else .50), n - 1)
    grow(Vector((x, y, -.06)), Vector((r.uniform(-.15, .15), r.uniform(-.1, .1), 1)).normalized(), .60 * s, .140 * s, 3)
    for i in range(7):  # roots that ran through the sand
        a, far, bend = i * .90 + r.uniform(-.3, .3), r.uniform(.34, .78) * s, r.uniform(-.5, .5)
        gnarled([(x, y, .16 * s), (x + .24 * far * math.cos(a), y + .22 * far * math.sin(a), .07 * s),
                 (x + .6 * far * math.cos(a + bend * .5), y + .52 * far * math.sin(a + bend * .5), .02), (x + far * math.cos(a + bend), y + .85 * far * math.sin(a + bend), -.05)],
                r.uniform(.05, .085) * s, bark, .75, .6)
    for i in range(9):
        a, e = r.uniform(0, 6.28), r.uniform(.25, .65) * s
        lump(r.randrange(999), r.uniform(.04, .11), (x + e * math.cos(a), y + e * math.sin(a), .02), slate2)
    lamp((x, y - .35 * s, .7 * s), AZURE, 4 * s, "E", .3)
    return sorted(ends, key=lambda p: -p.z)


TREES = [[(0, -.45, 1.36, 21)], [(-.60, -.35, 1.18, 8), (.85, -.60, .84, 14)], [(.20, -.45, 1.26, 33), (-1.0, -.70, .66, 5)]]


def trees():
    for v, group in enumerate(TREES):
        clear()
        ends = [p for x, y, s, seed in group for p in tree(x, y, s, seed)]
        fit(f"tree {v + 1}", 1.7, 2.0, -1.5)

        def arcs(f):
            r = random.Random(500 + 40 * v + f)
            if f % 8 in (0, 1, 2, 5):  # it crackles, then rests
                a, b = r.sample(ends[:10], 2)
                bolt(a, b, r, .10, .013)
            if f % 8 == 1:
                a = r.choice(ends)
                bolt(a, (a.x + r.uniform(-.3, .3), a.y - .2, .02), r, .14, .013, 2)
        still("tree", v, 5, 5, arcs)


def knobbly_horn(line, r_):
    """Rock that the arc pulled up: thick and rough at the foot, a point at the top."""
    o = wire(line, r_, horn, taper=.84)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    for p in o.data.vertices:
        p.co += Vector((1, .6, .5)) * .11 * r_ / .27 * noise.fractal(p.co * 3.2, 1, 2, 4)
    return o


HORNS = [(1.20, 1.0, .86), (1.0, .84, .70)]


def arches():
    """Two horns that lean to each other, and the arc between them that never stops."""
    for v, (half, s, gap) in enumerate(HORNS):
        clear()
        r = random.Random(600 + v)
        tops = []
        for side in (-1, 1):
            line = [(side * half * 1.02, -.30, -.10), (side * half * 1.08, -.26, .50 * s), (side * half * .96, -.22, 1.05 * s), (side * half * .66, -.20, 1.50 * s), (side * gap / 2, -.20, 1.62 * s)]
            knobbly_horn(line, .27 * s)
            wire([(x, y - .13 * s * (1 - i * .16), z + .02) for i, (x, y, z) in enumerate(line)], .045 * s, fulgur, taper=.5)
            tops.append(Vector(line[-1]))
            sphere(.055 * s, tops[-1], tip)
            for i in range(9):
                a, e = r.uniform(0, 6.28), r.uniform(.14, .40)
                lump(r.randrange(999), r.uniform(.08, .19), (side * half + e * math.cos(a), -.30 + e * math.sin(a) * .8, .04), charged if i % 4 == 0 else slate2)
            for i in range(4):
                a = r.uniform(0, 6.28)
                foot = Vector((side * half + .36 * math.cos(a), -.34 + .28 * math.sin(a), .0))
                between(foot, foot + Vector((.10 * math.cos(a), .08 * math.sin(a), r.uniform(.2, .45))), .06, shard, .005, 6)
        lamp((0, -.5, 1.5 * s), (.25, .60, 1), 12, "E", .2)
        fit(f"arch {v + 1}", 1.7, 1.6, -1.2)

        def arcs(f):
            q = random.Random(700 + 40 * v + f)
            bolt(tops[0], tops[1], q, .11, .020, 2)
            bolt(tops[0], tops[1], q, .18, .011, 1)
            if f % 5 == 3:  # one that falls to the ground
                bolt(q.choice(tops), (q.uniform(-.5, .5), -.45, 0), q, .16, .014, 2)
        still("arch", v, 5, 5, arcs)


def orbs():
    """A ball of lightning that hovers over its nest of glass, tied to it by threads."""
    for v, (s, count) in enumerate(((1.0, 9), (.82, 7))):
        clear()
        r = random.Random(800 + v)
        knobbly(lathe([(.92 * s, -.05), (.74 * s, .08), (.60 * s, .12), (.46 * s, .02), (0, -.04)], (0, -.10, 0), sandy, 60), .05, 2.5, v)
        cyl(.50 * s, .03, (0, -.10, .02), mirror, vertices=60, bevel=0)
        feet = []
        for i in range(count):
            a = i * 6.283 / count + r.uniform(-.15, .15)
            foot = Vector((.66 * s * math.cos(a), -.10 + .56 * s * math.sin(a), .03))
            end = foot + Vector((-.16 * s * math.cos(a), -.14 * s * math.sin(a), r.uniform(.34, .62) * s))
            between(foot, end, .085 * s, fulgur if i % 3 else slate2, .012, 7)
            feet.append(end)
        for i in range(8):
            a = r.uniform(0, 6.28)
            lump(r.randrange(999), r.uniform(.05, .12), (.92 * s * math.cos(a), -.10 + .76 * s * math.sin(a), .02), slate2)
        fit(f"orb {v + 1}", 1.1, 1.2, -1.1)

        def arcs(f):
            q = random.Random(900 + 40 * v + f)
            turn = 2 * math.pi * f / FRAMES
            at = Vector((.03 * math.sin(turn), -.10, (1.02 + .05 * math.cos(turn)) * s))
            sphere((.21 + .012 * math.sin(3 * turn)) * s, at, ball, (1, .72, .72))["lit_only"] = True
            sphere((.37 + .02 * math.cos(2 * turn)) * s, at, halo, (1, .72, .72))["lit_only"] = True
            lamp(at + Vector((0, -.35, 0)), AZURE, 11 * s, "E", .2)
            for end in q.sample(feet, 2 + f % 2):
                bolt(at, end, q, .09, .012, 0, 7)
        still("orb", v, 4, 4, arcs)


def rocks():
    """Slates that the lightning went through: tubes of glass stick out of them."""
    for v, blocks in enumerate(([(-.30, .10, .66), (.50, -.10, .48), (-.62, -.40, .30)], [(.05, .05, .76), (-.68, -.24, .36), (.66, -.36, .28)],
                                [(-.40, .16, .50), (.34, .12, .58), (.0, -.42, .38)])):
        clear()
        r = random.Random(310 + v)
        for i, (x, y, size) in enumerate(blocks):
            lump(r.randrange(999), size, (x, y, size * .42), charged if i < 2 else slate2, (1, 1, .85))
        for i in range(8):
            x, y, size = blocks[i % 3]
            a = r.uniform(math.pi, 2 * math.pi) if i % 2 else r.uniform(0, 6.28)
            p = Vector((x + size * .55 * math.cos(a), y + size * .45 * math.sin(a), size * .55))
            d = Vector((math.cos(a) * .6, math.sin(a) * .4, r.uniform(.5, 1))).normalized()
            between(p - d * .1, p + d * r.uniform(.18, .40), .075, fulgur, .025, 8)
        for _ in range(8):
            a = r.uniform(0, 6.28)
            lump(r.randrange(999), r.uniform(.05, .13), (1.02 * math.cos(a), .78 * math.sin(a), .03), slate)
        lamp((0, -.9, .9), AZURE, 3, "E", .3)
        fit(f"rock {v + 1}", 1.3, 1.5, -1.2)
        shot(f"rock-{v + 1}", 4, 3, ["S", "E", "shadow"], samples=96)
    for v in range(6):
        clear()
        r = random.Random(330 + v)
        for i in range(4 + v % 3):
            a, d = r.uniform(0, 6.28), r.uniform(0, .42)
            lump(r.randrange(999), r.uniform(.05, .14), (d * math.cos(a), d * math.sin(a), .04), (slate, slate2)[i % 2])
        shot(f"pebble-{v + 1}", 1.5, 1.5, ["S", "E", "shadow"])
    for v in range(6):  # splinters of glass
        clear()
        r = random.Random(350 + v)
        for i in range(3 + v % 3):
            a, d = r.uniform(0, 6.28), r.uniform(.02, .26)
            foot = Vector((d * math.cos(a), d * math.sin(a), 0))
            between(foot, foot + Vector((.14 * math.cos(a), .10 * math.sin(a), r.uniform(.16, .42))), r.uniform(.04, .075), shard, .006, 6)
        shot(f"splinter-{v + 1}", 1.5, 1.5, ["S", "E", "shadow"])


# ---------------------------------------------------------------- deposits

scrap = material("scrap", (.20, .23, .32), .9, .38, bump=.3, scale=10)
brass = material("brass", (.62, .34, .16), .95, .36, bump=.2, scale=12)
oreblue = crystal_material("oreblue", (.10, .55, 1), "E", .12, .60, .6)
silverore = material("silverore", (.80, .85, .95), 1, .24, bump=.35, scale=10)
galena = material("galena", (.085, .095, .145), .5, .5, bump=.5, scale=8)


def shapes_of(kind, r):
    """Lumps to scatter, a mesh each."""
    made = []
    for i in range(12):
        if kind == "debris":  # bent sheets, rings, rods, and the stone they lie in
            if i % 4 == 0:
                o = box((2.0, 1.3, .16), (0, 0, 0), scrap, .05)
                mod = o.modifiers.new("bend", "SIMPLE_DEFORM")
                mod.deform_method, mod.angle = "BEND", r.uniform(.6, 1.5)
                mod.deform_axis = "Y"
                for _ in range(2):
                    bpy.ops.object.mode_set(mode="EDIT")
                    bpy.ops.mesh.select_all(action="SELECT")
                    bpy.ops.mesh.subdivide(number_cuts=3)
                    bpy.ops.object.mode_set(mode="OBJECT")
            elif i % 4 == 1:
                o = ring(.8, .22, (0, 0, 0), brass)
            elif i % 4 == 2:
                o = cyl(.24, 2.2, (0, 0, 0), scrap, (1.57, 0, 0), 12, .05)
            else:
                o = stone(r, 1, (0, 0, 0), (1, 1, 1))
        elif kind == "crystal" and i < 8:
            o = cyl(.44, 1.5, (0, 0, 0), oreblue, vertices=6, bevel=0)
            top = cyl(.44, .8, (0, 0, 1.15), oreblue, vertices=6, bevel=0, r2=0)
            bpy.ops.object.select_all(action="DESELECT")
            for piece in (top, o):
                piece.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.join()
        else:
            o = stone(r, 1, (0, 0, 0), (1, 1, 1))
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.object.convert(target="MESH")
        o = bpy.context.object
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        mat = {"debris": (scrap, brass, scrap, slate2)[i % 4], "crystal": oreblue if i < 8 else slate, "silver": silverore if i < 7 else galena}[kind]
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.data.use_fake_user = True
        made.append(o.data)
        bpy.data.objects.remove(o)
    return made


KINDS = ("debris", "crystal", "silver")


def ores():
    """Each deposit is one picture: 8 stages down, 8 variations across, two tiles a frame, as in the base game."""
    from mathutils import Euler
    for kind in KINDS:
        clear()
        r = random.Random(kind)
        shapes = shapes_of(kind, r)
        for stage in range(8):
            for v in range(8):
                x0, y0 = v * 2 - 7, 7 - stage * 2
                for i, (x, y) in enumerate(ore_places(r, ORE_LUMPS[stage])):
                    size = r.uniform(.15, .20) if i < 3 else r.uniform(.08, .135)
                    upright = kind == "crystal"
                    spin = Euler((r.uniform(-.6, .6), r.uniform(-.6, .6), r.uniform(0, 6.3)) if upright else [r.uniform(0, 6.3) for _ in range(3)])
                    pool = {"debris": shapes, "crystal": shapes[:8] if i % 5 < 4 else shapes[8:], "silver": shapes[:7] if i % 5 < 3 else shapes[7:]}[kind]
                    instance(r.choice(pool), Vector((x0 + x, y0 + y, size * .45)), spin, (size, size, size * r.uniform(.8, 1.1)))
        shot("ore-" + kind, 16, 16, ["S", "shadow"] + (["E"] if kind == "crystal" else []), gain=.6)
        for mesh in shapes:
            mesh.use_fake_user = False


HEAPS = [[(-.34, .14, .30), (.30, .18, .33), (-.02, -.24, .36), (.44, -.26, .18), (-.46, -.28, .17)],
         [(-.28, -.08, .40), (.34, .08, .30), (.14, -.38, .20), (-.02, .32, .22)],
         [(.02, .06, .44), (-.44, -.20, .22), (.38, -.26, .25), (-.10, -.42, .15)],
         [(-.38, .18, .25), (.10, .26, .28), (.42, -.06, .24), (-.14, -.22, .34)]]


def ore_icons():
    """In the hand and on belts, four heaps each: scrap, a cluster of charged crystals, silver in dark stone."""
    from mathutils import Euler
    for kind in KINDS:
        for v, heap in enumerate(HEAPS):
            clear()
            r = random.Random(f"{kind}{v}")
            shapes = shapes_of(kind, r)
            for i, (x, y, size) in enumerate(heap):
                if kind == "crystal":
                    for k in range(3):
                        a = r.uniform(0, 6.28)
                        q = size * r.uniform(.55, .85)
                        instance(shapes[(i * 3 + k) % 8], Vector((x + .3 * size * math.cos(a), y + .3 * size * math.sin(a), q * .6)),
                                 Euler((.35 * math.sin(a), -.35 * math.cos(a) + .3 * x, r.uniform(0, 1))), (q * .9, q * .9, q * 1.15))
                    instance(shapes[8 + i % 4], Vector((x, y, size * .1)), Euler((0, 0, i)), (size * .7,) * 3)
                elif kind == "debris":
                    for k in range(2):
                        q = size * r.uniform(.72, .95)
                        instance(shapes[(i * 2 + k * 5 + v) % 12], Vector((x + k * .12, y - k * .1, q * (.5 + .5 * k))), Euler([r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(0, 6)]), (q, q, q))
                else:
                    instance(shapes[7 + i % 5], Vector((x, y, size * .5)), Euler((0, 0, i)), (size, size, size * .85))
                    for k in range(5):
                        a, b = -math.pi / 2 + (k - 2) * .62 + r.uniform(-.2, .2), r.uniform(.2, 1.2)
                        d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
                        q = size * r.uniform(.30, .50)
                        instance(shapes[k % 7], Vector((x, y, size * .5)) + d * size * .78, Euler([r.uniform(0, 6) for _ in range(3)]), (q, q, q))
            shot(f"icon-ore-{kind}-{v}", 1.9, 1.9, ["SE"], (0, -.15), 52, 64, 192, .7)
            for mesh in shapes:
                mesh.use_fake_user = False


# ---------------------------------------------------------------- the pipe of plasma

def pipe():
    moon_pipe.METALS.joint = material("pipeblue", (.20, .24, .36), .95, .30, bump=.05, scale=20)
    moon_pipe.METALS.trim, moon_pipe.METALS.foot = material("pipecopper", (.85, .42, .22), 1, .28), slate
    moon_pipe.METALS.glass = tube_glass("storm", (.58, .76, .96))
    moon_pipe.pipe_pictures()
    for name in ("plasma-pipe", "plasma-pipe-to-ground"):
        clear()
        moon_pipe.pipe_model(name != "plasma-pipe", [material("core", (.05, .3, .6), 0, .3, (.06, .48, 1), 1.9, "W")])
        shot("icon-" + name, 1.25, 1.25, ["SW"], (0, -.22 if name == "plasma-pipe" else -.12), 45, 96, 192)


PARTS = {"crater": craters, "tree": trees, "arch": arches, "orb": orbs, "rock": rocks, "ore": ores, "oreicon": ore_icons, "pipe": pipe}
for part, build in PARTS.items():
    if part in ONLY:
        build()
print("SCENERY done", sorted(ONLY))
