"""Maglev charging post (tools/models/families/trains/maglev.py): 3 x 3, one direction."""

from families.trains import maglev

FAMILY = {"key": "maglev-charger", "build": maglev.post, "tiers": [1], "icon_view": (26, 42)}
