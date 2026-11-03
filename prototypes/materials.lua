-- Nauvis materials: parts made from each metal (tin wire, bronze gears and
-- pipes, glass and lenses, lead shielding), alloys made in the alloy furnace,
-- and the frames and control boards that building tiers 2 and 3 are made of.
-- Graphics are rendered by tools/models.

local graphics = require("lib.graphics")

local auto, logistic, chemical =
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack"

local ALLOYING = "duo-stars-alloying"

data:extend({
  {type = "recipe-category", name = ALLOYING},
  {type = "item-subgroup", name = "duo-stars-alloys", group = "intermediate-products", order = "a-ds1"},
  {type = "item-subgroup", name = "duo-stars-parts", group = "intermediate-products", order = "a-ds2"},
  {type = "item-subgroup", name = "duo-stars-components", group = "intermediate-products", order = "a-ds3"},
})

local function item(name, subgroup, order, stack_size)
  return {
    type = "item",
    name = name,
    icons = graphics.icon(name),
    subgroup = subgroup,
    order = order,
    stack_size = stack_size or 100,
  }
end

--- recipe{name, ingredients = {{name, amount}...}, result = amount, time, category, enabled}
local function recipe(params)
  local ingredients = {}
  for _, ingredient in pairs(params.ingredients) do
    table.insert(ingredients, {type = "item", name = ingredient[1], amount = ingredient[2]})
  end
  return {
    type = "recipe",
    name = params.name,
    categories = params.category and {params.category} or nil,
    energy_required = params.time or 0.5,
    enabled = params.enabled or false,
    allow_productivity = true,
    ingredients = ingredients,
    results = {{type = "item", name = params.name, amount = params.result or 1}},
  }
end

local function technology(name, prerequisites, count, packs, recipes)
  local ingredients = {}
  for _, pack in pairs(packs) do table.insert(ingredients, {pack, 1}) end
  local effects = {}
  for _, unlocked in pairs(recipes) do table.insert(effects, {type = "unlock-recipe", recipe = unlocked}) end
  return {
    type = "technology",
    name = name,
    icons = {{icon = graphics.path("technology/" .. name .. ".png"), icon_size = 256}},
    prerequisites = prerequisites,
    effects = effects,
    unit = {count = count, time = 15, ingredients = ingredients},
  }
end

---------------------------------------------------------------- items
data:extend({
  item("duo-stars-bronze", "duo-stars-alloys", "a"),
  item("duo-stars-tin-wire", "duo-stars-parts", "a", 200),
  item("duo-stars-bronze-gear-wheel", "duo-stars-parts", "b"),
  item("duo-stars-bronze-pipe", "duo-stars-parts", "c"),
  item("duo-stars-glass", "duo-stars-parts", "d"),
  item("duo-stars-lens", "duo-stars-parts", "e"),
  item("duo-stars-lead-shielding", "duo-stars-parts", "f", 50),
  item("duo-stars-frame-2", "duo-stars-components", "a2", 50),
  item("duo-stars-board-2", "duo-stars-components", "b2", 50),
  item("duo-stars-frame-3", "duo-stars-components", "a3", 50),
  item("duo-stars-board-3", "duo-stars-components", "b3", 50),
})

---------------------------------------------------------------- recipes
data:extend({
  -- From the start: needed by circuits, radars and lamps.
  recipe{name = "duo-stars-tin-wire", ingredients = {{"duo-stars-tin-plate", 1}}, result = 2, enabled = true},
  {
    type = "recipe", name = "duo-stars-glass", categories = {"smelting"}, energy_required = 3.2, enabled = true,
    allow_productivity = true,
    ingredients = {{type = "item", name = "duo-stars-quartz", amount = 1}},
    results = {{type = "item", name = "duo-stars-glass", amount = 1}},
  },
  recipe{name = "duo-stars-lens", ingredients = {{"duo-stars-glass", 2}}, time = 2, enabled = true},

  -- Alloying.
  recipe{name = "duo-stars-bronze", category = ALLOYING, time = 6.4, result = 4,
    ingredients = {{"copper-plate", 3}, {"duo-stars-tin-plate", 1}}},
  recipe{name = "duo-stars-bronze-gear-wheel", ingredients = {{"duo-stars-bronze", 2}}},
  recipe{name = "duo-stars-bronze-pipe", ingredients = {{"duo-stars-bronze", 1}}},

  recipe{name = "duo-stars-lead-shielding", time = 2, ingredients = {{"duo-stars-lead-plate", 4}, {"steel-plate", 1}}},

  -- Building tier components.
  recipe{name = "duo-stars-frame-2", time = 2,
    ingredients = {{"steel-plate", 1}, {"duo-stars-bronze-gear-wheel", 2}, {"duo-stars-bronze-pipe", 1}}},
  recipe{name = "duo-stars-board-2", time = 2,
    ingredients = {{"electronic-circuit", 2}, {"duo-stars-solder", 2}, {"duo-stars-tin-wire", 3}}},
  recipe{name = "duo-stars-frame-3", time = 3,
    ingredients = {{"duo-stars-frame-2", 1}, {"plastic-bar", 2}, {"duo-stars-glass", 2}, {"duo-stars-bronze-gear-wheel", 2}}},
  recipe{name = "duo-stars-board-3", time = 3,
    ingredients = {{"advanced-circuit", 2}, {"duo-stars-silicon-wafer", 1}, {"duo-stars-solder", 2}}},
})

