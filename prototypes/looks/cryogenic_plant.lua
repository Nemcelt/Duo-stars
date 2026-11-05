-- Cryogenic plant (tools/models/families/cryogenic_plant.py): the radiator
-- fans turn, the side tanks fill with the frosting product (recipe tint) and
-- the cold coil glows blue while it works.

local plant = require("prototypes.looks.chemical_plant")
local bio = require("prototypes.looks.biochamber")

return {
  line = "cryogenic-plant",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = plant.machine_graphics(key, tier, sheet, {
      speed = 0.5,
      tint = {fluid = "primary"},
      light = {point = "light", color = {r = 0.55, g = 0.8, b = 1}, size = 9, intensity = 0.4},
    })
    proto.graphics_set_flipped = nil
    bio.bare_fluid_boxes(proto)
  end,
}
