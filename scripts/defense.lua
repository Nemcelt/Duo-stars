-- Automated defense of Nauvis (docs/NAUVIS.md, part D): attacks that grow
-- with the base, even while nobody is on Nauvis, and Titan raids on isolated
-- outposts.
--
-- Waves: every few minutes (map setting, shortened by the aggression level),
-- the nests nearest to the base send a wave at it. Its size grows with the
-- number of buildings on Nauvis and with the pollution there; a small base
-- gets nothing. Units are picked like the nests pick them (their spawn
-- table at the current evolution), so titans come late, as set by the
-- difficulty (lib/aggression.lua).
-- Titan raids: once titans spawn on Nauvis (evolution), a few titans and an
-- escort leave the nest nearest to an isolated outpost (a train stop, or a
-- drill or pumpjack on a deep deposit, far from the base) and attack it.
--
-- Off with the map settings, in peaceful mode, without enemy nests, and for
-- a surface with no player buildings. The Planetary rampart (scripts/
-- projects.lua) warns when Nauvis is attacked while nobody is there.
--
-- storage.defense: next_wave, next_raid (ticks), rng, last = {kind, units, target}

local aggression = require("lib.aggression")

local defense = {}

local MINUTE = 60 * 60

-- Balance.
local WAVE = {
  buildings_per_unit = 400,  -- one attacker per this many player entities on Nauvis
  pollution_divisor = 30,    -- plus sqrt(total pollution) / this
  min_units = 5,             -- smaller waves are not sent
  max_units = 100,           -- and never more than this (or the map's group size)
  nest_radius = 900,         -- nests further from the base do not attack it
  first_minutes = 30,        -- no wave before this, in a new game
}
local RAID = {
  isolation = 250,           -- an outpost is this far from the base, at least
  nest_radius = 600,         -- the raid leaves a nest this close to the outpost
  titans = 2,                -- titans per raid at strength 1 (grows with evolution)
  max_titans = 5,
  escort = 6,                -- escort units per raid at strength 1
  first_minutes = 60,
}
local TITANS = {"duo-stars-titan-biter", "duo-stars-titan-spitter"}
local DEEP = "^duo%-stars%-deep%-"

local function root()
  storage.defense = storage.defense or {}
  return storage.defense
end

local function rng()
  local r = root()
  r.rng = r.rng or game.create_random_generator()
  return r.rng
end

local function setting(name)
  return settings.global["duo-stars-defense-" .. name].value
end

local function surface()
  return game.surfaces.nauvis
end

local function force()
  return game.forces.player
end

--- Minutes between two events of `kind` ("wave" or "raid"), with the aggression level.
local function interval(kind)
  local minutes = setting(kind .. "-minutes")
  return math.max(1, minutes / math.sqrt(aggression.get().expansion)) * MINUTE
end

local function strength()
  return setting("strength") * aggression.get().group
end

local function enemies_active(s)
  if not s then return false end
  local ok, peaceful = pcall(function() return s.peaceful_mode end)
  if ok and peaceful then return false end
  local ok_no, none = pcall(function() return s.no_enemies_mode end)
  if ok_no and none then return false end
  return game.forces.enemy ~= nil
end

local function base_center(s)
  return force().get_spawn_position(s)
end

local function distance2(a, b)
  local dx, dy = a.x - b.x, a.y - b.y
  return dx * dx + dy * dy
end

local function nearest_nest(s, position, radius)
  local nests = s.find_entities_filtered{type = "unit-spawner", force = "enemy", position = position, radius = radius}
  if #nests == 0 then return nil end
  return s.get_closest(position, nests)
end

-- Weight of a spawn table entry at `evolution` (linear between its points).
local function weight_at(points, evolution)
  local previous
  for _, point in ipairs(points) do
    local e, w = point.evolution_factor or point[1], point.weight or point[2]
    if evolution <= e then
      if not previous then return w end
      local pe, pw = previous.evolution_factor or previous[1], previous.weight or previous[2]
      if e == pe then return w end
      return pw + (w - pw) * (evolution - pe) / (e - pe)
    end
    previous = point
  end
  return previous and (previous.weight or previous[2]) or 0
end

--- A unit name from the nest `nest`'s spawn table at `evolution`.
local function pick_unit(nest, evolution, exclude)
  local entries, total = {}, 0
  for _, entry in pairs(nest.prototype.result_units or {}) do
    local unit = entry.unit
    local w = weight_at(entry.spawn_points or {}, evolution)
    if w > 0 and prototypes.entity[unit] and not (exclude and exclude[unit]) then
      total = total + w
      table.insert(entries, {unit, total})
    end
  end
  if total <= 0 then return nil end
  local roll = rng()() * total
  for _, entry in ipairs(entries) do
    if roll <= entry[2] then return entry[1] end
  end
  return entries[#entries][1]
end

local function send(s, names, origin, target, radius)
  local units = {}
  for _, name in pairs(names) do
    local position = s.find_non_colliding_position(name, origin, 40, 1)
    local unit = position and s.create_entity{name = name, position = position, force = "enemy"}
    if unit then
      unit.commandable.set_command{type = defines.command.attack_area, destination = target, radius = radius,
        distraction = defines.distraction.by_anything}
      table.insert(units, unit)
    end
  end
  return units
end

---------------------------------------------------------------- waves

--- Size of the next wave on `s`, from the base and its pollution.
function defense.wave_size(s)
  s = s or surface()
  local buildings = s.count_entities_filtered{force = force()}
  local ok, pollution = pcall(s.get_total_pollution)
  if not ok then pollution = 0 end
  local size = strength() * (buildings / WAVE.buildings_per_unit + math.sqrt(math.max(0, pollution)) / WAVE.pollution_divisor)
  local cap = math.min(WAVE.max_units, game.map_settings.unit_group.max_unit_group_size or WAVE.max_units)
  return math.min(cap, math.floor(size)), buildings, pollution
end

--- Sends a wave at the base on Nauvis now. `min_units` forces at least that
--- many (tools/selftest). Returns the units sent (maybe none).
function defense.wave(min_units)
  local s = surface()
  if not enemies_active(s) then return {} end
  local size = defense.wave_size(s)
  if min_units then size = math.max(size, min_units) end
  if size < (min_units or WAVE.min_units) then return {} end
  local center = base_center(s)
  local nest = nearest_nest(s, center, WAVE.nest_radius)
  if not nest then return {} end
  local evolution = game.forces.enemy.get_evolution_factor(s)
  local names = {}
  for _ = 1, size do
    local name = pick_unit(nest, evolution)
    if name then table.insert(names, name) end
  end
  -- The nearest of our military targets, else the base centre.
  local target = s.find_nearest_enemy{position = nest.position, max_distance = WAVE.nest_radius, force = "enemy"}
  local destination = target and target.position or center
  local units = send(s, names, nest.position, destination, 40)
  root().last = {kind = "wave", units = #units, target = destination}
  return units
end

---------------------------------------------------------------- titan raids

-- A drill sees its resource only once it works: look under it instead.
local function on_deep_deposit(s, drill)
  local target = drill.mining_target
  if target and target.valid then return string.find(target.name, DEEP) ~= nil end
  local radius = drill.prototype.mining_drill_radius or 1
  local p = drill.position
  for _, resource in pairs(s.find_entities_filtered{type = "resource",
    area = {{p.x - radius, p.y - radius}, {p.x + radius, p.y + radius}}}) do
    if string.find(resource.name, DEEP) then return true end
  end
  return false
end

-- Isolated outposts on `s`: train stops, and drills or pumpjacks on deep
-- deposits, at least RAID.isolation tiles from the base.
local function outposts(s)
  local center = base_center(s)
  local far = RAID.isolation * RAID.isolation
  local list = {}
  for _, entity in pairs(s.find_entities_filtered{type = {"train-stop", "mining-drill"}, force = force()}) do
    if distance2(entity.position, center) >= far then
      if entity.type == "train-stop" then
        table.insert(list, entity)
      else
        if on_deep_deposit(s, entity) then table.insert(list, entity) end
      end
    end
  end
  return list
end

local function titan_names()
  local names = {}
  for _, name in pairs(TITANS) do
    if prototypes.entity[name] then table.insert(names, name) end
  end
  return names
end

--- True when titans spawn on `s` at its current evolution.
local function titans_awake(s)
  return game.forces.enemy.get_evolution_factor(s) >= aggression.get().titan.start
end

--- Sends a Titan raid at an isolated outpost now. `forced`: even before
--- titans spawn (tools/selftest). Returns the units sent and the target.
function defense.raid(forced)
  local s = surface()
  if not enemies_active(s) then return {} end
  if not (forced or titans_awake(s)) then return {} end
  local titans = titan_names()
  if #titans == 0 then return {} end
  local candidates = outposts(s)
  -- Only outposts a nest can reach.
  local choices = {}
  for _, outpost in pairs(candidates) do
    local nest = nearest_nest(s, outpost.position, RAID.nest_radius)
    if nest then table.insert(choices, {outpost, nest}) end
  end
  if #choices == 0 then return {} end
  local choice = choices[rng()(1, #choices)]
  local outpost, nest = choice[1], choice[2]
  local evolution = game.forces.enemy.get_evolution_factor(s)
  local start = aggression.get().titan.start
  local count = math.floor(strength() * RAID.titans * (1 + math.max(0, evolution - start) * 10) + 0.5)
  count = math.max(1, math.min(RAID.max_titans, count))
  local names = {}
  for i = 1, count do table.insert(names, titans[(i - 1) % #titans + 1]) end
  local no_titans = {}
  for _, name in pairs(titans) do no_titans[name] = true end
  for _ = 1, math.max(1, math.floor(strength() * RAID.escort + 0.5)) do
    local name = pick_unit(nest, math.max(evolution, 0.6), no_titans)
    if name then table.insert(names, name) end
  end
  local units = send(s, names, nest.position, outpost.position, 20)
  root().last = {kind = "raid", units = #units, target = outpost.position, outpost = outpost.name}
  return units, outpost
end

---------------------------------------------------------------- schedule

local function schedule(kind, first)
  local r = root()
  local wait = first and (kind == "wave" and WAVE.first_minutes or RAID.first_minutes) * MINUTE or interval(kind)
  -- A little randomness, so attacks do not come like clockwork.
  r["next_" .. kind] = game.tick + math.floor(wait * (0.75 + 0.5 * rng()()))
end

local function check()
  local r = root()
  if not r.next_wave then schedule("wave", true) end
  if not r.next_raid then schedule("raid", true) end
  if game.tick >= r.next_wave then
    schedule("wave")
    if setting("waves") then defense.wave() end
  end
  if game.tick >= r.next_raid then
    schedule("raid")
    if setting("titan-raids") then defense.raid() end
  end
end

function defense.on_init()
  root()
end

function defense.on_configuration_changed()
  root()
end

defense.on_nth_tick = {[600] = check}

--- For tools/selftest: what the last wave or raid was.
function defense.last()
  return root().last
end

return defense
