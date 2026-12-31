-- Deep mining research (config.deep_mining.research): deep deposits
-- (prototypes/nauvis-resources.lua) stay closed until it is done, after
-- the space science, whatever the tier of the drill.
--
-- Factorio has no research effect that opens a resource category, so
-- scripts/deep-mining.lua stops the drills placed on a deep deposit until then.

local config = require("prototypes.tiers.config").deep_mining
local technology_name = require("prototypes.tiers.generator").technology_name
local graphics = require("lib.graphics")

local research = config.research
local drill_technology = technology_name("electric-mining-drill", config.min_tier)

local ingredients = {}
for _, pack in ipairs(research.packs) do table.insert(ingredients, {pack, 1}) end

-- The drill that reaches the deposits, with the deep ore in a corner.
local drill_icons = data.raw.technology[drill_technology].icons
local ore = graphics.icon("duo-stars-deep-iron-ore")[1]
local icons = {
  table.deepcopy(drill_icons[1]),
  {icon = ore.icon, icon_size = ore.icon_size or 64, scale = 0.9, shift = {36, 36}, floating = true},
}

data:extend({{
  type = "technology",
  name = config.technology,
  icons = icons,
  effects = {{type = "nothing", icons = graphics.icon("duo-stars-deep-iron-ore"),
    effect_description = {"duo-stars.deep-mining-effect"}}},
  prerequisites = {"utility-science-pack", "space-science-pack", drill_technology},
  unit = {count = research.count, time = research.time, ingredients = ingredients},
}})
