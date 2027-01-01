-- Mission cycle: waiting -> announced -> active -> waiting. Once announced, the
-- mission starts when every connected player votes Ready and goes away when they
-- all vote Ignore, or after a minute without an agreement (owner's request,
-- 2027-01-01). Missing a mission costs nothing.

local state = require("scripts.missions.state")
local generator = require("scripts.missions.generator")
local types = require("scripts.missions.types")
local rewards = require("scripts.missions.rewards")
local gui = require("scripts.missions.gui")
local catalog = require("scripts.missions.catalog")
local choice = require("scripts.missions.choice")
local choice_gui = require("scripts.missions.choice-gui")

local missions = {}

local RESULT_TICKS = 10 * 60     -- how long the banner shows how a mission ended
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

local function announce(mission)
  local root = state.root()
  mission = mission or types.pick()
  if not mission then
    state.set_world(nil)
    root.next_tick = game.tick + RETRY
    return
  end
  root.phase = "announced"
  root.mission = mission
  root.votes = {}
  root.answer_end = game.tick + state.ANSWER_TICKS
  root.result = nil
  gui.unfold_all()
  state.force().print({"duo-stars-mission.announced", goal_text(mission), state.world_name()})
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
  gui.unfold_all()
  state.force().print({"duo-stars-mission.started", goal_text(mission), types.place(mission)})
  gui.refresh_all()
end

--- Ends the mission and schedules the next. `won`: true or false for the
--- result of a running one, nil when it is dropped.
local function finish(message, sounds, won)
  local root = state.root()
  local mission = root.mission
  if root.phase == "active" and mission then types.get(mission).finish(mission, won) end
  state.force().print(message)
  play(sounds)
  if won then rewards.apply(mission.reward, state.force()) end
  root.result = won ~= nil and mission and {mission = mission, won = won, ends = game.tick + RESULT_TICKS} or nil
  state.schedule_next()
  state.root().progress = nil
  gui.refresh_all()
end

local function succeed()
  local mission = state.root().mission
  rewards.renew(mission.reward)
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
  if root.phase == "announced" then gui.refresh_banners() end
end

--- Gives the quality item once every connected player has chosen.
local function settle_choices()
  if choice.settle() then
    choice_gui.close_all()
    play({"utility/research_completed"})
    gui.refresh_all()
  end
end

