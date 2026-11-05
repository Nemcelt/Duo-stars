-- Nuclear reactor (tools/models/families/nuclear_reactor.py): the vessel,
-- the pool glowing while it burns (working light), the rods and coolant
-- loops glowing with the heat, the foundation's heat channel (lower layer)
-- and a patch per heat connection (12 variations, Factorio's order).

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
  line = "nuclear-reactor",
  apply = function(proto, tier, sheet, key)
    proto.picture = {layers = {
      power.frame(key, tier, sheet, "body"),
      power.frame(key, tier, sheet, "shadow", "shadow"),
    }}
    proto.working_light_picture = power.frame(key, tier, sheet, "lights", "glow")
    proto.lower_layer_picture = power.frame(key, tier, sheet, "lower")
    proto.heat_lower_layer_picture = power.heat(key, tier, sheet, "lower-heat")
    proto.heat_buffer.heat_picture = power.heat(key, tier, sheet, "core-heat")
    proto.connection_patches_connected = patches(key, tier, sheet, "patches-on")
    proto.connection_patches_disconnected = patches(key, tier, sheet, "patches-off")
    proto.heat_connection_patches_connected = heated_patches(key, tier, sheet, "patches-on-heat")
    proto.heat_connection_patches_disconnected = heated_patches(key, tier, sheet, "patches-off-heat")
  end,
}
