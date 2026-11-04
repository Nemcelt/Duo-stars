-- Mission interface: the Duo emblem at the top of the screen, the mission
-- window (banner, goal, reward, Ready and Ignore votes) and the HUD shown
-- while a mission runs, with its orbiting emblem and draining timer. Both
-- name the planet the mission is for.

local state = require("scripts.missions.state")
local rewards = require("scripts.missions.rewards")
local types = require("scripts.missions.types")

local gui = {}

local BUTTON = "duo_stars_mission_button"
local WINDOW = "duo_stars_mission_window"
local HUD = "duo_stars_mission_hud"
local WIDTH = 452
local ORBIT_FRAMES = 8

local function refs(player)
  local root = state.root()
  root.gui[player.index] = root.gui[player.index] or {}
  return root.gui[player.index]
end

local function clock(ticks)
  local seconds = math.max(0, math.ceil(ticks / 60))
  local h, m, s = math.floor(seconds / 3600), math.floor(seconds / 60) % 60, seconds % 60
  if h > 0 then return string.format("%d:%02d:%02d", h, m, s) end
  return string.format("%02d:%02d", m, s)
end

local function sized_sprite(parent, sprite, size, tooltip)
  local element = parent.add{type = "sprite", sprite = sprite, tooltip = tooltip}
  element.style.width = size
  element.style.height = size
  element.style.stretch_image_to_widget_size = true
  return element
end

local function orbit_sprite()
  return "duo-stars-mission-orbit-" .. (math.floor(game.tick / 15) % ORBIT_FRAMES + 1)
end

-- ------------------------------------------------------------ top button

local function update_button(player)
  local root = state.root()
  local button = player.gui.top[BUTTON]
  if root.phase == "waiting" or not state.enabled() then
    if button then button.destroy() end
    return
  end
  if not button then
    button = player.gui.top.add{type = "sprite-button", name = BUTTON, style = "duo_stars_mission_top_button"}
  end
  if root.phase == "announced" then
    button.sprite = "duo-stars-mission-emblem-alert"
    button.tooltip = {"duo-stars-mission.button-announced"}
  else
    button.sprite = orbit_sprite()
    button.tooltip = {"duo-stars-mission.button-active"}
  end
end

-- ---------------------------------------------------------------- window

local function add_titlebar(window)
  local titlebar = window.add{type = "flow", direction = "horizontal"}
  titlebar.drag_target = window
  titlebar.style.vertical_align = "center"
  titlebar.style.horizontal_spacing = 8
  sized_sprite(titlebar, "duo-stars-mission-emblem", 24).ignored_by_interaction = true
  titlebar.add{type = "label", caption = {"duo-stars-mission.title-on", state.place()}, style = "frame_title",
    ignored_by_interaction = true}
  local dragger = titlebar.add{type = "empty-widget", style = "draggable_space_header", ignored_by_interaction = true}
  dragger.style.height = 24
  dragger.style.horizontally_stretchable = true
  titlebar.add{type = "sprite-button", style = "frame_action_button", sprite = "utility/close",
    tooltip = {"duo-stars-gui.close"}, tags = {duo_stars_mission = "close"}}
end

local function add_goal(parent, mission, view)
  local row = parent.add{type = "flow", direction = "horizontal"}
  row.style.vertical_align = "center"
  row.style.horizontal_spacing = 12
  local handler = types.get(mission)
  local slot = row.add{type = "frame", style = "duo_stars_mission_slot_frame"}
  sized_sprite(slot, handler.sprite(mission), 48)
  local text = row.add{type = "flow", direction = "vertical"}
  text.style.vertical_spacing = 2
  local goal = text.add{type = "label", style = "duo_stars_mission_goal_label", caption = handler.goal(mission)}
  goal.style.single_line = false
  goal.style.maximal_width = WIDTH - 110
  local where = text.add{type = "label", style = "duo_stars_mission_text_label", caption = handler.where(mission)}
  where.style.maximal_width = WIDTH - 110
  if mission.new_line then
    text.add{type = "label", style = "duo_stars_mission_timer_label", caption = {"duo-stars-mission.new-line"},
      tooltip = {"duo-stars-mission.new-line-tooltip", state.place()}}
  end

  if state.root().phase ~= "active" then return end
  local progress = parent.add{type = "flow", direction = "horizontal"}
  progress.style.vertical_align = "center"
  progress.style.horizontal_spacing = 8
  view.goal_bar = progress.add{type = "progressbar", style = "duo_stars_mission_goal_bar"}
  view.goal_count = progress.add{type = "label", style = "duo_stars_mission_reward_label"}
  local timer = parent.add{type = "flow", direction = "horizontal"}
  timer.style.vertical_align = "center"
  timer.style.horizontal_spacing = 8
  sized_sprite(timer, "duo-stars-mission-clock", 24)
  view.time_bar = timer.add{type = "progressbar", style = "duo_stars_mission_time_bar"}
  view.time_label = timer.add{type = "label", style = "duo_stars_mission_timer_label"}
