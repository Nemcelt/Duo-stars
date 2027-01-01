-- What the checks of the reworked moons share (lumen.lua, cendre.lua, ion.lua, muta.lua): who keeps
-- the old recipes, and machines that make each new one.

local legacy = require("__duo-stars__.lib.moon-legacy")

local moon_kit = {}

local RESEARCH = {"discovery", "refining", "power", "processors", "rocket"}

--- True when `name` is a recipe of an old moon.
moon_kit.replaced = legacy.is_replaced

-- How many of the old recipes `key` `force` has, and how many of them exist.
local function old_recipes(force, key)
  local enabled, total = 0, 0
  for _, recipes in pairs({legacy.moons[key].replaced, legacy.moons[key].moved}) do
    for name in pairs(recipes) do
      total = total + 1
      if force.recipes[name].enabled then enabled = enabled + 1 end
    end
  end
  return enabled, total
end

--- Only who already lives on a moon keeps its old recipes `key` (lib/moon-legacy.lua);
--- `new` is a recipe of the new moon, which everyone gets.
function moon_kit.keeps_old_recipes(report, key, new)
  local moon = legacy.moons[key].moon or key
  local settler, newcomer = game.create_force("settler-" .. key), game.create_force("newcomer-" .. key)
  for _, force in pairs({settler, newcomer}) do
    for _, stage in pairs(RESEARCH) do force.technologies[moon .. "-" .. stage].researched = true end
  end
  local before = old_recipes(settler, key)
  local home = game.planets[moon].surface.create_entity{name = "iron-chest", position = {60.5, 60.5}, force = settler}
  remote.call("duo-stars", "moon_decide", key)
  local kept, total = old_recipes(settler, key)
  settler.reset_technology_effects()
  newcomer.reset_technology_effects()
  local after, none = old_recipes(settler, key), old_recipes(newcomer, key)
  report(before == 0 and none == 0 and kept == total and after == total
    and newcomer.recipes[new].enabled and settler.recipes[new].enabled,
    "only those who already live on " .. moon .. " keep the old recipes " .. key .. " (" .. after .. " of " .. total .. ", newcomers " .. none .. ")")
  home.destroy()
  remote.call("duo-stars", "moon_decide", key)
end

-- A machine set to `recipe` with the ingredients of a few crafts. The recipe
-- stays enabled until the checks: a machine whose recipe is locked stops.
function moon_kit.make(surface, machine_name, recipe, position)
  local force = game.forces.player
  force.recipes[recipe].enabled = true
  local machine = surface.create_entity{name = machine_name, position = position, force = force, raise_built = true}
  if not machine then return false end
  machine.set_recipe(recipe)
  for _, ingredient in pairs(prototypes.recipe[recipe].ingredients) do
    if ingredient.type == "fluid" then machine.insert_fluid{name = ingredient.name, amount = ingredient.amount * 2}
    else machine.get_inventory(defines.inventory.crafter_input).insert{name = ingredient.name, count = ingredient.amount * 2} end
  end
  local fuel = machine.get_fuel_inventory()
  if fuel then fuel.insert{name = "coal", count = 20} fuel.insert{name = "nutrients", count = 20} end
  return machine
end

-- Bare ground to build on.
function moon_kit.clear(surface, area, tile)
  surface.request_to_generate_chunks({(area[1][1] + area[2][1]) / 2, (area[1][2] + area[2][2]) / 2}, 3)
  surface.force_generate_chunk_requests()
  for _, entity in pairs(surface.find_entities(area)) do entity.destroy() end
  local tiles = {}
  for x = area[1][1], area[2][1] do
    for y = area[1][2], area[2][2] do tiles[#tiles + 1] = {name = tile, position = {x, y}} end
  end
  surface.set_tiles(tiles)
end

--- The moon has every ground and every thing of its own that its map names, and no rock of the base game.
function moon_kit.scenery(report, moon)
  local surface, missing, foreign = game.planets[moon].surface, {}, {}
  local map = game.planets[moon].prototype.map_gen_settings.autoplace_settings
  for name in pairs(map.tile.settings) do
    if surface.count_tiles_filtered{name = name, limit = 1} == 0 then table.insert(missing, name) end
  end
  for name in pairs(map.entity.settings) do
    if prototypes.entity[name].type == "simple-entity" and surface.count_entities_filtered{name = name, limit = 1} == 0 then table.insert(missing, name) end
  end
  for _, rock in pairs(surface.find_entities_filtered{type = "simple-entity"}) do
    if not string.find(rock.name, "^duo%-stars%-") then foreign[rock.name] = true end
  end
  report(#missing == 0 and not next(foreign), moon .. " has its grounds, its rocks and its scenery, and no rock of the base game "
    .. table.concat(missing, ", ") .. serpent.line(foreign))
end

--- Bare ground with electricity around its middle, for machines within 9 tiles.
function moon_kit.powered(surface, x, y, tile)
  moon_kit.clear(surface, {{x - 20, y - 7}, {x + 20, y + 7}}, tile)
  surface.create_entity{name = "electric-energy-interface", position = {x, y + 5}, force = "player"}
  surface.create_entity{name = "substation", position = {x + 3, y + 5}, force = "player"}
end

--- The moon's `piece` and raw metal leave it, and its planet's pack needs `reagent`, no longer `part`.
function moon_kit.exports(report, piece, raw, pack, reagent, part)
  local lift = prototypes.utility_constants.rocket_lift_weight or 1000000
  report(math.floor(lift / prototypes.item[piece].weight) == 200 and math.floor(lift / prototypes.item[raw].weight) == 1000,
    "a rocket carries 200 " .. piece .. " or 1000 " .. raw)
  local needs = {}
  for _, ingredient in pairs(prototypes.recipe[pack].ingredients) do needs[ingredient.name] = true end
  report(needs[reagent] and not needs[part], pack .. " needs " .. reagent .. ", no longer " .. part)
end

--- Checks that every machine of `made` (recipe -> machine) works, and locks its
--- recipe again. `what` ends the line of the report.
function moon_kit.check_made(report, made, what)
  local idle, count = {}, 0
  for recipe, machine in pairs(made) do
    -- The longest (10 s at speed 2) end right at tick 300.
    if machine and machine.valid and (machine.products_finished > 0 or machine.crafting_progress > 0.5) then count = count + 1
    else table.insert(idle, recipe) end
    game.forces.player.recipes[recipe].enabled = false
  end
  report(#idle == 0, what .. " (" .. count .. ")" .. (#idle > 0 and (", not: " .. table.concat(idle, ", ")) or ""))
end

return moon_kit
