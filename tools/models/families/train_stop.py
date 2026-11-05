"""Train stop: a Duo Stars station pylon beside the track. A concrete pad
with a control cabinet, a steel mast and a truss arm reaching over the rail
(2 tiles to the left of the stop, facing north), two arm lamps over the
track, and a station sign on the mast top that carries the runtime tint
(the stop colour). On the rail: a stop bar and hazard plates.

Parts, 4 directions each (one frame per direction):
  bottom1, shadow1     pad, cabinet and the lower mast (animations)
  top1, topmask1       upper mast, arm, lamps and sign (top_animations, over trains)
  ground1              the rail markings (rail_overlay_animations)
  lamp<1|2><g|r>1      the glow of each arm lamp, green and red (light1, light2)
"""

import math

from families import kit, trains
from families.kit import descendants
from families.trains import Poses, render_set
from families.trains.signals import LAMP

RAIL_X = -2.0  # the rail centre when the stop faces north
SPLIT = 1.25  # below: bottom, above: top (drawn over trains)
ARM_Z = 2.55


def build(m):
    p = trains.materials(m)
    mat = kit.H["material"]
    bottom = m.empty("bottom")
    top = m.empty("top")
    ground = m.empty("ground")
    with m.under(bottom):
        m.box((0.95, 0.95, 0.1), (0, 0, 0.05), p["concrete"], 0.03)
        m.box((0.97, 0.97, 0.03), (0, 0, 0.095), p["hazard"], 0.008)
        m.box((0.85, 0.85, 0.04), (0, 0, 0.12), p["concrete"], 0.02)
        m.box((0.42, 0.36, 0.62), (0.12, 0.18, 0.45), p["frame"], 0.03)  # control cabinet
        m.box((0.03, 0.26, 0.2), (-0.1, 0.18, 0.56), p["window"], 0.01)  # its screen, facing the rail
        m.box((0.44, 0.38, 0.04), (0.12, 0.18, 0.77), p["amber"], 0.01)
        for k in range(3):
            m.box((0.025, 0.28, 0.02), (0.34, 0.18, 0.3 + 0.08 * k), p["dark_steel"], 0.004)
        m.box((0.24, 0.24, SPLIT - 0.14), (0.05, -0.2, 0.14 + (SPLIT - 0.14) / 2), p["dark_steel"], 0.03)  # mast
        m.box((0.26, 0.26, 0.3), (0.05, -0.2, 0.32), p["hazard"], 0.01)
    with m.under(top):
        h = ARM_Z + 0.12 - SPLIT
        m.box((0.24, 0.24, h), (0.05, -0.2, SPLIT + h / 2), p["dark_steel"], 0.03)
        for z in (SPLIT + 0.4, SPLIT + 0.9):
            m.box((0.27, 0.27, 0.04), (0.05, -0.2, z), p["amber"], 0.008)
        # truss arm over the track
        x0, x1 = 0.0, RAIL_X - 0.55
        for dz in (-0.1, 0.1):
            m.rod((x0, -0.2, ARM_Z + dz), (x1, -0.2, ARM_Z + dz), 0.03, p["frame"], vertices=10)
        n = 6
        for k in range(n):
            xa = x0 + (x1 - x0) * k / n
            xb = x0 + (x1 - x0) * (k + 1) / n
            m.rod((xa, -0.2, ARM_Z - 0.1), (xb, -0.2, ARM_Z + 0.1), 0.016, p["frame"], vertices=6)
        m.rod((0.05, -0.2, ARM_Z - 0.6), (-0.7, -0.2, ARM_Z - 0.1), 0.025, p["frame"], vertices=8)  # brace
        m.box((0.24, 0.3, 0.3), (x1, -0.2, ARM_Z), p["tint"], 0.03)  # arm end hood
        # the lamps, hanging over the track, lens towards the train (south)
        m.lamp_lenses = {}
        for name, x in (("1", RAIL_X - 0.2), ("2", RAIL_X + 0.2)):
            m.box((0.2, 0.16, 0.2), (x, -0.25, ARM_Z - 0.2), p["dark_steel"], 0.02)
            off = m.cyl(0.07, 0.04, (x, -0.34, ARM_Z - 0.2), p["black"], axis="y", vertices=20)
            m.lamp_lenses[name] = {}
            for state, colour in (("g", LAMP["green"]), ("r", LAMP["red"])):
                lit = mat(f"stop_lamp_{state}", tuple(0.3 * c for c in colour), 0.0, 0.2, glow=colour,
                          cold=tuple(0.3 * c for c in colour))
                lens = m.cyl(0.07, 0.045, (x, -0.345, ARM_Z - 0.2), lit, axis="y", vertices=20)
                lens.hide_render = True
                m.lamp_lenses[name][state] = lens
            m.lamp_lenses[name]["off"] = off
        # the station sign on the mast top (the stop colour)
        m.box((0.16, 0.16, 0.5), (0.05, -0.2, ARM_Z + 0.4), p["dark_steel"], 0.02)
        m.box((1.1, 0.08, 0.5), (0.05, -0.27, ARM_Z + 0.55), p["tint"], 0.03)
        m.box((1.16, 0.1, 0.05), (0.05, -0.27, ARM_Z + 0.82), p["frame"], 0.01)
        m.box((1.16, 0.1, 0.05), (0.05, -0.27, ARM_Z + 0.28), p["frame"], 0.01)
        m.box((0.7, 0.02, 0.12), (0.05, -0.315, ARM_Z + 0.55), p["white"], 0.005)
    with m.under(ground):  # rail markings (flat decals)
        m.box((1.5, 0.16, 0.012), (RAIL_X, 0.0, 0.006), p["white"], 0.0)
        for y in (-0.55, -1.15):
            m.box((0.7, 0.36, 0.012), (RAIL_X, y, 0.006), p["hazard"], 0.0)
    m.parts = {"bottom": bottom, "top": top, "ground": ground}


def render(stage, m):
    poses = Poses(stage, [(k / 4, 0.0) for k in range(4)])
    bottom = descendants(m.parts["bottom"])
    lenses = {o for d in m.lamp_lenses.values() for k, o in d.items() if k != "off"}
    top = [o for o in descendants(m.parts["top"]) if o not in lenses]
    ground = descendants(m.parts["ground"])
    parts = {}
    for name, objs, extra in (("bottom", bottom, {}), ("top", top, {}), ("ground", ground, {})):
        got, frame = render_set(stage, name, poses, objs, per_file=4)
        parts.update(got)
        if name == "top":
            paint = trains.tinted(objs, m.p)
            got, _ = render_set(stage, "topmask", poses, paint, holdout=[o for o in objs if o not in paint],
                                frame=frame, per_file=4, samples=24)
            parts.update(got)
            for lamp, states in m.lamp_lenses.items():
                for state in ("g", "r"):
                    visible = [o for o in top if o is not states["off"]] + [states[state]]
                    got, _ = render_set(stage, f"lamp{lamp}{state}", poses, visible, "glow", frame=frame, per_file=4)
                    parts.update(got)
    got, _ = render_set(stage, "shadow", poses, bottom + top, "shadow", per_file=4)
    parts.update(got)
    return {"parts": parts}


FAMILY = {"key": "train-stop", "build": build, "render": render, "tiers": [1], "icon_view": (-30, 40)}
