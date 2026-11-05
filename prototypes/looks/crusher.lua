-- Crusher (tools/models/families/crusher.py): rendered north and east, south
-- and west repeat them (the vanilla vertical and horizontal sheets). While it
-- works the crushing rollers turn against each other and the flywheel spins.

local plant = require("prototypes.looks.chemical_plant")

return {
  entity = {type = "assembling-machine", name = "crusher"},
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = plant.machine_graphics(key, tier, sheet, {
      speed = 0.5,
      light = {point = "light", color = {r = 1, g = 0.85, b = 0.6}, size = 4, intensity = 0.3},
    })
    proto.graphics_set_flipped = nil
  end,
}
