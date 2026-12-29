-- Data-stage helpers to create new ores and fluid wells from vanilla ones,
-- tinted, and place them on a planet's map generation.

local resource_autoplace = require("resource-autoplace")
local graphics = require("lib.graphics")

local resources = {}

-- Satellite ores grow richer with the distance from the landing site: about
-- 400k per patch around the landing site, 2M a few hundred tiles out, 10M
-- around 600 tiles and up to 50M near the edge (measured on 2048-tile maps).
-- A 30-hour game lives off the landing patches; a longer one goes further,
-- by train.
local SATELLITE_RICHNESS = "duo_stars_satellite_richness"
data:extend({{
  type = "noise-expression",
  name = SATELLITE_RICHNESS,
  expression = "min(20, 2 ^ (max(0, distance - 150) / 170))",
}})

-- Nauvis ores of Duo Stars (lead, tin, quartz) also grow richer with the
-- distance, on top of the game's own ramp: starting patches at about 60 %,
-- 1x around 160 tiles, 2x at 560, up to 4x from 1360 tiles: the rich patches
-- are reached by train.
local NAUVIS_RICHNESS = "duo_stars_nauvis_richness"
-- Deep deposits (docs/NAUVIS.md, part D): none within 450 tiles of the spawn,
-- then the patches fade in over 50 tiles and grow richer, from 1x at 450
-- tiles to 4x at 1950 and beyond.
local DEEP_FADE = "duo_stars_deep_fade"
local DEEP_RICHNESS = "duo_stars_deep_richness"
resources.DEEP_MIN_DISTANCE = 450
data:extend({
  {type = "noise-expression", name = NAUVIS_RICHNESS, expression = "clamp(0.6 + distance / 400, 0.6, 4)"},
  {type = "noise-expression", name = DEEP_FADE,
    expression = "clamp((distance - " .. resources.DEEP_MIN_DISTANCE .. ") / 50, 0, 1)"},
  {type = "noise-expression", name = DEEP_RICHNESS,
    expression = "min(4, 1 + max(0, distance - " .. resources.DEEP_MIN_DISTANCE .. ") / 500)"},
})

-- Deep deposits are mined only by tier 3+ electric mining drills and
-- pumpjacks, which get these resource categories from the tier generator
-- (config.deep_mining). One map setting, "Deep deposits", sets all of them.
resources.DEEP_CATEGORY = "duo-stars-deep"
resources.DEEP_FLUID_CATEGORY = "duo-stars-deep-fluid"
resources.DEEP_CONTROL = "duo-stars-deep-deposits"

local function is_satellite(planet_name)
  return string.find(planet_name, "^duo%-stars%-") ~= nil
end

local function add_to_planet(planet_name, name, with_control)
  local planet = data.raw.planet[planet_name]
  if not planet then return end
  local settings = planet.map_gen_settings
  if with_control then
    settings.autoplace_controls = settings.autoplace_controls or {}
    settings.autoplace_controls[name] = {}
  end
  settings.autoplace_settings = settings.autoplace_settings or {}
  settings.autoplace_settings.entity = settings.autoplace_settings.entity or {settings = {}}
  settings.autoplace_settings.entity.settings[name] = {}
end
resources.add_to_planet = add_to_planet

local function autoplace_control(name, order)
  return {
    type = "autoplace-control",
    name = name,
    localised_name = {"", "[entity=" .. name .. "] ", {"entity-name." .. name}},
    richness = true,
    order = order,
    category = "resource",
  }
end

--- A solid ore: resource entity (iron ore rules, own graphics from
--- tools/make-graphics.py), its item and an autoplace control, placed on
--- `params.planet` (nauvis by default).
---   name, tint (mining visualisation), map_color, base_density, spots_per_km2,
---   starting, order, planet, glow (true: uranium-like glowing ore),
---   autoplace (optional: replaces the default resource autoplace settings),
---   result (optional: an existing item mined instead of an ore of its own),
---   starting_size (optional: radius multiplier of the starting patch),
---   richer_far (optional: richer with the distance, NAUVIS_RICHNESS),
---   deep (optional: a deep deposit, see resources.deep_ore)
function resources.ore(params)
  local name = params.name
  local planet = params.planet or "nauvis"
  local starting = params.starting or false
  local control = params.deep and resources.DEEP_CONTROL or name

  resource_autoplace.initialize_patch_set(name, starting)

  local ore = table.deepcopy(data.raw.resource["iron-ore"])
  ore.name = name
  ore.icon = nil
  ore.icons = graphics.icon(name)
  ore.map_color = params.map_color
  ore.mining_visualisation_tint = params.tint
  ore.minable = {mining_particle = "iron-ore-particle", mining_time = params.mining_time or 1, result = params.result or name}
  ore.factoriopedia_simulation = nil
  ore.stages.sheet.filename = graphics.path("entity/" .. name .. "/" .. name .. ".png")
  if params.glow then
    local uranium = data.raw.resource["uranium-ore"]
    ore.stages_effect = table.deepcopy(uranium.stages_effect)
    ore.stages_effect.sheet.filename = graphics.path("entity/" .. name .. "/" .. name .. "-glow.png")
    ore.effect_animation_period = uranium.effect_animation_period
    ore.effect_animation_period_deviation = uranium.effect_animation_period_deviation
    ore.effect_darkness_multiplier = uranium.effect_darkness_multiplier
    ore.min_effect_alpha = uranium.min_effect_alpha
    ore.max_effect_alpha = uranium.max_effect_alpha
  end
  ore.autoplace = params.autoplace or resource_autoplace.resource_autoplace_settings{
    name = name,
    autoplace_control_name = control,
    order = params.order or "b",
    base_density = params.base_density or 6,
    base_spots_per_km2 = params.spots_per_km2 or 2.5,
    has_starting_area_placement = starting,
    regular_rq_factor_multiplier = 1,
    starting_rq_factor_multiplier = params.starting_size or 1,
  }
  if params.category then ore.category = params.category end
  if not params.autoplace then
    local richness = ore.autoplace.richness_expression
    if is_satellite(planet) then
      ore.autoplace.richness_expression = "(" .. richness .. ") * " .. SATELLITE_RICHNESS
    elseif params.deep then
      ore.autoplace.probability_expression = "(" .. ore.autoplace.probability_expression .. ") * " .. DEEP_FADE
      ore.autoplace.richness_expression = "(" .. richness .. ") * " .. DEEP_RICHNESS
    elseif params.richer_far then
      ore.autoplace.richness_expression = "(" .. richness .. ") * " .. NAUVIS_RICHNESS
    end
  end

  if params.result then  -- mines an existing item: no item of its own
    if params.deep then  -- the shared deep control
      data:extend({ore})
      add_to_planet(planet, name, false)
    else
      data:extend({ore, autoplace_control(name, "a-z-" .. name)})
      add_to_planet(planet, name, true)
    end
    return
  end

  local item = table.deepcopy(data.raw.item["iron-ore"])
  item.name = name
  item.icon = nil
  item.icons = graphics.icon(name)
  item.pictures = {}
  for _, suffix in pairs({"", "-1", "-2", "-3"}) do
    table.insert(item.pictures, {size = 64, filename = graphics.path("icons/" .. name .. suffix .. ".png"), scale = 0.5, mipmap_count = 4})
  end
  item.order = "e[" .. name .. "]"

  data:extend({ore, item, autoplace_control(name, "a-z-" .. name)})
  add_to_planet(planet, name, true)
