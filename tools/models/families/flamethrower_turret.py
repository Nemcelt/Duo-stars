"""Flamethrower turret (2x3, 8 base directions): a skid with a fuel tank
across the back (the two fuel inlets on its ends, at the prototype's pipe
connections), a pump block in front carrying the gun ring, and a low armoured
cupola whose long nozzle lies down when folded and tilts up to fire.

Tiers are rendered for the vanilla building only (tier 1, no line).

Renders, under build/families/flamethrower-turret/1/:
  base-<k>-<pass>.png      the base in direction k of 8 (0 = north, clockwise)
  led-<k>-glow.png         its fuel lamp alone (the fuel indicator)
  gun-<i>-<pass>.png       the gun in direction i of 64, ready to fire
  hot-<i>-glow.png         the nozzle glowing while it fires
  ext-<k>-<f>-<pass>.png   frame f of the gun rising, aiming along base direction k
frames.json gives the parts, the gun mount per direction (screen shift) and
the nozzle tip per gun pose (the muzzle flame positions).
"""

import math

from families import gun_turret as turret

kit = turret.kit
DIRS8 = ("north", "north_east", "east", "south_east", "south", "south_west", "west", "north_west")
GUN = 64
EXT = 8  # frames of the gun rising
PIVOT = 0.52  # top of the gun ring
MOUNT = 0.25  # gun ring ahead of the centre
FOLDED, READY = (-0.18, -0.2), (0.42, 0.0)  # nozzle (pitch, slide) folded and ready
NOZZLE = 0.84  # nozzle tip ahead of the pitch hinge


def tank_base(m):
    p, t = m.p, m.tier
    # skid: two beams and cross members
    for sx in (-1, 1):
        m.box((0.16, 2.72, 0.12), (sx * 0.62, 0, 0.06), p["dark_steel"], 0.02)
    for y in (-1.15, 0.0, 1.15):
        m.box((1.3, 0.14, 0.08), (0, y, 0.08), p["frame"], 0.015)
    # fuel tank across the back, its ends at the inlets
    y = -0.85
    m.cyl(0.4, 1.36, (0, y, 0.5), p["paint"], axis="x", vertices=40)
    for sx in (-1, 1):
        m.sphere(0.4, (sx * 0.68, y, 0.5), p["paint"], scale=(0.3, 1, 1))
        m.box((0.1, 0.5, 0.3), (sx * 0.5, y, 0.17), p["frame"], 0.02)  # saddles
    for x in (-0.35, 0.35):
        m.cyl(0.41, 0.06, (x, y, 0.5), p["trim"] if t >= 2 else p["frame"], axis="x", vertices=40)
    m.cyl(0.1, 0.06, (0.15, y, 0.92), p["frame"], vertices=16)  # filler cap
    m.box((0.5, 0.06, 0.12), (0, y - 0.4, 0.5), p["hazard"], 0.01)
    # pump block in front, gun ring on top
    m.box((1.3, 1.3, 0.4), (0, 0.42, 0.28), p["frame"], 0.05)
    m.box((1.34, 1.0, 0.06), (0, 0.42, 0.42), p["dark_steel"], 0.02)
    m.box((1.0, 0.05, 0.18), (0, 1.08, 0.26), p["paint"], 0.012)
    m.box((0.7, 0.06, 0.05), (0, 1.09, 0.4), p["hazard"], 0.01)
    m.cyl(0.46, 0.08, (0, MOUNT, 0.47), p["dark_steel"], vertices=48)
    m.torus(0.46, 0.022, (0, MOUNT, 0.51), p["trim"] if t >= 2 else p["steel"])
    # fuel lines from the tank to the pump
    for sx in (-1, 1):
        m.pipe_path([(sx * 0.3, -0.55, 0.62), (sx * 0.3, -0.2, 0.62), (sx * 0.3, -0.12, 0.42)], 0.05, p["pipe"])
    # the fuel lamp, front right
    m.cyl(0.06, 0.04, (0.5, 1.08, 0.36), p["dark_steel"], axis="y", vertices=16)
    led = m.empty("led", m.flame["base"])
    with m.under(led):
        m.sphere(0.04, (0.5, 1.1, 0.36), m.p["led"], scale=(1, 0.6, 1))
    m.flame["led"] = led
    # tier equipment
    if t >= 2:
        for sx in (-1, 1):
            m.rivets((sx * 0.62, -1.3, 0.125), (sx * 0.62, 1.3, 0.125), 7, (0, 0, 1))
        for sx in (-1, 1):
            for sy in (-0.2, 1.04):
                m.box((0.06, 0.2, 0.38), (sx * 0.66, sy, 0.28), p["trim"], 0.01)
    if t >= 3:
        m.status_lights([(x, 1.1, 0.24) for x in (-0.3, 0.3)], r=0.035)
        m.sight_port((0.0, -1.27, 0.55), r=0.08)
    if t >= 4:
        for sx in (-1, 1):
            m.armour(1.0, 0.3, (sx * 0.65, 0.42, 0.26), facing=(sx, 0, 0))
        for x in (-0.3, -0.15, 0.0, 0.15, 0.3):  # radiator fins on the tank top
            m.box((0.03, 0.3, 0.12), (x, -0.85, 0.93), p["titanium"], 0.005)
    if t >= 5:
        m.box((1.34, 1.34, 0.03), (0, 0.42, 0.455), p["gold"], 0.008)
    if t >= 6:
        m.crystals((-0.45, 0.95, 0.45), count=3, size=0.2, seed=4)


