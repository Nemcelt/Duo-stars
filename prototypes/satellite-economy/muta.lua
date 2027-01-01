-- Muta, the living moon of Gleba: silt, glowing biomass made into bioplastic,
-- and mutanium. A puzzle of flesh that rots (approved by the owner, 2027-01-01):
-- wild mutanium grows from itself, one piece makes three, but turns into necrosis
-- within 90 s. Neurons and cortices take it fresh; to leave the moon it is shut in
-- a cyst of bioplastic, living mutanium, which no longer changes. Culture and
-- cysts drink bile, and bile comes from necrosis: some flesh must be left to rot, not
-- too much. When none is left, seeding starts again from the ore, and pressing
-- biomass gives a little bile.
--
-- Measured (tmp/PLAN-lunes-immersives.md): a line that lives on pressed bile makes
-- a quarter of the cortices of one that digests its necrosis.
--
-- Muta sends out two things: mutant cortices, which Gleba turns into the
-- enzyme its science pack needs, and living mutanium, refined on Nauvis with
-- that enzyme (prototypes/mutanium.lua). The recipes of before are kept for the
-- players who already lived there: lib/moon-legacy.lua.

local graphics = require("lib.graphics")
local moon_looks = require("prototypes.satellite-economy.moon-looks")
local economy = require("lib.satellite-economy")
local standard = require("prototypes.satellite-economy.standard")
local look = require("prototypes.satellite-economy.muta-look")
local kit = require("prototypes.satellite-economy.look-kit")

local MUTA, LIVING = "duo-stars-muta", "duo-stars-living-mutanium"
local WILD, NECROSIS, BILE = "duo-stars-wild-mutanium", "duo-stars-necrosis", "duo-stars-bile"
local ORE, BIOMASS, BIOPLASTIC, NEURON = "duo-stars-mutanium-ore", "duo-stars-biomass", "duo-stars-bioplastic", "duo-stars-mutant-neuron"
local PIPE = "duo-stars-bile-pipe"
local ROTTING = 90 * 60 -- ticks
local kg = 1000

local spec = {
  satellite = MUTA,
  id = 4,
  order = "d",
  light = {r = 0.85, g = 0.75, b = 0.20},
  category = "duo-stars-mutation",
  mixed = {name = "duo-stars-silt", tint = {r = 0.45, g = 0.40, b = 0.30, a = 1}, map_color = {0.40, 0.35, 0.25}, density = 10},
  exotic = {name = BIOMASS, glow = true, fuel = "2MJ",
    tint = {r = 0.55, g = 1.0, b = 0.40, a = 1}, map_color = {0.45, 0.85, 0.30}},
  binder = {name = BIOPLASTIC},
  metal = {ore = ORE, plate = "duo-stars-mutanium-bar"},
  processor = NEURON,
  core = "duo-stars-mutant-cortex",
  raw = LIVING,
  parts = {
    processor = {metal = WILD, ingredients = {{"electronic-circuit", 2}, {WILD, 1}, {BIOPLASTIC, 2}}},
    core = {metal = WILD, ingredients = {{NEURON, 2}, {WILD, 2}, {BIOPLASTIC, 3}}},
  },
  names = {processor = "duo-stars-wild-mutant-neuron", core = "duo-stars-wild-mutant-cortex",
    silo = MUTA .. "-raw-silo", data = MUTA .. "-survey-data"},
  piece = {weight = 5 * kg}, -- 200 a rocket
  fuel = "duo-stars-biofuel",
  building = {name = "duo-stars-mutation-vat", fluid_boxes = economy.ports()},
  generator = {name = "duo-stars-spore-burner", look = moon_looks.generator("duo-stars-spore-burner")},
  rock = {source = "iron-stromatolite", name = "duo-stars-muta-rock", look = look.rock(),
    others = {"duo-stars-muta-boil", "duo-stars-muta-maw", "duo-stars-muta-eye", "duo-stars-muta-tentacle", "duo-stars-muta-ribs"}},
  unlocks = {refining = {PIPE, PIPE .. "-to-ground"}, processors = {"duo-stars-wild-mutanium-seeding", "duo-stars-wild-mutanium-culture", "duo-stars-mutanium-encystment",
    "duo-stars-necrosis-digestion", "duo-stars-bile-pressing"}},
  look = {key = "muta", body = {r = 0.36, g = 0.42, b = 0.30, a = 1}, rocket = {r = 0.64, g = 0.72, b = 0.56, a = 1},
    light = {r = 0.75, g = 0.45, b = 1.0, a = 1}, flame = {r = 0.82, g = 0.62, b = 1.0, a = 1},
    smoke = {r = 0.55, g = 0.7, b = 0.45, a = 0.8}},
}
standard.create(spec)
require("prototypes.satellite-economy.muta-ground")
for name in pairs(look.ORES) do kit.dress(data.raw.resource[name], look.ore(name)) end
data.raw["assembling-machine"][spec.building.name].working_sound = look.at_work("heart")
data.raw["burner-generator"][spec.generator.name].working_sound = look.at_work("belch")
economy.glass_pipe{name = PIPE, satellite = MUTA, look = look.pipe(), underground = "duo-stars-bile-underground"}

