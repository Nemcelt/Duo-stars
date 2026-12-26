-- The abilities (docs/DUO.md, sections 1, 2 and 5):
--   forge    valkyrie: assemblers and furnaces within 8 tiles +100 % speed for 30 s
--   atelier  pilot (Express workshop): hand crafting x10 for 30 s
--   beacon   both: place a beacon anywhere, then come back to it (same planet)
--   sprint   both: run x3 for 10 s, with a light trail
-- Keys: F1 (role ability), F2 (beacon: return; Shift+F2: place),
-- F3 (sprint). The Duo lighthouse halves the cooldowns.
--
--   powers.list(player), powers.cast(player, id, opts) for the HUD.

local state = require("scripts.duo.state")
local roles = require("scripts.duo.roles")
local zones = require("scripts.duo.zones")
local bonuses = require("scripts.duo.bonuses")
local abilities = require("scripts.duo.abilities")

local powers = {}

local POWERS = state.DUO.powers

local INPUT = {
  forge = "duo-stars-power-role",
  atelier = "duo-stars-power-role",
  beacon = "duo-stars-power-beacon",
  sprint = "duo-stars-power-sprint",
}
local SPRITE = {
  forge = "item/assembling-machine-2",
  atelier = "item/iron-gear-wheel",
  beacon = "item/small-lamp",
  sprint = "item/exoskeleton-equipment",
}
local ROLE_POWER = {valkyrie = "forge", pilot = "atelier"}

local function record_of(key)
  local record = state.player(key)
  record.ready = record.ready or {}
  return record
end

local function ready_in(record, id)
  return math.max(0, (record.ready[id] or 0) - game.tick)
end

local function start_cooldown(record, force, id)
  record.ready[id] = game.tick + state.cooldown(force, id)
end

local function tell(actor, text)
  if actor.player and actor.player.valid then
    actor.player.create_local_flying_text{text = text, create_at_cursor = true}
  end
end

---------------------------------------------------------------- casts

local CAST = {}

-- The frame of the Forge effect where its ring has settled, at full light.
local FORGE_RING_FRAME = 14

function CAST.forge(actor)
  local spec = POWERS.forge
  local count = zones.forge(actor.character, spec.radius, spec.duration)
  if count == 0 then return false, {"duo-stars.power-forge-none", tostring(spec.radius)} end
  state.player(actor.key).forge_until = game.tick + spec.duration * 60
  -- The machines are chosen once, here: the ring stays on this spot, as long as their bonus.
  local character = actor.character
  local spot = {surface = character.surface, position = character.position}
  abilities.play(spot, "valkyrie-forge")
  abilities.hold(spot, "valkyrie-forge", FORGE_RING_FRAME, spec.duration)
  return true
end

function CAST.atelier(actor)
  local spec = POWERS.atelier
  state.player(actor.key).atelier_until = game.tick + spec.duration * 60
  bonuses.apply_actor(actor)
  abilities.play(actor.character, "pilot-atelier", {seconds = spec.duration})
  return true
end

local function clear_beacon(record)
  local beacon = record.beacon
  if beacon then
    abilities.stop(beacon.objects)
    if beacon.mark and beacon.mark.valid then beacon.mark.destroy() end
  end
  record.beacon = nil
end

local function place_beacon(actor)
  local record = state.player(actor.key)
  clear_beacon(record)
  local character = actor.character
  local surface, position = character.surface, {x = character.position.x, y = character.position.y}
  local objects = abilities.play({surface = surface, position = position}, "duo-beacon")
  if not objects then
    -- No beacon art yet: a plain ring that only its owner sees.
    objects = {rendering.draw_circle{color = {0.95, 0.75, 0.3, 0.8}, radius = 0.6, width = 3, target = position,
      surface = surface, players = actor.player and {actor.player} or nil, draw_on_ground = true}}
  end
  -- on the big map only: a small beacon mark (world-sized, so it stays
  -- discreet when zoomed out; the partner sees it too)
  local mark = rendering.draw_sprite{sprite = "duo-stars-hud-power-beacon", target = position, surface = surface,
    forces = {character.force}, render_mode = "chart", x_scale = 1, y_scale = 1}
  record.beacon = {surface = surface.index, position = position, objects = objects, mark = mark}
  tell(actor, {"duo-stars.power-beacon-placed"})
  return true
end

local function return_to_beacon(actor)
  local record = state.player(actor.key)
  local beacon = record.beacon
  if not beacon then return false, {"duo-stars.power-beacon-none"} end
  local character = actor.character
  local surface = game.get_surface(beacon.surface)
  if not surface or surface ~= character.surface then return false, {"duo-stars.power-beacon-elsewhere"} end
  if actor.player and actor.player.driving then actor.player.driving = false end
  if character.vehicle then character.driving = false end
  local position = surface.find_non_colliding_position(character.name, beacon.position, 10, 0.5) or beacon.position
  if not character.teleport(position) then return false, {"duo-stars.power-beacon-blocked"} end
  if actor.player and actor.player.controller_type == defines.controllers.remote then actor.player.exit_remote_view() end
  abilities.play(character, "duo-recall")
  return true
end

function CAST.beacon(actor, opts)
  if opts and opts.place then return place_beacon(actor) end
  return return_to_beacon(actor)
end

--- Sprint: opts.seconds shortens it (selftest).
function CAST.sprint(actor, opts)
  local character = actor.character
  if character.vehicle then return false, {"duo-stars.power-sprint-driving"} end
  local ends = game.tick + (opts and opts.seconds or POWERS.sprint.duration) * 60
  state.player(actor.key).sprint_until = ends
  local root = state.root()
  root.sprints = root.sprints or {}
  root.sprints[actor.key] = ends
  bonuses.apply_actor(actor)
  -- the burst stays where the run starts
  abilities.play({surface = character.surface, position = character.position}, "pilot-boost")
  return true
