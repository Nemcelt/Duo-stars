-- Duo HUD: the strip always shown at the bottom right, above the shortcut
-- bar (the player may drag it elsewhere by its handle; it remembers). Role badge and stage,
-- the player's abilities (button, key, cooldown bar) and the aura state
-- ("Duo active: +25 %", "Partner 63 tiles away" with an arrow, "Partner on
-- Vulcanus"). Clicking the badge folds it down to the badge and buttons.

local roles = require("scripts.duo.roles")
local powers = require("scripts.duo.powers")
local aura = require("scripts.duo.aura")
local state = require("scripts.duo.state")

local hud = {}

local NAME = "duo_stars_hud"
local INFO_WIDTH = 158
-- Where the strip sits by default (GUI px): just above the shortcut bar, its
-- left edge on the bar's left edge, i.e. right of the quickbar, which is
-- centred at the bottom of the screen.
local ABOVE_SHORTCUTS = {from_centre = 210, bottom = 102}
local COLORS = {
  ready = {r = 0.36, g = 0.84, b = 0.46},
  cooldown = {r = 0.95, g = 0.58, b = 0.2},
  active = {r = 1, g = 0.82, b = 0.3},
  locked = {r = 0.4, g = 0.4, b = 0.4},
}
local STATUS_COLORS = {
  active = {r = 0.5, g = 0.95, b = 0.6},
  near = {r = 1, g = 0.9, b = 0.7},
  far = {r = 0.85, g = 0.85, b = 0.88},
  solo = {r = 0.62, g = 0.62, b = 0.66},
}

local function root()
  storage.duo_hud = storage.duo_hud or {}
  return storage.duo_hud
end

local function record(player)
  local all = root()
  all[player.index] = all[player.index] or {}
  return all[player.index]
end

--- {"", a, b, ...} for any number of parts (a localised string takes at most 20).
local function concat(parts)
  if #parts <= 19 then return {"", table.unpack(parts)} end
  local out, chunk = {""}, {""}
  for _, part in ipairs(parts) do
    if #chunk == 20 then table.insert(out, chunk); chunk = {""} end
    table.insert(chunk, part)
  end
  table.insert(out, chunk)
  return out
end
hud.concat = concat

local function percent(fraction)
  return math.floor((fraction or 0) * 100 + 0.5)
end

local function seconds(ticks)
  return math.ceil((ticks or 0) / 60)
end

local function reach(tiles)
  if not tiles or tiles == math.huge then return {"duo-hud.whole-planet"} end
  return {"duo-hud.tiles", math.floor(tiles + 0.5)}
end

--- Direction 0..7 (0 = north, clockwise) from `from` to `to`; y grows southwards.
function hud.direction(from, to)
  local dx, dy = to.x - from.x, to.y - from.y
  local angle = (math.atan2 or math.atan)(dx, -dy)
  return math.floor(angle / (2 * math.pi) * 8 + 0.5) % 8
end

local function power_sprite(power)
  local own = "duo-stars-hud-power-" .. power.id
  if helpers.is_valid_sprite_path(own) then return own end
  if power.sprite and helpers.is_valid_sprite_path(power.sprite) then return power.sprite end
  return "utility/questionmark"
end

local function badge_sprite(role)
  return "duo-stars-hud-role-" .. (role or "none")
end

-- ------------------------------------------------------------- tooltips

local function badge_tooltip(role, stage)
  if not role then return {"duo-hud.badge-none"} end
  local parts = {{"duo-hud.badge-title", {"duo-hud.role-" .. role}, stage}}
  local shown = 0
  for _, bonus in ipairs(roles.bonuses(role) or {}) do
    if bonus.stage ~= shown then
      shown = bonus.stage
      table.insert(parts, "\n")
      table.insert(parts, {bonus.stage <= stage and "duo-hud.badge-stage" or "duo-hud.badge-stage-locked",
        bonus.stage, {"duo-hud.stage-armor-" .. bonus.stage}})
    end
    table.insert(parts, "\n")
    table.insert(parts, {bonus.stage <= stage and "duo-hud.bonus-line" or "duo-hud.bonus-line-locked",
      {"duo-stars-bonus." .. bonus.key}, {"duo-stars-bonus-description." .. bonus.key}})
  end
  table.insert(parts, "\n\n")
  table.insert(parts, {"duo-hud.badge-hint"})
  return concat(parts)
end

local function key_name(power)
  return power.input and {"duo-hud.key-" .. power.input} or ""
end

local function power_tooltip(power)
  local parts = {{"duo-hud.power-tooltip", {"duo-stars-power." .. power.id}, key_name(power),
    {"duo-stars-power-description." .. power.id}}}
  if (power.cooldown or 0) > 0 then
    table.insert(parts, "\n")
    table.insert(parts, {"duo-hud.power-cooldown", seconds(power.cooldown)})
  end
  if power.id == "beacon" then
    table.insert(parts, "\n")
    table.insert(parts, {"duo-hud.power-beacon-hint"})
  end
  if not power.unlocked then
    table.insert(parts, "\n")
    table.insert(parts, {"duo-hud.power-locked"})
  end
  return concat(parts)
end

local function aura_tooltip(status)
  local range = status.everywhere and {"duo-hud.all-planets"} or reach(status.radius)
  return {"", {"duo-hud.aura-tooltip", {"duo-hud.lien-" .. (status.lien or 0)}, range, reach(status.zone),
    percent(status.crafting), status.regen or 0, status.shield_max or 0}, "\n\n",
    {status.active and (status.distance and "duo-hud.aura-on" or "duo-hud.aura-on-apart") or "duo-hud.aura-off", reach(status.radius)}}
end

-- --------------------------------------------------------------- status

local function place_name(status)
  local partner = status.partner
  local surface = partner and partner.valid and state.physical_surface(partner)
  if surface then
    if surface.platform then return surface.platform.name end
    if surface.planet then
      return {"", "[planet=" .. surface.planet.name .. "] ", surface.planet.prototype.localised_name}
    end
    return surface.localised_name or surface.name
  end
  local name = status.surface_name
  local location = name and prototypes.space_location[name]
  if location then return {"", "[planet=" .. name .. "] ", location.localised_name} end
  return name or "?"
end

--- Caption, colour key and tooltip of the aura line.
function hud.status_line(player, status)
  if not status or status.solo then
    return {"duo-hud.status-solo"}, "solo", {"duo-hud.solo-tooltip"}
  end
  local tooltip = aura_tooltip(status)
  if status.active then
    return {"", "[img=duo-stars-hud-aura] ", {"duo-hud.status-active", percent(status.crafting)}}, "active", tooltip
  end
  local partner = status.partner
  if partner and partner.valid and status.distance then
    local arrow = "duo-stars-hud-arrow-" .. hud.direction(state.physical_position(player), state.physical_position(partner))
    return {"", "[img=" .. arrow .. "] ", {"duo-hud.status-distance", math.floor(status.distance + 0.5)}}, "near", tooltip
  end
  if status.surface_name or partner then
    return {"duo-hud.status-elsewhere", place_name(status)}, "far", tooltip
  end
  return {"duo-hud.status-away"}, "far", tooltip
end

-- ---------------------------------------------------------------- build

local function signature(role, stage, list, status, compact)
  local parts = {role or "-", stage, compact and "c" or "f", status and status.solo and "s" or "d"}
  for _, power in ipairs(list) do
    table.insert(parts, power.id .. (power.unlocked and "+" or "-") .. (power.cooldown or 0))
  end
  return table.concat(parts, "|")
end

--- A string standing for a localised string, to skip rewriting what did not change.
local function flat(value)
  if type(value) ~= "table" then return tostring(value) end
  local parts = {}
  for i, part in ipairs(value) do parts[i] = flat(part) end
  return "{" .. table.concat(parts, ",") .. "}"
end
hud.flat = flat

local function snapshot(player)
  local role = roles.get(player)
  local stage = role and roles.stage(player) or 0
  local list = powers.list(player) or {}
  local status = aura.status(player)
  return role, stage, list, status
end

local function add_power(parent, view, power, compact)
  local column = parent.add{type = "flow", direction = "vertical"}
  column.style.vertical_spacing = 2
  column.style.horizontal_align = "center"
  if not compact then column.style.width = 52 end
  local button = column.add{type = "sprite-button", style = "duo_stars_hud_power", sprite = power_sprite(power),
    tooltip = power_tooltip(power), mouse_button_filter = {"left", "right"},
    tags = {duo_stars_hud = "power", id = power.id}}
  local bar = column.add{type = "progressbar", style = "duo_stars_hud_bar", value = 1}
  if not compact then
    column.add{type = "label", style = "duo_stars_hud_key_label", caption = key_name(power)}
  end
  view.powers[power.id] = {button = button, bar = bar}
end

-- The strip's size (GUI px), fixed from its layout so that it can be placed
-- exactly: frame padding 6, handle 10, badge 48, info column, 52 px per
-- ability (40 px buttons 4 px apart when folded), 8 px between parts.
local function size(compact, count)
  if compact then return 12 + 10 + 8 + 48 + 8 + 44 * count, 62 end
  return 12 + 10 + 8 + 48 + 8 + INFO_WIDTH + 8 + 52 * count, 82
end

-- Where the strip goes when the player has not moved it: right above the
-- shortcut bar (kept on screen on narrow screens).
local function default_location(player, width, height)
  local scale, resolution = player.display_scale, player.display_resolution
  local x = resolution.width / 2 + ABOVE_SHORTCUTS.from_centre * scale
  x = math.min(x, resolution.width - width * scale)
  return {
    x = math.max(0, math.floor(x)),
    y = math.max(0, math.floor(resolution.height - (height + ABOVE_SHORTCUTS.bottom) * scale)),
  }
end

local function build(player, role, stage, list, status)
  local rec = record(player)
  if player.gui.left[NAME] then player.gui.left[NAME].destroy() end  -- where it used to be
  local old = player.gui.screen[NAME]
  if old then old.destroy() end
  local compact = rec.compact and role ~= nil
  local view = {powers = {}}
  local frame = player.gui.screen.add{type = "frame", name = NAME, style = "duo_stars_hud_frame"}
  local width, height = size(compact, #list)
  frame.style.width, frame.style.height = width, height
  rec.placing = true  -- not a move by the player
  frame.location = rec.location or default_location(player, width, height)
  rec.placing = nil
  view.frame = frame
  local row = frame.add{type = "flow", direction = "horizontal"}
  row.style.vertical_align = "center"
  row.style.horizontal_spacing = 8

  -- drag handle: the player may move the strip; its place is remembered
  local handle = row.add{type = "empty-widget", style = "draggable_space", tooltip = {"duo-hud.drag-tooltip"}}
  handle.style.width = 10
  handle.style.height = 48
  handle.drag_target = frame

  row.add{type = "sprite-button", style = "duo_stars_hud_badge", sprite = badge_sprite(role),
    tooltip = badge_tooltip(role, stage), tags = {duo_stars_hud = "badge"}}

  if not compact then
    local info = row.add{type = "flow", direction = "vertical"}
    info.style.vertical_spacing = 2
    info.style.width = INFO_WIDTH
    local top = info.add{type = "flow", direction = "horizontal"}
    top.style.vertical_align = "center"
    top.add{type = "label", style = "caption_label", caption = {"duo-hud.role-" .. (role or "none")}}
    local filler = top.add{type = "empty-widget"}
    filler.style.horizontally_stretchable = true
    if role then
      local pips = top.add{type = "sprite", sprite = "duo-stars-hud-stage-" .. math.max(0, math.min(3, stage)),
        tooltip = {"duo-hud.stage-tooltip", stage}}
      pips.style.width = 45
      pips.style.height = 12
      pips.style.stretch_image_to_widget_size = true
    else
      local choose = info.add{type = "button", style = "green_button", caption = {"duo-hud.choose-button"},
        tooltip = {"duo-hud.choose-tooltip"}, tags = {duo_stars_role_choice = "open"}}
      choose.style.horizontally_stretchable = true
      choose.style.height = 28
    end
    view.status = info.add{type = "label", style = "duo_stars_hud_status_label"}
    view.status.style.maximal_width = INFO_WIDTH
    local shield = info.add{type = "flow", direction = "horizontal"}
    shield.style.vertical_align = "center"
    shield.style.horizontal_spacing = 4
    local icon = shield.add{type = "sprite", sprite = "duo-stars-hud-shield"}
    view.shield_icon = icon
    icon.style.width = 14
    icon.style.height = 14
    icon.style.stretch_image_to_widget_size = true
    view.shield_bar = shield.add{type = "progressbar", style = "duo_stars_hud_shield_bar"}
    view.shield = shield
  end

  if #list > 0 then
    local buttons = row.add{type = "flow", direction = "horizontal"}
    buttons.style.horizontal_spacing = compact and 4 or 0
    for _, power in ipairs(list) do add_power(buttons, view, power, compact) end
  end

  rec.view = view
  rec.signature = signature(role, stage, list, status, rec.compact)
end

-- --------------------------------------------------------------- values

local function set_power(rec, view, power)
  local button, bar = view.button, view.bar
  if not (button.valid and bar.valid) then return end
  rec.active_max = rec.active_max or {}
  local state, value, number
  if not power.unlocked then
    state, value = "locked", 0
  elseif (power.active_for or 0) > 0 then
    rec.active_max[power.id] = math.max(rec.active_max[power.id] or 0, power.active_for)
    state, value, number = "active", power.active_for / rec.active_max[power.id], seconds(power.active_for)
  elseif (power.ready_in or 0) > 0 then
    state, number = "cooldown", seconds(power.ready_in)
    value = (power.cooldown or 0) > 0 and 1 - power.ready_in / power.cooldown or 0
  else
    state, value = "ready", 1
  end
  if state ~= "active" then rec.active_max[power.id] = nil end

  if view.state ~= state then
    view.state = state
    button.style = state == "active" and "duo_stars_hud_power_active" or "duo_stars_hud_power"
    -- The beacon can still be placed while its return cools down.
    button.enabled = state == "ready" or state == "active" or (state == "cooldown" and power.id == "beacon")
    bar.style.color = COLORS[state]
  end
  bar.value = math.max(0, math.min(1, value))
  button.number = number
end

local function set_status(player, rec, view, status)
  if view.status and view.status.valid then
    local caption, color, tooltip = hud.status_line(player, status)
    local key = flat(caption) .. flat(tooltip)
    if view.status_key ~= key then
      view.status_key = key
      view.status.caption = caption
      view.status.tooltip = tooltip
    end
    if view.status_color ~= color then
      view.status_color = color
      view.status.style.font_color = STATUS_COLORS[color]
    end
  end
  if view.shield and view.shield.valid then
    local shown = status and status.active and (status.shield_max or 0) > 0 or false
    view.shield.visible = shown
    if shown then
      view.shield_bar.value = math.max(0, math.min(1, (status.shield or 0) / status.shield_max))
      local points = math.floor(status.shield or 0)
      if view.shield_points ~= points or view.shield_max ~= status.shield_max then
        view.shield_points, view.shield_max = points, status.shield_max
        local tooltip = {"duo-hud.shield-tooltip", points, status.shield_max}
        view.shield_bar.tooltip = tooltip
        view.shield_icon.tooltip = tooltip
      end
    end
  end
end

--- Refreshes a player's HUD, rebuilding it when its layout changed.
function hud.update(player)
  if not player.connected then return end
  local rec = record(player)
  local role, stage, list, status = snapshot(player)
  local view = rec.view
  if not (view and view.frame and view.frame.valid)
      or rec.signature ~= signature(role, stage, list, status, rec.compact) then
    build(player, role, stage, list, status)
    view = rec.view
  end
  view.frame.visible = player.controller_type ~= defines.controllers.cutscene
  for _, power in ipairs(list) do
    if view.powers[power.id] then set_power(rec, view.powers[power.id], power) end
  end
  set_status(player, rec, view, status)
end

function hud.rebuild(player)
  record(player).signature = nil
  hud.update(player)
end

local function rebuild_all()
  for _, player in pairs(game.players) do
    -- The old Duo window and its top button (scripts/duo/roles-gui.lua, removed).
    if player.gui.top.duo_stars_roles_button then player.gui.top.duo_stars_roles_button.destroy() end
    if player.gui.screen.duo_stars_roles then player.gui.screen.duo_stars_roles.destroy() end
    if player.connected then hud.rebuild(player) end
  end
end

local function on_click(event)
  local element = event.element
  if not (element and element.valid) then return end
  local action = element.tags and element.tags.duo_stars_hud
  if not action then return end
  local player = game.get_player(event.player_index)
  if action == "badge" then
    local rec = record(player)
    rec.compact = not rec.compact
    hud.rebuild(player)
  elseif action == "power" then
    local id = element.tags.id
    local place = id == "beacon" and (event.button == defines.mouse_button_type.right or event.shift)
    powers.cast(player, id, place and {place = true} or nil)
    hud.update(player)
  end
end

local function on_player(event)
  local player = game.get_player(event.player_index)
  if player then hud.rebuild(player) end
end

hud.events = {
  [defines.events.on_gui_click] = on_click,
  [defines.events.on_gui_location_changed] = function(event)
    local element = event.element
    local rec = record(game.get_player(event.player_index))
    if element and element.valid and element.name == NAME and not rec.placing then
      rec.location = element.location
    end
  end,
  [defines.events.on_player_display_resolution_changed] = function(event)
    local player = game.get_player(event.player_index)
    record(player).location = nil  -- back to its default corner
    hud.rebuild(player)
  end,
  [defines.events.on_player_display_scale_changed] = function(event)
    local player = game.get_player(event.player_index)
    record(player).location = nil
    hud.rebuild(player)
  end,
  [defines.events.on_player_created] = on_player,
  [defines.events.on_player_joined_game] = on_player,
  [defines.events.on_player_respawned] = on_player,
  [defines.events.on_player_removed] = function(event) root()[event.player_index] = nil end,
  [defines.events.on_research_finished] = function(event)
    for _, player in pairs(event.research.force.connected_players) do hud.update(player) end
  end,
}
if roles.on_chosen then
  hud.events[roles.on_chosen] = function()
    -- The partner's HUD may change too (aura).
    for _, player in pairs(game.connected_players) do hud.update(player) end
  end
end

hud.on_nth_tick = {
  [30] = function()
    for _, player in pairs(game.connected_players) do hud.update(player) end
  end,
}

function hud.on_init()
  storage.duo_hud = {}
end

function hud.on_configuration_changed()
  -- Styles or layout may have changed: build every HUD again.
  for _, rec in pairs(root()) do
    rec.view, rec.signature = nil, nil
  end
  rebuild_all()
end

return hud
