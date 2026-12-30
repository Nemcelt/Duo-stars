-- New Nauvis resources: lead, tin and quartz ores, natural gas and brine
-- wells, and the materials made from them (used by building tiers 2 and 3).
-- What natural gas and brine turn into is in prototypes/petrochemistry.

local resources = require("lib.resources")
local graphics = require("lib.graphics")

-- Mining visualisation, fluid and well colours (icons and ore sprites come
-- from tools/make-graphics.py).
local tints = {
  lead = {r = 0.55, g = 0.58, b = 0.70, a = 1},
  tin = {r = 0.90, g = 0.90, b = 0.85, a = 1},
  quartz = {r = 1.00, g = 0.85, b = 0.95, a = 1},
  gas = {r = 0.75, g = 0.95, b = 0.55, a = 1},
  brine = {r = 0.85, g = 0.95, b = 1.00, a = 1},
}

-- Small starting patches (starting_size), richer patches further out
-- (richer_far, lib/resources.lua): the rich ones are reached by train.
resources.ore{name = "duo-stars-lead-ore", tint = tints.lead, map_color = {0.35, 0.37, 0.50}, base_density = 6, starting = true,
  starting_size = 0.8, richer_far = true}
resources.ore{name = "duo-stars-tin-ore", tint = tints.tin, map_color = {0.80, 0.80, 0.75}, base_density = 6, starting = true,
  starting_size = 0.8, richer_far = true}
resources.ore{name = "duo-stars-quartz", tint = tints.quartz, map_color = {0.90, 0.70, 0.85}, base_density = 4, spots_per_km2 = 2,
  starting = true, starting_size = 0.8, richer_far = true}
