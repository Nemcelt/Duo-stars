-- Radar (tools/models/families/radar.py): a fixed base and a dish rendered
-- in 64 directions, turned by the radar's rotation.

local looks = require("prototypes.looks.kit")

local DIRECTIONS = 64

--- A part of the sheet as a RotatedSprite layer: its frames are directions.
--- Layers of a rotated sprite need the same direction count: a one-frame
--- part (the fixed base) repeats its file for every direction.
local function rotated(key, tier, sheet, name, pass)
  local layer = looks.part(key, tier, sheet, name, pass)
  if layer.frame_count == 1 then
    local filenames = {}
    for i = 1, DIRECTIONS do filenames[i] = layer.filename end
    layer.filenames, layer.filename = filenames, nil
    layer.lines_per_file, layer.line_length = 1, 1
  end
  layer.direction_count = DIRECTIONS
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
