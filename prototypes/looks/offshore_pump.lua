-- Offshore pump (tools/models/families/offshore_pump.py): the footing and
-- piers drawn as a ground patch, the strainer under the water, the drive
-- collar turning while it pumps and the fluid swirling under the window
-- (tinted by the fluid) behind the window bars.

local looks = require("prototypes.looks.kit")

local SPEED = 0.25

local function sprite(key, tier, name, anim, dir)
  return {filename = looks.file(key, tier, "-" .. name .. "-" .. dir), width = anim.width, height = anim.height,
    shift = anim.shift[dir], scale = 0.5}
end

return {
  line = "offshore-pump",
  apply = function(proto, tier, sheet, key)
    local old = proto.graphics_set or {}
    local frames = sheet.anims.rotor.frames
    local still = {frame_count = 1, repeat_count = frames, animation_speed = SPEED}
    local animation, fluid, glass, base, under = {}, {}, {}, {}, {}
    for i, direction in ipairs(looks.DIRECTIONS) do
      local dir, column = looks.rendered(sheet, i)
      animation[direction] = {layers = {
        looks.still(key, tier, "", sheet.body, column, dir, still),
        looks.still(key, tier, "-shadow", sheet.shadow, column, dir, looks.merge({draw_as_shadow = true}, still)),
        looks.moving(key, tier, "rotor", sheet.anims.rotor, dir, SPEED),
        looks.still(key, tier, "-glow", sheet.body, column, dir,
          looks.merge({draw_as_glow = true, blend_mode = "additive"}, still)),
      }}
      fluid[direction] = looks.moving(key, tier, "fluid", sheet.anims.fluid, dir, SPEED, {apply_runtime_tint = true})
      glass[direction] = sprite(key, tier, "glass", sheet.anims.glass, dir)
      base[direction] = sprite(key, tier, "legs", sheet.anims.legs, dir)
      under[direction] = sprite(key, tier, "under", sheet.anims.under, dir)
    end
    proto.graphics_set = {
      underwater_layer_offset = old.underwater_layer_offset,
      base_render_layer = old.base_render_layer,
      animation = animation,
      fluid_animation = fluid,
      glass_pictures = glass,
      base_pictures = base,
      underwater_pictures = under,
    }
  end,
}
