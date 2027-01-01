-- Muta, the enzyme of Gleba and the refining of mutanium on Nauvis: who keeps
-- the old recipes, every new recipe made by a real machine, and a culture that
-- grows from one piece (checked at tick 300).

local moon_kit = require("moon_kit")
local make = moon_kit.make

local muta_test = {}

local MUTA, LIVING = "duo-stars-muta", "duo-stars-living-mutanium"
local VAT = {"duo-stars-mutanium-seeding", "duo-stars-mutanium-culture", "duo-stars-living-mutant-neuron", "duo-stars-living-mutant-cortex"}
local REFINING = {["duo-stars-mutanium-paste"] = "chemical-plant", ["duo-stars-mutanium-annealing"] = "duo-stars-alloy-furnace"}

function muta_test.setup(report, test)
  local muta, nauvis = game.planets[MUTA].surface, game.surfaces.nauvis
  moon_kit.keeps_old_recipes(report, MUTA, "duo-stars-mutanium-culture")
  moon_kit.exports(report, "duo-stars-mutant-cortex", LIVING, "agricultural-science-pack",
    "duo-stars-mutant-enzyme", "duo-stars-mutanium-rod")
  local grown = prototypes.recipe["duo-stars-mutanium-culture"].products[1]
  report(grown.amount == 3 and grown.ignored_by_productivity == 1, "productivity never counts the mutanium put back into the vat")

  moon_kit.clear(muta, {{80, 80}, {110, 100}}, "midland-yellow-crust")
  test.mutanium = {}
  for index, recipe in ipairs(VAT) do
    test.mutanium[recipe] = make(muta, "duo-stars-mutation-vat", recipe, {79.5 + 4 * index, 83.5})
  end
  local gleba = game.planets.gleba.surface or game.planets.gleba.create_surface()
  moon_kit.powered(gleba, 95, 90, "midland-yellow-crust")
  test.mutanium["duo-stars-mutant-enzyme"] = make(gleba, "biochamber", "duo-stars-mutant-enzyme", {95.5, 89.5})
  moon_kit.powered(nauvis, -465, -418, "concrete")
  local x = -469.5
  for recipe, machine in pairs(REFINING) do
    test.mutanium[recipe] = make(nauvis, machine, recipe, {x, -418.5})
    x = x + 8
  end
end

function muta_test.runtime(report, test)
  local vat = test.mutanium["duo-stars-mutanium-culture"]
  local done = vat and vat.products_finished or 0
  local grown = vat and vat.get_output_inventory().get_item_count(LIVING) or 0
  report(done > 0 and grown == 3 * done, "one living mutanium grows into three (" .. grown .. " from " .. done .. ")")
  moon_kit.check_made(report, test.mutanium, "every step of Muta's mutanium, the enzyme and the mutanium refining is made by its machine")
end

return muta_test
