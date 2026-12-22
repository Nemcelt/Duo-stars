"""Roboport (4x4), after the base game's: a squat eight-sided tower of bolted
plates leaning in to a deck with the round robot well in its middle, closed by
two sliding doors, and four folding charging arms with white claws at the
corners (where the robots charge). A small sensor turns behind the well.

The tower leans in so that its back stays inside the 4x4 box (CLAUDE.md).

Parts (FAMILY["render"]):
  base, base_shadow   the tower (base layers)
  patch               the deck in front of the well, drawn over the robots going in (base_patch)
  door_up, door_down  the north and south door leaves, 16 frames closed -> open
  antenna             the turning sensor head and its blinking lamp (base_animation)

Tiers: 1 steel and amber; 2 bronze well ring, straps and rivets; 3 sight
ports, blue lights round the well; 4 titanium armour and fins, a second
sensor arm; 5 gold rim, violet conduits up the tower; 6 cryonite crystals
at the arms and a cyan core on the sensor.
"""

import math

from families import radar as frames

DOOR_FRAMES = 16
ANTENNA_FRAMES = 8
ROOF = 1.0  # deck height: the well's centre is at screen y -(WELL_Y + ROOF), as in vanilla (-0.92)
WELL_Y = -0.08
R_WELL = 0.6
WELL = (1.2, 1.2)  # the door leaves together, x by y
FLOOR = 0.42  # pad at the bottom of the well
FOOT_R, FOOT_Z, FOOT_Y = 1.3, 0.26, -0.24  # the walls' foot: half width, height, centre
DECK_R = 0.96  # the deck: half width
MAST = (-0.56, 0.42)  # sensor (behind the well, to the left)


