-- Agricultural tower (tools/models/families/agricultural_tower.py): the
-- seedling house (the plants tinted with the recipe's primary colour, always
-- drawn; the grow lamps with its secondary one), the roof fan and the mast up
-- to the crane hub. The crane parts keep their vanilla sprites (see the model).

local looks = require("prototypes.looks.kit")
local plant = require("prototypes.looks.chemical_plant")
local bio = require("prototypes.looks.biochamber")

return {
  entity = {type = "agricultural-tower", name = "agricultural-tower"},
  apply = function(proto, tier, sheet, key)
    local old = proto.graphics_set or {}
    local set = plant.machine_graphics(key, tier, sheet, {
      speed = 0.25,
      tint = {plants = "primary"},
      light = {point = "light", color = {r = 1, g = 1, b = 0.9}, size = 6, intensity = 0.5},
    })
    for _, v in ipairs(set.working_visualisations) do
      local a = v.north_animation
      if a and a.filename and string.find(a.filename, "%-plants%-north%.png$") then
        v.always_draw, v.fadeout = true, nil
      end
    end
    bio.tint_glow(set, "grow", "secondary")
    -- the base drawn again over the fog, above its lower part (as vanilla does)
    local fog = old.working_visualisations and old.working_visualisations[1] and old.working_visualisations[1].fog_mask
    if fog then
      table.insert(set.working_visualisations, 1, {always_draw = true, fog_mask = fog,
        animation = looks.still(key, tier, "", sheet.body, 0, "north")})
    end
    set.recipe_not_set_tint = old.recipe_not_set_tint
    set.water_reflection = nil
    proto.graphics_set = set
  end,
}
