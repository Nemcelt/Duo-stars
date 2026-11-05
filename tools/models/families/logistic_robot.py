"""Logistic robot: the drone of construction_robot.py with a bright steel
hull, nacelles in the tier paint and a cargo cradle under its belly that
holds a crate when it carries something. 32 directions.

Parts: idle, in_motion, idle_with_cargo, in_motion_with_cargo (colour and
glow), shadow and shadow_cargo.
"""

from families import kit
from families import construction_robot as drone


def build(m):
    p = m.p
    robot = drone.hull(m, p["tin"], p["paint"])
    with m.under(robot):
        m.box((0.05, 0.3, 0.03), (0, 0.0, 0.125), p["paint"], 0.01)  # dorsal stripe in the tier paint
        for sx in (-1, 1):  # cradle claws
            m.rod((sx * 0.1, 0.1, -0.08), (sx * 0.16, 0.1, -0.3), 0.016, p["dark_steel"], vertices=8)
            m.rod((sx * 0.1, -0.1, -0.08), (sx * 0.16, -0.1, -0.3), 0.016, p["dark_steel"], vertices=8)
            m.rod((sx * 0.16, 0.12, -0.3), (sx * 0.16, -0.12, -0.3), 0.016, p["frame"], vertices=8)
    crate = m.empty("crate", robot, location=(0, 0, -0.25))
    m.crate = crate
    wood = kit.H["material"]("fam_crate", (0.52, 0.37, 0.2), 0.0, 0.8, noise=0.35)
    with m.under(crate):
        m.box((0.27, 0.27, 0.2), (0, 0, 0), wood, 0.015)
        for z in (-0.06, 0.06):
            m.box((0.285, 0.285, 0.03), (0, 0, z), p["dark_steel"], 0.006)


def render(stage, m):
    def state(cargo, motion):
        def pose(m, d, f):
            m.crate.scale = (1, 1, 1) if cargo else (0.001, 0.001, 0.001)
            drone.pose_robot(m, d, motion)
        return 1, pose
    m.extra_shadows = [("shadow_cargo", lambda m, d, f: state(True, False)[1](m, d, f))]
    meta = drone.render_robot(stage, m, {
        "idle": state(False, False),
        "in_motion": state(False, True),
        "idle_with_cargo": state(True, False),
        "in_motion_with_cargo": state(True, True),
    })
    return meta


FAMILY = {"key": "logistic-robot", "build": build, "render": render, "icon_view": (35, 40)}
