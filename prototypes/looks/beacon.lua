-- Beacon (tools/models/families/beacon.py): the crown of prongs turns and
-- energy rings climb the mast, tinted with the modules' colour, while it is
-- powered. The modules are not drawn in the bays: their icons show instead.

local looks = require("prototypes.looks.kit")

return {
  line = "beacon",
  apply = function(proto, tier, sheet, key)
    local speed = 0.5
    local crown, beam = sheet.anims.crown, sheet.anims.beam
    local still = {frame_count = 1, repeat_count = crown.frames, animation_speed = speed}
    local function glow(extra)
      return looks.moving(key, tier, "beam", beam, "north", speed, looks.merge({blend_mode = "additive"}, extra))
    end
    local set = proto.graphics_set or {}
    set.animation_list = {
      {render_layer = "object", always_draw = true, animation = {layers = {
        looks.still(key, tier, "", sheet.body, 0, "north", still),
        looks.still(key, tier, "-shadow", sheet.shadow, 0, "north", looks.merge({draw_as_shadow = true}, still)),
        looks.moving(key, tier, "crown", crown, "north", speed),
      }}},
      -- the lamps and the focus glow (not tinted)
      {render_layer = "object", always_draw = false, apply_tint = false, animation =
        looks.still(key, tier, "-glow", sheet.body, 0, "north",
          looks.merge({draw_as_glow = true, blend_mode = "additive"}, still))},
      -- the energy, tinted by the modules
      {render_layer = "object", always_draw = false, apply_tint = true, animation = glow({draw_as_glow = true})},
      {render_layer = "object", always_draw = false, apply_tint = false, animation = glow({draw_as_light = true})},
    }
    set.module_visualisations = nil
    set.module_icons_suppressed = false
    set.frozen_patch = nil
    set.water_reflection = nil
    proto.graphics_set = set
  end,
}
