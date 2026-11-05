-- Burner mining drill (tools/models/families/burner_mining_drill.py): the
-- flywheel and the auger turn while it mines, the fire door glows and lights
-- the ground, and the smoke leaves from the chimney. The model's chute is
-- centred, so the mirrored drill uses the same set.

local looks = require("prototypes.looks.kit")

local SPEED = 0.5

return {
  entity = {type = "mining-drill", name = "burner-mining-drill"},
  apply = function(proto, tier, sheet, key)
    local frames = sheet.anims.wheel.frames
    local still = {frame_count = 1, repeat_count = frames, animation_speed = SPEED}
    local animation = {}
    local fire = {fadeout = true}
    local light = {fadeout = true,
      light = {intensity = 0.35, size = 3, color = {r = 1, g = 0.6, b = 0.25}, minimum_darkness = 0.2}}
    for i, direction in ipairs(looks.DIRECTIONS) do
      local dir, column = looks.rendered(sheet, i)
      animation[direction] = {layers = {
        looks.still(key, tier, "", sheet.body, column, dir, still),
        looks.still(key, tier, "-shadow", sheet.shadow, column, dir, looks.merge({draw_as_shadow = true}, still)),
        looks.moving(key, tier, "auger", sheet.anims.auger, dir, SPEED),
        looks.moving(key, tier, "wheel", sheet.anims.wheel, dir, SPEED),
      }}
      fire[direction .. "_animation"] = looks.still(key, tier, "-glow", sheet.body, column, dir,
        {draw_as_glow = true, blend_mode = "additive"})
      light[direction .. "_position"] = sheet.points[dir].fire
    end
    proto.graphics_set = {animation = animation, working_visualisations = {fire, light}}
    proto.graphics_set_flipped = nil
    -- the smoke rises from the chimney
    local source = proto.energy_source
    for _, smoke in ipairs(source and source.smoke or {}) do
      for i, direction in ipairs(looks.DIRECTIONS) do
        local dir = looks.rendered(sheet, i)
        smoke[direction .. "_position"] = sheet.points[dir].smoke
      end
      smoke.position = nil
    end
  end,
}
