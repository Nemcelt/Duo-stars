-- Shared mission state, kept in storage.missions:
--   phase       "waiting", "announced" or "active"
--   next_tick   when the next mission is announced (phase "waiting")
--   mission     the announced or running mission
--   votes       player index -> "ready" or "ignore"
--   unlocked    recipe name -> tick it was unlocked (recent items are favoured)
--   surface     name of the surface the announced or running mission is for
--               (nil between missions: Nauvis)
--   turns       surface name -> number of the last mission announced there
--   turn        missions announced so far (numbers the turns)
--   gui         player index -> GUI element references and HUD preferences

local state = {}

state.MINUTE = 60 * 60

function state.root()
  storage.missions = storage.missions or {phase = "waiting", votes = {}, unlocked = {}, gui = {}}
  return storage.missions
end

function state.rng()
  local root = state.root()
  root.rng = root.rng or game.create_random_generator()
  return root.rng
end

--- Missions are for the player force, on a planet where players stand.
function state.force()
  return game.forces.player
end

--- The surface of the announced or running mission (Nauvis by default, and
--- in saves made before missions followed the players).
function state.surface()
  local name = state.root().surface
  local surface = name and game.surfaces[name]
  if surface and surface.valid then return surface end
  return game.surfaces.nauvis
end

--- A planet surface missions can be held on: not a space platform.
function state.eligible(surface)
  return surface ~= nil and surface.valid and surface.platform == nil and surface.planet ~= nil
end

--- "[planet=name] Name" (or the plain surface name), for texts and the GUI.
function state.place(surface)
  surface = surface or state.surface()
  if surface.planet then
    return {"", "[planet=" .. surface.planet.name .. "] ", surface.planet.prototype.localised_name}
  end
  return surface.localised_name or surface.name
end

--- Planets where connected players of the force physically stand.
function state.present_surfaces()
  local names, seen = {}, {}
  for _, player in pairs(state.force().connected_players) do
    local surface = player.physical_surface or player.surface
    if state.eligible(surface) and not seen[surface.name] then
      seen[surface.name] = true
      table.insert(names, surface.name)
    end
  end
  return names
end

--- Surfaces to try for the next mission, best first. With players on several
--- planets, the one that waited longest for a mission comes first, so the
--- planets take turns. With nobody on a planet: the last mission's planet,
--- else Nauvis.
function state.surface_order(present)
  local turns = state.root().turns or {}
  present = present or state.present_surfaces()
  local list = {}
  for _, name in pairs(present) do
    if state.eligible(game.surfaces[name]) then table.insert(list, name) end
  end
  if #list == 0 then
    local last, when
    for name, turn in pairs(turns) do
      if state.eligible(game.surfaces[name]) and (not when or turn > when) then last, when = name, turn end
    end
    return {last or "nauvis"}
  end
  table.sort(list, function(a, b)
    local ta, tb = turns[a] or -1, turns[b] or -1
    if ta ~= tb then return ta < tb end
    return a < b
  end)
  return list
end

--- Remembers that a mission was just announced on `name`.
function state.mark_turn(name)
  local root = state.root()
  root.turns = root.turns or {}
  root.turn = (root.turn or 0) + 1
  root.turns[name] = root.turn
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
  root.surface = nil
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
