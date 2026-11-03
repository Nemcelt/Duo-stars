-- Vanilla recipes that now need the new materials. The research unlocking a
-- changed recipe also requires the research unlocking each new ingredient.

local changes = {
  -- Electronics: tin wire in every circuit, silicon in the advanced ones.
  ["electronic-circuit"] = {add = {{"duo-stars-tin-wire", 1}}},
  ["advanced-circuit"] = {add = {{"duo-stars-silicon-wafer", 1}, {"duo-stars-solder", 2}}},
  ["processing-unit"] = {add = {{"duo-stars-silicon-wafer", 2}}},
  -- Mechanics: bronze gears and pipes where things move or carry fluid.
  ["engine-unit"] = {replace = {["iron-gear-wheel"] = "duo-stars-bronze-gear-wheel"}},
  ["fast-transport-belt"] = {replace = {["iron-gear-wheel"] = "duo-stars-bronze-gear-wheel"}},
  ["assembling-machine-2"] = {replace = {["iron-gear-wheel"] = "duo-stars-bronze-gear-wheel"}},
  ["pump"] = {replace = {["pipe"] = "duo-stars-bronze-pipe"}},
  -- Optics.
  ["small-lamp"] = {add = {{"duo-stars-glass", 1}}},
  ["radar"] = {add = {{"duo-stars-lens", 1}}},
  ["solar-panel"] = {add = {{"duo-stars-glass", 5}}},
  ["laser-turret"] = {add = {{"duo-stars-lens", 2}}},
  -- Lead.
  ["battery"] = {add = {{"duo-stars-lead-plate", 1}}},
  ["nuclear-reactor"] = {add = {{"duo-stars-lead-shielding", 100}}},
  ["uranium-fuel-cell"] = {add = {{"duo-stars-lead-plate", 2}}},
}

-- Which technology unlocks each recipe.
local unlocked_by = {}
for name, technology in pairs(data.raw.technology) do
  for _, effect in pairs(technology.effects or {}) do
    if effect.type == "unlock-recipe" then unlocked_by[effect.recipe] = name end
  end
end

-- True when `technology` already depends on `target` (directly or not).
local function depends_on(technology, target, seen)
  if technology == target then return true end
  seen = seen or {}
  if seen[technology] then return false end
  seen[technology] = true
  for _, prerequisite in pairs(data.raw.technology[technology].prerequisites or {}) do
    if depends_on(prerequisite, target, seen) then return true end
  end
  return false
end

local function require_technology(recipe_name, ingredient)
  local technology = unlocked_by[recipe_name]
  local needed = unlocked_by[ingredient]
  if not technology or not needed or depends_on(technology, needed) then return end
  if depends_on(needed, technology) then
    error("Duo Stars: " .. ingredient .. " is unlocked after " .. recipe_name .. " (" .. needed .. " needs " .. technology .. ")")
  end
  local technology_prototype = data.raw.technology[technology]
  technology_prototype.prerequisites = technology_prototype.prerequisites or {}
  table.insert(technology_prototype.prerequisites, needed)
end

for name, change in pairs(changes) do
  local recipe = data.raw.recipe[name]
  if recipe then
    for _, ingredient in pairs(recipe.ingredients) do
      local replacement = change.replace and change.replace[ingredient.name]
      if replacement then
        ingredient.name = replacement
        require_technology(name, replacement)
      end
    end
    for _, added in pairs(change.add or {}) do
      table.insert(recipe.ingredients, {type = "item", name = added[1], amount = added[2]})
      require_technology(name, added[1])
    end
  end
end