def gun(m, head):
    """The gun around its ring (origin at the ring top), aiming north; the
    nozzle hinge group is returned (pitch about x, slide along y)."""
    p, t = m.p, m.tier
    with m.under(head):
        m.cyl(0.42, 0.06, (0, 0, 0.03), p["frame"], vertices=40)
        # cupola: a low dome with a painted band and a hatch
        m.lathe([(0.38, 0.0), (0.38, 0.12), (0.34, 0.22), (0.24, 0.3), (0.0, 0.32)], (0, -0.04, 0.04), p["dark_steel"],
                n=40, cap_top=False)
        m.cyl(0.385, 0.06, (0, -0.04, 0.12), p["paint"], vertices=40)
        m.cyl(0.13, 0.04, (-0.08, -0.12, 0.36), p["frame"], vertices=20)
        # fuel drum at the back of the cupola
        m.cyl(0.13, 0.38, (0, -0.42, 0.18), p["paint_dark"], axis="x", vertices=24)
        m.cyl(0.135, 0.03, (0.12, -0.42, 0.18), p["frame"], axis="x", vertices=24)
        m.cyl(0.135, 0.03, (-0.12, -0.42, 0.18), p["frame"], axis="x", vertices=24)
        # hinge cheeks
        for sx in (-1, 1):
            m.box((0.06, 0.26, 0.22), (sx * 0.16, 0.24, 0.22), p["frame"], 0.02)
        if t >= 3:
            m.status_lights([(x, -0.56, 0.2) for x in (-0.06, 0.06)], r=0.025)
    hinge = m.empty("hinge", head, location=(0, 0.24, 0.24))
    with m.under(hinge):
        m.cyl(0.07, 0.3, (0, 0, 0), p["dark_steel"], axis="x", vertices=20)
        m.cyl(0.085, 0.42, (0, 0.24, 0), p["steel"], axis="y", vertices=24)  # barrel
        for y in (0.12, 0.2, 0.28, 0.36):
            m.cyl(0.1, 0.025, (0, y, 0), p["dark_steel"], axis="y", vertices=24)
        m.cyl(0.06, 0.22, (0, 0.56, 0), p["frame"], axis="y", vertices=20)
        m.cone(0.07, 0.11, 0.14, (0, 0.74, 0), p["dark_steel"], rotation=(-math.pi / 2, 0, 0), vertices=24)
        m.cyl(0.05, 0.02, (0, 0.81, 0), p["black"], axis="y", vertices=16, bevel=0)
        # pilot light under the tip, hoses along the barrel
        m.cyl(0.018, 0.14, (0, 0.7, -0.09), p["steel"], axis="y", vertices=10)
        m.sphere(0.03, (0, 0.78, -0.09), m.p["pilot"])
        m.pipe_path([(0.1, 0.0, 0.06), (0.11, 0.3, 0.07), (0.07, 0.55, 0.05)], 0.025, p["rubber"])
        if t >= 2:
            m.cyl(0.09, 0.03, (0, 0.47, 0), p["trim"], axis="y", vertices=24)
        m.point("tip", (0, NOZZLE, 0))
    hot = m.empty("hot", hinge)
    with m.under(hot):  # drawn only in the firing glow
        m.cyl(0.115, 0.15, (0, 0.74, 0), m.p["hot"], axis="y", vertices=24)
        m.cyl(0.07, 0.24, (0, 0.56, 0), m.p["hot"], axis="y", vertices=20)
    m.flame["hot"] = hot
    return hinge


