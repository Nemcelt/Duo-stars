-- Builds missions sized to the base: a production mission asks for more of
-- an item the base already makes on Nauvis, based on its last 10 minutes.
--   target = rate * minutes * 1.5 * difficulty factor, rounded to a readable number

local difficulty = require("lib.difficulty")
local state = require("scripts.missions.state")
local rewards = require("scripts.missions.rewards")

local generator = {}

local DURATIONS = {15, 20, 30}       -- minutes
local EFFORT = 1.5                   -- 50 % above the current rate
local MIN_TARGET = 50
local MIN_RATE = 2                   -- items per minute, below that the item is skipped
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

--- Items with an enabled recipe, weighted towards recently unlocked ones.
local function candidates(force)
  local unlocked = state.root().unlocked
  local weights = {}
  for name, recipe in pairs(force.recipes) do
    if recipe.enabled and not recipe.hidden and not recipe.hidden_from_flow_stats and not excluded_recipe(recipe) then
      local age = game.tick - (unlocked[name] or -math.huge)
      local weight = 1 + 3 * math.exp(-age / RECENT)
      for _, product in pairs(recipe.products) do
        if product.type == "item" and not excluded_item(product.name) then
          weights[product.name] = math.max(weights[product.name] or 0, weight)
        end
      end
    end
  end
  return weights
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

--- A production mission, or nil when the base makes nothing worth asking for.
function generator.production()
  local force = state.force()
  local statistics = force.get_item_production_statistics(state.surface())
  local minutes = DURATIONS[state.rng()(1, #DURATIONS)]
  local effort = EFFORT * difficulty_factor()

  local entries = {}
  for item, weight in pairs(candidates(force)) do
    local made = statistics.get_flow_count{
      name = item, category = "input", precision_index = defines.flow_precision_index.ten_minutes, count = true,
    }
    local rate = made / 10
    -- The minimum target must stay within twice the current rate.
    if rate >= MIN_RATE and rate * minutes * 2 >= MIN_TARGET then
      table.insert(entries, {item = item, weight = weight, target = generator.readable(rate * minutes * effort)})
    end
  end
  if #entries == 0 then return nil end

  local pick = weighted_pick(entries)
  return {
    type = "production",
    item = pick.item,
    target = pick.target,
    duration = minutes * state.MINUTE,
    reward = rewards.pick(),
  }
end

return generator
