-- Infinite research. Space Age already has infinite productivity for
-- processing units, low density structures, plastic, rocket fuel, steel and
-- rocket parts; these add the rest. The game cannot raise turret range or the
-- speed of one recipe through research, so productivity and damage are used.

local auto, logistic, military, chemical, production, utility, space =
  "automation-science-pack", "logistic-science-pack", "military-science-pack", "chemical-science-pack",
  "production-science-pack", "utility-science-pack", "space-science-pack"
local planets = {"metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack"}

local nauvis_packs = {auto, logistic, chemical, production, utility, space}
local planet_packs = {auto, logistic, chemical, production, utility, space, planets[1], planets[2], planets[3]}

local function infinite(params)
  local ingredients = {}
  for _, pack in pairs(params.packs) do table.insert(ingredients, {pack, 1}) end
  return {
    type = "technology",
    name = params.name,
    icons = params.icons,
    effects = params.effects,
    prerequisites = params.prerequisites,
    max_level = "infinite",
    upgrade = true,
    unit = {count_formula = params.formula or "1.5^(L-1)*500", time = 60, ingredients = ingredients},
  }
end

local function productivity(recipes)
  local effects = {}
  for _, recipe in pairs(recipes) do
    if data.raw.recipe[recipe] then
      table.insert(effects, {type = "change-recipe-productivity", recipe = recipe, change = 0.1})
    end
  end
  return effects
end

local function icon_of(item)
  local proto = data.raw.item[item]
  return proto.icons and table.deepcopy(proto.icons) or {{icon = proto.icon, icon_size = proto.icon_size or 64}}
end

local function tech_icon(file)
  return {{icon = file, icon_size = 256}}
end

local all_guns = {"bullet", "shotgun-shell", "cannon-shell", "rocket", "flamethrower", "laser", "electric", "duo-stars-plasma"}
local function gun_speed_effects(modifier)
  local effects = {}
  for _, category in pairs(all_guns) do
    if data.raw["ammo-category"][category] then
      table.insert(effects, {type = "gun-speed", ammo_category = category, modifier = modifier})
    end
  end
  return effects
end

