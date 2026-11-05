-- Artillery wagon (tools/models/families/artillery_wagon.py): the armoured
-- hull carries the runtime tint; 256 rotated directions and 160 sloped
-- frames for the hull, the turning cradle (cannon base) and the barrel. The
-- gun turns at the wagon centre: its sprites are drawn there.

local stock = require("prototypes.looks.rolling_stock")

return {
  entity = {type = "artillery-wagon", name = "artillery-wagon"},
  apply = function(proto, tier, sheet, key)
    proto.pictures = stock.graphics(function(prefix) return stock.body(key, sheet, prefix) end)
    local function gun(name)
      return stock.graphics(function(prefix)
        return {layers = {
          stock.layer(key, sheet, prefix .. name),
          stock.layer(key, sheet, prefix .. name .. "shadow"),
        }}
      end)
    end
    proto.cannon_base_pictures = gun("cannon")
    proto.cannon_barrel_pictures = gun("barrel")
    proto.cannon_base_shift_when_vertical = 0
    proto.cannon_base_shift_when_horizontal = 0
    stock.common(proto, key)
  end,
}
