-- Muta, the living moon of Gleba: silt, glowing biomass made into
-- bioplastic, and mutanium. The mutation vat grows mutant neurons and
-- cortices.

require("prototypes.satellite-economy.standard").create{
  satellite = "duo-stars-muta",
  id = 4,
  order = "d",
  light = {r = 0.75, g = 0.45, b = 1.0},
  category = "duo-stars-mutation",
  mixed = {name = "duo-stars-silt", tint = {r = 0.45, g = 0.40, b = 0.30, a = 1}, map_color = {0.40, 0.35, 0.25}, density = 10},
  exotic = {name = "duo-stars-biomass", glow = true, fuel = "2MJ",
    tint = {r = 0.55, g = 1.0, b = 0.40, a = 1}, map_color = {0.45, 0.85, 0.30}},
  binder = {name = "duo-stars-bioplastic"},
  metal = {ore = "duo-stars-mutanium-ore", plate = "duo-stars-mutanium-bar"},
  processor = "duo-stars-mutant-neuron",
  core = "duo-stars-mutant-cortex",
  fuel = "duo-stars-biofuel",
  building = {name = "duo-stars-mutation-vat"},
  generator = {name = "duo-stars-spore-burner"},
  rock = {source = "iron-stromatolite", name = "duo-stars-muta-rock"},
  look = {key = "muta", body = {r = 0.36, g = 0.42, b = 0.30, a = 1}, rocket = {r = 0.64, g = 0.72, b = 0.56, a = 1},
    light = {r = 0.75, g = 0.45, b = 1.0, a = 1}, flame = {r = 0.82, g = 0.62, b = 1.0, a = 1},
    smoke = {r = 0.55, g = 0.7, b = 0.45, a = 0.8}},
}
