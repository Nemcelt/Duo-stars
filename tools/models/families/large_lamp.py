"""Large lamp (1x1): the base game's caged bulb, bigger, on a painted square
foot. Look A "site floodlights", chosen by the owner (2026-12-29). Also the
shared lamp helpers (street_lamp.py imports them).

Single (tier 1). Parts, as the small lamp's:
  off     the lamp, unlit (picture_off)
  shadow  its shadow (picture_off)
  on      the lit bulb only, the rest held out (picture_on, tinted by the circuit colour)
  glow    the lit bulb in the glow pass (picture_on, drawn as glow)
"""

import math

from families import kit

LIT = (1.0, 0.93, 0.80)
GLOW_SHARE = 0.3  # the glow is added on top of the lit picture: kept faint so the cage stays visible


def bulb():
    """Milky glass, warm white in the glow pass."""
    return kit.H["material"]("flood_bulb", (0.95, 0.90, 0.78), 0.0, 0.2, glow=tuple(GLOW_SHARE * c for c in LIT),
                             cold=(0.80, 0.77, 0.68))


def build(m):
    p = m.p
    y = -0.2  # stands in from the back edge by its height

    def at(x, dy, z):
        return x, y + dy, z

    m.light_group = m.empty("light")
    m.box((0.78, 0.56, 0.08), at(0, 0, 0.04), p["dark_steel"], 0.03)
    m.box((0.62, 0.44, 0.05), at(0, 0, 0.10), p["paint"], 0.02)
    m.cyl(0.24, 0.05, at(0, 0, 0.145), p["steel"], vertices=40)
    with m.under(m.light_group):
        m.sphere(0.24, at(0, 0, 0.31), bulb(), scale=(1, 0.78, 0.8))  # squat: reads as round on screen
    for k in range(4):  # the cage
        a = math.pi / 4 + k * math.pi / 2
        m.pipe_path([at(math.cos(a) * r, math.sin(a) * r, z)
                     for r, z in ((0.25, 0.15), (0.27, 0.32), (0.19, 0.48), (0, 0.55))], 0.014, p["dark_steel"])
    m.torus(0.268, 0.013, at(0, 0, 0.32), p["dark_steel"])
    m.cyl(0.07, 0.045, at(0, 0, 0.555), p["paint"], vertices=24)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.028, 0.03, at(sx * 0.31, sy * 0.22, 0.09), p["steel"], vertices=6)


def render(stage, m):
    stage.fit()
    every = stage.meshes()
    light = kit.descendants(m.light_group)
    body = [o for o in every if o not in light]
    frame = stage.frame_of(every, kit.GLOW_MARGIN)
    shadow = stage.shadow_frame_of(every)
    stage.shoot("off-0-color", frame, "color", every, samples=96)
    stage.shoot("shadow-0-shadow", shadow, "shadow", every, samples=32)
    stage.shoot("glow-0-glow", frame, "glow", light, holdout=body, samples=64)
    for obj in light:
        obj.data.materials[0] = kit.emitter("flood_lit", LIT, 1.0)
    stage.shoot("on-0-color", frame, "color", light, holdout=body, samples=64)
    parts = {}
    for name, f, passes in (("off", frame, ["color"]), ("shadow", shadow, ["shadow"]), ("on", frame, ["color"]),
                            ("glow", frame, ["glow"])):
        parts[name] = {"files": [f"{name}-0"], "frame": f["frame"], "shift": f["shift"], "passes": passes,
                       "line_length": 1}
    return {"parts": parts}


FAMILY = {"key": "large-lamp", "build": build, "render": render, "tiers": (1,), "icon_view": (20, 30),
          "box": (-0.5, -0.5, 0.5, 0.5)}
