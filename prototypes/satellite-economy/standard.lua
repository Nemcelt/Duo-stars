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
-- building, generator ({name, look = {idle, working}}), rock ({source, name, look = fields of its own,
-- others = {what else may be mined first}}), look, unlocks = {refining, power, processors} (more recipes per stage)
-- A moon with a puzzle of its own on its metal (Cendre) also gives:
--   worked  the metal its processors and cores take (default: metal.plate)
--   raw     the metal it exports, for its rocket and survey (default: metal.plate)
--   names   {processor, core, silo, data}: names of the recipes and of the silo,
--           when the old ones are kept for running saves (lib/moon-legacy.lua)
--   piece   fields of the core when it may leave the moon (weight...)
--   parts   {processor, core} = {metal, ingredients, more}: spelled out when they are not
--           made the common way (metal: drawn in the corner; more: what else they give)
--   empty   the container its fuel comes in (Ion): the fuel does not burn, and
--           processors and cores take a full one instead of the binder, given back empty
--   cooling {cold, warm}: two fluids (Givre); processors and cores take the cold
--           one instead of the binder and give as much of the warm one back
-- and building.fluid_boxes, when its recipes use fluids.

local resources = require("lib.resources")
local graphics = require("lib.graphics")
local moon_looks = require("prototypes.satellite-economy.moon-looks")
local economy = require("lib.satellite-economy")
local look = require("prototypes.satellite-economy.silo-look")
local kit = require("prototypes.satellite-economy.look-kit")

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
  if params.look then kit.dress(copy, params.look) end
  data:extend({copy})
end

