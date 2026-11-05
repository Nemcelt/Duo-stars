-- Cargo wagon (tools/models/families/cargo_wagon.py): the box carries the
-- runtime tint (the cargo colour, set by the cargo script); 128 rotated
-- directions (back equals front), 80 sloped frames; the roof hatches open
-- as horizontal_doors and vertical_doors.

local looks = require("prototypes.looks.kit")
local stock = require("prototypes.looks.rolling_stock")

local function doors(key, sheet, name)
  local function door(part_name, extra)
    return looks.part(key, 1, sheet, part_name .. "1", nil, looks.merge({usage = "train"}, extra))
  end
  return {layers = {
    door(name),
    door(name .. "mask", {flags = {"mask"}, apply_runtime_tint = true, tint_as_overlay = true}),
  }}
end

return {
  entity = {type = "cargo-wagon", name = "cargo-wagon"},
  apply = function(proto, tier, sheet, key)
    proto.pictures = stock.graphics(function(prefix)
      return stock.body(key, sheet, prefix, prefix == "r" and {back_equals_front = true} or nil)
    end, true)
    proto.horizontal_doors = doors(key, sheet, "doorh")
    proto.vertical_doors = doors(key, sheet, "doorv")
    stock.common(proto, key)
  end,
}
