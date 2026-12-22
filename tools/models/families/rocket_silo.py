"""Rocket silo (9x9, no tiers), after the base game's: a great ribbed collar
round an elliptical launch pit, closed by two heavy door slabs that slide
under the deck, and one big machine at each corner tied to the collar by
ribbed hoses: a lying tank (north-west), a pump block with the drone door
(north-east), a turbine engine lying askew (south-west) and the rocket part
assembler (south-east). Three clamp arms on the collar rise to hold the
rocket; the satellite turbine is on the front skirt.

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
from families import cargo_bay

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


def collar(m, cx, cy, rx, ry, back, material):
    """The great ribbed collar standing round the pit: its back or front half
    (the front half belongs to the sprite drawn over the rocket)."""
    p = m.p
    n = 40
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        if (math.sin(a) >= -0.2) != back:
            continue
        w = 2 * math.pi * rx / n
        spot = (cx + (rx + 0.52) * math.cos(a), cy + (ry + 0.52) * math.sin(a))
        # facing out along the ellipse's normal
        turn = math.atan2(math.sin(a) * (rx + 0.5), math.cos(a) * (ry + 0.5))
        m.box((0.62, w * 1.32, 0.34), (*spot, DECK_Z + 0.1), material, 0.05, rotation=(0, 0, turn))
        if k % 2:
            m.box((0.7, w * 0.4, 0.38), (*spot, DECK_Z + 0.12), p["frame"], 0.03, rotation=(0, 0, turn))
        elif k % 4 == 0:
            m.box((0.4, w * 0.8, 0.04), (*spot, DECK_Z + 0.285), p["paint"], 0.01, rotation=(0, 0, turn))


def engine_pod(m, parent, white, blue, copper):
    """South-west: a turbine engine lying askew, its intake toward the corner."""
    p = m.p
    pod = m.empty("pod", parent, location=(-3.05, -3.0, DECK_Z + 0.5))
    pod.rotation_euler = (0, 0, math.radians(38))
    with m.under(pod):
        m.cyl(0.46, 1.1, (0.15, 0, 0), white, axis="x", vertices=44)
        m.cyl(0.52, 0.3, (-0.5, 0, 0), p["paint"], axis="x", vertices=44)
        m.cyl(0.4, 0.06, (-0.66, 0, 0), p["black"], axis="x", vertices=36)
        m.sphere(0.16, (-0.68, 0, 0), p["steel"], scale=(1.2, 1, 1))
        for k in range(10):
            a = 2 * math.pi * k / 10
            m.rod((-0.68, 0, 0), (-0.68, 0.38 * math.cos(a), 0.38 * math.sin(a)), 0.025, p["steel"], 8)
        m.cyl(0.48, 0.09, (0.1, 0, 0), blue, axis="x", vertices=44)
        for k in range(4):
            m.cyl(0.48, 0.04, (0.32 + k * 0.1, 0, 0), p["dark_steel"], axis="x", vertices=44)
        m.cone(0.44, 0.25, 0.3, (0.82, 0, 0), p["frame"], rotation=(0, math.pi / 2, 0), vertices=36)
        for x in (-0.3, 0.5):
            m.box((0.24, 0.8, 0.4), (x, 0, -0.3), p["dark_steel"], 0.04)
    cargo_bay.hose(m, [(-2.4, -2.5, DECK_Z + 0.5), (-2.05, -2.85, DECK_Z + 0.55), (-2.0, -3.45, DECK_Z + 0.35),
                       (-2.45, -3.8, DECK_Z + 0.2)], 0.15, copper)


def build(m):
    p = m.p
    g = m.groups = {}
    cx, cy, rx, ry = PIT
    concrete = p["concrete"]
    plate = p["dark_steel"]
    white, blue, copper = cargo_bay.white_hull(), cargo_bay.space_blue(), p["copper"]
    hose = cargo_bay.hose
    lamp = mat("rs_lamp", (0.3, 0.06, 0.04), 0.0, 0.3, glow=(1.0, 0.18, 0.1), cold=(0.32, 0.08, 0.05))
    # deck: a slab with an elliptical cut-out (four slabs and filled corners)
    g["front"] = m.empty("front")
    g["base"] = m.empty("base")
    with m.under(g["base"]):
        y_n = cy + ry
        y_b = 3.45  # the deck stops short of the back edge by its height
        m.box((8.4, y_b - y_n, DECK_Z), (0, (y_b + y_n) / 2, DECK_Z / 2), plate, 0.06)
        m.box((7.8, 0.5, 0.4), (0, 3.7, 0.2), p["frame"], 0.05)
        for sx in (-1, 1):
            x0 = cx + sx * rx
            w = 4.2 - abs(x0)
            m.box((w, 2 * ry, DECK_Z), (sx * (4.2 - w / 2), cy, DECK_Z / 2), plate, 0.03)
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
            m.box((r, 2 * math.pi * rx / n + 0.1, DECK_Z), (x, y, DECK_Z / 2), plate, 0.0,
                  rotation=(0, 0, am))
        ellipse_ring(m, rx + 0.12, ry + 0.12, 0.12, (cx, cy, DECK_Z), p["hazard"])
        ellipse_ring(m, rx + 0.32, ry + 0.32, 0.05, (cx, cy, DECK_Z + 0.02), p["trim"])
        collar(m, cx, cy, rx, ry, True, concrete)
        # warning lamps on the rim (vanilla positions)
        for sx, sy in RED_BACK:
            x, y, z = on_deck(sx, sy, DECK_Z + 0.06)
            m.cyl(0.09, 0.06, (x, y, DECK_Z + 0.03), p["dark_steel"], vertices=16)
        # north-west: a lying tank on saddles
        tx, ty, tz = -1.15, 2.15, DECK_Z + 0.6
        m.cyl(0.55, 2.3, (tx, ty, tz), white, axis="x", vertices=48)
        for sx in (-1, 1):
            m.sphere(0.55, (tx + sx * 1.15, ty, tz), white, scale=(0.4, 1, 1))
            m.cyl(0.575, 0.16, (tx + sx * 0.8, ty, tz), p["paint"], axis="x", vertices=48)
            m.box((0.3, 1.0, 0.3), (tx + sx * 0.8, ty, DECK_Z + 0.15), p["frame"], 0.04)
        m.cyl(0.565, 0.1, (tx, ty, tz), blue, axis="x", vertices=48)
        m.cyl(0.16, 0.14, (tx + 0.3, ty - 0.2, tz + 0.52), p["dark_steel"], vertices=20)
        hose(m, [(tx + 1.2, ty - 0.2, tz + 0.1), (0.6, 1.9, DECK_Z + 0.7), (0.9, 1.4, DECK_Z + 0.5),
                 (0.7, 0.95, DECK_Z + 0.3)], 0.17, copper)
        # north-east: the pump block, stepping down to the drone door
        m.box((1.5, 1.3, 0.62), (2.1, 2.3, DECK_Z + 0.31), p["frame"], 0.08)
        m.box((1.2, 1.0, 0.2), (2.1, 2.2, DECK_Z + 0.7), white, 0.06)
        for k in range(5):
            m.box((0.1, 0.8, 0.08), (1.7 + k * 0.2, 2.2, DECK_Z + 0.83), p["dark_steel"], 0.01)
        m.box((1.52, 0.06, 0.2), (2.1, 1.64, DECK_Z + 0.3), p["paint"], 0.015)
        for sx in (-1, 1):
            m.cyl(0.22, 0.5, (2.1 + sx * 0.45, 1.45, DECK_Z + 0.25), white, vertices=32)
            m.sphere(0.22, (2.1 + sx * 0.45, 1.45, DECK_Z + 0.5), p["paint"], scale=(1, 1, 0.5))
        hose(m, [(2.6, 1.5, DECK_Z + 0.3), (3.1, 1.2, DECK_Z + 0.35), (3.2, 0.5, DECK_Z + 0.3), (2.6, -0.1, DECK_Z + 0.2)],
             0.15, copper)
        m.box((1.1, 1.3, 0.35), (3.5, 2.6, DECK_Z + 0.17), p["frame"], 0.04)
        m.box((1.12, 1.32, 0.04), (3.5, 2.6, DECK_Z + 0.35), p["dark_steel"], 0.01)
        for k in range(3):  # lying bottles along the east side
            m.cyl(0.17, 1.0, (3.75, 0.2 - k * 1.15, DECK_Z + 0.18), white if k % 2 else p["paint"], axis="y", vertices=28)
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
        # pipes and hoses on the deck
        hose(m, [(-3.6, 1.6, DECK_Z + 0.15), (-3.75, 0.6, DECK_Z + 0.2), (-3.2, -0.2, DECK_Z + 0.2), (-2.75, -0.6, DECK_Z + 0.15)],
             0.15, copper)
        m.pipe_path([(-3.9, 2.0, DECK_Z + 0.12), (-3.9, -2.2, DECK_Z + 0.12), (-3.2, -3.0, DECK_Z + 0.12)], 0.09,
                    p["pipe"])
        m.pipe_path([(3.95, 0.0, DECK_Z + 0.12), (3.95, -2.4, DECK_Z + 0.12)], 0.09, p["pipe"])
        for sx in (-1, 1):  # deck skirts (east, west)
            for k in range(5):
                m.box((0.1, 1.2, 0.5), (sx * 4.22, -3.2 + k * 1.4, 0.35), p["paint"] if k % 2 else white, 0.03)
    # the front: the deck south of the pit, its rim and the front machinery
    with m.under(g["front"]):
        y_s = cy - ry
        m.box((8.4, y_s + 4.2, DECK_Z), (0, (y_s - 4.2) / 2, DECK_Z / 2), plate, 0.06)
        collar(m, cx, cy, rx, ry, False, concrete)
        n = 24
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            am = (a0 + a1) / 2
            if math.sin(am) >= -0.2:
                continue
            r = 1.0
            x = cx + (rx + r / 2) * math.cos(am)
            y = cy + (ry + r / 2) * math.sin(am)
            m.box((r, 2 * math.pi * rx / n + 0.1, DECK_Z), (x, y, DECK_Z / 2), plate, 0.0, rotation=(0, 0, am))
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
        for k in range(5):  # front skirt, white and amber plates
            m.box((1.5, 0.1, 0.56), (-3.3 + k * 1.65, -4.22, 0.36), p["paint"] if k % 2 else white, 0.03)
        engine_pod(m, g["front"], white, blue, copper)
        m.rivets((-4.0, -4.28, 0.55), (4.0, -4.28, 0.55), 25, (0, -1, 0), p["steel"], r=0.018)
        # the rocket part assembler (front right)
        ax, ay, az = on_deck(2.59375, 2.4, DECK_Z + 0.5)
        g["crafting_at"] = (ax, ay, DECK_Z + 0.4)
        m.box((1.6, 1.2, 0.5), (ax, ay, DECK_Z + 0.25), p["frame"], 0.04)
        m.box((1.2, 0.9, 0.04), (ax, ay, DECK_Z + 0.51), mat("rs_shaft", (0.04, 0.04, 0.05), 0.4, 0.6), 0.004)
        m.box((1.62, 0.08, 0.1), (ax, ay - 0.6, DECK_Z + 0.5), p["hazard"], 0.01)
        for sx in (-1, 1):  # white shoulders, amber caps
            m.box((0.3, 1.24, 0.62), (ax + sx * 0.8, ay, DECK_Z + 0.31), white, 0.06)
            m.box((0.22, 1.0, 0.06), (ax + sx * 0.8, ay, DECK_Z + 0.63), p["paint"], 0.02)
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
        # nothing of the shaft may show below the deck's front: its south side is shallower
        ellipse(m, rx, 1.05, 0.05, (cx, -0.7, -2.4), shaft)

        def rib(a, r_in, w, d, material, bevel):
            y = cy + (ry - r_in) * math.sin(a)
            z0 = max(-2.4, -4.05 - y + w)
            m.box((w, d, DECK_Z - z0), (cx + (rx - r_in) * math.cos(a), y, (DECK_Z + z0) / 2), material, bevel,
                  rotation=(0, 0, a))
        for k in range(24):  # shaft wall ribs
            a = 2 * math.pi * k / 24
            rib(a, 0.05, 0.12, 0.3, wall, 0.01)
        for k in range(48):
            a = 2 * math.pi * (k + 0.5) / 48
            rib(a, 0.0, 0.06, 0.4, shaft, 0.0)
        g["hole_lamps"] = [ellipse_ring(m, rx - 0.12, ry - 0.12, 0.03, (cx, cy, z), lamp) for z in (0.3, -0.35, -1.0)]
        m.cyl(0.8, 0.3, (cx, -0.75, -2.25), p["dark_steel"], vertices=32)  # launch mount
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            m.box((0.3, 0.3, 0.5), (cx + 1.0 * math.cos(a), -0.7 + 0.6 * math.sin(a), -2.1), p["frame"], 0.03)
    g["pit_cover"] = m.empty("pit_cover")
    with m.under(g["pit_cover"]):
        ellipse(m, rx + 0.02, ry + 0.02, 0.02, (cx, cy, DECK_Z - 0.02), p["black"])
    g["curtain"] = m.empty("curtain")  # holdout only: hides the shaft below the silo's front
    with m.under(g["curtain"]):
        m.box((9.0, 0.1, 4.0), (0, -4.3, -2.0), p["black"], 0.0)
    g["pit_glow"] = m.empty("pit_glow")
    with m.under(g["pit_glow"]):
        hot = boiler.kit().emitter("rs_hot", (1.0, 0.55, 0.25), 1.2)
        ellipse(m, rx - 0.1, 1.2, 0.04, (cx, -0.75, -2.0), hot)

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
    for name in ("red", "pit_cover", "pit_glow", "curtain", "hole"):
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
