"""Capture robot (Gleba; a single, tier 1): the drone a capture rocket
lands on a spawner. A painted round hull with a glowing nutrient canister on
top, two living membrane sacs held in straps, and six jointed legs that
reach down round the spawner and grip the ground with claws; a probe under
the belly injects the spawner while glowing beads of nutrient run up the
leg hoses.

Parts (FAMILY["render"]):
  capture, capture-shade   32 frames: the capture (the hull breathes, the
                           legs flex, the beads climb); drawn at the spawner centre
  flight, flight-shade     32 directions (0 = north, clockwise): the drone with
                           its legs folded, flying 1 tile up (the capture
                           rocket projectile); shifts are from the ground under it
"""

import math

from mathutils import Vector

from families import kit
from families import radar as frames

FRAMES = 32
DIRECTIONS = 32
HEIGHT = 2.3  # hull centre above the ground while capturing
FLIGHT = 1.0  # hull centre above the ground in flight
LEGS = 6
FOOT_R = 2.1
SCALE = 1.45  # hull size (the legs are built in tiles)
HIP = 0.42 * SCALE
SAMPLES = {"color": 64, "glow": 24, "shadow": 16}


def mat(name, *args, **kw):
    return kit.H["material"](name, *args, **kw)


def materials():
    return {
        "membrane": mat("fam_membrane", (0.36, 0.44, 0.16), 0.0, 0.4, noise=0.35, transmission=0.15),
        "fluid": mat("fam_capture_fluid", (0.3, 0.42, 0.08), 0.0, 0.15, glow=(0.78, 1.0, 0.28),
                     cold=(0.42, 0.56, 0.12)),
        "bead": kit.emitter("fam_capture_bead", (0.7, 1.0, 0.25), 1.3),
    }


def hull(m, q):
    """The drone, centred on its group origin, facing north (+Y)."""
    p = m.p
    body = m.empty("hull")
    with m.under(body):
        m.sphere(0.4, (0, 0, 0), p["paint"], scale=(1, 1.08, 0.72))
        m.sphere(0.36, (0, 0, -0.1), p["dark_steel"], scale=(1, 1.05, 0.6))
        m.torus(0.41, 0.03, (0, 0, -0.02), p["steel"])
        m.cyl(0.24, 0.06, (0, 0, 0.27), p["frame"], vertices=32)
        # the nutrient canister: steel caps, a cage, the glowing fluid
        m.cyl(0.15, 0.36, (0, 0, 0.48), q["fluid"], vertices=32)
        m.cyl(0.18, 0.05, (0, 0, 0.31), p["frame"], vertices=32)
        m.cyl(0.18, 0.06, (0, 0, 0.67), p["frame"], vertices=32)
        m.cyl(0.07, 0.06, (0, 0, 0.73), p["dark_steel"], vertices=16)
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            m.rod((0.17 * math.cos(a), 0.17 * math.sin(a), 0.32), (0.17 * math.cos(a), 0.17 * math.sin(a), 0.66),
                  0.014, p["steel"], vertices=8)
        # membrane sacs on the flanks, strapped down
        for sx in (-1, 1):
            m.sphere(0.17, (sx * 0.4, -0.08, 0.06), q["membrane"], scale=(0.8, 1.2, 0.9))
            m.torus(0.15, 0.014, (sx * 0.4, -0.08, 0.06), p["steel"], rotation=(0, math.pi / 2, 0))
        # sensor eye in front, a thruster behind
        m.cyl(0.08, 0.06, (0, 0.4, 0.04), p["dark_steel"], axis="y", vertices=20)
        m.cyl(0.05, 0.03, (0, 0.44, 0.04), p["light"], axis="y", vertices=20)
        m.cyl(0.1, 0.16, (0, -0.44, 0.0), p["frame"], axis="y", vertices=24)
        m.cone(0.09, 0.12, 0.1, (0, -0.56, 0.0), p["dark_steel"], rotation=(math.pi / 2, 0, 0), vertices=24)
        m.box((0.3, 0.04, 0.03), (0, 0.3, 0.18), p["hazard"], 0.005, rotation=(-0.5, 0, 0))
        # leg hips round the equator
        for k in range(LEGS):
            a = 2 * math.pi * k / LEGS
            m.sphere(0.06, (0.4 * math.cos(a), 0.4 * math.sin(a), -0.06), p["dark_steel"])
    return body