def octagon(r):
    c = r / math.cos(math.pi / 8)
    return [(c * math.cos(math.pi / 8 + k * math.pi / 4), c * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


def deck_half(r_out, r_in, sign):
    """Outline of the north (1) or south (-1) half of an octagon with a round hole."""
    outer, inner = [], []
    for k in range(37):
        a = sign * math.pi * k / 36
        off = (a + math.pi / 8) % (math.pi / 4) - math.pi / 8
        r = r_out / math.cos(off)
        outer.append((r * math.cos(a), r * math.sin(a)))
        inner.append((r_in * math.cos(a), r_in * math.sin(a)))
    return outer + inner[::-1]


def wall(m, k, mat, t0=0.0, t1=1.0, u0=0.0, u1=1.0, out=0.0, thick=0.07):
    """A plate on the leaning wall between corners k and k + 1: t up it, u along it."""
    import bmesh
    from families import transport_belt as tb
    a, b = octagon(FOOT_R), octagon(DECK_R)
    j = (k + 1) % 8

    def at(u, t, off):
        p = [a[k][i] + (a[j][i] - a[k][i]) * u for i in (0, 1)]
        q = [b[k][i] + (b[j][i] - b[k][i]) * u for i in (0, 1)]
        ang = (k + 1) * math.pi / 4
        x = p[0] + (q[0] - p[0]) * t + off * math.cos(ang)
        y = p[1] + FOOT_Y + (q[1] + WELL_Y - p[1] - FOOT_Y) * t + off * math.sin(ang)
        return (x, y, FOOT_Z + (ROOF - 0.05 - FOOT_Z) * t + off * 0.7)
    bm = bmesh.new()
    ring = [(u0, t0), (u1, t0), (u1, t1), (u0, t1)]
    front = [bm.verts.new(at(u, t, out)) for u, t in ring]
    back = [bm.verts.new(at(u, t, out - thick)) for u, t in ring]
    bm.faces.new(front)
    bm.faces.new(back[::-1])
    for i in range(4):
        n = (i + 1) % 4
        bm.faces.new((front[i], back[i], back[n], front[n]))
    return tb.obj_from_bmesh(bm, "plate", mat, 0.012), at


def arm(m, sx, y, tip):
    """A folding charging arm: pivot, two struts, a white claw, its cables."""
    p, t = m.p, m.tier
    low, elbow, top = (sx * 1.18, y, 0.3), (sx * 1.7, y - 0.05, 0.66 + (tip - 0.95) * 0.5), (sx * 1.42, y, tip)
    m.box((0.5, 0.44, 0.26), (sx * 1.3, y, 0.2), p["dark_steel"], 0.05)
    for d in (-0.1, 0.1):
        m.rod((low[0], y + d, low[2]), (elbow[0], elbow[1] + d, elbow[2]), 0.07, p["paint"], vertices=12)
        m.rod((elbow[0], elbow[1] + d * 0.8, elbow[2]), (top[0], y + d * 0.6, top[2] - 0.1), 0.06, p["frame"], vertices=12)
    m.cyl(0.11, 0.36, elbow, p["trim"], axis="y", vertices=20)
    m.box((0.22, 0.32, 0.12), (top[0], y, top[2] - 0.1), p["dark_steel"], 0.02)
    for d in (-1, 1):  # the claw: two white prongs
        m.rod((top[0], y + d * 0.09, top[2] - 0.08), (top[0] + sx * 0.2, y + d * 0.2, top[2] + 0.03), 0.045, p["white"], vertices=10)
        m.rod((top[0] + sx * 0.2, y + d * 0.2, top[2] + 0.03), (top[0] + sx * 0.44, y + d * 0.13, top[2] + 0.08), 0.038,
              p["white"], vertices=10)
    m.sphere(0.055, (top[0] + sx * 0.05, y, top[2]), p["light"])
    red = frames_kit().H["material"]("roboport_cable_red", (0.55, 0.05, 0.04), 0.0, 0.5)
    blue = frames_kit().H["material"]("roboport_cable_blue", (0.06, 0.16, 0.6), 0.0, 0.5)
    for d, mat in ((-0.17, red), (0.17, blue)):
        m.pipe_path([(sx * 1.08, y + d * 0.6, 0.56), (sx * 1.4, y + d, 0.64), (sx * 1.66, y + d, elbow[2] + 0.14),
                     (top[0], y + d * 0.5, top[2] - 0.06)], 0.026, mat)
    if t >= 6:
        m.crystals((sx * 1.5, y - 0.24, 0.4), count=3, size=0.2, seed=int(7 + sx + 3 * (y > 0)))


def frames_kit():
    from families import kit
    return kit


def build(m):
    p, t = m.p, m.tier
    H = frames_kit().H
    m.pit, m.front = [], []
    # foot: an eight-sided base with a hazard skirt
    H["prism"](octagon(1.42), 0, 0.0, 0.12, (0, FOOT_Y, 0), p["dark_steel"], bevel=0.02)
    H["prism"](octagon(1.34), 0, 0.12, FOOT_Z, (0, FOOT_Y, 0), p["frame"], bevel=0.03)
    if t >= 2:
        H["prism"](octagon(1.44), 0, 0.09, 0.125, (0, FOOT_Y, 0), p["trim"], bevel=0.008)
    # the leaning walls: dark plates, a painted or steel panel bolted on each
    south = (4, 5, 6)
    for k in range(8):
        plate, at = wall(m, k, p["dark_steel"])
        face = p["paint"] if k % 2 == 0 else p["frame"]
        lower, _ = wall(m, k, face, 0.05, 0.5, 0.07, 0.93, out=0.05, thick=0.05)
        upper, _ = wall(m, k, face, 0.56, 0.93, 0.09, 0.91, out=0.05, thick=0.05)
        pieces = [plate, lower, upper]
        for u in (0.14, 0.38, 0.62, 0.86):
            for v in (0.1, 0.45, 0.61, 0.88):
                pieces.append(m.sphere(0.02, at(u, v, 0.055), p["trim"] if t >= 2 else p["steel"]))
        if k in south:
            m.front += pieces
        if t >= 5:
            m.conduits([[at(0.0, 0.06, 0.06), at(0.0, 0.94, 0.06)]], r=0.026)
    # the deck round the well: two halves (the south one goes over the robots)
    for sign in (1, -1):
        slab = H["prism"](deck_half(DECK_R, R_WELL, sign), 0, ROOF - 0.07, ROOF, (0, WELL_Y, 0), p["frame"], bevel=0)
        lip = H["prism"](deck_half(R_WELL + 0.15, R_WELL + 0.0, sign), 0, ROOF - 0.02, ROOF + 0.045, (0, WELL_Y, 0),
                         p["gold"] if t >= 5 else p["bronze"] if t >= 2 else p["paint"], bevel=0)
        lip.scale = (1, 1, 1)
        if sign < 0:
            m.front += [slab, lip]
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        bolt = m.sphere(0.024, (0.68 * math.cos(a), WELL_Y + 0.68 * math.sin(a), ROOF + 0.045), p["steel"])
        if math.sin(a) < 0:
            m.front.append(bolt)
    if t >= 3:  # lamps round the well
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            lamp = m.sphere(0.04, (0.83 * math.cos(a), WELL_Y + 0.83 * math.sin(a), ROOF + 0.02), p["light"])
            if math.sin(a) < 0:
                m.front.append(lamp)
    # the well: dark walls, a landing pad with a ring of lights
    m.pit.append(m.ring(R_WELL + 0.03, R_WELL - 0.01, FLOOR, ROOF - 0.03, (0, WELL_Y, 0), p["dark_steel"]))
    m.pit.append(m.cyl(R_WELL, 0.04, (0, WELL_Y, FLOOR), p["black"], vertices=48))
    m.pit.append(m.cyl(0.42, 0.03, (0, WELL_Y, FLOOR + 0.03), p["concrete"], vertices=40))
    m.pit.append(m.torus(0.44, 0.02, (0, WELL_Y, FLOOR + 0.04), p["paint"]))
    m.pit.append(m.box((0.5, 0.06, 0.012), (0, WELL_Y, FLOOR + 0.05), p["hazard"], 0.0))
    # the front: machine blocks, a grille and upright pipes (the circuit connector sits at x 0.58)
    m.box((0.5, 0.34, 0.5), (-0.62, -1.5, 0.3), p["dark_steel"], 0.04)
    m.box((0.4, 0.04, 0.26), (-0.62, -1.68, 0.32), p["frame"], 0.015)
    for k in range(5):
        m.box((0.32, 0.03, 0.022), (-0.62, -1.705, 0.23 + 0.045 * k), p["black"], 0.0)
    for k in range(3):
        x = -0.2 + 0.13 * k
        m.pipe_path([(x, -1.62, 0.06), (x, -1.62, 0.42), (x, -1.4, 0.58), (x, -1.18, 0.82)], 0.04, p["silver"])
    m.box((0.5, 0.05, 0.1), (-0.07, -1.67, 0.24), p["hazard"], 0.01)
    m.box((0.34, 0.26, 0.34), (0.88, -1.3, 0.34), p["paint_dark"], 0.04)
    for x in (0.8, 0.96):
        m.cyl(0.05, 0.12, (x, -1.3, 0.56), p["copper"], vertices=16)
    m.status_lights([(0.32, -1.6, 0.24), (-0.26, -1.6, 0.24), (0.88, -1.44, 0.4)])
    if t >= 3:
        m.sight_port((0.32, -1.59, 0.4), r=0.07)
    # equipment behind the well: a dark housing and vents
    m.box((0.36, 0.2, 0.2), (0.5, 0.56, ROOF + 0.08), p["dark_steel"], 0.03)
    for k in range(3):
        m.box((0.28, 0.03, 0.03), (0.5, 0.46, ROOF + 0.05 + 0.05 * k), p["steel"], 0.004)
    # the charging arms (charging_offsets)
    for sx in (-1, 1):
        arm(m, sx, 0.42, 1.36)
        arm(m, sx, -0.92, 0.98)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(0.7, 0.16, (sx * 1.35, -0.25, 0.19), facing=(sx, 0, 0))
        for k in range(5):
            m.box((0.03, 0.16, 0.12), (-0.24 + 0.12 * k, 0.72, ROOF + 0.05), p["titanium"], 0.005)
    # turning sensor head and its lamp, on a short mast
    mx, my = MAST
    m.cyl(0.12, 0.08, (mx, my, ROOF + 0.05), p["dark_steel"], vertices=20)
    m.cyl(0.05, 0.22, (mx, my, ROOF + 0.17), p["steel"], vertices=16)
    if t >= 6:
        m.core((mx, my, ROOF + 0.18), r=0.07)
    head = m.spin("antenna", ANTENNA_FRAMES, turns=0.5, location=(mx, my, ROOF + 0.28))
    with m.under(head):
        arms = 2 if t < 4 else 4
        m.cyl(0.06, 0.08, (0, 0, 0.02), p["dark_steel"], vertices=16)
        for k in range(arms):
            a = 2 * math.pi * k / arms
            m.box((0.2, 0.05, 0.035), (0.1 * math.cos(a), 0.1 * math.sin(a), 0.05), p["paint"], 0.01, rotation=(0, 0, a))
            m.box((0.035, 0.12, 0.11), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.05), p["white"], 0.01, rotation=(0, 0, a))
    m.lamp = m.sphere(0.045, (mx, my, ROOF + 0.41), p["light"])
    # door leaves (closed in the model): north and south halves of the well, under the deck
    m.doors = {}
    wy = WELL[1] / 2
    for name, sy in (("door_up", 1), ("door_down", -1)):
        group = m.empty(name, location=(0, 0, 0))
        zc = ROOF - 0.12
        with m.under(group):
            yc = WELL_Y + sy * wy / 2
            m.box((WELL[0], wy, 0.05), (0, yc, zc), p["steel"], 0.012)
            m.box((WELL[0] - 0.34, wy - 0.2, 0.02), (0, yc + sy * 0.02, zc + 0.03), p["paint"], 0.006)
            m.box((WELL[0] - 0.06, 0.06, 0.02), (0, WELL_Y + sy * 0.04, zc + 0.032), p["hazard"], 0.004)
            for k in range(3):
                m.box((0.04, wy - 0.12, 0.02), (-0.3 + 0.3 * k, yc, zc + 0.035), p["dark_steel"], 0.004)
        m.doors[name] = (group, sy)


def render(stage, m):
    every = stage.meshes()
    head = m.anims["antenna"]
    doors = {n: frames.descendants(g) for n, (g, _) in m.doors.items()}
    moving = set(frames.descendants(head["group"])) | {m.lamp} | {o for objs in doors.values() for o in objs}
    base = [o for o in every if o not in moving]
    pit = set(m.pit)
    front = list(m.front)
    parts = {
        "base": frames.still(stage, "base", base),
        "base_shadow": frames.still(stage, "base_shadow", [o for o in base if o not in pit], ("shadow",)),
        # the roof in front of the well: drawn over the robots sinking into it
        "patch": frames.render_frames(stage, "patch", 1, lambda k: None, lambda k: front, ("color",),
                                      context=[o for o in base if o not in front],
                                      bounds=(-0.78, -(WELL_Y + ROOF), 0.78, 0.3)),
    }
    for name, (group, sy) in m.doors.items():
        def pose(k, group=group, sy=sy):
            t = k / (DOOR_FRAMES - 1)
            t = t * t * (3 - 2 * t)
            # the leaf slides under the deck and folds up, so it never shows past the leaning walls
            fold = 1 - 0.54 * t
            group.scale = (1, fold, 1)
            group.location = (0, WELL_Y * (1 - fold) + sy * (WELL[1] / 2 + 0.02) * t, -0.05 * min(1, 4 * t) - 0.12 * t)
        parts[name] = frames.render_frames(stage, name, DOOR_FRAMES, pose, lambda k, n=name: doors[n],
                                           ("color",), holdout=base)
        pose(0)
    head_objects = frames.descendants(head["group"])
    lamp_scale = [1.0, 0.85, 0.6, 0.3, 0.12, 0.08, 0.12, 0.5]
    parts["antenna"] = frames.render_frames(stage, "antenna", ANTENNA_FRAMES,
                                            lambda k: (head["set"](k), setattr(m.lamp, "scale", (lamp_scale[k],) * 3)),
                                            lambda k: head_objects + [m.lamp], ("color", "glow"), holdout=base)
    head["set"](0)
    return {"parts": parts}


FAMILY = {"key": "roboport", "build": build, "render": render, "icon_view": (0, 60), "height": 0.6}
