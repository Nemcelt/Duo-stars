-- Splitter (tools/models/families/splitter.py): the gantry over the tier's
-- belts, its rollers turning while items pass; east and west are cut in two
-- like vanilla (the upper part is the structure_patch).

local looks = require("prototypes.looks.kit")
local belt = require("prototypes.looks.transport_belt")

local EMPTY = {filename = "__core__/graphics/empty.png", priority = "extra-high", width = 1, height = 1}

return {
  line = "splitter",
  apply = function(proto, tier, sheet, key)
    local structure, patch, frozen = {}, {}, {}
    for _, dir in ipairs(looks.DIRECTIONS) do
      local part = sheet.parts["structure-" .. dir]
      local frames = part.frame_count
      local layers = {
        looks.part(key, tier, sheet, "structure-" .. dir, nil, {priority = "extra-high"}),
        looks.part(key, tier, sheet, "lights-" .. dir, "glow", {priority = "extra-high", repeat_count = frames}),
      }
      structure[dir] = {layers = layers}
      if sheet.parts["patch-" .. dir] then
        patch[dir] = looks.part(key, tier, sheet, "patch-" .. dir, nil, {priority = "extra-high"})
      else
        patch[dir] = table.deepcopy(EMPTY)
      end
      local f = sheet.parts["frozen-" .. dir]
      frozen[dir] = {filename = looks.file(key, tier, "-frozen-" .. dir), priority = "extra-high",
        width = f.width, height = f.height, shift = f.shift, scale = 0.5}
    end
    proto.structure = structure
    proto.structure_patch = patch
    proto.frozen_patch = frozen
    local set = belt.animation_set(tier)
    if set then proto.belt_animation_set = set end
  end,
}
