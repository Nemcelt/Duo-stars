-- Cendre, the lava flux of Vulcanus and the refining of gold on Nauvis: who
-- keeps the old recipes, every new recipe made by a real machine, and gold that
-- cools inside a machine without blocking it (checked at tick 300).

local moon_kit = require("moon_kit")
local make, clear = moon_kit.make, moon_kit.clear

local cendre_test = {}

local CENDRE = "duo-stars-cendre"
local CRUCIBLE = {"duo-stars-gold-casting", "duo-stars-gold-reheating", "duo-stars-hot-gold-circuit", "duo-stars-hot-ember-core"}
local REFINING = {["duo-stars-gold-solution"] = "chemical-plant", ["duo-stars-gold-recovery"] = "duo-stars-arc-furnace"}
local HOT, RAW = "duo-stars-hot-gold", "duo-stars-raw-gold"

function cendre_test.setup(report, test)
  local cendre, nauvis = game.planets[CENDRE].surface, game.surfaces.nauvis
  moon_kit.keeps_old_recipes(report, CENDRE, "duo-stars-gold-casting")
  report(not prototypes.recipe["duo-stars-gold-reheating"].allowed_effects.productivity, "heating gold again takes no productivity")

  moon_kit.exports(report, "duo-stars-ember-core", RAW, "metallurgic-science-pack", "duo-stars-lava-flux", "duo-stars-gold-wire")

  clear(cendre, {{80, 80}, {110, 100}}, "volcanic-ash-flats")
  test.gold = {}
  for index, recipe in ipairs(CRUCIBLE) do
    test.gold[recipe] = make(cendre, "duo-stars-ash-crucible", recipe, {79.5 + 4 * index, 83.5})
  end
  -- A crucible that waits for circuits with gold about to cool.
  test.cooling = make(cendre, "duo-stars-ash-crucible", "duo-stars-hot-gold-circuit", {83.5, 91.5})
  local input = test.cooling.get_inventory(defines.inventory.crafter_input)
  input.clear()
  input.insert{name = HOT, count = 2, spoil_percent = 0.95}

  local vulcanus = game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
  moon_kit.powered(vulcanus, 95, 90, "volcanic-ash-flats")
  test.gold["duo-stars-lava-flux"] = make(vulcanus, "foundry", "duo-stars-lava-flux", {95.5, 89.5})
  moon_kit.powered(nauvis, -465, -450, "concrete")
  local x = -468.5
  for recipe, machine in pairs(REFINING) do
    test.gold[recipe] = make(nauvis, machine, recipe, {x, -450.5})
    x = x + 7
  end
end

function cendre_test.runtime(report, test)
  local cooling = test.cooling
  -- The game moves what spoils in a machine to its output, where inserters take it.
  local cold = cooling.get_output_inventory().get_item_count(RAW)
  report(cold == 2 and cooling.can_insert{name = HOT, count = 1},
    "gold that cools in a crucible leaves its slot and comes out raw (" .. cold .. " of 2)")
  cooling.destroy()
  moon_kit.check_made(report, test.gold, "every step of Cendre's gold, the lava flux and the gold refining is made by its machine")
end

return cendre_test