end

local function add_reward(parent, reward)
  local frame = parent.add{type = "frame", style = "duo_stars_mission_reward_frame"}
  frame.style.horizontally_stretchable = true
  local card = frame.add{type = "flow", direction = "horizontal"}
  card.style.vertical_align = "center"
  card.style.horizontal_spacing = 12
  sized_sprite(card, rewards.SPRITES[reward.kind], 64)
  local text = card.add{type = "flow", direction = "vertical"}
  text.style.vertical_spacing = 2
  text.add{type = "label", caption = {"duo-stars-mission.reward-title"}, style = "caption_label"}
  text.add{type = "label", caption = rewards.title(reward), style = "duo_stars_mission_reward_label"}
  local description = text.add{type = "label", caption = rewards.description(reward),
    style = "duo_stars_mission_text_label"}
  description.style.maximal_width = WIDTH - 140
end

local VOTE_ICON = {ready = "duo-stars-vote-ready", ignore = "duo-stars-vote-ignore"}

local function add_votes(parent, player)
  local votes = state.root().votes
  local hint = parent.add{type = "label", caption = {"duo-stars-mission.hint"}, style = "duo_stars_mission_text_label"}
  hint.style.maximal_width = WIDTH - 24

  local buttons = parent.add{type = "flow", direction = "horizontal"}
  buttons.style.horizontal_align = "center"
  buttons.style.horizontally_stretchable = true
  buttons.style.horizontal_spacing = 12
  local mine = votes[player.index]
  local ready = buttons.add{type = "button", caption = {"duo-stars-mission.ready"}, style = "duo_stars_mission_ready_button",
    tooltip = {"duo-stars-mission.ready-tooltip"}, tags = {duo_stars_mission = "ready"}}
  ready.toggled = mine == "ready"
  local ignore = buttons.add{type = "button", caption = {"duo-stars-mission.ignore"}, style = "duo_stars_mission_ignore_button",
    tooltip = {"duo-stars-mission.ignore-tooltip"}, tags = {duo_stars_mission = "ignore"}}
  ignore.toggled = mine == "ignore"

  local voters = parent.add{type = "flow", direction = "horizontal"}
  voters.style.horizontal_align = "center"
  voters.style.horizontally_stretchable = true
  voters.style.horizontal_spacing = 16
  for _, voter in pairs(state.voters()) do
    local icon = VOTE_ICON[votes[voter.index]] or "duo-stars-vote-waiting"
    voters.add{type = "label", caption = "[img=" .. icon .. "] " .. voter.name,
      tooltip = {"duo-stars-mission.vote-" .. (votes[voter.index] or "waiting")}}
  end
end

local function close_window(player)
  local window = player.gui.screen[WINDOW]
  if window then
    refs(player).location = window.location
    window.destroy()
  end
  refs(player).window = nil
end

