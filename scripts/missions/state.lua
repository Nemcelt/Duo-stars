-- Shared mission state, kept in storage.missions:
--   phase       "waiting", "announced" or "active"
--   next_tick   when the next mission is announced (phase "waiting")
--   mission     the announced or running mission
--   votes       player index -> "ready" or "ignore"
--   world       name of the surface of this mission, nil for Nauvis
--   answer_end  when an announced mission goes away by itself
--   choices     quality items won and not chosen yet (scripts/missions/choice.lua)
--   unlocked    recipe name -> tick it was unlocked (recent items are favoured)
--   gui         player index -> GUI element references and HUD preferences

local world_buildings = require("scripts.world-buildings")

local state = {}

state.MINUTE = 60 * 60
state.ANSWER_TICKS = state.MINUTE -- to accept or refuse an announced mission

function state.root()
  storage.missions = storage.missions or {phase = "waiting", votes = {}, unlocked = {}, gui = {}}
  return storage.missions
end

function state.rng()
  local root = state.root()
  root.rng = root.rng or game.create_random_generator()
  return root.rng
end

--- Missions are for the player force only.
function state.force()
  return game.forces.player
end

function state.nauvis()
  return game.surfaces.nauvis
end

--- The world of the mission being drawn, announced or running (Nauvis without one).
function state.surface()
  local world = state.root().world
  return world and game.surfaces[world] or state.nauvis()
end

--- Sets the world of the mission; nil for Nauvis.
function state.set_world(surface)
  state.root().world = surface and surface.name or nil
end

--- Its name, with its picture, in a text.
function state.world_name()
  local planet = state.surface().planet
  if not planet then return state.surface().name end
  return {"", "[planet=" .. planet.name .. "] ", planet.prototype.localised_name}
end

local function working_base(surface)
  return surface.count_entities_filtered{type = {"assembling-machine", "furnace"}, force = state.force(), limit = 1} > 0
end

--- The worlds a mission may take place on: those where a connected player
--- stands (not only looks at) with machines there; Nauvis needs none. Never the
--- planet of an add-on: with a starting one, no mission comes before act II.
function state.worlds()
  local list, seen = {}, {}
  for _, player in pairs(state.force().connected_players) do
    local surface = player.physical_surface
    if surface and surface.planet and not seen[surface.index] then
      seen[surface.index] = true
      if surface == state.nauvis() or not world_buildings.is_world(surface.planet) and working_base(surface) then
        table.insert(list, surface)
      end
    end
  end
  return list
end

--- The middle of the base: the spawn on Nauvis; elsewhere the cargo landing
--- pad, else the machine nearest to the centre of them all.
function state.center()
  local surface, force = state.surface(), state.force()
  local spawn = force.get_spawn_position(surface)
  if surface == state.nauvis() then return spawn end
  local pad = surface.find_entities_filtered{type = "cargo-landing-pad", force = force, limit = 1}[1]
  if pad then return pad.position end
  local machines = surface.find_entities_filtered{type = {"assembling-machine", "furnace"}, force = force}
  if #machines == 0 then return spawn end
  local x, y = 0, 0
  for _, machine in pairs(machines) do x, y = x + machine.position.x, y + machine.position.y end
  return surface.get_closest({x / #machines, y / #machines}, machines).position
end

function state.enabled()
  return settings.global["duo-stars-missions"].value
end

--- A random wait between the two settings, in ticks (swapped if inverted).
function state.wait_ticks()
  local low = settings.global["duo-stars-missions-wait-min"].value
  local high = settings.global["duo-stars-missions-wait-max"].value
  if low > high then low, high = high, low end
  return state.rng()(low, high) * state.MINUTE
end

function state.schedule_first()
  local root = state.root()
  root.next_tick = game.tick + settings.global["duo-stars-missions-first"].value * state.MINUTE
end

function state.schedule_next()
  local root = state.root()
  root.phase = "waiting"
  root.mission = nil
  root.world = nil
  root.votes = {}
  root.next_tick = game.tick + state.wait_ticks()
end

--- Players who must vote: everyone of the force who is connected.
function state.voters()
  local list = {}
  for _, player in pairs(state.force().connected_players) do table.insert(list, player) end
  return list
end

return state
