-- Solar panel (tools/models/families/solar_panel.py): one picture.

local power = require("prototypes.looks.boiler").power

return {
  line = "solar-panel",
  apply = function(proto, tier, sheet, key)
    proto.picture = {layers = {
      power.frame(key, tier, sheet, "body"),
      power.frame(key, tier, sheet, "shadow", "shadow"),
      power.frame(key, tier, sheet, "body", "glow"),
    }}
    proto.overlay = nil  -- the base game's shadow overlay of its own panel
  end,
}
