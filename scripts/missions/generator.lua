-- Sizes missions to the base. A survey reads what each line of their world can
-- make at full speed: a line stopped because its output is full counts for
-- all its machines, not for the little it made lately. Missions ask for more
-- than that, so the line always has to grow; the level (1 easy, 2 medium,
-- 3 hard) says by how much. Players crafting by hand are counted too.
-- The mission types themselves are in scripts/missions/types.lua.

local projects = require("lib.projects")
local difficulty = require("lib.difficulty")
local state = require("scripts.missions.state")
local world_buildings = require("scripts.world-buildings")

local generator = {}

-- By level.
generator.MINUTES = {10, 15, 20}
local MORE = {0.2, 0.6, 1.2}         -- asked above the line at full speed
local MACHINES = {{1, 4}, {3, 12}, {6, 30}} -- that growth in machines to add, at least and at most
local SUPPLY = {0.3, 0.5, 0.8}       -- of what the ingredients could feed, at most
local BUDGET = {0.08, 0.16, 0.3}     -- of the ore the base mines, at most, for what it does not make yet
local NEW_LINE_SHARE = {0.15, 0.25, 0.4} -- of what the ingredients of a new line could feed

generator.MIN_RATE = 2               -- items per minute, below that the item is skipped
local MIN_RATE = generator.MIN_RATE
local MIN_TARGET = 50
local HAND_SHARE = 0.5               -- of the time, each player crafting by hand
local FLUID_COST = 0.05              -- ore a unit of fluid is worth
local RECENT = 3 * 60 * state.MINUTE -- a recipe counts as new for about 3 hours
local DIFFICULTY_FACTOR = {normal = 1, hard = 1.15, extreme = 1.3}
local OWN_WEIGHT = 3                 -- for what only the world of the mission can make
local SHORT_LIVED = 5 * 60 * 60 -- ticks
local EXCLUDED_CATEGORIES = {recycling = true, ["recycling-or-hand-crafting"] = true, parameters = true}

function generator.difficulty_factor()
  local settings = difficulty.get()
  if DIFFICULTY_FACTOR[settings.name] then return DIFFICULTY_FACTOR[settings.name] end
  return math.min(1.3, math.max(0.85, 1 + (settings.cost - 1) * 0.15))
end

--- 1234 -> 1250, 12345 -> 12500, 83 -> 85: within 5 %; never below MIN_TARGET.
function generator.readable(value)
  local step = math.max(5, 10 ^ math.floor(math.log(value, 10)) / 20)
  return math.max(MIN_TARGET, math.floor(value / step + 0.5) * step)
end

-- Nauvis projects (lib/projects.lua) are built once: never a mission goal. Nor
-- are the buildings of the planet add-ons, which have no use on Nauvis.
function generator.excluded_item(name)
  local item = prototypes.item[name]
  if not item or item.hidden or item.parameter or string.find(name, "%-barrel$") or projects.of_entity(name) then return true end
  -- What changes within minutes cannot be piled up (hot gold, bacteria).
  local spoils = item.get_spoil_ticks()
  if spoils > 0 and spoils < SHORT_LIVED then return true end
  return item.place_result ~= nil and world_buildings.is(item.place_result)
end

local function excluded_recipe(recipe)
  for _, category in pairs(recipe.categories) do
    if EXCLUDED_CATEGORIES[category] then return true end
  end
  return false
end

--- False for a recipe `surface` does not allow (pressure, gravity, moon).
local function possible_on(surface, recipe)
  for _, condition in pairs(recipe.prototype.surface_conditions or {}) do
    local value = surface.get_property(condition.property)
    if value < (condition.min or -math.huge) or value > (condition.max or math.huge) then return false end
  end
  return true
end

--- Items with an enabled recipe, weighted towards recently unlocked ones,
--- with the recipes that make them.
--- `here`: only the recipes the world of the mission allows; `own` marks the
--- items Nauvis cannot make, which are favoured.
function generator.candidates(force, here)
  local unlocked = state.root().unlocked
  local found = {}
  local surface, nauvis = state.surface(), state.nauvis()
  for name, recipe in pairs(force.recipes) do
    if recipe.enabled and not recipe.hidden and not recipe.hidden_from_flow_stats and not excluded_recipe(recipe)
      and (not here or possible_on(surface, recipe)) then
      local age = game.tick - (unlocked[name] or -math.huge)
      local weight = 1 + 3 * math.exp(-age / RECENT)
      local own = here and surface ~= nauvis and not possible_on(nauvis, recipe)
      if own then weight = weight * OWN_WEIGHT end
      for _, product in pairs(recipe.products) do
        if product.type == "item" and not generator.excluded_item(product.name) then
          local entry = found[product.name] or {weight = 0, recipes = {}}
          entry.weight = math.max(entry.weight, weight)
          entry.own = entry.own or own
          table.insert(entry.recipes, recipe)
          found[product.name] = entry
        end
      end
    end
  end
  return found
