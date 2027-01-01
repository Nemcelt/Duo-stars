-- The window where a player chooses the quality item of a mission
-- (scripts/missions/choice.lua): items by group, then the quality. It opens
-- from the button on the left and can be closed: the reward waits.

local state = require("scripts.missions.state")
local catalog = require("scripts.missions.catalog")
local choice = require("scripts.missions.choice")

local choice_gui = {NAME = "duo_stars_mission_choice"}

local COLUMNS = 14
local SLOT = 40
local ROWS = 7

-- What the player has picked so far, and the elements that change: player
-- index -> {group, item, quality, buttons, foot}.
local function record(player)
  local root = state.root()
  root.picks = root.picks or {}
  root.picks[player.index] = root.picks[player.index] or {}
  return root.picks[player.index]
end

-- The colour of a quality, lightened: epic is too dark to read on the grey.
local function readable(color)
  local function lighter(value) return value + (1 - value) * 0.45 end
  return {lighter(color.r), lighter(color.g), lighter(color.b)}
end

local function window(player)
  return player.gui.screen[choice_gui.NAME]
end

local function slot(parent, sprite, size, options)
  options = options or {}
  local button = parent.add{type = "sprite-button", style = "slot_button", sprite = sprite, quality = options.quality,
    number = options.number, tooltip = options.tooltip, elem_tooltip = options.elem_tooltip, tags = options.tags}
  button.style.size = size
  return button
end

--- The qualities, who has chosen, and the button: all that follows the item picked.
local function fill_foot(player)
  local pick = record(player)
  local foot = pick.foot
  if not (foot and foot.valid) then return end
  foot.clear()
  local current = choice.waiting()[1]
  if not current then return end

  local ranks = foot.add{type = "flow", direction = "horizontal"}
  ranks.style.horizontal_spacing = 24
  ranks.style.top_margin = 8
  for _, rank in ipairs(choice.RANKS) do
    local quality = prototypes.quality[rank.quality]
    local row = ranks.add{type = "flow", direction = "horizontal"}
    row.style.vertical_align = "center"
    row.style.horizontal_spacing = 8
    slot(row, pick.item and "item/" .. pick.item or "quality/" .. rank.quality, 56, {quality = pick.item and rank.quality or nil,
      number = rank.count, tags = {duo_stars_mission = "choice-quality", quality = rank.quality},
      elem_tooltip = pick.item and {type = "item-with-quality", name = pick.item, quality = rank.quality} or nil,
    }).toggled = pick.quality == rank.quality
    row.add{type = "label", style = "duo_stars_mission_level_label", caption = quality.localised_name}.style.font_color = readable(quality.color)
  end

  local bottom = foot.add{type = "flow", direction = "horizontal"}
  bottom.style.vertical_align = "center"
  bottom.style.horizontal_spacing = 12
  bottom.style.top_margin = 8
  local voters = state.voters()
  if #voters > 1 then
    for _, voter in pairs(voters) do
      local vote = current.votes[voter.index]
      bottom.add{type = "label", caption = {"", "[img=", vote and "duo-stars-vote-ready" or "duo-stars-vote-waiting", "] ", voter.name,
        vote and " [item=" .. vote.item .. ",quality=" .. vote.quality .. "]" or ""}}
    end
  end
  bottom.add{type = "empty-widget"}.style.horizontally_stretchable = true
  local mine = current.votes[player.index]
  local chosen = mine ~= nil and mine.item == pick.item and mine.quality == pick.quality
  local button = bottom.add{type = "button", style = "duo_stars_mission_ready_button",
    caption = {chosen and "duo-stars-mission.chosen" or "duo-stars-mission.choose"}, tags = {duo_stars_mission = "choice-confirm"}}
  button.enabled = not chosen and pick.item ~= nil and pick.quality ~= nil
end