def inlets(m):
    """Fuel inlets of each base direction, at the prototype's pipe
    connections (cardinal: positions; diagonal: alt positions)."""
    p = m.p
    # model space (y north): (position, outward direction) for north and north-east
    cardinal = [((-0.5, -1.0), (-1, 0)), ((0.5, -1.0), (1, 0))]
    diagonal = [((-1.0, 0.0), (-1, 0)), ((0.0, -1.0), (0, -1))]
    groups = []
    for k in range(8):
        group = m.empty(f"inlet-{k}")
        quarter = k // 2
        with m.under(group):
            for (x, y), (dx, dy) in (cardinal if k % 2 == 0 else diagonal):
                for _ in range(quarter):  # a quarter turn clockwise
                    x, y, dx, dy = y, -x, dy, -dx
                end = (x + dx * 0.5, y + dy * 0.5)
                start = (x - dx * 0.25, y - dy * 0.25) if k % 2 == 0 else (x - dx * 0.1, y - dy * 0.1)
                m.rod((start[0], start[1], 0.34), (end[0] - dx * 0.03, end[1] - dy * 0.03, 0.34), 0.11, p["pipe"])
                axis = "x" if dx else "y"
                m.cyl(0.16, 0.06, (end[0] - dx * 0.06, end[1] - dy * 0.06, 0.34), p["frame"], axis=axis, vertices=24)
                m.cyl(0.13, 0.4, (x - dx * 0.1, y - dy * 0.1, 0.2), p["dark_steel"], vertices=16)  # stand
        groups.append(group)
    return groups


def build(m):
    p = m.p
    material = kit.H["material"]
    p["led"] = material("fam_fuel_led", (0.2, 0.2, 0.18), 0.0, 0.3, glow=(1.0, 0.95, 0.85), cold=(0.25, 0.24, 0.22))
    p["pilot"] = material("fam_pilot", (0.2, 0.1, 0.05), 0.0, 0.3, glow=(0.3, 0.6, 1.0), cold=(0.15, 0.12, 0.1))
    p["hot"] = material("fam_hot_nozzle", (0.2, 0.05, 0.0), 0.0, 0.5, glow=(1.0, 0.42, 0.08), cold=(0.2, 0.05, 0.0))
    m.flame = {}
    base = m.flame["base"] = m.empty("base")
    with m.under(base):
        tank_base(m)
    m.flame["inlets"] = inlets(m)
    head = m.empty("gun", location=(0, MOUNT, PIVOT))
    hinge = gun(m, head)
    m.flame.update(base=base, head=head, hinge=hinge)
    pose(m, READY)
    head.rotation_euler = (0, 0, -2 * math.pi * 24 / GUN)  # icon: aiming to the front right
    for group in m.flame["inlets"][1:] + [m.flame["hot"]]:
        for obj in kit.descendants(group):
            obj.hide_render = True


def pose(m, state):
    pitch, slide = state
    m.flame["hinge"].rotation_euler = (pitch, 0, 0)
    m.flame["hinge"].location = (0, 0.24 + slide, 0.24)


def between(f):
    t = turret.ease(f, EXT)
    return tuple(a + (b - a) * t for a, b in zip(FOLDED, READY))


