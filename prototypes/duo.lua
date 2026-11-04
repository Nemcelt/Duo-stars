-- Duo research and the hidden helpers behind combined actions and the twin
-- turret (see scripts/duo/actions.lua and scripts/twin-turret.lua).

local graphics = require("lib.graphics")

local auto, logistic, military, chemical, space =
  "automation-science-pack", "logistic-science-pack", "military-science-pack", "chemical-science-pack", "space-science-pack"
local planets = {"metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack"}

local function packs_of(list)
  local ingredients = {}
  for _, pack in pairs(list) do table.insert(ingredients, {pack, 1}) end
  return ingredients
end

local function icon(file, size)
  return {{icon = file, icon_size = size or 256}}
end

local function duo_tech(name, icons, prerequisites, count, packs, description_key)
  return {
    type = "technology",
    name = name,
    icons = icons,
    effects = {{type = "nothing", effect_description = {"duo-stars-effect." .. (description_key or name)}}},
    prerequisites = prerequisites,
    unit = {count = count, time = 30, ingredients = packs_of(packs)},
  }
end

local duo_icon = icon(graphics.path("technology/duo-stars-duo.png"))

---------------------------------------------------------------- duo research
local link_packs = {
  {auto},
  {auto, logistic},
  {auto, logistic, chemical},
  {auto, logistic, chemical, space},
  {auto, logistic, chemical, space, planets[1], planets[2], planets[3]},
}
local link_prerequisites = {{"automation-science-pack"}, {"logistic-science-pack"}, {"chemical-science-pack"},
  {"space-science-pack"}, {"metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack"}}

-- Duo powers at a distance unlocked by each Link level (state.DISTANCE and
-- the Synchro action in scripts/duo): one more effect line in the tooltip.
local link_distance = {[1] = true, [2] = true, [3] = true}

for level = 1, 5 do
  local prerequisites = table.deepcopy(link_prerequisites[level])
  if level > 1 then table.insert(prerequisites, "duo-stars-link-" .. (level - 1)) end
  local technology = duo_tech("duo-stars-link-" .. level, duo_icon, prerequisites, 50 * level * level, link_packs[level])
  if link_distance[level] then
    table.insert(technology.effects, {type = "nothing", effect_description = {"duo-stars-effect.distance-link-" .. level}})
  end
  data:extend({technology})
end

local mastery_packs = {
  {auto, logistic, chemical},
  {auto, logistic, chemical, space},
  {auto, logistic, chemical, space, planets[1], planets[2], planets[3]},
}
for level = 1, 3 do
  local prerequisites = level == 1 and {"duo-stars-retraining", "chemical-science-pack"} or {"duo-stars-mastery-" .. (level - 1)}
  data:extend({duo_tech("duo-stars-mastery-" .. level, duo_icon, prerequisites, 300 * level, mastery_packs[level])})
end

data:extend({
  duo_tech("duo-stars-relief", duo_icon, {"military-science-pack"}, 150, {auto, logistic, military}),
  duo_tech("duo-stars-shared-satchel", duo_icon, {"duo-stars-lumen-discovery"}, 300, {auto, logistic, chemical, space}),
  duo_tech("duo-stars-double-skill", duo_icon, {"duo-stars-mastery-2", "cryogenic-science-pack"}, 1000,
    {auto, logistic, chemical, space, planets[1], planets[2], planets[3], "cryogenic-science-pack"}),
})

---------------------------------------------------------------- combined actions
-- Each action is unlocked by a cheap research; duo energy upgrades raise the
-- number of charges and shorten their recharge.
local actions = {
  {"overdrive", {"automation-science-pack"}, {auto}, "__base__/graphics/technology/automation-2.png"},
  {"tandem-drilling", {"duo-stars-action-overdrive"}, {auto}, "__base__/graphics/technology/mining-productivity.png"},
  {"eureka", {"logistic-science-pack"}, {auto, logistic}, "__base__/graphics/technology/research-speed.png"},
  {"twin-shield", {"stone-wall", "logistic-science-pack"}, {auto, logistic}, "__base__/graphics/technology/stone-wall.png"},
  {"rally-cry", {"military-science-pack"}, {auto, logistic, military}, "__base__/graphics/technology/military.png"},
  {"combined-strike", {"military-science-pack", "chemical-science-pack"}, {auto, logistic, military, chemical}, "__base__/graphics/technology/military.png"},
  {"synced-reactor", {"logistic-science-pack"}, {auto, logistic}, "__base__/graphics/technology/steam-power.png"},
}
for _, action in pairs(actions) do
  local name, prerequisites, packs, file = action[1], action[2], action[3], action[4]
  data:extend({duo_tech("duo-stars-action-" .. name, icon(file), prerequisites, 75, packs, "action-" .. name)})
end

local energy_packs = {{auto, logistic}, {auto, logistic, chemical}, {auto, logistic, chemical, space}}
for level = 1, 3 do
  local prerequisites = level == 1 and {"duo-stars-action-overdrive", "logistic-science-pack"} or {"duo-stars-duo-energy-" .. (level - 1)}
  data:extend({duo_tech("duo-stars-duo-energy-" .. level, duo_icon, prerequisites, 150 * level, energy_packs[level], "duo-energy")})
