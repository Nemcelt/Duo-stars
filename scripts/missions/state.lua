-- Shared mission state, kept in storage.missions:
--   phase       "waiting", "announced" or "active"
--   next_tick   when the next mission is announced (phase "waiting")
--   mission     the announced or running mission
--   votes       player index -> "ready" or "ignore"
--   unlocked    recipe name -> tick it was unlocked (recent items are favoured)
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

--- Missions are for the player force on Nauvis only.
function state.force()
  return game.forces.player
end

function state.surface()
  return game.surfaces.nauvis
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
  root.votes = {}
  root.next_tick = game.tick + state.wait_ticks()
end

--- Players who must vote: everyone of the force who is connected.
function state.voters()
  local list = {}
  for _, player in pairs(state.force().connected_players) do table.insert(list, player) end
  return list
end

--- Items made on Nauvis since the mission started.
function state.progress(mission)
  local made = state.force().get_item_production_statistics(state.surface()).get_input_count(mission.item)
  return math.max(0, made - (mission.start_count or made))
end

return state
