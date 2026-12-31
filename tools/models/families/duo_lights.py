"""The Duo stripes that tell a machine at work from one at rest (look A of
tmp/maquette-retouches.html, owner's choice, 2026-12-30): an amber and a blue
stripe, dark at rest, lit in the glow pass, which the game draws only while the
machine works. Shared by every pipeline (families, petrochemistry, render.py).
"""

import math

AMBER, BLUE = (1.0, 0.30, 0.02), (0.05, 0.22, 1.0)  # deep: the light adds to the dark stripe under it
LEVEL = 0.7  # brighter, the two colours burn out to white
PAINT = ((0.80, 0.52, 0.10), (0.16, 0.36, 0.95))  # icons: the plain Duo colours
ICON = {"on": False}  # set by render.py's render_icon


def pair(material, dull=False):
    """(amber, blue) materials, from render.py's `material`. `dull`: greyer at
    rest, for the buildings whose tiers repaint every saturated colour
    (make-graphics.py)."""
    if ICON["on"]:
        return tuple(material(f"duo_light_{name}", color, 0.35, 0.45) for name, color in zip(("amber", "blue"), PAINT))
    cold = ((0.15, 0.137, 0.12), (0.105, 0.12, 0.143)) if dull else ((0.20, 0.12, 0.03), (0.03, 0.07, 0.20))
    return tuple(material(f"duo_light_{name}", color, 0.0, 0.35, glow=color, cold=dark, even=LEVEL)
                 for name, color, dark in (("amber", AMBER, cold[0]), ("blue", BLUE, cold[1])))


def footing(box, mats, half, z, bars, width=0.055, gap=0.1):
    """The pair lying on the edge of a footing: for each (angle, shift, length)
    of `bars`, a stripe at `half` from the centre and its twin `gap` inside.
    Angle 0 is the front, pi / 2 the east side, pi the back; `half` is the same
    for all, or one value per bar."""
    for k, (angle, shift, length) in enumerate(bars):
        c, s = math.cos(angle), math.sin(angle)
        edge = half[k] if isinstance(half, (tuple, list)) else half
        for n, mat in enumerate(mats):
            d = edge - n * gap
            box((length - 0.12 * n, width, 0.04), (d * s + shift * c, -d * c + shift * s, z), mat, 0.006,
                rotation=(0, 0, angle))


FRONT, EAST, BACK, WEST = 0.0, math.pi / 2, math.pi, -math.pi / 2
