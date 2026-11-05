"""Cargo wagon: a ribbed steel box van on the shared chassis and bogies
(tools/models/families/trains). The whole box (sides, ends, roof and hatch
lids) carries the runtime tint, so the cargo colour of the wagon reads
from afar; steel ribs, a top rim and corner posts frame it.

Three roof hatches open when the wagon loads: their lids slide apart over a
dark hold (horizontal_doors and vertical_doors: 8 frames each, rendered at
the straight orientations).

Parts: r* rotated (128 directions, back equals front), s* sloped (2 facings
x 40 slopes), each with mask and shadow; doorh*, doorv* and their masks.
"""

import math

from families import trains
from families.trains import bogies, chassis, duo_badge, render_wagon

LENGTH = 5.5
WIDTH = 1.64
TOP = 1.52
HATCHES = (-1.8, 0.0, 1.8)
HATCH = (1.04, 1.3)  # opening, x by y


def build(m):
    p = trains.materials(m)
    deck = chassis(m, length=5.8)
    L, W = LENGTH, WIDTH
    h = TOP - deck
    m.box((W, L, h), (0, 0, deck + h / 2), p["tint"], 0.03)
    m.box((W + 0.05, L + 0.05, 0.07), (0, 0, deck + 0.04), p["dark_steel"], 0.015)  # bottom rail
    m.box((W + 0.05, L + 0.05, 0.06), (0, 0, TOP - 0.02), p["frame"], 0.015)  # top rim
    for sx in (-1, 1):
        x = sx * (W / 2 + 0.012)
        for k in range(13):  # side ribs
            y = -L / 2 + 0.15 + k * (L - 0.3) / 12
            m.box((0.035, 0.06, h - 0.08), (x, y, deck + h / 2), p["frame"], 0.008)
        for y in (-L / 2, L / 2):  # corner posts
            m.box((0.08, 0.08, h + 0.04), (sx * (W / 2), y, deck + h / 2), p["dark_steel"], 0.015)
        m.box((0.03, L - 0.3, 0.04), (x, 0, deck + 0.42), p["frame"], 0.006)  # mid-height rail
        duo_badge(m, (x + sx * 0.02, 1.02, deck + 0.62), sx)
        m.box((0.025, 0.5, 0.16), (x + sx * 0.02, -1.02, deck + 0.62), p["dark_steel"], 0.006)  # data plate
        m.box((0.03, 0.42, 0.04), (x + sx * 0.03, -1.02, deck + 0.66), p["white"], 0.004)
        m.box((0.03, 0.3, 0.03), (x + sx * 0.03, -1.02, deck + 0.58), p["amber"], 0.004)
    for sy in (-1, 1):  # end walls: ribs, a ladder
        y = sy * (L / 2 + 0.012)
        for k in range(4):
            m.box((W - 0.12, 0.035, 0.05), (0, y, deck + 0.18 + k * 0.22), p["frame"], 0.006)
        for k in range(5):
            m.box((0.34, 0.03, 0.02), (0.45, y + sy * 0.04, deck + 0.1 + k * 0.17), p["yellow"], 0.004)
        for x in (0.28, 0.62):
            m.rod((x, y + sy * 0.04, deck + 0.05), (x, y + sy * 0.04, TOP + 0.05), 0.012, p["yellow"], vertices=6)
    # roof: walkway strips between the hatches, hatch frames, the hatches
    m.box((W - 0.06, L - 0.06, 0.03), (0, 0, TOP + 0.01), p["tint"], 0.01)
    doors = m.empty("doors")
    lids = []
    with m.under(doors):
        for hy in HATCHES:
            hx, hl = HATCH
            m.box((hx, hl, 0.012), (0, hy, TOP + 0.03), p["black"], 0.002)  # the dark hold
            m.box((hx * 0.8, hl * 0.8, 0.01), (0, hy, TOP + 0.034), p["dark_steel"], 0.002)
            for sx in (-1, 1):
                lid = m.empty("lid", doors, location=(sx * hx / 4, hy, TOP + 0.07))
                with m.under(lid):
                    m.box((hx / 2 + 0.02, hl + 0.06, 0.05), (0, 0, 0), p["tint"], 0.012)
                    for k in (-1, 0, 1):
                        m.box((hx / 2 - 0.06, 0.035, 0.025), (0, k * 0.4, 0.03), p["frame"], 0.006)
                    m.box((0.03, hl * 0.6, 0.04), (sx * (hx / 4 - 0.02), 0, 0.03), p["dark_steel"], 0.006)
                lids.append((lid, sx))
    for hy in HATCHES:  # fixed hatch coamings
        hx, hl = HATCH
        for sy in (-1, 1):
            m.box((hx + 0.12, 0.05, 0.06), (0, hy + sy * (hl / 2 + 0.05), TOP + 0.05), p["frame"], 0.01)
    # roof rails along both edges, for the hatch lids to slide on
    for sx in (-1, 1):
        m.box((0.05, L - 0.2, 0.04), (sx * (W / 2 - 0.06), 0, TOP + 0.05), p["frame"], 0.008)

    def open_doors(t):
        t = t * t * (3 - 2 * t)
        for lid, sx in lids:
            lid.location.x = sx * (HATCH[0] / 4 + 0.5 * t)
            lid.location.z = TOP + 0.07 + 0.06 * min(1.0, 4 * t)

    m.open_doors = open_doors
    m.doors = doors
    # brake gear and air reservoirs between the bogies
    m.cyl(0.11, 1.4, (0.35, 0, 0.32), p["steel"], axis="y", vertices=20)
    m.box((0.5, 0.8, 0.14), (-0.35, 0, 0.34), p["dark_steel"], 0.02)
    bogies(m)


def render(stage, m):
    return render_wagon(stage, m, half=True, doors=(m.doors, m.open_doors))


FAMILY = {"key": "cargo-wagon", "build": build, "render": render, "tiers": [1], "icon_view": (-40, 40)}
