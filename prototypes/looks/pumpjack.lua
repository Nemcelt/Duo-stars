-- Pumpjack (tools/models/families/pumpjack.py): a still body and the walking
-- beam rocking while it pumps, in 4 directions; the sheet has 8 columns, the
-- last 4 for the mirrored pumpjack (graphics_set_flipped), whose output pipe
-- is on the other side.

local looks = require("prototypes.looks.kit")

local SPEED = 0.5

local function graphics_set(tier, sheet, key, offset)
  local frames = sheet.anims.beam.frames
  local still = {frame_count = 1, repeat_count = frames, animation_speed = SPEED}
  local animation, lit = {}, {fadeout = true}
  local glows = {}
  for name, anim in pairs(sheet.anims) do
    if anim.kind == "glow" then glows[name] = {fadeout = true} end
  end
  for i, direction in ipairs(looks.DIRECTIONS) do
    local column = i - 1 + offset
    local dir = sheet.directions[column + 1]
    animation[direction] = {layers = {
      looks.still(key, tier, "", sheet.body, column, dir, still),
      looks.still(key, tier, "-shadow", sheet.shadow, column, dir, looks.merge({draw_as_shadow = true}, still)),
      looks.moving(key, tier, "beam", sheet.anims.beam, dir, SPEED),
    }}
    lit[direction .. "_animation"] = looks.still(key, tier, "-glow", sheet.body, column, dir,
      {draw_as_glow = true, blend_mode = "additive"})
    for name, visualisation in pairs(glows) do
      visualisation[direction .. "_animation"] = looks.moving(key, tier, name, sheet.anims[name], dir, SPEED,
        {draw_as_glow = true, blend_mode = "additive"})
    end
  end
  local visualisations = {lit}
  for _, visualisation in pairs(glows) do table.insert(visualisations, visualisation) end
  return {animation = animation, working_visualisations = visualisations}
end

return {
  line = "pumpjack",
  apply = function(proto, tier, sheet, key)
    proto.graphics_set = graphics_set(tier, sheet, key, 0)
    proto.graphics_set_flipped = graphics_set(tier, sheet, key, #sheet.directions >= 8 and 4 or 0)
  end,
}
