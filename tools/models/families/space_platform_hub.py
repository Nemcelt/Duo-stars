"""Space platform hub (8x8, no tiers), and the cargo station shared with the
cargo landing pad (cargo_landing_pad.py): `station(m, kind)`.

The station stands inside the connection rim (cargo_bay.py). Receiving
silo (the upper giga hatch, north-east, where the vanilla pods land): a
raised round collar whose doors slide apart. The hub adds the sending pit
(the lower giga hatch, south-west, where pods rise), a command bridge with
lit windows (blinking: the cockpit animation), a big dish and solar wings;
the pad has a concrete deck, a ventilation fan turning in place of the pit
and a drone door on its roof block.

Parts (FAMILY["render"]):
  floor            the deck plate (lower-object-above-shadow)
  body, shadow     the station
  upper-lip        front lip of the receiving silo (occluder over landing pods)
  upper-doors      its doors, HATCH_FRAMES frames (colour, glow) + upper-doors-shadow
  lower-lip        front lip of the sending pit (hub)
  lower-doors      its doors (hub)
  cockpit          the bridge windows, COCKPIT frames (glow; hub)
  fan              the fan, FAN frames (colour; pad)
  drone-door       the drone door opening, DRONE frames (colour; pad)
The connection pieces are the cargo bay's (cargo_bay.py).
"""

import math
import random

from families import boiler
from families import cargo_bay

HATCH_FRAMES = 20
COCKPIT = 9
FAN = 32
FAN_BLADES = 8
DRONE = 7
UPPER = (1.25, 2.0, 1.2, 1.12)  # receiving silo: x, y, rim height, radius
LOWER = (-1.4, -0.75, 0.3, 1.15)  # sending pit (hub)
DRONE_AT = (-2.1, 1.9, 0.9)  # drone door (pad): screen (-2.1, -2.8)


def mat(name, color, metallic, roughness, **kw):
    return cargo_bay.mat(name, color, metallic, roughness, **kw)


def silo(m, x, y, z, r):
    """The raised receiving collar: a ribbed drum up to the rim height."""
    p = m.p
    m.cyl(r + 0.3, z - 0.1, (x, y, (z - 0.1) / 2), p["frame"], vertices=64)
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        m.box((0.08, 0.12, z - 0.2), (x + (r + 0.31) * math.cos(a), y + (r + 0.31) * math.sin(a), (z - 0.2) / 2 + 0.05),
              p["dark_steel"], 0.01, rotation=(0, 0, a))
    m.cyl(r + 0.33, 0.08, (x, y, z * 0.55), p["paint"], vertices=64)
    m.cyl(r + 0.32, 0.06, (x, y, z - 0.08), p["dark_steel"], vertices=64)
    return cargo_bay.round_opening(m, x, y, z, r, z - 0.1, p["paint"])


def door_housings(m, x, y, z, r, width=1.2):
    """Housings either side of a round hatch: its sliding doors go under them."""
    p = m.p
    for sx in (-1, 1):
        cx = x + sx * (r + width / 2 - 0.02)
        m.box((width, 2 * r + 0.3, 0.26), (cx, y, z + 0.06), p["frame"], 0.04)
        m.box((width - 0.12, 2 * r + 0.1, 0.03), (cx, y, z + 0.2), p["paint"], 0.01)
        m.box((0.08, 2 * r + 0.1, 0.035), (x + sx * (r + 0.06), y, z + 0.2), p["hazard"], 0.006)
        for k in range(3):
            m.box((width - 0.3, 0.05, 0.03), (cx, y - 0.5 + k * 0.5, z + 0.22), p["dark_steel"], 0.005)
        if z > 0.5:  # raised: legs down to the deck
            for sy in (-1, 1):
                m.box((0.12, 0.12, z), (cx + sx * (width / 2 - 0.1), y + sy * r, z / 2), p["steel"], 0.01)


def deck_markings(m, hub):
    """Painted guide lines, hazard bands and some clutter on the deck."""
    p = m.p
    paint = cargo_bay.mat("st_line", (0.85, 0.62, 0.12), 0.0, 0.7, noise=0.3)
    for x0, y0, x1, y1 in ((-3.5, -1.95, 3.5, -1.95), (0.0, -1.95, 0.0, 0.6), (-3.5, 0.8, -0.4, 0.8)):
        w = abs(x1 - x0) or 0.06
        d = abs(y1 - y0) or 0.06
        m.box((w, d, 0.006), ((x0 + x1) / 2, (y0 + y1) / 2, 0.143), paint, 0.0)
    rnd = random.Random(11 if hub else 12)
    for k in range(5):  # barrels and small crates by the south machinery
        x, y = 0.4 + k * 0.42, -1.55 + rnd.uniform(-0.08, 0.08)
        if k % 2:
            m.cyl(0.15, 0.36, (x, y, 0.32), (p["paint"], p["frame"])[k % 2], vertices=20)
            m.torus(0.15, 0.015, (x, y, 0.4), p["dark_steel"])
        else:
            m.box((0.34, 0.32, 0.3), (x, y, 0.29), p["paint_dark"], 0.02)