end

function generator.weighted_pick(entries)
  local total = 0
  for _, entry in pairs(entries) do total = total + entry.weight end
  local roll = state.rng()() * total
  for _, entry in pairs(entries) do
    roll = roll - entry.weight
    if roll <= 0 then return entry end
  end
  return entries[#entries]
end

local function amount_of(products, name)
  local amount = 0
  for _, product in pairs(products) do
    if product.name == name then
      local average = product.amount or ((product.amount_min or 1) + (product.amount_max or product.amount_min or 1)) / 2
      amount = amount + average * (product.probability or 1)
    end
  end
  return amount
end

--- Machines of this world by recipe: {count, speed, ready}, speeds with their
--- productivity. `ready`: the part that works or only waits for room.
local function machines(force, surface)
  local found = {}
  local status = defines.entity_status
  local READY = {[status.working] = true, [status.low_power] = true, [status.full_output] = true}
  for _, machine in pairs(surface.find_entities_filtered{type = {"assembling-machine", "furnace"}, force = force}) do
    local recipe = machine.get_recipe()
    local name = recipe and recipe.name
    if not name and machine.type == "furnace" and machine.previous_recipe then
      local previous = machine.previous_recipe.name
      name = type(previous) == "string" and previous or previous.name
    end
    if name then
      local entry = found[name] or {count = 0, speed = 0, ready = 0}
      local speed = machine.crafting_speed * (1 + machine.productivity_bonus)
      entry.count = entry.count + 1
      entry.speed = entry.speed + speed
      if READY[machine.status] then entry.ready = entry.ready + speed end
      found[name] = entry
    end
  end
  return found
end

local function minerals()
  local found = {}
  for _, resource in pairs(prototypes.get_entity_filtered{{filter = "type", type = "resource"}}) do
    for _, product in pairs(resource.mineable_properties.products or {}) do
      if product.type == "item" then found[product.name] = true end
    end
  end
  return found
end

--- Ore in one of each item: the cheapest recipe, looked for again until
--- nothing gets cheaper (recipes may loop).
local function ore_costs(candidates, mined)
  local cost = {}
  for item in pairs(mined) do cost[item] = 1 end
  local function of_recipe(recipe, item)
    local total = 0
    for _, ingredient in pairs(recipe.ingredients) do
      local unit = FLUID_COST
      if ingredient.type == "item" then
        unit = cost[ingredient.name] or (not candidates[ingredient.name] and 1)
        if not unit then return nil end
      end
      total = total + unit * ingredient.amount
    end
    local amount = amount_of(recipe.products, item)
    return amount > 0 and total > 0 and total / amount or nil
  end
  for _ = 1, 30 do
    local changed = false
    for item, candidate in pairs(candidates) do
      if not mined[item] then
        for _, recipe in pairs(candidate.recipes) do
          local found = of_recipe(recipe, item)
          if found and found < (cost[item] or math.huge) * 0.999 then
            cost[item] = found
            changed = true
          end
        end
      end
    end
    if not changed then break end
  end
  return cost
end

--- What the base can do now:
---   candidates      item -> {weight, recipes}
---   total(item)     ever made on this world
---   flow(item)      made per minute (the best of the last 10 minutes and the last hour)
---   line(item)      {rate = per minute at full speed, machine = of one machine, count = machines}
---   supply(item)    per minute if every ingredient went there; nil without item ingredients
---   hand(item)      per minute from the connected players, 0 if not made by hand
---   hand_speed      crafting speed of a player
---   ore(item)       ore in one item; mined: ore mined per minute (nil if none)
function generator.survey()
  local force, surface = state.force(), state.surface()
  local statistics = force.get_item_production_statistics(surface)
  local survey = {candidates = generator.candidates(force, true), hand_speed = 1 + force.manual_crafting_speed_modifier,
    players = math.max(1, #state.voters())}
  local by_recipe = machines(force, surface)
  local mined = minerals()
  local costs = ore_costs(survey.candidates, mined)
  local by_hand = prototypes.entity.character.crafting_categories
  local flows, lines = {}, {}
  local home = surface == state.nauvis()

  function survey.total(item) return statistics.get_input_count(item) end
  function survey.ore(item) return costs[item] or 1 end

  function survey.flow(item)
    if not flows[item] then
      local function per_minute(precision, minutes)
        return statistics.get_flow_count{name = item, category = "input", precision_index = precision, count = true} / minutes
      end
      flows[item] = math.max(per_minute(defines.flow_precision_index.ten_minutes, 10),
        per_minute(defines.flow_precision_index.one_hour, 60))
    end
    return flows[item]
  end

  -- `rate_of` gives what each ingredient is made at.
  local function fed(item, rate_of)
    local best
    for _, recipe in pairs(survey.candidates[item] and survey.candidates[item].recipes or {}) do
      local crafts = math.huge
      for _, ingredient in pairs(recipe.ingredients) do
        if ingredient.type == "item" then crafts = math.min(crafts, rate_of(ingredient.name) / ingredient.amount) end
      end
      if crafts < math.huge then best = math.max(best or 0, crafts * amount_of(recipe.products, item)) end
    end
    return best
  end

  function survey.line(item)
    if lines[item] then return lines[item] end
    local line = {rate = survey.flow(item), machine = 0, count = 0}
    lines[item] = line -- recipes may loop: seen from inside, the line is its flow
    local all, ready = 0, 0
    for _, recipe in pairs(survey.candidates[item] and survey.candidates[item].recipes or {}) do
      local entry = by_recipe[recipe.name]
      if entry then
        local each = amount_of(recipe.products, item) * 60 / recipe.energy
        line.count = line.count + entry.count
        all = all + entry.speed * each
        ready = ready + entry.ready * each
      end
    end
    if line.count > 0 then
      line.machine = all / line.count
      line.rate = math.max(line.rate, math.min(ready, survey.supply(item) or math.huge))
    end
    return line
  end

  function survey.supply(item)
    return fed(item, function(name)
      -- Away from Nauvis, what this world never made is sent from another one:
      -- nothing tells how much can come, so it does not limit the line.
      if not home and survey.total(name) == 0 then return math.huge end
      return survey.line(name).rate
    end)
  end

  --- For an item never made: every ingredient must be made already, no fluid.
  function survey.new_supply(item)
    local best = 0
    for _, recipe in pairs(survey.candidates[item].recipes) do
      local crafts = math.huge
      for _, ingredient in pairs(recipe.ingredients) do
        local rate = ingredient.type == "item" and survey.line(ingredient.name).rate or 0
        crafts = math.min(crafts, rate < MIN_RATE and 0 or rate / ingredient.amount)
      end
      if crafts < math.huge then best = math.max(best, crafts * amount_of(recipe.products, item)) end
    end
    return best
  end

  function survey.hand(item)
    local best = 0
    for _, recipe in pairs(survey.candidates[item].recipes) do
      local solid = true
      for _, ingredient in pairs(recipe.ingredients) do solid = solid and ingredient.type == "item" end
      local known = false
      for _, category in pairs(recipe.categories) do known = known or by_hand[category] == true end
      if solid and known then best = math.max(best, amount_of(recipe.products, item) * 60 / recipe.energy) end
    end
    return best * survey.hand_speed * survey.players
  end

  local ore = 0
  for item in pairs(mined) do ore = ore + survey.flow(item) end
  -- Only Nauvis lives on its own ore: elsewhere plates and parts are sent.
  survey.mined = home and ore > 0 and ore or nil
  return survey
end

--- Every production mission the base could get now, as {item, target, weight,
--- new_line, line}: more of an item than its machines can make, or a new line
--- of an item never made on this world whose ingredients all are; away from
--- Nauvis only an item of its own, not belts or chests made somewhere else.
function generator.options(minutes, level)
  level = level or 2
  minutes = minutes or generator.MINUTES[level]
  local survey = generator.survey()
  local factor = generator.difficulty_factor()
  local entries = {}
  for item, candidate in pairs(survey.candidates) do
    local line = survey.line(item)
    local spare = survey.mined and BUDGET[level] * survey.mined / survey.ore(item) or math.huge
    if line.count > 0 and line.rate >= MIN_RATE then
      local feed = (survey.supply(item) or math.huge) * SUPPLY[level]
      local more = math.max(line.rate * MORE[level], MACHINES[level][1] * line.machine)
      more = math.min(more, MACHINES[level][2] * line.machine, feed) + math.min(survey.hand(item) * HAND_SHARE, feed)
      local rate = math.min((line.rate + more) * factor, survey.flow(item) + spare)
      -- Not offered when the base is too short of something to grow the line,
      -- or for so few items that anyone has them at once.
      local grows = rate >= line.rate * (1 + MORE[level] * 0.5) or MACHINES[level][2] * line.machine < line.rate * MORE[level]
      if grows and rate >= line.rate and rate * minutes >= MIN_TARGET then
        table.insert(entries, {item = item, weight = candidate.weight, line = line.rate, target = generator.readable(rate * minutes)})
      end
    elseif survey.total(item) == 0 and (candidate.own or state.surface() == state.nauvis()) then
      local rate = math.min(survey.new_supply(item) * NEW_LINE_SHARE[level] * factor, spare)
      if rate * minutes >= MIN_TARGET then
        table.insert(entries, {item = item, weight = candidate.weight, new_line = true, target = generator.readable(rate * minutes)})
      end
    end
  end
  return entries
end

return generator
