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
  [2] = {{"steel-plate", 1}, {"electronic-circuit", 1}, {"duo-stars-solder", 2}},
  [3] = {{"advanced-circuit", 1}, {"plastic-bar", 1}, {"duo-stars-silicon-wafer", 1}},
  [4] = {{"processing-unit", 1}, {"low-density-structure", 1}, {"duo-stars-titanium-plate", 2}},
  [5] = {{"processing-unit", 2}, {"duo-stars-gold-plate", 2}, {"duo-stars-silver-plate", 2}, {"duo-stars-mutanium-bar", 2}},
  [6] = {{"quantum-processor", 1}, {"low-density-structure", 3}, {"duo-stars-cryonite-crystal", 2}},
}

-- Science for the technology that unlocks tier N.
config.science = {
  [1] = {count = 50, time = 10, packs = {"automation-science-pack"}},
  [2] = {count = 100, time = 15, packs = {"automation-science-pack", "logistic-science-pack"}},
  [3] = {count = 250, time = 30, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack"}},
  [4] = {count = 500, time = 30, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack"}},
  [5] = {count = 750, time = 45, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack",
    "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack"}},
  [6] = {count = 1000, time = 60, packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
    "production-science-pack", "utility-science-pack", "space-science-pack",
    "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack",
    "cryogenic-science-pack"}},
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

-- Technology groups: one technology per group and tier.
config.groups = {"production", "logistics", "inserters", "electricity", "defense", "energy", "robots",
  "equipment", "lightning", "tesla-turret", "foundry", "electromagnetic-plant", "biochamber", "cryogenic-plant"}

-- Generic stat multiplier relative to the line's vanilla tier 1.
config.multiplier = {1, 1.5, 2, 2.5, 3, 3.75}

return config
