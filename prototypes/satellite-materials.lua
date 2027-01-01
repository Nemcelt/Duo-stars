-- Satellite materials: parts made from each satellite metal, the alloys of
-- the alloy furnace (Titacier, Argenfer, Goldanium, Cryolithe and the Duo
-- alloy, made of all five), and the frames and control boards of building
-- tiers 4 to 6. Each planet's science pack needs its satellite's part, so the
-- satellite stays a supply line once surveyed.

local recipes = require("lib.recipes")
local item, recipe = recipes.item, recipes.recipe

local ALLOYING = "duo-stars-alloying"
local auto, logistic, chemical, production, utility, space =
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "production-science-pack", "utility-science-pack", "space-science-pack"
local metallurgic, electromagnetic, agricultural, cryogenic =
  "metallurgic-science-pack", "electromagnetic-science-pack", "agricultural-science-pack", "cryogenic-science-pack"

data:extend({
  item("duo-stars-titacier", "duo-stars-alloys", "b"),
  item("duo-stars-argenfer", "duo-stars-alloys", "c"),
  item("duo-stars-goldanium", "duo-stars-alloys", "d"),
  item("duo-stars-cryolithe", "duo-stars-alloys", "e"),
  item("duo-stars-duo-alloy", "duo-stars-alloys", "f", 50),

  item("duo-stars-titanium-gear-wheel", "duo-stars-parts", "g"),
  item("duo-stars-titanium-pipe", "duo-stars-parts", "h"),
  item("duo-stars-gold-wire", "duo-stars-parts", "i", 200),
  item("duo-stars-silver-paste", "duo-stars-parts", "j"),
  item("duo-stars-mutanium-rod", "duo-stars-parts", "k"),
  item("duo-stars-cryonite-lens", "duo-stars-parts", "l"),

  item("duo-stars-frame-4", "duo-stars-components", "a4", 50),
  item("duo-stars-board-4", "duo-stars-components", "b4", 50),
  item("duo-stars-frame-5", "duo-stars-components", "a5", 50),
  item("duo-stars-board-5", "duo-stars-components", "b5", 50),
  item("duo-stars-frame-6", "duo-stars-components", "a6", 50),
  item("duo-stars-board-6", "duo-stars-components", "b6", 50),

  -- Parts.
  recipe{name = "duo-stars-titanium-gear-wheel", ingredients = {{"duo-stars-titanium-plate", 2}}},
  recipe{name = "duo-stars-titanium-pipe", ingredients = {{"duo-stars-titanium-plate", 1}}},
  recipe{name = "duo-stars-gold-wire", ingredients = {{"duo-stars-gold-plate", 1}}, result = 3},
  recipe{name = "duo-stars-silver-paste", time = 2, ingredients = {{"duo-stars-silver-plate", 2}, {"plastic-bar", 1}}, result = 2},
  recipe{name = "duo-stars-mutanium-rod", ingredients = {{"duo-stars-mutanium-bar", 1}}, result = 2},
  recipe{name = "duo-stars-cryonite-lens", time = 3, ingredients = {{"duo-stars-cryonite-crystal", 1}, {"duo-stars-lens", 1}}},

  -- Alloys.
  recipe{name = "duo-stars-titacier", category = ALLOYING, time = 8, result = 3,
    ingredients = {{"steel-plate", 2}, {"duo-stars-titanium-plate", 2}}},
  recipe{name = "duo-stars-argenfer", category = ALLOYING, time = 8, result = 4,
    ingredients = {{"iron-plate", 3}, {"duo-stars-silver-plate", 1}}},
  recipe{name = "duo-stars-goldanium", category = ALLOYING, time = 10, result = 2,
    ingredients = {{"duo-stars-gold-plate", 1}, {"duo-stars-mutanium-bar", 1}}},
  recipe{name = "duo-stars-cryolithe", category = ALLOYING, time = 10, result = 2,
    ingredients = {{"duo-stars-cryonite-crystal", 1}, {"duo-stars-silicon", 2}}},
  recipe{name = "duo-stars-duo-alloy", category = ALLOYING, time = 16,
    ingredients = {{"duo-stars-titacier", 1}, {"duo-stars-argenfer", 1}, {"duo-stars-goldanium", 1}, {"duo-stars-cryolithe", 1}}},

  -- Building tier components: none takes the one of the tier below (owner's
  -- rule), the building itself already does.
  recipe{name = "duo-stars-frame-4", time = 4,
    ingredients = {{"duo-stars-titacier", 2}, {"duo-stars-titanium-gear-wheel", 2}, {"duo-stars-titanium-pipe", 1}}},
  recipe{name = "duo-stars-board-4", time = 4,
    ingredients = {{"processing-unit", 1}, {"duo-stars-silicon-wafer", 2}}},
  recipe{name = "duo-stars-frame-5", time = 5,
    ingredients = {{"duo-stars-argenfer", 2}, {"duo-stars-goldanium", 1}, {"duo-stars-mutanium-rod", 2}}},
  recipe{name = "duo-stars-board-5", time = 5,
    ingredients = {{"processing-unit", 1}, {"duo-stars-gold-wire", 4}, {"duo-stars-silver-paste", 2}}},
  recipe{name = "duo-stars-frame-6", time = 6,
    ingredients = {{"duo-stars-cryolithe", 2}, {"duo-stars-duo-alloy", 1}}},
  recipe{name = "duo-stars-board-6", time = 6,
    ingredients = {{"quantum-processor", 1}, {"duo-stars-cryonite-lens", 1}}},
})

