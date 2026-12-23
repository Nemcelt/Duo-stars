-- Maglev train at runtime (names and balance: lib/maglev.lua; prototypes:
-- prototypes/maglev.lua).
--
-- Charging a train: a Maglev standing beside a charging post (any of its
-- cars) has the batteries of its locomotives filled from the network. The
-- post draws that power through a hidden electric buffer standing inside it;
-- the script moves the energy every CHARGE_TICKS ticks, first into the
-- batteries in use, then into the empty ones the locomotives still carry.
-- Only the posts are visited, never the trains, so the cost does not grow with
-- the railway. Charging a loose battery is a plain recipe of the post.
--
-- People on the track: a Maglev comes too fast to be seen, so it throws them
-- aside instead of killing them. The shock stops the train, which leaves again
-- by itself in automatic mode.
--
-- storage.maglev.posts: unit number of a post -> {entity, power}

local maglev = require("lib.maglev")
local projects = require("lib.projects")

local module = {}

local CHARGE_TICKS = 15
local ARC_SOUND_TICKS = 60 -- the length of the sound
local CAPACITY = maglev.battery * 1e6
local REACH = maglev.charger.reach
-- The coil head of the post, where its arc starts (tools/models/families/trains/maglev.py).
local HEAD = {x = 0.62, y = -0.9}
local ARC = {r = 0.35, g = 0.75, b = 1, a = 0.9}

local function posts()
  storage.maglev = storage.maglev or {}
  storage.maglev.posts = storage.maglev.posts or {}
  return storage.maglev.posts
end

---------------------------------------------------------------- charging

--- Fills the batteries of one locomotive with at most `energy` joules;
--- returns what is left.
local function charge_locomotive(locomotive, energy)
  local burner = locomotive.burner
  if burner.currently_burning then
    local room = CAPACITY - burner.remaining_burning_fuel
    if room > 0 then
      local added = math.min(room, energy)
      burner.remaining_burning_fuel = burner.remaining_burning_fuel + added
      energy = energy - added
    end
  end
  local empties = burner.burnt_result_inventory
  local empty = energy > 0 and empties and not empties.is_empty() and empties[1]
  if not (empty and empty.valid_for_read and empty.name == maglev.EMPTY_BATTERY) then return energy end
  -- The battery in use is full: it becomes the spare one, and the empty one
  -- goes back in use, to be filled in turn.
  local current = burner.currently_burning
  if current then
    local spare = {name = maglev.BATTERY, quality = current.quality, count = 1}
    if burner.inventory.insert(spare) == 0 then return energy end
  end
  local quality = empty.quality
  empty.count = empty.count - 1
  burner.currently_burning = {name = maglev.BATTERY, quality = quality}
  local added = math.min(CAPACITY, energy)
  burner.remaining_burning_fuel = added
  return energy - added
end

local function charge_train(train, energy)
  local movers = train.locomotives
  for _, side in pairs({movers.front_movers, movers.back_movers}) do
    for _, locomotive in pairs(side) do
      if energy <= 0 then return 0 end
      if locomotive.name == maglev.LOCOMOTIVE then energy = charge_locomotive(locomotive, energy) end
    end
  end
  return energy
end

local function draw_arc(post, vehicle)
  local from = {x = post.position.x + HEAD.x, y = post.position.y + HEAD.y}
  local to = {x = vehicle.position.x, y = vehicle.position.y - 0.4}
  local surface = post.surface
  local steps = 5
  local last = from
  for k = 1, steps do
    local jitter = k < steps and 0.35 or 0
    local point = {x = from.x + (to.x - from.x) * k / steps + (math.random() - 0.5) * jitter,
      y = from.y + (to.y - from.y) * k / steps + (math.random() - 0.5) * jitter}
    rendering.draw_line{color = ARC, width = 2, from = last, to = point, surface = surface, time_to_live = CHARGE_TICKS,
      render_layer = "higher-object-above"}
    last = point
  end
  rendering.draw_light{sprite = "utility/light_medium", color = ARC, scale = 0.6, intensity = 0.6, target = from,
    surface = surface, time_to_live = CHARGE_TICKS}
end

