"""Thruster (4x5, one direction, no tiers), after the base game's: one long
engine lying on its frame, a white pump head at the north from which fat
copper hoses loop round to the combustion chamber, and a great bell nozzle of
overlapping plates hanging over space to the south. The turbopump wheel turns
on its back; the fuel side is amber, the oxidizer side blue.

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
from families import cargo_bay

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


def build(m):
    p = m.p
    m.groups = {}
    white, copper = cargo_bay.white_hull(), p["copper"]
    ox_band = H_material(m, "thr_ox_band", (0.18, 0.42, 0.85), 0.3, 0.4)
    # an open thrust frame on the deck, not a slab
    for sx in (-1, 1):
        m.box((0.36, 4.7, 0.14), (sx * 1.35, 0, 0.09), p["dark_steel"], 0.03)
        m.box((0.3, 4.5, 0.05), (sx * 1.35, 0, 0.18), p["frame"], 0.02)
        for y in (-1.9, -0.6, 0.9, 2.0):
            m.box((0.42, 0.18, 0.07), (sx * 1.35, y, 0.21), p["hazard"], 0.01)
    for y in (-2.0, -0.8, 0.5, 1.9):
        m.box((3.0, 0.24, 0.12), (0, y, 0.09), p["frame"], 0.03)

    # the pump head (north): a white block between two pump drums
    m.box((1.25, 1.0, 0.62), (0, 1.35, 0.5), white, 0.12)
    m.box((0.95, 0.7, 0.12), (0, 1.3, 0.84), p["frame"], 0.04)
    m.box((0.5, 0.5, 0.06), (0, 1.28, 0.92), p["paint"], 0.02)
    m.rivets((-0.5, 0.86, 0.72), (0.5, 0.86, 0.72), 7, (0, -1, 0), p["steel"], r=0.02)
    for sx, band in ((-1, p["paint"]), (1, ox_band)):
        m.cyl(0.42, 1.1, (sx * 0.92, 1.2, 0.52), white, axis="y", vertices=44)
        m.sphere(0.42, (sx * 0.92, 1.74, 0.52), white, scale=(1, 0.35, 1))
        for y in (0.78, 1.6):
            m.cyl(0.44, 0.12, (sx * 0.92, y, 0.52), band, axis="y", vertices=44)
        m.cyl(0.3, 0.12, (sx * 0.92, 0.62, 0.52), p["dark_steel"], axis="y", vertices=32)
        # fat ribbed hoses, looping out from the head and back into the chamber
        cargo_bay.hose(m, [(sx * 0.5, 1.7, 0.8), (sx * 1.0, 1.95, 0.42), (sx * 1.5, 1.5, 0.5), (sx * 1.52, 0.7, 0.62),
                           (sx * 1.15, 0.05, 0.8), (sx * 0.66, -0.25, 0.9)], 0.17, copper, step=0.08)
        cargo_bay.hose(m, [(sx * 0.92, 0.55, 0.52), (sx * 1.05, 0.1, 0.45), (sx * 0.95, -0.7, 0.5),
                           (sx * 0.62, -1.35, 0.6)], 0.12, copper)
        m.cyl(0.13, 0.5, (sx * 0.72, -0.9, 1.0), white, axis="y", vertices=24)  # igniter bottles
        m.cyl(0.14, 0.08, (sx * 0.72, -0.9, 1.0), band, axis="y", vertices=24)
    m.status_lights([(-0.3, 0.84, 0.5), (0.3, 0.84, 0.5)], r=0.045)
    # the engine block and the turbopump on its back
    m.cyl(0.72, 1.0, (0, 0.25, AXIS_Z), p["frame"], axis="y", vertices=52)
    for y in (0.7, -0.2):
        m.cyl(0.77, 0.12, (0, y, AXIS_Z), white, axis="y", vertices=52)
    m.cyl(0.46, 0.18, (0, 0.25, 1.46), p["dark_steel"], vertices=44)
    m.torus(0.45, 0.045, (0, 0.25, 1.55), p["paint"])
    wheel = m.spin("turbine", FRAMES, turns=1 / BLADES, location=(0, 0.25, 1.57))
    with m.under(wheel):
        m.cyl(0.11, 0.07, (0, 0, 0.02), p["steel"], vertices=16)
        for k in range(BLADES):
            a = 2 * math.pi * k / BLADES
            m.box((0.34, 0.1, 0.012), (0.23 * math.cos(a), 0.23 * math.sin(a), 0.0), p["steel"], 0.004,
                  rotation=(0.45, 0, a))
    # combustion chamber and throat, gimbal ring, thrust frame
    m.cyl(0.6, 1.3, (0, -0.95, AXIS_Z), white, axis="y", vertices=48)
    for y in (-0.5, -0.95, -1.4):
        m.cyl(0.64, 0.1, (0, y, AXIS_Z), p["dark_steel"], axis="y", vertices=48)
    m.box((0.5, 0.7, 0.1), (0, -0.95, AXIS_Z + 0.62), p["paint"], 0.03)
    m.cone(0.6, 0.38, 0.55, (0, -1.85, AXIS_Z), p["frame"], rotation=(math.pi / 2, 0, 0), vertices=40)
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
    for k in range(16):  # overlapping plates along the bell, standing proud at the lip
        a = 2 * math.pi * (k + 0.5) / 16
        for j, (w0, w1) in enumerate(((0.12, 0.62), (0.55, 1.12), (1.02, BELL + 0.02))):
            w = (w0 + w1) / 2
            r0, r1 = bell_radius(w0), bell_radius(w1)
            half = math.pi * (r0 + r1) / 2 / 16
            plate = m.box((2 * half * 0.86, w1 - w0, 0.035), bell_point(bell_radius(w) + 0.045, a, w),
                          (white, p["frame"], p["paint_dark"])[j], 0.012)
            slope = math.atan2(r1 - r0, w1 - w0)
            from mathutils import Matrix
            turn = Matrix.Rotation(-(a - math.pi / 2), 4, "Y") @ Matrix.Rotation(-slope, 4, "X")
            plate.rotation_euler = turn.to_euler()
    for k in range(16):  # ribs in the gaps between the plates
        a = 2 * math.pi * k / 16
        m.pipe_path([bell_point(bell_radius(w) + 0.05, a, w) for w in (0.06, 0.2, 0.4, 0.7, 1.05, BELL)], 0.026,
                    copper if k % 2 else p["steel"])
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
    m.anims.pop("light")  # rendered from the groups; an unlit engine in the icon
    for g in groups:
        for obj in boiler.objects(g):
            obj.hide_render = True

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