local function fill_items(player, list)
  local pick = record(player)
  pick.buttons = {}
  list.clear()
  local grid = list.add{type = "table", column_count = COLUMNS, style = "slot_table"}
  for _, entry in pairs(choice.items()) do
    if not pick.group or entry.group == pick.group then
      local button = slot(grid, "item/" .. entry.name, SLOT, {elem_tooltip = {type = "item", name = entry.name},
        tags = {duo_stars_mission = "choice-item", item = entry.name}})
      button.toggled = pick.item == entry.name
      pick.buttons[entry.name] = button
    end
  end
end

--- Opens the window, with an item and a quality already picked if given.
function choice_gui.show(player, item, quality)
  choice_gui.close(player)
  if #choice.waiting() == 0 then return end
  local pick = record(player)
  pick.item, pick.quality = item or pick.item, quality or pick.quality
  if pick.item and not prototypes.item[pick.item] then pick.item = nil end

  local frame = player.gui.screen.add{type = "frame", name = choice_gui.NAME, direction = "vertical"}
  local title = frame.add{type = "flow", direction = "horizontal"}
  title.drag_target = frame
  title.add{type = "label", style = "frame_title", caption = {"duo-stars-mission.choice-title"}, ignored_by_interaction = true}
  local handle = title.add{type = "empty-widget", style = "draggable_space_header", ignored_by_interaction = true}
  handle.style.horizontally_stretchable = true
  handle.style.height = 24
  title.add{type = "sprite-button", style = "frame_action_button", sprite = "utility/close", tags = {duo_stars_mission = "choose"}}

  local inside = frame.add{type = "frame", style = "inside_shallow_frame_with_padding", direction = "vertical"}
  if #state.voters() > 1 then inside.add{type = "label", caption = {"duo-stars-mission.choice-together"}} end
  local groups = inside.add{type = "flow", direction = "horizontal"}
  groups.style.bottom_margin = 4
  pick.groups = {}
  for i = 0, #catalog.GROUPS do
    local group = catalog.GROUPS[i]
    local button = groups.add{type = "button", caption = {"duo-stars-mission.group-" .. (group or "all")},
      tags = {duo_stars_mission = "choice-group", group = group or ""}}
    button.toggled = pick.group == group
    pick.groups[group or ""] = button
  end
  local list = inside.add{type = "scroll-pane", horizontal_scroll_policy = "never", vertical_scroll_policy = "auto-and-reserve-space"}
  list.style.height = ROWS * SLOT
  list.style.minimal_width = COLUMNS * SLOT + 16
  pick.list = list
  fill_items(player, list)
  pick.foot = inside.add{type = "flow", direction = "vertical"}
  fill_foot(player)
  frame.force_auto_center()
  player.opened = frame
end

function choice_gui.close(player)
  local frame = window(player)
  if frame then frame.destroy() end
end

function choice_gui.toggle(player)
  if window(player) then choice_gui.close(player) else choice_gui.show(player) end
end

--- The reward is given: every window closes, and the picks are forgotten.
function choice_gui.close_all()
  for _, player in pairs(game.players) do choice_gui.close(player) end
  state.root().picks = nil
end

--- A choice made, or a player who came or left: everyone sees it.
function choice_gui.refresh_votes()
  for _, player in pairs(game.connected_players) do
    if window(player) then fill_foot(player) end
  end
end

--- A click in the window; true when the player has confirmed a choice.
function choice_gui.click(player, element)
  local tags = element.tags
  local action = tags.duo_stars_mission
  if not (action and window(player)) then return false end
  local pick = record(player)
  if action == "choice-group" then
    pick.group = tags.group ~= "" and tags.group or nil
    for group, button in pairs(pick.groups) do button.toggled = group == tags.group end
    fill_items(player, pick.list)
  elseif action == "choice-item" then
    local before = pick.item and pick.buttons[pick.item]
    if before and before.valid then before.toggled = false end
    pick.item = tags.item
    element.toggled = true
    fill_foot(player)
  elseif action == "choice-quality" then
    pick.quality = tags.quality
    fill_foot(player)
  elseif action == "choice-confirm" and pick.item and pick.quality then
    if choice.choose(player.index, pick.item, pick.quality) then
      choice_gui.refresh_votes()
      return true
    end
  end
  return false
end

return choice_gui
