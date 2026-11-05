-- Accumulator (tools/models/families/accumulator.py): light climbs the coil
-- stack while charging and runs down it while discharging.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

-- kit.py TIER_GLOW: the colour of the light in the sprites
local GLOW = {
  {r = 1.0, g = 0.62, b = 0.18}, {r = 1.0, g = 0.45, b = 0.20}, {r = 0.30, g = 0.62, b = 1.0},
  {r = 0.40, g = 1.0, b = 0.45}, {r = 0.70, g = 0.30, b = 1.0}, {r = 0.25, g = 0.85, b = 1.0},
}

local function flow(key, tier, sheet, name)
  local frames = sheet.parts[name].frame_count
  return {layers = {
    power.still(key, tier, sheet, "body", nil, frames),
    power.still(key, tier, sheet, "shadow", "shadow", frames),
    power.still(key, tier, sheet, "body", "glow", frames),
    looks.part(key, tier, sheet, name, "glow", {animation_speed = 0.5}),
  }}
end

return {
  line = "accumulator",
  apply = function(proto, tier, sheet, key)
    local old = proto.chargable_graphics or {}
    local colour = GLOW[tier] or GLOW[1]
    proto.chargable_graphics = {
      picture = {layers = {
        power.frame(key, tier, sheet, "body"),
        power.frame(key, tier, sheet, "shadow", "shadow"),
        power.frame(key, tier, sheet, "body", "glow"),
      }},
      charge_animation = flow(key, tier, sheet, "charge"),
      discharge_animation = flow(key, tier, sheet, "discharge"),
      charge_cooldown = old.charge_cooldown or 30,
      discharge_cooldown = old.discharge_cooldown or 60,
      charge_light = {intensity = 0.25, size = 4, color = colour},
      discharge_light = {intensity = 0.35, size = 5, color = colour},
    }
    -- the coil stack stands higher than the base game's accumulator
    proto.drawing_box_vertical_extension = 1
  end,
}
