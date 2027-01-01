-- Ion, the storm moon of Fulgora: ionised debris, ion crystals charged by
-- the storms, and silver. Lightning rods catch the storms. A puzzle of two
-- charges (approved by the owner, 2027-01-01): crystals give plasma, which
-- charges cells two at a time, one positive and one negative. Sorting silver takes
-- a positive one, capacitors a negative one, silver cores one of each, and every
-- cell comes back empty. What is not used piles up and stops the charging: when
-- one charge runs over, a coil turns it into the other with a little plasma.
-- Cells can always be made, or taken off the belt.
--
-- Measured (tmp/PLAN-lunes-immersives.md): with a full chest of silver, a line
-- without that inversion makes half the silver cores; with it, as many as before.
--
-- The positive cell is the ion cell of before 0.27.0, so the recipes that take it
-- did not change (silver sorting, the rocket part).
--
-- Ion sends out two things: silver cores, which Fulgora turns into the
-- electrodes its science pack needs, and raw silver, refined on Nauvis with
-- those electrodes (prototypes/silver.lua). The recipes of before are kept for
-- the players who already lived there: lib/moon-legacy.lua.

local graphics = require("lib.graphics")
local moon_looks = require("prototypes.satellite-economy.moon-looks")
local economy = require("lib.satellite-economy")
local standard = require("prototypes.satellite-economy.standard")
local look = require("prototypes.satellite-economy.ion-look")
local kit = require("prototypes.satellite-economy.look-kit")

local ION, RAW, ORE = "duo-stars-ion", "duo-stars-raw-silver", "duo-stars-silver-ore"
local POSITIVE, NEGATIVE, EMPTY = "duo-stars-ion-cell", "duo-stars-negative-ion-cell", "duo-stars-empty-ion-cell"
local CRYSTAL, PLASMA, CAPACITOR = "duo-stars-ion-crystal", "duo-stars-storm-plasma", "duo-stars-ion-capacitor"
local PIPE = "duo-stars-plasma-pipe"
local kg = 1000

local spec = {
  satellite = ION,
  id = 3,
  order = "c",
  light = {r = 0.45, g = 0.85, b = 1.0},
  category = "duo-stars-ionisation",
  mixed = {name = "duo-stars-ion-debris", tint = {r = 0.50, g = 0.52, b = 0.60, a = 1}, map_color = {0.42, 0.44, 0.52}, density = 10},
  exotic = {name = CRYSTAL, glow = true, fuel = "3MJ",
    tint = {r = 0.40, g = 0.85, b = 1.0, a = 1}, map_color = {0.35, 0.80, 1.0}},
  metal = {ore = ORE, plate = "duo-stars-silver-plate"},
  processor = CAPACITOR,
  core = "duo-stars-silver-core",
  raw = RAW,
  parts = {
    processor = {metal = NEGATIVE, ingredients = {{"electronic-circuit", 2}, {RAW, 1}, {NEGATIVE, 1}}, more = {{EMPTY, 1, kept = 1}}},
    core = {metal = RAW, ingredients = {{CAPACITOR, 2}, {RAW, 2}, {POSITIVE, 1}, {NEGATIVE, 1}}, more = {{EMPTY, 2, kept = 2}}},
  },
  names = {processor = "duo-stars-negative-ion-capacitor", core = "duo-stars-polarised-silver-core",
    silo = ION .. "-raw-silo", data = ION .. "-survey-data"},
  piece = {weight = 5 * kg}, -- 200 a rocket
  fuel = POSITIVE,
  empty = EMPTY,
  building = {name = "duo-stars-ion-coil", fluid_boxes = economy.ports()},
  generator = {name = "duo-stars-ion-dynamo", look = moon_looks.generator("duo-stars-ion-dynamo")},
  rock = {source = "fulgurite", name = "duo-stars-ion-rock", look = look.rock(),
    others = {"duo-stars-ion-crater", "duo-stars-ion-tree", "duo-stars-ion-arch", "duo-stars-ion-orb"}},
  -- The vanilla lightning rod is made only where the magnetic field is 99: Fulgora and Ion.
  unlocks = {power = {"lightning-rod"}, processors = {EMPTY, PIPE, PIPE .. "-to-ground", "duo-stars-plasma-release", "duo-stars-ion-cell-charging",
    "duo-stars-ion-cell-to-negative", "duo-stars-ion-cell-to-positive", "duo-stars-silver-sorting"}},
  look = {key = "ion", body = {r = 0.32, g = 0.36, b = 0.48, a = 1}, rocket = {r = 0.62, g = 0.68, b = 0.82, a = 1},
    light = {r = 0.45, g = 0.85, b = 1.0, a = 1}, flame = {r = 0.6, g = 0.85, b = 1.0, a = 1},
    smoke = {r = 0.6, g = 0.7, b = 0.9, a = 0.8}},
}
standard.create(spec)
require("prototypes.satellite-economy.ion-ground")
require("prototypes.satellite-economy.ion-storm")
for name in pairs(look.ORES) do kit.dress(data.raw.resource[name], look.ore(name)) end
data.raw["assembling-machine"][spec.building.name].working_sound = look.at_work("coil")
data.raw["burner-generator"][spec.generator.name].working_sound = look.at_work("dynamo")
economy.glass_pipe{name = PIPE, satellite = ION, look = look.pipe(), underground = "duo-stars-plasma-underground"}

