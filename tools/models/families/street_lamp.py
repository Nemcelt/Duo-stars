"""Street lamp (1x1): a steel mast on a concrete footing carrying six
floodlights in two rows. Look A "site floodlights", chosen by the owner
(2026-12-29). It rises above its box like the electric poles (FIT_TOP_FREE);
its sides and bottom keep to it.

Single (tier 1); parts and render of large_lamp.py.
"""

import math

from families import large_lamp


def build(m):
    p = m.p
    m.light_group = m.empty("light")
    m.box((0.62, 0.56, 0.16), (0, 0, 0.08), p["concrete"], 0.03)
    m.cyl(0.17, 0.06, (0, 0, 0.18), p["dark_steel"], vertices=28)
    m.cone(0.085, 0.055, 2.3, (0, 0, 1.32), p["steel"])
    m.cyl(0.1, 0.34, (0, 0, 0.62), p["paint"], vertices=28)
    m.box((0.2, 0.1, 0.26), (0, -0.11, 0.98), p["dark_steel"], 0.02)  # junction box
    tilt = (math.radians(-8), 0, 0)  # the lamps look forward, a little down
    for z in (2.18, 2.52):
        m.box((0.9, 0.07, 0.06), (0, 0, z), p["dark_steel"], 0.015)
        for x in (-0.31, 0, 0.31):
            m.box((0.27, 0.12, 0.29), (x, -0.09, z), p["paint"], 0.025, rotation=tilt)
            with m.under(m.light_group):
                m.box((0.215, 0.03, 0.235), (x, -0.15, z - 0.005), large_lamp.bulb(), 0.01, rotation=tilt)
    m.cyl(0.05, 0.1, (0, 0, 2.62), p["steel"], vertices=16)


FAMILY = {"key": "street-lamp", "build": build, "render": large_lamp.render, "tiers": (1,), "icon_view": (20, 30),
          "box": (-0.5, -0.5, 0.5, 0.5)}
