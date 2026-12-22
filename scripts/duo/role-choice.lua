-- Role choice: two big cards (Valkyrie, Pilot) with their stage bonuses and
-- ability, then a confirmation, since the choice is final. Opens by itself
-- once the player has a character and no other screen in front (an add-on's
-- own start screen always comes first); the HUD button opens it again.

local roles = require("scripts.duo.roles")

local choice = {}

local WINDOW = "duo_stars_role_choice"
local CARD_WIDTH = 340
local TEXT_WIDTH = CARD_WIDTH - 24
-- The ability of each role (powers.list only knows the player's own).
local ROLE_POWER = {valkyrie = "forge", pilot = "atelier"}
local ROLE_INPUT = "duo-stars-power-role"

-- Our own windows, which never count as "something in front".
local OURS = {duo_stars_role_choice = true, duo_stars_hud = true}

local function root()
  storage.duo_role_choice = storage.duo_role_choice or {}
  return storage.duo_role_choice
end

local function record(player)
  local all = root()
  all[player.index] = all[player.index] or {}
  return all[player.index]
end

local function wrapped(parent, caption, width, style)
  local label = parent.add{type = "label", caption = caption, style = style}
  label.style.single_line = false
  label.style.maximal_width = width
  return label
end

local function sized_sprite(parent, sprite, size)
  local element = parent.add{type = "sprite", sprite = sprite}
  element.style.width = size
  element.style.height = size
  element.style.stretch_image_to_widget_size = true
  return element
end

--- True when nothing else is in front of the player: no opened GUI (inventory,
--- machine, another mod's window) and no other window on the screen.
function choice.screen_free(player)
  if player.opened_gui_type and player.opened_gui_type ~= defines.gui_type.none then return false end
  for _, child in pairs(player.gui.screen.children) do
    if child.visible and not OURS[child.name] then return false end
  end
  for _, child in pairs(player.gui.center.children) do
    if child.visible then return false end
  end
  return true
end

--- True when the open choice screen should step aside: the character is gone
--- (an add-on's start sequence), or another window came in front.
function choice.pushed_aside(player, window)
  local character = player.character
  if not (character and character.valid) or player.controller_type ~= defines.controllers.character then return true end
  if player.opened and player.opened ~= window then return true end
  for _, child in pairs(player.gui.screen.children) do
    if child.visible and not OURS[child.name] then return true end
  end
  return false
end

--- True when the choice screen may open by itself for this player.
function choice.can_open(player)
  if not player.connected or roles.get(player) then return false end
  local character = player.character
  if not (character and character.valid) then return false end
  if player.controller_type ~= defines.controllers.character then return false end
  return choice.screen_free(player)
end

local function close(player)
  local window = player.gui.screen[WINDOW]
  if window then window.destroy() end
end

local function add_titlebar(window, caption)
  local bar = window.add{type = "flow", direction = "horizontal"}
  bar.drag_target = window
  bar.style.horizontal_spacing = 8
  bar.add{type = "label", style = "frame_title", caption = caption, ignored_by_interaction = true}
  local dragger = bar.add{type = "empty-widget", style = "draggable_space_header", ignored_by_interaction = true}
  dragger.style.height = 24
  dragger.style.horizontally_stretchable = true
  bar.add{type = "sprite-button", style = "frame_action_button", sprite = "utility/close",
    tooltip = {"duo-hud.close-tooltip"}, tags = {duo_stars_role_choice = "close"}}
end

--- Names of the other players of the force who took `role`.
local function taken_by(player, role)
  local names = {}
  for _, other in pairs(player.force.players) do
    if other ~= player and roles.get(other) == role then table.insert(names, other.name) end
  end
  return table.concat(names, ", ")
end

local function add_card(parent, player, role)
  local panel = parent.add{type = "frame", style = "inside_shallow_frame_with_padding", direction = "vertical"}
  panel.style.width = CARD_WIDTH
  panel.style.vertically_stretchable = true
  local card = panel.add{type = "flow", direction = "vertical"}
  card.style.vertical_spacing = 4
  card.style.vertically_stretchable = true

  local header = card.add{type = "flow", direction = "horizontal"}
  header.style.vertical_align = "center"
  header.style.horizontal_spacing = 12
  sized_sprite(header, "duo-stars-hud-role-" .. role, 64)
  local titles = header.add{type = "flow", direction = "vertical"}
  titles.style.vertical_spacing = 0
  titles.add{type = "label", style = "heading_2_label", caption = {"duo-hud.role-" .. role}}
  wrapped(titles, {"duo-hud.tagline-" .. role}, TEXT_WIDTH - 76, "duo_stars_role_tagline_label")

  local names = taken_by(player, role)
  if names ~= "" then
    wrapped(card, {"duo-hud.chosen-by", names}, TEXT_WIDTH)
  end

  -- Bonuses by armour stage.
  local by_stage = {}
  for _, bonus in ipairs(roles.bonuses(role) or {}) do
    by_stage[bonus.stage] = by_stage[bonus.stage] or {}
    table.insert(by_stage[bonus.stage], bonus.key)
  end
  for stage = 1, 3 do
    if by_stage[stage] then
      card.add{type = "label", style = "duo_stars_role_stage_label",
        caption = {"duo-hud.stage-heading", stage, {"duo-hud.stage-armor-" .. stage}}}
      for _, key in ipairs(by_stage[stage]) do
        wrapped(card, {"duo-hud.bonus-line", {"duo-stars-bonus." .. key}, {"duo-stars-bonus-description." .. key}}, TEXT_WIDTH)
      end
    end
  end

  -- The ability.
  card.add{type = "line"}.style.top_margin = 6
  local power = ROLE_POWER[role]
  local ability = card.add{type = "flow", direction = "horizontal"}
  ability.style.horizontal_spacing = 10
  ability.style.top_padding = 4
  local slot = ability.add{type = "sprite-button", style = "slot_button", sprite = "duo-stars-hud-power-" .. power,
    ignored_by_interaction = true}
  slot.style.padding = 2
  local text = ability.add{type = "flow", direction = "vertical"}
  text.style.vertical_spacing = 2
  text.add{type = "label", style = "caption_label",
    caption = {"duo-hud.ability-heading", {"duo-stars-power." .. power}, {"duo-hud.key-" .. ROLE_INPUT}}}
  wrapped(text, {"duo-stars-power-description." .. power}, TEXT_WIDTH - 50)

  wrapped(card, {"duo-hud.armor-" .. role}, TEXT_WIDTH, "duo_stars_role_tagline_label").style.top_margin = 4

  local filler = card.add{type = "empty-widget"}
  filler.style.vertically_stretchable = true
  local footer = card.add{type = "flow", direction = "horizontal"}
  footer.style.top_margin = 6
  local push = footer.add{type = "empty-widget"}
  push.style.horizontally_stretchable = true
  footer.add{type = "button", style = "confirm_button_without_tooltip", caption = {"duo-hud.choose-" .. role},
    tags = {duo_stars_role_choice = "pick", role = role}}
end

local function max_height(player)
  local resolution, scale = player.display_resolution, player.display_scale
  return math.max(300, math.floor(resolution.height / scale) - 220)
end

local function build_cards(window, player)
  add_titlebar(window, {"duo-hud.choice-title"})
  local content = window.add{type = "flow", direction = "vertical"}
  content.style.vertical_spacing = 8
  local width = CARD_WIDTH * #roles.LIST + 12 * (#roles.LIST - 1)
  wrapped(content, {"duo-hud.choice-intro"}, width)
  wrapped(content, {"duo-hud.choice-final"}, width, "bold_label")

  local scroll = content.add{type = "scroll-pane", style = "naked_scroll_pane", horizontal_scroll_policy = "never",
    vertical_scroll_policy = "auto"}
  scroll.style.maximal_height = max_height(player)
  local cards = scroll.add{type = "flow", direction = "horizontal"}
  cards.style.horizontal_spacing = 12
  for _, role in ipairs(roles.LIST) do add_card(cards, player, role) end

  wrapped(content, {"duo-hud.choice-shared", {"duo-hud.key-duo-stars-power-beacon"},
    {"duo-hud.key-duo-stars-power-sprint"}}, width, "duo_stars_role_tagline_label")
end

local function build_confirm(window, role)
  add_titlebar(window, {"duo-hud.confirm-title"})
  local panel = window.add{type = "frame", style = "inside_shallow_frame_with_padding", direction = "horizontal"}
  local body = panel.add{type = "flow", direction = "horizontal"}
  body.style.horizontal_spacing = 16
  body.style.vertical_align = "center"
  sized_sprite(body, "duo-stars-hud-role-" .. role, 96)
  local text = body.add{type = "flow", direction = "vertical"}
  text.style.vertical_spacing = 6
  text.add{type = "label", style = "heading_2_label", caption = {"duo-hud.role-" .. role}}
  wrapped(text, {"duo-hud.confirm-text-" .. role}, 360)
  wrapped(text, {"duo-hud.confirm-final"}, 360, "bold_label")

  local footer = window.add{type = "flow", direction = "horizontal", style = "dialog_buttons_horizontal_flow"}
  footer.add{type = "button", style = "back_button", caption = {"duo-hud.back"}, tags = {duo_stars_role_choice = "back"}}
  local dragger = footer.add{type = "empty-widget", style = "draggable_space"}
  dragger.style.horizontally_stretchable = true
  dragger.style.height = 32
  dragger.drag_target = window
  footer.add{type = "button", style = "confirm_button_without_tooltip", caption = {"duo-hud.confirm-" .. role},
    tags = {duo_stars_role_choice = "confirm", role = role}}
end

--- Opens the choice screen (the cards, or the confirmation of a picked role).
function choice.open(player)
  local rec = record(player)
  -- rebuilding is not the player closing it (on_gui_closed must not dismiss)
  rec.stepping_aside = true
  close(player)
  rec.stepping_aside = nil
  if roles.get(player) then return end
  rec.dismissed = nil
  local window = player.gui.screen.add{type = "frame", name = WINDOW, direction = "vertical"}
  if rec.pending then build_confirm(window, rec.pending) else build_cards(window, player) end
  window.force_auto_center()
  player.opened = window
end

local function dismiss(player)
  local rec = record(player)
  rec.dismissed = true
  rec.pending = nil
  close(player)
end

local function confirm(player, role)
  local rec = record(player)
  rec.pending = nil
  roles.choose(player, role)
  close(player)
  -- Not chosen (unknown role): back to the cards.
  if not roles.get(player) then choice.open(player) end
end

local ACTIONS = {
  open = function(player)
    local rec = record(player)
    rec.pending, rec.opened_by_hand = nil, true
    choice.open(player)
  end,
  close = dismiss,
  pick = function(player, element) record(player).pending = element.tags.role; choice.open(player) end,
  back = function(player) record(player).pending = nil; choice.open(player) end,
  confirm = function(player, element) confirm(player, element.tags.role) end,
}

choice.events = {
  [defines.events.on_gui_click] = function(event)
    local element = event.element
    if not (element and element.valid) then return end
    local action = element.tags and ACTIONS[element.tags.duo_stars_role_choice]
    if action then action(game.get_player(event.player_index), element) end
  end,

  [defines.events.on_gui_closed] = function(event)
    local element = event.element
    if element and element.valid and element.name == WINDOW then
      local player = game.get_player(event.player_index)
      local rec = record(player)
      if rec.stepping_aside then
        return  -- our own close (rebuild or stepping aside)
      elseif player.opened and player.opened ~= element then
        -- Pushed aside by something else (another mod's window): open again later.
        close(player)
      else
        dismiss(player)
      end
    end
  end,

  [defines.events.on_player_display_resolution_changed] = function(event)
    local player = game.get_player(event.player_index)
    if player.gui.screen[WINDOW] then choice.open(player) end
  end,

  [defines.events.on_player_removed] = function(event)
    root()[event.player_index] = nil
  end,
}
if roles.on_chosen then
  choice.events[roles.on_chosen] = function(event)
    -- Someone took a role: the other open cards show it.
    for _, player in pairs(game.connected_players) do
      if player.index ~= event.player_index and player.gui.screen[WINDOW] and not record(player).pending then
        choice.open(player)
      end
    end
  end
end

-- Seconds the player must stay free (character on the ground, nothing in
-- front) before the screen opens: an add-on's start screen (a planet choice)
-- often appears a few ticks after the player is created.
local STEADY_SECONDS = 3

-- Opens by itself once nothing has stood in front for a few seconds (checked
-- every second); steps aside, without being dismissed, when something else
-- comes up (it opens again later).
choice.on_nth_tick = {
  [60] = function()
    for _, player in pairs(game.connected_players) do
      local rec = record(player)
      local free = choice.can_open(player)
      local window = player.gui.screen[WINDOW]
      if window then
        if not rec.opened_by_hand and choice.pushed_aside(player, window) then
          rec.stepping_aside = true
          close(player)
          rec.stepping_aside = nil
          free = false
        end
      elseif free and not rec.dismissed then
        rec.steady = (rec.steady or 0) + 1
        if rec.steady >= STEADY_SECONDS then
          rec.opened_by_hand = nil
          choice.open(player)
        end
      end
      if not free then rec.steady = 0 end
    end
  end,
}

function choice.on_init()
  storage.duo_role_choice = {}
end

return choice
