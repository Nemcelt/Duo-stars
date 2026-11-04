-- Shared duo state and lookups used by the roles, bonuses and powers modules.

local state = {}

state.ROLES = {"engineer", "logistician", "pilot"}

-- Permanent role bonuses, before mastery and synergy.
state.ROLE_BONUS = {
  engineer = {crafting = 1.0},
  logistician = {running = 0.3, inventory = 40},
  pilot = {},
}

state.RETRAINING_COOLDOWN = 10 * 60 * 60 -- 10 minutes
state.RECALL_COOLDOWN = 2 * 60 * 60      -- 2 minutes

function state.root()
  storage.duo = storage.duo or {players = {}, lab_bonus = {}}
  return storage.duo
end

--- Per-player record: role, second_role, support_role, timers, last vehicle.
function state.player(index)
  local root = state.root()
  root.players[index] = root.players[index] or {}
  return root.players[index]
end

function state.rng()
  local root = state.root()
  root.rng = root.rng or game.create_random_generator()
  return root.rng
end

--- True if the player holds `role` as main or second role.
function state.has_role(index, role)
  local record = state.player(index)
  return record.role == role or record.second_role == role
end

--- The other player of the duo: the first other player of the same force,
--- preferring one who is connected.
function state.partner(player)
  local fallback
  for _, other in pairs(game.players) do
    if other.index ~= player.index and other.force == player.force then
      if other.connected then return other end
      fallback = fallback or other
    end
  end
  return fallback
end

function state.is_solo(player)
  return state.partner(player) == nil
end

function state.researched(force, name)
  local technology = force.technologies[name]
  return technology ~= nil and technology.researched
end

--- Highest researched level of a numbered technology series ("name-1", "name-2"...).
function state.level(force, name, max)
  local level = 0
  for i = 1, max do
    if state.researched(force, name .. "-" .. i) then level = i else break end
  end
  return level
end

--- Duo research hooks (the technologies are added in a later phase; until then
--- the defaults apply).
function state.link_radius(force)
  return ({30, 60, 120, math.huge, math.huge})[state.level(force, "duo-stars-link", 5)] or 30
end

function state.link_bonus(force)
  return ({0.25, 0.35, 0.45, 0.6, 0.75})[state.level(force, "duo-stars-link", 5)] or 0.25
end

function state.link_everywhere(force)
  return state.level(force, "duo-stars-link", 5) >= 5
end

function state.mastery_multiplier(force)
  return 1 + 0.5 * state.level(force, "duo-stars-mastery", 3)
end

---------------------------------------------------------------- distance

-- Duo powers at a distance: the Link level that unlocks each one, its cost in
-- duo energy and its cooldown in seconds (see scripts/duo/distance.lua).
state.DISTANCE = {
  remote_actions = {link = 1},             -- machine actions cast on another planet
  eye = {link = 1, cost = 0, cooldown = 20},
  parcel = {link = 1, cost = 1, cooldown = 60},
  watch = {link = 2},                      -- Watch: Twin shield on the partner's base when it is attacked
}
state.DISTANCE_ORDER = {"eye", "parcel", "watch"}

function state.distance_unlocked(force, power)
  local entry = state.DISTANCE[power]
  return entry ~= nil and state.level(force, "duo-stars-link", 5) >= entry.link
end

--- Where the player's body is: in remote view, `surface` and `position` are
--- those of the view, `physical_surface` and `physical_position` stay home.
function state.physical_surface(player)
  return player.physical_surface or player.surface
end

function state.physical_position(player)
  return player.physical_position or player.position
end

--- "[gps=x,y,surface]" rich text, clickable in chat.
function state.gps(position, surface)
  return string.format("[gps=%d,%d,%s]", math.floor(position.x), math.floor(position.y), surface.name)
end

return state
