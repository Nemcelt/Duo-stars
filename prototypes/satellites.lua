-- Satellites: one near each planet, each with an exclusive resource refined
-- on site and a survey that unlocks the next step of the journey.

local satellite = require("lib.satellite")

local minute = 60 * 60

satellite.define_surface_property()

local auto, logistic, chemical, space =
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack"

---------------------------------------------------------------- Lumen (Nauvis)
satellite.create{
  name = "duo-stars-lumen",
  id = 1,
  parent = "nauvis",
  orientation = 0.6,
  -- Dark cracked rock, veins of light and glowing crystals in four colours
  -- (prototypes/satellite-economy/lumen.lua).
  tiles = {"duo-stars-lumen-dust-flat", "duo-stars-lumen-dust-crests", "duo-stars-lumen-dust-lumpy", "duo-stars-lumen-dust-patchy"},
  decoratives = {"duo-stars-light-crystal-shards", "duo-stars-lumen-pebbles", "duo-stars-lumen-vein-orange",
    "duo-stars-lumen-vein-magenta", "duo-stars-lumen-vein-blue"},
  entities = {"duo-stars-light-crystal-cluster", "duo-stars-light-crystal-cluster-rose", "duo-stars-light-crystal-cluster-cyan",
    "duo-stars-light-crystal-cluster-violet", "duo-stars-lumen-rock"},
  own_rocks = true,
  ore = {name = "duo-stars-titanium-ore", tint = {r = 0.70, g = 0.75, b = 0.85, a = 1}, map_color = {0.55, 0.60, 0.70}},
  product = {name = "duo-stars-titanium-plate"},
  pack_ingredients = {
    {type = "item", name = "duo-stars-titanium-plate", amount = 2},
    {type = "item", name = "advanced-circuit", amount = 1},
  },
  discovery_prerequisites = {"space-platform-thruster"},
  discovery_packs = {auto, logistic, chemical, space},
  connections = {{from = "nauvis", to = "duo-stars-lumen", length = 3000, asteroids = "nauvis-vulcanus"}},
  -- Not 300: that is the pressure of Aquilo, whose science pack could be made on Lumen.
  surface_properties = {["day-night-cycle"] = 2 * minute, ["solar-power"] = 150, pressure = 310, gravity = 3},
}

-- The game keeps players out of the space platforms until a planet discovery
-- unlocks the trip. All of those come after Lumen here: Lumen unlocks it.
table.insert(data.raw.technology["duo-stars-lumen-discovery"].effects, 2,
  {type = "unlock-travel-to-space-platforms", modifier = true})

-- Lumen is the first trip: surveying it opens the way to the inner planets.
for _, planet in pairs({"vulcanus", "fulgora", "gleba"}) do
  local discovery = data.raw.technology["planet-discovery-" .. planet]
  if discovery then table.insert(discovery.prerequisites, "duo-stars-lumen-survey") end
end

-- Their probes take titanium plates, refined on Nauvis.
local inner_discovery = {"duo-stars-lumen-survey", "duo-stars-titanium-refining"}
local inner_packs = {auto, logistic, chemical, space}

---------------------------------------------------------------- Cendre (Vulcanus)
satellite.create{
  name = "duo-stars-cendre",
  id = 2,
  parent = "vulcanus",
  orientation = 0.35,
  -- Basalt cracked by the heat, ropes of lava, ash, and rivers of magma
  -- (prototypes/satellite-economy/cendre-ground.lua and cendre-river.lua).
  tiles = {"duo-stars-cendre-crust", "duo-stars-cendre-ember", "duo-stars-cendre-ropes", "duo-stars-cendre-ash"},
  decoratives = {"duo-stars-cendre-pebbles", "duo-stars-cendre-fissure"},
  entities = {"duo-stars-basalt-columns", "duo-stars-magma-vent", "duo-stars-obsidian-blades", "duo-stars-cendre-rock"},
  own_rocks = true,
  ore = {name = "duo-stars-gold-ore", tint = {r = 1.00, g = 0.85, b = 0.30, a = 1}, map_color = {0.90, 0.75, 0.20}},
  product = {name = "duo-stars-gold-plate"},
  pack_ingredients = {
    {type = "item", name = "duo-stars-gold-plate", amount = 2},
    {type = "item", name = "processing-unit", amount = 1},
  },
  discovery_prerequisites = inner_discovery,
  discovery_packs = inner_packs,
  connections = {
    {from = "nauvis", to = "duo-stars-cendre", length = 13000, asteroids = "nauvis-vulcanus"},
    {from = "duo-stars-cendre", to = "vulcanus", length = 2000, asteroids = "nauvis-vulcanus"},
  },
  surface_properties = {["day-night-cycle"] = 1.5 * minute, ["solar-power"] = 300, pressure = 400, gravity = 4},
}

