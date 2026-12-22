-- Laser turret (tools/models/families/laser_turret.py): a stepped base with
-- capacitor towers, and an emitter pod on a mast in 64 directions, rising
-- out of the base in 4. Same sheets as the gun turret (no firing frames).

local gun = require("prototypes.looks.gun_turret")

return {
  line = "laser-turret",
  apply = function(proto, tier, sheet, key)
    gun.turret_graphics(proto, tier, sheet, key)
    gun.beam_height(proto.attack_parameters.ammo_type, 0.54)
  end,
}
