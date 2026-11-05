-- Electric mining drill (tools/models/families/electric_mining_drill.py): a
-- still body, the auger turning while it mines, the ore in the pit tinted by
-- the resource, a lamp tinted by the drill status and the working glow.
-- The same set is used with and without mining fluid; the vanilla drill head
-- waypoints are dropped with the vanilla animation.

local looks = require("prototypes.looks.kit")

local function glowing(extra)
  return looks.merge({draw_as_glow = true, blend_mode = "additive"}, extra)
end

local function graphics_set(proto, tier, sheet, key)
  local old = proto.graphics_set or {}
  local animation = {}
  local ore = {always_draw = true, apply_tint = "resource-color"}
  local head = {always_draw = true}
  local lit = {fadeout = true}
  local status = {always_draw = true, apply_tint = "status"}
  local status_light = {always_draw = true, apply_tint = "status",
    light = {intensity = 0.2, size = 2, color = {1, 1, 1}, minimum_darkness = 0.1}}
  local glows = {}
  for name, anim in pairs(sheet.anims) do
    if anim.kind == "glow" and name ~= "status" then glows[name] = {fadeout = true} end
  end
  for i, direction in ipairs(looks.DIRECTIONS) do
    local dir, column = looks.rendered(sheet, i)
    animation[direction] = {layers = {
      looks.still(key, tier, "", sheet.body, column, dir),
      looks.still(key, tier, "-shadow", sheet.shadow, column, dir, {draw_as_shadow = true}),
    }}
    ore[direction .. "_animation"] = looks.moving(key, tier, "ore", sheet.anims.ore, dir, 1)
    head[direction .. "_animation"] = looks.moving(key, tier, "head", sheet.anims.head, dir, 0.5)
    lit[direction .. "_animation"] = looks.still(key, tier, "-glow", sheet.body, column, dir, glowing())
    status[direction .. "_animation"] = looks.moving(key, tier, "status", sheet.anims.status, dir, 1, glowing())
    status_light[direction .. "_position"] = sheet.points[dir].status
    for name, visualisation in pairs(glows) do
      visualisation[direction .. "_animation"] = looks.moving(key, tier, name, sheet.anims[name], dir, 0.5, glowing())
    end
  end
  local visualisations = {ore, head, lit, status, status_light}
  for _, visualisation in pairs(glows) do table.insert(visualisations, visualisation) end
  return {
    animation = animation,
    working_visualisations = visualisations,
    status_colors = old.status_colors,
    animation_progress = old.animation_progress,
  }
end

return {
  line = "electric-mining-drill",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = graphics_set(proto, tier, sheet, key)
    proto.wet_mining_graphics_set = table.deepcopy(proto.graphics_set)
    proto.integration_patch = nil
    proto.integration_patch_render_layer = nil
  end,
}
