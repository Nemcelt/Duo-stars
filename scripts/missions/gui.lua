-- Mission interface: a banner at the top centre of the screen, always with
-- the difficulty (stars) and the reward. Four states: a mission is announced
-- (goal, votes and the time left to answer), it runs (count, timer), either one
-- folded, and its result for a few seconds. The bonuses won for a time stay on
-- the left, with the quality items to choose.

local state = require("scripts.missions.state")
local rewards = require("scripts.missions.rewards")
local types = require("scripts.missions.types")
local choice = require("scripts.missions.choice")

local gui = {}

local BANNER = "duo_stars_mission_banner"
-- Elements of the interface before 0.19.0, removed from older saves.
local OLD = {top = {"duo_stars_mission_button"}, screen = {"duo_stars_mission_window"}, left = {"duo_stars_mission_hud"}}
local TOP = 8                 -- GUI px between the banner and the top of the screen
-- A frame on the screen does not tell its size: each state has its own, to centre it.
local WIDTH = {announced = 1110, active = 590, folded = 450, folded_active = 290, result = 480}
local GOAL_WIDTH = 330        -- of the announced goal; up to SHRINK less on small screens
local SHRINK = 140
local SIDE = 270              -- the research and minimap panels of the game, on the right
local ORBIT_FRAMES = 8
local LEVEL_COLORS = {{0.56, 0.88, 0.54}, {1, 0.77, 0.36}, {1, 0.55, 0.47}}
local ANSWER_HOT = 10 * 60    -- ticks left to answer from which the countdown turns red
local ANSWER_COLORS = {{0.42, 0.70, 1}, {1, 0.42, 0.34}}
local VOTE_ICON = {ready = "duo-stars-vote-ready", ignore = "duo-stars-vote-ignore"}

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

local function flow(parent, direction, spacing)
  local element = parent.add{type = "flow", direction = direction}
  element.style.vertical_align = "center"
  if direction == "horizontal" then
    element.style.horizontal_spacing = spacing
  else
    element.style.vertical_spacing = spacing
  end
  return element
end

local function label(parent, style, caption, width, tooltip)
  local element = parent.add{type = "label", style = style, caption = caption, tooltip = tooltip}
  if width then
    element.style.single_line = false
    element.style.width = width
  end
  return element
end

local function spacer(parent)
  parent.add{type = "empty-widget"}.style.horizontally_stretchable = true
end

local function orbit_sprite()
  return "duo-stars-mission-orbit-" .. (math.floor(game.tick / 15) % ORBIT_FRAMES + 1)
end

-- --------------------------------------------------------------- banner

--- Three stars, lit up to the level; its name after them if `named`.
local function add_stars(parent, level, named)
  local tooltip = {"duo-stars-mission.level-tooltip", {"duo-stars-mission.level-" .. level}}
  local row = flow(parent, "horizontal", 1)
  for i = 1, 3 do
    sized_sprite(row, i <= level and "duo-stars-mission-star" or "duo-stars-mission-star-off", 22, tooltip)
  end
  if named then
    local name = label(row, "duo_stars_mission_level_label", {"duo-stars-mission.level-" .. level}, nil, tooltip)
    name.style.font_color = LEVEL_COLORS[level]
    name.style.left_margin = 5
  end
  return row
end

local function add_reward_icon(parent, reward, size)
  return sized_sprite(parent, rewards.sprite(reward), size, {"", rewards.title(reward), "\n", rewards.description(reward)})
end

local function add_fold(parent, folded)
  local button = parent.add{type = "sprite-button", style = "frame_action_button",
    sprite = folded and "utility/expand" or "utility/collapse",
    tooltip = {folded and "duo-stars-mission.expand" or "duo-stars-mission.collapse"}, tags = {duo_stars_mission = "collapse"}}
  return button
end

--- Everything about the mission, for the tooltips of the small states.
local function summary(mission)
  local handler = types.get(mission)
  return {"", handler.goal(mission), "\n", types.place(mission)}
end

