-- Biochamber (tools/models/families/biochamber.py): the culture breathes in
-- its glass vat while it works; its fluid and nodules glow in the recipe's
-- primary tint, and so does the light.

local plant = require("prototypes.looks.chemical_plant")

--- No vanilla pipe pictures (the nozzles are in the model), plain or mirrored.
local function bare_fluid_boxes(proto)
  plant.bare_fluid_boxes(proto)
  for _, box in pairs(proto.fluid_boxes or {}) do
    box.mirrored_pipe_picture, box.mirrored_pipe_picture_frozen = nil, nil
  end
end

--- Gives the glowing animated part `name` (and the light) the recipe tint `tint`.
local function tint_glow(graphics_set, name, tint)
  for _, v in ipairs(graphics_set.working_visualisations) do
    local a = v.north_animation
    if a and a.filename and string.find(a.filename, "%-" .. name .. "%-north%.png$", 1) then
      v.apply_recipe_tint = tint
    end
    if v.light then v.apply_recipe_tint = tint end
  end
end

return {
  line = "biochamber",
  bare_fluid_boxes = bare_fluid_boxes,
  tint_glow = tint_glow,
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = plant.machine_graphics(key, tier, sheet, {
      speed = 0.4,
      light = {point = "light", color = {r = 1, g = 1, b = 1}, size = 9, intensity = 0.45},
    })
    tint_glow(proto.graphics_set, "glow", "primary")
    proto.graphics_set_flipped = nil
    bare_fluid_boxes(proto)
  end,
}
