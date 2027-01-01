-- Data-stage helpers for the satellites' own economy: each satellite can be
-- reached with an empty inventory and left again with what is found there.
--   * exclusive items: made on one satellite, too heavy for any rocket, and
--     taken from a player who leaves (scripts/satellites.lua);
--   * local recipes and buildings: only usable on their satellite;
--   * a burner generator for electricity without water;
--   * a satellite silo: built on site, a short rocket of local parts, with
--     its own launch look.

local graphics = require("lib.graphics")
local legacy = require("lib.moon-legacy")
local satellite = require("lib.satellite")
local balance = require("prototypes.tiers.config").satellite_machine

local economy = {}

-- Heavier than any rocket can lift (default_rocket_lift_weight is 1000 kg).
local EXCLUSIVE_WEIGHT = 1000000 * 1000

local exclusives = {} -- item name -> satellite (space location) name

--- Marks an item prototype as exclusive to `satellite_name`.
function economy.exclusive(item, satellite_name)
  item.weight = EXCLUSIVE_WEIGHT
  item.send_to_orbit_mode = "not-sendable"
  item.custom_tooltip_fields = item.custom_tooltip_fields or {}
  table.insert(item.custom_tooltip_fields, {
    name = {"duo-stars.exclusive"},
    value = {"duo-stars.exclusive-value", {"space-location-name." .. satellite_name}},
    order = 0,
  })
  exclusives[item.name] = satellite_name
end

--- An item with an icon from graphics/icons, exclusive to `satellite_name`.
--- extra: any other item fields (fuel_value, stack_size...).
function economy.item(name, satellite_name, subgroup, order, extra)
  local item = {
    type = "item",
    name = name,
    icons = graphics.icon(name),
    subgroup = subgroup,
    order = order,
    stack_size = 100,
  }
  for key, value in pairs(extra or {}) do item[key] = value end
  economy.exclusive(item, satellite_name)
  data:extend({item})
  return item
end

local function stacks(list, kind)
  local out = {}
  for _, entry in pairs(list) do
    local stack = {type = entry.type or kind or "item", name = entry[1], amount = entry[2]}
    if entry.probability then stack.probability = entry.probability end
    if entry.kept then
      -- Only given back (an empty cell, a culture): neither made nor used.
      stack.ignored_by_stats = entry.kept
      stack.ignored_by_productivity = entry.kept
    end
    -- Comes back changed (cold methane as vapour): productivity never makes more of it.
    if entry.returned then stack.ignored_by_productivity = entry[2] end
    table.insert(out, stack)
  end
  return out
end

--- A recipe only craftable on the satellite `id`.
--- params: name, id, category, time, ingredients = {{name, amount}}, results
---   = {{name, amount[, probability = p][, kept = n][, returned = true]}} (default: one `name`; kept:
---   how many of them are only given back, on both sides; returned: a fluid that comes back changed), main_product,
---   icons, subgroup, order, hidden_from_hand (true: not in the hand), tint
---   (crafting_machine_tint: the lights of the machine for this recipe)
function economy.recipe(params)
  local results = params.results or {{params.name, params.amount or 1}}
  local used = stacks(params.ingredients)
  for _, ingredient in pairs(used) do ingredient.ignored_by_productivity = nil end -- a field of results
  local recipe = {
    type = "recipe",
    name = params.name,
    categories = params.category and {params.category} or nil,
    energy_required = params.time or 1,
    enabled = false,
    allow_productivity = params.allow_productivity ~= false,
    surface_conditions = satellite.on_site(params.id),
    ingredients = used,
    results = stacks(results),
    main_product = params.main_product,
    icons = params.icons,
    subgroup = params.subgroup,
    order = params.order,
    hide_from_player_crafting = params.hidden_from_hand,
    crafting_machine_tint = params.tint,
    -- The game recycles an item by the last of its recipes: a common one
    -- (circuits) gave frozen methane anywhere.
    auto_recycle = results[1][1] == params.name,
  }
  data:extend({recipe})
  return recipe
end