local function tick()
  local root = state.root()
  -- Bonuses already won run to their end, even with missions disabled.
  if rewards.update() then gui.refresh_all() else gui.update_bonuses() end
  if root.result and game.tick >= root.result.ends then
    root.result = nil
    gui.refresh_banners()
  end
  if not state.enabled() then return end
  if root.phase == "waiting" then
    if game.tick >= (root.next_tick or 0) then
      -- Nobody on a world that has missions (on a platform, on the planet of an
      -- add-on): try again in a minute.
      if #state.worlds() > 0 then announce() else root.next_tick = game.tick + 3600 end
    end
  elseif root.phase == "announced" then
    -- a mission announced before 0.26.0 gets its minute now
    root.answer_end = root.answer_end or game.tick + state.ANSWER_TICKS
    if game.tick >= root.answer_end then finish({"duo-stars-mission.no-answer"}, {}) else gui.update_all() end
  elseif root.phase == "active" then
    local mission = root.mission
    local handler = types.get(mission)
    if handler.update then handler.update(mission) end
    root.progress = handler.progress(mission)
    mission.progress = root.progress
    if handler.lost and handler.lost(mission) then
      finish({"duo-stars-mission.failed-" .. mission.type}, {"utility/cannot_build"}, false)
    elseif root.progress >= mission.target then
      succeed()
    elseif game.tick >= mission.end_tick then
      finish({"duo-stars-mission.failed"}, {"utility/cannot_build"}, false)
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
  if not root.next_tick and root.phase == "waiting" then state.schedule_first() end
  -- A mission of a type that is gone (Build, Research, Defense until 0.25.0)
  -- is dropped, and another one comes at once.
  if root.mission and not types[root.mission.type] then
    state.schedule_next()
    root.next_tick, root.progress = game.tick + state.MINUTE, nil
    state.force().print({"duo-stars-mission.retired"})
  end
  rewards.restore(state.force(), true)
  gui.clean_old()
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
    -- Our turrets that fall on its world count against a mission of waves.
    local root = state.root()
    if root.phase == "active" and root.mission.type == "waves" and entity.force == state.force()
      and entity.surface == state.surface() then
      local mission = root.mission
      mission.turrets_lost = mission.turrets_lost + 1
      state.force().print({"duo-stars-mission.turret-lost", mission.turrets_lost, types.LOST_TURRETS})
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
    if action == "collapse" then
      gui.toggle_collapsed(player)
    elseif action == "locate" then
      gui.locate(player)
    elseif action == "ready" or action == "ignore" then
      vote(player, action)
    elseif action == "choose" then
      choice_gui.toggle(player)
    elseif choice_gui.click(player, element) then
      settle_choices()
    end
  end,

  [defines.events.on_gui_closed] = function(event)
    if event.element and event.element.valid and event.element.name == choice_gui.NAME then event.element.destroy() end
  end,

  [defines.events.on_player_joined_game] = function(event)
    gui.refresh(game.get_player(event.player_index))
    count_votes()
    choice_gui.refresh_votes()
    if state.root().phase == "announced" then gui.refresh_banners() end
  end,

  [defines.events.on_player_left_game] = function()
    count_votes()
    settle_choices()
    choice_gui.refresh_votes()
    if state.root().phase == "announced" then gui.refresh_banners() end
  end,

  [defines.events.on_player_display_resolution_changed] = function(event) gui.refresh(game.get_player(event.player_index)) end,
  [defines.events.on_player_display_scale_changed] = function(event) gui.refresh(game.get_player(event.player_index)) end,

  -- Both wipe what the missions gave for good.
  [defines.events.on_technology_effects_reset] = function(event)
    if event.force == state.force() then rewards.restore(event.force) end
  end,
  [defines.events.on_force_reset] = function(event)
    if event.force == state.force() then rewards.restore(event.force) end
  end,

  [defines.events.on_runtime_mod_setting_changed] = function(event)
    if string.find(event.setting, "^duo%-stars%-missions") then setting_changed() end
  end,
}

--- For tools/selftest: forces a mission now (of `kind`, for `reward`, on the
--- surface named `world`, if given) and returns it.
function missions.force_announce(kind, reward, world)
  local root = state.root()
  if root.phase ~= "waiting" then return nil end
  local mission
  state.set_world(world and game.surfaces[world])
  if kind then
    mission = types.make(kind, reward)
    if not mission then state.set_world(nil) return nil end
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

--- For tools/selftest: what the quality item can be.
function missions.choices()
  return choice.items()
end

--- For tools/selftest: the families the epic machine is drawn from, and the item of one.
function missions.machines(family)
  return family and catalog.item_of(family) or catalog.machines()
end

--- For tools/selftest: chooses for a player index, connected or not.
function missions.choose(index, item, quality)
  return choice.choose(index, item, quality)
end

--- For tools/selftest: gives the quality item now; returns {item, quality, count}.
function missions.force_choice()
  return choice.give()
end

--- For tools/selftest: lets the minute to answer run out.
function missions.force_no_answer()
  local root = state.root()
  if root.phase == "announced" then root.answer_end = game.tick end
  tick()
  return root.phase
end

--- For tests on screen: opens the choice of the quality item, and clicks in it.
function missions.show_choice(player_index, item, quality)
  choice_gui.show(game.get_player(player_index), item, quality)
end

--- For tools/selftest: Binary turrets given and not destroyed.
function missions.binaries()
  return rewards.binaries()
end

--- For tools/selftest: the production missions the base could get now, on the surface named `world`.
function missions.options(minutes, level, world)
  state.set_world(world and game.surfaces[world])
  local options = generator.options(minutes, level)
  state.set_world(nil)
  return options
end

--- For tools/selftest: true when no mission may ask for this item.
function missions.excluded_item(name)
  return generator.excluded_item(name)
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

--- For tests on screen: folds or unfolds the banner of a player (index).
function missions.force_fold(player_index)
  gui.toggle_collapsed(game.get_player(player_index))
end

function missions.phase()
  return state.root().phase
end

function missions.current()
  return state.root().mission
end

return missions
