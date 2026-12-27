-- Shared Duo state and lookups (docs/DUO.md) for the roles, aura, bonuses,
-- zones and powers modules.
--
-- Actors: the gameplay runs on "actors", one per character that plays a role:
-- every connected player with a character, plus test actors (characters the
-- selftest registers through the remote interface, with no player). An actor
-- is {key, player (nil for a test actor), character, force, role, partner_key}.
-- Records (storage.duo.players[key]) hold the role, cooldowns and shield.

local config = require("prototypes.tiers.config")
local projects = require("lib.projects")

local state = {}

state.DUO = config.duo
state.ROLES = config.duo.roles
state.MAX_LINK = #config.duo.link_research

function state.root()
  storage.duo = storage.duo or {}
  local root = storage.duo
  root.players = root.players or {}
  root.lab_bonus = root.lab_bonus or {}
  root.lab_seen = root.lab_seen or {} -- lib/force-bonuses.lua
  root.test_actors = root.test_actors or {}
  return root
end

--- Per-actor record (a player index or a test actor key).
function state.player(key)
  local root = state.root()
  root.players[key] = root.players[key] or {}
  return root.players[key]
end

function state.rng()
  local root = state.root()
  root.rng = root.rng or game.create_random_generator()
  return root.rng
end

function state.researched(force, name)
  local technology = force.technologies[name]
  return technology ~= nil and technology.researched
end

--- Lien level of a force: 0 to 3.
function state.lien(force)
  local level = 0
  for i = 1, state.MAX_LINK do
    if state.researched(force, "duo-stars-link-" .. i) then level = i else break end
  end
  return level
end

--- True once the Duo lighthouse project is finished.
function state.lighthouse(force)
  return state.researched(force, projects.bonus("duo-lighthouse"))
end

--- The aura values at the force's Lien level ({lien, radius, zone, crafting,
--- running, regen, shield, everywhere}); radius and zone are math.huge for the
--- whole planet, `everywhere` is true when the aura also works between planets.
function state.link(force)
  local lien = state.lien(force)
  local entry = config.duo.link[lien + 1]
  return {
    lien = lien,
    radius = entry.radius or math.huge,
    zone = entry.zone or math.huge,
    crafting = entry.crafting,
    running = entry.running,
    regen = entry.regen,
    shield = entry.shield,
    everywhere = state.lighthouse(force),
  }
end

--- Cooldown of an ability in ticks (the Duo lighthouse halves it).
function state.cooldown(force, power)
  local seconds = config.duo.powers[power].cooldown
  if state.lighthouse(force) then seconds = seconds / projects.LIGHTHOUSE.cooldown_divisor end
  return math.floor(seconds * 60 + 0.5)
end

--- The other player of the duo: the first other player of the same force,
--- preferring one who is connected.
function state.partner(player)
  local fallback
  for _, other in pairs(player.force.players) do
    if other.index ~= player.index then
      if other.connected then return other end
      fallback = fallback or other
    end
  end
  return fallback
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

function state.valid_character(character)
  return character ~= nil and character.valid
end

---------------------------------------------------------------- actors

local function player_actor(player)
  local character = player.character
  if not (player.connected and state.valid_character(character)) then return nil end
  local partner = state.partner(player)
  return {key = player.index, player = player, character = character, force = player.force,
    role = state.player(player.index).role, partner_key = partner and partner.index}
end

local function test_actor(key, test)
  return {key = key, character = test.character, force = test.character.force,
    role = state.player(key).role, partner_key = test.partner}
end

--- The actor of a player, nil without a character.
function state.actor_of_player(player)
  return player_actor(player)
end

--- The actor of a key (player index or test key), nil if it has no character.
function state.actor(key)
  if type(key) == "number" then
    local player = game.get_player(key)
    return player and player_actor(player)
  end
  local test = state.root().test_actors[key]
  if not (test and state.valid_character(test.character)) then return nil end
  return test_actor(key, test)
end

--- Every actor: connected players with a character, then test actors.
function state.actors()
  local list = {}
  for _, player in pairs(game.connected_players) do
    local actor = player_actor(player)
    if actor then table.insert(list, actor) end
  end
  local root = state.root()
  for key, test in pairs(root.test_actors) do
    if state.valid_character(test.character) then
      table.insert(list, test_actor(key, test))
    else
      root.test_actors[key] = nil
    end
  end
  return list
end

--- The actor that controls `character`, nil if none.
function state.actor_of_character(character)
  local player = character.player
  if player then return player_actor(player) end
  -- in remote view the character may have no player: find its owner
  for _, other in pairs(game.connected_players) do
    if other.character == character then return player_actor(other) end
  end
  for key, test in pairs(state.root().test_actors) do
    if test.character == character then return state.actor(key) end
  end
  return nil
end

--- Selftest: registers `character` as a test actor `key` (a string) with a
--- partner key (another test actor) or nil; a nil character removes it.
function state.set_test_actor(key, character, partner)
  state.root().test_actors[key] = character and {character = character, partner = partner} or nil
end

return state
