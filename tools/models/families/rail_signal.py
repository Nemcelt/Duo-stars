"""Rail signal: a low armoured Duo Stars signal cabinet beside the rail with
three lamp hoods in a column (green, amber, red, 0.5 tile apart as the
prototype's lights), rendered in 16 directions x 3 states (the lit lamp
bright, its glow in the light layer). See tools/models/families/trains/signals.py.
"""

from families import trains
from families.trains import signals

STATES = ("green", "yellow", "red")  # signal_color_to_structure_frame_index order


def build(m):
    trains.materials(m)
    lenses = signals.lens_materials(m)
    top = signals.cabinet(m, 1.45)
    m.lenses = {}
    for colour, y in zip(STATES, (0.5, 0.0, -0.5)):
        signals.lamp(m, (0, y, top), colour, lenses, m.lenses)
    m.box((0.06, 0.06, 0.5), (0.24, -0.75, 0.25), m.p["yellow"], 0.01)  # marker post


def render(stage, m):
    return signals.render_signal(stage, m, STATES)


FAMILY = {"key": "rail-signal", "build": build, "render": render, "tiers": [1], "icon_view": (-30, 45)}
