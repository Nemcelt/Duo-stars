-- Ion, the storm moon of Fulgora: ionised debris, ion crystals charged by
-- the storms, and silver. Lightning rods catch the storms. A puzzle of cells
-- that come back (approved by the owner, 2027-01-01): sorting silver, capacitors
-- and silver cores each empty an ion cell and give it back, to be charged again
-- with crystals. Too few cells and everything waits; too many and the way back
-- fills up. Cells can always be made, or taken off the belt.
--
-- Ion sends out two things: silver cores, which Fulgora turns into the
-- electrodes its science pack needs, and raw silver, refined on Nauvis with
-- those electrodes (prototypes/silver.lua). The recipes of before are kept for
-- the players who already lived there: lib/moon-legacy.lua.

local graphics = require("lib.graphics")
local moon_looks = require("prototypes.satellite-economy.moon-looks")
local economy = require("lib.satellite-economy")
local standard = require("prototypes.satellite-economy.standard")

local ION, RAW, ORE = "duo-stars-ion", "duo-stars-raw-silver", "duo-stars-silver-ore"
local CELL, EMPTY, CRYSTAL = "duo-stars-ion-cell", "duo-stars-empty-ion-cell", "duo-stars-ion-crystal"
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
  processor = "duo-stars-ion-capacitor",
  core = "duo-stars-silver-core",
  worked = RAW,
  raw = RAW,
  names = {processor = "duo-stars-charged-ion-capacitor", core = "duo-stars-charged-silver-core",
    silo = ION .. "-raw-silo", data = ION .. "-survey-data"},
  piece = {weight = 5 * kg}, -- 200 a rocket
  fuel = CELL,
  empty = EMPTY,
  building = {name = "duo-stars-ion-coil", animated = true},
  generator = {name = "duo-stars-ion-dynamo"},
  rock = {source = "fulgurite", name = "duo-stars-ion-rock", tint = {r = 0.6, g = 0.75, b = 1.0, a = 1}},
  -- The vanilla lightning rod is made only where the magnetic field is 99: Fulgora and Ion.
  unlocks = {power = {"lightning-rod"}, processors = {EMPTY, "duo-stars-ion-cell-recharge", "duo-stars-silver-sorting"}},
  look = {key = "ion", body = {r = 0.32, g = 0.36, b = 0.48, a = 1}, rocket = {r = 0.62, g = 0.68, b = 0.82, a = 1},
    light = {r = 0.45, g = 0.85, b = 1.0, a = 1}, flame = {r = 0.6, g = 0.85, b = 1.0, a = 1},
    smoke = {r = 0.6, g = 0.7, b = 0.9, a = 0.8}},
}
standard.create(spec)

---------------------------------------------------------------- cells and silver
local products = ION .. "-products"
data:extend({{
  type = "item", name = RAW, icons = graphics.icon(RAW), subgroup = "raw-material", order = "z[duo-stars]-s3-a",
  stack_size = 100, weight = 1 * kg,
}})
economy.item(EMPTY, ION, products, "c1", {stack_size = 50})
data.raw.item[CELL].pictures = moon_looks.shining(CELL) -- full or empty, seen on a belt

-- Made by hand too: nobody is ever stuck without a cell.
economy.recipe{name = EMPTY, id = spec.id, time = 1, ingredients = {{"iron-plate", 2}, {"copper-plate", 1}}}
-- No productivity: it would make cells out of nothing.
economy.recipe{name = "duo-stars-ion-cell-recharge", id = spec.id, category = spec.category, time = 2, allow_productivity = false,
  ingredients = {{EMPTY, 1, kept = 1}, {CRYSTAL, 2}}, results = {{CELL, 1}},
  icons = {graphics.icon(CELL)[1], {icon = graphics.path("icons/" .. CRYSTAL .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
  subgroup = products, order = "c2"}
economy.recipe{name = "duo-stars-silver-sorting", id = spec.id, category = spec.category, time = 4,
  ingredients = {{ORE, 8}, {CELL, 1}}, results = {{RAW, 4}, {EMPTY, 1, kept = 1}}, main_product = RAW,
  icons = {graphics.icon(RAW)[1], {icon = graphics.path("icons/" .. ORE .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
  subgroup = products, order = "c3"}

---------------------------------------------------------------- the first Ion
-- Recipes of before 0.24.0, for the players who already lived there.
economy.retire(ION, standard.metal_recipes(spec, spec.metal.plate, spec.metal.plate))