-- Silicon comes out of the alloy furnace: quartz reduced with coal. It no
-- longer competes with glass for quartz in the furnaces.
local silicon = data.raw.recipe["duo-stars-silicon"]
silicon.categories = {ALLOYING}
silicon.ingredients = {
  {type = "item", name = "duo-stars-quartz", amount = 2},
  {type = "item", name = "coal", amount = 1},
}

---------------------------------------------------------------- alloy furnace
-- Two crucibles pour into one casting furnace. An assembling machine, since
-- furnaces only take one ingredient.
local furnace = table.deepcopy(data.raw["assembling-machine"]["assembling-machine-2"])
furnace.name = "duo-stars-alloy-furnace"
furnace.icon = nil
furnace.icons = graphics.icon("duo-stars-alloy-furnace")
furnace.minable = {mining_time = 0.2, result = furnace.name}
furnace.fast_replaceable_group = "duo-stars-alloy-furnace"
furnace.next_upgrade = nil
furnace.corpse = "steel-furnace-remnants"
furnace.crafting_categories = {ALLOYING}
furnace.crafting_speed = 1
furnace.energy_usage = "180kW"
furnace.module_slots = 2
furnace.allowed_effects = {"consumption", "speed", "productivity", "pollution", "quality"}
furnace.fluid_boxes = nil
furnace.fluid_boxes_off_when_no_fluid_recipe = nil
furnace.circuit_connector = nil
furnace.circuit_wire_max_distance = nil
furnace.energy_source.emissions_per_minute = {pollution = 4}

local function sprite(file, extra)
  local layer = {
    filename = graphics.path("entity/alloy-furnace/" .. file .. ".png"),
    -- Frame size and shift: BUILDINGS in tools/models/render.py.
    width = 768, height = 896, scale = 0.5, shift = {0.6, -1.0},
  }
  for key, value in pairs(extra or {}) do layer[key] = value end
  return layer
end
furnace.graphics_set = {
  animation = {layers = {
    sprite("alloy-furnace"),
    sprite("alloy-furnace-shadow", {draw_as_shadow = true}),
  }},
  working_visualisations = {{
    fadeout = true,
    effect = "flicker",
    animation = sprite("alloy-furnace-glow", {draw_as_glow = true, blend_mode = "additive"}),
  }, {
    fadeout = true,
    light = {intensity = 0.5, size = 9, shift = {0, 0.4}, color = {r = 1, g = 0.55, b = 0.2}},
  }},
}
furnace.graphics_set_flipped = nil

data:extend({
  furnace,
  {
    type = "item",
    name = furnace.name,
    icons = graphics.icon(furnace.name),
    subgroup = "smelting-machine",
    order = "c[duo-stars-alloy-furnace]",
    place_result = furnace.name,
    stack_size = 50,
  },
  {
    type = "recipe", name = furnace.name, energy_required = 5, enabled = false,
    ingredients = {
      {type = "item", name = "steel-plate", amount = 8},
      {type = "item", name = "stone-brick", amount = 10},
      {type = "item", name = "electronic-circuit", amount = 4},
      {type = "item", name = "pipe", amount = 4},
    },
    results = {{type = "item", name = furnace.name, amount = 1}},
  },
})

---------------------------------------------------------------- research
data:extend({
  technology(ALLOYING, {"logistic-science-pack", "steel-processing"}, 75, {auto, logistic},
    {"duo-stars-alloy-furnace", "duo-stars-bronze", "duo-stars-bronze-gear-wheel", "duo-stars-bronze-pipe"}),
  technology("duo-stars-tier-2-components", {ALLOYING, "duo-stars-solder"}, 100, {auto, logistic},
    {"duo-stars-frame-2", "duo-stars-board-2"}),
  technology("duo-stars-tier-3-components",
    {"duo-stars-tier-2-components", "duo-stars-silicon-wafer", "advanced-circuit"}, 200, {auto, logistic, chemical},
    {"duo-stars-frame-3", "duo-stars-board-3"}),
})

table.insert(data.raw.technology["duo-stars-silicon"].prerequisites, ALLOYING)
table.insert(data.raw.technology["nuclear-power"].effects, {type = "unlock-recipe", recipe = "duo-stars-lead-shielding"})
