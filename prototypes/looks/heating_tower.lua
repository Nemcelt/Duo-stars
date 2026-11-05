-- Heating tower (tools/models/families/heating_tower.py): the stack, the fire
-- in its ports and at its crown while it burns (working light), the fins and
-- pipes glowing with the heat, and a patch per heat connection (4 variations,
-- Factorio's order).

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

local function patches(key, tier, sheet, name)
  local layer = power.frame(key, tier, sheet, name)
  layer.variation_count = sheet.parts[name].frame_count
  layer.line_length = sheet.parts[name].line_length
  return {sheet = layer}
end

local function heated_patches(key, tier, sheet, name)
  local heat = power.heat(key, tier, sheet, name)
  for _, layer in ipairs(heat.layers) do
    layer.variation_count = sheet.parts[name].frame_count
    layer.line_length = sheet.parts[name].line_length
  end
  return {sheet = heat}
end

return {
  entity = {type = "reactor", name = "heating-tower"},
  apply = function(proto, tier, sheet, key)
    local frames = sheet.parts.fire.frame_count
    proto.picture = {layers = {
      power.frame(key, tier, sheet, "body"),
      power.frame(key, tier, sheet, "shadow", "shadow"),
    }}
    proto.working_light_picture = {layers = {
      looks.part(key, tier, sheet, "fire", "glow", {animation_speed = 0.4}),
      power.still(key, tier, sheet, "lights", "glow", frames),
    }}
    proto.lower_layer_picture = nil
    proto.heat_lower_layer_picture = nil
    proto.heat_buffer.heat_picture = power.heat(key, tier, sheet, "core-heat")
    proto.connection_patches_connected = patches(key, tier, sheet, "patches-on")
    proto.connection_patches_disconnected = patches(key, tier, sheet, "patches-off")
    proto.heat_connection_patches_connected = heated_patches(key, tier, sheet, "patches-on-heat")
    proto.heat_connection_patches_disconnected = heated_patches(key, tier, sheet, "patches-off-heat")
  end,
}
