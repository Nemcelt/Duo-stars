-- Data-stage helpers for materials: items, recipes, research, and changes to
-- existing recipes. Research always requires the research that unlocks each
-- ingredient, so a material is never unlocked before what it is made from.

local graphics = require("lib.graphics")

local recipes = {}

--- Items made by a recipe of another name -> that recipe, for the research links.
recipes.made_by = {}

function recipes.item(name, subgroup, order, stack_size)
  return {
    type = "item",
    name = name,
    icons = graphics.icon(name),
    subgroup = subgroup,
    order = order,
    stack_size = stack_size or 100,
  }
end

--- recipe{name, ingredients = {{name, amount}...}, result = amount, time, category, enabled}
function recipes.recipe(params)
  local ingredients = {}
  for _, ingredient in pairs(params.ingredients) do
    table.insert(ingredients, {type = "item", name = ingredient[1], amount = ingredient[2]})
  end
  return {
    type = "recipe",
    name = params.name,
    categories = params.category and {params.category} or nil,
    energy_required = params.time or 0.5,
    enabled = params.enabled or false,
    allow_productivity = true,
    ingredients = ingredients,
    results = {{type = "item", name = params.name, amount = params.result or 1}},
  }
end

--- Which technology unlocks each recipe, as the data stands now.
function recipes.unlocked_by()
  local map = {}
  for name, technology in pairs(data.raw.technology) do
    for _, effect in pairs(technology.effects or {}) do
      if effect.type == "unlock-recipe" then map[effect.recipe] = name end
    end
  end
  for item, recipe in pairs(recipes.made_by) do map[item] = map[recipe] end
  return map
end

-- True when `technology` already depends on `target` (directly or not).
local function depends_on(technology, target, seen)
  if technology == target then return true end
  seen = seen or {}
  if seen[technology] then return false end
  seen[technology] = true
  -- A research may be named before it is made (titanium refining and its chemistry).
  local prototype = data.raw.technology[technology]
  for _, prerequisite in pairs(prototype and prototype.prerequisites or {}) do
    if depends_on(prerequisite, target, seen) then return true end
  end
  return false
end

-- Makes `technology` require `needed`, unless it already does.
local function require_technology(technology, needed)
  if not technology or not needed or depends_on(technology, needed) then return end
  if depends_on(needed, technology) then
    error("Duo Stars: research loop, " .. needed .. " already needs " .. technology)
  end
  local prototype = data.raw.technology[technology]
  prototype.prerequisites = prototype.prerequisites or {}
  table.insert(prototype.prerequisites, needed)
end

--- technology{name, recipes, packs, count, time, prerequisites}: research
--- picture graphics/technology/<name>.png (256 px, from tools/models).
function recipes.technology(params)
  local ingredients = {}
  for _, pack in pairs(params.packs) do table.insert(ingredients, {pack, 1}) end
  local effects = {}
  for _, unlocked in pairs(params.recipes) do table.insert(effects, {type = "unlock-recipe", recipe = unlocked}) end
  data:extend({{
    type = "technology",
    name = params.name,
    icons = {{icon = graphics.path("technology/" .. params.name .. ".png"), icon_size = 256}},
    prerequisites = params.prerequisites or {},
    effects = effects,
    unit = {count = params.count, time = params.time or 30, ingredients = ingredients},
  }})
  recipes.require_ingredients(params.name)
end

--- Makes a research require the research of every ingredient of the recipes it unlocks.
function recipes.require_ingredients(technology)
  local unlocked_by = recipes.unlocked_by()
  for _, effect in pairs(data.raw.technology[technology].effects or {}) do
    local recipe = effect.type == "unlock-recipe" and data.raw.recipe[effect.recipe]
    for _, ingredient in pairs(recipe and recipe.ingredients or {}) do
      local needed = unlocked_by[ingredient.name]
      if needed ~= technology then require_technology(technology, needed) end
    end
  end
end

--- Adds unlocks to an existing research (then requires their ingredients' research).
function recipes.unlock(technology, unlocked)
  for _, recipe in pairs(unlocked) do
    table.insert(data.raw.technology[technology].effects, {type = "unlock-recipe", recipe = recipe})
  end
  recipes.require_ingredients(technology)
end

--- Changes existing recipes: changes[recipe] = {add = {{name, amount, type}...},
--- replace = {[old] = new}, results = {{name, amount, type}...}, categories = {...}}.
--- `type` is "item" (default) or "fluid"; `results` are added to the recipe's results
--- (an added fluid result is ignored by productivity).
function recipes.change(changes)
  local unlocked_by = recipes.unlocked_by()
  for name, change in pairs(changes) do
    local recipe = data.raw.recipe[name]
    if recipe then
      for _, ingredient in pairs(recipe.ingredients) do
        local replacement = change.replace and change.replace[ingredient.name]
        if replacement then
          ingredient.name = replacement
          require_technology(unlocked_by[name], unlocked_by[replacement])
        end
      end
      for _, added in pairs(change.add or {}) do
        table.insert(recipe.ingredients, {type = added[3] or "item", name = added[1], amount = added[2]})
        require_technology(unlocked_by[name], unlocked_by[added[1]])
      end
      if change.results then
        -- A recipe with several results needs to say which one names it.
        if not recipe.main_product and #recipe.results == 1 then recipe.main_product = recipe.results[1].name end
        for _, added in pairs(change.results) do
          -- An added fluid (a coolant coming back) is never multiplied by productivity.
          local fluid = added[3] == "fluid"
          table.insert(recipe.results, {type = added[3] or "item", name = added[1], amount = added[2],
            ignored_by_productivity = fluid and added[2] or nil})
        end
      end
      if change.categories then
        recipe.category = nil
        recipe.categories = table.deepcopy(change.categories)
      end
    end
  end
end

return recipes
