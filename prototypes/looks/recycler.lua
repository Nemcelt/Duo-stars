-- Recycler (tools/models/families/recycler.py): the shredder rollers and the
-- magnet drum turn and the scrap rides the conveyor while it works; the
-- magnet sparks. The base game's smoke puffs (its own sprites) are dropped.
-- One set for both mirrorings: the output chute is centred.

local machine_graphics = require("prototypes.looks.chemical_plant").machine_graphics

return {
  line = "recycler",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = machine_graphics(key, tier, sheet, {
      speed = 1,
      light = {point = "light", color = {r = 1, g = 0.6, b = 0.85}, size = 4, intensity = 0.3},
    })
    proto.graphics_set_flipped = nil
    proto.drawing_box_vertical_extension = 1.6  -- the magnet gantry, turned east or west
  end,
}
