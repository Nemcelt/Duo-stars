-- Locomotive (tools/models/families/locomotive.py): body, tinted mask
-- (the train colour) and shadow in 256 rotated directions and 160 sloped
-- frames, its headlamps and cab windows as front_light_pictures, and the
-- wheels shared by every rolling stock (prototypes/looks/rolling_stock.lua).

local stock = require("prototypes.looks.rolling_stock")

return {
  entity = {type = "locomotive", name = "locomotive"},
  apply = function(proto, tier, sheet, key)
    proto.pictures = stock.graphics(function(prefix) return stock.body(key, sheet, prefix) end)
    proto.front_light_pictures = stock.graphics(function(prefix)
      return {layers = {stock.layer(key, sheet, prefix .. "light", {dice = 4})}}
    end)
    stock.common(proto, key)
  end,
}