local function charge_from(record)
  local post, power = record.entity, record.power
  local energy = power.energy
  if energy <= 0 then return end
  local x, y = post.position.x, post.position.y
  local seen = {}
  for _, vehicle in pairs(post.surface.find_entities_filtered{name = maglev.VEHICLES, force = post.force,
    area = {{x - REACH, y - REACH}, {x + REACH, y + REACH}}}) do
    local train = vehicle.train
    if train and not seen[train.id] and train.speed == 0 then
      seen[train.id] = true
      local left = charge_train(train, energy)
      if left < energy then
        draw_arc(post, vehicle)
        if game.tick % ARC_SOUND_TICKS < CHARGE_TICKS then
          post.surface.play_sound{path = maglev.ARC_SOUND, position = post.position}
        end
        energy = left
        if energy <= 0 then break end
      end
    end
  end
  if energy < power.energy then power.energy = energy end
end

--- One round of charging, from every post (also used by tools/selftest).
function module.charge()
  local list = posts()
  for unit, record in pairs(list) do
    if not record.entity.valid then
      if record.power.valid then record.power.destroy() end
      list[unit] = nil
    elseif record.power.valid then
      charge_from(record)
    end
  end
end

---------------------------------------------------------------- posts

local function register(post)
  local list = posts()
  local record = list[post.unit_number]
  if record and record.power.valid then return end
  local power = post.surface.create_entity{name = maglev.CHARGER_POWER, position = post.position, force = post.force}
  if not power then return end
  power.destructible = false
  power.energy = 0
  list[post.unit_number] = {entity = post, power = power}
  script.register_on_object_destroyed(post)
end

local function on_built(event)
  local entity = event.entity or event.destination
  if not (entity and entity.valid) then return end
  if entity.name == maglev.CHARGER then
    register(entity)
  elseif entity.name == maglev.CHARGER_POWER and event.name == defines.events.on_entity_cloned then
    entity.destroy() -- the cloned post makes its own
  end
end

---------------------------------------------------------------- vehicles

-- The game loses the fuel being burnt when a locomotive is mined: the battery
-- in use comes back empty.
local function on_mined(event)
  local entity = event.entity
  if not (entity and entity.valid and entity.name == maglev.LOCOMOTIVE) then return end
  local current = entity.burner.currently_burning
  if current then event.buffer.insert{name = maglev.EMPTY_BATTERY, quality = current.quality, count = 1} end
end

local function on_damaged(event)
  local victim, cause = event.entity, event.cause
  if not (victim and victim.valid and victim.type == "character") then return end
  if not (cause and cause.valid and maglev.IS_VEHICLE[cause.name]) then return end
  local angle = cause.orientation * 2 * math.pi
  local right = {x = math.cos(angle), y = math.sin(angle)}
  local at = victim.position
  local side = (at.x - cause.position.x) * right.x + (at.y - cause.position.y) * right.y >= 0 and 1 or -1
  local throw = maglev.safety.throw * side
  local spot = victim.surface.find_non_colliding_position(victim.name, {at.x + right.x * throw, at.y + right.y * throw}, 8, 0.25)
  victim.health = math.max(event.final_health, victim.max_health * maglev.safety.health_share)
  if spot then victim.teleport(spot) end
end

---------------------------------------------------------------- events

module.events = {
  [defines.events.on_player_mined_entity] = on_mined,
  [defines.events.on_robot_mined_entity] = on_mined,
  [defines.events.on_entity_damaged] = on_damaged,
  [defines.events.on_object_destroyed] = function(event)
    local record = event.useful_id and posts()[event.useful_id]
    if not record or record.entity.valid then return end
    if record.power.valid then record.power.destroy() end
    posts()[event.useful_id] = nil
  end,
}
for _, event in pairs({
  defines.events.on_built_entity, defines.events.on_robot_built_entity, defines.events.on_space_platform_built_entity,
  defines.events.script_raised_built, defines.events.script_raised_revive, defines.events.on_entity_cloned,
}) do module.events[event] = on_built end

-- Other modules filter this event: ask for the characters too (lib/events.lua).
module.event_filters = {[defines.events.on_entity_damaged] = {{filter = "type", type = "character"}}}

module.on_nth_tick = {[CHARGE_TICKS] = module.charge}

function module.on_init() posts() end

--- A save where the Rail network was finished before it gave the Maglev.
function module.on_configuration_changed()
  posts()
  for _, force in pairs(game.forces) do
    local technology = force.technologies[projects.bonus("rail-network")]
    if technology and technology.researched then
      for _, effect in pairs(technology.prototype.effects) do
        local recipe = effect.type == "unlock-recipe" and force.recipes[effect.recipe]
        if recipe then recipe.enabled = true end
      end
    end
  end
end

return module
