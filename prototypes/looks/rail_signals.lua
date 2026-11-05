-- Helpers of the rail signal looks (tools/models/families/trains/signals.py):
-- the structure (16 directions x states, one row per direction) with its
-- shadow and the light of the lit lamp, and an empty rail_piece.

local graphics = require("lib.graphics")
local looks = require("prototypes.looks.kit")

local signals = {}

local function rotated(key, sheet, name, pass, extra)
  local states = #sheet.states
  return looks.part(key, 1, sheet, name, pass, looks.merge({
    frame_count = states, direction_count = sheet.directions, line_length = states,
  }, extra))
end

--- The look of the signal `name` (rail-signal, rail-chain-signal).
function signals.look(type_name)
  return {
    entity = {type = type_name, name = type_name},
    apply = function(proto, tier, sheet, key)
      local set = proto.ground_picture_set
      set.structure = {layers = {
        rotated(key, sheet, "shadow", "shadow"),
        rotated(key, sheet, "structure"),
        rotated(key, sheet, "structure", "glow", {draw_as_glow = false, draw_as_light = true}),
      }}
      -- the cables to the rail (vanilla art for every rail case): none
      local frames = set.rail_piece.sprites.frame_count
      set.rail_piece.sprites = {filename = graphics.path("entity/families/rail/empty.png"), width = 1, height = 1,
        frame_count = frames, line_length = frames, scale = 0.5, priority = "low"}
    end,
  }
end

return signals