---------------------------------------------------------------- cells and silver
local products = ION .. "-products"
data:extend({{
  type = "item", name = RAW, icons = graphics.icon(RAW), subgroup = "raw-material", order = "z[duo-stars]-s3-a",
  stack_size = 100, weight = 1 * kg,
}})
economy.item(EMPTY, ION, products, "c3", {stack_size = 50})
data.raw.item[POSITIVE].pictures = moon_looks.shining(POSITIVE) -- full or empty, seen on a belt
data.raw.item[POSITIVE].order = "c1"
economy.item(NEGATIVE, ION, products, "c2", {stack_size = 50, pictures = moon_looks.shining(NEGATIVE)})
economy.fluid(PLASMA, "ion]", {r = 0.45, g = 0.80, b = 1, a = 1}, 5000, {draw_as_glow = true})

-- Made by hand too: nobody is ever stuck without a cell.
economy.recipe{name = EMPTY, id = spec.id, time = 1, ingredients = {{"iron-plate", 2}, {"copper-plate", 1}}}
-- Made by hand, like the buildings.
local function pipe_recipe(name, ingredients)
  economy.recipe{name = name, id = spec.id, time = 0.5, amount = 2, allow_productivity = false, ingredients = ingredients}
end
pipe_recipe(PIPE, {{"iron-plate", 1}, {CRYSTAL, 1}})
pipe_recipe(PIPE .. "-to-ground", {{PIPE, 10}, {"iron-plate", 5}})
local function recipe(name, params)
  params.name, params.id, params.category, params.subgroup = "duo-stars-" .. name, spec.id, spec.category, products
  economy.recipe(params)
end
recipe("plasma-release", {time = 2, ingredients = {{CRYSTAL, 4}}, results = {{PLASMA, 60, type = "fluid"}},
  icons = economy.from(PLASMA, CRYSTAL), order = "d1"})
-- No productivity: it would make cells out of nothing.
recipe("ion-cell-charging", {time = 2, ingredients = {{EMPTY, 2, kept = 2}, {PLASMA, 40, type = "fluid"}},
  results = {{POSITIVE, 1}, {NEGATIVE, 1}}, allow_productivity = false, icons = economy.from(EMPTY, PLASMA), order = "d2"})
for index, way in ipairs({{"ion-cell-to-negative", POSITIVE, NEGATIVE}, {"ion-cell-to-positive", NEGATIVE, POSITIVE}}) do
  recipe(way[1], {time = 2, ingredients = {{way[2], 1}, {PLASMA, 20, type = "fluid"}}, results = {{way[3], 1}},
    allow_productivity = false, icons = economy.from(way[3], way[2]), order = "d3" .. index})
end
recipe("silver-sorting", {time = 4, ingredients = {{ORE, 8}, {POSITIVE, 1}}, results = {{RAW, 4}, {EMPTY, 1, kept = 1}}, main_product = RAW,
  icons = economy.from(RAW, ORE), order = "d4"})

---------------------------------------------------------------- the Ion of before
-- Recipes of 0.24.0 to 0.26.0, for the players who already lived there: one charge, no plasma.
recipe("ion-cell-recharge", {time = 2, ingredients = {{EMPTY, 1, kept = 1}, {CRYSTAL, 2}}, results = {{POSITIVE, 1}},
  allow_productivity = false, icons = economy.from(POSITIVE, CRYSTAL), order = "y1"})
economy.retire("duo-stars-ion-2", standard.parts(spec, RAW,
  {processor = "duo-stars-charged-ion-capacitor", core = "duo-stars-charged-silver-core"}, EMPTY))
-- Recipes of before 0.24.0.
economy.retire(ION, standard.metal_recipes(spec, spec.metal.plate, spec.metal.plate))
