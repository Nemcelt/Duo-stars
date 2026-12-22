"""Steam engine (3x5, vertical and horizontal): an inverted vertical engine.
Painted cylinders stand on open columns above the crankcase; the pistons drive
a crankshaft along the long axis through connecting rods and crossheads, the
flywheel turns at the south end, a fly-ball governor spins beside it.

Tiers: 1 two cylinders, steel and amber; 2 bronze brackets and straps;
3 sight port and blue lamps; 4 a third cylinder, titanium armour and fins on
the cylinder heads; 5 gold trim and violet conduits; 6 cryonite crystals and
a cyan core in the governor.

The animation: one crank turn in FRAMES frames (every moving part is built
for each frame, a frame group).
"""

import math

from families import boiler as parts

FRAMES = 16
SHAFT_Z, THROW, ROD = 0.62, 0.12, 0.5
CYL_Z0, CYL_Z1, CYL_R = 1.32, 1.9, 0.4
FLY_Y, FLY_R = -1.62, 0.72  # the big flywheel of the base game's engine
CASE_W = 1.5


def cylinders(t):
    return [0.0, 0.85, 1.7]  # three cylinders, as the base game's


def build(m):
    p, t = m.p, m.tier
    H = parts.kit().H
    m.plinth(2.8, 4.8)
    ys = cylinders(t)
    y0, y1 = -1.15, ys[-1] + 0.42
    # bed plate and crankcase
    m.box((CASE_W, y1 - y0, 0.32), (0, (y0 + y1) / 2, 0.14 + 0.16), p["frame"], 0.04)
    for sx in (-1, 1):
        m.box((0.04, y1 - y0 - 0.3, 0.2), (sx * (CASE_W / 2 + 0.01), (y0 + y1) / 2, 0.3), p["paint"], 0.01)
        m.rivets((sx * (CASE_W / 2 + 0.015), y0 + 0.12, 0.43), (sx * (CASE_W / 2 + 0.015), y1 - 0.12, 0.43), 11,
                 (sx, 0, 0), p["steel"], r=0.018)
    m.box((CASE_W + 0.06, y1 - y0 + 0.04, 0.05), (0, (y0 + y1) / 2, 0.47), p["dark_steel"], 0.015)
    # crankshaft (static: a turning round shaft looks still) and bearings
    m.rod((0, FLY_Y - 0.22, SHAFT_Z), (0, y1 - 0.1, SHAFT_Z), 0.05, p["steel"])
    for y in [FLY_Y + 0.2, FLY_Y - 0.2] + [y - 0.27 for y in ys] + [ys[-1] + 0.27]:
        m.box((0.3, 0.1, SHAFT_Z - 0.4), (0, y, 0.45 + (SHAFT_Z - 0.4) / 2 - 0.05), p["dark_steel"], 0.015)
        m.cyl(0.085, 0.11, (0, y, SHAFT_Z), p["frame"], axis="y", vertices=20)
    # columns, crosshead guides, cylinders
    for yc in ys:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.rod((sx * 0.42, yc + sy * 0.3, 0.48), (sx * 0.3, yc + sy * 0.28, CYL_Z0), 0.04, p["frame"])
            m.box((0.03, 0.05, CYL_Z0 - 0.9), (sx * 0.12, yc, 0.9 + (CYL_Z0 - 0.9) / 2), p["steel"], 0.005)
        m.box((0.88, 0.8, 0.06), (0, yc, CYL_Z0 + 0.0), p["dark_steel"], 0.015)
        m.cyl(CYL_R, CYL_Z1 - CYL_Z0, (0, yc, (CYL_Z0 + CYL_Z1) / 2), p["paint"], vertices=36)
        m.cyl(CYL_R + 0.03, 0.05, (0, yc, CYL_Z0 + 0.05), p["frame"], vertices=36)
        m.cyl(CYL_R + 0.03, 0.07, (0, yc, CYL_Z1), p["frame"], vertices=36)
        m.cyl(CYL_R - 0.08, 0.05, (0, yc, CYL_Z1 + 0.05), p["dark_steel"], vertices=36)
        for k in range(8):  # head studs
            a = 2 * math.pi * k / 8
            m.sphere(0.024, ((CYL_R - 0.04) * math.cos(a), yc + (CYL_R - 0.04) * math.sin(a), CYL_Z1 + 0.04), p["steel"])
        # valve chest on the +x side
        m.box((0.16, 0.42, 0.4), (CYL_R + 0.06, yc, CYL_Z0 + 0.3), p["frame"], 0.02)
        if t >= 2:
            for z in (CYL_Z0 + 0.15, CYL_Z1 - 0.12):
                m.torus(CYL_R + 0.005, 0.02, (0, yc, z), p["trim"])
        if t >= 4:
            for k in range(4):
                m.cyl(CYL_R - 0.12 - 0.02 * k, 0.025, (0, yc, CYL_Z1 + 0.1 + 0.05 * k), p["frame"], vertices=28)
        if t >= 5:
            m.conduits([[(-CYL_R - 0.01, yc, CYL_Z0 + 0.08), (-CYL_R - 0.01, yc, CYL_Z1 - 0.05)]], r=0.026)
    # steam header along the valve chests, down to both pipe connections (model (0, +-2))
    hx, hz = CYL_R + 0.2, CYL_Z0 + 0.52
    m.rod((hx, ys[0] - 0.3, hz), (hx, ys[-1] + 0.3, hz), 0.07, p["pipe"])
    for yc in ys:
        m.rod((hx, yc, hz), (CYL_R + 0.1, yc, CYL_Z0 + 0.42), 0.05, p["pipe"])
    m.pipe_path([(hx, ys[-1] + 0.3, hz), (hx, 2.1, hz), (hx, 2.1, 0.36), (0, 2.1, 0.36), (0, 2.46, 0.36)],
                0.1, p["pipe"])
    m.pipe_path([(hx, ys[0] - 0.3, hz), (hx, ys[0] - 0.3, 0.36), (1.08, ys[0] - 0.3, 0.36), (1.08, -2.15, 0.36),
                 (0, -2.15, 0.36), (0, -2.46, 0.36)], 0.1, p["pipe"])
    for y in (2.38, -2.38):
        m.cyl(0.17, 0.06, (0, y, 0.36), p["frame"], axis="y")
    m.cyl(0.13, 0.12, (hx, (ys[0] + ys[1]) / 2, hz + 0.12), p["trim"], vertices=20)  # throttle valve
    # exhaust stack on the west side
    # condenser along the west side: the exhausts of the cylinders drop into it
    cx = -1.02
    m.cyl(0.28, 3.1, (cx, 0.35, 0.44), p["paint_dark"], axis="y", vertices=32)
    for y in (-1.2, 1.9):
        m.sphere(0.28, (cx, y, 0.44), p["frame"], scale=(1, 0.35, 1))
    for y in (-0.6, 0.35, 1.3):
        m.cyl(0.3, 0.06, (cx, y, 0.44), p["frame"], axis="y", vertices=32)
        m.box((0.3, 0.12, 0.3), (cx, y, 0.15), p["dark_steel"], 0.02)
    for yc in ys:
        m.pipe_path([(-CYL_R + 0.02, yc, CYL_Z0 + 0.3), (cx, yc, CYL_Z0 + 0.3), (cx, yc, 0.66)], 0.07, p["pipe"])
    ex, ey = cx, -0.95
    m.cyl(0.11, 1.1, (ex, ey, 0.75 + 0.3), p["steel"], vertices=20)
    m.cyl(0.14, 0.07, (ex, ey, 1.62), p["dark_steel"], vertices=20)
    m.point("smoke", (ex, ey, 1.7))
    # tier equipment on the crankcase
    case = m.empty("case", location=(0, (y0 + y1) / 2, 0))
    with m.under(case):
        m.corner_brackets(CASE_W, y1 - y0, 0.15, 0.46)
        m.status_lights([(0.3, -(y1 - y0) / 2 - 0.01, 0.34), (-0.3, -(y1 - y0) / 2 - 0.01, 0.34),
                         (0.0, -(y1 - y0) / 2 - 0.01, 0.34)], r=0.035)
        if t >= 4:
            for sx in (-1, 1):
                m.armour(1.0, 0.22, (sx * (CASE_W / 2 + 0.02), 0.2, 0.3), facing=(sx, 0, 0))
        m.gold_trim(CASE_W, y1 - y0, 0.45)
    m.sight_port((CASE_W / 2 + 0.02, ys[0], 0.3), r=0.07, facing=(1, 0, 0))
    # governor pedestal
    gx, gy = 0.42, -0.85
    m.box((0.28, 0.28, 0.18), (gx, gy, 0.58), p["frame"], 0.02)
    m.box((0.32, 0.32, 0.04), (gx, gy, 0.67), p["trim"], 0.01)
    if t >= 6:
        m.crystals((-1.0, 2.15, 0.12), count=4, size=0.3, seed=7)
        m.crystals((0.95, -2.05, 0.12), count=3, size=0.26, seed=8)

    # moving parts, one frame group each
    m.anim("motion", "color", FRAMES)
    groups = m.motion = m.frame_groups("motion")
    phases = [2 * math.pi * k / len(ys) for k in range(len(ys))]
    for f, g in enumerate(groups):
        theta = 2 * math.pi * f / FRAMES
        with m.under(g):
            for yc, phase in zip(ys, phases):
                a = theta + phase
                pin = (THROW * math.sin(a), yc, SHAFT_Z + THROW * math.cos(a))
                zc = SHAFT_Z + THROW * math.cos(a) + math.sqrt(ROD ** 2 - (THROW * math.sin(a)) ** 2)
                web = m.empty("web", g, location=(0, yc, SHAFT_Z))
                web.rotation_euler = (0, a, 0)
                with m.under(web):
                    for dy in (-0.08, 0.08):
                        m.box((0.16, 0.04, THROW + 0.16), (0, dy, THROW / 2), p["dark_steel"], 0.02)
                    m.cyl(0.035, 0.2, (0, 0, THROW), p["steel"], axis="y", vertices=12)
                m.rod(pin, (0, yc, zc), 0.035, p["steel"])
                m.box((0.22, 0.14, 0.1), (0, yc, zc), p["paint_dark"], 0.015)
                m.rod((0, yc, zc), (0, yc, CYL_Z0 + 0.04), 0.03, p["silver"])
            # flywheel
            wheel = m.empty("wheel", g, location=(0, FLY_Y, SHAFT_Z))
            wheel.rotation_euler = (0, theta, 0)
            with m.under(wheel):
                H["prism"](H["circle"](FLY_R, 48), FLY_R - 0.09, -0.07, 0.07, (0, 0, 0), p["dark_steel"],
                           rotation=(math.pi / 2, 0, 0), bevel=0.012)
                H["prism"](H["circle"](FLY_R - 0.085, 48), FLY_R - 0.12, -0.04, 0.04, (0, 0, 0), p["paint"],
                           rotation=(math.pi / 2, 0, 0), bevel=0.005)
                for k in range(6):
                    a = 2 * math.pi * k / 6
                    m.rod((0, 0, 0), (FLY_R * 0.88 * math.sin(a), 0, FLY_R * 0.88 * math.cos(a)), 0.03, p["steel"])
                m.cyl(0.1, 0.18, (0, 0, 0), p["frame"], axis="y", vertices=20)
                m.box((0.04, 0.03, 0.06), (0, -0.1, FLY_R - 0.04), p["hazard"], 0.005)  # a mark that shows the turn
            # fly-ball governor
            gov = m.empty("governor", g, location=(gx, gy, 0.67))
            gov.rotation_euler = (0, 0, theta)
            with m.under(gov):
                m.cyl(0.02, 0.42, (0, 0, 0.21), p["steel"], vertices=10)
                m.sphere(0.035, (0, 0, 0.43), p["trim"])
                for sx in (-1, 1):
                    m.rod((0, 0, 0.4), (sx * 0.15, 0, 0.24), 0.012, p["steel"])
                    m.sphere(0.045, (sx * 0.15, 0, 0.24), p["trim"] if t >= 2 else p["steel"])
                if t >= 6:
                    m.sphere(0.05, (0, 0, 0.26), p["core"])


