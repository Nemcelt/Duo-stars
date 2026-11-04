"""Survey probes (docs/NAUVIS.md, part D), rendered in Blender (imported by
render.py, which calls register(); make.py reads TECHNOLOGIES).

One probe per satellite (prototypes/survey-probes.lua): a gold-foil body with
two solar wings, a dish antenna and an engine bell, and a ring of lights in
the satellite's colour (render.py SAT_STYLE) so the five read apart.
  duo-stars-<satellite>-probe   icon, and the research picture of the same name
"""

import math

H = {}  # render.py helpers, filled by register()

SATELLITES = ("lumen", "cendre", "ion", "muta", "givre")
NAMES = [f"duo-stars-{s}-probe" for s in SATELLITES]
# Research pictures (make.py): each probe research shows its probe.
TECHNOLOGIES = {name: name for name in NAMES}
VIEW = (35, 30)


def register(namespace):
    """Called by render.py with its globals: adds the models and their icon views."""
    H.update(namespace)
    models, views = namespace["MODELS"], namespace["ICON_VIEW"]
    for key, name in zip(SATELLITES, NAMES):
        models[name] = (lambda k: lambda p: model_probe(p, k))(key)
        views[name] = VIEW


# Lumen has no SAT_STYLE in render.py: its gold light.
LUMEN_ACCENT = (1.0, 0.78, 0.40)


def model_probe(p, key):
    m = H["material"]
    accent = LUMEN_ACCENT if key == "lumen" else H["SAT_STYLE"][key]["accent"]
    # a soft glow: at full strength every colour renders white
    light = m(f"probe_{key}_light", accent, 0.0, 0.3, emit=(accent, 0.5))
    foil = m("probe_foil", (1.0, 0.74, 0.30), 1.0, 0.38, noise=0.45)
    solar = m("probe_solar", (0.04, 0.07, 0.24), 0.6, 0.18)
    frame = p["steel"]

    # body: an octagonal drum in gold foil, banded with steel
    H["cylinder"](0.22, 0.38, (0, 0, 0.34), foil, vertices=8, bevel=0.015)
    for z in (0.16, 0.52):
        H["cylinder"](0.235, 0.035, (0, 0, z), frame, vertices=8)
    # a lit band and a ring of lights in the satellite's colour
    H["torus"](0.228, 0.03, (0, 0, 0.42), light)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        H["sphere"](0.04, (0.225 * math.cos(a), 0.225 * math.sin(a), 0.26), light)

    # solar wings on arms, either side
    for side in (-1, 1):
        H["cylinder"](0.018, 0.2, (side * 0.31, 0, 0.34), frame, rotation=(0, math.pi / 2, 0), vertices=12)
        H["box"]((0.5, 0.26, 0.022), (side * 0.66, 0, 0.34), solar, 0.006)
        H["box"]((0.52, 0.02, 0.03), (side * 0.66, 0, 0.34), frame, 0.004)  # spar
        for k in (-1, 1):
            H["box"]((0.02, 0.27, 0.028), (side * (0.66 + k * 0.125), 0, 0.34), frame, 0.003)

    # dish antenna on a mast, its feed lit in the satellite's colour
    H["cylinder"](0.03, 0.12, (0, 0, 0.59), frame, vertices=16)
    H["cone"](0.04, 0.2, 0.07, (0, 0, 0.68), p["white"])
    H["cylinder"](0.012, 0.16, (0, 0, 0.78), frame, vertices=8)
    H["sphere"](0.04, (0, 0, 0.87), light)

    # engine bell underneath
    H["cone"](0.13, 0.06, 0.13, (0, 0, 0.09), p["dark_steel"])
