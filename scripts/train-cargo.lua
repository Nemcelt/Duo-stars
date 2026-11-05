-- Shows what each cargo and fluid wagon carries without opening it: the wagon
-- takes the colour of its main cargo when it is an ore or a fluid
-- (lib/cargo-colors.lua), and the cargo's icon is drawn on its roof, in the world and on the map. An empty wagon gets
-- its own colour back and loses the icon.
--
-- Main cargo: the item filling the most stacks (all qualities together), or
-- the fluid of a fluid wagon.
--
-- Built to scale to huge bases: no wagon is read every tick. A wagon is
-- updated when it is built, when its train leaves a station (the moment its
-- cargo changes in a normal network), when a player closes its window (hand
-- loading), and by a slow round robin (UPDATE_BUDGET wagons every
-- UPDATE_TICKS ticks) that catches the rest, such as inserters loading a
-- manual train.
--
-- The player's choice wins: a wagon whose colour no longer matches the last
-- one this script set has been repainted by hand and is never coloured again
-- (its icon still shows); a wagon set to copy its colour from train stops is
-- left alone; a wagon built with a colour the script never uses keeps it.
-- Map settings turn the colours and the icons off; turning the colours off
-- gives every wagon its own colour back.

local colors = require("lib.cargo-colors")

local train_cargo = {}

local UPDATE_TICKS = 6
local UPDATE_BUDGET = 20
local WAGON_TYPES = {["cargo-wagon"] = true, ["fluid-wagon"] = true}
local ICON_OFFSET = {0, -0.7}
local ICON_SCALE = 0.75
local MAP_ICON_SCALE = 0.5

