-- Cendre, the ash moon of Vulcanus: slag, ember ash that burns and binds,
-- and gold. A puzzle of heat (approved by the owner, 2027-01-01): gold leaves
-- the ash crucible glowing and cools down in half a minute. Circuits and ember
-- cores take it hot; the rocket, the survey and Nauvis take it cold. Nothing is
-- lost: cold gold is heated again with a little ash.
--
-- Cendre sends out two things: ember cores, which Vulcanus turns into the flux
-- its science pack needs, and raw gold, refined on Nauvis with that flux
-- (prototypes/gold.lua). The recipes of before are kept for the players who
-- already lived there: lib/moon-legacy.lua.

local graphics = require("lib.graphics")
local economy = require("lib.satellite-economy")
local standard = require("prototypes.satellite-economy.standard")

local CENDRE, HOT, RAW = "duo-stars-cendre", "duo-stars-hot-gold", "duo-stars-raw-gold"
local ASH, ORE = "duo-stars-ember-ash", "duo-stars-gold-ore"
local COOLING = 30 * 60 -- ticks
local kg = 1000

local spec = {
  satellite = CENDRE,
  id = 2,
  order = "b",
  light = {r = 1.0, g = 0.55, b = 0.2},
  category = "duo-stars-ash-forging",
  mixed = {name = "duo-stars-slag", tint = {r = 0.45, g = 0.32, b = 0.28, a = 1}, map_color = {0.40, 0.28, 0.24}, density = 10},
  exotic = {name = "duo-stars-ember-ash", glow = true, fuel = "3MJ",
    tint = {r = 1.0, g = 0.45, b = 0.15, a = 1}, map_color = {0.95, 0.40, 0.10}},
  metal = {ore = "duo-stars-gold-ore", plate = "duo-stars-gold-plate"},
  processor = "duo-stars-gold-circuit",
  core = "duo-stars-ember-core",
  worked = HOT,
  raw = RAW,
  names = {processor = "duo-stars-hot-gold-circuit", core = "duo-stars-hot-ember-core",
    silo = CENDRE .. "-raw-silo", data = CENDRE .. "-survey-data"},
  piece = {weight = 5 * kg}, -- 200 a rocket
  unlocks = {processors = {"duo-stars-gold-casting", "duo-stars-gold-reheating"}},
  fuel = "duo-stars-ember-fuel",
  building = {name = "duo-stars-ash-crucible"},
  generator = {name = "duo-stars-ember-hearth"},
  rock = {source = "huge-volcanic-rock", name = "duo-stars-cendre-rock"},
  look = {key = "cendre", body = {r = 0.42, g = 0.34, b = 0.32, a = 1}, rocket = {r = 0.72, g = 0.62, b = 0.56, a = 1},
    light = {r = 1.0, g = 0.55, b = 0.2, a = 1}, flame = {r = 1.0, g = 0.75, b = 0.45, a = 1},
    smoke = {r = 0.5, g = 0.45, b = 0.42, a = 0.8}},
}
standard.create(spec)

---------------------------------------------------------------- gold that cools
local products = CENDRE .. "-products"
data:extend({{
  type = "item", name = RAW, icons = graphics.icon(RAW), subgroup = "raw-material", order = "z[duo-stars]-s2-a",
  stack_size = 100, weight = 1 * kg,
}})
economy.item(HOT, CENDRE, products, "c1", {spoil_ticks = COOLING, spoil_result = RAW})

economy.recipe{name = "duo-stars-gold-casting", id = spec.id, category = spec.category, time = 4,
  ingredients = {{ORE, 4}, {ASH, 1}}, results = {{HOT, 2}},
  icons = {graphics.icon(HOT)[1], {icon = graphics.path("icons/" .. ORE .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
  subgroup = products, order = "c2"}
-- No productivity: gold heated and cooled again and again would grow.
economy.recipe{name = "duo-stars-gold-reheating", id = spec.id, category = spec.category, time = 2, allow_productivity = false,
  ingredients = {{RAW, 2}, {ASH, 1}}, results = {{HOT, 2}},
  icons = {graphics.icon(HOT)[1], {icon = graphics.path("icons/" .. RAW .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
  subgroup = products, order = "c3"}

---------------------------------------------------------------- the first Cendre
-- Recipes of before 0.24.0, for the players who already lived there. The core
-- does not come apart into refined gold now that it may leave the moon.
local PLATE = spec.metal.plate
local old = standard.metal_recipes(spec, PLATE, PLATE)
data.raw.recipe[old.core].auto_recycle = false
data.raw.recipe[old.processor].auto_recycle = false
economy.retire(CENDRE, old.silo)
