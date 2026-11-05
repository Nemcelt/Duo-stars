-- Duo powers at a distance, for two players who live on different surfaces
-- (or simply far apart). Costs, cooldowns and unlocks are in state.DISTANCE.
--
-- Duo's eye: chart around the partner and open remote view on them.
-- Emergency parcel: send the stack in your hand to your partner's inventory.
-- Watch: when the partner's surface has an attack alert, a small window
--   offers a one-click Twin shield there (a gift, see actions.gift).
-- Machine actions cast through remote view live in actions.lua.

local state = require("scripts.duo.state")
local actions = require("scripts.duo.actions")
local projects = require("lib.projects")

local distance = {}

local EYE_RADIUS = 96
local WATCH_FRAME = "duo_stars_watch"
local WATCH_SECONDS = 30        -- how long the Watch window stays open
local WATCH_RECENT_TICKS = 180  -- alerts older than this are ignored
local WATCH_REPEAT_SECONDS = 60 -- quiet time after a Watch window, per surface

---------------------------------------------------------------- cooldowns

--- Cooldown of `power` in seconds: shorter once the Duo lighthouse is built.
function distance.cooldown(force, power)
  local seconds = state.DISTANCE[power].cooldown or 0
  if state.researched(force, projects.bonus("duo-lighthouse")) then
    seconds = math.ceil(seconds / projects.LIGHTHOUSE.cooldown_divisor)
  end
  return seconds
end

--- Seconds left before `power` can be used again by `player` (0 when ready).
function distance.wait(player, power)
  local entry = state.DISTANCE[power]
  local last = state.player(player.index)["distance_" .. power]
  if not (entry.cooldown and last) then return 0 end
  return math.max(0, math.ceil((last + distance.cooldown(player.force, power) * 60 - game.tick) / 60))
end

local function ready(player, power)
  if not state.distance_unlocked(player.force, power) then
    player.print({"duo-stars-gui.distance-locked", {"duo-stars-distance." .. power}, state.DISTANCE[power].link})
    return false
  end
  local wait = distance.wait(player, power)
  if wait > 0 then
    player.print({"duo-stars-gui.distance-cooldown", {"duo-stars-distance." .. power}, wait})
    return false
  end
  return true
end

local function used(player, power)
  state.player(player.index)["distance_" .. power] = game.tick
end

local function connected_partner(player)
  local partner = state.partner(player)
  if partner and partner.connected then return partner end
  player.print({"duo-stars-gui.distance-no-partner"})
end

---------------------------------------------------------------- duo's eye

function distance.eye(player)
  if not ready(player, "eye") then return false end
  local partner = connected_partner(player)
  if not partner then return false end
  local surface, position = state.physical_surface(partner), state.physical_position(partner)
  player.force.chart(surface, {{position.x - EYE_RADIUS, position.y - EYE_RADIUS}, {position.x + EYE_RADIUS, position.y + EYE_RADIUS}})
  local opened = pcall(player.set_controller, {type = defines.controllers.remote, surface = surface, position = position})
  if not opened then
    player.print({"duo-stars-gui.eye-gps", partner.name, state.gps(position, surface)})
  end
  used(player, "eye")
  partner.print({"duo-stars-gui.eye-watched", player.name})
  return true
end

---------------------------------------------------------------- emergency parcel

local function main_inventory(player)
  local character = player.character
  if character and character.valid then return character.get_main_inventory() end
  return player.get_main_inventory()
end

function distance.parcel(player)
  if not ready(player, "parcel") then return false end
  local stack = player.cursor_stack
  if not (stack and stack.valid_for_read) then
    player.print({"duo-stars-gui.parcel-empty"})
    return false
  end
  local partner = connected_partner(player)
  if not partner then return false end
  local inventory = main_inventory(partner)
  if not (inventory and inventory.can_insert(stack)) then
    player.print({"duo-stars-gui.parcel-full", partner.name})
    return false
  end
  local cost = state.DISTANCE.parcel.cost
  if not actions.spend(player.force, cost) then return false end

  local name, quality = stack.name, stack.quality and stack.quality.name or "normal"
  local inserted = inventory.insert(stack)
  if inserted >= stack.count then stack.clear() else stack.count = stack.count - inserted end
  used(player, "parcel")
  player.force.print({"duo-stars-gui.parcel-sent", player.name, partner.name,
    "[item=" .. name .. ",quality=" .. quality .. "]", inserted})
  partner.create_local_flying_text{text = {"duo-stars-gui.parcel-received", player.name}, create_at_cursor = true}
  return true
end

---------------------------------------------------------------- watch

