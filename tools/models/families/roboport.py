"""Roboport (4x4): an armoured hangar block with a robot well in its roof,
closed by two sliding blast doors, four charging masts on the roof corners
(where the robots charge, prototype charging_offsets) and a sensor mast
turning on the north-west corner.

Parts (FAMILY["render"]):
  base, base_shadow   the hangar (base layers)
  patch               the roof in front of the well, drawn over the robots going in (base_patch)
  door_up, door_down  the north and south door leaves, 16 frames closed -> open
  antenna             the turning sensor head and its blinking lamp (base_animation)

Tiers: 1 steel and amber; 2 bronze brackets, straps and rivets; 3 sight
ports, blue lights round the well; 4 titanium armour and fins, a second
sensor arm; 5 gold trim, violet conduits to the masts; 6 cryonite crystals
on the masts and a cyan core on the sensor mast.
"""

import math

from families import radar as frames

DOOR_FRAMES = 16
ANTENNA_FRAMES = 8
W = 3.4  # the collision box
ROOF = 1.0  # roof height: the well's centre is at screen y -(WELL_Y + ROOF), as in vanilla (-0.92)
WELL_Y = -0.08
WELL = (1.36, 1.12)  # well opening, x by y
SLAB = 0.14  # roof slab thickness
FLOOR = 0.42  # pad at the bottom of the well
MAST = (-1.32, 1.32)  # sensor mast (north-west corner)


