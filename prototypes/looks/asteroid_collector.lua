-- Asteroid collector (tools/models/families/asteroid_collector.py): 4
-- directions, the sensor dish turns; the arm hatch is drawn below the arm and
-- the keel under the overhang below the ground, like the vanilla middle and
-- bottom sheets. The arm is a chain of vertebra links (64 directions) ending
-- in a claw head (32 directions, 5 opening states) with its top cover drawn
-- over the held asteroid. The status lamp is white: the game tints it.

local looks = require("prototypes.looks.kit")
local power = require("prototypes.looks.boiler").power

local SPEED = 0.5

--- A part sheet as a rotated sprite / animation: frames = directions x states.
local function rotated(key, tier, sheet, name, directions, states, extra)
  local layer = looks.part(key, tier, sheet, name, nil, extra)
  layer.direction_count = directions
  layer.frame_count = states
  return layer
end

return {
  entity = {type = "asteroid-collector", name = "asteroid-collector"},
  apply = function(proto, tier, sheet, key)
    local gs = proto.graphics_set
    local frames = sheet.parts["dish-north"].frame_count
    local animation = {}
    for _, d in ipairs(looks.DIRECTIONS) do
      animation[d] = {layers = {
        power.still(key, tier, sheet, "top-" .. d, nil, frames, {animation_speed = SPEED}),
        looks.part(key, tier, sheet, "dish-" .. d, nil, {animation_speed = SPEED}),
        power.still(key, tier, sheet, "shadow-" .. d, "shadow", frames, {animation_speed = SPEED}),
      }}
    end
    gs.animation = animation
    for state, tint in pairs({on = {0, 1, 0, 1}, full = {1, 0.5, 0, 1}, off = {0.7, 0, 0, 1}}) do
      local lamp = looks.part(key, tier, sheet, "lamp", "glow", {tint = tint})
      lamp.direction_count, lamp.frame_count = 4, nil
      gs["status_lamp_picture_" .. state] = lamp
    end
    local middle = rotated(key, tier, sheet, "middle", 4, nil)
    local bottom = rotated(key, tier, sheet, "bottom", 4, nil)
    gs.below_arm_pictures = {layers = {middle}}
    gs.below_ground_pictures = {layers = {bottom}}
    local openings = sheet.parts.head.line_length
    gs.arm_head_animation = rotated(key, tier, sheet, "head", sheet.parts.head.frame_count / openings, openings)
    gs.arm_head_top_animation = rotated(key, tier, sheet, "head_top", sheet.parts.head_top.frame_count / openings,
      openings)
    gs.arm_link = rotated(key, tier, sheet, "link", sheet.parts.link.frame_count, nil)
  end,
}
