-- Muta, the enzyme of Gleba and the refining of mutanium on Nauvis: who keeps
-- the old recipes, every new recipe made by a real machine, a culture that grows
-- from one piece, and flesh that rots into necrosis (checked at tick 300). Its
-- arteries join all along, and are in nobody's way.

local moon_kit = require("moon_kit")
local arteries = require("__duo-stars__.scripts.arteries")
local pieces = require("__duo-stars__.lib.arteries")
local make = moon_kit.make

local muta_test = {}

local MUTA, LIVING = "duo-stars-muta", "duo-stars-living-mutanium"
local WILD, NECROSIS = "duo-stars-wild-mutanium", "duo-stars-necrosis"
local CULTURE = "duo-stars-wild-mutanium-culture"
local VAT = {"duo-stars-wild-mutanium-seeding", CULTURE, "duo-stars-mutanium-encystment", "duo-stars-necrosis-digestion",
  "duo-stars-bile-pressing", "duo-stars-wild-mutant-neuron", "duo-stars-wild-mutant-cortex",
  -- still made where players already lived
  "duo-stars-mutanium-seeding", "duo-stars-mutanium-culture", "duo-stars-living-mutant-neuron", "duo-stars-living-mutant-cortex"}
local REFINING = {["duo-stars-mutanium-paste"] = "chemical-plant", ["duo-stars-mutanium-annealing"] = "duo-stars-alloy-furnace"}

-- The sides that each piece joins, and the way to the cell behind each.
local JOINS = {h = {"e", "w"}, v = {"n", "s"}, ne = {"n", "e"}, nw = {"n", "w"}, se = {"s", "e"}, sw = {"s", "w"}}
local WAY = {n = {0, -1, "s"}, s = {0, 1, "n"}, e = {1, 0, "w"}, w = {-1, 0, "e"}}

local function check_arteries(report, surface)
  local half, loose, near = 20 * pieces.CELL, 0, math.huge
  local open = {}
  local plan = arteries.plan({left_top = {x = -half, y = -half}, right_bottom = {x = half, y = half}}, surface.map_gen_settings.seed)
  for _, piece in pairs(plan) do
    near = math.min(near, math.sqrt(piece.x ^ 2 + piece.y ^ 2))
    for _, side in pairs(JOINS[piece.kind]) do open[piece.x .. "," .. piece.y .. side] = {piece.x, piece.y, side} end
  end
  for _, piece in pairs(open) do
    local way = WAY[piece[3]]
    local x, y = piece[1] + way[1] * pieces.CELL, piece[2] + way[2] * pieces.CELL
    if math.abs(x) < half and math.abs(y) < half and not open[x .. "," .. y .. way[3]] then loose = loose + 1 end
  end
  report(#plan > 50 and loose == 0 and near < 20, #plan .. " pieces of artery on Muta, the nearest at " .. math.floor(near) .. " tiles, " .. loose .. " loose ends")

  -- One lies there, and a building stands on it.
  local laid = {}
  for _, kind in pairs(pieces.KINDS) do
    for _, forward in pairs({true, false}) do table.insert(laid, pieces.name(kind, forward)) end
  end
  local artery = surface.find_entities_filtered{name = laid, limit = 1}[1]
  report(artery and not artery.prototype.mineable_properties.minable and not next(artery.prototype.collision_mask.layers), "the arteries are laid with the map, in nobody's way "
    .. (artery and artery.name or "none"))
end

function muta_test.setup(report, test)
  local muta, nauvis = game.planets[MUTA].surface, game.surfaces.nauvis
  for _, key in pairs({MUTA, MUTA .. "-2"}) do moon_kit.keeps_old_recipes(report, key, CULTURE) end
  moon_kit.scenery(report, MUTA)
  check_arteries(report, muta)
  moon_kit.exports(report, "duo-stars-mutant-cortex", LIVING, "agricultural-science-pack",
    "duo-stars-mutant-enzyme", "duo-stars-mutanium-rod")
  local grown = prototypes.recipe[CULTURE].products[1]
  report(grown.amount == 3 and grown.ignored_by_productivity == 1 and not prototypes.recipe["duo-stars-mutanium-encystment"].allowed_effects.productivity,
    "productivity never counts the mutanium put back into the vat")

  moon_kit.clear(muta, {{80, 80}, {130, 100}}, "midland-yellow-crust")
  test.mutanium = {}
  for index, recipe in ipairs(VAT) do
    test.mutanium[recipe] = make(muta, "duo-stars-mutation-vat", recipe, {79.5 + 4 * index, 83.5})
  end
  test.rotting = muta.create_entity{name = "iron-chest", position = {83.5, 92.5}, force = "player"}
  test.rotting.insert{name = WILD, count = 5, spoil_percent = 0.97}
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
  local vat = test.mutanium[CULTURE]
  local done = vat and vat.products_finished or 0
  local grown = vat and vat.get_output_inventory().get_item_count(WILD) or 0
  report(done > 0 and grown == 3 * done, "one wild mutanium grows into three (" .. grown .. " from " .. done .. ")")
  local rotten = test.rotting.get_item_count(NECROSIS)
  report(rotten == 5 and prototypes.item[LIVING].get_spoil_ticks() == 0, "wild mutanium rots into necrosis (" .. rotten .. " of 5), not in its cyst")
  moon_kit.check_made(report, test.mutanium, "every step of Muta's mutanium, the enzyme and the mutanium refining is made by its machine")
end

return muta_test
