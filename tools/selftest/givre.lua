-- Givre, the lithium seeds of Aquilo and the refining of cryonite on Nauvis: who
-- keeps the old recipes, every new recipe made by a real machine, a loop that
-- gives back as much vapour as it takes cold, and a gas brazier that burns
-- (checked at tick 300).

local moon_kit = require("moon_kit")
local make = moon_kit.make

local givre_test = {}

local GIVRE, COLD, VAPOUR = "duo-stars-givre", "duo-stars-cold-methane", "duo-stars-methane-vapour"
-- Recipes of the forge; true: cooled by methane.
local FORGE = {
  ["duo-stars-methane-melting"] = false, ["duo-stars-methane-liquefaction"] = false, ["duo-stars-cryonite-quenching"] = true,
  ["duo-stars-cooled-cryo-chip"] = true, ["duo-stars-cooled-frost-core"] = true,
}
local REFINING = {["duo-stars-cryonite-liquor"] = "chemical-plant", ["duo-stars-cryonite-crystallisation"] = "cryogenic-plant"}

local function amount(list, name)
  for _, entry in pairs(list) do if entry.name == name then return entry.amount, entry end end
  return 0
end

function givre_test.setup(report, test)
  local givre, nauvis = game.planets[GIVRE].surface, game.surfaces.nauvis
  moon_kit.keeps_old_recipes(report, GIVRE, "duo-stars-cryonite-quenching")
  moon_kit.exports(report, "duo-stars-frost-core", "duo-stars-raw-cryonite", "cryogenic-science-pack",
    "duo-stars-lithium-seed", "duo-stars-cryonite-lens")

  -- Its survey probe takes the three metals of the inner moons, refined.
  local before = prototypes.technology[GIVRE .. "-discovery"].prerequisites
  report(before["duo-stars-gold-refining"] and before["duo-stars-silver-refining"] and before["duo-stars-mutanium-refining"],
    "Givre waits for the gold, silver and mutanium refined for its probe")

  -- Methane is never made out of nothing.
  local wrong = {}
  for name, cooled in pairs(FORGE) do
    local recipe = prototypes.recipe[name]
    if cooled then
      local warm, product = amount(recipe.products, VAPOUR)
      if warm == 0 or warm ~= amount(recipe.ingredients, COLD) or product.ignored_by_productivity ~= warm then table.insert(wrong, name) end
    elseif recipe.allowed_effects.productivity then table.insert(wrong, name) end
  end
  report(#wrong == 0, "a cryo-forge gives back as much vapour as it takes cold, never more" .. (#wrong > 0 and (": " .. table.concat(wrong, ", ")) or ""))
  -- The two steps of the refining hand each other the same glycol.
  local liquor, crystal = prototypes.recipe["duo-stars-cryonite-liquor"], prototypes.recipe["duo-stars-cryonite-crystallisation"]
  report(amount(liquor.ingredients, "duo-stars-hot-glycol") == amount(crystal.products, "duo-stars-hot-glycol")
    and amount(liquor.products, "duo-stars-glycol") == amount(crystal.ingredients, "duo-stars-glycol"),
    "glycol goes round between the two steps of the cryonite refining")

  moon_kit.clear(givre, {{80, 80}, {110, 100}}, "ice-smooth")
  test.cryonite = {}
  local x = 83.5
  for recipe in pairs(FORGE) do
    test.cryonite[recipe] = make(givre, "duo-stars-cryo-forge", recipe, {x, 83.5})
    x = x + 4
  end
  local function brazier(at)
    return givre.create_entity{name = "duo-stars-gas-brazier", position = {at, 92.5}, force = "player"}
  end
  -- Two braziers side by side, the gas in the first one only.
  test.gas_braziers = {brazier(84.5), brazier(87.5)}
  test.gas_braziers[1].insert_fluid{name = VAPOUR, amount = 200}

  local aquilo = game.planets.aquilo.surface or game.planets.aquilo.create_surface()
  moon_kit.powered(aquilo, 95, 90, "ice-platform")
  test.cryonite["duo-stars-lithium-seed"] = make(aquilo, "cryogenic-plant", "duo-stars-lithium-seed", {95.5, 89.5})
  aquilo.create_entity{name = "heat-interface", position = {92.5, 89.5}, force = "player"}.set_heat_setting{temperature = 500, mode = "exactly"}
  moon_kit.powered(nauvis, -465, -402, "concrete")
  x = -469.5
  for recipe, machine in pairs(REFINING) do
    test.cryonite[recipe] = make(nauvis, machine, recipe, {x, -402.5})
    x = x + 8
  end
end

function givre_test.runtime(report, test)
  local first, second = table.unpack(test.gas_braziers)
  report(first.temperature > 16 and second.temperature > 16,
    string.format("gas braziers burn vapour and feed one another (%.1f and %.1f degrees)", first.temperature, second.temperature))
  local forge = test.cryonite["duo-stars-cryonite-quenching"]
  local done = forge and forge.products_finished or 0
  local raw = forge and forge.get_output_inventory().get_item_count("duo-stars-raw-cryonite") or 0
  local vapour = forge and forge.get_fluid_count(VAPOUR) or 0
  report(done > 0 and raw == 2 * done and math.abs(vapour - 20 * done) < 0.1,
    "quenched cryonite leaves its vapour (" .. raw .. " cryonite, " .. vapour .. " vapour from " .. done .. ")")
  moon_kit.check_made(report, test.cryonite, "every step of Givre's cryonite, the lithium seeds and the cryonite refining is made by its machine")
end

return givre_test
