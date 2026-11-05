"""Pumpjack (3x3, 4 directions, mirrored too): a walking beam rocking on a
samson post, the horsehead over the wellhead on the west, a crank with
counterweights driven by a motor and gearbox on the east. The output pipe
leaves the pad on the north edge at x = +1 (vanilla fluid box position).

The beam, horsehead, rod and pitman arms are rebuilt for each frame
(frame_groups). The custom render draws the 4 directions, then the 4
directions of the mirrored model (root scale x = -1) for graphics_set_flipped:
mirroring moves the output pipe to x = -1.

Tiers: 1 steel and amber; 2 bronze brackets, beam bands; 3 sight port, blue
lights, a heavier wellhead stack; 4 titanium armour, motor fins, a second pair
of counterweights; 5 gold trim and violet conduits; 6 cryonite crystals and
a cyan core on the samson post.
"""

import math

from . import kit

FRAMES = 16
S = 2.4  # footprint: the collision box
PIVOT = (0.05, 0, 1.65)  # walking beam pivot (samson post top)
REAR, FRONT = 0.8, 1.02  # beam arms east (to the pitman arms) and west (to the horsehead)
CRANK = (0.82, 0, 0.62)  # crank shaft centre
RC = 0.24  # crank radius
WELL = (-0.98, 0)  # wellhead (x, y)


def pad(m):
    p, t = m.p, m.tier
    pad_mat = kit.H["material"]("fam_pad", (0.3, 0.29, 0.27), 0.0, 0.9, noise=0.35)  # weathered concrete
    m.box((S - 0.04, S - 0.04, 0.08), (0, 0, 0.04), pad_mat, 0.03)
    m.box((S - 0.2, 1.2, 0.08), (0.05, -0.05, 0.12), p["dark_steel"], 0.02)  # skid under the machine
    for sx in (-1, 1):  # skid rails, painted
        m.box((S - 0.2, 0.08, 0.1), (0.05, -0.05 + sx * 0.62, 0.13), p["paint_dark"], 0.015)
    # output pipe: from the wellhead north then east to the north edge at x = +1
    z = 0.2
    path = [(WELL[0], WELL[1] + 0.1, z), (WELL[0], 0.85, z), (1.0, 0.85, z), (1.0, S / 2 - 0.02, z)]
    m.pipe_path(path, 0.075, p["pipe"])
    m.cyl(0.11, 0.05, (1.0, S / 2 - 0.05, z), p["trim"], axis="y", vertices=20)
    for x in (-0.3, 0.4):  # pipe supports
        m.box((0.08, 0.14, z), (x, 0.85, z / 2), p["dark_steel"], 0.01)
    m.cyl(0.1, 0.06, (0.3, 0.85, z), p["steel"], axis="x", vertices=20)  # flange
    # wellhead: casing, valve and a tee
    wx, wy = WELL
    m.cyl(0.16, 0.12, (wx, wy, 0.14), p["dark_steel"], vertices=24)
    m.cyl(0.1, 0.32, (wx, wy, 0.32), p["pipe"], vertices=20)
    m.cyl(0.13, 0.05, (wx, wy, 0.48), p["trim"], vertices=20)
    m.torus(0.1, 0.018, (wx + 0.15, wy - 0.02, 0.32), p["paint"], rotation=(0, math.pi / 2, 0))  # valve wheel
    m.rod((wx, wy, 0.32), (wx + 0.15, wy - 0.02, 0.32), 0.02, p["steel"])
    m.cyl(0.07, 0.12, (wx, wy, 0.56), p["steel"], vertices=16)  # stuffing box
    if t >= 3:  # heavier wellhead stack
        m.cyl(0.13, 0.1, (wx, wy, 0.24), p["paint_dark"], vertices=20)
        m.torus(0.08, 0.015, (wx - 0.14, wy - 0.02, 0.24), p["trim"], rotation=(0, math.pi / 2, 0))
        m.rod((wx, wy, 0.24), (wx - 0.14, wy - 0.02, 0.24), 0.018, p["steel"])


