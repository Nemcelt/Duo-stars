-- The economy shared by Cendre, Ion, Muta and Givre (Lumen has its own,
-- prototypes/satellite-economy/lumen.lua, built the same way by hand):
--   * a mixed ore, smelted into iron and refined in the satellite's building
--     into iron, copper and stone;
--   * an exotic resource, the satellite's fuel and "binder": what replaces
--     tin, silicon and plastic in the local circuits;
--   * a processor (advanced circuit tier) and a core (processing unit tier)
--     made from local circuits and the satellite metal;
--   * a rocket fuel, a building and a generator, crafted by hand on landing;
--   * the satellite silo, whose 10 rocket parts are made of core, metal and fuel.
--
-- spec: satellite, id, light, category, mixed, exotic, binder (optional item
-- made from the exotic), metal = {ore, plate}, processor, core, fuel,
-- building, generator, rock, look, unlocks = {refining, power} (more recipes per stage)

local resources = require("lib.resources")
local graphics = require("lib.graphics")
local economy = require("lib.satellite-economy")
local look = require("prototypes.satellite-economy.silo-look")

local standard = {}

local function ore(spec, params)
  resources.ore{
    name = params.name,
    planet = spec.satellite,
    glow = params.glow,
    tint = params.tint,
    map_color = params.map_color,
    starting = true,
    base_density = params.density or 8,
    spots_per_km2 = params.spots or 6,
  }
  local item = data.raw.item[params.name]
  economy.exclusive(item, spec.satellite)
  if params.fuel then
    item.fuel_categories = {"chemical"}
    item.fuel_value = params.fuel
  end
end

--- A copy of a planet rock, scattered evenly, mined for stone and the exotic.
local function rock(spec)
  local params = spec.rock
  local copy = table.deepcopy(data.raw["simple-entity"][params.source])
  copy.name = params.name
  copy.minable = {
    mining_particle = "stone-particle",
    mining_time = 1.5,
    results = {
      {type = "item", name = "stone", amount_min = 6, amount_max = 12},
      {type = "item", name = spec.exotic.name, amount_min = 4, amount_max = 8},
    },
  }
  copy.autoplace = {probability_expression = params.probability or "0.002", order = "a[duo-stars]-a"}
  -- Stands on dry land: the stromatolite copied for Muta only grows in water.
  copy.collision_mask = nil
  copy.created_effect = nil
  copy.factoriopedia_simulation = nil
  if params.tint then graphics.tint_sprites(copy.pictures, params.tint) end
  data:extend({copy})
end

