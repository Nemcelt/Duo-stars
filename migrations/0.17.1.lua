-- Tier researches: "duo-stars-tier-<N>-<group>" used to unlock every tier that
-- costs the packs of science tier N (2 and 3 together for the substation); now
-- it unlocks tier N alone. A force keeps exactly the tiers it had: each new
-- research takes the state of the old one that unlocked its tier, found from
-- its packs. Covers the lines of planet add-ons too.

-- Science tier of a research, from its packs (config.science).
local MARKS = {
  {"duo-stars-givre-data", 6}, {"duo-stars-cendre-data", 5}, {"duo-stars-lumen-data", 4},
  {"chemical-science-pack", 3}, {"logistic-science-pack", 2},
}
local function science_tier(prototype)
  local packs = {}
  for _, ingredient in pairs(prototype.research_unit_ingredients) do packs[ingredient.name] = true end
  for _, mark in ipairs(MARKS) do
    if packs[mark[1]] then return mark[2] end
  end
  return 1
end

for _, force in pairs(game.forces) do
  local old, changed = {}, {}
  for name, technology in pairs(force.technologies) do
    local tier, group = string.match(name, "^duo%-stars%-tier%-(%d)%-(.+)$")
    if tier and group ~= "components" then
      old[name] = technology.researched
      local science = science_tier(technology.prototype)
      if science ~= tonumber(tier) then
        changed[group] = changed[group] or {}
        changed[group][name] = "duo-stars-tier-" .. science .. "-" .. group
      end
    end
  end
  for _, by_name in pairs(changed) do
    for name, before in pairs(by_name) do
      local technology = force.technologies[name]
      local researched = old[before] or false
      if technology.researched ~= researched then technology.researched = researched end
      for _, effect in pairs(technology.prototype.effects) do
        if effect.type == "unlock-recipe" and force.recipes[effect.recipe] then
          force.recipes[effect.recipe].enabled = researched
        end
      end
    end
  end
end
