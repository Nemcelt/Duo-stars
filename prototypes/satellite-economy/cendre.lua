-- Cendre, the ash moon of Vulcanus: slag, ember ash that burns and binds,
-- gold, and rivers of magma. A puzzle of three heats (approved by the owner,
-- 2027-01-01): gold is poured with magma and leaves the ash crucible white-hot,
-- turns red within 15 s and is cold 30 s later. Circuits take it white, ember
-- cores red, the rocket, the survey and Nauvis cold. Nothing is lost: cold gold
-- is heated again with a little ash. Each pouring leaves molten slag, which stops
-- it when nobody takes it away: cast into metal, or melted back into magma.
--
-- Measured (tmp/PLAN-lunes-immersives.md): with a full chest of gold, a line laid
-- without care stops for good; one that empties its chests of cold gold goes on.
-- Shorter heats (10 and 20 s) killed the good line too.
--
-- Cendre sends out two things: ember cores, which Vulcanus turns into the flux
-- its science pack needs, and raw gold, refined on Nauvis with that flux
-- (prototypes/gold.lua). The recipes of before are kept for the players who
-- already lived there: lib/moon-legacy.lua.

local graphics = require("lib.graphics")
local moon_looks = require("prototypes.satellite-economy.moon-looks")
local economy = require("lib.satellite-economy")
local standard = require("prototypes.satellite-economy.standard")
local kit = require("prototypes.satellite-economy.look-kit")

local look = require("prototypes.satellite-economy.cendre-look")

require("prototypes.satellite-economy.cendre-river")

local CENDRE, WHITE, RED, RAW = "duo-stars-cendre", "duo-stars-white-gold", "duo-stars-red-gold", "duo-stars-raw-gold"
local ASH, ORE, CIRCUIT = "duo-stars-ember-ash", "duo-stars-gold-ore", "duo-stars-gold-circuit"
local MAGMA, SLAG = "duo-stars-magma", "duo-stars-molten-slag"
local PIPE = "duo-stars-magma-pipe"
local WHITE_TIME, RED_TIME = 15 * 60, 30 * 60 -- ticks
local kg = 1000

local spec = {
  satellite = CENDRE,
  id = 2,
  order = "b",
  light = {r = 1.0, g = 0.42, b = 0.10},
  category = "duo-stars-ash-forging",
  mixed = {name = "duo-stars-slag", tint = {r = 0.45, g = 0.32, b = 0.28, a = 1}, map_color = {0.40, 0.28, 0.24}, density = 10},
  exotic = {name = "duo-stars-ember-ash", glow = true, fuel = "3MJ",
    tint = {r = 1.0, g = 0.45, b = 0.15, a = 1}, map_color = {0.95, 0.40, 0.10}},
  metal = {ore = "duo-stars-gold-ore", plate = "duo-stars-gold-plate"},
  processor = CIRCUIT,
  core = "duo-stars-ember-core",
  raw = RAW,
  parts = {
    processor = {metal = WHITE, ingredients = {{"electronic-circuit", 2}, {WHITE, 1}, {ASH, 2}}},
    core = {metal = RED, ingredients = {{CIRCUIT, 2}, {RED, 2}, {ASH, 3}}},
  },
  names = {processor = "duo-stars-white-gold-circuit", core = "duo-stars-red-ember-core",
    silo = CENDRE .. "-raw-silo", data = CENDRE .. "-survey-data"},
  piece = {weight = 5 * kg}, -- 200 a rocket
  unlocks = {refining = {PIPE, PIPE .. "-to-ground"}, processors = {"duo-stars-gold-pouring", "duo-stars-gold-rekindling", "duo-stars-molten-slag-casting", "duo-stars-molten-slag-melting"}},
  fuel = "duo-stars-ember-fuel",
  building = {name = "duo-stars-ash-crucible", fluid_boxes = economy.ports()},
  generator = {name = "duo-stars-ember-hearth", look = moon_looks.generator("duo-stars-ember-hearth")},
  rock = {source = "huge-volcanic-rock", name = "duo-stars-cendre-rock", look = look.rock(),
    others = {"duo-stars-basalt-columns", "duo-stars-magma-vent", "duo-stars-obsidian-blades"}},
  look = {key = "cendre", body = {r = 0.42, g = 0.34, b = 0.32, a = 1}, rocket = {r = 0.72, g = 0.62, b = 0.56, a = 1},
    light = {r = 1.0, g = 0.55, b = 0.2, a = 1}, flame = {r = 1.0, g = 0.75, b = 0.45, a = 1},
    smoke = {r = 0.5, g = 0.45, b = 0.42, a = 0.8}},
}
standard.create(spec)
require("prototypes.satellite-economy.cendre-ground")
for name in pairs(look.ORES) do kit.dress(data.raw.resource[name], look.ore(name)) end
data.raw["assembling-machine"][spec.building.name].working_sound = look.at_work("simmer")
data.raw["burner-generator"][spec.generator.name].working_sound = look.at_work("fire")
economy.glass_pipe{name = PIPE, satellite = CENDRE, look = look.pipe(), underground = "duo-stars-magma-underground"}

