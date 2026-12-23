-- Maglev locomotive (tools/models/families/maglev_locomotive.py): body, tinted
-- mask and shadow in 256 rotated directions and 160 sloped frames; its field,
-- battery and headlamps light up in the dark. No wheels: it floats.

local stock = require("prototypes.looks.rolling_stock")

return {
  entity = {type = "locomotive", name = "duo-stars-maglev-locomotive"},
  apply = function(proto, tier, sheet, key)
    proto.pictures = stock.graphics(function(prefix) return stock.lit_body(key, sheet, prefix) end)
    proto.front_light_pictures = nil
    stock.minimap(proto, key)
    proto.water_reflection = nil
  end,
}
