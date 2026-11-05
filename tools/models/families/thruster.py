"""Thruster (4x5, one direction, no tiers): on the deck, a fuel tank (amber)
and an insulated oxidizer tank (white, blue bands) feed a turbopump whose
turbine spins on top; the combustion chamber leads to a big bell nozzle
lying on its side, overhanging space to the south, held by a thrust frame
and wrapped in cooling tubes. Radiator panels on the pump house.

Parts (FAMILY["render"], families/boiler.py render_parts):
  body      the thruster (colour, glow)
  shadow    the shadow of what stands on the deck (the bell hangs over space)
  turbine   the turbopump wheel, FRAMES frames
  light     the burning nozzle: hot bell lining, flame core and the start of
            the plume, FRAMES frames (glow only)
  pipe-1..4 the pipe connections, drawn only when connected (vanilla
            working visualisations pipe-1..4, same order)
The long flame (flame_effect shader) and the smoke plumes stay vanilla.
"""

import math
import random

from families import boiler

FRAMES = 16
BLADES = 8
AXIS_Z = 0.78  # height of the nozzle axis
THROAT_Y = -2.15  # model y of the throat (south of it the bell flares out)
BELL = 1.45  # bell length
# pipe connections (vanilla positions, game y down -> model y up), outward x
PIPES = {"pipe-1": (1.5, 2.0, 1, "ox"), "pipe-2": (1.5, 0.0, 1, "fuel"),
         "pipe-3": (-1.5, 0.0, -1, "ox"), "pipe-4": (-1.5, 2.0, -1, "fuel")}


def bell_radius(w):
    return 0.36 + 1.16 * (w / BELL) ** 0.55


def bell_point(r, a, w):
    """Point at radius r, angle a, distance w from the throat along the nozzle axis."""
    return (r * math.cos(a), THROAT_Y - w, AXIS_Z + r * math.sin(a))


def bell_surface(m, inset, mat, steps=18):
    profile = [(bell_radius(BELL * k / steps) - inset, BELL * k / steps) for k in range(steps + 1)]
    obj = m.lathe(profile, (0, THROAT_Y, AXIS_Z), mat, n=56, cap_bottom=False)
    obj.rotation_euler = (math.pi / 2, 0, 0)  # lathe z -> model -y
    return obj


def tank(m, x, y, r, h, paint, band):
    p = m.p
    m.cyl(r, h, (x, y, 0.14 + h / 2), paint, vertices=40)
    m.sphere(r, (x, y, 0.14 + h), paint, scale=(1, 1, 0.45))
    m.cyl(r + 0.03, 0.06, (x, y, 0.2), p["dark_steel"], vertices=40)
    for z in (0.45, 0.14 + h - 0.1):
        m.cyl(r + 0.015, 0.07, (x, y, z), band, vertices=40)
    m.cyl(0.1, 0.08, (x, y, 0.14 + h + r * 0.45), p["frame"], vertices=16)  # fill valve
    m.cyl(0.05, 0.08, (x, y, 0.14 + h + r * 0.45 + 0.07), p["trim"], vertices=12)


