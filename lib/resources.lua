-- Data-stage helpers to create new ores and fluid wells from vanilla ones,
-- tinted, and place them on a planet's map generation.

local resource_autoplace = require("resource-autoplace")

local resources = {}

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

--- A solid ore: resource entity (tinted iron ore), its item and an autoplace
--- control, placed on `params.planet` (nauvis by default).
---   name, tint, map_color, base_density, spots_per_km2, starting, order, planet,
---   autoplace (optional: replaces the default resource autoplace settings)
function resources.ore(params)
  local name = params.name
  local planet = params.planet or "nauvis"
  local starting = params.starting and planet == "nauvis"

  resource_autoplace.initialize_patch_set(name, starting)

  local ore = table.deepcopy(data.raw.resource["iron-ore"])
  ore.name = name
  ore.icon = nil
  ore.icons = {{icon = "__base__/graphics/icons/iron-ore.png", icon_size = 64, tint = params.tint}}
  ore.map_color = params.map_color
  ore.mining_visualisation_tint = params.tint
  ore.minable = {mining_particle = "iron-ore-particle", mining_time = params.mining_time or 1, result = name}
  ore.factoriopedia_simulation = nil
  ore.stages.sheet.tint = params.tint
  ore.autoplace = params.autoplace or resource_autoplace.resource_autoplace_settings{
    name = name,
    order = params.order or "b",
    base_density = params.base_density or 6,
    base_spots_per_km2 = params.spots_per_km2 or 2.5,
    has_starting_area_placement = starting,
    regular_rq_factor_multiplier = 1,
    starting_rq_factor_multiplier = 1,
  }

  local item = table.deepcopy(data.raw.item["iron-ore"])
  item.name = name
  item.icon = nil
  item.icons = {{icon = "__base__/graphics/icons/iron-ore.png", icon_size = 64, tint = params.tint}}
  item.pictures = nil
  item.order = "e[" .. name .. "]"

  data:extend({ore, item, autoplace_control(name, "a-z-" .. name)})
  add_to_planet(planet, name, true)
end

--- A fluid well (tinted crude oil) producing `params.fluid`.
function resources.fluid_well(params)
  local name = params.name
  local planet = params.planet or "nauvis"

  resource_autoplace.initialize_patch_set(name, false)

  local well = table.deepcopy(data.raw.resource["crude-oil"])
  well.name = name
  well.icon = nil
  well.icons = {{icon = "__base__/graphics/icons/crude-oil-resource.png", icon_size = 64, tint = params.tint}}
  well.map_color = params.map_color
  well.factoriopedia_simulation = nil
  well.minable.results = {{type = "fluid", name = params.fluid, amount = 10}}
  require("lib.graphics").tint_sprites(well.stages, params.tint)
  require("lib.graphics").tint_sprites(well.stateless_visualisation, params.tint)
  well.autoplace = resource_autoplace.resource_autoplace_settings{
    name = name,
    order = "c",
    base_density = params.base_density or 6,
    base_spots_per_km2 = params.spots_per_km2 or 1.5,
    random_probability = 1 / 48,
    random_spot_size_minimum = 1,
    random_spot_size_maximum = 1,
    additional_richness = 200000,
    has_starting_area_placement = false,
    regular_rq_factor_multiplier = 1,
  }

  data:extend({well, autoplace_control(name, "a-z-" .. name)})
  add_to_planet(planet, name, true)
end

return resources
