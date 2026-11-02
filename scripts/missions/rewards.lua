-- Mission rewards. Each one has a sprite and texts for the mission window
-- (duo-stars-mission.reward-<kind>) and an apply function run on success.

local state = require("scripts.missions.state")

local rewards = {}

local DEPOSIT_WELLS = {{0, 0}, {7, 2}, {-6, 4}, {3, -7}, {-5, -6}}
local DEPOSIT_RICHNESS = 10    -- times the normal amount of a well (1000 %)
local DEPOSIT_DISTANCE = {200, 400}
local ENEMY_CLEARANCE = 64

rewards.SPRITES = {deposit = "duo-stars-reward-deposit"}

function rewards.pick()
  return {kind = "deposit", resource = "crude-oil"}
end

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

local APPLY = {deposit = place_deposit}

function rewards.apply(reward, force)
  APPLY[reward.kind](reward, force)
end

return rewards
