-- Pump (tools/models/families/pump.py): the coupling turns while it pumps,
-- the fluid swirls under the window (tinted by the fluid) behind the window
-- bars. The fluid wagon connection keeps its vanilla graphics (an arm in 128
-- directions), and so do the pipe covers.

local looks = require("prototypes.looks.kit")

local SPEED = 0.5

local function sprite(key, tier, name, anim, dir)
  return {filename = looks.file(key, tier, "-" .. name .. "-" .. dir), width = anim.width, height = anim.height,
    shift = anim.shift[dir], scale = 0.5}
end

return {
  line = "pump",
  apply = function(proto, tier, sheet, key)
    local frames = sheet.anims.coupling.frames
    local still = {frame_count = 1, repeat_count = frames, animation_speed = SPEED}
    local animations, fluid, glass = {}, {}, {}
    for i, direction in ipairs(looks.DIRECTIONS) do
      local dir, column = looks.rendered(sheet, i)
      animations[direction] = {layers = {
        looks.still(key, tier, "", sheet.body, column, dir, still),
        looks.still(key, tier, "-shadow", sheet.shadow, column, dir, looks.merge({draw_as_shadow = true}, still)),
        looks.moving(key, tier, "coupling", sheet.anims.coupling, dir, SPEED),
        looks.still(key, tier, "-glow", sheet.body, column, dir,
          looks.merge({draw_as_glow = true, blend_mode = "additive"}, still)),
      }}
      fluid[direction] = looks.moving(key, tier, "fluid", sheet.anims.fluid, dir, SPEED, {apply_runtime_tint = true})
      glass[direction] = sprite(key, tier, "glass", sheet.anims.glass, dir)
    end
    proto.animations = animations
    proto.fluid_animation = fluid
    proto.glass_pictures = glass
    proto.frozen_patch = nil
  end,
}