end

--- A fluid well (tinted crude oil) producing `params.fluid`.
---   additional_richness (optional), deep (optional: see resources.deep_well)
---   per_cycle (optional): fluid per pumping cycle at 100 % (10, like crude oil);
---     wells already on a map follow it at once
function resources.fluid_well(params)
  local name = params.name
  local planet = params.planet or "nauvis"
  local control = params.deep and resources.DEEP_CONTROL or name

  resource_autoplace.initialize_patch_set(name, false)

  local well = table.deepcopy(data.raw.resource["crude-oil"])
  well.name = name
  well.icon = nil
  well.icons = {{icon = "__base__/graphics/icons/crude-oil-resource.png", icon_size = 64, tint = params.tint}}
  well.map_color = params.map_color
  well.factoriopedia_simulation = nil
  well.minable.results = {{type = "fluid", name = params.fluid, amount = params.per_cycle or 10}}
  graphics.tint_sprites(well.stages, params.tint)
  graphics.tint_sprites(well.stateless_visualisation, params.tint)
  well.autoplace = resource_autoplace.resource_autoplace_settings{
    name = name,
    autoplace_control_name = control,
    order = "c",
    base_density = params.base_density or 6,
    base_spots_per_km2 = params.spots_per_km2 or 1.5,
    random_probability = 1 / 48,
    random_spot_size_minimum = 1,
    random_spot_size_maximum = 1,
    additional_richness = params.additional_richness or 200000,
    has_starting_area_placement = false,
    regular_rq_factor_multiplier = 1,
  }
  if params.category then well.category = params.category end

  if params.deep then  -- the shared deep control
    well.autoplace.probability_expression = "(" .. well.autoplace.probability_expression .. ") * " .. DEEP_FADE
    well.autoplace.richness_expression = "(" .. well.autoplace.richness_expression .. ") * " .. DEEP_RICHNESS
    data:extend({well})
    add_to_planet(planet, name, false)
    return
  end
  data:extend({well, autoplace_control(name, "a-z-" .. name)})
  add_to_planet(planet, name, true)
end

-- The deep resource categories and the shared map setting, once, and the
-- setting on `planet`.
local function deep_setup(planet)
  if not data.raw["resource-category"][resources.DEEP_CATEGORY] then
    data:extend({
      {type = "resource-category", name = resources.DEEP_CATEGORY},
      {type = "resource-category", name = resources.DEEP_FLUID_CATEGORY},
      {
        type = "autoplace-control",
        name = resources.DEEP_CONTROL,
        localised_name = {"", "[entity=duo-stars-deep-iron-ore] ", {"autoplace-control-names." .. resources.DEEP_CONTROL}},
        richness = true,
        order = "a-z-z[deep]",
        category = "resource",
      },
    })
  end
  local settings = data.raw.planet[planet] and data.raw.planet[planet].map_gen_settings
  if settings then
    settings.autoplace_controls = settings.autoplace_controls or {}
    settings.autoplace_controls[resources.DEEP_CONTROL] = {}
  end
end

--- A deep ore: resources.ore with the deep category, map setting and
--- placement. `params.result` is the item it gives (the ore of the shallow
--- deposit); its graphics come from tools/make-graphics.py like any ore.
function resources.deep_ore(params)
  deep_setup(params.planet or "nauvis")
  params.deep = true
  params.category = resources.DEEP_CATEGORY
  params.starting = false
  resources.ore(params)
end

--- A deep fluid well: resources.fluid_well with the deep category, map
--- setting and placement.
function resources.deep_well(params)
  deep_setup(params.planet or "nauvis")
  params.deep = true
  params.category = resources.DEEP_FLUID_CATEGORY
  resources.fluid_well(params)
end

return resources
