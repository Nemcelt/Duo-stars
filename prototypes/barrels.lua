-- Barrels hold more (config.barrel_fluid): the base game makes a filled barrel
-- and its two recipes for every fluid, planet add-ons included, with 50 each.
-- Runs in data-final-fixes.lua, after that.

local amount = require("prototypes.tiers.config").barrel_fluid

local function set_fluid(list, fluid)
  for _, entry in pairs(list or {}) do
    if entry.type == "fluid" and entry.name == fluid then
      entry.amount = amount
      entry.ignored_by_stats = amount  -- moving a fluid is not producing it
    end
  end
end

for fluid in pairs(data.raw.fluid) do
  local fill = data.raw.recipe[fluid .. "-barrel"]
  local empty = data.raw.recipe["empty-" .. fluid .. "-barrel"]
  if fill and empty then
    set_fluid(fill.ingredients, fluid)
    set_fluid(empty.results, fluid)
  end
end
