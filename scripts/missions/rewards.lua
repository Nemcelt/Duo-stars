-- Mission rewards. Each one has a level, a sprite, a title and a description
-- for the mission banner, and an apply function run on success. Timed rewards
-- (production, power, robots) are kept in storage.missions.bonuses until they
-- end; they last as long as the mission did, or their own `minutes`.

local force_bonuses = require("lib.force-bonuses")
local state = require("scripts.missions.state")
local generator = require("scripts.missions.generator")
local catalog = require("scripts.missions.catalog")
local choice = require("scripts.missions.choice")

local rewards = {}

local DEPOSIT_WELLS = {{0, 0}, {7, 2}, {-6, 4}, {3, -7}, {-5, -6}}
local DEPOSIT_RICHNESS = 10    -- times the normal amount of a well (1000 %)
local DEPOSIT_RADIUS = 11      -- of an ore patch, in tiles
local DEPOSIT_ORE = 10000      -- ore per tile at the centre, half as much at the edge
local DEPOSIT_DISTANCE = {200, 400}
-- What Nauvis already has: ores of the moons would skip the journey there.
local DEPOSITS = {"crude-oil", "duo-stars-natural-gas-well", "duo-stars-brine-well",
  "duo-stars-lead-ore", "duo-stars-tin-ore", "duo-stars-quartz"}
local ENEMY_CLEARANCE = 64
local PRODUCTIVITY = 1         -- +100 %, within each recipe's own cap
local FREE_POWER = 10e9        -- watts per electric network
local TURRETS = {"duo-stars-laser-turret-6", "duo-stars-plasma-turret-6", "duo-stars-tesla-turret-6"}
local BINARY = "duo-stars-binary-turret"
local BINARY_LIMIT = 4         -- Binary turrets in the game at the same time

-- Rewards kept for good by the whole force: `step` more each time, up to
-- `limit`; then they are no longer drawn. `shown` turns a value into the
-- number read by the players. Reach always goes as far for building,
-- opening, mining and dropping (prototypes/reach.lua).
local function identity(value) return value end
local function percent(value) return math.floor(value * 100 + 0.5) end
local PERMANENT = {
  reach = {step = 2, limit = 30, shown = identity, fields = {"character_build_distance_bonus", "character_reach_distance_bonus",
    "character_resource_reach_distance_bonus", "character_item_drop_distance_bonus"}},
  slots = {step = 2, limit = 30, shown = identity, fields = {"character_inventory_slots_bonus"}},
  health = {step = 50, limit = 250, shown = identity, fields = {"character_health_bonus"}},
  crafting = {step = 0.1, limit = 0.5, shown = percent, fields = {"manual_crafting_speed_modifier"}},
  running = {step = 0.05, limit = 0.25, shown = percent, fields = {"character_running_speed_modifier"}},
}

