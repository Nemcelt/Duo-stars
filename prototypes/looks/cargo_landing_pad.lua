-- Cargo landing pad (tools/models/families/cargo_landing_pad.py): the cargo
-- station of the hub on a planet: the receiving silo opens its doors, the
-- deck fan turns and the drone door opens for the robots.

local looks = require("prototypes.looks.kit")
local hub = require("prototypes.looks.space_platform_hub")

return {
  entity = {type = "cargo-landing-pad", name = "cargo-landing-pad"},
  apply = function(proto, tier, sheet, key)
    hub.station(proto, tier, sheet, key, {"upper"})
    proto.graphics_set.animation = looks.part(key, tier, sheet, "fan", nil, {animation_speed = 0.5})
    if proto.robot_door then
      proto.robot_door.animation = looks.part(key, tier, sheet, "drone-door")
    end
  end,
}
