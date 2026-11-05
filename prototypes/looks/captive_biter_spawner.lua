-- Captive biter spawner (tools/models/families/captive_biter_spawner.py): the
-- caged spawner breathes and its maws and veins pulse with light while it
-- is fed. The vanilla fluid splash is gone with the vanilla art.

local plant = require("prototypes.looks.chemical_plant")

return {
  entity = {type = "assembling-machine", name = "captive-biter-spawner"},
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = plant.machine_graphics(key, tier, sheet, {
      speed = 0.4,
      light = {point = "light", color = {r = 1, g = 0.5, b = 0.3}, size = 8, intensity = 0.35},
    })
    proto.graphics_set_flipped = nil
  end,
}
