-- What Muta sends out (prototypes/satellite-economy/muta.lua):
--   * mutant cortices go to Gleba, where the biochamber makes an enzyme of them:
--     the agricultural science pack needs it;
--   * living mutanium goes to Nauvis: the enzyme digests it with caustic soda,
--     and the alloy furnace anneals the paste under nitrogen. The enzyme spoils
--     in an hour: better a few often than a rocket of them in advance.
-- So mutanium needs both the moon and its planet. One air separator feeds four
-- machines of each step.

local graphics = require("lib.graphics")
local recipes = require("lib.recipes")

local LIVING, PASTE, BAR = "duo-stars-living-mutanium", "duo-stars-mutanium-paste", "duo-stars-mutanium-bar"
local CORTEX, ENZYME = "duo-stars-mutant-cortex", "duo-stars-mutant-enzyme"
local REFINING, ANNEALING = "duo-stars-mutanium-refining", "duo-stars-mutanium-annealing"
local PACK = "agricultural-science-pack"
local GLEBA = 2000 -- its pressure
local FRESH = 60 * 60 * 60 -- ticks, an hour

data:extend({
  {type = "item", name = ENZYME, icons = graphics.icon(ENZYME), subgroup = "agriculture-processes", order = "z[duo-stars]-a",
    stack_size = 100, weight = 1000, default_import_location = "gleba", spoil_ticks = FRESH, spoil_result = "spoilage"},
  {type = "item", name = PASTE, icons = graphics.icon(PASTE), subgroup = "duo-stars-petrochemistry", order = "f",
    stack_size = 100, weight = 1000},

  recipes.step{name = ENZYME, category = "organic", pressure = GLEBA, subgroup = "agriculture-processes", order = "z[duo-stars]-a",
    ingredients = {{CORTEX, 1}, {"bioflux", 1}, {"water", 15, "fluid"}}, results = {{ENZYME, 5}}},
  recipes.step{name = PASTE, category = "chemistry", order = "t1",
    ingredients = {{LIVING, 5}, {ENZYME, 1}, {"duo-stars-caustic-soda", 20, "fluid"}}, results = {{PASTE, 5}}},
  recipes.step{name = ANNEALING, category = "duo-stars-alloying", order = "t2", corner = PASTE,
    ingredients = {{PASTE, 5}, {"duo-stars-nitrogen", 30, "fluid"}}, results = {{BAR, 5}}},
})

local made_by = recipes.made_by
made_by[LIVING] = "duo-stars-mutanium-encystment"
for _, flesh in pairs({"duo-stars-wild-mutanium", "duo-stars-necrosis"}) do made_by[flesh] = "duo-stars-wild-mutanium-culture" end -- it rots
made_by["duo-stars-bile"] = "duo-stars-bile-pressing"
made_by["duo-stars-mutant-neuron"] = "duo-stars-wild-mutant-neuron"
made_by[CORTEX] = "duo-stars-wild-mutant-cortex"
made_by["duo-stars-muta-data"] = "duo-stars-muta-survey-data"
made_by[BAR] = ANNEALING

recipes.unlock(PACK, {ENZYME})

-- Ore washing gives caustic soda alone, without chlorine to get rid of.
recipes.technology{name = REFINING, count = 300,
  packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack", PACK},
  prerequisites = {PACK, "duo-stars-air-separation", "duo-stars-ore-washing"},
  recipes = {PASTE, ANNEALING}}
