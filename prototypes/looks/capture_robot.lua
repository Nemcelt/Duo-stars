-- Capture robot (tools/models/families/capture_robot.py): the drone gripping
-- a spawner (32 frames), and the same drone, legs folded, in 32 directions
-- as the capture rocket in flight (the projectile that brings it).

local graphics = require("lib.graphics")
local looks = require("prototypes.looks.kit")

local function layers(key, tier, sheet, name, extra)
  return {
    looks.part(key, tier, sheet, name, nil, looks.merge({}, extra)),
    looks.part(key, tier, sheet, name, "glow", looks.merge({}, extra)),
    looks.part(key, tier, sheet, name .. "-shade", "shadow", looks.merge({}, extra)),
  }
end

return {
  entity = {type = "capture-robot", name = "capture-robot"},
  apply = function(proto, tier, sheet, key)
    proto.capture_animation = {layers = layers(key, tier, sheet, "capture", {animation_speed = 0.25})}
    local rocket = data.raw.projectile and data.raw.projectile["capture-robot-rocket"]
    if rocket then
      local flight = layers(key, tier, sheet, "flight", {})
      for _, layer in ipairs(flight) do
        layer.direction_count = sheet.parts.flight.frame_count
        layer.frame_count = 1
      end
      rocket.animation = {layers = flight}
      rocket.shadow = nil
    end
    local item = data.raw.ammo and data.raw.ammo["capture-robot-rocket"]
    if item then
      item.icon, item.icon_size = nil, nil
      item.icons = {{icon = graphics.path("icons/families/" .. key .. "-1.png"), icon_size = 64}}
    end
  end,
}
