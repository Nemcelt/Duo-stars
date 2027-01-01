-- Lumen and the refining of its titanium on Nauvis: who keeps the old recipes,
-- and every new recipe made by a real machine (checked at tick 300).

local legacy = require("__duo-stars__.lib.lumen-legacy")

local lumen_test = {}

local LUMEN = "duo-stars-lumen"
local RESEARCH = {"discovery", "refining", "power", "processors", "rocket"}
local PRISM = {
  "duo-stars-light-flux", "duo-stars-light-refraction", "duo-stars-light-green-from-red", "duo-stars-light-blue-from-green",
  "duo-stars-light-red-from-blue", "duo-stars-light-recombination", "duo-stars-red-regolith-refining",
  "duo-stars-titanium-sorting", "duo-stars-green-electronic-circuit", "duo-stars-blue-photonic-processor",
  "duo-stars-white-photonic-matrix", "duo-stars-white-photonic-fuel",
}
local REFINING = {
  ["duo-stars-titanium-chloride"] = "chemical-plant", ["duo-stars-titanium-sponge"] = "chemical-plant",
  ["duo-stars-titanium-remelting"] = "duo-stars-arc-furnace",
}

--- True when `name` is a recipe of the old Lumen.
function lumen_test.replaced(name) return legacy.replaced[name] ~= nil end

-- How many of the old recipes `force` has, and how many of them exist.
local function old_recipes(force)
  local enabled, total = 0, 0
  for _, recipes in pairs({legacy.replaced, legacy.moved}) do
    for name in pairs(recipes) do
      total = total + 1
      if force.recipes[name].enabled then enabled = enabled + 1 end
    end
  end
  return enabled, total
end

local function keeps_old_recipes(report, lumen)
  local settler, newcomer = game.create_force("selftest-settler"), game.create_force("selftest-newcomer")
  for _, force in pairs({settler, newcomer}) do
    for _, key in pairs(RESEARCH) do force.technologies[LUMEN .. "-" .. key].researched = true end
  end
  local before = old_recipes(settler)
  local home = lumen.create_entity{name = "iron-chest", position = {60.5, 60.5}, force = settler}
  remote.call("duo-stars", "lumen_decide")
  local kept, total = old_recipes(settler)
  settler.reset_technology_effects()
  newcomer.reset_technology_effects()
  local after, none = old_recipes(settler), old_recipes(newcomer)
  local new = newcomer.recipes["duo-stars-titanium-sorting"].enabled and settler.recipes["duo-stars-titanium-sorting"].enabled
  report(before == 0 and none == 0 and kept == total and after == total and new,
    "only those who already live on Lumen keep its old recipes (" .. after .. " of " .. total .. ", newcomers " .. none .. ")")
  home.destroy()
  remote.call("duo-stars", "lumen_decide")
end

-- A machine set to `recipe` with the ingredients of a few crafts. The recipe
-- stays enabled until the checks: a machine whose recipe is locked stops.
local function make(surface, machine_name, recipe, position)
  local force = game.forces.player
  force.recipes[recipe].enabled = true
  local machine = surface.create_entity{name = machine_name, position = position, force = force, raise_built = true}
  if not machine then return nil end
  machine.set_recipe(recipe)
  for _, ingredient in pairs(prototypes.recipe[recipe].ingredients) do
    if ingredient.type == "fluid" then machine.insert_fluid{name = ingredient.name, amount = ingredient.amount * 2}
    else machine.get_inventory(defines.inventory.crafter_input).insert{name = ingredient.name, count = ingredient.amount * 2} end
  end
  local fuel = machine.get_fuel_inventory()
  if fuel then fuel.insert{name = "coal", count = 20} end
  return machine
end

-- Bare ground to build on.
local function clear(surface, area, tile)
  surface.request_to_generate_chunks({(area[1][1] + area[2][1]) / 2, (area[1][2] + area[2][2]) / 2}, 3)
  surface.force_generate_chunk_requests()
  for _, entity in pairs(surface.find_entities(area)) do entity.destroy() end
  local tiles = {}
  for x = area[1][1], area[2][1] do
    for y = area[1][2], area[2][2] do tiles[#tiles + 1] = {name = tile, position = {x, y}} end
  end
  surface.set_tiles(tiles)
end

function lumen_test.setup(report, test)
  local lumen, nauvis = game.planets[LUMEN].surface, game.surfaces.nauvis
  keeps_old_recipes(report, lumen)

  local wheel = true
  for _, name in pairs(PRISM) do
    if string.find(name, "%-from%-") and prototypes.recipe[name].allowed_effects.productivity then wheel = false end
  end
  report(wheel, "the colour wheel takes no productivity")

  clear(lumen, {{80, 80}, {130, 100}}, LUMEN .. "-dust-flat")
  test.made = {}
  for index, recipe in ipairs(PRISM) do
    test.made[recipe] = make(lumen, "duo-stars-prism", recipe, {79.5 + 4 * index, 83.5})
  end
  -- Two Prisms and a pipe: the red light of the first feeds the second.
  make(lumen, "duo-stars-prism", "duo-stars-light-refraction", {84.5, 90.5})
  lumen.create_entity{name = "pipe", position = {83.5, 92.5}, force = "player"}
  test.fed = lumen.create_entity{name = "duo-stars-prism", position = {84.5, 94.5}, force = "player"}
  test.fed.set_recipe("duo-stars-light-green-from-red")
  test.fed.get_fuel_inventory().insert{name = "coal", count = 5}
  report(test.fed.get_wire_connector(defines.wire_connector_id.circuit_red, true) ~= nil, "a circuit wire can drive a Prism")

  clear(nauvis, {{-480, -480}, {-450, -460}}, "concrete")
  nauvis.create_entity{name = "electric-energy-interface", position = {-460, -474}, force = "player"}
  nauvis.create_entity{name = "substation", position = {-463, -474}, force = "player"}
  local x = -472
  for recipe, machine in pairs(REFINING) do
    test.made[recipe] = make(nauvis, machine, recipe, {x + 0.5, -470.5})
    x = x + 5
  end
end

function lumen_test.runtime(report, test)
  local idle, made = {}, 0
  for _, list in pairs({PRISM, {"duo-stars-titanium-chloride", "duo-stars-titanium-sponge", "duo-stars-titanium-remelting"}}) do
    for _, recipe in pairs(list) do
      local machine = test.made[recipe]
      -- The longest (the matrix) ends right at tick 300.
      if machine and machine.valid and (machine.products_finished > 0 or machine.crafting_progress > 0.5) then made = made + 1
      else table.insert(idle, recipe) end
      game.forces.player.recipes[recipe].enabled = false
    end
  end
  report(#idle == 0, "every step of Lumen's light and of the titanium refining is made by its machine (" .. made .. ")"
    .. (#idle > 0 and (", not: " .. table.concat(idle, ", ")) or ""))
  report(test.fed.valid and test.fed.products_finished > 0, "red light flows from one Prism to the next through a pipe ("
    .. (test.fed.valid and test.fed.products_finished or 0) .. " turns of the wheel)")
end

return lumen_test
