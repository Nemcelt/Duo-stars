-- Maglev cargo wagon (tools/models/families/maglev_cargo_wagon.py): 128 rotated
-- directions (back equals front), 80 sloped frames, the runtime tint on its
-- body, the field under it lit in the dark. No wheels: it floats.

local stock = require("prototypes.looks.rolling_stock")

return {
  entity = {type = "cargo-wagon", name = "duo-stars-maglev-cargo-wagon"},
  apply = function(proto, tier, sheet, key)
    proto.pictures = stock.graphics(function(prefix)
      return stock.lit_body(key, sheet, prefix, prefix == "r" and {back_equals_front = true} or nil)
    end, true)
    stock.minimap(proto, key)
    proto.water_reflection = nil
  end,
}
