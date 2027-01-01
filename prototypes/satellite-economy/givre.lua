-- Givre, the frozen moon of Aquilo: moraine, frozen methane that burns and
-- binds, ice and cryonite. Buildings freeze: braziers keep them warm; neither
-- the cryo-forge nor the methane engine ever does. A puzzle of cold that turns
-- into heat (approved by the owner, 2027-01-01): melted methane cools cryonite,
-- chips and frost cores, and leaves the forge as vapour. Vapour that stays
-- stops everything: it burns in gas braziers, which warm the base, or turns
-- cold again with a little frozen methane.
--
-- Measured in the game: a forge that quenches cryonite feeds 2.5 gas braziers;
-- without a way out for the vapour the loop stops within minutes, and one more
-- brazier always sets it going again. The brazier of frozen methane does not
-- depend on the loop: a frozen base can always be warmed again.
--
-- Givre sends out two things: frost cores, which Aquilo turns into the seeds its
-- science pack needs, and raw cryonite, refined on Nauvis with those seeds
-- (prototypes/cryonite.lua). The recipes of before are kept for the players who
-- already lived there: lib/moon-legacy.lua.

local graphics = require("lib.graphics")
local economy = require("lib.satellite-economy")
local satellite = require("lib.satellite")
local standard = require("prototypes.satellite-economy.standard")
local moon_looks = require("prototypes.satellite-economy.moon-looks")

local GIVRE, ID = "duo-stars-givre", 5
local RAW, ORE, METHANE = "duo-stars-raw-cryonite", "duo-stars-cryonite-ore", "duo-stars-frozen-methane"
local COLD, VAPOUR = "duo-stars-cold-methane", "duo-stars-methane-vapour"
local GAS_BRAZIER = "duo-stars-gas-brazier"
local kg = 1000
local FROST = {r = 0.75, g = 0.88, b = 1.0, a = 1}

-- Methane brazier: the Aquilo heating tower with a smaller fire, crafted by
-- hand from stone, iron and methane so the first drills and belts stay warm.
local brazier = table.deepcopy(data.raw.reactor["heating-tower"])
brazier.name = "duo-stars-methane-brazier"
brazier.minable = {mining_time = 0.5, result = brazier.name}
brazier.placeable_by = nil
brazier.fast_replaceable_group = nil
brazier.next_upgrade = nil
brazier.consumption = "2MW"
brazier.surface_conditions = satellite.on_site(ID)
moon_looks.brazier(brazier)
data:extend({brazier})

---------------------------------------------------------------- methane, cold then warm
-- Neither leaves Givre: no barrel. 20 of them are one frozen methane (4 MJ), so
-- the vapour still gives all the heat of the block it was melted from.
for index, fluid in ipairs({
  {name = COLD, color = {r = 0.35, g = 0.72, b = 0.93, a = 1}, temperature = -160},
  {name = VAPOUR, color = {r = 0.94, g = 0.63, b = 0.29, a = 1}, temperature = 15, fuel = "200kJ"},
}) do
  data:extend({{
    type = "fluid", name = fluid.name, icons = graphics.icon(fluid.name), subgroup = "fluid", order = "z[duo-stars]-z[methane]-" .. index,
    default_temperature = fluid.temperature, auto_barrel = false, fuel_value = fluid.fuel,
    base_color = fluid.color, flow_color = fluid.color,
  }})
end

-- The same brazier on the vapour of the forges. It burns without a pause, warm
-- or not: that is the way out of the loop. Ports on the corners, where no heat
-- pipe comes, on the same line on both sides, so that braziers side by side feed
-- one another.
local function gas_port(direction, x, y)
  return {flow_direction = "input-output", direction = defines.direction[direction], position = {x, y}}
end
local gas_brazier = table.deepcopy(brazier)
gas_brazier.name = GAS_BRAZIER
gas_brazier.minable.result = GAS_BRAZIER
gas_brazier.energy_source = {
  type = "fluid", effectivity = brazier.energy_source.effectivity, burns_fluid = true, scale_fluid_usage = true,
  emissions_per_minute = table.deepcopy(brazier.energy_source.emissions_per_minute),
  fluid_box = {
    volume = 200, production_type = "input", filter = VAPOUR, pipe_covers = pipecoverspictures(),
    pipe_connections = {gas_port("north", -1, -1), gas_port("south", -1, 1), gas_port("west", -1, 1), gas_port("east", 1, 1)},
  },
}
moon_looks.brazier(gas_brazier)
data:extend({gas_brazier})

local function forge_port(kind, direction, y)
  return {
    production_type = kind, volume = 200, pipe_covers = pipecoverspictures(),
    pipe_connections = {{flow_direction = kind, direction = defines.direction[direction], position = {0, y}}},
  }
