-- Fusion generator (tools/models/families/fusion_generator.py): 4 directions,
-- the plasma wave running down the channel while it works (working light), a
-- coupling on each connected plasma input. The vanilla plasma UV maps are
-- dropped: the plasma glow is drawn in the sheets.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

return {
  entity = {type = "fusion-generator", name = "fusion-generator"},
  apply = function(proto, tier, sheet, key)
    local set = proto.graphics_set
    for _, d in ipairs(looks.DIRECTIONS) do
      local frames = sheet.parts["pulse-" .. d].frame_count
      local inputs = {}
      for i = 1, 2 do
        local name = "input" .. i .. "-" .. d
        inputs[i] = {
          sprite = power.frame(key, tier, sheet, name),
          working_light = {layers = {power.frame(key, tier, sheet, name, "glow")}},
        }
      end
      for i = 3, 7 do inputs[i] = {} end
      set[d .. "_graphics_set"] = {
        animation = {layers = {
          power.still(key, tier, sheet, "body-" .. d, nil, frames),
          power.still(key, tier, sheet, "shadow-" .. d, "shadow", frames),
        }},
        working_light = {layers = {
          looks.part(key, tier, sheet, "pulse-" .. d, "glow", {animation_speed = 0.5}),
          power.still(key, tier, sheet, "body-" .. d, "glow", frames),
        }},
        fluid_input_graphics = inputs,
      }
    end
    set.water_reflection = nil
    for _, box in ipairs({proto.input_fluid_box, proto.output_fluid_box}) do
      if box then box.pipe_covers, box.pipe_picture = nil, nil end
    end
  end,
}