def render(stage, m):
    every = stage.meshes()
    motion = m.motion
    moving = {o for g in motion for o in parts.objects(g)}
    static = [o for o in every if o not in moving]

    def extra(d, index):
        return [{"name": f"motion-{d}", "views": list(range(FRAMES)), "passes": ["color"],
                 "visible": lambda f: parts.objects(motion[f]), "holdout": lambda f: static}]
    # the shadow includes the moving parts at their first frame
    casting = static + parts.objects(motion[0])
    meta = parts.render_parts(stage, parts.building_parts(stage, lambda: static, (0, 1), extra, lambda: casting))
    meta["points"] = {}
    for index in (0, 1):
        parts.turn(stage, index)
        meta["points"][parts.DIRECTIONS[index]] = {n: parts.screen(stage, tuple(v)) for n, v in m.points.items()}
    parts.turn(stage, 0)
    return meta


def preview(d):
    return [(f"shadow-{d}", "shadow", 0, "shadow"), (f"body-{d}", "color", 0, "normal"),
            (f"motion-{d}", "color", 2, "normal"), (f"body-{d}", "glow", 0, "add")]


FAMILY = {"key": "steam-engine", "build": build, "render": render, "icon_view": (-30, 45), "preview": preview,
          "preview_directions": ("north", "east")}
