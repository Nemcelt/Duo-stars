-- Railgun turret (tools/models/families/railgun_turret.py): a cradle built in
-- 8 directions, and the gun in 19 directions over 0.2 turn round each of
-- them (as the vanilla sheets). The charge glow of the rails is revealed by
-- the prototype's mask-by-circle special effect, centred on the rails.

local looks = require("prototypes.looks.kit")
local gun = require("prototypes.looks.gun_turret")

local NAMES = {"north", "north_east", "east", "south_east", "south", "south_west", "west", "north_west"}
local RANGE = 0.2

local function has(list, value)
  for _, v in ipairs(list or {}) do
    if v == value then return true end
  end
  return false
end

-- Frame `index` (0-based) of a part as a one-frame sprite.
local function frame(key, tier, sheet, name, pass, index, extra)
  local part = sheet.parts[name]
  local layer = looks.part(key, tier, sheet, name, pass, extra)
  layer.x = (index % part.line_length) * part.width
  layer.y = math.floor(index / part.line_length) * part.height
  layer.frame_count, layer.line_length = 1, 1
  return looks.merge(layer, extra)
end

-- The part's colour, glow (if rendered) and shadow, frame `index`.
local function still(key, tier, sheet, name, index, extra)
  local list = {frame(key, tier, sheet, name, nil, index, extra)}
  if has(sheet.parts[name].passes, "glow") then
    table.insert(list, frame(key, tier, sheet, name, "glow", index, extra))
  end
  table.insert(list, frame(key, tier, sheet, name .. "-shade", "shadow", index, extra))
  return {layers = list}
end

-- The gun round base direction b (0-based): 19 directions, `extra` in every layer.
local function aiming(key, tier, sheet, b, extra)
  local name = "head-" .. b
  local turning = looks.merge({middle_orientation = b / 8, orientation_range = RANGE,
    direction_count = sheet.parts[name].frame_count, frame_count = 1}, extra)
  local list = {looks.part(key, tier, sheet, name, nil, looks.merge({}, turning))}
  if has(sheet.parts[name].passes, "glow") then
    table.insert(list, looks.part(key, tier, sheet, name, "glow", looks.merge({apply_special_effect = true}, turning)))
  end
  table.insert(list, looks.part(key, tier, sheet, name .. "-shade", "shadow", looks.merge({}, turning)))
  return {layers = list}
end

local function eight(make)
  local out = {}
  for b = 0, 7 do out[NAMES[b + 1]] = make(b) end
  return out
end

return {
  entity = {type = "ammo-turret", name = "railgun-turret"},
  apply = function(proto, tier, sheet, key)
    gun.muzzle(proto.attack_parameters, 2.24, 0.76)
    proto.graphics_set = {base_visualisation = {animation = eight(function(b)
      return still(key, tier, sheet, "base", b)
    end)}}
    local rest = eight(function(b) return still(key, tier, sheet, "rest", b, {direction_count = 1}) end)
    proto.folded_animation = rest
    proto.preparing_animation = rest
    proto.folding_animation = rest
    local function state(repeats)
      return eight(function(b) return aiming(key, tier, sheet, b, repeats and {repeat_count = repeats}) end)
    end
    proto.prepared_animation = state(nil)
    proto.starting_attack_animation = state(10)
    proto.attacking_animation = state(2)
    proto.ending_attack_animation = state(5)
    -- the ammo indicator on the cradle: 5 frames (0 to 4 bars) per base direction
    local led = sheet.parts.led
    proto.resource_indicator_animation = eight(function(b)
      local layer = looks.part(key, tier, sheet, "led", "glow", {
        y = b * led.height, frame_count = led.line_length, direction_count = sheet.parts["head-" .. b].frame_count,
        middle_orientation = b / 8, orientation_range = RANGE, duplicate_first_direction = true,
      })
      return {layers = {layer}}
    end)
    if proto.special_effect and sheet.centers then
      local center = {default = {0, 0}}
      for name, point in pairs(sheet.centers) do center[name] = point end
      proto.special_effect.center = center
    end
  end,
}
