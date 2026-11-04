-- Givre, the frozen moon of Aquilo: moraine, frozen methane that burns and
-- binds, ice and cryonite. Buildings freeze: methane braziers (a small
-- heating tower) keep them warm. The cryo-forge makes cryo chips and frost
-- cores; neither it nor the methane engine ever freezes.

local graphics = require("lib.graphics")
local economy = require("lib.satellite-economy")
local satellite = require("lib.satellite")

local GIVRE, ID = "duo-stars-givre", 5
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
graphics.tint_sprites(brazier.picture, FROST)
data:extend({brazier})

require("prototypes.satellite-economy.standard").create{
  satellite = GIVRE,
  id = ID,
  order = "e",
  light = {r = 0.55, g = 0.85, b = 1.0},
  category = "duo-stars-cryo-forging",
  mixed = {name = "duo-stars-moraine", tint = {r = 0.55, g = 0.60, b = 0.68, a = 1}, map_color = {0.48, 0.52, 0.60}, density = 10},
  exotic = {name = "duo-stars-frozen-methane", glow = true, fuel = "4MJ",
    tint = {r = 0.70, g = 0.90, b = 1.0, a = 1}, map_color = {0.75, 0.92, 1.0}},
  metal = {ore = "duo-stars-cryonite-ore", plate = "duo-stars-cryonite-crystal"},
  processor = "duo-stars-cryo-chip",
  core = "duo-stars-frost-core",
  fuel = "duo-stars-liquid-methane",
  building = {name = "duo-stars-cryo-forge"},
  generator = {name = "duo-stars-methane-engine"},
  rock = {source = "huge-rock", name = "duo-stars-givre-rock", tint = FROST},
  unlocks = {refining = {brazier.name}},
  look = {key = "givre", body = {r = 0.50, g = 0.60, b = 0.70, a = 1}, rocket = {r = 0.78, g = 0.86, b = 0.96, a = 1},
    light = {r = 0.55, g = 0.85, b = 1.0, a = 1}, flame = {r = 0.7, g = 0.9, b = 1.0, a = 1},
    smoke = {r = 0.85, g = 0.9, b = 1.0, a = 0.8}},
}

local icon = table.deepcopy(graphics.base_icons(data.raw.item["heating-tower"]))
for _, layer in pairs(icon) do layer.tint = FROST end
economy.item(brazier.name, GIVRE, GIVRE .. "-buildings", "c", {icons = icon, place_result = brazier.name, stack_size = 20})
economy.recipe{name = brazier.name, id = ID, time = 4,
  ingredients = {{"stone-brick", 10}, {"iron-plate", 10}, {"duo-stars-frozen-methane", 10}}}