def build(m):
    p = m.p
    m.groups = {}
    insulation = m.p["white"]
    ox_band = H_material(m, "thr_ox_band", (0.18, 0.42, 0.85), 0.3, 0.4)
    # deck footing over the five platform rows
    m.box((3.82, 4.82, 0.1), (0, 0, 0.05), p["dark_steel"], 0.03)
    m.box((3.6, 4.6, 0.06), (0, 0, 0.12), p["frame"], 0.02)
    for sx in (-1, 1):
        m.box((0.1, 4.7, 0.05), (sx * 1.86, 0, 0.13), p["hazard"], 0.01)

    # tanks (north), fuel west, oxidizer east
    tank(m, -0.95, 1.4, 0.86, 1.5, p["paint"], p["frame"])
    tank(m, 0.95, 1.4, 0.86, 1.5, insulation, ox_band)
    m.box((0.5, 0.9, 0.5), (0, 1.25, 0.39), p["frame"], 0.03)  # saddle between the tanks
    for sx in (-1, 1):  # tank feed lines down to the pump
        x = sx * 0.6
        m.pipe_path([(x, 0.6, 0.55), (x, 0.2, 0.55), (sx * 0.32, -0.05, 0.75)], 0.08, p["pipe"])
        m.cyl(0.11, 0.05, (x, 0.42, 0.55), p["dark_steel"], axis="y", vertices=16)
    m.status_lights([(-0.55, 0.44, 0.95), (0.55, 0.44, 0.95)], r=0.04)

    # turbopump house (middle) with radiator wings and the turbine on top
    m.box((1.7, 1.0, 0.8), (0, 0.0, 0.54), p["frame"], 0.04)
    m.box((1.74, 0.6, 0.08), (0, 0.0, 0.92), p["paint"], 0.015)
    m.rivets((-0.78, -0.51, 0.84), (0.78, -0.51, 0.84), 10, (0, -1, 0), p["steel"], r=0.016)
    for sx in (-1, 1):  # radiator wings along the deck sides, beside the chamber
        x = sx * 1.32
        m.box((0.05, 2.0, 0.08), (sx * 1.02, -1.25, 0.32), p["frame"], 0.01)
        m.box((0.6, 2.0, 0.05), (x, -1.25, 0.42), insulation, 0.01, rotation=(0, sx * 0.3, 0))
        for k in range(11):
            m.box((0.58, 0.02, 0.025), (x, -2.15 + k * 0.18, 0.46), p["steel"], 0.003, rotation=(0, sx * 0.3, 0))
        for y in (-2.1, -0.4):
            m.rod((sx * 1.05, y, 0.15), (sx * 1.3, y, 0.42), 0.03, p["steel"])
        m.pipe_path([(sx * 0.6, -0.4, 0.4), (sx * 0.6, -1.0, 0.4), (sx * 0.42, -1.6, 0.6)], 0.06, p["pipe"])
    m.cyl(0.4, 0.12, (0, 0.0, 1.0), p["dark_steel"], vertices=40)  # turbine housing
    m.torus(0.4, 0.035, (0, 0.0, 1.06), p["trim"])
    wheel = m.spin("turbine", FRAMES, turns=1 / BLADES, location=(0, 0.0, 1.07))
    with m.under(wheel):
        m.cyl(0.09, 0.05, (0, 0, 0.02), p["steel"], vertices=16)
        for k in range(BLADES):
            a = 2 * math.pi * k / BLADES
            m.box((0.3, 0.08, 0.012), (0.18 * math.cos(a), 0.18 * math.sin(a), 0.0), p["steel"], 0.004,
                  rotation=(0.45, 0, a))
    m.box((0.3, 0.12, 0.2), (0, -0.55, 0.4), p["dark_steel"], 0.02)  # pump outlet
    # combustion chamber and throat, gimbal ring, thrust frame
    m.cyl(0.46, 1.0, (0, -1.1, AXIS_Z), p["frame"], axis="y", vertices=40)
    for y in (-0.65, -1.1, -1.55):
        m.cyl(0.5, 0.08, (0, y, AXIS_Z), p["dark_steel"], axis="y", vertices=40)
    m.cone(0.46, 0.36, 0.55, (0, -1.88, AXIS_Z), p["frame"], rotation=(math.pi / 2, 0, 0), vertices=40)
    m.pipe_path([(0, -0.55, 0.5), (0, -0.7, 1.18)], 0.07, p["pipe"])  # injector feed
    m.torus(0.62, 0.05, (0, -1.95, AXIS_Z), p["trim"], rotation=(math.pi / 2, 0, 0))
    m.torus(0.44, 0.06, (0, -2.12, AXIS_Z), p["copper"], rotation=(math.pi / 2, 0, 0))  # cooling manifold
    for sx in (-1, 1):  # gimbal pivots on the thrust frame
        m.cyl(0.08, 0.12, (sx * 0.68, -1.95, AXIS_Z), p["steel"], axis="x", vertices=16)
        m.box((0.14, 0.34, AXIS_Z), (sx * 0.7, -1.95, AXIS_Z / 2 + 0.05), p["frame"], 0.02)
        m.rod((sx * 0.7, -2.1, 0.15), (sx * 0.62, -0.6, 0.3), 0.045, p["steel"])
        m.box((0.3, 0.3, 0.1), (sx * 0.7, -2.2, 0.15), p["dark_steel"], 0.02)
    # the bell: outer skin with cooling tubes, dark inner lining
    before = set(m.root.children_recursive)
    bell_surface(m, 0.0, p["dark_steel"])
    lining = H_material(m, "thr_lining", (0.16, 0.12, 0.10), 0.7, 0.55)
    bell_surface(m, 0.025, lining)
    for k in range(18):  # cooling tubes along the bell
        a = 2 * math.pi * (k + 0.5) / 18
        pts = [bell_point(bell_radius(w) + 0.025, a, w) for w in (0.03, 0.25, 0.6, 1.0, BELL - 0.03)]
        m.pipe_path(pts, 0.022, p["copper"] if k % 2 else p["steel"])
    for w in (0.6, BELL - 0.02):  # stiffening rings
        r = bell_radius(w) + 0.04
        m.torus(r, 0.04, (0, THROAT_Y - w, AXIS_Z), p["frame"], rotation=(math.pi / 2, 0, 0))
    m.torus(bell_radius(BELL) + 0.02, 0.05, (0, THROAT_Y - BELL, AXIS_Z), p["paint"], rotation=(math.pi / 2, 0, 0))
    m.groups["bell"] = set(m.root.children_recursive) - before

    # the burning nozzle (glow frames): hot lining, flame core and plume start
    m.anim("light", "glow", FRAMES)
    groups = m.frame_groups("light")
    for f, g in enumerate(groups):
        with m.under(g):
            rnd = random.Random(40 + f)
            bell_surface(m, 0.045, hot_lining(m))
            k = 0.85 + 0.15 * math.sin(2 * math.pi * f / FRAMES) + rnd.uniform(-0.05, 0.05)
            core = boiler.kit().emitter("thr_core", (0.8, 0.85, 1.0), 1.6)
            mid = boiler.kit().emitter("thr_mid", (0.45, 0.55, 1.0), 0.45)
            for r0, r1, length, mat in ((0.26, 0.1, 1.0, core), (0.3, 0.9, 1.45, mid)):
                length *= k
                m.cone(r0, r1, length, (0, THROAT_Y - 0.1 - length / 2, AXIS_Z), mat,
                       rotation=(math.pi / 2, 0, 0), vertices=32)
    m.groups["light"] = groups

    # pipe connections, drawn only when connected
    for name, (x, y, sx, kind) in PIPES.items():
        g = m.empty(name)
        m.groups[name] = g
        band = p["paint"] if kind == "fuel" else ox_band
        with m.under(g):
            m.rod((sx * 1.45, y, 0.48), (sx * 1.98, y, 0.48), 0.17, p["pipe"])
            m.cyl(0.25, 0.08, (sx * 1.9, y, 0.48), p["frame"], axis="x", vertices=28)
            m.cyl(0.2, 0.1, (sx * 1.84, y, 0.48), band, axis="x", vertices=28)
            m.box((0.3, 0.55, 0.9), (sx * 1.64, y, 0.55), p["dark_steel"], 0.04)  # valve housing
            m.sphere(0.2, (sx * 1.64, y, 1.0), p["frame"], scale=(0.8, 1.2, 0.6))
            m.box((0.32, 0.58, 0.08), (sx * 1.64, y, 0.78), band, 0.01)
            m.cyl(0.05, 0.16, (sx * 1.64, y, 1.12), p["steel"], vertices=12)
            m.torus(0.13, 0.025, (sx * 1.64, y, 1.2), p["hazard"])  # hand wheel
            for k in range(8):
                a = 2 * math.pi * k / 8
                m.sphere(0.022, (sx * 1.95, y + 0.2 * math.cos(a), 0.48 + 0.2 * math.sin(a)), p["steel"])


