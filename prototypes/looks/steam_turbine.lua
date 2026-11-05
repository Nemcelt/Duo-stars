-- Steam turbine (tools/models/families/steam_turbine.py): vertical (north)
-- and horizontal (east); the generator's fans turn.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

return {
  line = "steam-turbine",
  apply = function(proto, tier, sheet, key)
    local pictures = {}
    for _, d in ipairs({"north", "east"}) do
      local frames = sheet.parts["fans-" .. d].frame_count
      pictures[d] = {animation = {layers = {
        power.still(key, tier, sheet, "body-" .. d, nil, frames),
        power.still(key, tier, sheet, "shadow-" .. d, "shadow", frames),
        looks.part(key, tier, sheet, "fans-" .. d),
        power.still(key, tier, sheet, "body-" .. d, "glow", frames),
      }}}
    end
    proto.pictures = pictures  -- no frozen patches: the base game's would not fit
    if proto.fluid_box then proto.fluid_box.pipe_covers_frozen = nil end
    power.smoke(proto.smoke, sheet, "smoke")
  end,
}
