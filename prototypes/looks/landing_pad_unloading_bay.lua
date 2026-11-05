-- Landing pad unloading bay (tools/models/families/landing_pad_unloading_bay.py):
-- 4 directions; it joins the cargo bays' connection rim (cargo_bay.lua).

local power = require("prototypes.looks.boiler").power
local looks = require("prototypes.looks.kit")
local bay = require("prototypes.looks.cargo_bay")

return {
  entity = {type = "cargo-bay", name = "landing-pad-unloading-bay"},
  apply = function(proto, tier, sheet, key)
    local gs = proto.graphics_set
    local picture = {}
    for _, d in ipairs(looks.DIRECTIONS) do
      picture[d] = {
        {render_layer = "lower-object-above-shadow", layers = {power.frame(key, tier, sheet, "floor-" .. d)}},
        {render_layer = "object", layers = {
          power.frame(key, tier, sheet, "body-" .. d),
          power.frame(key, tier, sheet, "shadow-" .. d, "shadow"),
          power.frame(key, tier, sheet, "body-" .. d, "glow"),
        }},
      }
    end
    gs.picture = picture
    local ok, bay_sheets = pcall(require, "prototypes.looks.sheets.cargo_bay")
    if ok and bay_sheets[1] and gs.connections then
      gs.connections = bay.connections(bay_sheets[1], gs.connections.tileset_mapping)
    end
    gs.water_reflection = nil
  end,
}
