"""Nauvis projects (docs/NAUVIS.md, part D), rendered in Blender (imported by
render.py, which calls register(); make.py reads TECHNOLOGIES).

Each project is a 7x7 building that builds up in sight, one sprite per stage
(prototypes/projects.lua, scripts/projects.lua). Stage 0 is the empty site
(a concrete slab with hazard corners and survey stakes, the building's own
sprite); stages 1 to 4 add their part on top, and a yellow tower crane
stands on the site until the last stage. Models:
  duo-stars-<project>-stage-<k>   k = 0..4: building sprite of each stage
                                  (graphics/entity/<project>-stage-<k>/) and
                                  a small icon, shown in the project panel
  duo-stars-<project>             the finished project: item icon and the
                                  pictures of its two researches
Projects: rail-network, planetary-rampart, orbital-springboard,
computing-center, duo-lighthouse.
"""

import math

H = {}  # render.py helpers, filled by register()

PROJECTS = ("rail-network", "planetary-rampart", "orbital-springboard", "computing-center", "duo-lighthouse")
STAGES = 4
SIZE = 7  # tiles
# Height above the slab each sprite leaves room for (tiles): the frame is
# the 7x7 ground, the height above its back edge, and 3 tiles of shadow on
# the right. The same frames are in prototypes/projects.lua (FRAMES).
HEIGHT = {"duo-lighthouse": 6.5}
DEFAULT_HEIGHT = 4.5

# Research pictures (make.py): the unlock and the bonus research of each
# project show the finished project.
TECHNOLOGIES = {}
for _p in PROJECTS:
    TECHNOLOGIES[f"duo-stars-{_p}"] = f"duo-stars-{_p}"
    TECHNOLOGIES[f"duo-stars-{_p}-bonus"] = f"duo-stars-{_p}"


def frame(project):
    """Sprite frame of a project: size in pixels and shift in tiles."""
    height = HEIGHT.get(project, DEFAULT_HEIGHT)
    top, bottom = -SIZE / 2 - height, SIZE / 2 + 0.25
    left, right = -SIZE / 2 - 0.25, SIZE / 2 + 2.75
    return {"frame": (int(round((right - left) * 64)), int(round((bottom - top) * 64))),
            "shift": ((left + right) / 2, (top + bottom) / 2)}


def register(namespace):
    """Called by render.py with its globals: adds the models, their icon views
    and the stage sprites as buildings."""
    H.update(namespace)
    models, views, buildings = namespace["MODELS"], namespace["ICON_VIEW"], namespace["BUILDINGS"]
    for project in PROJECTS:
        for stage in range(STAGES + 1):
            name = f"duo-stars-{project}-stage-{stage}"
            models[name] = (lambda pr, s: lambda p: model_project(p, pr, s))(project, stage)
            views[name] = (0, 45)
            buildings[f"{project}-stage-{stage}"] = frame(project)
        models[f"duo-stars-{project}"] = (lambda pr: lambda p: model_project(p, pr, STAGES, with_crane=False))(project)
        views[f"duo-stars-{project}"] = (20, 40)


# ---------------------------------------------------------------- shared parts

def extras(p):
    m = H["material"]
    p = dict(p)
    p["concrete"] = m("project_concrete", (0.50, 0.49, 0.46), 0.0, 0.85, noise=0.35)
    p["gravel"] = m("project_gravel", (0.30, 0.28, 0.26), 0.0, 0.95, noise=0.8)
    p["wood"] = m("project_wood", (0.32, 0.20, 0.11), 0.0, 0.8, noise=0.5)
    p["crane"] = m("project_crane", (0.95, 0.68, 0.08), 0.2, 0.45, noise=0.2)
    p["red"] = m("project_red", (0.70, 0.10, 0.08), 0.2, 0.45)
    p["roof"] = m("project_roof", (0.20, 0.30, 0.34), 0.6, 0.45, noise=0.2)
    p["window"] = m("project_window", (0.12, 0.14, 0.17), 0.3, 0.15, glow=(1.0, 0.82, 0.50), cold=(0.14, 0.16, 0.19))
    p["blue_lamp"] = m("project_blue_lamp", (0.30, 0.45, 0.70), 0.0, 0.3, glow=(0.35, 0.70, 1.0), cold=(0.30, 0.42, 0.60))
    p["gold_lamp"] = m("project_gold_lamp", (0.70, 0.55, 0.25), 0.0, 0.3, glow=(1.0, 0.78, 0.35), cold=(0.62, 0.50, 0.26))
    p["red_lamp"] = m("project_red_lamp", (0.45, 0.10, 0.08), 0.0, 0.3, glow=(1.0, 0.20, 0.12), cold=(0.40, 0.10, 0.08))
    p["green_lamp"] = m("project_green_lamp", (0.12, 0.35, 0.14), 0.0, 0.3, glow=(0.40, 1.0, 0.35), cold=(0.12, 0.30, 0.14))
    return p