---------------------------------------------------------------- Ion (Fulgora)
satellite.create{
  name = "duo-stars-ion",
  id = 3,
  parent = "fulgora",
  orientation = 0.85,
  -- Blue sand, dust, slates and glass (prototypes/satellite-economy/ion-ground.lua), where
  -- the lightning falls into craters (ion-storm.lua).
  tiles = {"duo-stars-ion-sand", "duo-stars-ion-drift", "duo-stars-ion-slate", "duo-stars-ion-glass"},
  decoratives = {"duo-stars-ion-pebbles", "duo-stars-ion-splinters", "duo-stars-ion-figure", "duo-stars-ion-scorch"},
  entities = {"duo-stars-ion-crater", "duo-stars-ion-tree", "duo-stars-ion-arch", "duo-stars-ion-orb", "duo-stars-ion-rock"},
  own_rocks = true,
  ore = {name = "duo-stars-silver-ore", tint = {r = 0.92, g = 0.94, b = 1.00, a = 1}, map_color = {0.80, 0.82, 0.90}},
  product = {name = "duo-stars-silver-plate"},
  pack_ingredients = {
    {type = "item", name = "duo-stars-silver-plate", amount = 2},
    {type = "item", name = "processing-unit", amount = 1},
  },
  discovery_prerequisites = inner_discovery,
  discovery_packs = inner_packs,
  connections = {
    {from = "nauvis", to = "duo-stars-ion", length = 13000, asteroids = "nauvis-fulgora"},
    {from = "duo-stars-ion", to = "fulgora", length = 2000, asteroids = "nauvis-fulgora"},
  },
  surface_properties = {["day-night-cycle"] = 2 * minute, ["solar-power"] = 30, ["magnetic-field"] = 99, pressure = 200, gravity = 2},
}

---------------------------------------------------------------- Muta (Gleba)
satellite.create{
  name = "duo-stars-muta",
  id = 4,
  parent = "gleba",
  orientation = 0.1,
  -- Flesh, gut, rot and skin (prototypes/satellite-economy/muta-ground.lua), crossed by
  -- arteries (scripts/arteries.lua).
  tiles = {"duo-stars-muta-flesh", "duo-stars-muta-gut", "duo-stars-muta-rot", "duo-stars-muta-skin"},
  decoratives = {"duo-stars-muta-pustules", "duo-stars-muta-villi", "duo-stars-muta-veins", "duo-stars-muta-puddle"},
  entities = {"duo-stars-muta-boil", "duo-stars-muta-maw", "duo-stars-muta-eye", "duo-stars-muta-tentacle", "duo-stars-muta-ribs",
    "duo-stars-muta-rock"},
  own_rocks = true,
  ore = {name = "duo-stars-mutanium-ore", glow = true, tint = {r = 0.70, g = 0.40, b = 0.90, a = 1}, map_color = {0.55, 0.30, 0.75}},
  product = {name = "duo-stars-mutanium-bar"},
  pack_ingredients = {
    {type = "item", name = "duo-stars-mutanium-bar", amount = 2},
    {type = "item", name = "processing-unit", amount = 1},
  },
  discovery_prerequisites = inner_discovery,
  discovery_packs = inner_packs,
  connections = {
    {from = "nauvis", to = "duo-stars-muta", length = 13000, asteroids = "nauvis-gleba"},
    {from = "duo-stars-muta", to = "gleba", length = 2000, asteroids = "nauvis-gleba"},
  },
  surface_properties = {["day-night-cycle"] = 4 * minute, ["solar-power"] = 60, pressure = 1500, gravity = 6},
}

