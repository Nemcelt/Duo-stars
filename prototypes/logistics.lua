-- Belt tiers follow the trip: each tier is made from what the last place
-- visited gives, and none of them takes a fluid (owner's rule: no lubricant).
--   1 iron, 2 bronze (Nauvis), 3 steel and plastic (Nauvis oil),
--   4 titanium and Titacier (Lumen), 5 Silferon and mutanium (Ion, Muta),
--   6 Cryolite (Givre).
-- Tiers 5 and 6 are generated (prototypes/tiers): their materials, and those
-- of the loaders, are in config.belt_materials.

local recipes = require("lib.recipes")

local function set_ingredients(name, ingredients, categories)
  local recipe = data.raw.recipe[name]
  if not recipe then return end
  recipe.ingredients = {}
  for _, ingredient in pairs(ingredients) do
    table.insert(recipe.ingredients, {type = "item", name = ingredient[1], amount = ingredient[2]})
  end
  if categories then recipe.categories = categories end
  recipe.surface_conditions = nil
end

-- Without fluid, belts are made by hand, in any assembling machine or in a foundry.
local craft = {"crafting", "metallurgy"}

---------------------------------------------------------------- tier 2: bronze
set_ingredients("fast-underground-belt", {{"underground-belt", 2}, {"duo-stars-bronze-gear-wheel", 20}})
set_ingredients("fast-splitter", {{"splitter", 1}, {"duo-stars-bronze-gear-wheel", 10}, {"electronic-circuit", 10}})

---------------------------------------------------------------- tier 3: Nauvis oil
set_ingredients("express-transport-belt",
  {{"fast-transport-belt", 1}, {"steel-plate", 2}, {"plastic-bar", 2}}, craft)
set_ingredients("express-underground-belt",
  {{"fast-underground-belt", 2}, {"steel-plate", 20}, {"plastic-bar", 10}}, craft)
set_ingredients("express-splitter",
  {{"fast-splitter", 1}, {"steel-plate", 5}, {"advanced-circuit", 10}}, craft)

local express = data.raw.technology["logistics-3"]
if express then
  for i = #express.prerequisites, 1, -1 do
    if express.prerequisites[i] == "lubricant" then table.remove(express.prerequisites, i) end
  end
end

---------------------------------------------------------------- tier 4: Lumen
-- Crafted anywhere: titanium instead of Vulcanus' tungsten.
set_ingredients("turbo-transport-belt",
  {{"express-transport-belt", 1}, {"duo-stars-titanium-gear-wheel", 2}, {"duo-stars-titacier", 1}}, craft)
set_ingredients("turbo-underground-belt",
  {{"express-underground-belt", 2}, {"duo-stars-titanium-gear-wheel", 10}, {"duo-stars-titacier", 10}}, craft)
set_ingredients("turbo-splitter",
  {{"express-splitter", 1}, {"duo-stars-titanium-gear-wheel", 5}, {"duo-stars-titacier", 5}, {"processing-unit", 2}}, craft)

local turbo = data.raw.technology["turbo-transport-belt"]
if turbo then
  for i = #turbo.prerequisites, 1, -1 do
    if turbo.prerequisites[i] == "metallurgic-science-pack" then table.remove(turbo.prerequisites, i) end
  end
  for _, ingredient in pairs(turbo.unit.ingredients) do
    if ingredient[1] == "metallurgic-science-pack" then ingredient[1] = "duo-stars-lumen-data" end
  end
end

for _, technology in pairs({"logistics-2", "logistics-3", "turbo-transport-belt"}) do
  if data.raw.technology[technology] then recipes.require_ingredients(technology) end
end
