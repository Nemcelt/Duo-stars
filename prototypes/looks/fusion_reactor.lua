-- Fusion reactor (tools/models/families/fusion_reactor.py): one structure for
-- both directions, its plasma windows lit while it runs (working light), and
-- the eight connection graphics (5 frames each, the vanilla states). The
-- vanilla plasma UV maps are dropped: the plasma glow is drawn in the sheets.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

return {
  entity = {type = "fusion-reactor", name = "fusion-reactor"},
  apply = function(proto, tier, sheet, key)
    local set = proto.graphics_set
    set.structure = {layers = {
      power.frame(key, tier, sheet, "body"),
      power.frame(key, tier, sheet, "shadow", "shadow"),
    }}
    set.working_light_pictures = {layers = {power.frame(key, tier, sheet, "lights", "glow")}}
    set.fusion_effect_uv_map = nil
    set.water_reflection = nil
    local connections = {}
    for k = 1, 8 do
      local name = "conn-" .. k
      connections[k] = {
        pictures = {layers = {
          looks.part(key, tier, sheet, name),
          looks.part(key, tier, sheet, name .. "-shadow", "shadow"),
        }},
        working_light_pictures = {layers = {looks.part(key, tier, sheet, name, "glow")}},
      }
    end
    set.connections_graphics = connections
    set.direction_to_connections_graphics = {north = {1, 2, 3, 4, 5, 6, 7, 8}, east = {3, 4, 5, 6, 7, 8, 1, 2}}
  end,
}
