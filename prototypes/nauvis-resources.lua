-- New Nauvis resources: lead, tin and quartz ores, natural gas and brine
-- wells, and the materials made from them (used by building tiers 2 and 3).

local resources = require("lib.resources")

local tints = {
  lead = {r = 0.55, g = 0.58, b = 0.70, a = 1},
  tin = {r = 0.90, g = 0.90, b = 0.85, a = 1},
  quartz = {r = 1.00, g = 0.85, b = 0.95, a = 1},
  gas = {r = 0.75, g = 0.95, b = 0.55, a = 1},
  brine = {r = 0.85, g = 0.95, b = 1.00, a = 1},
  silicon = {r = 0.45, g = 0.50, b = 0.65, a = 1},
  salt = {r = 1.00, g = 1.00, b = 1.00, a = 1},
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
  proto.icons = {{icon = data.raw.fluid[source].icon, icon_size = data.raw.fluid[source].icon_size or 64, tint = tint}}
  proto.base_color = tint
  proto.flow_color = tint
  proto.order = "z[" .. name .. "]"
  proto.fuel_value = nil
  return proto
end

local function item(name, icon, tint, order)
  return {
    type = "item",
    name = name,
    icons = {{icon = icon, icon_size = 64, tint = tint}},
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

  item("duo-stars-lead-plate", "__base__/graphics/icons/iron-plate.png", tints.lead, "a"),
  item("duo-stars-tin-plate", "__base__/graphics/icons/iron-plate.png", tints.tin, "b"),
  item("duo-stars-solder", "__base__/graphics/icons/copper-cable.png", tints.tin, "c"),
  item("duo-stars-silicon", "__base__/graphics/icons/stone-brick.png", tints.silicon, "d"),
  item("duo-stars-salt", "__base__/graphics/icons/sulfur.png", tints.salt, "e"),
  item("duo-stars-silicon-wafer", "__base__/graphics/icons/plastic-bar.png", tints.silicon, "f"),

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
  {
    type = "recipe", name = "duo-stars-salt", categories = {"chemistry"}, energy_required = 2, enabled = false,
    ingredients = {{type = "fluid", name = "duo-stars-brine", amount = 50}},
    results = {
      {type = "item", name = "duo-stars-salt", amount = 2},
      {type = "fluid", name = "water", amount = 20},
    },
    main_product = "duo-stars-salt",
  },
  {
    type = "recipe", name = "duo-stars-silicon-wafer", categories = {"chemistry"}, energy_required = 3, enabled = false,
    ingredients = {
      {type = "item", name = "duo-stars-silicon", amount = 1},
      {type = "item", name = "duo-stars-salt", amount = 1},
      {type = "fluid", name = "water", amount = 20},
    },
    results = {{type = "item", name = "duo-stars-silicon-wafer", amount = 1}},
  },
  {
    type = "recipe", name = "duo-stars-gas-processing", categories = {"chemistry"}, energy_required = 2, enabled = false,
    icons = {{icon = data.raw.fluid["petroleum-gas"].icon, icon_size = 64, tint = tints.gas}},
    subgroup = "fluid-recipes",
    ingredients = {{type = "fluid", name = "duo-stars-natural-gas", amount = 40}},
    results = {{type = "fluid", name = "petroleum-gas", amount = 30}},
  },
})

data:extend({
  technology("duo-stars-solder", "duo-stars-solder", {"electronics"}, 25, {auto}, {"duo-stars-solder"}),
  technology("duo-stars-silicon", "duo-stars-silicon", {"logistic-science-pack"}, 75, {auto, logistic}, {"duo-stars-silicon"}),
  technology("duo-stars-natural-gas", "duo-stars-salt", {"oil-processing"}, 100, {auto, logistic}, {"duo-stars-gas-processing"}),
  technology("duo-stars-silicon-wafer", "duo-stars-silicon-wafer", {"duo-stars-silicon", "oil-processing"}, 150, {auto, logistic},
    {"duo-stars-salt", "duo-stars-silicon-wafer"}),
})

-- The gas technology shows the gas, not salt.
data.raw.technology["duo-stars-natural-gas"].icons = {{icon = data.raw.fluid["petroleum-gas"].icon, icon_size = 64, tint = tints.gas}}