local function close_watch(player)
  local frame = player.gui.left[WATCH_FRAME]
  if frame then frame.destroy() end
  state.player(player.index).watch = nil
end

--- The latest "under attack" alert on `surface`, as seen by `viewer`.
local function latest_attack(viewer, surface)
  local ok, alerts = pcall(viewer.get_alerts, {type = defines.alert_type.entity_under_attack, surface = surface})
  if not (ok and alerts) then return nil end
  local best
  for _, by_type in pairs(alerts) do
    for _, list in pairs(by_type) do
      for _, alert in pairs(list) do
        local position = alert.position or (alert.target and alert.target.valid and alert.target.position)
        if position and game.tick - alert.tick <= WATCH_RECENT_TICKS and not (best and best.tick >= alert.tick) then
          best = {tick = alert.tick, position = position}
        end
      end
    end
  end
  return best
end

local function open_watch(player, partner, surface, position)
  close_watch(player)
  local record = state.player(player.index)
  record.watch = {surface = surface.index, position = position, partner = partner.index, ends = game.tick + WATCH_SECONDS * 60}
  record.watch_quiet = record.watch_quiet or {}
  record.watch_quiet[surface.index] = game.tick + WATCH_REPEAT_SECONDS * 60

  local frame = player.gui.left.add{type = "frame", name = WATCH_FRAME, direction = "vertical", caption = {"duo-stars-distance.watch"}}
  local text = frame.add{type = "label", caption = {"duo-stars-gui.watch-alert", partner.name, state.gps(position, surface)}}
  text.style.single_line = false
  text.style.maximal_width = 300
  local row = frame.add{type = "flow", direction = "horizontal"}
  row.add{
    type = "button", caption = {"duo-stars-gui.action-button", {"duo-stars-action.twin-shield"}, actions.DEFINITIONS["twin-shield"].cost},
    tooltip = {"duo-stars-gui.watch-shield-tooltip"}, tags = {duo_stars_watch = "shield"}, style = "confirm_button",
  }
  row.add{type = "button", caption = {"duo-stars-gui.watch-look"}, tags = {duo_stars_watch = "look"}}
  row.add{type = "button", caption = {"duo-stars-gui.close"}, tags = {duo_stars_watch = "close"}}
  pcall(player.play_sound, {path = "utility/alert_destroyed"})
end

local function watch_tick()
  for _, player in pairs(game.connected_players) do
    local force = player.force
    local record = state.player(player.index)
    if record.watch and game.tick >= record.watch.ends then close_watch(player) end
    if state.distance_unlocked(force, "watch") and actions.unlocked(force, "twin-shield") and not record.watch then
      local partner = state.partner(player)
      local surface = partner and partner.connected and state.physical_surface(partner)
      if surface and surface ~= state.physical_surface(player)
        and game.tick >= ((record.watch_quiet or {})[surface.index] or 0) then
        -- The partner sees the alerts of the surface they stand on.
        local attack = latest_attack(partner, surface) or latest_attack(player, surface)
        if attack then open_watch(player, partner, surface, attack.position) end
      end
    end
  end
end

--- Twin shield at a spot on any surface, as Watch casts it (also for tests).
function distance.shield_at(player, partner, surface, position)
  return actions.gift(player, partner, "twin-shield", {surface = surface, position = position, force = player.force})
end

local function on_watch_click(player, choice)
  local watch = state.player(player.index).watch
  if not watch then close_watch(player) return end
  local surface = game.get_surface(watch.surface)
  local partner = game.get_player(watch.partner)
  if choice == "shield" and surface and partner then
    if distance.shield_at(player, partner, surface, watch.position) then close_watch(player) end
  elseif choice == "look" and surface then
    if not pcall(player.set_controller, {type = defines.controllers.remote, surface = surface, position = watch.position}) then
      player.print(state.gps(watch.position, surface))
    end
  else
    close_watch(player)
  end
end

---------------------------------------------------------------- events

distance.on_nth_tick = {
  [120] = watch_tick,
}

distance.events = {
  ["duo-stars-parcel"] = function(event)
    distance.parcel(game.get_player(event.player_index))
  end,

  ["duo-stars-eye"] = function(event)
    distance.eye(game.get_player(event.player_index))
  end,

  [defines.events.on_gui_click] = function(event)
    local element = event.element
    if not (element and element.valid) then return end
    local player = game.get_player(event.player_index)
    if element.tags.duo_stars_distance == "eye" then
      distance.eye(player)
    elseif element.tags.duo_stars_distance == "parcel" then
      distance.parcel(player)
    elseif element.tags.duo_stars_watch then
      on_watch_click(player, element.tags.duo_stars_watch)
    end
  end,
}

return distance
