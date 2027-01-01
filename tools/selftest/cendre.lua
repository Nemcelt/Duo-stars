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

  -- What leaves Cendre, and what does not.
  local lift = prototypes.utility_constants.rocket_lift_weight or 1000000
  report(math.floor(lift / prototypes.item["duo-stars-ember-core"].weight) == 200
    and math.floor(lift / prototypes.item[RAW].weight) == 1000 and prototypes.item[HOT].weight > lift,
    "a rocket carries 200 ember cores or 1000 raw gold, never glowing gold")
  local needs = {}
  for _, ingredient in pairs(prototypes.recipe["metallurgic-science-pack"].ingredients) do needs[ingredient.name] = true end
  report(needs["duo-stars-lava-flux"] and not needs["duo-stars-gold-wire"], "the metallurgic science pack needs the flux of ember cores")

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
  clear(vulcanus, {{80, 80}, {110, 100}}, "volcanic-ash-flats")
  vulcanus.create_entity{name = "electric-energy-interface", position = {86, 84}, force = "player"}
  vulcanus.create_entity{name = "substation", position = {89, 84}, force = "player"}
  test.gold["duo-stars-lava-flux"] = make(vulcanus, "foundry", "duo-stars-lava-flux", {94.5, 84.5})

  -- Powered by the substation of the titanium refining (lumen.lua).
  clear(nauvis, {{-480, -459}, {-450, -452}}, "concrete")
  local x = -472
  for recipe, machine in pairs(REFINING) do
    test.gold[recipe] = make(nauvis, machine, recipe, {x + 0.5, -456.5})
    x = x + 5
  end
  nauvis.create_entity{name = "electric-energy-interface", position = {-460, -456}, force = "player"}
  nauvis.create_entity{name = "substation", position = {-463, -456}, force = "player"}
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
