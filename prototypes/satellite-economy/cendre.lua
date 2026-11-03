-- Cendre, the ash moon of Vulcanus: slag, ember ash that burns and binds,
-- and gold. The ash crucible makes gold circuits and ember cores.

require("prototypes.satellite-economy.standard").create{
  satellite = "duo-stars-cendre",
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
  fuel = "duo-stars-ember-fuel",
  building = {name = "duo-stars-ash-crucible"},
  generator = {name = "duo-stars-ember-hearth"},
  rock = {source = "huge-volcanic-rock", name = "duo-stars-cendre-rock"},
  look = {key = "cendre", body = {r = 0.42, g = 0.34, b = 0.32, a = 1}, rocket = {r = 0.72, g = 0.62, b = 0.56, a = 1},
    light = {r = 1.0, g = 0.55, b = 0.2, a = 1}, flame = {r = 1.0, g = 0.75, b = 0.45, a = 1},
    smoke = {r = 0.5, g = 0.45, b = 0.42, a = 0.8}},
}
