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
  tint = {r = 0.75, g = 0.80, b = 0.95, a = 1},
  tiles = {"sand-1", "sand-2", "sand-3", "dirt-1", "dirt-2", "dry-dirt"},
  ore = {name = "duo-stars-titanium-ore", tint = {r = 0.70, g = 0.75, b = 0.85, a = 1}, map_color = {0.55, 0.60, 0.70}},
  product = {name = "duo-stars-titanium-plate", icon = "__base__/graphics/icons/steel-plate.png", tint = {r = 0.75, g = 0.80, b = 0.95, a = 1}},
  pack_ingredients = {
    {type = "item", name = "duo-stars-titanium-plate", amount = 2},
    {type = "item", name = "advanced-circuit", amount = 1},
  },
  discovery_prerequisites = {"space-platform-thruster"},
  discovery_packs = {auto, logistic, chemical, space},
  connections = {{from = "nauvis", to = "duo-stars-lumen", length = 3000, asteroids = "nauvis-vulcanus"}},
  surface_properties = {["day-night-cycle"] = 2 * minute, ["solar-power"] = 150, pressure = 300, gravity = 3},
}

-- Lumen is the first trip: surveying it opens the way to the inner planets.
for _, planet in pairs({"vulcanus", "fulgora", "gleba"}) do
  local discovery = data.raw.technology["planet-discovery-" .. planet]
  if discovery then table.insert(discovery.prerequisites, "duo-stars-lumen-survey") end
end
