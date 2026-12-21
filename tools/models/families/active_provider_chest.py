"""Active-provider chest as built (1x1, one direction): the model of its item icon
(tools/models/families/research/logistics.py), so the chest on the ground
and its icon look the same."""

from families.research import CATALOG

FAMILY = {"key": "active-provider-chest", "build": CATALOG["item-active-provider-chest"][0], "directions": 1, "tiers": [1],
          "icon_view": CATALOG["item-active-provider-chest"][1]}
