"""Rail chain signal: the short Duo Stars signal cabinet with one big lamp
under a hood that shows the chain state (red, amber, green, blue), with two
fixed blue marker studs that tell it from a plain signal. 16 directions x 4
states. See tools/models/families/trains/signals.py.
"""

from families import trains
from families.trains import signals

STATES = ("red", "yellow", "green", "blue")  # signal_color_to_structure_frame_index order


def build(m):
    trains.materials(m)
    lenses = signals.lens_materials(m)
    top = signals.cabinet(m, 0.7, width=0.46)
    p = m.p
    m.lenses = {}
    m.cyl(0.21, 0.08, (0, 0, top + 0.04), p["frame"], vertices=32)
    for colour in STATES:  # one lens per colour at the same place: the state shows one
        off, on = lenses[colour]
        lens_off = m.sphere(0.15, (0, 0, top + 0.12), off, scale=(1, 1, 0.55))
        lens_on = m.sphere(0.15, (0, 0, top + 0.12), on, scale=(1, 1, 0.55))
        m.lenses[colour] = [(lens_off, lens_on)]
        lens_off.hide_render = True
        lens_on.hide_render = colour != "green"  # the icon shows it green
    m.torus(0.2, 0.025, (0, 0, top + 0.1), p["steel"])
    m.box((0.42, 0.05, 0.14), (0, 0.22, top + 0.16), p["dark_steel"], 0.015)  # hood
    for y in (-0.27, 0.27):  # chain marker studs
        m.cyl(0.04, 0.03, (0.16, y, top), p["duo_blue"], vertices=12)


def render(stage, m):
    return signals.render_signal(stage, m, STATES, exclusive=True)


FAMILY = {"key": "rail-chain-signal", "build": build, "render": render, "tiers": [1], "icon_view": (-30, 45)}
