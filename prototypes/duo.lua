-- The Duo (docs/DUO.md): the Lien research, the hidden beacons behind the role
-- zones and the Forge (scripts/duo/zones.lua), and the twin turret
-- (scripts/twin-turret.lua). Numbers: config.duo (prototypes/tiers/config.lua).

local graphics = require("lib.graphics")
local config = require("prototypes.tiers.config")

local auto, logistic, military = "automation-science-pack", "logistic-science-pack", "military-science-pack"

local function packs_of(list)
  local ingredients = {}
  for _, pack in pairs(list) do table.insert(ingredients, {pack, 1}) end
  return ingredients
end

local function icon(file, size)
  return {{icon = file, icon_size = size or 256}}
end

---------------------------------------------------------------- Lien
-- One research in 3 levels. Each effect line says what changes, with its own
-- icon: aura reach, role zone, crafting and running, regeneration, Duo shield.
local link = config.duo.link

local EFFECT_ICONS = {
  aura = {{icon = graphics.path("technology/families/tech-duo-link-1.png"), icon_size = 256}},
  zone = {{icon = graphics.path("icons/families/beacon-1.png"), icon_size = 64}},
  speed = {{icon = "__core__/graphics/icons/entity/character.png", icon_size = 64}},
  regen = {{icon = "__base__/graphics/icons/fish.png", icon_size = 64}},
  shield = {{icon = graphics.path("icons/families/item-energy-shield-equipment-1.png"), icon_size = 64}},
}

local function percent(value) return tostring(math.floor(value * 100 + 0.5)) end

--- A "from -> to" effect line; `planet` keys are used when the new value is the whole planet.
local function change(key, icon_key, from, to)
  local description
  if to == false then
    description = {"duo-stars-effect.link-" .. key .. "-planet", tostring(from)}
  else
    description = {"duo-stars-effect.link-" .. key, tostring(from), tostring(to)}
  end
  return {type = "nothing", icons = EFFECT_ICONS[icon_key], use_icon_overlay_constant = false,
    effect_description = description}
end

for level = 1, #config.duo.link_research do
  local cost = config.duo.link_research[level]
  local before, after = link[level], link[level + 1]
  local prerequisites = table.deepcopy(cost.prerequisites)
  if level > 1 then table.insert(prerequisites, "duo-stars-link-" .. (level - 1)) end
  data:extend({{
    type = "technology",
    name = "duo-stars-link-" .. level,
    icons = icon(graphics.path("technology/families/tech-duo-link-1.png")),
    upgrade = true,
    effects = {
      change("aura", "aura", before.radius, after.radius),
      change("zone", "zone", before.zone, after.zone),
      change("speed", "speed", percent(before.crafting), after.crafting and percent(after.crafting)),
      change("regen", "regen", before.regen, after.regen),
      change("shield", "shield", before.shield, after.shield),
    },
    prerequisites = prerequisites,
    unit = {count = cost.count, time = cost.time, ingredients = packs_of(cost.packs)},
  }})
end

---------------------------------------------------------------- hidden helpers
-- No automated transfer: a long-handed inserter picks up at the centre of a 3x3
-- machine, right on the invisible beacon, and took its module out.
local hidden_flags = {"no-automated-item-removal", "no-automated-item-insertion", "not-on-map", "not-blueprintable", "not-deconstructable", "placeable-off-grid", "not-upgradable", "not-in-kill-statistics", "hide-alt-info"}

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

--- Invisible beacon placed on one building (scripts/duo/zones.lua): it only
--- reaches the building under it and only counts itself, so it never weakens
--- the players' own beacons. One per bonus kind, so a building gets each once.
local function boost_beacon(name)
  return {
    type = "beacon",
    name = name,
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
  }
end

local zone_speed = config.duo.valkyrie.machines
data:extend({
  {type = "module-category", name = "duo-stars-boost", hidden = true},
  -- Role zones: Foreman, Researcher and Site manager share one speed (+25 %).
  -- Renamed in 0.20.0 (duo-stars-boost-zone and -forge before): the game drops
  -- the items it no longer knows, so the stolen ones are gone wherever they are.
  boost_module("duo-stars-zone-module", zone_speed),
  boost_module("duo-stars-forge-module", config.duo.powers.forge.speed),
  boost_beacon("duo-stars-zone-beacon"),
  boost_beacon("duo-stars-forge-beacon"),
  {
    -- Invisible generator placed on an electric pole by the Free power mission reward.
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
-- A 3D model with two barrels (tools/models/make.py).
local twin = table.deepcopy(data.raw["ammo-turret"]["gun-turret"])
twin.name = "duo-stars-twin-turret"
twin.icon = nil
twin.icons = graphics.icon("duo-stars-twin-turret")
twin.minable.result = twin.name
twin.fast_replaceable_group = "duo-stars-twin-turret"
twin.next_upgrade = nil
twin.max_health = 800
graphics.model_turret(twin, "twin-turret", 2)  -- two barrels firing in turn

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
