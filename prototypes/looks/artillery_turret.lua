-- Artillery turret (tools/models/families/artillery_turret.py): a fixed
-- emplacement, and a carriage and barrel in 256 directions, drawn from the
-- cannon base point (cannon_base_shift). The barrel's shadow is in the
-- carriage's; the recoil shiftings are kept (the barrel follows their slope).

local looks = require("prototypes.looks.kit")
local turret = require("prototypes.looks.gun_turret")

return {
  line = "artillery-turret",
  apply = function(proto, tier, sheet, key)
    -- one rotated layer over the files <prefix>-1 .. <prefix>-n
    local function rotated(prefix, pass, extra)
      local part = sheet.parts[prefix .. "-1"]
      local filenames = {}
      for n = 1, sheet.files do
        table.insert(filenames, looks.file(key, tier, "-" .. prefix .. "-" .. n .. (pass and ("-" .. pass) or "")))
      end
      return looks.merge({
        filenames = filenames, lines_per_file = sheet.lines_per_file, line_length = part.line_length,
        width = part.width, height = part.height, shift = part.shift, scale = 0.5, direction_count = sheet.directions,
        priority = "very-low", allow_low_quality_rotation = true,
        draw_as_shadow = pass == "shadow" or nil,
      }, extra)
    end
    local base = {looks.part(key, tier, sheet, "base"), looks.part(key, tier, sheet, "base-shade", "shadow")}
    for _, pass in ipairs(sheet.parts.base.passes) do
      if pass == "glow" then table.insert(base, 2, looks.part(key, tier, sheet, "base", "glow")) end
    end
    proto.base_picture = {layers = base}
    proto.cannon_base_pictures = {layers = {rotated("carriage"), rotated("cannon-shade", "shadow")}}
    proto.cannon_barrel_pictures = {layers = {rotated("barrel")}}
    -- shells leave our shorter barrel; the wagon keeps the base game's cannon,
    -- so tier 1 gets a copy (the higher tiers have their own already)
    local cannon = data.raw.gun[proto.gun]
    if cannon and proto.gun == "artillery-wagon-cannon" then
      local copy = table.deepcopy(cannon)
      copy.name = "duo-stars-artillery-cannon-1"
      copy.localised_name = cannon.localised_name or {"item-name." .. cannon.name}
      copy.hidden = true
      data:extend({copy})
      proto.gun, cannon = copy.name, copy
    end
    turret.muzzle(cannon and cannon.attack_parameters, 1.36, 1.03)
  end,
}
