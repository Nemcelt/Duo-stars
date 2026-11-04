-- Central balance table for building tiers. Rebalancing a tier means changing
-- numbers here, not in the generator.

local config = {}

-- Highest tier generated. Raised as new materials become available.
config.max_tier = 6

-- Size classes scale material amounts and crafting time of tier recipes.
config.size_class = {
  small  = {amount = 1,  time = 0.5},
  medium = {amount = 4,  time = 5},
  large  = {amount = 10, time = 10},
}

-- Materials added to every tier N recipe (on top of one tier N-1 building).
-- Amounts are per "small" building; medium and large multiply them.
config.materials = {
  [2] = {{"duo-stars-frame-2", 1}, {"duo-stars-board-2", 1}},
  [3] = {{"duo-stars-frame-3", 1}, {"duo-stars-board-3", 1}},
  [4] = {{"duo-stars-frame-4", 1}, {"duo-stars-board-4", 1}},
  [5] = {{"duo-stars-frame-5", 1}, {"duo-stars-board-5", 1}},
  [6] = {{"duo-stars-frame-6", 1}, {"duo-stars-board-6", 1}},
}

-- Science for the technology that unlocks tier N. From tier 4, the data of
-- the satellites that tier is made from.
config.science = {
  [1] = {count = 50, time = 10, packs = {"automation-science-pack"}},
  [2] = {count = 100, time = 15, packs = {"automation-science-pack", "logistic-science-pack"}},
  [3] = {count = 250, time = 30, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}},
  [4] = {count = 500, time = 30, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack", "duo-stars-lumen-data"}},
  [5] = {count = 750, time = 45, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack",
    "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack",
    "duo-stars-cendre-data", "duo-stars-ion-data", "duo-stars-muta-data"}},
  [6] = {count = 1000, time = 60, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack",
    "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack",
    "cryogenic-science-pack", "duo-stars-givre-data"}},
}

-- Vanilla technologies a tier N technology always depends on.
config.prerequisites = {
  [1] = {"logistics"},
  [2] = {"logistic-science-pack"},
  [3] = {"chemical-science-pack"},
  [4] = {"space-science-pack"},
  [5] = {"metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack"},
  [6] = {"cryogenic-science-pack"},
}

-- Technology groups: one technology per group and tier. Each line is its own
-- group (its "group" in lines.lua is its id) except these shared ones.
config.groups = {"logistics", "equipment", "steam-power", "green-power", "nuclear-power",
  "oil-processing", "fluid-handling", "gas-processing", "petrochemistry", "rail", "artillery"}

-- Tier materials (graphics.material_tier): the kit of parts a generated tier
-- gets from its footprint, the smaller side of its selection box in tiles.
-- Smaller buildings (belts, inserters, poles, pipes, walls, pumps) and
-- equipment only get the material mark on their icon. A line can choose with
-- its `material` field: false for none, or a kit name.
config.material_kits = {
  {min_side = 4, kit = "large"},
  {min_side = 3, kit = "medium"},
  {min_side = 2, kit = "small"},
}

-- Generic stat multiplier relative to the line's vanilla tier 1.
config.multiplier = {1, 1.5, 2, 2.5, 3, 3.75}

return config
