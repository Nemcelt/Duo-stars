"""Rocket silo (9x9, no tiers): a raised launch deck around an elliptical
launch pit, closed by two heavy door slabs that slide under the deck; a
service gantry at the back with two towers and a bridge; three clamp arms
on the pit rim that rise to hold the rocket; machinery on the deck (the
rocket part assembler at the front right, the pump motor and the filter
drum at the back left, the satellite turbine on the front skirt, a drone
door on the north-east hangar).

Parts (FAMILY["render"]), each a vanilla rocket silo sprite:
  base         base_day_sprite (everything drawn under the rocket)
  front        base_front_sprite (the deck in front of the pit, over the rocket)
  shadow       shadow_sprite
  hole, hole-light   the pit shaft (hole_sprite, glow: hole_light_sprite)
  door-back, door-front   the two door slabs, closed
  pit-shadow   rocket_shadow_overlay_sprite (dark mouth, tinted)
  pit-glow     rocket_glow_overlay_sprite (the lit shaft at launch)
  red-light    one warning lamp, at the vanilla red light positions
  arm-back, arm-right, arm-front   ARM_FRAMES frames, folded to raised
  turbine      satellite_animation
  drone-door   robot_door animation
  crafting, crafting-light, engine, filter   working visualisations
The rocket itself (rocket-silo-rocket) and its effects (flame, smoke,
glare) are not part of this family.
"""

import math
import random

from families import boiler

DECK_Z = 0.9
PIT = (-0.16, -1.4, 2.1, 1.75)  # pit centre x, y and half axes: screen hole box (+-2.75, -1.15..2.25)
ARM_FRAMES = 32
FRAMES = 16
TURBINE = 32
DRONE = 16
# vanilla red light screen positions
RED_BACK = [(1.34375, -1.09375), (2.3125, -0.4375), (2.65625, 0.53125), (-2.65625, 0.53125), (-2.3125, -0.4375),
            (-1.34375, -1.09375), (0, -1.375)]
RED_FRONT = [(2.3125, 1.4375), (1.34375, 2.03125), (0, 2.375), (-2.3125, 1.4375)]
ARMS = {"arm-back": (-1.7, 0.55), "arm-right": (2.95, -1.55), "arm-front": (-1.75, -3.25)}


def mat(name, color, metallic, roughness, **kw):
    return boiler.kit().H["material"](name, color, metallic, roughness, **kw)


def ellipse(m, rx, ry, depth, location, material, vertices=64):
    obj = m.cyl(rx, depth, location, material, vertices=vertices)
    obj.scale = (1, ry / rx, 1)
    return obj


def ellipse_ring(m, rx, ry, minor, location, material):
    obj = m.torus(rx, minor, location, material)
    obj.scale = (1, ry / rx, 1)
    return obj


def on_deck(sx, sy, z):
    """Model point at height z drawn at screen point (sx, sy)."""
    return (sx, -sy - z, z)