def tip_screen(m):
    """Screen point of the nozzle tip from the gun ring's ground point."""
    import bpy
    bpy.context.view_layer.update()
    world = m.flame["hinge"].matrix_world @ m.points["tip"]
    ground = m.flame["head"].matrix_world.to_translation()
    ground.z = 0
    sx, sy = kit.screen_point(world)
    gx, gy = kit.screen_point(ground)
    return [round(sx - gx, 4), round(sy - gy, 4)]


def render(stage, m):
    f = m.flame
    base, head, hot = f["base"], f["head"], f["hot"]
    base_meshes = kit.descendants(base)
    led_meshes = kit.descendants(f["led"])
    hot_meshes = kit.descendants(hot)
    gun_meshes = [o for o in kit.descendants(head) if o not in hot_meshes]
    bodies = [[o for o in base_meshes if o not in led_meshes] + kit.descendants(f["inlets"][k]) for k in range(8)]
    lit_body = [led_meshes + b for b in bodies]

    # base: one frame size over the 8 directions
    def base_pose(k):
        def apply():
            base.rotation_euler = (0, 0, -k * math.pi / 4)
        return apply

    bounds = {"base": None, "base-shade": None, "led": None}
    for k in range(8):
        base_pose(k)()
        for name, objs, shadow in (("base", lit_body[k], False), ("base-shade", lit_body[k], True),
                                   ("led", led_meshes, False)):
            bounds[name] = kit.union(bounds[name], world_bounds(objs, shadow))
    base.rotation_euler = (0, 0, 0)
    fr = {"base": kit.fit(bounds["base"], kit.MARGIN), "base-shade": kit.fit(bounds["base-shade"], kit.MARGIN + 10),
          "led": kit.fit(bounds["led"], kit.GLOW_MARGIN)}

    # gun at the centre (the mount shift is added in Lua per direction)
    head.location = (0, 0, PIVOT)
    points = turret.group_points(head)

    def gun_pose(i, state):
        def apply():
            head.rotation_euler = (0, 0, -2 * math.pi * i / GUN)
            pose(m, state)
        return apply

    guns = [gun_pose(i, READY) for i in range(GUN)]
    exts = [gun_pose(k * GUN // 8, between(e)) for k in range(8) for e in range(EXT)]
    fr["gun"] = turret.frames_over(points, head, guns, False, kit.GLOW_MARGIN)
    fr["gun-shade"] = turret.frames_over(points, head, guns, True, kit.MARGIN + 10)
    fr["ext"] = turret.frames_over(points, head, exts, False, kit.GLOW_MARGIN)
    fr["ext-shade"] = turret.frames_over(points, head, exts, True, kit.MARGIN + 10)

    stage.fit_turn = base  # the base turns, not the root: the box turns with it
    for k in range(8):
        base_pose(k)()
        stage.shoot(f"base-{k}-color", fr["base"], "color", lit_body[k])
        stage.shoot(f"base-{k}-glow", fr["base"], "glow", bodies[k])
        stage.shoot(f"base-{k}-shadow", fr["base-shade"], "shadow", lit_body[k])
        stage.shoot(f"led-{k}-glow", fr["led"], "glow", led_meshes, holdout=bodies[k])
    base.rotation_euler = (0, 0, 0)
    stage.fit_turn = None
    stage.fit_offset = 0
    muzzle = {"prepared": [], "extension": []}
    for i, apply in enumerate(guns):
        apply()
        stage.shoot(f"gun-{i}-color", fr["gun"], "color", gun_meshes, samples=64)
        stage.shoot(f"gun-{i}-glow", fr["gun"], "glow", gun_meshes)
        stage.shoot(f"gun-{i}-shadow", fr["gun-shade"], "shadow", gun_meshes)
        stage.shoot(f"hot-{i}-glow", fr["gun"], "glow", hot_meshes, holdout=gun_meshes)
        muzzle["prepared"].append(tip_screen(m))
    for n, apply in enumerate(exts):
        apply()
        k, e = divmod(n, EXT)
        if e == 0:
            muzzle["extension"].append([])
        stage.shoot(f"ext-{k}-{e}-color", fr["ext"], "color", gun_meshes, samples=64)
        stage.shoot(f"ext-{k}-{e}-glow", fr["ext"], "glow", gun_meshes)
        stage.shoot(f"ext-{k}-{e}-shadow", fr["ext-shade"], "shadow", gun_meshes)
        muzzle["extension"][k].append(tip_screen(m))

    part = turret.part
    files8 = [f"base-{k}" for k in range(8)]
    gun_files = [f"gun-{i}" for i in range(GUN)]
    ext_files = [f"ext-{k}-{e}" for k in range(8) for e in range(EXT)]
    parts = {
        "base": part(files8, fr["base"], ["color", "glow"], 8),
        "base-shade": part(files8, fr["base-shade"], ["shadow"], 8),
        "led": part([f"led-{k}" for k in range(8)], fr["led"], ["glow"], 8),
        "gun": part(gun_files, fr["gun"], ["color", "glow"], 8),
        "gun-shade": part(gun_files, fr["gun-shade"], ["shadow"], 8),
        "hot": part([f"hot-{i}" for i in range(GUN)], fr["gun"], ["glow"], 8),
        "ext": part(ext_files, fr["ext"], ["color", "glow"], EXT),
        "ext-shade": part(ext_files, fr["ext-shade"], ["shadow"], EXT),
    }
    mount = {}
    for k, name in enumerate(DIRS8):
        a = k * math.pi / 4
        mount[name] = [round(MOUNT * math.sin(a) * 64) / 64, round(-MOUNT * math.cos(a) * 64) / 64]
    return {"parts": parts, "mount": mount, "muzzle": muzzle, "extension_frames": EXT, "directions": DIRS8}


def world_bounds(objects, shadow):
    """Screen bounds of `objects` as they are posed."""
    import bpy
    bpy.context.view_layer.update()
    point = kit.shadow_point if shadow else kit.screen_point
    return kit.extent(point(v) for v in kit.vertices(objects))


FAMILY = {"key": "flamethrower-turret", "build": build, "render": render, "tiers": [1], "icon_view": (0, 45)}


# ---------------------------------------------------------------- preview (no Blender)

def draw_direction(key, info, k, gun_dir=None, extension=None, firing=False):
    """Base direction k with the gun aiming `gun_dir` of 64 (default: along
    the base), or the rising gun at frame `extension`."""
    parts = info["parts"]
    mount = info["mount"][DIRS8[k]]
    c = turret.Canvas(288, 320, (144, 180))
    cell = turret.cell

    def at(entry):
        return [entry["shift"][0] + mount[0], entry["shift"][1] + mount[1]]

    c.shadow(cell(key, 1, "base-shade", parts["base-shade"], k, "shadow"), parts["base-shade"]["shift"])
    if extension is None:
        i = gun_dir if gun_dir is not None else k * 8
        c.shadow(cell(key, 1, "gun-shade", parts["gun-shade"], i, "shadow"), at(parts["gun-shade"]))
    else:
        i = k * EXT + extension
        c.shadow(cell(key, 1, "ext-shade", parts["ext-shade"], i, "shadow"), at(parts["ext-shade"]))
    c.flush()
    c.sprite(cell(key, 1, "base", parts["base"], k), parts["base"]["shift"])
    c.glow(cell(key, 1, "base", parts["base"], k, "glow"), parts["base"]["shift"])
    c.glow(cell(key, 1, "led", parts["led"], k, "glow"), parts["led"]["shift"])
    name = "gun" if extension is None else "ext"
    c.sprite(cell(key, 1, name, parts[name], i), at(parts[name]))
    c.glow(cell(key, 1, name, parts[name], i, "glow"), at(parts[name]))
    if firing:
        c.glow(cell(key, 1, "hot", parts["hot"], i, "glow"), at(parts["hot"]))
    return c.image()


if __name__ == "__main__":
    import os
    info = turret.sheets("flamethrower-turret")[1]
    key = "flamethrower-turret"
    images = [draw_direction(key, info, k) for k in range(8)]
    images += [draw_direction(key, info, 0, extension=0), draw_direction(key, info, 4, gun_dir=24, firing=True)]
    labels = list(DIRS8) + ["north, folded", "south, firing SE"]
    print("preview:", turret.strip(images, labels, os.path.join(turret.BUILD, key, "preview.png")))
