-- Centrifuge (tools/models/families/centrifuge.py): the rotor spins fast and
-- its sample tubes glow uranium green while it works.

local looks = require("prototypes.looks.kit")
local plant = require("prototypes.looks.chemical_plant")

return {
  line = "centrifuge",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = plant.machine_graphics(key, tier, sheet, {
      speed = 0.75,
      light = {point = "light", color = {r = 0.45, g = 1, b = 0.4}, size = 6, intensity = 0.45},
    })
    proto.graphics_set_flipped = nil
    looks.module_icons(proto, 1.15)  -- on the floor in front of the drums
  end,
}