def station(m, kind):
    p = m.p
    g = m.groups = {}
    hub = kind == "hub"
    g["floor"] = m.empty("floor")
    deck = p["dark_steel"] if hub else p["concrete"]
    with m.under(g["floor"]):
        m.box((7.5, 7.5, 0.08), (0, 0, 0.04), deck, 0.03)
        for k in range(-3, 4):  # deck seams
            m.box((7.4, 0.02, 0.01), (0, k, 0.085), p["black"], 0.002)
    m.box((7.3, 7.3, 0.08), (0, 0, 0.1), p["frame"], 0.03)

    # receiving silo
    ux, uy, uz, ur = UPPER
    g["upper-lip"] = silo(m, ux, uy, uz, ur)
    g["upper-doors"] = cargo_bay.sliding_doors(m, "upper", ux, uy, uz + 0.04, ur, HATCH_FRAMES)
    door_housings(m, ux, uy, uz, ur)
    if hub:  # sending pit
        lx, ly, lz, lr = LOWER
        m.cyl(lr + 0.32, lz, (lx, ly, lz / 2), p["frame"], vertices=64)
        g["lower-lip"] = cargo_bay.round_opening(m, lx, ly, lz, lr, 0.9, p["paint"])
        g["lower-doors"] = cargo_bay.sliding_doors(m, "lower", lx, ly, lz + 0.03, lr, HATCH_FRAMES)
        door_housings(m, lx, ly, lz, lr)
    # north-west block: command bridge (hub) or drone hangar (pad)
    bx, by = -2.35, 2.2
    if hub:
        m.box((2.2, 2.4, 1.35), (bx, by, 0.75), p["frame"], 0.05)
        m.box((2.26, 2.46, 0.08), (bx, by, 1.44), p["dark_steel"], 0.02)
        m.box((1.7, 1.6, 0.5), (bx + 0.1, by + 0.15, 1.7), p["paint"], 0.06)  # bridge cabin
        m.box((1.72, 1.62, 0.06), (bx + 0.1, by + 0.15, 1.98), p["frame"], 0.02)
        window = mat("hub_window", (0.08, 0.12, 0.16), 0.3, 0.1)
        m.box((1.5, 0.04, 0.2), (bx + 0.1, by - 0.66, 1.72), window, 0.01)  # windscreen band
        m.box((0.04, 1.2, 0.18), (bx + 0.96, by + 0.15, 1.72), window, 0.01)
        m.cyl(0.03, 0.9, (bx - 0.4, by + 0.6, 2.4), p["steel"], vertices=8)  # antennas
        m.cyl(0.02, 0.6, (bx - 0.2, by + 0.7, 2.25), p["steel"], vertices=8)
        m.sphere(0.04, (bx - 0.4, by + 0.6, 2.86), cargo_bay.lamp_material())
        for k in range(5):  # front windows of the lower block
            m.box((0.28, 0.04, 0.22), (bx - 0.8 + k * 0.4, by - 1.22, 0.85), window, 0.01)
        # the lit windows (glow frames)
        m.anim("cockpit", "glow", COCKPIT)
        groups = m.frame_groups("cockpit")
        lit = boiler.kit().emitter("hub_lit", (0.55, 0.85, 1.0), 2.5)
        warm = boiler.kit().emitter("hub_warm", (1.0, 0.7, 0.35), 2.0)
        for f, grp in enumerate(groups):
            rnd = random.Random(f * 3 + 1)
            with m.under(grp):
                for k in range(6):
                    if rnd.random() < 0.75:
                        m.box((0.2, 0.02, 0.14), (bx - 0.5 + k * 0.24, by - 0.69, 1.72), lit, 0)
                for k in range(5):
                    if rnd.random() < 0.6:
                        m.box((0.24, 0.02, 0.17), (bx - 0.8 + k * 0.4, by - 1.25, 0.85), warm, 0)
                for k in range(4):
                    if rnd.random() < 0.7:
                        m.box((0.02, 0.22, 0.13), (bx + 0.99, by - 0.25 + k * 0.27, 1.72), lit, 0)
        g["cockpit"] = groups
    else:
        m.box((2.2, 2.4, 0.82), (bx, by, 0.5), p["frame"], 0.05)
        m.box((2.26, 2.46, 0.08), (bx, by, 0.9), p["dark_steel"], 0.02)
        for k in range(9):
            m.box((0.1, 0.04, 0.5), (bx - 0.95 + k * 0.24, by - 1.22, 0.45), p["paint"], 0.01)
        dx, dy, dz = DRONE_AT
        m.box((0.75, 0.6, 0.06), (dx, dy, dz + 0.02), p["dark_steel"], 0.01)
        m.box((0.6, 0.45, 0.03), (dx, dy, dz + 0.04), mat("cb_shaft", (0.04, 0.04, 0.05), 0.4, 0.6), 0.004)
        m.box((0.75, 0.06, 0.06), (dx, dy - 0.3, dz + 0.06), p["hazard"], 0.01)
        grp = m.empty("drone")
        g["drone-door"] = [m.empty(f"drone-{f}", grp) for f in range(DRONE)]
        for f, d in enumerate(g["drone-door"]):
            t = f / (DRONE - 1)
            with m.under(d):
                for s in (-1, 1):
                    m.box((0.3 * (1 - t) + 0.02, 0.46, 0.04), (dx + s * (0.3 - 0.15 * (1 - t)), dy, dz + 0.08),
                          p["paint"], 0.008)
        m.box((0.5, 0.5, 0.3), (bx + 0.6, by + 0.5, 1.05), p["dark_steel"], 0.03)  # roof plant
        for k in range(4):
            m.box((0.46, 0.03, 0.18), (bx + 0.6, by + 0.32 + k * 0.12, 1.25), p["white"], 0.004)
        m.cyl(0.03, 0.7, (bx - 0.6, by + 0.7, 1.25), p["steel"], vertices=8)
        m.sphere(0.04, (bx - 0.6, by + 0.7, 1.62), cargo_bay.lamp_material())

    # east: dish (hub) or landing beacon mast (pad)
    ex, ey = 2.65, -0.55
    m.cyl(0.4, 0.3, (ex, ey, 0.25), p["frame"], vertices=32)
    m.cyl(0.08, 0.7, (ex, ey, 0.7), p["steel"], vertices=16)
    if hub:
        m.cone(0.75, 0.15, 0.22, (ex, ey - 0.05, 1.2), p["white"], rotation=(math.radians(-55), 0, 0), vertices=40)
        m.torus(0.74, 0.03, (ex, ey - 0.15, 1.27), p["trim"], rotation=(math.radians(-55), 0, 0))
        m.rod((ex, ey - 0.1, 1.2), (ex, ey - 0.55, 1.55), 0.02, p["steel"])
        m.sphere(0.05, (ex, ey - 0.55, 1.55), p["paint"])
        for sx in (-1, 1):  # solar wings on the south-east
            m.box((1.1, 0.7, 0.03), (2.3 + sx * 0.6, -2.65, 0.55), mat("hub_solar", (0.05, 0.09, 0.22), 0.6, 0.2),
                  0.008, rotation=(0.3, 0, 0))
            m.box((1.14, 0.74, 0.02), (2.3 + sx * 0.6, -2.65, 0.53), p["steel"], 0.006, rotation=(0.3, 0, 0))
        m.cyl(0.05, 0.5, (2.3, -2.65, 0.3), p["steel"], vertices=8)
    else:
        m.cyl(0.05, 0.9, (ex, ey, 1.4), p["steel"], vertices=12)
        m.sphere(0.09, (ex, ey, 1.9), cargo_bay.lamp_material())
        for k in range(6):  # landing lights around the receiving silo
            a = 2 * math.pi * k / 6
            m.cyl(0.07, 0.08, (ux + 1.75 * math.cos(a), uy + 1.75 * math.sin(a), 0.16), cargo_bay.lamp_material(),
                  vertices=12)

    deck_markings(m, hub)
    # south strip: sorting machinery
    for k in range(6):
        x = -3.0 + k * 1.2
        if not hub or x > -0.2:
            m.box((1.0, 0.9, 0.55), (x, -3.05, 0.38), p["frame"], 0.04)
            m.box((0.8, 0.04, 0.3), (x, -3.51, 0.4), p["paint"], 0.01)
            m.rivets((x - 0.42, -3.52, 0.6), (x + 0.42, -3.52, 0.6), 6, (0, -1, 0), p["steel"], r=0.015)
            m.cyl(0.14, 0.12, (x + 0.2, -2.9, 0.7), p["dark_steel"], vertices=16)
    m.rod((-3.5, -2.45, 0.3), (3.5, -2.45, 0.3), 0.08, p["pipe"])
    m.status_lights([(3.2, -3.52, 0.5), (2.9, -3.52, 0.5), (2.6, -3.52, 0.5)], r=0.04)
    # east strip: storage crates
    for k in range(3):
        m.box((0.9, 0.9, 0.7), (3.05, 1.0 + k * 0.95, 0.45), p["paint_dark"] if k % 2 else p["frame"], 0.04)
        m.box((0.92, 0.1, 0.1), (3.05, 1.0 + k * 0.95 - 0.4, 0.6), p["hazard"], 0.01)

    if not hub:  # the fan, turning in the deck
        fx, fy = LOWER[0], LOWER[1]
        m.cyl(1.0, 0.25, (fx, fy, 0.18), p["frame"], vertices=48)
        m.ring(1.0, 0.85, 0.2, 0.34, (fx, fy, 0), p["paint"], n=48)
        m.cyl(0.85, 0.02, (fx, fy, 0.12), p["black"], vertices=48)
        fan = m.spin("fan", FAN, turns=1 / FAN_BLADES, location=(fx, fy, 0.22))
        with m.under(fan):
            m.cyl(0.14, 0.08, (0, 0, 0.02), p["dark_steel"], vertices=20)
            for k in range(FAN_BLADES):
                a = 2 * math.pi * k / FAN_BLADES
                m.box((0.72, 0.16, 0.015), (0.42 * math.cos(a), 0.42 * math.sin(a), 0), p["steel"], 0.004,
                      rotation=(0.4, 0, a))
        for k in range(6):  # grille
            m.box((1.7, 0.025, 0.02), (fx, fy - 0.75 + k * 0.3, 0.34), p["dark_steel"], 0.003)
        g["fan"] = fan
    # hide the extra frames in the icon
    for name in ("upper-doors", "lower-doors", "drone-door"):
        for grp in g.get(name, [])[1:]:
            for obj in boiler.objects(grp):
                obj.hide_render = True