-- `chance` in percent (owner's choice, 2026-12-27). The level is the
-- difficulty of the mission that gives it. A rare reward keeps its chance
-- whatever happens; the common ones share the rest, so the part of one that
-- is not offered (at its limit, or a timed bonus running) goes to the others.
local KINDS = {
  {kind = "reach", level = 1, chance = 15},
  {kind = "slots", level = 1, chance = 15},
  {kind = "health", level = 1, chance = 11},
  {kind = "crafting", level = 1, chance = 11},
  {kind = "running", level = 1, chance = 11},
  {kind = "production", level = 2, chance = 13, timed = true},
  {kind = "power", level = 2, chance = 13, timed = true},
  {kind = "robots", level = 2, chance = 13, timed = true, minutes = 30},
  {kind = "epic", level = 2, chance = 10},  -- an epic machine, drawn by scripts/missions/catalog.lua
  {kind = "deposit", level = 2, chance = 3, rare = true},
  {kind = "turret", level = 2, chance = 8, rare = true},  -- once every Binary turret is given
  {kind = "binary", level = 3, chance = 8, rare = true},
  {kind = "quality", level = 3, chance = 6, rare = true}, -- scripts/missions/choice.lua
}
local BY_KIND = {}
for _, entry in pairs(KINDS) do BY_KIND[entry.kind] = entry end

rewards.SPRITES = {}
for kind in pairs(BY_KIND) do rewards.SPRITES[kind] = "duo-stars-reward-" .. kind end

local function bonuses()
  local root = state.root()
  root.bonuses = root.bonuses or {}
  return root.bonuses
end

--- Permanent rewards won so far: kind -> how many times.
local function won()
  local root = state.root()
  root.permanent = root.permanent or {}
  return root.permanent
end

local function total(kind)
  local rule = PERMANENT[kind]
  return math.min(rule.limit, (won()[kind] or 0) * rule.step)
end

--- Binary turrets given and not destroyed since.
function rewards.binaries()
  return state.root().binaries or 0
end

function rewards.level(reward)
  return BY_KIND[reward.kind].level
end

local function turrets()
  local list = {}
  for _, name in pairs(TURRETS) do
    if prototypes.item[name] then table.insert(list, name) end
  end
  return list
end

local function has_robots()
  local recipes = state.force().recipes
  for _, name in pairs({"construction-robot", "logistic-robot"}) do
    if recipes[name] and recipes[name].enabled then return true end
  end
  return false
end

--- At most one timed reward runs at once. The turret takes the place of the
--- Binary turret while 4 of them exist.
local function offered(entry)
  if entry.kind == "epic" then return #catalog.machines() > 0 end
  if PERMANENT[entry.kind] then return total(entry.kind) < PERMANENT[entry.kind].limit - 1e-6 end
  if entry.timed then return #bonuses() == 0 and (entry.kind ~= "robots" or has_robots()) end
  if entry.kind == "binary" then return rewards.binaries() < BINARY_LIMIT end
  if entry.kind == "turret" then return rewards.binaries() >= BINARY_LIMIT and #turrets() > 0 end
  return true
end

--- The epic machine is of the best tier known: looked up again once the
--- mission is won, as a research may have been done meanwhile.
function rewards.renew(reward)
  if reward.kind == "epic" then reward.item = catalog.item_of(reward.family) or reward.item end
  return reward
end

local function build(kind)
  if kind == "deposit" then
    local known = {}
    for _, name in pairs(DEPOSITS) do
      if prototypes.entity[name] then table.insert(known, name) end
    end
    return {kind = kind, resource = known[state.rng()(1, #known)]}
  end
  if kind == "turret" then
    local list = turrets()
    return {kind = kind, item = list[state.rng()(1, #list)]}
  end
  if kind == "epic" then return rewards.renew({kind = kind, family = catalog.draw_machine()}) end
  return {kind = kind}
end

--- What a mission can give now, as {kind, level, chance, timed, rare, weight};
--- the weights add up to 100 as long as a common reward is left.
function rewards.options()
  local list, common, rare = {}, 0, 0
  for _, entry in pairs(KINDS) do
    if offered(entry) then
      table.insert(list, entry)
      if entry.rare then rare = rare + entry.chance else common = common + entry.chance end
    end
  end
  local scale = common > 0 and (100 - rare) / common or 1
  for i, entry in pairs(list) do
    list[i] = {kind = entry.kind, level = entry.level, chance = entry.chance, timed = entry.timed, rare = entry.rare,
      weight = entry.chance * (entry.rare and 1 or scale)}
  end
  return list
end

function rewards.pick()
  return build(generator.weighted_pick(rewards.options()).kind)
end

--- The best reward: a Binary turret while fewer than 4 exist, else a tier 6 turret.
function rewards.best()
  for _, kind in pairs({"binary", "turret"}) do
    if offered(BY_KIND[kind]) then return build(kind) end
  end
  return build("deposit")
end

--- Timed rewards last as long as the mission did, or their own time.
function rewards.timed(reward, duration)
  local entry = BY_KIND[reward.kind]
  if entry.timed then reward.duration = entry.minutes and entry.minutes * state.MINUTE or duration end
  return reward
end

--- A deposit and an epic machine show what they give, any other reward its own picture.
function rewards.sprite(reward)
  if reward.kind == "epic" then return "item/" .. reward.item end
  if reward.kind == "deposit" then
    local product = prototypes.entity[reward.resource].mineable_properties.products[1]
    return product.type .. "/" .. product.name
  end
  return rewards.SPRITES[reward.kind]
end

function rewards.title(reward)
  local kind = reward.kind
  if kind == "turret" then return {"duo-stars-mission.reward-turret", prototypes.item[reward.item].localised_name} end
  if kind == "epic" then return {"duo-stars-mission.reward-epic", prototypes.item[reward.item].localised_name} end
  if kind == "deposit" then return {"duo-stars-mission.reward-deposit", prototypes.entity[reward.resource].localised_name} end
  if PERMANENT[kind] then return {"duo-stars-mission.reward-" .. kind, PERMANENT[kind].shown(PERMANENT[kind].step)} end
  return {"duo-stars-mission.reward-" .. kind}
end

function rewards.description(reward)
  local kind = reward.kind
  local key = "duo-stars-mission.reward-" .. kind .. "-description"
  if kind == "binary" then return {key, rewards.binaries(), BINARY_LIMIT} end
  if BY_KIND[kind].timed then return {key, math.floor(reward.duration / state.MINUTE)} end
  local rule = PERMANENT[kind]
  if rule then return {key, rule.shown(total(kind)), rule.shown(rule.limit)} end
  return {key}
end

-- ----------------------------------------------------- permanent rewards

local function add_permanent(kind, amount, force)
  for _, field in pairs(PERMANENT[kind].fields) do force[field] = force[field] + amount end
end

local function give_permanent(reward, force)
  local before = total(reward.kind)
  won()[reward.kind] = (won()[reward.kind] or 0) + 1
  add_permanent(reward.kind, total(reward.kind) - before, force)
end

-- --------------------------------------------------------------- deposit

local function generate(surface, position)
  surface.request_to_generate_chunks(position, 2)
  surface.force_generate_chunk_requests()
end

--- A free spot on dry land at the given distance from the spawn, away from enemies.
local function deposit_site(resource, surface, force, distance)
  local rng = state.rng()
  local spawn = force.get_spawn_position(surface)
  for _ = 1, 30 do
    local angle = rng() * 2 * math.pi
    local radius = distance[1] + rng() * (distance[2] - distance[1])
    local position = {x = spawn.x + radius * math.cos(angle), y = spawn.y + radius * math.sin(angle)}
    generate(surface, position)
    local free = surface.find_non_colliding_position(resource, position, 12, 1)
    if free and surface.count_entities_filtered{position = free, radius = ENEMY_CLEARANCE, force = "enemy"} == 0
      and surface.count_entities_filtered{position = free, radius = DEPOSIT_RADIUS + 2, type = "resource"} == 0
      and surface.count_tiles_filtered{position = free, radius = DEPOSIT_RADIUS, collision_mask = "water_tile"} == 0 then
      return free
    end
  end
end

--- Five rich wells for a fluid.
local function place_wells(resource, surface, site)
  local amount = prototypes.entity[resource].normal_resource_amount * DEPOSIT_RICHNESS
  for _, offset in pairs(DEPOSIT_WELLS) do
    local position = surface.find_non_colliding_position(resource, {site.x + offset[1], site.y + offset[2]}, 5, 1)
    if position then surface.create_entity{name = resource, position = position, amount = amount} end
  end
end

--- A round patch for an ore.
local function place_ore(resource, surface, site)
  local cx, cy = math.floor(site.x) + 0.5, math.floor(site.y) + 0.5
  for dx = -DEPOSIT_RADIUS, DEPOSIT_RADIUS do
    for dy = -DEPOSIT_RADIUS, DEPOSIT_RADIUS do
      local far = math.sqrt(dx * dx + dy * dy) / DEPOSIT_RADIUS
      if far <= 1 then
        surface.create_entity{name = resource, position = {cx + dx, cy + dy},
          amount = math.floor(DEPOSIT_ORE * (1 - far / 2)), snap_to_tile_center = true}
      end
    end
  end
end

local function place_deposit(reward, force)
  local surface, resource = state.nauvis(), reward.resource
  local site = deposit_site(resource, surface, force, DEPOSIT_DISTANCE) or deposit_site(resource, surface, force, {120, 700})
  if not site then
    force.print({"duo-stars-mission.deposit-failed", prototypes.entity[resource].localised_name})
    return
  end
  local product = prototypes.entity[resource].mineable_properties.products[1]
  if product.type == "fluid" then place_wells(resource, surface, site) else place_ore(resource, surface, site) end
  -- Clear trees and rocks so the drills fit right away.
  for _, entity in pairs(surface.find_entities_filtered{position = site, radius = 14, type = {"tree", "simple-entity"}}) do
    entity.destroy()
  end
  force.chart(surface, {{site.x - 48, site.y - 48}, {site.x + 48, site.y + 48}})
  force.add_chart_tag(surface, {position = site, icon = {type = product.type, name = product.name}, text = "Mission"})
  force.print({"duo-stars-mission.deposit-placed", prototypes.entity[resource].localised_name,
    string.format("[gps=%d,%d,%s]", site.x, site.y, surface.name)})
end

-- ---------------------------------------------------- doubled production

local PRODUCTION_FIELDS = {"laboratory_speed_modifier", "mining_drill_productivity_bonus"}

--- Doubles the recipes not doubled yet (or not any more, see restore).
local function double_recipes(bonus)
  for name, recipe in pairs(bonus.force.recipes) do
    local after = bonus.after[name]
    if not after or recipe.productivity_bonus < after - 1e-6 then
      local add = math.min(PRODUCTIVITY, recipe.prototype.maximum_productivity - recipe.productivity_bonus)
      if add > 0 then
        recipe.productivity_bonus = recipe.productivity_bonus + add
        bonus.added[name], bonus.after[name] = add, recipe.productivity_bonus
      end
    end
  end
end

local function start_production(reward, force)
  local bonus = {kind = "production", force = force, added = {}, after = {}, ends = game.tick + reward.duration, duration = reward.duration}
  double_recipes(bonus)
  for _, field in pairs(PRODUCTION_FIELDS) do force[field] = force[field] + PRODUCTIVITY end
  table.insert(bonuses(), bonus)
end

--- Removes exactly what was added, so research done meanwhile is kept.
local function end_production(bonus)
  local force = bonus.force
  if not force.valid then return end
  for name, add in pairs(bonus.added) do
    local recipe = force.recipes[name]
    if recipe then recipe.productivity_bonus = math.max(0, recipe.productivity_bonus - add) end
  end
  for _, field in pairs(PRODUCTION_FIELDS) do force[field] = force[field] - PRODUCTIVITY end
end

-- --------------------------------------------------------- faster robots

local ROBOT_FIELD = "worker_robots_speed_modifier"

--- Twice the speed they have now: what researches gave is doubled too.
local function start_robots(reward, force)
  local amount = 1 + force[ROBOT_FIELD]
  force[ROBOT_FIELD] = force[ROBOT_FIELD] + amount
  table.insert(bonuses(), {kind = "robots", force = force, amount = amount, ends = game.tick + reward.duration, duration = reward.duration})
end

local function end_robots(bonus)
  if bonus.force.valid then bonus.force[ROBOT_FIELD] = bonus.force[ROBOT_FIELD] - bonus.amount end
end

-- ------------------------------------------- bonuses wiped by the game

local function seen()
  local root = state.root()
  root.seen = root.seen or {}
  return root.seen
end

--- Notes the bonuses of the force, every second and when one is given.
local function remember(force)
  for _, rule in pairs(PERMANENT) do force_bonuses.remember(seen(), force, rule.fields) end
  force_bonuses.remember(seen(), force, PRODUCTION_FIELDS)
  force_bonuses.remember(seen(), force, {ROBOT_FIELD})
end

--- Gives again what the game wiped: everything after a reset of the research
--- effects, or (`only_wiped`) what is missing after a change of mods.
function rewards.restore(force, only_wiped)
  local function lost(field) return not only_wiped or force_bonuses.wiped(seen(), force, field) end
  for kind, rule in pairs(PERMANENT) do
    for _, field in pairs(rule.fields) do
      if lost(field) then force[field] = force[field] + total(kind) end
    end
  end
  for _, bonus in pairs(bonuses()) do
    if bonus.kind == "production" then
      bonus.after = bonus.after or {} -- a bonus started before 0.19.0
      for _, field in pairs(PRODUCTION_FIELDS) do
        if lost(field) then force[field] = force[field] + PRODUCTIVITY end
      end
      if next(bonus.after) then double_recipes(bonus) end
    elseif bonus.kind == "robots" and lost(ROBOT_FIELD) then
      force[ROBOT_FIELD] = force[ROBOT_FIELD] + bonus.amount
    end
  end
  remember(force)
end

-- ------------------------------------------------------------ free power

--- One invisible generator per electric network of the mission's world; new networks
--- get theirs on the next refresh.
local function cover_networks(bonus)
  local covered = {}
  for _, generator in pairs(bonus.entities) do
    if generator.valid and generator.electric_network_id then covered[generator.electric_network_id] = true end
  end
  local surface = game.surfaces[bonus.world or "nauvis"]
  if not surface then return end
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
  local bonus = {kind = "power", force = force, world = state.surface().name, entities = {}, ends = game.tick + reward.duration, duration = reward.duration}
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

-- ---------------------------------------------------------- epic machine

--- One for the whole team.
local function give_epic(reward, force)
  local item = reward.item
  catalog.give({name = item, count = 1, quality = "epic"})
  force.print({"duo-stars-mission.epic-given", "[item=" .. item .. ",quality=epic]", prototypes.item[item].localised_name})
end

-- --------------------------------------------------------- Binary turret

--- One Binary turret for the duo: the first connected player with room gets
--- it, else it drops at a player's feet (or at the spawn with nobody online).
local function give_binary(_, force)
  local root = state.root()
  root.binaries = rewards.binaries() + 1
  local stack = {name = BINARY, count = 1}
  local players = force.connected_players
  for _, player in pairs(players) do
    if player.can_insert(stack) and player.insert(stack) > 0 then
      force.print({"duo-stars-mission.binary-given", player.name, root.binaries, BINARY_LIMIT})
      return
    end
  end
  local surface = players[1] and players[1].surface or state.nauvis()
  local position = players[1] and players[1].position or force.get_spawn_position(surface)
  surface.spill_item_stack{position = position, stack = stack, enable_looted = true}
  force.print({"duo-stars-mission.binary-dropped", string.format("[gps=%d,%d,%s]", position.x, position.y, surface.name),
    root.binaries, BINARY_LIMIT})
end

--- A destroyed Binary turret frees its place: a later mission can give it back.
function rewards.binary_destroyed()
  local root = state.root()
  root.binaries = math.max(0, rewards.binaries() - 1)
end

-- ----------------------------------------------------------------- apply

local APPLY = {deposit = place_deposit, production = start_production, power = start_power, turret = give_turret, binary = give_binary,
  robots = start_robots, epic = give_epic, quality = choice.add}
for kind in pairs(PERMANENT) do APPLY[kind] = give_permanent end
local EXPIRE = {production = end_production, power = end_power, robots = end_robots}

function rewards.apply(reward, force)
  rewards.renew(reward)
  APPLY[reward.kind](reward, force)
  remember(force)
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
  remember(state.force())
  return changed
end

function rewards.active()
  return bonuses()
end

return rewards
