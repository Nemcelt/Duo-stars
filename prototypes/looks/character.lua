-- Character looks: the role armours drawn on the character.
--
-- Each role has its own armour look (rendered by tools/models/families/
-- armor_<look>.py, see tools/models/families/character/__init__.py) in 3
-- stages: armour duo-stars-armor-<role>-<level> shows stage 1 at levels 1-2,
-- stage 2 at 3-4 and stage 3 at 5-6 (stage 3 also has the flight animations).
-- apply() adds one animation set per role and stage to every character
-- prototype, listing only the armours that exist; the vanilla sets stay.

local looks = require("prototypes.looks.kit")

local character = {}

-- look key per role (the sheets prototypes/looks/sheets/armor_<key>.lua); the
-- valkyrie wears the jade and gold look first drawn for the logistician
local LOOKS = {
  valkyrie = "armor-logistician",
  pilot = "armor-pilot",
}
local STAGE_LEVELS = {{1, 2}, {3, 4}, {5, 6}}
local GROUND = {"idle", "idle_with_gun", "running", "running_with_gun", "mining_with_tool"}
local FLIGHT = {"idle_with_gun_in_air", "take_off", "landing"}

local function sheets_of(key)
  local ok, sheets = pcall(require, "prototypes.looks.sheets." .. (key:gsub("%-", "_")))
  if ok and type(sheets) == "table" then return sheets end
end

--- One layer (a sheet with a row per direction) of an animation.
local function layer(key, stage, sheet, anim, name, pass, extra)
  local part = sheet.parts[name]
  local l = {
    filename = looks.file(key, stage, "-" .. name .. (pass ~= "color" and ("-" .. pass) or "")),
    width = part.width, height = part.height, shift = part.shift, scale = part.scale or 0.5,
    frame_count = anim.frames, direction_count = anim.directions, line_length = part.line_length,
    animation_speed = anim.speed, usage = "player",
  }
  for k, v in pairs(extra or {}) do l[k] = v end
  return l
end

--- RotatedAnimation of `anim_name`: colour, player-colour mask, glow, shadow.
local function rotated(key, stage, sheet, anim_name)
  local anim = sheet.anims[anim_name]
  local names = anim.layers
  local layers = {layer(key, stage, sheet, anim, names.color, "color")}
  if names.mask then
    table.insert(layers, layer(key, stage, sheet, anim, names.mask, "color", {apply_runtime_tint = true}))
  end
  if names.glow then
    table.insert(layers, layer(key, stage, sheet, anim, names.glow, "glow",
      {draw_as_glow = true, blend_mode = "additive"}))
  end
  table.insert(layers, layer(key, stage, sheet, anim, names.shadow, "shadow", {draw_as_shadow = true}))
  return {layers = layers}
end

--- The animation set of a look stage for the armours `armors`.
function character.animation_set(key, stage, sheet, armors)
  local set = {armors = armors}
  for _, name in ipairs(GROUND) do
    set[name] = rotated(key, stage, sheet, name)
  end
  local run = sheet.anims.running_with_gun
  set.flipped_shadow_running_with_gun = {layers = {
    layer(key, stage, sheet, run, run.layers.flipped_shadow, "shadow", {draw_as_shadow = true})}}
  set.mining_with_tool_particles_animation_positions = {19}
  if sheet.anims.idle_with_gun_in_air then
    for _, name in ipairs(FLIGHT) do
      set[name] = rotated(key, stage, sheet, name)
    end
  end
  return set
end

--- The armours of a role stage that exist (the gameplay may not define them all).
local function armors_of(role, stage)
  local names = {}
  for _, level in ipairs(STAGE_LEVELS[stage]) do
    local name = "duo-stars-armor-" .. role .. "-" .. level
    if data.raw.armor[name] then table.insert(names, name) end
  end
  return names
end

function character.apply()
  local sets = {}
  for role, key in pairs(LOOKS) do
    local sheets = sheets_of(key)
    if sheets then
      for stage = 1, 3 do
        local armors = armors_of(role, stage)
        if sheets[stage] and #armors > 0 then
          table.insert(sets, character.animation_set(key, stage, sheets[stage], armors))
        end
      end
    end
  end
  for _, proto in pairs(data.raw.character or {}) do
    proto.animations = proto.animations or {}
    for _, set in ipairs(sets) do
      table.insert(proto.animations, table.deepcopy(set))
    end
  end
end

return character
