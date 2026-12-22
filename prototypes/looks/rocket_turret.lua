-- Rocket turret (tools/models/families/rocket_turret.py): a magazine bunker
-- and a sensor yoke with two three-tube launcher pods in 64 directions,
-- rising out of the base in 4. Same sheets as the gun turret (no firing frames).

local gun = require("prototypes.looks.gun_turret")

return {
  line = "rocket-turret",
  apply = function(proto, tier, sheet, key)
    gun.turret_graphics(proto, tier, sheet, key)
    -- the three tubes of each shoulder pod, in turn
    local attack = proto.attack_parameters
    gun.muzzle(attack, 0.37, 0.63)
    attack.projectile_creation_offsets = {{0.81, 0}, {-0.81, 0}, {0.74, 0}, {-0.74, 0}, {0.67, 0}, {-0.67, 0}}
  end,
}
