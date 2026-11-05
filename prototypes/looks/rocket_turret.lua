-- Rocket turret (tools/models/families/rocket_turret.py): a magazine bunker
-- and a sensor yoke with two three-tube launcher pods in 64 directions,
-- rising out of the base in 4. Same sheets as the gun turret (no firing frames).

local gun = require("prototypes.looks.gun_turret")

return {
  line = "rocket-turret",
  apply = function(proto, tier, sheet, key)
    gun.turret_graphics(proto, tier, sheet, key)
  end,
}