---------------------------------------------------------------- mutanium that grows
local products = MUTA .. "-products"
data:extend({{
  type = "item", name = LIVING, icons = graphics.icon(LIVING), subgroup = "raw-material", order = "z[duo-stars]-s4-a",
  stack_size = 100, weight = 1 * kg,
}})
economy.item(NECROSIS, MUTA, products, "c2")
economy.item(WILD, MUTA, products, "c1", {spoil_ticks = ROTTING, spoil_result = NECROSIS, pictures = moon_looks.shining(WILD)})
economy.fluid(BILE, "muta]", {r = 0.72, g = 0.78, b = 0.12, a = 1}, 37)

local function recipe(name, params)
  params.name, params.id, params.category, params.subgroup = "duo-stars-" .. name, spec.id, spec.category, products
  economy.recipe(params)
end
recipe("wild-mutanium-seeding", {time = 8, ingredients = {{ORE, 4}, {BIOMASS, 1}}, results = {{WILD, 1}},
  icons = economy.from(WILD, ORE), order = "d1"})
recipe("wild-mutanium-culture", {time = 4, ingredients = {{WILD, 1, kept = 1}, {ORE, 4}, {BIOMASS, 1}, {BILE, 10, type = "fluid"}},
  results = {{WILD, 3, kept = 1}}, icons = economy.from(WILD, BILE), order = "d2"})
-- No productivity: the flesh only changes its shell, it is the culture that grows.
recipe("mutanium-encystment", {time = 2, ingredients = {{WILD, 2}, {BIOPLASTIC, 1}, {BILE, 10, type = "fluid"}}, results = {{LIVING, 2}},
  allow_productivity = false, icons = economy.from(LIVING, WILD), order = "d3"})
recipe("necrosis-digestion", {time = 2, ingredients = {{NECROSIS, 2}, {BIOMASS, 1}}, results = {{BILE, 30, type = "fluid"}},
  icons = economy.from(BILE, NECROSIS), order = "d4"})
-- Weak on purpose: enough to start, or to start again.
recipe("bile-pressing", {time = 10, ingredients = {{BIOMASS, 5}}, results = {{BILE, 5, type = "fluid"}},
  icons = economy.from(BILE, BIOMASS), order = "d5"})

-- Made by hand, like the buildings.
local function pipe_recipe(name, ingredients)
  economy.recipe{name = name, id = spec.id, time = 0.5, amount = 2, allow_productivity = false, ingredients = ingredients}
end
pipe_recipe(PIPE, {{"iron-plate", 1}, {BIOPLASTIC, 1}})
pipe_recipe(PIPE .. "-to-ground", {{PIPE, 10}, {"iron-plate", 5}})

---------------------------------------------------------------- the Muta of before
-- Recipes of 0.24.0 to 0.26.0, for the players who already lived there: living mutanium that grows and never rots.
recipe("mutanium-seeding", {time = 8, ingredients = {{ORE, 4}, {BIOMASS, 1}}, results = {{LIVING, 1}}, icons = economy.from(LIVING, ORE), order = "y1"})
recipe("mutanium-culture", {time = 4, ingredients = {{LIVING, 1, kept = 1}, {ORE, 4}, {BIOMASS, 1}}, results = {{LIVING, 3, kept = 1}},
  icons = economy.from(LIVING, BIOMASS), order = "y2"})
economy.retire("duo-stars-muta-2", standard.parts(spec, LIVING,
  {processor = "duo-stars-living-mutant-neuron", core = "duo-stars-living-mutant-cortex"}))
-- Recipes of before 0.24.0.
economy.retire(MUTA, standard.metal_recipes(spec, spec.metal.plate, spec.metal.plate))