local function open_window(player)
  local root = state.root()
  close_window(player)
  if root.phase == "waiting" or not root.mission then return end
  local view = {}
  local window = player.gui.screen.add{type = "frame", name = WINDOW, direction = "vertical"}
  window.style.width = WIDTH
  add_titlebar(window)

  local banner_frame = window.add{type = "frame", style = "inside_deep_frame"}
  local banner = sized_sprite(banner_frame, "duo-stars-mission-banner", WIDTH - 24)
  banner.style.height = math.floor((WIDTH - 24) * 112 / 480)

  local inside = window.add{type = "frame", style = "inside_shallow_frame_with_padding"}
  inside.style.horizontally_stretchable = true
  local body = inside.add{type = "flow", direction = "vertical"}
  body.style.vertical_spacing = 10
  add_goal(body, root.mission, view)
  if root.phase == "announced" then
    local duration = body.add{type = "flow", direction = "horizontal"}
    duration.style.vertical_align = "center"
    sized_sprite(duration, "duo-stars-mission-clock", 24)
    duration.add{type = "label", caption = {"duo-stars-mission.duration", math.floor(root.mission.duration / state.MINUTE)},
      style = "duo_stars_mission_timer_label"}
  end
  add_reward(body, root.mission.reward)
  if root.phase == "announced" then add_votes(body, player) end

  local saved = refs(player).location
  if saved then window.location = saved else window.auto_center = true end
  refs(player).window = view
  gui.update_values(player)
end

-- ------------------------------------------------------------------- HUD

local function close_hud(player)
  if player.gui.left[HUD] then player.gui.left[HUD].destroy() end
  refs(player).hud = nil
end

local function open_hud(player)
  close_hud(player)
  local root = state.root()
  if root.phase ~= "active" then return end
  local mission = root.mission
  local collapsed = refs(player).collapsed
  local view = {}
  local outer = player.gui.left.add{type = "frame", name = HUD, style = "duo_stars_mission_hud_frame"}
  local frame = outer.add{type = "flow", direction = "horizontal"}
  frame.style.vertical_align = "center"
  frame.style.horizontal_spacing = 8
  local orbit = frame.add{type = "sprite-button", sprite = orbit_sprite(), style = "duo_stars_mission_top_button",
    tooltip = {"duo-stars-mission.button-active"}, tags = {duo_stars_mission = "open"}}
  view.orbit = orbit

  local column = frame.add{type = "flow", direction = "vertical"}
  column.style.vertical_spacing = 4
  column.style.width = collapsed and 70 or 220
  local top = column.add{type = "flow", direction = "horizontal"}
  top.style.vertical_align = "center"
  top.style.horizontal_spacing = 6
  if not collapsed then
    local planet = state.surface().planet
    if planet then
      top.add{type = "label", caption = "[planet=" .. planet.name .. "]", tooltip = {"duo-stars-mission.title-on", state.place()}}
    end
    sized_sprite(top, types.get(mission).sprite(mission), 24, types.get(mission).goal(mission))
    view.goal_count = top.add{type = "label", style = "duo_stars_mission_reward_label"}
    local spacer = top.add{type = "empty-widget"}
    spacer.style.horizontally_stretchable = true
  end
  view.time_label = top.add{type = "label", style = "duo_stars_mission_timer_label"}
  if not collapsed then
    view.goal_bar = column.add{type = "progressbar", style = "duo_stars_mission_goal_bar"}
    view.time_bar = column.add{type = "progressbar", style = "duo_stars_mission_time_bar"}
  end
  frame.add{type = "sprite-button", style = "frame_action_button",
    sprite = collapsed and "utility/expand" or "utility/collapse",
    tooltip = {collapsed and "duo-stars-mission.expand" or "duo-stars-mission.collapse"}, tags = {duo_stars_mission = "collapse"}}
  refs(player).hud = view
  gui.update_values(player)
end

-- ---------------------------------------------------------- bonus HUD

local BONUS = "duo_stars_mission_bonus"

local function bonus_remaining(bonus)
  return math.max(0, bonus.ends - game.tick)
end

