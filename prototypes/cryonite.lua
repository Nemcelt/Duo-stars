-- What Givre sends out (prototypes/satellite-economy/givre.lua):
--   * frost cores go to Aquilo, where the cryogenic plant makes lithium seeds of
--     them: the cryogenic science pack needs them;
--   * raw cryonite goes to Nauvis with the cold of Givre in it: dissolving, it
--     cools hot glycol; a seed then makes crystals of the liquor, which heats as
--     much glycol again. So the glycol goes round between the two steps, one
--     machine each, without a cooling tower.
-- So cryonite needs both the moon and its planet.

local graphics = require("lib.graphics")
local recipes = require("lib.recipes")

local RAW, LIQUOR, CRYSTAL = "duo-stars-raw-cryonite", "duo-stars-cryonite-liquor", "duo-stars-cryonite-crystal"
local CORE, SEED = "duo-stars-frost-core", "duo-stars-lithium-seed"
local REFINING, CRYSTALLISATION = "duo-stars-cryonite-refining", "duo-stars-cryonite-crystallisation"
local GLYCOL, HOT_GLYCOL = "duo-stars-glycol", "duo-stars-hot-glycol"
local PACK = "cryogenic-science-pack"
local AQUILO = 300 -- its pressure

local liquor = table.deepcopy(data.raw.fluid["sulfuric-acid"])
liquor.name = LIQUOR
liquor.icon = nil
liquor.icons = graphics.icon(LIQUOR)
liquor.base_color = {r = 0.55, g = 0.86, b = 0.90, a = 1}
liquor.flow_color = liquor.base_color
liquor.order = "z[duo-stars]-n"
liquor.subgroup = "fluid"

data:extend({
  liquor,
  {type = "item", name = SEED, icons = graphics.icon(SEED), subgroup = "aquilo-processes", order = "z[duo-stars]-a",
    stack_size = 100, weight = 1000, default_import_location = "aquilo"},

  recipes.step{name = SEED, category = "cryogenics", pressure = AQUILO, subgroup = "aquilo-processes", order = "z[duo-stars]-a",
    ingredients = {{CORE, 1}, {"lithium-plate", 1}, {"fluoroketone-cold", 10, "fluid"}},
    results = {{SEED, 5}, {"fluoroketone-hot", 5, "fluid"}}},
  recipes.step{name = LIQUOR, category = "chemistry", order = "u1",
    ingredients = {{RAW, 5}, {HOT_GLYCOL, 40, "fluid"}}, results = {{LIQUOR, 50, "fluid"}, {GLYCOL, 40, "fluid"}}},
  recipes.step{name = CRYSTALLISATION, category = "cryogenics", time = 8, order = "u2", corner = SEED,
    ingredients = {{SEED, 1}, {LIQUOR, 50, "fluid"}, {GLYCOL, 40, "fluid"}}, results = {{CRYSTAL, 5}, {HOT_GLYCOL, 40, "fluid"}}},
})

local made_by = recipes.made_by
made_by[RAW] = "duo-stars-cryonite-quenching"
made_by["duo-stars-cryo-chip"] = "duo-stars-cooled-cryo-chip"
made_by[CORE] = "duo-stars-cooled-frost-core"
made_by["duo-stars-givre-data"] = "duo-stars-givre-survey-data"
made_by[CRYSTAL] = CRYSTALLISATION

recipes.unlock(PACK, {SEED})

recipes.technology{name = REFINING, count = 300,
  packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack", PACK},
  prerequisites = {PACK, "duo-stars-glycol"},
  recipes = {LIQUOR, CRYSTALLISATION}}