def samson(m):
    p, t = m.p, m.tier
    px, py, pz = PIVOT
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.rod((px + sx * 0.38, sy * 0.45, 0.16), (px, sy * 0.12, pz - 0.05), 0.065, p["paint"], vertices=12)
    for sy in (-1, 1):  # cross ties
        m.box((0.54, 0.05, 0.05), (px, sy * 0.3, 0.7), p["dark_steel"], 0.008)
    m.box((0.24, 0.3, 0.12), (px, 0, pz - 0.08), p["dark_steel"], 0.02)  # saddle bearing
    m.cyl(0.05, 0.36, (px, 0, pz), p["trim"], axis="y", vertices=16)
    m.status_lights([(px - 0.1, -0.36, 0.6), (px + 0.1, -0.36, 0.6)], r=0.035)
    if t >= 6:
        m.core((px, 0, pz + 0.32), r=0.1, pulse=12)


def drive(m):
    p, t = m.p, m.tier
    cx, cy, cz = CRANK
    # gearbox on its stand, the crank shaft through it
    m.box((0.56, 0.4, 0.48), (cx, 0, 0.16 + 0.24), p["frame"], 0.035)
    m.box((0.58, 0.42, 0.06), (cx, 0, 0.66), p["paint_dark"], 0.015)
    m.cyl(0.05, 0.62, (cx, 0, cz), p["steel"], axis="y", vertices=16)
    # motor east of the gearbox, belt guard
    m.cyl(0.2, 0.46, (0.98, -0.2, 0.38), p["paint"], axis="y", vertices=24)
    m.cyl(0.22, 0.05, (0.98, -0.44, 0.38), p["dark_steel"], axis="y", vertices=24)
    m.box((0.2, 0.2, 0.18), (1.0, -0.15, 0.22), p["dark_steel"], 0.02)
    m.box((0.36, 0.06, 0.32), (0.9, 0.24, 0.42), p["hazard"], 0.02)  # belt guard
    m.box((0.12, 0.1, 0.1), (1.0, 0.0, 0.56), p["dark_steel"], 0.015)  # terminal box
    gearbox = m.empty("gearbox", location=(cx, 0, 0))  # the kit's block helpers work around the origin
    with m.under(gearbox):
        m.corner_brackets(0.5, 0.36, 0.2, 0.6)
        m.gold_trim(0.5, 0.36, 0.58)
    if t >= 3:
        m.sight_port((cx, -0.19, 0.4), r=0.07)
    if t >= 4:
        m.armour(0.4, 0.3, (cx, -0.18, 0.38), bolts=True)
        for k in range(5):
            m.cyl(0.19, 0.02, (1.0, -0.25 + k * 0.05, 0.36), p["frame"], axis="y", vertices=24)
    if t >= 5:
        m.conduits([[(-0.9, -0.95, 0.12), (0.6, -0.95, 0.12), (0.8, -0.4, 0.12)]], r=0.03)