-- A recipe of `spec`'s moon for `params.makes`. Of another name than its product,
-- it is told apart by the metal in the corner (`metal`). `more`: what else it gives.
local function making(spec, params, cooling)
  params.id = spec.id
  if params.name ~= params.makes then
    params.results = {{params.makes, 1}}
    for _, result in ipairs(params.more or {}) do table.insert(params.results, result) end
    if params.cold then
      table.insert(params.ingredients, {cooling.cold, params.cold, type = "fluid"})
      table.insert(params.results, {cooling.warm, params.cold, type = "fluid", returned = true})
    end
    params.main_product = params.makes
    params.icons = {graphics.icon(params.makes)[1],
      {icon = graphics.path("icons/" .. params.metal .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}}
    params.subgroup = params.subgroup or spec.satellite .. "-products"
  end
  return economy.recipe(params).name
end

--- The processor and the core, made of `worked`. Returns {processor, core}: names of the recipes.
--- names: theirs, when they are not named after what they make; empty, cooling: see above.
function standard.parts(spec, worked, names, empty, cooling)
  local binder = spec.binder and spec.binder.name or spec.exotic.name
  names = names or {}
  -- What holds the part together: the binder, a full container, or the cold alone.
  local function held(amount, ...)
    local ingredients = {...}
    if not cooling then table.insert(ingredients, empty and {spec.fuel, 1} or {binder, amount}) end
    return ingredients
  end
  local function back() return empty and {{empty, 1, kept = 1}} end
  return {
    processor = making(spec, {name = names.processor or spec.processor, makes = spec.processor, metal = worked, order = "e",
      more = back(), cold = cooling and 20, category = spec.category, time = 6,
      ingredients = held(2, {"electronic-circuit", 2}, {worked, 1})}, cooling),
    core = making(spec, {name = names.core or spec.core, makes = spec.core, metal = worked, order = "f",
      more = back(), cold = cooling and 40, category = spec.category, time = 10,
      ingredients = held(3, {spec.processor, 2}, {worked, 2})}, cooling),
  }
end

-- The processor and the core of a moon that spells them out (spec.parts), same names returned.
local function own_parts(spec)
  local made = {}
  for key, order in pairs({processor = "e", core = "f"}) do
    local part = spec.parts[key]
    made[key] = making(spec, {name = spec.names[key], makes = spec[key], metal = part.metal, order = order, more = part.more,
      category = spec.category, time = key == "core" and 10 or 6, ingredients = part.ingredients})
  end
  return made
end

--- The silo, its rocket parts and the survey pack, made of the `raw` metal the moon exports.
--- Returns {silo, part, data}: names of the recipes.
function standard.rocket(spec, raw, names)
  local sat, id = spec.satellite, spec.id
  names = names or {}
  local out = {}
  out.silo, out.part = economy.silo{
    name = names.silo,
    icon = sat .. "-silo",
    satellite = sat,
    id = id,
    parts = 10,
    part_recipe = {time = 3, ingredients = {{spec.core, 1}, {raw, 2}, {spec.fuel, 1}}},
    look = look.tinted(spec.look),
  }
  making(spec, {name = out.silo, makes = out.silo, time = 20,
    ingredients = {{"steel-plate", 100}, {raw, 100}, {"stone-brick", 150}, {spec.core, 30}, {"electronic-circuit", 50}}})
  -- The survey pack is made with the satellite's own processors.
  out.data = sat .. "-data"
  local survey = {{raw, 2}, {spec.processor, 1}}
  if names.data then
    out.data = making(spec, {name = names.data, makes = sat .. "-data", metal = raw, time = 10, allow_productivity = false,
      ingredients = survey, subgroup = "science-pack", order = "z[duo-stars]-" .. id})
  else
    local ingredients = {}
    for _, entry in pairs(survey) do table.insert(ingredients, {type = "item", name = entry[1], amount = entry[2]}) end
    data.raw.recipe[out.data].ingredients = ingredients
  end
  return out
end

--- Both at once, all in the finished metal: what the moons made before their puzzle.
--- Returns {processor, core, silo, part, data}.
function standard.metal_recipes(spec, worked, raw)
  local out = standard.parts(spec, worked)
  for key, name in pairs(standard.rocket(spec, raw)) do out[key] = name end
  return out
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

  local exotic = spec.exotic.name
  local binder = spec.binder and spec.binder.name or exotic
  if spec.binder then economy.item(binder, sat, products, "b", spec.binder.extra) end
  economy.item(spec.processor, sat, products, "e")
  if spec.piece then
    data:extend({{type = "item", name = spec.core, icons = graphics.icon(spec.core), subgroup = products, order = "f",
      stack_size = 50, weight = spec.piece.weight}})
  else
    economy.item(spec.core, sat, products, "f", {stack_size = 50})
  end
  -- A fuel that comes in a container would burn with it: it only flies rockets.
  economy.item(spec.fuel, sat, products, "d", spec.empty and {stack_size = 50} or {fuel_categories = {"chemical"}, fuel_value = "20MJ",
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
    graphics_set = moon_looks.graphics_set(spec.building.name, spec.light),
    fluid_boxes = spec.building.fluid_boxes,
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
    look = spec.generator.look,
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
  local raw = spec.raw or spec.metal.plate
  local made = spec.parts and own_parts(spec) or standard.parts(spec, spec.worked or spec.metal.plate, spec.names, spec.empty, spec.cooling)
  for key, name in pairs(standard.rocket(spec, raw, spec.names)) do made[key] = name end
  local fuel = recipe{name = spec.fuel, category = spec.category, time = 4,
    ingredients = binder == exotic and {{exotic, 4}} or {{exotic, 3}, {binder, 1}}}
  -- With a container, this recipe is the one of the old moon (lib/moon-legacy.lua).
  local processors = spec.empty and {made.processor} or {made.processor, fuel}
  local rocket = {made.core, made.silo, made.part}
  for _, name in pairs(spec.unlocks and spec.unlocks.refining or {}) do table.insert(refining, name) end
  for _, name in pairs(spec.unlocks and spec.unlocks.power or {}) do table.insert(power, name) end
  for _, name in pairs(spec.unlocks and spec.unlocks.processors or {}) do table.insert(processors, name) end

  -- Known on landing: iron from the mixed ore. The rest comes as the players
  -- go: mining a rock, crafting the building, building the generator,
  -- crafting 10 processors.
  economy.unlock(sat, {smelting})
  economy.stages(sat, {
    {key = "refining", trigger = {type = "mine-entity", entities = {spec.rock.name, table.unpack(spec.rock.others or {})}}, recipes = refining},
    {key = "power", trigger = {type = "craft-item", item = spec.building.name}, recipes = power},
    {key = "processors", trigger = {type = "build-entity", entity = spec.generator.name}, recipes = processors},
    {key = "rocket", trigger = {type = "craft-item", item = spec.processor, count = 10}, recipes = rocket},
  }, made.data)
end

return standard
