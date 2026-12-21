"""Active-provider chest as built (1x1, one direction): the model of its item icon
(tools/models/families/research/logistics.py), lower and shallower so it
stays inside its tile; its icon is the same render."""

from families.research import CATALOG
from families.research.logistics import on_its_tile

FAMILY = {"key": "active-provider-chest", "build": on_its_tile(CATALOG["item-active-provider-chest"][0]), "directions": 1, "tiers": [1],
          "icon_view": CATALOG["item-active-provider-chest"][1]}