--- The time left to answer, above everything else.
local function show_answer(parent, view)
  local row = flow(parent, "horizontal", 8)
  label(row, "duo_stars_mission_text_label", {"duo-stars-mission.answer"})
  view.answer_bar = row.add{type = "progressbar", style = "duo_stars_mission_time_bar"}
  view.answer_label = label(row, "duo_stars_mission_timer_label", "")
end

local function show_announced(row, player, mission, narrower)
  local root = state.root()
  local handler = types.get(mission)
  sized_sprite(row, "duo-stars-mission-emblem-alert", 56)
  sized_sprite(row.add{type = "frame", style = "duo_stars_mission_slot_frame"}, handler.sprite(mission), 44)

  local goal_width = GOAL_WIDTH - narrower
  local text = flow(row, "vertical", 2)
  label(text, "duo_stars_mission_goal_label", handler.goal(mission), goal_width)
  label(text, "duo_stars_mission_text_label", types.place(mission), goal_width)
  if mission.new_line then
    label(text, "duo_stars_mission_timer_label", {"duo-stars-mission.new-line"}, goal_width, {"duo-stars-mission.new-line-tooltip"})
  end
  spacer(row)

  local effort = flow(row, "vertical", 6)
  effort.style.width = 146
  add_stars(effort, types.level(mission), true)
  local duration = flow(effort, "horizontal", 6)
  sized_sprite(duration, "duo-stars-mission-clock", 22)
  label(duration, "duo_stars_mission_timer_label", {"duo-stars-mission.minutes", math.floor(mission.duration / state.MINUTE)})

  local reward = mission.reward
  local card = flow(row.add{type = "frame", style = "duo_stars_mission_reward_frame"}, "horizontal", 8)
  add_reward_icon(card, reward, 48)
  local about = flow(card, "vertical", 0)
  label(about, "duo_stars_mission_text_label", {"duo-stars-mission.reward-title"})
  label(about, "duo_stars_mission_reward_label", rewards.title(reward), 176,
    rewards.description(reward))

  local mine = root.votes[player.index]
  local buttons = flow(row, "vertical", 4)
  for _, choice in ipairs({"ready", "ignore"}) do
    buttons.add{type = "button", caption = {"duo-stars-mission." .. choice}, style = "duo_stars_mission_" .. choice .. "_button",
      tooltip = {"duo-stars-mission." .. choice .. "-tooltip"}, tags = {duo_stars_mission = choice}}.toggled = mine == choice
  end

  local side = flow(row, "vertical", 4)
  add_fold(side, false)
  local voters = state.voters()
  if #voters > 1 then
    for _, voter in pairs(voters) do
      local choice = root.votes[voter.index]
      sized_sprite(side, VOTE_ICON[choice] or "duo-stars-vote-waiting", 20,
        {"", voter.name, "\n", {"duo-stars-mission.vote-" .. (choice or "waiting")}})
    end
  end
end

local function show_announced_folded(row, mission, view)
  sized_sprite(row, "duo-stars-mission-emblem-alert", 34, summary(mission))
  label(row, "duo_stars_mission_goal_label", {"duo-stars-mission.new"}, nil, summary(mission))
  view.answer_label = label(row, "duo_stars_mission_timer_label", "", nil, {"duo-stars-mission.answer"})
  spacer(row)
  add_stars(row, types.level(mission))
  add_reward_icon(row, mission.reward, 32)
  add_fold(row, true)
end

local function show_active(row, mission, view)
  local handler = types.get(mission)
  view.orbit = sized_sprite(row, orbit_sprite(), 44)
  local located = types.position(mission) ~= nil
  local tooltip = located and {"", summary(mission), "\n", {"duo-stars-mission.locate"}} or summary(mission)
  local slot = row.add{type = "frame", style = "duo_stars_mission_slot_frame"}
  sized_sprite(slot, handler.sprite(mission), 34, tooltip).tags = {duo_stars_mission = "locate"}

  local column = flow(row, "vertical", 4)
  column.style.width = 236
  local top = flow(column, "horizontal", 6)
  view.goal_count = label(top, "duo_stars_mission_reward_label", "", nil, tooltip)
  spacer(top)
  sized_sprite(top, "duo-stars-mission-clock", 20)
  view.time_label = label(top, "duo_stars_mission_timer_label", "")
  view.goal_bar = column.add{type = "progressbar", style = "duo_stars_mission_goal_bar"}
  view.time_bar = column.add{type = "progressbar", style = "duo_stars_mission_time_bar"}
  spacer(row)

  add_stars(row, types.level(mission))
  add_reward_icon(row, mission.reward, 40)
  add_fold(row, false)
