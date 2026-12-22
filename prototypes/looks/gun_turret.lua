-- Gun turret (tools/models/families/gun_turret.py): a drum base and a
-- rotary cannon head in 64 directions, rising out of the base in 4; the
-- barrels turn while it fires. `turret_graphics` is shared with the laser.

local looks = require("prototypes.looks.kit")

local function has(list, value)
  for _, v in ipairs(list or {}) do
    if v == value then return true end
  end
  return false
end

-- Colour, glow (if rendered) and shadow layers of the sheet `name`, its
-- shadow in `name .. "-shade"`; `extra` goes in every layer, `colour` in
-- the colour layer only (another sheet for it, frame count...).
local function layers(key, tier, sheet, name, extra, colour)
  local list = {}
  local colour_name = colour and colour.sheet or name
  local colour_extra = looks.merge(looks.merge({}, extra), colour and colour.extra)
  table.insert(list, looks.part(key, tier, sheet, colour_name, nil, colour_extra))
  if has(sheet.parts[name].passes, "glow") then
    table.insert(list, looks.part(key, tier, sheet, name, "glow", looks.merge({}, extra)))
  end
  table.insert(list, looks.part(key, tier, sheet, name .. "-shade", "shadow", looks.merge({}, extra)))
  return {layers = list}
end

--- Every graphic of a 2x2 turret (ammo or electric) from its sheets.
local function turret_graphics(proto, tier, sheet, key)
  local raising = sheet.raising
  local function rise(extra)
    return layers(key, tier, sheet, "raise", looks.merge({direction_count = 4, frame_count = raising,
      line_length = raising}, extra))
  end
  proto.graphics_set = {base_visualisation = {animation = layers(key, tier, sheet, "base", {})}}
  proto.folded_animation = rise({frame_count = 1, line_length = 1})
  proto.preparing_animation = rise()
  proto.folding_animation = rise({run_mode = "backward"})
  local head = {direction_count = 64, frame_count = 1, line_length = 8}
  proto.prepared_animation = layers(key, tier, sheet, "head", head)
  if sheet.parts.attack then  -- the barrels turn: rest and turned frames; shadow and lights stay put
    proto.attacking_animation = layers(key, tier, sheet, "head", looks.merge({repeat_count = 2}, head),
      {sheet = "attack", extra = {frame_count = 2, repeat_count = 1}})
  else
    proto.attacking_animation = nil
  end
  -- the lights are in the head's glow layer: no separate energy glow
  proto.energy_glow_animation = nil
  proto.glow_light_intensity = nil
end

--- Shots leave our muzzle: `reach` tiles ahead of the turret's centre, `height`
--- tiles above the ground (measured on the model, keep in step with it).
local function muzzle(attack, reach, height)
  if not attack then return end
  attack.projectile_center = {0, -height}
  attack.projectile_creation_distance = reach
  attack.projectile_creation_parameters = nil
end

--- Beams start at the head, `height` tiles above the ground: every beam source
--- found under `action`.
local function beam_height(action, height)
  if type(action) ~= "table" then return end
  if action.type == "beam" and action.source_offset then action.source_offset = {0, -height} end
  for _, value in pairs(action) do beam_height(value, height) end
end

return {
  line = "gun-turret",
  turret_graphics = turret_graphics,
  muzzle = muzzle,
  beam_height = beam_height,
  apply = function(proto, tier, sheet, key)
    turret_graphics(proto, tier, sheet, key)
    muzzle(proto.attack_parameters, 0.92, 0.39)
  end,
}
