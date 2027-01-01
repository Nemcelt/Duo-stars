-- Mission types. Each one says when it is available, builds a mission sized
-- to the base, and tracks it:
--   available()            the base can get this type now
--   create(minutes, level) a mission (without type, duration or reward), or nil;
--                          level: 1 easy, 2 medium, 3 hard, set by the reward
--   start(mission)         the timer starts
--   progress(mission)      a number counted against mission.target
--   finish(mission, won)   clean-up when the mission ends, won or not
--   goal(mission), where(mission), sprite(mission), progress_text(mission, n)
-- Optional: minutes (fixed durations), lost(mission) (failed early),
-- update(mission) (every second while active, before progress),
-- fast_update(mission) (every 10 ticks while active), rewards (the only reward
-- kinds it is offered for), level (its own level, whatever the reward).

local aggression = require("lib.aggression")
local difficulty = require("lib.difficulty")
local titans = require("lib.titans")
local state = require("scripts.missions.state")
local generator = require("scripts.missions.generator")
local rewards = require("scripts.missions.rewards")

local types = {}

local mission_chest = require("lib.mission-chest")
local CHEST = mission_chest.name
local CLEAR_SEARCH = 700          -- tiles from the spawn where nests are looked for
local CLEAR = {5, 10, 20}         -- by level: the nearest nests, whatever their group
local CLEAR_GROUP = 48            -- nests this close share a mark on the map
local CLEAR_FAR = 500             -- tiles: 5 more minutes when a nest is farther
local DELIVERY_SHARE = {0.5, 0.8, 1.2} -- by level: of what the lines make at full speed during the mission
local TURRET_TYPES = {"ammo-turret", "electric-turret", "fluid-turret", "artillery-turret", "turret"}

local function item_name(item)
  return prototypes.item[item].localised_name
end

local function gps(position)
  return string.format("[gps=%d,%d,%s]", position.x, position.y, state.surface().name)
end

local function on_nauvis()
  return state.surface() == state.nauvis()
end

local function count_of(mission)
  return {"duo-stars-mission.progress", mission.progress or 0, mission.target}
end

local function rate(statistics, item, category)
  return statistics.get_flow_count{
    name = item, category = category, precision_index = defines.flow_precision_index.ten_minutes, count = true,
  } / 10
end

local function counted(list)
  local gone = 0
  for _, entity in pairs(list) do
    if not entity.valid then gone = gone + 1 end
  end
  return gone
end

-- ------------------------------------------------------------ production

types.production = {
  available = function() return true end,
  create = function(minutes, level)
    local options = generator.options(minutes, level)
    if #options == 0 then return nil end
    local pick = generator.weighted_pick(options)
    return {item = pick.item, target = pick.target, new_line = pick.new_line}
  end,
  start = function(mission)
    mission.start_count = state.force().get_item_production_statistics(state.surface()).get_input_count(mission.item)
  end,
  progress = function(mission)
    local made = state.force().get_item_production_statistics(state.surface()).get_input_count(mission.item)
    return math.max(0, made - mission.start_count)
  end,
  finish = function() end,
  goal = function(mission)
    return {"duo-stars-mission.goal-production", mission.target, mission.item, item_name(mission.item)}
  end,
  where = function() return nil end,
  sprite = function(mission) return "item/" .. mission.item end,
  progress_text = count_of,
}

-- -------------------------------------------------------------- delivery
-- Bring items into a golden chest placed near the spawn when the timer
-- starts. On Nauvis only, once a first satellite is reached: items from any
-- surface count.

local function force_rate(item)
  local total = 0
  for _, surface in pairs(game.surfaces) do
    total = total + rate(state.force().get_item_production_statistics(surface), item, "input")
  end
  return total
end

local function stored(item)
  local count = 0
  for _, chest in pairs(state.surface().find_entities_filtered{type = {"container", "logistic-container"}, force = state.force()}) do
    count = count + chest.get_item_count(item)
  end
  return count
end

local function replace_chest(mission)
  local chest = mission.chest
  if not (chest and chest.valid) then return end
  local contents = chest.get_inventory(defines.inventory.chest).get_contents()
  local surface, position, force = chest.surface, chest.position, chest.force
  chest.destroy()
  local plain = surface.create_entity{name = "steel-chest", position = position, force = force}
  -- The golden chest holds more than a steel one: what is left goes into more
  -- chests beside it, and on the ground if there is no room for them.
  for _, stack in pairs(contents) do
    local left = stack.count
    while left > 0 do
      local given = {name = stack.name, count = left, quality = stack.quality}
      left = left - (plain and plain.insert(given) or 0)
      if left > 0 then
        local beside = surface.find_non_colliding_position("steel-chest", position, 20, 1)
        plain = beside and surface.create_entity{name = "steel-chest", position = beside, force = force}
        if not plain then
          given.count = left
          surface.spill_item_stack{position = position, stack = given, force = force}
          left = 0
        end
      end
    end
  end