def beam_frame(m, f, group):
    """The moving parts at frame f, under `group`."""
    p, t = m.p, m.tier
    theta = 2 * math.pi * f / FRAMES
    a = -math.asin(RC * math.sin(theta) / REAR)  # beam angle about +y
    px, py, pz = PIVOT
    cx, cy, cz = CRANK

    def beam_point(u, w=0.0):
        """World point at distance u east along the beam (w up from it)."""
        return (px + u * math.cos(a) + w * math.sin(a), 0, pz - u * math.sin(a) + w * math.cos(a))

    with m.under(group):
        # walking beam
        mid = beam_point((REAR - FRONT) / 2)
        m.box((REAR + FRONT, 0.17, 0.2), mid, p["paint"], 0.02, rotation=(0, a, 0))
        m.box((REAR + FRONT - 0.1, 0.19, 0.03), beam_point((REAR - FRONT) / 2, 0.11), p["dark_steel"], 0.008,
              rotation=(0, a, 0))
        # equalizer at the rear end
        rear = beam_point(REAR, -0.05)
        m.box((0.12, 0.6, 0.08), rear, p["dark_steel"], 0.015, rotation=(0, a, 0))
        # horsehead: a curved head at the west end
        head = beam_point(-FRONT)
        for k in range(7):
            ang = -0.9 + 1.8 * k / 6
            r = 0.3
            c = beam_point(-FRONT + 0.1 - r * math.cos(ang) + r, r * math.sin(ang))
            m.box((0.1, 0.22, 0.1), c, p["paint"], 0.01, rotation=(0, a - ang, 0))
        m.box((0.26, 0.15, 0.4), beam_point(-FRONT + 0.16), p["paint_dark"], 0.02, rotation=(0, a, 0))
        # bridle cable and polished rod down to the wellhead
        top = beam_point(-FRONT - 0.19, -0.0)
        rod_top = (WELL[0], 0, top[2] - 0.3)
        m.rod((top[0], 0, top[2]), rod_top, 0.012, p["black"], vertices=6)
        m.box((0.12, 0.06, 0.04), rod_top, p["dark_steel"], 0.005)  # carrier bar
        m.rod(rod_top, (WELL[0], 0, 0.55), 0.022, p["silver"], vertices=10)
        # cranks, counterweights and pitman arms on both sides
        pairs = 2 if t >= 4 else 1
        for sy in (-1, 1):
            y = sy * 0.36
            pin = (cx + RC * math.cos(theta), y, cz + RC * math.sin(theta))
            m.rod((cx, y, cz), pin, 0.04, p["frame"], vertices=10)
            # counterweight opposite the pin
            for k in range(pairs):
                yy = y + sy * 0.06 * k
                cw = (cx - 0.26 * math.cos(theta), yy, cz - 0.26 * math.sin(theta))
                m.box((0.3, 0.06, 0.24), cw, p["paint_dark"], 0.02, rotation=(0, -theta, 0))
            m.sphere(0.04, pin, p["trim"])
            end = (rear[0], sy * 0.3, rear[2])
            m.rod(pin, end, 0.03, p["steel"], vertices=10)
        if t >= 2:  # beam bands
            for u in (-0.5, 0.0, 0.45):
                m.box((0.05, 0.16, 0.18), beam_point(u), p["trim"], 0.008, rotation=(0, a, 0))
        if t >= 5:
            m.box((REAR + FRONT - 0.2, 0.15, 0.025), beam_point((REAR - FRONT) / 2, -0.085), p["gold"], 0.005,
                  rotation=(0, a, 0))


def build(m):
    p, t = m.p, m.tier
    pad(m)
    samson(m)
    drive(m)
    if t >= 6:
        for sx, sy in ((-1, -1), (1, -1), (-1, 1)):
            m.crystals((sx * 1.0, sy * 0.95, 0.1), count=3, size=0.3, seed=int(9 + sx + 3 * sy))
    m.point("light", (PIVOT[0], 0, PIVOT[2] + 0.2))
    m.anim("beam", "color", FRAMES)
    for f, group in enumerate(m.frame_groups("beam")):
        beam_frame(m, f, group)


FLIPPED = [d + "-flipped" for d in kit.DIRECTIONS]


def render(stage, m):
    """The 4 directions, then the 4 directions of the mirrored model."""
    meta = kit.render_building(stage, m, kit.DIRECTIONS)
    stage.root.scale = (-1, 1, 1)
    flipped = kit.render_building(stage, m, FLIPPED)
    stage.root.scale = (1, 1, 1)
    meta["directions"] += flipped["directions"]
    meta["frames"].update(flipped["frames"])
    meta["points"].update(flipped["points"])
    return meta


FAMILY = {"key": "pumpjack", "build": build, "directions": 4, "render": render, "icon_view": (0, 45)}