def foundation(p):
    """Stage 0: the site. A concrete slab, hazard corners, survey stakes."""
    half = SIZE / 2 - 0.15
    H["box"]((SIZE - 0.3, SIZE - 0.3, 0.14), (0, 0, 0.07), p["concrete"], 0.04)
    # expansion joints
    for k in (-1, 1):
        H["box"]((SIZE - 0.4, 0.04, 0.02), (0, k * 1.15, 0.145), p["dark_steel"], 0.0)
        H["box"]((0.04, SIZE - 0.4, 0.02), (k * 1.15, 0, 0.145), p["dark_steel"], 0.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            H["box"]((0.9, 0.18, 0.05), (sx * (half - 0.45), sy * (half - 0.09), 0.16), p["hazard"], 0.01)
            H["box"]((0.18, 0.9, 0.05), (sx * (half - 0.09), sy * (half - 0.45), 0.16), p["hazard"], 0.01)
            H["cylinder"](0.04, 0.5, (sx * (half - 0.4), sy * (half - 0.4), 0.39), p["red"], vertices=8)


# Where the crane stands (back-left corner unless the project builds there).
CRANE_AT = {"planetary-rampart": (-1.6, -1.9)}  # front corners: inside the box (CLAUDE.md)


def crane(p, height=4.0, at=(-2.55, -2.55)):
    """The site crane: a lattice mast, a jib over the site, its counterweight
    and a hook. At the front corner: a tall part stays inside the selection
    box only near the front (CLAUDE.md)."""
    x, y = at
    H["box"]((0.7, 0.7, 0.25), (x, y, 0.27), p["concrete"], 0.03)
    for dx in (-0.18, 0.18):
        for dy in (-0.18, 0.18):
            H["box"]((0.06, 0.06, height), (x + dx, y + dy, 0.4 + height / 2), p["crane"], 0.0)
    for k in range(int(height / 0.5)):
        z = 0.6 + k * 0.5
        H["box"]((0.42, 0.04, 0.04), (x, y - 0.18, z), p["crane"], 0.0)
        H["box"]((0.04, 0.42, 0.04), (x - 0.18, y, z), p["crane"], 0.0)
    top = 0.4 + height
    H["box"]((0.5, 0.5, 0.3), (x, y, top + 0.05), p["crane"], 0.02)  # slewing unit and cab
    H["box"]((0.28, 0.22, 0.24), (x + 0.12, y - 0.32, top - 0.15), p["window"], 0.02)
    H["box"]((3.6, 0.14, 0.14), (x + 2.0, y, top + 0.25), p["crane"], 0.0)  # jib, over the site
    H["box"]((0.9, 0.14, 0.14), (x - 0.6, y, top + 0.25), p["crane"], 0.0)  # counter-jib
    H["box"]((0.4, 0.36, 0.32), (x - 0.85, y, top + 0.05), p["concrete"], 0.02)  # counterweight
    hook_x = x + 3.2
    H["cylinder"](0.012, height - 1.1, (hook_x, y, top + 0.2 - (height - 1.1) / 2), p["dark_steel"], vertices=6)
    H["box"]((0.14, 0.14, 0.12), (hook_x, y, top + 0.2 - (height - 1.1)), p["dark_steel"], 0.02)
    H["sphere"](0.05, (x, y, top + 0.28), p["red_lamp"])


def model_project(p, project, stage, with_crane=True):
    p = extras(p)
    foundation(p)
    BUILDERS[project](p, stage)
    if with_crane and stage < STAGES:
        crane(p, HEIGHT.get(project, DEFAULT_HEIGHT) - 1.4, CRANE_AT.get(project, (-2.55, -2.55)))


# ---------------------------------------------------------------- rail network

def rail_network(p, stage):
    """A rail hub: ballast beds, then the tracks, the signal gantry and the
    platform canopy, and at last the station hall with a locomotive."""
    tracks = (-1.6, 0.0, 1.6)
    if stage >= 1:  # ballast beds
        for y in tracks:
            H["box"]((6.6, 1.0, 0.16), (0, y, 0.22), p["gravel"], 0.06)
    if stage >= 2:  # sleepers and rails
        for y in tracks:
            for k in range(14):
                H["box"]((0.16, 0.95, 0.06), (-3.1 + k * 0.48, y, 0.33), p["wood"], 0.01)
            for side in (-0.26, 0.26):
                H["box"]((6.6, 0.07, 0.08), (0, y + side, 0.4), p["steel"], 0.01)
    if stage >= 3:  # signal gantry over the tracks, platform canopy
        for y in (-2.5, 2.5):
            H["box"]((0.14, 0.14, 2.2), (2.3, y, 1.3), p["dark_steel"], 0.01)
        H["box"]((0.16, 5.2, 0.18), (2.3, 0, 2.4), p["dark_steel"], 0.01)
        for y in tracks:
            H["box"]((0.2, 0.16, 0.42), (2.3, y - 0.05, 2.1), p["black"], 0.02)
            H["sphere"](0.06, (2.3, y - 0.14, 2.2), p["green_lamp"])
            H["sphere"](0.06, (2.3, y - 0.14, 2.02), p["red_lamp"])
        for y in (-0.8, 0.8):  # island platforms
            H["box"]((4.6, 0.5, 0.3), (-0.8, y, 0.29), p["concrete"], 0.03)
            H["box"]((4.6, 0.06, 0.02), (-0.8, y - 0.22, 0.45), p["yellow"], 0.0)
        for x in (-2.6, -0.8, 1.0):
            for y in (-0.8, 0.8):
                H["cylinder"](0.05, 1.2, (x, y, 1.0), p["steel"], vertices=12)
        H["box"]((4.8, 2.4, 0.08), (-0.8, 0, 1.64), p["roof"], 0.02, rotation=(math.radians(3), 0, 0))
    if stage >= 4:  # station hall at the back, clock tower, a locomotive
        H["box"]((5.2, 0.8, 1.5), (-0.6, 2.75, 0.9), p["brick"], 0.03)
        H["box"]((5.3, 0.9, 0.12), (-0.6, 2.75, 1.7), p["roof"], 0.02)
        for k in range(6):
            H["box"]((0.4, 0.04, 0.5), (-2.8 + k * 0.85, 2.33, 1.0), p["window"], 0.01)
        H["box"]((0.8, 0.8, 2.6), (1.9, 2.75, 1.45), p["brick"], 0.03)
        H["cone"](0.62, 0.0, 0.7, (1.9, 2.75, 3.1), p["roof"], vertices=4)
        H["cylinder"](0.26, 0.05, (1.9, 2.33, 2.4), p["white"], rotation=(math.pi / 2, 0, 0))
        H["box"]((0.03, 0.02, 0.2), (1.9, 2.3, 2.45), p["black"], 0.0)
        # locomotive on the middle track
        y = 0.0
        H["box"]((3.0, 0.8, 0.7), (-0.6, y, 0.85), p["red"], 0.08)
        H["box"]((0.9, 0.8, 0.5), (0.4, y, 1.4), p["red"], 0.06)
        H["box"]((0.6, 0.82, 0.18), (0.4, y, 1.3), p["window"], 0.02)
        H["box"]((3.1, 0.84, 0.12), (-0.6, y, 0.5), p["dark_steel"], 0.02)
        for x in (-1.7, -1.1, 0.1, 0.7):
            for side in (-0.42, 0.42):
                H["cylinder"](0.16, 0.06, (x, y + side, 0.5), p["dark_steel"], rotation=(math.pi / 2, 0, 0), vertices=16)
        H["sphere"](0.08, (-2.15, y, 1.0), p["gold_lamp"])


# ---------------------------------------------------------------- planetary rampart

def rampart(p, stage):
    """A star fort: a ring of walls, then corner towers, turrets on the
    towers and a central keep, and at last the command spire."""
    if stage >= 1:  # walls around the site, a gate in front
        for side in (-1, 1):
            H["box"]((5.2, 0.4, 0.8), (0, side * 2.7, 0.54), p["stone"], 0.05)
            H["box"]((0.4, 5.2, 0.8), (side * 2.7, 0, 0.54), p["stone"], 0.05)
            for k in range(9):
                H["box"]((0.3, 0.42, 0.16), (-2.2 + k * 0.55, side * 2.7, 1.02), p["stone"], 0.02)
                H["box"]((0.42, 0.3, 0.16), (side * 2.7, -2.2 + k * 0.55, 1.02), p["stone"], 0.02)
        H["box"]((1.0, 0.46, 0.6), (0, -2.7, 0.44), p["dark_steel"], 0.02)
        H["box"]((1.0, 0.06, 0.1), (0, -2.94, 0.6), p["hazard"], 0.0)
    if stage >= 2:  # corner towers
        for sx in (-1, 1):
            for sy in (-1, 1):
                H["cylinder"](0.62, 1.6, (sx * 2.7, sy * 2.7, 0.94), p["stone"], vertices=10, bevel=0.03)
                H["cylinder"](0.7, 0.16, (sx * 2.7, sy * 2.7, 1.8), p["dark_steel"], vertices=10)
    if stage >= 3:  # turrets on the towers, the keep
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * 2.7, sy * 2.7
                H["cylinder"](0.34, 0.3, (x, y, 2.03), p["steel"], vertices=16)
                H["box"]((0.34, 0.5, 0.26), (x, y, 2.3), p["dark_steel"], 0.04)
                angle = math.atan2(-y, -x)
                for k in (-0.08, 0.08):
                    H["cylinder"](0.04, 0.6, (x + 0.4 * math.cos(angle) + k * math.sin(angle),
                                              y + 0.4 * math.sin(angle) - k * math.cos(angle), 2.33),
                                  p["black"], rotation=(0, math.pi / 2, angle), vertices=8)
        H["box"]((2.2, 2.2, 1.6), (0, 0.3, 0.94), p["stone"], 0.05)
        H["box"]((2.3, 2.3, 0.14), (0, 0.3, 1.8), p["dark_steel"], 0.02)
        for k in range(3):
            H["box"]((0.36, 0.04, 0.24), (-0.6 + k * 0.6, -0.81, 1.2), p["window"], 0.01)
    if stage >= 4:  # command spire with a radar and a blue beacon
        H["cylinder"](0.5, 1.4, (0, 0.3, 2.6), p["titanium"], vertices=8, bevel=0.03)
        H["cone"](0.5, 0.12, 0.8, (0, 0.3, 3.7), p["titanium"], vertices=8)
        H["torus"](0.52, 0.05, (0, 0.3, 2.4), p["blue_lamp"])
        H["torus"](0.52, 0.05, (0, 0.3, 3.0), p["blue_lamp"])
        H["box"]((0.9, 0.08, 0.4), (0, 0.3, 4.15), p["steel"], 0.02, rotation=(math.radians(-20), 0, 0))
        H["sphere"](0.1, (0, 0.3, 4.4), p["blue_lamp"])


# ---------------------------------------------------------------- orbital springboard

def springboard(p, stage):
    """A launch complex: the round pad with its flame trench, the service
    tower, the fuel spheres, and at last a rocket standing on the pad."""
    pad = (-0.4, 0.2)
    if stage >= 1:
        H["cylinder"](2.5, 0.3, (pad[0], pad[1], 0.29), p["concrete"], vertices=32, bevel=0.03)
        H["box"]((1.0, 3.2, 0.06), (pad[0], pad[1] - 1.4, 0.45), p["black"], 0.02)  # flame trench
        H["torus"](2.35, 0.06, (pad[0], pad[1], 0.46), p["hazard"])
    if stage >= 2:  # service tower beside the pad
        x, y = pad[0] + 1.8, pad[1] + 1.2
        for dx in (-0.3, 0.3):
            for dy in (-0.3, 0.3):
                H["box"]((0.1, 0.1, 3.6), (x + dx, y + dy, 2.2), p["red"], 0.0)
        for k in range(7):
            z = 0.7 + k * 0.5
            H["box"]((0.7, 0.06, 0.06), (x, y - 0.3, z), p["red"], 0.0)
            H["box"]((0.06, 0.7, 0.06), (x - 0.3, y, z), p["red"], 0.0)
        for z in (2.2, 3.2):
            H["box"]((1.1, 0.16, 0.1), (x - 0.75, y - 0.45, z), p["steel"], 0.01)
        H["sphere"](0.07, (x, y, 4.05), p["red_lamp"])
    if stage >= 3:  # fuel spheres and pipes
        for k, (x, y) in enumerate(((2.6, -2.4), (2.6, -1.1))):
            H["sphere"](0.6, (x, y, 1.0), p["white"])
            for a in range(4):
                ang = a * math.pi / 2 + math.pi / 4
                H["cylinder"](0.05, 0.6, (x + 0.42 * math.cos(ang), y + 0.42 * math.sin(ang), 0.45), p["steel"], vertices=8)
            H["torus"](0.6, 0.03, (x, y, 1.0), p["blue_lamp"])
        H["cylinder"](0.07, 2.4, (1.9, -1.75, 0.45), p["steel"], rotation=(math.pi / 2, 0, 0), vertices=12)
    if stage >= 4:  # the rocket
        x, y = pad
        H["cylinder"](0.42, 3.0, (x, y, 2.05), p["white"], vertices=24)
        H["cone"](0.42, 0.0, 0.9, (x, y, 4.0), p["white"], vertices=24)
        H["cylinder"](0.43, 0.2, (x, y, 1.0), p["black"], vertices=24)
        H["cylinder"](0.43, 0.12, (x, y, 3.2), p["red"], vertices=24)
        for a in range(4):
            ang = a * math.pi / 2 + math.pi / 4
            H["box"]((0.5, 0.06, 0.6), (x + 0.5 * math.cos(ang), y + 0.5 * math.sin(ang), 0.85), p["dark_steel"],
                     0.01, rotation=(0, 0, ang))
        H["cone"](0.25, 0.38, 0.3, (x, y, 0.45), p["dark_steel"], vertices=16)
        H["box"]((0.3, 0.04, 0.3), (x, y - 0.43, 2.6), p["blue_lamp"], 0.01)


# ---------------------------------------------------------------- computing center

def computing_center(p, stage):
    """A data hall: the hall's floor and frame, the server rows, the
    cooling plant on the roof, and at last the roof, dome and antenna."""
    if stage >= 1:  # raised floor and steel frame
        H["box"]((5.6, 4.8, 0.3), (-0.2, 0.3, 0.29), p["dark_steel"], 0.03)
        for x in (-2.8, -0.2, 2.4):
            for y in (-1.9, 2.5):
                H["box"]((0.16, 0.16, 1.8), (x, y, 1.34), p["steel"], 0.01)
        for y in (-1.9, 2.5):
            H["box"]((5.4, 0.14, 0.14), (-0.2, y, 2.2), p["steel"], 0.01)
    if stage >= 2:  # server rows with blinking fronts
        for row in range(3):
            y = -1.2 + row * 1.3
            H["box"]((4.6, 0.5, 1.3), (-0.2, y, 1.09), p["black"], 0.02)
            for k in range(10):
                lamp = p["blue_lamp"] if (k + row) % 3 else p["green_lamp"]
                H["box"]((0.06, 0.02, 0.9), (-2.2 + k * 0.45, y - 0.26, 1.1), lamp, 0.0)
    if stage >= 3:  # cooling plant: fans and pipes on the right
        for k, y in enumerate((-1.5, 0.0, 1.5)):
            H["box"]((1.0, 1.1, 0.9), (2.9, y, 0.74), p["steel"], 0.04)
            H["cylinder"](0.4, 0.06, (2.9, y, 1.22), p["dark_steel"], vertices=24)
            for b in range(5):
                H["box"]((0.36, 0.08, 0.02), (2.9, y, 1.26), p["steel"], 0.0, rotation=(0, 0, b * math.pi / 5 + k))
        H["cylinder"](0.08, 4.0, (2.3, 0.0, 0.5), p["blue_lamp"], rotation=(math.pi / 2, 0, 0), vertices=12)
    if stage >= 4:  # walls, roof with lit windows, dome and antenna
        H["box"]((5.6, 0.2, 2.0), (-0.2, -1.95, 1.4), p["roof"], 0.03)
        for k in range(8):
            H["box"]((0.4, 0.04, 0.5), (-2.6 + k * 0.68, -2.06, 1.6), p["window"], 0.01)
        H["box"]((5.7, 4.9, 0.16), (-0.2, 0.3, 2.45), p["roof"], 0.03)
        H["sphere"](1.0, (-1.0, 0.8, 2.5), p["white"], scale=(1, 1, 0.7))
        H["torus"](1.0, 0.05, (-1.0, 0.8, 2.55), p["blue_lamp"])
        H["cylinder"](0.05, 1.6, (1.2, 1.4, 3.3), p["steel"], vertices=8)
        H["cone"](0.4, 0.05, 0.3, (1.2, 1.4, 3.8), p["white"], rotation=(math.radians(30), 0, 0))
        H["sphere"](0.06, (1.2, 1.4, 4.12), p["red_lamp"])


# ---------------------------------------------------------------- duo lighthouse

def lighthouse(p, stage):
    """The lighthouse of the duo: a round plinth, the lower tower, the upper
    tower with its gallery, and at last the lantern with two lights, blue
    and gold, one for each player."""
    if stage >= 1:
        H["cylinder"](2.6, 0.5, (0, 0.3, 0.39), p["stone"], vertices=16, bevel=0.04)
        H["cylinder"](2.0, 0.3, (0, 0.3, 0.79), p["concrete"], vertices=16, bevel=0.03)
        for a in range(8):
            ang = a * math.pi / 4
            H["box"]((0.5, 0.2, 0.6), (2.3 * math.cos(ang), 0.3 + 2.3 * math.sin(ang), 0.9), p["stone"], 0.03,
                     rotation=(0, 0, ang))
    if stage >= 2:  # lower tower, white and red bands
        H["cone"](1.1, 0.85, 2.2, (0, 0.3, 2.04), p["white"], vertices=24)
        H["cone"](1.0, 0.95, 0.4, (0, 0.3, 1.9), p["red"], vertices=24)
        H["box"]((0.4, 0.1, 0.7), (0, -0.78, 1.3), p["dark_steel"], 0.02)  # door
    if stage >= 3:  # upper tower and gallery
        H["cone"](0.85, 0.65, 2.2, (0, 0.3, 4.24), p["white"], vertices=24)
        H["cone"](0.8, 0.74, 0.4, (0, 0.3, 4.1), p["red"], vertices=24)
        H["cylinder"](0.95, 0.12, (0, 0.3, 5.4), p["dark_steel"], vertices=24)
        H["torus"](0.92, 0.03, (0, 0.3, 5.7), p["steel"])
        for k in range(3):
            H["box"]((0.18, 0.06, 0.3), (0, -0.4, 2.8 + k * 0.7), p["window"], 0.01)
    if stage >= 4:  # lantern: a glass room, two lights, a dome
        H["cylinder"](0.55, 0.8, (0, 0.3, 5.86), p["glass"], vertices=16)
        H["sphere"](0.22, (-0.2, 0.3, 5.86), p["blue_lamp"])
        H["sphere"](0.22, (0.2, 0.3, 5.86), p["gold_lamp"])
        H["cone"](0.6, 0.1, 0.4, (0, 0.3, 6.46), p["duo_blue"], vertices=16)
        H["sphere"](0.08, (0, 0.3, 6.7), p["gold_lamp"])


BUILDERS = {
    "rail-network": rail_network,
    "planetary-rampart": rampart,
    "orbital-springboard": springboard,
    "computing-center": computing_center,
    "duo-lighthouse": lighthouse,
}