end

types.delivery = {
  available = function()
    local technology = state.force().technologies["duo-stars-lumen-discovery"]
    return on_nauvis() and technology ~= nil and technology.researched
  end,
  create = function(minutes, level)
    local options = {}
    local survey = generator.survey()
    local slots = prototypes.entity[CHEST].get_inventory_size(defines.inventory.chest)
    for item, candidate in pairs(survey.candidates) do
      local line = survey.line(item)
      local made = math.max(force_rate(item), line.count > 0 and line.rate or 0)
      local target = made * minutes * DELIVERY_SHARE[level] * generator.difficulty_factor()
      -- The golden chest must hold it all.
      local room = slots * 0.9 * math.max(mission_chest.stack, prototypes.item[item].stack_size)
      if made >= generator.MIN_RATE and target >= 50 and target <= room then
        -- Goods made away from Nauvis are favoured: they have to travel.
        local away = survey.total(item) == 0 and 2 or 1
        table.insert(options, {item = item, weight = candidate.weight * away, target = target, room = room})
      end
    end
    if #options == 0 then return nil end
    local pick = generator.weighted_pick(options)
    -- What already waits in the chests does not make the mission shorter, up
    -- to twice the target.
    local target = math.min(pick.room, pick.target + math.min(pick.target, stored(pick.item)))
    return {item = pick.item, target = generator.readable(target)}
  end,
  start = function(mission)
    local surface, force = state.surface(), state.force()
    local spawn = force.get_spawn_position(surface)
    local position = surface.find_non_colliding_position(CHEST, {spawn.x + 6, spawn.y + 6}, 40, 1)
    if not position then return end
    local chest = surface.create_entity{name = CHEST, position = position, force = force}
    chest.destructible = false
    chest.minable_flag = false
    mission.chest = chest
    mission.tag = force.add_chart_tag(surface, {position = position, icon = {type = "item", name = mission.item}, text = "Mission"})
  end,
  progress = function(mission)
    if not (mission.chest and mission.chest.valid) then return 0 end
    return mission.chest.get_item_count(mission.item)
  end,
  finish = function(mission, won)
    if won and mission.chest and mission.chest.valid then
      mission.chest.remove_item{name = mission.item, count = mission.target}
    end
    replace_chest(mission)
    if mission.tag and mission.tag.valid then mission.tag.destroy() end
  end,
  goal = function(mission)
    return {"duo-stars-mission.goal-delivery", mission.target, mission.item, item_name(mission.item)}
  end,
  where = function(mission)
    if mission.chest and mission.chest.valid then return {"duo-stars-mission.where-delivery", gps(mission.chest.position)} end
    return {"duo-stars-mission.where-delivery-pending"}
  end,
  sprite = function(mission) return "item/" .. mission.item end,
  progress_text = count_of,
}

-- ----------------------------------------------------------------- clear
-- Destroy the nearest nests, each group marked on the map.

local function nest_icon()
  return state.surface().name == "gleba" and "gleba-spawner" or "biter-spawner"
end