--- The icon of a recipe: what it makes, and in the corner what it is made from.
function economy.from(main, corner)
  return {graphics.icon(main)[1], {icon = graphics.path("icons/" .. corner .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}}
end

--- A fluid of a moon, which never leaves it: no barrel. more: any other field.
function economy.fluid(name, order, color, temperature, more)
  local fluid = {
    type = "fluid", name = name, icons = graphics.icon(name), subgroup = "fluid", order = "z[duo-stars]-z[" .. order .. "]",
    default_temperature = temperature, auto_barrel = false, base_color = color, flow_color = color,
  }
  for key, value in pairs(more or {}) do fluid[key] = value end
  data:extend({fluid})
end

--- The two fluid boxes of a 3x3 building of a moon: in at the back, out at the front.
function economy.ports()
  local function port(kind, direction, y)
    return {
      production_type = kind, volume = 400, pipe_covers = pipecoverspictures(),
      pipe_connections = {{flow_direction = kind, direction = defines.direction[direction], position = {0, y}}},
    }
  end
  return {port("input", "north", -1), port("output", "south", 1)}
end

--- Adds recipe unlocks to the satellite's discovery: known on landing.
function economy.unlock(satellite_name, recipes)
  local technology = data.raw.technology[satellite_name .. "-discovery"]
  for _, recipe in pairs(recipes) do
    table.insert(technology.effects, {type = "unlock-recipe", recipe = recipe})
  end
end

--- The rest of the satellite's recipes, in stages unlocked by what the
--- players do there (trigger technologies, like Vulcanus' tungsten): each
--- stage needs the one before, the first one the discovery. The survey pack
--- moves from the discovery to the last stage, which the survey then needs.
--- stages: {{key, trigger, recipes}}; research picture technology/<name>.png.
--- pack_recipe: the recipe of the survey pack (default: named after it).
function economy.stages(satellite_name, stages, pack_recipe)
  local pack = satellite_name .. "-data"
  local discovery = data.raw.technology[satellite_name .. "-discovery"]
  for i = #discovery.effects, 1, -1 do
    if discovery.effects[i].recipe == pack then table.remove(discovery.effects, i) end
  end
  table.insert(stages[#stages].recipes, pack_recipe or pack)

  local previous = discovery.name
  for _, stage in pairs(stages) do
    local name = satellite_name .. "-" .. stage.key
    local effects = {}
    for _, recipe in pairs(stage.recipes) do table.insert(effects, {type = "unlock-recipe", recipe = recipe}) end
    data:extend({{
      type = "technology",
      name = name,
      icons = {{icon = graphics.path("technology/" .. name .. ".png"), icon_size = 256}},
      prerequisites = {previous},
      effects = effects,
      research_trigger = stage.trigger,
    }})
    previous = name
  end
  table.insert(data.raw.technology[satellite_name .. "-survey"].prerequisites, previous)
end

-- Sprite layers of a building rendered by tools/models: colour, shadow, and a
-- glow drawn only while working.
local function building_sprites(key, frame, shift)
  local function sprite(file, extra)
    local layer = {
      filename = graphics.path("entity/" .. key .. "/" .. file .. ".png"),
      width = frame[1], height = frame[2], scale = 0.5, shift = shift,
    }
    for k, v in pairs(extra or {}) do layer[k] = v end
    return layer
  end
  return {
    base = {layers = {sprite(key), sprite(key .. "-shadow", {draw_as_shadow = true})}},
    glow = sprite(key .. "-glow", {draw_as_glow = true, blend_mode = "additive"}),
  }
end
economy.building_sprites = building_sprites

--- A crafting building only placeable on its satellite.
--- Speed and power: config.satellite_machine (prototypes/tiers/config.lua).
--- params: name, satellite, id, size (tiles), categories, energy_source,
---   graphics_set, icons (default: the picture of that name), health, modules,
---   fluid_boxes (shown only for the recipes that use them), wired (true: takes circuit wires)
function economy.building(params)
  local machine = table.deepcopy(data.raw["assembling-machine"]["assembling-machine-2"])
  local half = params.size / 2
  machine.name = params.name
  machine.icon = nil
  machine.icons = params.icons or graphics.icon(params.name)
  machine.minable = {mining_time = 0.3, result = params.name}
  machine.placeable_by = nil
  machine.fast_replaceable_group = nil
  machine.next_upgrade = nil
  machine.collision_box = {{-half + 0.3, -half + 0.3}, {half - 0.3, half - 0.3}}
  machine.selection_box = {{-half, -half}, {half, half}}
  machine.max_health = params.health or 350
  machine.heating_energy = nil -- never freezes, even on Givre
  machine.crafting_categories = params.categories
  machine.crafting_speed = balance.speed
  machine.energy_source = params.energy_source
  machine.energy_usage = balance.power
  machine.module_slots = params.modules or 2
  machine.allowed_effects = {"consumption", "speed", "productivity", "pollution", "quality"}
  machine.fluid_boxes = params.fluid_boxes
  machine.fluid_boxes_off_when_no_fluid_recipe = params.fluid_boxes and true or nil
  if not params.wired then
    machine.circuit_connector = nil
    machine.circuit_wire_max_distance = nil
  end
  machine.surface_conditions = satellite.on_site(params.id)
  machine.corpse = "medium-remnants"
  machine.graphics_set = params.graphics_set
  machine.graphics_set_flipped = nil
  data:extend({machine})
  economy.item(params.name, params.satellite, params.satellite .. "-buildings", params.order or "a", {
    place_result = params.name, stack_size = 20, icons = machine.icons,
  })
  return machine
end

--- A burner generator: electricity from local fuel, no water needed.
--- params: name, satellite, id, power, frame, shift, light, fuel_categories,
---   icons and look = {idle, working} (a look of its own, instead of frame and shift)
function economy.generator(params)
  local idle, working
  if params.look then
    idle, working = params.look.idle, params.look.working
  else
    local key = string.gsub(params.name, "^duo%-stars%-", "")
    local sprites = building_sprites(key, params.frame, params.shift)
    idle = sprites.base
    working = {layers = {sprites.base.layers[1], sprites.base.layers[2], table.deepcopy(sprites.glow)}}
  end
  local icons = params.icons or graphics.icon(params.name)
  local half = (params.size or 2) / 2
  data:extend({{
    type = "burner-generator",
    name = params.name,
    icons = icons,
    flags = {"placeable-neutral", "player-creation"},
    max_health = 300,
    corpse = "medium-remnants",
    dying_explosion = "medium-explosion",
    minable = {mining_time = 0.3, result = params.name},
    collision_box = {{-half + 0.3, -half + 0.3}, {half - 0.3, half - 0.3}},
    selection_box = {{-half, -half}, {half, half}},
    surface_conditions = satellite.on_site(params.id),
    max_power_output = params.power,
    idle_animation = {north = idle, east = idle, south = idle, west = idle},
    animation = {north = working, east = working, south = working, west = working},
    always_draw_idle_animation = false,
    perceived_performance = {minimum = 0.25, performance_to_activity_rate = 2.0},
    burner = {
      type = "burner",
      fuel_categories = params.fuel_categories or {"chemical"},
      effectivity = 0.9,
      fuel_inventory_size = 2,
      emissions_per_minute = {pollution = 2},
      light_flicker = {color = params.light, minimum_intensity = 0.5, maximum_intensity = 0.9},
    },
    energy_source = {type = "electric", usage_priority = "secondary-output"},
    working_sound = table.deepcopy(data.raw["burner-generator"] and data.raw["burner-generator"]["burner-generator"]
      and data.raw["burner-generator"]["burner-generator"].working_sound or data.raw.generator["steam-engine"].working_sound),
  }})
  economy.item(params.name, params.satellite, params.satellite .. "-buildings", params.order or "b", {
    place_result = params.name, stack_size = 20, icons = icons,
  })
end

--- The pipe of glass of a moon, and its way underground: the same as an iron pipe,
--- but what flows in it shows. Common pipes carry it too; these stay on the moon.
--- params: name, satellite, look = {pipe, ground} (look-kit.lua), underground
---   (connection category of its own), range (tiles under the ground, default 50)
function economy.glass_pipe(params)
  for kind, fields in pairs({["pipe"] = params.look.pipe, ["pipe-to-ground"] = params.look.ground}) do
    local single = kind == "pipe"
    local name = params.name .. (single and "" or "-to-ground")
    local pipe = table.deepcopy(data.raw[kind][kind])
    for key, value in pairs(fields) do pipe[key] = value end
    pipe.name = name
    pipe.icon, pipe.icons = nil, graphics.icon(name)
    pipe.minable = {mining_time = 0.1, result = name}
    pipe.placeable_by = nil
    pipe.next_upgrade = nil
    pipe.factoriopedia_simulation = nil
    pipe.surface_conditions = nil
    for _, connection in pairs(pipe.fluid_box.pipe_connections) do
      if connection.connection_type == "underground" then
        connection.max_underground_distance = params.range or 50
        connection.connection_category = {params.underground}
      end
    end
    data:extend({pipe})
    economy.item(name, params.satellite, params.satellite .. "-buildings", single and "c" or "d", {
      place_result = name, stack_size = single and 100 or 50, icons = pipe.icons,
    })
  end
end

--- The satellite's rocket silo: placeable only there, a rocket of
--- `parts` local rocket parts, and its own look (`look` changes the cloned
--- vanilla silo and rocket: see prototypes/satellite-economy/silo-looks.lua).
--- params: satellite, id, parts, part_recipe = {ingredients, time}, look,
---   name (default: <satellite>-silo), icon (default: its name)
function economy.silo(params)
  local name = params.name or params.satellite .. "-silo"
  local icon = params.icon or name
  local rocket_name = name .. "-rocket"
  local part_recipe = name .. "-rocket-part"

  local silo = table.deepcopy(data.raw["rocket-silo"]["rocket-silo"])
  silo.name = name
  silo.icon = nil
  silo.icons = graphics.icon(icon)
  silo.minable = {mining_time = 1, result = name}
  silo.placeable_by = nil
  silo.fast_replaceable_group = nil
  silo.next_upgrade = nil
  silo.fixed_recipe = part_recipe
  silo.rocket_entity = rocket_name
  silo.rocket_parts_required = params.parts
  silo.surface_conditions = satellite.on_site(params.id)
  silo.module_slots = 2
  silo.max_health = 3000

  local rocket = table.deepcopy(data.raw["rocket-silo-rocket"]["rocket-silo-rocket"])
  rocket.name = rocket_name

  if params.look then params.look(silo, rocket) end

  data:extend({silo, rocket})
  economy.item(name, params.satellite, params.satellite .. "-buildings", "z", {
    place_result = name, stack_size = 1, icons = graphics.icon(icon),
  })
  economy.recipe{
    name = part_recipe,
    id = params.id,
    category = "rocket-building",
    time = params.part_recipe.time or 3,
    ingredients = params.part_recipe.ingredients,
    results = {{"rocket-part", 1}},
    -- A rocket part with the core it takes in the corner: with the silo's icon, it looked like the silo.
    icons = {
      {icon = graphics.path("icons/families/item-rocket-part-1.png"), icon_size = 64},
      {icon = graphics.path("icons/" .. params.part_recipe.ingredients[1][1] .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}},
    },
    hidden_from_hand = true,
    allow_productivity = true,
  }
  return name, part_recipe
end

--- Takes the old recipes `key` (lib/moon-legacy.lua: a moon, or a moon and its
--- generation) out of the discovery and of the Factoriopedia, with the old silo. They
--- still exist, for the players who already lived there. old: {silo, processor, core}, all
--- optional, names of recipes; the last two no longer come apart into refined metal.
function economy.retire(key, old)
  local replaced, moon = legacy.moons[key].replaced, legacy.moons[key].moon or key
  local discovery = data.raw.technology[moon .. "-discovery"]
  for index = #discovery.effects, 1, -1 do
    local effect = discovery.effects[index]
    if effect.type == "unlock-recipe" and replaced[effect.recipe] then table.remove(discovery.effects, index) end
  end
  for name in pairs(replaced) do data.raw.recipe[name].hidden_in_factoriopedia = true end
  for _, name in pairs({old.processor, old.core}) do data.raw.recipe[name].auto_recycle = false end
  if old.silo then
    data.raw.item[old.silo].hidden_in_factoriopedia = true
    data.raw["rocket-silo"][old.silo].hidden_in_factoriopedia = true
  end
end

--- Saves the list of exclusive items for the control stage.
function economy.finish()
  data:extend({{type = "mod-data", name = "duo-stars-exclusive-items", data = exclusives}})
end

return economy
