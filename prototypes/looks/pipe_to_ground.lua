-- Pipe to ground (tools/models/families/pipe_to_ground.py): one frame per
-- direction (sheet.directions) of the body sheet, its shadow baked in, and
-- of the frost sheet for the frozen patch. The visualisation icons stay
-- vanilla; the pipe covers are the pipe family's (prototypes/looks/pipe.lua).
-- Tiers are metals, as for the pipe: when the vanilla pipe to ground gets its
-- look, the bronze and titanium ones get theirs.

local power = require("prototypes.looks.boiler").power
local pipe = require("prototypes.looks.pipe")

local KEY = "pipe-to-ground"

local ok, sheets = pcall(require, "prototypes.looks.sheets.pipe_to_ground")
if not ok or type(sheets) ~= "table" then sheets = {} end

local function dress(proto, tier, sheet)
  local pictures, frozen = {}, {}
  for i, direction in ipairs(sheet.directions) do
    pictures[direction] = power.frame(KEY, tier, sheet, "body", nil, i - 1, {priority = "extra-high"})
    frozen[direction] = power.frame(KEY, tier, sheet, "frost", nil, i - 1, {priority = "extra-high"})
  end
  proto.pictures = pictures
  proto.frozen_patch = frozen
  pipe.dress_covers(proto.fluid_box, tier)
end

return {
  entity = {type = "pipe-to-ground", name = "pipe-to-ground"},
  apply = function(proto, tier, sheet, key)
    dress(proto, tier, sheet)
    if proto.name == "pipe-to-ground" then
      for metal_tier, names in pairs(pipe.METALS) do
        pipe.dress_metal("pipe-to-ground", names.ground, KEY, metal_tier, sheets[metal_tier], dress)
      end
    end
  end,
}
