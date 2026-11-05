-- Roboport (tools/models/families/roboport.py): the hangar, the roof in front
-- of the robot well (drawn over the robots going in), the two sliding doors
-- (16 frames, closed -> open, timed by the game as in vanilla) and the turning
-- sensor mast. The charging spark (recharging_animation) stays the vanilla
-- effect; charging and stationing positions are unchanged.

local looks = require("prototypes.looks.kit")

local function sprite(key, tier, sheet, name, pass)
  local layer = looks.part(key, tier, sheet, name, pass)
  layer.frame_count, layer.line_length = nil, nil
  return layer
end

return {
  line = "roboport",
  apply = function(proto, tier, sheet, key)
    proto.base = {layers = {
      sprite(key, tier, sheet, "base"),
      sprite(key, tier, sheet, "base_shadow", "shadow"),
      sprite(key, tier, sheet, "base", "glow"),
    }}
    proto.base_patch = sprite(key, tier, sheet, "patch")
    proto.base_animation = {layers = {
      looks.part(key, tier, sheet, "antenna", nil, {animation_speed = 0.5}),
      looks.part(key, tier, sheet, "antenna", "glow", {animation_speed = 0.5}),
    }}
    proto.door_animation_up = looks.part(key, tier, sheet, "door_up")
    proto.door_animation_down = looks.part(key, tier, sheet, "door_down")
    proto.frozen_patch = nil
  end,
}
