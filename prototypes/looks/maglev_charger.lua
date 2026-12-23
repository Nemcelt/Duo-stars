-- Maglev charging post (tools/models/families/maglev_charger.py): its coil
-- head and its batteries glow while it charges.

local looks = require("prototypes.looks.kit")

return {
  entity = {type = "furnace", name = "duo-stars-maglev-charger"},
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = looks.crafting_graphics(key, tier, sheet, {
      light = {point = "light", color = {r = 0.25, g = 0.65, b = 1}, size = 8, intensity = 0.5},
    })
    proto.graphics_set_flipped = nil
  end,
}
