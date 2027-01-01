-- Titanium comes back raw from Lumen and is refined on Nauvis, as titanium
-- really is (Kroll and Hunter processes), in a loop of salt:
--   * chlorination (chemical plant): raw titanium, coal and chlorine give
--     titanium chloride;
--   * reduction (chemical plant): chloride and caustic soda give a titanium
--     sponge, and the salt goes back to the cell as brine;
--   * remelting (arc furnace): the sponge becomes the plate every recipe uses.
-- One chlor-alkali cell feeds four machines of each step, and the soda it
-- makes along with the chlorine finds its use.

local graphics = require("lib.graphics")
local recipes = require("lib.recipes")

local CHLORIDE, SPONGE, PLATE = "duo-stars-titanium-chloride", "duo-stars-titanium-sponge", "duo-stars-titanium-plate"
local REFINING = "duo-stars-titanium-refining"

local chloride = table.deepcopy(data.raw.fluid["sulfuric-acid"])
chloride.name = CHLORIDE
chloride.icon = nil
chloride.icons = graphics.icon(CHLORIDE)
chloride.base_color = {r = 0.62, g = 0.78, b = 0.70, a = 1}
chloride.flow_color = chloride.base_color
chloride.order = "z[duo-stars]-l"
chloride.subgroup = "fluid"

local function recipe(params)
  return {
    type = "recipe", name = params.name, categories = {params.category}, energy_required = 4, enabled = false,
    allow_productivity = true, auto_recycle = false,
    ingredients = params.ingredients, results = params.results, main_product = params.main,
    icons = params.icons, subgroup = "duo-stars-petrochemistry", order = params.order,
  }
end

data:extend({
  chloride,
  {type = "item", name = SPONGE, icons = graphics.icon(SPONGE), subgroup = "duo-stars-petrochemistry",
    order = "d", stack_size = 100, weight = 1000},
  recipe{name = CHLORIDE, category = "chemistry", order = "q1",
    ingredients = {
      {type = "item", name = "duo-stars-raw-titanium", amount = 5},
      {type = "item", name = "coal", amount = 1},
      {type = "fluid", name = "duo-stars-chlorine", amount = 50},
    },
    results = {{type = "fluid", name = CHLORIDE, amount = 50}}},
  recipe{name = SPONGE, category = "chemistry", order = "q2", main = SPONGE,
    ingredients = {
      {type = "fluid", name = CHLORIDE, amount = 50},
      {type = "fluid", name = "duo-stars-caustic-soda", amount = 20},
    },
    results = {
      {type = "item", name = SPONGE, amount = 5},
      -- The salt is only given back: productivity never makes more of it.
      {type = "fluid", name = "duo-stars-brine", amount = 40, ignored_by_productivity = 40},
    }},
  recipe{name = "duo-stars-titanium-remelting", category = "duo-stars-arc-synthesis", order = "q3",
    -- the sponge in the corner, or it looks like the plate itself in the Factoriopedia
    icons = {graphics.icon(PLATE)[1], {icon = graphics.path("icons/" .. SPONGE .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}},
    ingredients = {{type = "item", name = SPONGE, amount = 5}},
    results = {{type = "item", name = PLATE, amount = 5}}},
})
recipes.made_by["duo-stars-raw-titanium"] = "duo-stars-titanium-sorting"
recipes.made_by[PLATE] = "duo-stars-titanium-remelting"
recipes.made_by["duo-stars-lumen-data"] = "duo-stars-lumen-survey-data"

-- Right after the first raw titanium: the metal of the inner moons' probes.
recipes.technology{name = REFINING, count = 300,
  packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack"},
  prerequisites = {"duo-stars-lumen-discovery", "duo-stars-nitric-acid", "duo-stars-brine-electrolysis"},
  recipes = {CHLORIDE, SPONGE, "duo-stars-titanium-remelting"}}
