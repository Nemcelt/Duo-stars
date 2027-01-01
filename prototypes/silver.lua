-- What Ion sends out (prototypes/satellite-economy/ion.lua):
--   * silver cores go to Fulgora, where the electromagnetic plant makes holmium
--     electrodes of them: the electromagnetic science pack needs them;
--   * raw silver goes to Nauvis, refined as silver really is: oxygen takes its
--     lead away in the converter (cupellation), then electrolysis finishes the
--     work with an electrode. The lead has to be used or stored.
-- So silver needs both the moon and its planet. One air separator feeds four
-- machines of each step.

local graphics = require("lib.graphics")
local recipes = require("lib.recipes")

local RAW, ANODE, PLATE = "duo-stars-raw-silver", "duo-stars-silver-anode", "duo-stars-silver-plate"
local CORE, ELECTRODE = "duo-stars-silver-core", "duo-stars-holmium-electrode"
local REFINING, ELECTROLYSIS = "duo-stars-silver-refining", "duo-stars-silver-electrolysis"
local PACK = "electromagnetic-science-pack"
local FULGORA = 800 -- its pressure: Ion has the same magnetic field

data:extend({
  {type = "item", name = ELECTRODE, icons = graphics.icon(ELECTRODE), subgroup = "fulgora-processes", order = "z[duo-stars]-a",
    stack_size = 100, weight = 1000, default_import_location = "fulgora"},
  {type = "item", name = ANODE, icons = graphics.icon(ANODE), subgroup = "duo-stars-petrochemistry", order = "e",
    stack_size = 100, weight = 1000},

  recipes.step{name = ELECTRODE, category = "electromagnetics", pressure = FULGORA, subgroup = "fulgora-processes", order = "z[duo-stars]-a",
    ingredients = {{CORE, 1}, {"holmium-plate", 1}, {"electrolyte", 10, "fluid"}}, results = {{ELECTRODE, 5}}},
  recipes.step{name = ANODE, category = "duo-stars-oxygen-steelmaking", order = "s1",
    ingredients = {{RAW, 5}, {"duo-stars-oxygen", 20, "fluid"}}, results = {{ANODE, 5}, {"duo-stars-lead-plate", 1}}},
  recipes.step{name = ELECTROLYSIS, category = "duo-stars-electrolysis", order = "s2", corner = ELECTRODE,
    ingredients = {{ANODE, 5}, {ELECTRODE, 1}}, results = {{PLATE, 5}}},
})

local made_by = recipes.made_by
made_by["duo-stars-ion-cell"] = "duo-stars-ion-cell-charging"
made_by["duo-stars-negative-ion-cell"] = "duo-stars-ion-cell-charging"
made_by[RAW] = "duo-stars-silver-sorting"
made_by["duo-stars-ion-capacitor"] = "duo-stars-negative-ion-capacitor"
made_by[CORE] = "duo-stars-polarised-silver-core"
made_by["duo-stars-ion-data"] = "duo-stars-ion-survey-data"
made_by[PLATE] = ELECTROLYSIS

recipes.unlock(PACK, {ELECTRODE})

recipes.technology{name = REFINING, count = 300,
  packs = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack", PACK},
  prerequisites = {PACK, "duo-stars-oxygen-steelmaking", "duo-stars-brine-electrolysis"},
  recipes = {ANODE, ELECTROLYSIS}}