local function data()
  local state = storage.train_cargo
  if not state then
    -- queue: array of entries for the round robin; by_unit: unit_number ->
    -- entry; palette: every colour painted so far (to tell them from a
    -- player's colour on a wagon built from a blueprint).
    state = {queue = {}, by_unit = {}, cursor = 1, palette = {}}
    storage.train_cargo = state
  end
  return state
end

local function color_on() return settings.global["duo-stars-train-cargo-color"].value end
local function icon_on() return settings.global["duo-stars-train-cargo-icon"].value end

local function color_key(color)
  if not color then return "none" end
  local function byte(v) return math.floor((v or 0) * 255 + 0.5) end
  return byte(color.r) .. "," .. byte(color.g) .. "," .. byte(color.b)
end

local function same_color(a, b)
  return color_key(a) == color_key(b)
end

-- Item name -> map colour of the ore it is mined from (built once per load).
local ore_colors
local function ore_color(name)
  if not ore_colors then
    ore_colors = {}
    for _, resource in pairs(prototypes.get_entity_filtered{{filter = "type", type = "resource"}}) do
      local color = resource.map_color
      for _, product in pairs(color and resource.mineable_properties.products or {}) do
        if product.type == "item" and not ore_colors[product.name] then
          ore_colors[product.name] = {r = color.r, g = color.g, b = color.b, a = 0.5}
        end
      end
    end
  end
  return ore_colors[name]
end

local function color_for(kind, name)
  if kind == "fluid" then
    if colors.fluids[name] then return colors.fluids[name] end
    local fluid = prototypes.fluid[name]
    local base = fluid and fluid.base_color
    if base then return {r = base.r, g = base.g, b = base.b, a = 0.5} end
    return colors.neutral
  end
  return colors.items[name] or ore_color(name)  -- nil: not an ore, the wagon keeps its colour
end

local stack_sizes = {}
local function stack_size(name)
  local size = stack_sizes[name]
  if not size then
    local item = prototypes.item[name]
    size = item and item.stack_size or 1
    stack_sizes[name] = size
  end
  return size
end

--- Main cargo of a wagon: "item" or "fluid" and its name, or nil when empty.
local function main_cargo(wagon)
  if wagon.type == "fluid-wagon" then
    local best, amount = nil, 0
    for name, count in pairs(wagon.get_fluid_contents()) do
      if count > amount then best, amount = name, count end
    end
    if best then return "fluid", best end
    return nil
  end
  local inventory = wagon.get_inventory(defines.inventory.cargo_wagon)
  if not inventory or inventory.is_empty() then return nil end
  local stacks = {}
  local best, most = nil, 0
  for _, entry in pairs(inventory.get_contents()) do
    local value = (stacks[entry.name] or 0) + entry.count / stack_size(entry.name)
    stacks[entry.name] = value
    if value > most then best, most = entry.name, value end
  end
  if best then return "item", best end
  return nil
end

local function destroy_icons(entry)
  for _, key in pairs({"icon", "map_icon"}) do
    if entry[key] and entry[key].valid then entry[key].destroy() end
    entry[key] = nil
  end
end

local function show_icon(entry, wagon, sprite)
  if entry.icon and entry.icon.valid and entry.map_icon and entry.map_icon.valid then
    entry.icon.sprite = sprite
    entry.map_icon.sprite = sprite
    return
  end
  destroy_icons(entry)
  local target = {entity = wagon, offset = ICON_OFFSET}
  entry.icon = rendering.draw_sprite{sprite = sprite, target = target, surface = wagon.surface,
    x_scale = ICON_SCALE, y_scale = ICON_SCALE, render_layer = "entity-info-icon-above"}
  entry.map_icon = rendering.draw_sprite{sprite = sprite, target = {entity = wagon}, surface = wagon.surface,
    x_scale = MAP_ICON_SCALE, y_scale = MAP_ICON_SCALE, render_mode = "chart"}
end

-- Colour bookkeeping of an entry:
--   painted  the colour this script last set, nil while the wagon wears its own
--   original the wagon's own colour, given back when it empties
--   base     the colour the wagon had when this script last left it alone:
--            any other colour on an unpainted wagon is a player's choice
--   manual   the player chose the colour: never paint this wagon again

-- The player repainted the wagon: their choice stays.
local function hand_over(entry, wagon)
  entry.manual = true
  entry.painted, entry.original, entry.base = nil, nil, nil
end

-- Gives the wagon its own colour back.
local function restore_color(entry, wagon)
  if not entry.painted then return end
  if not same_color(wagon.color, entry.painted) then
    hand_over(entry, wagon)
    return
  end
  if entry.original then
    wagon.color = entry.original
  elseif not pcall(function() wagon.color = nil end) then
    wagon.color = colors.neutral
  end
  entry.painted, entry.original = nil, nil
  entry.base = wagon.color
end

local function paint(entry, wagon, kind, name)
  if entry.manual then return end
  if wagon.copy_color_from_train_stop then
    -- The train stops colour this wagon: leave it to them.
    restore_color(entry, wagon)
    if not entry.manual then entry.base = wagon.color end
    return
  end
  local current = wagon.color
  if entry.painted then
    if not same_color(current, entry.painted) then return hand_over(entry, wagon) end
  elseif not same_color(current, entry.base) then
    return hand_over(entry, wagon)
  end
  if not kind then
    restore_color(entry, wagon)
    return
  end
  local color = color_for(kind, name)
  if not color then
    restore_color(entry, wagon)
    return
  end
  if entry.painted and same_color(entry.painted, color) then return end
  if not entry.painted then entry.original = current end
  wagon.color = color
  entry.painted = wagon.color or color
  data().palette[color_key(entry.painted)] = true
end

--- Updates one wagon. Returns false when the wagon no longer exists.
local function update(entry)
  local wagon = entry.entity
  if not wagon.valid then
    destroy_icons(entry)
    return false
  end
  local kind, name = main_cargo(wagon)
  local cargo = kind and (kind .. "." .. name) or nil
  if icon_on() and cargo then
    if cargo ~= entry.cargo or not (entry.icon and entry.icon.valid) then
      if helpers.is_valid_sprite_path(cargo) then show_icon(entry, wagon, cargo) else destroy_icons(entry) end
    end
  else
    destroy_icons(entry)
  end
  entry.cargo = cargo
  if color_on() then
    paint(entry, wagon, kind, name)
  else
    restore_color(entry, wagon)
  end
  return true
end

local function register(wagon)
  if not (wagon and wagon.valid and WAGON_TYPES[wagon.type]) then return nil end
  local state = data()
  local entry = state.by_unit[wagon.unit_number]
  if entry then return entry end
  local color = wagon.color
  entry = {entity = wagon, unit = wagon.unit_number, base = color}
  -- Built from a blueprint of a painted wagon: a colour of this script, not
  -- the player's; it goes away once the wagon is empty.
  if color and state.palette[color_key(color)] then
    entry.painted, entry.base = color, nil
  elseif color then
    -- Built with a colour of its own (wagons have none by default): keep it.
    entry.manual = true
  end
  state.by_unit[entry.unit] = entry
  table.insert(state.queue, entry)
  return entry
end

local function remove_at(state, index)
  local entry = state.queue[index]
  local last = #state.queue
  state.queue[index] = state.queue[last]
  state.queue[last] = nil
  if entry then state.by_unit[entry.unit] = nil end
end

--- Updates a wagon now (registering it if needed). Returns its entry.
function train_cargo.refresh(wagon)
  local entry = register(wagon)
  if entry and not update(entry) then
    local state = data()
    for index, queued in ipairs(state.queue) do
      if queued == entry then remove_at(state, index) break end
    end
    return nil
  end
  return entry
end

--- What the script shows on a wagon: {cargo = "item.iron-plate", color = Color, icon = bool, map_icon = bool}.
function train_cargo.info(wagon)
  local entry = wagon and wagon.valid and data().by_unit[wagon.unit_number]
  if not entry then return nil end
  return {cargo = entry.cargo, color = wagon.color, painted = entry.painted, manual = entry.manual,
    icon = entry.icon ~= nil and entry.icon.valid, map_icon = entry.map_icon ~= nil and entry.map_icon.valid}
end

local function refresh_train(train)
  for _, wagon in pairs(train.cargo_wagons) do train_cargo.refresh(wagon) end
  for _, wagon in pairs(train.fluid_wagons) do train_cargo.refresh(wagon) end
end

-- Registers every wagon of every surface: a new game, or a save from before
-- this script. Runs once, so a big base pays it only when the mod changes.
local function scan()
  for _, surface in pairs(game.surfaces) do
    for _, wagon in pairs(surface.find_entities_filtered{type = {"cargo-wagon", "fluid-wagon"}}) do
      register(wagon)
    end
  end
end

-- Every wagon at once, after a map setting changed (a rare event).
local function update_all()
  local state = data()
  for index = #state.queue, 1, -1 do
    if not update(state.queue[index]) then remove_at(state, index) end
  end
end

function train_cargo.on_init()
  data()
  scan()
end

function train_cargo.on_configuration_changed()
  data()
  ore_colors = nil
  scan()
end

local function on_built(event)
  local entry = register(event.entity or event.destination)
  if entry then update(entry) end
end

-- No event filters: lib/events combines the filters of every module, and
-- other modules listen to every build.
train_cargo.events = {
  [defines.events.on_built_entity] = on_built,
  [defines.events.on_robot_built_entity] = on_built,
  [defines.events.script_raised_built] = on_built,
  [defines.events.script_raised_revive] = on_built,
  [defines.events.on_entity_cloned] = on_built,
  -- Leaving a station: the cargo was just loaded or unloaded.
  [defines.events.on_train_changed_state] = function(event)
    if event.old_state == defines.train_state.wait_station then refresh_train(event.train) end
  end,
  -- A player filled or emptied a wagon by hand.
  [defines.events.on_gui_closed] = function(event)
    if event.entity and event.entity.valid and WAGON_TYPES[event.entity.type] then train_cargo.refresh(event.entity) end
  end,
  [defines.events.on_runtime_mod_setting_changed] = function(event)
    if event.setting == "duo-stars-train-cargo-color" or event.setting == "duo-stars-train-cargo-icon" then
      update_all()
    end
  end,
}

train_cargo.on_nth_tick = {
  [UPDATE_TICKS] = function()
    local state = storage.train_cargo
    if not state then return end
    local queue = state.queue
    local budget = math.min(UPDATE_BUDGET, #queue)
    local index = state.cursor
    for _ = 1, budget do
      if #queue == 0 then break end
      if index > #queue then index = 1 end
      if update(queue[index]) then index = index + 1 else remove_at(state, index) end
    end
    state.cursor = index
  end,
}

return train_cargo