local function open_bonuses(player)
  if player.gui.left[BONUS] then player.gui.left[BONUS].destroy() end
  refs(player).bonuses = nil
  local list = rewards.active()
  if #list == 0 then return end
  local outer = player.gui.left.add{type = "frame", name = BONUS, style = "duo_stars_mission_hud_frame"}
  local column = outer.add{type = "flow", direction = "vertical"}
  column.style.vertical_spacing = 6
  local views = {}
  for _, bonus in pairs(list) do
    local row = column.add{type = "flow", direction = "horizontal"}
    row.style.vertical_align = "center"
    row.style.horizontal_spacing = 8
    sized_sprite(row, rewards.SPRITES[bonus.kind], 40, rewards.description(bonus))
    local text = row.add{type = "flow", direction = "vertical"}
    text.style.vertical_spacing = 2
    text.style.width = 214
    local top = text.add{type = "flow", direction = "horizontal"}
    top.add{type = "label", caption = rewards.title(bonus), style = "duo_stars_mission_reward_label"}
    local spacer = top.add{type = "empty-widget"}
    spacer.style.horizontally_stretchable = true
    local view = {bonus = bonus}
    view.time_label = top.add{type = "label", style = "duo_stars_mission_timer_label"}
    view.time_bar = text.add{type = "progressbar", style = bonus.kind == "power" and "duo_stars_mission_time_bar" or "duo_stars_mission_goal_bar"}
    table.insert(views, view)
  end
  refs(player).bonuses = views
  gui.update_bonuses_for(player)
end

function gui.update_bonuses_for(player)
  for _, view in pairs(refs(player).bonuses or {}) do
    local remaining = bonus_remaining(view.bonus)
    if view.time_bar.valid then view.time_bar.value = remaining / view.bonus.duration end
    if view.time_label.valid then view.time_label.caption = clock(remaining) end
  end
end

function gui.update_bonuses()
  for _, player in pairs(game.connected_players) do gui.update_bonuses_for(player) end
end

-- -------------------------------------------------------------- updates

local function fill(view, mission, progress, remaining)
  if not view then return end
  if view.goal_bar and view.goal_bar.valid then view.goal_bar.value = math.min(1, progress / mission.target) end
  if view.goal_count and view.goal_count.valid then
    view.goal_count.caption = types.get(mission).progress_text(mission, progress)
  end
  if view.time_bar and view.time_bar.valid then view.time_bar.value = remaining / mission.duration end
  if view.time_label and view.time_label.valid then view.time_label.caption = clock(remaining) end
end

--- Refreshes bars and counters (every second, and when a view is built).
function gui.update_values(player)
  local root = state.root()
  if root.phase ~= "active" then return end
  local mission = root.mission
  local progress = root.progress or 0
  local remaining = math.max(0, mission.end_tick - game.tick)
  local views = refs(player)
  fill(views.window, mission, progress, remaining)
  fill(views.hud, mission, progress, remaining)
end

--- Turns the orbit and drains the timer bar smoothly (every 15 ticks).
function gui.animate()
  local root = state.root()
  if root.phase ~= "active" then return end
  local sprite = orbit_sprite()
  local remaining = math.max(0, root.mission.end_tick - game.tick)
  for _, player in pairs(game.connected_players) do
    local views = refs(player)
    if views.hud and views.hud.orbit and views.hud.orbit.valid then views.hud.orbit.sprite = sprite end
    local button = player.gui.top[BUTTON]
    if button then button.sprite = sprite end
    for _, view in pairs({views.hud, views.window}) do
      if view.time_bar and view.time_bar.valid then view.time_bar.value = remaining / root.mission.duration end
    end
  end
end

--- Rebuilds everything a player sees after a phase change.
function gui.refresh(player)
  update_button(player)
  open_hud(player)
  open_bonuses(player)
  if player.gui.screen[WINDOW] then open_window(player) end
end

function gui.refresh_all()
  for _, player in pairs(game.players) do gui.refresh(player) end
end

function gui.update_all()
  for _, player in pairs(game.connected_players) do gui.update_values(player) end
end

function gui.open(player)
  open_window(player)
end

function gui.close(player)
  close_window(player)
end

function gui.toggle(player)
  if player.gui.screen[WINDOW] then close_window(player) else open_window(player) end
end

function gui.toggle_collapsed(player)
  refs(player).collapsed = not refs(player).collapsed
  open_hud(player)
end

gui.BUTTON = BUTTON

return gui
