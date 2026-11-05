-- Small lamp (tools/models/families/small_lamp.py): a discharge lamp, a
-- small aurora in a glass globe. picture_off: the lamp and its shadow;
-- picture_on: the lit globe (only the globe, so the circuit colour tints the
-- glass and the aurora, not the foot) and the aurora drawn as glow. The light
-- has a faint cold tint; light_when_colored, the glow settings and the signal
-- colours stay vanilla.

local power = require("prototypes.looks.boiler").power

return {
  entity = {type = "lamp", name = "small-lamp"},
  apply = function(proto, tier, sheet, key)
    proto.picture_off = {layers = {
      power.frame(key, tier, sheet, "off", nil, 0, {priority = "high"}),
      power.frame(key, tier, sheet, "shadow", "shadow", 0, {priority = "high"}),
    }}
    proto.picture_on = {layers = {
      power.frame(key, tier, sheet, "on", nil, 0, {priority = "high"}),
      power.frame(key, tier, sheet, "glow", "glow", 0, {priority = "high"}),
    }}
    local light = proto.light or {intensity = 0.9, size = 40}
    light.color = {0.82, 0.9, 1}
    proto.light = light
  end,
}
