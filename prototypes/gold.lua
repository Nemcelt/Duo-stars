-- What Cendre sends out (prototypes/satellite-economy/cendre.lua):
--   * ember cores go to Vulcanus, where the foundry makes a lava flux of them:
--     the metallurgic science pack needs it;
--   * raw gold goes to Nauvis, where acid dissolves it, as gold really is
--     refined, and the arc furnace brings it out with the flux. Most of the
--     acid comes back.
-- So gold needs both the moon and its planet. One arc furnace of nitric acid
-- feeds four machines of each step.

local graphics = require("lib.graphics")
local moon_looks = require("prototypes.satellite-economy.moon-looks")
local recipes = require("lib.recipes")

local RAW, SOLUTION, PLATE = "duo-stars-raw-gold", "duo-stars-gold-solution", "duo-stars-gold-plate"
local CORE, FLUX = "duo-stars-ember-core", "duo-stars-lava-flux"
local REFINING, RECOVERY = "duo-stars-gold-refining", "duo-stars-gold-recovery"
local METALLURGIC = "metallurgic-science-pack"

local solution = table.deepcopy(data.raw.fluid["sulfuric-acid"])
solution.name = SOLUTION
solution.icon = nil
solution.icons = graphics.icon(SOLUTION)
solution.base_color = {r = 0.95, g = 0.68, b = 0.12, a = 1}
solution.flow_color = solution.base_color
solution.order = "z[duo-stars]-m"
solution.subgroup = "fluid"

data:extend({
  solution,
  {type = "item", name = FLUX, icons = graphics.icon(FLUX), pictures = moon_looks.shining(FLUX), subgroup = "vulcanus-processes", order = "z[duo-stars]-a",
    stack_size = 100, weight = 1000, default_import_location = "vulcanus"},

  -- Vulcanus only, as its science pack. 5 a core: with the foundry's own
  -- productivity, a rocket of cores makes as many packs as a rocket of gold did.
  recipes.step{name = FLUX, category = "metallurgy", time = 8, pressure = 4000, subgroup = "vulcanus-processes", order = "z[duo-stars]-a",
    ingredients = {{CORE, 1}, {"calcite", 2}, {"lava", 200, "fluid"}}, results = {{FLUX, 5}}},
  recipes.step{name = SOLUTION, category = "chemistry", order = "r1",
    ingredients = {{RAW, 5}, {"duo-stars-nitric-acid", 30, "fluid"}, {"duo-stars-chlorine", 20, "fluid"}},
    results = {{SOLUTION, 50, "fluid"}}},
  -- The flux in the corner, or it looks like the ingot itself in the Factoriopedia.
  recipes.step{name = RECOVERY, category = "duo-stars-arc-synthesis", order = "r2", corner = FLUX,
    ingredients = {{SOLUTION, 50, "fluid"}, {FLUX, 1}},
    results = {{PLATE, 5}, {"duo-stars-nitric-acid", 20, "fluid"}}},
})

local made_by = recipes.made_by
for _, gold in pairs({"duo-stars-white-gold", "duo-stars-red-gold", RAW}) do made_by[gold] = "duo-stars-gold-pouring" end -- it cools
made_by["duo-stars-gold-circuit"] = "duo-stars-white-gold-circuit"
made_by[CORE] = "duo-stars-red-ember-core"
made_by["duo-stars-cendre-data"] = "duo-stars-cendre-survey-data"
made_by[PLATE] = RECOVERY

recipes.unlock(METALLURGIC, {FLUX})

recipes.technology{name = REFINING, count = 300,
  packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack", METALLURGIC},
  prerequisites = {METALLURGIC, "duo-stars-nitric-acid", "duo-stars-brine-electrolysis"},
  recipes = {SOLUTION, RECOVERY}}
