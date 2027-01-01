-- Ion, the holmium electrodes of Fulgora and the refining of silver on Nauvis:
-- who keeps the old recipes, every new recipe made by a real machine, and cells
-- that come back empty (checked at tick 300).

local moon_kit = require("moon_kit")
local make = moon_kit.make

local ion_test = {}

local ION, EMPTY = "duo-stars-ion", "duo-stars-empty-ion-cell"
-- Recipes of the coil; true: gives its cell back.
local COIL = {
  ["duo-stars-ion-cell-recharge"] = false, ["duo-stars-silver-sorting"] = true,
  ["duo-stars-charged-ion-capacitor"] = true, ["duo-stars-charged-silver-core"] = true,
}
local REFINING = {["duo-stars-silver-anode"] = "duo-stars-oxygen-converter", ["duo-stars-silver-electrolysis"] = "duo-stars-chlor-alkali-cell"}

function ion_test.setup(report, test)
  local ion, nauvis = game.planets[ION].surface, game.surfaces.nauvis
  moon_kit.keeps_old_recipes(report, ION, "duo-stars-silver-sorting")
  moon_kit.exports(report, "duo-stars-silver-core", "duo-stars-raw-silver", "electromagnetic-science-pack",
    "duo-stars-holmium-electrode", "duo-stars-silver-paste")

  -- A cell is never multiplied: not when charged, nor by productivity when given back.
  local multiplied = {}
  for name, returns in pairs(COIL) do
    local recipe = prototypes.recipe[name]
    if returns then
      local back = recipe.products[2]
      if back.name ~= EMPTY or back.ignored_by_productivity ~= back.amount then table.insert(multiplied, name) end
    elseif recipe.allowed_effects.productivity then table.insert(multiplied, name) end
  end
  report(#multiplied == 0 and prototypes.item["duo-stars-ion-cell"].fuel_value == 0,
    "ion cells are neither multiplied nor burnt" .. (#multiplied > 0 and (": " .. table.concat(multiplied, ", ")) or ""))

  moon_kit.clear(ion, {{80, 80}, {110, 100}}, "fulgoran-dust")
  test.silver = {}
  local x = 83.5
  for recipe in pairs(COIL) do
    test.silver[recipe] = make(ion, "duo-stars-ion-coil", recipe, {x, 83.5})
    x = x + 4
  end
  local fulgora = game.planets.fulgora.surface or game.planets.fulgora.create_surface()
  moon_kit.powered(fulgora, 95, 90, "fulgoran-dust")
  test.silver["duo-stars-holmium-electrode"] = make(fulgora, "electromagnetic-plant", "duo-stars-holmium-electrode", {95, 89})
  moon_kit.powered(nauvis, -465, -434, "concrete")
  x = -469.5
  for recipe, machine in pairs(REFINING) do
    test.silver[recipe] = make(nauvis, machine, recipe, {x, -434.5})
    x = x + 8
  end
end

function ion_test.runtime(report, test)
  local sorting = test.silver["duo-stars-silver-sorting"]
  local done = sorting and sorting.products_finished or 0
  local back = sorting and sorting.get_output_inventory().get_item_count(EMPTY) or 0
  report(done > 0 and back == done, "sorting silver gives every cell back empty (" .. back .. " of " .. done .. ")")
  moon_kit.check_made(report, test.silver, "every step of Ion's silver, the electrodes and the silver refining is made by its machine")
end

return ion_test