end

local function show_active_folded(row, mission, view)
  view.orbit = sized_sprite(row, orbit_sprite(), 32, summary(mission))
  view.time_label = label(row, "duo_stars_mission_timer_label", "", nil, summary(mission))
  spacer(row)
  add_stars(row, types.level(mission))
  add_reward_icon(row, mission.reward, 30)
  add_fold(row, true)
end

local function show_result(row, result)
  local mission = result.mission
  sized_sprite(row, result.won and "duo-stars-vote-ready" or "duo-stars-vote-ignore", 28)
  label(row, "duo_stars_mission_goal_label", {result.won and "duo-stars-mission.won" or "duo-stars-mission.lost"})
  add_stars(row, types.level(mission))
  spacer(row)
  if result.won then
    add_reward_icon(row, mission.reward, 40)
    label(row, "duo_stars_mission_reward_label", rewards.title(mission.reward), 160)
  end
end

--- Centred, or moved left on a small screen so as not to cover the minimap.
local function place(player, banner, width)
  local scale = player.display_scale
  local screen = player.display_resolution.width / scale
  local x = math.max(8, math.min((screen - width) / 2, screen - SIDE - width))
  banner.location = {math.floor(x * scale), math.floor(TOP * scale)}
end

--- Rebuilds the banner of a player, or removes it when there is nothing to say.
local function refresh_banner(player)
  local screen, record, root = player.gui.screen, refs(player), state.root()
  if screen[BANNER] then screen[BANNER].destroy() end
  record.view = nil
  local kind = root.phase
  if kind == "waiting" or not root.mission then kind = root.result and "result" or nil end
  if not kind or not state.enabled() then return end

  local folded = record.collapsed and kind ~= "result"
  local size = folded and (kind == "active" and "folded_active" or "folded") or kind
  local screen_width = math.floor(player.display_resolution.width / player.display_scale)
  local width = WIDTH[size]
  if size == "announced" then width = math.min(width, math.max(width - SHRINK, screen_width - SIDE - 8)) end
  width = math.min(width, screen_width - 16)
  local won = kind == "result" and root.result.won
  local banner = screen.add{type = "frame", name = BANNER,
    style = won and "duo_stars_mission_won_frame" or "duo_stars_mission_hud_frame"}
  banner.style.width = width
  local view = {width = width}
  local content = flow(banner, "vertical", 6)
  if kind == "announced" and not folded then show_answer(content, view) end
  local row = flow(content, "horizontal", 10)
  row.style.horizontally_stretchable = true
  if kind == "result" then
    show_result(row, root.result)
  elseif kind == "announced" then
    if folded then
      show_announced_folded(row, root.mission, view)
    else
      show_announced(row, player, root.mission, math.min(SHRINK + 50, WIDTH.announced - width))
    end
  elseif folded then
    show_active_folded(row, root.mission, view)
  else
    show_active(row, root.mission, view)
  end
  record.view = view
  place(player, banner, width)
  gui.update_values(player)
end

-- ---------------------------------------------------------- bonus HUD

local BONUS = "duo_stars_mission_bonus"

local function bonus_remaining(bonus)
  return math.max(0, bonus.ends - game.tick)
end

