-- Train stop (tools/models/families/train_stop.py): the pad and lower mast
-- under trains, the mast top, arm and tinted station sign over them, the
-- rail markings, and the two arm lamps (green, red when a train stops).

local looks = require("prototypes.looks.kit")

local DIRECTIONS = {"north", "east", "south", "west"}

--- Direction i (1 to 4) of a part: one frame of its sheet, as a sprite.
local function frame(key, sheet, name, i, pass, extra)
  local part = sheet.parts[name .. "1"]
  local sprite = looks.part(key, 1, sheet, name .. "1", pass, looks.merge({x = (i - 1) * part.width, y = 0}, extra))
  sprite.frame_count, sprite.line_length = nil, nil
  return sprite
end

return {
  entity = {type = "train-stop", name = "train-stop"},
  apply = function(proto, tier, sheet, key)
    local animations, top, ground = {}, {}, {}
    local lights = {["1"] = {g = {}, r = {}}, ["2"] = {g = {}, r = {}}}
    for i, dir in ipairs(DIRECTIONS) do
      animations[dir] = {layers = {frame(key, sheet, "bottom", i), frame(key, sheet, "shadow", i, "shadow")}}
      top[dir] = {layers = {
        frame(key, sheet, "top", i),
        frame(key, sheet, "topmask", i, nil, {apply_runtime_tint = true, tint_as_overlay = true}),
      }}
      ground[dir] = frame(key, sheet, "ground", i)
      for lamp, states in pairs(lights) do
        for state, pictures in pairs(states) do
          pictures[dir] = frame(key, sheet, "lamp" .. lamp .. state, i, "glow",
            {blend_mode = "additive", draw_as_glow = true})
        end
      end
    end
    proto.animations = animations
    proto.top_animations = top
    proto.rail_overlay_animations = ground
    proto.light1 = looks.merge(proto.light1 or {}, {picture = lights["1"].g, red_picture = lights["1"].r})
    proto.light2 = looks.merge(proto.light2 or {}, {picture = lights["2"].g, red_picture = lights["2"].r})
    proto.water_reflection = nil
  end,
}
