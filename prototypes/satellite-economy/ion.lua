-- Ion, the storm moon of Fulgora: ionised debris, ion crystals charged by
-- the storms, and silver. The ion coil makes ion capacitors and silver
-- cores; lightning rods catch the storms.

require("prototypes.satellite-economy.standard").create{
  satellite = "duo-stars-ion",
  id = 3,
  order = "c",
  light = {r = 0.45, g = 0.85, b = 1.0},
  category = "duo-stars-ionisation",
  mixed = {name = "duo-stars-ion-debris", tint = {r = 0.50, g = 0.52, b = 0.60, a = 1}, map_color = {0.42, 0.44, 0.52}, density = 10},
  exotic = {name = "duo-stars-ion-crystal", glow = true, fuel = "3MJ",
    tint = {r = 0.40, g = 0.85, b = 1.0, a = 1}, map_color = {0.35, 0.80, 1.0}},
  metal = {ore = "duo-stars-silver-ore", plate = "duo-stars-silver-plate"},
  processor = "duo-stars-ion-capacitor",
  core = "duo-stars-silver-core",
  fuel = "duo-stars-ion-cell",
  building = {name = "duo-stars-ion-coil"},
  generator = {name = "duo-stars-ion-dynamo"},
  rock = {source = "fulgurite", name = "duo-stars-ion-rock", tint = {r = 0.6, g = 0.75, b = 1.0, a = 1}},
  -- The vanilla lightning rod is made only where the magnetic field is 99: Fulgora and Ion.
  unlocks = {power = {"lightning-rod"}},
  look = {key = "ion", body = {r = 0.32, g = 0.36, b = 0.48, a = 1}, rocket = {r = 0.62, g = 0.68, b = 0.82, a = 1},
    light = {r = 0.45, g = 0.85, b = 1.0, a = 1}, flame = {r = 0.6, g = 0.85, b = 1.0, a = 1},
    smoke = {r = 0.6, g = 0.7, b = 0.9, a = 0.8}},
}