def build(m):
    p, t = m.p, m.tier
    wx, wy = WELL[0] / 2, WELL[1] / 2
    y0, y1 = WELL_Y - wy, WELL_Y + wy  # south and north edges of the well
    m.plinth(W + 0.1, W + 0.1)
    m.pit, m.front = [], []

    def piece(objects, *lists):
        for lst in lists:
            lst.append(objects)
        return objects

    # lower hangar block, up to the well floor
    m.box((W, W, FLOOR - 0.14), (0, 0, 0.14 + (FLOOR - 0.14) / 2), p["frame"], 0.04)
    # walls and roof slabs round the well: north, south, west, east
    top = ROOF - SLAB

    def ring(z0, z1, mat, bevel, inset=0.0):
        h, zc = z1 - z0, (z0 + z1) / 2
        d = W / 2 - inset
        north = m.box((2 * d, d - y1, h), (0, (d + y1) / 2, zc), mat, bevel)
        south = m.box((2 * d, y0 + d, h), (0, (y0 - d) / 2, zc), mat, bevel)
        west = m.box((d - wx, y1 - y0, h), (-(d + wx) / 2, WELL_Y, zc), mat, bevel)
        east = m.box((d - wx, y1 - y0, h), ((d + wx) / 2, WELL_Y, zc), mat, bevel)
        return north, south, west, east

    _, south_wall, _, _ = ring(FLOOR - 0.02, top, p["frame"], 0.03, inset=0.03)
    _, south_roof, _, _ = ring(top, ROOF, p["frame"], 0.03)
    m.front += [south_wall, south_roof]
    # painted roof panels between steel seams, one per slab
    e = 0.14  # steel margin
    d = W / 2
    for (x0, x1, ya, yb) in ((-d, d, y1, d), (-d, d, -d, y0), (-d, -wx, y0, y1), (wx, d, y0, y1)):
        panel = m.box((x1 - x0 - 2 * e, yb - ya - 2 * e, 0.03), ((x0 + x1) / 2, (ya + yb) / 2, ROOF + 0.01),
                      p["paint"], 0.012)
        if yb <= y0 + 0.01:
            m.front.append(panel)
    for x in (-0.9, 0.9):  # vent grilles on the north panel
        for k in range(4):
            m.box((0.5, 0.035, 0.02), (x, 1.1 + 0.09 * k, ROOF + 0.035), p["dark_steel"], 0.004)
    # trim lip round the well
    for x, y, sx, sy in ((0, y1 + 0.04, WELL[0] + 0.16, 0.08), (0, y0 - 0.04, WELL[0] + 0.16, 0.08),
                         (-wx - 0.04, WELL_Y, 0.08, WELL[1]), (wx + 0.04, WELL_Y, 0.08, WELL[1])):
        lip = m.box((sx, sy, 0.05), (x, y, ROOF + 0.02), p["trim"] if t >= 2 else p["dark_steel"], 0.01)
        if y < WELL_Y - 0.1:
            m.front.append(lip)
    # hazard band on the south lip
    m.front.append(m.box((WELL[0] - 0.1, 0.1, 0.02), (0, y0 - 0.17, ROOF + 0.005), p["hazard"], 0.005))
    # the well: dark walls, a landing pad with a ring of lights
    m.pit.append(m.box((WELL[0], 0.04, top - FLOOR), (0, y1 - 0.02, (FLOOR + top) / 2), p["dark_steel"], 0.005))
    m.pit.append(m.box((WELL[0] - 0.04, WELL[1] - 0.04, 0.04), (0, WELL_Y, FLOOR), p["dark_steel"], 0.01))
    m.pit.append(m.cyl(0.42, 0.03, (0, WELL_Y, FLOOR + 0.03), p["concrete"], vertices=40))
    m.pit.append(m.torus(0.44, 0.02, (0, WELL_Y, FLOOR + 0.04), p["paint"]))
    m.pit.append(m.box((0.5, 0.06, 0.012), (0, WELL_Y, FLOOR + 0.05), p["hazard"], 0.0))
    if t >= 3:  # lamps round the well opening
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.sphere(0.035, (sx * (wx + 0.04), WELL_Y + sy * (wy - 0.05), ROOF + 0.05), p["light"])
    # front face (south): painted bays, the hangar hatch, lights; the circuit connector sits at x 0.58
    fy = -W / 2
    for x in (-1.05, 1.05):
        m.box((0.9, 0.04, 0.5), (x, fy - 0.01, 0.5), p["paint"], 0.015)
    m.box((0.9, 0.06, 0.6), (-0.1, fy - 0.02, 0.45), p["dark_steel"], 0.02)  # hangar hatch
    for k in range(4):
        m.box((0.84, 0.02, 0.03), (-0.1, fy - 0.055, 0.25 + 0.12 * k), p["steel"], 0.005)
    m.box((0.9, 0.07, 0.05), (-0.1, fy - 0.03, 0.78), p["hazard"], 0.01)
    m.status_lights([(-1.3, fy - 0.03, 0.82), (1.3, fy - 0.03, 0.82), (-0.8, fy - 0.03, 0.82)])
    # side vents (east face)
    for k in range(5):
        m.box((0.03, 0.5, 0.05), (W / 2 + 0.01, -0.6, 0.35 + 0.09 * k), p["dark_steel"], 0.005)
    # charging masts on the roof corners (charging_offsets +-1.5, +-1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.42, sy * 1.0
            m.cyl(0.13, 0.08, (x, y, ROOF + 0.04), p["dark_steel"], vertices=24)
            m.cyl(0.045, 0.32, (x, y, ROOF + 0.2), p["steel"], vertices=16)
            for k in range(3):
                m.torus(0.07, 0.016, (x, y, ROOF + 0.14 + 0.07 * k), p["copper"])
            m.sphere(0.06, (x, y, ROOF + 0.4), p["light"])
            if t >= 6:
                m.crystals((x, y, ROOF + 0.42), count=3, size=0.22, seed=int(7 + sx + 3 * sy))
    # sensor mast at the north-west corner: the head turns (base_animation)
    mx, my = MAST
    m.box((0.36, 0.36, 0.2), (mx, my, ROOF + 0.1), p["frame"], 0.02)
    m.cyl(0.07, 0.8, (mx, my, ROOF + 0.6), p["steel"], vertices=16)
    for k in range(3):
        m.rod((mx + 0.14 * math.cos(2.1 * k), my + 0.14 * math.sin(2.1 * k), ROOF + 0.2), (mx, my, ROOF + 0.75),
              0.015, p["dark_steel"], vertices=8)
    m.cyl(0.11, 0.05, (mx, my, ROOF + 1.0), p["trim"], vertices=20)
    if t >= 6:
        m.core((mx, my, ROOF + 0.32), r=0.09)
    # tier equipment
    m.corner_brackets(W, W, 0.15, ROOF)
    if t >= 2:  # straps round the outside only (the kit's straps would cross the well)
        band(m, 0.3, p["trim"], 0.06)
        band(m, ROOF - 0.2, p["trim"], 0.06)
    if t >= 3:
        for x in (-1.05, 1.05):
            m.sight_port((x, fy - 0.02, 0.5), r=0.1)
    if t >= 4:
        m.armour(2.2, 0.5, (W / 2, 0.45, 0.55), facing=(1, 0, 0))
        m.fins(-1.4, 1.4, W / 2 - 0.08, 0.2, 0.8, count=10, facing=(0, 1, 0))
    if t >= 5:
        band(m, ROOF - 0.03, p["gold"], 0.035)
    if t >= 5:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.conduits([[(sx * (wx + 0.12), WELL_Y + sy * 0.3, ROOF + 0.03), (sx * 1.3, sy * 1.0, ROOF + 0.03)]],
                           r=0.028)
    # turning sensor head and its lamp
    head = m.spin("antenna", ANTENNA_FRAMES, turns=0.5, location=(mx, my, ROOF + 1.05))
    with m.under(head):
        arms = 2 if t < 4 else 4
        m.cyl(0.06, 0.12, (0, 0, 0.04), p["dark_steel"], vertices=16)
        for k in range(arms):
            a = 2 * math.pi * k / arms
            m.box((0.42, 0.05, 0.04), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.08), p["paint"], 0.01,
                  rotation=(0, 0, a))
            m.box((0.04, 0.12, 0.12), (0.42 * math.cos(a), 0.42 * math.sin(a), 0.08), p["frame"], 0.01,
                  rotation=(0, 0, a))
    m.lamp = m.sphere(0.06, (mx, my, ROOF + 1.24), p["light"])
    m.cyl(0.02, 0.1, (mx, my, ROOF + 1.15), p["steel"], vertices=8)
    # door leaves (closed in the model): north and south halves of the well
    m.doors = {}
    for name, sy in (("door_up", 1), ("door_down", -1)):
        group = m.empty(name, location=(0, 0, 0))
        with m.under(group):
            yc = WELL_Y + sy * wy / 2
            m.box((WELL[0] + 0.04, wy, 0.06), (0, yc, top + 0.06), p["steel"], 0.012)
            m.box((WELL[0] - 0.3, wy - 0.16, 0.02), (0, yc + sy * 0.03, top + 0.095), p["paint"], 0.006)
            m.box((WELL[0] - 0.2, 0.05, 0.02), (0, WELL_Y + sy * 0.05, top + 0.1), p["hazard"], 0.004)
            for k in range(3):
                m.box((0.04, wy - 0.12, 0.02), (-0.4 + 0.4 * k, yc, top + 0.1), p["steel"], 0.004)
        m.doors[name] = (group, sy)


def band(m, z, mat, h):
    """A band round the four outer faces at height z."""
    d = W / 2 + 0.02
    for sx, sy, size in ((0, 1, (2 * d + 0.04, 0.04, h)), (0, -1, (2 * d + 0.04, 0.04, h)),
                         (1, 0, (0.04, 2 * d, h)), (-1, 0, (0.04, 2 * d, h))):
        m.box(size, (sx * d, sy * d, z), mat, 0.01)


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
                                      bounds=(-0.78, -(WELL_Y - WELL[1] / 2 + ROOF) - 0.02, 0.78, 0.3)),
    }
    for name, (group, sy) in m.doors.items():
        def pose(k, group=group, sy=sy):
            t = k / (DOOR_FRAMES - 1)
            t = t * t * (3 - 2 * t)
            group.location = (0, sy * (WELL[1] / 2 + 0.04) * t, -0.035 * min(1, 4 * t))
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


FAMILY = {"key": "roboport", "build": build, "render": render, "icon_view": (20, 45), "height": 0.6}