end

-- Drop vanilla prerequisites this game version does not have.
for name, technology in pairs(data.raw.technology) do
  if string.find(name, "^duo%-stars%-action%-") then
    for i = #technology.prerequisites, 1, -1 do
      if not data.raw.technology[technology.prerequisites[i]] then table.remove(technology.prerequisites, i) end
    end
  end
end

---------------------------------------------------------------- hidden helpers
local hidden_flags = {"not-on-map", "not-blueprintable", "not-deconstructable", "placeable-off-grid", "not-upgradable", "not-in-kill-statistics"}

local function boost_module(name, speed)
  return {
    type = "module",
    name = name,
    icons = icon("__base__/graphics/icons/speed-module-3.png", 64),
    category = "duo-stars-boost",
    tier = 1,
    hidden = true,
    effect = {speed = speed},
    stack_size = 1,
  }
end

data:extend({
  {type = "module-category", name = "duo-stars-boost", hidden = true},
  boost_module("duo-stars-boost-x2", 1.0),
  boost_module("duo-stars-boost-x3", 2.0),
  {
    -- Invisible beacon placed on a machine during Overdrive / Tandem drilling.
    -- It only counts itself, so it never weakens the player's own beacons.
    type = "beacon",
    name = "duo-stars-boost-beacon",
    icons = icon("__base__/graphics/icons/beacon.png", 64),
    flags = hidden_flags,
    hidden = true,
    selectable_in_game = false,
    max_health = 1,
    collision_box = {{-0.1, -0.1}, {0.1, 0.1}},
    collision_mask = {layers = {}},
    energy_source = {type = "void"},
    energy_usage = "1W",
    supply_area_distance = 0,
    distribution_effectivity = 1,
    module_slots = 1,
    allowed_effects = {"speed", "consumption"},
    allowed_module_categories = {"duo-stars-boost"},
    beacon_counter = "same_type",
    profile = {1},
  },
  {
    -- Invisible generator placed on an electric pole during Synced reactor.
    type = "electric-energy-interface",
    name = "duo-stars-sync-generator",
    icons = icon("__base__/graphics/icons/steam-engine.png", 64),
    flags = hidden_flags,
    hidden = true,
    selectable_in_game = false,
    max_health = 1,
    collision_box = {{-0.1, -0.1}, {0.1, 0.1}},
    collision_mask = {layers = {}},
    energy_source = {type = "electric", usage_priority = "primary-output", buffer_capacity = "1GJ", output_flow_limit = "10GW"},
    energy_production = "0W",
    gui_mode = "none",
  },
})

---------------------------------------------------------------- twin turret
-- A gun turret that fires harder while both players stand near it: the
-- script swaps it with its boosted twin (same graphics, 2.5x damage).
-- Recoloured gun turret graphics from tools/make-graphics.py.
local twin = table.deepcopy(data.raw["ammo-turret"]["gun-turret"])
twin.name = "duo-stars-twin-turret"
twin.icon = nil
twin.icons = graphics.icon("duo-stars-twin-turret")
twin.minable.result = twin.name
twin.fast_replaceable_group = "duo-stars-twin-turret"
twin.next_upgrade = nil
twin.max_health = 800
graphics.redirect(twin, "__base__/graphics/entity/gun-turret/", graphics.path("entity/twin-turret/"), {
  "gun-turret-base", "gun-turret-raising",
  "gun-turret-shooting-1", "gun-turret-shooting-2", "gun-turret-shooting-3", "gun-turret-shooting-4",
})

local boosted = table.deepcopy(twin)
boosted.name = "duo-stars-twin-turret-boosted"
boosted.localised_name = {"entity-name.duo-stars-twin-turret"}
boosted.localised_description = {"entity-description.duo-stars-twin-turret"}
boosted.placeable_by = {item = twin.name, count = 1}
boosted.hidden_in_factoriopedia = true
boosted.attack_parameters.damage_modifier = 2.5

data:extend({
  twin, boosted,
  {
    type = "item", name = twin.name, icons = table.deepcopy(twin.icons),
    subgroup = "turret", order = "b[turret]-a[gun-turret]-ds", place_result = twin.name, stack_size = 50,
  },
  {
    type = "recipe", name = twin.name, enabled = false, energy_required = 10,
    ingredients = {
      {type = "item", name = "gun-turret", amount = 2},
      {type = "item", name = "duo-stars-solder", amount = 10},
      {type = "item", name = "electronic-circuit", amount = 10},
    },
    results = {{type = "item", name = twin.name, amount = 1}},
  },
  {
    type = "technology",
    name = "duo-stars-twin-turret",
    icons = table.deepcopy(twin.icons),
    effects = {{type = "unlock-recipe", recipe = twin.name}},
    prerequisites = {"gun-turret", "duo-stars-solder", "military-science-pack"},
    unit = {count = 150, time = 30, ingredients = packs_of({auto, logistic, military})},
  },
})
