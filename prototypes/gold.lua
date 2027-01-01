-- What Cendre sends out (prototypes/satellite-economy/cendre.lua):
--   * ember cores go to Vulcanus, where the foundry makes a lava flux of them:
--     the metallurgic science pack needs it;
--   * raw gold goes to Nauvis, where acid dissolves it, as gold really is
--     refined, and the arc furnace brings it out with the flux. Most of the
--     acid comes back.
-- So gold needs both the moon and its planet. One arc furnace of nitric acid
-- feeds four machines of each step.

local graphics = require("lib.graphics")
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
  {type = "item", name = FLUX, icons = graphics.icon(FLUX), subgroup = "vulcanus-processes", order = "z[duo-stars]-a",
    stack_size = 100, weight = 1000, default_import_location = "vulcanus"},

  -- Vulcanus only, as its science pack.
  {type = "recipe", name = FLUX, categories = {"metallurgy"}, energy_required = 8, enabled = false,
    allow_productivity = true, auto_recycle = false,
    surface_conditions = {{property = "pressure", min = 4000, max = 4000}},
    ingredients = {
      {type = "item", name = CORE, amount = 1},
      {type = "item", name = "calcite", amount = 2},
      {type = "fluid", name = "lava", amount = 200},
    },
    results = {{type = "item", name = FLUX, amount = 10}}},

  {type = "recipe", name = SOLUTION, categories = {"chemistry"}, energy_required = 4, enabled = false,
    allow_productivity = true, auto_recycle = false, subgroup = "duo-stars-petrochemistry", order = "r1",
    ingredients = {
      {type = "item", name = RAW, amount = 5},
      {type = "fluid", name = "duo-stars-nitric-acid", amount = 30},
      {type = "fluid", name = "duo-stars-chlorine", amount = 20},
    },
    results = {{type = "fluid", name = SOLUTION, amount = 50}}},
  {type = "recipe", name = RECOVERY, categories = {"duo-stars-arc-synthesis"}, energy_required = 4, enabled = false,
    allow_productivity = true, auto_recycle = false, subgroup = "duo-stars-petrochemistry", order = "r2", main_product = PLATE,
    -- the flux in the corner, or it looks like the ingot itself in the Factoriopedia
    icons = {graphics.icon(PLATE)[1], {icon = graphics.path("icons/" .. FLUX .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
    ingredients = {
      {type = "fluid", name = SOLUTION, amount = 50},
      {type = "item", name = FLUX, amount = 1},
    },
    results = {
      {type = "item", name = PLATE, amount = 5},
      -- The acid is only given back: productivity never makes more of it.
      {type = "fluid", name = "duo-stars-nitric-acid", amount = 20, ignored_by_productivity = 20},
    }},
})

local made_by = recipes.made_by
made_by["duo-stars-hot-gold"] = "duo-stars-gold-casting"
made_by[RAW] = "duo-stars-gold-casting" -- once cold
made_by["duo-stars-gold-circuit"] = "duo-stars-hot-gold-circuit"
made_by[CORE] = "duo-stars-hot-ember-core"
made_by["duo-stars-cendre-data"] = "duo-stars-cendre-survey-data"
made_by[PLATE] = RECOVERY

recipes.unlock(METALLURGIC, {FLUX})

recipes.technology{name = REFINING, count = 300,
  packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack", METALLURGIC},
  prerequisites = {METALLURGIC, "duo-stars-nitric-acid", "duo-stars-brine-electrolysis"},
  recipes = {SOLUTION, RECOVERY}}
