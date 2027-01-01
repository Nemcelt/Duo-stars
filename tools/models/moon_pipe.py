"""The glass pipe of a moon, its eighteen pieces and its way underground: shared by
Lumen (pipe of light) and Cendre (pipe of magma), each in its own metals (METALS).
The game draws the fluid under these pictures, tools/lumen-art.py cuts them.
"""

from types import SimpleNamespace

from moon_kit import *  # noqa: F403

METALS = SimpleNamespace(joint=steel, trim=gold, foot=night, glass=pane)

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
    return between(along(d, s - width / 2), along(d, s + width / 2), r, mat or METALS.joint, vertices=40)


def tube(d, a, b):
    """Glass from a to b, open at both ends."""
    between(along(d, a), along(d, b), PIPE_R, METALS.glass, vertices=48, caps=False)


def dome(d, s):
    sphere(JOINT_R - .01, along(d, s), METALS.joint, (.55, 1, 1) if d[0] else (1, .55, 1))
    collar(d, s, JOINT_R + .015, .05, METALS.trim)


def pipe_piece(kind, arms):
    if kind == "straight_vertical_single":
        between(along(N, -.2), along(N, .2), JOINT_R - .012, METALS.joint, vertices=40)
        dome(N, .22)
        dome(S_, .22)
        return
    if kind.endswith("_window"):
        # glass all along, and a quarter of tile more over the piece before (left or
        # above), which the game draws first: the light of this window runs over it
        d = (1, 0) if arms[0][0] else (0, -1)
        tube(d, -.75, .5)
        for s in (-.5, .5):
            ring(PIPE_R + .008, .018, along(d, s), METALS.joint, (0, math.pi / 2, 0) if d[0] else (math.pi / 2, 0, 0))
        return
    for d in arms:
        tube(d, NODE, .5)
        between(along(d, 0), along(d, NODE - .03), JOINT_R - .012, METALS.joint, vertices=40)
        collar(d, NODE - .025, JOINT_R + .01, .05, METALS.trim)
    if not kind.startswith("straight"):
        sphere(JOINT_R + (.02 if len(arms) > 2 else -.012), (0, 0, AXIS), METALS.joint)
    else:
        for s in (-.08, 0, .08):  # a ribbed sleeve
            collar(arms[0], s, JOINT_R + .004, .035)
    if len(arms) > 2:
        cyl(.12, .05, (0, 0, AXIS + .20), METALS.trim, vertices=8, bevel=.01)
    if len(arms) == 1:
        dome((-arms[0][0], -arms[0][1]), .05)


def ghosts(arms):
    """The neighbours' pipes: the shadow of a line has no seam (cut at the tile edge afterwards)."""
    for d in arms:
        between(along(d, .4), along(d, 1.6), PIPE_R, METALS.joint, vertices=32)


def ground_pipe(d):
    """The pipe dives into a collar: glass arm, trimmed joint, metal elbow."""
    tube(d, .30, .5)
    collar(d, .28, JOINT_R + .01, .05, METALS.trim)
    last = Vector(along(d, .28))
    for i in range(1, 25):
        a = math.pi / 2 * i / 24
        p = Vector(along(d, .28 - .36 * math.sin(a), .25 * math.cos(a)))
        between(last, p, JOINT_R - .012, METALS.joint, caps=False)
        sphere(JOINT_R - .012, p, METALS.joint)
        last = p
    x, y = d[0] * -.08, d[1] * -.08
    box((.60, .60, .05), (x, y, .025), METALS.foot, .04)
    cyl(.27, .08, (x, y, .07), METALS.joint, vertices=40)
    ring(.235, .025, (x, y, .12), METALS.trim)


def pipe_pictures(name="pipe", ground="ground"):
    """Every piece with its shadow, in the game's order."""
    w, h, at = PIPE_FRAME
    pieces = [(f"{name}{i:02d}", lambda k=kind, a=arms: pipe_piece(k, a), arms) for i, (kind, arms) in enumerate(KINDS)]
    pieces += [(f"{ground}{i}", lambda d=d: ground_pipe(d), (d,)) for i, d in enumerate((N, E, S_, W))]
    for key, draw, arms in pieces:
        clear()
        draw()
        shot(key, w, h, ["S"], at, samples=48)
        ghosts(arms)
        shot(key, w, h, ["shadow"], at)


def pipe_model(ground, cores):
    """A length of pipe, or its way underground, seen from a corner, for the icons; `cores` shine inside, from left to right."""
    if ground:
        ground_pipe(E)
        between((.30, 0, AXIS), (.48, 0, AXIS), .105, cores[-1])
    else:
        tube(E, -.5, .5)
        for s in (-1, 1):
            collar(E, s * .42, JOINT_R + .015, .12)
            collar(E, s * .34, JOINT_R + .02, .035, METALS.trim)
        step = .92 / len(cores)
        for i, core in enumerate(cores):
            between((-.46 + i * step, 0, AXIS), (-.46 + (i + 1) * step, 0, AXIS), .105, core)
    for o in models():
        o.matrix_world = Matrix.Rotation(math.radians(-30), 4, "Z") @ o.matrix_world