---------------------------------------------------------------- gold that cools
local products = CENDRE .. "-products"
data:extend({{
  type = "item", name = RAW, icons = graphics.icon(RAW), subgroup = "raw-material", order = "z[duo-stars]-s2-a",
  stack_size = 100, weight = 1 * kg,
}})
economy.item(RED, CENDRE, products, "c2", {spoil_ticks = RED_TIME, spoil_result = RAW, pictures = moon_looks.shining(RED)})
economy.item(WHITE, CENDRE, products, "c1", {spoil_ticks = WHITE_TIME, spoil_result = RED, pictures = moon_looks.shining(WHITE)})
economy.fluid(SLAG, "cendre]-[2", {r = 0.62, g = 0.20, b = 0.10, a = 1}, 1100)

local function recipe(name, params)
  params.name, params.id, params.category, params.subgroup = "duo-stars-" .. name, spec.id, spec.category, products
  economy.recipe(params)
end
recipe("gold-pouring", {time = 4, ingredients = {{ORE, 4}, {ASH, 1}, {MAGMA, 50, type = "fluid"}},
  results = {{WHITE, 2}, {SLAG, 30, type = "fluid", returned = true}}, main_product = WHITE, icons = economy.from(WHITE, MAGMA), order = "d1"})
-- No productivity: gold heated and cooled again and again would grow.
recipe("gold-rekindling", {time = 2, ingredients = {{RAW, 2}, {ASH, 1}}, results = {{WHITE, 2}}, allow_productivity = false,
  icons = economy.from(WHITE, RAW), order = "d2"})
recipe("molten-slag-casting", {time = 4, ingredients = {{SLAG, 60, type = "fluid"}},
  results = {{"iron-plate", 3}, {"copper-plate", 2}, {"stone", 1}}, icons = economy.from(spec.mixed.name, SLAG), order = "d3"})
recipe("molten-slag-melting", {time = 2, ingredients = {{SLAG, 60, type = "fluid"}, {ASH, 1}}, results = {{MAGMA, 40, type = "fluid"}},
  allow_productivity = false, icons = economy.from(MAGMA, SLAG), order = "d4"})

-- Made by hand, like the buildings.
local function pipe_recipe(name, ingredients)
  economy.recipe{name = name, id = spec.id, time = 0.5, amount = 2, allow_productivity = false, ingredients = ingredients}
end
pipe_recipe(PIPE, {{"iron-plate", 1}, {"stone-brick", 1}})
pipe_recipe(PIPE .. "-to-ground", {{PIPE, 10}, {"iron-plate", 5}})

---------------------------------------------------------------- the Cendre of before
-- Recipes of 0.24.0 to 0.26.0, for the players who already lived there: one heat, no magma.
local HOT = "duo-stars-hot-gold"
economy.item(HOT, CENDRE, products, "c3", {spoil_ticks = 30 * 60, spoil_result = RAW, pictures = moon_looks.shining(HOT),
  hidden_in_factoriopedia = true})
recipe("gold-casting", {time = 4, ingredients = {{ORE, 4}, {ASH, 1}}, results = {{HOT, 2}}, icons = economy.from(HOT, ORE), order = "y1"})
recipe("gold-reheating", {time = 2, ingredients = {{RAW, 2}, {ASH, 1}}, results = {{HOT, 2}}, allow_productivity = false,
  icons = economy.from(HOT, RAW), order = "y2"})
economy.retire("duo-stars-cendre-2", standard.parts(spec, HOT, {processor = "duo-stars-hot-gold-circuit", core = "duo-stars-hot-ember-core"}))
-- Recipes of before 0.24.0.
economy.retire(CENDRE, standard.metal_recipes(spec, spec.metal.plate, spec.metal.plate))
