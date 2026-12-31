-- Assembling machine (tools/models/families/assembling_machine.py): the
-- crafting head turns while the machine works.

local looks = require("prototypes.looks.kit")

return {
  line = "assembling-machine",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = looks.crafting_graphics(key, tier, sheet, {
      speed = 0.5,
      light = {point = "light", color = {r = 1, g = 0.85, b = 0.6}, size = 6, intensity = 0.35},
    })
    proto.graphics_set_flipped = nil
    looks.module_icons(proto, 0.38)  -- between the recipe and the stripes
  end,
}
