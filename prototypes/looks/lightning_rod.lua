-- Lightning rod line (tools/models/families/lightning_rod.py): tier 1 the
-- rod, tier 2 the collector, 3 to 6 generated collectors. Charging, light
-- runs down the mast; discharging, the capacitors glow and the crown
-- crackles. Like the base game, the charge and discharge animations are
-- glow layers over the picture. The rod tip stands at the prototype's
-- lightning_strike_offset.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

-- kit.py TIER_GLOW: the colour of the light in the sprites
local GLOW = {
  {r = 1.0, g = 0.62, b = 0.18}, {r = 1.0, g = 0.45, b = 0.20}, {r = 0.30, g = 0.62, b = 1.0},
  {r = 0.40, g = 1.0, b = 0.45}, {r = 0.70, g = 0.30, b = 1.0}, {r = 0.25, g = 0.85, b = 1.0},
}

return {
  line = "lightning-rod",
  apply = function(proto, tier, sheet, key)
    local old = proto.chargable_graphics or {}
    local colour = GLOW[tier] or GLOW[1]
    proto.chargable_graphics = {
      picture = {layers = {
        power.frame(key, tier, sheet, "body"),
        power.frame(key, tier, sheet, "shadow", "shadow"),
        power.frame(key, tier, sheet, "body", "glow"),
      }},
      charge_animation = {layers = {looks.part(key, tier, sheet, "charge", "glow", {animation_speed = 0.5})}},
      charge_animation_is_looped = old.charge_animation_is_looped,
      charge_cooldown = old.charge_cooldown or 30,
      discharge_animation = {layers = {looks.part(key, tier, sheet, "discharge", "glow", {animation_speed = 0.5})}},
      discharge_cooldown = old.discharge_cooldown or 60,
      charge_light = {intensity = 0.3, size = 5, color = colour},
      discharge_light = {intensity = 0.25, size = 4, color = {r = 0.8, g = 0.7, b = 1}},
    }
    proto.drawing_box_vertical_extension = math.max(proto.drawing_box_vertical_extension or 0, tier == 1 and 4.3 or 4.8)
  end,
}
