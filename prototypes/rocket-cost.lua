-- Rocket part cost: 5 research levels, one per satellite, each making rocket
-- parts 10 % cheaper (50 % at level 5). The rocket silo's recipe is fixed and
-- research cannot change ingredient amounts, so the saving is given as
-- productivity: costing (1 - 0.1 * L) of the ingredients means a total bonus
-- of 1 / (1 - 0.1 * L) - 1, and each level adds the difference.

local auto, logistic, chemical, space =
  "automation-science-pack", "logistic-science-pack", "chemical-science-pack", "space-science-pack"

local satellites = {"duo-stars-lumen", "duo-stars-cendre", "duo-stars-ion", "duo-stars-muta", "duo-stars-givre"}

local function total_bonus(level)
  return 1 / (1 - 0.1 * level) - 1
end

for level, satellite in pairs(satellites) do
  local prerequisites = {satellite .. "-survey"}
  if level > 1 then table.insert(prerequisites, "duo-stars-rocket-cost-" .. (level - 1)) end

  data:extend({{
    type = "technology",
    name = "duo-stars-rocket-cost-" .. level,
    icons = {{icon = "__space-age__/graphics/technology/rocket-part-productivity.png", icon_size = 256}},
    effects = {{type = "change-recipe-productivity", recipe = "rocket-part", change = total_bonus(level) - total_bonus(level - 1)}},
    prerequisites = prerequisites,
    upgrade = true,
    unit = {count = 300 * level, time = 60, ingredients = {
      {auto, 1}, {logistic, 1}, {chemical, 1}, {space, 1}, {satellite .. "-data", 1},
    }},
  }})
end
