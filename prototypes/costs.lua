-- Difficulty cost multiplier. It applies to the total bill, not to each
-- recipe: multiplying every recipe would compound at each step (3^5 = 243 for
-- a five-step item). Instead:
--   * every recipe that consumes a raw resource (anything mined from a
--     resource patch) needs `cost` times more of it, so everything made from
--     it costs `cost` times more ore in the end;
--   * every technology needs `cost` times more science packs.
-- Fractional multipliers (1.5) are kept exact by scaling the other
-- ingredients, results and time by the denominator (x1.5 = 3 ore for 2 plates).

local difficulty = require("lib.difficulty")

local cost = difficulty.get().cost
if math.abs(cost - 1) < 0.01 then return end

-- cost as a fraction p/q, rounded to quarters.
local function gcd(a, b) while b ~= 0 do a, b = b, a % b end return a end
local p, q = math.floor(cost * 4 + 0.5), 4
local divisor = gcd(p, q)
p, q = p / divisor, q / divisor

-- Raw resources: everything a resource entity yields when mined.
local raw = {}
for _, resource in pairs(data.raw.resource) do
  local minable = resource.minable
  if minable then
    if minable.result then raw[minable.result] = true end
    for _, result in pairs(minable.results or {}) do raw[result.name] = true end
  end
end
raw["water"] = nil -- water is not part of the bill

local function scale_results(results, factor)
  for _, result in pairs(results or {}) do
    if result.amount then result.amount = result.amount * factor end
    if result.amount_min then result.amount_min = result.amount_min * factor end
    if result.amount_max then result.amount_max = result.amount_max * factor end
    if result.ignored_by_productivity then result.ignored_by_productivity = result.ignored_by_productivity * factor end
  end
end

for name, recipe in pairs(data.raw.recipe) do
  local is_recycling = string.find(name, "%-recycling$") and name ~= "scrap-recycling"
  -- Filling a barrel only moves the fluid: scaled, it would lose part of it.
  local is_filling = recipe.subgroup == "fill-barrel"
  if not is_recycling and not is_filling and not recipe.parameter and recipe.ingredients then
    local uses_raw = false
    for _, ingredient in pairs(recipe.ingredients) do
      if raw[ingredient.name] then uses_raw = true break end
    end
    if uses_raw then
      for _, ingredient in pairs(recipe.ingredients) do
        ingredient.amount = ingredient.amount * (raw[ingredient.name] and p or q)
      end
      if q ~= 1 then
        scale_results(recipe.results, q)
        recipe.energy_required = (recipe.energy_required or 0.5) * q
      end
    end
  end
end

for _, technology in pairs(data.raw.technology) do
  local unit = technology.unit
  if unit then
    if unit.count then unit.count = math.ceil(unit.count * cost) end
    if unit.count_formula then unit.count_formula = "(" .. unit.count_formula .. ")*" .. cost end
  end
end
