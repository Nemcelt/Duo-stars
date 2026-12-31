-- Maglev train (bonus of the Rail network project, lib/projects.lua): names
-- and balance, read by the data stage (prototypes/maglev.lua,
-- prototypes/train-speed.lua) and the control stage (scripts/maglev.lua).
--
-- The train burns no fuel: it empties a battery, worth `battery` MJ. An empty
-- battery is charged in a charging post, and a post also charges any Maglev
-- standing beside it straight from the electric network.

local maglev = {}

maglev.LOCOMOTIVE = "duo-stars-maglev-locomotive"
maglev.CARGO_WAGON = "duo-stars-maglev-cargo-wagon"
maglev.FLUID_WAGON = "duo-stars-maglev-fluid-wagon"
maglev.BATTERY = "duo-stars-maglev-battery"
maglev.EMPTY_BATTERY = "duo-stars-maglev-battery-empty"
maglev.CHARGER = "duo-stars-maglev-charger"
maglev.CHARGER_POWER = "duo-stars-maglev-charger-power" -- hidden: what the post draws for the trains
maglev.CATEGORY = "duo-stars-maglev-battery"            -- fuel category and crafting category
maglev.CHARGE_RECIPE = "duo-stars-maglev-battery-charge"
maglev.ARC_SOUND = "duo-stars-maglev-arc"               -- a post charging a train

maglev.VEHICLES = {maglev.LOCOMOTIVE, maglev.CARGO_WAGON, maglev.FLUID_WAGON}
maglev.IS_VEHICLE = {}
for _, name in ipairs(maglev.VEHICLES) do maglev.IS_VEHICLE[name] = true end

-- Tiles per tick: 972 km/h, two and a half times a standard train with every
-- Locomotive speed research (389 km/h). Neither the research nor the quality
-- changes it. It was 5.4 until 0.20.7 (owner's request to slow it down).
maglev.speed = 4.5
maglev.power = 12       -- MW: top speed after some 290 tiles with four wagons
maglev.weight = 2000
maglev.braking = {locomotive = 60, wagon = 20}
maglev.friction = 0.1
maglev.air_resistance = 0.001

-- MJ. Measured with four wagons: a start up to top speed takes some 28 MJ, then
-- 1,000 tiles about 1 MJ, so the stops empty a battery, not the distance. It
-- was 100 until 0.20.11 (owner's request).
maglev.battery = 150
-- `power` (MW) charges a battery in the post, and as much again a train beside
-- it; `reach` tiles from the post's centre: right beside the track, or one
-- tile further (room for inserters).
maglev.charger = {power = 10, reach = 3}

-- Someone hit by a Maglev is thrown `throw` tiles aside, with at least this
-- share of their health: it comes too fast to be seen.
maglev.safety = {throw = 3, health_share = 0.25}

-- Ticks a gate takes to open (prototypes/gates.lua): measured on some 100
-- departures and speeds, 68 rammed the gate at 15 ticks (the base game's), 6 at
-- 10, none at 6; legendary locomotives still did at 5, never at 4 and below.
maglev.gate_ticks = 3

-- Nauvis materials of act II.
maglev.recipes = {
  [maglev.LOCOMOTIVE] = {time = 10, ingredients = {{"duo-stars-stator-3", 10}, {"electric-engine-unit", 20},
    {"advanced-circuit", 20}, {"steel-plate", 40}}},
  [maglev.CARGO_WAGON] = {time = 5, ingredients = {{"duo-stars-stator-3", 4}, {"advanced-circuit", 5}, {"steel-plate", 40}}},
  [maglev.FLUID_WAGON] = {time = 5, ingredients = {{"duo-stars-stator-3", 4}, {"advanced-circuit", 5}, {"steel-plate", 20},
    {"storage-tank", 1}}},
  [maglev.EMPTY_BATTERY] = {time = 10, ingredients = {{"battery", 20}, {"advanced-circuit", 5}, {"steel-plate", 5}}},
  [maglev.CHARGER] = {time = 10, ingredients = {{"duo-stars-stator-3", 4}, {"battery", 20}, {"advanced-circuit", 20},
    {"steel-plate", 20}, {"concrete", 20}}},
}
-- In the order of the crafting menu; also what the project unlocks.
maglev.ORDER = {maglev.LOCOMOTIVE, maglev.CARGO_WAGON, maglev.FLUID_WAGON, maglev.CHARGER, maglev.EMPTY_BATTERY}

return maglev