end

-- The light trail: lines behind the runner, at the feet and higher up. Each
-- step is drawn once per lifetime, so the trail thins out towards its end.
local TRAIL = {
  {height = 0, width = 4, alpha = 0.16},
  {height = 0.3, width = 2, alpha = 0.1},
  {height = 0.75, width = 2, alpha = 0.07},
  {height = 1.2, width = 1, alpha = 0.07},
}
local TRAIL_LIFE = {2, 4, 6, 8, 10, 12, 14, 16}

local function draw_trail(surface, from, to)
  for _, line in ipairs(TRAIL) do
    local a = line.alpha
    for _, life in ipairs(TRAIL_LIFE) do
      rendering.draw_line{color = {0.47 * a, 0.84 * a, a, a}, width = line.width, surface = surface,
        from = {from.x, from.y - line.height}, to = {to.x, to.y - line.height}, time_to_live = life, draw_on_ground = true}
    end
  end
end

--- Every 2 ticks: the trails of the running sprints, and their end on time.
local function update_sprints()
  local root = state.root()
  if not root.sprints or next(root.sprints) == nil then return end
  root.sprint_steps = root.sprint_steps or {}
  for key, ends in pairs(root.sprints) do
    local actor = state.actor(key)
    if game.tick >= ends then
      root.sprints[key], root.sprint_steps[key] = nil, nil
      if actor then bonuses.apply_actor(actor) end
    elseif actor and not actor.character.vehicle then
      local position, surface = actor.character.position, actor.character.surface
      local last = root.sprint_steps[key]
      if last and last.surface == surface.index then
        local dx, dy = position.x - last.x, position.y - last.y
        local moved = dx * dx + dy * dy
        -- standing still draws nothing, a teleport neither
        if moved > 0.01 and moved < 25 then draw_trail(surface, last, position) end
      end
      root.sprint_steps[key] = {x = position.x, y = position.y, surface = surface.index}
    else
      root.sprint_steps[key] = nil
    end
  end
end

---------------------------------------------------------------- the list

local function unlocked(id, role)
  if id == "forge" or id == "atelier" then return ROLE_POWER[role] == id end
  return true
end

--- The ids of a player's abilities, in order.
local function ids_of(role)
  local list = {}
  if ROLE_POWER[role] then table.insert(list, ROLE_POWER[role]) end
  table.insert(list, "beacon")
  table.insert(list, "sprint")
  return list
end

--- The player's abilities: {id, input, unlocked, ready_in, cooldown, active_for, sprite}.
function powers.list(player)
  local role = roles.get(player)
  local record = record_of(player.index)
  local list = {}
  for _, id in ipairs(ids_of(role)) do
    local active_for = 0
    if id == "forge" then active_for = math.max(0, (record.forge_until or 0) - game.tick) end
    if id == "atelier" then active_for = math.max(0, (record.atelier_until or 0) - game.tick) end
    if id == "sprint" then active_for = math.max(0, (record.sprint_until or 0) - game.tick) end
    table.insert(list, {
      id = id,
      input = INPUT[id],
      unlocked = unlocked(id, role),
      ready_in = ready_in(record, id),
      cooldown = state.cooldown(player.force, id),
      active_for = active_for,
      sprite = SPRITE[id],
      placed = id == "beacon" and record.beacon ~= nil or nil,
    })
  end
  return list
end

--- Casts an ability for an actor. Returns ok, and a reason (LocalisedString) when not.
function powers.cast_actor(actor, id, opts)
  local cast = CAST[id]
  if not cast then return false end
  local record = record_of(actor.key)
  if not unlocked(id, actor.role) then return false, {"duo-stars.power-locked"} end
  local placing = id == "beacon" and opts and opts.place
  if not placing then
    local wait = ready_in(record, id)
    if wait > 0 then return false, {"duo-stars.power-cooldown", {"duo-stars-power." .. id}, tostring(math.ceil(wait / 60))} end
  end
  local ok, reason = cast(actor, opts)
  if ok and not placing then start_cooldown(record, actor.force, id) end
  return ok, reason
end

function powers.cast(player, id, opts)
  local actor = state.actor_of_player(player)
  if not actor then
    player.create_local_flying_text{text = {"duo-stars.power-no-character"}, create_at_cursor = true}
    return false
  end
  local ok, reason = powers.cast_actor(actor, id, opts)
  if not ok and reason then tell(actor, reason) end
  return ok
end

---------------------------------------------------------------- events

local function on_input(id, opts_of)
  return function(event)
    local player = game.get_player(event.player_index)
    if not player then return end
    local power = id or ROLE_POWER[roles.get(player) or ""]
    if not power then
      player.create_local_flying_text{text = {"duo-stars.power-no-role"}, create_at_cursor = true}
      return
    end
    powers.cast(player, power, opts_of and opts_of(event, player) or nil)
  end
end

powers.events = {
  ["duo-stars-power-role"] = on_input(nil),
  ["duo-stars-power-beacon"] = on_input("beacon"),
  ["duo-stars-power-beacon-place"] = on_input("beacon", function() return {place = true} end),
  ["duo-stars-power-sprint"] = on_input("sprint"),
  -- Player indexes are reused: forget a removed player's role, beacon and aura.
  [defines.events.on_player_removed] = function(event)
    local root = state.root()
    local record = root.players[event.player_index]
    if record then clear_beacon(record) end
    abilities.aura(event.player_index, nil, false)
    root.players[event.player_index] = nil
    if root.sprints then root.sprints[event.player_index] = nil end
  end,
}

powers.on_nth_tick = {[2] = update_sprints}

return powers
