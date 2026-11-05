-- Fluid wagon (tools/models/families/fluid_wagon.py): the tank shell carries
-- the runtime tint (the fluid colour, set by the cargo script); 128 rotated
-- directions (back equals front), 80 sloped frames.

local stock = require("prototypes.looks.rolling_stock")

return {
  entity = {type = "fluid-wagon", name = "fluid-wagon"},
  apply = function(proto, tier, sheet, key)
    proto.pictures = stock.graphics(function(prefix)
      return stock.body(key, sheet, prefix, prefix == "r" and {back_equals_front = true} or nil)
    end, true)
    stock.common(proto, key)
  end,
}