def build(m):
    station(m, "hub")


def station_render(stage, m):
    every = stage.meshes()
    g = m.groups
    moving = set()
    for name in ("upper-doors", "lower-doors", "cockpit", "drone-door"):
        for grp in g.get(name, []):
            moving |= set(boiler.objects(grp))
    if "fan" in g:
        moving |= set(boiler.objects(g["fan"]))
    lips = set()
    for name in ("upper-lip", "lower-lip"):
        if name in g:
            lips |= set(boiler.objects(g[name]))
    floor = boiler.objects(g["floor"])
    body = [o for o in every if o not in moving and o not in lips and o not in set(floor)]
    first = [o for name in ("upper-doors", "lower-doors") if name in g for o in boiler.objects(g[name][0])]
    parts = [
        {"name": "floor", "visible": lambda v: floor, "passes": ["color"]},
        {"name": "body", "visible": lambda v: body},
        {"name": "shadow", "visible": lambda v: body + first, "passes": ["shadow"]},
    ]
    for name in ("upper", "lower"):
        if f"{name}-lip" not in g:
            continue
        doors = g[f"{name}-doors"]
        parts.append({"name": f"{name}-lip", "visible": lambda v, n=name: boiler.objects(g[f"{n}-lip"]),
                      "passes": ["color"]})
        parts.append({"name": f"{name}-doors", "views": list(range(HATCH_FRAMES)), "passes": ["color", "glow"],
                      "visible": lambda f, d=doors: boiler.objects(d[f]), "holdout": lambda f: body,
                      "line_length": 5})
    if "cockpit" in g:
        parts.append({"name": "cockpit", "views": list(range(COCKPIT)), "passes": ["glow"],
                      "visible": lambda f: boiler.objects(g["cockpit"][f]), "holdout": lambda f: body})
    if "fan" in g:
        fan = boiler.objects(g["fan"])
        parts.append({"name": "fan", "views": list(range(FAN)), "passes": ["color"],
                      "pose": lambda f: m.anims["fan"]["set"](f), "visible": lambda f: fan,
                      "holdout": lambda f: body})
    if "drone-door" in g:
        parts.append({"name": "drone-door", "views": list(range(DRONE)), "passes": ["color"],
                      "visible": lambda f: boiler.objects(g["drone-door"][f]), "holdout": lambda f: body,
                      "line_length": 4})
    return boiler.render_parts(stage, parts)


FAMILY = {"key": "space-platform-hub", "build": build, "render": station_render, "tiers": [1],
          "icon_view": (-20, 45)}
