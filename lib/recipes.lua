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

--- One step of the chains around the moons' metals (prototypes/gold.lua, silver.lua,
--- mutanium.lua): step{name, category, time, ingredients, results, order, subgroup,
--- pressure, corner}. Entries are {name, amount[, "fluid"]}; a fluid result is only
--- given back: productivity never makes more of it, unless it is the product itself.
--- pressure: made on the planet that has it only. corner: an ingredient drawn on
--- the icon of the first result, when the recipe is not named after it.
function recipes.step(params)
  local function stacks(list)
    local out = {}
    for _, entry in pairs(list) do table.insert(out, {type = entry[3] or "item", name = entry[1], amount = entry[2]}) end
    return out
  end
  local results = stacks(params.results)
  for index = 2, #results do
    if results[index].type == "fluid" then results[index].ignored_by_productivity = results[index].amount end
  end
  return {
    type = "recipe", name = params.name, categories = {params.category}, energy_required = params.time or 4, enabled = false,
    allow_productivity = true, auto_recycle = false,
    ingredients = stacks(params.ingredients), results = results, main_product = results[1].name,
    subgroup = params.subgroup or "duo-stars-petrochemistry", order = params.order,
    surface_conditions = params.pressure and {{property = "pressure", min = params.pressure, max = params.pressure}} or nil,
    icons = params.corner and {graphics.icon(results[1].name)[1],
      {icon = graphics.path("icons/" .. params.corner .. ".png"), icon_size = 64, scale = 0.25, shift = {8, 8}}} or nil,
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

--- Makes every research of Duo Stars, or that costs one of its packs, require the
--- research of each pack it costs. Without that it shows as ready too early, and
--- stops the labs once queued. Parents first: what a parent requires is not repeated.
function recipes.require_packs()
  local unlocked_by, seen = recipes.unlocked_by(), {}
  local function visit(name)
    local technology = data.raw.technology[name]
    if seen[name] or not technology then return end
    seen[name] = true
    for _, parent in pairs(table.deepcopy(technology.prerequisites or {})) do visit(parent) end
    local packs = technology.unit and technology.unit.ingredients or {}
    local ours = string.find(name, "^duo%-stars%-") ~= nil
    for _, pack in pairs(packs) do ours = ours or string.find(pack[1], "^duo%-stars%-") ~= nil end
    for _, pack in pairs(ours and packs or {}) do
      local needed = unlocked_by[pack[1]]
      if needed and not depends_on(needed, name) then require_technology(name, needed) end
    end
  end
  local names = {}
  for name in pairs(data.raw.technology) do table.insert(names, name) end
  table.sort(names)
  for _, name in ipairs(names) do visit(name) end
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
