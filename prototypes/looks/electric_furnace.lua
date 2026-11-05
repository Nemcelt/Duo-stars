-- Electric furnace (tools/models/families/electric_furnace.py): the molten
-- bath bubbles and a pulse climbs the induction coils while it works.

local looks = require("prototypes.looks.kit")

return {
  line = "electric-furnace",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = looks.crafting_graphics(key, tier, sheet, {
      speed = 0.4,
      light = {point = "light", color = {r = 1, g = 0.6, b = 0.25}, size = 7, intensity = 0.45},
    })
    proto.graphics_set_flipped = nil
  end,
}
