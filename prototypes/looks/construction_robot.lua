-- Construction robot (tools/models/families/construction_robot.py): 32
-- directions; the welder arm swings out and flashes while working. The
-- sparks and smoke of the repair stay the vanilla effects.

local looks = require("prototypes.looks.kit")

local DIRECTIONS = 32

--- A part of a robot sheet as a RotatedAnimation layer (frames direction-major).
local function rotated(key, tier, sheet, name, pass, extra)
  local layer = looks.part(key, tier, sheet, name, pass, extra)
  layer.direction_count = DIRECTIONS
  layer.frame_count = math.floor(sheet.parts[name].frame_count / DIRECTIONS + 0.5)
  return layer
end

--- Colour and glow layers of a robot state.
local function body(key, tier, sheet, name, extra)
  return {layers = {rotated(key, tier, sheet, name, nil, extra), rotated(key, tier, sheet, name, "glow", extra)}}
end

return {
  line = "construction-robot",
  rotated = rotated,
  body = body,
  apply = function(proto, tier, sheet, key)
    proto.idle = body(key, tier, sheet, "idle")
    proto.in_motion = body(key, tier, sheet, "in_motion")
    proto.working = body(key, tier, sheet, "working", {animation_speed = 0.3})
    proto.shadow_idle = rotated(key, tier, sheet, "shadow", "shadow")
    proto.shadow_in_motion = rotated(key, tier, sheet, "shadow", "shadow")
    proto.shadow_working = rotated(key, tier, sheet, "shadow", "shadow", {repeat_count = 2})
  end,
}
