-- Steel furnace (tools/models/families/steel_furnace.py): the fire burns in
-- its fire door while it works; the smoke rises from its chimney.

local plant = require("prototypes.looks.chemical_plant")

return {
  entity = {type = "furnace", name = "steel-furnace"},
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = plant.machine_graphics(key, tier, sheet, {
      speed = 0.5,
      effect = "flicker",
      flicker = {fire = true},
      light = {point = "light", color = {r = 1, g = 0.55, b = 0.2}, size = 4, intensity = 0.5, flicker = true},
    })
    proto.graphics_set_flipped = nil
    local smoke = proto.energy_source and proto.energy_source.smoke
    local point = sheet.points and sheet.points.north and sheet.points.north.smoke
    if smoke and point then
      for _, s in pairs(smoke) do s.position = {point[1], point[2]} end
    end
  end,
}
