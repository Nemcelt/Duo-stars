-- Thruster (tools/models/families/thruster.py): the turbopump turns, the
-- bell nozzle burns while it thrusts (the vanilla light visualisation), and
-- the pipe connections are drawn when connected (the vanilla pipe-1..4
-- visualisations). The long flame (flame_effect, a shader texture) and the
-- smoke plumes stay vanilla: they are effects, not the building.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

local SPEED = 0.5

return {
  entity = {type = "thruster", name = "thruster"},
  apply = function(proto, tier, sheet, key)
    local gs = proto.graphics_set
    local frames = sheet.parts.turbine.frame_count
    gs.animation = {layers = {
      power.still(key, tier, sheet, "body", nil, frames, {animation_speed = SPEED}),
      power.still(key, tier, sheet, "shadow", "shadow", frames, {animation_speed = SPEED}),
      looks.part(key, tier, sheet, "turbine", nil, {animation_speed = SPEED}),
    }}
    if sheet.points and sheet.points.flame then gs.flame_position = sheet.points.flame end  -- the bell's lip
    gs.integration_patch = nil  -- the deck footing is part of the body
    gs.integration_patch_render_layer = nil
    for _, v in pairs(gs.working_visualisations or {}) do
      if v.name and sheet.parts[v.name] then
        v.animation = power.frame(key, tier, sheet, v.name)
      elseif v.animation then  -- the burning nozzle
        v.animation = {layers = {
          looks.part(key, tier, sheet, "light", "glow", {animation_speed = SPEED}),
          power.still(key, tier, sheet, "body", "glow", sheet.parts.light.frame_count, {animation_speed = SPEED}),
        }}
      end
    end
  end,
}
