-- Ion, the holmium electrodes of Fulgora and the refining of silver on Nauvis:
-- who keeps the old recipes, every new recipe made by a real machine, and cells
-- that come back empty (checked at tick 300). Lightning may fall into the
-- craters, which spares the machines beside them.

local moon_kit = require("moon_kit")
local make = moon_kit.make

local ion_test = {}

local ION, EMPTY = "duo-stars-ion", "duo-stars-empty-ion-cell"
-- Recipes of the coil -> the cells they give back empty; 0: they take or make full ones.
local COIL = {
  ["duo-stars-ion-cell-charging"] = 0, ["duo-stars-ion-cell-to-negative"] = 0, ["duo-stars-ion-cell-to-positive"] = 0,
  ["duo-stars-silver-sorting"] = 1, ["duo-stars-negative-ion-capacitor"] = 1, ["duo-stars-polarised-silver-core"] = 2,
  -- still made where players already lived
  ["duo-stars-ion-cell-recharge"] = 0, ["duo-stars-charged-ion-capacitor"] = 1, ["duo-stars-charged-silver-core"] = 1,
}
local CELLS = {[EMPTY] = true, ["duo-stars-ion-cell"] = true, ["duo-stars-negative-ion-cell"] = true}

-- Cells among `list` (ingredients or products).
local function cells(list)
  local count = 0
  for _, entry in pairs(list) do
    if CELLS[entry.name] then count = count + entry.amount end
  end
  return count
end
local REFINING = {["duo-stars-silver-anode"] = "duo-stars-oxygen-converter", ["duo-stars-silver-electrolysis"] = "duo-stars-chlor-alkali-cell"}

-- A crater stands by the landing site, out of its way.
local function check_storm(report, surface)
  local near = math.huge
  for _, crater in pairs(surface.find_entities_filtered{name = "duo-stars-ion-crater"}) do
    near = math.min(near, math.sqrt(crater.position.x ^ 2 + crater.position.y ^ 2))
  end
  report(near > 9 and near < 30, "a glass crater waits by the landing site of Ion (" .. math.floor(near) .. " tiles)")
  -- The game spares whatever counts as a rock; the order of its targets is not readable here.
  report(not prototypes.entity["duo-stars-ion-crater"].count_as_rock_for_filtered_deconstruction, "lightning may fall into a crater")
end

function ion_test.setup(report, test)
  local ion, nauvis = game.planets[ION].surface, game.surfaces.nauvis
  for _, key in pairs({ION, ION .. "-2"}) do moon_kit.keeps_old_recipes(report, key, "duo-stars-ion-cell-charging") end
  moon_kit.scenery(report, ION)
  check_storm(report, ion)
  moon_kit.exports(report, "duo-stars-silver-core", "duo-stars-raw-silver", "electromagnetic-science-pack",
    "duo-stars-holmium-electrode", "duo-stars-silver-paste")

  -- A cell is never multiplied: not when charged, nor by productivity when given back.
  local multiplied = {}
  for name, returns in pairs(COIL) do
    local recipe = prototypes.recipe[name]
    if cells(recipe.ingredients) ~= cells(recipe.products) then table.insert(multiplied, name)
    elseif returns > 0 then
      local back = recipe.products[2]
      if back.name ~= EMPTY or back.amount ~= returns or back.ignored_by_productivity ~= returns then table.insert(multiplied, name) end
    elseif recipe.allowed_effects.productivity then table.insert(multiplied, name) end
  end
  report(#multiplied == 0 and prototypes.item["duo-stars-ion-cell"].fuel_value == 0,
    "ion cells are neither lost, nor multiplied, nor burnt" .. (#multiplied > 0 and (": " .. table.concat(multiplied, ", ")) or ""))

  moon_kit.clear(ion, {{80, 80}, {125, 100}}, "fulgoran-dust")
  test.silver = {}
  local x = 83.5
  for recipe in pairs(COIL) do
    test.silver[recipe] = make(ion, "duo-stars-ion-coil", recipe, {x, 83.5})
    x = x + 4
  end
  test.silver["duo-stars-plasma-release"] = make(ion, "duo-stars-ion-coil", "duo-stars-plasma-release", {x, 83.5})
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
