-- Mission rewards. Each one has a sprite, a title and a description for the
-- mission window, and an apply function run on success. Timed rewards
-- (production, power) are kept in storage.missions.bonuses until they end;
-- they last as long as the mission did.

local state = require("scripts.missions.state")

local rewards = {}

local DEPOSIT_WELLS = {{0, 0}, {7, 2}, {-6, 4}, {3, -7}, {-5, -6}}
local DEPOSIT_RICHNESS = 10    -- times the normal amount of a well (1000 %)
local DEPOSIT_DISTANCE = {200, 400}
local ENEMY_CLEARANCE = 64
local PRODUCTIVITY = 1         -- +100 %, within each recipe's own cap
local FREE_POWER = 10e9        -- watts per electric network
local TURRETS = {"duo-stars-laser-turret-6", "duo-stars-plasma-turret-6", "duo-stars-tesla-turret-6"}
local TIMED = {production = true, power = true}

rewards.SPRITES = {
  deposit = "duo-stars-reward-deposit",
  production = "duo-stars-reward-production",
  power = "duo-stars-reward-power",
  turret = "duo-stars-reward-turret",
}

local function bonuses()
  local root = state.root()
  root.bonuses = root.bonuses or {}
  return root.bonuses
end

--- A reward for a mission of `duration` ticks. At most one timed reward runs at once.
function rewards.pick(duration)
  local options = {{kind = "deposit", resource = "crude-oil"}}
  local turrets = {}
  for _, name in pairs(TURRETS) do
    if prototypes.item[name] then table.insert(turrets, name) end
  end
  if #turrets > 0 then table.insert(options, {kind = "turret", item = turrets[state.rng()(1, #turrets)]}) end
  if #bonuses() == 0 then
    table.insert(options, {kind = "production", duration = duration})
    table.insert(options, {kind = "power", duration = duration})
  end
  return options[state.rng()(1, #options)]
end

function rewards.title(reward)
  if reward.kind == "turret" then return {"duo-stars-mission.reward-turret", prototypes.item[reward.item].localised_name} end
  return {"duo-stars-mission.reward-" .. reward.kind}
end

function rewards.description(reward)
  if TIMED[reward.kind] then
    return {"duo-stars-mission.reward-" .. reward.kind .. "-description", math.floor(reward.duration / state.MINUTE)}
  end
  return {"duo-stars-mission.reward-" .. reward.kind .. "-description"}
end

-- ------------------------------------------------------------- oil field

local function generate(surface, position)
  surface.request_to_generate_chunks(position, 2)
  surface.force_generate_chunk_requests()
end

--- A free spot at the given distance from the spawn, away from enemies.
local function deposit_site(surface, force, distance)
  local rng = state.rng()
  local spawn = force.get_spawn_position(surface)
  for _ = 1, 30 do
    local angle = rng() * 2 * math.pi
    local radius = distance[1] + rng() * (distance[2] - distance[1])
    local position = {x = spawn.x + radius * math.cos(angle), y = spawn.y + radius * math.sin(angle)}
    generate(surface, position)
    local free = surface.find_non_colliding_position("crude-oil", position, 12, 1)
    if free and surface.count_entities_filtered{position = free, radius = ENEMY_CLEARANCE, force = "enemy"} == 0
      and surface.count_entities_filtered{position = free, radius = 12, type = "resource"} == 0 then
      return free
    end
  end
end

local function place_deposit(reward, force)
  local surface = state.surface()
  local site = deposit_site(surface, force, DEPOSIT_DISTANCE) or deposit_site(surface, force, {120, 700})
  if not site then
    force.print({"duo-stars-mission.deposit-failed"})
    return
  end
  local amount = prototypes.entity[reward.resource].normal_resource_amount * DEPOSIT_RICHNESS
  for _, offset in pairs(DEPOSIT_WELLS) do
    local position = surface.find_non_colliding_position(reward.resource, {site.x + offset[1], site.y + offset[2]}, 5, 1)
    if position then
      surface.create_entity{name = reward.resource, position = position, amount = amount}
    end
  end
  -- Clear trees and rocks so pumpjacks fit right away.
  for _, entity in pairs(surface.find_entities_filtered{position = site, radius = 14, type = {"tree", "simple-entity"}}) do
    entity.destroy()
  end
  force.chart(surface, {{site.x - 48, site.y - 48}, {site.x + 48, site.y + 48}})
  force.add_chart_tag(surface, {position = site, icon = {type = "fluid", name = reward.resource}, text = "Mission"})
  force.print({"duo-stars-mission.deposit-placed", string.format("[gps=%d,%d,%s]", site.x, site.y, surface.name)})
end

-- ---------------------------------------------------- doubled production

local function start_production(reward, force)
  local added = {}
  for name, recipe in pairs(force.recipes) do
    local room = recipe.prototype.maximum_productivity - recipe.productivity_bonus
    local add = math.min(PRODUCTIVITY, room)
    if add > 0 then
      recipe.productivity_bonus = recipe.productivity_bonus + add
      added[name] = add
    end
  end
  force.laboratory_speed_modifier = force.laboratory_speed_modifier + PRODUCTIVITY
  force.mining_drill_productivity_bonus = force.mining_drill_productivity_bonus + PRODUCTIVITY
  table.insert(bonuses(), {kind = "production", force = force, added = added, ends = game.tick + reward.duration, duration = reward.duration})
end

--- Removes exactly what was added, so research done meanwhile is kept.
local function end_production(bonus)
  local force = bonus.force
  if not force.valid then return end
  for name, add in pairs(bonus.added) do
    local recipe = force.recipes[name]
    if recipe then recipe.productivity_bonus = math.max(0, recipe.productivity_bonus - add) end
  end
  force.laboratory_speed_modifier = force.laboratory_speed_modifier - PRODUCTIVITY
  force.mining_drill_productivity_bonus = force.mining_drill_productivity_bonus - PRODUCTIVITY
end

-- ------------------------------------------------------------ free power

--- One invisible generator per electric network on Nauvis; new networks
--- get theirs on the next refresh.
local function cover_networks(bonus)
  local covered = {}
  for _, generator in pairs(bonus.entities) do
    if generator.valid and generator.electric_network_id then covered[generator.electric_network_id] = true end
  end
  local surface = state.surface()
  for _, pole in pairs(surface.find_entities_filtered{type = "electric-pole", force = bonus.force}) do
    local network = pole.electric_network_id
    if network and not covered[network] then
      local generator = surface.create_entity{name = "duo-stars-sync-generator", position = pole.position, force = bonus.force}
      if generator then
        generator.destructible = false
        generator.power_production = FREE_POWER / 60
        generator.electric_buffer_size = FREE_POWER / 60
        table.insert(bonus.entities, generator)
      end
      covered[network] = true
    end
  end
end

local function start_power(reward, force)
  local bonus = {kind = "power", force = force, entities = {}, ends = game.tick + reward.duration, duration = reward.duration}
  cover_networks(bonus)
  table.insert(bonuses(), bonus)
end

local function end_power(bonus)
  for _, generator in pairs(bonus.entities) do
    if generator.valid then generator.destroy() end
  end
end

-- --------------------------------------------------------- tier 6 turret

--- One turret for each connected player; a full inventory drops it at their feet.
local function give_turret(reward, force)
  for _, player in pairs(force.connected_players) do
    local stack = {name = reward.item, count = 1}
    if player.insert(stack) == 0 and player.character then
      player.surface.spill_item_stack{position = player.position, stack = stack, enable_looted = true}
    end
  end
  force.print({"duo-stars-mission.turret-given", "[item=" .. reward.item .. "]", prototypes.item[reward.item].localised_name})
end

-- ----------------------------------------------------------------- apply

local APPLY = {deposit = place_deposit, production = start_production, power = start_power, turret = give_turret}
local EXPIRE = {production = end_production, power = end_power}

function rewards.apply(reward, force)
  APPLY[reward.kind](reward, force)
end

--- Ends finished bonuses and covers new networks (every second).
--- Returns true when a bonus ended, so the HUD can be rebuilt.
function rewards.update()
  local list = bonuses()
  local changed = false
  for i = #list, 1, -1 do
    local bonus = list[i]
    if game.tick >= bonus.ends then
      EXPIRE[bonus.kind](bonus)
      table.remove(list, i)
      bonus.force.print({"duo-stars-mission.bonus-ended", rewards.title(bonus)})
      changed = true
    elseif bonus.kind == "power" and game.tick % (60 * 60) < 60 then
      cover_networks(bonus)
    end
  end
  return changed
end

function rewards.active()
  return bonuses()
end

return rewards