function standard.create(spec)
  local sat, id = spec.satellite, spec.id
  local products, buildings = sat .. "-products", sat .. "-buildings"
  data:extend({
    {type = "recipe-category", name = spec.category},
    {type = "item-subgroup", name = products, group = "duo-stars-satellites", order = spec.order .. "1"},
    {type = "item-subgroup", name = buildings, group = "duo-stars-satellites", order = spec.order .. "2"},
  })

  ore(spec, spec.mixed)
  ore(spec, spec.exotic)
  economy.exclusive(data.raw.item[spec.metal.ore], sat)
  if spec.rock then rock(spec) end

  local exotic, plate = spec.exotic.name, spec.metal.plate
  local binder = spec.binder and spec.binder.name or exotic
  if spec.binder then economy.item(binder, sat, products, "b", spec.binder.extra) end
  economy.item(spec.processor, sat, products, "e")
  economy.item(spec.core, sat, products, "f", {stack_size = 50})
  economy.item(spec.fuel, sat, products, "d", {fuel_categories = {"chemical"}, fuel_value = "20MJ",
    fuel_acceleration_multiplier = 1.6, fuel_top_speed_multiplier = 1.1, stack_size = 50})

  economy.building{
    name = spec.building.name,
    satellite = sat,
    id = id,
    size = 3,
    categories = {spec.category},
    energy_source = {
      type = "burner",
      fuel_categories = {"chemical"},
      effectivity = 1,
      fuel_inventory_size = 1,
      emissions_per_minute = {pollution = 2},
      light_flicker = {color = spec.light, minimum_intensity = 0.4, maximum_intensity = 0.8},
    },
    frame = {352, 416},
    shift = {0.5, -1.25},
    light = spec.light,
    order = "a",
  }
  economy.generator{
    name = spec.generator.name,
    satellite = sat,
    id = id,
    size = 2,
    power = "1MW",
    frame = {224, 320},
    shift = {0.4, -1.0},
    light = spec.light,
    order = "b",
  }

  local function recipe(params)
    params.id = id
    return economy.recipe(params).name
  end
  local smelting = recipe{name = spec.mixed.name .. "-smelting", category = "smelting", time = 3.2,
    ingredients = {{spec.mixed.name, 1}}, results = {{"iron-plate", 1}},
    icons = graphics.icon(spec.mixed.name), subgroup = products, order = "a"}
  local refining = {
    recipe{name = spec.building.name, time = 5,
      ingredients = {{"iron-plate", 15}, {"iron-gear-wheel", 5}, {"stone-brick", 10}, {exotic, 10}}},
    recipe{name = spec.mixed.name .. "-refining", category = spec.category, time = 4,
      ingredients = {{spec.mixed.name, 6}, {binder, 1}},
      results = {{"iron-plate", 3}, {"copper-plate", 2}, {"stone", 1}},
      icons = {{icon = graphics.path("icons/" .. spec.mixed.name .. ".png"), icon_size = 64},
        {icon = graphics.path("icons/" .. binder .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
      subgroup = products, order = "b"},
  }
  if spec.binder then
    table.insert(refining, recipe{name = binder, category = spec.category, time = 2,
      ingredients = {{exotic, 1}}, amount = 2})
  end
  local power = {
    recipe{name = spec.generator.name, time = 5,
      ingredients = {{"iron-plate", 10}, {"iron-gear-wheel", 4}, {"stone-brick", 10}, {exotic, 8}}},
    recipe{name = sat .. "-electronic-circuit", category = spec.category, time = 2,
      ingredients = {{"iron-plate", 1}, {"copper-cable", 3}, {binder, 1}},
      results = {{"electronic-circuit", 2}},
      icons = {{icon = "__base__/graphics/icons/electronic-circuit.png", icon_size = 64},
        {icon = graphics.path("icons/" .. binder .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
      subgroup = products, order = "b2"},
  }
  local processors = {
    recipe{name = spec.processor, category = spec.category, time = 6,
      ingredients = {{"electronic-circuit", 2}, {plate, 1}, {binder, 2}}},
    recipe{name = spec.fuel, category = spec.category, time = 4,
      ingredients = binder == exotic and {{exotic, 4}} or {{exotic, 3}, {binder, 1}}},
  }
  local silo, part = economy.silo{
    satellite = sat,
    id = id,
    parts = 10,
    part_recipe = {time = 3, ingredients = {{spec.core, 1}, {plate, 2}, {spec.fuel, 1}}},
    look = look.tinted(spec.look),
  }
  local rocket = {
    recipe{name = spec.core, category = spec.category, time = 10,
      ingredients = {{spec.processor, 2}, {plate, 2}, {binder, 3}}},
    recipe{name = silo, time = 20,
      ingredients = {{"steel-plate", 100}, {plate, 100}, {"stone-brick", 150}, {spec.core, 30}, {"electronic-circuit", 50}}},
    part,
  }
  for _, name in pairs(spec.unlocks and spec.unlocks.refining or {}) do table.insert(refining, name) end
  for _, name in pairs(spec.unlocks and spec.unlocks.power or {}) do table.insert(power, name) end

  -- Known on landing: iron from the mixed ore. The rest comes as the players
  -- go: mining a rock, crafting the building, building the generator,
  -- crafting 10 processors.
  economy.unlock(sat, {smelting})
  economy.stages(sat, {
    {key = "refining", trigger = {type = "mine-entity", entities = {spec.rock.name}}, recipes = refining},
    {key = "power", trigger = {type = "craft-item", item = spec.building.name}, recipes = power},
    {key = "processors", trigger = {type = "build-entity", entity = spec.generator.name}, recipes = processors},
    {key = "rocket", trigger = {type = "craft-item", item = spec.processor, count = 10}, recipes = rocket},
  })

  -- The survey pack is made with the satellite's own processors.
  data.raw.recipe[sat .. "-data"].ingredients = {
    {type = "item", name = plate, amount = 2},
    {type = "item", name = spec.processor, amount = 1},
  }
end

return standard