-- Three times the flow of crude oil: gas gives less plastic than oil per unit,
-- and has no deep deposit (reported by a player, owner's choice).
resources.fluid_well{name = "duo-stars-natural-gas-well", fluid = "duo-stars-natural-gas", tint = tints.gas, map_color = {0.55, 0.80, 0.35},
  spots_per_km2 = 2.5, per_cycle = 30}
-- Ten times the flow of crude oil: every silicon wafer goes through chlorine,
-- and brine ran short in Extreme (owner's request).
resources.fluid_well{name = "duo-stars-brine-well", fluid = "duo-stars-brine", tint = tints.brine, map_color = {0.70, 0.85, 0.95},
  spots_per_km2 = 3.5, per_cycle = 100}

-- Deep deposits (docs/NAUVIS.md, part D): the same ores, very rich, none
-- within 450 tiles of the spawn, mined only by tier 3+ electric mining drills
-- and pumpjacks. Darker sprites with a violet or teal sheen (tools/make-graphics.py),
-- a map colour of their own. Iron ore has a base density of 10 and 2.5
-- patches per km2 in the game; deep deposits are five times rarer and three
-- times as dense: about eight times as much ore per tile.
local deep = {
  {name = "duo-stars-deep-iron-ore", result = "iron-ore", tint = {r = 0.45, g = 0.50, b = 0.80, a = 1},
    map_color = {0.30, 0.32, 0.75}},
  {name = "duo-stars-deep-copper-ore", result = "copper-ore", tint = {r = 0.85, g = 0.40, b = 0.45, a = 1},
    map_color = {0.75, 0.22, 0.38}},
  {name = "duo-stars-deep-lead-ore", result = "duo-stars-lead-ore", tint = {r = 0.40, g = 0.38, b = 0.60, a = 1},
    map_color = {0.26, 0.20, 0.45}},
  {name = "duo-stars-deep-tin-ore", result = "duo-stars-tin-ore", tint = {r = 0.75, g = 0.72, b = 0.85, a = 1},
    map_color = {0.62, 0.56, 0.78}},
}
for _, ore in pairs(deep) do
  resources.deep_ore{name = ore.name, result = ore.result, tint = ore.tint, map_color = ore.map_color,
    base_density = 30, spots_per_km2 = 0.5, order = "b-d"}
end
-- Deep oil: crude oil wells of at least 1M (333 %), about 2.9M (950 %) on
-- average on the test map, against 300k to 1M for the game's wells.
resources.deep_well{name = "duo-stars-deep-crude-oil", fluid = "crude-oil", tint = {r = 0.55, g = 0.30, b = 0.65, a = 1},
  map_color = {0.42, 0.10, 0.48}, base_density = 30, spots_per_km2 = 1, additional_richness = 1000000}

local function fluid(name, source, tint)
  local proto = table.deepcopy(data.raw.fluid[source])
  proto.name = name
  proto.icon = nil
  proto.icons = graphics.icon(name)
  proto.base_color = tint
  proto.flow_color = tint
  proto.order = "z[" .. name .. "]"
  proto.fuel_value = nil
  return proto
end

local function item(name, order)
  return {
    type = "item",
    name = name,
    icons = graphics.icon(name),
    subgroup = "raw-material",
    order = "z[duo-stars]-" .. order,
    stack_size = 100,
  }
end

local function technology(name, icon_item, prerequisites, count, packs, recipes)
  local ingredients = {}
  for _, pack in pairs(packs) do table.insert(ingredients, {pack, 1}) end
  local effects = {}
  for _, recipe in pairs(recipes) do table.insert(effects, {type = "unlock-recipe", recipe = recipe}) end
  return {
    type = "technology",
    name = name,
    icons = table.deepcopy(data.raw.item[icon_item].icons),
    prerequisites = prerequisites,
    effects = effects,
    unit = {count = count, time = 15, ingredients = ingredients},
  }
end

local auto = "automation-science-pack"
local logistic = "logistic-science-pack"

data:extend({
  fluid("duo-stars-natural-gas", "petroleum-gas", tints.gas),
  fluid("duo-stars-brine", "water", tints.brine),

  item("duo-stars-lead-plate", "a"),
  item("duo-stars-tin-plate", "b"),
  item("duo-stars-solder", "c"),
  item("duo-stars-silicon", "d"),
  item("duo-stars-silicon-wafer", "f"),

  {
    type = "recipe", name = "duo-stars-lead-plate", categories = {"smelting"}, energy_required = 3.2, enabled = true, allow_productivity = true,
    ingredients = {{type = "item", name = "duo-stars-lead-ore", amount = 1}},
    results = {{type = "item", name = "duo-stars-lead-plate", amount = 1}},
  },
  {
    type = "recipe", name = "duo-stars-tin-plate", categories = {"smelting"}, energy_required = 3.2, enabled = true, allow_productivity = true,
    ingredients = {{type = "item", name = "duo-stars-tin-ore", amount = 1}},
    results = {{type = "item", name = "duo-stars-tin-plate", amount = 1}},
  },
  {
    type = "recipe", name = "duo-stars-silicon", categories = {"smelting"}, energy_required = 6.4, enabled = false, allow_productivity = true,
    ingredients = {{type = "item", name = "duo-stars-quartz", amount = 2}},
    results = {{type = "item", name = "duo-stars-silicon", amount = 1}},
  },
  {
    type = "recipe", name = "duo-stars-solder", energy_required = 0.5, enabled = false, allow_productivity = true,
    ingredients = {
      {type = "item", name = "duo-stars-tin-plate", amount = 1},
      {type = "item", name = "duo-stars-lead-plate", amount = 1},
    },
    results = {{type = "item", name = "duo-stars-solder", amount = 4}},
  },
  -- Pure silicon: deposited from silane (prototypes/petrochemistry).
  {
    type = "recipe", name = "duo-stars-silicon-wafer", categories = {"chemistry"}, energy_required = 3, enabled = false, allow_productivity = true,
    ingredients = {{type = "fluid", name = "duo-stars-silane", amount = 10}},
    results = {{type = "item", name = "duo-stars-silicon-wafer", amount = 1}},
  },
})

data:extend({
  technology("duo-stars-solder", "duo-stars-solder", {"electronics"}, 25, {auto}, {"duo-stars-solder"}),
  technology("duo-stars-silicon", "duo-stars-silicon", {"logistic-science-pack"}, 75, {auto, logistic}, {"duo-stars-silicon"}),
  technology("duo-stars-silicon-wafer", "duo-stars-silicon-wafer", {"duo-stars-silicon", "oil-processing"}, 150, {auto, logistic},
    {"duo-stars-silicon-wafer"}),
})

