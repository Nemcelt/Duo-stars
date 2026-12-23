"""Maglev cargo wagon (tools/models/families/trains/maglev.py): 128 rotated
directions (back equals front) and 2 x 40 slopes, with mask, shadow and lights."""

from families.trains import maglev

FAMILY = {"key": "maglev-cargo-wagon", "build": maglev.cargo, "render": lambda stage, m: maglev.render(stage, m, half=True), "tiers": [1], "icon_view": (-40, 40)}
