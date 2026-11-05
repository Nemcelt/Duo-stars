-- Role window: choosing a role at the start, changing it with the
-- Retraining research, and the 50 % support role when playing solo.

local state = require("scripts.duo.state")
local bonuses = require("scripts.duo.bonuses")
local actions = require("scripts.duo.actions")
local extras = require("scripts.duo.extras")
local distance = require("scripts.duo.distance")
local role_armor = require("scripts.role-armor")

local roles_gui = {}

local WINDOW = "duo_stars_roles"
local BUTTON = "duo_stars_roles_button"

local function can_change(player)
  local record = state.player(player.index)
  if not record.role then return true end
  if not state.researched(player.force, "duo-stars-retraining") then return false, {"duo-stars-gui.change-locked"} end
  local wait = (record.changed_tick or -math.huge) + state.RETRAINING_COOLDOWN - game.tick
  if wait > 0 then return false, {"duo-stars-gui.change-cooldown", math.ceil(wait / 3600)} end
  return true
end

local function ensure_button(player)
  if not player.gui.top[BUTTON] then
    player.gui.top.add{type = "button", name = BUTTON, caption = {"duo-stars-gui.button"}, tooltip = {"duo-stars-gui.button-tooltip"}}
  end
end

local function close(player)
  if player.gui.screen[WINDOW] then player.gui.screen[WINDOW].destroy() end
end

local function add_role_card(parent, role, selected, kind, enabled)
  local card = parent.add{type = "frame", direction = "vertical", style = "inside_shallow_frame_with_padding"}
  card.style.width = 220
  local header = card.add{type = "flow", direction = "horizontal"}
  header.style.vertical_align = "center"
  local badge = header.add{type = "sprite", sprite = "duo-stars-role-" .. role}
  badge.style.width = 48
  badge.style.height = 48
  badge.style.stretch_image_to_widget_size = true
  header.add{type = "label", caption = {"duo-stars-role." .. role}, style = "caption_label"}
  local description = card.add{type = "label", caption = {"duo-stars-role-description." .. role}}
  description.style.single_line = false
  card.add{
    type = "button",
    caption = selected and {"duo-stars-gui.selected"} or {"duo-stars-gui.choose"},
    enabled = enabled and not selected,
    tags = {duo_stars_role = role, kind = kind},
  }
end

local function wrapped_label(parent, caption)
  local label = parent.add{type = "label", caption = caption}
  label.style.single_line = false
  label.style.maximal_width = 680
  return label
end

--- "Duo at a distance": Duo's eye and Emergency parcel buttons, which actions
--- also work from another planet, and whether Watch is on.
local function add_distance_section(window, player)
  local force = player.force
  window.add{type = "label", caption = {"duo-stars-gui.distance-title"}, style = "caption_label"}
  if not state.distance_unlocked(force, "remote_actions") then
    wrapped_label(window, {"duo-stars-gui.distance-intro-locked", state.DISTANCE.remote_actions.link})
    return
  end

  local row = window.add{type = "flow", direction = "horizontal"}
  for _, power in pairs({"eye", "parcel"}) do
    local entry = state.DISTANCE[power]
    local wait = distance.wait(player, power)
    local caption
    if wait > 0 then
      caption = {"duo-stars-gui.distance-button-wait", {"duo-stars-distance." .. power}, wait}
    elseif entry.cost > 0 then
      caption = {"duo-stars-gui.action-button", {"duo-stars-distance." .. power}, entry.cost}
    else
      caption = {"duo-stars-gui.distance-button-free", {"duo-stars-distance." .. power}}
    end
    row.add{
      type = "button", caption = caption, enabled = wait == 0,
      tooltip = {"duo-stars-distance-description." .. power, distance.cooldown(player.force, power), entry.cost},
      tags = {duo_stars_distance = power},
    }
  end

  -- Machine actions that work through remote view on the partner's planet.
  local names = {""}
  for _, name in pairs(actions.ORDER) do
    if actions.DEFINITIONS[name].reach == "remote" and actions.unlocked(force, name) then
      if #names > 1 then table.insert(names, ", ") end
      table.insert(names, {"duo-stars-action." .. name})
    end
  end
  if #names > 1 then
    wrapped_label(window, {"duo-stars-gui.distance-actions", names})
  end

  if not state.distance_unlocked(force, "watch") then
    wrapped_label(window, {"duo-stars-gui.watch-locked", state.DISTANCE.watch.link})
  elseif not actions.unlocked(force, "twin-shield") then
    wrapped_label(window, {"duo-stars-gui.watch-needs-shield"})
  else
    wrapped_label(window, {"duo-stars-gui.watch-on"})
  end
end

