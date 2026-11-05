-- Steam engine (tools/models/families/steam_engine.py): vertical (north) and
-- horizontal (east) animations of the crank, rods, flywheel and governor.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

return {
  line = "steam-engine",
  apply = function(proto, tier, sheet, key)
    local pictures = {}
    for _, d in ipairs({"north", "east"}) do
      local frames = sheet.parts["motion-" .. d].frame_count
      pictures[d] = {animation = {layers = {
        power.still(key, tier, sheet, "body-" .. d, nil, frames),
        power.still(key, tier, sheet, "shadow-" .. d, "shadow", frames),
        looks.part(key, tier, sheet, "motion-" .. d),
        power.still(key, tier, sheet, "body-" .. d, "glow", frames),
      }}}
    end
    -- 16 frames a crank turn (the base game draws 32): half the speed keeps its pace
    for _, d in ipairs({"north", "east"}) do
      for _, layer in ipairs(pictures[d].animation.layers) do layer.animation_speed = 0.5 end
    end
    proto.pictures = pictures
    if proto.fluid_box then proto.fluid_box.pipe_covers_frozen = nil end
    power.smoke(proto.smoke, sheet, "smoke")
  end,
}
