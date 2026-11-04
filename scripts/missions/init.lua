-- Mission cycle: waiting -> announced -> active -> waiting. A mission waits
-- for every connected player to vote Ready (the timer starts) or Ignore (it
-- goes away). Missing a mission costs nothing.

local state = require("scripts.missions.state")
local generator = require("scripts.missions.generator")
local types = require("scripts.missions.types")
local rewards = require("scripts.missions.rewards")
local gui = require("scripts.missions.gui")

local missions = {}

local RETRY = 5 * state.MINUTE -- when the base makes nothing worth asking for yet

local function play(paths)
  for _, path in pairs(paths) do
    if helpers.is_valid_sound_path(path) then
      for _, player in pairs(state.force().connected_players) do player.play_sound{path = path} end
      return
    end
  end
end

local function goal_text(mission)
  return types.get(mission).goal(mission)
end

--- A mission for one of the planets where players stand, taking turns when
--- they are apart; the next planet is tried when one has nothing to offer.
local function pick()
  local root = state.root()
  for _, name in pairs(state.surface_order()) do
    root.surface = name
    local mission = types.pick()
    if mission then return mission end
  end
  root.surface = nil
end

--- Announces `mission` (built for root.surface) or a new one.
local function announce(mission)
  local root = state.root()
  mission = mission or pick()
  if not mission then
    root.next_tick = game.tick + RETRY
    return
  end
  mission.surface = state.surface().name
  state.mark_turn(mission.surface)
  root.phase = "announced"
  root.mission = mission
  root.votes = {}
  state.force().print({"duo-stars-mission.announced", goal_text(mission), state.place()})
  play({"utility/new_objective", "utility/console_message"})
  gui.refresh_all()
end

local function start()
  local root = state.root()
  local mission = root.mission
  types.get(mission).start(mission)
  mission.end_tick = game.tick + mission.duration
  root.phase = "active"
  root.progress = 0
  root.votes = {}
  state.force().print({"duo-stars-mission.started", goal_text(mission), state.place()})
  gui.refresh_all()
end

--- Ends the mission (`won` only matters for a running one) and schedules the next.
local function finish(message, sounds, won)
  local root = state.root()
  local mission = root.mission
  if root.phase == "active" and mission then types.get(mission).finish(mission, won) end
  state.force().print(message)
  play(sounds)
  if won then rewards.apply(mission.reward, state.force()) end
  state.schedule_next()
  state.root().progress = nil
  gui.refresh_all()
end

local function succeed()
  local mission = state.root().mission
  finish({"duo-stars-mission.success", rewards.title(mission.reward)},
    {"utility/research_completed", "utility/new_objective"}, true)
end

--- Starts or drops the mission once every connected player agrees.
local function count_votes()
  local root = state.root()
  if root.phase ~= "announced" then return end
  local voters = state.voters()
  if #voters == 0 then return end
  local first = root.votes[voters[1].index]
  if not first then return end
  for _, player in pairs(voters) do
    if root.votes[player.index] ~= first then return end
  end
  if first == "ready" then
    start()
  else
    finish({"duo-stars-mission.ignored"}, {})
  end
end

local function vote(player, choice)
  local root = state.root()
  if root.phase ~= "announced" or player.force ~= state.force() then return end
  root.votes[player.index] = root.votes[player.index] ~= choice and choice or nil
  count_votes()
  if root.phase == "announced" then
    for _, other in pairs(game.connected_players) do
      if other.gui.screen["duo_stars_mission_window"] then gui.open(other) end
    end
  end
end

local function tick()
  local root = state.root()
  -- Bonuses already won run to their end, even with missions disabled.
  if rewards.update() then gui.refresh_all() else gui.update_bonuses() end
  if not state.enabled() then return end
  if root.phase == "waiting" then
    if game.tick >= (root.next_tick or 0) then announce() end
  elseif root.phase == "active" then
    local mission = root.mission
    local handler = types.get(mission)
    if handler.update then handler.update(mission) end
    root.progress = handler.progress(mission)
    mission.progress = root.progress
    if handler.lost and handler.lost(mission) then
      finish({"duo-stars-mission.failed-" .. mission.type}, {"utility/cannot_build"})
    elseif root.progress >= mission.target or (handler.hold and game.tick >= mission.end_tick) then
      succeed()
    elseif game.tick >= mission.end_tick then
      finish({"duo-stars-mission.failed"}, {"utility/cannot_build"})
    else
      gui.update_all()
    end
  end
end

local function fast_tick()
  local root = state.root()
  if root.phase ~= "active" then return end
  local handler = types.get(root.mission)
  if handler.fast_update then handler.fast_update(root.mission) end
end

local function setting_changed()
  local root = state.root()
  if state.enabled() then
    if root.phase == "waiting" and (root.next_tick or 0) < game.tick then root.next_tick = game.tick + state.wait_ticks() end
  elseif root.phase ~= "waiting" then
    finish({"duo-stars-mission.cancelled"}, {})
  end
  gui.refresh_all()
end

function missions.on_init()
  state.root()
  state.schedule_first()
end

function missions.on_configuration_changed()
  local root = state.root()
  -- Saves from before missions followed the players: their mission is on Nauvis.
  if root.mission and not root.mission.surface then root.mission.surface = "nauvis" end
  if root.mission and not root.surface then root.surface = root.mission.surface end
  for _, bonus in pairs(root.bonuses or {}) do
    if bonus.kind == "power" and not bonus.surface then bonus.surface = "nauvis" end
  end
  if not root.next_tick and root.phase == "waiting" then state.schedule_first() end
  gui.refresh_all()