-- The refining of each satellite's metal on Nauvis unlocks its parts and its
-- alloy (prototypes/titanium.lua, gold.lua, silver.lua, mutanium.lua, cryonite.lua).
recipes.unlock("duo-stars-titanium-refining", {"duo-stars-titanium-gear-wheel", "duo-stars-titanium-pipe", "duo-stars-titacier"})
recipes.require_ingredients("duo-stars-lumen-discovery") -- its survey probe
recipes.unlock("duo-stars-gold-refining", {"duo-stars-gold-wire"})
recipes.unlock("duo-stars-silver-refining", {"duo-stars-silver-paste", "duo-stars-argenfer"})
recipes.unlock("duo-stars-mutanium-refining", {"duo-stars-mutanium-rod"})
recipes.unlock("duo-stars-cryonite-refining", {"duo-stars-cryonite-lens", "duo-stars-cryolithe"})
recipes.require_ingredients("duo-stars-givre-discovery") -- its survey probe

recipes.technology{name = "duo-stars-goldanium", count = 300, packs = {auto, logistic, chemical, space,
  "duo-stars-cendre-data", "duo-stars-muta-data"}, recipes = {"duo-stars-goldanium"}}
recipes.technology{name = "duo-stars-duo-alloy", count = 500, time = 60, packs = {auto, logistic, chemical, space,
  "duo-stars-lumen-data", "duo-stars-cendre-data", "duo-stars-ion-data", "duo-stars-muta-data", "duo-stars-givre-data"},
  recipes = {"duo-stars-duo-alloy"}}

recipes.technology{name = "duo-stars-tier-4-components", count = 300, packs = {auto, logistic, chemical, space, "duo-stars-lumen-data"},
  prerequisites = {"duo-stars-tier-3-components"}, recipes = {"duo-stars-frame-4", "duo-stars-board-4"}}
recipes.technology{name = "duo-stars-tier-5-components", count = 500, packs = {auto, logistic, chemical, production, utility, space,
  metallurgic, electromagnetic, agricultural}, prerequisites = {metallurgic, electromagnetic, agricultural, "duo-stars-tier-4-components"},
  recipes = {"duo-stars-frame-5", "duo-stars-board-5"}}
recipes.technology{name = "duo-stars-tier-6-components", count = 750, time = 60, packs = {auto, logistic, chemical, production,
  utility, space, metallurgic, electromagnetic, agricultural, cryogenic}, prerequisites = {cryogenic, "duo-stars-tier-5-components"},
  recipes = {"duo-stars-frame-6", "duo-stars-board-6"}}

-- Planet science needs the neighbouring satellite: Cendre sends the ember cores
-- of the lava flux (prototypes/gold.lua), Ion the silver cores of the electrodes
-- (prototypes/silver.lua), Muta the cortices of the enzyme (prototypes/mutanium.lua),
-- Givre the frost cores of the seeds (prototypes/cryonite.lua).
recipes.change({
  [metallurgic] = {add = {{"duo-stars-lava-flux", 1}}},
  [electromagnetic] = {add = {{"duo-stars-holmium-electrode", 1}}},
  [agricultural] = {add = {{"duo-stars-mutant-enzyme", 1}}},
  [cryogenic] = {add = {{"duo-stars-lithium-seed", 1}}},
})