local function refresh_bonuses(player)
  if player.gui.left[BONUS] then player.gui.left[BONUS].destroy() end
  refs(player).bonuses = nil
  local list = rewards.active()
  local waiting = #choice.waiting()
  if #list == 0 and waiting == 0 then return end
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
    spacer(top)
    local view = {bonus = bonus}
    view.time_label = top.add{type = "label", style = "duo_stars_mission_timer_label"}
    view.time_bar = text.add{type = "progressbar", style = bonus.kind == "power" and "duo_stars_mission_time_bar" or "duo_stars_mission_goal_bar"}
    table.insert(views, view)
  end
  if waiting > 0 then
    local row = flow(column, "horizontal", 8)
    sized_sprite(row, rewards.SPRITES.quality, 40, rewards.description({kind = "quality"}))
    local title = waiting > 1 and {"", rewards.title({kind = "quality"}), " (", waiting, ")"} or rewards.title({kind = "quality"})
    label(row, "duo_stars_mission_reward_label", title)
    spacer(row)
    row.add{type = "button", caption = {"duo-stars-mission.choose"}, style = "duo_stars_mission_ready_button",
      tags = {duo_stars_mission = "choose"}}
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

local function update_answer(view)
  local remaining = math.max(0, (state.root().answer_end or 0) - game.tick)
  local color = ANSWER_COLORS[remaining <= ANSWER_HOT and 2 or 1]
  if view.answer_bar and view.answer_bar.valid then
    view.answer_bar.value = remaining / state.ANSWER_TICKS
    view.answer_bar.style.color = color
  end
  if view.answer_label and view.answer_label.valid then
    view.answer_label.caption = clock(remaining)
    view.answer_label.style.font_color = color
  end
end

--- Refreshes bars and counters (every second, and when a banner is built).
function gui.update_values(player)
  local root, view = state.root(), refs(player).view
  if root.phase == "announced" and view then update_answer(view) end
  if root.phase ~= "active" or not view then return end
  local mission = root.mission
  local progress = root.progress or 0
  local remaining = math.max(0, mission.end_tick - game.tick)
  if view.goal_bar and view.goal_bar.valid then view.goal_bar.value = math.min(1, progress / mission.target) end
  if view.goal_count and view.goal_count.valid then
    view.goal_count.caption = types.get(mission).progress_text(mission, progress)
  end
  if view.time_bar and view.time_bar.valid then view.time_bar.value = remaining / mission.duration end
  if view.time_label and view.time_label.valid then view.time_label.caption = clock(remaining) end
end

function gui.update_all()
  for _, player in pairs(game.connected_players) do gui.update_values(player) end
end

--- Turns the orbit and drains the timer bar smoothly (every 15 ticks).
function gui.animate()
  local root = state.root()
  if root.phase == "announced" then gui.update_all() end
  if root.phase ~= "active" then return end
  local sprite = orbit_sprite()
  local remaining = math.max(0, root.mission.end_tick - game.tick)
  for _, player in pairs(game.connected_players) do
    local view = refs(player).view
    if view then
      if view.orbit and view.orbit.valid then view.orbit.sprite = sprite end
      if view.time_bar and view.time_bar.valid then view.time_bar.value = remaining / root.mission.duration end
    end
  end
end

--- Rebuilds everything a player sees after a phase change.
function gui.refresh(player)
  refresh_banner(player)
  refresh_bonuses(player)
end

function gui.refresh_all()
  for _, player in pairs(game.players) do gui.refresh(player) end
end

--- Votes changed: everyone sees them.
function gui.refresh_banners()
  for _, player in pairs(game.connected_players) do refresh_banner(player) end
end

--- A new mission, or one that starts, is shown in full.
function gui.unfold_all()
  for _, player in pairs(game.players) do refs(player).collapsed = nil end
end

function gui.toggle_collapsed(player)
  refs(player).collapsed = not refs(player).collapsed or nil
  refresh_banner(player)
end

--- Shows on the map the place of the mission, if it has one.
function gui.locate(player)
  local root = state.root()
  local position = root.phase == "active" and types.position(root.mission)
  if position then
    player.set_controller{type = defines.controllers.remote, position = position, surface = state.surface()}
  end
end

--- Removes the button, window and HUD of versions before 0.19.0.
function gui.clean_old()
  for _, player in pairs(game.players) do
    for root, names in pairs(OLD) do
      for _, name in pairs(names) do
        if player.gui[root][name] then player.gui[root][name].destroy() end
      end
    end
    local record = refs(player)
    record.window, record.hud, record.location = nil, nil, nil
  end
end

return gui
