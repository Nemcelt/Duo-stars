-- Role ability effects and the Duo aura: animations drawn on the player by
-- scripts/duo/abilities.lua.
--
-- Rendered by tools/models/families/ability_<role>.py and duo_aura.py (python
-- tools/models/make.py fam.<key>); each effect is a part of the generated
-- sheet prototypes/looks/sheets/<key>.lua. A part named "<effect>-under" is
-- drawn on the ground under the player together with "<effect>", which is
-- drawn over the player. Extra fields of a part (from its frames.json):
--   animation_speed  frames per tick (default 0.5)
--   loop             true: plays until stopped (shields, auras...)
--
-- Every effect becomes an animation "duo-stars-<key>-<effect>[-under]", and
-- the mod-data "duo-stars-abilities" lists them for the control stage:
--   [name] = {over = animation, under = animation, frame_count, speed, loop}
-- with name "<prefix><effect>": "valkyrie-" for the ability-logistician sheets
-- (the valkyrie's look keeps its art key), "pilot-" for ability-pilot, and for
-- duo-aura the part "aura" is "duo-aura" and any other is "duo-<effect>"
-- (duo-beacon, duo-recall, duo-ping).
-- An effect whose sheets are missing is simply not listed.

local looks = require("prototypes.looks.kit")

local KEYS = {
  {key = "ability-logistician", prefix = "valkyrie-"},
  {key = "ability-pilot", prefix = "pilot-"},
  {key = "duo-aura", prefix = "duo-"},
}

local function sheets_of(key)
  local ok, sheets = pcall(require, "prototypes.looks.sheets." .. (key:gsub("%-", "_")))
  if ok and type(sheets) == "table" and sheets[1] and sheets[1].parts then return sheets[1].parts end
end

local function animation(key, name, part)
  local layers = {}
  for _, pass in ipairs(part.passes or {"color"}) do
    local layer = {
      filename = looks.file(key, 1, "-" .. name .. (pass ~= "color" and ("-" .. pass) or "")),
      width = part.width, height = part.height, shift = part.shift, scale = part.scale or 0.5,
      frame_count = part.frame_count, line_length = part.line_length,
      animation_speed = part.animation_speed or 0.5,
    }
    if pass == "glow" then
      layer.draw_as_glow = true
      layer.blend_mode = "additive"
    elseif pass == "shadow" then
      layer.draw_as_shadow = true
    end
    table.insert(layers, layer)
  end
  return {type = "animation", name = "duo-stars-" .. key .. "-" .. name, layers = layers}
end

local listed = {}
for _, entry in ipairs(KEYS) do
  local parts = sheets_of(entry.key)
  for name, part in pairs(parts or {}) do
    data:extend({animation(entry.key, name, part)})
    local effect = string.gsub(name, "%-under$", "")
    local id = entry.prefix .. effect  -- "duo-" .. "aura" is the aura itself
    local info = listed[id] or {}
    info[effect == name and "over" or "under"] = "duo-stars-" .. entry.key .. "-" .. name
    -- timing from the main part (or the ground part when there is no other)
    if effect == name or not info.frame_count then
      info.frame_count = part.frame_count
      info.speed = part.animation_speed or 0.5
      info.loop = part.loop or false
    end
    listed[id] = info
  end
end

data:extend({{type = "mod-data", name = "duo-stars-abilities", data = listed}})
