-- Radar (tools/models/families/radar.py): a fixed base and a dish rendered
-- in 64 directions, turned by the radar's rotation.

local looks = require("prototypes.looks.kit")

--- A part of the sheet as a RotatedSprite layer: its frames are directions.
local function rotated(key, tier, sheet, name, pass)
  local layer = looks.part(key, tier, sheet, name, pass)
  layer.direction_count = layer.frame_count
  layer.frame_count = nil
  layer.apply_projection = false
  return layer
end

return {
  line = "radar",
  apply = function(proto, tier, sheet, key)
    proto.pictures = {layers = {
      rotated(key, tier, sheet, "base"),
      rotated(key, tier, sheet, "base_shadow", "shadow"),
      rotated(key, tier, sheet, "dish"),
      rotated(key, tier, sheet, "dish_shadow", "shadow"),
      rotated(key, tier, sheet, "base", "glow"),
      rotated(key, tier, sheet, "dish", "glow"),
    }}
    proto.integration_patch = nil  -- the footing is part of the base render
    proto.frozen_patch = nil
  end,
}
