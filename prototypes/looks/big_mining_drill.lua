-- Big mining drill (tools/models/families/big_mining_drill.py): a still
-- body, the cutter turning and hammering while it mines, the ore in the pit
-- tinted by the resource, a lamp tinted by the drill status and the working
-- glow of the hot rock. The vanilla moving drill carriage (shift animation
-- waypoints) is dropped with its sprites; the head keeps the name
-- "drill-animation" that the working sound's accents play for.

local looks = require("prototypes.looks.kit")

local function glowing(extra)
  return looks.merge({draw_as_glow = true, blend_mode = "additive"}, extra)
end

local function graphics_set(proto, tier, sheet, key)
  local old = proto.graphics_set or {}
  local animation = {}
  local ore = {always_draw = true, apply_tint = "resource-color"}
  local head = {always_draw = true, name = "drill-animation"}
  local lit = {fadeout = true, effect = "flicker"}
  local status = {always_draw = true, apply_tint = "status"}
  local status_light = {always_draw = true, apply_tint = "status",
    light = {intensity = 0.25, size = 4, color = {1, 1, 1}, minimum_darkness = 0}}
  for i, direction in ipairs(looks.DIRECTIONS) do
    local dir, column = looks.rendered(sheet, i)
    animation[direction] = {layers = {
      looks.still(key, tier, "", sheet.body, column, dir),
      looks.still(key, tier, "-shadow", sheet.shadow, column, dir, {draw_as_shadow = true}),
    }}
    ore[direction .. "_animation"] = looks.moving(key, tier, "ore", sheet.anims.ore, dir, 1)
    head[direction .. "_animation"] = looks.moving(key, tier, "head", sheet.anims.head, dir, 0.4)
    lit[direction .. "_animation"] = looks.still(key, tier, "-glow", sheet.body, column, dir, glowing())
    status[direction .. "_animation"] = looks.moving(key, tier, "status", sheet.anims.status, dir, 1, glowing())
    status_light[direction .. "_position"] = sheet.points[dir].status
  end
  return {
    animation = animation,
    working_visualisations = {ore, head, lit, status, status_light},
    status_colors = old.status_colors,
    animation_progress = old.animation_progress,
  }
end

return {
  entity = {type = "mining-drill", name = "big-mining-drill"},
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = graphics_set(proto, tier, sheet, key)
    proto.wet_mining_graphics_set = nil
    proto.graphics_set_flipped = nil
    proto.wet_mining_graphics_set_flipped = nil
    proto.integration_patch = nil
    proto.integration_patch_render_layer = nil
    -- the vanilla carriage's frame range of the drilling sound: our head loops in fewer frames
    proto.drilling_sound_animation_start_frame = nil
    proto.drilling_sound_animation_end_frame = nil
    proto.drawing_box_vertical_extension = 2
  end,
}