def build(m):
    p = m.p
    g = m.groups = {}
    cx, cy, rx, ry = PIT
    concrete = p["concrete"]
    lamp = mat("rs_lamp", (0.3, 0.06, 0.04), 0.0, 0.3, glow=(1.0, 0.18, 0.1), cold=(0.32, 0.08, 0.05))
    # deck: a slab with an elliptical cut-out (four slabs and filled corners)
    g["front"] = m.empty("front")
    g["base"] = m.empty("base")
    with m.under(g["base"]):
        y_n = cy + ry
        m.box((8.4, 4.2 - y_n, DECK_Z), (0, (4.2 + y_n) / 2, DECK_Z / 2), concrete, 0.04)
        for sx in (-1, 1):
            x0 = cx + sx * rx
            w = 4.2 - abs(x0)
            m.box((w, 2 * ry, DECK_Z), (sx * (4.2 - w / 2), cy, DECK_Z / 2), concrete, 0.03)
        # fill the corners between the ellipse and the rectangle (wedges of a ring)
        n = 24
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            am = (a0 + a1) / 2
            if math.sin(am) < -0.2:
                continue  # the south side belongs to the front
            r = 1.0
            x = cx + (rx + r / 2) * math.cos(am)
            y = cy + (ry + r / 2) * math.sin(am)
            m.box((r, 2 * math.pi * rx / n + 0.1, DECK_Z), (x, y, DECK_Z / 2), concrete, 0.0,
                  rotation=(0, 0, am))
        ellipse_ring(m, rx + 0.12, ry + 0.12, 0.12, (cx, cy, DECK_Z), p["hazard"])
        ellipse_ring(m, rx + 0.32, ry + 0.32, 0.05, (cx, cy, DECK_Z + 0.02), p["trim"])
        # warning lamps on the rim (vanilla positions)
        for sx, sy in RED_BACK:
            x, y, z = on_deck(sx, sy, DECK_Z + 0.06)
            m.cyl(0.09, 0.06, (x, y, DECK_Z + 0.03), p["dark_steel"], vertices=16)
        # service gantry: two towers and a bridge at the back
        for sx in (-1, 1):
            tx, ty = sx * 3.25, 2.6
            m.box((1.2, 1.3, 3.4), (tx, ty, DECK_Z + 1.7), p["frame"], 0.05)
            m.box((1.24, 1.34, 0.1), (tx, ty, DECK_Z + 3.45), p["dark_steel"], 0.02)
            for k in range(6):
                m.box((1.22, 0.04, 0.08), (tx, ty - 0.66, DECK_Z + 0.4 + k * 0.5), p["paint"], 0.01)
            m.box((0.5, 0.05, 2.6), (tx - sx * 0.25, ty - 0.67, DECK_Z + 1.6), p["dark_steel"], 0.01)
            m.cyl(0.04, 0.8, (tx, ty + 0.3, DECK_Z + 3.9), p["steel"], vertices=8)
            m.sphere(0.06, (tx, ty + 0.3, DECK_Z + 4.32), lamp)
        for k in range(2):
            z = DECK_Z + 2.6 + k * 0.7
            m.box((5.3, 0.14, 0.14), (0, 2.25, z), p["frame"], 0.02)
        for k in range(8):
            x = -2.5 + k * 0.7
            m.rod((x, 2.25, DECK_Z + 2.6), (x + 0.7, 2.25, DECK_Z + 3.3), 0.035, p["steel"])
        m.box((5.3, 0.6, 0.08), (0, 2.45, DECK_Z + 3.34), p["dark_steel"], 0.02)  # bridge walkway
        m.box((5.3, 0.05, 0.25), (0, 2.15, DECK_Z + 3.5), p["hazard"], 0.005)
        # north-east hangar with the drone door, north-west machinery
        m.box((1.5, 1.2, 0.35), (3.55, 0.75, DECK_Z + 0.17), p["frame"], 0.04)
        m.box((1.52, 1.22, 0.04), (3.55, 0.75, DECK_Z + 0.36), p["dark_steel"], 0.01)
        dx, dy, dz = on_deck(3.734375, -3.875, DECK_Z + 0.36)
        g["drone_at"] = (dx, dy, dz)
        m.box((0.6, 0.5, 0.03), (dx, dy, dz + 0.01), mat("rs_shaft", (0.04, 0.04, 0.05), 0.4, 0.6), 0.004)
        ex, ey, ez = on_deck(-2.78125, -3.25, DECK_Z + 0.3)
        g["engine_at"] = (ex, ey, DECK_Z + 0.3)
        m.box((1.2, 1.0, 0.3), (ex, ey, DECK_Z + 0.15), p["frame"], 0.03)
        m.cyl(0.42, 0.08, (ex, ey, DECK_Z + 0.32), p["dark_steel"], vertices=32)
        m.cyl(0.36, 0.02, (ex, ey, DECK_Z + 0.33), p["black"], vertices=32)
        fx, fy, fz = on_deck(-2.890625, -2.15625, DECK_Z + 0.35)
        g["filter_at"] = (fx, fy, DECK_Z + 0.35)
        for sy in (-1, 1):
            m.box((0.12, 0.2, 0.5), (fx, fy + sy * 0.45, DECK_Z + 0.25), p["frame"], 0.02)
        # pipes and cable trays on the deck
        m.pipe_path([(-3.9, 2.0, DECK_Z + 0.12), (-3.9, -2.2, DECK_Z + 0.12), (-3.2, -3.0, DECK_Z + 0.12)], 0.09,
                    p["pipe"])
        m.pipe_path([(3.95, 0.0, DECK_Z + 0.12), (3.95, -2.4, DECK_Z + 0.12)], 0.09, p["pipe"])
        for sx in (-1, 1):  # deck skirts (east, west)
            m.box((0.1, 8.0, 0.5), (sx * 4.22, 0, 0.3), p["paint"], 0.01)
    # the front: the deck south of the pit, its rim and the front machinery
    with m.under(g["front"]):
        y_s = cy - ry
        m.box((8.4, y_s + 4.2, DECK_Z), (0, (y_s - 4.2) / 2, DECK_Z / 2), concrete, 0.04)
        n = 24
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            am = (a0 + a1) / 2
            if math.sin(am) >= -0.2:
                continue
            r = 1.0
            x = cx + (rx + r / 2) * math.cos(am)
            y = cy + (ry + r / 2) * math.sin(am)
            m.box((r, 2 * math.pi * rx / n + 0.1, DECK_Z), (x, y, DECK_Z / 2), concrete, 0.0, rotation=(0, 0, am))
        # the front half of the rim, again (drawn over the rocket)
        for k in range(n):
            am = 2 * math.pi * (k + 0.5) / n
            if math.sin(am) >= 0:
                continue
            x = cx + (rx + 0.12) * math.cos(am)
            y = cy + (ry + 0.12) * math.sin(am)
            m.box((0.24, 2 * math.pi * rx / n * 0.9, 0.12), (x, y, DECK_Z), p["hazard"], 0.01, rotation=(0, 0, am))
        for sx, sy in RED_FRONT:
            x, y, z = on_deck(sx, sy, DECK_Z + 0.06)
            m.cyl(0.09, 0.06, (x, y, DECK_Z + 0.03), p["dark_steel"], vertices=16)
        m.box((8.4, 0.1, 0.6), (0, -4.22, 0.32), p["paint"], 0.01)  # front skirt
        m.rivets((-4.0, -4.28, 0.55), (4.0, -4.28, 0.55), 25, (0, -1, 0), p["steel"], r=0.018)
        # the rocket part assembler (front right)
        ax, ay, az = on_deck(2.59375, 2.5625, DECK_Z + 0.5)
        g["crafting_at"] = (ax, ay, DECK_Z + 0.4)
        m.box((1.6, 1.2, 0.5), (ax, ay, DECK_Z + 0.25), p["frame"], 0.04)
        m.box((1.2, 0.9, 0.04), (ax, ay, DECK_Z + 0.51), mat("rs_shaft", (0.04, 0.04, 0.05), 0.4, 0.6), 0.004)
        m.box((1.62, 0.08, 0.1), (ax, ay - 0.6, DECK_Z + 0.5), p["hazard"], 0.01)
        # the satellite turbine housing on the front skirt (south-west)
        tx, ty, tz = on_deck(-3.109375, 3.484375, 0.4)
        g["turbine_at"] = (tx, -4.28, 0.42)
        m.box((0.7, 0.2, 0.62), (tx, -4.22, 0.4), p["dark_steel"], 0.03)
        m.cyl(0.26, 0.04, (tx, -4.33, 0.42), p["black"], axis="y", vertices=24)
        m.torus(0.27, 0.03, (tx, -4.34, 0.42), p["trim"], rotation=(math.pi / 2, 0, 0))
        m.status_lights([(1.2, -4.29, 0.45), (0.9, -4.29, 0.45), (0.6, -4.29, 0.45)], r=0.045)

    # the pit shaft (hole sprite) and its lights
    g["hole"] = m.empty("hole")
    with m.under(g["hole"]):
        shaft = mat("rs_shaft", (0.04, 0.04, 0.05), 0.4, 0.6)
        wall = mat("rs_wall", (0.16, 0.16, 0.17), 0.7, 0.5, noise=0.3)
        ellipse(m, rx, ry, 0.05, (cx, cy, -2.4), shaft)
        for k in range(24):  # shaft wall ribs
            a = 2 * math.pi * k / 24
            m.box((0.12, 0.3, DECK_Z + 2.4), (cx + (rx - 0.05) * math.cos(a), cy + (ry - 0.05) * math.sin(a),
                                              (DECK_Z - 2.4) / 2), wall, 0.01, rotation=(0, 0, a))
        for k in range(48):
            a = 2 * math.pi * (k + 0.5) / 48
            m.box((0.06, 0.4, DECK_Z + 2.4), (cx + rx * math.cos(a), cy + ry * math.sin(a), (DECK_Z - 2.4) / 2),
                  shaft, 0.0, rotation=(0, 0, a))
        g["hole_lamps"] = [ellipse_ring(m, rx - 0.12, ry - 0.12, 0.03, (cx, cy, z), lamp) for z in (0.3, -0.5, -1.3)]
        m.cyl(0.9, 0.3, (cx, cy, -2.25), p["dark_steel"], vertices=32)  # launch mount
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            m.box((0.3, 0.3, 0.5), (cx + 1.0 * math.cos(a), cy + 0.8 * math.sin(a), -2.1), p["frame"], 0.03)
    g["pit_cover"] = m.empty("pit_cover")
    with m.under(g["pit_cover"]):
        ellipse(m, rx + 0.02, ry + 0.02, 0.02, (cx, cy, DECK_Z - 0.02), p["black"])
    g["curtain"] = m.empty("curtain")  # holdout only: hides the shaft below the silo's front
    with m.under(g["curtain"]):
        m.box((9.0, 0.1, 4.0), (0, -4.3, -2.0), p["black"], 0.0)
    g["pit_glow"] = m.empty("pit_glow")
    with m.under(g["pit_glow"]):
        hot = boiler.kit().emitter("rs_hot", (1.0, 0.55, 0.25), 1.2)
        ellipse(m, rx - 0.1, ry - 0.1, 0.04, (cx, cy, -2.0), hot)

    # door slabs, closed (the game slides them under the deck)
    for name, s in (("door-back", 1), ("door-front", -1)):
        grp = m.empty(name)
        g[name] = grp
        with m.under(grp):
            x0 = cx
            x1 = cx + s * (rx + 0.08)
            xc, w = (x0 + x1) / 2, abs(x1 - x0) - 0.02
            m.box((w, 2 * ry + 0.7, 0.16), (xc, cy, DECK_Z - 0.1), p["frame"], 0.03)
            m.box((w - 0.3, 2 * ry + 0.3, 0.03), (xc, cy, DECK_Z - 0.01), p["paint"], 0.01)
            for k in range(4):
                m.box((0.12, 2 * ry + 0.4, 0.035), (xc + s * (-w / 2 + 0.3 + k * 0.6), cy, DECK_Z), p["dark_steel"],
                      0.006)
            m.box((0.1, 2 * ry + 0.7, 0.05), (x0 + s * 0.05, cy, DECK_Z - 0.01), p["hazard"], 0.008)

    # red warning lamp (one, drawn at every vanilla position)
    g["red"] = m.empty("red")
    with m.under(g["red"]):
        m.sphere(0.07, (0, 0, 0), mat("rs_red", (0.3, 0.05, 0.03), 0.0, 0.3, glow=(1.0, 0.2, 0.12),
                                          cold=(0.35, 0.06, 0.04)))

    # clamp arms
    for name, (bx, by) in ARMS.items():
        frames = []
        root = m.empty(name)
        heading = math.atan2(cy - by, cx - bx)
        for f in range(ARM_FRAMES):
            grp = m.empty(f"{name}-{f}", root)
            frames.append(grp)
            t = 0.5 - 0.5 * math.cos(math.pi * f / (ARM_FRAMES - 1))
            elev = math.radians(8 + 52 * t)
            length = 1.3 + 0.7 * t
            base = (bx, by, DECK_Z + 0.35)
            d = (math.cos(heading) * math.cos(elev), math.sin(heading) * math.cos(elev), math.sin(elev))
            tip = tuple(b + length * k for b, k in zip(base, d))
            with m.under(grp):
                m.box((0.55, 0.55, 0.35), (bx, by, DECK_Z + 0.17), p["frame"], 0.04, rotation=(0, 0, heading))
                m.cyl(0.16, 0.5, base, p["dark_steel"], axis="z", vertices=20)
                m.rod(base, tip, 0.11, p["paint"], 16)
                mid = tuple(b + 0.6 * length * k for b, k in zip(base, d))
                m.rod(base, mid, 0.14, p["frame"], 16)
                m.rod((bx, by, DECK_Z + 0.2), mid, 0.04, p["steel"], 10)  # hydraulic ram
                m.box((0.3, 0.42, 0.22), tip, p["dark_steel"], 0.03, rotation=(0, -elev, heading))
                for side in (-1, 1):
                    off = (-math.sin(heading) * 0.16 * side, math.cos(heading) * 0.16 * side, 0)
                    m.rod(tuple(a + b for a, b in zip(tip, off)),
                          tuple(a + b + 0.25 * k for a, b, k in zip(tip, off, d)), 0.035, p["trim"], 8)
        g[name] = frames

    # animated machinery
    tx, ty, tz = g["turbine_at"]
    turbine = m.spin("turbine", TURBINE, axis="y", turns=1 / 6, location=(tx, ty - 0.02, tz))
    with m.under(turbine):
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.box((0.04, 0.02, 0.24), (0.11 * math.cos(a), 0, 0.11 * math.sin(a)), p["steel"], 0.004,
                  rotation=(0, -a + math.pi / 2, 0))
        m.cyl(0.05, 0.04, (0, 0, 0), p["trim"], axis="y", vertices=12)
    ex, ey, ez = g["engine_at"]
    engine = m.spin("engine", FRAMES, turns=1 / 5, location=(ex, ey, ez + 0.02))
    with m.under(engine):
        for k in range(5):
            a = 2 * math.pi * k / 5
            m.box((0.34, 0.1, 0.012), (0.18 * math.cos(a), 0.18 * math.sin(a), 0), p["steel"], 0.004,
                  rotation=(0.4, 0, a))
        m.cyl(0.07, 0.05, (0, 0, 0.01), p["paint"], vertices=12)
    fx, fy, fz = g["filter_at"]
    drum = m.spin("filter", FRAMES, axis="y", turns=1 / 8, location=(fx, fy, fz))
    with m.under(drum):
        m.cyl(0.22, 0.8, (0, 0, 0), p["frame"], axis="y", vertices=24)
        for k in range(8):
            a = 2 * math.pi * k / 8
            m.box((0.05, 0.7, 0.05), (0.23 * math.cos(a), 0, 0.23 * math.sin(a)), p["paint"], 0.005)
    ax, ay, az = g["crafting_at"]
    m.anim("crafting", "color", FRAMES)
    craft = m.frame_groups("crafting")
    m.anim("crafting-light", "glow", FRAMES)
    sparks = m.frame_groups("crafting-light")
    spark = boiler.kit().emitter("rs_spark", (1.0, 0.85, 0.5), 5.0)
    for f in range(FRAMES):
        a = 2 * math.pi * f / FRAMES
        hx, hy = ax + 0.35 * math.cos(a), ay + 0.25 * math.sin(a)
        with m.under(craft[f]):  # the welding gantry head, circling over the part
            m.box((1.5, 0.08, 0.08), (ax, hy, az + 0.55), p["steel"], 0.01)
            m.box((0.2, 0.2, 0.16), (hx, hy, az + 0.5), p["paint"], 0.02)
            m.cyl(0.03, 0.3, (hx, hy, az + 0.3), p["dark_steel"], vertices=8)
            m.cyl(0.35, 0.3, (ax, ay, az + 0.12), p["white"], vertices=24)  # the rocket part being built
        rnd = random.Random(f)
        with m.under(sparks[f]):
            for k in range(rnd.randint(2, 5)):
                m.sphere(0.02 + rnd.uniform(0, 0.03), (hx + rnd.uniform(-0.1, 0.1), hy + rnd.uniform(-0.1, 0.1),
                                                     az + 0.15 + rnd.uniform(0, 0.08)), spark)
    g["crafting"], g["crafting-light"] = craft, sparks
    dx, dy, dz = g["drone_at"]
    grp = m.empty("drone")
    g["drone-door"] = [m.empty(f"drone-{f}", grp) for f in range(DRONE)]
    for f, d in enumerate(g["drone-door"]):
        t = 1 - abs(1 - 2 * f / (DRONE - 1))  # opens and closes
        with m.under(d):
            for s in (-1, 1):
                w = 0.31 * (1 - t) + 0.02
                m.box((w, 0.5, 0.04), (dx + s * (0.32 - w / 2), dy, dz + 0.03), p["paint"], 0.008)
    # in the icon: the closed doors and a still silo
    for name in ("arm-back", "arm-right", "arm-front", "crafting", "crafting-light", "drone-door"):
        for grp in g[name][1:]:
            for obj in boiler.objects(grp):
                obj.hide_render = True
    for name in ("red", "pit_cover", "pit_glow", "curtain"):
        for obj in boiler.objects(g[name]):
            obj.hide_render = True


