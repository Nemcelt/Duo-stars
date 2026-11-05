-- Rails (tools/models/families/trains/rails.py): our sheets keep the vanilla
-- atlas layout, so every rail sprite of `pictures` (metals, backplates, ties,
-- stone paths, endings) only swaps its file. The segment visualisation (the
-- engine's rail block overlay) stays vanilla.

local graphics = require("lib.graphics")

local rails = {}

local VANILLA = "__base__/graphics/entity/rails/rail/rail-"
local OURS = {
  ["metals"] = true, ["backplates"] = true, ["ties"] = true, ["stone-path-inside"] = true,
  ["stone-path"] = true, ["endings-background"] = true, ["endings-foreground"] = true,
}

local function swap(t)
  if type(t) ~= "table" then return end
  if type(t.filename) == "string" then
    local name = string.match(t.filename, "^" .. VANILLA:gsub("%-", "%%-") .. "(.+)%.png$")
    if name and OURS[name] then
      t.filename = graphics.path("entity/families/rail/rail-" .. name .. ".png")
    end
  end
  for _, v in pairs(t) do swap(v) end
end
rails.swap = swap

--- A look for the ground rail `type` (straight-rail, half-diagonal-rail...).
function rails.look(rail_type)
  return {
    entity = {type = rail_type, name = rail_type},
    apply = function(proto)
      swap(proto.pictures)
    end,
  }
end

return rails
