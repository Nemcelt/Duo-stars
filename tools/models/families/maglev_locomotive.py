"""Maglev locomotive (tools/models/families/trains/maglev.py): 256 rotated
directions and 4 x 40 slopes, each with mask, shadow and lights."""

from families.trains import maglev

FAMILY = {"key": "maglev-locomotive", "build": maglev.loco, "render": maglev.render, "tiers": [1], "icon_view": (-40, 40)}
