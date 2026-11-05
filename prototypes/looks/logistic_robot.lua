-- Logistic robot (tools/models/families/logistic_robot.py): 32 directions,
-- a crate in its cradle when it carries cargo.

local robot = require("prototypes.looks.construction_robot")

return {
  line = "logistic-robot",
  apply = function(proto, tier, sheet, key)
    proto.idle = robot.body(key, tier, sheet, "idle")
    proto.in_motion = robot.body(key, tier, sheet, "in_motion")
    proto.idle_with_cargo = robot.body(key, tier, sheet, "idle_with_cargo")
    proto.in_motion_with_cargo = robot.body(key, tier, sheet, "in_motion_with_cargo")
    proto.shadow_idle = robot.rotated(key, tier, sheet, "shadow", "shadow")
    proto.shadow_in_motion = robot.rotated(key, tier, sheet, "shadow", "shadow")
    proto.shadow_idle_with_cargo = robot.rotated(key, tier, sheet, "shadow_cargo", "shadow")
    proto.shadow_in_motion_with_cargo = robot.rotated(key, tier, sheet, "shadow_cargo", "shadow")
  end,
}
