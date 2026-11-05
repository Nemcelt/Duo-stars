"""Construction robot: a small flying drone, 32 directions. A rounded hull
between two thruster nacelles; the construction robot carries a folding
welder arm under its nose and wears the tier paint all over, so the tier
reads on a tiny sprite (colour + one part).

Also holds the robots' shared hull and render (logistic_robot.py uses them).

Parts (FAMILY["render"]), each a sheet of 32 directions (0 = north, clockwise):
  idle, in_motion   colour and glow (in motion: nose down, thrusters long)
  working           2 frames per direction: the welder flashes (direction-major)
  shadow            the shadow, shared by every state
Shifts are relative to the robot (the model flies at ALTITUDE above its
shadow, so the shadow keeps its place).

Tier parts (cumulative): 2 bronze bands on the nacelles and a bronze dorsal
fin; 3 a blue sensor eye and nav lights; 4 titanium tail fins; 5 a gold rim
and a glowing violet halo; 6 a cryonite crystal crest and a cyan core.
"""

import math

from mathutils import Vector

from families import radar as frames

DIRECTIONS = 32
ALTITUDE = 0.7  # model units above the ground in the render (sets the shadow offset)
TILT = math.radians(12)  # nose down when in motion
SAMPLES = {"color": 48, "glow": 16, "shadow": 16}  # tiny sprites


def hull(m, body, accent):
    """The common drone, facing north: returns the robot group. `body` paints
    the hull, `accent` the nacelles."""
    p, t = m.p, m.tier
    robot = m.empty("robot")
    m.robot = robot
    m.exhausts = []
    with m.under(robot):
        m.sphere(0.2, (0, 0, 0), body, scale=(1.0, 1.25, 0.62))
        m.sphere(0.17, (0, -0.02, -0.05), p["dark_steel"], scale=(1.0, 1.2, 0.5))  # belly
        m.box((0.16, 0.22, 0.05), (0, -0.05, 0.11), p["dark_steel"], 0.02)  # dorsal hatch
        m.sphere(0.06, (0, 0.21, 0.02), p["window"] if t < 3 else p["light"], scale=(1.2, 0.7, 0.8))  # eye
        for sx in (-1, 1):
            x = sx * 0.25
            m.rod((sx * 0.12, 0, 0.0), (x, 0, 0.0), 0.03, p["frame"])  # pylon
            m.cyl(0.075, 0.3, (x, 0, 0), accent, axis="y", vertices=20)
            m.cyl(0.06, 0.04, (x, 0.16, 0), p["dark_steel"], axis="y", vertices=20)  # intake
            m.cone(0.07, 0.045, 0.08, (x, -0.18, 0), p["dark_steel"], rotation=(math.pi / 2, 0, 0), vertices=20)
            flame = m.cone(0.045, 0.0, 0.12, (x, -0.26, 0), p["light"], rotation=(math.pi / 2, 0, 0), vertices=16)
            m.exhausts.append(flame)
            if t >= 2:
                for y in (-0.08, 0.08):
                    m.cyl(0.08, 0.025, (x, y, 0), p["bronze"], axis="y", vertices=20)
            if t >= 3:
                m.sphere(0.025, (sx * 0.33, 0.05, 0), p["light"])  # nav light
        if t >= 2:
            m.box((0.025, 0.16, 0.08), (0, -0.12, 0.13), p["trim"], 0.01, rotation=(-0.3, 0, 0))
        if t >= 4:
            for sx in (-1, 1):
                m.box((0.12, 0.1, 0.02), (sx * 0.11, -0.24, 0.06), p["titanium"], 0.005,
                      rotation=(0, sx * 0.5, 0))
        if t >= 5:
            m.torus(0.21, 0.014, (0, 0, 0.0), p["gold"], rotation=(0, 0, 0))
            m.torus(0.13, 0.016, (0, 0, 0.16), p["conduit"])
        if t >= 6:
            for k, (y, h) in enumerate(((0.06, 0.16), (-0.04, 0.12))):
                m.cone(0.035, 0.0, h, (0, y, 0.16 + h / 2), p["crystal"], vertices=6)
            m.sphere(0.04, (0, -0.1, 0.13), p["core"])
    return robot


def build(m):
    p, t = m.p, m.tier
    robot = hull(m, p["paint"], p["frame"])
    with m.under(robot):
        m.box((0.2, 0.03, 0.025), (0, 0.1, 0.12), p["hazard"], 0.005)
    # the welder arm, folded under the nose; `working` swings it down
    tool = m.empty("tool", robot, location=(0, 0.16, -0.08))
    m.tool = tool
    with m.under(tool):
        m.sphere(0.035, (0, 0, 0), p["dark_steel"])
        m.rod((0, 0, 0), (0, 0.1, -0.06), 0.018, p["steel"], vertices=10)
        m.rod((0, 0.1, -0.06), (0, 0.13, -0.13), 0.014, p["steel"], vertices=10)
        m.cone(0.025, 0.008, 0.05, (0, 0.135, -0.16), p["trim"], vertices=12)
    m.spark = m.sphere(0.03, (0, 0.135, -0.2), p["light"])
    m.spark.parent = tool
    m.spark.location = (0, 0.135, -0.2)
    m.spark.scale = (0.01, 0.01, 0.01)  # only lit when working


def pose_robot(m, d, motion=False):
    m.robot.rotation_euler = (-TILT if motion else 0, 0, 0)
    m.root.rotation_euler = (0, 0, -2 * math.pi * d / DIRECTIONS)
    for flame in m.exhausts:
        flame.scale = (1, 1.0, 1.8) if motion else (1, 1, 1)


def render_robot(stage, m, states):
    """states: {part: (frames per direction, pose(m, d, f))}. Adds the shared shadow."""
    root = stage.root
    root.location = (0, 0, ALTITUDE)
    objects = stage.meshes()
    parts = {}
    for name, (count, pose) in states.items():
        def set_frame(k, count=count, pose=pose):
            pose(m, k // count, k % count)
        line = count if count > 1 else 8
        parts[name] = frames.render_frames(stage, name, DIRECTIONS * count, set_frame, lambda k: objects,
                                           line=line, samples=SAMPLES)
    for name, pose in [("shadow", states["idle"][1])] + list(m.extra_shadows):
        parts[name] = frames.render_frames(stage, name, DIRECTIONS, lambda k, pose=pose: pose(m, k, 0),
                                           lambda k: objects, ("shadow",), samples=SAMPLES)
    pose_robot(m, 0)
    for part in parts.values():  # shifts relative to the robot, not to the ground under it
        part["shift"] = [part["shift"][0], part["shift"][1] + ALTITUDE]
    return {"parts": parts, "altitude": ALTITUDE}


def working(m, d, f):
    pose_robot(m, d)
    m.tool.rotation_euler = (-0.5 if f == 0 else -0.35, 0, 0)
    m.spark.scale = (1.4, 1.4, 1.4) if f == 0 else (0.7, 0.7, 0.7)


def render(stage, m):
    def still(m, d, f, motion=False):
        m.tool.rotation_euler = (0, 0, 0)
        m.spark.scale = (0.01, 0.01, 0.01)
        pose_robot(m, d, motion)
    m.extra_shadows = []
    return render_robot(stage, m, {
        "idle": (1, still),
        "in_motion": (1, lambda m, d, f: still(m, d, f, True)),
        "working": (2, working),
    })


FAMILY = {"key": "construction-robot", "build": build, "render": render, "icon_view": (35, 40)}