def render(stage, m):
    k = boiler.kit()
    g = m.groups
    every = stage.meshes()

    def objs(name):
        return boiler.objects(g[name])

    special = set()
    for name in ("hole", "pit_cover", "pit_glow", "door-back", "door-front", "red", "front", "curtain"):
        special |= set(objs(name))
    for name in ("arm-back", "arm-right", "arm-front", "crafting", "crafting-light", "drone-door"):
        for grp in g[name]:
            special |= set(boiler.objects(grp))
    for name in ("turbine", "engine", "filter"):
        special |= set(k.descendants(m.anims[name]["group"]))
    base = [o for o in every if o not in special]
    front = objs("front")
    deck = base + front
    curtain = objs("curtain")
    lamps = set(g["hole_lamps"])
    parts = [
        {"name": "base", "visible": lambda v: base},
        {"name": "front", "visible": lambda v: front},
        {"name": "shadow", "visible": lambda v: deck, "passes": ["shadow"]},
        {"name": "hole", "visible": lambda v: objs("hole"), "holdout": lambda v: deck + curtain, "passes": ["color"]},
        {"name": "hole-light", "visible": lambda v: [o for o in objs("hole") if o in lamps],
         "holdout": lambda v: deck + curtain + [o for o in objs("hole") if o not in lamps], "passes": ["glow"]},
        {"name": "door-back", "visible": lambda v: objs("door-back"), "passes": ["color"]},
        {"name": "door-front", "visible": lambda v: objs("door-front"), "passes": ["color"]},
        {"name": "pit-shadow", "visible": lambda v: objs("pit_cover"), "holdout": lambda v: front, "passes": ["color"]},
        {"name": "pit-glow", "visible": lambda v: objs("pit_glow") + list(lamps),
         "holdout": lambda v: deck + curtain, "passes": ["glow"]},
        {"name": "red-light", "visible": lambda v: objs("red"), "passes": ["glow"]},
    ]
    for name in ("arm-back", "arm-right", "arm-front"):
        frames = g[name]
        parts.append({"name": name, "views": list(range(ARM_FRAMES)), "passes": ["color"],
                      "visible": lambda f, fr=frames: boiler.objects(fr[f]),
                      "holdout": lambda f, n=name: front if n != "arm-front" else [], "line_length": 8})
    for name, n in (("turbine", TURBINE), ("engine", FRAMES), ("filter", FRAMES)):
        group = set(k.descendants(m.anims[name]["group"]))
        parts.append({"name": name, "views": list(range(n)), "passes": ["color"],
                      "pose": lambda f, nm=name: m.anims[nm]["set"](f), "visible": lambda f, gr=group: list(gr),
                      "holdout": lambda f: deck})
    parts.append({"name": "crafting", "views": list(range(FRAMES)), "passes": ["color"],
                  "visible": lambda f: boiler.objects(g["crafting"][f]), "holdout": lambda f: deck})
    parts.append({"name": "crafting-light", "views": list(range(FRAMES)), "passes": ["glow"],
                  "visible": lambda f: boiler.objects(g["crafting-light"][f]),
                  "holdout": lambda f: deck + boiler.objects(g["crafting"][f])})
    parts.append({"name": "drone-door", "views": list(range(DRONE)), "passes": ["color"],
                  "visible": lambda f: boiler.objects(g["drone-door"][f]), "holdout": lambda f: deck,
                  "line_length": 8})
    return boiler.render_parts(stage, parts)


FAMILY = {"key": "rocket-silo", "build": build, "render": render, "tiers": [1], "icon_view": (-20, 40)}
