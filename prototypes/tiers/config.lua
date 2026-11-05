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
-- Amounts are per "small" building; medium and large multiply them, rounded
-- up (0.75: 1 for small, 3 for medium, 8 for large). The trade part (below)
-- takes a quarter of the frame's place; the board stays whole.
config.materials = {
  [2] = {{"duo-stars-frame-2", 0.75}, {"duo-stars-board-2", 1}},
  [3] = {{"duo-stars-frame-3", 0.75}, {"duo-stars-board-3", 1}},
  [4] = {{"duo-stars-frame-4", 0.75}, {"duo-stars-board-4", 1}},
  [5] = {{"duo-stars-frame-5", 0.75}, {"duo-stars-board-5", 1}},
  [6] = {{"duo-stars-frame-6", 0.75}, {"duo-stars-board-6", 1}},
}

-- Trade part added to every tier N recipe of a line with a `trade`
-- (prototypes/tiers/lines.lua, prototypes/trade-parts.lua), scaled by size
-- class like the materials. Lines without a trade (belts, labs, robots,
-- roboports, equipment) only take the frame and the board.
local function trade(prefix, amount)
  local by_tier = {}
  for tier = 2, 6 do by_tier[tier] = {prefix .. "-" .. tier, amount} end
  return by_tier
end
config.trade_parts = {
  mechanics = trade("duo-stars-bearing", 1),
  fluids    = trade("duo-stars-valve-block", 1),
  electric  = trade("duo-stars-stator", 1),
  heat      = trade("duo-stars-refractory", 1),
  defense   = trade("duo-stars-sight", 1),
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
  "oil-processing", "fluid-handling", "gas-processing", "petrochemistry", "artillery"}

-- Deep deposits (lib/resources.lua, docs/NAUVIS.md part D): from this tier,
-- the lines below also mine these resource categories.
config.deep_mining = {
  min_tier = 3,
  lines = {
    ["electric-mining-drill"] = "duo-stars-deep",
    pumpjack = "duo-stars-deep-fluid",
  },
}

-- Locomotive speed research (prototypes/train-speed.lua, scripts/train-speed.lua):
-- one level per science tier from green science. `bonus` is the top speed each
-- level adds, relative to the vanilla locomotive (+10 % each, +50 % in all);
-- `science` names the config.science entry whose packs and time it costs.
-- Read in the control stage too: plain numbers only.
config.locomotive_speed = {
  {bonus = 0.1, science = 2, count = 200},
  {bonus = 0.1, science = 3, count = 400},
  {bonus = 0.1, science = 4, count = 600},
  {bonus = 0.1, science = 5, count = 800},
  {bonus = 0.1, science = 6, count = 1000},
}

-- Generic stat multiplier relative to the line's vanilla tier 1.
config.multiplier = {1, 1.5, 2, 2.5, 3, 3.75}

return config
