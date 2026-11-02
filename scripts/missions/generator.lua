-- Builds missions sized to the base: a production mission asks for more of
-- an item the base already makes on Nauvis, based on its last 10 minutes,
-- or for a new line of an item whose ingredients are all made already.
--   target = rate * minutes * 1.5 * difficulty factor, rounded to a readable number

local difficulty = require("lib.difficulty")
local state = require("scripts.missions.state")
local rewards = require("scripts.missions.rewards")

local generator = {}

local DURATIONS = {15, 20, 30}       -- minutes
local EFFORT = 1.5                   -- 50 % above the current rate
local MIN_TARGET = 50
local MIN_RATE = 2                   -- items per minute, below that the item is skipped
local NEW_LINE_SHARE = 0.25          -- a new line asks for a quarter of what its ingredients could feed
local RECENT = 3 * 60 * state.MINUTE -- a recipe counts as new for about 3 hours
local DIFFICULTY_FACTOR = {normal = 1, hard = 1.15, extreme = 1.3}
local EXCLUDED_CATEGORIES = {recycling = true, ["recycling-or-hand-crafting"] = true, parameters = true}

local function difficulty_factor()
  local settings = difficulty.get()
  if DIFFICULTY_FACTOR[settings.name] then return DIFFICULTY_FACTOR[settings.name] end
  return math.min(1.3, math.max(0.85, 1 + (settings.cost - 1) * 0.15))
end

--- 1234 -> 1250, 587 -> 575, 83 -> 85; never below MIN_TARGET.
function generator.readable(value)
  local step = math.max(5, 10 ^ math.floor(math.log(value, 10)) / 4)
  return math.max(MIN_TARGET, math.floor(value / step + 0.5) * step)
end

local function excluded_item(name)
  local item = prototypes.item[name]
  return not item or item.hidden or item.parameter or string.find(name, "%-barrel$") ~= nil
end

local function excluded_recipe(recipe)
  for _, category in pairs(recipe.categories) do
    if EXCLUDED_CATEGORIES[category] then return true end
  end
  return false
end

--- Items with an enabled recipe, weighted towards recently unlocked ones,
--- with the recipes that make them.
local function candidates(force)
  local unlocked = state.root().unlocked
  local found = {}
  for name, recipe in pairs(force.recipes) do
    if recipe.enabled and not recipe.hidden and not recipe.hidden_from_flow_stats and not excluded_recipe(recipe) then
      local age = game.tick - (unlocked[name] or -math.huge)
      local weight = 1 + 3 * math.exp(-age / RECENT)
      for _, product in pairs(recipe.products) do
        if product.type == "item" and not excluded_item(product.name) then
          local entry = found[product.name] or {weight = 0, recipes = {}}
          entry.weight = math.max(entry.weight, weight)
          table.insert(entry.recipes, recipe)
          found[product.name] = entry
        end
      end
    end
  end
  return found
end

local function weighted_pick(entries)
  local total = 0
  for _, entry in pairs(entries) do total = total + entry.weight end
  local roll = state.rng()() * total
  for _, entry in pairs(entries) do
    roll = roll - entry.weight
    if roll <= 0 then return entry end
  end
  return entries[#entries]
end

--- Output per minute a recipe could reach from what its item ingredients
--- are made at today; nil if one is not made at all (or is a fluid).
local function reachable_rate(recipe, product, rate_of)
  local crafts = math.huge
  for _, ingredient in pairs(recipe.ingredients) do
    if ingredient.type ~= "item" then return nil end
    local rate = rate_of(ingredient.name)
    if rate < MIN_RATE then return nil end
    crafts = math.min(crafts, rate / ingredient.amount)
  end
  if crafts == math.huge then return nil end
  local amount = 0
  for _, result in pairs(recipe.products) do
    if result.name == product then amount = amount + (result.amount or result.amount_min or 1) * (result.probability or 1) end
  end
  return crafts * amount
end

--- Every mission the base could get now, as {item, target, weight, new_line}.
--- Items made lately: their rate times the effort. "New line": an item never
--- made on Nauvis whose ingredients all are; a quarter of what they could feed.
function generator.options(minutes)
  local force = state.force()
  local statistics = force.get_item_production_statistics(state.surface())
  local effort = EFFORT * difficulty_factor()
  local rates = {}
  local function rate_of(item)
    if not rates[item] then
      rates[item] = statistics.get_flow_count{
        name = item, category = "input", precision_index = defines.flow_precision_index.ten_minutes, count = true,
      } / 10
    end
    return rates[item]
  end

  local entries = {}
  for item, candidate in pairs(candidates(force)) do
    local rate = rate_of(item)
    -- The minimum target must stay within twice the current rate.
    if rate >= MIN_RATE and rate * minutes * 2 >= MIN_TARGET then
      table.insert(entries, {item = item, weight = candidate.weight, target = generator.readable(rate * minutes * effort)})
    elseif statistics.get_input_count(item) == 0 then
      local best = 0
      for _, recipe in pairs(candidate.recipes) do best = math.max(best, reachable_rate(recipe, item, rate_of) or 0) end
      if best * minutes * NEW_LINE_SHARE >= MIN_TARGET then
        table.insert(entries, {item = item, weight = candidate.weight, new_line = true,
          target = generator.readable(best * minutes * NEW_LINE_SHARE)})
      end
    end
  end
  return entries
end

--- A production mission, or nil when the base makes nothing worth asking for.
function generator.production()
  local minutes = DURATIONS[state.rng()(1, #DURATIONS)]
  local entries = generator.options(minutes)
  if #entries == 0 then return nil end

  local pick = weighted_pick(entries)
  return {
    type = "production",
    item = pick.item,
    target = pick.target,
    new_line = pick.new_line,
    duration = minutes * state.MINUTE,
    reward = rewards.pick(minutes * state.MINUTE),
  }
end

return generator
