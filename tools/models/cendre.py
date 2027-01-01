"""What stands on Cendre: basalt columns, vents that spit, blades of obsidian,
rocks, pebbles and the deposits; its pipe of magma. Run inside Blender by
tools/moon-scenery.py; its crucible, its hearth and the icons of its items are
in moons.py. Mood chosen by the owner (2027-01-01): "lava that flows".

Studio and shapes: moon_kit.py. Group E is what glows by itself, always.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from moon_kit import *  # noqa: E402,F403
import moon_pipe  # noqa: E402

FIRE, HEAT = (1, .13, .006), (1, .26, .018)
basalt = material("basalt", (.105, .076, .062), .05, .72, bump=.45, scale=9)
basalt2 = material("basalt2", (.150, .112, .092), .05, .78, bump=.5, scale=7)
burning = crust("burning", (.092, .066, .054), FIRE, 3.2, .05, 5, .75, "E", .50)
obsidian = material("obsidian", (.012, .010, .016), .25, .07)
fire = material("fire", (.5, .12, .02), 0, .4, HEAT, 2.0, "E")
dribble = material("dribble", (.4, .07, .01), 0, .5, FIRE, 1.7, "E")


# ---------------------------------------------------------------- scenery

COLUMNS = [  # centre of each group, columns, size
    [(-.15, .15, 30, 1.0), (1.15, -.55, 7, .62)],
    [(.10, .20, 22, .86), (-1.25, -.35, 9, .66)],
    [(0, 0, 14, .80)],
]


def columns():
    """Organ pipes of basalt: six-sided, each at its own height."""
    for v, groups in enumerate(COLUMNS):
        clear()
        r = random.Random(50 + v)
        for cx, cy, count, s in groups:
            spots = sorted(((q + p * .5) * .40 * s, p * .346 * s) for q in range(-5, 6) for p in range(-4, 5))
            spots.sort(key=lambda a: math.hypot(a[0], a[1] * 1.25) + r.uniform(0, .12))
            for x, y in spots[:count]:
                far = math.hypot(x, y * 1.2) / (.40 * s * math.sqrt(count) * .62)
                h = max(.10, s * (1.55 - 1.15 * far) + r.uniform(-.22, .24))
                mat = burning if r.random() < .22 else r.choice((basalt, basalt, basalt2))
                tilt = (r.uniform(-.03, .03), r.uniform(-.03, .03), math.pi / 6)
                cyl(.228 * s, h, (cx + x, cy + y, h / 2 - .02), mat, tilt, 6, .014)
        for i in range(9):
            a = r.uniform(0, 6.28)
            lump(r.randrange(999), r.uniform(.06, .14), (1.5 * math.cos(a), .95 * math.sin(a) - .1, .03), basalt2)
        fit(f"column {v + 1}", 2, 2.6, -1.4)
        shot(f"column-{v + 1}", 6, 6, ["S", "E", "shadow"], samples=96)


VENTS = [(1.0, 4), (.82, 3), (1.12, 5)]


def vents():
    """Small cones of thrown blocks with a mouth of fire, and the melt that runs down their sides."""
    from mathutils import Euler
    for v, (s, runs) in enumerate(VENTS):
        clear()
        r = random.Random(70 + v)
        shapes = []
        for i in range(9):
            o = stone(r, 1, (0, 0, 0), (1, 1, 1))
            o.data.materials[0] = (basalt, basalt2, basalt)[i % 3] if i else burning
            o.data.use_fake_user = True
            shapes.append(o.data)
            bpy.data.objects.remove(o)

        def height(k):  # of the cone, k = 1 at its foot
            return s * .92 * max(0, 1 - k) ** 1.35
        cyl(.95 * s, .80 * s, (0, 0, .36 * s), basalt, vertices=40, r2=.20 * s, bevel=0)
        for i in range(190):  # from the foot to the mouth, smaller as they rise
            k = 1.18 * (1 - i / 190) ** .62
            if k < .25:
                break
            a, size = i * 2.39996 + r.uniform(-.3, .3), s * (.085 + .12 * k) * r.uniform(.7, 1.25)
            reach = k * s * (1 + .13 * math.sin(3 * a + v))
            instance(shapes[0] if r.random() < .07 else r.choice(shapes[1:]), Vector((reach * math.cos(a), reach * math.sin(a), max(.02, height(k) - size * .25))),
                     Euler([r.uniform(0, 6.3) for _ in range(3)]), (size, size, size * .9))
        cyl(.20 * s, .05, (0, 0, .74 * s), fire, vertices=40, bevel=.01)
        for i in range(9):  # the lip
            a = i * .70 + v
            size = .105 * s * r.uniform(.8, 1.2)
            instance(r.choice(shapes[1:]), Vector((.235 * s * math.cos(a), .235 * s * math.sin(a), .73 * s)), Euler([r.uniform(0, 6.3) for _ in range(3)]), (size,) * 3)
        for i in range(runs):
            a = -math.pi / 2 + (i - (runs - 1) / 2) * 1.15 + r.uniform(-.25, .25)
            points, reach = [], r.uniform(.75, 1.10)
            for n in range(9):
                k = .17 + (reach - .17) * n / 8
                b = a + .22 * math.sin(n * 1.2 + i)
                points.append((math.cos(b) * k * s, math.sin(b) * k * s, max(.06, height(k) + .15 * s * (1 - .4 * k))))
            wire(points, .060 * s, dribble, taper=.55)
        lamp((0, -.1, 1.25 * s), (1, .28, .04), 4.5 * s, "E", .1)
        fit(f"vent {v + 1}", 1.6, 1.8, -1.6)
        shot(f"vent-{v + 1}", 4, 4, ["S", "E", "shadow"], samples=96)
        for mesh in shapes:
            mesh.use_fake_user = False


def blades():
    """Obsidian: black glass in splinters, lit from under."""
    for v, (count, s) in enumerate(((8, 1.30), (6, 1.42), (10, 1.15))):
        clear()
        r = random.Random(90 + v)
        for i in range(count):
            a = i * 2.4 + v
            lean, h = r.uniform(.10, .55) if i else .08, s * (r.uniform(1.15, 1.45) if i < 2 else r.uniform(.45, 1.0))
            base_ = Vector((math.cos(a) * .22 * s * (i > 0), math.sin(a) * .17 * s * (i > 0), -.04))
            up = Vector((math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean) * .7, math.cos(lean)))
            o = between(base_, base_ + up * h, .17 * s, obsidian, 0, 5)
            o.scale.x *= .55  # blades, not spikes
            for p in o.data.polygons:
                p.use_smooth = False
        for i in range(7):
            a = r.uniform(0, 6.28)
            lump(r.randrange(999), r.uniform(.07, .15), (.52 * s * math.cos(a), .40 * s * math.sin(a), .03), burning if i % 3 == 0 else basalt)
        for i in range(5):  # a puddle that has not set
            lump(r.randrange(999), .20 * s, (.17 * s * math.cos(i * 1.3), -.04 + .12 * s * math.sin(i * 1.3), 0), dribble, (1, 1, .12))
        lamp((0, -.42 * s, .16), (1, .32, .05), 7, "E", .12)
        lamp((.30 * s, .05, .12), (1, .32, .05), 3, "E", .12)
        fit(f"blade {v + 1}", 1.2, 2.1, -1)
        shot(f"blade-{v + 1}", 4, 4, ["S", "E", "shadow"], samples=96)


def rocks():
    """Broken basalt whose heart still glows."""
    for v, blocks in enumerate(([(-.30, .10, .74), (.52, -.10, .50), (-.62, -.42, .30)], [(.05, .05, .84), (-.68, -.26, .36), (.68, -.38, .28)],
                                [(-.40, .18, .52), (.34, .14, .62), (.0, -.42, .40)])):
        clear()
        r = random.Random(110 + v)
        for i, (x, y, size) in enumerate(blocks):
            lump(r.randrange(999), size, (x, y, size * .42), burning if i < 2 else basalt, (1, 1, .85))
        for _ in range(8):
            a = r.uniform(0, 6.28)
            lump(r.randrange(999), r.uniform(.06, .14), (1.05 * math.cos(a), .8 * math.sin(a), .04), basalt2)
        fit(f"rock {v + 1}", 1.3, 1.5, -1.2)
        shot(f"rock-{v + 1}", 4, 3, ["S", "E", "shadow"], samples=96)
    for v in range(6):
        clear()
        r = random.Random(130 + v)
        for i in range(4 + v % 3):
            a, d = r.uniform(0, 6.28), r.uniform(0, .42)
            lump(r.randrange(999), r.uniform(.06, .15), (d * math.cos(a), d * math.sin(a), .04), burning if (v, i) in ((1, 0), (4, 0), (4, 1)) else basalt2)
        shot(f"pebble-{v + 1}", 1.5, 1.5, ["S", "E", "shadow"])


# ---------------------------------------------------------------- deposits

slag = material("slag", (.20, .135, .135), .55, .36, bump=.55, scale=6)
clinker = material("clinker", (.20, .13, .10), .15, .7, bump=.6, scale=10)
goldore = material("goldore", (.95, .58, .14), 1, .34, bump=.35, scale=9)
coals = crust("coals", (.055, .036, .028), (1, .25, .018), 2.0, .20, 1.5, .85, "E")
LOOKS = {"slag": (slag, clinker), "ember-ash": (coals, coals), "gold": (goldore, basalt2)}


def ores():
    """Each deposit is one picture: 8 stages down, 8 variations across, two tiles a frame, as in the base game."""
    from mathutils import Euler
    for kind, mats in LOOKS.items():
        clear()
        r = random.Random(kind)
        shapes = []
        for mat in mats:
            for _ in range(7):
                o = stone(r, 1, (0, 0, 0), (1, 1, 1))
                o.data.materials[0] = mat
                o.data.use_fake_user = True
                shapes.append(o.data)
        for o in models():
            bpy.data.objects.remove(o)
        flat = .55 if kind == "ember-ash" else 1  # flakes of ash
        for stage in range(8):
            for v in range(8):
                x0, y0 = v * 2 - 7, 7 - stage * 2
                for i, (x, y) in enumerate(ore_places(r, ORE_LUMPS[stage])):
                    spin = Euler((r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 6.3)) if flat < 1 else [r.uniform(0, 6.3) for _ in range(3)])
                    size = r.uniform(.15, .20) if i < 3 else r.uniform(.075, .13)
                    pool = shapes[:7] if (i % 5 < 3 if kind != "slag" else i % 3) else shapes[7:]
                    instance(r.choice(pool), Vector((x0 + x, y0 + y, size * .42 * flat)), spin, (size, size, size * r.uniform(.75, 1) * flat))
        shot("ore-" + kind, 16, 16, ["S", "shadow"] + (["E"] if kind == "ember-ash" else []), gain=.5)
        for mesh in shapes:
            mesh.use_fake_user = False


HEAPS = [[(-.34, .14, .30), (.30, .18, .33), (-.02, -.24, .36), (.44, -.26, .18), (-.46, -.28, .17)],
         [(-.28, -.08, .40), (.34, .08, .30), (.14, -.38, .20), (-.02, .32, .22)],
         [(.02, .06, .44), (-.44, -.20, .22), (.38, -.26, .25), (-.10, -.42, .15)],
         [(-.38, .18, .25), (.10, .26, .28), (.42, -.06, .24), (-.14, -.22, .34)]]


def ore_icons():
    """The ores in the hand and on belts, four heaps each: glassy blocks, flakes that burn, dark rock studded with gold."""
    for kind in LOOKS:
        for v, heap in enumerate(HEAPS):
            clear()
            r = random.Random(f"{kind}{v}")
            for i, (x, y, size) in enumerate(heap):
                if kind == "ember-ash":
                    for k in range(2):  # curled flakes on each other
                        o = stone(r, size * 1.12, (x + .05 * k, y - .03 * k, size * (.25 + .42 * k)), (1, .95, .34))
                        o.rotation_euler = (r.uniform(-.35, .35), r.uniform(-.35, .35), r.uniform(0, 6))
                        o.data.materials[0] = coals
                    continue
                o = stone(r, size, (x, y, size * .55), (1, 1, .9))
                o.data.materials[0] = basalt2 if kind == "gold" else LOOKS[kind][i % 2]
                if kind == "gold":  # nuggets on the faces turned to the viewer
                    for k in range(5):
                        a, b = -math.pi / 2 + (k - 2) * .75 + r.uniform(-.2, .2), (.25, 1.0)[k % 2] + r.uniform(-.1, .15)
                        d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
                        o = stone(r, size * r.uniform(.28, .42), Vector((x, y, size * .55)) + d * size * .68, (1, 1, 1))
                        o.data.materials[0] = goldore
            shot(f"icon-ore-{kind}-{v}", 1.9, 1.9, ["SE"], (0, -.15), 52, 64, 192, .55)


# ---------------------------------------------------------------- the pipe of magma

def pipe():
    dark = material("pipeiron", (.13, .095, .085), .9, .42, bump=.12, scale=16)
    moon_pipe.METALS.joint, moon_pipe.METALS.trim, moon_pipe.METALS.foot = dark, bronze, darkbody
    moon_pipe.METALS.glass = tube_glass("warm", (.86, .66, .52))
    moon_pipe.pipe_pictures()
    for name in ("magma-pipe", "magma-pipe-to-ground"):
        clear()
        moon_pipe.pipe_model(name != "magma-pipe", [material("core", (.5, .15, .02), 0, .3, (1, .28, .03), 2.2, "W")])
        shot("icon-" + name, 1.25, 1.25, ["SW"], (0, -.22 if name == "magma-pipe" else -.12), 45, 96, 192)


for part, build in (("column", columns), ("vent", vents), ("blade", blades), ("rock", rocks), ("ore", ores), ("oreicon", ore_icons), ("pipe", pipe)):
    if part in ONLY:
        build()
print("SCENERY done", sorted(ONLY))
