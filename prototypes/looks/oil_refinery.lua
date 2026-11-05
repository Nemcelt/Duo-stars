-- Oil refinery (tools/models/families/oil_refinery.py): the flare burns and
-- the heater's peep windows glow while it works.

local looks = require("prototypes.looks.kit")
local plant = require("prototypes.looks.chemical_plant")

return {
  line = "oil-refinery",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = plant.machine_graphics(key, tier, sheet, {
      speed = 0.5,
      flicker = {flame = true},
      light = {point = "light", color = {r = 1, g = 0.6, b = 0.25}, size = 8, intensity = 0.5, flicker = true},
    })
    proto.graphics_set_flipped = nil
    plant.bare_fluid_boxes(proto)
  end,
}
