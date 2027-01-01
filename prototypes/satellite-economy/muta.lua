-- Muta, the living moon of Gleba: silt, glowing biomass made into bioplastic,
-- and mutanium. A puzzle of culture (approved by the owner, 2027-01-01):
-- mutanium grows from itself, one living piece makes three, so one must always
-- go back into the vat before the others leave. When none is left, seeding
-- starts again from the ore alone, for twice the ore.
--
-- Muta sends out two things: mutant cortices, which Gleba turns into the
-- enzyme its science pack needs, and living mutanium, refined on Nauvis with
-- that enzyme (prototypes/mutanium.lua). The recipes of before are kept for the
-- players who already lived there: lib/moon-legacy.lua.

local graphics = require("lib.graphics")
local economy = require("lib.satellite-economy")
local standard = require("prototypes.satellite-economy.standard")

local MUTA, LIVING = "duo-stars-muta", "duo-stars-living-mutanium"
local ORE, BIOMASS = "duo-stars-mutanium-ore", "duo-stars-biomass"
local kg = 1000

local spec = {
  satellite = MUTA,
  id = 4,
  order = "d",
  light = {r = 0.75, g = 0.45, b = 1.0},
  category = "duo-stars-mutation",
  mixed = {name = "duo-stars-silt", tint = {r = 0.45, g = 0.40, b = 0.30, a = 1}, map_color = {0.40, 0.35, 0.25}, density = 10},
  exotic = {name = BIOMASS, glow = true, fuel = "2MJ",
    tint = {r = 0.55, g = 1.0, b = 0.40, a = 1}, map_color = {0.45, 0.85, 0.30}},
  binder = {name = "duo-stars-bioplastic"},
  metal = {ore = ORE, plate = "duo-stars-mutanium-bar"},
  processor = "duo-stars-mutant-neuron",
  core = "duo-stars-mutant-cortex",
  worked = LIVING,
  raw = LIVING,
  names = {processor = "duo-stars-living-mutant-neuron", core = "duo-stars-living-mutant-cortex",
    silo = MUTA .. "-raw-silo", data = MUTA .. "-survey-data"},
  piece = {weight = 5 * kg}, -- 200 a rocket
  fuel = "duo-stars-biofuel",
  building = {name = "duo-stars-mutation-vat", animated = true},
  generator = {name = "duo-stars-spore-burner"},
  rock = {source = "iron-stromatolite", name = "duo-stars-muta-rock"},
  unlocks = {processors = {"duo-stars-mutanium-seeding", "duo-stars-mutanium-culture"}},
  look = {key = "muta", body = {r = 0.36, g = 0.42, b = 0.30, a = 1}, rocket = {r = 0.64, g = 0.72, b = 0.56, a = 1},
    light = {r = 0.75, g = 0.45, b = 1.0, a = 1}, flame = {r = 0.82, g = 0.62, b = 1.0, a = 1},
    smoke = {r = 0.55, g = 0.7, b = 0.45, a = 0.8}},
}
standard.create(spec)

---------------------------------------------------------------- mutanium that grows
local products = MUTA .. "-products"
local function grown_from(name)
  return {graphics.icon(LIVING)[1], {icon = graphics.path("icons/" .. name .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}}
end
data:extend({{
  type = "item", name = LIVING, icons = graphics.icon(LIVING), subgroup = "raw-material", order = "z[duo-stars]-s4-a",
  stack_size = 100, weight = 1 * kg,
}})
economy.recipe{name = "duo-stars-mutanium-seeding", id = spec.id, category = spec.category, time = 8,
  ingredients = {{ORE, 4}, {BIOMASS, 1}}, results = {{LIVING, 1}},
  icons = grown_from(ORE), subgroup = products, order = "c1"}
economy.recipe{name = "duo-stars-mutanium-culture", id = spec.id, category = spec.category, time = 4,
  ingredients = {{LIVING, 1, kept = 1}, {ORE, 4}, {BIOMASS, 1}}, results = {{LIVING, 3, kept = 1}},
  icons = grown_from(BIOMASS), subgroup = products, order = "c2"}

---------------------------------------------------------------- the first Muta
-- Recipes of before 0.24.0, for the players who already lived there.
economy.retire(MUTA, standard.metal_recipes(spec, spec.metal.plate, spec.metal.plate))