def leg(m, q, a, hip_z, flex, beads):
    """A leg at angle a from the hull (centre at hip_z) to its foot on the ground."""
    p = m.p
    c, s = math.cos(a), math.sin(a)
    hip = Vector((HIP * c, HIP * s, hip_z - 0.06 * SCALE))
    knee_r, knee_z = 1.3 + 0.05 * flex, hip_z + 0.3 + 0.06 * flex
    knee = Vector((knee_r * c, knee_r * s, knee_z))
    foot = Vector((FOOT_R * c, FOOT_R * s, 0.14))
    m.rod(tuple(hip), tuple(knee), 0.07, p["frame"], vertices=14)
    side = Vector((-s, c, 0)) * 0.06
    m.rod(tuple(hip + side + Vector((0, 0, 0.05))), tuple(hip.lerp(knee, 0.7) + side + Vector((0, 0, 0.05))), 0.022,
          p["steel"], vertices=8)  # piston
    m.sphere(0.1, tuple(knee), p["dark_steel"])
    m.rod(tuple(knee), tuple(foot), 0.055, p["frame"], vertices=14)
    m.rod(tuple(knee.lerp(foot, 0.08)), tuple(knee.lerp(foot, 0.4)), 0.075, p["paint"], vertices=14)  # painted sleeve
    # the claw: three hooks into the ground
    m.sphere(0.07, tuple(foot), p["dark_steel"])
    for k in (-1, 0, 1):
        d = Vector((c, s, 0)).normalized()
        t = Vector((-s, c, 0)) * k * 0.07
        m.rod(tuple(foot), tuple(foot + d * 0.12 + t + Vector((0, 0, -0.14))), 0.022, p["steel"], vertices=6)
    # the nutrient hose along the leg, beads climbing it
    hose = [foot + Vector((0, 0, 0.06)), knee + Vector((0, 0, 0.06)), hip + Vector((0, 0, 0.08))]
    m.pipe_path([tuple(v) for v in hose], 0.024, q["membrane"])
    for t in beads:
        pt = hose[0].lerp(hose[1], t * 2) if t < 0.5 else hose[1].lerp(hose[2], t * 2 - 1)
        m.sphere(0.036, tuple(pt), q["bead"])


def folded_leg(m, a):
    """A leg tucked under the hull in flight."""
    p = m.p
    c, s = math.cos(a), math.sin(a)
    hip = Vector((0.42 * c, 0.42 * s, -0.06))
    knee = Vector((0.6 * c, 0.6 * s, -0.2))
    foot = Vector((0.26 * c, 0.26 * s, -0.36))
    m.rod(tuple(hip), tuple(knee), 0.04, p["frame"], vertices=10)
    m.sphere(0.055, tuple(knee), p["dark_steel"])
    m.rod(tuple(knee), tuple(foot), 0.03, p["frame"], vertices=10)
    m.cone(0.035, 0.0, 0.08, tuple(foot + Vector((0, 0, -0.04))), p["steel"], rotation=(math.pi, 0, 0), vertices=8)


def build(m):
    p = m.p
    q = materials()
    m.hull = hull(m, q)
    # the probe under the belly, into the spawner
    m.probe = m.empty("probe", m.hull)
    with m.under(m.probe):
        m.cone(0.08, 0.02, 0.55, (0, 0, -0.55), p["steel"], vertices=16)
        m.cyl(0.1, 0.08, (0, 0, -0.3), p["dark_steel"], vertices=16)
        m.sphere(0.035, (0, 0, -0.84), q["bead"])
    # the folded legs (flight)
    m.fold = m.empty("fold", m.hull)
    with m.under(m.fold):
        for k in range(LEGS):
            folded_leg(m, 2 * math.pi * k / LEGS)
    # capture frames: the legs, flexing, beads climbing
    m.anim("capture", "color", FRAMES)
    m.legs = m.frame_groups("capture")
    for f, group in enumerate(m.legs):
        bob = 0.05 * math.sin(2 * math.pi * f / FRAMES)
        with m.under(group):
            for k in range(LEGS):
                a = 2 * math.pi * k / LEGS  # no leg straight at the viewer
                flex = math.sin(2 * math.pi * (f / FRAMES + k / LEGS))
                beads = [((f / FRAMES) + j / 3 + k * 0.13) % 1.0 for j in range(3)]
                leg(m, q, a, HEIGHT + bob, flex, beads)
    m.hull.scale = (SCALE, SCALE, SCALE)
    capture_pose(m, 0)


def capture_pose(m, f):
    m.hull.location = (0, 0, HEIGHT + 0.05 * math.sin(2 * math.pi * f / FRAMES))
    m.hull.rotation_euler = (0, 0, math.pi)
    for obj in kit.descendants(m.fold):
        obj.hide_render = True


def render(stage, m):
    hull_meshes = [o for o in kit.descendants(m.hull) if o not in set(kit.descendants(m.fold))]
    fold_meshes = kit.descendants(m.fold)
    probe = set(kit.descendants(m.probe))
    flying = [o for o in hull_meshes if o not in probe] + fold_meshes

    def capture(k):
        capture_pose(m, k)

    def members(k):
        return hull_meshes + kit.descendants(m.legs[k])

    count = 4 if frames.FEW else FRAMES
    order = [round(k * FRAMES / count) for k in range(count)]
    parts = {
        "capture": frames.render_frames(stage, "capture", FRAMES, capture, members, line=8, samples=SAMPLES,
                                        order=order),
        "capture-shade": frames.render_frames(stage, "capture-shade", FRAMES, capture, members, ("shadow",), line=8,
                                              samples=SAMPLES, order=order),
    }
    for obj in fold_meshes:
        obj.hide_render = False

    def fly(k):
        m.hull.location = (0, 0, FLIGHT)
        m.hull.rotation_euler = (0, 0, -2 * math.pi * k / DIRECTIONS)

    dirs = 4 if frames.FEW else DIRECTIONS
    order = [round(k * DIRECTIONS / dirs) for k in range(dirs)]
    parts["flight"] = frames.render_frames(stage, "flight", DIRECTIONS, fly, lambda k: flying, line=8,
                                           samples=SAMPLES, order=order)
    parts["flight-shade"] = frames.render_frames(stage, "flight-shade", DIRECTIONS, fly, lambda k: flying,
                                                 ("shadow",), line=8, samples=SAMPLES, order=order)
    return {"parts": parts}


FAMILY = {"key": "capture-robot", "build": build, "render": render, "tiers": [1], "icon_view": (0, 40)}