end

missions.on_nth_tick = {
  [60] = tick,
  [15] = gui.animate,
  [10] = fast_tick,
}

local died_filters = {{filter = "name", name = "duo-stars-binary-turret"}}
for _, kind in pairs(types.TURRET_TYPES) do table.insert(died_filters, {filter = "type", type = kind}) end
missions.event_filters = {[defines.events.on_entity_died] = died_filters}

missions.events = {
  [defines.events.on_entity_died] = function(event)
    local entity = event.entity
    if entity.name == "duo-stars-binary-turret" then rewards.binary_destroyed() end
    -- A defense mission is lost as soon as one of our turrets falls on its planet.
    local root = state.root()
    if root.phase == "active" and root.mission.type == "defense" and entity.force == state.force()
      and entity.surface == state.surface() then
      root.mission.turret_lost = true
    end
  end,

  [defines.events.on_research_finished] = function(event)
    local unlocked = state.root().unlocked
    for _, effect in pairs(event.research.prototype.effects) do
      if effect.type == "unlock-recipe" then unlocked[effect.recipe] = game.tick end
    end
  end,

  [defines.events.on_gui_click] = function(event)
    local element = event.element
    if not (element and element.valid) then return end
    local player = game.get_player(event.player_index)
    local action = element.tags.duo_stars_mission
    if element.name == gui.BUTTON or action == "open" then
      gui.toggle(player)
    elseif action == "close" then
      gui.close(player)
    elseif action == "collapse" then
      gui.toggle_collapsed(player)
    elseif action == "ready" or action == "ignore" then
      vote(player, action)
    end
  end,

  [defines.events.on_player_joined_game] = function(event)
    gui.refresh(game.get_player(event.player_index))
    count_votes()
  end,

  [defines.events.on_player_left_game] = function()
    count_votes()
  end,

  [defines.events.on_runtime_mod_setting_changed] = function(event)
    if string.find(event.setting, "^duo%-stars%-missions") then setting_changed() end
  end,
}

--- For tools/selftest: forces a mission now and returns it. `kind`: of that
--- type, ignoring availability (on Nauvis unless `surface` names another);
--- without it, a random type on `surface`, or wherever players would get one.
function missions.force_announce(kind, surface)
  local root = state.root()
  if root.phase ~= "waiting" then return nil end
  local mission
  if surface then root.surface = surface end
  if kind then
    mission = types.make(kind)
    if not mission then
      root.surface = nil
      return nil
    end
  elseif surface then
    mission = types.pick()
    if not mission then
      root.surface = nil
      return nil
    end
  end
  root.next_tick = game.tick
  announce(mission)
  return root.phase == "announced" and root.mission or nil
end

--- For tools/selftest: the running mission's progress, recounted now.
function missions.progress()
  local root = state.root()
  if root.phase ~= "active" then return nil end
  return types.get(root.mission).progress(root.mission)
end

--- For tools/selftest: runs the running mission's update now, as if its wait was over.
function missions.force_update()
  local mission = state.root().mission
  if state.root().phase ~= "active" or not types.get(mission).update then return nil end
  mission.wake_tick = game.tick
  types.get(mission).update(mission)
  return mission
end

--- For tools/selftest: abandons the running mission.
function missions.force_fail()
  if state.root().phase ~= "waiting" then finish({"duo-stars-mission.failed"}, {}) end
  return state.root().phase
end

--- For tools/selftest: grants a reward directly.
function missions.force_reward(reward)
  rewards.apply(reward, state.force())
  gui.refresh_all()
  return #rewards.active()
end

--- For tools/selftest: ends every running bonus now.
function missions.force_end_bonuses()
  for _, bonus in pairs(rewards.active()) do bonus.ends = game.tick end
  rewards.update()
  gui.refresh_all()
  return #rewards.active()
end

--- For tools/selftest: Binary turrets given and not destroyed.
function missions.binaries()
  return rewards.binaries()
end

--- For tools/selftest: the missions the base could get now (on the surface
--- named `surface` if given, else Nauvis).
function missions.options(minutes, surface)
  local root = state.root()
  local saved = root.surface
  if root.phase == "waiting" then root.surface = surface end
  local options = generator.options(minutes)
  root.surface = saved
  return options
end

--- For tools/selftest: the planets to try for the next mission, with players
--- standing on the surfaces named in `present`; `mark` records the first one's turn.
function missions.surface_order(present, mark)
  local order = state.surface_order(present)
  if mark then state.mark_turn(order[1]) end
  return order
end

--- For tools/selftest: the reward kinds a mission on the surface named `surface` could get.
function missions.reward_kinds(surface)
  local root = state.root()
  local saved = root.surface
  if root.phase == "waiting" then root.surface = surface end
  local kinds = {}
  for _, reward in pairs(rewards.options(state.MINUTE * 20)) do table.insert(kinds, reward.kind) end
  root.surface = saved
  return kinds
end

--- For tools/selftest: starts the announced mission without votes.
function missions.force_start()
  if state.root().phase == "announced" then start() end
  return state.root().phase
end

--- For tools/selftest: completes the running mission and grants its reward.
function missions.force_succeed()
  if state.root().phase == "active" then succeed() end
  return state.root().phase
end

function missions.phase()
  return state.root().phase
end

function missions.current()
  return state.root().mission
end

return missions