function roles_gui.open(player)
  close(player)
  local record = state.player(player.index)
  local window = player.gui.screen.add{type = "frame", name = WINDOW, direction = "vertical", caption = {"duo-stars-gui.roles-title"}}
  window.auto_center = true

  local allowed, reason = can_change(player)
  local intro = window.add{type = "label", caption = record.role and {"duo-stars-gui.roles-current", {"duo-stars-role." .. record.role}} or {"duo-stars-gui.roles-intro"}}
  intro.style.single_line = false
  if reason then window.add{type = "label", caption = reason} end

  local row = window.add{type = "flow", direction = "horizontal"}
  for _, role in pairs(state.ROLES) do
    add_role_card(row, role, record.role == role, "main", allowed)
  end

  -- Role armor: the one the role wears now, or the promise of one.
  if record.role then
    wrapped_label(window, {"duo-stars-gui.role-armor", {"duo-stars-role-armor." .. record.role},
      role_armor.level(player.force)})
  else
    wrapped_label(window, {"duo-stars-gui.role-armor-none"})
  end

  if state.is_solo(player) then
    window.add{type = "label", caption = {"duo-stars-gui.support-title"}, style = "caption_label"}
    local support = window.add{type = "flow", direction = "horizontal"}
    for _, role in pairs(state.ROLES) do
      if role ~= record.role then
        add_role_card(support, role, record.support_role == role, "support", record.role ~= nil)
      end
    end
  end

  -- Double competence: a second role.
  if record.role and state.researched(player.force, "duo-stars-double-skill") then
    window.add{type = "label", caption = {"duo-stars-gui.second-title"}, style = "caption_label"}
    local second = window.add{type = "flow", direction = "horizontal"}
    for _, role in pairs(state.ROLES) do
      if role ~= record.role then
        add_role_card(second, role, record.second_role == role, "second", true)
      end
    end
  end

  -- Combined actions that need no machine, and the shared satchel.
  local force = player.force
  local tools = window.add{type = "flow", direction = "horizontal"}
  local any_action = false
  for _, name in pairs(actions.ORDER) do
    if actions.unlocked(force, name) then
      any_action = true
      if not actions.DEFINITIONS[name].targets then
        tools.add{
          type = "button",
          caption = {"duo-stars-gui.action-button", {"duo-stars-action." .. name}, actions.DEFINITIONS[name].cost},
          tooltip = {"", {"duo-stars-action-description." .. name}, "\n", {"duo-stars-gui.reach-" .. actions.DEFINITIONS[name].reach}},
          tags = {duo_stars_action = name},
        }
      end
    end
  end
  if state.researched(force, "duo-stars-shared-satchel") then
    tools.add{type = "button", caption = {"duo-stars-gui.satchel"}, tags = {duo_stars_satchel = true}}
  end
  if any_action then
    window.add{type = "label", caption = {"duo-stars-gui.charges", actions.charges(force), actions.max_charges(force)}}
  end

  add_distance_section(window, player)

  window.add{type = "button", caption = {"duo-stars-gui.close"}, tags = {duo_stars_close = true}}
end

local function choose(player, role, kind)
  local record = state.player(player.index)
  if kind == "support" then
    record.support_role = role
  elseif kind == "second" then
    record.second_role = role
  else
    if not can_change(player) then return end
    if record.role then record.changed_tick = game.tick end
    record.role = role
    if record.support_role == role then record.support_role = nil end
    if record.second_role == role then record.second_role = nil end
    player.force.print({"duo-stars-gui.role-chosen", player.name, {"", "[img=duo-stars-role-" .. role .. "] ", {"duo-stars-role." .. role}}})
  end
  bonuses.apply(player)
  -- The role's armor: given with the first role, swapped on Retraining.
  role_armor.sync(player)
  roles_gui.open(player)
end

roles_gui.events = {
  [defines.events.on_player_created] = function(event)
    local player = game.get_player(event.player_index)
    ensure_button(player)
    roles_gui.open(player)
  end,

  [defines.events.on_gui_click] = function(event)
    local element = event.element
    if not (element and element.valid) then return end
    local player = game.get_player(event.player_index)
    if element.name == BUTTON then
      if player.gui.screen[WINDOW] then close(player) else roles_gui.open(player) end
    elseif element.tags.duo_stars_role then
      choose(player, element.tags.duo_stars_role, element.tags.kind)
    elseif element.tags.duo_stars_satchel then
      close(player)
      extras.open_satchel(player)
    elseif element.tags.duo_stars_action then
      -- Pressed in this window: actions.lua runs it; refresh the charges.
      roles_gui.open(player)
    elseif element.tags.duo_stars_distance == "eye" then
      -- distance.lua opened remote view: get the window out of the way.
      close(player)
    elseif element.tags.duo_stars_distance then
      roles_gui.open(player)
    elseif element.tags.duo_stars_close then
      close(player)
    end
  end,
}

function roles_gui.on_configuration_changed()
  for _, player in pairs(game.players) do ensure_button(player) end
end

return roles_gui
