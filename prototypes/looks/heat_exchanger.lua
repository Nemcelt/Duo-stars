-- Heat exchanger (tools/models/families/heat_exchanger.py): 4 directions,
-- bubbles and pulses in its windows and its lamps lit while it works, the hot
-- tubes glowing with the temperature, heat pipe covers outside the connection.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

return {
  line = "heat-exchanger",
  apply = function(proto, tier, sheet, key)
    local pictures, covers, heated_covers, heat = {}, {}, {}, {}
    for _, d in ipairs(looks.DIRECTIONS) do
      pictures[d] = {
        structure = {layers = {
          power.frame(key, tier, sheet, "body-" .. d),
          power.frame(key, tier, sheet, "shadow-" .. d, "shadow"),
        }},
        fire = looks.part(key, tier, sheet, "fire-" .. d, "glow", {animation_speed = 0.5}),
        fire_glow = power.frame(key, tier, sheet, "lights-" .. d, "glow"),
      }
      covers[d] = power.frame(key, tier, sheet, "cover-" .. d)
      heated_covers[d] = power.heat(key, tier, sheet, "cover-heat-" .. d)
      heat[d] = power.heat(key, tier, sheet, "heat-" .. d)
    end
    proto.pictures = pictures
    local source = proto.energy_source
    source.pipe_covers = covers
    source.heat_pipe_covers = heated_covers
    source.heat_picture = heat
  end,
}