types.clear = {
  available = function()
    local recipe = state.force().recipes["gun-turret"]
    return recipe ~= nil and recipe.enabled
  end,
  create = function(minutes, level)
    local surface, spawn = state.surface(), state.center()
    local nests = surface.find_entities_filtered{type = "unit-spawner", force = "enemy", position = spawn, radius = CLEAR_SEARCH}
    if #nests < CLEAR[level] then return nil end
    local function distance(a, b)
      local dx, dy = a.x - b.x, a.y - b.y
      return math.sqrt(dx * dx + dy * dy)
    end
    table.sort(nests, function(a, b) return distance(a.position, spawn) < distance(b.position, spawn) end)
    local targets, centers = {}, {}
    for i = 1, CLEAR[level] do
      targets[i] = nests[i]
      local marked = false
      for _, center in pairs(centers) do marked = marked or distance(center, nests[i].position) <= CLEAR_GROUP end
      if not marked then table.insert(centers, nests[i].position) end
    end
    return {targets = targets, target = #targets, center = centers[1], centers = centers,
      distance = math.floor(distance(centers[1], spawn)),
      minutes = minutes + (distance(targets[#targets].position, spawn) > CLEAR_FAR and 5 or 0)}
  end,
  start = function(mission)
    local surface, force = state.surface(), state.force()
    local seen = CLEAR_GROUP + 32
    mission.tags = {}
    for _, c in pairs(mission.centers or {mission.center}) do
      force.chart(surface, {{c.x - seen, c.y - seen}, {c.x + seen, c.y + seen}})
      table.insert(mission.tags, force.add_chart_tag(surface, {position = c, icon = {type = "entity", name = nest_icon()}, text = "Mission"}))
    end
  end,
  progress = function(mission) return counted(mission.targets) end,
  finish = function(mission)
    -- `tag`: a mission started before 0.19.0.
    for _, tag in pairs(mission.tags or {mission.tag}) do
      if tag.valid then tag.destroy() end
    end
  end,
  goal = function(mission) return {"duo-stars-mission.goal-clear", mission.target} end,
  where = function(mission) return {"duo-stars-mission.where-clear", gps(mission.center), mission.distance} end,
  sprite = function() return "entity/" .. nest_icon() end,
  progress_text = count_of,
}

-- ----------------------------------------------------------------- waves
-- Enemies come one wave a minute, each from one of the nearest nests, and
-- march on the base (owner's idea, 2027-01-01). Won when all of them are dead
-- before the timer ends, lost when LOST_TURRETS turrets have fallen. Hard ones
-- bring Titans even without a Titan nest around (owner's choice), once the
-- evolution lets them live.

local WAVES = {3, 5, 7}             -- by level
local WAVE_EVERY = state.MINUTE
local WAVE_FIRST = 30 * 60          -- ticks before the first one
local WAVE_MARGIN = 6               -- minutes left after the last one is due
local WAVE_SIZE = {6, 24}           -- enemies in a wave: at no evolution, and added at full evolution
local WAVE_LEVEL = {1, 1.3, 1.6}
local WAVE_TITANS = {1, 3}          -- in each wave: when titans appear, and at full evolution
local WAVE_RADIUS = 1000            -- tiles from the spawn where nests are looked for
local WAVE_NESTS = 3                -- the nearest groups of nests the waves come from
types.LOST_TURRETS = 5

local WAVE_UNITS = {
  {0.3, {"small-biter", "small-spitter", "medium-biter"}},
  {0.6, {"medium-biter", "medium-spitter", "big-biter"}},
  {0.85, {"big-biter", "big-spitter", "behemoth-biter"}},
  {math.huge, {"behemoth-biter", "behemoth-spitter", "big-biter"}},
}

-- On Gleba, fewer but stronger enemies; stompers stand for the Titans: none in
-- the easy missions, more of them in the hard ones.
local GLEBA_SIZE = {4, 10}
local GLEBA_TIERS = {{0.35, "small"}, {0.75, "medium"}, {math.huge, "big"}}
local GLEBA_UNITS = {
  {"wriggler", "strafer"},
  {"wriggler", "strafer", "wriggler", "strafer", "stomper"},
  {"wriggler", "strafer", "stomper"},
}

local function march(unit, position)
  unit.commandable.set_command{type = defines.command.attack_area, destination = position, radius = 60,
    distraction = defines.distraction.by_anything}
end

-- An order done or impossible: the game then lets the unit wander for good.
local function idle(commandable)
  local command = commandable.has_command and commandable.command
  return not command or command.type == defines.command.wander
end

local function wave_origins()
  local surface, spawn = state.surface(), state.center()
  local nests = surface.find_entities_filtered{type = "unit-spawner", force = "enemy", position = spawn, radius = WAVE_RADIUS}
  local function distance(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2) end
  local far = {}
  for i, nest in pairs(nests) do far[i] = {position = nest.position, distance = distance(nest.position, spawn)} end
  table.sort(far, function(a, b) return a.distance < b.distance end)
  local origins = {}
  for _, nest in ipairs(far) do
    local apart = true
    for _, origin in pairs(origins) do apart = apart and distance(origin, nest.position) > 2 * CLEAR_GROUP end
    if apart then table.insert(origins, {x = nest.position.x, y = nest.position.y}) end
    if #origins == WAVE_NESTS then break end
  end
  return origins
end

local function titans_awake()
  return on_nauvis() and game.forces.enemy.get_evolution_factor(state.surface()) >= aggression.get().titan.start
end

--- The names of the enemies of one wave.
local function wave_names(level)
  local evolution = game.forces.enemy.get_evolution_factor(state.surface())
  local names, kinds, size = {}, nil, WAVE_SIZE
  if state.surface().name == "gleba" then
    size, kinds = GLEBA_SIZE, {}
    for _, step in ipairs(GLEBA_TIERS) do
      if evolution < step[1] then
        for i, kind in ipairs(GLEBA_UNITS[level]) do kinds[i] = step[2] .. "-" .. kind .. "-pentapod" end
        break
      end
    end
  end
  for _, step in ipairs(kinds and {} or WAVE_UNITS) do
    if evolution < step[1] then kinds = step[2] break end
  end
  for i = 1, math.floor((size[1] + size[2] * evolution) * WAVE_LEVEL[level] * generator.difficulty_factor()) do
    table.insert(names, kinds[(i - 1) % #kinds + 1])
  end
  local anger = aggression.get()
  if level == 3 and titans_awake() then
    for i = 1, math.floor(WAVE_TITANS[1] + (WAVE_TITANS[2] - WAVE_TITANS[1]) * titans.progress(anger, evolution) + 0.5) do
      table.insert(names, titans.UNITS[(i - 1) % #titans.UNITS + 1])
    end
  end
  return names
end

local function drop_tag(mission)
  if mission.tag and mission.tag.valid then mission.tag.destroy() end
  mission.tag = nil
end

local function send_wave(mission)
  local surface, force = state.surface(), state.force()
  mission.sent = mission.sent + 1
  mission.wake_tick = game.tick + WAVE_EVERY
  mission.origin = mission.origins[state.rng()(1, #mission.origins)]
  for _, name in pairs(wave_names(mission.strength)) do
    local position = prototypes.entity[name] and surface.find_non_colliding_position(name, mission.origin, 40, 1)
    local unit = position and surface.create_entity{name = name, position = position, force = "enemy"}
    if unit then
      march(unit, mission.target_position)
      table.insert(mission.units, unit)
    end
  end
  drop_tag(mission)
  mission.tag = force.add_chart_tag(surface, {position = mission.origin, icon = {type = "entity", name = nest_icon()}, text = "Mission"})
  force.print({"duo-stars-mission.wave-sent", mission.sent, mission.waves, gps(mission.origin)})
end

local function alive(mission)
  local left = {}
  for _, unit in pairs(mission.units or {}) do if unit.valid then table.insert(left, unit) end end
  return left
end

types.waves = {
  available = function()
    if not settings.global["duo-stars-missions-waves"].value or state.surface().peaceful_mode then return false end
    return state.surface().count_entities_filtered{type = TURRET_TYPES, force = state.force(), limit = types.LOST_TURRETS} >= types.LOST_TURRETS
  end,
  create = function(_, level)
    local origins = wave_origins()
    if #origins == 0 then return nil end
    return {waves = WAVES[level], strength = level, origins = origins, target = WAVES[level], minutes = WAVES[level] + WAVE_MARGIN}
  end,
  start = function(mission)
    local center = state.center()
    mission.target_position = {x = center.x, y = center.y}
    mission.units, mission.sent, mission.turrets_lost = {}, 0, 0
    mission.wake_tick = game.tick + WAVE_FIRST
  end,
  update = function(mission)
    if mission.sent < mission.waves and game.tick >= mission.wake_tick then send_wave(mission) end
    mission.units = alive(mission)
    -- Nobody is left wandering on the way: the mission could not end.
    for _, unit in pairs(mission.units) do
      if idle(unit.commandable) then march(unit, mission.target_position) end
    end
  end,
  -- Waves beaten: those sent before, and the last one once nobody is left.
  progress = function(mission)
    if not mission.sent or mission.sent == 0 then return 0 end
    return #alive(mission) == 0 and mission.sent or mission.sent - 1
  end,
  lost = function(mission) return mission.turrets_lost >= types.LOST_TURRETS end,
  finish = function(mission, won)
    drop_tag(mission)
    -- No penalty for a failure: the enemies left go back into the ground.
    if not won then
      for _, unit in pairs(alive(mission)) do unit.destroy() end
    end
  end,
  goal = function(mission) return {"duo-stars-mission.goal-waves", mission.waves} end,
  where = function(mission)
    if not mission.sent then return {"duo-stars-mission.where-waves", types.LOST_TURRETS} end
    return {"duo-stars-mission.where-waves-active", types.LOST_TURRETS, mission.turrets_lost}
  end,
  sprite = function(mission)
    if state.surface().name == "gleba" then return "entity/medium-strafer-pentapod" end
    return "entity/" .. (mission.strength == 3 and titans_awake() and titans.UNITS[1] or "medium-biter")
  end,
  progress_text = function(mission)
    if (mission.sent or 0) == 0 then return {"duo-stars-mission.wave-coming"} end
    return {"duo-stars-mission.wave-count", mission.sent, mission.waves, #alive(mission), types.waves.sprite(mission)}
  end,
}

-- ------------------------------------------------------------------ worm
-- Kill the demolisher of Vulcanus nearest to the base, of the size of the
-- level (owner's idea, 2027-01-01). Offered only to a force that can make a
-- weapon strong enough for it.

local WORMS = {
  {name = "small-demolisher", minutes = 5,
    weapons = {"tank", "laser-turret", "rocket-turret", "tesla-turret", "artillery-turret", "railgun-turret", "uranium-rounds-magazine"}},
  {name = "medium-demolisher", minutes = 10, weapons = {"uranium-cannon-shell", "artillery-turret", "railgun-turret", "railgun"}},
  {name = "big-demolisher", minutes = 15, weapons = {"artillery-turret", "railgun-turret", "railgun"}},
}
local WORM_TAG = 5                  -- updates (seconds) between two moves of its mark on the map

local function head_of(worm)
  local nodes = worm.get_body_nodes()
  local node = nodes[1]
  return node and {x = node.x or node[1], y = node.y or node[2]}
end

local function mark_worm(mission)
  drop_tag(mission)
  local position = mission.worm.valid and head_of(mission.worm)
  if not position then return end
  mission.origin = position
  mission.tag = state.force().add_chart_tag(state.surface(), {position = position, icon = {type = "entity", name = mission.worm_name}, text = "Mission"})
end

types.worm = {
  available = function() return state.surface().name == "vulcanus" end,
  create = function(_, level)
    local rule, recipes = WORMS[level], state.force().recipes
    local armed = false
    for _, weapon in pairs(rule.weapons) do armed = armed or recipes[weapon] ~= nil and recipes[weapon].enabled end
    if not armed then return nil end
    local center, nearest, best = state.center(), nil, nil
    for _, worm in pairs(state.surface().get_segmented_units()) do
      local head = worm.valid and worm.prototype.name == rule.name and head_of(worm)
      if head then
        local distance = math.sqrt((head.x - center.x) ^ 2 + (head.y - center.y) ^ 2)
        if not best or distance < best then nearest, best = worm, distance end
      end
    end
    if not nearest then return nil end
    return {target = 1, minutes = rule.minutes, worm = nearest, worm_name = rule.name, origin = head_of(nearest), distance = math.floor(best)}
  end,
  start = function(mission)
    mission.updates = 0
    if not mission.worm.valid then return end
    local c, seen = head_of(mission.worm), 48
    state.force().chart(state.surface(), {{c.x - seen, c.y - seen}, {c.x + seen, c.y + seen}})
    mark_worm(mission)
  end,
  update = function(mission)
    mission.updates = mission.updates + 1
    if mission.updates % WORM_TAG == 0 and mission.worm.valid then mark_worm(mission) end
  end,
  progress = function(mission) return mission.worm.valid and 0 or 1 end,
  finish = function(mission) drop_tag(mission) end,
  goal = function(mission) return {"duo-stars-mission.goal-worm", prototypes.entity[mission.worm_name].localised_name} end,
  where = function(mission) return {"duo-stars-mission.where-worm", gps(mission.origin), mission.distance} end,
  sprite = function(mission) return "entity/" .. mission.worm_name end,
  progress_text = function(mission)
    return {"duo-stars-mission.worm-health", mission.worm.valid and math.ceil(mission.worm.health_ratio * 100) or 0}
  end,
}

-- ------------------------------------------------------------------ boss
-- The Colossus wakes up at a nest away from the base and marches on it with
-- an escort. Won when it dies before the timer ends; it sinks back into the
-- ground otherwise. Under 2/3 of its health it calls more enemies, under 1/3
-- it rages (faster), and every few seconds its stomp hurts what stands
-- around it. It flattens trees, rocks and cliffs on its way. A player who comes
-- close becomes its prey, before any turret (owner's request, 2026-12-30: it
-- used to stop at the first turret and never look at the players).

local BOSS = "duo-stars-boss"
local BOSS_MINUTES = 20
local BOSS_EVOLUTION = 0.5          -- not before this evolution on Nauvis
local BOSS_COOLDOWN = 4 * 60 * state.MINUTE
local BOSS_WAKE = 90                -- ticks between the ground bursting open and the boss
local BOSS_ESCORT = 8
local BOSS_CALL = 10                -- enemies called under 2/3 of its health
local BOSS_STOMP = {every = 5, radius = 6, damage = 250}  -- every 5 updates (seconds)
local BOSS_SIGHT = 45               -- tiles: a player this close becomes its prey
local BOSS_LOSE = 60                -- tiles: beyond, it gives up and goes back to the base
local BOSS_STUCK = 5                -- updates without moving, far from its prey, before it gives up
local BOSS_IGNORE = 10              -- updates spent on the base after giving up
-- Quality by aggression level (index in QUALITIES), one step up with two planets discovered.
local BOSS_QUALITY = {low = 1, medium = 2, high = 3, relentless = 4}
local QUALITIES = {"normal", "uncommon", "rare", "epic", "legendary"}
local PLANETS = {"vulcanus", "fulgora", "gleba", "aquilo"}

local function escort_names()
  local evolution = game.forces.enemy.get_evolution_factor(state.surface())
  local names = {}
  for _, name in pairs(evolution >= 0.85 and {"duo-stars-titan-biter", "behemoth-biter", "duo-stars-titan-spitter"}
    or {"behemoth-biter", "big-biter", "behemoth-spitter"}) do
    if prototypes.entity[name] then table.insert(names, name) end
  end
  return names
end

local function attack_base(mission, unit)
  unit.commandable.set_command{type = defines.command.attack_area, destination = mission.target_position,
    radius = 60, distraction = defines.distraction.by_anything}
end

local function spawn_escort(mission, around, count)
  local surface = state.surface()
  local names = escort_names()
  mission.escort = mission.escort or {}
  for i = 1, count do
    local name = names[(i - 1) % #names + 1]
    local position = surface.find_non_colliding_position(name, around, 20, 1)
    local unit = position and surface.create_entity{name = name, position = position, force = "enemy"}
    if unit then
      attack_base(mission, unit)
      table.insert(mission.escort, unit)
    end
  end
end

local function boss_quality()
  local level = BOSS_QUALITY[difficulty.get().aggression] or 1
  local planets = 0
  for _, planet in pairs(PLANETS) do
    local technology = state.force().technologies["planet-discovery-" .. planet]
    if technology and technology.researched then planets = planets + 1 end
  end
  if planets >= 2 then level = level + 1 end
  local name = QUALITIES[math.min(level, #QUALITIES)]
  return prototypes.quality[name] and name or "normal"
end

local function wake(mission)
  local surface = state.surface()
  local position = surface.find_non_colliding_position(BOSS, mission.origin, 40, 1) or mission.origin
  local boss = surface.create_entity{name = BOSS, position = position, force = "enemy", quality = boss_quality()}
  if not boss then return end
  mission.boss = boss
  attack_base(mission, boss)
  spawn_escort(mission, position, BOSS_ESCORT)
  state.force().print({"duo-stars-mission.boss-awake", gps(position)})
end

-- Trees, rocks and cliffs do not block it (prototypes/boss-collision.lua):
-- they fall in front of it, a little ahead of its body.
local function flatten(boss)
  local surface = boss.surface
  local angle = boss.orientation * 2 * math.pi
  local ahead = {x = boss.position.x + 1.5 * math.sin(angle), y = boss.position.y - 1.5 * math.cos(angle)}
  for _, obstacle in pairs(surface.find_entities_filtered{position = ahead, radius = 3.5,
    type = {"tree", "simple-entity"}}) do
    obstacle.die()
  end
  for _, cliff in pairs(surface.find_entities_filtered{position = ahead, radius = 3, type = "cliff"}) do
    cliff.destroy{do_cliff_correction = true}
  end
end

local function stomp(boss)
  local surface = boss.surface
  surface.create_entity{name = "big-artillery-explosion", position = boss.position}
  for _, entity in pairs(surface.find_entities_filtered{position = boss.position, radius = BOSS_STOMP.radius,
    force = state.force()}) do
    if entity.valid and entity.is_entity_with_health and entity.health then
      entity.damage(BOSS_STOMP.damage, "enemy", "physical", boss)
    end
  end
end

-- ------- The prey: a player on foot, or the car, tank or spidertron they are in.

local function distance_between(a, b)
  local dx, dy = a.position.x - b.position.x, a.position.y - b.position.y
  return math.sqrt(dx * dx + dy * dy)
end

local function is_prey(entity)
  if entity.type == "character" then return entity.vehicle == nil end
  return (entity.get_driver() or entity.get_passenger()) ~= nil
end

-- It keeps its prey until it loses it, unless another player comes twice as
-- close: a player can draw it away from the other one.
local function choose_prey(mission, boss)
  local nearest, best
  for _, entity in pairs(boss.surface.find_entities_filtered{position = boss.position, radius = BOSS_SIGHT,
    type = {"character", "car", "spider-vehicle"}, force = state.force()}) do
    if is_prey(entity) then
      local distance = distance_between(boss, entity)
      if not best or distance < best then nearest, best = entity, distance end
    end
  end
  local current = mission.prey
  if current and current.valid and current.surface == boss.surface and is_prey(current) then
    local distance = distance_between(boss, current)
    if distance <= BOSS_LOSE and not (best and best < distance / 2) then return current end
  end
  return nearest
end

-- True once it has stood still too long without reaching its prey (walls, water).
local function stuck(mission, boss, prey)
  local last = mission.last_position
  local position = boss.position
  local moved = not last or math.abs(position.x - last.x) + math.abs(position.y - last.y) > 1
  mission.last_position = {x = position.x, y = position.y}
  mission.still = (moved or distance_between(boss, prey) < 8) and 0 or (mission.still or 0) + 1
  return mission.still >= BOSS_STUCK
end

-- One order per change only: a new order restarts its path.
local function hunt(mission, boss)
  local ignoring = mission.updates < (mission.ignore_until or 0)
  local prey = not ignoring and choose_prey(mission, boss) or nil
  local commandable = boss.commandable
  if prey and prey ~= mission.prey then
    mission.prey, mission.still, mission.last_position = prey, 0, nil
    commandable.set_command{type = defines.command.attack, target = prey, distraction = defines.distraction.none}
  elseif prey and (idle(commandable) or stuck(mission, boss, prey)) then
    -- out of reach: it goes on with the base, breaking what stands in its way
    mission.prey, mission.ignore_until = nil, mission.updates + BOSS_IGNORE
    attack_base(mission, boss)
  elseif not prey and (mission.prey or idle(commandable)) then
    mission.prey = nil
    attack_base(mission, boss)
  end
end

types.boss = {
  minutes = BOSS_MINUTES,
  rewards = {binary = true, turret = true},
  level = 3,
  available = function()
    if not on_nauvis() or not settings.global["duo-stars-missions-boss"].value or not prototypes.entity[BOSS] then return false end
    local root = state.root()
    if root.boss_tick and game.tick < root.boss_tick + BOSS_COOLDOWN then return false end
    if game.forces.enemy.get_evolution_factor(state.surface()) < BOSS_EVOLUTION then return false end
    return state.surface().count_entities_filtered{type = TURRET_TYPES, force = state.force(), limit = 1} > 0
  end,
  create = function()
    return {target = 1, minutes = BOSS_MINUTES}
  end,
  start = function(mission)
    local surface, force = state.surface(), state.force()
    local spawn = force.get_spawn_position(surface)
    local origin, best
    -- the nearest nest at least 150 tiles from the spawn
    for _, nest in pairs(surface.find_entities_filtered{type = "unit-spawner", force = "enemy", position = spawn, radius = 1000}) do
      local dx, dy = nest.position.x - spawn.x, nest.position.y - spawn.y
      local distance = math.sqrt(dx * dx + dy * dy)
      if distance >= 150 and (not best or distance < best) then
        origin, best = {x = nest.position.x, y = nest.position.y}, distance
      end
    end
    if not origin then
      local angle = state.rng()() * 2 * math.pi
      origin = {x = spawn.x + 200 * math.cos(angle), y = spawn.y + 200 * math.sin(angle)}
    end
    mission.origin = origin
    mission.target_position = {x = spawn.x, y = spawn.y}
    mission.wake_tick = game.tick + BOSS_WAKE
    mission.updates = 0
    state.root().boss_tick = game.tick
    surface.create_entity{name = "big-artillery-explosion", position = origin}
  end,
  update = function(mission)
    if not mission.boss then
      if game.tick >= mission.wake_tick then wake(mission) end
      return
    end
    local boss = mission.boss
    if not boss.valid then return end
    mission.updates = mission.updates + 1
    if mission.updates % BOSS_STOMP.every == 0 then stomp(boss) end
    hunt(mission, boss)
    local share = boss.health / boss.max_health
    if share < 2 / 3 and not mission.called then
      mission.called = true
      spawn_escort(mission, boss.position, BOSS_CALL)
      state.force().print({"duo-stars-mission.boss-call"})
    end
    if share < 1 / 3 and not mission.raging then
      mission.raging = true
      boss.surface.create_entity{name = BOSS .. "-rage", position = boss.position, target = boss}
      state.force().print({"duo-stars-mission.boss-rage"})
    end
  end,
  fast_update = function(mission)
    if mission.boss and mission.boss.valid then flatten(mission.boss) end
  end,
  progress = function(mission)
    if mission.boss and not mission.boss.valid then return 1 end
    return 0
  end,
  finish = function(mission, won)
    if not won and mission.boss and mission.boss.valid then
      mission.boss.surface.create_entity{name = "big-artillery-explosion", position = mission.boss.position}
      mission.boss.destroy()
    end
  end,
  goal = function() return {"duo-stars-mission.goal-boss"} end,
  where = function(mission)
    if mission.origin then return {"duo-stars-mission.where-boss", gps(mission.origin)} end
    return {"duo-stars-mission.where-boss-pending"}
  end,
  sprite = function() return "entity/" .. BOSS end,
  progress_text = function(mission)
    local boss = mission.boss
    if not boss then return {"duo-stars-mission.boss-waking"} end
    if not boss.valid then return {"duo-stars-mission.boss-health", 0} end
    return {"duo-stars-mission.boss-health", math.ceil(boss.health / boss.max_health * 100)}
  end,
}

types.TURRET_TYPES = TURRET_TYPES

-- ---------------------------------------------------------------- choice

-- Chances of each type (owner's choice, 2027-01-01: Build, Research and the
-- single wave of Defense are gone); the part of one the base
-- cannot get goes to the others. The Colossus is drawn apart: half of the
-- missions that give a turret, never any other.
local CHANCES = {waves = 35, worm = 35, clear = 25, production = 20, delivery = 20}
local NAMES = {"waves", "worm", "clear", "production", "delivery"}
local BOSS_SHARE = 0.5

function types.get(mission)
  return types[mission.type]
end

--- 1 easy, 2 medium, 3 hard (missions from older saves have no level of their own).
function types.level(mission)
  return mission.level or rewards.level(mission.reward)
end

--- Where a running mission takes place on its world, or nil when it is everywhere.
function types.position(mission)
  if mission.boss and mission.boss.valid then return mission.boss.position end
  if mission.chest and mission.chest.valid then return mission.chest.position end
  -- the first nest still standing, else its group
  for _, nest in pairs(mission.type == "clear" and mission.targets or {}) do
    if nest.valid then return nest.position end
  end
  for _, unit in pairs(mission.type == "waves" and mission.units or {}) do
    if unit.valid then return unit.position end
  end
  return mission.origin or mission.center
end

local function fits(name, reward)
  local only = types[name].rewards
  return not only or only[reward.kind] == true
end

--- Builds a mission of type `name` for `reward` (drawn if nil), ignoring
--- availability (also used by the self-test). Nil when the base cannot get it.
function types.make(name, reward)
  local handler = types[name]
  if not reward then reward = handler.rewards and rewards.best() or rewards.pick() end
  local level = handler.level or rewards.level(reward)
  local minutes = handler.minutes or generator.MINUTES[level]
  local mission = handler.create(minutes, level)
  if not mission then return nil end
  minutes = mission.minutes or minutes
  mission.minutes = nil
  mission.type = name
  mission.level = level
  mission.duration = minutes * state.MINUTE
  mission.reward = rewards.timed(reward, mission.duration)
  return mission
end

--- A mission of an available type for `reward`, on the world set in the state.
local function pick_here(reward)
  if fits("boss", reward) and types.boss.available() and state.rng()() < BOSS_SHARE then
    return types.make("boss", reward)
  end
  local pool = {}
  for _, name in pairs(NAMES) do
    if fits(name, reward) and types[name].available() then table.insert(pool, {name = name, weight = CHANCES[name]}) end
  end
  while #pool > 0 do
    local pick = generator.weighted_pick(pool)
    local mission = types.make(pick.name, reward)
    if mission then return mission end
    for i, entry in pairs(pool) do
      if entry == pick then table.remove(pool, i) break end
    end
  end
end

--- A reward is drawn first; it sets the level. Then a world among those where
--- the players are, at even odds, and a mission for it; the next world when
--- none fits, or nil. The world stays set in the state.
function types.pick()
  local reward, worlds = rewards.pick(), state.worlds()
  if #worlds == 0 then worlds = {state.nauvis()} end -- the self-test has no player
  while #worlds > 0 do
    state.set_world(table.remove(worlds, state.rng()(1, #worlds)))
    local mission = pick_here(reward)
    if mission then return mission end
  end
end

--- Where the mission takes place, for the banner: its world, then the place.
function types.place(mission)
  local where = types.get(mission).where(mission)
  if not where then return {"duo-stars-mission.goal-where", state.world_name()} end
  return on_nauvis() and where or {"", state.world_name(), ". ", where}
end

return types