data:extend({
  infinite{
    name = "duo-stars-circuit-productivity", icons = icon_of("advanced-circuit"),
    effects = productivity({"electronic-circuit", "advanced-circuit", "copper-cable"}),
    prerequisites = {"production-science-pack", "utility-science-pack", "space-science-pack"}, packs = nauvis_packs,
  },
  infinite{
    name = "duo-stars-concrete-productivity", icons = icon_of("concrete"),
    effects = productivity({"stone-brick", "concrete", "refined-concrete"}),
    prerequisites = {"production-science-pack", "utility-science-pack", "space-science-pack"}, packs = nauvis_packs,
  },
  infinite{
    name = "duo-stars-gear-productivity", icons = icon_of("iron-gear-wheel"),
    effects = productivity({"iron-gear-wheel", "iron-stick", "pipe"}),
    prerequisites = {"production-science-pack", "utility-science-pack", "space-science-pack"}, packs = nauvis_packs,
  },
  infinite{
    name = "duo-stars-material-productivity", icons = icon_of("duo-stars-silicon-wafer"),
    effects = productivity({"duo-stars-lead-plate", "duo-stars-tin-plate", "duo-stars-solder", "duo-stars-silicon", "duo-stars-silicon-wafer",
      "duo-stars-tin-wire", "duo-stars-glass", "duo-stars-lens", "duo-stars-bronze", "duo-stars-bronze-gear-wheel", "duo-stars-bronze-pipe"}),
    prerequisites = {"duo-stars-silicon-wafer", "production-science-pack", "utility-science-pack", "space-science-pack"}, packs = nauvis_packs,
  },
  infinite{
    name = "duo-stars-satellite-productivity", icons = icon_of("duo-stars-titanium-plate"),
    effects = productivity({"duo-stars-titanium-plate", "duo-stars-titanium-sorting", "duo-stars-titanium-remelting", "duo-stars-gold-plate", "duo-stars-gold-casting", "duo-stars-gold-pouring", "duo-stars-gold-recovery", "duo-stars-silver-plate",
      "duo-stars-silver-sorting", "duo-stars-silver-electrolysis",
      "duo-stars-mutanium-bar", "duo-stars-mutanium-culture", "duo-stars-wild-mutanium-culture", "duo-stars-mutanium-annealing", "duo-stars-cryonite-crystal", "duo-stars-cryonite-quenching", "duo-stars-cryonite-crystallisation", "duo-stars-titanium-gear-wheel", "duo-stars-titanium-pipe",
      "duo-stars-gold-wire", "duo-stars-silver-paste", "duo-stars-mutanium-rod", "duo-stars-cryonite-lens",
      "duo-stars-titacier", "duo-stars-argenfer", "duo-stars-goldanium", "duo-stars-cryolithe"}),
    prerequisites = {"duo-stars-cendre-survey", "duo-stars-ion-survey", "duo-stars-muta-survey"}, packs = planet_packs,
  },
  infinite{
    name = "duo-stars-plasma-damage", icons = icon_of("duo-stars-plasma-turret-1"),
    effects = {{type = "ammo-damage", ammo_category = "duo-stars-plasma", modifier = 0.1}},
    prerequisites = {"duo-stars-plasma-turret"}, packs = {auto, logistic, military, chemical, utility, space},
  },
  infinite{
    name = "duo-stars-shooting-speed", icons = tech_icon("__base__/graphics/technology/laser-shooting-speed.png"),
    effects = gun_speed_effects(0.1),
    prerequisites = {"military-4", "space-science-pack"}, packs = {auto, logistic, military, chemical, utility, space},
  },
  infinite{
    name = "duo-stars-lab-speed", icons = tech_icon("__base__/graphics/technology/research-speed.png"),
    effects = {{type = "laboratory-speed", modifier = 0.1}},
    prerequisites = {"research-speed-6", "space-science-pack"}, packs = nauvis_packs,
  },
  infinite{
    name = "duo-stars-robot-cargo", icons = tech_icon("__base__/graphics/technology/worker-robots-speed.png"),
    effects = {{type = "worker-robot-storage", modifier = 1}},
    prerequisites = {"worker-robots-storage-3", "space-science-pack"}, packs = nauvis_packs, formula = "2^(L-1)*1000",
  },
  infinite{
    name = "duo-stars-inserter-capacity", icons = tech_icon("__base__/graphics/technology/inserter-capacity.png"),
    effects = {
      {type = "inserter-stack-size-bonus", modifier = 1},
      {type = "bulk-inserter-capacity-bonus", modifier = 1},
    },
    prerequisites = {"inserter-capacity-bonus-7", "space-science-pack"}, packs = nauvis_packs, formula = "2^(L-1)*1000",
  },
  infinite{
    name = "duo-stars-character-training", icons = tech_icon("__base__/graphics/technology/exoskeleton-equipment.png"),
    effects = {
      {type = "character-crafting-speed", modifier = 0.1},
      {type = "character-mining-speed", modifier = 0.1},
      {type = "character-running-speed", modifier = 0.05},
      {type = "character-inventory-slots-bonus", modifier = 2},
    },
    prerequisites = {"space-science-pack"}, packs = nauvis_packs,
  },
})

-- Drop prerequisites that this game version does not have, rather than fail.
for _, name in pairs({"duo-stars-shooting-speed", "duo-stars-lab-speed", "duo-stars-robot-cargo", "duo-stars-inserter-capacity"}) do
  local technology = data.raw.technology[name]
  for i = #technology.prerequisites, 1, -1 do
    if not data.raw.technology[technology.prerequisites[i]] then table.remove(technology.prerequisites, i) end
  end
end
