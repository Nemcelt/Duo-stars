-- Helpers of the car and tank looks (tools/models/families/trains/vehicles.py):
-- the body RotatedAnimation (64 directions x 2 motion frames, 16 directions
-- per file) with its tinted mask and shadow, the turret (64 directions) and
-- the headlamp glow.

local stock = require("prototypes.looks.rolling_stock")
local looks = require("prototypes.looks.kit")

local vehicles = {}

--- A set of the sheet as a RotatedAnimation layer (`frames` per direction).
local function layer(key, sheet, name, frames, extra)
  local l = stock.layer(key, sheet, name, extra)
  l.usage, l.allow_low_quality_rotation, l.dice = nil, nil, nil
  l.direction_count = math.floor(l.direction_count / frames + 0.5)
  l.frame_count = frames
  if l.draw_as_light then  -- vehicle lights glow day and night like vanilla's light_animation
    l.draw_as_light, l.draw_as_glow = nil, true
  end
  return l
end

function vehicles.look(type_name, name, speed, max_advance)
  return {
    entity = {type = type_name, name = name},
    apply = function(proto, tier, sheet, key)
      local frames = sheet.frames
      local motion = {animation_speed = speed, max_advance = max_advance}
      proto.animation = {layers = {
        layer(key, sheet, "body", frames, motion),
        layer(key, sheet, "mask", frames, looks.merge({flags = {"mask"}, apply_runtime_tint = true,
          tint_as_overlay = true}, motion)),
        layer(key, sheet, "shadow", frames, motion),
      }}
      local turret = {layer(key, sheet, "turret", 1, {animation_speed = speed})}
      if sheet.parts.turretmask1 then
        table.insert(turret, layer(key, sheet, "turretmask", 1, {flags = {"mask"}, apply_runtime_tint = true,
          tint_as_overlay = true}))
      end
      table.insert(turret, layer(key, sheet, "turretshadow", 1))
      proto.turret_animation = {layers = turret}
      proto.light_animation = looks.merge(layer(key, sheet, "light", 1), {repeat_count = frames})
      proto.water_reflection = nil
    end,
  }
end

return vehicles