def H_material(m, name, color, metallic, roughness, **kw):
    return boiler.kit().H["material"](name, color, metallic, roughness, **kw)


def hot_lining(m):
    return H_material(m, "thr_hot", (0.2, 0.1, 0.1), 0.0, 0.5, glow=(1.0, 0.45, 0.75), cold=(0.2, 0.1, 0.1))


def render(stage, m):
    k = boiler.kit()
    every = stage.meshes()
    light = {o for g in m.groups["light"] for o in boiler.objects(g)}
    pipes = {n: boiler.objects(m.groups[n]) for n in PIPES}
    piped = {o for objs in pipes.values() for o in objs}
    turbine = set(k.descendants(m.anims["turbine"]["group"]))
    static = [o for o in every if o not in light and o not in piped and o not in turbine]
    casting = [o for o in static if o not in m.groups["bell"]] + list(turbine)
    parts = [
        {"name": "body", "visible": lambda v: static},
        {"name": "shadow", "visible": lambda v: casting, "passes": ["shadow"]},
        {"name": "turbine", "views": list(range(FRAMES)), "passes": ["color"],
         "pose": lambda f: m.anims["turbine"]["set"](f), "visible": lambda f: list(turbine),
         "holdout": lambda f: static},
        {"name": "light", "views": list(range(FRAMES)), "passes": ["glow"],
         "visible": lambda f: boiler.objects(m.groups["light"][f]), "holdout": lambda f: static},
    ]
    for name in PIPES:
        parts.append({"name": name, "passes": ["color"],
                      "visible": lambda v, n=name: pipes[n], "holdout": lambda v: static})
    meta = boiler.render_parts(stage, parts)
    rim = (0, THROAT_Y - BELL, AXIS_Z - bell_radius(BELL))  # lower lip of the bell: where the flame starts
    meta["points"] = {"flame": boiler.screen(stage, rim)}
    return meta


FAMILY = {"key": "thruster", "build": build, "render": render, "tiers": [1], "icon_view": (-30, 40)}
