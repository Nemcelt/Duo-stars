-- Large lamp and street lamp (config.lamps): copies of the base game's lamp
-- that light much further, each with its own research. Their look:
-- prototypes/looks/large_lamp.lua and street_lamp.lua.

local config = require("prototypes.tiers.config").lamps
local graphics = require("lib.graphics")
local recipes = require("lib.recipes")

local LIGHT_COLOR = {1, 0.95, 0.86}  -- a warm white; the small lamp's is cold

local previous = "lamp"  -- each lamp comes after the research of the one before
for index, lamp in ipairs(config) do
  local entity = table.deepcopy(data.raw.lamp["small-lamp"])
  entity.name = lamp.name
  entity.minable.result = lamp.name
  entity.max_health = lamp.health
  entity.energy_usage_per_tick = lamp.energy
  entity.light = {intensity = 0.9, size = lamp.size, color = LIGHT_COLOR}
  entity.factoriopedia_simulation = nil

  local item = table.deepcopy(data.raw.item["small-lamp"])
  item.name = lamp.name
  item.place_result = lamp.name
  item.order = "a[light]-" .. string.char(string.byte("b") + index - 1) .. "[" .. lamp.name .. "]"

  data:extend({entity, item, recipes.recipe{name = lamp.name, ingredients = lamp.ingredients}})
  data.raw.recipe[lamp.name].allow_productivity = nil
  recipes.technology{
    name = lamp.name, recipes = {lamp.name},
    packs = lamp.research.packs, count = lamp.research.count, time = lamp.research.time,
    prerequisites = {previous, lamp.research.packs[#lamp.research.packs]},
  }
  local key = string.gsub(lamp.name, "^duo%-stars%-", "")
  data.raw.technology[lamp.name].icons = {{icon = graphics.path("technology/families/" .. key .. "-1.png"), icon_size = 256}}
  previous = lamp.name
end

-- The game only looks for lights this far beyond the screen (20 in the base
-- game, enough for the small lamp): the street lamp's would pop in.
local constants = data.raw["utility-constants"].default
constants.light_renderer_search_distance_limit =
  math.max(constants.light_renderer_search_distance_limit, config[#config].size / 2)
