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

resources.ore{name = "duo-stars-lead-ore", tint = tints.lead, map_color = {0.35, 0.37, 0.50}, base_density = 6, starting = true}
resources.ore{name = "duo-stars-tin-ore", tint = tints.tin, map_color = {0.80, 0.80, 0.75}, base_density = 6, starting = true}
resources.ore{name = "duo-stars-quartz", tint = tints.quartz, map_color = {0.90, 0.70, 0.85}, base_density = 4, spots_per_km2 = 2, starting = true}
resources.fluid_well{name = "duo-stars-natural-gas-well", fluid = "duo-stars-natural-gas", tint = tints.gas, map_color = {0.55, 0.80, 0.35},
  spots_per_km2 = 2.5}
resources.fluid_well{name = "duo-stars-brine-well", fluid = "duo-stars-brine", tint = tints.brine, map_color = {0.70, 0.85, 0.95},
  spots_per_km2 = 3.5}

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
    type = "recipe", name = "duo-stars-lead-plate", categories = {"smelting"}, energy_required = 3.2, enabled = true,
    ingredients = {{type = "item", name = "duo-stars-lead-ore", amount = 1}},
    results = {{type = "item", name = "duo-stars-lead-plate", amount = 1}},
  },
  {
    type = "recipe", name = "duo-stars-tin-plate", categories = {"smelting"}, energy_required = 3.2, enabled = true,
    ingredients = {{type = "item", name = "duo-stars-tin-ore", amount = 1}},
    results = {{type = "item", name = "duo-stars-tin-plate", amount = 1}},
  },
  {
    type = "recipe", name = "duo-stars-silicon", categories = {"smelting"}, energy_required = 6.4, enabled = false,
    ingredients = {{type = "item", name = "duo-stars-quartz", amount = 2}},
    results = {{type = "item", name = "duo-stars-silicon", amount = 1}},
  },
  {
    type = "recipe", name = "duo-stars-solder", energy_required = 0.5, enabled = false,
    ingredients = {
      {type = "item", name = "duo-stars-tin-plate", amount = 1},
      {type = "item", name = "duo-stars-lead-plate", amount = 1},
    },
    results = {{type = "item", name = "duo-stars-solder", amount = 4}},
  },
  -- Pure silicon: deposited from silane (prototypes/petrochemistry).
  {
    type = "recipe", name = "duo-stars-silicon-wafer", categories = {"chemistry"}, energy_required = 3, enabled = false,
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