---------------------------------------------------------------- Givre (Aquilo)
local givre_prerequisites = {"duo-stars-cendre-survey", "duo-stars-ion-survey", "duo-stars-muta-survey"}
for _, prerequisite in pairs(data.raw.technology["planet-discovery-aquilo"].prerequisites) do
  table.insert(givre_prerequisites, prerequisite)
end

satellite.create{
  name = "duo-stars-givre",
  id = 5,
  parent = "aquilo",
  orientation = 0.55,
  -- Frozen like Aquilo: snow and ice, falling snow, buildings need heating.
  tiles = {"snow-flat", "snow-crests", "snow-lumpy", "snow-patchy", "ice-rough", "ice-smooth"},
  entities = {"duo-stars-givre-rock", "big-rock"},
  weather = true,
  ore = {name = "duo-stars-cryonite-ore", glow = true, tint = {r = 0.55, g = 0.90, b = 1.00, a = 1}, map_color = {0.45, 0.80, 0.95}},
  product = {name = "duo-stars-cryonite-crystal"},
  pack_ingredients = {
    {type = "item", name = "duo-stars-cryonite-crystal", amount = 2},
    {type = "item", name = "low-density-structure", amount = 1},
  },
  discovery_prerequisites = givre_prerequisites,
  discovery_packs = {auto, logistic, chemical, space,
    "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack"},
  connections = {
    {from = "gleba", to = "duo-stars-givre", length = 28000, asteroids = "gleba-aquilo"},
    {from = "fulgora", to = "duo-stars-givre", length = 28000, asteroids = "fulgora-aquilo"},
    {from = "duo-stars-givre", to = "aquilo", length = 2000, asteroids = "gleba-aquilo"},
  },
  surface_properties = {["day-night-cycle"] = 3 * minute, ["solar-power"] = 2, pressure = 100, gravity = 2},
}

-- Ice on Givre: melted into water for steam, warmed by heating towers.
require("lib.resources").ore{
  name = "duo-stars-ice-deposit",
  result = "ice",
  planet = "duo-stars-givre",
  tint = {r = 0.85, g = 0.95, b = 1.00, a = 1},
  map_color = {0.80, 0.90, 0.98},
  starting = true,
  base_density = 8,
  spots_per_km2 = 5,
}

-- Surveying a satellite finishes it: besides opening its planet, each survey
-- gives a lasting bonus, so every finished place is felt back home.
local survey_rewards = {
  ["duo-stars-lumen"] = {
    {type = "character-crafting-speed", modifier = 0.25},
    {type = "character-inventory-slots-bonus", modifier = 10},
  },
  ["duo-stars-cendre"] = {
    {type = "mining-drill-productivity-bonus", modifier = 0.1},
  },
  ["duo-stars-ion"] = {
    {type = "laboratory-speed", modifier = 0.2},
    {type = "worker-robot-speed", modifier = 0.2},
  },
  ["duo-stars-muta"] = {
    {type = "character-health-bonus", modifier = 100},
    {type = "character-inventory-slots-bonus", modifier = 10},
  },
  ["duo-stars-givre"] = {
    {type = "inserter-stack-size-bonus", modifier = 1},
    {type = "bulk-inserter-capacity-bonus", modifier = 2},
    {type = "character-running-speed", modifier = 0.2},
  },
}
for satellite, rewards in pairs(survey_rewards) do
  local survey = data.raw.technology[satellite .. "-survey"]
  for _, effect in pairs(rewards) do table.insert(survey.effects, effect) end
end
