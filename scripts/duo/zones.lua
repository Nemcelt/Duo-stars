-- Role zones and the Forge (docs/DUO.md, section 1): buildings within reach
-- of a player get a speed bonus from an invisible beacon placed on them
-- (prototypes/duo.lua), whoever built them.
--   valkyrie: Foreman (stage 2) assemblers and furnaces, Researcher (stage 3) labs
--   pilot: Site manager (stage 1) mining drills
-- A building gets the zone bonus once, even under two zones. While the aura is
-- on, each zone also applies around the partner. The reach grows with the Lien,
-- up to the whole planet.
--
-- Performance: zones are recomputed every 2 seconds and only the buildings
-- that enter or leave a zone get a beacon added or removed. A whole-planet
-- zone uses a list of the planet's buildings, scanned every 10 seconds and
-- completed by the build events in between.

local state = require("scripts.duo.state")
local roles = require("scripts.duo.roles")

local zones = {}

local ZONE_BEACON, ZONE_MODULE = "duo-stars-zone-beacon", "duo-stars-zone-module"
local FORGE_BEACON, FORGE_MODULE = "duo-stars-forge-beacon", "duo-stars-forge-module"
local PLANET_RESCAN = 600

-- Bonus kind of each building type.
local KIND = {["assembling-machine"] = "machines", furnace = "machines", lab = "labs", ["mining-drill"] = "drills"}
local TYPES = {"assembling-machine", "furnace", "lab", "mining-drill"}
local FORGE_TYPES = {"assembling-machine", "furnace"}

local function root()
  local r = state.root()
  r.zone = r.zone or {}            -- unit number -> {entity, beacon}
  r.forge = r.forge or {}          -- unit number -> {entity, beacon, ends}
  r.planet = r.planet or {}        -- "surface:force" -> {tick, entities = {unit -> entity}}
  return r
end

-- Buildings that take a speed bonus from beacons, by prototype name.
local takes_speed = {}
local function receives(entity)
  local name = entity.name
  local known = takes_speed[name]
  if known == nil then
    local prototype = entity.prototype
    local effects = prototype.allowed_effects
    local receiver = prototype.effect_receiver
    known = effects ~= nil and effects.speed == true
      and not (receiver and receiver.uses_beacon_effects == false)
    takes_speed[name] = known
  end
  return known
end

--- Kinds of buildings an actor's zone boosts: {machines = true, ...}.
function zones.kinds(actor)
  local kinds = {}
  if not actor.role then return kinds end
  local stage = roles.actor_stage(actor)
  if roles.has(actor, "valkyrie-machines", stage) then kinds.machines = true end
  if roles.has(actor, "valkyrie-labs", stage) then kinds.labs = true end
  if roles.has(actor, "pilot-drills", stage) then kinds.drills = true end
  return kinds
end

---------------------------------------------------------------- beacons

local function place_beacon(entity, beacon_name, module)
  local beacon = entity.surface.create_entity{name = beacon_name, position = entity.position, force = entity.force,
    create_build_effect_smoke = false}
  if not beacon then return nil end
  beacon.destructible = false
  local modules = beacon.get_module_inventory()
  if modules then modules.insert{name = module} end
  return beacon
end

local function remove(entry)
  if entry.beacon and entry.beacon.valid then entry.beacon.destroy() end
end

---------------------------------------------------------------- whole planet

local function planet_key(surface, force)
  return surface.index .. ":" .. force.index
end

local function planet_list(surface, force)
  local r = root()
  local key = planet_key(surface, force)
  local cache = r.planet[key]
  if not cache or game.tick - cache.tick >= PLANET_RESCAN then
    local entities = {}
    for _, entity in pairs(surface.find_entities_filtered{type = TYPES, force = force}) do
      if entity.unit_number then entities[entity.unit_number] = entity end
    end
    cache = {tick = game.tick, entities = entities}
    r.planet[key] = cache
  end
  return cache.entities
end

--- A building just built joins the planet lists that exist.
local function on_built(event)
  local entity = event.entity or event.destination
  if not (entity and entity.valid and KIND[entity.type] and entity.unit_number) then return end
  local cache = root().planet[planet_key(entity.surface, entity.force)]
  if cache then cache.entities[entity.unit_number] = entity end
