-- Underground belt (tools/models/families/underground_belt.py): the tunnel
-- portal over the tier's belt. Sheets of 4 columns (the side the hood is on:
-- north, east, south, west) like the vanilla structure; rows exit, entrance,
-- exit side-loaded, entrance side-loaded. The underground_sprite (core arrows)
-- stays as it is.

local looks = require("prototypes.looks.kit")
local belt = require("prototypes.looks.transport_belt")

local function sheet_of(key, tier, sheet, name, row, pass, extra)
  local part = sheet.parts[name]
  return looks.merge({
    filename = looks.file(key, tier, "-" .. name .. (pass and ("-" .. pass) or "")),
    priority = "extra-high", width = part.width, height = part.height, y = row * part.height,
    shift = part.shift, scale = 0.5,
  }, extra)
end

return {
  line = "underground-belt",
  apply = function(proto, tier, sheet, key)
    local function hood(row)
      return {sheets = {
        sheet_of(key, tier, sheet, "structure", row),
        sheet_of(key, tier, sheet, "structure", row, "glow", {draw_as_glow = true, blend_mode = "additive"}),
      }}
    end
    proto.structure = {
      direction_out = hood(0),
      direction_in = hood(1),
      direction_out_side_loading = hood(2),
      direction_in_side_loading = hood(3),
      back_patch = {sheet = sheet_of(key, tier, sheet, "back", 0)},
      front_patch = {sheet = sheet_of(key, tier, sheet, "front", 0)},
      frozen_patch_out = {sheet = sheet_of(key, tier, sheet, "frozen", 0)},
      frozen_patch_in = {sheet = sheet_of(key, tier, sheet, "frozen", 1)},
    }
    local set = belt.animation_set(tier)
    if set then proto.belt_animation_set = set end
  end,
}
