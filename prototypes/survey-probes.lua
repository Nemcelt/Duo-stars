-- Survey probes (docs/NAUVIS.md, part D): each satellite survey also needs a
-- probe launched by a rocket from Nauvis. The satellite stays autonomous
-- (nothing arrives there): while one player surveys the satellite, the other
-- builds and launches its probe.
--
-- A trigger research ("send-item-to-orbit") cannot tell satellites apart, so
-- each satellite has its own probe item, recipe and research:
--   item and recipe duo-stars-<satellite>-probe, unlocked by the satellite's discovery;
--   research duo-stars-<satellite>-probe, done by launching that probe,
--   which the survey (duo-stars-<satellite>-survey, names unchanged) requires.

local graphics = require("lib.graphics")

-- Balance: what each probe costs (on top of the 50 rocket parts of the
-- rocket that carries it). The inner probes take the metal of Lumen, the
-- probe of Givre the metals of the three inner satellites.
local inner = {
  {"low-density-structure", 20}, {"processing-unit", 20}, {"solar-panel", 4}, {"radar", 2},
  {"duo-stars-titanium-plate", 20}, {"rocket-fuel", 10},
}
local PROBES = {
  {satellite = "lumen", ingredients = {
    {"low-density-structure", 10}, {"processing-unit", 10}, {"solar-panel", 4}, {"radar", 2},
    {"duo-stars-pvc", 20}, {"rocket-fuel", 10},
  }},
  {satellite = "cendre", ingredients = inner},
  {satellite = "ion", ingredients = inner},
  {satellite = "muta", ingredients = inner},
  {satellite = "givre", ingredients = {
    {"low-density-structure", 40}, {"processing-unit", 40}, {"solar-panel", 4}, {"radar", 2},
    {"duo-stars-gold-plate", 10}, {"duo-stars-silver-plate", 10}, {"duo-stars-mutanium-bar", 10}, {"rocket-fuel", 20},
  }},
}
local CRAFTING_TIME = 30

-- Made on Nauvis only: its pressure (1000; Vulcanus 4000, Fulgora 800,
-- Gleba 2000, Aquilo 300, platforms 0) and no satellite.
local ON_NAUVIS = {
  {property = "pressure", min = 1000, max = 1000},
  {property = "duo-stars-satellite", min = 0, max = 0},
}

for index, probe in pairs(PROBES) do
  local satellite = "duo-stars-" .. probe.satellite
  local name = satellite .. "-probe"
  local ingredients = {}
  for _, ingredient in pairs(probe.ingredients) do
    table.insert(ingredients, {type = "item", name = ingredient[1], amount = ingredient[2]})
  end

  data:extend({
    {
      type = "item",
      name = name,
      localised_name = {"item-name.duo-stars-survey-probe", {"space-location-name." .. satellite}},
      localised_description = {"item-description.duo-stars-survey-probe", {"space-location-name." .. satellite}},
      icons = graphics.icon(name),
      subgroup = "space-related",
      order = "z[duo-stars-probe]-" .. index,
      stack_size = 1,
      -- One probe fills a rocket; launched as soon as it is in the rocket.
      weight = 1000000,
      send_to_orbit_mode = "automated",
    },
    {
      type = "recipe",
      name = name,
      energy_required = CRAFTING_TIME,
      enabled = false,
      surface_conditions = ON_NAUVIS,
      ingredients = ingredients,
      results = {{type = "item", name = name, amount = 1}},
    },
    {
      type = "technology",
      name = name,
      localised_name = {"technology-name.duo-stars-survey-probe", {"space-location-name." .. satellite}},
      localised_description = {"technology-description.duo-stars-survey-probe", {"space-location-name." .. satellite}},
      icons = {{icon = graphics.path("technology/" .. name .. ".png"), icon_size = 256}},
      prerequisites = {satellite .. "-discovery"},
      research_trigger = {type = "send-item-to-orbit", item = name},
      effects = {},
    },
  })

  local discovery = data.raw.technology[satellite .. "-discovery"]
  table.insert(discovery.effects, {type = "unlock-recipe", recipe = name})
  table.insert(data.raw.technology[satellite .. "-survey"].prerequisites, name)
end