end

---------------------------------------------------------------- update

local function add_matches(desired, list, kinds)
  for _, entity in pairs(list) do
    if entity.valid and kinds[KIND[entity.type]] and entity.unit_number and receives(entity) then
      desired[entity.unit_number] = entity
    end
  end
end

--- Recomputes every zone from the actors and moves the beacons at the edges.
--- Returns the number of buildings in a zone.
function zones.update(actors)
  local r = root()
  local desired = {}
  for _, actor in pairs(actors) do
    local kinds = zones.kinds(actor)
    if next(kinds) then
      local centers = {actor.character}
      if state.player(actor.key).aura_on then
        local partner = actor.partner_key and state.actor(actor.partner_key)
        if partner then table.insert(centers, partner.character) end
      end
      local radius = state.link(actor.force).zone
      for _, center in pairs(centers) do
        if center.valid then
          if radius == math.huge then
            add_matches(desired, planet_list(center.surface, actor.force), kinds)
          else
            add_matches(desired, center.surface.find_entities_filtered{position = center.position, radius = radius,
              type = TYPES, force = actor.force}, kinds)
          end
        end
      end
    end
  end

  local count = 0
  for unit, entry in pairs(r.zone) do
    if not desired[unit] or not entry.entity.valid then
      remove(entry)
      r.zone[unit] = nil
    end
  end
  for unit, entity in pairs(desired) do
    count = count + 1
    local entry = r.zone[unit]
    if not (entry and entry.beacon and entry.beacon.valid) then
      r.zone[unit] = {entity = entity, beacon = place_beacon(entity, ZONE_BEACON, ZONE_MODULE)}
    end
  end
  return count
end

--- True if the building has the zone bonus now.
function zones.boosted(entity)
  if not (entity.valid and entity.unit_number) then return false end
  local entry = root().zone[entity.unit_number]
  return entry ~= nil and entry.beacon ~= nil and entry.beacon.valid
end

---------------------------------------------------------------- Forge

--- Forge: assemblers and furnaces within `radius` of `character` get the
--- Forge speed for `seconds`. Returns the number of buildings.
function zones.forge(character, radius, seconds)
  local r = root()
  local ends = game.tick + math.floor(seconds * 60)
  local count = 0
  for _, entity in pairs(character.surface.find_entities_filtered{position = character.position, radius = radius,
      type = FORGE_TYPES, force = character.force}) do
    if entity.unit_number and receives(entity) then
      local entry = r.forge[entity.unit_number]
      if entry and entry.beacon and entry.beacon.valid then
        entry.ends = math.max(entry.ends, ends)
      else
        r.forge[entity.unit_number] = {entity = entity, beacon = place_beacon(entity, FORGE_BEACON, FORGE_MODULE), ends = ends}
      end
      count = count + 1
    end
  end
  return count
end

local function expire_forge()
  local r = root()
  for unit, entry in pairs(r.forge) do
    if game.tick >= entry.ends or not entry.entity.valid then
      remove(entry)
      r.forge[unit] = nil
    end
  end
end

---------------------------------------------------------------- events

-- A mined building takes its beacons along at once (destroyed ones are
-- cleaned by the next update).
local function on_removed(event)
  local entity = event.entity
  if not (entity and entity.valid and KIND[entity.type] and entity.unit_number) then return end
  local r = root()
  for _, list in pairs({r.zone, r.forge}) do
    local entry = list[entity.unit_number]
    if entry then
      remove(entry)
      list[entity.unit_number] = nil
    end
  end
end

zones.on_nth_tick = {
  [60] = function() expire_forge() end,
}

zones.events = {
  [defines.events.on_built_entity] = on_built,
  [defines.events.on_robot_built_entity] = on_built,
  [defines.events.on_space_platform_built_entity] = on_built,
  [defines.events.script_raised_built] = on_built,
  [defines.events.script_raised_revive] = on_built,
  [defines.events.on_entity_cloned] = on_built,
  [defines.events.on_player_mined_entity] = on_removed,
  [defines.events.on_robot_mined_entity] = on_removed,
  [defines.events.on_space_platform_mined_entity] = on_removed,
  [defines.events.script_raised_destroy] = on_removed,
}

return zones