end

local spec = {
  satellite = GIVRE,
  id = ID,
  order = "e",
  light = {r = 0.55, g = 0.85, b = 1.0},
  category = "duo-stars-cryo-forging",
  mixed = {name = "duo-stars-moraine", tint = {r = 0.55, g = 0.60, b = 0.68, a = 1}, map_color = {0.48, 0.52, 0.60}, density = 10},
  exotic = {name = METHANE, glow = true, fuel = "4MJ",
    tint = {r = 0.70, g = 0.90, b = 1.0, a = 1}, map_color = {0.75, 0.92, 1.0}},
  metal = {ore = ORE, plate = "duo-stars-cryonite-crystal"},
  processor = "duo-stars-cryo-chip",
  core = "duo-stars-frost-core",
  worked = RAW,
  raw = RAW,
  cooling = {cold = COLD, warm = VAPOUR},
  names = {processor = "duo-stars-cooled-cryo-chip", core = "duo-stars-cooled-frost-core",
    silo = GIVRE .. "-raw-silo", data = GIVRE .. "-survey-data"},
  piece = {weight = 5 * kg}, -- 200 a rocket
  fuel = "duo-stars-liquid-methane",
  building = {name = "duo-stars-cryo-forge", fluid_boxes = {forge_port("input", "north", -1), forge_port("output", "south", 1)}},
  generator = {name = "duo-stars-methane-engine"},
  rock = {source = "huge-rock", name = "duo-stars-givre-rock", tint = FROST},
  unlocks = {refining = {brazier.name},
    processors = {"duo-stars-methane-melting", "duo-stars-cryonite-quenching", "duo-stars-methane-liquefaction", GAS_BRAZIER}},
  look = {key = "givre", body = {r = 0.50, g = 0.60, b = 0.70, a = 1}, rocket = {r = 0.78, g = 0.86, b = 0.96, a = 1},
    light = {r = 0.55, g = 0.85, b = 1.0, a = 1}, flame = {r = 0.7, g = 0.9, b = 1.0, a = 1},
    smoke = {r = 0.85, g = 0.9, b = 1.0, a = 0.8}},
}
standard.create(spec)

---------------------------------------------------------------- braziers
local buildings, products = GIVRE .. "-buildings", GIVRE .. "-products"
economy.item(brazier.name, GIVRE, buildings, "c", {place_result = brazier.name, stack_size = 20})
economy.recipe{name = brazier.name, id = ID, time = 4,
  ingredients = {{"stone-brick", 10}, {"iron-plate", 10}, {METHANE, 10}}}
economy.item(GAS_BRAZIER, GIVRE, buildings, "d", {place_result = GAS_BRAZIER, stack_size = 20})
economy.recipe{name = GAS_BRAZIER, id = ID, time = 4,
  ingredients = {{"stone-brick", 10}, {"iron-plate", 10}, {"pipe", 5}}}

---------------------------------------------------------------- the loop
data:extend({{
  type = "item", name = RAW, icons = graphics.icon(RAW), subgroup = "raw-material", order = "z[duo-stars]-s5-a",
  stack_size = 100, weight = 1 * kg,
}})
local function from(main, corner)
  return {graphics.icon(main)[1], {icon = graphics.path("icons/" .. corner .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}}
end
-- No productivity on the methane: it would make cold out of nothing.
economy.recipe{name = "duo-stars-methane-melting", id = ID, category = spec.category, time = 2, allow_productivity = false,
  ingredients = {{METHANE, 2}}, results = {{COLD, 40, type = "fluid"}},
  icons = from(COLD, METHANE), subgroup = products, order = "c1"}
economy.recipe{name = "duo-stars-methane-liquefaction", id = ID, category = spec.category, time = 2, allow_productivity = false,
  ingredients = {{METHANE, 1}, {VAPOUR, 40, type = "fluid"}}, results = {{COLD, 40, type = "fluid"}},
  icons = from(COLD, VAPOUR), subgroup = products, order = "c2"}
economy.recipe{name = "duo-stars-cryonite-quenching", id = ID, category = spec.category, time = 4,
  ingredients = {{ORE, 4}, {COLD, 20, type = "fluid"}},
  results = {{RAW, 2}, {VAPOUR, 20, type = "fluid", returned = true}}, main_product = RAW,
  icons = from(RAW, ORE), subgroup = products, order = "c3"}

---------------------------------------------------------------- the first Givre
-- Recipes of before 0.25.0, for the players who already lived there.
economy.retire(GIVRE, standard.metal_recipes(spec, spec.metal.plate, spec.metal.plate))
