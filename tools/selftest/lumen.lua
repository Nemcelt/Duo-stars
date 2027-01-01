-- Lumen and the refining of its titanium on Nauvis: who keeps the old recipes,
-- and every new recipe made by a real machine (checked at tick 300).

local moon_kit = require("moon_kit")
local make, clear = moon_kit.make, moon_kit.clear

local lumen_test = {}

local LUMEN = "duo-stars-lumen"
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

function lumen_test.setup(report, test)
  local lumen, nauvis = game.planets[LUMEN].surface, game.surfaces.nauvis
  moon_kit.keeps_old_recipes(report, LUMEN, "duo-stars-titanium-sorting")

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
  moon_kit.check_made(report, test.made, "every step of Lumen's light and of the titanium refining is made by its machine")
  report(test.fed.valid and test.fed.products_finished > 0, "red light flows from one Prism to the next through a pipe ("
    .. (test.fed.valid and test.fed.products_finished or 0) .. " turns of the wheel)")
end

return lumen_test
