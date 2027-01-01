"""What lives on Muta: boils that breathe, mouths, eyes that look around,
tentacles, ribs, tumours, pustules, the arteries that beat and the deposits; its
pipe of bile. Run inside Blender by tools/moon-scenery.py; its vat, its burner
and the icons of its items are in moons.py. Mood chosen by the owner
(2027-01-01): "ground that lives", and disgusting on purpose.

Studio and shapes: moon_kit.py. Group E is what glows by itself, always. What
moves is rebuilt for each picture: every loop ends where it starts.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from moon_kit import *  # noqa: E402,F403
import moon_pipe  # noqa: E402

PUS, BILE, BLOOD = (1, .62, .06), (.62, .88, .05), (1, .030, .045)
FRAMES = 2 if os.environ.get("LUMEN_FEW") else 16
scene.render.use_persistent_data = True  # most pictures follow one that is nearly the same


flesh = meat("flesh", (.30, .030, .032), (.46, .10, .085), .2, 6, .45)
pale = meat("pale", (.40, .11, .09), (.52, .21, .16), .28, 9, .45)
dark = meat("darkflesh", (.10, .012, .03), (.16, .03, .05), .2, 8)
violet = meat("violetflesh", (.075, .022, .085), (.17, .055, .16), .22, 7)
vein = meat("vein", (.24, .008, .02), (.30, .02, .05), .2, 8, .1)
bone = meat("bone", (.68, .57, .39), (.50, .37, .23), .42, 14, .25, .15)
pus = meat("pus", (.72, .46, .10), (.84, .62, .20), .14, 5, .1, .5, PUS, 1.0)
sac = meat("sac", (.50, .07, .03), (.72, .38, .09), .12, 3.2, .25, .5, (1, .42, .03), .62, True)
throat = meat("throat", (.5, .02, .05), (.6, .05, .10), .2, 6, .3, .3, (1, .05, .14), 2.0)
white = meat("white", (.84, .76, .60), (.80, .66, .50), .10, 4, .02, .3)
iris = meat("iris", (.45, .50, .03), (.16, .30, .02), .12, 30, .1, 0, (.72, .95, .05), .8)
pupil = material("pupil", (.002, .002, .002), 0, .05)
culture = meat("culture", (.05, .12, .02), (.22, .38, .05), .16, 6, .3, .4, BILE, .50, True)


def waves(f):
    """0 to 1 and back over the loop."""
    return .5 - .5 * math.cos(2 * math.pi * f / FRAMES)


def films(thing, v, w, h, build, frames=FRAMES, samples=40):
    """Each picture of a thing that moves; its shadow once."""
    for f in range(frames):
        clear()
        build(f)
        if f == 0:
            fit(f"{thing} {v + 1}", w / 2, h / 2, -h / 2)
        shot(f"{thing}-{v + 1}-{f:02d}", w, h, ["S", "E"] + (["shadow"] if f == 0 else []), samples=samples)


# ---------------------------------------------------------------- what stands there

def boil(x, y, s, swell, seed):
    """A sac of pus under a tight skin, tied by veins."""
    knobbly(ring(.95 * s, .20 * s, (x, y, .02), flesh), .10 * s, 2.8 / s, seed)
    knobbly(ring(1.08 * s, .15 * s, (x, y, -.03), pale), .10 * s, 2.8 / s, seed + 1)
    sphere(.90 * s * (1 + .035 * swell), (x, y, .02), sac, (1, 1, .84 + .05 * swell))
    lamp((x, y - .5 * s, 1.15 * s), PUS, (9 + 5 * swell) * s, "E", .2)
    k = 1 + .04 * swell
    for j in range(9):
        a = j * .698 + seed
        q = lambda r, turn, z: (x + r * k * s * math.cos(a + turn), y + r * k * s * math.sin(a + turn), z * k * s)
        wire([q(1.12, 0, .03), q(.97, .03, .32), q(.72, .14, .60), q(.42, .30, .75), q(.28, .34, .78)], .052 * s, vein, taper=.75)
        if j % 2:
            wire([q(.86, .07, .45), q(.66, -.10, .64), q(.46, -.22, .74)], .024 * s, vein, taper=.7)
    for j in range(6):
        a, d = j * 2.4, .13 * s * math.sqrt(j)
        sphere(.095 * s * (1 - .06 * j), (x + d * math.cos(a), y + d * math.sin(a), (.79 * k - .035 * j) * s), pus)


BOILS = [[(0, -.10, 1.0)], [(-.38, .12, .72), (.66, -.28, .50), (.50, .48, .34)], [(.10, .08, .80), (-.72, -.42, .42), (.62, -.60, .28), (-.70, .30, .26)]]


def boils():
    for v, group in enumerate(BOILS):
        films("boil", v, 4, 4, lambda f: [boil(x, y, s, waves(f + 5 * i), v + i) for i, (x, y, s) in enumerate(group)])


def maw(s, opening, seed):
    """A mouth in the ground: lips, two rows of teeth, a throat that shines."""
    wide = .80 + .10 * opening
    for far, r_, z, mat in ((0, .24, .05, flesh), (.20, .20, -.03, pale), (.36, .16, -.07, flesh)):
        knobbly(ring((wide + far) * s, r_ * s, (0, 0, z), mat), .09 * s, 2.6 / s, seed + far).scale = (1, .82, 1)
    for k in range(22):  # the folds of the lips, never two alike
        q = random.Random(seed * 10 + k)
        a = k * .2856 + q.uniform(-.08, .08)
        c, e, far = math.cos(a), math.sin(a) * .82, q.uniform(.26, .46)
        wire([((wide + far) * s * c, (wide + far) * s * e, .02), ((wide + .12) * s * c, (wide + .12) * s * e, .25 * s), ((wide - .16) * s * c, (wide - .16) * s * e, .20 * s)], q.uniform(.045, .085) * s, (flesh, vein, pale)[k % 3], taper=.4)
    lathe([(wide * s, .06), (.62 * s, -.10), (.40 * s, -.45), (.10 * s, -.60), (0, -.60)], (0, 0, 0), throat).scale = (1, .82, 1)
    lamp((0, -.05, .35 * s), (1, .10, .18), (4 + 6 * opening) * s, "E", .15)
    r = random.Random(seed)
    for row, n, far, tall in ((0, 17, wide - .15, .42), (1, 13, wide - .30, .26)):
        for i in range(n):
            a = i * 2 * math.pi / n + seed + row * .2
            c, e = math.cos(a), math.sin(a) * .82
            inward = .34 - .20 * opening + .10 * row
            between((far * s * c, far * s * e, .02 * s), ((far - inward) * s * c, (far - inward) * s * e, (tall * r.uniform(.8, 1.2) + .06 - .08 * row) * s), .066 * s, bone, .004, 9)


def maws():
    for v, s in enumerate((1.05, .78, 1.25)):
        films("maw", v, 4, 4, lambda f: maw(s, waves(f), v * 1.7))


def lid(c, r, turn):
    """Half a shell round an eye that looks at the viewer; `turn`: degrees up from there."""
    o = lathe([(r * math.sin(t * math.pi / 24), r * math.cos(t * math.pi / 24)) for t in range(13)], (0, 0, 0), pale, 40)
    a = math.radians(turn) + math.radians(45)  # 0 = flat to the south, 90 = straight up
    up = Vector((0, -math.cos(a), math.sin(a)))
    o.matrix_world = Matrix.Translation(c) @ up.to_track_quat("Z", "Y").to_matrix().to_4x4()


GAZE = [(-.95, .0), (-.62, .10), (-.22, .16), (.18, .12), (.58, .05), (.95, -.05), (-.02, .14), (-.02, .14)]
CLOSED = [0, 0, 0, 0, 0, 0, .55, 1]


def eyeball(x, y, z, r, gaze, closed, seed):
    c = Vector((x, y, z))
    d = Vector((gaze[0], -.80, .80 + gaze[1])).normalized()
    turn = d.to_track_quat("Z", "Y").to_euler()
    sphere(r, c, white)
    for share, far, mat, flat in ((.62, .52, iris, (1, 1, .84)), (.34, .90, pupil, (.34, 1.2, .5))):
        o = sphere(r * share, c + d * r * far, mat, flat)
        o.rotation_euler = turn
    for i in range(9):  # bloodshot
        a = i * .698 + seed
        e = Vector((math.cos(a), math.sin(a), .2))
        e = (e - d * e.dot(d)).normalized()
        wire([c + (d * k + e * math.sqrt(1 - k * k)) * r * 1.005 for k in (.05, .30, .52, .66)], r * .032, vein, taper=.8)
    lid(c, r * 1.12, 152 - 74 * closed)
    lid(c, r * 1.105, -150 + 52 * closed)


EYES = [[(0, .05, .46, .48)], [(-.42, .18, .36, .36), (.36, .05, .30, .30), (.02, -.44, .22, .20)], [(-.30, .20, .86, .25), (.34, .02, .66, .22), (.0, -.36, .34, .17)]]


def eyes():
    for v, group in enumerate(EYES):
        def build(f):
            for i, (x, y, z, r) in enumerate(group):
                if v == 2:  # on stalks
                    wire([(x * .4, y * .5 - .05, -.05), (x * 1.2, y * .8, z * .45), (x, y + .06, z - r * .6)], .13, flesh, taper=.25)
                else:
                    sphere(r * 1.25, (x, y + .04, .0), flesh, (1.15, 1.05, .62))
                eyeball(x, y, z, r, GAZE[f], CLOSED[f], v + i)
            for k in range(5):  # small vessels that feed them
                a = k * 1.26 + v
                wire([(.45 * math.cos(a), .38 * math.sin(a), .05), (.75 * math.cos(a + .2), .6 * math.sin(a + .2), .05), (1.1 * math.cos(a), .9 * math.sin(a), -.03)], .05, vein, taper=.7)
        films("eye", v, 3, 3, build, len(GAZE))


def tentacle(x, y, s, heading, phase, mat):
    """It rises, bends over, curls and sways."""
    points, n = [], 13
    at, lean, turn = Vector((x, y, -.10)), .10, heading
    for j in range(n):
        k = j / (n - 1)
        points.append(at.copy())
        lean += (.16 + .26 * k) + .10 * k * math.sin(phase - 2.2 * k)
        turn += .30 * k + .16 * math.sin(phase - 1.4 * k) * k
        at = at + Vector((math.cos(turn) * math.sin(lean), math.sin(turn) * math.sin(lean) * .6, math.cos(lean))) * .245 * s * (1 - .45 * k)
    wire(points, .21 * s, mat, taper=.88)
    knobbly(sphere(.36 * s, (x, y, 0), mat), .12 * s, 3, x).scale = (1.1, 1, .5)
    for j in range(1, n - 1):
        q = 1 - .88 * j / (n - 1)
        ahead = (points[j + 1] - points[j - 1]).normalized()
        for turn_ in (-.55, .55):  # two rows of suckers, on the side the viewer sees
            side = Vector((turn_, -.75, .55))
            side = (side - ahead * side.dot(ahead)).normalized()
            sphere(.055 * s * (.35 + q * .8), points[j] + side * .195 * s * q, pus)


TENTACLES = [[(-.15, .05, 1.30, -.3)], [(-.45, .25, 1.10, .2), (.55, -.15, .85, 3.3)], [(-.10, .40, 1.05, 3.0), (-.62, -.15, .75, .4), (.50, -.30, .80, .2)]]


def tentacles():
    for v, group in enumerate(TENTACLES):
        films("tentacle", v, 4, 4, lambda f: [tentacle(x, y, s, a, 2 * math.pi * f / FRAMES + 2 * i, (flesh, violet, flesh)[v]) for i, (x, y, s, a) in enumerate(group)])


def ribs():
    """The cage of something that the moon swallowed: arches one behind the other, a spine half sunk."""
    for v, (count, s) in enumerate(((5, 1.0), (4, 1.15), (3, .85))):
        clear()
        r = random.Random(20 + v)
        for i in range(count):
            y = ((count - 1) / 2 - i) * .50 * s - .35
            big = s * (1.12 - .13 * abs(i - (count - 1) / 2)) * r.uniform(.94, 1.06)
            for side in (-1, 1):
                broken = r.random() < .28 and i
                arch = [(1.02, 0, -.15), (1.22, .02, .42), (1.02, .05, .92), (.52, .08, 1.16), (.10, .10, 1.12)]
                arch = [(side * px * big, y + py, pz * big * .88) for px, py, pz in arch]
                wire(arch[:3] if broken else arch, .115 * s, bone, taper=.50)
                knobbly(sphere(.25 * s, (side * 1.03 * big, y, 0), flesh), .09 * s, 3, i).scale = (1.2, 1, .6)
            if i % 2:  # skin still hangs there
                wire([(-.9 * big, y - .02, .72 * big), (-.3 * big, y - .1, .30 * big), (.35 * big, y - .1, .38 * big), (.95 * big, y - .02, .66 * big)], .045, vein)
        for i in range(count * 2 - 1):
            y = ((count - 1) / 2 - i / 2) * .50 * s - .35
            sphere(.14 * s, (0, y, .03), bone, (1.5, .8, .8))
        fit(f"rib {v + 1}", 2.4, 2.2, -1.9)
        shot(f"rib-{v + 1}", 6, 5, ["S", "E", "shadow"], samples=80)


def tumours():
    """The rock of Muta: a lump that hardened, full of bone, with pus under the skin; then small things of the ground."""
    for v, blocks in enumerate(([(-.28, .10, .70), (.50, -.08, .46), (-.60, -.38, .30)], [(.05, .05, .78), (-.66, -.24, .36), (.66, -.34, .30)], [(-.38, .16, .52), (.36, .10, .58), (.0, -.40, .38)])):
        clear()
        r = random.Random(310 + v)
        for i, (x, y, size) in enumerate(blocks):
            o = ico(5, 1, (x, y, size * .38), (flesh, pale, violet)[(i + v) % 3])
            seat = Vector((r.uniform(0, 50), 0, 0))
            for q in o.data.vertices:
                d = q.co.normalized()
                q.co = d * size * (.92 + .16 * noise.fractal(d * 1.5 + seat, 1, 2, 3) + .05 * abs(noise.noise(d * 5 + seat)))
            for p in o.data.polygons:
                p.use_smooth = True
            for k in range(5):  # spurs of bone and boils that come out
                a, b = r.uniform(-3.4, .3), r.uniform(.35, 1.2)
                d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
                at = Vector((x, y, size * .38)) + d * size * .86
                if k % 2:
                    between(at - d * .1, at + d * size * r.uniform(.28, .5), .10 * size, bone, .012, 9)
                else:
                    sphere(size * r.uniform(.10, .17), at, pus)
        fit(f"rock {v + 1}", 1.3, 1.5, -1.2)
        shot(f"rock-{v + 1}", 4, 3, ["S", "E", "shadow"], samples=80)
    for v in range(6):  # pustules
        clear()
        r = random.Random(330 + v)
        for i in range(2 + v % 4):
            a, d, s = r.uniform(0, 6.28), r.uniform(.05, .40), r.uniform(.45, .9)
            x, y = d * math.cos(a), d * math.sin(a)
            sphere(.24 * s, (x, y, 0), flesh, (1, 1, .55))
            sphere(.15 * s, (x, y, .09 * s), pus, (1, 1, .85))
            lamp((x, y - .05, .42 * s), PUS, .7 * s, "E", .08)
        shot(f"pebble-{v + 1}", 1.5, 1.5, ["S", "E", "shadow"], samples=64)
    for v in range(6):  # a tuft of villi
        clear()
        r = random.Random(350 + v)
        for i in range(10 + 2 * (v % 3)):
            a, d = r.uniform(0, 6.28), .42 * math.sqrt(r.random())
            x, y, h, lean = d * math.cos(a), d * math.sin(a) * .8, r.uniform(.16, .36), r.uniform(-.14, .14)
            wire([(x, y, -.03), (x + lean * .3, y - .01, h * .55), (x + lean, y - .04, h)], .036, pale if i % 3 else flesh, taper=.35)
            sphere(.040, (x + lean, y - .04, h), flesh if i % 3 else pus)
        shot(f"villi-{v + 1}", 1.5, 1.5, ["S", "E", "shadow"], samples=64)


# ---------------------------------------------------------------- arteries
# A trunk crosses a cell of 8 tiles from side to side; a wave of blood is one
# cell long, so that it is the same at every border: any piece meets any other.
# The picture runs half a tile past the cell, where moon-scenery.py fades it.
CELL, TRUNK = 8.0, .46


def artery(kind):
    clear()
    n, m, half = 181, 28, CELL / 2
    u = np.linspace(-.09, 1.09, n)
    k = np.clip(u, 0, 1)
    over = (u - k) * CELL
    if kind in "hv":
        s, w = (u - .5) * CELL, 1.05 * np.sin(math.pi * k) ** 2 * np.sin(2 * math.pi * k)
        X, Y = (s, w) if kind == "h" else (w, s)
    else:
        sx, sy = {"ne": (1, 1), "nw": (-1, 1), "se": (1, -1), "sw": (-1, -1)}[kind]
        a, w = k * math.pi / 2, .55 * np.sin(math.pi * k) ** 2 * np.sin(2 * math.pi * k)
        X, Y = half - (half + w) * np.sin(a), half - (half + w) * np.cos(a)  # from (half, 0) to (0, half)
        X, Y = sx * np.where(u < 0, half - over, X), sy * np.where(u > 1, half + over, np.where(u < 0, 0, Y))
    T = np.stack([np.gradient(X), np.gradient(Y)], 1)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    Nx, Ny = -T[:, 1], T[:, 0]
    round_ = np.linspace(0, 2 * math.pi, m, endpoint=False)

    def pulse(f):
        return (.5 + .5 * np.cos(2 * math.pi * (u - f))) ** 6

    def coords(f):
        r = TRUNK * (1 + .32 * pulse(f) + .05 * np.sin(2 * math.pi * 5 * u))[:, None]
        c, s_ = np.cos(round_)[None], np.sin(round_)[None]
        return np.dstack([X[:, None] + Nx[:, None] * c * r, Y[:, None] + Ny[:, None] * c * r, .12 + s_ * r * .92])

    def skin(name, mat, rows):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(coords(0).reshape(-1, 3).tolist() if rows is None else rows[0], [], rows[1] if rows else np.stack(
            [np.arange(n - 1)[:, None] * m + np.arange(m), np.arange(n - 1)[:, None] * m + (np.arange(m) + 1) % m,
             np.arange(1, n)[:, None] * m + (np.arange(m) + 1) % m, np.arange(1, n)[:, None] * m + np.arange(m)], -1).reshape(-1, 4).tolist())
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
        mesh.materials.append(mat)
        scene.collection.objects.link(bpy.data.objects.new(name, mesh))
        return mesh
    wall = meat("wall", (.26, .010, .020), (.48, .060, .055), .15, 6, .55, .35, BLOOD, 1)
    tree = wall.node_tree
    blood = tree.nodes.new("ShaderNodeAttribute")
    blood.attribute_name = "blood"
    flow = math_node(tree, "MULTIPLY", blood.outputs["Fac"], 0)
    lit_by("E", flow.inputs[1], .8)
    GROUPS[:] = [g for g in GROUPS if g[1] != tree.nodes["Principled BSDF"].inputs["Emission Strength"]]
    tree.links.new(flow.outputs[0], tree.nodes["Principled BSDF"].inputs["Emission Strength"])
    trunk = skin("trunk", wall, None)
    level = trunk.attributes.new("blood", "FLOAT", "POINT")
    for g, place_ in enumerate((.17, .40, .63, .86)):  # roots that hold it, small vessels that leave it
        t = int(np.argmin(abs(u - place_)))
        for side in (1, -1):
            r = random.Random(g * 7 + side + sum(map(ord, kind)))
            far = r.uniform(.8, 1.5)
            at = lambda d, z, slip=0: (X[t] + side * Nx[t] * d + slip, Y[t] + side * Ny[t] * d, z)
            wire([at(.30, .36), at(.62, .12), at(far, .02, .15), at(far + .4, -.10, -.1)], .13 if g % 2 else .09, flesh if g % 2 else vein, taper=.85)
    ties = [int(np.argmin(abs(u - k_))) for k_ in (.06, .29, .52, .75)]

    def sinews(f):  # tied around the trunk: it swells between them
        A, points = coords(f), []
        for t in ties:
            for d, e in ((-2, 1.0), (-1, 1.09), (1, 1.09), (2, 1.0)):
                centre = np.array([X[t + d], Y[t + d], .12])
                points += (centre + (A[t + d] - centre) * e).tolist()
        return points
    faces = []
    for g in range(len(ties)):
        for k_ in range(3):
            s_ = (g * 4 + k_) * m
            faces += [(s_ + w_, s_ + (w_ + 1) % m, s_ + m + (w_ + 1) % m, s_ + m + w_) for w_ in range(m)]
    bands = skin("bands", flesh, (sinews(0), faces))
    for f in range(FRAMES):
        trunk.vertices.foreach_set("co", coords(f / FRAMES).astype("f4").ravel())
        level.data.foreach_set("value", np.repeat(pulse(f / FRAMES), m).astype("f4"))
        trunk.update()
        bands.vertices.foreach_set("co", np.array(sinews(f / FRAMES), "f4").ravel())
        bands.update()
        shot(f"artery-{kind}-{f:02d}", 10, 10, ["S", "E"], samples=28, px=48)


# ---------------------------------------------------------------- deposits

silt = meat("silt", (.17, .095, .055), (.33, .20, .11), .42, 7, .5, .1)
mutcrystal = crystal_material("mutcrystal", (.48, .10, .95), "E", .03, .22, .9)
mutrock = meat("mutrock", (.20, .05, .16), (.34, .12, .30), .3, 7, .4, .15)


def shapes_of(kind, r, size=1):
    """Lumps to scatter, a mesh each."""
    made = []
    for i in range(12):
        splinter = kind == "mutanium" and i < 7
        o = cyl(.50, 2.3, (0, 0, .2), silt, vertices=6, bevel=0, r2=.10) if splinter else ico(4, 1, (0, 0, 0), silt)
        if splinter:
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        seat = Vector((r.uniform(0, 50), 0, 0))
        for q in o.data.vertices if not splinter else ():
            d = q.co.normalized()
            if kind == "biomass":  # bulbs with a dimple
                q.co = d * (1 + .10 * noise.noise(d * 2 + seat)) * (1 - .30 * max(0, d.z - .72) / .28)
            elif kind == "silt":
                q.co = d * (.92 + .26 * noise.fractal(d * 1.8 + seat, 1, 2, 3))
            else:
                q.co = d * (.95 + .2 * noise.noise(d * 1.6 + seat))
        for p in o.data.polygons:
            p.use_smooth = not splinter
        o.data.materials[0] = {"silt": silt if i % 4 else bone, "biomass": culture if i % 6 else flesh, "mutanium": mutcrystal if i < 7 else mutrock}[kind]
        o.data.use_fake_user = True
        made.append(o.data)
        bpy.data.objects.remove(o)
    return made


def ores():
    """Each deposit is one picture: 8 stages down, 8 variations across, two tiles a frame, as in the base game."""
    from mathutils import Euler
    for kind in ("silt", "biomass", "mutanium"):
        clear()
        r = random.Random(kind)
        shapes = shapes_of(kind, r)
        for stage in range(8):
            for v in range(8):
                x0, y0 = v * 2 - 7, 7 - stage * 2
                for i, (x, y) in enumerate(ore_places(r, ORE_LUMPS[stage])):
                    size = r.uniform(.15, .20) if i < 3 else r.uniform(.08, .135)
                    upright = kind == "biomass" or kind == "mutanium"
                    spin = Euler((r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 6.3)) if upright else [r.uniform(0, 6.3) for _ in range(3)])
                    pool = (shapes[:7] if i % 5 < 3 else shapes[7:]) if kind == "mutanium" else shapes
                    instance(r.choice(pool), Vector((x0 + x, y0 + y, size * .45)), spin, (size, size, size * r.uniform(.8, 1)))
        shot("ore-" + kind, 16, 16, ["S", "shadow"] + (["E"] if kind != "silt" else []), gain=.6)
        for mesh in shapes:
            mesh.use_fake_user = False


HEAPS = [[(-.34, .14, .30), (.30, .18, .33), (-.02, -.24, .36), (.44, -.26, .18), (-.46, -.28, .17)],
         [(-.28, -.08, .40), (.34, .08, .30), (.14, -.38, .20), (-.02, .32, .22)],
         [(.02, .06, .44), (-.44, -.20, .22), (.38, -.26, .25), (-.10, -.42, .15)],
         [(-.38, .18, .25), (.10, .26, .28), (.42, -.06, .24), (-.14, -.22, .34)]]


def ore_icons():
    """In the hand and on belts, four heaps each: clots and bone, bulbs that shine, violet splinters in meat."""
    from mathutils import Euler
    for kind in ("silt", "biomass", "mutanium"):
        for v, heap in enumerate(HEAPS):
            clear()
            r = random.Random(f"{kind}{v}")
            shapes = shapes_of(kind, r)
            for i, (x, y, size) in enumerate(heap):
                if kind == "mutanium":
                    instance(shapes[7 + i % 5], Vector((x, y, size * .5)), Euler((0, 0, i)), (size, size, size * .8))
                    for k in range(4):
                        a, b = -math.pi / 2 + (k - 1.5) * .8 + r.uniform(-.2, .2), r.uniform(.5, 1.2)
                        d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)))
                        q = size * r.uniform(.50, .78)
                        instance(shapes[k], Vector((x, y, size * .5)) + d * size * .75, d.to_track_quat("Z", "Y").to_euler(), (q, q, q))
                else:
                    instance(shapes[(1, 2, 3, 4, 7)[i % 5]], Vector((x, y, size * .62)), Euler((r.uniform(-.4, .2), r.uniform(-.3, .3), r.uniform(0, 6))), (size, size, size * .92))
                    if kind == "biomass":  # held by its own veins
                        for k in range(3):
                            a = k * 2.1 + i
                            wire([(x + size * 1.02 * math.cos(a + t) * math.sin(t), y + size * 1.02 * math.sin(a + t) * math.sin(t), size * (.62 + .96 * math.cos(t))) for t in (.15, .6, 1.1, 1.6)], .022, vein, taper=.3)
            shot(f"icon-ore-{kind}-{v}", 1.9, 1.9, ["SE"], (0, -.15), 52, 64, 192, .6)
            for mesh in shapes:
                mesh.use_fake_user = False


# ---------------------------------------------------------------- the pipe of bile

def pipe():
    dull = material("pipedull", (.21, .17, .14), .85, .42, bump=.25, scale=14)
    moon_pipe.METALS.joint, moon_pipe.METALS.trim, moon_pipe.METALS.foot = dull, flesh, dark
    moon_pipe.METALS.glass = tube_glass("sick", (.80, .84, .60))
    moon_pipe.pipe_pictures()
    for name in ("bile-pipe", "bile-pipe-to-ground"):
        clear()
        moon_pipe.pipe_model(name != "bile-pipe", [material("core", (.3, .42, .03), 0, .3, (.55, .85, .04), 1.5, "W")])
        shot("icon-" + name, 1.25, 1.25, ["SW"], (0, -.22 if name == "bile-pipe" else -.12), 45, 96, 192)


PARTS = {"boil": boils, "maw": maws, "eye": eyes, "tentacle": tentacles, "rib": ribs, "rock": tumours, "ore": ores, "oreicon": ore_icons, "pipe": pipe,
         **{"artery-" + kind: (lambda kind=kind: artery(kind)) for kind in ("h", "v", "ne", "nw", "se", "sw")}}
for part, build in PARTS.items():
    if part in ONLY:
        build()
print("SCENERY done", sorted(ONLY))
